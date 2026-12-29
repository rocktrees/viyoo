import sys
import unittest
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_passages import Index
from viyoo_records import records


class RecordTests(unittest.TestCase):
    def test_complete_context_and_coordinates(self):
        source = (
            "## Northern trials\r\n  Batch Δ ran for 12.5  hours under load only.\n"
        )
        want = {
            "duration": ("body", "12.5 hours"),
            "experiment": ("heading", "northern trials"),
        }
        index = Index(source)
        (record,) = records(index, lambda _: want)
        self.assertEqual(record.digest, index.digest)
        self.assertEqual(
            record.passage.body.text, "Batch Δ ran for 12.5  hours under load only."
        )
        for field in record.fields:
            span = field.span
            self.assertEqual(span.text, source[span.start : span.end])
        self.assertEqual(record.fields[0].span.text, "12.5  hours")
        self.assertEqual(
            asdict(record),
            asdict(next(records(index, lambda _: dict(reversed(list(want.items())))))),
        )
        self.assertNotEqual(record.digest, Index(source + "!").digest)

    def test_answer_never_borrows_sibling(self):
        index = Index(
            "Which station?\n+\nFirst sample at noon.\nSecond sample at midnight."
        )
        rows = list(records(index, lambda p: {"scope": ("question", "Which station?")}))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].passage.body.text, "First sample at noon.")

    def test_all_fields_or_none(self):
        index = Index("## A\nSample 10–15 costs $1,500. Sample again.")
        for bad in ("sample", "ample", "10", "15", "$1", "500", "missing"):
            self.assertFalse(
                list(
                    records(
                        index,
                        lambda p, bad=bad: {
                            "valid": ("heading", "A"),
                            "wrong": ("body", bad),
                        },
                    )
                )
            )

    def test_signed_and_fractional_quantities(self):
        for literal in ("-5", "−5", "+5", ".5"):
            index = Index(f"Reading was {literal} units under load.")
            self.assertFalse(list(records(index, lambda _: {"value": ("body", "5")})))
            self.assertEqual(
                len(list(records(index, lambda _, v=literal: {"value": ("body", v)}))),
                1,
            )

    def test_duplicate_body_or_scope(self):
        for text in ("## Scope\nBody\n## B\nBody", "## Scope\nBody\n## Scope\nOther"):
            self.assertFalse(
                list(records(Index(text), lambda p: {"scope": ("heading", "Scope")}))
            )

    def test_no_invented_fields(self):
        index = Index("An observation measured at noon.")
        for spec in (
            {},
            {"field": ("title", "noon")},
            {"": ("body", "noon")},
            {"field": ("body", "")},
        ):
            self.assertFalse(list(records(index, lambda p, spec=spec: spec)))


if __name__ == "__main__":
    unittest.main()
