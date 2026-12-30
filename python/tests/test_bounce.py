import json
import re
from pathlib import Path

from bounce_reason import explain, should_remove

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / "data" / "bounces.json").read_text())


def test_every_real_provider_message_maps_to_its_own_page():
    for c in DATA["codes"]:
        for m in c["examples"]:
            r = explain(m)
            assert r, m
            assert r["enhanced"] == c["enhanced"] or r["enhanced"] in c["also"], m
            assert r["kind"] == ("soft" if re.match(r"^\D*4\d\d[\s-]", m) else c["kind"]), m
            assert r["url"].startswith("https://mailvetted.com/bounce-codes/")


def test_shared_cases():
    for msg, exp in json.loads((ROOT / "data" / "cases.json").read_text()):
        r = explain(msg)
        if exp is None:
            assert r is None, msg
            continue
        for k, v in exp.items():
            assert r[k] == v, (msg, k)


def test_turkish_and_should_remove():
    r = explain("550 5.1.1 user unknown", lang="tr")
    assert "lang=tr" in r["url"]
    assert should_remove("550 5.1.1 user unknown")
    assert not should_remove("421 4.7.0 try again later")


def test_package_data_equals_shared_data():
    pkg = Path(__file__).resolve().parents[1] / "src" / "bounce_reason" / "bounces.json"
    assert json.loads(pkg.read_text()) == DATA
