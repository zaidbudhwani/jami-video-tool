"""Step 5: optional flat music bed at about -22 dB. No ducking in v1."""
from pathlib import Path

from . import ff
from . import settings
from .config import AUDIO_EXT, AUDIO_RATE, MUSIC_DIR


def pick_track():
    tracks = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in AUDIO_EXT)
    return tracks[0] if tracks else None


def music_bed(track, length, job_dir, name="music_bed.wav"):
    """Loop/trim the track to length and set its average level to MUSIC_DB."""
    track = Path(track)
    mean = ff.max_volume_db(track).get("mean_volume")
    gain = settings.get("music_db") - mean if mean is not None else 0
    out = Path(job_dir) / name
    fade_at = max(0.0, length - 1.5)
    ff.run(["-stream_loop", "-1", "-i", track, "-t", f"{length:.3f}",
            "-af", f"volume={gain:.2f}dB,afade=t=out:st={fade_at:.2f}:d=1.5,aresample={AUDIO_RATE}",
            "-ac", "2", out], file=track, what="Preparing music")
    return out
