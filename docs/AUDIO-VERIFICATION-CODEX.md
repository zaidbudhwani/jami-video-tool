# Audio lane verification - Codex, 21 Oct 2026

Branch: phase2/ducking-and-shot-list, resumed from 109837714aa7a153ad563ca58fe8f82f09432b4d.
Ponytail ULTRA. No merge/push/master changes; API keys blank, zero live AI calls. Only samples, assets/models and
assets/music are junctioned; out is local. The exact lane prompt was read from the main checkout's untracked
docs/handoff-lanes/phase2-lanes.js.txt (not a file retrievable from master with git show).

## Focused completion

- Default-off ducking is wired through upload, remake and remembered audio choices, with boolean validation.
- Shot lists reject invalid text types, omit explicit negative features, restore narration order and use the existing
  filming templates for accepted AI subjects. Model prose cannot introduce extra features or camera effects.
- The existing subject vocabulary is shared by both paths; unknown nouns and ambiguous negatives need review.
- Client-construction failures fall back locally. A process-local lock prevents duplicate concurrent cache generation.
- Failed browser requests clear stale shots. No dependencies or general parser added.
- Reused the two known Chrome save-control test fixes from Task 3; no production save behavior was changed.

## Checks

- tests/run_all.py -v, once: 28 suites passed, 1 skipped, 0 failed (139 s). Includes test_shotlist.py,
  test_music_duck.py, test_music_mix.py and test_render_quality.py. Skip: test_compare_engines.py lacks saved
  demo/ground-truth data; no out junction was added to make it run.
- E2E_ONLY=shotlist, E2E_PORT=8361: 21 passed, 0 failed; 390x844, reduced motion, focus, touch targets,
  odd inputs, stale-results error handling and upload boolean. Screenshots inspected: no horizontal clipping.
- E2E_ONLY=feedback_words, E2E_PORT=8362: 24 passed, 0 failed, including the ducking remake setting.
- E2E_ONLY=screens_result, E2E_PORT=8363: 141 passed, 0 failed; real recipe render/remake included.
- Chrome via a local runtime launch override; no bundled Chromium installation and no full browser suite.
- Two restored mutation proofs: unrestricted model film prose failed the invented-feature/effect assertion;
  bypassing the ducking graph failed the existing graph checks. Graph mutation ran only those checks, avoiding
  unnecessary renders; restored real-render tests then passed in the full-unit run.

## Off/on measurement matrix

Both real voice-overs, all four installed tracks, off/on: 16 finished encodes with a plain grey test picture,
not newly edited tour footage. The first measurement run stopped on the tour baseline level. Its eight completed
recipe encodes were reused after the reporting-only correction; no successful off/on encodes were repeated.
Local media and exact measurements are retained under out/ducking-measurements/{recipe,tour}/.
Each measurements.json holds input/render-code hashes; no raw outputs or local logs are committed.

Music values below are median RMS dBFS in identical speech/pause proxy windows, not music LUFS.
Speech = within 10 dB of the voice median; pause = at least 20 dB below it; final 2.5 s excluded.
Recipe: 205 speech windows, only 10 pause windows. Tour: 322 speech, 93 pause windows. Windows are 100 ms.

| Voice | Track | Off speech / pause | On speech / pause | Extra speech reduction | Mix LUFS off / on | Peak dBTP off / on |
|---|---|---:|---:|---:|---:|---:|
| recipe | folk_acoustic-morning-garden-acoustic-chill.mp3 | -36.45 / -38.35 | -40.81 / -41.11 | 4.36 dB | -14.8 / -14.8 | -4.3 / -4.6 |
| recipe | miromaxmusic-music-promotion.mp3 | -35.12 / -35.61 | -39.16 / -37.82 | 4.04 dB | -14.8 / -14.8 | -4.3 / -4.6 |
| recipe | synthezx-corporate-acoustic.mp3 | -33.71 / -33.43 | -37.84 / -35.98 | 4.13 dB | -14.8 / -14.8 | -4.1 / -4.5 |
| recipe | turning_pages-muted-rest.mp3 | -34.85 / -39.10 | -39.27 / -42.26 | 4.41 dB | -14.8 / -14.8 | -4.2 / -4.5 |
| tour | folk_acoustic-morning-garden-acoustic-chill.mp3 | -36.71 / -35.81 | -40.71 / -36.93 | 4.00 dB | -15.6 / -15.6 | -4.3 / -4.5 |
| tour | miromaxmusic-music-promotion.mp3 | -34.64 / -34.71 | -38.56 / -35.69 | 3.92 dB | -15.6 / -15.6 | -4.2 / -4.5 |
| tour | synthezx-corporate-acoustic.mp3 | -33.56 / -33.04 | -37.43 / -34.35 | 3.87 dB | -15.6 / -15.6 | -4.1 / -4.4 |
| tour | turning_pages-muted-rest.mp3 | -34.21 / -34.55 | -38.47 / -35.35 | 4.25 dB | -15.6 / -15.6 | -4.1 / -4.4 |

Music speech reduction: 3.87-4.41 dB; pause reduction: 0.80-3.16 dB. Release can extend into brief pauses.
Every measured encoded peak was <= -1.0 dBTP. The existing music_mix checks also passed the 20-LU default bed rule.

**Target miss, not a pass claim:** recipe voice/mixes measured -14.8 LUFS; tour -15.6, with ducking both off and on.
Ducking did not change that baseline at the reported 0.1-LU precision. The strict -14 target is not established for
all these real inputs. The shared voice leveller was left unchanged; its target miss needs separate review.

## Human limits / readiness

Focused branch implementation is ready for parent review; the final browser check passed. Ducking must remain off
by default. Blind listening by a person (several track/voice pairs, levels matched and labels hidden) is still required
before recommending it. No claim that it sounds better or never pumps; no shot-coverage improvement measurement.
Strict real-input loudness acceptance remains conditional on the -15.6 LUFS baseline review. Integration with the
other unmerged branches is unverified. Do not merge/push without separate authorization.
