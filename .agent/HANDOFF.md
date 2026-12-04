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

- Agent: Claude Code (Claude Sonnet 5.5, platform/PowerPoint)
- Date: 2026-12-04
- Branch: `animation-text-wrap`, rebased on main (after #218).
- Objective: a school's 93 MB, 32-slide Climate Zones deck (4 timed-scene slides) lost its animations after conversion; the hosted service had already been tried on it.
- Findings: the hosted service records at most 3 slides per file (`HOSTED_MAX_SLIDES`), and the deck has 4 heavy ones (10, 13, 26, 28), so one was left out. The internal run lifts the cap (the homelab `bulk_local.py` sets `HOSTED_MAX_SLIDES`, `HOSTED_SLIDE_SECONDS` and the budget). The recorded videos worked, but the recorder drew a text box's paragraphs on one line each, so slide 28's task sheet ran off both edges; it also always centred text, and dropped the blank lines between paragraphs.
- Fix in `animation_video._text`: wraps to the box width (less its insets), honours the box's vertical anchor (top by default; `Node.anchor`, `Node.insets` read from `a:bodyPr`), and keeps blank paragraphs as room (a box of nothing but blanks still draws no text). Tests in `test_animation_text.py` (5). Patch-notes entry added.
- Checked: slide 28 re-recorded and played in Google Slides: the three tasks wrap, with their gap-fill words dropped over the blanks (placed approximately: the stand-in font is not the original's). Slides 10, 13 and 26 not re-examined after the change beyond the text change.
- Also added: `parse_timeline(root, click_gap_ms)` / `render_video(click_gap_ms=)` and `attach --click-gap SECONDS`: a click-to-reveal slide's recording waits before each click (without it every reveal falls inside the half second the effects take, so the video was a half-second black clip). Used with 3 s on the deck's 18 click-to-reveal slides (those with effects but under 20), run by hand with `attach`; the hosted service does not do this.
- Lesson: a deck's recorded videos live in the job's `... - reports` folder. Trashing that folder trashes the videos the deck plays. They were moved beside the decks (`Climate Zones (TT) converted`, `Chaplaincy Advent hymns converted`) before the reports folders were trashed again.
- Unresolved: not deployed; the live service still records 3 slides per file and does not record click-to-reveal slides. `Climate Zones (TT) converted` holds the result (main deck, plus a copy with those 18 slides kept editable); not shared with the teacher.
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
