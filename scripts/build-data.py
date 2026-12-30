"""Builds data/bounces.json from Mailvetted's open data (CC BY 4.0) and copies it into both packages.

python3 scripts/build-data.py [--offline DIR]   (DIR holds the three downloaded files)
"""
import json
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://mailvetted.com/open-data/"
FILES = ["smtp-bounce-codes.json", "bounce-signatures.json", "enhanced-status-codes.json"]


def load(name):
    if "--offline" in sys.argv:
        return json.loads((Path(sys.argv[sys.argv.index("--offline") + 1]) / name).read_text())
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "bounce-reason-build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


codes, sigs, enh = (load(f) for f in FILES)
if len(codes) < 10 or len(sigs["strong"]) < 10:
    sys.exit("open data looks incomplete; keeping the current file")
out = {
    "source": "https://mailvetted.com/open-data (CC BY 4.0)",
    "codes": [{
        "code": c["code"], "enhanced": c["enhanced"], "also": c.get("also", []), "kind": c["kind"],
        "action": c["action"], "url": c["url"],
        "en": {"title": c["en"]["title"], "summary": c["en"]["summary"]},
        "tr": {"title": c["tr"]["title"], "summary": c["tr"]["summary"]},
        "examples": [m["message"] for m in c.get("provider_messages", [])],
    } for c in codes],
    "strong": sigs["strong"], "weak": sigs["weak"],
    "enhanced_code_regex": sigs["enhanced_code_regex"], "basic_code_regex": sigs["basic_code_regex"],
    "status": {k: v for k, v in enh.items() if k != "source"},
}
text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
(ROOT / "data" / "bounces.json").write_text(text)
for dest in (ROOT / "js" / "bounces.json", ROOT / "python" / "src" / "bounce_reason" / "bounces.json"):
    shutil.copyfile(ROOT / "data" / "bounces.json", dest)
print(f"codes {len(out['codes'])}, signatures {len(out['strong']) + len(out['weak'])}")
