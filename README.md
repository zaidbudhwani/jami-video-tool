# Jami Video Tool

BUS 475 project. Turns Jami Gordon's raw phone clips and voice-overs into finished YouTube Shorts.

Group: Zaid, Joshua, Braylon

---

## Before you start Claude Code

Three things must be in place or the tool produces garbage.

**1. Her clips**
Download her Google Drive folders. Put one test set in `samples/`. Rename the clips `01.mp4`, `02.mp4`, `03.mp4` in the order they should play. Put the voice-over file in the same folder as `voice.m4a` or `voice.mp3`.

**2. Her voice examples**
Fill in `prompts/examples.md` with 10 to 15 real things she wrote. Captions, video titles, texts, emails. Do not write these yourself. The whole point is matching her, not us.

**3. Her disclosure line**
Put her brokerage disclosure in `prompts/disclosure.txt`. Ask her for the exact wording Pinnacle requires.

Without these three, stop. Do not start building.

---

## Setup

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install --no-deps -r requirements-nodeps.txt   # scenedetect: its opencv-python would break mediapipe's cv2
```

You also need ffmpeg installed on your machine.

Mac: `brew install ffmpeg`
Windows: download from ffmpeg.org and add it to PATH
Linux: `sudo apt install ffmpeg`

Check it works:
```bash
ffmpeg -version
```

---

## API key

```bash
cp .env.example .env
```

Put the Anthropic API key in `.env`. Never commit this file.

---

## Starting Claude Code

From the project folder:

```bash
claude
```

Then paste the contents of `BRIEF.md` as your first message.

It will send back a plan. Read it. Push back on anything that does not match the brief. Only say continue when you agree.

---

## Rules while building

Build one piece at a time. After each piece, run it on the real files in `samples/` and look at the output yourself. Do not let it build three things at once.

Order: transcribe, assemble, trim silence, captions, music, writer, pipeline. Web page last.

If something breaks, give Claude Code the actual error text, not a description of it.

Commit after every working piece. Never commit videos or `.env`.

---

## Folder layout

```
jami-video-tool/
  BRIEF.md              the spec you give Claude Code
  prompts/
    examples.md         her real writing, for voice matching
    disclosure.txt      brokerage disclosure line
  samples/              her test clips and voice file
  assets/music/         royalty-free tracks only
  out/                  generated files, one folder per job
  .env                  API key, never committed
