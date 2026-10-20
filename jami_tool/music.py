"""Step 5: optional flat music bed, levelled by loudness to sit about 20 LU under her voice. Optional gentle ducking under her voice happens in pipeline.render (setting music_duck, off by default)."""
import re
import subprocess
from pathlib import Path

from . import ff
from . import settings
from .config import AUDIO_EXT, AUDIO_RATE, FFMPEG, MUSIC_DIR, MUSIC_LUFS_OFFSET


def pick_track():
    tracks = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in AUDIO_EXT)
    return tracks[0] if tracks else None


def track_lufs(track, length=None):
    """Integrated loudness in LUFS (how loud it sounds, not how high its peaks are) of the track, or of the first `length`
    seconds of it looped, which is the stretch that actually goes under a video. None if unreadable."""
    seg = ["-stream_loop", "-1", "-t", f"{length:.3f}"] if length else []
    p = subprocess.run([FFMPEG, "-hide_banner", "-nostats", *seg, "-i", str(track), "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    m = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", p.stderr[p.stderr.rfind("Summary:"):])
    return float(m.group(1)) if m else None


def music_bed(track, length, job_dir, name="music_bed.wav"):
    """Loop/trim the track to length and set its loudness so it sits well under her voice (see MUSIC_LUFS_OFFSET).

    Levelled by loudness (LUFS), not by average level: tracks with quiet passages or loud peaks then all sit at the same
    place under the voice. If the loudness cannot be measured, the old average-level method is used as a fallback."""
    track = Path(track)
    target = settings.get("music_db") + MUSIC_LUFS_OFFSET
    lufs = track_lufs(track, length)   # measured on the stretch used: an intro is often quieter than the whole track
    if lufs is None:
        mean = ff.max_volume_db(track).get("mean_volume")
        lufs = mean
    gain = target - lufs if lufs is not None else 0
    out = Path(job_dir) / name
    fade_at = max(0.0, length - 1.5)
    ff.run(["-stream_loop", "-1", "-i", track, "-t", f"{length:.3f}",
            "-af", f"volume={gain:.2f}dB,afade=t=out:st={fade_at:.2f}:d=1.5,aresample={AUDIO_RATE}",
            "-ac", "2", out], file=track, what="Preparing music")
    return out
