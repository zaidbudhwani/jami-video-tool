# Handover: running and fixing the Video Maker

For whoever looks after this next (a teammate, or a successor after the class). Plain steps, no guesswork.

## What it is
A website that turns Jami Gordon's phone clips (plus an optional voice-over) into vertical videos for YouTube Shorts, TikTok, Instagram
and Facebook Reels, with captions, titles and a caption for each platform. It runs on **one Windows computer** (Zaid's laptop). Her
videos, accounts and settings live in this folder. Nothing posts automatically.

## Start it, stop it
| I want to | Do this |
|---|---|
| Let Jami use it from her phone | Double-click **Start Website.bat**. Leave the window open and the computer on. The new link is shown in a banner, saved in `current-link.txt` and copied to the clipboard. A free tunnel gets a **new link every start**. |
| Use it only on this computer | Double-click **Start Video Maker.bat** (no sign-in needed here). |
| Stop it | Close the windows. |
| Start it by itself after a reboot | Double-click **Install Autostart.bat**. Only useful with a link that never changes (see below). **Remove Autostart.bat** undoes it. |

`Start Website.bat` first stops any older copy of the site, so a restart always runs the newest code.

## Check it is healthy
```
venv\Scripts\python check_setup.py          # everything installed? what to fix?
venv\Scripts\python check_setup.py --api    # also tests the Claude key with one tiny call
```

## Accounts
- Add or reset someone: `venv\Scripts\python manage_users.py add NAME` (add `--admin` for an admin), `passwd NAME`, `remove NAME`, `list`.
- Forgot your password **on this computer**: the login page has a *Forgot password?* button that only works here. Over the internet there
  is no reset: ask an admin. Changing a password signs that person out everywhere.
- The `/admin` page lists open feedback and failed videos.

## Secrets (the `.env` file, never in git, never in a chat or email)
- `ANTHROPIC_API_KEY`: the Claude key. **To rotate it:** console.anthropic.com → API Keys → Create Key (pick a workspace) → paste it in `.env`
  → check with `check_setup.py --api` → delete the old key. Do this if a key was ever pasted anywhere.
- `ANTHROPIC_WORKSPACE_ID`: only if the key says "not scoped to a workspace."
- `CLAUDE_MODEL`: the model name. When Anthropic retires a model, set this to the new one and run `check_setup.py --api`.
- `APP_PASSWORD`: creates the first `jami` account on a fresh install.
- Do **not** zip the project folder to hand it over: it would include `.env`, `users.json`, `secret.key` and `zaid-login.txt`.
  Use `git archive --format=zip -o jami-tool.zip HEAD` instead (it only includes what is committed).

## What the AI costs
About 2 to 10 cents per video (titles and captions about 2 cents; matching clips to her words about 8 cents on a long tour, twice that if she turns on "Double-check the clip matching"). Remakes reuse
earlier results for free. Speech-to-text runs on the computer, free. A video takes about 2 to 4 minutes (talking videos longer).

## Looking after it
- **Disk space:** `venv\Scripts\python maintain.py usage` shows where it went. Working files of videos older than 14 days are tidied automatically
  when the site starts (set `JAMI_AUTO_SLIM=0` to stop that). `maintain.py clean --days 90 --yes` deletes whole old videos.
- **Backups:** `venv\Scripts\python maintain.py backup` (accounts, settings, titles, history; not `.env`). Keep the zip somewhere private.
- **Same versions on a new computer:** `pip install -r requirements.lock.txt` then `pip install --no-deps -r requirements-nodeps.txt`.
- **Teach it words:** `prompts/vocabulary.txt` (towns and terms for the speech-to-text). `prompts/examples.md` is her real writing for the AI.

## When something breaks
| Symptom | Likely cause and fix |
|---|---|
| Jami says the link doesn't work | The window was closed, the computer slept, or it restarted: the link changed. Start it again and send the new one. |
| Uploads fail | Check `check_setup.py`. Uploads go up in small pieces and resume by themselves; a real failure shows a plain message. |
| "The AI title writer wasn't available" note on videos | Key problem or no credit. `check_setup.py --api`. Videos still come out with simpler titles. |
| A video "didn't finish" | `out/failures.jsonl` has the technical detail. The page offers *Make it again*. |
| Everyone is signed out | Normal after a password change, or if `secret.key` was replaced. |
| Slow or stuck first video on a new computer | The speech model (about 500 MB) downloads once. Make one test video first. |

## A permanent link (and always-on hosting)
- A free tunnel's address changes each time. A **permanent address** needs a domain (about $10 a year) and a free Cloudflare account
  (a "named tunnel"), or move to a small always-on cloud server (the `Dockerfile`: **never built or run yet**; build it once and run
  `check_setup.py` inside it).
- Cloudflare's free plan limits a single upload to 100 MB. The page uploads in 8 MB pieces, so this is fine.

## Open decisions (written down so they are not forgotten)
1. **Brokerage name.** Jami says disclosures are for print. The Iowa advertising rule appears to require the brokerage name on advertising
   including social media. Ask Pinnacle's compliance for the exact line, then put it in `prompts/disclosure.txt` (it is then added to descriptions).
2. **Video length.** The tool makes videos under 60 seconds. YouTube now counts square or vertical videos up to 3 minutes as Shorts. Raising
   `MAX_SECONDS` in `jami_tool/config.py` changes every video; TikTok and Reels limits differ.
3. **Hosting and who pays** after the class. Ask Jami whether she wants this kept running, and what it is worth to her.
4. **Photos to the AI.** Still frames of her clips go to Anthropic to line clips up with her words (no file names). Turn off with the
   *Share time by clip length* option, or `match_clips` in `jami_tool/settings.py`, if a seller doesn't want that.
5. **Licences.** The Windows ffmpeg "full" build is GPL, DeepFilterNet and the speech models have their own terms. Check before sharing an
   installer or Docker image with anyone.
