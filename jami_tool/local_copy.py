"""Titles, hook, description and CTA without an API key.

Everything is pulled from her own sentences, so it already sounds like her.
Also saves ai_prompt.txt: paste it into the free claude.ai chat for polished options.
"""
import json
import re
import shutil
import sys
from pathlib import Path

from .config import PROMPTS_DIR
from .writer import FAIR_HOUSING, HYPE, PLATFORMS, build_prompt, known_places

PROPERTY_WORDS = ("home", "house", "bedroom", "bath", "kitchen", "acre", "acreage", "property", "lot",
                  "listing", "sq", "square feet", "basement", "garage", "yard", "neighborhood", "town")
FILLER = re.compile(r"^(so|and|um|uh|okay|ok|well|now|alright|hi|hey)[, ]+", re.I)

DANGLING = {"a", "an", "the", "in", "on", "at", "to", "for", "of", "with", "and", "or", "but", "then",
            "i", "we", "you", "is", "are", "some", "my", "our", "your",
            "very", "really", "so", "just", "that", "this", "it", "was", "be", "have", "you're", "it's"}

CTA_PROPERTY = "Want to see it in person or have questions? Send me a message. I would be honored to help."
CTA_GENERAL = "Follow along for more. I share a little bit of everything here."


def sentences(text):
    text = re.sub(r"\s+-", "-", text)
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [FILLER.sub("", p).strip() for p in parts if len(p.split()) >= 3]


def shorten(s, max_words):
    """Fit to max_words, preferring to end at a natural clause break."""
    s = s.rstrip(".!,")
    if len(s.split()) <= max_words:
        return s
    clauses = re.split(r"(?<=,)\s+", s)
    out = ""
    for c in clauses:
        cand = (out + " " + c).strip()
        if len(cand.split()) > max_words:
            break
        out = cand
    if len(out.split()) >= 4:
        return out.rstrip(",")
    words = s.split()[:max_words]
    # don't end on a dangling word ("...a home in")
    while len(words) > 3 and words[-1].lower().strip(",") in DANGLING:
        words.pop()
    return " ".join(words).rstrip(",")


def title_case(s):
    small = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "for", "with", "is"}
    w = s.split()
    return " ".join(x if (i and x.lower() in small) else x[:1].upper() + x[1:] for i, x in enumerate(w))


def disclosure():
    d = (PROMPTS_DIR / "disclosure.txt").read_text(encoding="utf-8").strip()
    return None if "REPLACE THIS FILE" in d or not d else d


def platform_captions(title, hook, desc, cta, is_property, transcript=""):
    """No-AI version: the same words reshaped to each platform's habits. Hashtags only name places she said."""
    place = next((p.replace(" ", "") for p in known_places() if re.search(rf"\b{re.escape(p.lower())}\b", transcript.lower())), None)
    tags = ["#IowaRealEstate", "#HomeTour"] if is_property else ["#IowaLife"]
    if place:
        tags.insert(1, "#" + place)
    if "acreage" in transcript.lower():
        tags.append("#AcreageLife")
    first = desc.split(". ")[0].rstrip(".") + "."
    return {
        "youtube_shorts": f"{first} {' '.join(tags[:2])} #Shorts",
        "tiktok": f"{hook.rstrip('.')} {' '.join(tags[:4])}",
        # dict.fromkeys drops the hook when it is the same sentence as the first line
        "instagram_reels": "\n".join(dict.fromkeys([hook.rstrip(".") + ".", first, cta])) + "\n\n" + " ".join(tags),
        "facebook_reels": f"{desc} {cta} {tags[0]}",
    }


SCHOOL_IN_LIST = re.compile(r"\b(?:good |great |top |nearby |local )?schools?(?: districts?)?\s*,\s*", re.I)
SCHOOL_AT_END = re.compile(r",?\s*(?:and|or)\s+(?:good |great |top |nearby |local )?schools?(?: districts?)?\b", re.I)


def without_schools(sents):
    """For a property video, keep schools out of the copy even when she says them (Fair Housing).

    "close to schools, parks, and restaurants" -> "close to parks, and restaurants". A sentence that is
    still about schools after that is dropped. Her spoken words and burned-in captions are untouched.
    """
    out = []
    for s in sents:
        s = SCHOOL_AT_END.sub("", SCHOOL_IN_LIST.sub("", s))
        if "school" not in s.lower():
            out.append(re.sub(r"\s{2,}", " ", s).strip())
    return out or [s for s in sents if "school" not in s.lower()]


