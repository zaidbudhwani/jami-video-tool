"""Step 2: normalize every clip, join in order, fit to the voice length.

Clips are longer than the voice -> cut the end.
Clips are shorter -> hold the last frame and report the shortfall (never loop).
"""
from pathlib import Path

from . import ff
from .config import FPS, HEIGHT, MAX_OVERRUN_RATIO, MAX_SHORTFALL_RATIO, WIDTH
from .errors import JamiError

HDR_TRANSFERS = {"arib-std-b67", "smpte2084"}
# Phone HDR (HLG/PQ) -> normal SDR so colors don't look washed out on YouTube
TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,")
FRAME = (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
         f"crop={WIDTH}:{HEIGHT},setsar=1,fps={FPS},format=yuv420p")
ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def check_clip(clip):
    info = ff.probe(clip)
    video = [s for s in info["streams"] if s.get("codec_type") == "video"]
    if not video:
        raise JamiError("This clip has no video track.", clip)
    if info["duration"] < 0.3:
        raise JamiError(f"Clip is only {info['duration']:.2f}s long. It may be corrupt.", clip)
    return info["duration"], video[0].get("color_transfer") in HDR_TRANSFERS


def normalize(clip, out, hdr, length=None):
    # Rotation metadata is applied automatically by ffmpeg. Clip audio is dropped:
    # the voice-over is the only sound. -xerror makes a corrupt clip fail here.
    vf = (TONEMAP if hdr else "") + FRAME
    trim = ["-t", f"{length:.3f}"] if length else []
    ff.run(["-xerror", "-i", clip, *trim, "-vf", vf, "-an", *ENCODE, out], file=clip,
           what="Normalizing clip (the file may be corrupt)")


SNAP_WINDOW = 3.0   # move a cut up to this far to land between sentences
MIN_SLOT = 1.5      # every clip gets at least this much screen time


def plan_slots(durations, target_len, words):
    """Give every clip a share of the voice so the picture keeps pace with the story.

    Each clip's share is proportional to its length, then each cut is moved to the
    nearest sentence break so a clip changes when she moves on to the next thing.
    """
    total = sum(durations)
    def breaks_after(marks):
        return [words[i + 1]["start"] for i, w in enumerate(words[:-1]) if w["word"].endswith(marks)]

    sentence, comma = breaks_after((".", "?", "!")), breaks_after((",", ";", ":"))
    cuts, acc = [], 0.0
    for d in durations[:-1]:
        acc += d
        ideal = target_len * acc / total
        cut = ideal
        for marks in (sentence, comma):  # prefer a sentence end, else a comma
            near = [b for b in marks if abs(b - ideal) <= SNAP_WINDOW]
            if near:
                cut = min(near, key=lambda b: abs(b - ideal))
                break
        cuts.append(cut)
    edges = [0.0, *cuts, target_len]
    # keep cuts in order, every slot at least MIN_SLOT, and no slot longer than its clip
    for i in range(1, len(edges) - 1):
        edges[i] = max(edges[i], edges[i - 1] + MIN_SLOT)
        edges[i] = min(edges[i], edges[i - 1] + durations[i - 1])
    slots = [edges[i + 1] - edges[i] for i in range(len(durations))]
    if slots[-1] > durations[-1] or slots[-1] < MIN_SLOT * 0.5:
        return None  # couldn't fit cleanly; caller falls back to play-in-order
    return slots


def assemble(clips, target_len, job_dir, words=None):
    job_dir = Path(job_dir)
    norm_dir = job_dir / "normalized"
    norm_dir.mkdir(exist_ok=True)

    checked = [(clip, *check_clip(clip)) for clip in clips]
    total = sum(d for _, d, _ in checked)
    if total < target_len * MAX_SHORTFALL_RATIO:
        raise JamiError(f"Clips add up to {total:.1f}s but the voice-over is {target_len:.1f}s. "
                        f"That's too far apart. Add about {target_len - total:.0f}s of clips.", clips[-1].parent)
    if total > target_len * MAX_OVERRUN_RATIO:
        raise JamiError(f"Clips add up to {total:.1f}s but the voice-over is only {target_len:.1f}s. "
                        f"Most of the footage would be cut. Check the right voice file is in the folder.",
                        clips[-1].parent)

    slots = None
    if words and total > target_len and len(checked) > 1:
        slots = plan_slots([d for _, d, _ in checked], target_len, words)

    normed, used, timeline = [], 0.0, []
    for i, (clip, dur, hdr) in enumerate(checked, 1):
        out = norm_dir / f"{i:02d}.mp4"
        if slots:
            print(f"  {clip.name}: {used:.1f}s-{used + slots[i - 1]:.1f}s of the voice "
                  f"(first {slots[i - 1]:.1f}s of {dur:.1f}s{', HDR->SDR' if hdr else ''})")
            normalize(clip, out, hdr, slots[i - 1])
            timeline.append({"clip": clip.name, "start": round(used, 2), "end": round(used + slots[i - 1], 2)})
            used += slots[i - 1]
        else:
            # Not enough footage to share out: play in order, cut the end / hold last frame
            if used >= target_len:
                print(f"  skipping {clip.name} (voice already covered)")
                continue
            print(f"  normalizing {clip.name} ({dur:.1f}s{', HDR->SDR' if hdr else ''})")
            normalize(clip, out, hdr)
            timeline.append({"clip": clip.name, "start": round(used, 2), "end": round(min(used + dur, target_len), 2)})
            used += dur
        normed.append(out)
    (job_dir / "timeline.json").write_text(__import__("json").dumps(timeline, indent=1), encoding="utf-8")

    listing = job_dir / "concat.txt"
    listing.write_text("".join(f"file 'normalized/{p.name}'\n" for p in normed), encoding="utf-8")
    joined = job_dir / "joined.mp4"
    ff.run(["-f", "concat", "-safe", "0", "-i", listing.name, "-c", "copy", joined.name],
           cwd=job_dir, what="Joining clips")

    shortfall = max(0.0, target_len - total)
    vf = f"tpad=stop_mode=clone:stop_duration={shortfall + 0.1:.3f}," if shortfall else ""
    fitted = job_dir / "video.mp4"
    ff.run(["-i", joined, "-vf", vf + "setpts=PTS-STARTPTS", "-t", f"{target_len:.3f}", *ENCODE, fitted],
           what="Fitting video to voice length")
    return fitted, {"clips_total": round(total, 2), "voice": round(target_len, 2),
                    "cut_from_end": round(max(0.0, total - target_len), 2),
                    "timeline": timeline,
                    "short_by": round(shortfall, 2)}
