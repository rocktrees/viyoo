import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_passages import Index


class Passages(unittest.TestCase):
    def test_preserves_offsets_and_ordinary(self):
        source = "## Δ guide\r\n  K temp  5.3 °C – read this first.   \n"
        index = Index(source)
        w = index.bind("K temp 5.3 °C")
        self.assertEqual(w.passage.heading.text, "## Δ guide")
        for span in (w.passage.heading, w.passage.body, w.quote):
            self.assertEqual(source[span.start : span.end], span.text)
        self.assertEqual(w.quote.text, "K temp  5.3 °C")
        self.assertNotEqual(index.digest, Index(source.strip()).digest)

    def test_no_partial_or_crossing(self):
        index = Index("The invoice is 1,500–2,500.60 USD.\nNext paragraph.")
        for bad in (
            "he invoice",
            "1,500",
            "2,500.60",
            "2,5",
            "invoice is 1",
            "USD. Next",
            "Next\nparagraph.",
            " ",
        ):
            self.assertIsNone(index.bind(bad))
        self.assertIsNotNone(index.bind("1,500–2,500.60 USD"))

    def test_ambiguous_even_outside_body(self):
        for text in (
            "## Repeated words\nRepeated words",
            "REPEATED WORDS\nRepeated words",
            "Repeated words\nA | Repeated words",
        ):
            self.assertIsNone(Index(text).bind("repeated words"))

    def test_no_row_flattening(self):
        index = Index("## Data\nfoo | bar\nOne\tTwo\nplain text")
        for q in ("foo", "One Two"):
            self.assertIsNone(index.bind(q))
        self.assertIsNone(index.bind("plain text").passage.heading)

    def test_faq_scope_is_one_answer(self):
        i = Index("## Prices\nWhat is covered?\n+\nFirst answer.\nSecond note.")
        p = i.bind("First answer").passage
        self.assertEqual(p.question.text, "What is covered?")
        self.assertIsNone(p.heading)
        self.assertIsNone(i.bind("Second note").passage.question)

    def test_heading_needs_actual_line(self):
        html = "<h2>Before <em>use</em></h2>"
        i = Index("Before use\nStart here", html)
        self.assertEqual(i.bind("Start").passage.heading.text, "Before use")
        for text, markup in (
            ("Before use\nStart", html * 2),
            ("Start", html),
            ("Before use\nStart", ""),
        ):
            self.assertIsNone(Index(text, markup).bind("Start").passage.heading)

    def test_unicode_whitespace_and_ambiguous_questions(self):
        i = Index("Why?\nalpha\nWhy?\nfish\u00a0and chips")
        w = i.bind("fish and CHIPS")
        self.assertIsNone(w.passage.question)
        self.assertEqual(w.quote.text, "fish\u00a0and chips")


if __name__ == "__main__":
    unittest.main()
