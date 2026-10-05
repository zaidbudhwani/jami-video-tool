"""Step 6: transcript -> titles, hook, description, CTA in Jami's voice.

Only the transcript goes to the AI (never filenames). The disclosure is added
by code, not trusted to the model. Output is checked and retried once.
"""
import json
import os
import re
import sys
from pathlib import Path

from .config import CLAUDE_MODEL, PROMPTS_DIR
from .errors import JamiError

HYPE = ["amazing", "stunning", "breathtaking", "incredible", "gorgeous", "spectacular", "must-see",
        "must see", "dream home", "won't last", "don't miss", "unbelievable", "jaw-dropping",
        "game changer", "game-changer", "ultimate", "insane", "epic", "mind-blowing", "luxurious"]
FAIR_HOUSING = ["family-friendly", "family friendly", "safe area", "safe neighborhood", "safe community",
                "perfect for families", "great for kids", "ideal for families", "school",
                "exclusive", "empty nester", "young professionals", "retirees", "bachelor",
                "master bedroom", "walking distance to church", "christian", "integrated", "senior",
                "family neighborhood", "kid-friendly", "kid friendly", "good for kids", "growing family", "empty nest",
                "mother-in-law", "mother in law", "man cave", "adult community", "no children", "no kids", "handicap",
                "walk to church", "near church", "safe for", "safest", "prestigious", "desirable neighborhood",
                "exclusive neighborhood", "low crime", "bad neighborhood", "good neighborhood"]
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")

# Jami (2 Oct 2026): YouTube is home base; the same vertical clip is reused on the other
# platforms "with a different caption for each".
PLATFORMS = {
    "youtube_shorts": "YouTube Shorts",
    "tiktok": "TikTok",
    "instagram_reels": "Instagram Reels",
    "facebook_reels": "Facebook Reels",
}

TOOL = {
    "name": "video_copy",
    "description": "Return the YouTube Short copy.",
    "input_schema": {
        "type": "object",
        "properties": {
            "topic": {"type": "string", "enum": ["property_or_location", "general"],
                      "description": "property_or_location if it is about a home, land, a town or an area. "
                                     "general for recipes, tips, personal life."},
            "titles": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3},
            "hook": {"type": "string", "description": "8 words or fewer"},
            "description": {"type": "string"},
            "cta": {"type": "string"},
            "captions": {
                "type": "object",
                "description": "The same video posted on each platform, with a caption written for that platform.",
                "properties": {p: {"type": "string"} for p in PLATFORMS},
                "required": list(PLATFORMS),
            },
        },
        "required": ["topic", "titles", "hook", "description", "cta", "captions"],
    },
}


def has_key():
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    return os.getenv("ANTHROPIC_API_KEY", "") not in ("", "your_key_here")


def load_prompts():
    disc = (PROMPTS_DIR / "disclosure.txt").read_text(encoding="utf-8").strip()
    if "REPLACE THIS FILE" in disc:
        disc = ""  # optional: Jami says her posts don't need one (it's mostly for print material)
    examples = (PROMPTS_DIR / "examples.md").read_text(encoding="utf-8")
    if "(paste her real" in examples:
        print("  WARNING: prompts/examples.md still has empty sections. Voice matching will be weaker.")
    return disc, examples


PROPERTY_HINTS = ("bedroom", "bathroom", "acre", "listing", "house", "home", "property", "garage", "basement", "yard", "deck")


def looks_like_property(transcript):
    """The Fair Housing check must not depend on the AI labelling the video correctly."""
    low = transcript.lower()
    return sum(w in low for w in PROPERTY_HINTS) >= 3


def known_places():
    """Town and county names from prompts/vocabulary.txt (capitalised entries other than her own name)."""
    try:
        lines = (PROMPTS_DIR / "vocabulary.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [l.strip() for l in lines if l.strip() and l.strip()[0].isupper() and not l.startswith("#")
            and l.strip() not in ("Jami", "Pinnacle Realty")]


