# Structural grids

Use `grids` for table geometry, `tables` for a matrix or CSV, and
[section records](SECTION-RECORDS.md) for strict rectangular rows. A grid
preserves what the document supplied. Consumers choose labels, units, data
types, keys and which warnings they can tolerate.

```sh
out/bin/blood-browser render --no-js --clean-document --outputs grids \
  --html '<h2>Forecast</h2><table><tr><th rowspan=2>Zone<th colspan=2>Temperature<tr><th>Low<th>High<tr><th scope=row>West<td>02<td>17</table>'
```

For HTTP, `POST /v1/render` with `clean_document: true`, `javascript: false`
and `outputs: ["grids"]`. Supply `html` or `url`. The optional `selector`
must match exactly one element. Grid-only requests skip text and Markdown
conversion. `["markdown","text","grids"]` adds the [clean pair](PAIRED-RENDER.md)
from the same expanded snapshot. Its `fallback` and `warnings` retain
their original meaning for the two text views. Read `grid_warnings` and
the individual table warnings separately.

## Format

`grids` follows document order. Node numbers belong to this snapshot only.
For the example, the two temperature columns reference the same parent
header and different leaf headers. The string `02` retains its leading zero.

- `table_node`, `heading_node`, `heading`, `caption`: heading is the
  immediately preceding sibling heading, ignoring whitespace. A single
  `aria-labelledby` ID may identify the last preceding heading under the
  same parent within the selection. Hidden, duplicate or unresolved targets
  do not supply a heading. A missing heading uses node `0`.
- `rows`: row node, group node, physical `kind` (`head`, `body`, `foot`)
  and ordered `row_headers` node numbers. `header_rows` counts leading
  all-header rows, including inferred headers outside `thead`.
- `columns`: ordered `column_headers` node numbers, outermost first.
- `cells`: one entry per physical cell with `node`, zero-based `row` and
  `column`, `rowspan`, `colspan`, `header`, `scope` and string `value`.
  Blank cells remain present. Ordinary whitespace collapses; explicit
  line breaks are newlines. Never duplicate a spanning value across keys.
  `explicit_headers` contains resolved node numbers in the source attribute's
  order, or an empty list when the cell has no `headers` attribute.

For example, a cell with `headers="west start"` can reference a row header
and a column header. Each ID must be unique across the document and the set
must match both geometric paths exactly. Header lists may appear on unit
data cells, with up to 32 references in 1,024 bytes. The order of the list
does not change the row and column paths. A `scope="rowgroup"` header
must occupy the first column and span its whole physical row group.

## Consumer policy

Keep a consumer's schema in its own module. For example, a forecast reader
can resolve its expected column paths like this (Python):

```python
def forecast_columns(report):
    if report["grid_warnings"] or len(report["grids"]) != 1:
        return None
    grid = report["grids"][0]
    if grid["warnings"] or grid["context_warnings"] or grid["heading"] != "Forecast":
        return None
    cells = {cell["node"]: cell["value"] for cell in grid["cells"]}
    paths = [tuple(cells[n] for n in col["column_headers"]) for col in grid["columns"]]
    expected = [("Zone",), ("Temperature", "Low"), ("Temperature", "High")]
    return paths if paths == expected else None
```

Check source, scope, row type and units independently before using a value.
The browser never infers an application schema. For explicitly associated
fields outside a table, see the existing `extract --spec` interface.

## Limits

`grid_warnings` reports unbound prose, omitted context, excluded roots,
held grids, missing grids or limits. `context_warnings` marks missing labels,
unresolved references, absent column headers or missing body. Geometry
can survive incomplete context. Table `warnings` withhold cells, rows and
columns for damaged geometry, unsupported header references, hidden or
complex content, nested tables or limit violations. Never fill gaps from
another view. External styles and occlusion can affect visibility.

The supported subset uses leading column headers and leftmost row headers.
Ambiguous or incomplete `headers` lists, `rowspan=0`, intersecting spans,
spans across row groups and ragged rows are held. Limits per grid: 4,096
rows, 128 columns, 16 header rows, 65,536 occupied slots and 1,000,000
field input bytes. The shared layout routine may also trim extreme span
expansion; this projection rejects trimmed results. The document caps
output at 128 tables, 65,536 physical cells and 2,000,000 cell and caption
bytes. Transport limits still apply.

Run `python3 -B tests/smoke/grids.py out/bin/blood-browser` for offline
examples, including malformed spans and hidden alternate data.

## Check legacy row references

Some older HTML-to-text collectors omitted the separator between adjacent
cells. Use the optional Python [row lookup](../tools/row_evidence.py) only
when reconciling those references. It consumes an existing clean pair
with grids. No changes to the renderer, network requests or default outputs
are needed. For example, given a temperature table with the two cells
`West` and `-12 °C`, an old reference may have stored `West-12 °C`.

```python
from tools.row_evidence import locate_rows

location, = locate_rows(bundle, ["West-12 °C"])
if location is not None:
    grid = bundle["grids"][location.grid]
    row = grid["rows"][location.row]
    cells = [c for c in grid["cells"] if c["row"] == location.row]
```

The match must cover every nonblank cell in a single complete body row
of a grid with headers. The lookup skips rows with blanks or spans, a
held grid and a pair carrying warnings. Duplicate keys among eligible
rows produce no result, including collisions such as `1 | 23` and
`12 | 3`. Keys use NFC, whitespace collapse inside each cell and exact
case. Boundary positions use Unicode characters in that normalized key.
They are not byte offsets into the source document.

This is a review aid only. Check page `grid_warnings`, table
`context_warnings`, the heading, caption, row and column headers, units
and surrounding qualifiers before using any value. A location never
proves a concatenated number or supplies a missing label. Keep the
original values separate. Run `python3 -B tests/smoke/test_row_lookup.py`
for the standalone checks.
