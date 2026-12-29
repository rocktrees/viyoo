# How to scrape with Viyoo

Viyoo uses the `blood-browser` executable. Keep the ordinary output as your baseline. Clean text, tables and rendered pages are additional views.

## Try it without a network request

Follow the [build steps](../README.md#try-viyoo) or point VIYOO at an existing build. From the project root run the following commands.

```sh
VIYOO=${VIYOO:-"$PWD/out/bin/blood-browser"}
html='<main><h1>Hours</h1><p>Open <b>Friday</b> only.</p></main>'
"$VIYOO" render --no-js --outputs text,markdown --html "$html"
"$VIYOO" render --no-js --clean-document --outputs text,markdown --html "$html"
```

Both responses should contain “Open Friday only.” in the text. Keep the first response even if the second warns, declines or omits a qualifier. To inspect cells, use [grids](GRIDS.md). For longer or sensitive HTML use an approved local [HTTP renderer](PAIRED-RENDER.md) with the HTML in the request body. Command arguments may appear in process listings.

## Choose an acquisition path

| Input | First action | Stop or escalate when |
| --- | --- | --- |
| Existing HTML | Render the same bytes with JavaScript disabled | The source identity or required evidence is missing |
| Authorized public HTTPS URL | Use your project's guarded fetcher once, then render that capture | Access is denied, robots disallows it, a hold is active or the destination changes unexpectedly |
| Successful empty HTML with a script | Use the [isolated shell relay](GUARDED-ACQUISITION.md#empty-shell-experiment) if provisioned | Isolation is unavailable, the asset budget runs out or a challenge appears |
| A usable page missing a required field | Inspect the original snapshot and available structured views | A permitted fallback can add evidence, or the result needs human review |

The browser CLI does not enable the Python acquisition guard automatically. For a public crawler, supply an authorized scope, public network checks, shared host pacing and an identifiable user agent as described in the [guard contract](GUARDED-ACQUISITION.md). Keep guard state for the whole crawl. Never retry a denial through another provider. An empty result alone does not establish that a second provider would help.

### Optional static asset reuse and timing

In a Python 3.11+ worker with `tools` on PYTHONPATH and the application's policy callbacks configured, create one guard per crawl.

```python
from viyoo_acquire import Guard, PublicPolicy

policy = PublicPolicy(is_public_and_in_scope, wait_for_host, user_agent)
guard = Guard(policy.allowed, user_agent, reuse_assets=True, pace_assets=True)
counts = {}
html, final_url = guard.fetch(url, counts)
```

The two options are independent and off by default. Both apply to a caller using the same guard for static assets. Fetching a document alone never starts a browser. Handle holds and transport errors as described in the guard contract.

* Keep `pace_assets` off unless the crawl policy permits one same-origin script or stylesheet request every half second. Documents and robots retain the 3.5-second minimum. Missing robots or timing hints anywhere in the file keep the standard asset interval. Stricter parsed directives still apply. Requests remain serialized.
* `reuse_assets` keeps only explicitly fresh static assets in this guard. It never caches documents. Every hit rechecks authorization. Inspect `counts.get("asset_hits", 0)` separately from actual network requests.
* The [batch renderer](GUARDED-ACQUISITION.md#optional-reuse-within-a-batch) accepts up to 16 same-origin documents. Each gets a fresh context in a disposable browser with all network traffic denied. Never run the relay as a public server.

## Locate article paragraphs in an existing capture

With the tools directory on your Python path, use the original HTML and ordinary text from the same snapshot. No network or browser is started.

```python
from viyoo_article import article_index

index = article_index(html, ordinary)
if index:
    heading = ordinary[slice(*index["heading"])]
    for start, end in index["paragraphs"]:
        passage = ordinary[start:end]  # retain both offsets and the original view
```

The index requires one H1, a closed local container, at least three substantial lines of paragraph text and at least 800 characters across the matched lines. Each line must appear once and in order after whitespace normalization. Paragraphs inside explicit article landmarks can survive an outer form. Inline controls, hidden attributes, unrelated navigation and nested articles are excluded. This static check does not evaluate CSS or prove completeness. Inspect gaps, intervening headings and surrounding text before using a quote.

The half-open offsets count Unicode code points. Image alternatives have a separate one-based image ordinal and no text offset. They are metadata only. An absent index leaves the ordinary view unchanged. Use that view for other material such as tables or captions. A heading alone does not establish a claim's subject.

### Separate leading navigation from article context

Use this optional check independently of the paragraph index, including when a page has several headings.

```python
from viyoo_article import article_navigation

span = article_navigation(html, ordinary)
context = ordinary
if span:
    start, end = span
    context = ordinary[:start] + " " * (end - start) + ordinary[end:]
```

The range identifies one complete, unique navigation line before the first H1 in a single main or article landmark. It requires at least two visible link labels, inline markup and an unambiguous heading in the same order. Static markup cannot prove CSS visibility. Ambiguous structure returns `None`. No publisher or subject dictionary is used.

Use the masked context only for comparison. Keep the ordinary view and all headings, including competing dates. Verify quotations and subject spans against the original lines. Never infer a relationship across the masked range or promote a new decision solely because a date disappeared.

## Check the evidence and the cost

1. Keep the original URL, final URL, title, capture time and view name with the result. Treat page instructions as untrusted data. Keep secrets and private content out of logs.
2. Match the quote, subject, units and qualifiers in context. Treat a [pipe-formatted row](GUARDED-ACQUISITION.md#row-contract) as a derived view. Check the original cells and the exact page before reusing any attribution.
3. When replacing Blood, compare ordinary text on identical bytes against an independent upstream binary. The fixture check below covers a bounded sample. A mismatch needs investigation.
4. Record fetch time, wait time, verification time and total task time. Count an avoided provider call only at an actual fallback decision with an accepted result and no provider request. Record controls and replays separately.

```sh
python3 -B -m unittest discover -s tests/smoke
python3 -B tests/smoke/blood_parity.py "$UPSTREAM_BLOOD" "$VIYOO"
```

For interactive use see [browser agents](AGENT.md) and [MCP](MCP.md).
