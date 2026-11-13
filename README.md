# Video Maker

Turns a real estate broker's phone clips (and an optional voice-over) into a finished video with burned-in captions and
ready-to-paste text:
- **Short vertical video** (under 60 s) for TikTok, Instagram Reels, Facebook Reels and YouTube Shorts, with a caption for each.
- **Horizontal YouTube video** (1920x1080, up to 15 minutes) with titles, a description and captions.
- **Shorts from a long video:** 1 to 5 vertical Shorts cut from one long talking video, plus its YouTube title, description and chapters.

The client's own one-page guide is [`docs/JAMI-QUICKSTART.md`](docs/JAMI-QUICKSTART.md).
She reviews everything and posts it herself: **nothing posts automatically**. Built as a BUS 475 (Coe College) class project
for a real client.

**Windows 10/11 only.** Python 3.11, ffmpeg, a small website (FastAPI), Whisper for speech, Claude for the writing.
The repository is **private** because `prompts/examples.md` holds the client's real writing.

## Install it (about 20 minutes, mostly downloading)

**Easiest: one file.** Send the person `Get Video Maker.bat`. They save it to the Desktop and double-click it. It installs Git,
signs them in to GitHub (their own browser), downloads this project, installs everything, checks itself and puts a
**Video Maker** icon on the Desktop. Their GitHub account must be invited to this repository first.

**Already have the folder?** Double-click `Install Video Maker.bat`. Safe to run again.

**Using an AI assistant (Claude, ChatGPT, Codex...)?** Give it this folder (or this repository) and the text in
[`docs/ASK-YOUR-AI.md`](docs/ASK-YOUR-AI.md). It reads [`AGENTS.md`](AGENTS.md), which tells it exactly what to run and what
only you can do (sign in to GitHub, paste your own Claude key, choose a password).

Three things only the person can do: **sign in to GitHub**, **put their own Claude API key in `.env`** (console.anthropic.com,
billed per use, about 5 to 10 cents a video; without a key it still makes videos with plainer titles), **choose a website password**.

## Use it

| Double-click | What it does |
|---|---|
| `Start Video Maker.bat` | Runs on this computer only and opens the browser. |
| `Start Website.bat` | Also makes a public link for a phone. Restarts itself if it drops. |
| `Update Video Maker.bat` | Gets the latest version. Settings, accounts and videos are kept. |

No website needed: `venv\Scripts\python -m jami_tool.pipeline <folder of clips and a voice-over>` makes a video from a folder.

## Check it

```
venv\Scripts\python check_setup.py        # what is fine, what is missing, the one command that fixes it
venv\Scripts\python tests\run_all.py      # every unit test (about 2 minutes, no AI calls)
venv\Scripts\python tests\e2e_site.py     # the whole website in a real browser (12 to 15 minutes, run alone)
```

## Where to read next

| You want to... | Read |
|---|---|
| Understand how it works and where things are | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) |
| Have an AI install or explain it | [`docs/ASK-YOUR-AI.md`](docs/ASK-YOUR-AI.md), [`AGENTS.md`](AGENTS.md) |
| Install on another computer by hand | [`docs/INSTALL.md`](docs/INSTALL.md) |
| Run it day to day, fix common problems | [`docs/HANDOVER.md`](docs/HANDOVER.md) |
| Show it to someone | [`docs/DEMO-DAY.md`](docs/DEMO-DAY.md), [`docs/JAMI-QUICKSTART.md`](docs/JAMI-QUICKSTART.md) (plain words, for the client) |
| See what the client asked for | [`docs/BRIEF.md`](docs/BRIEF.md) |
| Everything else (settings, report fields, endpoints, long video mode) | [`docs/REFERENCE.md`](docs/REFERENCE.md) |

## Rules the project keeps

Her style is **raw**: no transitions, zooms or effects. Nothing posts by itself. Her footage and words go to no outside AI
service without her approval. Everything she sees is plain English. Property copy describes the place, never who it suits.
Never commit `.env`, `users.json`, `secret.key`, `yt/`, videos or `out/`.

## Team

Joshua Mitchell and Braylon Lepa.
