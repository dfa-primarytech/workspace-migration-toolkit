# Handoff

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

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-11-30
- Branch: `fix-arc-rotate-units`, based on main `f44e7bb`.
- Objective: a Publisher quiz booklet (ticket 661258, `Main quiz booklet.pub`) was refused with "could be checked, but not prepared for Google Slides" (`plan_unavailable`).
- Cause: the parser writes some arcs' rotation with a length unit (`librevenge:rotate` = "0.0000in"); `publisher_art._arc` did `float()` on it, raised, and the worker (which swallows plan errors) left no plan.
- Fix: `publisher_art._degrees` reads the leading number, ignoring any unit; `_arc` uses it. Test: `test_an_arc_rotation_written_with_a_unit_is_still_an_angle`. Patch-notes entry added.
- Checked live (working-tree code on the homelab): the booklet converts; all 32 files of the batch are in `Westcliffe 661258 converted`. Output looks rough on the pages seen (answer lines run through some questions, a white box over one question's text); only that file was looked at.
- Unresolved: not deployed. Reports folder `Westcliffe 661258 converted - reports` is next to the output in the owner's Drive.
- Next task: none claimed.

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/native)
- Date: 2026-11-10
- Branch: `claude/nostalgic-franklin-d08ebf`, based on main `c50039d`. PR #203.
- Objective: fix CI job "Native adapter (Linux)" (publisher.yml), which failed building libmspub with `'int64_t' was not declared` in Coordinate.h.
- Cause: libmspub 0.1.4 uses `int64_t` in several files without `<cstdint>`; GCC 14+ on GitHub's current ubuntu runner no longer includes it transitively. The Dockerfile build uses python:3.12-slim (older GCC), so it was unaffected. Patch 0000 only covered MSPUBMetaData.h.
- Fix: `native/pub-parser/libmspub/build.sh` passes `CXXFLAGS="-O2 -g0 -include cstdint"`, covering every file; the patch set is unchanged.
- Checked: publisher-parser workflow_dispatch run 42804750137 on this branch: all four jobs green, including Native adapter (Linux) and Container build.
- Unresolved: none. The Dockerfile uses the same build.sh, so it is covered when its Debian base moves to a newer GCC.
- Next task: none claimed.
