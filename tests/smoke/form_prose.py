"""Only synthetic, inline documents. No navigation or user-supplied data."""

import itertools
import json
import os
import secrets
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

NAMES = ["markdown", "text", "form_prose"]
FILL = "Sample from the public manual. " * 8
PRIVATE = "PRIVATE"


def cli(binary, html, names, *args):
    return json.loads(
        subprocess.check_output(
            [
                binary,
                "render",
                "--no-js",
                "--clean-document",
                "--outputs",
                ",".join(names),
                "--html",
                html,
                *args,
            ],
            timeout=15,
        )
    )


def verify(result, baseline):
    assert {name: result[name] for name in baseline} == baseline
    blocks = result["form_prose"]
    assert not blocks or result["fallback"]
    assert not result["form_prose_truncated"] or not blocks
    assert PRIVATE not in json.dumps(blocks)
    return blocks


def http(binary, html, expected, output_name="form_prose"):
    names = ["markdown", "text", output_name]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    token = secrets.token_hex(32)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(path, value=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}" + path,
            json.dumps(value).encode() if value else None,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token,
            },
        )
        with opener.open(req, timeout=5) as r:
            return json.load(r)

    with subprocess.Popen(
        [binary, "serve", "--host", "127.0.0.1", "--port", str(port), "--workers", "1"],
        env=dict(os.environ, BLOOD_BROWSER_TOKEN=token),
        stderr=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
    ) as proc:
        try:
            assert b"listening" in proc.stderr.readline()
            output = request("/openapi.json")["components"]["schemas"]["Page"][
                "properties"
            ]["outputs"]
            assert output_name in output["items"]["enum"] and output["maxItems"] == 5
            data = {
                "html": html,
                "outputs": names,
                "clean_document": True,
                "javascript": False,
            }
            assert request("/v1/render", data) == expected
            big = (
                "<form><main>"
                + ("é" * (132000 if output_name == "context" else 66000))
                + "</main></form>"
            )
            large = request("/v1/render", dict(data, html=big))
            assert large[output_name + "_truncated"] and not large[output_name]
            if output_name == "context":
                for inner, exhausted in [
                    ("é" * 65536, False),
                    ("é" * 65537, True),
                    ("<br>" * 16384 + "x", True),
                ]:
                    body = (
                        f"<article>before<x-label as=p>{inner}</x-label>after</article>"
                    )
                    view = request("/v1/render", dict(data, html=body))
                    assert not view["context_truncated"] and len(view["context"]) == 3
                    assert view["components_truncated"] == exhausted
                    assert len(view["components"]) == int(not exhausted)
            for changes in (
                {"outputs": [output_name]},
                {"clean_document": False},
                {"javascript": True},
                {"outputs": names + ["passages"]},
                {"selector": "article"},
                {"actions": [{"click": "article"}]},
            ):
                try:
                    request("/v1/render", dict(data, **changes))
                except urllib.error.HTTPError as err:
                    assert err.code == 400
                    err.close()
                else:
                    raise AssertionError(changes)
        finally:
            proc.terminate()


def run(binary, baseline):
    def check(html, *args, names=NAMES):
        result = cli(binary, html, names, *args)
        blocks = verify(result, cli(baseline, html, NAMES[:2], *args))
        return result, blocks

    html = f'<form id="PRIVATE"><main><article>{FILL}</article><article>Å<b>03</b></article></main></form>'
    for order in itertools.permutations(NAMES):
        candidate, blocks = check(html, names=order)
        a, b = blocks
        assert a["scope_node"] != b["scope_node"] and a["form_node"] == b["form_node"]
        assert a["text"] == FILL.strip() and b["text"] == "Å03"
        assert b["first_node"] != b["last_node"]
    http(binary, html, candidate)
    denied = [
        '<input type="hidden" value="PRIVATE">',
        '<input value="PRIVATE">',
        "<label>PRIVATE</label>",
        "<button>PRIVATE</button>",
        "<select><option>PRIVATE</option></select>",
        "<textarea>PRIVATE</textarea>",
        "<output>PRIVATE</output>",
        "<details>PRIVATE</details>",
        "<script>PRIVATE</script>",
        "<fieldset><article>PRIVATE</article></fieldset>",
        "<dialog open>PRIVATE</dialog>",
        "<custom-field>PRIVATE</custom-field>",
        "<nav>PRIVATE</nav>",
        '<div class="comments">PRIVATE</div>',
    ]
    for attr in (
        "hidden",
        'aria-hidden="true"',
        'aria-hidden="TRUE"',
        'role="textbox"',
        'role="button"',
        'role="search"',
        'role="menu"',
        "inert",
        "contenteditable",
        'style="visibility:hidden"',
        'style="display:none"',
        'style="opacity:0"',
        'style="content-visibility:hidden"',
        'onclick="return false"',
    ):
        denied.append(f"<div {attr}><p>PRIVATE</p></div>")
    for control in denied:
        _, blocks = check(f"<form><article>{FILL}{control}after</article></form>")
        assert [b["text"] for b in blocks] == [FILL.strip(), "after"], control
    for html in (
        f"<form><p>{FILL}</p></form>",
        f"<form role=search><article>{FILL}</article></form>",
        f"<form><article>{FILL}<table><tr><td hidden>PRIVATE</table></article></form>",
        f"<form><article>{FILL}</article></form><table><tr><td hidden>PRIVATE</table>",
        f"<div contenteditable><form><main>{FILL}</main></form></div>",
        f"<form class=comments><main>{FILL}</main></form>",
        "<form><main>short</main></form>",
        f"<article>{FILL}</article>",
    ):
        assert not check(html)[1]
    first = f"<section id='first'><form><article>{FILL}</article></form></section>"
    second = f"<form><article>PRIVATE {FILL}</article></form>"
    assert len(check(first + second, "--selector", "#first")[1]) == 1
    # Budget exhaustion on a later element must invalidate earlier blocks.
    for oversized in (
        first + "<div hidden role=tabpanel>PRIVATE</div>" * 128,
        first + f"<form><main>{FILL}" + "<br>" * 16500 + "</main></form>",
    ):
        result, blocks = check(oversized)
        assert not blocks and result["form_prose_truncated"]
    multi = f"<form><main>{FILL}<article>first</article>next<section>x</section><section>y</section></main></form>"
    result, blocks = check(multi)
    assert [x["text"] for x in blocks] == [FILL.strip(), "first", "next", "x", "y"]
    assert blocks[0]["scope_node"] == blocks[2]["scope_node"] != blocks[1]["scope_node"]
    assert not check(f"<div inert>{first}</div>", "--selector", "#first")[1]
    for count in (256, 257):
        result, blocks = check(
            "<form>" + "<article>visible</article>" * count + "</form>"
        )
        assert len(blocks) == (256 if count == 256 else 0)
        assert result["form_prose_truncated"] == (count > 256)
    print(
        f"Static form checks passed for {len(denied)} exclusions, boundaries, parity, limits, CLI and HTTP"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[-1]).resolve())
