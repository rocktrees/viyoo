# Public acquisition and structured review

These optional Python 3.11+ companions leave the browser, its default CLI, the server and the ordinary text result unchanged. Use the native [grids](GRIDS.md) and [section records](SECTION-RECORDS.md) interfaces when available. For consumers limited to ordinary text and the original HTML, the companion emits only simple rows with a unique whole-table witness.

With tools on PYTHONPATH, supply your public URL and DNS validator, host scheduler, identifiable agent and existing text renderer.

```python
from viyoo_acquire import Guard, PublicPolicy, Stop
from viyoo_structure import extract, match_row

policy = PublicPolicy(is_public, wait_for_host, user_agent)
guard = Guard(policy.allowed, user_agent)
counts = {}
try:
    html, final = guard.fetch(url, counts)
except Stop as reason:
    record_hold(str(reason), counts)
else:
    ordinary = render_ordinary(html)
    retain_ordinary(ordinary)
    records = extract(html, ordinary)
    match = match_row(records, prior_table_quote)
```

Keep one guard for the crawl. Restrict egress at the network layer to public HTTPS destinations. Preflight DNS validation alone cannot pin a connection. The application must supply the URL allowlist, reject secrets, bound the lifetime and catch transport and decoding errors. The helper accepts public HTTPS shapes with no credentials or explicit port. It disables automatic redirects and ambient proxies. It reauthorizes a single same-origin slash normalization and one retry after 502 or 504 without Retry-After. It caps both wire and decompressed bytes. Explicit denials and service pressure set origin cooldowns, including Retry-After dates or seconds. No alternate identity, network, script execution or provider retry follows a denial. Cooldowns are local to one guard. Coordinate hosts and persistent holds separately across workers.

PublicPolicy caches conservative robots decisions for a run of at most one hour. Unknown, malformed transport, challenge, slow or rate-limited robots responses hold the origin. Only a plain robots response or explicit 404 or 410 absence is eligible. It uses Python's robotparser, with its syntax limitations. The caller supplies synchronous host pacing. Use one policy per guard and serialize any independent access.

## Row contract

An eligible table has an explicit all-header first row, unique nonempty labels, equal widths and nonempty body cells. Preserve values as original strings including signs, units and leading zeroes. Require a single contiguous occurrence of the entire sequence in ordinary text after whitespace normalization. Reject nested tables, spans, hidden markup, ambiguous headers and unsupported layout. The table ordinal is zero-based and the body row ordinal starts at one. A match requires every pipe-delimited field in order and a unique result. Never treat an arbitrary joined string as a literal source quote. Recheck the local heading, qualifiers, subject and applicability separately. Static markup cannot prove computed visibility or meaning.

## Empty shell experiment

Use viyoo_shell.render_shell only after a successful Guard.fetch with empty ordinary text. Require a fresh disposable browser with Playwright and Chromium, no credentials, no service account, no persistent profile, **network ingress and egress denied**, memory limits and a hard external timeout. Run node tools/viyoo_offline.cjs inside that sandbox. The caller sends and receives one JSON line at a time over private pipes. Pass a line writer that flushes every message and a line reader with a bounded wait and response size. Terminate the sandbox on any error. Do not log messages or expose this interface to a network.

The renderer receives the already permitted shell. The relay independently checks every same-origin static script or stylesheet with the original guard. No browser cookies, authorization headers, cross-origin requests, navigation, API calls or form submissions are forwarded. Asset cache and byte budgets expire with the page. A challenge, refusal, unsupported asset or exhausted budget ends recovery. The resulting DOM is for review. It can contain hidden content or a partial application state. Compare the same bytes through the ordinary reader and its baseline again, then recheck content gates. Never substitute a partial result for ordinary output.

```sh
python3 -B tests/smoke/test_guarded_acquisition.py
node --check tools/viyoo_offline.cjs
python3 -B tests/smoke/blood_parity.py /path/to/upstream /path/to/viyoo
```

Use the [passage index](PASSAGE-INDEX.md) for prose citations with separate heading and question spans.

## Optional reuse within a batch

By default each shell runs alone. For a short sequence of already permitted, same-origin shells, supply `Guard(policy.allowed, agent, reuse_assets=True)` with a single PublicPolicy. This rechecks policy and cooldowns on each hit, skips pacing only for a local hit, and caches at most 24 static resources totaling 7.5 MB for at most ten minutes. Reuse requires explicit remaining freshness. Documents still go to the network and each page keeps its original asset budget. A custom authorization callback must support the keyword argument `cached=True` and enforce all access checks.

If your crawl policy permits two same-site subresource requests per second, pass `pace_assets=True` to Guard with PublicPolicy.allowed. This uses a 0.5-second minimum between serialized requests only for validated script and stylesheet loads after a readable robots file with no timing hints. Documents and robots retain their 3.5-second minimum. Missing robots, any crawl-delay or request-rate hint, and the default configuration keep the original schedule. Explicit stricter delays still apply. Disallowed paths, host holds, cooldown and challenge handling are unchanged. Keep a single host scheduler for the whole crawl. A custom callback would also have to enforce the policy for `asset=True`.

Set `VIYOO_SHELL_COUNT` to the exact batch size (1 through 16) only inside the isolated browser. Send the next document after receiving the previous DOM. Each page gets a new browser context. The process and guard must be discarded at the first failure or at batch end. Keep hard external time and resource limits. Shared processes are unsuitable across trust boundaries.

For comparing historical table quotations, `viyoo_structure.pipe_view(html, ordinary)` returns a separate string. Only exact tab-separated body lines with unique, complete row evidence get pipe separators. This is a derived display format. Keep the original text, source URL and title, and recheck the complete decision set. Two unrelated pages can share a row.
