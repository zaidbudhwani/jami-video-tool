"""Small helpers for the result and upload pages: the trust line, saved settings in plain words, the review timer
and the first-run tips. Everything here reads files the pipeline or the website already saved; nothing is guessed and
nothing is sent anywhere.

- trust_line(job_dir, report): "I matched 9 of the 11 things you talk about to a clip. 2 had no footage." from the
  saved clip-matching scores (match/scores.json), with the same rules as the "You mention things I couldn't show" panel.
- saved_words(prefs): her remembered settings (settings.REMEMBER_KEYS + caption fixes) as plain lines.
- add_review_time / review_minutes: the "Time my review" stopwatch, one small file per video (out/<job>.review.json).
- tips_seen / mark_tips_seen: the three first-run tips, shown once per account (out/tips_seen.json).
"""
import json
import threading
from datetime import datetime
from pathlib import Path

REVIEW_MAX_SECONDS = 4 * 3600   # one timed session longer than this is a timer left running, not a review
_lock = threading.Lock()


# ---------- the trust line ----------
def _talked_about(texts, times):
    """Indexes of the phrases that are 'things she talks about': the same filter the not-shown panel uses
    (3+ words, not a greeting or a call to action, not an opinion), without its 'dwell 2 s' rule."""
    from jami_tool import match
    keep = []
    for j, text in enumerate(texts):
        t = (text or "").strip()
        if len(t.split()) < 3 or match.FILLER_PHRASE.search(t) or match.ABSTRACT.search(t):
            continue
        keep.append(j)
    return keep


def trust_line(job_dir, report, own=None):
    """{'kind': 'matched'|'even'|'none', 'talked', 'matched', 'no_footage', 'text'} or None (talking-to-camera and
    long-video modes have no clips to match, so there is nothing to say)."""
    if not isinstance(report, dict) or report.get("mode") != "voice":
        return None
    cm = report.get("clip_match") or {}
    settings = {**(report.get("settings") or {}), **(own or {})}   # own: the one-off upload choices (privacy)
    try:
        data = json.loads((Path(job_dir) / "match" / "scores.json").read_text(encoding="utf-8"))
        texts, scores = data["phrases"], data["scores"]
        times = data.get("phrase_times") or [None] * len(texts)
    except (OSError, ValueError, KeyError, TypeError):
        data = None
    if data is None or not cm or not texts:
        why = ("you asked me to keep your pictures private" if settings.get("privacy") == "private"
               else "you asked for equal time" if settings.get("match_clips") is False
               else "clip matching didn't run")
        return {"kind": "none", "talked": None, "matched": None, "no_footage": None,
                "text": f"I didn't match clips to your words for this video ({why}), so each clip was given equal time."}
    from jami_tool import match
    best = [-1.0] * len(texts)
    for clip in scores or []:
        for row in clip or []:
            if not isinstance(row, list) or len(row) != len(texts):
                continue
            best = [max(b, float(x)) for b, x in zip(best, row)]
    idx = [j for j in _talked_about(texts, times) if best[j] >= 0]
    talked = len(idx)
    missing = sum(1 for j in idx if best[j] < match.NOT_SHOWN_BELOW)
    matched = talked - missing
    if not talked:
        return {"kind": "even" if not cm.get("used") else "matched", "talked": 0, "matched": 0, "no_footage": 0,
                "text": "I couldn't find clear things you talk about to match to a clip, so check the clips yourself."}
    things = "thing you talk about" if talked == 1 else "things you talk about"
    if talked == 1:
        text = "I matched the one thing you talk about to a clip." if matched else "The one thing you talk about had no footage."
    else:
        text = f"I matched {matched} of the {talked} {things} to a clip."
        if missing:
            text += f" {missing} had no footage."
    if not cm.get("used"):
        text += " Matching wasn't clearly better than giving each clip equal time, so that is what I did."
        kind = "even"
    else:
        kind = "matched"
    return {"kind": kind, "talked": talked, "matched": matched, "no_footage": missing, "text": text}


