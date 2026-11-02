> Current status — 22 October 2026: Phase 3 is integrated at 8e385b4, with 958/0 browser gate. Read [CURRENT-STATUS.md](CURRENT-STATUS.md). Earlier branch/freeze references below are historical; human checks remain open.

# Handoff to Codex: finish the quality phases (written 21 Oct 2026)

Read AGENTS.md, docs/ARCHITECTURE.md and docs/QUALITY-BACKLOG.md first. This file says where the quality work stands and what is left.

## Hard deadlines and rules
- **Friday 23 Oct 2026**: class demo to the teacher (Jay). The demo runs from `master` (`c983f6f`). **Do not merge, push, rebase or change master before Friday.** All phase work stays on its own branch.
- Client is Jami Gordon (broker). Her style is raw: her footage and voice, plain captions, natural cuts. No effects, zooms, transitions, stretching or generated footage. Nothing posts by itself.
- Claude is the only approved outside AI. Never OpenRouter/Qwen or any other service; keep `OPENROUTER_API_KEY` blank. Use fake AI clients in tests. At most 2 real Claude calls per piece of work, only if essential. The tool must still work with no key.
- Never commit `.env`, `users.json`, `secret.key`, `zaid-login.txt`, footage, models, music or `out/`. Repo stays private. Never type or print real passwords. Every password box keeps its hold-to-peek eye.
- Plain English for anything Jami reads. Touch targets 44 px, visible focus, respect reduced motion. Fair Housing wording (describe the place, never who it suits).
- Every change needs a test that can fail (break it reversibly once to prove it). Report honestly: done, measured, NOT done, NOT verified.

## How to work
- Python: `C:\Users\zaidl\Downloads\jami-video-tool\venv\Scripts\python.exe`.
- Unit tests: `venv\Scripts\python tests\run_all.py` (or one `tests\test_x.py`). Browser tests: ONLY `E2E_ONLY=<part> E2E_PORT=<port>`; never the full `tests\e2e_site.py` (12 to 15 minutes). Re-run a timing failure once before believing it.
- Use one git worktree per branch: `git worktree add <path> <branch>`. Then link the read-only data folders with junctions: `cmd /c mklink /J "<wt>\samples" "<repo>\samples"`, same for `assets\models`, `assets\music`, `node_modules`, and `out` only if needed. **Remove junctions with `cmd /c rmdir` BEFORE `git worktree remove`.** Never write into linked folders.
- Commit on the branch with a clear message. Never push.
- Style: write only what the task needs, reuse existing code first, never cut validation, error handling, security, accessibility or tests (the "ponytail" rule).

## State of the branches (all unmerged, unpushed)

### Phase 1: built AND independently verified (fine to merge after Friday)
| Branch | Head | Worktree now | What it is |
|---|---|---|---|
| `phase1/change-this-shot` | `bdcc260` | `.claude/worktrees/wf_7553a86a-b26-1` | Pins a clip to a time range; result-page "Your words and your clips" list with "Change this shot" |
| `phase1/finished-video-checks` | `d40bfbd` | `...-2` | Read-only checks (black frames, frozen end, drift, repeated footage, captions off frame) as plain warnings |
| `phase1/evaluation-tools` | `a2c6056` | `...-3` | Answer-key page plus evaluation runner (kappa, bootstrap) and docs |
| `phase1/remake-preview-and-music` | `d57b512` | `...-4` | Plain preview before a remake (dry-run route) and music choice |

Open items from the verifiers:
- Nobody tested at phone width 390x844 by hand or heard the music in a real browser (change-this-shot, remake-preview-and-music). Do that.
- change-this-shot: "good match" cutoff `GOOD_MATCH = 7` is uncalibrated; check it against real Claude scores. The list is hidden for talking-to-camera, multi-part and one-clip videos (by design).
- finished-video-checks: false-alarm rate unproven (344 saved jobs not audited); Shorts from `long_video` are not checked; split own-audio parts get no clip names; Part 2+ clip names may be offset; confirm the result page shows kind `final_check` warnings; the repeat check is an n-by-n matrix (speed on long videos unmeasured).
- evaluation-tools: a mistyped job path in the runner gives only a quiet "no answer key" note; improve the error.
- remake-preview-and-music: first commit is titled WIP, so reword or squash before merging. Other browser parts (screens_result, site_polish) were not re-run for the new music box.

