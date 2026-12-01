"""Boxes that sat beside other things on a Word page, kept beside them in Docs.

Docs cannot float a box, so a calendar sheet with a title and logo across the
top, and a key beside each calendar, stacked into twice the pages. The boxes
are kept in the line they were drawn in (an East Riding term-dates sheet, 1
page in Word, was 2 in Docs).
"""

from __future__ import annotations

from workspace_toolkit.docx import q

from .test_docx import SECTION, TEXTBOX, offset, para, run, transform_body


def box(text: str) -> str:
    return TEXTBOX.replace("Card text", text)


def texts(root) -> list[str]:
    return [t.text for t in root.iter(q("w", "t")) if t.text]


def tables(root):
    return list(root.iter(q("w", "tbl")))


def calendar(width=2000) -> str:
    return (
        f'<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="{width}"/></w:tblGrid>'
        f'<w:tr><w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/></w:tcPr>'
        "<w:p><w:r><w:t>Calendar</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    )


def test_a_title_and_a_logo_written_in_the_wrong_order_still_sit_side_by_side(tmp_path):
    # The logo rises a little above the title, so it is written first, though it
    # is the box on the right.
    logo = run(
        box("Logo"), h=("column", offset(4000000)), v=("paragraph", offset(-100000)), cx=1500000
    )
    title = run(box("Title"), h=("column", offset(0)), v=("paragraph", offset(-30000)), cx=3000000)
    root, report = transform_body(tmp_path, para(logo, title) + SECTION)

    assert report["textboxes"] == 2
    layout = tables(root)[0]
    assert len(layout.findall(q("w", "tr") + "/" + q("w", "tc"))) == 2, "not one row of two cells"
    assert texts(root).index("Title") < texts(root).index("Logo")


def test_a_box_to_the_right_of_the_table_under_it_shares_a_row_with_it(tmp_path):
    key = run(
        box("Key"), h=("column", offset(1800000)), v=("paragraph", offset(100000)), cx=2000000
    )
    root, report = transform_body(tmp_path, para(key) + calendar() + SECTION)

    assert report["textboxes"] == 1
    outer = tables(root)[0]
    cells = outer.findall(q("w", "tr") + "/" + q("w", "tc"))
    assert len(cells) == 2
    assert "Calendar" in "".join(t.text or "" for t in cells[0].iter(q("w", "t")))
    assert "Key" in "".join(t.text or "" for t in cells[1].iter(q("w", "t")))


def test_a_box_over_the_table_is_not_taken_for_one_beside_it(tmp_path):
    over = run(
        box("Note"), h=("column", offset(300000)), v=("paragraph", offset(100000)), cx=2000000
    )
    root, _ = transform_body(tmp_path, para(over) + calendar() + SECTION)

    # Not paired with the calendar: the box and the calendar stay separate tables.
    assert all(
        "Calendar" not in "".join(t.text or "" for t in table.iter(q("w", "t")))
        or "Note" not in "".join(t.text or "" for t in table.iter(q("w", "t")))
        for table in tables(root)
    )


def test_blank_lines_typed_to_make_room_for_a_box_are_not_counted_twice(tmp_path):
    # The box is 1,000,000 EMU (about 79 points) tall: five blank lines of 14.4.
    header = run(box("Header"), h=("column", offset(0)), v=("paragraph", offset(0)), cx=3000000)
    blanks = "<w:p/>" * 7
    root, _ = transform_body(
        tmp_path, para(header) + blanks + para("<w:r><w:t>Body</w:t></w:r>") + SECTION
    )

    body = root.find(q("w", "body"))
    empty = [
        p
        for p in body.findall(q("w", "p"))
        if not any(True for _ in p.iter(q("w", "t"))) and not list(p.iter(q("w", "drawing")))
    ]
    # Seven blank lines were typed. Five made room for the box: two remain, with
    # the slim line Docs needs in front of the table and the section's own.
    assert len(empty) <= 4, "the room the box took was counted twice"


def test_a_box_alone_on_a_line_with_no_blank_lines_costs_none(tmp_path):
    header = run(box("Header"), h=("column", offset(0)), v=("paragraph", offset(0)), cx=3000000)
    root, _ = transform_body(tmp_path, para(header) + para("<w:r><w:t>Body</w:t></w:r>") + SECTION)

    assert "Header" in texts(root) and "Body" in texts(root)