# ---------- remembered settings in plain words ----------
def saved_words(prefs):
    """Her remembered choices as plain lines. Only what differs from the built-in normal settings."""
    from jami_tool import settings as S
    d, p, out = S.DEFAULTS, prefs or {}, []

    def changed(k):
        return k in p and p[k] != d.get(k)

    if changed("captions_on") and p["captions_on"] is False:
        out.append("Captions off")
    if changed("caption_size"):
        out.append("Bigger captions" if p["caption_size"] > d["caption_size"] else "Smaller captions")
    if changed("caption_margin"):
        out.append("Captions higher up" if p["caption_margin"] > d["caption_margin"] else "Captions lower down")
    if changed("pause_gap"):
        out.append("More pauses cut (snappier)" if p["pause_gap"] < d["pause_gap"] else "More pauses kept (more natural)")
    if changed("remove_fillers") and p["remove_fillers"] is False:
        out.append('Keep the "um"s and "uh"s')
    if changed("skip_dead_start") and p["skip_dead_start"] is False:
        out.append("Keep the start of each clip")
    if changed("stabilize") and p["stabilize"] is False:
        out.append("Always start each clip at the beginning")
    if changed("framing"):
        out.append({"fit": "Show the whole frame", "fill": "Fill the screen, centered crop"}.get(p["framing"],
                                                                                              "Fill the screen, centered on me"))
    if changed("denoise") and p["denoise"] is True:
        out.append("Remove background noise")
    if changed("music_on") and p["music_on"] is False:
        out.append("No music")
    elif changed("music_db"):
        out.append("Louder music" if p["music_db"] > d["music_db"] else "Quieter music")
    fixes = p.get("caption_fixes") or {}
    for wrong, right in list(fixes.items())[:3]:
        out.append(f'Spell "{wrong}" as "{right}" in captions')
    if len(fixes) > 3:
        out.append(f"{len(fixes) - 3} more word fix{'es' if len(fixes) - 3 > 1 else ''} for captions")
    return out


# ---------- the review timer ----------
def _review_file(out_dir, job_id):
    return Path(out_dir) / f"{job_id}.review.json"   # starts with '<job>.': deleted with the video


def add_review_time(out_dir, job_id, seconds, user):
    """One timed session. Returns the video's total timed minutes. Raises ValueError on a bad number."""
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not (1 <= seconds <= REVIEW_MAX_SECONDS):
        raise ValueError("seconds")
    f = _review_file(out_dir, job_id)
    with _lock:
        try:
            sessions = json.loads(f.read_text(encoding="utf-8")).get("sessions", [])
        except (OSError, ValueError, AttributeError):
            sessions = []
        sessions.append({"seconds": int(round(seconds)), "user": user,
                         "ended": datetime.now().isoformat(timespec="seconds")})
        f.write_text(json.dumps({"sessions": sessions}), encoding="utf-8")
    return review_minutes(out_dir, job_id)


def review_minutes(out_dir, job_id):
    """Total timed review minutes for one version, or None when she never timed it."""
    try:
        sessions = json.loads(_review_file(out_dir, job_id).read_text(encoding="utf-8")).get("sessions", [])
    except (OSError, ValueError, AttributeError):
        return None
    total = sum(s.get("seconds", 0) for s in sessions if isinstance(s, dict) and isinstance(s.get("seconds"), (int, float)))
    return round(total / 60, 1) if total > 0 else None


# ---------- first-run tips ----------
def _tips_file(out_dir):
    return Path(out_dir) / "tips_seen.json"


def tips_seen(out_dir, user):
    try:
        return user in json.loads(_tips_file(out_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False


def mark_tips_seen(out_dir, user):
    f = _tips_file(out_dir)
    with _lock:
        try:
            seen = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(seen, dict):
                seen = {}
        except (OSError, ValueError):
            seen = {}
        seen.setdefault(user, datetime.now().isoformat(timespec="seconds"))
        f.write_text(json.dumps(seen), encoding="utf-8")
