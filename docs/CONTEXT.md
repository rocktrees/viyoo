# Review text in its original context

A catalog can repeat the value 03 under two different headings. The
experimental `context` projection records which heading nodes preceded a
piece of prose, when that history was cut and which structure owns it.
The usual clean pair and its fallback decision stay intact.

```sh
out/bin/blood-browser render --no-js --clean-document --outputs markdown,text,context \
  --html '<article><h1>North</h1><h2>Monday</h2><p>03 mm</p><h2>Tuesday</h2><p>02 mm</p></article>'
```

For HTTP, supply the same markup as `html` in `POST /v1/render`. Set
`javascript` to false, `clean_document` to true and `outputs` to
`["markdown","text","context"]`. Order is immaterial. Do not supply actions.
An optional selector must identify one element. It limits the index to that
subtree. Supply public static HTML under your own acquisition and network
policy. The index operates on one DOM, without a second page fetch.

## Reading the response

The original `markdown`, `text`, `warnings` and `fallback` fields retain
their [paired contract](PAIRED-RENDER.md). Keep honoring fallback. The
additional `context` array is a separate review view. Do not splice it into
the original or concatenate neighboring blocks to form a quote.

| Kind | How to interpret it |
| --- | --- |
| `heading` | `node` is an HTML heading. `level` is 1 through 6. `headings` lists preceding ancestor headings, outermost first. |
| `prose` | `text` is a visible run with normalized whitespace. `first_node` and `last_node` bound the contributing text nodes. `headings` contains source IDs for the current outline. |
| `gap` | `node` marks a skipped element or damaged heading. The gap itself has no text. See `gap_kind` below. The next block starts with no inherited heading. |
| `table` | Use `node` to find a matching `table_node` in `grids` from this response. A missing or warned grid requires review. |

Each block's `scope` records the innermost form, main, article, section
and list item entered by this reader. Zero means absent. Node IDs are
local to this snapshot. In the example, both values share the same article
and first heading. Their second heading IDs differ. To inspect them in Python:

```python
if not response["context_truncated"]:
    titles = {b["node"]: b["text"] for b in response["context"] if b["kind"] == "heading"}
    for b in response["context"]:
        if b["kind"] == "prose":
            print([titles[n] for n in b["headings"]], b["text"])
```

An equal or higher heading replaces the preceding branch. Entering or
leaving a scope clears the path. Returning from a heading's local parent
also clears it. Sibling divs are separate text runs. Skipping a descendant
inside a heading invalidates the whole label. The reader never attaches a
page title as a missing heading. Unsupported roles can produce gaps.

The static allowlist is shared with [form prose](FORM-PROSE.md). Only
a form with an existing filtered-prose omission can contribute text,
inside a main or article. The narrower context view may split a previous
form block. [Grid](GRIDS.md) warnings and header paths remain independent.
Resolve row and column node IDs within the same grid. Verify units and
qualifiers in the application. Never transfer a header from another table.
A partial grid suppresses the whole context index.

## Proving source containment

The `sources` array is recorded while writing the paired `text`.
Each range covers one run of text, including inline formatting. Offsets
are UTF-8 bytes, beginning at `start_byte` and stopping before `end_byte`.
The beginning may contain generated whitespace. Use the same response
for both the offsets and text. A node number is an identity, never a
document-order comparison.

```html
<article><h2>Morning</h2><p>03 <b>mm</b></p><p>Only when cold.</p>
<div>Afternoon</div><p>05 mm</p></article>
```

The heading and first two paragraphs each have a separate range and
share one `group`. Entering the div ends that group. Leaving the div
starts a new one even when the surrounding article ID is unchanged.

| Field | Meaning in this response |
| --- | --- |
| `first_node`, `last_node` | Contributing text nodes at the range endpoints |
| `owner` | Local container, including divs and block quotes |
| `scope` | Innermost main, article, section or list item |
| `heading` | Heading node on heading ranges only |
| `group` | Consecutive ranges within one uninterrupted container and heading region |
| `interrupted` | An omission touched this edge. Check every member of the group. |

Zero means no applicable node. For example, to read reviewable ranges
from Python, skip whole groups with an interruption.

```python
from itertools import groupby

if not (response["fallback"] or response["context_truncated"] or response["sources_truncated"]):
    raw = response["text"].encode()
    for _, entries in groupby(response["sources"], key=lambda s: s["group"]):
        members = list(entries)
        if any(s["interrupted"] or not s["scope"] for s in members):
            continue
        for s in members:
            print(s["owner"], raw[s["start_byte"]:s["end_byte"]].decode().strip())
```

Locate a quote wholly inside one non-heading range. An adjacent
paragraph can contribute to the size of the surrounding window or
reveal conflicts. Never use it to fill in a missing label or finish
a quote. A group boundary cuts the association even when the plain
text looks continuous. Slots, custom widgets, focusable notes, hidden
nodes and tables can leave text unindexed. Check the context outline
for conflicting parent headings as well. A range proves source location
only. Applications must still evaluate meaning and applicability.

