"""Fixed settings. Jami never touches these."""
import glob
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out"
MUSIC_DIR = ROOT / "assets" / "music"
PROMPTS_DIR = ROOT / "prompts"

WIDTH, HEIGHT, FPS = 1080, 1920, 30
AUDIO_RATE = 48000
MAX_SECONDS = 59.5            # YouTube Shorts limit is 60s; keep a margin

SILENCE_GAP = 0.7             # gaps longer than this get trimmed
SILENCE_KEEP = 0.25           # breathing room left on each side of a cut

CAPTION_MIN_WORDS, CAPTION_MAX_WORDS = 2, 4
CAPTION_MIN_SECONDS = 1.0

MUSIC_DB = -22.0
VOICE_LUFS = -14.0            # YouTube's playback loudness

# Clips vs voice length sanity checks ("far apart" = fail loudly)
MAX_SHORTFALL_RATIO = 0.5     # clips cover less than half the voice -> fail
MAX_OVERRUN_RATIO = 6.0       # clips more than 6x the voice -> fail

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5")

# Phone HDR (HLG/PQ) -> normal SDR so colors don't look washed out on YouTube
HDR_TRANSFERS = {"arib-std-b67", "smpte2084"}
TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,")

VIDEO_EXT = {".mp4", ".mov", ".m4v"}
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac"}


def _find(tool: str) -> str:
    found = shutil.which(tool)
    if found:
        return found
    # winget installs ffmpeg here but the PATH change needs a new shell
    local = os.environ.get("LOCALAPPDATA", "")
    hits = glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "*", "bin", tool + ".exe"))
    if hits:
        return hits[0]
    raise SystemExit(f"ERROR: {tool} not found. Install ffmpeg and add it to PATH.")


FFMPEG = _find("ffmpeg")
FFPROBE = _find("ffprobe")
