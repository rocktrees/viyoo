"""Offline coverage for passage offsets, warning parity, bounds and disclosure."""
import itertools
import json
from pathlib import Path
import subprocess
import sys


def run(program, baseline):
    def render(binary, html, outputs, *args):
        return json.loads(subprocess.check_output(
            [binary, "render", "--no-js", "--clean-document", "--outputs", outputs,
             "--html", html, *args], timeout=15))

    def check(html, *args, outputs="markdown,text,passages"):
        result = render(program, html, outputs, *args)
        old = render(baseline, html, "markdown,text,omissions", *args)
        assert {k: result[k] for k in old} == old
        assert set(result)-set(old) == {"causes", "passages", "passages_truncated"}
        assert len(result["causes"]) == len(result["omissions"])
        assert "PRIVATE" not in json.dumps(result)
        raw = result["text"].encode()
        last = 0
        for item in result["passages"]:
            a, b = item["start_byte"], item["end_byte"]
            assert last <= a < b <= len(raw)
            assert not raw[last:a].strip()
            assert raw[a:b].decode()
            last = b
        if not result["passages_truncated"]:
            assert not raw[last:].strip()
        return result

    long = "PRIVATE " * 32
    source = f'<main><article>Å<b>03</b></article><div class="comments" id="PRIVATE">{long}</div><article>β03</article></main>'
    for order in itertools.permutations(["text","markdown","passages"]):
        report = check(source, outputs=",".join(order))
        assert report["causes"] == ["comments"] and report["fallback"]
        assert report["warnings"] == ["filtered_prose"]
        a,b = report["passages"]
        assert a["article_node"] and a["article_node"] != b["article_node"]
        assert a["first_node"] != a["last_node"] and a["end_byte"] == 4
        assert report["text"].encode()[b["start_byte"]:b["end_byte"]].decode().strip()=="β03"
    for attr,cause in [("class=widget","layout"),("id=comments","comments"),("class=ADS","boilerplate"),
                       ("role=search","interactive"),("hidden","visibility"),("aria-hidden=true","visibility")]:
        report = check(f'<article>A<span {attr}>{long}</span>B</article>')
        assert report["causes"] == [cause] and len(report["passages"])==2
        assert report["fallback"]
    muted = check('<p>A<span style="visibility:hidden">PRIVATE</span>B</p>')
    assert len(muted["passages"]) == 2
    assert check(f'<main><header class="comments">{long}</header>ok</main>')["causes"] == ["comments"]
    small = check("<article>α<span hidden>PRIVATE</span>β<div role=article>03</div>tail</article>")
    a,b,c,d = small["passages"]
    assert a["article_node"] == b["article_node"] == d["article_node"] != c["article_node"]
    assert not small["omissions"]
    assert check("<main>outside</main><section>hello</section>","--selector","section")["passages"][0]["article_node"]==0
    assert not check("<p>ok</p><table><tr><td>1<td hidden>PRIVATE</table>")["passages"]
    many = check("<article>ok</article>"*1025)
    assert many["passages_truncated"] and len(many["passages"])==1024
    gaps = check("<p>ok</p>"+"<span hidden role=tabpanel>PRIVATE</span>"*129)
    assert gaps["omissions_truncated"] and len(gaps["causes"])==128
    for invalid in ("passages","markdown,text,passages,omissions","markdown,text,grids,passages","text,passages"):
        bad = subprocess.run([program,"render","--no-js","--clean-document","--outputs",invalid,
                              "--html",source], capture_output=True,timeout=15)
        assert bad.returncode and not bad.stdout
    print("Passage order, UTF-8 boundaries, article identity, cause categories, fallback, limits and compatibility passed")


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[-1]).resolve())
