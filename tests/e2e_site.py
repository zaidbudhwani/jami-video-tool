"""End-to-end test of the website in a real browser (Playwright).

    venv\\Scripts\\python tests\\e2e_site.py            (add --show to watch the browser)

It starts its OWN copy of the site on port 8011 with a throwaway data folder and a throwaway
test account, so real accounts, videos and saved settings are never touched. The AI key is
blanked for the run, so it costs nothing (titles come from the no-AI fallback).

What it does, the way Jami would: sign in (and hold the peek eye), upload the real recipe clips
plus voice-over, wait for the video, check the result page, ask for bigger captions and remake,
open My videos, then upload a broken clip and check the error is readable and nothing is lost.
"""
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8011
BASE = f"http://localhost:{PORT}"
SAMPLE = ROOT / "samples" / "recipe"
SHOTS = ROOT / "tests" / "shots"
MAKE_TIMEOUT = 8 * 60 * 1000   # a video takes 1-4 minutes on this laptop

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{'  - ' + str(detail) if detail else ''}", flush=True)


def start_server(data):
    env = {**os.environ, "JAMI_DATA_DIR": str(data), "JAMI_HOSTED": "1",   # hosted = login required, like the public link
           "ADMIN_USER": "tester", "ADMIN_PASSWORD": PASSWORD, "ANTHROPIC_API_KEY": "", "APP_PASSWORD": ""}
    log = open(data / "server.log", "w", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "web.app:app", "--port", str(PORT)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            if urllib.request.urlopen(f"{BASE}/healthz", timeout=2).status == 200:
                return proc
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise SystemExit("Test server didn't start. See " + str(data / "server.log"))


def wait_for_video(page):
    """Wait for the result (or the error card) and say which one showed."""
    page.wait_for_function("""() => !document.getElementById('done').classList.contains('hidden')
                                 || !document.getElementById('failed').classList.contains('hidden')""",
                           timeout=MAKE_TIMEOUT)
    return page.locator("#done").is_visible()


def run(page):
    # ---- 1. sign in ----
    print("1. Sign in", flush=True)
    page.goto(BASE)
    check("signed-out visitor is sent to the login page", "/login" in page.url, page.url)
    page.fill("#u", "tester")
    page.fill("#p", PASSWORD)
    eye = page.locator('.peek[data-for="p"]')
    box = eye.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    shown = page.get_attribute("#p", "type")
    page.screenshot(path=SHOTS / "1-login-peek-held.png")
    page.mouse.up()
    check("peek eye shows the password only while held", shown == "text" and page.get_attribute("#p", "type") == "password",
          f"held={shown}, released={page.get_attribute('#p', 'type')}")
    page.click("#b")
    page.wait_for_url(BASE + "/")
    check("signed in and on the upload page", page.locator("#drop").is_visible())

    # ---- 2. upload real clips + voice-over ----
    print("2. Upload the recipe clips and voice-over", flush=True)
    files = sorted(SAMPLE.glob("*.mp4")) + [SAMPLE / "voice.m4a"]
    page.set_input_files("#files", [str(f) for f in files])
    expect(page.locator("#clips li.clip")).to_have_count(3)
    check("3 clips listed in order", page.locator("#clips li.clip span").all_inner_texts() == ["01.mp4", "02.mp4", "03.mp4"])
    check("voice-over recognised", "voice.m4a" in page.locator("#voice").inner_text())
    check("'remember for all future videos' starts unticked", not page.is_checked("#remember"))
    page.screenshot(path=SHOTS / "2-files-chosen.png")
    page.click("#go")
    t0 = time.time()
    made = wait_for_video(page)
    check("video was made", made, "" if made else page.locator("#failMsg").inner_text())
    if not made:
        return
    print(f"   (took {time.time() - t0:.0f}s)", flush=True)

    # ---- 3. the result page ----
    print("3. Result page", flush=True)
    video = page.locator("#players video").first
    page.wait_for_function("document.querySelector('#players video').readyState >= 1", timeout=30000)
    dur = page.evaluate("document.querySelector('#players video').duration")
    check("video plays and is under 60 seconds", 5 < dur < 60, f"{dur:.1f}s")
    w, h = page.evaluate("[document.querySelector('#players video').videoWidth, document.querySelector('#players video').videoHeight]")
    check("video is vertical 1080x1920", (w, h) == (1080, 1920), f"{w}x{h}")
    check("'Your video is ready' heading", page.locator(".ready-bar h2").inner_text() == "Your video is ready")
    check("titles are shown", page.locator("#copy .field.title").count() == 3)
    check("captions for 4 platforms", page.locator("#platforms .field").count() == 4)
    dl = page.locator("#players a[download]").first.get_attribute("href")
    resp = page.request.get(BASE + dl)
    check("download link returns an MP4", resp.ok and resp.headers.get("content-type") == "video/mp4" and len(resp.body()) > 100_000,
          f"{len(resp.body()) / 1e6:.1f} MB")
    page.screenshot(path=SHOTS / "3-result.png", full_page=True)

    # ---- 4. feedback -> remake ----
    print("4. Feedback: bigger captions, remake", flush=True)
    first_job = page.evaluate("jobId")
    size_before = page.evaluate("cur.caption_size")
    page.click('.opt[data-k="size"][data-v="1"]')
    check("change is summarised before remaking", "bigger captions" in page.locator("#summary").inner_text())
    page.click("#remake")
    page.wait_for_function("() => !document.getElementById('working').classList.contains('hidden')", timeout=15000)
    remade = wait_for_video(page)
    check("remake finished", remade, "" if remade else page.locator("#failMsg").inner_text())
    if remade:
        check("captions are bigger in the new version", page.evaluate("cur.caption_size") > size_before,
              f"{size_before} -> {page.evaluate('cur.caption_size')}")
        check("it is a new version, not the same video", page.evaluate("jobId") != first_job)
        check("'Version 2' label", "Version 2" in page.locator("#versionTag").inner_text())
        page.screenshot(path=SHOTS / "4-remade.png", full_page=True)

    # ---- 5. My videos ----
    print("5. My videos dashboard", flush=True)
    page.goto(BASE + "/videos")
    page.wait_for_selector(".row")
    check("dashboard lists both versions", page.locator(".row").count() == 2, page.locator(".row").count())
    check("stats count 2 videos", page.locator("#sTotal").inner_text() == "2")
    check("version chips shown", "Version 2 of 2" in page.locator(".list").inner_text())
    page.wait_for_function("[...document.querySelectorAll('img.thumb')].every(i => i.complete && i.naturalWidth > 0)", timeout=30000)
    check("thumbnails load", True)
    page.screenshot(path=SHOTS / "5-my-videos.png", full_page=True)
    page.locator(".row a.btn", has_text="Open").first.click()
    page.wait_for_function("() => !document.getElementById('done').classList.contains('hidden')", timeout=20000)
    check("'Open' brings the video back", page.locator("#players video").count() == 1)

    # ---- 6. a broken clip: readable error, nothing lost ----
    print("6. Broken clip", flush=True)
    broken = Path(tempfile.mkdtemp()) / "Kitchen walk-through.mp4"
    broken.write_bytes((SAMPLE / "03.mp4").read_bytes()[:200_000])
    page.goto(BASE)
    page.set_input_files("#files", [str(SAMPLE / "03.mp4"), str(broken)])
    expect(page.locator("#clips li.clip")).to_have_count(2)
    asked = []
    page.once("dialog", lambda d: (asked.append(d.message), d.accept()))   # "no voice-over, use the clips' sound?"
    page.click("#go")
    check("asks before making a video with no voice-over", asked and "voice-over" in asked[0], asked[0][:60] if asked else "no question shown")
    made = wait_for_video(page)
    msg = page.locator("#failMsg").inner_text() if not made else ""
    check("broken clip is reported, not turned into a bad video", not made)
    check("error names her file, with no folder paths", "Kitchen walk-through.mp4" in msg and "C:\\" not in msg
          and "Users" not in msg and "Traceback" not in msg, msg.replace("\n", " | "))
    page.wait_for_timeout(500)   # let the card finish fading in
    page.screenshot(path=SHOTS / "6-error.png")
    page.click("#retry")
    check("her clips are still in the list after the error", page.locator("#clips li.clip").count() == 2)

    # ---- 7. someone else can't see her videos ----
    print("7. Privacy", flush=True)
    anon = page.context.browser.new_context()
    r = anon.request.get(f"{BASE}/api/jobs/{first_job}")
    check("signed-out request for her video is refused", r.status == 401, r.status)
    anon.close()


def main():
    global PASSWORD
    PASSWORD = secrets.token_urlsafe(12)          # throwaway, only ever lives in this run
    data = Path(tempfile.mkdtemp(prefix="jami-e2e-"))
    SHOTS.mkdir(parents=True, exist_ok=True)
    server = start_server(data)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless="--show" not in sys.argv)
            page = browser.new_context(viewport={"width": 430, "height": 900}).new_page()   # phone-sized, like hers
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            try:
                run(page)
            except Exception as e:   # a step that times out is a failed check, not a crash of the test run
                check("test ran to the end", False, f"{type(e).__name__}: {str(e).splitlines()[0][:200]}")
                page.screenshot(path=SHOTS / "crash.png", full_page=True)
            check("no JavaScript errors on any page", not errors, "; ".join(errors[:3]))
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        shutil.rmtree(data, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed. Screenshots: {SHOTS}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