### Phase 2: partly built, NOT tested, NOT verified
Each branch has a WIP commit made when a usage limit stopped the builders. Treat it as a draft: read `git log` and `git diff master...<branch>`, keep what is right, fix or finish the rest, then verify with a skeptical second pass (re-run tests, break two tests reversibly, try odd inputs and 390x844).
| Branch | Lane | Ports | Backlog row |
|---|---|---|---|
| `phase2/horizontal-youtube` | 1920x1080 output choice; vertical clips shown whole with side bars, never stretched; captions in lower third; up to about 15 min | 8341-8349 | Rank 8 |
| `phase2/best-window` | Score every second of a clip and start at the best window; setting default OFF; MEASURE on `samples\tour` and `samples\recipe` before recommending it | 8351-8359 | Rank 3 |
| `phase2/ducking-and-shot-list` | Optional gentle music ducking (default OFF; keep -14 LUFS voice, true peak <= -1.0, music 20 LU under voice) plus "film for your voice-over" shot list | 8361-8369 | Rank 11 plus extra |
| `phase2/review-ux` | Compare versions, trust line, timed session, "use my last settings", first-run tips | 8371-8379 | Rank 9 plus extras |

(The same branch names were also used for Phase 1 ports 8301-8339; use any free port.)

### Phase 3: not started
Build on top of `phase1/change-this-shot`:
- Rank 6: voice-over shaping of cuts.
- Rank 10: clip labels.

## Lane briefs
The exact instructions for every lane are in these workflow scripts (read the `LANES` prompts and the `RULES` text):
- `docs/handoff-lanes/phase1-lanes.js.txt`
- `docs/handoff-lanes/phase2-lanes.js.txt`

They are JavaScript for Claude's workflow tool; you cannot run them, just read the `RULES` text and each lane's `prompt` string. `docs/QUALITY-BACKLOG.md` has the ranked ideas and each lane maps to a row.

## After Friday (only if Zaid says so)
Merge order suggestion: finished-video-checks, evaluation-tools, remake-preview-and-music, change-this-shot, then the verified Phase 2 branches. Run the full `tests\e2e_site.py` once after each merge, alone.

## User-side items (Zaid, not code)
Close and relaunch Start Website; real iPhone test; 150 MB cellular upload; `git tag demo-2026-10-23`; Jami's answer #8 (disclosure line); reply to her horizontal email; move `zaid-login.txt` into a password manager; delete the OPENROUTER line from `.env`; clean `out/` (56 GB) after Friday.

---

# FULL CONTEXT (everything the previous Claude session knew)

## Who and what
- **Project:** BUS 475 (Coe College) group project by Zaid Budhwani, Joshua Mitchell and Braylon Lepa. Zaid is the person talking to you.
- **Client:** Jami Gordon, Broker Associate at Pinnacle Realty. She is a real client; her real footage and writing are in the repo's samples and prompts, so the repo stays private.
- **"Jay"** is Zaid's teacher, NOT the client. The class presentation to Jay is **Friday 23 Oct 2026**. Frame it as a student project (process, features, tests, what is pending).
- **The tool:** "Jami's Video Maker" turns her phone clips into captioned vertical short videos (and long-video Shorts). Stack: Python 3.11 venv, ffmpeg, faster-whisper, MediaPipe, onnxruntime, FastAPI (`web/app.py`) with plain HTML/JS pages in `web/`, Claude API for matching, titles and note-reading. Windows only. Start with `Start Video Maker.bat` (localhost:8000) or `Start Website.bat` (public Cloudflare link for her phone).
- **Her footage** lives outside the repo at `C:\Users\zaidl\Jami Gordon`. `samples/` (junctioned into worktrees) holds test footage: `samples\tour`, `samples\recipe`, `samples\tips\Home Value.mp4`.
- **Test status on master `c983f6f`:** unit suite `tests\run_all.py` 27/27; browser suite 750 passed, 0 failed. The demo runs from this exact version. Tag it after the user-side steps: `git tag demo-2026-10-23`.

