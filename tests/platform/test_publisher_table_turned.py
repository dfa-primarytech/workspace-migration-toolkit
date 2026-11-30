"""A table turned a right angle is drawn as the table it looks like.

Slides cannot turn a table. A worksheet whose grid was turned onto its side
(ticket 661258) ran off the page, because the unturned grid is wider than the
page. Its rows and columns are exchanged instead.
"""

from __future__ import annotations

from .test_publisher_slides import document, element, paragraph, planned, requests, run


def grid(rows: int, columns: int, width=60.0, height=40.0) -> dict:
    return {
        "columns": [{"width": {"points": width}} for _ in range(columns)],
        "rows": [
            {
                "index": i,
                "eventIndex": 0,
                "heightIsMinimum": False,
                "isHeader": False,
                "sourceProperties": {"librevenge:row-height": f"{height}pt"},
                "cells": [
                    {
                        "row": i,
                        "column": j,
                        "rowSpan": 1,
                        "columnSpan": 1,
                        "covered": False,
                        "paragraphs": [paragraph(run(f"{chr(65 + i)}{j}"))],
                    }
                    for j in range(columns)
                ],
            }
            for i in range(rows)
        ],
    }


def where(result) -> dict[str, tuple[int, int]]:
    """Each cell's text, and the row and column it was put in."""
    return {
        r["text"]: (r["cellLocation"]["rowIndex"], r["cellLocation"]["columnIndex"])
        for r in requests(result, "insertText")
    }


def turned(rotation, rows=2, columns=3):
    # An unturned grid 180 wide and 80 high, centred on (210, 300).
    table = element(
        "el_t",
        "table",
        0,
        (120, 260, columns * 60, rows * 40),
        rotation=rotation,
        table=grid(rows, columns),
    )
    return planned(document([table]))


def test_a_table_turned_a_quarter_is_the_table_it_looks_like():
    result = turned(90)

    create = requests(result, "createTable")[0]
    assert (create["rows"], create["columns"]) == (3, 2)
    # Counter-clockwise: the first row becomes the first column, the first
    # column the last row.
    assert where(result) == {
        "A0": (2, 0),
        "A1": (1, 0),
        "A2": (0, 0),
        "B0": (2, 1),
        "B1": (1, 1),
        "B2": (0, 1),
    }
    size = create["elementProperties"]["size"]
    assert (size["width"]["magnitude"], size["height"]["magnitude"]) == (80.0, 180.0)


def test_a_table_turned_three_quarters_the_other_way():
    assert where(turned(270)) == {
        "A0": (0, 1),
        "A1": (1, 1),
        "A2": (2, 1),
        "B0": (0, 0),
        "B1": (1, 0),
        "B2": (2, 0),
    }


def test_a_table_turned_upside_down_is_reversed():
    result = turned(180)

    assert (
        requests(result, "createTable")[0]["rows"],
        requests(result, "createTable")[0]["columns"],
    ) == (2, 3)
    assert where(result)["A0"] == (1, 2)
    assert where(result)["B2"] == (0, 0)


def test_a_table_turned_at_another_angle_is_left_as_it_was():
    result = turned(30)

    assert where(result)["A0"] == (0, 0)
