> Current status — 22 October 2026: Phase 3 is integrated at 8e385b4, with 958/0 browser gate. Read [CURRENT-STATUS.md](CURRENT-STATUS.md). Earlier branch/freeze references below are historical; human checks remain open.

# Demo script, Friday 23 Oct 2026 (master `fce63fb`, tag `demo-2026-10-23`)

Base plan: `docs/DEMO-DAY.md`. This page only adds what changed and how to word it. About 12 minutes.

## One hour before
1. `venv\Scripts\python check_setup.py --api` shows no FAIL lines.
2. Use **Start Video Maker.bat** (localhost:8000). Use Start Website only to show a phone, and read the new link from `current-link.txt`.
3. Open the backup folder `C:\Users\zaidl\Jami Gordon\Demo backup videos` in a window.
4. Make one real video from `samples\recipe` yourself first, so you know it works on this build.

## Order
1. Problem (30 s), then the example video (1 min): "her raw style, her clips, her voice."
2. Make the recipe video live (about 2 min). While it renders, show the new upload choices:
   - **What shape of video?** Social video (vertical) or YouTube video (horizontal).
   - **Music picker**, with "Dip the music" left OFF.
   - **Plan my shots from what I'll say** under "What should I film this week?"
3. Result page: captions per platform, titles, checklist, "Which clip is where", "What I did".
4. New on the result page: **Change this shot**, **Compare with version 1** (after a remake), and the YouTube post kit for horizontal.
5. Remake with a small change, then Compare the two versions.
6. Backups: the three-part talking video, the saved Shorts result.
7. Close with the open decisions in DEMO-DAY.md.

## Say it this way
- Finished and tested by computer (948 browser checks, 0 failures): upload choices, music picker, shot planner, Change this shot, Compare, horizontal and YouTube kit, design fixes.
- "Built, human checks still to do": nobody has run it on a real iPhone (upload, voice-over, Save to Photos), and a 150 MB cellular upload is untried.
- Music: "Dip the music" is off by default. The loudness target of -14 LUFS is not met on the tour sample (-15.6).
- Shot suggestions and matching are not calibrated yet. Do not claim a gain in matching quality. The one-tour baseline is 58% coverage and 82% accuracy while narration is supported.
- The disclosure line stays off until Pinnacle gives the wording.

## Do not show or promise
Best-window and clip labels (not in this build), posting for her, horizontal 15-minute encodes, anything on a phone you have not tried.

## If it breaks
Switch to the backup videos. Last resort: `git reset --hard demo-fallback-c983f6f` (older version, 750 checks passed).
