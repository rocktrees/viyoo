"""Optional PDF text probe. One document on stdin, one JSON result on stdout."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys

MAX_BYTES = 32 * 1024**2
MAX_PAGES = 12
MAX_TEXT = 512 * 1024
TIMEOUT = 12
SCHEMA = "viyoo.pdf.v1"
VERSION = "5.16.1"
WORKER_WARNINGS = {
    "encrypted", "invalid_pdf", "unsupported_form", "page_limit", "no_text",
    "unmapped_text", "unsupported_text_mode", "text_limit", "version_mismatch",
    "reader_unavailable", "reader_error",
}


def result(digest, warning=None, pages=None):
    return dict(schema=SCHEMA, sha256=digest, parser="pypdfium2", version=VERSION,
                pages=[] if warning else pages, fallback=bool(warning),
                warnings=[warning] if warning else [])


def checked(report, digest):
    """Rebuild only recognized responses, never pass arbitrary worker fields through."""
    error = result(digest, "reader_error")
    if not isinstance(report, dict) or report.get("sha256") != digest:
        return error
    warnings = report.get("warnings")
    if warnings:
        if (not isinstance(warnings, list) or len(warnings) != 1
                or not isinstance(warnings[0], str) or warnings[0] not in WORKER_WARNINGS):
            return error
        expected = result(digest, warnings[0])
    else:
        pages = report.get("pages")
        if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES:
            return error
        total = 0
        for n, page in enumerate(pages, 1):
            if (not isinstance(page, dict) or set(page) != {"number", "text"}
                    or type(page["number"]) is not int or page["number"] != n
                    or not isinstance(page["text"], str) or not page["text"].strip()
                    or "\ufffd" in page["text"] or "\0" in page["text"]):
                return error
            total += len(page["text"].encode("utf-8"))
            if total > MAX_TEXT:
                return error
        expected = result(digest, pages=pages)
    return expected if report == expected and type(report["fallback"]) is bool else error


def read_pages(data, digest):
    import pypdfium2 as pdf
    import pypdfium2.raw as raw

    if str(pdf.PYPDFIUM_INFO) != VERSION:
        return result(digest, "version_mismatch")
    try:
        document = pdf.PdfDocument(data)
    except pdf.PdfiumError as exc:
        encrypted = exc.err_code in (raw.FPDF_ERR_PASSWORD, raw.FPDF_ERR_SECURITY)
        return result(digest, "encrypted" if encrypted else "invalid_pdf")
    with document:
        if raw.FPDF_GetSecurityHandlerRevision(document) >= 0:
            return result(digest, "encrypted")
        if not raw.FPDF_DocumentHasValidCrossReferenceTable(document):
            return result(digest, "invalid_pdf")
        if document.get_formtype() != raw.FORMTYPE_NONE:
            return result(digest, "unsupported_form")
        if len(document) > MAX_PAGES:
            return result(digest, "page_limit")
        if not len(document):
            return result(digest, "no_text")
        pages, remaining = [], MAX_TEXT
        for index in range(len(document)):
            with closing(document[index]) as page, closing(page.get_textpage()) as layer:
                count = layer.count_chars()
                if count > remaining:
                    return result(digest, "text_limit")
                for i in range(count):
                    if raw.FPDFText_IsGenerated(layer, i) == 1:
                        continue
                    if raw.FPDFText_HasUnicodeMapError(layer, i) != 0:
                        return result(digest, "unmapped_text")
                    obj = raw.FPDFText_GetTextObject(layer, i)
                    if not obj or raw.FPDFTextObj_GetTextRenderMode(obj) not in (
                            raw.FPDF_TEXTRENDERMODE_FILL, raw.FPDF_TEXTRENDERMODE_STROKE,
                            raw.FPDF_TEXTRENDERMODE_FILL_STROKE):
                        return result(digest, "unsupported_text_mode")
                text = layer.get_text_bounded(errors="strict")
                if not text.strip():
                    return result(digest, "no_text")
                if "\ufffd" in text or "\0" in text:
                    return result(digest, "unmapped_text")
                remaining -= len(text.encode("utf-8"))
                if remaining < 0:
                    return result(digest, "text_limit")
                pages.append(dict(number=index + 1, text=text))
        return result(digest, pages=pages)


def worker():
    # Never raise an inherited limit. A container must enforce memory on macOS.
    limits = [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 8)]
    if sys.platform == "linux":
        limits.append((resource.RLIMIT_AS, 384 * 1024**2))
    for key, maximum in limits:
        soft, hard = resource.getrlimit(key)
        bound = min(x for x in (maximum, soft, hard) if x != resource.RLIM_INFINITY)
        resource.setrlimit(key, (bound, bound))
    data = sys.stdin.buffer.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return result(None, "input_limit")
    digest = hashlib.sha256(data).hexdigest()
    try:
        return read_pages(data, digest)
    except ImportError:
        return result(digest, "reader_unavailable")
    except Exception:
        return result(digest, "reader_error")


def extract(data):
    if len(data) > MAX_BYTES:
        return result(None, "input_limit")
    digest = hashlib.sha256(data).hexdigest()
    if not data.startswith(b"%PDF-"):
        return result(digest, "unsupported_format")
    if not data.rstrip().endswith(b"%%EOF"):
        return result(digest, "invalid_pdf")
    try:
        proc = subprocess.run([sys.executable, "-IB", str(Path(__file__).resolve()), "--worker"],
                              input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=TIMEOUT, check=True, env={"LC_ALL": "C"})
        return checked(json.loads(proc.stdout), digest)
    except subprocess.TimeoutExpired:
        return result(digest, "timeout")
    except (OSError, ValueError, RecursionError, subprocess.CalledProcessError):
        return result(digest, "reader_error")


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        report = worker()
    elif len(sys.argv) == 1:
        report = extract(sys.stdin.buffer.read(MAX_BYTES + 1))
    else:
        raise SystemExit("usage: python3 -IB reader.py < document.pdf")
    print(json.dumps(report, separators=(",", ":")))
