# Demo day: showing a half-finished product

One page. About 12 minutes of showing, plus questions. The tool is real and works, but parts of it have not been tried on a real
phone or on a computer other than Zaid's, so the plan is: show what is solid, say plainly what is not, and always have a backup.

## Start-of-day checklist (do it an hour before, not at the door)

1. Laptop **plugged in**, **lid open** (or Windows' lid action set to *Do nothing*), Wi-Fi on. Close other heavy programs.
2. `venv\Scripts\python check_setup.py --api` from the project folder: no FAIL lines, and "Claude key works". Two warnings are expected until decided: `HELP_CONTACT` not set in `.env` (fill it in so errors say whom to text) and no website in `prompts\contact.txt`. (If the key has no credit, the demo still works, with plainer titles: say so if asked.)
3. For the plan below use **Start Video Maker.bat** (this computer only, no internet link needed). Use **Start Website.bat** only if you want to show it on a phone, and then do step 4.
4. Phone shown to the room: open the link on **cellular**, sign in, make sure it loads. Remember a restarted tunnel gives a **new link**.
5. Have the **sample clips** ready to pick: `samples\recipe` (3 clips and a voice, about 1 minute to make) is the live one. The 11-clip tour takes about 2.5 minutes and the 150-second talking video about 4.5 minutes: do not make those live.
6. Open the **backup videos** folder: `C:\Users\zaidl\Jami Gordon\Demo backup videos` (the house tour with her clips moved, the house tour in her own order, the smoothie recipe, the three-part home value talk, and `Titles and captions.txt`). Keep it open in a window.
7. Make sure the **example** works: on the upload page, **See an example of a finished video** should play a finished video with its captions. (It uses the finished video named in `out\_demo.txt`; if the button is missing the file is missing.)
8. Know your numbers: a video takes 2 to 4 minutes; the AI costs about 2 to 10 cents a video; it is for her to review, nothing posts.

## The order to show things in

1. **The problem (30 s).** "Jami films clips on her phone and a voice-over, then spends hours editing and writing four captions."
2. **The example (1 min), the safe start.** Tap **See an example of a finished video**. Play it. Point at the plain bold white captions: "this is her raw style: no effects, no transitions, no AI footage, her own clips and her own voice."
3. **Make one live (about 2 minutes of waiting).** Pick the three recipe clips and voice, tap **Make my video**. While it works, talk: it listens to her words, cuts the long pauses, adds captions, matches clips to what she says. Do not stare at the progress bar.
4. **The result page.** Show, in this order: the video; a caption tab per platform with **Copy**; three titles; **Before you post** checklist; **Which clip is where**; **What I did**. Say: "she reviews everything, nothing posts by itself."
5. **A smart touch (1 min).** Show **Check these words** or **You mention things I couldn't show** (use the saved house tour or the backup). Say this is where the tool tells her what to double-check.
6. **Change something (1 min).** **Not quite right?** make the captions a little bigger, or fix a word, and **Remake video**. It is quicker because it reuses the transcript.
7. **Post pack and posting record (1 min).** Download the **Post pack** (video, captions file, cover, text). Show **My videos** and **Posted it?**: "her own record against her goal of 3 to 5 a week."
8. **Long talking video (30 s, from the backup).** Play one of the "Home value" parts: "a 150-second talking video is split into three Shorts at natural pauses."
9. **Shorts from a long video (30 s, from a saved result, not live).** Open a finished Shorts video: "one long talking video in, a few Shorts out, and the YouTube post for the long video: titles, description with chapters, captions file." Say it comes from Jami's email: YouTube first, the same clips reused on TikTok and Reels. Do not run it live: it takes about 3 minutes even for the 150-second sample, and a real 10-minute video about 6.
10. **Close.** "What is left is real-world testing and a few decisions" (see below), and ask for those decisions.

## What to say

- "It makes the video and the words. She decides what gets posted, and posts it herself."
- "It uses her clips and her voice only. Captions are plain; no effects."
- "If the AI is down, a video is still made; titles are plainer and a note says so."
- "Copy about a home describes the home, never who it suits; it flags words like that for her to look at." (A check, not legal advice.)
- "A few small pictures from her clips go to an AI service to line the clips up with her words. She can switch that off per video."

## What NOT to promise

- Posting for her, scheduling posts, or logging in to TikTok, YouTube, Instagram or Facebook. The tool never does and has no posting connection.
- That it works perfectly on her iPhone (recording a voice-over in the browser, Save to my phone and Add to Home Screen have not been tried on a real iPhone), or that a 150 MB upload from a phone on cellular works through the link (not yet tried).
- That it is always on or has a permanent address (it lives on this laptop; the free link changes every restart).
- Videos longer than 60 seconds (3 minutes is a decision, not a feature yet). The Shorts from a long video are each under 60 seconds.
- That the AI's choice of moments or its YouTube post has been tried on her own videos. It has not been tried yet: she approved Claude on 19 Oct 2026, so this can now be run on her real videos (a few cents each), but until it has been, her real long videos only had the plain, no-AI picks. A real phone uploading a long video, and videos over about 30 minutes, are also untried.
- Facebook CRM auto-posts (listings and market updates). She asked to keep those separate; the tool does not touch them.
- That clip matching is always right (it is judged by an AI and varies a little between runs; the page flags what looks wrong).
- That the disclosure or brokerage line is settled (it is switched off until Pinnacle's compliance gives the wording).
- Support after the class (not decided).
- Any date for fixes below.

## If something fails

| What happens | Do this |
|---|---|
| The live video is slow or stuck | Say "this normally takes about a minute for this set", keep talking, and after 3 minutes switch to the finished backup in the **Demo backup videos** folder and the saved example. Never wait in silence. |
| "Didn't finish" screen | Tap **Make it again** once. If it fails again, go to the backups. |
| The page won't open | Check the black window is open and the website is running; start **Start Video Maker.bat** again and open http://localhost:8000. Otherwise show the **example** and the backup videos. |
| The phone link is dead or the link changed | Use the laptop on localhost instead. Read the new link from `current-link.txt` for next time. |
| No Claude credit or key problem | Carry on: titles are plainer and the page says so. Explain that is the built-in fallback. |
| Sign-in problem | On this computer use **Forgot password?** on the sign-in page (only works here). |
| Everything is down | Play the backup videos, show `Titles and captions.txt`, and describe the screens from the example view. |

## Known rough edges (known, not fixed; say so if asked)

These came out of a review and were left alone on purpose before the demo:

- **Footage far longer than the voice-over:** the tool stops with a plain message only when her clips are more than 12 times the voice length (`MAX_OVERRUN_RATIO`). Below that the extra footage is trimmed and the page says "Cut about X of unused footage"; a wrong voice file is caught by a length check and a visible note.
- **Old upload route:** the original single-request upload used by scripts has no total-size or free-disk check. The page does not use it. Not removed because scripts may still call it.
- **Sign-in lockout:** five wrong tries for one name pause that name for a minute, whichever address they come from. A trade-off, left as is.
- **Signing out everywhere on a stolen cookie:** an existing sign-in cookie cannot be revoked on its own (changing the password does sign everyone out). A proper fix needs a change to the accounts file.
- **The "copy prompt" text** (for the no-key flow) is visible to the owner on purpose.
- **Layout polish not done:** one shared top bar with an account menu across My videos and the Team page; a more prominent voice-over record button and microphone hint; a sticky Remake button and collapsed "More options" in the change panel; a jump bar and collapsed Post pack on the three-part page; "Which clip is where" and "What the captions say" as collapsible rows; "What I did" grouped into "Done for you" and "Worth knowing"; a one-button posting reminder; two-line title cut-off and a Draft or Reviewed explainer on My videos; folding the three hint sentences into step 1.
- **Not tested yet:** real iPhone and Android, the real 150 MB tunnel upload, a Mac, a clean Windows computer, the Docker image, the YouTube report against real data.

## Open decisions to ask for (Zaid and Jami)

1. **Always-on host:** keep the laptop, a named tunnel with a domain, or a small cloud server?
2. **Length:** stay under 60 seconds, or allow up to 3 minutes?
3. **Clip moving:** keep it on, or turn it off so her order is never changed?
4. **Pinnacle compliance line:** the exact disclosure or brokerage wording.
5. **Support after the class:** who answers her texts, watches the Claude credit and does the monthly check.
