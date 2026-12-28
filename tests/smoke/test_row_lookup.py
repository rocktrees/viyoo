"""Contract checks for locating flattened references in parsed grid bundles."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from row_evidence import locate_rows


def grid(fields):
    cells = [
        dict(row=1, column=i, rowspan=1, colspan=1, node=i + 4, value=value)
        for i, value in enumerate(fields)
    ]
    return dict(
        warnings=[],
        columns=[{}] * len(fields),
        rows=[{"kind": "head"}, {"kind": "body"}],
        header_rows=1,
        cells=cells,
    )


def bundle(*tables):
    return dict(fallback=False, warnings=[], grids=list(tables))


class RowLookup(unittest.TestCase):
    def test_fields_and_boundaries(self):
        report = bundle(grid(["Zone É", "-12.5 °C", "East"]))
        (loc,) = locate_rows(report, ["Zone E\u0301-12.5 °CEast"])
        self.assertEqual(
            (loc.grid, loc.row, loc.nodes, loc.boundaries), (0, 1, (4, 5, 6), (6, 14))
        )
        self.assertNotIn("Zone", repr(loc))
        self.assertEqual(
            locate_rows(
                report,
                [
                    "Zone É-12.5 °C",
                    "ZoneÉ-12.5 °CEast",
                    "Zone É12.5 °CEast",
                    "Zone É-12.5 °FEast",
                    "Zone É-12.5 °cEast",
                ],
            ),
            [None] * 5,
        )

    def test_ambiguity_and_gaps(self):
        table = grid(["1", "23"])
        for candidate in (
            bundle(table, grid(["12", "3"])),
            bundle(grid(["1", "", "23"])),
            bundle(dict(table, warnings=["hidden"])),
            dict(bundle(table), fallback=True),
            dict(bundle(table), warnings=["partial_grid"]),
            bundle(dict(table, header_rows=0)),
            bundle(grid(["1", "2\n3"])),
        ):
            self.assertEqual(locate_rows(candidate, ["123"]), [None])
        table["cells"][0]["rowspan"] = 2
        self.assertEqual(locate_rows(bundle(table), ["123"]), [None])

    def test_never_join_across_rows(self):
        self.assertEqual(
            locate_rows(bundle(grid(["AA", "BB"]), grid(["CC", "DD"])), ["BBCC"]),
            [None],
        )


if __name__ == "__main__":
    unittest.main()
