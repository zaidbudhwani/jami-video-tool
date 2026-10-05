"""Step 1: voice-over -> word-level transcript (words.json)."""
import json
import sys
from pathlib import Path

from . import ff
from .config import PROMPTS_DIR, WHISPER_MODEL
from .errors import JamiError


def check_voice(voice):
    info = ff.probe(voice)
    if not ff.has_stream(info, "audio"):
        raise JamiError("No audio track to transcribe.", voice)
    vol = ff.max_volume_db(voice)
    if vol.get("max_volume", -91) < -45:
        raise JamiError(f"Audio is silent (peak {vol.get('max_volume')} dB). Check the recording.", voice)
    return info["duration"]


PROMPT = "Jami Gordon, Pinnacle Realty. Um, so, uh, I was like, hmm, let me think."   # shows Whisper that fillers are kept


def hotwords():
    """Towns and terms from prompts/vocabulary.txt, so 'Tiffin' isn't heard as 'Tifton'."""
    try:
        lines = (PROMPTS_DIR / "vocabulary.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    return ", ".join(l.strip() for l in lines if l.strip() and not l.startswith("#"))[:700] or None


def speech_segments(segments):
    """Drop what Whisper makes up over wind, silence or music: no real speech, and it isn't sure of itself either.
    Also drops the case where it just repeats the hint text it was given."""
    for seg in segments:
        text = seg.text.strip()
        if seg.no_speech_prob > 0.8 and seg.avg_logprob < -1.0:
            continue
        if len(text) > 8 and text.lower().rstrip(".") in PROMPT.lower():
            continue
        yield seg


def transcribe(voice, job_dir, reuse=None):
    """reuse = an earlier job folder made from the same files: skip Whisper (remakes)."""
    voice, job_dir = Path(voice), Path(job_dir)
    if reuse and (Path(reuse) / "words.json").exists():
        words = json.loads((Path(reuse) / "words.json").read_text(encoding="utf-8"))
        (job_dir / "words.json").write_text(json.dumps(words, indent=1), encoding="utf-8")
        (job_dir / "transcript.txt").write_text(" ".join(w["word"] for w in words), encoding="utf-8")
        print("  (reusing the transcript from the last version)")
        return words
    check_voice(voice)
    from faster_whisper import WhisperModel  # slow import, only when needed

    model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(voice), language="en", word_timestamps=True, vad_filter=False,
                                   initial_prompt=PROMPT, hotwords=hotwords())
    words = [
        {"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
        for seg in speech_segments(segments) for w in (seg.words or []) if w.word.strip()
    ]
    # Whisper splits "go-to" / phone numbers into "go" "-to"; glue them back
    glued = []
    for w in words:
        if glued and w["word"].startswith("-"):
            glued[-1] = {**glued[-1], "word": glued[-1]["word"] + w["word"], "end": w["end"]}
        else:
            glued.append(w)
    words = glued
    if not words:
        raise JamiError("Transcript came back empty. Whisper heard no words in the audio.", voice)
    (job_dir / "words.json").write_text(json.dumps(words, indent=1), encoding="utf-8")
    (job_dir / "transcript.txt").write_text(" ".join(w["word"] for w in words), encoding="utf-8")
    return words


if __name__ == "__main__":
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    ws = transcribe(sys.argv[1], out)
    print(f"{len(ws)} words, {ws[0]['start']}s -> {ws[-1]['end']}s")
    print(" ".join(w["word"] for w in ws))
