# Clean Markdown and text from a single page

An inline link or bold word can interrupt a quotation. Removing Markdown
also removes table boundaries and link destinations. The experimental
paired renderer returns both views and reports some cases where filtering
may have removed important content.

```sh
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser render --outputs markdown,text --clean-document --no-js \
  --html '<p>Measure <b>when cold</b> only.</p><nav>Other years</nav>'
```

Send the equivalent JSON to `POST /v1/render`:

```json
{
  "html": "<p>Measure <b>when cold</b> only.</p><nav>Other years</nav>",
  "outputs": ["markdown", "text"],
  "clean_document": true,
  "javascript": false
}
```

```json
{
  "markdown": "Measure **when cold** only.\n",
  "text": "Measure when cold only.",
  "fallback": false,
  "warnings": []
}
```

The two requested outputs can appear in either order. Adding `tables`
opts into [section records](SECTION-RECORDS.md) with stricter checks.
Adding `grids` instead returns [structural cells](GRIDS.md) with independent
warnings. `grids` also works alone. Choose [omissions](OMISSIONS.md)
as the third output to locate warnings within the selected subtree.
Choose [passages](PASSAGES.md) to include those locations alongside
filter causes and byte ranges in visible text.
For static HTML with scripts disabled, [form_prose](FORM-PROSE.md)
adds isolated review blocks from otherwise omitted forms. Choose
[context](CONTEXT.md) instead for heading paths, scope IDs, gaps and grids
from a single static HTML input under the same restrictions.
Other combinations with `clean_document` on `render` return a request error. `selector` scopes
both views. `main_only`, `article_only` and `prefer_markdown` are incompatible.
Normal `render` requests and single-output `markdown --clean-document` keep
their existing response types. Set script and network policies separately.

## How it works

The design follows the
[Firecrawl transformer sequence](https://github.com/firecrawl/firecrawl/blob/1a37707303568ba93e10e160834370e27bd06468/apps/api/src/scraper/scrapeURL/transformers/index.ts#L446-L455):
derive multiple outputs from the same page. It uses Blood's render job,
DOM, CSS, Markdown grid and plain-text reader. There is no second page
load or Firecrawl dependency. Both writers use one selector and the same
class-filter decision. Closed native disclosures are opened in a private
copy with styles recomputed once. The paired mode treats `aria-hidden="true"`
and the `hidden` class conservatively, including when external CSS is absent.
It skips implicit link transfers and inferred symbols for empty cells.

## Consuming the response

1. If `fallback` is true, keep the original extraction route. The renderer
   only returns a signal; it never invokes another service.
2. Apply the caller's page checks, such as minimum useful text, maximum size,
   block detection and source identity. A long link destination can inflate
   the Markdown length without adding any readable content.
3. Check the quote and its supporting context together within one view.
   Record which view matched. Deduplicate by source and evidence ID.
   Combining a quotation from one view with a qualifier from the other can
   invent a relationship. For a table, verify the row and column headers,
   values, units and applicable section together in the structured view.

| Warning | Meaning |
|---|---|
| `excluded_root` | The requested root is outside the readable scope. Both outputs are empty. |
| `hidden_structure` | A skipped hidden subtree contains a table, definition list, grid or tab panel. |
| `filtered_structure` | A content filter dropped structured material, for example a table inside a form. |
| `hidden_prose`, `filtered_prose` | An inspected skipped subtree contains at least 160 UTF-8 bytes of trimmed text nodes. |
| `partial_grid` | A row group, row or cell was hidden. Both outputs are withheld to prevent shifted columns. |
| `relaxed_classes` | The initial Markdown was empty. Both views use the [less restrictive retry](CLEAN-DOCUMENT.md). |
| `empty_view` | At least one view is blank. |

The warnings are heuristics. The 160-byte cutoff is a conservative starting
point and varies in effect by language. Ordinary navigation landmarks and
controls are skipped without measuring their contents. Short omissions,
custom widgets, content requiring interaction, missing network resources
and conflicting visible sections can still go undetected. A response with
no warnings cannot establish factual accuracy or scope by itself.

## Offline validation

```sh
blood test extract
blood test app -k 'document pair'
python3 -B tests/smoke/paired.py out/bin/blood-browser
python3 -B tests/smoke/document.py out/bin/blood-browser
node tests/smoke/article.mjs out/bin/blood-browser
node tests/smoke/smoke.mjs out/bin/blood-browser --js
```

The paired test uses invented inputs. It checks separate quotation and
table matches, rejects cross-view combinations and wrong row assignments,
and exercises hidden panels, hidden cells, filtered prose, selector scope,
expanded disclosures and ordinary render compatibility.

## Selected public-page comparison

On 82 identical HTML responses (63 earlier controls, 19 additional pages)
the paired mode took a median 5.42 ms on a warm macOS ARM64 loopback
service. The reference Firecrawl HTML cleanup and Markdown conversion
in a network-disabled local container took 11.295 ms. These timings use
different runtimes and exclude page acquisition. The original Markdown
mode's scores and length decisions were unchanged on all 82 pages.

The comparison kept the first extractor on long pages. On the remaining
39 pages it required no warnings, at least 800 stripped Markdown characters,
at least 350 stripped plain-text characters and the caller's size and block
checks. These are **experiment settings**, not built-in product thresholds.
The comparison scored each view independently and deduplicated matching
records. Entries had to satisfy the quotation and contextual checks in the
same view. Each page was scored against the same-input reference, including
pages where the reference matched no records.

| Short-page outcome | Pages | Reference quotations | Dated matches |
|---|---:|---:|---:|
| Accepted paired result | 14 | 17/17 | 7/7 |
| Used reference after a warning or length check | 25 | 32/32 | 20/20 |
| Total with fallback | 39 | 49/49 | 27/27 |

The additional set contributed eight short pages, only three accepted.
Two of the 14 accepted pages had no matching reference quotation. Without
fallback the paired outputs missed ten reference quotes and seven dated
matches on the short pages. Treat these counts as retention checks on a
selected sample. They cannot establish general factual equivalence.

For the 39 short pages the simulated serial cost was **914.63 ms**:
395.60 ms for both Blood views on every page plus 519.03 ms for the
25 reference conversions. Reference conversion alone took **715.22 ms**.
The 14 accepted conversions saved 65.18 ms, while the other 25 incurred
264.59 ms of additional Blood work. This experiment does not justify
replacing the existing route. A deployment decision needs end-to-end
measurements including any avoided second fetch.
