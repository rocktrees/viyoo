"""Compare unmodified extraction commands against an independent upstream binary."""

import subprocess
import sys


def run(upstream, fork):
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
    count = 0
    for i, html in enumerate(docs):
        for command in commands:
            for flags in ([], ["--no-js"]):
                args = command + flags + ["--html", html]
                results = [
                    subprocess.check_output([exe, *args], timeout=15)
                    for exe in (upstream, fork)
                ]
                if results[0] != results[1]:
                    raise ValueError(f"fixture {i} differs on {command} {flags}")
                count += 1
    print(f"{count} matching default extraction results")


if __name__ == "__main__":
    run(*sys.argv[1:])
