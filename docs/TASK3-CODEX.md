# Task 3 bounded Phase 1 follow-up - Codex, 21 Oct 2026

Only phase1/evaluation-tools (-3) and phase1/finished-video-checks (-2). No push, merge, master edits,
shot/music work or Phase 2 work. Test process API keys blank; no outside AI calls.

## Evaluation

Commit dc379f0f32384afc23acc6fdcefdfeb205fb1377: validate CLI job folders before answer-key discovery.
Reproduced missing path returning 0 with only a no-key note. Now missing paths and files return argparse exit 2,
name the bad input and tell the operator to check spelling and pass out/<job>. Existing no-key folders still skip.
`tests/test_evaluate_matching.py`: 39 PASS, exit 0 (E2E_PORT=8328 for its local helper).
Disabling validation made the two new bad-path checks FAIL (exit 1); restored suite passes.
Legacy saved-tour measurement was skipped by that script because its optional data was unavailable.

## Finished checks

- Black/repeat/frozen/hold advice points to Make another video and replacement uploads. Clip order cannot remove clips.
- Repeated-footage matrices use at most 2400 samples: at most 23,040,000 bytes per float32 square array.
  Several arrays coexist; decoded frames and caption buffers still grow with duration. No peak-RSS benchmark.
  Long inputs use coarser samples and can miss brief repeats; runtime on long videos is unmeasured.
- Shorts already run the child pipeline's finished checks. Preserve those warnings and assign the parent Short's part
  number, including renumbering after an earlier child fails. No duplicate per-Short analysis added.
- Pass the part offset through the existing timeline helper. This only helps when a source timeline exists.
  Multi-clip own-audio still lacks provenance through pause/retake cuts, so source clip names remain unavailable.

`tests/test_final_checks.py`: 26 PASS, exit 0. Includes synthetic broken/clean renders and saved demo-tour/demo-recipe.
`tests/test_highlights.py`: 129 PASS, exit 0; synthetic words/fake children, not a new real long-video render.
Mutations: uncapped repeat matrix + old black advice -> two failures; wrong parent Short number -> two failures.
An isolated hook mutation forcing offset zero mapped Part 2 to the wrong clip; restoring it passed.
All mutations restored. No full unit or browser suite run by this sidecar.

## Browser evidence

Installed Chrome used via a temporary runtime launch override (bundled Playwright Chromium absent).
`E2E_ONLY=feedback_words E2E_PORT=8312`: 22 passed, 0 failed.
Initial `E2E_ONLY=screens_result E2E_PORT=8311`: 140 passed, 2 failed; real recipe render/remake passed.
Fixed test assumptions: accept either button or anchor as the Save control; hidden example Save controls do not count
as visible actions. Final rerun: 142 passed, 0 failed (including real recipe render/remake). Rerun affinity capped at four logical CPUs to limit contention.
Screenshots (local, ignored, not committed): tests/shots/sr-final-check-warning.png and
sr-final-check-warning-detail.png show the injected final_check warning and its next step in Worth knowing.
This is fixture rendering evidence, not proof that a real black frame was detected through the full web pipeline.

## Bounded saved-output audit (read only)

Current inventory: 133 readable report.json jobs (88 voice, 32 own_audio, 6 highlights, 7 unspecified),
190 existing MP4 outputs listed in those reports with reported length >0 and <=60 seconds.
This is not an inventory of every directory, nor independent houses/videos. Did not audit 344 jobs.
Six outputs, selected at fixed spacing from sorted eligible outputs, all returned zero warnings:

| Job/output | Video minus audio stream duration (seconds) |
|---|---:|
| ai-check/final.mp4 | 0.004709 |
| engine-1/final_part1.mp4 | 0.016625 |
| f5-tour-off/final.mp4 | 0.000708 |
| gate-tips/final_part1.mp4 | 0.010541 |
| tips-20260930-105251/final_part1.mp4 | 0.000125 |
| v5-tips-off/final_part2.mp4 | -0.032666 |

All stream differences below DRIFT_S=0.25 seconds. This measures track durations, not perceptual sync.
No real hold warnings in this subset. Decoder/math threads limited to one; six-output check took 211.9 seconds
under concurrent machine load, not a performance benchmark. Video/report size and mtime unchanged before/after.
The two saved demos separately returned zero warnings in unit checks. Raw outputs/logs not copied into git.

No human good/bad labels, independent hold-out sample, or false-positive/false-negative rate. Part-local words were
unavailable to the audit helper for split outputs; peak values were not remeasured. Missing/unreadable inputs, fonts
or failed checks can silently produce no warning. Zero warnings is not evidence that every detector ran or was right.

## Readiness

Focused fixes ready for parent review; no merge before Friday or without user authorization.
Still unverified: archive-wide calibration, long-input memory/runtime, own-audio source naming, a new real long-video
render, human review by eye/ear, and integrated branch behavior after merging. No matching-quality improvement claim.
