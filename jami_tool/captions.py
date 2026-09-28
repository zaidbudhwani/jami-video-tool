"""Step 4: words -> 2-4 word caption lines -> .ass file (burned in by the final render)."""
from pathlib import Path

from .config import CAPTION_MAX_WORDS, CAPTION_MIN_SECONDS, CAPTION_MIN_WORDS, HEIGHT, WIDTH

# Plain bold white, black outline, no animation. Bottom-centre anchored with a
# margin that keeps text out of the bottom 20% and in the lower-middle.
MARGIN_V = int(HEIGHT * 0.30)
STYLE = (f"Style: Default,Arial,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,"
         f"-1,0,0,0,100,100,0,0,1,6,0,2,80,80,{MARGIN_V},1")
BREAK_AFTER = (".", ",", "?", "!", ";", ":")

# Burned in during the final render. Uses the bare filename with cwd=job_dir,
# which avoids Windows drive-letter escaping inside ffmpeg filters.
FILTER = "subtitles=captions.ass"


def group_lines(words):
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 0
        enough = len(cur) >= CAPTION_MIN_WORDS
        if len(cur) >= CAPTION_MAX_WORDS or (enough and (w["word"].endswith(BREAK_AFTER) or gap > 0.5)):
            lines.append(cur)
            cur = []
    if cur:
        if lines and len(cur) < CAPTION_MIN_WORDS:
            lines[-1].extend(cur)
        else:
            lines.append(cur)

    timed = []
    for i, ln in enumerate(lines):
        # stay up until the next line starts (no flicker), but don't linger in pauses
        end = lines[i + 1][0]["start"] if i + 1 < len(lines) else ln[-1]["end"] + 0.3
        end = min(end, ln[-1]["end"] + 0.6)
        timed.append({"text": " ".join(w["word"] for w in ln), "start": ln[0]["start"], "end": end})

    # Brief: any line under 1s merges into the next one
    merged = []
    for ln in timed:
        if merged and merged[-1]["end"] - merged[-1]["start"] < CAPTION_MIN_SECONDS:
            prev = merged.pop()
            ln = {"text": prev["text"] + " " + ln["text"], "start": prev["start"], "end": ln["end"]}
        merged.append(ln)
    if len(merged) > 1 and merged[-1]["end"] - merged[-1]["start"] < CAPTION_MIN_SECONDS:
        last = merged.pop()
        merged[-1] = {"text": merged[-1]["text"] + " " + last["text"],
                      "start": merged[-1]["start"], "end": last["end"]}
    for ln in merged:
        ln["end"] = max(ln["end"], ln["start"] + CAPTION_MIN_SECONDS)
    return merged


def _ts(t):
    m, s = divmod(max(t, 0), 60)
    h, m = divmod(int(m), 60)
    return f"{h}:{m:02d}:{s:05.2f}"


def rows(text):
    """A merged caption can exceed 4 words; stack it as balanced rows of <= 4."""
    w = text.split()
    n = -(-len(w) // CAPTION_MAX_WORDS)  # ceil
    size = -(-len(w) // n)
    return r"\N".join(" ".join(w[i:i + size]) for i in range(0, len(w), size))


def write_ass(words, job_dir):
    lines = group_lines(words)
    body = "\n".join(
        f"Dialogue: 0,{_ts(l['start'])},{_ts(l['end'])},Default,,0,0,0,,"
        + rows(l["text"].replace("{", "(").replace("}", ")"))
        for l in lines)
    ass = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {WIDTH}\nPlayResY: {HEIGHT}\nWrapStyle: 0\n\n"
           "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
           "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,"
           f"MarginL,MarginR,MarginV,Encoding\n{STYLE}\n\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + body + "\n")
    path = Path(job_dir) / "captions.ass"
    path.write_text(ass, encoding="utf-8")
    return path, lines
