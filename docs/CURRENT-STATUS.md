# Jami Video Maker — current status

Updated: 4 November 2026 (Claude Code). Earlier entries below: 22 October 2026, verified by Codex.

**Now:** master is pushed to GitHub and includes Phase 3, the Phase 3 review fixes (label hints ignore filler words,
mid-sentence cut check uses saved end times), the My videos polish (two-line titles, Draft/Reviewed/Posted key) and a
tidy-up of unused names. Full browser suite on the polish change: 960 passed, 0 failed, AI keys blank. Tag
`demo-2026-10-23` stays on 8e385b4 (the demo build). Best-window stays unmerged on `phase2/best-window` (no measured gain).
Not yet done: a real iPhone run, a 150 MB cellular upload, a timed session with Jami, an install on a clean Windows computer.

Demo state (22 October): master, release/demo-2026-10-23, integration/phase3-candidate and demo-2026-10-23 all pointed to **8e385b4**.

Phase 3 phrase-aware voice-over cuts and per-project clip labels are integrated alongside horizontal output, music choices, shot planning, Change this shot, preview, comparison, review controls and design fixes. Best-window is excluded (no changed starts on 14 measured clips). Music ducking remains OFF by default; leave it off for the demo.

## Verified evidence

- Full default sequential Chrome browser suite: **958 passed, 0 failed, exit 0**, with both product AI keys blank. All discovered parts ran together, including real long-video Shorts rendering.
- Gemini's 13 assigned unit invocations passed after the documented backend-test correction. These include fast and full Phase 3, not 13 distinct suites. Earlier failures remain in the log.
- Codex verified commit 8e385b4 contains the exact tested three-file test patch, byte-for-byte; diff --check passed.
- Earlier full run: 910 passed / 1 failed, caused by a test waiting on offscreen lazy thumbnails. Gemini reproduced the timeout, fixed only the test, and the complete rerun passed. Preserve both logs.

## Remaining limits and next steps

Freeze feature work; rehearse and keep backup videos ready. Record real iPhone upload/voice/Save to Photos, cellular upload/interruption recovery, saved-video playback/listening and composition as done, failed or untried. Blind music listening, timed client sessions and client-laptop installation remain open.

Optional --full extra tour/talking browser flows, live AI browser tests and a real 15-minute horizontal encode were not run in the final gate. Passing tests do not prove zero software risk or physical-device behavior. Matching is uncalibrated on unseen houses; the one-tour baseline is 58% coverage, 82% accuracy during supported narration and 48% across all narration. About 20 minutes of review is a target, not measured savings. Strict -14 LUFS acceptance remains unresolved (tour -15.6).

Fallback tags: demo-fallback-fce63fb, demo-fallback-5608fc6, demo-fallback-c983f6f. Do not reset branches, move tags, push or expose the server without user instruction.

## Evidence and navigation

Review package: C:/Users/zaidl/Jami Gordon/review-2026-10-22/README.md.
Passing browser log: candidate-full-sequential-fixed.log. Earlier failure: candidate-full-sequential.log. Unit history: gemini-candidate-units.log. Final report: GEMINI-INTEGRATION-REVIEW.md. Demo script: DEMO-SCRIPT-PHASE3-2026-10-23.md. All are in the review package.

Older branch-local reports remain historical evidence. Their unstarted, unmerged, waiting-for-approval and earlier server-state claims are superseded by this page. No logs, fixtures, footage, credentials or worktrees were deleted.

## Assistant collaboration and attribution

- **Claude Code:** built the original quality lanes and subsequent demo integration fixes; earlier handoffs preserve that history.
- **Gemini (Antigravity):** independently reviewed the integrated build, completed best-window mutation evidence, implemented Phase 3, fixed Codex's three findings, prepared the integration candidate, reproduced and corrected test-only regressions, packaged the verified corrections at 8e385b4, and completed the user-approved local fast-forwards/tag update/server restart. Detailed reports preserve the exact scope and evidence.
- **Codex:** reviewed source and merge resolutions, found and rechecked the three Phase 3 defects, independently ran focused checks and the full sequential 958/0 browser gate, verified the final patch and refs, and organized the current documentation.

Working preference confirmed in this session: use Gemini for routine implementation, targeted verification and evidence packaging to conserve Codex usage; use Codex for focused final review. Claude Code can review and maintain the project using the same shared handoffs. Each assistant must verify live state and avoid simultaneous edits or heavy tests. A final review does not authorize a merge, push or deployment.

The shared handoff files coordinate the assistants; no automatic live connection or cross-session messaging is established. Client footage, transcripts, writing and credentials must not be sent to Gemini or another unapproved outside AI. Use synthetic fixtures and technical-only handoffs within the user's authorized scope. Product tests use blank AI keys and fake clients. Gemini participation in engineering does not approve Gemini as a provider for client content.