def make_copy(transcript):
    sents = sentences(transcript) or [transcript.strip()]
    low = transcript.lower()
    is_property = sum(w in low for w in PROPERTY_WORDS) >= 2
    if is_property:
        sents = without_schools(sents) or sents

    questions = [s for s in sents if s.endswith("?")]
    # phone numbers and addresses make poor titles
    title_src = [s for s in sents if not re.search(r"\d{3}", s)] or sents
    picks = []
    for s in [title_src[0], *(questions[:1]), *(title_src[1:2]), title_src[-1]]:
        t = title_case(shorten(s, 9))
        if t not in picks:
            picks.append(t)
    titles = (picks + [title_case(shorten(s, 9)) for s in title_src])[:3]
    # dedupe fallback if the transcript is very short
    while len(titles) < 3:
        titles.append(titles[0])

    hook = shorten(questions[0] if questions else sents[0], 8)
    if questions and len(questions[0].split()) <= 8:
        hook = questions[0]
    desc = " ".join(sents[:3])

    notes = []
    disc = disclosure()
    text = " ".join([*titles, hook, desc]).lower()
    notes += [f"Hype word in her transcript: {w!r}. Consider rewording." for w in HYPE if w in text]
    if is_property:
        notes += [f"Fair Housing check: {w!r} appears. Describe the place, not who it suits."
                  for w in FAIR_HOUSING if w in text]
        if "school" in text:
            notes.append("Fair Housing check: mentions schools. Safer to leave out of the description.")

    return {
        "source": "auto (from her own words, no AI)",
        "topic": "property_or_location" if is_property else "general",
        "titles": titles,
        "hook": hook,
        "description": desc + ("\n\n" + disc if disc else ""),
        "cta": CTA_PROPERTY if is_property else CTA_GENERAL,
        "disclosure": disc or "",
        "captions": platform_captions(titles[0], hook, desc, CTA_PROPERTY if is_property else CTA_GENERAL, is_property, transcript),
        "review_notes": notes,
    }


PHONE = re.compile(r"\b\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}\b")
PRICE = re.compile(r"\$\s?\d[\d,.]*|\b\d[\d,]*\s?(?:dollars|thousand|million)\b", re.I)
ADDRESS = re.compile(r"\b\d{2,5}\s+(?:[NSEW]\.?\s+)?[A-Z][\w.]*(?:\s+[A-Z][\w.]*)*\s+(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Way|Pl|Circle|Cir)\b")


def transcript_notes(transcript, topic):
    """Things in HER OWN WORDS (which are burned into the video as captions) she should look at before posting."""
    low, notes = transcript.lower(), []
    if topic == "property_or_location":
        for w in FAIR_HOUSING:
            m = re.search(rf"[^.?!,]*\b{re.escape(w)}[^.?!,]*", transcript, re.I)   # her actual words around it
            if m:
                notes.append(f"You say \"{m.group(0).strip()[:70]}\" in the video, so it's in the captions too. Fair Housing guidance "
                             "is to describe the place, not who it suits. Consider re-recording that line.")
    for w in HYPE:
        m = re.search(rf"[^.?!,]*\b{re.escape(w)}\b[^.?!,]*", transcript, re.I)
        if m:
            notes.append(f"You say \"{m.group(0).strip()[:70]}\" in the video. It's in the captions too, and it isn't in your usual style.")
    numbers = sorted({m.group(0) for rx in (PHONE, PRICE, ADDRESS) for m in rx.finditer(transcript)})
    if numbers:
        notes.append("Check these in the captions, because speech-to-text can mishear digits: " + ", ".join(numbers[:6]) + ".")
    return notes


def add_part_copy(job_dir, outputs, use_ai):
    """A long talking video is posted as Part 1, Part 2... and each part needs its own title and captions, written from
    what is said in THAT part. Adds copy["parts"]; the top-level copy stays for the whole video."""
    from . import writer
    job_dir = Path(job_dir)
    path = job_dir / "copy.json"
    copy = json.loads(path.read_text(encoding="utf-8"))
    parts, total = [], len(outputs)
    for n, o in enumerate(outputs, 1):
        sub = None
        if use_ai and o.get("text"):
            sub_dir = job_dir / f"_part{n}"
            sub_dir.mkdir(exist_ok=True)
            try:
                _, sub = writer.write_copy(o["text"], sub_dir)
            except Exception:   # the rules rejected it twice, or the AI is down: this part gets the plain version
                sub = None
            finally:
                shutil.rmtree(sub_dir, ignore_errors=True)
        if sub is None:
            sub = make_copy(o.get("text") or "")
        part = {k: sub[k] for k in ("titles", "hook", "description", "cta", "captions") if k in sub}
        part["titles"] = [t if len(t) > 80 else f"{t} (Part {n} of {total})" for t in part["titles"]]
        parts.append(part)
    copy["parts"] = parts
    path.write_text(json.dumps(copy, indent=2, ensure_ascii=False), encoding="utf-8")
    return parts


def attach_review_notes(job_dir, transcript, extra=()):
    """Add the things-to-check list to copy.json, whether the AI or the fallback wrote it."""
    path = Path(job_dir) / "copy.json"
    copy = json.loads(path.read_text(encoding="utf-8"))
    have = copy.get("review_notes") or []
    copy["review_notes"] = have + [n for n in [*extra, *transcript_notes(transcript, copy.get("topic"))] if n not in have]
    path.write_text(json.dumps(copy, indent=2, ensure_ascii=False), encoding="utf-8")
    return copy["review_notes"]


def write_local_copy(transcript, job_dir):
    job_dir = Path(job_dir)
    copy = make_copy(transcript)
    path = job_dir / "copy.json"
    path.write_text(json.dumps(copy, indent=2, ensure_ascii=False), encoding="utf-8")

    examples = (PROMPTS_DIR / "examples.md").read_text(encoding="utf-8")
    prompt = build_prompt(transcript, examples) + (
        "\n\nReply with: 3 title options, a hook (8 words or fewer), a short description, and a one-line CTA.")
    (job_dir / "ai_prompt.txt").write_text(prompt, encoding="utf-8")
    return path, copy


if __name__ == "__main__":
    job = Path(sys.argv[1])
    _, c = write_local_copy((job / "transcript.txt").read_text(encoding="utf-8"), job)
    print(json.dumps(c, indent=2, ensure_ascii=False))
