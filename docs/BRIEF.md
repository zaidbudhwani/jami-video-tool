You are building a video tool for a real client. Read this whole brief before writing any code.

CLIENT
Jami Gordon, real estate Broker Associate at Pinnacle Realty. She films short clips on her phone and records separate voice-overs. She edits everything herself and it takes hours per video.

HER GOALS (every decision must serve these)
1. Post 3 to 5 YouTube Shorts per week without spending hours editing.
2. "Dump and go": she drops files in and gets a finished video back. No settings, no learning curve.
3. Keep her raw, authentic style. No transitions, zooms, effects, or animated text. Clean captions and good audio only.
4. She reviews everything. Nothing posts automatically.
5. Success metric: editing time per video drops from hours to about 20 minutes of review.

WHAT THE TOOL DOES
Input: a folder of short video clips plus one voice-over audio file.

Clip order: clips join in filename order. She renames her files 01, 02, 03 before uploading. If filenames are not clearly ordered, stop and tell her instead of guessing.

Output:
- A finished vertical MP4 (1080x1920, 30fps, H.264/AAC, under 60 seconds)
- Clips joined in order with the voice-over laid on top. The voice-over sets the final length.
  - If the clips run longer than the voice, cut the end.
  - If the clips run shorter than the voice, do not loop. Hold the last frame, and report how many seconds short she is so she can add a clip.
- Silences over 0.7 seconds trimmed out
- Burned-in captions: 2 to 4 words per line, plain bold white text with a black outline, lower-middle of the frame, kept out of the bottom 20%. Minimum 1 second on screen per line. Merge any line shorter than that into the next one.
- Optional royalty-free music from assets/music/ at about -22 dB, flat level under the whole video. Do not build ducking in the first version. Add it later only if the flat mix sounds wrong.
- A JSON file with 3 title options, a hook, a description, and a CTA written in her voice

Finished videos go to out/<job_id>/final.mp4 with the JSON beside it.

WRITING RULES FOR THE AI TEXT
- Match her voice using prompts/examples.md
- Send the AI the transcript only. Never send filenames.
- Hook is 8 words or fewer.
- Always add the brokerage disclosure from prompts/disclosure.txt
- Fair Housing rules apply to any content about a property or a location. Describe the place, never the people it suits. No "family-friendly", no "safe area". Her recipe and general content does not need this, so do not let the rule make that copy stiff.
- No hype words. No emojis unless her examples use them.

FAILURES
Fail loudly. If a clip is corrupt, the voice-over is silent, the transcript comes back empty, or the clips and voice lengths are far apart, stop and print a clear message saying what went wrong and which file caused it. Never produce a broken video quietly.

STACK
Python 3.11, ffmpeg through subprocess, faster-whisper with word timestamps, the Anthropic Python SDK. Command line only for now. Ask before adding anything else.

A FastAPI backend and a plain HTML upload page come last, after everything else works. Do not scaffold them early.

HOW YOU WORK
1. Don't code yet. Start by sending me a short plan: file layout, the order you'll build in, and the 3 biggest technical risks you see.
2. After I approve, build one piece at a time in this order: transcribe, assemble, trim silence, captions, music, writer, pipeline. Web upload last.
3. After each piece, run it on the real files in samples/, show me the command and the result, and stop until I say continue.
4. Normalize every clip (resolution, fps, aspect ratio, audio sample rate) before joining.
5. Keep all intermediate files in out/<job_id>/ for debugging.
6. Never commit videos or API keys. Keys go in .env.
7. If something doesn't fit her goals above, say so instead of building it.

Start with step 1: the plan.
