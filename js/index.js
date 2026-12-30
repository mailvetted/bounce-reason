// Explains an SMTP bounce message: which code it is, whether to remove the address, and where to read more.
// Offline, no dependencies. Data: bounces.json, built from Mailvetted's open data (CC BY 4.0).
import DATA from "./bounces.json" with { type: "json" };

const flags = "i";
const STRONG = DATA.strong.map((s) => ({ ...s, re: new RegExp(s.pattern, flags) }));
const WEAK = DATA.weak.map((s) => ({ ...s, re: new RegExp(s.pattern, flags) }));
const ENHANCED_RE = new RegExp(DATA.enhanced_code_regex);
const BASIC_RE = new RegExp(DATA.basic_code_regex, "m");
const UTM = "utm_source=bounce-reason&utm_medium=library";

function page(code, enhanced) {
  const hits = DATA.codes.filter((c) => c.enhanced === enhanced || c.also.includes(enhanced));
  return hits.find((c) => c.code === code) || hits[0] || null;
}

// Without a dedicated page, derive the meaning from RFC 3463: class (4/5), subject (x.1 = address ...) and detail.
function generic(code, enhanced, lang) {
  const t = (table, key) => DATA.status[table]?.[key]?.[lang] || DATA.status[table]?.[key]?.en || null;
  const [cls, subject] = enhanced ? enhanced.split(".") : [code?.[0], null];
  let kind = "unknown", action = "review";
  if (cls === "4") { kind = "soft"; action = "retry"; }
  else if (cls === "5" && enhanced) {
    if (subject === "1" || enhanced === "5.2.1") { kind = "hard"; action = "remove"; }
    else if (enhanced === "5.2.2") { kind = "soft"; action = "retry"; }
    else if (subject === "2") { kind = "hard"; action = "remove"; }
    else { kind = "block"; action = "keep"; }
  }
  const detail = enhanced ? t("detail", enhanced.split(".").slice(1).join(".")) : null;
  const title = [code, enhanced].filter(Boolean).join(" ") + ": " + (detail || t("basic_reply", code) || t("class", cls) || "Unknown");
  return { kind, action, title, summary: [t("class", cls), enhanced ? t("subject", subject) : null].filter(Boolean).join(" "), url: null };
}

/**
 * @param {string} message the bounce text (the SMTP reply or the DSN "Diagnostic-Code")
 * @param {{lang?: "en"|"tr"}} [options]
 */
export function explain(message, options = {}) {
  const lang = options.lang === "tr" ? "tr" : "en";
  const text = String(message ?? "").slice(0, 20000);
  let code = null, enhanced = null, via = null;
  const e = ENHANCED_RE.exec(text);
  const b = BASIC_RE.exec(text) || /(?<![\d.])([245]\d\d)(?![\d.])/.exec(text);
  const textEnhanced = e ? `${e[1]}.${Number(e[2])}.${Number(e[3])}` : null;
  const textCode = b ? b[1] : null;
  // Order: provider signatures, then the code written in the text, then generic phrases.
  const sig = STRONG.find((s) => s.re.test(text)) || (!textEnhanced ? WEAK.find((s) => s.re.test(text)) : null);
  if (sig) {
    via = "signature";
    // The codes the server actually wrote win over the signature's (a 4xx is never a hard bounce).
    code = textCode || sig.code;
    enhanced = textEnhanced && textEnhanced[0] !== sig.enhanced[0] ? textEnhanced : sig.enhanced;
  } else if (textEnhanced || textCode) {
    via = "code";
    code = textCode;
    enhanced = textEnhanced;
  }
  if (!code && !enhanced) return null;
  const p = page(code, enhanced);
  if (p && (via === "signature" || enhanced)) {
    const temporary = (enhanced || code || "")[0] === "4";
    return { code: code || p.code, enhanced, kind: temporary ? "soft" : p.kind, action: temporary ? "retry" : p.action,
      title: p[lang].title, summary: p[lang].summary, url: `${p.url}?${lang === "tr" ? "lang=tr&" : ""}${UTM}`, confidence: "high", matched: via };
  }
  const g = generic(code, enhanced, lang);
  return { code, enhanced, ...g, url: null, confidence: enhanced ? "medium" : "low", matched: via };
}

/** True when the address itself is bad and should be removed from your list (hard bounce). */
export const shouldRemove = (message) => explain(message)?.action === "remove";

export const codes = DATA.codes.map(({ code, enhanced, also, kind, action, url }) => ({ code, enhanced, also, kind, action, url }));
export default explain;
