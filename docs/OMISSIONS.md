# Locate missing context in a clean render

A page with two schedules may hide an alternate panel in only one of
them. The [paired renderer](PAIRED-RENDER.md) reports `hidden_structure`
once for the page. Request `omissions` to find which section contains
each flagged subtree without copying its text into the report.

```sh
out/bin/blood-browser render --no-js --clean-document \
  --outputs markdown,text,omissions \
  --html '<main><section>Today<div hidden role=tabpanel>Draft</div></section><section>Tomorrow</section></main>'
```

The same request as JSON for `POST /v1/render`:

```json
{
  "html": "<main><section>Today<div hidden role=tabpanel>Draft</div></section><section>Tomorrow</section></main>",
  "javascript": false,
  "clean_document": true,
  "outputs": ["markdown", "text", "omissions"]
}
```

Example response (node numbers may differ):

```json
{
  "markdown": "Today\n\nTomorrow\n",
  "text": "Today\nTomorrow",
  "fallback": true,
  "warnings": ["hidden_structure"],
  "omissions": [
    {"node": 7, "scope_node": 5, "scope_kind": "section", "warnings": ["hidden_structure"]}
  ],
  "omissions_truncated": false
}
```

## Contract

- Request the three outputs in any order. A `selector` must match exactly
  one element. `omissions` cannot be requested by itself or with `grids`
  or `tables`. For visible ranges and causes, request [passages](PASSAGES.md)
  in place of `omissions`. Ordinary paired responses keep their four original fields.
- Each entry marks one warning site in traversal order. `node` identifies
  the skipped subtree root or a visibility-suppressed table element.
  `scope_node` identifies the nearest enclosing `section`, `article` or
  `main` entered by the same reader. If none exists, it identifies the
  nearest enclosing `div` or `table` strictly inside the selection. These
  are physical containers only. `scope_kind` gives the tag name, or `root`
  for the selected root when neither rule applies. The search stops at the
  selection boundary and never infers a heading from a sibling. Consumers
  of the earlier preview can treat `div` and `table` as `root` for policy.
- These integers are local to one snapshot. Compare them within this
  response only. No DOM IDs, links, labels or omitted text are included
  in location entries. The visible text views still contain page content.
- `warnings` on a location can include `hidden_structure`,
  `filtered_structure`, `hidden_prose`, `filtered_prose` and `partial_grid`.
  A skipped cell may carry both a structure warning and `partial_grid`.
  Repeated occurrences stay separate. The page's `warnings` remain
  deduplicated in the original order.
- The first 128 locations are retained. `omissions_truncated: true` means
  additional locations were dropped. The reader continues checking the
  entire selection. A later partial grid still suppresses both text views.

## Using the result

Keep honoring `fallback` even when the locations array is empty. A retry
with relaxed class filtering, an excluded root or an empty view can trigger
fallback without a specific omitted subtree. The pair's existing visibility
and 160-byte prose heuristics still apply. A short qualifier may be missed.
Two sections can also share a footnote or heading. A location indicates
containment; it cannot certify an unaffected sibling.

The renderer performs no second fetch or selective retry. To compare the
four existing fields against a previous build, run:

```sh
blood test extract -k omissions
blood test app -k 'omissions validate'
python3 -B tests/smoke/omissions.py out/bin/blood-browser /path/to/previous/blood-browser
```

Omit the last argument to compare the two output modes on one binary.
