import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_fields import numeric_runs


class TestFields(unittest.TestCase):
    def test_offsets_and_digest(self):
        t = "文\r\n\r\nBase Price\r\n\r\n€10,000\r\n\r\nSuccess Rate\r\n\r\n0.9%"
        (run,) = numeric_runs(t)
        self.assertEqual(run.digest, sha256(t.encode()).hexdigest())
        self.assertEqual(
            [(a.text, b.text) for a, b in run.fields],
            [("Base Price", "€10,000"), ("Success Rate", "0.9%")],
        )
        for pair in run.fields:
            for span in pair:
                self.assertEqual(t[span.start : span.end], span.text)

    def test_repeated_outside_run(self):
        (run,) = numeric_runs("Rate\n\n43\n\nGoal\n\n50\n\nDetail\nrate\n77")
        self.assertEqual(run.repeated, (run.fields[0][0],))
        self.assertEqual(run.fields[1][1].text, "50")

    def test_fail_closed(self):
        for value in (
            "$5%",
            " 1",
            "03",
            "7.10 to 8",
            "20 kg",
            "1,23",
            "5 per day",
            "-1",
            "…",
            "1*",
        ):
            self.assertFalse(numeric_runs("Value\n\n" + value + "\n\nCount\n\n3"))
        for gap in ("\n", "\n\n\n", "\n\nnew section\n\n", "\n\n  \n\n"):
            self.assertFalse(numeric_runs("Total\n\n15" + gap + "Price\n\n$50"))
        self.assertFalse(numeric_runs("Name\n\n10\n\nNAME\n\n20"))
        self.assertFalse(numeric_runs("A\n\n1\n\nB\n\n2\n\na\n\n3"))
        self.assertFalse(
            numeric_runs("\n\n".join("Key" + str(i) + "\n\n0" for i in range(17)))
        )
        self.assertFalse(numeric_runs("a\n" * 20001 + "X\n\n10\n\nY\n\n20"))
