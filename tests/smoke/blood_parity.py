"""Compare unmodified extraction commands against an independent upstream binary."""

import json
from pathlib import Path
import subprocess
import sys


def cases():
    docs = [
        (
            '<title>Å</title><main><a href="https://example.invalid/x">X</a>'
            '<p>03 <b>mm</b> ± 1</p><script>document.title="Updated"</script></main>'
        ),
        (
            "<article><h1>Hours</h1><table><tr><th>Day<th>Time<tr><td>Sun<td>09</table>"
            "<details><summary>Note</summary>Winter</details></article>"
        ),
        (
            '<form><main><p>Public text</p><input value="sample"></main></form>'
            "<aside hidden>Other model</aside><footer>Footer</footer>"
        ),
    ]
    commands = [
        ["text"],
        ["markdown"],
        ["html"],
        ["links"],
        ["metadata"],
        ["tables", "--format", "json"],
        ["render", "--outputs", "text,markdown,html"],
        ["eval", "--script", "document.title"],
    ]
    for i, html in enumerate(docs):
        for command in commands:
            for flags in ([], ["--no-js"]):
                args = command + flags + ["--html", html]
                yield f"fixture {i} {command} {flags}", args


def capture(binary):
    return {
        key: subprocess.check_output([binary, *args], timeout=15).decode("utf-8")
        for key, args in cases()
    }


if __name__ == "__main__":
    snapshot = Path(__file__).with_name("blood-v0.1.1.json")
    if len(sys.argv) == 2:
        expected = json.loads(snapshot.read_text(encoding="utf-8"))
    elif len(sys.argv) == 3:
        expected = capture(sys.argv[1])
    else:
        raise SystemExit("usage: blood_parity.py [UPSTREAM] VIYOO")
    actual = capture(sys.argv[-1])
    if expected.keys() != actual.keys():
        raise ValueError("Blood fixture list changed")
    for key, value in expected.items():
        if actual[key] != value:
            raise ValueError(f"{key} differs from Blood")
    print(f"{len(actual)} matching default extraction results")