def _words_of(text):
    """Plain text plus hashtags split into words ('#CedarRapidsHomes' -> 'Cedar Rapids Homes')."""
    tags = " ".join(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", t) for t in re.findall(r"#(\w+)", text))
    return (text + " " + tags).lower()


def invented_places(copy_text, transcript):
    """Towns the copy names that she never said (a Solon tour hashtagged #CedarRapids)."""
    said, mine = transcript.lower(), _words_of(copy_text)
    return [p for p in known_places() if re.search(rf"\b{re.escape(p.lower())}\b", mine)
            and not re.search(rf"\b{re.escape(p.lower())}\b", said)]


def build_prompt(transcript, examples, fix_notes=None):
    p = f"""You write the YouTube Shorts copy for Jami Gordon, a real estate Broker Associate.
She reviews everything before posting. Write routine copy only: titles, hook, description, CTA.

Her real writing, to match her voice:
<examples>
{examples}
</examples>

Rules:
- Sound like her: warm, plain, conversational, a little personal. Raw and authentic, never salesy.
- No hype words (amazing, stunning, must-see, dream home, etc).
- Emojis only if her examples use them.
- Hook: 8 words or fewer. It is spoken/shown in the first second, so make it concrete.
- Description: 2-4 short sentences based only on what she says. Do not invent facts.
- Never say or imply the home is for sale, sold, just listed, under contract, price-reduced or having an open house,
  and never give a price, square footage or room counts, unless she says it in the transcript. A tour video is not
  necessarily a listing.
- CTA: one short, low-pressure line.
- Captions: one ready-to-paste caption per platform for the SAME video. Same facts, different shape:
  - youtube_shorts: 1-2 sentences, searchable (place name + what it is), then 2-3 hashtags including #Shorts.
  - tiktok: one short, casual line (under 150 characters) plus 3-5 hashtags.
  - instagram_reels: 2-4 short lines with line breaks, a soft CTA, then a blank line and 3-5 hashtags (no more than 5).
  - facebook_reels: 2-3 friendly sentences like she'd write to people who know her, CTA with how to reach
    her if she gives it in the transcript, at most 2 hashtags.
  Hashtags: specific and real (place, topic), lowercase or CamelCase, no hype tags. Only name towns or counties she
  names in the transcript: never add a nearby town she did not say. All rules above apply.
- If the video is about a property, land, a town or an area, follow Fair Housing rules: describe the place,
  never the people it suits (no "family-friendly", "safe area", "perfect for retirees", schools as a people cue).
  Never mention schools or school districts anywhere (titles, captions, hashtags), even if she says them.
  For recipes, tips and personal life this rule does not apply; keep that copy relaxed and natural.

Transcript of her voice-over:
<transcript>
{transcript}
</transcript>"""
    if fix_notes:
        p += "\n\nYour previous attempt broke these rules. Fix them:\n- " + "\n- ".join(fix_notes)
    return p


# Claims a listing video could make that she may never have said. Only allowed if they are in her words.
UNSAID_CLAIMS = [r"for sale", r"just listed", r"new listing", r"\bsold\b", r"price reduc\w*", r"open house", r"under contract",
                 r"\bpending\b", r"sq\.? ?ft", r"square f\w+", r"\$\s?\d"]


def unsaid_claims(copy_text, transcript):
    """Status/price claims in the copy that her own words don't contain."""
    said, found = transcript.lower(), []
    for pat in UNSAID_CLAIMS:
        for m in re.finditer(pat, copy_text.lower()):
            if not re.search(pat, said):
                found.append(m.group(0).strip())
    return sorted(set(found))


def check(copy, examples, transcript=""):
    # The model sometimes leaves a field out; ask again rather than crash on it
    missing = [k for k in TOOL["input_schema"]["required"] if not copy.get(k)]
    missing += [f"captions.{p}" for p in PLATFORMS if not (copy.get("captions") or {}).get(p)]
    if missing:
        return ["These parts were missing, include every one: " + ", ".join(missing)]
    problems = []
    if len(copy["hook"].split()) > 8:
        problems.append(f"Hook has {len(copy['hook'].split())} words, max is 8: {copy['hook']!r}")
    text = " ".join([*copy["titles"], copy["hook"], copy["description"], copy["cta"],
                     *copy.get("captions", {}).values()])
    low = text.lower()
    problems += [f"Hype word used: {w!r}" for w in HYPE if w in low]
    if copy["topic"] == "property_or_location" or looks_like_property(transcript):
        problems += [f"Fair Housing risk: {w!r}" for w in FAIR_HOUSING if w in low]
    # Platform limits: a title past 100 characters is cut by YouTube; Instagram and Facebook want a few focused tags
    problems += [f"Title is {len(t)} characters, keep it under 95: {t!r}" for t in copy["titles"] if len(t) > 95]
    caps = copy.get("captions", {})
    for key, most in (("instagram_reels", 5), ("facebook_reels", 2), ("tiktok", 5)):
        n = len(re.findall(r"#\w+", caps.get(key, "")))
        if n > most:
            problems.append(f"{key} has {n} hashtags, use at most {most}.")
    if EMOJI.search(text) and not EMOJI.search(examples):
        problems.append("Emojis used, but her examples don't use them.")
    if transcript:
        problems += [f"Says {w!r} but she never said that in the video. Only use facts from her words."
                     for w in unsaid_claims(text, transcript)]
        problems += [f"Names {p!r}, but she never said that place. Only use places she names." for p in invented_places(text, transcript)]
    return problems


def write_copy(transcript, job_dir):
    from anthropic import Anthropic
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key or key == "your_key_here":
        raise JamiError("No Anthropic API key. Copy .env.example to .env and put the key in it.", ".env")
    if not transcript.strip():
        raise JamiError("Transcript is empty, nothing to write copy from.")
    disclosure, examples = load_prompts()

    # Keys that aren't tied to one workspace need the workspace named on every request
    workspace = os.getenv("ANTHROPIC_WORKSPACE_ID", "").strip()
    client = Anthropic(default_headers={"anthropic-workspace-id": workspace} if workspace else None)
    notes = None
    for attempt in (1, 2, 3):
        msg = client.messages.create(
            model=CLAUDE_MODEL, max_tokens=2048, tools=[TOOL],
            tool_choice={"type": "tool", "name": "video_copy"},
            messages=[{"role": "user", "content": build_prompt(transcript, examples, notes)}],
        )
        copy = next(b.input for b in msg.content if b.type == "tool_use")
        notes = check(copy, examples, transcript)
        if not notes:
            break
        print(f"  writer attempt {attempt} broke rules: {notes}")
    if notes:
        raise JamiError("AI copy still broke the rules after a retry:\n  - " + "\n  - ".join(notes))

    if disclosure:
        copy["description"] = copy["description"].rstrip() + "\n\n" + disclosure
    copy["disclosure"] = disclosure
    path = Path(job_dir) / "copy.json"
    path.write_text(json.dumps(copy, indent=2, ensure_ascii=False), encoding="utf-8")
    return path, copy


if __name__ == "__main__":
    # Windows consoles and log files default to a code page with no emoji (her copy can use them)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    job = Path(sys.argv[1])
    p, c = write_copy((job / "transcript.txt").read_text(encoding="utf-8"), job)
    print(json.dumps(c, indent=2, ensure_ascii=False))
