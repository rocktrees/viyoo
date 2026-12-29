import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_faq import faq_pairs

Q = "Where is A & B?"
A = "On the second floor, after reception."
ROW = '<details><summary>Where is A &amp; B?<svg aria-hidden="true"><path/></svg></summary><p>On the <strong>second</strong> floor, after reception.</p></details>'


def page(row=ROW, answers=(A,)):
    faq = {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": Q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for a in answers
        ],
    }
    data = json.dumps({"@context": "https://schema.org", "@graph": [faq]})
    return f'<script type="application/ld+json">{data}</script><main>{row}</main>'


class FaqTests(unittest.TestCase):
    def test_local_unique_match(self):
        html = page()
        (pair,) = faq_pairs(html)
        self.assertEqual((pair.question, pair.answer), (Q, A))
        self.assertEqual(pair.ordinal, 1)
        self.assertEqual(pair.digest, sha256(html.encode()).hexdigest())

    def test_same_page_agreement(self):
        for html in (
            ROW,
            page(""),
            page(ROW * 2),
            page(answers=(A, A)),
            page(answers=("On the second floor.",)),
            page().replace('"@graph"', '"@graph":[], "@graph"'),
        ):
            with self.subTest(html=html):
                self.assertFalse(faq_pairs(html))

    def test_no_ambiguous_or_hidden_scope(self):
        for html in (
            page().replace("main", "aside"),
            page().replace("<main>", "<main inert>"),
            page().replace("<details>", '<details aria-hidden="true">'),
            page().replace("<strong>", '<strong style="display: none">'),
            page().replace("</summary>", ""),
            page("<details>" + ROW + "</details>"),
            page().replace("<summary>", "<summary hidden hidden>"),
            page()[:-1],
        ):
            with self.subTest(html=html):
                self.assertFalse(faq_pairs(html))


if __name__ == "__main__":
    unittest.main()