```

---

## Music warning

Only royalty-free tracks in `assets/music/`. Copyrighted music gets YouTube videos muted or struck, and this is her real channel. Use the YouTube Audio Library. Ask her what she uses now before adding anything.

---

## Who owns what

Zaid: client contact, prompts, AI output quality, weekly updates with Dr. Chen
Joshua: video pipeline, ffmpeg, joining clips, audio sync, captions
Braylon: transcription, interface, calendar, metrics

Everyone watches all her videos first.

---

## What we measure

Time her editing one video by hand before the tool exists. Write the number down. That is the comparison for the final presentation.

Then track: hours per video before and after, videos posted per week, titles and captions she used unchanged, and her direct quotes.

---

## Running the tool

Windows setup (already done on Zaid's machine):

```
winget install Gyan.FFmpeg
winget install Python.Python.3.11
py -3.11 -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\pip install --no-deps -r requirements-nodeps.txt
```

Make a video (folder = `01.mp4`, `02.mp4`... + one voice file):

```
venv\Scripts\python -m jami_tool.pipeline samples\tour
```

Result: `out/<job_id>/final.mp4`, `copy.json` (titles, hook, description, CTA), `report.json`,
and every intermediate file (`words.json`, `voice_trimmed.wav`, `normalized/`, `captions.ass`...).

Flags: `--no-music`, `--no-writer`. Music is used automatically if a track is in `assets/music/`.

Code lives in `jami_tool/`: transcribe, silence, assemble, captions, music, writer, pipeline.

Voice-over mode skips dead footage at the start of a clip (camera still swinging up from the
floor, black frames) using camera-motion and brightness checks plus PySceneDetect (`deadstart.py`).
It is conservative: at most 3s or a quarter of a clip, nothing when unsure. Each skip is printed, and
recorded as `skipped_start` in `timeline.json` and `report.json`. Without PySceneDetect installed
(`requirements-nodeps.txt`) videos are still made, the clip starts just aren't checked. Turn it off with the
"Keep the start of each clip" button (setting `skip_dead_start`). Check one clip:
`venv\Scripts\python -m jami_tool.deadstart samples\03.mp4`.

## Upload page

Double-click **Start Video Maker.bat**. A browser opens at http://localhost:8000.
Drop in the clips + voice-over, fix the order with the arrows, click **Make my video**.
Leave the black window open while it works. Close it when done.

## Titles without an API key

No key in `.env`? Every video still gets `copy.json`: titles, hook, description and CTA pulled
from her own sentences, plus the disclosure and Fair Housing / hype warnings. It also saves
`ai_prompt.txt`: paste it into the free claude.ai chat for polished AI options (the page has a
"Copy prompt" button). Add a key later and the tool writes the AI version automatically.

## Sharing it as a website (Jami uses it from anywhere)

The tool keeps running on this computer. Cloudflare gives it a public link, so her uploads
and all the processing stay here. Free, no account needed.

1. Open `.env` in Notepad and set `APP_PASSWORD=` to a password you choose. Save.
2. Double-click **Start Website.bat**.
3. Find the line ending in `.trycloudflare.com`. That's the link. Send it to Jami with the password.
4. Keep the window open and the computer awake and online while she uses it.

The link changes every time you restart. For a permanent address you need a free Cloudflare
account plus a domain (a "named tunnel").

## Talking-to-camera videos (no voice-over)

Upload clips without an audio file and the tool uses the clips' own sound: it transcribes
what she says, cuts the pauses out of picture and sound together, and adds captions.
Square or landscape clips are shown whole with black above and below so her face isn't cropped.
Anything over 60 seconds is split into Part 1, Part 2... at natural pauses. Every file is
vertical 1080x1920 and under 60s, so the same file posts to TikTok, Instagram Reels and YouTube Shorts.

## Removing background noise (optional, off by default)

Tick "Remove background noise (wind, fans, traffic)" before **Make my video**, or use the
"Remove background noise" button under a finished video (setting `denoise`). It works for
voice-overs and for talking-to-camera clips. Her voice is kept natural: the background is turned
down by at most 24 dB, never gated to dead silence. Timing is untouched, so captions stay lined up.

It uses DeepFilterNet's standalone program, which is not in git (27 MB). Download it once:

https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-pc-windows-msvc.exe

and put it in `assets/tools/` (any name starting with `deep-filter` works; on Windows it must end in `.exe`). Mac and Linux
builds are on the same release page (https://github.com/Rikorose/DeepFilterNet/releases/tag/v0.5.6);
on those run `chmod +x` on the file. Do NOT `pip install deepfilternet`: it downgrades numpy and
breaks Whisper and MediaPipe. If the program is missing the video is still made with its original
sound and a one-line heads-up. Files kept in `out/<job_id>/`: `voice_clean.wav` (voice-over mode) or
`clip_sound.wav` + `clip_sound_clean.wav` (talking mode); `report.json` has `"denoised": true/false`.

## Feedback

Under every finished video there's a "Not quite right?" panel: caption size and height,
captions off, word fixes (e.g. "Jamie" -> "Jami"), cut more / fewer pauses, fill vs whole frame,
music volume, and a comments box. "Remake video" re-renders with the changes (reuses the
transcript, so it's quicker). "Use these settings for all my future videos" saves them to
`prefs.json`. Every piece of feedback is logged to `out/feedback.jsonl` for the team.

## Accounts, typed feedback, always-on hosting

**Accounts.** On the shared link everyone signs in with their own username and password and gets their own
videos and saved caption/pause/music choices. Add people: `venv\Scripts\python manage_users.py add jami`
(add `--admin` for yourself), or from the **Admin** page. The old `APP_PASSWORD` becomes the login for user `jami`.
Running on your own computer with Start Video Maker.bat also asks for the sign-in once any account exists.

**Typed feedback is applied.** Whatever someone types in "Anything else?" is read by Claude, turned into the matching
settings (caption size/position, pauses, music, framing, word fixes...) and the video is remade. Anything no setting can
do ("put clip 2 first") is kept as an open item on `/admin` (Copy open requests -> paste into a Claude session to have
the code changed). Without an API key a basic keyword reader handles the common asks.

**Always-on.** The `Dockerfile` packages the site for any small cloud server (about 4 GB RAM, 2 CPUs, a disk
mounted at `/data`). Set environment variables `ADMIN_USER`, `ADMIN_PASSWORD`, `ANTHROPIC_API_KEY` (and
`ANTHROPIC_WORKSPACE_ID` if needed). The host gives a permanent https address; a domain is optional.

## Clip matching (Claude vision)

Voice-over mode, on by default (`match_clips`). Claude looks at a few still frames from the start of
each clip and at the phrases of her voice-over, and the tool times each cut so the footage matches what
she is saying. About 8 cents and a minute for an 11-clip tour; remakes reuse the scores for free. It
only replaces the even split when clearly better, and with no API key or any error the even split is used.

When a clip plainly belongs at another moment (`auto_order`, on by default) it is moved there: the tool
tries each strongly matched clip in every position, one clip at a time, and keeps a move only if the
whole plan grades at least 5% better. Anything it doesn't move but still looks out of place gets a
plain "heads up" on the page. Claude's scores wobble a point or two from run to run; judging moves by
the whole plan instead of one frame's score is what keeps the result the same between runs.

`match_twice` (off by default; "Double-check the clip matching" on the website) has Claude score the
clips twice at the same time and averages the two. It doubles the matching cost (about 8 cents more on
a long tour) and is only worth it if a video keeps coming out differently between remakes.
NOTE: this sends still frames of her footage to Anthropic (the original brief said transcript only).
Zaid decided on 2 Oct 2026 to have it on by default. Filenames are never sent.

Disclosure: optional since Jami's 2 Oct 2026 email ("mostly on print material"). Fill in
`prompts/disclosure.txt` to have a line added to every description.

## Errors and help

Error messages on the website are plain English: no folder paths, and files are named the way
she uploaded them ("Clip 2 (Kitchen.mov)"). The technical detail goes to `out/failures.jsonl`
for the team. After a failed upload her clips, their order and the voice-over stay in the list.
Set `HELP_CONTACT=` in `.env` (for example `Text Zaid at ...`) to show "Need help? ..." under errors.
"Use these settings for all my future videos" starts unticked, so a one-off tweak stays one-off.

## Keeping it healthy (for the team)

- **Disk space.** Every video keeps about 330 MB, 80% of it working files nobody needs afterwards.
  `venv\Scripts\python maintain.py usage` shows where the space went. `maintain.py slim --yes` drops the
  working files of videos older than 7 days (finished videos, titles and remake data stay). `maintain.py clean --days 90 --yes`
  deletes whole old videos and their uploads. Without `--yes` they only show what they would do.
- **Backups.** `venv\Scripts\python maintain.py backup` zips the accounts, saved settings, titles and history
  to `Documents\jami-backups` (newest 8 kept). It leaves out `.env` and the session key; add `--with-videos` for the finished videos.
- **Same versions everywhere.** `requirements.lock.txt` is exactly what is installed and tested now. To rebuild on another computer:
  `pip install -r requirements.lock.txt` then `pip install --no-deps -r requirements-nodeps.txt`.
- **Uploads** go up in small pieces (8 MB), so they stay under Cloudflare's 100 MB request limit, survive a dropped connection and
  resume where they stopped. The server also checks file types and the voice-over length before any video work starts.
  iPhone Voice Memos (.m4a, .qta), WhatsApp/Android voice notes (.opus, .ogg, .amr) and .3gp/.webm/.mkv/.avi clips are accepted.
- **Sleep.** While the site is running, the computer is asked not to go to sleep (closing the lid still does: keep the lid open, or set Windows' lid action to *Do nothing*; `check_setup.py` warns about it).
- **Restarts and logs.** `Start Website.bat` starts the website and the tunnel again by itself after a crash or a Wi-Fi drop (the tunnel then gets a new link, shown in the window and in `current-link.txt`), writes the website's messages to `out\server.log`, and stops leftover video jobs when it starts. `Schedule Backup.bat` makes a weekly backup.
- **If the site restarts during a video,** Jami sees "The Video Maker was restarted" with a Make it again button that reuses her saved files.

## Testing the website (Playwright)

`venv\Scripts\python tests\e2e_site.py` drives a real browser through the whole site the way
Jami would: sign in, upload the recipe sample, wait for the video, remake it with bigger captions,
open My videos, then upload a broken clip. About 3 minutes, 30 checks, screenshots in `tests/shots/`.
Add `--full` to also make her 11-clip house tour and her 150s talking-to-camera video (about 10 more minutes).
Add `--ai` to test the Claude features instead (clip matching, reordering, AI titles): uses the real key, about 5 cents.
It starts its own copy of the site on port 8011 with a throwaway data folder and test account, so
real accounts and videos are never touched, and it blanks the API key so it costs nothing.
Add `--show` to watch the browser. Run it after any change to `web/`.

## More guides
- **[JAMI-QUICKSTART.md](JAMI-QUICKSTART.md):** the one-page "how to make a video" for Jami.
- **[HANDOVER.md](HANDOVER.md):** start/stop, accounts, keys, backups, what to do when it breaks, open decisions.
- `venv\Scripts\python check_setup.py` checks that a computer is ready; `maintain.py` handles disk space and backups; `tunnel.py` shows the new link.

## YouTube report (class metrics)

`venv\Scripts\python -m jami_tool.yt_report --demo` writes `out\youtube_report\demo.html` with made-up
numbers to show the layout: Shorts vs long-form totals, before vs with the tool, videos per week against
her goal, every video, and how many of the tool's titles she posted unchanged. Real data is read-only and
needs one-time Google setup plus Jami's approval: see `SETUP_YOUTUBE.md`. Not yet run against Google;
`tests\test_yt_report.py` checks the parsing and maths offline.

## Installing on another computer

Double-click **Install Video Maker.bat** on a Windows 10/11 computer: it installs Python, ffmpeg, the
packages at the tested versions and the model files, makes the settings file and a sign-in, then runs
`check_setup.py`. Safe to run again. Step-by-step guide, requirements and what has and hasn't been
tested: `INSTALL.md`.

## Rule: no AI-generated media
Never add AI-generated footage, voice or images to this tool; her videos are her real clips and her real voice. Before any change that could, re-check the YouTube, TikTok and Meta AI-label rules first.