### Protected article text

`protected_runs` is a separate review output for two specific kinds
of omission. A layout div labeled as a sidebar or widget may contain
an actual main or article. A form can be classified as structural
because one child contains a table or definition list. In either case
the bounded reader looks only inside literal main or article landmarks,
isolates paragraphs and headings and omits controls, labels, tables,
hidden regions, comments and unknown widgets. It returns the wrapper
and scope IDs, the first and last text node IDs and the isolated text.
A protected run has no offsets into the paired text. Do not splice it
into a source window. Preserve the fallback decision.

`sources_truncated` clears all source ranges on exhaustion of 65,536
events, 256 levels or 1,024 ranges. `protected_truncated` clears all
protected runs at the landmark scan limit of 32,768 visits, 131,072
source bytes or 256 runs. Context truncation suppresses both outputs.
Use the caller's own trusted document URL with supplied HTML to resolve
relative Markdown links. [The inline example](examples.md) describes
this mode. Keep network isolation and block resource loading separately.

## Custom components

A page may declare paragraphs and headings in the light DOM of a custom
element. The optional context response now includes a separate
`components` list. These are **unverified static runs for review**. The
active slide, external styles and actual semantics of each component can
be unknown. Never accept a claim based solely on this list. Ordinary
text and Markdown can already contain the same words.

```html
<x-deck slide-count="2">
  <div slot="a"><x-copy as="p">03 mm<sup tabindex="0">1</sup>except snow</x-copy></div>
  <div slot="b"><x-copy as="p">05 mm</x-copy></div>
</x-deck>
```

Here the context array still has a single gap. The three runs are
`03 mm`, `except snow` and `05 mm`. The first two have the same `node`
and `slot_node` and both have `interrupted: true`. Never join them.
The third belongs to another slot. The focusable note stays out of the list.

Each run records the outer `gap_node`, the text component's `node`,
the nearest slotted container's `slot_node` (zero if absent), and the
first and last contributing text nodes. A slot ID identifies the source
container only. The `hint` field accepts a declared `as` of `p`, `span`
or `h1` through `h6`. A hint creates no heading path. The reader inspects
one text element at a time, allowing simple emphasis, spans, line breaks
and a single wrapping paragraph. A focusable superscript cuts the run.
Any other unsupported descendant invalidates that text element in full.

Traversal through custom parents requires recognized layout attributes
such as a column span or slide count. Only ordinary divs and restricted
layout wrappers may intervene. The reader ignores attribute values on
slotted and annotated divs and checks the static visibility and noise rules
at each step. It never opens a form, disclosure, control or shadow root
to search for text components. Unknown widget state remains unresolved.

`gap_kind` is empty on non-gaps. Diagnostic categories include
`heading`, `role`, `control`, `media`, `noncontent`, `structure`,
`disclosure`, `noise` and `other`. Component gaps distinguish a text
candidate (`component_text`), a layout yielding candidates
(`component_layout`), and rejected or empty candidates
(`component_attribute`, `component_structure`, `component_filtered`,
`component_form`, `component_empty`, `component_other`, `component_limit`).
A gap labels a whole skipped subtree. The count is independent of how
many runs were found. All gaps still break heading inheritance.

## Limits and guarantees

The extra walk allows 65,536 traversal events, 262,144 bytes of eligible
source text, 128 nested semantic scopes and 1,024 blocks, including gaps.
A truncated omission list or exhausted context budget sets
`context_truncated` and discards the index and grids. Grid-specific limits
and warnings still apply. Component recovery has an independent limit of
16,384 visits, 131,072 source bytes and 1,024 runs. On overflow,
`components_truncated` is true and the entire component list is discarded,
including earlier runs. Check that flag before interpreting any component
category. Context truncation also clears the component list. Preserve leading zeros, signs and units when
matching. Scope, order and visibility are structural clues. They cannot
prove which claim a paragraph supports. Missing styles, page layout,
detached labels or a footnote can change meaning.

```sh
blood check
blood test extract -k 'context index'
blood test extract -k 'gap recovery'
blood test extract -k 'source containment'
python3 -B tests/smoke/context.py out/bin/blood-browser
```

Pass a second executable to verify legacy pair fields against an older build.

## Form context

`form_context` is a separate, ordered review outline. It covers literal
forms withheld as either filtered prose or filtered structure. A definition
list or table elsewhere in the form can trigger the latter classification.
The paired reader still omits the form, and the original `context` outline
and all existing fields retain their earlier meanings.

Each prose run includes the form, enclosing main or article, section and
list-item IDs in `scope`. Its `node` identifies the nearest supported block
container. Use the first and last contributing text nodes to distinguish
runs in that container. Heading IDs refer only to earlier headings in this
form outline. The reader separates paragraphs, resets heading inheritance
at layout, list and semantic boundaries and records explicit gaps for
controls and other exclusions. Content outside passive landmarks, table
values, controls, slotted and focusable subtrees remain excluded. Visibility
is limited to the static checks available to the reader.

