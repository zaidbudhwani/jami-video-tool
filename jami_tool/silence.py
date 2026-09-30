"""Step 3: cut pauses over 0.7s out of the voice-over, using word timestamps.

The clips are b-roll, not lip-synced, so only the voice is cut. The video is
then built to the trimmed voice length and captions use the trimmed timeline.
"""
import json
from pathlib import Path

from . import ff
from . import settings
from .config import AUDIO_RATE, SILENCE_KEEP


def keep_segments(words, total):
    """Spans of the original voice to keep."""
    gap = settings.get("pause_gap")
    segs = []
    start = max(0.0, words[0]["start"] - SILENCE_KEEP)
    prev_end = words[0]["end"]
    for w in words[1:]:
        if w["start"] - prev_end > gap:
            segs.append((start, prev_end + SILENCE_KEEP))
            start = w["start"] - SILENCE_KEEP
        prev_end = max(prev_end, w["end"])
    segs.append((start, min(total, prev_end + 0.4)))
    return [(round(a, 3), round(b, 3)) for a, b in segs]


def remap(words, segs):
    """Move word times onto the trimmed timeline."""
    out, offset, i = [], 0.0, 0
    for a, b in segs:
        while i < len(words) and words[i]["start"] < b:
            w = words[i]
            out.append({"word": w["word"],
                        "start": round(offset + max(w["start"], a) - a, 3),
                        "end": round(offset + min(w["end"], b) - a, 3)})
            i += 1
        offset += b - a
    return out


def trim_silence(voice, words, job_dir):
    job_dir = Path(job_dir)
    total = ff.probe(voice)["duration"]
    segs = keep_segments(words, total)
    parts = "".join(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[s{i}];" for i, (a, b) in enumerate(segs))
    chain = "".join(f"[s{i}]" for i in range(len(segs)))
    out = job_dir / "voice_trimmed.wav"
    ff.run(["-i", voice, "-filter_complex", f"{parts}{chain}concat=n={len(segs)}:v=0:a=1,aresample={AUDIO_RATE}[a]",
            "-map", "[a]", "-ac", "1", out], file=voice, what="Silence trim")
    new_words = remap(words, segs)
    length = round(sum(b - a for a, b in segs), 3)
    (job_dir / "words_trimmed.json").write_text(json.dumps(new_words, indent=1), encoding="utf-8")
    (job_dir / "silence_cuts.json").write_text(json.dumps(
        {"original": total, "trimmed": length, "kept": segs}, indent=1), encoding="utf-8")
    return out, new_words, length
