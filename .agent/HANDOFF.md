# Handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/UI)
- Date: 2026-12-04
- Branch: `sign-in-without-sensitive-scope`, based on main `65b965d`.
- Objective: Westcliffe's teacher got Google's "hasn't verified this app" screen on signing in to the converter.
- Cause: the sign-in asked for `script.projects` (Apps Script, a sensitive scope, for macros in Excel workbooks) every time. An unverified app asking for a sensitive scope shows that warning to anyone outside its own organisation.
- Fix: `Auth.start(scripts=False)` asks for `drive.file` and the identity scopes only; `/auth/start?macros=1` adds Apps Script. The page shows an "Allow macros" link (hidden once `/api/session` reports `scripts`). Tests in `test_sign_in_scopes.py` (3); `test_oauth_state_and_pkce` now expects `drive.file` alone. Patch-notes entry added.
- Not checked live: whether Google stops showing the warning for the new request. It should (drive.file, openid and email are not sensitive) if the consent screen is published ("In production"); if it is still in "Testing" only listed test users can sign in. The owner should confirm the publishing status in Google Cloud (Google Auth Platform, Audience).
- Unresolved: not deployed. Macro workbooks now need the extra "Allow macros" sign-in before their macros are attached; otherwise they convert without them, as when the permission was unticked.
- Next task: none claimed.

---

## Previous handoff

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
