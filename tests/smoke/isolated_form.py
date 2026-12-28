"""The optional review helper cannot supply a missing qualifier or control."""

import copy
import sys
from pathlib import Path

from form_prose import cli

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prose_review import isolated_form_prose


def run(binary):
    def read(html):
        return cli(binary, "<form>" + html + "</form>", ["text", "markdown", "context"])

    text = "A café on the east side. " + "A longer paragraph for the reader. " * 12
    paragraph = f"<p>{text}</p>"
    article = f"<article><h2>Local heading</h2>{paragraph}</article>"
    report = read("<input value='no'>" + article)
    before = copy.deepcopy(report)
    plain = "Local heading\n" + text.replace("é", "e\u0301")
    (index,) = isolated_form_prose(report, plain)
    assert report["form_context"][index]["text"].strip() == text.strip()
    assert report == before and report["fallback"]
    for changed in (
        plain + plain,
        plain.strip() + "extra",
        "prefix" + text,
        plain.replace(".", ""),
        plain.upper(),
        "",
    ):
        assert not list(isolated_form_prose(report, changed))
    for html in (
        article + article,
        f"<article>{paragraph}<input></article>",
        f"<main><article>{paragraph}</article><span hidden>Except here</span></main>",
        f"<article><button>{text}</button></article>",
        f"<article><table><tr><td>{text}</td></tr></table></article>",
    ):
        assert not list(isolated_form_prose(read(html), plain))
    for k in report:
        if k.endswith("_truncated"):
            assert not list(isolated_form_prose(report | {k: True}, plain))
    for field, value in (
        ("warnings", ["filtered_prose", "unknown"]),
        ("fallback", False),
        ("grid_warnings", ["partial"]),
    ):
        assert not list(isolated_form_prose(report | {field: value}, plain))
    for k in ("node", "first_node", "last_node"):
        altered = copy.deepcopy(report)
        altered["form_context"][index][k] = 0
        assert not list(isolated_form_prose(altered, plain))


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
