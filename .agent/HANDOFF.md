# Handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Word)
- Date: 2026-12-01
- Branch: `term-dates-one-page`, based on main `6bb0a32`.
- Objective: the East Riding term-dates .docx is one landscape page in Word and two in Google Docs after conversion (boxes beside each other stacked).
- Changes in `docs.py`: (1) `_side_by_side` pairs a title and a logo even when the logo, written first, is the right-hand box (the pair is made from the left box); (2) `_beside_following_table`: a box wholly right of the table under its paragraph and starting at its top becomes a second cell beside it; (3) `_release_room_held_for_boxes`: the blank lines typed under a floating box to make room for it (up to the box's height) are no longer protected, and the paragraph the box was anchored in is dropped if it held only the box (kept, slim, as the first line when the body starts with a table, which Docs always gives a blank line); (4) paragraphs we must add (cell fillers, table separators, the body's last line) are 1 pt tall (`_slim_paragraph`); box tables beside another thing have no top and bottom padding (`tight`).
- Checked: the real file converted and imported into Google Docs is one page with the title left, logo right, key beside the spring calendar and the note beside the summer calendar (10 test uploads; trashed). 977 platform tests pass; Ruff and mypy clean.
- Unresolved: not deployed. Only this one document was checked. Heights are tuned on it: a sheet with taller content could still spill to a second page.
- Next task: none claimed.

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Word)
- Date: 2026-12-01
- Branch: `term-dates-legend-box`, based on main `bad379c`.
- Objective: a school's East Riding term-dates .docx lost the box on its right-hand side, in a plain Google import and in our conversion.
- Cause: the box (a key made of a table, in a text box) was judged empty. `docs.is_empty_box` looked only at the box's paragraphs, and Word ends a table with an empty paragraph, so the box was detached and dropped. Google's own import kept it (on the left); ours lost it.
- Fix: `is_empty_box` treats any block that is not a paragraph (a table, a content control) as content. Test `test_a_box_holding_only_a_table_is_still_converted`. Patch-notes entry added.
- Checked: the real file through `docs.render_path`, uploaded to Drive and opened in Google Docs: the key is back, to the right of the autumn calendar. The logo box still lands top-left and the document runs to three pages in the stacked layout; not looked at further.
- Unresolved: not deployed.
- Next task: none claimed.

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-11-30
- Branch: `westcliffe-layout-fixes`, based on `fix-arc-rotate-units` (PR #211, open: the arc-rotation fix is needed for the quiz booklets to convert at all).
- Objective: make the 31 Westcliffe Publisher files (ticket 661258) convert as close to the original as possible before they go back to the school.
- Findings, from reading the parsed layout and looking at the result in Slides (the Drive PDF export draws unknown fonts in Times and is NOT what Slides shows; check in the Slides editor):
  - Twinkl Cursive text sits over answer lines drawn separately: the font is narrower and taller than Arial. `publisher_slides._handwriting_fitted` draws it at 0.72 size with 1.67 / (0.72 x 1.15) line spacing (30 pt pitch under 18 pt text, measured), and the fit may run the text past its box rather than squeeze it (`handwritingLeading`).
  - A table turned 90/180/270 (`B group weds`, `Plan strips`) was placed unturned and ran off the page: `turned_table` returns the table it looks like (rows and columns exchanged and reversed; rotation counts counter-clockwise as in `Frame`).
  - Pictures on both sides of one line squeezed its text to a sliver: `publisher_wrap.MAX_BOTH` leaves such a line whole.
- Tests: `test_publisher_handwriting_leading.py` (5), `test_publisher_table_turned.py` (4), one more in `test_publisher_wrap.py`. Patch-notes entries added.
- Checked live (working-tree code on the homelab, all 31 files, one Drive folder): `Main quiz booklet` slides 2 and 4, `Quiz booklet B` page 2 and `B group weds` look right in Slides. Not checked one by one: the other 26 files.
- Unresolved: not deployed. Still wrong in `Main quiz booklet` slide 3: a pale box drawn over question 10's words (an image the parser gives no size for). `Plan strips to stick in`: its heading column is drawn with text turned sideways in Publisher, which a Slides table cell cannot do, so the words stack letter by letter. `Westcliffe Publisher files converted - reports` could not be trashed with the converter's own sign-in (a child it cannot write to): the owner removes it in Drive.
- Next task: none claimed.
