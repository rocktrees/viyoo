"""Exercise review isolation against real context and byte offsets."""

import copy
import sys
from pathlib import Path

from form_prose import cli

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prose_review import article_prose, isolated_prose


def run(binary):
    def read(html):
        return cli(binary, html, ["text", "markdown", "context"])

    omit = "<form><p>" + "Filtered note " * 60 + "</p></form>"
    visible = "<p>Å −03 <b>mm</b></p>"
    article = "<article><h2>Label</h2>" + visible + "</article>"
    intact = "<p>One observation – café.</p>"
    whole = "<article>" + intact + "<ul><li>Exception</li></ul></article>"
    clear = read(whole)
    before = copy.deepcopy(clear)
    ((i, j, gaps),) = article_prose(clear)
    assert not gaps
    with_gap = copy.deepcopy(clear)
    blocks = with_gap["context"]
    blocks.append(dict(kind="gap", text="", scope=blocks[i]["scope"]))
    assert list(article_prose(with_gap)) == [(i, j, (len(blocks)-1,))]
    assert clear["context"][i]["text"] == "One observation – café."
    assert clear["sources"][j]["first_node"] == clear["context"][i]["first_node"]
    assert clear == before and not list(isolated_prose(clear))
    for html in (article, whole * 2, omit + whole, "<main>" + intact + "</main>",
                 "<article><ul><li>Only an item</li></ul></article>"):
        assert not list(article_prose(read(html)))
    for edit in ({"warnings": ["unknown"]}, {"sources_truncated": True},
                 {"fallback": True}, {"text": "another snapshot"}):
        assert not list(article_prose(clear | edit))

    report = read(omit + article)
    before = copy.deepcopy(report)
    ((i, j),) = isolated_prose(report)
    span = report["sources"][j]
    raw = report["text"].encode()
    assert (
        raw[span["start_byte"] : span["end_byte"]].decode().strip()
        == report["context"][i]["text"]
        == "Å −03 mm"
    )
    assert report == before and report["fallback"]
    for html in [
        article,
        omit + visible,
        omit + article + article,
        omit
        + "<article>"
        + visible
        + "<div><span hidden>Exception</span></div></article>",
        omit + article + "<table><tr><td hidden>x</td></tr></table>",
        omit + "<article><p>03<span hidden>not</span> mm</p></article>",
    ]:
        assert not list(isolated_prose(read(html)))
    for k in report:
        if k.endswith("_truncated"):
            assert not list(isolated_prose(report | {k: True}))
    for w in ["hidden_structure", "filtered_structure", "relaxed_classes", "unknown"]:
        assert not list(isolated_prose(report | {"warnings": [w]}))
    for field, value in [
        ("first_node", 0),
        ("owner", 0),
        ("scope", 0),
        ("end_byte", 0),
        ("interrupted", True),
    ]:
        altered = copy.deepcopy(report)
        altered["sources"][j][field] = value
        assert not list(isolated_prose(altered))
    report["sources"][0]["interrupted"] = True
    assert not list(isolated_prose(report))


if __name__ == "__main__":
    run(sys.argv[1])
