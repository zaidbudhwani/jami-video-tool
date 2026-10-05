"""Upload page backend. Run: venv\\Scripts\\python -m uvicorn web.app:app --port 8000

Each upload runs the normal command-line pipeline in a subprocess, so the web
page and the CLI always behave the same. One video renders at a time.
"""
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import types
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response

from jami_tool.config import DATA_DIR
from . import auth
from .interpret import describe, interpret

ROOT = Path(__file__).resolve().parent.parent
OUT = DATA_DIR / "out"
OUT.mkdir(parents=True, exist_ok=True)
UPLOADS = OUT / "_uploads"
from jami_tool.config import AUDIO_EXT, VIDEO_EXT
JOB_RE = re.compile(r"^[a-z0-9-]+\Z")   # \Z, not $: a trailing newline must not slip through
SERVE = {"copy.json": "application/json", "ai_prompt.txt": "text/plain"}
VIDEO_OUT = re.compile(r"^final(_part\d{1,2})?\.mp4$")
PUBLIC = {"/login", "/api/login", "/api/local-reset", "/healthz"}

app = FastAPI(title="Jami Video Tool")
auth.bootstrap()


def _keep_awake():
    """Windows: ask the computer not to go to sleep while the site is running, so Jami's link doesn't die when the
    laptop is left alone. Closing the lid or pressing the power button still works; stopping the site lets it sleep again."""
    if os.name != "nt":
        return
    import ctypes
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001

    def hold():
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        threading.Event().wait()   # the request lasts exactly as long as this thread lives

    threading.Thread(target=hold, daemon=True, name="keep-awake").start()


_keep_awake()


def _auto_slim():
    """Once at start: drop the working files of videos older than 14 days. Finished videos, titles, captions and
    everything a remake needs stay. Set JAMI_AUTO_SLIM=0 to turn it off."""
    if os.getenv("JAMI_AUTO_SLIM", "1") == "0":
        return
    try:
        import maintain
        freed = sum(maintain.slim_job(d, True) for d, _ in maintain.old_jobs(14) if (d / "report.json").exists())
        if freed:
            print(f"Tidied up {maintain.human(freed)} of old working files (finished videos untouched).", flush=True)
    except Exception as e:   # housekeeping must never stop the site
        print(f"Tidy-up skipped: {e}", flush=True)


threading.Thread(target=_auto_slim, daemon=True, name="auto-slim").start()


def _hosted(request):
    """Reached over the internet (tunnel/host), or running as a hosted service."""
    return bool(os.getenv("JAMI_HOSTED")) or "cf-connecting-ip" in request.headers         or "x-forwarded-for" in request.headers


def _wants_login(request):
    from dotenv import dotenv_values
    if _hosted(request):
        return True    # reached over the internet: always sign in, whatever .env says
    if (dotenv_values(ROOT / ".env").get("PASSWORD_OFF") or "").strip().lower() == "true":
        return False   # testing only, on this computer
    return bool(auth.load_users())


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")          # nobody can put the site inside another page
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    return resp


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if path in PUBLIC:
        return await call_next(request)
    if not _wants_login(request):
        request.state.user = auth.LOCAL_USER   # the owner on their own computer: no login
        return await call_next(request)
    user = auth.read_cookie(request.cookies.get(auth.COOKIE))
    if not user:
        if path.startswith("/api/"):
            return JSONResponse({"detail": "Please sign in again."}, status_code=401)
        return RedirectResponse("/login", status_code=303)
    request.state.user = user
    return await call_next(request)


def _user_dir(user):
    return ROOT if user == auth.LOCAL_USER else DATA_DIR / "users" / user


def _prefs_file(user):
    return ROOT / "prefs.json" if user == auth.LOCAL_USER else _user_dir(user) / "prefs.json"


def _owner_of(job_id):
    try:
        return (OUT / f"{job_id}.owner").read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _mine(request, job_id):
    """Her own videos only. Old videos from before accounts belong to nobody: admin only."""
    _check_id(job_id)
    me = request.state.user
    owner = _owner_of(job_id)
    if owner != me and not auth.is_admin(me):
        raise HTTPException(404, "Job not found.")
    return owner


@app.get("/login", response_class=HTMLResponse)
def login_page():
    return (Path(__file__).parent / "login.html").read_text(encoding="utf-8")


@app.post("/api/login")
async def login(request: Request):
    body = await request.json()
    ip = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "").split(",")[0]         or (request.client.host if request.client else "")
    name = auth.check_login(ip, str(body.get("username", "")), str(body.get("password", "")))
    if name is None:
        raise HTTPException(429, "Too many tries. Wait a minute and try again.")
    if not name:
        raise HTTPException(401, "That username or password isn't right.")
    resp = JSONResponse({"ok": True, "user": name})
    secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    resp.set_cookie(auth.COOKIE, auth.make_cookie(name), max_age=auth.SESSION_DAYS * 86400,
                    httponly=True, samesite="lax", secure=secure)
    return resp


