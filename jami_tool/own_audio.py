"""Talking-to-camera mode: no separate voice-over, the clips' own sound is used.

Pauses are cut out of picture and sound together (jump cuts), and anything
longer than one Short is split into parts at sentence breaks.
"""
import math
from pathlib import Path

from . import facecrop, ff, settings, silence, transcribe
from .assemble import ENCODE, FRAME, check_clip
from .config import AUDIO_RATE, FPS, HEIGHT, MAX_SECONDS, TONEMAP, WIDTH

MIN_PART = 15.0  # never make a part shorter than this unless the whole video is


FIT = (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
       f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={FPS},format=yuv420p")


def is_vertical(info):
    v = next(s for s in info["streams"] if s.get("codec_type") == "video")
    w, h = v["width"], v["height"]
    rot = next((abs(int(d.get("rotation", 0))) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if rot in (90, 270):
        w, h = h, w
    return h / w >= 1.5


def normalize_av(clip, out, hdr):
    """Like voice-over mode, but keep the clip's audio (or add silence).

    A person talking to camera must stay in frame: square or landscape clips get a
    crop centred on her face, or are shown whole with black bars if that can't work.
    """
    info = ff.probe(clip)
    mode = settings.get("framing")
    if is_vertical(info) or mode == "fill":
        frame = FRAME
    elif mode == "fit":
        frame = FIT
    else:  # auto: keep her face in a full-screen crop, else show the whole frame
        crop, why = facecrop.plan_crop(clip, info)
        print(f"    framing: {'face-centred crop' if crop else 'whole frame with bars'} ({why})")
        frame = f"{crop},setsar=1,fps={FPS},format=yuv420p" if crop else FIT
    vf = (TONEMAP if hdr else "") + frame
    silent = [] if ff.has_stream(info, "audio") else ["-f", "lavfi", "-i", f"anullsrc=r={AUDIO_RATE}:cl=stereo"]
    maps = ["-map", "0:v:0", "-map", "0:a:0" if not silent else "1:a:0", "-shortest"]
    ff.run(["-xerror", "-i", clip, *silent, *maps, "-vf", vf, *ENCODE,
            "-c:a", "aac", "-b:a", "192k", "-ar", AUDIO_RATE, "-ac", "2", out],
           file=clip, what="Normalizing clip (the file may be corrupt)")


def join(clips, job):
    norm = job / "normalized"
    norm.mkdir(exist_ok=True)
    outs = []
    for i, clip in enumerate(clips, 1):
        dur, hdr = check_clip(clip)
        print(f"  normalizing {clip.name} ({dur:.1f}s{', HDR->SDR' if hdr else ''})")
        out = norm / f"{i:02d}.mp4"
        normalize_av(clip, out, hdr)
        outs.append(out)
    (job / "concat.txt").write_text("".join(f"file 'normalized/{p.name}'\n" for p in outs), encoding="utf-8")
    ff.run(["-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "joined.mp4"],
           cwd=job, what="Joining clips")
    return job / "joined.mp4"


def cut_pauses(job, segs):
    """Keep only the spoken segments, cutting video and audio together."""
    parts = "".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}];"
                    for i, (a, b) in enumerate(segs))
    chain = "".join(f"[v{i}][a{i}]" for i in range(len(segs)))
    graph = f"{parts}{chain}concat=n={len(segs)}:v=1:a=1[v][a]"
    # Long graphs go in a file: Windows caps command lines at ~32k characters
    (job / "cut_graph.txt").write_text(graph, encoding="utf-8")
    ff.run(["-i", "joined.mp4", "-/filter_complex", "cut_graph.txt", "-map", "[v]", "-map", "[a]", *ENCODE,
            "-c:a", "aac", "-b:a", "192k", "-ar", AUDIO_RATE, "trimmed.mp4"], cwd=job, what="Cutting pauses")
    return job / "trimmed.mp4"


def split_points(words, total):
    """Split into the fewest parts under MAX_SECONDS, cutting between sentences."""
    if total <= MAX_SECONDS:
        return [(0.0, total)]
    n = math.ceil(total / MAX_SECONDS)
    # a cut sits halfway through the pause after a sentence (or, failing that, any pause)
    sentence = [(w["end"] + words[i + 1]["start"]) / 2 for i, w in enumerate(words[:-1])
                if w["word"].endswith((".", "?", "!"))]
    anygap = [(w["end"] + words[i + 1]["start"]) / 2 for i, w in enumerate(words[:-1])]
    parts, start = [], 0.0
    while total - start > MAX_SECONDS:
        remaining = math.ceil((total - start) / MAX_SECONDS)
        ideal = start + (total - start) / remaining
        limit = start + MAX_SECONDS
        cut = None
        # prefer a sentence end near the even split; settle for any pause if none is close
        for cands, slack in ((sentence, 8.0), (anygap, 999.0)):
            ok = [c for c in cands if start + MIN_PART <= c <= limit and abs(c - ideal) <= slack]
            if ok:
                cut = min(ok, key=lambda c: abs(c - ideal))
                break
        cut = cut or limit
        parts.append((round(start, 3), round(cut, 3)))
        start = cut
    parts.append((round(start, 3), round(total, 3)))
    return parts


def prepare(clips, job, reuse=None):
    """Returns (video with pauses cut, words on that timeline, parts)."""
    joined = join(clips, job)
    print("1/6 Transcribing what you say on camera...")
    audio = job / "clip_audio.wav"
    ff.run(["-i", joined, "-vn", "-ac", "1", "-ar", "16000", audio], what="Extracting clip audio")
    words = transcribe.transcribe(audio, job, reuse)

    print("2/6 Trimming pauses over 0.7s...")
    total = ff.probe(joined)["duration"]
    segs = silence.keep_segments(words, total)
    trimmed = cut_pauses(job, segs)
    words = silence.remap(silence.clean(words), segs)
    length = ff.probe(trimmed)["duration"]
    print(f"  {total:.1f}s -> {length:.1f}s")
    parts = split_points(words, length)
    if len(parts) > 1:
        print(f"  Too long for one Short, so it will be {len(parts)} parts: "
              + ", ".join(f"{b - a:.0f}s" for a, b in parts))
    return trimmed, words, parts, {"original": round(total, 2), "trimmed": round(length, 2)}
