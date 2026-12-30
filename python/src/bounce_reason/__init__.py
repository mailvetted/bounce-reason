"""Explains an SMTP bounce message: which code it is, whether to remove the address, and where to read more.

Offline, standard library only. Same data and rules as the JavaScript package; the data comes from
Mailvetted's open data (CC BY 4.0).
"""
from __future__ import annotations

import json
import re
from importlib import resources
from typing import Optional

__version__ = "1.0.0"
__all__ = ["explain", "should_remove", "__version__"]

_DATA = json.loads(resources.files(__package__).joinpath("bounces.json").read_text("utf-8"))
_STRONG = [(re.compile(s["pattern"], re.I), s) for s in _DATA["strong"]]
_WEAK = [(re.compile(s["pattern"], re.I), s) for s in _DATA["weak"]]
_ENHANCED = re.compile(_DATA["enhanced_code_regex"])
_BASIC = re.compile(_DATA["basic_code_regex"], re.M)
_BASIC_ANY = re.compile(r"(?<![\d.])([245]\d\d)(?![\d.])")
_UTM = "utm_source=bounce-reason&utm_medium=library"


def _page(code: Optional[str], enhanced: Optional[str]) -> Optional[dict]:
    hits = [c for c in _DATA["codes"] if c["enhanced"] == enhanced or enhanced in c["also"]]
    return next((c for c in hits if c["code"] == code), hits[0] if hits else None)


def _t(table: str, key: Optional[str], lang: str) -> Optional[str]:
    entry = _DATA["status"].get(table, {}).get(key or "")
    return (entry.get(lang) or entry.get("en")) if entry else None


def _generic(code: Optional[str], enhanced: Optional[str], lang: str) -> dict:
    """Without a dedicated page, derive the meaning from RFC 3463: class (4/5), subject (x.1 = address ...)."""
    parts = enhanced.split(".") if enhanced else [code[0] if code else None, None]
    cls, subject = parts[0], parts[1]
    kind, action = "unknown", "review"
    if cls == "4":
        kind, action = "soft", "retry"
    elif cls == "5" and enhanced:
        if subject == "1" or enhanced == "5.2.1":
            kind, action = "hard", "remove"
        elif enhanced == "5.2.2":
            kind, action = "soft", "retry"
        elif subject == "2":
            kind, action = "hard", "remove"
        else:
            kind, action = "block", "keep"
    detail = _t("detail", ".".join(enhanced.split(".")[1:]), lang) if enhanced else None
    head = " ".join(x for x in (code, enhanced) if x)
    title = f"{head}: {detail or _t('basic_reply', code, lang) or _t('class', cls, lang) or 'Unknown'}"
    summary = " ".join(x for x in (_t("class", cls, lang), _t("subject", subject, lang) if enhanced else None) if x)
    return {"kind": kind, "action": action, "title": title, "summary": summary}


def explain(message: str, lang: str = "en") -> Optional[dict]:
    """Explain a bounce (the SMTP reply or the DSN Diagnostic-Code). Returns None when no code is found.

    Keys: code, enhanced, kind (hard/soft/block/unknown), action (remove/retry/keep/review), title, summary,
    url, confidence (high/medium/low), matched (signature/code).
    """
    lang = "tr" if lang == "tr" else "en"
    text = str(message or "")[:20000]
    e = _ENHANCED.search(text)
    b = _BASIC.search(text) or _BASIC_ANY.search(text)
    text_enhanced = f"{e.group(1)}.{int(e.group(2))}.{int(e.group(3))}" if e else None
    text_code = b.group(1) if b else None
    # Order: provider signatures, then the code written in the text, then generic phrases.
    sig = next((s for r, s in _STRONG if r.search(text)), None)
    if sig is None and not text_enhanced:
        sig = next((s for r, s in _WEAK if r.search(text)), None)
    if sig:
        via = "signature"
        # The codes the server actually wrote win over the signature's (a 4xx is never a hard bounce).
        code = text_code or sig["code"]
        enhanced = text_enhanced if text_enhanced and text_enhanced[0] != sig["enhanced"][0] else sig["enhanced"]
    elif text_enhanced or text_code:
        via, code, enhanced = "code", text_code, text_enhanced
    else:
        return None
    page = _page(code, enhanced)
    if page and (via == "signature" or enhanced):
        temporary = (enhanced or code or "")[:1] == "4"
        url = f"{page['url']}?{'lang=tr&' if lang == 'tr' else ''}{_UTM}"
        return {"code": code or page["code"], "enhanced": enhanced, "kind": "soft" if temporary else page["kind"],
                "action": "retry" if temporary else page["action"], "title": page[lang]["title"],
                "summary": page[lang]["summary"], "url": url, "confidence": "high", "matched": via}
    g = _generic(code, enhanced, lang)
    return {"code": code, "enhanced": enhanced, **g, "url": None,
            "confidence": "medium" if enhanced else "low", "matched": via}


def should_remove(message: str) -> bool:
    """True when the address itself is bad and should be removed from your list (hard bounce)."""
    r = explain(message)
    return bool(r and r["action"] == "remove")
