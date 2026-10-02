"""Upload page backend. Run: venv\\Scripts\\python -m uvicorn web.app:app --port 8000

Each upload runs the normal command-line pipeline in a subprocess, so the web
page and the CLI always behave the same. One video renders at a time.
"""
import base64
import importlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
UPLOADS = OUT / "_uploads"
VIDEO_EXT = {".mp4", ".mov", ".m4v"}
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac"}
JOB_RE = re.compile(r"^[a-z0-9-]+$")
SERVE = {"copy.json": "application/json", "ai_prompt.txt": "text/plain"}
VIDEO_OUT = re.compile(r"^final(_part\d{1,2})?\.mp4$")

app = FastAPI(title="Jami Video Tool")


# Password gate. On the public link (Start Website.bat) APP_PASSWORD in .env is required;
# the browser shows its own sign-in box. Local-only use (Start Video Maker.bat) needs none.
def _password():
    # Read fresh every time so editing .env takes effect without a restart
    from dotenv import dotenv_values
    env = dotenv_values(ROOT / ".env")
    if (env.get("PASSWORD_OFF") or "").strip().lower() == "true":
        return None  # testing only: anyone with the link can use it
    return (env.get("APP_PASSWORD") or os.getenv("APP_PASSWORD", "")).strip()


@app.middleware("http")
async def require_password(request: Request, call_next):
    pw = _password()
    if pw is None:
        return await call_next(request)
    if not pw:
        # No password set: only answer requests that didn't come through the tunnel
        if "cf-connecting-ip" in request.headers:
            return Response("Set APP_PASSWORD in .env before sharing the link.", status_code=403)
        return await call_next(request)
    auth = request.headers.get("authorization", "")
    if auth.startswith("Basic "):
        try:
            _, _, given = base64.b64decode(auth[6:]).decode("utf-8", "replace").partition(":")
            if secrets.compare_digest(given.strip().encode(), pw.encode()):
                return await call_next(request)
        except ValueError:
            pass
    return Response("Password required.", status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Jami Video Maker"'})


jobs = {}                      # job_id -> {"status": ..., "error": ..., "source": upload folder}
render_lock = threading.Lock()  # one render at a time: it uses the whole CPU
FEEDBACK_LOG = OUT / "feedback.jsonl"


def _run(job_id, folder, extra=()):
    log = OUT / f"{job_id}.log"
    with render_lock, open(log, "w", encoding="utf-8") as fh:
        jobs[job_id]["status"] = "running"
        p = subprocess.run([sys.executable, "-u", "-W", "ignore", "-m", "jami_tool.pipeline", str(folder),
                            "--job-id", job_id, *extra], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
    text = log.read_text(encoding="utf-8", errors="replace")
    if p.returncode == 0 and (OUT / job_id / "report.json").exists():
        jobs[job_id]["status"] = "done"
    else:
        jobs[job_id]["status"] = "failed"
        stopped = text.split("STOPPED:", 1)
        jobs[job_id]["error"] = stopped[1].strip() if len(stopped) > 1 else text[-1500:]


def _check_id(job_id):
    if not JOB_RE.match(job_id):
        raise HTTPException(404)


@app.get("/", response_class=HTMLResponse)
def index():
    return (Path(__file__).parent / "index.html").read_text(encoding="utf-8")


@app.post("/api/jobs")
def create_job(clips: List[UploadFile] = File(...), voice: Optional[UploadFile] = File(None)):
    """Clips arrive in the order she set on the page and are saved as 01, 02, 03..."""
    if voice and Path(voice.filename).suffix.lower() not in AUDIO_EXT:
        raise HTTPException(400, f"Voice-over must be an audio file (.m4a, .mp3, .wav). Got: {voice.filename}")
    bad = [c.filename for c in clips if Path(c.filename).suffix.lower() not in VIDEO_EXT]
    if bad:
        raise HTTPException(400, "These aren't video files: " + ", ".join(bad))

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

    _start(job_id, folder)
    return {"job_id": job_id}


def _start(job_id, folder, extra=()):
    jobs[job_id] = {"status": "queued"}
    (OUT / f"{job_id}.source").write_text(str(folder), encoding="utf-8")  # remakes survive a restart
    threading.Thread(target=_run, args=(job_id, folder, extra), daemon=True).start()


def _log_feedback(entry):
    entry = {"time": datetime.now().isoformat(timespec="seconds"), **entry}
    with open(FEEDBACK_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


@app.post("/api/jobs/{job_id}/feedback")
async def feedback(job_id: str, request: Request):
    """Log her feedback; if she asked for changes, remake the video with them.

    Body: {"changes": {setting: value}, "remember": bool, "comment": str, "remake": bool}
    """
    _check_id(job_id)
    from jami_tool import settings as S
    S = importlib.reload(S)  # re-read DEFAULTS so a newly added setting isn't dropped until a restart

    body = await request.json()
    changes = {k: v for k, v in (body.get("changes") or {}).items() if k in S.DEFAULTS}
    if "caption_fixes" in changes:
        changes["caption_fixes"] = {str(k).strip(): str(v).strip() for k, v in changes["caption_fixes"].items()
                                    if str(k).strip() and str(v).strip()}
    remember = bool(body.get("remember"))
    comment = str(body.get("comment") or "")[:2000]
    _log_feedback({"job": job_id, "changes": changes, "remember": remember, "comment": comment,
                   "remake": bool(body.get("remake"))})
    if remember and changes:
        S.remember(changes)
    if not body.get("remake"):
        return {"ok": True}

    src = OUT / f"{job_id}.source"
    if not src.exists():
        raise HTTPException(404, "Can't find the original files for this video.")
    new_id = f"web-{datetime.now():%Y%m%d-%H%M%S-%f}"[:25]
    over = OUT / f"{new_id}.settings.json"
    over.write_text(json.dumps(changes), encoding="utf-8")
    _start(new_id, Path(src.read_text(encoding="utf-8")),
           ["--settings", str(over), "--reuse", str(OUT / job_id)])
    return {"job_id": new_id}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    _check_id(job_id)
    job = jobs.get(job_id)
    if not job and (OUT / job_id / "report.json").exists():
        job = jobs[job_id] = {"status": "done"}  # finished before a server restart
    if not job:
        raise HTTPException(404, "Job not found (the server may have restarted).")
    out = dict(job)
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


@app.get("/api/jobs/{job_id}/{name}")
def job_file(job_id: str, name: str):
    _check_id(job_id)
    is_video = bool(VIDEO_OUT.match(name))
    if not (is_video or name in SERVE) or not (OUT / job_id / name).exists():
        raise HTTPException(404)
    return FileResponse(OUT / job_id / name, media_type="video/mp4" if is_video else SERVE[name],
                        filename=f"{job_id}-{name}" if is_video else None)
