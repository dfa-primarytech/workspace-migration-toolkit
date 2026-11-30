# Handoff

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

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/UI)
- Date: 2026-11-24
- Branch: `whats-new-page`, based on main `a32de2a`.
- Objective: a page on the converter where staff can see what has been fixed or added, to check whether their problem is gone.
- Files changed: new `patch_notes.py` (the entries, newest first, in plain words; `render()` builds the page with everything escaped), `web.py` (public `/whats-new` route), `static/index.html` (footer link), `static/style.css` (kind badges), `AGENTS.md` (rule: a change staff can see adds an entry in the same PR). `test_patch_notes.py` (5 tests: public, linked, newest-first and valid kinds, no client or ticket names, escaping).
- Checks: 982 platform tests pass; Ruff, format, mypy clean. Not yet looked at in a browser.
- Unresolved: not deployed. The reports folder `Newbald 658976 converted - reports` could not be trashed with the Drive connector (no permission); the owner removes it in Drive.
- Next task: none claimed.
