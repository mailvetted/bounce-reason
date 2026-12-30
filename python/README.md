# bounce-reason

**What does this bounce mean, and should I remove the address?** Paste in an SMTP error or the
`Diagnostic-Code` of a bounce message and get a plain answer.

```js
import explain from "bounce-reason";

explain("550-5.1.1 The email account that you tried to reach does not exist.");
// {
//   code: "550", enhanced: "5.1.1",
//   kind: "hard", action: "remove",
//   title: "550 5.1.1: Recipient address does not exist (user unknown)",
//   summary: "550 5.1.1 is a permanent error meaning the mailbox ...",
//   url: "https://mailvetted.com/bounce-codes/550-5-1-1?...",
//   confidence: "high", matched: "code"
// }
```

The most useful field is `action`:

| `action` | `kind` | What to do |
|---|---|---|
| `remove` | `hard` | The address is bad (user unknown, domain gone, account disabled). Remove it from your list. |
| `retry` | `soft` | Temporary (greylisting, full mailbox, rate limit). Your server retries; don't remove yet. |
| `keep` | `block` | The address is fine; **your sending** is the problem (blocklist, SPF/DKIM/DMARC, reputation). Fix that, don't punish the recipient. |
| `review` | `unknown` | Only a bare reply code with no detail. Look at it by hand. |

That third row is why this exists: treating a Spamhaus block or a DMARC failure as a "hard bounce" deletes
good customers from your list.

- **Knows the providers:** recognises the real wording of Gmail, Outlook / Microsoft 365, Yahoo / AOL and
  common blocklist rejections, including tricky ones like Yahoo `TSS09` or Microsoft `5.7.515`.
- **Falls back to the standard** (RFC 3463 / 5321) for any other code, with a lower `confidence`.
- **A 4xx is never a hard bounce**, even when the text sounds permanent.
- Every known code links to a page explaining the cause and the fix. English and Turkish (`lang: "tr"`).
- Offline, no dependencies, the same results in **JavaScript and Python**.

## JavaScript

```bash
npm install bounce-reason
```

```js
import explain, { shouldRemove } from "bounce-reason";

if (shouldRemove(dsn.diagnosticCode)) await unsubscribe(dsn.recipient);
```

## Python

```bash
pip install bounce-reason
```

```python
from bounce_reason import explain, should_remove

r = explain("554 5.7.1 Service unavailable; Client host [203.0.113.9] blocked using zen.spamhaus.org")
r["action"]   # "keep": your IP is blocklisted, the address is fine
r["url"]      # how to get off the list
```

## Where the data comes from

The codes, provider signatures and explanations come from Mailvetted's
[smtp-bounce-codes](https://github.com/mailvetted/smtp-bounce-codes) open data (CC BY 4.0), written from the
providers' own documentation and real bounces. A workflow refreshes it every week. The full dictionary, with
causes and step-by-step fixes, is at [mailvetted.com/bounce-codes](https://mailvetted.com/bounce-codes?utm_source=github&utm_medium=bounce-reason).

## Fewer bounces in the first place

Hard bounces come from addresses that stopped existing. [Mailvetted](https://mailvetted.com/?utm_source=github&utm_medium=bounce-reason)
checks a list before you send (100 free checks at signup), with an API and clients for
[JavaScript](https://github.com/mailvetted/mailvetted-node) and [Python](https://github.com/mailvetted/mailvetted-python).

## License

MIT for the code. The bundled data is CC BY 4.0 (Mailvetted).
