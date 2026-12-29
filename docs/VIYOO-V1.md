# Viyoo v1.0.0

December 29, 2026 · [Quick start](SCRAPING.md) · [Guarded acquisition](GUARDED-ACQUISITION.md)

This is the first versioned Viyoo source release. It keeps the upstream executable name, upstream browser version and ordinary output. Build from the tag using the [installation steps](../README.md#try-viyoo). Existing scripts can keep calling blood-browser. The optional tools ship with the source tree.

* Compare ordinary and cleaned text from the same capture. Retain the ordinary output when filtering removes context.
* Trace a structured value to its table cell, heading and local evidence. Preserve duplicate values, leading zeros and gaps between sections.
* Acquire public documents with a caller-supplied access policy. Reuse explicitly fresh assets within a batch. Isolate empty-shell rendering from network access.
* Reuse the HTTP hold decision after a direct request. For an HTTP error call `http_hold(status, retry_after)` from tools/viyoo_acquire.py. A positive number is the default delay in seconds. Honor the original Retry-After, robots rules and local cooldowns. Stop the request chain on refusal. Zero never authorizes a retry. Callers own persistence and routing.

## Comparison and limitations

In a selected 42-page application benchmark, acquisition took 147.583 seconds with Viyoo and 523.861 seconds with Firecrawl across the timed paths. One pair stopped at policy. There were 41 actual provider requests. Including review, 39 findings in 557.81 seconds compared with 33 in 926.10 seconds. Three pages contributed findings unique to the provider. This was a single-reviewer exercise on a selected corpus. It does not measure production accuracy, independently verified knowledge per hour or provider calls avoided.

In a separate four-page JavaScript batch, page work took 24.453 vs 31.351 seconds. The first page was 1.431 seconds slower with Viyoo. Cold process costs and batch size matter. These samples do not establish coverage of arbitrary JavaScript sites, search or authenticated workflows.

For local validation run the [smoke and independent Blood comparison commands](SCRAPING.md#check-the-evidence-and-the-cost). Record exact capture inputs, access refusals, both page and task clocks, and reviewed evidence retained. Never credit a refusal as a successful extraction.
