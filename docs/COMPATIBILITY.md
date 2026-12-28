# Viyoo compatibility requirement

Viyoo is a general-purpose Blood fork. Every task supported by upstream
must keep working by default with the same inputs, outputs, accuracy,
and error behavior. Treat unexplained differences as regressions. Preserve
the original result even when an optional extractor abstains. Keep
additional views explicit, independently named and measured. Require a
demonstrated benefit before paying for additional work on a default path.

Keep site rules, vehicle attribution, evidence thresholds, storage and
provider routing in the consuming application. A clean view or a longer
result alone never authorizes a claim. No application-specific fixes in
the browser.

## Release checks

Run upstream tests and compare an independently built upstream executable
against the candidate on identical inputs. The current extraction baseline
is Blood v0.1.1. Record the exact upstream revision with each benchmark.
When rebasing, compare with the new upstream and retain the previous
fixtures. Investigate changes before release.

```sh
python3 -B tests/smoke/blood_parity.py "$UPSTREAM" "$VIYOO"
```

Check opt-in output parity against standalone commands, including warning,
short, incomplete and selector cases. Track exact matches separately
from downstream usefulness, cost, and accepted evidence. These checks
cover tested cases only. Expand them when discovering a difference.

## Request both views from one static page

```sh
"$VIYOO" render --no-js --html '<main>Article</main><footer>Links</footer>' --outputs text,clean
python3 -B tests/smoke/companion.py "$VIYOO" "$UPSTREAM"
```

For HTTP, post the following JSON to `/v1/render`.

```json
{"html":"<main>Article</main><footer>Links</footer>","javascript":false,"outputs":["text","clean"]}
```

The top-level `text` is ordinary text. The nested `clean` object contains
the existing clean pair (`markdown`, `text`, `warnings`, `fallback`).
A withheld pair leaves ordinary text intact. Never concatenate the two.
The request requires supplied HTML, disabled scripts, no actions or
filtering flags, and exactly those two outputs in either order. An optional
selector must match one node. Request plain text alone when only that
view is needed. Size and timeout limits still apply to the entire response.

## Regression fixtures

The PR and ARM64 smoke jobs run the one-argument version of
`blood_parity.py` against saved text from the independent Blood
v0.1.1 build at `e10f75252b1e7b4317a4c102a86fdd6ffe5cbeb2`. The
48 cases cover three synthetic HTML documents, eight command lines
and both script settings. The companion smoke test independently
checks the nested pair against standalone clean extraction.

For a reviewed upstream update, generate a separate candidate snapshot
from an unmodified upstream binary. Review changes before replacing
any fixture. Never regenerate expected output from the fork.

```sh
cd tests/smoke
python3 -B -c 'import blood_parity as b, json, sys; print(json.dumps(b.capture(sys.argv[1]), indent=2, ensure_ascii=False))' "$UPSTREAM" > candidate.json
diff -u blood-v0.1.1.json candidate.json
```