The extra walk shares a 32,768-visit and 131,072-input-byte allowance
across all forms and the 1,024-block outline cap. Overflow discards all
form blocks and sets `form_context_truncated`. Also check `context_truncated`,
page warnings and the original fallback decision. An empty array can mean
there was no eligible omission. Never join runs across a gap, import a label
from another outline or treat a recovered passage as approval to skip the
original source.

### Matching passive form passages to ordinary text

For manual review, render the same HTML with the same settings twice. Request
ordinary text and the clean context report separately. Pass both outputs to
[the optional review helper](../tools/prose_review.py).

```python
from prose_review import isolated_form_prose

for index in isolated_form_prose(report, ordinary_text):
    block = report["form_context"][index]
    # Inspect the original node range and its local scope.
```

A result identifies one whole block that occurs once in ordinary text.
Matching preserves case and punctuation, normalizes NFC and whitespace,
and requires word separation by whitespace or a document edge. Gaps under
the same main or article disqualify the passage. Controls outside both
landmarks cannot supply text. The helper rejects partial reports and
unrecognized warnings. An empty clean view is possible when the form
wraps the whole article. Its fallback decision stays in force.

Keep the original report and ordinary text unchanged. A matching block
cannot establish applicability, authorship, completeness or publication
rights. The helper attaches no headings and merges no passages. It runs
only when explicitly invoked.

## Inspecting a held page

Run `python3 -B tests/smoke/blood_parity.py UPSTREAM VIYOO` with an
independent Blood binary to compare eight legacy commands on inline
fixtures with and without scripts. These checks cover default extraction.
The context projection always requires an explicit request.

For manual inspection, [isolated_prose](../tools/prose_review.py) takes
an existing context response. It yields indices into that one snapshot.
No calls to the renderer or network are made by the helper.

```python
from prose_review import isolated_prose

for i, j in isolated_prose(report):
    block = report["context"][i]
    span = report["sources"][j]
    print(i, j, block["headings"], span["start_byte"], span["end_byte"])
```

Only hidden or filtered prose warnings qualify. The nearest article
(or main when there is no article) must contain no recorded gaps.
The block must match an uninterrupted clean source group by node endpoints,
scope and UTF-8 contents. Duplicate block text, truncated projections
and structural warnings disqualify a location. A hit is a place to look.
A qualification outside that landmark may still apply. Check the quote
and headings independently and retain the original fallback. Run
`python3 -B tests/smoke/isolated.py VIYOO` to exercise these boundaries.

For a warning-free response, `article_prose(report)` in the same module yields
triples of block index, source index and all gap indices in the article.
Even warning-free responses can have gaps. Keep those cases on hold and
inspect the missing context. It requires one uninterrupted text node in an article,
outside list items and forms. Compare the whole block against ordinary text
and the archived quotation. Read neighboring blocks separately, including
qualifications in any following list. The helper supplies locations only.
It never clears a warning or changes default output.

### Content inside footer landmarks

A generic `div role="contentinfo"` can wrap long passages in the middle
of a document. The clean reader still excludes it. The optional static
context response now includes `landmark_runs` for separate review.
Each run identifies the wrapper, literal main or article scope, first
and last contributing text nodes, and text. It has no paired byte range
and inherits no heading. A genuine footer inside an article can also
use this role. Never assume these passages are authoritative.

The wrapper must appear as a noise gap inside the selected main or
article. The reader checks ancestors and refuses hidden, interactive
and restricted containers. Actual footer elements and other landmark
roles remain excluded. Paragraphs, controls and wrapper boundaries
break runs. Up to 256 runs share a 128 KiB input text budget and
32,768 traversal steps. If these limits are exceeded, the array is
empty and `landmarks_truncated` is true. Check `context_truncated` too.
Ordinary Blood output, both clean views, warnings, gaps and the
existing protected form and layout views retain their contracts.

### Static questions and answers

For a request to extract literal HTML disclosures, use the static
context output. Each entry in `disclosures` preserves the complete
`summary` and `answer`, their node IDs, the enclosing details node and
its scope. Keep them together. The question can specify a date or
exception that changes the meaning of the answer.

```sh
blood-browser render --no-js --clean-document --outputs markdown,text,context \
  --html '<main><details><summary>When?</summary><p>After 2022 only.</p></details></main>'
```

The reader accepts a summary followed by a single passive paragraph
or div with simple inline text. Forms, controls, hidden text, nested
disclosures and unsupported layouts can leave gaps. The original
context gap stays in place. No headings or neighboring text are
attached. The scan stops at 128 pairs, 128 KiB of input text or
32,768 traversal steps. On overflow it clears the list and sets
`disclosures_truncated`. Check `context_truncated`, warnings and
completeness against the input before using the list. An empty list
does not prove there are no questions. For dynamic or ambiguous
pages, use your usual fallback. Ordinary extraction is unchanged.
