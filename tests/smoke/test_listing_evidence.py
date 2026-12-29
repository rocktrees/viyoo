import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from viyoo_cards import listings
from viyoo_ranked import ranked


def card(key):
    return f"Parts catalog {key} New instruments\n\nA complete guide for {key} new instruments. Includes step-by-step instructions.\n\nBasic\n\n1 hour"


def rank(i):
    return f"#{i}: Gallery Δ floor\nStart time:\nNoon\nDuration:\n1 hour"


class ListingTests(unittest.TestCase):
    def test_distinct_keys_and_offsets(self):
        text = "\r\n\r\n".join(map(card, ("AB100", "AB201", "AB100", "AB300", "AB400")))
        items = listings(text)
        self.assertEqual([x.key for x in items.values()], ["AB201", "AB300", "AB400"])
        for offset, x in items.items():
            self.assertEqual(x.description.start, offset)
            for span in (x.title, x.description, *x.metadata):
                self.assertEqual(text[span.start : span.end], span.text)

    def test_no_borrowing(self):
        cards = list(map(card, ("AB100", "AB200", "AB300")))
        for sep in ("\nInterruption\n", "\n" * 850):
            self.assertFalse(listings(sep.join(cards)))
        for bad in (
            cards[:2],
            cards[:2] + cards[:1],
            cards[:2] + [cards[2].replace("AB300", "AB100", 1)],
        ):
            self.assertFalse(listings("\n".join(bad)))

    def test_ranked_exact_fields(self):
        text = "\n\n".join((rank(1), rank(2))).replace("\n", "\r\n")
        a, b = ranked(text)
        self.assertEqual(b.title.text, "#2: Gallery Δ floor")
        self.assertEqual(a.digest, sha256(text.encode()).hexdigest())
        for entry in (a, b):
            self.assertEqual(len(entry.fields), 2)
            for k, v in entry.fields:
                for span in (k, v):
                    self.assertEqual(text[span.start : span.end], span.text)

    def test_deny_ambiguous_or_incomplete(self):
        x = rank(1)
        for text in (
            x + "\nmore text",
            x.replace("Noon", ""),
            x.replace("Noon", "12:03"),
            x.replace("Duration", "Start time"),
            x + "\n\n" + x,
            x.replace("Noon", "Noon\n"),
            x + "\n" + rank(2).split("\n", 1)[0],
        ):
            self.assertFalse(ranked(text), text)
