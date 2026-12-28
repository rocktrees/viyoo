"""Static HTML only. Every label, quote and table is invented."""

import itertools
import json
import sys
from pathlib import Path

from form_prose import FILL, cli, http


def run(binary, baseline):
    names = ["markdown", "text", "context"]

    def check(html, *args, outputs=names):
        r = cli(binary, html, outputs, *args)
        old = cli(baseline, html, names[:2], *args)
        assert {key: r[key] for key in old} == old
        assert "PRIVATE" not in json.dumps(
            [
                r["context"],
                r["grids"],
                r["components"],
                r["protected_runs"],
                r["landmark_runs"],
                r["disclosures"],
            ]
        )
        assert not r["context_truncated"] or not (r["context"] or r["grids"])
        assert (
            not (r["context_truncated"] or r["components_truncated"])
            or not r["components"]
        )
        assert all(bool(b["gap_kind"]) == (b["kind"] == "gap") for b in r["context"])
        assert not r["sources_truncated"] or not r["sources"]
        assert not r["protected_truncated"] or not r["protected_runs"]
        if r["context_truncated"]:
            assert not r["protected_runs"] and not r["sources"]
        raw = r["text"].encode()
        end = group = 0
        for span in r["sources"]:
            a, b = span["start_byte"], span["end_byte"]
            assert end <= a < b <= len(raw) and span["group"] >= group
            assert raw[a:b].decode() and "PRIVATE" not in raw[a:b].decode()
            if span["group"] == group:
                assert not raw[end:a].strip()
            end, group = b, span["group"]
        return r

    def disclosure(body, question="Which <strong>edition</strong>?"):
        return f"<details><summary>{question}</summary>{body}</details>"

    first = disclosure("<p>Only <em>after</em> 2022.</p>")
    second = disclosure("<div>Except <a href='/a'>edition 3</a>.</div>", "When?")
    together = "<main>" + first + second + "</main>"
    one, two = check(together)["disclosures"]
    assert (one["summary"], one["answer"]) == ("Which edition?", "Only after 2022.")
    assert (two["summary"], two["answer"]) == ("When?", "Except edition 3.")
    assert one["node"] != two["node"] and one["scope"] == two["scope"]
    assert one["node"] < one["summary_node"] < one["answer_node"]
    for body in (
        "<p>PRIVATE</p><p>more</p>",
        "<p hidden>PRIVATE</p>",
        "<div><button>PRIVATE</button></div>",
        "<p>PRIVATE<span style='display:none'>x</span></p>",
        "PRIVATE<p>answer</p>",
        "<div>PRIVATE" + first + "</div>",
        "<p inert>PRIVATE</p>",
        "<p>PRIVATE</p><summary>other</summary>",
        "<p onclick='f()'>PRIVATE</p>",
    ):
        assert not check("<main>" + disclosure(body) + "</main>")["disclosures"]
    assert not check("<form>" + together + "</form>")["disclosures"]
    limited = check("<main>" + first * 129 + "</main>")
    assert limited["disclosures_truncated"] and not limited["disclosures"]

    # Review only. A role cannot attach neighboring headings or enter the pair.
    fragment = '<div role="contentinfo"><p>North <b>03</b></p><p>East</p></div>'
    page = "<main><h2>Morning</h2>" + fragment + "<p>Later</p></main>"
    result = check(page)
    assert "North" not in result["text"] and not result["warnings"]
    assert not result["context"][-1]["headings"]
    gaps = [b for b in result["context"] if b["kind"] == "gap" and b["scope"]["main"]]
    (gap,) = gaps
    assert [r["text"] for r in result["landmark_runs"]] == ["North 03", "East"]
    for run in result["landmark_runs"]:
        assert run["scope"] == gap["scope"]["main"] and run["wrapper"] == gap["node"]
        assert run["first_node"] and run["last_node"]
    adjacent = (
        "<main><div role=contentinfo>One</div><div role=contentinfo>Two</div>"
        "</main><article><div role=contentinfo>Three</div></article><article>Four</article>"
    )
    blocks = check(adjacent)["landmark_runs"]
    assert [r["text"] for r in blocks] == ["One", "Two", "Three"]
    assert len({r["wrapper"] for r in blocks}) == 3
    assert blocks[0]["scope"] == blocks[1]["scope"] != blocks[2]["scope"]
    http(binary, adjacent, check(adjacent), "context")
    assert not check(fragment)["landmark_runs"]
    assert not check(page, "--selector", "h2")["landmark_runs"]
    for outer in (
        "footer",
        "nav",
        "aside",
        "form",
        "button",
        "div hidden",
        "div inert",
        "div tabindex=0",
        "div contenteditable",
        "div aria-hidden=true",
    ):
        assert not check(f"<main><{outer}>{fragment}</{outer.split()[0]}></main>")[
            "landmark_runs"
        ]
    for attr in (
        "hidden",
        "style='opacity:0'",
        "onclick='x()'",
        "aria-hidden=true",
        "contenteditable",
        "inert",
        "class=comments",
        "tabindex=0",
        "slot=test",
    ):
        assert not check(page.replace("<div ", f"<div {attr} "))["landmark_runs"]
    for role in ("navigation", "banner", "complementary", "dialog", "form"):
        assert not check(page.replace("contentinfo", role))["landmark_runs"]
    damaged = (
        "<article><div role=contentinfo>Before<input value=PRIVATE>"
        "<p hidden>PRIVATE</p><table><tr><td>PRIVATE</td></tr></table>"
        "<x-unknown>PRIVATE</x-unknown>After</div></article>"
    )
    assert [b["text"] for b in check(damaged)["landmark_runs"]] == ["Before", "After"]
    for count in (256, 257):
        r = check(
            "<article><div role=contentinfo>" + "<p>A</p>" * count + "</div></article>"
        )
        assert r["landmarks_truncated"] == (count > 256)
        assert len(r["landmark_runs"]) == (0 if count > 256 else count)

    html = (
        "<form><main><article><section><h1>Å</h1><h2>North</h2>"
        + FILL
        + "<h2>South</h2>05 mm</section></article><article>09 mm</article></main></form>"
    )
    for order in itertools.permutations(names):
        r = check(html, outputs=order)
        root, a, x, b, y, z = r["context"]
        assert x["headings"] == [root["node"], a["node"]]
        assert y["headings"] == [root["node"], b["node"]]
        assert z["scope"]["article"] != y["scope"]["article"] and not z["headings"]
        assert (
            x["scope"]["section"] and x["scope"]["form"] and not z["scope"]["section"]
        )
        assert r["fallback"]
    http(binary, html, r, "context")
    for gap in (
        "<span hidden>PRIVATE</span>",
        "<input value=PRIVATE>",
        "<span style='opacity:0'>PRIVATE</span>",
        "<i aria-hidden=true>PRIVATE</i>",
        "<aside>PRIVATE</aside>",
        "<div role=button>PRIVATE</div>",
    ):
        r = check(f"<article><h1>North</h1>03{gap}mm</article>")
        title, left, cut, right = r["context"]
        assert left["headings"] == [title["node"]]
        assert left["text"] == "03" and right["text"] == "mm" and not right["headings"]
        assert cut["kind"] == "gap" and not cut["text"]
    r = check("<h2>Bad<span hidden>PRIVATE</span>label</h2><p>03</p>")
    assert [b["kind"] for b in r["context"]] == ["gap", "prose"] and not r["context"][
        1
    ]["headings"]
    r = check(
        "<main><div><h2>Left</h2>Alpha</div><div>Beta</div><ul><li>03<li>04</ul></main>"
    )
    _, a, b, c, d = r["context"]
    assert (
        a["headings"] and not b["headings"] and c["scope"]["item"] != d["scope"]["item"]
    )
    r = check("<h1>outside</h1><section>inside</section>", "--selector", "section")
    assert not r["context"][0]["headings"]
    t = "<table><caption>Rates</caption><tr><th>Type<th>USD<tr><th scope=row>Bus<td>03</table>"
    r = check(t)
    (grid,) = r["grids"]
    assert r["context"][0]["node"] == grid["table_node"]
    assert grid["rows"][1]["row_headers"] == [grid["cells"][2]["node"]]
    assert grid["columns"][1]["column_headers"] == [grid["cells"][1]["node"]]
    for attr in ("hidden", "contenteditable", 'style="opacity:0"'):
        assert not check(t.replace("<td>03", f"<td {attr}>PRIVATE"))["grids"]
    markup = "<article><h2>Å</h2><p>03 <strong>mm</strong></p><p>Cold</p></article><article>05</article>"
    proof = check(markup)
    http(binary, markup, proof, "context")
    assert [
        proof["text"].encode()[b["start_byte"] : b["end_byte"]].decode().strip()
        for b in proof["sources"]
    ] == ["Å", "03 mm", "Cold", "05"]
    a, b, c, d = proof["sources"]
    assert a["heading"] == proof["context"][0]["node"]
    assert (
        a["group"] == b["group"] == c["group"] != d["group"]
        and a["scope"] != d["scope"]
    )
    for gap in (
        "<i hidden>PRIVATE</i>",
        "<x-opaque>PRIVATE</x-opaque>",
        "<input>",
        "<sup tabindex=0>NOTE</sup>",
        "<script>PRIVATE</script>",
    ):
        cut = check(f"<article>03{gap}mm</article>")
        before, after = cut["sources"]
        raw = cut["text"].encode()
        assert [
            raw[b["start_byte"] : b["end_byte"]].decode().strip()
            for b in (before, after)
        ] == ["03", "mm"]
        assert (
            before["group"] != after["group"]
            and before["interrupted"]
            and after["interrupted"]
        )
    for wrapper in ("div slot=a", "div tabindex=0", "x-dialog", "div contenteditable"):
        assert not check(
            f"<{wrapper}><article>outside</article></{wrapper.split()[0]}>",
            "--selector",
            "article",
        )["sources"]
    for key in (
        "sidebar",
        "widget",
        "sidebar comments",
        "comments",
        "overlay",
        "popup",
        "ads widget",
    ):
        r = check(
            f'<div class="{key}">PRIVATE<article><p>'
            + FILL
            + "<input value=PRIVATE></p><span hidden>PRIVATE</span></article></div>outside"
        )
        assert r["fallback"] and bool(r["protected_runs"]) == (
            key in ("sidebar", "widget")
        )
    for count in (1024, 1025):
        r = check("<article>" + "<p>03</p>" * count + "</article>")
        assert r["sources_truncated"] == (count > 1024) and not r["context_truncated"]
        assert len(r["sources"]) == (1024 if count == 1024 else 0)
    slides = (
        "<article><h2>Before</h2>left<x-deck slide-count=2>"
        "<div slot=first data-index=1><custom-row inline><layout-cell span=4>"
        "<any-label as=h3 variant=title>North</any-label>"
        "<any-label as=p>03 <b>mm</b><sup tabindex=0 role=button>PRIVATE</sup>except snow</any-label>"
        "</layout-cell></custom-row></div>"
        "<div slot=second><other-copy as=p>04<br>mm</other-copy></div>"
        "</x-deck>right</article><article>After</article>"
    )
    r = check(slides)
    http(binary, slides, r, "context")
    _, left, gap, right, _ = r["context"]
    assert (
        left["headings"]
        and not right["headings"]
        and gap["gap_kind"] == "component_layout"
    )
    a, b, c, d = r["components"]
    assert [x["text"] for x in (a, b, c, d)] == [
        "North",
        "03 mm",
        "except snow",
        "04\nmm",
    ]
    assert all(x["gap_node"] == gap["node"] for x in (a, b, c, d))
    assert a["slot_node"] == b["slot_node"] != d["slot_node"] and d["slot_node"]
    assert b["node"] == c["node"] and b["interrupted"] and c["interrupted"]
    assert b["first_node"] != b["last_node"] and not d["interrupted"]
    assert not check(slides, "--selector", "any-label:nth-child(1)")["components"]
    for attr in (
        "role=button",
        "tabindex=0",
        "onclick=x",
        "onfocus=x",
        "hidden",
        "aria-hidden=true",
        "style='opacity:0'",
        "inert",
        "contenteditable",
        "name=x",
        "class=widget",
        "data-value=x",
    ):
        check(f"<x-label as=p {attr}>PRIVATE</x-label>")
    for inside in (
        "<input>",
        "<script>1</script>",
        "<x-label as=p>X</x-label>",
        "<sup tabindex=0>note</sup><button>x</button>",
        "<span hidden>x</span>",
        "<p>one</p><p>two</p>",
        "<template>void</template>",
    ):
        check(f"<x-text as=p>PRIVATE{inside}</x-text>")
    for wrapper in (
        "x-opaque",
        "x-dialog open",
        "details",
        "template",
        "button",
        "div hidden",
        "div data-state=closed",
        "div aria-hidden=true",
        "div class=comments",
        "div inert",
        "div contenteditable",
        "div role=tab",
        "x-cell span=3 tabindex=0",
    ):
        tag = wrapper.split()[0]
        check(f"<x-rows inline><{wrapper}><x-run as=p>PRIVATE</x-run></{tag}></x-rows>")
    check("<form><article>" + FILL + "<x-label as=p>PRIVATE</x-label></article></form>")
    check("<style>x-label {display:none}</style><x-label as=p>PRIVATE</x-label>")
    check("<h2>Hi<x-run as=p>PRIVATE</x-run></h2>")
    report = check("<x-line as=span>07</x-line>" * 227)
    assert len(report["components"]) == len(report["context"]) == 227
    for count in (1024, 1025):
        r = check(
            "<x-deck slide-count=3>" + "<x-run as=p>03</x-run>" * count + "</x-deck>"
        )
        assert len(r["context"]) == 1 and not r["context_truncated"]
        assert r["components_truncated"] == (count > 1024)
        assert len(r["components"]) == (1024 if count == 1024 else 0)
    for size in (1024, 1025):
        report = check("<article>x</article>" * size)
        assert len(report["context"]) == (size if size == 1024 else 0)
        assert report["context_truncated"] == (size > 1024)
    print(
        "Context CLI and HTTP parity, nested scopes, gaps, tables, selectors and limits passed"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[-1]).resolve())