def _on_this_computer(request):
    """Only someone sitting at the computer running the tool, never a visitor through the public link."""
    host = request.client.host if request.client else ""
    return not _hosted(request) and host in ("127.0.0.1", "::1", "localhost")


@app.get("/api/local-reset")
def local_reset_info(request: Request):
    """Lets the login page offer "Forgot password?" on the owner's own computer only."""
    if not _on_this_computer(request):
        return {"available": False}
    return {"available": True, "users": sorted(auth.load_users())}


@app.post("/api/local-reset")
async def local_reset(request: Request):
    """Pick a new password for an account, then sign straight in. This computer only."""
    if not _on_this_computer(request):
        raise HTTPException(403, "Passwords can only be reset on the computer running the Video Maker.")
    origin = request.headers.get("origin")
    if origin and origin.split("://", 1)[-1] != request.headers.get("host"):
        raise HTTPException(403, "That request came from another web page, so it was refused.")
    body = await request.json()
    try:
        name = auth.set_user(str(body.get("username", "")), str(body.get("password", "")))
    except ValueError as e:
        raise HTTPException(400, str(e))
    resp = JSONResponse({"ok": True, "user": name})
    resp.set_cookie(auth.COOKIE, auth.make_cookie(name), max_age=auth.SESSION_DAYS * 86400,
                    httponly=True, samesite="lax")
    return resp


@app.post("/api/logout")
def logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE)
    return resp


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/me")
def me(request: Request):
    u = request.state.user
    from dotenv import dotenv_values
    help_line = (dotenv_values(ROOT / ".env").get("HELP_CONTACT") or "").strip()
    return {"user": u, "admin": auth.is_admin(u), "local": u == auth.LOCAL_USER, "help": help_line}


jobs = {}                      # job_id -> {"status": ..., "error": ..., "source": upload folder}
render_lock = threading.Lock()  # one render at a time: it uses the whole CPU
FEEDBACK_LOG = OUT / "feedback.jsonl"
feedback_lock = threading.Lock()


# A Windows path (C:\Users\...) or a long Unix one: shown to her as just the file name
WIN_PATH = re.compile(r"[A-Za-z]:[\\/][^\n\"']+|(?:/[\w.-]+){3,}")


def _her_name_for(path, folder):
    """'Clip 3 (IMG_4521.MOV)' or 'your voice-over (Tour audio.m4a)' instead of a path she never saw."""
    name = Path(str(path).strip()).name
    try:
        orig = json.loads((Path(folder) / "original_names.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        orig = []
    stem = Path(name).stem
    if stem.isdigit():
        i = int(stem)
        return f"Clip {i} ({orig[i - 1]})" if 0 < i <= len(orig) else f"Clip {i}"
    if stem == "voice":
        return f"your voice-over ({orig[-1]})" if orig else "your voice-over"
    return None if Path(name).suffix == "" else name   # a folder isn't worth naming


def _friendly_error(text, folder):
    """What went wrong, in her words: no folder paths, files called what she called them."""
    stopped = text.split("STOPPED:", 1)
    if len(stopped) < 2:   # a crash, not a problem with her files: don't show a traceback
        return ("Something went wrong on our side while making this video. Your files are fine. "
                "Please try again, and if it happens twice let us know.")
    lines, which = [], None
    for line in stopped[1].strip().splitlines():
        if line.strip().startswith("File:"):
            which = _her_name_for(line.split("File:", 1)[1], folder)
        elif line.strip().startswith("[") or re.search(r"\.\w{2,4}: \w", line):
            continue   # raw ffmpeg output ("moov atom not found"): detail for the team, not for her
        else:
            lines.append(WIN_PATH.sub(lambda m: Path(m.group(0)).name, line))
    msg = "\n".join(lines).strip()
    return msg + (f"\nWhich file: {which}" if which else "")


def _log_failure(job_id, user, shown, text):
    """Keep the technical detail for the team (out/failures.jsonl); she only sees the plain message."""
    with open(OUT / "failures.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "job": job_id, "user": user,
                             "shown": shown, "detail": text[-3000:]}, ensure_ascii=False) + "\n")


RENDER_TIMEOUT = 30 * 60   # a render that takes longer than this is stuck


def _eta_minutes(folder):
    """A rough 'usually about N minutes', from how much footage there is. Talking videos take longer."""
    mb = sum(f.stat().st_size for f in Path(folder).glob("*") if f.is_file()) / 1048576
    has_voice = any(f.stem == "voice" for f in Path(folder).glob("voice.*"))
    return max(2, round(1.0 + mb / 70)) if has_voice else max(3, round(2.0 + mb / 28))


