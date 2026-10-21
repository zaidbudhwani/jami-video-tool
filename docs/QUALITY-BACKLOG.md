# Output quality: audit and ranked backlog (20 Oct 2026)

The goal: Jami uploads, watches, makes a small correction when needed, and saves a video she trusts. This ranks what would
move the finished video toward that, after checking what the code already does. Her rules stay: her footage and voice, plain
captions, natural cuts, no effects, she reviews everything, nothing posts by itself. Claude is the only approved outside AI;
the core workflow keeps working with no key. "About 20 minutes of review" stays a target until timed sessions measure it.

**Friday 23 Oct:** none of this ships before the demo. The demo runs on the tested, pushed version (tag it, see
`docs/FRIDAY-CHECKLIST.md`). Phase 1 starts after Friday on its own branch and merges only when verified.

## What exists today (checked in the code)

| ChatGPT idea | Status | Where | Gap |
|---|---|---|---|
| 1. Voice-over drives the edit | **Partial** | `match.py`: phrases from her words, Claude scores stills 0-10 per phrase, `solve` times the cuts (`MIN_SLOT` 1.5 s, a cap so no clip hogs the screen), `better_order` may move a clip to its words, `not_shown` and `wrong_spot` give review notes | Only switches when the plan grades clearly better than an even split (a gate: on the 3-clip smoothie test it kept the even split). Cuts follow phrase boundaries but are not forbidden mid-thought. Measured on ONE tour: coverage 58%, right 82% of supported narration, 48% of all narration (`tests/matching_accuracy_report.py`). |
| 2. Best section within each clip | **Partial** | `deadstart.py` skips a shaky or black START (up to 4 s); `quality.py` warns about shake, blur, darkness; stabilise picks a steadier part | Only the start is chosen; the rest of a clip is used from there on. No search for the best window inside a long clip, no check for a frozen or black END. |
| 3. Change one shot precisely | **Missing** | Clip order (move whole clips) and the typed-note pointer to it | No "change this shot at this moment", no preview, no undo besides "See earlier versions". |
| 4. Narration-to-footage review | **Partial** | Result page "Which clip is where" list, "You mention things I couldn't show", "Check these words" (these jump to the moment) | The list is not phrase-by-phrase with thumbnails, rows do not all jump, no clip labels. |
| 5. Correction accuracy | **Mostly done** | `interpret.py` (about 100 tested phrases), buttons win over words, "Changed as you asked" / "Already that way" / "sent to the team" / Clip order pointer, effect proofs per setting | No plain-English preview BEFORE the remake, no follow-up question for vague notes, no side-by-side version compare. |
| 6. Check the finished video | **Partial** | `pipeline.verify` (size, codecs, length), true-peak check on the encoded file, picture/sound length match, short-footage note, quality warnings | No automatic check for black frames, a frozen ending, captions cut off by the frame, a cropped face in the finished video, or repeated footage. |
| 7. Clear audio | **Mostly done** | Loudness to -14 LUFS, true-peak guard, 5 ms fades at cuts, optional noise removal, music 20 LU under the voice (levelled by loudness), music source and licence in `assets/music/LICENSES.txt` | One track only (the first by name), no preview or choice, no ducking (not judged by ear yet), noise removal never listened to on her files. |
| 8. Remember preferences | **Done** | `settings.REMEMBER_KEYS`, "Use these settings for all my future videos", "Back to normal"; typed-note guesses are never remembered; a remake starts from that version's own settings | Manual clip order is per project (correct); no "per project" vs "always" wording on the page beyond the checkbox. |
| 9. Social and YouTube outputs | **Missing** (horizontal) | Vertical only; long video mode cuts Shorts and writes the YouTube post | Horizontal 16:9 output is new work: framing, captions, length, tests. |

## Ranked backlog (after Friday)

Benefit: how much it helps her trust and save the video. Effort/risk: S, M, L.

