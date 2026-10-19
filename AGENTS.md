# Video Maker: instructions for AI assistants (Claude, ChatGPT, Codex, any other)

This repository is a tool that turns a real estate broker's phone clips into captioned vertical short videos.
You may be running on the developer's laptop, or on the **client's own computer** helping her install or fix it.
If the person you are helping is not a developer, use plain words and do the steps for them where you can.

## Read this first

1. **What this is and how it works:** `docs/ARCHITECTURE.md` (a 10-minute read: the three modes, the pipeline steps, where
   every file lives, what is stored where, how to test a change). Read it before changing code or explaining the project.
2. **What you can and cannot do:** if you are a chat assistant with no access to the computer, you cannot run anything. Give the
   person the exact steps below one at a time, in plain words, and ask them to tell you what each one printed. If you are an agent
   with a shell on their computer, run the steps yourself and only hand over the three things listed under "What only the person
   can do".
3. **Rules that never bend** are at the bottom ("If you change code"): her raw style, nothing posts by itself, her footage stays
   on this computer, plain English for her, never print `.env`.
4. **If you are asked to understand the project** (not install it): `docs/ARCHITECTURE.md`, then `docs/BRIEF.md` (what the client
   asked for), then `docs/REFERENCE.md` (the long reference, partly older notes).

## Installing on a new Windows computer

Everything is scripted. Do not install pieces by hand unless a script fails.

1. If the project folder is not on this computer yet: have them double-click **`Get Video Maker.bat`**
   (it installs Git and the GitHub tool, signs them in to GitHub in their browser, downloads the project to
   `%USERPROFILE%\VideoMaker` and runs the installer). If you already have a shell in an empty folder and
   they are signed in to GitHub: `gh repo clone zaidbudhwani/jami-video-tool VideoMaker`.
2. In the project folder run the installer:
   `powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1`
   Add `-Unattended` if you are running it yourself: it then asks no questions and opens no windows.
   It is safe to run again and never overwrites `.env`, accounts or videos.
3. Check the result: `venv\Scripts\python check_setup.py` (add `--api` to test the Claude key with one tiny call).
   Every line says what is fine, what is missing, and the one command that fixes it. Fix the FAIL lines.
4. Prove it works by making a real video, not just by the checker passing:
   `venv\Scripts\python -m jami_tool.pipeline <a folder with one or two of her clips> --job-id install-proof`
   then confirm `out\install-proof\final.mp4` exists.

### What only the person can do (never do these for them)

- **Sign in to GitHub** (their browser, their account).
- **Put the Claude API key in `.env`.** Open the file in Notepad for them
  (`notepad .env`) and tell them which line. Never ask them to paste a key into the chat, never read `.env`
  back to them, never print its contents. To check a key is set without seeing it, use `check_setup.py --api`.
- **Choose their website password.** Run `venv\Scripts\python manage_users.py add NAME --admin`; it asks for
  the password with hidden typing. On this computer they can also use **Forgot password?** on the login page.

A Claude or ChatGPT subscription does not include API access. The key comes from console.anthropic.com
(API Keys > Create Key, with a workspace selected) and is billed per use, roughly 5 to 10 cents a video.
Without a key the tool still makes videos, with plainer titles and no clip matching.

## Starting it

- `Start Video Maker.bat`: this computer only, opens the browser at http://localhost:8000.
- `Start Website.bat`: also gives a public `.trycloudflare.com` link for her phone. It restarts the website and the tunnel by itself after a crash or Wi-Fi drop (new link each tunnel restart) and logs to `out\server.log`.
- `Schedule Backup.bat`: weekly Windows backup task for `maintain.py backup` (type 2 to remove it).
- `Install Autostart.bat`: start the website when Windows starts (for a spare computer that stays on).
- `Update Video Maker.bat`: `git pull` and re-run the installer. Settings, accounts and videos are kept.

## When something is wrong

