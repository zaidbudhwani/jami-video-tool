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


def normalize(clip, out, hdr):
    # Rotation metadata is applied automatically by ffmpeg. Clip audio is dropped:
    # the voice-over is the only sound. -xerror makes a corrupt clip fail here.
    vf = (TONEMAP if hdr else "") + FRAME
    ff.run(["-xerror", "-i", clip, "-vf", vf, "-an", *ENCODE, out], file=clip,
           what="Normalizing clip (the file may be corrupt)")


def assemble(clips, target_len, job_dir):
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

    # Only normalize what will actually be seen
    normed, used = [], 0.0
    for i, (clip, dur, hdr) in enumerate(checked, 1):
        if used >= target_len:
            print(f"  skipping {clip.name} (voice already covered)")
            continue
        out = norm_dir / f"{i:02d}.mp4"
        print(f"  normalizing {clip.name} ({dur:.1f}s{', HDR->SDR' if hdr else ''})")
        normalize(clip, out, hdr)
        normed.append(out)
        used += dur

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
                    "short_by": round(shortfall, 2)}
