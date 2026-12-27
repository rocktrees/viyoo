# V2 · Document extraction

**Status: [experimental PDF reader](../adapters/pdf/README.md).** [Milestone](https://github.com/rocktrees/viyoo/milestone/1)
tracks each change. V1 HTML behavior is the compatibility baseline. V2 starts
with an optional, offline PDF reader. Installing or running the browser must
continue to work without a PDF dependency.

## First contract

An adapter consumes one byte stream. It cannot fetch a URL, follow links,
execute document actions, read attachments or invoke a model. Start with
born-digital text. Scans, missing text, encrypted documents, unsupported
formats, parser errors and exhausted limits require fallback. Defer OCR,
classification, field normalization and interpretation to separate proposals.

The initial `viyoo.pdf.v1` projection describes one document:

- `sha256` identifies the exact input, or is null if the byte cap prevented
  reading it in full. `parser` and `version` identify the implementation.
- `pages` contains one-based `number` and `text` in source page order.
  Preserve leading zeros, repeated strings and page boundaries. Text order
  is the reader's order. It does not establish column or table membership.
- `fallback` and `warnings` describe the whole read. Withhold **all** pages
  on failure, including when only one page is unreadable. Empty warnings
  do not establish completeness or certify the source.
- Start with 32 MiB of input, 12 pages and 512 KiB of UTF-8 text. Enforce
  time and memory limits outside the native reader. Keep untrusted documents
  in a disposable, unprivileged environment without network or credentials.
  A subprocess alone is not a security boundary.

Keep text transient. Public fixtures must be original or explicitly licensed
for redistribution. Benchmark reports carry counts, tool versions, digests
for public fixtures, timings and failure categories. Keep private source
bytes, text, identifiers and URLs out of issues, logs and CI artifacts.

## Review sequence

| Review | Condition for completion |
| --- | --- |
| [Contract #3](https://github.com/rocktrees/viyoo/issues/3) | Define the input, output, limits and failure policy before implementation. |
| [Benchmark #4](https://github.com/rocktrees/viyoo/issues/4) | Independent expectations catch omitted, reordered, changed and leaked content per input. |
| [PDF adapter #5](https://github.com/rocktrees/viyoo/issues/5) | Pass the same suite on Linux ARM64 and macOS. Keep installation optional. |
| [Layout #6](https://github.com/rocktrees/viyoo/issues/6) | Document coordinates, rotation and ambiguous reading order. |
| [Tables #7](https://github.com/rocktrees/viyoo/issues/7) | Preserve source cells and reject ambiguous continuation across pages. |
| [Provenance #8](https://github.com/rocktrees/viyoo/issues/8) | Round-trip exact locations with repeated values and Unicode. |
| [Comparison #9](https://github.com/rocktrees/viyoo/issues/9) | Score the same bytes with independent readers. Include errors, abstentions and retries. |
| [Release #10](https://github.com/rocktrees/viyoo/issues/10) | Record the tested revision, consumer results, regression checks and rollback decision. |

## Evidence required in every PR

1. State the problem, contract change, baseline commit and expected result.
2. Record commands, tool versions, host, corpus selection, denominator and
   exclusions. Separate original fixtures, real documents and live results.
3. Report losses on each input before aggregating. A gain elsewhere cannot
   cancel a lost identifier. Never combine partial evidence across readers.
4. Report median and p95 elapsed time, CPU and memory boundaries, errors
   and fallback. Include acquisition and fallback for an end-to-end claim.
5. Add a dated comment when tests finish or a result changes. Explain any
   discrepancy and list unresolved checks, rollout status and rollback.

Require all baseline evidence retained and zero incorrect associations in
the tested controls. Require at least 20% lower end-to-end time for a speed
claim. A production recommendation also needs a representative consumer
trial (at least 1,000 unique documents and 24 hours in shadow), unchanged
existing decisions and a tested way to disable the adapter. A threshold
is a target until a linked run proves it.