1. `venv\Scripts\python check_setup.py` first.
2. A video failed: the website shows a plain message; the technical detail is the last line of
   `out\failures.jsonl`, and the full log is `out\<job id>.log`.
3. Read `docs/HANDOVER.md` (running it day to day) and `docs/INSTALL.md` (install details and what is untested).

Known sharp edges:
- Install packages only with `pip install --no-deps -r requirements.lock.txt` then
  `pip install --no-deps -r requirements-nodeps.txt`. Letting pip resolve dependencies pulls in
  `opencv-python`, which breaks the `opencv-contrib-python` that mediapipe needs.
- Do not `pip install deepfilternet`: it downgrades numpy. Noise removal uses `assets\tools\deep-filter.exe`.
- ffmpeg from winget is not on PATH until a new window opens; `jami_tool/config.py` finds it anyway.
- Windows only. The launchers and the noise remover are Windows builds.

## If you change code

- Test for real before saying it works. Unit tests: `venv\Scripts\python tests\test_<name>.py` for `engine`, `content`, `ops`,
  `backend_a`, `backend_b`, `fixer`, `yt_report`, `highlights`, `longform`, `longvideo_web` (plain scripts, PASS/FAIL lines, no Claude calls). Browser tests:
  `venv\Scripts\python tests\e2e_site.py` (3 minutes; starts its own copy of the site with throwaway data on port 8011, or on
  `E2E_PORT`; `E2E_ONLY=<part>` runs one `tests/e2e_part_<part>.py`; `--full` adds the tour and the talking video; `--ai` tests
  the Claude features with the real key, about 5 cents; `--show` shows the browser). Test your own changes on your own port.
- Settings, `report.json` and `copy.json` fields and the website endpoints are listed in docs/REFERENCE.md. Update them when you change them.
- **Long video mode** (setting `highlights` 1 to 5, ONE long talking video of over 75 s): `jami_tool/highlights.py` picks and cuts the moments,
  `jami_tool/longform.py` writes the YouTube post (`longform.json`) and `long.srt`, `pipeline.long_video` runs it. Details, file shapes and
  routes are in docs/REFERENCE.md ("Long video mode"). Only transcript text may go to Claude in this mode: never a picture, a video piece or a file name.
  The long video itself is never re-rendered. Every AI step has a no-AI fallback.
- **Footage rule (hold set 9 Oct 2026, eased 19 Oct 2026):** the client approved still pictures and her words going to **Claude**
  (answer relayed by Zaid). Nothing of hers goes to any other outside service (OpenRouter/Qwen, any new vendor) without a fresh
  yes; long video mode still sends only transcript text. Test AI paths with fake clients or synthetic text where you can; a real
  Claude run on her clips is allowed but costs a few cents, so do it on purpose and not in a loop. Never run
  `tests/e2e_site.py --ai` unless Zaid asks. A client's listing footage (not her own) still gets the "keep my pictures private" box.
- Everything Jami sees is plain English: no file paths, no code words, no blame. Her files are named only as she named them.
- Copy about a property or a place describes the place, never who it suits (Fair Housing: no "family-friendly", "safe area", "perfect for").
- Nothing posts automatically and the tool never emails or texts anyone. No posting APIs, no social logins.
- Docs: docs/REFERENCE.md (everything), docs/HANDOVER.md (running it), docs/INSTALL.md (a new computer), docs/JAMI-QUICKSTART.md (for Jami, plain words),
  docs/DEMO-DAY.md (showing the half-finished product), docs/SETUP_YOUTUBE.md (the class report).
- Never add AI-generated footage, voice or images; re-check YouTube/TikTok/Meta AI-label rules first.
- Her style is raw: no transitions, zooms or effects. Problems should be fixed where possible and otherwise
  shown as a plain warning; a warning must never stop a video.
- Never commit `.env`, `users.json`, `secret.key`, `yt/`, videos or anything in `out/`. The repository must
  stay private: `prompts/examples.md` holds the client's real writing.
- Every password field gets the hold-to-peek eye button (see `web/login.html`).
