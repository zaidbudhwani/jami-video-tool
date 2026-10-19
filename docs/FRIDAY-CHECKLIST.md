# Friday 23 Oct 2026: what a person must check (a phone and about 40 minutes)

Everything the computer can check has been checked (see `docs/HANDOVER.md`). These four things need a real phone, a real
ear and a person watching. Do them **Wednesday or Thursday**, not on Friday morning. Tick each box only after you have seen it.
If one fails, write what happened under it and tell the team; do not fix code on Thursday night.

"About 20 minutes per video" is a **target** (her goal, from 2 to 4 hours today). It has **not been measured**. Say "target" on Friday.

## 1. A full iPhone run: upload, render, correction, Save to Photos  (about 15 minutes)

Use the phone's own browser, on **cellular** (Wi-Fi off) so the public link is what is tested. Start from `Start Website.bat`
and read the link from the window (it changes at every restart). Use the three smoothie clips (`samples\recipe`) and its voice file, copied to the phone.

- [ ] The link opens, the page looks right, sign-in works (the eye button shows the password while held).
- [ ] Pick the 3 clips and the voice-over from Photos/Files. The thumbnails and lengths appear.
- [ ] (Optional) Record a short voice-over in the page instead. Note whether the phone asks for the microphone and whether it works.
- [ ] Make the video. The progress page moves through its steps; the screen does not need to stay awake the whole time (note what happens if it locks).
- [ ] The result page shows the video. It plays on the phone, with sound.
- [ ] Type a correction (for example "make the captions bigger") or tap **Bigger**, then **Remake video**. The new version has bigger captions.
- [ ] Tap **Save to my phone**. The video appears in Photos, plays there, and is vertical with captions.
- [ ] (Optional) **Add to Home Screen**: the icon appears and opens the site.

Write down what the phone did that surprised you: ______________________________

## 2. An interrupted upload, and recovery  (about 10 minutes)

- [ ] Start uploading about 150 MB of clips over cellular. At roughly half way, turn on **Airplane mode** for 20 seconds, then turn it off.
- [ ] The page recovers by itself or says plainly what to do, and **carries on from where it stopped** (it does not start from zero).
- [ ] The upload finishes and the video is made.
- [ ] Do it again, but close the browser tab at half way and open the link again. Say what you see (the upload cannot resume after a closed tab unless the page offers it).

## 3. Watch the saved video with sound  (about 5 minutes)

Watch the video you saved to Photos, full screen, headphones on, then on the phone speaker.

- [ ] Her voice is clear and is the main thing. The music (if any) is a quiet bed under it and never competes.
- [ ] No clicks or pops at the cuts, no distortion on loud words.
- [ ] The captions match what is said, are readable, and stay clear of the bottom buttons.
- [ ] The clip on screen matches what she is saying. Note any moment that does not: ______________________
- [ ] It looks like her raw style: no effects, no transitions, no zooms.

## 4. A frozen demo version and a finished backup  (about 10 minutes)

- [ ] Decide the demo version and **freeze it**: in the project folder run `git status` (it must say "working tree clean"), then
      `git tag demo-2026-10-23` and write the commit id here: ______________. After this, no new changes until after Friday.
- [ ] Run `venv\Scripts\python check_setup.py` (no "to fix") and `venv\Scripts\python tests\run_all.py` (all pass) on the frozen version.
- [ ] Open `Start Video Maker.bat`: **See an example** plays.
- [ ] Make the 3-clip smoothie video once, start to finish, on the frozen version, so you know the real time it takes: ____ minutes.
- [ ] The backup: the folder `Demo backup videos` is on the laptop **and on the phone**, and one finished video plays from the phone.
- [ ] The laptop is plugged in, set not to sleep, lid open (or the lid action is "Do nothing"), Wi-Fi on, notifications off.
- [ ] The Claude key is on for the live make (she approved Claude on 19 Oct); the OpenRouter line in `.env` is deleted.
- [ ] You can say, without looking: what is proven, what is not (iPhone and a clean install if you have not done them), and that nothing posts by itself.

## After Friday (not before)

Timed sessions with Jami (a stopwatch, a few real videos); new house tours with a person-made answer key and houses the tool has never
seen; installing it on her laptop; horizontal output for longer YouTube videos.
