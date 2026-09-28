"""Find and validate a job folder: ordered clips + exactly one voice-over."""
import re
from pathlib import Path

from .config import AUDIO_EXT, VIDEO_EXT
from .errors import JamiError

ORDER_RE = re.compile(r"^(\d+)")


def find_inputs(folder):
    folder = Path(folder)
    if not folder.is_dir():
        raise JamiError("Folder not found.", folder)
    files = [f for f in folder.iterdir() if f.is_file()]
    clips = [f for f in files if f.suffix.lower() in VIDEO_EXT]
    voices = [f for f in files if f.suffix.lower() in AUDIO_EXT]

    if not clips:
        raise JamiError("No video clips found (.mp4 / .mov).", folder)
    if len(voices) != 1:
        names = ", ".join(v.name for v in voices) or "none"
        raise JamiError(f"Need exactly one voice-over audio file, found {len(voices)}: {names}", folder)

    unordered = [c.name for c in clips if not ORDER_RE.match(c.stem)]
    if unordered:
        raise JamiError(
            "Clip order isn't clear, so I stopped instead of guessing.\n"
            "  Rename clips 01, 02, 03... in the order they should play.\n"
            "  Not numbered: " + ", ".join(sorted(unordered)),
            folder,
        )
    nums = [int(ORDER_RE.match(c.stem).group(1)) for c in clips]
    dupes = sorted({n for n in nums if nums.count(n) > 1})
    if dupes:
        raise JamiError(f"Two clips share the same number {dupes}. Each clip needs its own number.", folder)
    # Long numbers look like phone timestamps (20260922_115221), not an order she chose
    if any(len(ORDER_RE.match(c.stem).group(1)) > 3 for c in clips):
        raise JamiError(
            "Clip names look like camera timestamps, not a play order. Rename them 01, 02, 03...", folder
        )
    clips.sort(key=lambda c: int(ORDER_RE.match(c.stem).group(1)))
    return clips, voices[0]