def _run(job_id, folder, user, extra=()):
    try:
        _run_inner(job_id, folder, user, extra)
    except Exception as e:   # anything unexpected here must not leave her page spinning forever
        jobs[job_id].update(status="failed", can_retry=True,
                            error="Something went wrong on our side while making this video. Your files are fine. "
                                  "Please try again, and if it happens twice let us know.")
        try:
            _log_failure(job_id, user, jobs[job_id]["error"], f"{type(e).__name__}: {e}")
        except OSError:
            pass


def _run_inner(job_id, folder, user, extra=()):
    log = OUT / f"{job_id}.log"
    # The pipeline reads this person's saved settings, nobody else's
    env = {**os.environ, "JAMI_PREFS_FILE": str(_prefs_file(user))}
    with render_lock, open(log, "w", encoding="utf-8") as fh:
        jobs[job_id]["status"] = "running"
        try:
            p = subprocess.run([sys.executable, "-u", "-W", "ignore", "-m", "jami_tool.pipeline", str(folder),
                                "--job-id", job_id, *extra], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT,
                               timeout=RENDER_TIMEOUT)
        except subprocess.TimeoutExpired:
            fh.write("\nTimed out after %d minutes\n" % (RENDER_TIMEOUT // 60))
            p = types.SimpleNamespace(returncode=1)
    text = log.read_text(encoding="utf-8", errors="replace")
    if p.returncode == 0 and (OUT / job_id / "report.json").exists():
        jobs[job_id]["status"] = "done"
    else:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = _friendly_error(text, folder)
        jobs[job_id]["can_retry"] = "STOPPED:" not in text   # our crash, not her files: running it again can work
        _log_failure(job_id, user, jobs[job_id]["error"], text)


def _check_id(job_id):
    if not JOB_RE.match(job_id):
        raise HTTPException(404)


@app.get("/", response_class=HTMLResponse)
def index():
    return (Path(__file__).parent / "index.html").read_text(encoding="utf-8")


@app.get("/api/prefs")
def prefs(request: Request):
    """What the upload page needs to show her saved choice in the noise checkbox."""
    from jami_tool import settings as S
    return {"denoise": {**S.DEFAULTS, **S.load_prefs(_prefs_file(request.state.user))}.get("denoise") is True}


@app.post("/api/jobs")
def create_job(request: Request, clips: List[UploadFile] = File(...), voice: Optional[UploadFile] = File(None),
               denoise: Optional[bool] = Form(None)):
    """Clips arrive in the order she set on the page and are saved as 01, 02, 03...

    denoise is the "Remove background noise" checkbox: a choice for this video only.
    """
    if voice and Path(voice.filename).suffix.lower() not in AUDIO_EXT:
        raise HTTPException(400, f"Voice-over must be an audio file (.m4a, .mp3, .wav). Got: {voice.filename}")
    bad = [c.filename for c in clips if Path(c.filename).suffix.lower() not in VIDEO_EXT]
    if bad:
        raise HTTPException(400, "These aren't video files: " + ", ".join(bad))

    user = request.state.user
    job_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    folder = UPLOADS / job_id
    folder.mkdir(parents=True)
    for i, c in enumerate(clips, 1):
        with open(folder / f"{i:02d}{Path(c.filename).suffix.lower()}", "wb") as fh:
            shutil.copyfileobj(c.file, fh)
    if voice:  # no voice-over = use the clips' own sound
        with open(folder / f"voice{Path(voice.filename).suffix.lower()}", "wb") as fh:
            shutil.copyfileobj(voice.file, fh)
    (folder / "original_names.json").write_text(
        json.dumps([c.filename for c in clips] + ([voice.filename] if voice else []), indent=1), encoding="utf-8")

    _start(job_id, folder, user, [] if denoise is None else _settings_arg(job_id, {"denoise": denoise}))
    return {"job_id": job_id}


# ---------- chunked, resumable upload ----------
# The old single-request upload (above) still works for scripts. The web page uses these: every piece is a
# separate small request (well under Cloudflare's 100 MB limit), a dropped connection only retries the
# current piece, and the file types are checked before a single byte is sent.
CHUNK_MAX = 32 * 1024 * 1024          # largest piece the server accepts in one request
MAX_TOTAL = 6 * 1024 ** 3             # one video's files together
MIN_FREE = 2 * 1024 ** 3              # keep this much of the disk free for the render itself
VOICE_MAX_RAW = 20 * 60               # a voice-over longer than this can't be a Short in any trimming


def _pending(job_id):
    p = UPLOADS / job_id / "pending.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HTTPException(404, "This upload isn't on the server any more. Please pick your files again.")


def _save_pending(job_id, pend):
    (UPLOADS / job_id / "pending.json").write_text(json.dumps(pend), encoding="utf-8")


def _my_upload(request, job_id):
    _check_id(job_id)
    if _read(OUT / f"{job_id}.owner") != request.state.user:
        raise HTTPException(404, "This upload isn't on the server any more. Please pick your files again.")
    return _pending(job_id)


def _got(slot_path):
    try:
        return slot_path.stat().st_size
    except OSError:
        return 0


@app.post("/api/uploads")
async def upload_start(request: Request):
    """Body: {"clips": [{"name", "size"}...], "voice": {"name", "size"} | null, "denoise": bool | null}."""
    body = await request.json()
    clips, voice = body.get("clips") or [], body.get("voice")
    if not clips:
        raise HTTPException(400, "Add at least one video clip.")
    bad = [c.get("name", "?") for c in clips if Path(str(c.get("name", ""))).suffix.lower() not in VIDEO_EXT]
    if bad:
        raise HTTPException(400, "These aren't video files I can use: " + ", ".join(bad))
    if voice and Path(str(voice.get("name", ""))).suffix.lower() not in AUDIO_EXT:
        raise HTTPException(400, f"I can't use {voice.get('name')} as a voice-over. Use a voice recording (.m4a, .mp3, .wav).")
    sizes = [int(c.get("size") or 0) for c in clips] + ([int(voice.get("size") or 0)] if voice else [])
    if any(s <= 0 for s in sizes):
        raise HTTPException(400, "One of the files is empty (0 bytes). Check it opens on your phone, then pick it again.")
    if sum(sizes) > MAX_TOTAL:
        raise HTTPException(400, f"That's {sum(sizes) / 1024 ** 3:.1f} GB in total, more than one video can use. "
                                 "Try fewer or shorter clips.")
    free = shutil.disk_usage(UPLOADS.parent).free
    if free - sum(sizes) < MIN_FREE:
        raise HTTPException(507, "The computer running the Video Maker is almost out of space, so I can't take these files "
                                 "right now. Please let us know.")
    user = request.state.user
    job_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    folder = UPLOADS / job_id
    folder.mkdir(parents=True)
    slots = [{"slot": f"{i:02d}{Path(c['name']).suffix.lower()}", "name": c["name"], "size": int(c["size"])}
             for i, c in enumerate(clips, 1)]
    if voice:
        slots.append({"slot": f"voice{Path(voice['name']).suffix.lower()}", "name": voice["name"], "size": int(voice["size"])})
    (OUT / f"{job_id}.owner").write_text(user, encoding="utf-8")
    (folder / "original_names.json").write_text(json.dumps([s["name"] for s in slots], indent=1), encoding="utf-8")
    _save_pending(job_id, {"slots": slots, "denoise": body.get("denoise"), "started": False})
    return {"job_id": job_id, "slots": [{"slot": s["slot"], "received": 0, "size": s["size"]} for s in slots],
            "chunk": 8 * 1024 * 1024}


@app.get("/api/uploads/{job_id}")
def upload_progress(job_id: str, request: Request):
    """How much of each file has arrived, so a dropped upload can carry on from there."""
    pend = _my_upload(request, job_id)
    return {"job_id": job_id, "started": pend.get("started", False),
            "slots": [{"slot": s["slot"], "received": _got(UPLOADS / job_id / s["slot"]), "size": s["size"]} for s in pend["slots"]]}


@app.put("/api/uploads/{job_id}/{slot}")
async def upload_chunk(job_id: str, slot: str, offset: int, request: Request):
    """Append one piece. If the offset isn't where the file ends, say where it does: the page re-syncs and carries on."""
    pend = _my_upload(request, job_id)
    spec = next((s for s in pend["slots"] if s["slot"] == slot), None)
    if not spec:
        raise HTTPException(404, "Unknown file in this upload.")
    path = UPLOADS / job_id / slot
    have = _got(path)
    if offset != have:
        return JSONResponse({"detail": "out of step", "received": have}, status_code=409)
    data = await request.body()
    if len(data) > CHUNK_MAX:
        raise HTTPException(413, "That piece is too big.")
    if have + len(data) > spec["size"]:
        raise HTTPException(400, "More data arrived than the file's size. Please pick your files again.")
    with open(path, "ab") as fh:
        fh.write(data)
    return {"received": have + len(data), "size": spec["size"]}


def _estimate_trimmed(voice_path):
    """Roughly how long the voice-over is once long pauses are cut, from a fast silence scan (a few seconds)."""
    from jami_tool import ff, settings
    from jami_tool.config import FFMPEG, SILENCE_KEEP
    info = ff.probe(voice_path)
    raw = info["duration"]
    if not ff.has_stream(info, "audio"):
        raise HTTPException(400, "Your voice-over file has no sound in it. Check it plays on your phone, then pick it again.")
    gap = settings.DEFAULTS["pause_gap"]
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(voice_path), "-af", f"silencedetect=noise=-35dB:d={gap}", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    cut = sum(max(0.0, float(m) - 2 * SILENCE_KEEP) for m in re.findall(r"silence_duration: ([\d.]+)", p.stderr))
    return raw, max(1.0, raw - cut)


@app.post("/api/uploads/{job_id}/finish")
def upload_finish(job_id: str, request: Request):
    """All pieces are in: check they are whole, check the voice-over length early, then start making the video."""
    from jami_tool.config import MAX_SECONDS
    pend = _my_upload(request, job_id)
    folder = UPLOADS / job_id
    if pend.get("started"):
        return {"job_id": job_id}   # the reply was lost on the way back and she tapped again: don't make it twice
    short = [s["name"] for s in pend["slots"] if _got(folder / s["slot"]) != s["size"]]
    if short:
        raise HTTPException(409, "Some of your files didn't finish uploading: " + ", ".join(short))
    voice = next((s for s in pend["slots"] if s["slot"].startswith("voice")), None)
    if voice:
        raw, est = _estimate_trimmed(folder / voice["slot"])
        if raw > VOICE_MAX_RAW or est > MAX_SECONDS + 3:
            raise HTTPException(400, f"Your voice-over is {int(raw // 60)}:{int(raw % 60):02d} long, about {int(est)} seconds once the "
                                     f"long pauses are cut. Videos can be at most about {int(MAX_SECONDS)} seconds, so it needs to be "
                                     f"around {int(est - MAX_SECONDS) + 1} seconds shorter (or split it into two recordings).")
    pend["started"] = True
    _save_pending(job_id, pend)
    denoise = pend.get("denoise")
    _start(job_id, folder, request.state.user, [] if denoise is None else _settings_arg(job_id, {"denoise": bool(denoise)}))
    return {"job_id": job_id}


@app.post("/api/jobs/{job_id}/retry")
def retry_job(job_id: str, request: Request):
    """Make a video that didn't finish again from the files already on the server (no new upload)."""
    owner = _mine(request, job_id)
    if jobs.get(job_id, {}).get("status") in ("queued", "running"):
        raise HTTPException(409, "This video is still being made.")
    src = _read(OUT / f"{job_id}.source")
    folder = Path(src) if src else None
    if not folder or not folder.is_dir():
        raise HTTPException(404, "The files for this video aren't on the server any more. Please add your clips again.")
    new_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    own = _own_settings(job_id)
    _start(new_id, folder, owner or request.state.user, _settings_arg(new_id, own) if own else [])
    return {"job_id": new_id}


def _source_files(folder):
    """The numbered clip files of an upload (in order) and its voice-over file, if any."""
    files = sorted(f for f in Path(folder).iterdir() if f.is_file())
    clips = sorted((f for f in files if f.stem.isdigit()), key=lambda f: int(f.stem))
    voice = next((f for f in files if f.stem == "voice"), None)
    return clips, voice


def _clip_names(folder, clips):
    try:
        names = json.loads((Path(folder) / "original_names.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        names = []
    return [names[i] if i < len(names) else f.name for i, f in enumerate(clips)]


@app.get("/api/jobs/{job_id}/clips")
def job_clips(job_id: str, request: Request):
    """Her clips by the names she gave them, for the 'change the order' list on the results page."""
    _mine(request, job_id)
    src = _read(OUT / f"{job_id}.source")
    if not src or not Path(src).is_dir():
        return {"clips": []}
    clips, _ = _source_files(src)
    return {"clips": [{"n": i + 1, "name": n} for i, n in enumerate(_clip_names(src, clips))]}


@app.post("/api/jobs/{job_id}/reorder")
async def reorder_clips(job_id: str, request: Request):
    """Make the video again with her clips in a new order, reusing the files already uploaded. Body: {"order": [3, 1, 2]}."""
    owner = _mine(request, job_id)
    try:
        order = [int(x) for x in (await request.json()).get("order", [])]
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(400, "That order wasn't understood.")
    src = _read(OUT / f"{job_id}.source")
    if not src or not Path(src).is_dir():
        raise HTTPException(404, "The files for this video aren't on the server any more. Please add your clips again.")
    clips, voice = _source_files(src)
    if sorted(order) != list(range(1, len(clips) + 1)):
        raise HTTPException(400, "The order has to list every clip exactly once.")
    if order == list(range(1, len(clips) + 1)):
        raise HTTPException(400, "That's the same order as before.")
    if jobs.get(job_id, {}).get("status") in ("queued", "running"):
        raise HTTPException(409, "This video is still being made.")
    new_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    folder = UPLOADS / new_id
    folder.mkdir(parents=True)
    names = _clip_names(src, clips)

    def place(frm, to):
        try:
            os.link(frm, to)            # same file, no second copy of 200 MB
        except OSError:
            shutil.copy2(frm, to)

    for k, idx in enumerate(order, 1):
        place(clips[idx - 1], folder / f"{k:02d}{clips[idx - 1].suffix}")
    if voice:
        place(voice, folder / voice.name)
    shown = [names[i - 1] for i in order]
    try:
        orig = json.loads((Path(src) / "original_names.json").read_text(encoding="utf-8"))
        shown += orig[len(clips):]      # the voice-over's name stays last
    except (OSError, ValueError):
        pass
    (folder / "original_names.json").write_text(json.dumps(shown, indent=1), encoding="utf-8")
    own = _own_settings(job_id)
    _start(new_id, folder, owner or request.state.user,
           [*(_settings_arg(new_id, own) if own else []), "--reuse", str(OUT / job_id)])
    (OUT / f"{new_id}.parent").write_text(job_id, encoding="utf-8")
    return {"job_id": new_id}


def _own_settings(job_id):
    """The one-off settings a job was made with (not her saved prefs)."""
    try:
        return json.loads((OUT / f"{job_id}.settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _settings_arg(job_id, overrides):
    """Save a job's one-off settings and return the pipeline arguments that apply them."""
    over = OUT / f"{job_id}.settings.json"
    over.write_text(json.dumps(overrides), encoding="utf-8")
    return ["--settings", str(over)]


def _start(job_id, folder, user, extra=()):
    jobs[job_id] = {"status": "queued", "queued_at": time.time(), "eta_minutes": _eta_minutes(folder)}
    (OUT / f"{job_id}.owner").write_text(user, encoding="utf-8")
    (OUT / f"{job_id}.source").write_text(str(folder), encoding="utf-8")  # remakes survive a restart
    threading.Thread(target=_run, args=(job_id, folder, user, extra), daemon=True).start()


def _read_feedback():
    try:
        lines = FEEDBACK_LOG.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for l in lines:
        try:
            out.append(json.loads(l))
        except ValueError:
            pass
    return out


def _log_feedback(entry):
    entry = {"id": uuid.uuid4().hex[:10], "time": datetime.now().isoformat(timespec="seconds"), **entry}
    with feedback_lock, open(FEEDBACK_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry["id"]


def _job_settings(job_id):
    """The settings the version she is looking at was built with."""
    try:
        return json.loads((OUT / job_id / "report.json").read_text(encoding="utf-8")).get("settings", {})
    except (OSError, ValueError):
        return {}


@app.post("/api/jobs/{job_id}/feedback")
async def feedback(job_id: str, request: Request):
    """Apply her feedback: button choices plus anything she typed, then remake the video.

    Body: {"changes": {setting: value}, "remember": bool, "comment": str, "remake": bool}
    A typed comment is read by Claude and turned into settings. Requests no setting can do are
    saved as open items on the admin page so they get fixed in the code.
    """
    owner = _mine(request, job_id)
    user = request.state.user
    from jami_tool import settings as S
    S = importlib.reload(S)  # re-read DEFAULTS so a newly added setting isn't dropped until a restart

    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError
    except ValueError:
        raise HTTPException(400, "That request wasn't understood. Please try again.")
    changes = {k: v for k, v in (body.get("changes") or {}).items() if k in S.DEFAULTS}
    if "caption_fixes" in changes:
        changes["caption_fixes"] = {str(k).strip(): str(v).strip() for k, v in (changes["caption_fixes"] or {}).items()
                                    if str(k).strip() and str(v).strip()}
        # What she types here goes onto the picture and into the copy, so it gets the same word checks as the AI's text
        from jami_tool.writer import FAIR_HOUSING, HYPE
        said = " ".join(changes["caption_fixes"].values()).lower()
        hit = next((w for w in [*FAIR_HOUSING, *HYPE] if re.search(rf"\b{re.escape(w)}", said)), None)
        if hit:
            raise HTTPException(400, f"I can't put \"{hit}\" into the captions: it breaks the Fair Housing / no-hype rules for your posts.")
    by_hand = body.get("by_hand_minutes")
    by_hand = int(by_hand) if isinstance(by_hand, (int, float)) and 1 <= by_hand <= 1440 else None
    remember = bool(body.get("remember"))
    comment = str(body.get("comment") or "")[:2000]
    remake = bool(body.get("remake"))

    typed, unsupported, how = {}, [], "none"
    if comment.strip() and remake:
        typed, unsupported, how = await run_in_threadpool(interpret, comment, _job_settings(job_id))
    elif comment.strip():
        unsupported = [comment.strip()]   # "Just send feedback": a note for the team, nothing to apply
    # Buttons win over words when both touch the same setting; caption fixes combine
    merged = {**typed, **changes}
    if "caption_fixes" in typed or "caption_fixes" in changes:
        merged["caption_fixes"] = {**typed.get("caption_fixes", {}), **changes.get("caption_fixes", {})}
    applied = describe(merged)

    status = "open" if unsupported else ("applied" if merged else "noted")
    _log_feedback({"job": job_id, "user": user, "comment": comment, "button_changes": changes,
                   "typed_changes": typed, "applied": applied, "unsupported": unsupported, "how": how,
                   "remember": remember, "remake": remake, "status": status, "by_hand_minutes": by_hand})
    if remember and merged:
        S.remember(merged, _prefs_file(owner or user))
    if not remake or not merged:
        return {"ok": True, "applied": applied, "unsupported": unsupported}

    src = OUT / f"{job_id}.source"
    if not src.exists():
        raise HTTPException(404, "Can't find the original files for this video.")
    new_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    # A remake starts from the one-off choices of the version she is looking at (e.g. the noise
    # checkbox, or a change she didn't save for all videos), then adds what she just changed.
    before = _own_settings(job_id)
    overrides = {**before, **merged}
    if "caption_fixes" in before or "caption_fixes" in merged:
        overrides["caption_fixes"] = {**before.get("caption_fixes", {}), **merged.get("caption_fixes", {})}
    _start(new_id, Path(src.read_text(encoding="utf-8")), owner or user,
           [*_settings_arg(new_id, overrides), "--reuse", str(OUT / job_id)])
    (OUT / f"{new_id}.parent").write_text(job_id, encoding="utf-8")  # the dashboard groups versions
    return {"job_id": new_id, "applied": applied, "unsupported": unsupported}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str, request: Request):
    _mine(request, job_id)
    job = jobs.get(job_id)
    if not job and (OUT / job_id / "report.json").exists():
        job = jobs[job_id] = {"status": "done"}  # finished before a server restart
    if not job and (OUT / f"{job_id}.owner").exists():
        # Known job, no result, not running: the site was restarted (or the computer slept) while it was being made
        job = jobs[job_id] = {"status": "failed", "can_retry": (OUT / f"{job_id}.source").exists(),
                              "error": "The Video Maker was restarted while your video was being made, so it didn't finish. "
                                       "Your files are saved: tap Make it again and it will start over."}
    if not job:
        raise HTTPException(404, "Job not found (the server may have restarted).")
    out = {k: v for k, v in job.items() if k != "queued_at"}
    if job["status"] in ("queued", "running") and "queued_at" in job:
        out["ahead"] = sum(1 for j, o in jobs.items() if j != job_id and o.get("status") in ("queued", "running")
                           and o.get("queued_at", 0) < job["queued_at"])
    log = OUT / f"{job_id}.log"
    if log.exists():
        steps = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines()
                 if re.match(r"^\s*\d/6|^\s+Rendering", l)]
        out["step"] = steps[-1].strip() if steps else "Starting..."
    d = OUT / job_id
    if job["status"] == "done":
        out["report"] = json.loads((d / "report.json").read_text(encoding="utf-8"))
        if (d / "copy.json").exists():
            out["copy"] = json.loads((d / "copy.json").read_text(encoding="utf-8"))
        if (d / "ai_prompt.txt").exists():
            out["ai_prompt"] = (d / "ai_prompt.txt").read_text(encoding="utf-8")
    return out


# ---------- dashboard: every video this account has made ----------
def _read(path, default=None):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return default


def _by_hand():
    """{video: minutes she said it would have taken by hand} from the feedback log (latest answer wins)."""
    out = {}
    for e in _read_feedback():
        if e.get("by_hand_minutes") and e.get("job"):
            out[e["job"]] = e["by_hand_minutes"]
    return out


def _first_words(d):
    """A title for videos made without the writer: the start of what she says."""
    words = (_read(d / "transcript.txt") or "").split()
    if not words:
        return None
    text = " ".join(words[:9])
    return text.rstrip(",.") + ("…" if len(words) > 9 else "")


def _video_row(job_id):
    """One dashboard row, built from the files the pipeline leaves in out/<job>/."""
    d = OUT / job_id
    try:
        rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rep = None
    try:
        copy = json.loads((d / "copy.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        copy = {}
    made = (d / "report.json") if rep else (OUT / f"{job_id}.owner")
    status = jobs.get(job_id, {}).get("status") or ("done" if rep else "failed")
    parts = (rep or {}).get("parts") or []
    root, seen = job_id, set()
    while (p := _read(OUT / f"{root}.parent")) and p not in seen:   # walk back to the first version
        seen.add(root)
        root = p
    return {
        "job_id": job_id, "status": status, "owner": _read(OUT / f"{job_id}.owner"),
        "made_at": datetime.fromtimestamp(made.stat().st_mtime).isoformat(timespec="seconds") if made.exists() else None,
        "title": (copy.get("titles") or [None])[0] or _first_words(d),
        "length": (rep or {}).get("length"), "parts": len(parts) or (1 if rep else 0),
        "files": [p["file"] for p in parts] or (["final.mp4"] if rep else []),
        "mode": (rep or {}).get("mode"), "clips": len((rep or {}).get("timeline") or []) or None,
        "build_seconds": (rep or {}).get("seconds_to_build"),
        "music": (rep or {}).get("music"), "denoised": (rep or {}).get("denoised"),
        "warnings": len((rep or {}).get("warnings") or []),
        "parent": _read(OUT / f"{job_id}.parent"), "first_version": root,
        "by_hand_minutes": _by_hand().get(job_id) or _by_hand().get(root),
    }


@app.get("/api/videos")
def my_videos(request: Request):
    """Newest first. Admins see everyone's (including videos made before accounts existed)."""
    me = request.state.user
    admin = me == auth.LOCAL_USER or auth.is_admin(me)
    rows = []
    for d in OUT.iterdir():
        if not d.is_dir() or d.name.startswith("_") or not JOB_RE.match(d.name):
            continue
        owner = _read(OUT / f"{d.name}.owner")
        if owner != me and not admin:
            continue
        if not (d / "report.json").exists() and not owner:
            continue  # half-made test folders from before accounts
        rows.append(_video_row(d.name))
    rows.sort(key=lambda r: r["made_at"] or "", reverse=True)
    versions = {}
    for r in rows:
        versions[r["first_version"]] = versions.get(r["first_version"], 0) + 1
    for r in rows:
        r["versions"] = versions[r["first_version"]]
    return {"user": me, "admin": admin, "videos": rows}


@app.get("/videos", response_class=HTMLResponse)
def videos_page():
    return (Path(__file__).parent / "videos.html").read_text(encoding="utf-8")


@app.get("/api/jobs/{job_id}/thumb.jpg")
def job_thumb(job_id: str, request: Request):
    """A still from 1s into the video, made the first time the dashboard asks for it."""
    _mine(request, job_id)
    d = OUT / job_id
    thumb = d / "thumb.jpg"
    if not thumb.exists():
        src = next((d / f for f in ("final.mp4", "final_part1.mp4") if (d / f).exists()), None)
        if not src:
            raise HTTPException(404)
        from jami_tool.config import FFMPEG
        with THUMBS:
            subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", "1", "-i", str(src), "-frames:v", "1",
                            "-vf", "scale=216:384", "-q:v", "5", str(thumb)], capture_output=True)
        if not thumb.exists():
            raise HTTPException(404)
    return FileResponse(thumb, media_type="image/jpeg")


def _download_name(job_id, name):
    """'Affordable-Home-in-Solon-Iowa-Home-Tour-part2.mp4' instead of 'web-20261004-221402-03955-final_part2.mp4'."""
    try:
        title = json.loads((OUT / job_id / "copy.json").read_text(encoding="utf-8"))["titles"][0]
    except (OSError, ValueError, KeyError, IndexError):
        title = ""
    slug = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-")[:70] or job_id
    part = re.search(r"_part(\d+)", name)
    return f"{slug}{'-part' + part.group(1) if part else ''}.mp4"


THUMBS = threading.Semaphore(2)   # opening My videos for the first time must not start 100 ffmpegs at once


@app.get("/api/jobs/{job_id}/{name}")
def job_file(job_id: str, name: str, request: Request):
    _mine(request, job_id)
    is_video = bool(VIDEO_OUT.match(name))
    if not (is_video or name in SERVE) or not (OUT / job_id / name).exists():
        raise HTTPException(404)
    return FileResponse(OUT / job_id / name, media_type="video/mp4" if is_video else SERVE[name],
                        filename=_download_name(job_id, name) if is_video else None)


# ---------- admin: unresolved feedback + accounts ----------
def _admin(request):
    if not auth.is_admin(request.state.user):
        raise HTTPException(403, "Admins only.")


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    _admin(request)
    return (Path(__file__).parent / "admin.html").read_text(encoding="utf-8")


@app.get("/api/admin/feedback")
def admin_feedback(request: Request):
    _admin(request)
    return {"items": list(reversed(_read_feedback())),
            "users": {n: {"admin": u.get("admin", False)} for n, u in auth.load_users().items()}}


@app.post("/api/admin/feedback/{fid}/resolve")
def admin_resolve(fid: str, request: Request):
    _admin(request)
    with feedback_lock:
        items = _read_feedback()
        for it in items:
            if it.get("id") == fid:
                it["status"] = "resolved"
        FEEDBACK_LOG.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    return {"ok": True}


@app.post("/api/admin/users")
async def admin_add_user(request: Request):
    _admin(request)
    body = await request.json()
    try:
        name = auth.set_user(str(body.get("username", "")), str(body.get("password", "")),
                             admin=bool(body.get("admin")) if "admin" in body else None)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "user": name}
