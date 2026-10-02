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

## Feedback

Under every finished video there's a "Not quite right?" panel: caption size and height,
captions off, word fixes (e.g. "Jamie" -> "Jami"), cut more / fewer pauses, fill vs whole frame,
music volume, and a comments box. "Remake video" re-renders with the changes (reuses the
transcript, so it's quicker). "Use these settings for all my future videos" saves them to
`prefs.json`. Every piece of feedback is logged to `out/feedback.jsonl` for the team.
