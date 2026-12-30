import copy
import hashlib
import json
import subprocess
import unittest
from unittest.mock import patch

import benchmark
import reader


class ProbeTests(unittest.TestCase):
    def test_exact_controls(self):
        for i, (data, pages, warning) in enumerate(benchmark.controls()):
            with self.subTest(case=i):
                self.assertTrue(benchmark.matches(reader.extract(data), data, pages, warning))

    def test_score_detects_changed_order_loss_and_leaks(self):
        data, pages, warning = next(benchmark.controls())
        correct = reader.extract(data)
        for altered in (["Item 03", pages[1]], pages[::-1], pages[:1], ["Item 3 03", pages[1]]):
            report = dict(correct, pages=[dict(number=i, text=t) for i, t in enumerate(altered, 1)])
            self.assertFalse(benchmark.matches(report, data, pages, warning))
        leak = dict(correct, fallback=True, warnings=["no_text"])
        self.assertFalse(benchmark.matches(leak, data, [], "no_text"))

    def test_input_limit_before_launch(self):
        with patch.object(reader, "MAX_BYTES", 4), patch.object(subprocess, "run") as run:
            self.assertEqual(reader.extract(b"%PDF-"), reader.result(None, "input_limit"))
            run.assert_not_called()

    def test_cumulative_utf8_limit_withholds_earlier_page(self):
        data = benchmark.make_pdf("1234", "é")
        digest = hashlib.sha256(data).hexdigest()
        with patch.object(reader, "MAX_TEXT", 5):
            self.assertEqual(reader.read_pages(data, digest), reader.result(digest, "text_limit"))
        with patch.object(reader, "MAX_TEXT", 6):
            self.assertFalse(reader.read_pages(data, digest)["fallback"])

    def test_bad_worker_response_withholds_all_pages(self):
        data, _, _ = next(benchmark.controls())
        digest = hashlib.sha256(data).hexdigest()
        good = reader.extract(data)
        swapped = copy.deepcopy(good)
        swapped["pages"].reverse()
        for bad in [swapped, dict(good, schema="other"), dict(good, sha256="0" * 64),
                    dict(good, fallback=True), dict(good, warnings=["no_text"], fallback=True),
                    dict(good, pages=[]), dict(good, extra="unexpected"), None]:
            with patch.object(subprocess, "run") as run:
                run.return_value.stdout = json.dumps(bad).encode()
                self.assertEqual(reader.extract(data), reader.result(digest, "reader_error"))

    def test_worker_timeout_or_crash(self):
        data = benchmark.make_pdf("Example")
        for error, category in [(subprocess.TimeoutExpired("reader", 12), "timeout"),
                                (subprocess.CalledProcessError(1, "reader"), "reader_error")]:
            with patch.object(subprocess, "run", side_effect=error):
                self.assertEqual(reader.extract(data), reader.result(hashlib.sha256(data).hexdigest(), category))

    def test_password_required(self):
        import pypdfium2 as pdf
        with patch.object(pdf, "PdfDocument", side_effect=pdf.PdfiumError(
                "password", err_code=pdf.raw.FPDF_ERR_PASSWORD)):
            self.assertEqual(reader.read_pages(b"", "id"), reader.result("id", "encrypted"))


if __name__ == "__main__":
    unittest.main()