| Rank | Item | Benefit | Effort / risk | How we prove it |
|---|---|---|---|---|
| 1 | **Narration review list with "Change this shot"** (ideas 3+4 together): one row per phrase with the clip's thumbnail and a confidence word ("good match", "unsure", "no footage"); tap jumps to the moment; "Change this shot" offers her other clips as thumbnails; remake keeps the voice-over and every other slot; earlier versions stay as undo | High: turns the biggest complaint ("wrong clip here") into a 3-tap fix | M / medium (planner must accept a pinned clip for a time range) | Browser test of the full flow; an effect proof that only the chosen slot changed; one timed session with her |
| 2 | **Finished-video checks** (idea 6, measurable part): black frames, frozen ending, caption text inside the frame, picture/sound drift, repeated footage; each becomes a plain warning with a next step | High: catches broken output before she sees it | S-M / low (read-only checks) | Synthetic broken videos must be flagged; her good samples must not be |
| 3 | **Best window inside each clip** (idea 2): score the whole clip (steadiness, sharpness, Claude's relevance for the phrase) and pick the best section, not just skip the start | Medium-high | M / medium (changes cut timing) | Before/after on 4+ new tours with a human rating; keep the old method until it wins |
| 4 | **Matching evaluation set** (idea 1, honesty): 3-5 new tours from different houses, a person-built answer key, the four separate figures, a held-out house | High for decisions, none directly for her | M / low | The numbers themselves; agreement between two raters |
| 5 | **Plain preview before a remake** (idea 5): "I will: make captions bigger; keep your clip order. I can't: add a zoom." with Confirm; one follow-up question for a vague note | Medium | S / low | Browser test; the remake only starts after Confirm |
| 6 | **Voice-over shaping of cuts** (idea 1): forbid a cut inside a phrase unless the subject changes; natural first and last shot (the hook clip first, a calm last shot) | Medium | M / medium | Count of mid-phrase cuts before/after on the evaluation set |
| 7 | **Music choice**: 3-4 tracks with a 10-second preview, volume, off; rotation; licence line per track shown to the team | Medium (her ask #6) | S / low | Browser test; loudness test already guards the level |
| 8 | **Horizontal YouTube output** (idea 9): a "YouTube video (horizontal)" choice; 1920x1080; captions lower third; whole frame or crop explained; length up to her chosen maximum | High for her second use case | L / high (new layout everywhere) | A full test part; real renders of a long talk and a tour |
| 9 | **Compare versions** at the same moment (idea 5) | Low-medium | S / low | Browser test |
| 10 | **Clip labels** ("kitchen", "deck") as hints to the matcher (idea 4); never used to invent facts; kept per project | Medium | S-M / low | Matching figures with and without labels on the evaluation set |
| 11 | **Gentle music ducking** under speech (idea 7). **Built, off by default** (branch phase2/ducking-and-shot-list: setting `music_duck`, speech reduction measured at 3.87-4.41 dB on two voices/four tracks; see docs/AUDIO-VERIFICATION-CODEX.md, `tests/measure_ducking.py`) | Low-medium (the bed is already 20 LU under) | S / low | Still needed: a blind listening comparison on 3 videos by a person before turning it on |

## More ideas (ours)

- **Film-for-the-voice-over shot list:** before she films, read her planned script (or last week's voice-over) and list the
  shots it needs ("say 'large deck' -> film the deck from the doorway, 5 seconds, steady"). Coverage (58% on the measured tour)
  is the biggest loss and it is a filming problem; this attacks it at the source. Uses the existing "What should I film?" box. **Built** (branch phase2/ducking-and-shot-list): "Plan my shots from what I'll say" on the upload page, `jami_tool/shotlist.py`, POST `/api/shotlist`; Claude with a key, a plain list otherwise. Not yet measured whether it raises coverage.
- **One-tap "use my last settings"** on the upload page, with the remembered choices listed in words.
- **A "trust" line on the result page:** "Matched 9 of 11 things you talk about; 2 had no footage" so she knows where to look.
- **First-run tour for Jami** (three tips, once), not a manual.
- **Timed-session mode for the class report:** a stopwatch she starts and stops on the result page, saved with the video, so
  the "20 minutes" claim can be measured instead of assumed.

## Phase 1 (proposed, after Friday)

Ranks 1, 2 and 4: the narration review with "Change this shot", the finished-video checks, and an evaluation set to measure
both. Each on its own branch, each with its own tests and a before/after on the new tours, merged only when verified.
