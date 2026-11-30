"""Twinkl handwriting is wrapped and spaced as the original font was.

A quiz booklet (ticket 661258) keeps each question's answer lines as separate
drawn lines, 30 points apart under 18-point text. Slides draws the font in
Arial, whose lines are closer and whose letters are wider, so a question took
more lines and the text drifted down onto the answer lines.
"""

from __future__ import annotations

from workspace_toolkit.publisher_slides import ARIAL_LINE, HANDWRITING_LINE, HANDWRITING_WIDTH

from .test_publisher_slides import document, paragraph, planned, requests, run, text_box

TWINKL = "Twinkl Cursive Unlooped"


def spacings(result) -> list[float]:
    return [
        s["style"]["lineSpacing"]
        for s in requests(result, "updateParagraphStyle")
        if "lineSpacing" in s["style"]
    ]


def sizes(result) -> set[float]:
    return {
        s["style"]["fontSize"]["magnitude"]
        for s in requests(result, "updateTextStyle")
        if "fontSize" in s["style"]
    }


def box(*paragraphs):
    return planned(document([text_box("el_1", 0, (36, 36, 340, 500), *paragraphs)]))


def test_twinkl_cursive_is_drawn_narrower_with_the_original_line_height():
    result = box(
        paragraph(run("6) What is the largest river in Brazil?", font=TWINKL, size=18)),
        paragraph(run(" ", font=TWINKL, size=18)),
    )

    assert sizes(result) == {round(18 * HANDWRITING_WIDTH, 2)}
    assert (
        spacings(result) == [round(HANDWRITING_LINE / (HANDWRITING_WIDTH * ARIAL_LINE) * 100)] * 2
    )


def test_the_line_pitch_stays_the_original_whatever_the_size():
    result = box(paragraph(run("Title", font=TWINKL, size=36)))

    pitch = spacings(result)[0] / 100 * ARIAL_LINE * 36 * HANDWRITING_WIDTH
    assert abs(pitch - HANDWRITING_LINE * 36) < 1.0


def test_other_fonts_are_left_alone():
    result = box(paragraph(run("Hello", font="Calibri", size=18)))

    assert sizes(result) == {18.0}
    assert spacings(result) == []


def test_a_spacing_the_file_gives_is_kept():
    result = box(paragraph(run("Hello", font=TWINKL, size=18), **{"fo:line-height": "120%"}))

    assert spacings(result) == [120.0]


def test_handwriting_keeps_its_line_height_even_when_it_runs_past_its_box():
    # Fifteen lines at the original's 30 points are taller than this box. They are
    # not squeezed against the answer lines drawn beside them: the text runs on.
    lines = [paragraph(run(f"{n}) Question {n}", font=TWINKL, size=18)) for n in range(15)]
    result = planned(document([text_box("el_1", 0, (36, 36, 340, 300), *lines)]))

    assert set(spacings(result)) == {
        round(HANDWRITING_LINE / (HANDWRITING_WIDTH * ARIAL_LINE) * 100)
    }
