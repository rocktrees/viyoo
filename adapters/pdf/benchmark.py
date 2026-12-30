"""Original PDF controls. No files, network, or external fixture generator."""
import hashlib
import json
import math
import platform
import resource
import statistics
import sys
import time
from pathlib import Path


def make_pdf(*pages, invisible=False):
    """Write simple WinAnsi pages, each with a single line of literal text."""
    kids = " ".join(f"{n} 0 R" for n in range(4, 4 + 2 * len(pages), 2))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for line in pages:
        content = line.encode("cp1252").hex()
        stream = f"BT /F1 10 Tf {3 if invisible else 0} Tr 25 650 Td <{content}> Tj ET\n".encode()
        objects += [
            (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 720 720] "
             b"/Resources << /Font << /F1 3 0 R >> >> /Contents "
             + f"{len(objects)+2} 0 R >>".encode()),
            f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"endstream",
        ]
    data = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for n, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{n} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(data)
    size = len(objects) + 1
    data.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        data.extend(f"{offset:010} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(data)


def controls():
    yield make_pdf("Item 03 03", "Item 03 04"), ["Item 03 03", "Item 03 04"], None
    yield make_pdf("Café 0021 (a)"), ["Café 0021 (a)"], None
    yield make_pdf(*["A-0007"] * 12), ["A-0007"] * 12, None
    yield make_pdf("First", ""), [], "no_text"
    yield make_pdf("Hidden", invisible=True), [], "unsupported_text_mode"
    yield make_pdf(*["first"] * 13), [], "page_limit"
    yield make_pdf("First")[:-6], [], "invalid_pdf"
    yield b"%PDF-1.4\ninvalid\n%%EOF", [], "invalid_pdf"
    yield b"https://example.invalid/document.pdf", [], "unsupported_format"


def matches(report, data, expected, warning):
    return report == dict(
        schema="viyoo.pdf.v1", sha256=hashlib.sha256(data).hexdigest(),
        parser="pypdfium2", version="5.16.1", fallback=warning is not None,
        warnings=[warning] if warning else [],
        pages=[dict(number=n, text=line) for n, line in enumerate(expected, 1)])


def run(reader, repeats=5):
    import pypdfium2

    cases = list(controls())
    durations, failures = [], []
    fallback = 0
    corpus = hashlib.sha256()
    for case, (data, expected, warning) in enumerate(cases, 1):
        corpus.update(hashlib.sha256(data).digest())
        for attempt in range(1, repeats + 1):
            start = time.perf_counter()
            report = reader.extract(data)
            durations.append((time.perf_counter() - start) * 1000)
            fallback += int(report["fallback"])
            if not matches(report, data, expected, warning):
                failures.append([case, attempt])
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(cases=len(cases), calls=len(durations), mismatches=failures, fallback=fallback,
                corpus_sha256=corpus.hexdigest(),
                reader_sha256=hashlib.sha256(Path(reader.__file__).read_bytes()).hexdigest(),
                python=platform.python_version(), host=platform.platform(),
                pdfium=str(pypdfium2.PDFIUM_INFO), binding=str(pypdfium2.PYPDFIUM_INFO),
                median_ms=round(statistics.median(durations), 3),
                p95_ms=round(sorted(durations)[math.ceil(.95 * len(durations)) - 1], 3),
                child_cpu_s=round(usage.ru_utime + usage.ru_stime, 3),
                child_maxrss_kib=usage.ru_maxrss // (1024 if sys.platform == "darwin" else 1))


if __name__ == "__main__":
    import reader

    summary = run(reader)
    print(json.dumps(summary, sort_keys=True))
    sys.exit(bool(summary["mismatches"]))
