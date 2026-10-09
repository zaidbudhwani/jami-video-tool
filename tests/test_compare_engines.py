"""Tests for tests/compare_match_engines.py. Only ever runs the harness with --mock (or refused): no key, no network.

Run: venv/Scripts/python tests/test_compare_engines.py
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "tests" / "compare_match_engines.py"
PY = sys.executable
JOB = ROOT / "out" / "demo-tour-moved"
TRUTH = Path("C:/Users/zaidl/AppData/Local/Temp/claude/C--Users-zaidl-Jami-Gordon/8aa7a13e-8d74-4f2d-86ef-20f5202ebffc/scratchpad/ground_truth.json")
FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"))
    if not cond:
        FAILS.append(name)


def run(args, out, env_extra=None, timeout=900):
    env = {**os.environ, **(env_extra or {})}
    p = subprocess.run([PY, str(HARNESS), "--job", str(JOB), "--out", str(out), *args], capture_output=True, text=True,
                       env=env, timeout=timeout, cwd=str(ROOT))
    res = None
    if (Path(out) / "results.json").exists():
        res = json.loads((Path(out) / "results.json").read_text(encoding="utf-8"))
    return p, res


def eng(res, name):
    return next(e for e in res["engines"] if e["engine"] == name)


SAVED = (JOB / "match" / "scores.json").read_bytes() if (JOB / "match" / "scores.json").exists() else b""
tmp = Path(tempfile.mkdtemp(prefix="jami_cmp_"))
truth_args = ["--truth", str(TRUTH)]

if not JOB.is_dir() or not TRUTH.exists():
    print("SKIP: the demo job or the ground truth file is missing")
    sys.exit(0)

# ---------- refusal without --send-footage-ok: nothing is sent, no connection is even tried ----------
hits = []
srv = socket.socket()
srv.bind(("127.0.0.1", 0))
srv.listen(5)
srv.settimeout(0.2)
port = srv.getsockname()[1]
stop = threading.Event()


def accept_loop():
    while not stop.is_set():
        try:
            c, _ = srv.accept()
            hits.append(1)
            c.close()
        except OSError:
            pass


t = threading.Thread(target=accept_loop, daemon=True)
t.start()
env = {"OPENROUTER_BASE_URL": f"http://127.0.0.1:{port}/api/v1", "OPENROUTER_API_KEY": "sk-test-not-a-real-key"}
p, res = run(["--engines", "claude,qwen,qwen_video", "--runs", "1", *truth_args], tmp / "refuse", env)
stop.set()
t.join(2)
srv.close()
check("refusal: exits non-zero", p.returncode == 2, p.returncode)
check("refusal: says nothing was sent and what would be", "Nothing was sent" in p.stdout and "OpenRouter" in p.stdout
      and "do not keep or train" in p.stdout, p.stdout)
check("refusal: made no connection attempt", not hits, hits)
check("refusal: wrote no results", res is None and not (tmp / "refuse" / "results.json").exists())
check("refusal: never prints the key", "sk-test" not in p.stdout + p.stderr)

# ---------- mock: truth fake = perfect ----------
p, res = run(["--engines", "claude,qwen", "--runs", "3", *truth_args, "--mock", "truth", "--max-decisions", "1"], tmp / "truth")
check("mock truth: exits 0 and prints RESULTS line", p.returncode == 0 and p.stdout.strip().splitlines()[-1].startswith("RESULTS: "), p.stdout[-300:] + p.stderr[-500:])
check("mock truth: is labelled mock, no connection attempts needed", res and res["mock"] == "truth" and res["network_attempts_blocked"] == 0)
for name in ("claude", "qwen"):
    e = eng(res, name)
    a = e["accuracy"]
    check(f"mock truth {name}: 3 runs recorded with cost and seconds", len(e["runs"]) == 3 and e["cost_total_usd"] > 0
          and e["cost_per_run_usd"] > 0 and e["seconds_per_run"] is not None, e)
    check(f"mock truth {name}: 100% accuracy, precision, recall, no contradictions",
          a["argmax_in_truth"] == 1.0 and a["precision"] == 1.0 and a["recall"] == 1.0 and a["contradiction_hits"] == 0, a)
    check(f"mock truth {name}: clips with an empty truth set are counted as skipped",
          a["clips_judged"] + a["clips_skipped_empty_truth"] == 11, a)
    check(f"mock truth {name}: stability is 1.0", e["stability"]["best_agreement"] == 1.0 and e["stability"]["mean_abs_diff"] == 0.0, e["stability"])
    check(f"mock truth {name}: decision recorded (first run only, --max-decisions 1)", len(e["decisions"]) == 1 and all("clips_moved" in d for d in e["decisions"]), e["decisions"][:1])
check("mock truth: cross-engine agreement is 100%", res["cross_engine_agreement"] == {"claude|qwen": 1.0}, res["cross_engine_agreement"])
check("mock truth: markdown and paragraph written", (tmp / "truth" / "results.md").exists() and "cost about" in res["paragraph"])
d = eng(res, "claude")["decisions"][0]
check("mock truth: the decision step really ran on the injected scores (plan score present)",
      d.get("score_matched") is not None and d.get("used") is not None and isinstance(d.get("not_shown"), list), d)
check("mock truth: the job's saved scores.json was not touched", (JOB / "match" / "scores.json").read_bytes() == SAVED)

# ---------- mock: random is far worse ----------
p, res = run(["--engines", "claude,qwen", "--runs", "3", *truth_args, "--mock", "random", "--max-decisions", "0"], tmp / "random")
a = eng(res, "claude")["accuracy"]
check("mock random: accuracy far below the truth fake", a["argmax_in_truth"] is not None and a["argmax_in_truth"] < 0.6, a)
check("mock random: stability is low", eng(res, "claude")["stability"]["mean_abs_diff"] > 2, eng(res, "claude")["stability"])
check("mock random: some strong scores land on contradicted phrases", a["contradiction_hits"] > 0, a)

# ---------- mock: deterministic fake, stability 1.0 ----------
p, res = run(["--engines", "claude,qwen", "--runs", "3", *truth_args, "--mock", "steady", "--max-decisions", "0"], tmp / "steady")
e = eng(res, "claude")
check("mock steady: stability 1.0 and 0 difference", e["stability"] == {"best_agreement": 1.0, "mean_abs_diff": 0.0, "pairs": 3}, e["stability"])
check("mock steady: engines agree 100% (same fake)", res["cross_engine_agreement"]["claude|qwen"] == 1.0)

# ---------- mock: noisy fake is less stable than steady but still accurate ----------
p, res = run(["--engines", "claude", "--runs", "3", *truth_args, "--mock", "noisy", "--max-decisions", "0"], tmp / "noisy")
e = eng(res, "claude")
check("mock noisy: mean score difference between runs above 0", e["stability"]["mean_abs_diff"] > 0, e["stability"])

# ---------- a failing model call is recorded, the others carry on, no crash ----------
p, res = run(["--engines", "claude,qwen", "--runs", "2", *truth_args, "--mock", "truth", "--mock-fail", "qwen", "--max-decisions", "0"], tmp / "fail")
q, c = eng(res, "qwen"), eng(res, "claude")
check("failure: exits 0 and still prints RESULTS", p.returncode == 0 and "RESULTS: " in p.stdout, p.stderr[-400:])
check("failure: qwen failures recorded in plain English, no body", len(q["failures"]) == 2 and not q["runs"]
      and "out of credit" in q["failures"][0]["message"] and "402" not in q["failures"][0]["message"], q["failures"])
check("failure: claude unaffected", len(c["runs"]) == 2 and c["accuracy"]["argmax_in_truth"] == 1.0)
check("failure: the failed engine has no metrics but the table still prints", q["accuracy"] is None and "qwen" in (tmp / "fail" / "results.md").read_text(encoding="utf-8"))

# ---------- qwen_video goes through the real extract_videos (cache is kept between test runs) ----------
cache = Path(tempfile.gettempdir()) / "jami_compare_test_cache"
p, res = run(["--engines", "qwen_video", "--runs", "1", *truth_args, "--mock", "truth", "--max-decisions", "0"], cache)
e = eng(res, "qwen_video")
check("qwen_video: short shot videos made and the run scored", e["runs"] and e.get("video_notes", {}).get("video_bytes", 0) > 0
      and (cache / "videos" / "01.mp4").exists(), (e.get("video_notes"), p.stderr[-400:]))

# ---------- bad inputs never crash with a traceback ----------
p = subprocess.run([PY, str(HARNESS), "--job", str(tmp / "nope"), "--out", str(tmp / "bad"), "--mock"], capture_output=True, text=True, cwd=str(ROOT))
check("missing job: plain message, exit 1, no traceback", p.returncode == 1 and "Could not load the job" in p.stdout and "Traceback" not in p.stderr, p.stdout + p.stderr)
p, res = run(["--engines", "claude", "--runs", "1", "--truth", str(tmp / "missing.json"), "--mock", "truth", "--max-decisions", "0"], tmp / "notruth")
check("missing truth file: still runs, accuracy left out and said so", p.returncode == 0 and eng(res, "claude")["accuracy"] is None
      and any("truth" in n.lower() for n in res["notes"]), res and res["notes"])
p = subprocess.run([PY, str(HARNESS), "--job", str(JOB), "--out", str(tmp / "x"), "--engines", "gpt", "--mock"], capture_output=True, text=True, cwd=str(ROOT))
check("unknown engine is refused", p.returncode == 2, p.stdout)

# ---------- real mode without a key sends nothing (and does not crash) even with the flag ----------
p, res = run(["--engines", "qwen", "--runs", "1", "--send-footage-ok"], tmp / "nokey",
             {"OPENROUTER_API_KEY": "", "OPENROUTER_BASE_URL": "http://127.0.0.1:9/api/v1"})
check("flag but no key: engine skipped, nothing attempted", p.returncode == 0 and res
      and (eng(res, "qwen")["skipped"] or "") != "" and not eng(res, "qwen")["runs"], p.stdout[-400:] + p.stderr[-300:])

# ---------- the real-mode runs are sent at the same time, not one after another (each call can take minutes) ----------
import time  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))
import compare_match_engines as cme  # noqa: E402
from jami_tool import ai, match  # noqa: E402

JOB_A = ROOT / "out" / "engine-A-claude"
if (JOB_A / "match" / "frames").exists():
    jd = cme.load_job(str(JOB_A), str(ROOT / "samples" / "tour"))
    threads = set()

    def slow_fake(engine, frames, per_clip, phr, videos=None):
        time.sleep(0.5)
        threads.add(threading.get_ident())
        return [[[5] * len(phr) for _ in ts] for ts in per_clip], {"cost_usd": 0.01, "input_tokens": 1, "output_tokens": 1}

    saved = (match.ask_model, ai.has_openrouter_key)
    match.ask_model, ai.has_openrouter_key = slow_fake, lambda: True
    try:
        t0 = time.time()
        res3, good3 = cme.run_engine("qwen", jd, 3, True, False, tmp / "par")
        took = time.time() - t0
    finally:
        match.ask_model, ai.has_openrouter_key = saved
    check("parallel: 3 half-second calls finish in well under 1.5 s", took < 1.2, round(took, 2))
    check("parallel: calls ran on more than one thread", len(threads) >= 2, len(threads))
    check("parallel: every run recorded, in run order", [r["run"] for r in res3["runs"]] == [1, 2, 3] and len(good3) == 3, res3["runs"])

    def flaky(engine, frames, per_clip, phr, videos=None):
        if threading.current_thread().name.endswith("_1"):
            raise RuntimeError("boom")
        return slow_fake(engine, frames, per_clip, phr, videos)
    match.ask_model, ai.has_openrouter_key = flaky, lambda: True
    try:
        res4, good4 = cme.run_engine("qwen", jd, 3, True, False, tmp / "par2")
    finally:
        match.ask_model, ai.has_openrouter_key = saved
    check("parallel: one failed call is recorded and the others still count", len(res4["failures"]) + len(res4["runs"]) == 3
          and len(good4) == len(res4["runs"]) and all("boom" not in f["message"] for f in res4["failures"]), res4)
else:
    print("SKIP parallel checks: out/engine-A-claude has no saved stills on this computer")

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1)
print("ALL PASS")
