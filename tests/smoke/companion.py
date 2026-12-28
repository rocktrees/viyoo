"""Static extraction contract. A warning may withhold the clean pair only."""

import json
import subprocess
import sys


def run(binary, baseline):
    def render(html, outputs, *args):
        return json.loads(
            subprocess.check_output(
                [
                    binary,
                    "render",
                    "--no-js",
                    "--html",
                    html,
                    "--outputs",
                    outputs,
                    *args,
                ],
                timeout=15,
            )
        )

    pages = [
        '<main>Å "01" &amp; 03 mm</main><footer>Contact</footer>',
        "<nav>Home</nav><article>Short</article><aside>"
        + "Other text " * 92
        + "</aside>",
        "<details><summary>Title</summary>Closed content</details>",
        '<article>Visible<script>document.body.innerHTML="bad"</script></article><form><p>'
        + "Omitted " * 100
        + "</p></form>",
        "<p>Visible</p><table><tr><td hidden>hidden</td><td>03</td></tr></table>",
        "<main><p>Only here</p></main><footer>Elsewhere</footer>",
    ]
    for i, html in enumerate(pages):
        args = ["--selector", "main"] if i == 5 else []
        plain = json.loads(
            subprocess.check_output(
                [
                    baseline,
                    "render",
                    "--no-js",
                    "--html",
                    html,
                    "--outputs",
                    "text",
                    *args,
                ],
                timeout=15,
            )
        )
        clean = render(html, "markdown,text", "--clean-document", *args)
        for outputs in ("text,clean", "clean,text"):
            assert render(html, outputs, *args) == dict(plain, clean=clean)
        if i == 2:
            assert (
                "Closed content" not in plain["text"]
                and "Closed content" in clean["text"]
            )
        if i in (3, 4):
            assert clean["fallback"] and "Visible" in plain["text"]
        if i == 4:
            assert not clean["text"] and "partial_grid" in clean["warnings"]
    for flags in [
        [],
        ["--no-js", "--clean-document"],
        ["--no-js", "--main-only"],
        ["--no-js", "--selector", "p"],
    ]:
        cmd = [
            binary,
            "render",
            "--outputs",
            "text,clean",
            "--html",
            "<p>a</p><p>b</p>",
            *flags,
        ]
        assert subprocess.run(cmd, capture_output=True, timeout=15, check=False).returncode
    for name in ("clean", "text,clean,html", "text,clean,clean", "markdown,clean"):
        cmd = [
            binary,
            "render",
            "--outputs",
            name,
            "--html",
            "<main>x</main>",
            "--no-js",
        ]
        assert subprocess.run(cmd, capture_output=True, timeout=15, check=False).returncode
    print("Companion parity, isolation and invalid combinations passed")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[-1])
