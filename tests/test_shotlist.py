"""Film-for-the-voice-over shot list (jami_tool/shotlist.py and /api/shotlist). No network, no real AI: a fake Claude client.
Run:  venv\\Scripts\\python tests\\test_shotlist.py"""
import json
import os
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = Path(tempfile.mkdtemp(prefix="jami-shotlist-"))
os.environ.update(JAMI_DATA_DIR=str(DATA), JAMI_HOSTED="1", ADMIN_USER="tester", ADMIN_PASSWORD="admin-pass-123",
                  ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="", APP_PASSWORD="", JAMI_AUTO_SLIM="0")

from jami_tool import shotlist   # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        fails.append(name)


ROOM = shotlist.HOW["room"][0]
OUT_ = shotlist.HOW["outside"][0]
DET = shotlist.HOW["detail"][0]

# ---------- the no-key list: fixed words -> exact list
TEXT = ("Come on in. This home has a large deck off the back, and the big open kitchen has a granite island. "
        "The living room has a fireplace. Back to the deck one more time.")
want = [
    {"phrase": "large deck", "film": OUT_.format(it="deck"), "seconds": 6},
    {"phrase": "big open kitchen", "film": ROOM.format(it="kitchen"), "seconds": 6},
    {"phrase": "granite island", "film": DET.format(it="island"), "seconds": 4},
    {"phrase": "living room", "film": ROOM.format(it="living room"), "seconds": 6},
    {"phrase": "fireplace", "film": DET.format(it="fireplace"), "seconds": 4},
]
got = shotlist.plain_shots(TEXT)
check("plain list: one shot per thing she names, in her order, her own words, repeats once", got == want,
      json.dumps(got, indent=1))
check("plain list: the deck example reads the way the brief says",
      got and got[0]["film"].startswith("Film the deck from far enough back"), got[:1])
r = shotlist.shot_list(TEXT, client=None)
check("no client: source is plain, the same list, filming tips included",
      r["source"] == "plain" and r["shots"] == want and len(r["tips"]) >= 3 and r["warnings"] == [], r)
check("nothing to film -> an empty list, no error", shotlist.shot_list("Hi everybody, thanks for watching.", None)["shots"] == [])
check("empty text -> an empty list", shotlist.shot_list("   ", None)["shots"] == [])
fh = shotlist.shot_list("It has a family-friendly yard and a kitchen.", None)
check("Fair Housing word in her words: a plain note, and the shot keeps only the thing",
      [s["phrase"] for s in fh["shots"]] == ["yard", "kitchen"] and len(fh["warnings"]) == 1
      and "family-friendly" in fh["warnings"][0] and "describe the place" in fh["warnings"][0], fh)
check("the plain list never adds a number she did not say",
      not any(ch.isdigit() for s in got for ch in s["film"]), got)
check("no-key default path (client='auto' with no key) still works", shotlist.shot_list(TEXT)["shots"] == want)


# ---------- the Claude path, with a fake client
class Fake:
    def __init__(self, shots=None, boom=False):
        self.calls, self.shots, self.boom = [], shots, boom
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        if self.boom:
            raise RuntimeError("no credit")
        block = types.SimpleNamespace(type="tool_use", input={"shots": self.shots})
        return types.SimpleNamespace(content=[block])


good = [
    {"phrase": "large deck", "film": "Stand in the doorway to the deck and film all of it.", "seconds": 5},
    {"phrase": "big open kitchen", "film": "Film the kitchen from the far corner.", "seconds": 6},
    {"phrase": "hot tub", "film": "Film the hot tub.", "seconds": 4},                          # she never said it: invented
    {"phrase": "granite island", "film": "Film the island. It seats 6 people.", "seconds": 4},   # a number she never said
    {"phrase": "living room", "film": "Film this stunning room.", "seconds": 5},                 # hype word
    {"phrase": "fireplace", "film": "Film the fireplace, perfect for families.", "seconds": 5},  # Fair Housing
    {"phrase": "Large deck", "film": "Again.", "seconds": 5},                                     # repeat
    {"phrase": "fireplace", "film": "Film the fireplace up close.", "seconds": 99},               # seconds clamped
]
fake = Fake(good)
r = shotlist.shot_list(TEXT, client=fake)
check("Claude path: one call, her words in the prompt, tool forced", len(fake.calls) == 1 and TEXT in json.dumps(fake.calls[0])
      and fake.calls[0]["tool_choice"]["name"] == "shot_list")
check("Claude path: keeps only shots that use her words and pass every check",
      r["source"] == "ai" and [s["phrase"] for s in r["shots"]] == ["large deck", "big open kitchen", "fireplace"], r["shots"])
check("Claude path: seconds kept to 3-10", [s["seconds"] for s in r["shots"]] == [5, 6, 10], r["shots"])
r = shotlist.shot_list(TEXT, client=Fake(boom=True))
check("Claude fails -> the plain list", r["source"] == "plain" and r["shots"] == want, r)
r = shotlist.shot_list(TEXT, client=Fake([{"phrase": "hot tub", "film": "Film the hot tub.", "seconds": 5}]))
check("Claude answers only invented things -> the plain list", r["source"] == "plain" and r["shots"] == want, r)
r = shotlist.shot_list("It has a family-friendly yard.", client=Fake([{"phrase": "yard", "film": "Film the yard.", "seconds": 5}]))
check("Claude path still gives the Fair Housing note", r["source"] == "ai" and len(r["warnings"]) == 1, r)

# ---------- the website
from fastapi.testclient import TestClient   # noqa: E402
from web import app as W, auth   # noqa: E402

auth.set_user("jami", "jami-pass-1234")
auth.set_user("other", "other-pass-1234")
jami, other, anon = (TestClient(W.app, base_url="http://testserver") for _ in range(3))
jami.post("/api/login", json={"username": "jami", "password": "jami-pass-1234"})
other.post("/api/login", json={"username": "other", "password": "other-pass-1234"})
r = jami.post("/api/shotlist", json={"text": TEXT})
check("/api/shotlist: her typed words -> the list (no key: plain)", r.status_code == 200 and r.json()["shots"] == want
      and r.json()["source"] == "plain", r.text[:300])
check("/api/shotlist: empty words -> a plain-English 400", jami.post("/api/shotlist", json={"text": " "}).status_code == 400)
check("/api/shotlist: needs sign-in", anon.post("/api/shotlist", json={"text": TEXT}).status_code == 401)
job = "20261020-120000-abcd"
(W.OUT / job).mkdir(parents=True, exist_ok=True)
(W.OUT / job / "transcript.txt").write_text("Here is the screened porch and the garage.", encoding="utf-8")
(W.OUT / f"{job}.owner").write_text("jami", encoding="utf-8")
src = jami.get("/api/shotlist/sources").json()
check("/api/shotlist/sources: lists her earlier video with words", [v["job_id"] for v in src["videos"]] == [job], src)
check("/api/shotlist/sources: not someone else's", other.get("/api/shotlist/sources").json()["videos"] == [])
r = jami.post("/api/shotlist", json={"job_id": job})
check("/api/shotlist: reuse an earlier voice-over", r.status_code == 200
      and [s["phrase"] for s in r.json()["shots"]] == ["screened porch", "garage"], r.text[:300])
check("/api/shotlist: someone else's video is not found", other.post("/api/shotlist", json={"job_id": job}).status_code == 404)

print(f"\n{'ALL PASS' if not fails else str(len(fails)) + ' FAILED'}")
sys.exit(1 if fails else 0)
