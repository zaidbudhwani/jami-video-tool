"""Adjustable look/feel, driven by Jami's feedback.

prefs.json (project root) holds what she chose to remember for all videos.
A remake can add one-off overrides on top. Everything else in config.py stays fixed.
"""
import json

from .config import ROOT

PREFS_FILE = ROOT / "prefs.json"

DEFAULTS = {
    "captions_on": True,
    "caption_size": 78,          # font size on a 1080x1920 frame
    "caption_margin": 0.30,      # distance of captions from the bottom, as a share of height
    "caption_fixes": {},         # {"Jamie": "Jami"}: whole-word replacements
    "pause_gap": 0.7,            # pauses longer than this are cut
    "remove_fillers": True,      # cut "um", "uh"... using Whisper word timings
    "skip_dead_start": True,     # voice-over mode: skip a shaky/black start before each clip settles
    "framing": "auto",           # auto (face-centred crop, else bars) | fill (centre crop) | fit (bars)
    "music_on": True,
    "music_db": -22.0,
}

# Guard rails so a button can't break the brief's rules
LIMITS = {
    "caption_size": (54, 110),
    "caption_margin": (0.21, 0.60),   # never inside the bottom 20%
    "pause_gap": (0.4, 1.5),
    "music_db": (-32.0, -14.0),
}

_current = dict(DEFAULTS)


def clamp(s):
    for k, (lo, hi) in LIMITS.items():
        s[k] = min(hi, max(lo, float(s[k])))
    s["caption_size"] = int(s["caption_size"])
    if s["framing"] not in ("auto", "fill", "fit"):
        s["framing"] = "auto"
    return s


def load_prefs():
    try:
        return json.loads(PREFS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def configure(overrides=None):
    """Called once per run: defaults <- remembered prefs <- this run's overrides."""
    s = {**DEFAULTS, **load_prefs(), **(overrides or {})}
    s["caption_fixes"] = {**load_prefs().get("caption_fixes", {}), **(overrides or {}).get("caption_fixes", {})}
    _current.clear()
    _current.update(clamp(s))
    return dict(_current)


def get(key):
    return _current[key]


def remember(changes):
    """Save changes so future videos use them."""
    prefs = load_prefs()
    fixes = {**prefs.get("caption_fixes", {}), **changes.get("caption_fixes", {})}
    prefs.update({k: v for k, v in changes.items() if k in DEFAULTS and k != "caption_fixes"})
    prefs["caption_fixes"] = fixes
    PREFS_FILE.write_text(json.dumps(clamp({**DEFAULTS, **prefs}), indent=2), encoding="utf-8")
