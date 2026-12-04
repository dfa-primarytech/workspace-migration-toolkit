"""Tables Word floats across the whole line, which Docs would draw on top of each other.

A form (the Inclusion Hub referral form) is a run of tables, each floating at
its own offset down the page. Docs places each at its offset from where the
previous one started, so the first two printed over one another.
"""

from __future__ import annotations

from workspace_toolkit.docx import q

from .test_docx import transform_body

MARGINED = (
    '<w:p><w:pPr><w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720"/></w:sectPr></w:pPr></w:p>'
)
FLOAT = (
    '<w:tblpPr w:leftFromText="180" w:rightFromText="180" w:vertAnchor="text" '
    'w:horzAnchor="text" w:tblpX="0" w:tblpY="233"/><w:tblOverlap w:val="never"/>'
)


def floating_table(width: int, text: str) -> str:
    return (
        f'<w:tbl><w:tblPr>{FLOAT}<w:tblW w:w="{width}" w:type="dxa"/></w:tblPr>'
        f'<w:tblGrid><w:gridCol w:w="{width}"/></w:tblGrid>'
        f'<w:tr><w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/></w:tcPr>'
        f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    )


def floats(root) -> dict[str, bool]:
    result = {}
    for table in root.iter(q("w", "tbl")):
        name = "".join(t.text or "" for t in table.iter(q("w", "t")))
        result[name] = table.find(q("w", "tblPr") + "/" + q("w", "tblpPr")) is not None
    return result


def test_a_table_as_wide_as_the_line_stops_floating(tmp_path):
    body = floating_table(10466, "Referrer") + "<w:p/>" + floating_table(10466, "Child") + MARGINED
    root, _ = transform_body(tmp_path, body)

    assert floats(root) == {"Referrer": False, "Child": False}
    assert root.find(".//" + q("w", "tblOverlap")) is None


def test_a_table_a_little_wider_than_the_line_stops_floating_too(tmp_path):
    root, _ = transform_body(tmp_path, floating_table(10627, "Referrer") + MARGINED)

    assert floats(root) == {"Referrer": False}


def test_a_narrow_floating_table_keeps_its_position(tmp_path):
    root, _ = transform_body(tmp_path, floating_table(3000, "Side note") + MARGINED)

    assert floats(root) == {"Side note": True}
