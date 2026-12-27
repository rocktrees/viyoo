"""Form review projection. No information may cross a control, item or card."""

import sys
from pathlib import Path

from form_prose import cli


def run(binary):
    def review(fragment):
        html = (
            "<form><article>"
            + fragment
            + "<p>"
            + "filler " * 28
            + "</p></article></form>"
        )
        output = cli(binary, html, ["markdown", "text", "context"])
        assert output["fallback"] and not output["form_context_truncated"]
        blocks = output["form_context"]
        assert all("PRIVATE" not in b["text"] for b in blocks)
        return blocks

    for element in (
        "<button>PRIVATE</button>",
        "<label>PRIVATE</label>",
        "<textarea>PRIVATE</textarea>",
        "<table><tr><td>PRIVATE</table>",
        "<input value=PRIVATE>",
        "<select><option>PRIVATE</select>",
        "<span hidden>PRIVATE</span>",
        "<span aria-hidden=' true '>PRIVATE</span>",
        "<span contenteditable>PRIVATE</span>",
        "<span tabindex=0>PRIVATE</span>",
        "<span slot=x>PRIVATE</span>",
        "<span inert>PRIVATE</span>",
        "<span role=button>PRIVATE</span>",
        "<custom-copy>PRIVATE</custom-copy>",
        "<details><summary>PRIVATE</summary>PRIVATE</details>",
        "<span onclick='x()'>PRIVATE</span>",
    ):
        blocks = review("<h2>Local</h2><p>Before" + element + "After</p>")
        assert blocks[1]["text"] == "Before" and blocks[1]["headings"] == [
            blocks[0]["node"]
        ]
        assert blocks[2]["kind"] == "gap" and blocks[3]["text"] == "After"
        assert not blocks[3]["headings"]
    blocks = review("<div><h2>First</h2><p>08 mm</p></div><div><p>03 mm</p></div>")
    assert blocks[1]["headings"] and not blocks[2]["headings"]
    blocks = review("<h2>Level</h2><ul><li>One<li>Two</ul>")
    assert blocks[1]["scope"]["item"] != blocks[2]["scope"]["item"]
    assert not blocks[1]["headings"] and not blocks[2]["headings"]
    print("Form context exclusions and local ownership passed")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
