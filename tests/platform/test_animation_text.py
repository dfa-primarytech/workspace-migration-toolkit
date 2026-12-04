"""The text of a box in a recorded animation: wrapped, placed as its box places it.

A box of sentences was drawn one line to a paragraph, so it ran off both edges
of the slide; it was always centred, though a box can start at the top; and the
blank lines between paragraphs were dropped.
"""

from __future__ import annotations

from PIL import Image
from workspace_toolkit import animation_video as av

SENTENCE = "Complete the gap fill task which explains how latitude has helped climate zones"


def node(paragraphs, anchor="t", insets=(91440, 45720, 91440, 45720)):
    return av.Node(
        kind="sp",
        id="1",
        name="t",
        x=0,
        y=0,
        w=0,
        h=0,
        text=paragraphs,
        anchor=anchor,
        insets=insets,
    )


def paragraph(text, size=20.0, align="l"):
    return {"text": text, "size": size, "bold": False, "colour": "000000", "align": align}


def ink_rows(image: Image.Image) -> list[int]:
    alpha = image.getchannel("A")
    return [y for y in range(image.height) if alpha.crop((0, y, image.width, y + 1)).getbbox()]


def ink_columns(image: Image.Image) -> tuple[int, int]:
    box = image.getchannel("A").getbbox()
    return (box[0], box[2]) if box else (0, 0)


def test_a_long_paragraph_wraps_inside_its_box():
    # 300 pixels of box, at 1 px per point: the sentence cannot fit on one line.
    image = av._text(node([paragraph(SENTENCE)]), 300, 300, 1.0)

    left, right = ink_columns(image)
    assert right <= 300 and left >= 0
    rows = ink_rows(image)
    assert rows[-1] - rows[0] > 25, "the sentence stayed on one line"


def test_a_box_set_to_the_top_starts_at_the_top():
    image = av._text(node([paragraph("Hello")], anchor="t"), 300, 300, 1.0)

    assert ink_rows(image)[0] < 20


def test_a_box_set_to_the_middle_is_centred():
    image = av._text(node([paragraph("Hello")], anchor="ctr"), 300, 300, 1.0)

    rows = ink_rows(image)
    assert 100 < (rows[0] + rows[-1]) / 2 < 200


def test_a_blank_line_is_room_between_paragraphs():
    tight = av._text(node([paragraph("One"), paragraph("Two")]), 300, 300, 1.0)
    spaced = av._text(node([paragraph("One"), paragraph(""), paragraph("Two")]), 300, 300, 1.0)

    assert ink_rows(spaced)[-1] > ink_rows(tight)[-1] + 15


def test_a_box_of_nothing_but_blank_lines_draws_no_text(tmp_path):
    import zipfile

    from .test_animation_video import deck

    blank = (
        '<p:sp><p:nvSpPr><p:cNvPr id="5" name="Box"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm>'
        '<a:off x="0" y="0"/><a:ext cx="100000" cy="100000"/></a:xfrm></p:spPr><p:txBody>'
        "<a:bodyPr/><a:p><a:endParaRPr/></a:p></p:txBody></p:sp>"
    )
    path = deck(tmp_path, blank, "")
    with zipfile.ZipFile(path) as archive:
        scene = av.read_scene(archive, av.slide_parts(archive)[0], load_media=False)

    assert all(not n.text for n in scene.nodes)
