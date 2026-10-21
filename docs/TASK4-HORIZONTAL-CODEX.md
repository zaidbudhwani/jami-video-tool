# Horizontal YouTube lane: Codex verification, 21 Oct 2026

Branch: `phase2/horizontal-youtube`. Existing worktree: `C:\Users\zaidl\Jami Gordon\quality-worktrees\horizontal`.
No merge or push. Master remains `c983f6f`. Shared samples/models/music were read only; out is local.
Main repository venv used; keys blank; zero external AI calls. Ponytail full mode.

## Completed

1920x1080/30 fps per-video output, whole upright/square pictures with bars by default, explained crop choices,
lower-third captions, horizontal result notes and alt text. Posting copy reuses the existing YouTube kit rather
than adding short-form AI work or a Shorts hashtag. Remakes preserve orientation and fit/crop; identical text
AND caption timing retain the kit, while changed timing rebuilds chapters. Explicit fit preserves landscape too.
Horizontal uploads do not inherit a remembered vertical framing preference. Child Shorts explicitly stay vertical.

Supported boundary: ONE horizontal output. Talking source clips totaling over 899.5 seconds are rejected before
normalization/rendering; users split recordings manually. Voice-over over 899.5 seconds after pause trimming is
rejected. No automatic horizontal multipart kit is promised. Vertical splitting stays as before.

## Exact verification

- `tests/run_all.py -v`: **28 suites passed, 1 skipped, 0 failed**, 729 seconds, run ONCE.
  Skipped: `test_compare_engines.py` (demo job or ground-truth file missing).
  Includes horizontal tour/wide/square renders (501 seconds), landscape framing and existing render/audio checks.
  Final small settings, kit reuse/timing and UI fixes were covered by targeted tests below; full suite was not repeated.
- Final `tests/test_horizontal.py`: **70 checks passed, 0 failed** (after mutation restoration).
- Chrome, `E2E_ONLY=horizontal`, port 8341: **30 passed, 0 failed**.
- Chrome, `E2E_ONLY=framing`, port 8341: **45 passed, 0 failed**.
- Chrome, `E2E_ONLY=design`, port 8341: **47 passed, 0 failed**.
- Chrome, `E2E_ONLY=screens_result`, port 8341: **139 passed, 2 failed**.
  Failed: “each part has its own Save button with its size” and “the example has no change panel, no posting row,
  no post pack, no panels, no phone-save button, no delete”. Chrome exposes the share-capable button path while
  these assertions expect download anchors / no `.save` element. These are unresolved browser assertions;
  no claim of a completely green screens_result run. Real video, post pack and remake sections passed.
- Separate `longvideo` browser part: **NOT RUN**, per final parent instruction to stop additional testing.
- Mutation 1: width 1920 -> 1900: exit 1, **9 failed checks**. Mutation 2: ignore explicit fit: exit 1,
  **1 failed check**. Both files restored byte-for-byte; restored horizontal suite passed 70 checks.
- `git diff --check`: passed before commit. No further tests after the final instruction to stop testing.

## Measured output and inspection

All three real outputs: H.264/AAC, 1920x1080, 30 fps, square pixels; decoded picture-column and caption bounds
checks passed, audio loudness checks passed. Tour: **45.80 s**, whole portrait picture (~608 px wide) with centered
bars. Wide: **39.50 s**, fills the frame. Square: **146.967 s**, picture columns **420–1499** (1080 px), captions
bounds **(694, 882, 1222, 988)**, **-14.5 LUFS / -1.1 dBTP**. Each is one file.

Decoded review frames for all three were visually inspected. Actual 390x844 Chrome screenshots of upload choice,
YouTube kit and framing controls were inspected: no horizontal overflow, visible keyboard focus, readable copy.
Reduced-motion preference active; shape controls meet 44 px targets. This is desktop Chrome, not an actual iPhone.
No claim of having heard audio or watched every frame; human playback/audio and crop-composition review remain.
The 15-minute boundary was tested with mocks, not a real 15-minute encode.

Local evidence: `out/horizontal-verification/` (suite, unit, mutation and browser logs; Chrome launch adapter).
Screenshots: `tests/shots/horizontal-{choice,result,framing}.png`.
Retained renders: `C:\Users\zaidl\AppData\Local\Temp\jami-hrender-k3nohvzf\out`.
Browser adapter selects installed Chrome; no browser/package install or new dependency.

Ready for parent diff review. Not a claim of all-browser green or approval to merge.
