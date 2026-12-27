# Experimental PDF reader

An optional process for the [V2 contract](../../docs/DOCUMENTS-V2.md).
The browser and its installation do not use this dependency. This probe
targets CPython 3.12+ on Linux (glibc) and macOS 13+, ARM64 and x86-64.

From this directory in a fresh virtual environment:

```sh
python3 -m pip install --require-hashes --only-binary=:all: -r requirements.txt
python3 -B -m unittest -v
python3 -B benchmark.py
python3 -IB reader.py < example.pdf
```

The last command accepts one local document. A successful JSON reply has
`fallback: false` and ordered `pages` with `number` and `text`. Check
`fallback` even on exit code zero. A fallback contains no pages. Treat
missing, late or malformed output as a failed read. `sha256` covers the
input bytes and is null for oversize input. `version` names the expected
binding pin; an unavailable or mismatched binding cannot yield pages.
The benchmark also records the loaded PDFium version.

## Boundaries

Use only trusted examples locally. The probe passes the bytes to a fresh
PDFium worker, caps its CPU at eight seconds and waits up to twelve seconds
after input is received. Linux also caps the worker address space at 384 MiB.
For untrusted input isolate **the whole command** in a disposable sandbox
with an outer deadline, hard memory and process limits, no network, no
secrets, an unprivileged account and a read-only filesystem. This is
especially important on macOS where the worker lacks an address-space cap.
Keep stdout private: it contains the extracted text. Do not log documents.

Encrypted files, forms, broken cross-reference tables, textless pages,
unsupported text modes and detected Unicode errors trigger fallback.
Input, page and combined UTF-8 limits are 32 MiB, 12 and 512 KiB respectively.
The reader also bounds the character count before conversion. PDFium can
repair some damage silently. Text order, clipping, occlusion, transparent
text, partial scans and background layers are unresolved. A successful
read cannot prove visibility, completeness, layout or field identity.
No OCR, attachment extraction, URL handling or document actions are requested.

## Interpreting a run

`benchmark.py` generates nine original controls in memory and checks the
entire output five times each. Failures identify the case and repetition;
any mismatch exits nonzero. The expected 30 fallbacks count as correct only
with the specified warning and zero pages. Timings include subprocess
startup and cheap preflight failures. CPU and peak RSS describe child
processes in a fresh invocation. Compare corpus digest, reader digest,
host and versions before comparing runs. These small controls cannot
measure application throughput. Disable the experiment by omitting the
command and discarding its virtual environment.

The optional wheel ships its own PDFium binary and license notices. See
[pypdfium2 licensing](https://github.com/pypdfium2-team/pypdfium2#licensing)
before redistributing it. No third-party binary is committed here.