## What Jami asked for (her answers, relayed by Zaid, 19 Oct 2026)
1. YES: still pictures from her clips and her words may go to Claude.
2. Editing one video by hand takes her 2-4 hours today (the "before" number; the target is about 20 minutes of review).
3. Zaid wants her to have a finished product to use before anything is installed on her computer.
4. She wants TWO outputs: short vertical content AND longer horizontal YouTube videos.
5. The team maintains it; it will live on her other, newer Windows laptop that stays on.
6. Royalty-free background music usable on all social media (`assets/music` + `LICENSES.txt`; see `docs/MUSIC.md`).
7. She uses both phone and computer.
8. A Pinnacle/disclosure line is "not needed on videos" (Zaid's wording; confirm it was about the disclosure line).
9. The laptop is Windows, "relatively newer", exact specs unknown.

Her 2 Oct email: YouTube is home base (long videos + Shorts); the same vertical clips get reused on TikTok/Instagram/Facebook Reels with a different caption per platform.

## Standing rules from Zaid
- **Always double-check and test** every change for real before calling it done: run the pipeline on `samples/`, test web changes in a real browser, restart the server on port 8000 so it runs the new code. Say plainly what could not be tested.
- **Every password box** gets the hold-to-peek eye button (see `web/login.html`, `.peek` + `PEEK_JS`).
- **Footage rule:** Claude is the only approved outside AI. OpenRouter/Qwen is built but OFF (the evidence did not favour it); using it or any other service needs a fresh yes from Zaid, who relays Jami. Keep the `OPENROUTER_API_KEY` line unused. Long video mode sends only transcript text. A client's listing footage (not her own) gets the "keep my pictures private" box. Never run `tests\e2e_site.py --ai` unless Zaid asks.
- Never type Zaid's real password anywhere. Never commit `.env`, `users.json`, `secret.key`, `zaid-login.txt`, footage, models, music or `out/`. Her phone number and writing samples are removed from anything shared externally.
- Nothing posts automatically; the tool never emails or texts anyone.
- Before Friday, master must stay stable; all new work stays on branches.

## What was done in earlier sessions (all on master, pushed)
Design update, a clip-order pointer for typed notes, the quality backlog doc (`docs/QUALITY-BACKLOG.md`), and fixes for provider policy, upload limits and the process tree. Code layout and the three modes are in `docs/ARCHITECTURE.md`; settings, `report.json` and `copy.json` fields and routes are in `docs/REFERENCE.md` (update them when you change them).

## How the Phase 1 and Phase 2 work was produced (so you can judge it)
- Eight lanes were built by Claude subagents in isolated git worktrees. Phase 1's builders were first stopped by a usage limit; their partial work was saved as WIP commits, then resumed and finished under a "lazy senior dev" rule (write only what the task needs, reuse first, never cut validation, tests or accessibility).
- Each Phase 1 branch then got a separate skeptical verifier that re-ran the tests, broke two tests on purpose, and tried odd inputs. Results are in the table above. Phase 2 has not been run: its branches hold only the WIP drafts.
- Contents of the Phase 2 drafts:
  - `phase2/horizontal-youtube`: `jami_tool/layout.py`, `tests/e2e_part_horizontal.py`, `tests/test_horizontal.py`, `tests/test_horizontal_render.py`, edits to `assemble.py`, `captions.py`, `facecrop.py`, `own_audio.py`, `pipeline.py`, `web/index.html`.
  - `phase2/best-window`: `jami_tool/bestwindow.py`, `tests/measure_best_window.py`, `tests/test_best_window.py`, edits to `assemble.py` and `settings.py`.
  - `phase2/ducking-and-shot-list`: `jami_tool/shotlist.py`, `tests/e2e_part_shotlist.py`, `tests/test_music_duck.py`, `tests/test_shotlist.py`, edits to `music.py`, `pipeline.py` and docs.
  - `phase2/review-ux`: `tests/e2e_part_compare.py`, `tests/e2e_part_review_ux.py`, `tests/test_review_ux.py`, edits to `results.py` (the result-page HTML part may be missing).

## Backlog ranks (full list in docs/QUALITY-BACKLOG.md)
1 Narration review list plus "Change this shot" (built, phase1). 2 Finished-video checks (built). 3 Best window inside each clip (draft). 4 Matching evaluation set tooling (built; real tours and answer keys still need to be filmed: 3-5 different houses, two raters). 5 Plain preview before a remake (built). 6 Voice-over shaping of cuts (not started). 7 Music choice (built). 8 Horizontal YouTube output (draft). 9 Compare versions (draft). 10 Clip labels as matcher hints (not started). 11 Gentle ducking (draft). Extras, all drafts in phase2: film-for-the-voice-over shot list, trust line, timed session for the class report, "use my last settings", first-run tips.

Measured baseline to beat (one tour): footage coverage 58%, right on 82% of supported narration, 48% of all narration (`tests/matching_accuracy_report.py`). Do not claim quality improved without a new measurement.

## Windows and tooling gotchas
- Shell is Git Bash or PowerShell on Windows 11. Use forward slashes in Bash.
- Junctions in worktrees: remove with `cmd /c rmdir` before `git worktree remove`, or you can delete the real folders' contents.
- `E2E_ONLY=<part>` runs one `tests/e2e_part_<part>.py`; give each concurrent run its own `E2E_PORT`. A full `e2e_site.py` takes 12 to 15 minutes; run it alone.
- Install packages only with `pip install --no-deps -r requirements.lock.txt` then `pip install --no-deps -r requirements-nodeps.txt` (never let pip resolve dependencies; do not install deepfilternet).
- Use your own attribution on commits for Codex work.

---

# YOUR TASKS, IN ORDER

Do them in this order. After each one: commit on its branch, report what was done, measured, NOT done, NOT verified. Never push or merge.

1. **Check master is untouched:** `git rev-parse --short master` must print `c983f6f`. Leave `.claude/worktrees/` alone unless you need it.
2. **Phone-width pass on Phase 1** (`change-this-shot`, `remake-preview-and-music`): open each in a worktree, run the site on a free port, view at 390x844, check 44 px buttons, focus rings, reduced motion, and the music preview with sound. Fix small problems on the branch.
3. **Fix Phase 1 open items** listed above (error for a mistyped job path in the evaluation runner; reword the WIP commit on `remake-preview-and-music`; confirm `final_check` warnings show on the result page; re-run `screens_result` and `site_polish` for the music box).
4. **Finish Phase 2, one branch at a time:** `phase2/horizontal-youtube`, then `phase2/review-ux`, `phase2/ducking-and-shot-list`, `phase2/best-window`. For each: read the lane prompt in `docs/handoff-lanes/phase2-lanes.js.txt`, review the WIP critically, finish it, run its tests and the existing browser parts it names, break two tests on purpose to prove they can fail, then re-check with odd inputs and 390x844.
5. **Phase 3 on top of `phase1/change-this-shot`:** rank 6 voice-over shaping of cuts (no cut inside a phrase unless the subject changes; natural first and last shot) and rank 10 clip labels (hints for the matcher, never used to invent facts). Measure mid-phrase cuts before and after.
6. **Stop and report.** Give Zaid one table: branch, head commit, tests passed, what a person must still check by eye or ear, ready to merge after Friday yes/no.

If a rule here conflicts with a task, the rule wins. If you are unsure whether something sends her material to an outside service, do not do it and ask Zaid.

## Prompt to paste into Codex

> Read AGENTS.md, then docs/HANDOFF-CODEX.md in full. Follow "YOUR TASKS, IN ORDER" exactly. Do not merge, push, or touch master. Work only on the phase branches in separate git worktrees. Report honestly after each task.
