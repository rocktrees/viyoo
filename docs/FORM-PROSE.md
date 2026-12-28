# Static article text inside forms

Some publishing systems wrap the entire page in one HTML form. Cleaning
that page can discard the article with the form. The experimental
`form_prose` output lets a reviewer inspect the article while preserving
the ordinary pair and its fallback decision. The
[HTML roadmap](EXTRACTION-ROADMAP.md#static-html-milestones) tracks its
relationship to other extraction work.

Supply a static HTML snapshot with JavaScript disabled and no actions.
Request `markdown`, `text` and `form_prose` in any order with
`clean_document` enabled. An optional selector must resolve to one element.
Pass public documents only. This filter is not a redaction service.

```sh
out/bin/blood-browser render --no-js --clean-document --outputs markdown,text,form_prose \
  --html '<form><main><article><h1>North loop</h1><p>On weekdays the first shuttle departs from the main gate. Passengers changing to the express service should remain on board until the second stop after the library.</p><label>Find a stop<input></label><p>Weekends differ.</p></article></main></form>'
```

For `POST /v1/render`, use the same HTML as `html`, set `javascript` to
false and `clean_document` to true, then specify
`"outputs": ["markdown", "text", "form_prose"]`. The operation inspects the
existing DOM. Acquisition policy and network isolation belong to the caller.

## Reading the result

The first four fields are the [original pair](PAIRED-RENDER.md). Never
replace `text` with a review block or clear `fallback`. Two fields are added.

- `form_prose` contains blocks in document order. Each has `form_node`,
  `scope_node` (innermost entered main or article), `first_node`, `last_node`
  and whitespace-normalized `text`. These node numbers are local to one DOM.
  The example yields two blocks in one article. A label separates them.
- `form_prose_truncated` means a work or output limit was hit. All blocks
  are discarded in that case. An empty array without truncation can mean
  there was no suitable form, no visible landmark or a structural hold.

Only a literal form recorded as `filtered_prose` by the paired reader is
eligible. The threshold is 160 trimmed UTF-8 bytes across its text nodes.
Only literal main and article landmarks inside that form establish scopes.
The reader checks ancestor visibility, traverses a restricted set of HTML
elements and emits text nodes. It never reads control values as prose.
Inputs, labels, editable subtrees, unknown widgets, navigation, hidden
content and unsupported tags cut a block. Article, main, section and list
item boundaries also cut blocks. Paragraph and heading breaks within a
block become line breaks. A form flagged for filtered structure has no
recovery path. A partial grid suppresses recovery for the whole document.

The extra pass allows up to 32,768 traversal events including ancestor
checks, 131,072 bytes of source text inside eligible landmarks and 256
blocks in total. It inherits the omission limit of 128 locations. Whitespace
normalization and generated line breaks can change the output length.

Visibility uses available styles and DOM attributes. Missing stylesheets,
visual overlays, positioned elements or text authored as regular prose can
mislead a reader. These blocks do not prove visual order, applicability,
completeness, or that a nearby heading governs a value. Never join across
a cut or use a sibling to supply missing context.

## Verification

```sh
blood check
blood test extract -k 'form prose'
python3 -B tests/smoke/form_prose.py out/bin/blood-browser
```

Pass an optional second executable to the smoke test to verify all four
pair fields against a previous build. The suite uses synthetic documents,
checks CLI and loopback HTTP responses and validates rejection and limits.
