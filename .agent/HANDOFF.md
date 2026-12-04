# Handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Word)
- Date: 2026-12-04
- Branch: `form-floating-tables`, based on main `bac0421`.
- Objective: a council referral form (.docx, a run of floating tables) printed its first two tables on top of each other in Google Docs, and the converter did not help.
- Cause: Word floats each table (`w:tblpPr`, own `tblpY`) and stacks them; Docs places each at its offset from where the previous began, so they overlap. The converter left the source's own floating tables alone.
- Fix: `docs.unfloat_full_width_tables` (last, after the picture passes, which place pictures by where a floating table sits) removes `tblpPr` and `tblOverlap` from a table at least 90% as wide as the text line, where nothing can sit beside it. A narrower floating table keeps its position. The table's `tblpY` offset (a few points of space above) is not carried over. Tests in `test_docx_floating_tables.py` (3). Patch-notes entry added.
- Checked: the real form converted and imported into Google Docs: the two tables are in order; the other tables were already fine. Not checked: the form in Word (no renderer here), and other floating-table documents.
- Unresolved: not deployed.
- Next task: none claimed.

---

## Previous handoff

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
