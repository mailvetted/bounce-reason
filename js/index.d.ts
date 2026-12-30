export interface BounceExplanation {
  /** Basic SMTP reply code, e.g. "550". */
  code: string | null;
  /** Enhanced status code (RFC 3463), e.g. "5.1.1". */
  enhanced: string | null;
  /** hard: the address is bad. soft: temporary, retry. block: your sending is the problem, not the address. */
  kind: "hard" | "soft" | "block" | "unknown";
  /** remove the address, retry later, keep it (fix your sending), or review by hand. */
  action: "remove" | "retry" | "keep" | "review";
  title: string;
  summary: string;
  /** A page explaining this code and how to fix it, when one exists. */
  url: string | null;
  confidence: "high" | "medium" | "low";
  matched: "signature" | "code";
}
export declare function explain(message: string, options?: { lang?: "en" | "tr" }): BounceExplanation | null;
export declare function shouldRemove(message: string): boolean;
export declare const codes: Array<{ code: string; enhanced: string; also: string[]; kind: string; action: string; url: string }>;
export default explain;
