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
