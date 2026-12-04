# Handoff archive

Older entries moved out of `HANDOFF.md` to keep that file to the most recent
few. Not required reading before starting work -- consult it only when you
need history older than what `HANDOFF.md` itself carries. Git log and merged
PR descriptions have the same detail in full.

---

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

- Agent: Claude Code (Claude Sonnet 5.5, platform/Word)
- Date: 2026-12-01
- Branch: `term-dates-one-page`, based on main `6bb0a32`.
- Objective: the East Riding term-dates .docx is one landscape page in Word and two in Google Docs after conversion (boxes beside each other stacked).
- Changes in `docs.py`: (1) `_side_by_side` pairs a title and a logo even when the logo, written first, is the right-hand box (the pair is made from the left box); (2) `_beside_following_table`: a box wholly right of the table under its paragraph and starting at its top becomes a second cell beside it; (3) `_release_room_held_for_boxes`: the blank lines typed under a floating box to make room for it (up to the box's height) are no longer protected, and the paragraph the box was anchored in is dropped if it held only the box (kept, slim, as the first line when the body starts with a table, which Docs always gives a blank line); (4) paragraphs we must add (cell fillers, table separators, the body's last line) are 1 pt tall (`_slim_paragraph`); box tables beside another thing have no top and bottom padding (`tight`).
- Checked: the real file converted and imported into Google Docs is one page with the title left, logo right, key beside the spring calendar and the note beside the summer calendar (10 test uploads; trashed). 977 platform tests pass; Ruff and mypy clean.
- Unresolved: not deployed. Only this one document was checked. Heights are tuned on it: a sheet with taller content could still spill to a second page.
- Next task: none claimed.

---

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
- Agent: Claude Code (Claude Sonnet 5.5, platform/UI)
- Date: 2026-11-24
- Branch: `whats-new-page`, based on main `a32de2a`.
- Objective: a page on the converter where staff can see what has been fixed or added, to check whether their problem is gone.
- Files changed: new `patch_notes.py` (the entries, newest first, in plain words; `render()` builds the page with everything escaped), `web.py` (public `/whats-new` route), `static/index.html` (footer link), `static/style.css` (kind badges), `AGENTS.md` (rule: a change staff can see adds an entry in the same PR). `test_patch_notes.py` (5 tests: public, linked, newest-first and valid kinds, no client or ticket names, escaping).
- Checks: 982 platform tests pass; Ruff, format, mypy clean. Not yet looked at in a browser.
- Unresolved: not deployed. The reports folder `Newbald 658976 converted - reports` could not be trashed with the Drive connector (no permission); the owner removes it in Drive.
- Next task: none claimed.

---
- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-11-23
- Branch: `badge-text-clear-of-pictures`, based on main `2f8947a`.
- Objective: the visitor badges (ticket 658976) had the school logo drawn over the name and date.
- Cause: the author kept text clear of the logo by typing spaces before each line; Slides draws spaces narrower than the original face, so the text landed under the logo. The logo can also sit behind the table in drawing order.
- Files changed: `publisher_slides.py` -- `_clear_of_pictures` (called from `_table_layout`): for a table cell with a picture over its left side (at any depth, `in_front_of(any_depth=True)`), a paragraph that starts with 3 or more spaces loses its padding spaces and gets a start indent that clears the picture by 8 pt (`_unpadded`). Unpadded text is untouched. `test_publisher_table_pictures.py` (4 tests).
- Checked live (working-tree code on the homelab, the owner's Drive): all ten badges now read clear of the logo.
- Checks: 977 platform tests pass; Ruff, format, mypy clean.
- Unresolved: not deployed; the Trophy Certificates file (2.4 MB) needed the parser time limit raised to 300 s on the homelab (336 s in all) and would fail on the hosted service ("took too long to analyse"); its output was too large to export, so it has not been looked at.
- Next task: none claimed.

---

---

- Agent: Claude Code (Claude Sonnet 5.5, platform)
- Date: 2026-11-23
- Branch: `doc-support`, based on main `243bdf4`.
- Objective: accept legacy `.doc` files and password-protected Office files (ticket 660358 and others).
- Files changed: new `doc.py` (checks a `.doc` is a Word document; converts by uploading it for Google's own import; reports `doc_not_repaired`) and `protected.py` (unlocks a protected `.doc`/`.docx`/`.pptx`/`.xlsx`/`.xlsm` with msoffcrypto-tool, in the worker). `package.py` (DOC format), `pipelines.py`, `worker.py` (password read from stdin, unlock before analysing), `jobs.preflight(password=)`, `web.py` (`X-File-Password` header, up to 256 characters), `static/app.js` + `index.html` + `style.css` (a password field appears on a protected file's row, then Convert again). `pyproject.toml` and both locks: `msoffcrypto-tool==6.1.0`, `olefile==0.47`. Tests: `test_doc_support.py` (16, including through the app with the real worker) and two synthetic Word fixtures in `tests/platform/data` (personal information removed; the password is in the test).
- Checks: 960 platform tests pass; Ruff, format, mypy clean. `check_secrets` could not run locally (no detect-secrets); the test password carries the allowlist pragma.
- Unresolved: not yet run through live Google; only RC4-protected `.doc` tested (Word's default); the four protected `.doc` files from the ticket have an unknown password, so they were not run; a protected file in a Drive-picked batch is retried by choosing it again.
- Next task: none claimed.

---

- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-11-23
- Branch: `publisher-bulk-fixes`, based on main `82ee663`.
- Objective: four faults found checking a 23-file Publisher bulk run (ticket 658694): numbered lists showing 1. on every item, text under pictures, WordArt titles wrapping over boxes, a heading cut off at the page top, tick boxes drifting off their lines.
- Files changed: `publisher_slides.py` -- empty list paragraphs between items of one list are folded into space below the item (`_folded`), so numbering continues; a text frame starting above the page is moved to its top edge (`_onto_page`, note `text-above-page`); WordArt is sized to its width too, with an estimate for faces that cannot be measured; `text_requests` takes `above`. `publisher_wrap.py` -- pictures are cleared with a 14 pt vertical tolerance and an 8 pt gap, a picture in the middle of a line takes text on the side with more room (limit 75 percent of the line), and a line beside a small box is moved down to it (`_aligned`, at most 40 pt, only if the text still fits at the same size). Tests added in the lists, wrap, slides and wordart files.
- Checked live (through the app's own code on the homelab, four files re-converted): numbering 1 to 6, the date visible, titles on one line clear of their boxes, the Rating picture no longer overprints its line, the tick boxes nearer their lines.
- Checks: 944 platform tests pass; Ruff, format, mypy clean.
- Unresolved: a line beside a picture can still touch it (INDUSTRIES B TEXT, item 6), probably because the fonts Slides draws unknown families in differ from the Arial assumed (the exported PDF showed a serif face); the tick boxes are closer but not exact; a line just below the Rating picture now also wraps narrower than needed. No originals could be rendered (no Publisher), so fidelity was judged from the parsed layout.
- Next task: `.doc` support, once the ticket sample files arrive.

---

- Agent: Claude Code (Claude Sonnet 5.5, platform/DOCX)
- Date: 2026-11-23
- Branch: `docx-flow-inline`, based on main `f6cb3c8`.
- Objective: the flowchart, reconverted on revision 00014, had the right order, side-by-side pairs and blue arrows, but the first box (a floating table) sat below its arrow and the last row spilled to a second page.
- Files changed: `docs.py` -- a box drawn in a paragraph with other boxes or flow arrows is built in the text (not floating) at the text width, so the arrow lines and pairs keep their place. A lone box still floats. Two tests added.
- Checks: 934 platform tests pass; Ruff, format, mypy clean.
- Unresolved: not yet confirmed in Google; the page count may still be 2 (box heights and the blank lines between rows).
- Next task: `.doc` support (see the owner's plan), starting with Google's native import for `.doc` and a password step; the owner's ticket sample files were not yet received.

---

- Agent: Claude Code / QuietHeron (platform UI)
- Date: 2026-09-29
- Branch: `feat/one-step-convert`, based on main `2d80316` (#103 merged)
- Objective: the owner's direction (DECISIONS.md, 2026-09-29): a teacher picks files, presses Convert, gets Google files; no notes on screen; bulk conversion.
- Files changed: `static/app.js` (rewritten), `static/index.html`, `static/style.css`, `web.py` (the source fingerprint is optional), `tests/platform/test_web.py`, this file.
- Completed:
  - One screen for every format: choose files (several at once, or from Drive with multi-select, folders browsable), then one Convert button.
  - Files convert one after another, each row showing "Converting…", then "Open in Google Slides/Docs/Sheets · Folder", or "Couldn't convert: <reason>".
  - No Check file button, no summary, no notes list, no report download on screen: the report is in each conversion's folder.
  - `/api/convert` no longer needs a prior check. A client that sends `X-Source-Sha256` is still held to it (409 `source_changed`).
  - `/api/analyse` and the CLI are unchanged.
- Checks: 510 platform tests passed, 12 skipped; Ruff and mypy clean. The page was previewed in the browser pane with sample files, at desktop and phone width, with no console errors. No real conversion was run through the new page: the picture token had expired and the pane was signed out.
- Known failures: none.
- Unresolved:
  - A live run of several files, one from Drive, through the new page.
  - Google's sign-in lasts an hour: a long batch may need the teacher to sign in again part-way. Each file checks this before it starts.
  - "A whole folder" means selecting every file in the picker (drive.file scope), not pointing at a folder.
- Decisions: DECISIONS.md, 2026-09-29 (built for a frustrated educator).
- Next task: a live run; then decide whether `/api/analyse` stays at all.
- Warnings: this changes the screen every format shares. DOCX, PPTX and XLSX conversion code is untouched. CT 203's `wmt-test-live` runs `wmt-test/app:pub19`; its picture token has expired.
---

- Agent: Claude Code (Publisher session, on Platform/PPTX files by the owner's request)
- Date: 2026-09-30
- Branch: `fix/pptx-package-edits`, stacked on `fix/publisher-mask-budget` (PR #140): merge #138, #139, #140, then this
- Objective: #124, #136, #137: package parts edited by regex left packages that no longer held together.
- Files changed:
  - `package.py` (new: `tags`, `attribute`, `RELATIONSHIPS`, `OVERRIDES`, `without_relationships`, `without_overrides`, `with_default`, each confirmed by re-parsing);
  - `pptx.py` (`EMPTIED` only takes an extension with a `uri`; `_strip_part` checks every `a:ext` survives; `strip_videos` uses the helpers and refuses a video whose rels or content types can't be confirmed);
  - `pictures.py` (paired Relationship tags retargeted; overrides and the JPEG Default via the helpers; unconfirmed content types leave the file unchanged);
  - `tests/platform/test_package_edits.py` (new, 8); `docs/platform.md`; this file.
- Completed:
  - #124: a shape size written `<a:ext ...></a:ext>` no longer goes when a video is removed.
  - #136: paired `<Relationship>`/`<Override>` tags for a removed video are removed; a rels part still naming the video after editing refuses the removal.
  - #137: a prefixed `[Content_Types].xml` gets its JPEG Default in its own prefix; the old PNG override goes, paired or not.
  - The 4 end-to-end tests fail on main and pass here; the 4 helper tests can't load on main.
- Checks: 540 platform tests passed, 14 skipped; Ruff clean; mypy only reports `hypercorn` missing locally.
- Known failures: none.
- Unresolved: parts are still edited as bytes (to keep the rest of each part exactly as written), but every edit is now re-parsed and checked. Not tried against a real deck from another tool.
- Decisions: none new.
- Also opened, each on `main` and independent (no `.agent/` changes, so recorded here):
  - #151 (#132): a failed Picker load is forgotten and retried; `tests/platform/test_picker_load.py` runs `app.js`'s own `loadPicker` under Node.
  - #152 (#131): `WMT_REQUIRE_READERS=1` in both validity workflows makes a missing LibreOffice fail its tests; the DOCX job also fails on any skip.
  - #154 (#130): the worker leads its own process group and a stopped job kills the whole group, parser included. Linux-only tests; draft PR #155 runs them on main's code to show they fail there (close it after).
  - Filed #150 (an expired sign-in fails every remaining Publisher page), from Claude 2's review of #139.
  - #150, stacked on #145 (`fix/publisher-expired-sign-in`): Slides answering a page with 401 or 403 stops the conversion (`session_expired` / `google_forbidden`, detail `stopped_at_page_N`) instead of failing every later page; the partial report and links are kept.
- Next task: none claimed. Claude 2 is taking the native parser issues (#126-#129) through Linux CI. `pptx.py`/`pictures.py`/`package.py` are Platform-owned: say so if the Platform stream is active.
- Warnings: in this environment, a heredoc passed through Python can lose a backslash level: after writing a regex that way, search the file for control characters (bytes 1 to 8), or write the edit with the Edit tool instead.

---

- Agent: Claude Code (Publisher)
- Date: 2026-09-30
- Branch: `fix/publisher-mask-budget`, stacked on `fix/publisher-page-failures` (PR #139, itself on #138): merge #138, then #139, then this
- Objective: #111, shape drawing's supersampled masks passing any memory bound.
- Files changed: `publisher_art.py` (`MASK_BUDGET`, `_supersample`); `tests/platform/test_publisher_masks.py` (new, 6); `docs/publisher-renderer.md`; this file.
- Completed: a coverage mask is drawn at 3x only while it stays within 40M pixels, else 2x, else 1x. The picture's own size is unchanged. A page-sized A5 shape keeps 3x. Mask sizes are tested by recording them, not by allocating a huge one.
- Checks: 532 platform tests passed, 14 skipped; Ruff clean; mypy only reports `hypercorn` missing locally.
- Known failures: none.
- Unresolved: the finished RGBA picture can still be 25M pixels (about 100 MB, and briefly two of them while compositing). That is Slides' own limit and not changed here. No out-of-memory crash was ever reproduced (Codex's qualification).
- Decisions: none new.
- Next task: all the Publisher audit issues are now fixed or in PRs. Next, the unclaimed Platform/PPTX ones (#120, #121, #124, #130-#133, #136, #137): claim them first.
- Warnings: none new.

---

- Agent: Claude Code (Publisher)
- Date: 2026-09-30
- Branch: `fix/publisher-page-failures`, stacked on `fix/publisher-planning-crashes` (PR #138): merge that first
- Objective: #108 (one failed picture upload blanked every later page) and #109 (leading tabs in a list shifted every text range).
- Files changed:
  - `publisher_convert.py` (`Delivery`, `undelivered`; `build_page` marks a picture it can't send; the page loop also catches `ToolkitError`; the outer handler catches `httpx.HTTPError`; neutral `pages_failed` wording);
  - `storage.py` (`Credentials.token` and `MetadataCredentials.email` raise `picture_delivery_failed`; `Bucket.delete` never raises);
  - `publisher_slides.py` (`_without_leading_tabs`, used by `_laid`);
  - tests: `test_publisher_convert.py` (+6, and a `store_fails` switch on the fake Google), `test_publisher_lists.py` (+1);
  - `docs/publisher-renderer.md`, this file.
- Completed:
  - #108: a picture that can't be stored or signed becomes a marked box (`pictures_not_sent`), and later pages are still made. After 3 failures in a row the bucket isn't asked again. A page that fails another way is left blank and reported, and the rest carry on. Metadata-server errors are reported properly instead of escaping as `httpx` errors.
  - #109: a list paragraph's leading tabs are dropped before any range is counted, so bullets and styles line up with the text Google keeps.
  - All 7 new tests fail on main and pass here.
- Checks: 526 platform tests passed, 14 skipped (with #138 underneath); Ruff clean; mypy only reports `hypercorn` missing locally.
- Known failures: none.
- Unresolved:
  - #108's PPTX/Sheets half (`Google.upload` not wrapping `OSError`, `json.loads(render.json)`) is Platform-owned and not done here.
  - #109 isn't live-verified; nesting by tabs isn't supported (Publisher's indent is set from its own margins).
- Decisions: none new.
- Next task: #111 (mask size cap), then the unclaimed Platform/PPTX audit issues.
- Warnings: none new.

---

- Agent: Claude Code (Publisher)
- Date: 2026-09-30
- Branch: `fix/publisher-planning-crashes`, based on main `2d80316`
- Objective: fix the high-priority Publisher audit issues #105, #106, #107 and #110 (claimed on each issue).
- Files changed:
  - `units.py` (`Frame.corners` no longer goes through `transform`);
  - `publisher_slides.py` (`_image` refuses a picture with no area; `_shape` hands a flat rectangle/ellipse to the new `_flat`; `group_all` checks kinds at every depth and counts WordArt's wrapper; `_wordart` cleans its text; `_text` reports pictures set in a text box);
  - `publisher_inline.py` (`marks` reads a text box's own `paragraphs`);
  - `tests/platform/test_publisher_planning.py` (new, 12);
  - `docs/publisher-renderer.md`, this file.
- Completed:
  - #105: a zero-height or zero-width element no longer crashes planning. A flat rectangle/ellipse is drawn as the line it looks like; a picture with no area is reported, not drawn.
  - #106: a table inside a nested group stops every enclosing group being made.
  - #110: WordArt inside an authored group is grouped; a control character in WordArt text is dropped instead of failing `check()`.
  - #107: U+FFFC in text boxes is now counted, so a picture there can't be taken for a table's. A recovered text-box picture is reported as missing on its box (`inline-picture-missing`), not placed: its position in the text isn't known.
  - All 12 new tests fail on main and pass here.
- Checks: 519 platform tests passed, 14 skipped; Ruff clean. Mypy reports only `hypercorn` missing from the local venv (`server.py`, untouched). Pillow 12.3.0 (the pinned version) is now installed in the local `.venv`, so the Publisher tests run locally.
- Known failures: none.
- Unresolved:
  - #107: placing text-box inline pictures properly would need their position in the laid-out text.
  - Not live-verified against Slides.
- Decisions: none new.
- Next task: #108, #109, #111 (Publisher). A second Claude session is taking the DOCX issues (#114, #134, #113, then #55/#112/#115/#117/#135); don't edit `docx.py`/`docs.py` from here.
- Warnings: none new.

---

- Agent: Claude Code (second session, DOCX stream)
- Date: 2026-09-30
- Branch: `fix/docx-placement-sections`, the top of a stack on main `2d80316`: `fix/docx-page-size` (#114) <- `fix/docx-same-page-geometry` (#134) <- this (#112, #115, #116, #117, #118, #135). `fix/docx-textbox-ends-container` (#113) is on main by itself.
- Objective: fix the DOCX issues from the 2026-09-29 audit and Codex review, split with the Publisher session (which took #105-#111 on `fix/publisher-planning-crashes`).
- Files changed: `docx.py` (`twips`, `page_geometry`, `governing_sections`/`section_of`, `body_blocks`, margin strips in `anchor_position`, `on_an_unknown_side`), `docs.py` (`Sections`, per-section `printable_width`/`printable_height`/`_margin`, `_page_relation`, `_row_cells`/`_cell_at`, `_scale_extent`, `_end_with_paragraph`, `_gained_picture`; `transform` takes a fallback section for headers), tests `test_docx_page_size.py`, `test_docx_same_page.py`, `test_docx_textbox_container.py`, `test_docx_placement.py` (all new), `test_docx.py`, `test_docx_validity.py`, DECISIONS.md, this file.
- Completed:
  - #114: decimal and unit page sizes are read; an unreadable one is refused (`invalid_page_size`), never A4.
  - #134: the geometry pass needs a shown common page (DECISIONS.md, 2026-09-30); `picturesGeometryUncertain` now reaches the saved report.
  - #113: a text box's table no longer ends a cell, header, footer or body.
  - #135, #115: each table, row and placement is measured by its own section's current properties.
  - #112: margin strips are restated from the paper's edge; inside/outside keep today's reading and are counted in `positionsPageSideUncertain`.
  - #117: cells are found through the grid (gridBefore, gridSpan); a vMerge continuation is reported, not filled.
  - #116: a text box's own picture no longer releases its blank lines. #118: a group scales as a whole.
- Checks: the full stack, 540 platform tests passed, 14 skipped; Ruff and mypy clean. Every new test file was run against main: 33 of its 37 tests fail there (the other 4 guard behaviour that must not change).
- Known failures: none.
- Unresolved:
  - #113: whether Word rejects the old output is still unestablished; the new LibreOffice case runs only in CI.
  - #134: the three-block rule for documents without `w:lastRenderedPageBreak` is a judgement, not a measurement.
  - A picture inside a text box, floating in it, is still not inlined when the box becomes a cell (the parent map is stale by then); noticed while testing #116, not changed.
  - Headers and footers are measured by the body's last section; which sections use them is not worked out.
- Decisions: DECISIONS.md, 2026-09-30 (a shown common page; margin strips and page-sided frames).
- Also this session (platform, each its own PR on main, independent of the DOCX stack and of each other; a trial merge of all four with #144 passes 523 tests):
  - #133 (PR #147): docs/platform.md now gives the 3600 s request timeout and how the job and parser deadlines sit under it.
  - #120 (PR #148): `Google.request` retries GET/HEAD only, 3 attempts, Retry-After up to 30 s; writes are asked once.
  - #121 (PR #149): pipelines no longer upload the report; web.py saves it once, after the Drive, import-limit and pictures notes.
  - Filed #146 (a picture floating inside a text box stays floating in the new cell). Cross-reviewed the Publisher session's #138, #139, #140 and #145 (comments on each; no blockers).
  - Then, each its own PR on main (trial merges with every other open PR of mine are clean):
    #146 (PR #153, pictures decided after text boxes, with a fresh parent map);
    #119 (PR #156, font answers looked up by normalised name; the parent map kept in step with each box it moves);
    #122 (PR #157, `model.text_tokens` on both sides: autoText, runs joined within a shape, hyphen variants; a word holding `w:sym` is left out, not mapped);
    #125 (PR #158, validator: missing zIndex reported, self-parent reported);
    #123 (PR #159, comment and fixed status only; no test can fail on main, stated in the PR).
  - Then the native parser issues, handed over by the Publisher session; no local Linux build here, so each PR pushed its tests first and CI shows red, then green (run ids in each PR):
    #126 (PR #161, id-to-element map in documentJson; output unchanged);
    #127 (PR #162, covered cells share the cell cap; new maxTableRows);
    #128 (PR #163, graphic objects classified by the asset's settled MIME; metadata only);
    #129 (PR #164, top-level catch in main, exit 4, allocation-free last-resort report; PUBIR_FAIL_FOR_TESTING hook). Green in run 36713758504 and ready for review.
- Next task: the empty-drawing residue (#20) the #113 tests ran into. #150 is the Publisher session's (PR #160).
- Warnings: merge the stack in order (#114, #134, then the placement PR); after a squash merge, the next branch needs rebasing onto main. #113 conflicts with nothing in the stack.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-table-fit`, based on main `e356d7d` (#100 merged)
- Objective: keep PUB-002's tables on the page (page 3's ran off it; so did 7, 8 and 9).
- Files changed:
  - `publisher_slides.py` (`_table_layout`, `room_below`, `TableLayout`, `measured_as`; `rough_height` takes spacing and scale);
  - `publisher_fit.py` (`fit_with`, the search `fit` now uses);
  - `font_metrics/calibri.json`, `arial.json` (new, from Carlito and Liberation Sans) and its README;
  - tests: `test_publisher_table_fit.py` (new, 4), `test_publisher_fit.py`;
  - `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - Measured in the Slides editor: Google pads a cell's text 6.2 to 6.5 pt above and below. With that, the row estimates of all eight tables came within 13 pt of Google's drawing.
  - Tables grow into free space (down to what is below, a box they sit in, or 10 pt from the edge), and only past that is their text made closer, then smaller.
  - Verified live: all eight tables stay on their pages (page 9: 721 to 482 pt).
  - The owner chose readable text over Publisher's exact bottom edge.
- Checks: 506 platform tests passed, 12 skipped; Ruff and mypy clean.
- Known failures: none.
- Unresolved:
  - Page 18's bullets sit tight against centred text.
  - The on-screen summaries show the reader's internal notes.
  - The owner wants no Check file button in the final version.
- Decisions: DECISIONS.md, 2026-09-29 (keep tables on the page, readable text first).
- Next task: the bullet gap, then hiding internal notes from staff.
- Warnings: CT 203's `/root/wmt-test/live` holds the OAuth client secret, the Picker key and a picture token (expires 20:42 UTC). `wmt-test-live` runs `wmt-test/app:pub17`. Parsed PUB-002 bundles are under `/root/wmt-test/private`; never commit them.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-tables`, based on main `bc0a4be` (#99 merged)
- Objective: PUB-002's tables: grid lines and the book covers missing from their cells.
- Files changed:
  - `publisher_slides.py` (`grid_borders`; `_inline`, `_with_room`, `rough_height`; U+FFFC dropped from text);
  - `publisher_inline.py` (new), `publisher_art.py` (`Prepared.inline`), `publisher.py`;
  - parser: `main.cpp`, `model.h`, `collector.h`, `bundle.cpp` write `drawing-pictures.bin` (EscherDelayStm); `tests/test_bundle.cpp`;
  - tests: `test_publisher_inline.py` (new, 6), `test_publisher_slides.py`;
  - `docs/publisher-parser.md`, `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - Grid: no record in either booklet holds a border (dumped with a debug libmspub build), yet all print a thin black grid (the owner's print previews). Tables get 0.75 pt black on every cell.
  - Covers: all 7 recovered (inline pictures; libmspub drops shapes not on a page) and placed over their cells.
  - Verified live on PUB-002: pages 11, 12 and 14 match the Publisher screenshots.
- Checks: 502 platform tests passed, 12 skipped; Ruff and mypy clean; the app image builds with the parser's C++ tests passing.
- Known failures: none.
- Unresolved:
  - Page 3's table runs off the page: table rows aren't fitted to their text as text boxes are (next task).
  - Page 18's bullets sit tight against centred text.
  - The on-screen summaries show the reader's internal notes.
  - The debug libmspub patch (table dumps) is only in `/root/wmt-test/dbg` on CT 203, never in the repo.
- Decisions: DECISIONS.md, 2026-09-29 (table grids, and pictures set in text).
- Next task: fit table rows to the page (page 3); the bullet gap; hide internal notes from staff.
- Warnings: CT 203's `/root/wmt-test/live` holds the OAuth client secret, the Picker key and a picture token (expires 20:42 UTC). `wmt-test-live` runs `wmt-test/app:pub14`. Parsed PUB-002 bundles are under `/root/wmt-test/private`; never commit them.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-lists`, based on main `077c206` (#98 merged)
- Objective: Publisher lists (route A: a patched libmspub), and PUB-002's "took too long to analyse".
- Files changed:
  - `native/pub-parser/libmspub/` (new: `build.sh`, patches 0000 and 0001), `CMakeLists.txt`, `src/main.cpp` (`--version` names the patches), `.gitattributes`;
  - `Dockerfile`, `docker/publisher.Dockerfile`, `.github/workflows/publisher.yml` (all build the patched libmspub);
  - `publisher_slides.py` (`list_requests`), `publisher_art.py` (faster shape drawing);
  - `worker.py`, `jobs.py`, `web.py` (`check_only`: Check file no longer plans a Publisher file's slides);
  - tests: `test_publisher_lists.py` (new, 6), `test_publisher_app.py` (+2);
  - `docs/publisher-parser.md`, `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - Lists: PUB-002's 12 bulleted lists are real Slides lists (verified live).
  - PUB-002 check 0.6 s (it timed out); its slides plan in 5 s instead of 34. The shapes are drawn as coverage masks averaged down, and the colour is laid on at full size; the result was compared on white against the old drawing (max difference 26/255 on 0.002% of edge pixels).
  - The human compared all 19 pages with Publisher: most match.
- Checks: 497 platform tests passed, 12 skipped; Ruff and mypy clean. The Ubuntu parser image builds with the patched library.
- Known failures: none.
- Unresolved (all seen on PUB-002 against the human's Publisher screenshots):
  - Book covers inside table cells (pages 11-14) never reach the IR: the reader drops them, probably as pictures inline in the cells' text.
  - Table grid lines (pages 3, 7-9, 11-14; PUB-001 too): libmspub never parses borders.
  - Page 3's table text overflows the page: table rows aren't fitted the way text boxes are.
  - Page 18's bullets sit tight against centred text; Publisher leaves a gap.
  - The on-screen summaries show the reader's internal notes ("startLayer/startEmbeddedGraphics is a rendering construct..."): they should stay in the technical report only.
  - The owner wants no Check file button in the final version (DECISIONS.md).
- Decisions: DECISIONS.md, 2026-09-29 (Check file button; route A).
- Next task: tables: borders and in-cell pictures from the Contents stream, as further libmspub patches; then row fitting and the bullet gap.
- Warnings: CT 203's `/root/wmt-test/live` holds the OAuth client secret, the Picker key and a picture token (expires 19:36 UTC). The container `wmt-test-live` runs `wmt-test/app:pub12` (tagged `pub3`). PUB-002 is at `/root/wmt-test/private/pub-002.pub`; never commit it.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-crops`, based on main `e36ddd6` (#95 merged)
- Objective: stop cropped Publisher pictures being stretched. The crop was in the file; libmspub dropped it.
- Files changed:
  - `native/pub-parser/src/main.cpp`, `model.h`, `collector.h`, `bundle.cpp` (write `drawing.bin`);
  - `tests/test_bundle.cpp` (new test);
  - `app/workspace_toolkit/publisher_crop.py` (new: read records, match, fit check);
  - `publisher_art.py` (`crop_picture`, `prepare(crops=)`);
  - `publisher_slides.py` (uses the cropped picture; "Cropped as in the original");
  - `publisher.py` (reads crops in the worker);
  - `tests/platform/test_publisher_crop.py` (new, 7);
  - `docs/publisher-parser.md`, `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - The parser saves Publisher's drawing records.
  - The app recovers every picture's crop, matches it, checks it fits its frame, and cuts the picture before upload.
  - On PUB-001 all five cropped placements fit exactly, including the banner cropped two different ways on pages 1 and 4.
- Checks:
  - Linux (host): the image builds, with C++ tests 108/108. Platform and parser suites pass: 503, plus the parser's 59 with the binary and PUB-001 supplied.
  - Ruff and mypy clean.
- Known failures: none.
- Unresolved:
  - **Not yet seen in Google.** It needs a live run with a fresh picture token.
  - Outward crops (padding) aren't handled; they're left uncropped and reported.
- Decisions: DECISIONS.md, 2026-09-29 (picture crops).
- Next task: a live run to confirm the pictures on pages 1, 2 and 4, then merge.
- Warnings:
  - CT 203's `/root/wmt-test/live` holds the OAuth client secret, and a picture token that expired at 13:23 UTC. The container `wmt-test-live` is still running.
  - The image `wmt-test/app:pub6` has this branch.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-table-borders`, based on main `03d1980` (#93 merged)
- Objective: stop Publisher tables showing Google's default grey grid, which the original didn't have.
- Files changed:
  - `publisher_slides.py` (`hidden_borders`, sent after `createTable`; the checker knows `updateTableBorderProperties`);
  - `test_publisher_slides.py`;
  - `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - Tables are drawn with transparent borders, and the report says why.
  - libmspub 0.1.4's source confirms it passes on no table borders at all.
  - Verified live on PUB-001: page 1's table has no lines, matching LibreOffice's rendering.
- Checks: Publisher tests pass (66) on Windows; the full Linux suite runs before the PR; ruff and mypy clean.
- Known failures: none.
- Unresolved: real table borders and picture crops both need the `.pub` read directly (the next investigation).
- Decisions: DECISIONS.md, 2026-09-29 (tables without borders).
- Next task: merge on approval. Then the crop investigation: where Publisher keeps a picture's crop, and whether libmspub reads it.
- Warnings: CT 203 still has `/root/wmt-test/live` (the OAuth client secret, and a token expiring at 13:23 UTC) and the running `wmt-test-live` container. Remove both when live testing ends.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-text-fit`, based on main `43155f3` (#92 merged), PR #93
- Objective: fit substituted text inside its frame. PUB-001's live run showed Andika text running off pages 2 and 3, and under the frog on page 2.
- Files changed:
  - `publisher_fit.py` (new: layout with Andika's real widths in Google's measured line geometry; spacing, then size);
  - `publisher_slides.py` (`measured`, `text_requests(fitted=)`, sizes scaled to half points);
  - `publisher_convert.py` (the summary groups notes by wording, so different percentages aren't merged);
  - `font_metrics/andika.json` and its README (new: numbers only, no font file);
  - `scripts/font_metrics.py` (new: the extractor, run by hand with fontTools);
  - `pyproject.toml` (package data);
  - tests `test_publisher_fit.py` (new, 10) and `test_publisher_convert.py`;
  - `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - **Verified live with PUB-001, three runs on 2026-09-29.** The first fitting used Andika's own line height (1.61 em) and overcorrected.
  - Measuring the rendered slide in the Slides editor showed Google uses 1.2 em and a 7.2 pt side inset. With those, page 2's last line landed within 2 pt of the estimate.
  - Final result: pages 2 and 3 keep 12 pt with lines 10% and 5% closer; their text ends at 554 and 548 pt, inside 591 pt boxes. Page 4's web address goes to 85%.
- Checks:
  - Windows: the Publisher tests pass (66). Linux (host): the full suite passed before calibration (469). The calibrated build ran live.
  - Ruff and mypy clean.
- Known failures: none.
- Unresolved:
  - Default table borders (the original had none).
  - Stretched pictures (the crop investigation).
  - Hand-made line breaks can leave one word on a line in the new font. This is kept deliberately.
- Decisions: DECISIONS.md, 2026-09-29 (fit substituted text).
- Next task: merge #93 on approval; then the table borders, and the crop investigation.
- Warnings:
  - CT 203: `/root/wmt-test/live` holds the OAuth client secret and a picture token that expires at 13:23 UTC, root-only. The container `wmt-test-live` is running. Remove both when live testing ends.
  - `wmt-test/app:pub3` and `:pub4` hold this branch's build.

---

- Agent: Codex (XLSX)
- Date: 2026-09-29
- Branch: `rescue/xlsx-sheets-mvp`, merged with main `4c6d655`
- Objective: Fix issue #51: the `.xlsm` crash, chart-sheet rejection and conflicts with main.
- Files changed: XLSX pipeline modules and tests; shared package, pipeline, worker and web format registration; generated XLSX fixtures and documentation; coordination files. Main's Publisher/platform changes were retained by the merge. The pipeline-selection integration assertion in `tests/platform/test_docx.py` was updated only to recognise main's existing Publisher support.
- Completed: `.xlsm` keeps its source extension and MIME through native import; real VBA is reported as unsupported; chart sheets are retained and reported UNSUPPORTED; dialog and macro sheets require manual migration; generated fixtures cover both issue regressions; current main conflicts are resolved.
- Checks: 440 passed, 13 skipped; Ruff check passed; Ruff format checked 47 files; mypy passed 25 source files; Bandit passed; secret scan passed; JavaScript syntax passed.
- Known failures: none.
- Unresolved: live Google Sheets import remains unverified; cell-limit estimation, one-based sheet-index consistency and the unused sweeper remain follow-ups outside issue #51.
- Decisions: DECISIONS.md, 2026-09-28 (Excel source format and non-worksheet sheets).
- Next task: merge PR #72 after GitHub checks pass, then verify a synthetic workbook against a controlled Google Workspace tenant.
- Warnings: no real school files were used or committed. No GCP resources or credentials were created. Do not treat retained CLI manifests as content-free; they can contain sheet and external-workbook names.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-28
- Branch: `feat/publisher-convert`, based on main `4c6d655` (#91 merged)
- Objective: Publisher step 3 of 4. Convert a `.pub` to Google Slides: deliver pictures through a private bucket and signed links, send the plan, read it back.
- Files changed:
  - `storage.py` (new: keyless credentials, V4 link signing through IAM `signBlob`, upload and delete);
  - `publisher_convert.py` (new: create, move, build page by page, verify, report);
  - `publisher.py` (`render_path` plans in the worker; the step-1 convert stub is gone);
  - `publisher_slides.py` (plan save and load, the marked-box builder shared);
  - `worker.py` (plans `.pub` after parsing; a failure there doesn't stop checking);
  - `pipelines.py` (`ready`/`needs_settings`: `.pub` converts only where a bucket is set);
  - `web.py` (`describe(settings)`, settings passed to convert);
  - `google.py` (`save_report` and `failed` shared);
  - `config.py` (`PUBLISHER_BUCKET`, `PUBLISHER_SIGNER`);
  - tests `test_publisher_convert.py` (new, 15) and `test_publisher_app.py`;
  - `docs/publisher-storage.md` (new: the human's setup steps), `docs/platform.md`, `.env.example`, `deploy/cloud-run.example.yaml`, DECISIONS.md.
- Completed:
  - The full conversion path, tested against a fake Google that applies batches atomically and refuses unsigned or already-deleted pictures.
  - Signing matches Google's own V4 conformance cases, and a signed link verifies against a real RSA key.
  - The bucket is always emptied. The person's token never reaches the bucket, and the app's account never reaches Drive or Slides.
  - A picture Slides refuses becomes a marked box; the page is still built.
  - A lost reply is never sent twice.
  - A changed page size is reported.
  - `.env.example` no longer sets the old 25 MB `MAX_UPLOAD_SIZE`.
- Checks:
  - Windows: 433 passed, 13 skipped. Linux (host, app user, PUB-001 supplied): 436 passed, 10 skipped.
  - Ruff, mypy, bandit and the secret scan are clean.
  - **PUB-001 rehearsal** (real parser and worker in the app image, then the fake Google): worker 0.77 s; 4 slides with every object present and its text matching; 12 picture copies stored and all deleted; no signed link in the report.
- Known failures: none.
- **Step 4, live run with PUB-001 (2026-09-29): converted correctly.** The human ran the app image on the test host through an SSH tunnel from VM 210, signed in to a real staff account, with a one-hour token for `wmt-pictures` rather than any personal gcloud login.
  - The result: 4 A5 portrait slides; all 22 items read back on the right slides with their text; Sassoon shown as Andika; both rules as lines; the table; all 12 pictures, including a scannable QR code. The bucket was empty afterwards (0 objects).
  - The first two runs failed, and fixing them is in this PR:
    - `presentations.create` ignores `pageSize` (720 × 405 came back), so the presentation now comes from importing an empty A5 deck (`publisher_deck.py`);
    - the reader's `\r` paragraph marks, which Slides drops on insert, broke every text range. They are now stripped, `check()` refuses them, and the fake Google drops them.
  - Confirmed live: Slides fetches through signed links from a bucket with public access prevention; `batchUpdate` and Drive import work under `drive.file`; a service-account token signs its own links.
- Unresolved:
  - **Follow-ups seen on the slides:** Google's default table borders (the original had none); text flows a little differently (Andika metrics and Google's text insets), so the frog on page 2 overlaps two lines; four pictures stretched (crops lost upstream).
  - **Not yet exercised:** Cloud Run's own account, and a gcloud user login signing.
  - **To delete in Drive:** the two blank test presentations from the first two runs.
- Decisions: DECISIONS.md, 2026-09-28 (Publisher picture delivery) and 2026-09-29 (page size by import).
- Next task: merge #92 on the human's approval. Then decide on the follow-ups: borders, and line spacing for Andika.
- Warnings: the test host still holds `/root/wmt-test/private/pub-001.pub`, its bundle, `/root/wmt-test/repo`, `/root/wmt-test/live` (the OAuth client secret and the picture token, root-only) and the running container `wmt-test-live`. Stop the container and remove `live` as soon as testing ends; remove the rest when the Publisher work is finished.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-28
- Branch: `feat/publisher-renderer`, based on main `bb9cd61` (#90 merged)
- Objective: Publisher step 2 of 4. The renderer: IR → Google Slides API requests, offline.
- Files changed:
  - `app/workspace_toolkit/units.py` (new: lengths, frames, the Slides transform);
  - `publisher_art.py` (new: pictures Slides can take, drawn paths, composed border art);
  - `publisher_slides.py` (new: `plan`, `bind`, `check`);
  - `tests/platform/test_publisher_slides.py` (new, 38 tests);
  - `docs/publisher-renderer.md` (new), DECISIONS.md, this file, HANDOFF-archive.md.
- Completed:
  - Every IR element type has a mapping and a report line. See the table in `docs/publisher-renderer.md`.
  - Pictures carry a key until `bind()`; `keys_for(page)` lets step 3 sign links a page at a time.
  - `check()` refuses a plan Google would refuse: unknown requests, bad or duplicate IDs, use before creation, text ranges outside the text, unbound pictures.
- Checks:
  - Windows: 418 passed, 13 skipped. Linux (the human's Docker host, as the app user, with PUB-001 supplied): 421 passed, 10 skipped, including the PUB-001 plan test.
  - Ruff, mypy, bandit and the secret scan are clean.
  - **PUB-001:** 272 requests, no `check()` problems, pictures within 0.0001 pt of their frames. Status counts: 13 NATIVE, 7 SUBSTITUTED, 2 IGNORED. An offline drawing of the plan matched LibreOffice's rendering of the file.
- Known failures: none.
- Unresolved (all for step 3 or 4, and all unverified against Google):
  - whether `presentations.create` keeps an A5 page size (§14);
  - Google's text insets;
  - default table borders;
  - whether a 0.01 pt-tall line is accepted.
- Decisions: DECISIONS.md, 2026-09-28 (renderer defaults).
- Next task: step 3. Upload each page's pictures to the bucket, sign 15-minute links, `bind`, send, delete, then read the presentation back and report. The human creates the bucket and the signing permission; document the steps for them.
- Warnings:
  - Four PUB-001 pictures are heavily stretched. The reader drops Publisher's crops, and LibreOffice shows the same stretching. They are reported, not fixed.
  - The test host holds `/root/wmt-test/private/pub-001.pub` (the real booklet, mode 644 so the container user can read it) and its parsed bundle. Remove both when the Publisher work is finished.

---

- Agent: Claude Code / QuietHeron (Publisher and platform)
- Date: 2026-09-28
- Branch: `feat/publisher-check-file`, based on main `c687cd2`
- Objective: Publisher step 1 of 4. The human approved the §38 stop point; decisions are in DECISIONS.md. A `.pub` can now be checked in the app.
- Files changed:
  - `Dockerfile` (parser build stage, runtime libs, binary);
  - `app/workspace_toolkit/publisher.py` (new);
  - `package.py` (`PUB` format, MIME aliases);
  - `pipelines.py` (`.pub` entry, `convertible`);
  - `config.py` (`publisher_parser`);
  - `jobs.py`, `worker.py`, `web.py` (convert refused up front);
  - `fonts.py` (run-together Sassoon names → Andika);
  - `static/index.html`, `app.js`;
  - `tests/platform/test_publisher_app.py` (new, 15 tests);
  - `docs/platform.md`, DECISIONS.md, this file.
- Completed:
  - The app image builds and ships the parser.
  - The worker runs the parser under a hard timeout, and "Check file" reports pages, page size, elements, pictures, fonts and warnings.
  - Each parser refusal is given in plain words.
  - Convert is hidden for `.pub` and refused before the upload.
- Checks:
  - Windows: 381 passed, 12 skipped. Linux (the human's Docker host, non-root, full suite): 383 passed, 10 skipped, including the hang test.
  - The app image built on the host; the parser's C++ tests passed 107/107 on the Debian base, and `publisher-parser --version` runs in the final image.
  - In the running image (capped, no network), the real parser refused a plain-text `.pub` and a non-Publisher OLE file as `unsupported_document`. Convert returned 501 `not_convertible`. The container used 48 MiB.
  - Ruff and mypy clean.
- Known failures: none.
- Unresolved:
  - ~~No real `.pub` has been through the app yet.~~ Done after the PR opened: PUB-001 was checked in the app image on the host. It took 0.56 s through the worker, reported 4 pages, and mapped Sassoon to Andika (see #90).
  - Parser warnings are technical, parser-facing text. Worth rewording once real files show which ones staff actually see.
- Decisions: see DECISIONS.md, 2026-09-28 (Publisher).
- Next task: step 2, the renderer (IR → Slides API requests, tested offline).
- Warnings:
  - `pipelines.py` is listed as the DOCX stream's. This change only adds an entry and a `convertible` flag.
  - The test host keeps `/root/wmt-test` and the `wmt-test/app:pub1` image for the next steps.

---

- Agent: Claude Code / QuietHeron (platform)
- Date: 2026-09-28
- Branch: `feat/compress-pictures`, based on main `706a84c`
- Objective: #36 step 3. An opt-in "Make pictures smaller", for image-heavy files that stay over Google's limit once video is out.
- Files changed:
  - `app/workspace_toolkit/pictures.py` (new);
  - `worker.py` (runs it after render when asked; never fatal);
  - `jobs.py` (`compress_pictures` passed through; allowance doubled);
  - `web.py` (`X-Compress-Pictures` honoured on convert only; `pictures_report`; the over-limit warning names the option);
  - `static/index.html`, `app.js`, `style.css` (the checkbox);
  - `pyproject.toml` and both lockfiles (Pillow 12.3.0);
  - `tests/platform/test_pictures.py` (new, 15 tests), `test_pptx_validity.py` (a second LibreOffice check), `test_web.py` (stand-ins accept the new option);
  - `.github/workflows/pptx-validity.yml` (also triggers on `pictures.py`);
  - `docs/platform.md`; this file.
- Completed:
  - **What it does, to the converted copy only:**
    - pictures in plain picture frames (PowerPoint and Word alike) are resized to their drawn size at 220 ppi, allowing for crops;
    - PNG photos become JPEG, with the part renamed and its rels and content types updated.
  - **What it leaves alone:** anything it can't be sure about. See `docs/platform.md` for the list.
- Checks:
  - Platform 368 passed, 10 skipped (main: 353 and 9). The extra skip is the new LibreOffice check, which runs in CI.
  - Ruff clean; mypy reports no issues in 18 files; `pip-audit -r requirements.lock` finds no known vulnerabilities.
  - A test found a real bug before commit: the resize scale took the smaller of the two needs, so a cropped or stretched picture dropped below 220 ppi on one side. Now fixed; the test fails with the old rule.
  - Local LibreOffice 26.8 on the realistic fixture with a 3000x1688 PNG photo swapped in: after stripping and compression the package went from 7.0 MB to 0.1 MB, and the picture became a 1320x743 JPEG (6 in x 220). Both original and result render 2 slides with their text and the picture on slide 1.
- Known failures: none.
- **Found on the way, and fixed.** CI failed three new tests on Linux only.
  - Reproduced on the human's Docker host (a capped container of its own, labelled `wmt-test`).
  - Cause: `test_fonts.py` ran `worker.main()` in the pytest process, which applied the worker's OS limits to the test runner for good. Every later worker then inherited a 768 MiB hard address-space cap, and since #84 a worker asks for 768 MiB plus 2x the file. A process cannot raise a hard limit, so `setrlimit` failed and surfaced as `parse_failed`.
  - Fixes:
    - `worker.limit()` never asks above an inherited hard limit. This was latent in production too: a container started with tight limits would have failed every file.
    - The font test no longer caps the runner.
    - New Linux-only test: a worker under a stricter inherited limit still runs. It fails without the fix.
  - Result on Linux, full suite as a non-root user: 369 passed, 10 skipped.
- Unresolved:
  - No real image-heavy school file has been through this. Worth judging picture quality by eye on the first one.
  - Google's handling of the renamed `.jpeg` parts is not observed live.
  - Pictures inside groups and shape fills are never compressed. That could matter for some decks, but it can't be measured safely.
- Decisions: opt-in, off by default, and only on convert.
- Next task: #36 is complete in design terms; close it once someone has run a real large file end to end.
- Warnings: Pillow is new to the image. Its decompression-bomb limit is set per call (60 MP), in the worker.

---

- Agent: Claude Code / QuietHeron (platform)
- Date: 2026-09-28
- Branch: `feat/strip-video-for-slides`, based on main `1b5efa6`
- Objective: #36 step 2. Take embedded video out of a deck before it goes to Google, so large decks fit Slides' 100 MB conversion limit and upload faster.
- Files changed: `app/workspace_toolkit/pptx.py` (`strip_videos` and helpers, called from `render`; a `video_saved_separately` analysis warning), `google.py` (`videos_removed_warnings`, `conversion.videosRemoved`), `web.py` (import-limit warning judged on the converted file); `tests/platform/test_pptx_video.py` (new, 12 tests), `test_pptx_validity.py` (new, LibreOffice), `test_web.py` (one test); `.github/workflows/pptx-validity.yml` (new); `docs/platform.md`; this file.
- Completed:
  - **What is removed.** A video part goes if every relationship to it is a video or `p14:media` one. Its relationships, its `a:videoFile` / `p14:media` markup (and a `p:ext` / `p:extLst` / `p:childTnLst` left empty), and the `p:video` timing nodes that target its shape are removed too.
  - **What stays.** The picture element and its poster frame, so the slide shows a still image.
  - **How it's edited.** As bytes, like the font rewrite. Each edited part is re-parsed and checked: every picture must survive and no removed id may remain referenced. A part that fails the check keeps its video.
  - **Audio is untouched,** because transition sounds share the same relationships.
  - **Media copies keep their own name,** at the human's request: `<deck> – slide NN – <object name>.ext`. The analysis now records each object's `name` (`cNvPr`). PowerPoint names inserted media after its file, so a copy reads "Volcano eruption.mp4" rather than "video 3". Default names ("Picture 3", "Recorded Sound") fall back to the number. On a media object, the video or sound takes the name, not its poster image.
- Checks:
  - Platform 352 passed, 9 skipped (main: 334 and 8). The extra skip is the LibreOffice check, which runs in CI.
  - Ruff clean; mypy reports no issues in 17 files.
  - A reference-integrity test checks that every `r:*` attribute resolves and every internal target exists after stripping.
  - The import-limit test was confirmed to depend on stripping: without it, the converted deck is exactly the source size.
- Known failures: none locally.
- Unresolved:
  - "Slides does not import embedded video" is from `docs/research.md` and not observed live.
  - No real PowerPoint deck with video has been through this. The fixtures are hand-written in PowerPoint's shape, including the 2007 link-only form.
  - Orphan video parts (with no relationship to them) are not removed.
  - The Drive copy of a video is the only one the conversion makes once the video is stripped; `removed_video_not_saved` says so if it fails.
- Decisions: video is stripped unconditionally, not only for large decks, because Google drops it anyway.
- Next task: #36 step 3 (opt-in picture compression), which needs the human's sign-off and a UI choice.
- Warnings: `docx-validity.yml` says a skipped test fails the job, but its flags only report skips. The new `pptx-validity.yml` enforces it by checking the summary line. The DOCX workflow is the DOCX stream's and was not changed.

---

- Agent: Claude Code / QuietHeron (platform)
- Date: 2026-09-28
- Branch: `feat/no-upload-size-limit`, based on main `b5a116d`
- Objective: #36 step 1. The human wants no file size limit that staff can see: a "25 MB" line on the page made staff assume their files wouldn't convert.
- Files changed: `app/workspace_toolkit/config.py`, `package.py`, `jobs.py`, `worker.py`, `web.py`, `google.py` (`download`), `cli.py`, `server.py` (Hypercorn), `static/app.js`; `pyproject.toml`, `requirements.lock`, `requirements-dev.lock`; `deploy/cloud-run.example.yaml`; `docs/platform.md`; `tests/platform/test_preflight.py`, `test_web.py`.
- Completed:
  - **No upload limit by default.** `MAX_UPLOAD_SIZE` is optional and unset. The page shows no limit and the browser doesn't check size.
  - **Zip-bomb guards scale with the file.** One part may expand to 2x the file and the package to 3x, never below the old 50/200 MiB, which stay as floors.
  - **Time and memory allowances scale with the file:**
    - analysis: 30 s plus 1 s per 4 MiB;
    - job: 240 s plus 1 s per 512 KiB, capped at 3,300 s;
    - worker address space: 768 MiB plus 2x the file.

    A Drive-picked file's job allowance and the sign-in expiry check are applied again once its size is known.
  - **A file over Google's published import limit** (Docs 50 MB; Slides and Sheets 100 MB) gets a `beyond_import_limit` warning. It is not refused.
  - **Uvicorn is replaced by Hypercorn**, which speaks HTTP/2 without TLS (h2c). The deploy template sets the `h2c` port name and a 3,600 s timeout.
- Checks:
  - Platform 334 passed, 8 skipped (main: 324 and 8).
  - Ruff check and format clean; mypy reports no issues in 17 files; Bandit reports no issues; `pip-audit -r requirements.lock` finds no known vulnerabilities; `pip check` is clean for both lockfiles.
  - The real server (Hypercorn) was run locally with synthetic 111 MB and 332 MB decks over h2c (negotiated HTTP/2) and HTTP/1.1. All four uploads returned 200 in 16–59 s, with the import-limit warning. h2c was about a third slower than HTTP/1.1 on this Windows machine; that isn't measured on Linux and wasn't tuned.
- Known failures: none locally. The container build wasn't run here (no Docker on this machine); CI's container job is the check.
- Unresolved:
  - End-to-end HTTP/2 on Cloud Run is configured from Google's documentation and hasn't been observed live.
  - Google's import limits are the published figures and haven't been observed live.
  - The file is still uploaded twice (Check, then Convert). Keeping it between requests needs shared storage across instances.
  - Memory: at about 4x the file per job, two ~250 MB jobs on one 2 GiB instance would not fit. A 1 GB video deck needs about 4 GB.
- Decisions: size limits removed at the human's direction. Safety guards now scale with the file instead of being fixed.
- Next task: #36 step 2 (strip audio and video before Slides import, so large decks fit Google's 100 MB) and the memory setting for large files (4 GiB, or one job per instance).
- Warnings: PRs #72 (Excel) and #82 (branding) touch `web.py`, `jobs.py`, `package.py`, `worker.py` and `app.js`; expect small conflicts. `README.md`'s 25 MiB line describes the frozen Apps Script tool and was left alone.

---

Kept here: the most recent entries only. Older ones are in
`HANDOFF-archive.md` -- git log and merged PR descriptions already carry
that detail in full, so this file no longer needs to. Append your own entry
at the top; when this file holds more than 3, move the oldest into the
archive rather than growing this one further.

- Agent: Claude Code, working the DOCX/platform queue at the human's request
- Date: 2026-09-28 (later still)
- Branch: `feat/drive-picker-upload`, PR #81
- Objective: the human asked whether the tool could accept a file already in Drive, not just a local upload; then separately gave access to the project's real GCP project (`workspace-migration-toolkit`) to verify the result and the long-blocked #53/#54 scope spike live.
- Completed: Add from Drive (Google Picker) implemented and opened as PR #81 -- see that PR/CURRENT.md for the feature itself. Then run live against a real GCP project (Web OAuth client `wmt-local-dev-web`, Picker API key), which found and fixed two real bugs the reasoned design got wrong: a Website-restricted Picker API key breaks Picker (Picker's own requests don't carry this page's referrer -- restrict to the Google Picker API only), and a `drive.file` per-file grant needs `PickerBuilder.setAppId()` with the OAuth client's Cloud project number or a picked file downloads as unavailable even though Picker itself works (new `Settings.picker_app_id`, derived from the client ID's numeric prefix, no new config needed). Also found the CSP needed `style-src 'unsafe-inline'`, not just `script-src`/`frame-src`/`connect-src` -- gapi's picker widget sets inline styles directly on this page. Separately, and the more consequential finding: **`documents.get` and `files.export` (PDF) were confirmed reachable under `drive.file` scope on a Google Doc this app created** -- tested directly against the Docs/Drive APIs with a real access token on a real converted document. This is the exact spike #53's post-import-checks design and #54's post-import-repair design were both blocked on since September. Neither is implemented; this only removes the reason neither could start.
- Checks: 324 passed locally, 8 skipped, **0 failures** -- the 13 "pre-existing" failures this stream has been carrying since September turned out to be this checkout missing `pip install --no-deps -e .` (the editable install), not an unfixable environment issue; installing it for the live test made them all pass. Worth doing in any fresh checkout of this repo. Ruff, format, mypy and Bandit clean. `node --check` on app.js passes.
- Known failures: none.
- Unresolved: PR #81 needs review/merge. #53 and #54 themselves are still unimplemented, now unblocked. Visual fidelity (comparing a converted document's actual rendering to the source) is still unverified -- nobody has done that either, and it's #53's own stated point.
- Decisions: see DECISIONS.md, 2026-09-28 (two entries: the Picker/token-exposure tradeoff, and the live verification results).
- Next task: implement #53 (or #54) now that the spike is answered. Otherwise #36 or Codex's XLSX PR #72 are what's left.
- Warnings: the GCP project and OAuth client used here are real and billable in principle, though nothing beyond free-tier API calls was used. No credentials were committed; the OAuth client secret was read from a downloaded JSON file (never typed in chat) and the short-lived access token used for the two live API calls was pasted by the human from their own signed-in browser, not obtained by this session signing in (the assistant does not complete Google sign-in flows itself, even when asked). **If a fresh local OAuth client or API key is needed again, create a new one** -- don't assume the ones from this session are still valid or that their exact restrictions are correct for a different testing need.

---

- Agent: Claude Code / QuietHeron (platform)
- Date: 2026-09-28
- Branch: `fix/library-folder-race`, based on main `bde062a`
- Objective: #70. Two conversions at once could each create a "Workspace conversions" library folder. Implemented option 1 from the issue.
- Files changed: `app/workspace_toolkit/google.py` (`library()`, new `_libraries()`, `_library_lock()`, `Google.warnings`), `app/workspace_toolkit/web.py` (the convert route adds `google.warnings` to the report), `tests/platform/test_google.py`, `tests/platform/test_web.py`, this file and BACKLOG.md.
- Completed:
  - The search and create in `library()` now run under a lock, one per event loop (so one per process in production), shared by everyone's jobs.
  - After creating a library, the search runs again. If an older library turned up (made by another instance), that one is used, and a `library_duplicated` warning (IGNORED) goes into the report. Nothing is moved or deleted.
  - A failed re-check keeps the folder that was just made, rather than failing the job.
  - The warning is added in `web.py`, so PPTX and DOCX both get it without touching `docs.py` or `pipelines.py`.
- Checks: platform 308 passed, 8 skipped (main `bde062a`: 304 and 8). Ruff check and format clean; mypy reports no issues in 17 files; Bandit reports no issues. The two new behaviours were each checked by breaking them. With the lock swapped for a null context, the concurrency test fails; with the re-check disabled, the other-instance test fails. The unmodified code passes both.
- Known failures: none.
- Unresolved:
  - The re-check depends on Drive's search returning a folder created moments earlier. That hasn't been observed against live Drive; if search lags, a duplicate can still go unreported, as it did before.
  - Only the report returned to the page carries the new warning. The copy the PPTX and DOCX pipelines save to Drive is written before `web.py` sees it. Adding it there means a change inside each pipeline, and `docs.py` belongs to the DOCX stream.
- Decisions: none new; this is the issue's option 1.
- Next task: #70 needs review and the human's merge. #52 has no open items left.
- Warnings: the lock is per process. Cross-instance duplicates are detected, not prevented. Option 2 in #70 (keeping the library id in the session) would narrow that further.

---

- Agent: Claude Code, working the DOCX issue queue at the human's request
- Date: 2026-09-28
- Branch: `feat/docx-orphan-picture-geometry`, PR #77, part of #55's second half. Based on main after #76 merged.
- Objective: extend the orphan-picture placement pass beyond the single paragraph immediately above a table.
- Completed: `place_orphan_pictures` now walks every consecutive paragraph holding nothing but anchored pictures (or nothing at all) directly above a table, not just the last one -- a worksheet often gives each question picture its own paragraph. Stops at the first paragraph carrying real content. `_place_above` takes that paragraph list; the column/row matching itself is unchanged.
- Checks: 294 passed locally, 8 skipped, 13 pre-existing failures (same environment issue, confirmed on unmodified main). Ruff, format, mypy and Bandit clean.
- Known failures: none caused by this work.
- Unresolved: the fully general geometry case (arbitrary anchor position, `tblpPr`/`tblInd`, stated row heights, `picture_placement_uncertain` reporting) is still open on #55 -- most real worksheets lack the explicit positioning or row heights needed to compute a cell rectangle without guessing.
- Decisions: none new.
- Next task: #53/#54 still need a live Google test tenant to unblock. #36 (25MB upload limit) turned out to be a much larger platform/infra item (chunked uploads, object storage, background jobs, live Google limit verification) than its issue text suggests -- see the note added to the issue before picking it up expecting a quick fix.
- Warnings: same as always -- confirm any `test_docx.py`/`test_preflight.py`/`test_web.py` failure also happens on unmodified `main` before treating it as caused by your change.

---

- Agent: Claude Code, working the DOCX issue queue at the human's request
- Date: 2026-09-28 (later same day)
- Branch: `fix/docx-header-footer-manifest`, PR #76, split out of #52 (BACKLOG item 12). Based on main after #71/#74/#73 merged.
- Objective: the DOCX finding Claude 2 flagged back on #52 -- `docx.parse` counts anchors in `document.xml` only, while `render` also transforms headers and footers, so the preflight report can under-count.
- Completed: `parse()` now scans every header/footer part too, via a shared `_element_pairs` helper factored out of the body loop so both paths build identical element shapes. They can't be attributed to a numbered page (a header/footer's page range isn't computed by this model), so they land in a new `headerFooterElements` list naming their source part. `analysis_report()` -- the actual reviewer-facing summary -- now folds those into its element counts and warnings too, tagged with the part instead of a page index.
- Checks: 290 passed locally, 8 skipped, 13 pre-existing failures (confirmed present on unmodified main -- a subprocess-parser environment issue in this checkout, not this change; later traced to a missing editable install, not the checkout itself -- see HANDOFF.md's 2026-09-28 "later still" entry). Ruff, format, mypy and Bandit clean.
- Known failures: none caused by this work.
- Unresolved: #53 and #54 are both explicitly design-only and blocked on the live OAuth scope spike in #53 (no GCP access in this environment, so neither can responsibly be built yet). #55's second half (geometry-based orphan-picture placement) is still open, left as a larger follow-up per the previous handoff entry.
- Decisions: none new.
- Next task: #53/#54 need someone with a live Google test tenant to unblock the scope spike first. Until then, #55's second half or #36 (25MB upload limit) are the remaining unblocked DOCX/platform work.
- Warnings: same as before -- don't assume a `test_docx.py`/`test_preflight.py`/`test_web.py` failure here is real without checking it also fails on unmodified `main` first.

---

- Agent: Claude Code / QuietHeron, standing in on DOCX at the human's request
- Date: 2026-09-28
- Branch: `fix/docx-blank-lines-follow-up`, based on main `e81d77e`
- Objective: SilverDog's non-blocking review notes on #56.
- Files changed: `app/workspace_toolkit/docs.py` (comments and constant placement only; no behaviour change), `tests/platform/test_docx_blank_lines.py` (one new test), this file.
- Completed:
  - `empty_paragraphs` now says the set is keyed on element identity, so it holds only while passes move paragraphs rather than copy them.
  - A new test pins that an author's blank line inside a converted text box survives the move into its cell.
  - `FALLBACK` and `WORD_BREAKS` now sit above `source_text`.
  - The explicit-stack walk and its `None` end-of-paragraph marker are explained.
- Checks: platform 296 passed, 8 skipped (main: 295 and 8). Ruff check and format clean; mypy reports no issues in 17 files; Bandit reports no issues. The new test was confirmed to fail when `transform` records *copies* of the empty paragraphs instead of the elements themselves (1 failed), then passes on the real code.
- Known failures: none.
- Unresolved: none from the review. The cell-seam double height SilverDog found is theirs and was addressed in #60.
- Decisions: none.
- Next task: #70 (library folder race) if the platform owner agrees to option 1; otherwise the queue in BACKLOG.md.
- Warnings: `docs.py` is the DOCX stream's. This is a comment-and-test change made at the human's request.

---

- Agent: Claude Code / QuietHeron (Publisher and platform)
- Date: 2026-09-28
- Branch: `fix/low-severity-audit-52`, based on main `9f58568`
- Objective: triage issue #52's ten low-severity findings against today's main, fix the trivial ones, and hand off the rest.
- Files changed: `app/workspace_toolkit/jobs.py`, `web.py`, `pptx.py`, `static/app.js`; `native/pub-parser/src/main.cpp`, `src/collector.cpp`; `packages/document-model/validation.py`; `tests/platform/test_preflight.py`, `test_web.py`; `tests/publisher/test_cli.py`, `test_schema.py`; coordination files.
- Completed. Seven were fixed:
  - Preflight lets `CancelledError` through after killing the worker, so a job timeout reports as `job_timeout`, not "took too long to analyse".
  - `/api/convert` refuses a Google sign-in with less than `job_timeout` left (`session_expiring`, 401). `/api/analyse` is unaffected.
  - PPTX group children get slide-space bounds through each group's `chOff`/`chExt`, composed through nested groups.
  - `app.js` shows its own message when a reply isn't JSON.
  - `basename()` splits on `\` as well as `/`.
  - `classifyLayer` scans from the layer's own index, so each close costs its own contents, not the document.
  - `validate_bundle` checks each payload's SHA-256.

  Three were not fixed:
  - The library-folder race is filed as #70: no one-line fix works across instances, and cleanup would mean writing to Drive.
  - DOCX analysis ignoring headers and footers is still current in `docx.parse`. It was flagged to SilverDog on #52 and not touched.
  - The PR #39 `mimetypes` item is not applicable: #39 merged with an explicit `EXTENSIONS` table.
- Checks: platform 295 passed, 8 skipped (main: 291 and 8). Publisher unittest: 59 run, 35 skipped (main: 56 run, 34 skipped). The new CLI test needs the native binary, so it skips here. Every new Python test was run against the unfixed code and fails there (7 of 7 platform and validator tests; the CLI test can't run locally). Ruff check and format are clean over `app`, `tests/platform`, `tests/publisher` and `packages/document-model`. mypy reports no issues in 17 files. Bandit is clean. `node --check` on app.js passes, and `request()` was exercised against 413/400 plain-text, 422 JSON, and 200 JSON and non-JSON replies.
- Known failures: none locally. **The C++ changes were not compiled here** (no toolchain on this machine). CI's native job and container build are the evidence.
- Unresolved:
  - The `classifyLayer` change has no timing test. Its correctness rests on the existing classification tests, and its speed on the reasoning in the comment.
  - A rotated or flipped PPTX group is still mapped as if unrotated, which is consistent with how each shape's own bounds are reported.
- Decisions: none new.
- Next task: the #56 follow-up (SilverDog's non-blocking notes), then #70 if the platform owner agrees to option 1.
- Warnings: the DOCX header/footer finding is SilverDog's, in `docx.py`. Don't fix it from this stream.

---

- Agent: Claude Code, working the DOCX issue queue at the human's request
- Date: 2026-09-28
- Branches: `fix/docx-font-and-section-resolution` (PR #71, fixes #49), `feat/docx-cantsplit-picture-rows` (PR #74, part of #55). Both based on main `9f58568` (after PR #69 merged).
- Objective: work the DOCX-owned issues left in CURRENT.md/BACKLOG.md after #69 merged.
- Completed: #44 closed with no code change -- checked against main and found already fixed by PR #67 (`mc:Ignorable` pruning, cell-ending-in-table) and the earlier #42 blank-lines work (empty header/footer); verified with the issue's own named regression tests before closing. #49: `_slot_fonts` now lets a `*Theme` w:rFonts attribute win over a stale literal one (ECMA-376 SS17.3.2.26 says the literal must be ignored, not just deprioritised); `theme_fonts` now also resolves `majorAscii`/`minorAscii`. `page_sizes`/`section_index` now share one `_section_breaks` walk that descends into `w:sdt/w:sdtContent` and never into `w:sectPrChange`, matching how `docs.py:printable_width` already read sections. #55 (first half only): `protect_picture_rows` adds `w:cantSplit` to a row that gained a picture from #34, skipped when the picture is already taller than the printable page; new `printable_height` alongside `printable_width`, sharing a new `_final_section` helper.
- Checks: both branches pass the full platform suite locally (285 passed, 8 skipped, 12 pre-existing failures reproducible on main with no changes -- a subprocess-parser environment issue in this checkout, unrelated). Ruff, format, mypy and bandit clean on both.
- Known failures: none caused by this work. The 12 pre-existing `test_docx.py`/`test_preflight.py`/`test_web.py` failures ("The file could not be analysed") are an environment issue in this checkout (a subprocess-based parser not finding something it needs), confirmed present on `main` before any of these changes -- not investigated further, out of scope for DOCX-owned issues.
- Unresolved: #55's second half (geometry-based assignment of a picture anchored outside its table, `picture_placement_uncertain` reporting) is a larger follow-up, left open and commented on the issue. #53 and #54 are untouched, both left for whoever's next.
- Decisions: none new.
- Next task: #54 (post-import blank-page repair) or #53 (post-import Docs API/PDF read-back, still blocked on the live OAuth scope spike) are what's left DOCX-owned. Review PRs #71 and #74 before merging (no independent DOCX reviewer per CURRENT.md -- worth flagging to whoever picks this up next).
- Warnings: do not assume a `test_docx.py` failure here is real without first checking it also fails on unmodified `main` -- the subprocess-parser environment issue produces the same 10-12 failures regardless of what's changed in this checkout.

---

- Agent: Claude Code / QuietHeron, working the issue queue at the human's request
- Date: 2026-09-23
- Branches: `fix/xml-element-limit` (#59, fixes #46), `fix/dangling-relationships` (#61, fixes #47, stacked on #59), `fix/pptx-font-rewrite-scope` (this branch, fixes #50). All based on main `6ae8dee`.
- Objective: the platform issues from the audit that don't touch the DOCX renderer, where SilverDog has #57 open.
- Completed: #46: XML elements counted during parsing, limit a setting (500,000), message names the limit. #47: a relationship to an absent part is reported, not fatal (a missing slide still is); resolution is case-insensitive. #50: the PPTX font rewrite touches only `<a:latin>` start tags, skips the symbol charset, and drops the stale PANOSE, pitch and charset. Closed the legacy Apps Script issues #1–#4 as not planned, at the human's request.
- Checks: each branch passes the platform suite locally (259 / 262 / 261 passed, 8 skipped); ruff, format, mypy and bandit clean.
- Known failures: none.
- Unresolved: PPTX still applies MEDIUM-confidence candidates automatically where DOCX applies HIGH only. That's the shared font service owner's decision (#27, `docs/publisher-font-audit.md`) and is not changed here.
- Decisions: none new.
- Next task: merge #59 before #61. DOCX issues #44, #48 and #49 are left for SilverDog. #36, #51, #52, #53, #54 and #55 remain.
- Warnings: agent-mail is still unavailable to this session (no registration token), so issues were claimed by GitHub comment instead.

---

- Agent: Claude Code / QuietHeron, standing in on DOCX at the human's request
- Date: 2026-09-23
- Branch: `fix/docx-blank-lines-and-text-check`, based on main `5510749`
- Objective: fix #42 (the empty-paragraph pass deleted every blank line, page-break paragraph and empty header) and #43 (the post-import text check reported missing text on most real documents).
- Files changed: `app/workspace_toolkit/docs.py` (`transform`, `remove_empty_paragraphs`, `source_text`), `tests/platform/test_docx_blank_lines.py` (new, 11 tests), coordination files.
- Completed: `transform` records which paragraphs were already empty before any pass, and `remove_empty_paragraphs` removes only paragraphs a pass emptied (for example by removing ink), never the last paragraph of a cell, header, footer or text box. `source_text` joins runs within a paragraph with nothing, separates paragraphs, tabs and breaks, skips `mc:Fallback` and `w:vanish` runs, and still treats a skipped field result as a word boundary.
- Checks: 241 platform tests pass, 8 skip (LibreOffice validity tests, as before); ruff, format, mypy and bandit clean.
- Known failures: none.
- Unresolved: hidden text applied through a character style is not resolved. Nothing here was run against live Google. The blank-page behaviour of kept separator paragraphs after import is #54's subject, not fixed here.
- Decisions: none new. The emptiness rule itself is unchanged; only which paragraphs it may act on.
- Next task: DOCX review by someone other than the author (CURRENT.md notes DOCX has no independent reviewer), then #44/#45.
- Warnings: agent-mail file reservation was not taken, because this session lost its agent-mail registration token.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-23
- Branch: `test/publisher-breadth`, based on main `135f744`
- Objective: parser breadth for the constructs PUB-001 lacks, built on what libmspub 0.1.4 actually emits rather than on assumed callbacks.
- Files changed: `native/pub-parser/src/collector.{h,cpp}`, `src/model.h`, `tests/test_libmspub_shapes.cpp` (new), `tests/test_collector.cpp` and `tests/test_text.cpp` (labels only), `CMakeLists.txt`, `packages/document-model/schema.json` (one description), `docs/publisher-parser.md`, coordination files.
- Completed: read libmspub-0.1.4's source and found it never calls `openGroup`, `startMasterPage`, the list callbacks, `openLink` or `insertField`; emits groups as layers; folds rotation and flips of everything but text into outlines; paints master content into every page; and calls `drawGraphicObject` only for BorderArt. The parser now classifies each layer at close (probable authored group, multi-pass wrapper, or clip wrapper), recovers rotation from rotated rectangular outlines instead of reading rotated pictures as masks, flags mirrored outlines, rotated fills and border-art tiles, and treats a bitmap-filled `drawRectangle` as rectangular (it was classed as a mask). 13 new tests; the unreachable ones are labelled.
- Checks: 105/105 C++ tests pass in CI (native job and container build); Python lint green. Not compiled locally: this machine has no C++ toolchain.
- Known failures: none in CI.
- Unresolved: **PUB-001 acceptance must be re-run locally.** Its test asserts its one layer is a wrapper; under the new rule it most likely still is, but that is unverified. If it reclassifies, record it, do not edit `expected.json` to match. Nothing here is verified against a real grouped, rotated, flipped, cropped or border-art `.pub`.
- Decisions: "a layer is never a group" superseded. See DECISIONS.md, 2026-09-23.
- Next task: the renderer-readiness gap report (now largely this table: groups inferred, master content duplicated per page, crops unapplied, border art as many images, lists/links unrecoverable), then the font audit. Stop before any Slides renderer code (PROJECT.md section 38).
- Warnings: the grouping rule is a heuristic from library source. Conservative by design: a false negative loses grouping, never content.

---

- Agent: Codex / SilentMountain
- Date: 2026-09-23
- Branch: `feat/shared-font-substitution`, based on main `68f9eab`
- Objective: create one reported font-substitution policy for PPTX, DOCX and PUB,
  with an education-focused mapping and PPTX application path.
- Changed files: shared fonts module; PPTX worker and Google upload path; platform
  tests; `docs/font-compatibility.md`; coordination files.
- Work completed: central AVAILABLE/SUBSTITUTED/UNKNOWN catalogue; exact Office
  metric alternatives; education/handwriting candidates; cautious accessibility
  recommendations; PPTX run and theme analysis; credential-free package rewrite;
  converted-package upload; structured occurrence reporting.
- Checks: 155 platform tests passed, 6 skipped; Ruff and formatting clean; mypy
  clean; 19 legacy Node regressions passed. A focused Google test proves the
  rewritten PPTX, rather than the source, is uploaded.
- Known failures: none in offline checks.
- Unresolved: Google Workspace font availability and visual fidelity need live
  validation; DOCX and Publisher integrations are assigned but not in this branch.
- Decisions: see 2026-09-23 font decision in `DECISIONS.md`.
- Next task: review and merge this branch, then let DOCX and Publisher consume
  the shared API and validate representative education resources.
- Warnings: Google Fonts catalogue membership is not a live Workspace guarantee.
  Do not auto-apply mappings marked `manualReview`; do not add font binaries.

---

- Agent: Claude Code
- Date: 2026-09-22
- Branch: `feat/docx-parser-renderer`, branched from `feat/platform-pptx-preflight` (PR #8). Must land after it.
- Objective: port the DOCX conversion knowledge onto the platform as a parser and Docs renderer per PROJECT.md section 4, then wire it through the web, job and Drive paths so a .docx converts end to end.
- Files changed: `app/workspace_toolkit/docx.py` and `docs.py` (new), `pipelines.py` (new registry), `package.py` (parameterised by format), `jobs.py`, `worker.py`, `web.py`, `google.py`, `static/app.js`, `static/index.html`, `tests/platform/test_docx.py` (new), README, docs/research.md, coordination files.
- Completed: legacy VML-only pictures rebuilt as inline DrawingML; headers and footers given the same structural passes as the body; anchor classification (text box, picture, ink, unsupported) with an explicit registry for groups, canvases, charts, chartex and SmartArt; intermediate model with bounds in points, per-section pages, fonts, compatibility and warnings; transform passes (mc:Fallback stripping, ink removal, background removal, anchor rewriting, conservative empty-paragraph removal); floating-table positioning from real anchor coordinates; backing pictures kept and pushed behind the text; package rewriting that preserves every other part byte-for-byte.
- Checks: 78 Python tests pass (39 existing + 39 new). Ruff check/format, mypy and Bandit clean; app.js syntax checked. Codex's PPTX path verified unaffected. Smoke-tested offline against four real Word worksheets: parser and renderer agree exactly on every one, producing 6/10/4/10 positioned tables with coordinates matching the source anchors. One document's 4 legacy VML-only pictures convert and no <w:pict> remains; its header and footer are now processed as story parts.
- Known failures: none in local checks.
- Unresolved: no real DOCX has been through a live Google conversion — every Google interaction is covered by a test double only. Backing-picture/behind-text handling is not exercised by any real sample (see DECISIONS). Google's z-ordering of a floating table over a behind-text picture is reasoned from Docs' own "Behind text" support, not observed.
- Decisions: see DECISIONS.md — DOCX supersedes "preserve src/"; rendering rewrites the package rather than calling the Docs API; Google honours w:tblpPr (verified); stdlib ElementTree over lxml; Package parameterised by format.
- Next task: wire DOCX into the web/job/Drive path so a file converts end to end, then run a real worksheet through it and compare against the Apps Script output, which is the current behavioural baseline.
- Warnings: do not prune `feat/docx-floating-tables` — it is the reference implementation for this port. Schema order is load-bearing in two places: CT_TblPrBase requires tblpPr and tblOverlap before tblW, and CT_Anchor requires any wrap element before wp:docPr. Getting either wrong makes Word reject the file. Do not add real school documents to Git.

---

- Agent: Codex
- Date: 2026-09-22
- Branch: `feat/platform-pptx-preflight`
- Base: `origin/main` at `a145127`
- Objective: add the shared application foundation and first PPTX preflight/native-import workflow while preserving the Apps Script DOCX fixer.
- Files changed: coordination files; Python application under `app/`; platform tests; Docker/Cloud Run/CI configuration; dependency locks; `PROJECT.md`; `docs/platform.md`; `.gitignore`.
- Completed: bounded PPTX package inspection; text/font/asset/relationship/risk manifest; private extraction of embedded assets; Google OAuth state+PKCE flow; `drive.file` native import; private recovered-asset uploads; Slides count/size/text and image/table/chart count read-back checks; reports; temporary job cleanup; offline CLI; container and CI definitions.
- Checks: 48 Python tests and all 19 DOCX Node regression tests passed. Ruff, formatting, mypy, Bandit, pip-audit, secret scan and JavaScript syntax passed locally. GitHub CI previously passed its Linux container build/smoke test and will rerun for this update. Offline preflight passed against files generated by installed Microsoft PowerPoint: a two-slide 720 x 540 pt deck with 2 text boxes, 1 shape and 1 table; and a one-slide media deck with an image, WAV audio and editable caption. The media package yielded two PNG assets (the image and PowerPoint's audio preview) plus one WAV asset, with the audio timing reported as intentionally ignored. Validation artifacts remain outside Git.
- Known failures: none in local checks.
- Unresolved: no live OAuth/Google conversion; no real PPTX regression fixture; no visual fidelity check; no automatic repair/media reinsertion; no durable queue/idempotency for interrupted Google writes.
- Decisions: FastAPI stays separate from Apps Script; native Drive import renders PPTX; preflight provides evidence and warnings; user OAuth uses `drive.file`; documents and tokens are not stored centrally. See `DECISIONS.md`.
- Next task: continue deterministic parser and API-boundary fixtures. Create GCP test configuration only after the local codebase is ready.
- Warnings: do not edit this branch/worktree concurrently. Do not add credentials or real school documents to Git. A candidate `NATIVE` status is not verified compatibility. Google writes can leave private partial outputs after uncertain failures.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-text-wrap`, based on main `d44e17c` (#96 merged)
- Objective: keep text clear of pictures it wrapped around in Publisher. Slides has no text wrap (the human chose option 1: paragraph indents).
- Files changed:
  - `publisher_wrap.py` (new);
  - `publisher_slides.py` (`in_front_of`, `text_requests(extra=)`, `_indent`, notes);
  - `tests/platform/test_publisher_wrap.py` (new, 6);
  - `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - Paragraphs level with a picture in front are indented on its side, with an author's own indent kept.
  - The indents and the text fitting are repeated until stable.
  - A picture only counts if text is level with it (fixes a false note on page 4).
  - **Verified live on PUB-001:** pages 2 and 3 have no text under a picture. They drop to 11 pt to fit.
- Checks:
  - Linux (host): platform and parser suites, with the binary and PUB-001, 544 passed.
  - Ruff and mypy clean.
- Known failures: none.
- Unresolved:
  - The author's mid-sentence line breaks (page 3) now leave single words on a line more often. Joining those "soft" breaks is a possible follow-up, awaiting the human's call.
  - The whole paragraph moves: the page 2 heading "blending" wraps because it's level with the frog.
- Decisions: DECISIONS.md, 2026-09-29 (wrap with indents).
- Next task: merge on approval.
- Warnings: CT 203's `/root/wmt-test/live` holds the OAuth client secret, the Picker key and a picture token (expires 14:01 UTC). The container `wmt-test-live` runs `wmt-test/app:pub7`. Remove them when live testing ends.

---

- Agent: Claude Code / QuietHeron (Publisher)
- Date: 2026-09-29
- Branch: `feat/publisher-wordart`, based on main `58d1915` (#97 merged)
- Objective: recover WordArt. PUB-001's title "Early Reading at St.Vincent's" came through as two purple lines, as the human's screenshot from Publisher showed.
- Files changed:
  - `publisher_wordart.py` (new: read the WordArt properties, match to the outline layer, report unplaced);
  - `publisher_slides.py` (`_wordart`, `wordart_size`, outlines left out, the grouping pass skips WordArt);
  - `publisher_art.py` (`Prepared.wordart`) and `publisher.py` (reads it in the worker);
  - `tests/platform/test_publisher_wordart.py` (new, 4);
  - `docs/publisher-renderer.md`, DECISIONS.md, this file.
- Completed:
  - On PUB-001 the title is a text box: "Early Reading" / "at St.Vincent's", Andika bold 31.5 pt, #8064a2, centred, where the WordArt was. No purple lines.
  - The human's Publisher screenshots of all four pages also confirmed all five crops.
- Checks:
  - Linux (host): platform and parser suites with the binary and PUB-001, 548 passed.
  - Ruff and mypy clean.
  - Not yet seen in Google: the picture token expired at 14:01 UTC.
- Known failures: none.
- Unresolved:
  - **Lists:** Publisher numbers PUB-001's table items and "Books to take home" (1., 2., 3.). libmspub never passes lists on, so the numbers are lost.
  - **Table borders:** the original table has black borders, so the no-borders default (#95) is wrong for PUB-001. Both are probably in the Contents stream; that needs investigating.
  - **Two sessions worked in this checkout at once.** The other session's uncommitted "join mid-sentence breaks" work is a local WIP commit, `7bf1f6c` on `feat/publisher-join-breaks`, awaiting the human's decision on joining breaks.
- Decisions: DECISIONS.md, 2026-09-29 (WordArt).
- Next task: a live run with a fresh token to see the title in Google; then lists and table borders.
- Warnings: CT 203's `/root/wmt-test/live` holds the OAuth client secret, the Picker key and an expired picture token. The container `wmt-test-live` and this machine's SSH tunnel on port 8080 are still up. The image `wmt-test/app:pub8` has this branch.

---

- Agent: Codex (XLSX)
- Date: 2026-09-29
- Branch: `codex/xlsx-live-followups`, based on main `77e08cb`; PR #94
- Objective: Finish the XLSX follow-ups left after #72 and verify native Google Sheets import live.
- Files changed: `xlsx.py`, `jobs.py`, `tests/platform/test_xlsx.py`, `tests/platform/test_xlsx_issue51.py`, `docs/xlsx-migration.md`, and coordination files.
- Completed: cell-limit checks use observed cell extent and separately report stale declared extents; sheet indexes are zero-based; the uncalled stale-workspace sweeper and test are removed; a generated five-sheet workbook converted through real Drive and Sheets APIs, with five sheets confirmed by read-back.
- Checks: 469 passed, 14 skipped before the final main reconciliation; Ruff check and format clean; mypy clean for 29 source files; Bandit and secret scan clean. Live report: 5 sheets, 227 populated cells, 47 formulas, 0 formula errors, native spreadsheet created and structurally verified.
- Known failures: none.
- Unresolved: formula results, charts, formatting, validation and protection still need human visual comparison in the imported Google Sheet. One synthetic live import does not establish broad fidelity.
- Decisions: DECISIONS.md, 2026-09-29 (XLSX extent/index/cleanup and live native import).
- Next task: visually compare the generated workbook against its Expected results sheet, then add targeted regression work only for observed fidelity losses.
- Warnings: the downloaded conversion report contains private Drive file and folder IDs and must not be committed. No school document or OAuth token is in this branch.

---

- Agent: Claude Code (Claude 2, DOCX/platform/parser)
- Date: 2026-09-30
- Branch: `docs/handoff-readback`, based on main `82213d0`. All my PRs are merged: #167 (#55), #169 (#168), #171 (#53), #172 (#54).
- Objective: the last audit and backlog issues in my split with Claude 1: #55, #168, #53, #54.
- Files changed (across those PRs): `docs.py` (`_place_above` containment and `_table_start`; `saved_page_count`, `topLevelTables`/`sourcePages` in `render`; `convert` calls the read-back and, when the setting is on, the repair); `readback.py` (new: `document_facts`, `findings`, `read_back`, `separators`, `repair_requests`, `repair_blank_pages`); `pdf_pages.py` (new: a bounded page-count and blank-page reader); `google.py` (new methods only: `document`, `export_pdf`, `batch_update`, and `PDF_EXPORT_LIMIT`); `config.py` (`docx_repair_blank_pages`, env `WMT_DOCX_REPAIR_BLANK_PAGES`); `pipelines.py` (Word `needs_settings`); `docs/platform.md`; DECISIONS (#53, #54); tests `test_docx_straddling.py`, `test_docx_table_position.py`, `test_docx_readback.py`, `test_docx_blank_page_repair.py`.
- Completed:
  - #55: a picture above a table moves only if it fits wholly in one column; straddlers leave their stack and are counted as uncertain once across both passes.
  - #168: those columns are placed where the table says (`tblInd`, `jc`, `tblpPr`); an inexact position leaves and reports the pictures.
  - #53: after a Word import, `documents.get` and a PDF export give `readBack` in the saved report only: floating pictures, lost tables, page-break-only paragraphs, a changed page count, probably-blank pages. Counts and page numbers, never text; a failed read is recorded, never a failed conversion.
  - #54: optional repair, off by default. When on and blank pages were found, one `batchUpdate` guarded by `requiredRevisionId` sets empty separator paragraphs to 1 pt with no keep-together or spacing, then recounts pages. Reported under `readBack.repair`.
  - Every new test failed on the code below it in CI first; each PR names its red run.
- Checks: 658 platform tests pass on main (Claude 1's count after #172); Ruff, mypy and the secret scan clean.
- Known failures: none.
- Unresolved, all for the live test on the test host:
  - #53 has only met a fake Google. Check that a real conversion's `readBack.checked` includes `pdf` with a page count. If it says `"unavailable": {"pdf": "unreadable"}`, the small reader can't open Google's PDFs; `pypdf` is the fallback.
  - Whether "probably blank" is useful or noisy on real worksheets.
  - #54 stays off until `documents.batchUpdate` under `drive.file` is shown to work; then try it on a worksheet with blank pages and compare `pagesBefore`/`pagesAfter`.
  - `tblInd` is read to the table's leading edge (ECMA-376); Word's pre-2013 layouts differ by a cell margin, not modelled.
- Decisions: DECISIONS 2026-09-30 for #53 (report only; own PDF reader; not verified live) and #54 (optional, off by default).
- Next task: none claimed. The only open issue is #5 (a standing request for real files).
- Warnings: the scratchpad venv's `.pth` points at `wmt-docx-fixes/app`, and the worker subprocess gets a fixed environment without `PYTHONPATH`, so tests run from another checkout convert with this checkout's code. Run `scripts/check_secrets.py` before pushing: `detect-secrets` flags a variable named `SECRET` even in a test.

---

- Agent: Claude Code (Claude 1, platform/Publisher)
- Date: 2026-10-01
- Branch: `docs/handoff-live-test`, based on main `85c51df`. All my PRs are merged: #175, #176, #177, #180, #181, #182 (#178), #183 (#179).
- Objective: run the live test (#174) against real Google, fix what it found, and convert a real resource bank in bulk for the owner.
- Files changed:
  - #175: `static/app.js` (`openPicker`: My Drive tab at `root`, Shared drives tab, titled). New `tests/platform/picker_views_harness.js` and `test_picker_views.py`.
  - #176: `pptx.py` (a theme's `<a:font script=…>` standby fonts are not deck fonts); `fonts.py` (DM Serif Display); `test_preflight.py`.
  - #177: `google.py` (`Google.size`; `supportsAllDrives` on size and download); `web.py` (`allow_for`: the time allowed is set from Drive's size before the download); `test_web.py`, `test_google.py`.
  - #180: `pictures.py` (`_group_scale`: grouped pictures measured through `ext/chExt` of every enclosing group); `test_pictures.py`.
  - #181: `fonts.py` (NTR, Poppins; `_font_list` reads "Arial,Sans-Serif" as its first family, `SUBSTITUTED` at high confidence); `test_fonts.py`.
  - #182: `publisher_slides.py` (`font_notes`: `font-substituted`, `font-missing`, `font-symbol-missing`); `test_publisher_slides.py`.
  - #183: `docx.py` (report `pages` is Word's saved count, or null, plus `sections`; `saved_page_count` moved here from `docs.py`); `test_docx_readback.py`.
- Completed:
  - Live test, results on #174. Sections 0–6 passed on real Google. The PDF read-back works on Google's real PDFs, and its page count matched (14 = 14). Google refuses a 146 MB deck, and #170's message names the 100 MB limit. With "Make pictures smaller", the same deck goes as 1.1 MB and converts.
  - Section 7 (blank-page repair) was not run: no Word file came out with blank pages. The repair stays off.
  - Bulk conversion of a real resource bank: 627 Office files converted and 10,229 other files copied, into a mirrored tree in the owner's My Drive. 0 failed. It ran as a one-off script on the test host, not in the repo, under a temporary read-only Drive sign-in, now revoked and deleted. Bulk work is internal only (owner, 2026-10-01): staff convert their own Drive files.
  - The local check over all 627 files (worker, no Google): no crashes, nothing refused.
- Checks: 682 platform tests pass on main after #183. Ruff, format and the secret scan are clean. Every fix failed on main first, as each PR shows.
- Known failures: none.
- Unresolved:
  - The picker's look: Google draws its own dialog, in the 2015 style, even with the plainest `DocsView`. The owner has seen the modern "Select files" picker; it isn't yet known whether that was this app in their Chrome or Google's own apps. If it was this app, test in Chrome which `DocsView` options keep the new look.
  - No deck with an embedded video has been converted live (#174, section 2).
  - "Make pictures smaller" still leaves CMYK JPEGs alone (`colour`). One 128 MB deck held three; it fitted only because a grouped RGB photo shrank.
  - "System Font Regular" and `system-ui` stay `UNKNOWN`: they're system-font placeholders, not fonts.
- Decisions: none new in DECISIONS.md. Bulk conversion is internal only, per the owner, and is noted here rather than as a product decision.
- Next task: none claimed. The only open issues are #5 and #174 (checklist results posted, video item outstanding).
- Warnings:
  - The test host runs `wmt-test-live` from `wmt-test/app:main`. The owner has its address; it isn't recorded here, as the repository is public. Its picture token expires hourly; renew with `gcloud auth print-access-token --impersonate-service-account=wmt-pictures@…` piped into `live/app.env`, then run `live/start.sh`.
  - `/root/wmt-test/bulk` keeps the bulk script, its log, listing and state: file and folder names only, no credentials.
  - Drive for Desktop (`G:`) refuses bursts of reads of online-only files with `FileNotFoundError`. Copy the files out first, with retries.
  - In Git Bash, a Python heredoc still loses backslashes (`'\n'` becomes `n`). Use the Edit tool.

---

- Agent: Claude Code (Claude 1, platform/Publisher)
- Date: 2026-10-01
- Branch: `docs/handoff-macros`, based on main `29907e9`. All my PRs are merged: #185, #186, #187, #189.
- Objective: a real nursery workbook whose formulas broke in Google, and its macros. The owner asked for macro workbooks to convert, with the macros working in Google.
- Files changed:
  - #185: `sheets.py` (after import, `batchUpdate` sets locale `en_GB` and the person's time zone from `X-Time-Zone`, else Europe/London); `xlsx.py` (text-date note); `static/app.js` ("Not converted" row for a report with nothing to open; plain words for "Failed to fetch"); `web.py`, `pipelines.py` (`needs_time_zone`). Tests `test_sheets_locale.py`, `test_page_results.py`, `results_harness.js`.
  - #186: new `vba.py` (bounded MS-CFB reader, MS-OVBA decompression, module sources); new `apps_script.py` (rule-based translator for recorded macros: select, autofill, values, formulas, copy/paste, insert/delete rows/columns/cells, font, fill, MsgBox; anything else is copied as a comment and counted); new `macros.py` (`macro_free` rewrites `.xlsm` as `.xlsx`, as Drive imports no `.xlsm`; `prepare` writes `result/macros/`); `xlsx.py`, `sheets.py` (uploads `converted.xlsx`; saves "Macros – original Excel VBA.txt" and "Macros for Google Sheets (Apps Script).txt" in the folder). Test `test_vba_macros.py`.
  - #187: `auth.py` (optional `script.projects` scope; session `scripts`); new `script_projects.py` (`attach`: a bound project on the Sheet, manifest with `spreadsheets.currentonly`, `script.container.ui` and `sheets.macros`, so the macros show under Extensions → Macros); `sheets.py` (`add_macros`, `macro_notice`: `report["notice"]`, the one note shown on screen); `static/app.js`, `style.css` (the notice under the row). Test `test_script_projects.py`.
  - #189: new `buttons.py` (each worksheet shape's sheet, anchor, label and assigned macro; `link`: the assigned macro, or the only macro when the label begins with its name in whole words); `apps_script.py` (`_linker`: `onOpen` sets `Drawing.setOnAction`, leaving linked drawings alone); `macros.py` (`button_notes`: `macro_buttons_linked`, `macro_buttons_not_linked`); `sheets.py` (notice adds "Its button works too."). Test `test_macro_buttons.py`.
- Completed:
  - Live, on the owner's real workbook (#189 too: its button runs its macro): it converts in one step, no `#VALUE!` left (dates typed as text now read as UK dates), the macro attached and runs from Extensions → Macros, the notice shows. The owner confirmed ("works like a charm").
  - Apps Script API enabled on the Google Cloud project. Each person must also turn it on at script.google.com/home/usersettings; without it the report says `macros_not_attached` (`setting_off`) and the script stays as a text file in the folder.
- Checks: 772 platform tests pass on main after #189; Ruff, mypy and the secret scan clean. Test container runs the #189 code (same as main `29907e9`).
- Known failures: none.
- Unresolved:
  - Macro buttons (#189) work live: the owner's "Repair Columns" button runs `Repair`. But not on the very first open of the new Sheet; it did after the owner opened it again. Likely the Sheet opened before the script was attached. If it recurs, the notice should say to reload once, or a one-off "Turn on buttons" macro could link them with full authorisation.
  - Only recorded-style macros translate. Hand-written VBA (loops, variables, UserForms, events) is kept as comments and reported as `macros_partly_translated` / `macros_not_translated`.
  - The new scope means everyone already signed in sees a consent screen again on next sign-in.
- Decisions: DECISIONS 2026-10-01: macro workbooks convert (supersedes 2026-09-28); macros attached when allowed; one note on screen for macros; buttons run their macros.
- Next task: none claimed.
- Warnings:
  - Copies of the owner's nursery workbook (children's details) are in their Drive from the live test. Never put its contents, names or dates in issues, PRs or tests; the tests use synthetic workbooks.
  - The test host's gcloud needs `gcloud auth login` now and then (organisation reauthentication policy) before the picture token can be renewed.

---

- Agent: Claude Code (Claude Sonnet 5.5, platform/DOCX)
- Date: 2026-10-06
- Branch: `fix/docx-page-sized-textbox-order-width`, based on main `8f45ba5`. Not yet a PR.
- Objective: school forms drawn as one page-sized text box, converted in the app, lost their right-hand side, came out in the wrong order, and lost their frame. The owner supplied 27 such Word files and 9 converted PDFs. Nothing from them is in the repo.
- Files changed:
  - `app/workspace_toolkit/docs.py`: `fit_tables_to_page` measures a floating table against the room from its left edge to the paper's edge (`_room_to_page_edge`), not the margins, and brings tables nested in a narrowed floating table down to their cell (`_fit_nested_tables`). `_replace_textbox` keeps boxes from one paragraph in the order written (`placed`). A small box inside a page-sized box in the same paragraph goes into that box's table as its own row, down the page where it was, lifted to end above the bottom margin (`_panels_in_page_boxes`, `_carry_panels`). A box's outline becomes the table's border (`box_outline`; white counts as none) and its stated text anchor sets the cell alignment (`box_vertical_align`).
  - `tests/platform/test_docx_page_textbox.py` (new, synthetic content only).
- Completed:
  - Each fix failed first, with the real symptom: a 9026-twip wrapper over a 10093-twip table; boxes in reverse order; the panel as a second table.
  - Run over all 27 forms: every one is a single table, and Word counts the same words as in the original.
- Checks: 802 platform tests pass; Ruff, format, mypy and the secret scan clean.
- Known failures:
  - Not verified in Google. Word was the stand-in, and it lays each form over 2 to 5 pages where the original is one. A form's content is taller as table rows than as a text box, so the foot panel falls onto a second page. Tried and ruled out: row heights, bottom-margin room, a blank first paragraph, matching page margins to the frame (best case 2 pages).
  - The converter leaves empty `<w:drawing />` runs where boxes were (#20). Word refuses to open the rewritten file for them; Google accepts it. Only the Google import has been shown to work.
- Unresolved:
  - Convert one form through the app and check the Google Doc: right side, order, frame, the foot panel, page count.
  - Whether to shrink the content to make a one-page form (not done: it changes the author's formatting).
- Decisions: DECISIONS 2026-10-06.
- Next task: none claimed.
- Warnings:
  - The 27 forms and their converted PDFs hold children's names, dates of birth and assessment data. They are in the owner's Downloads folder, not here. Never put their contents in issues, PRs or tests.
  - Tests that print a rewritten file's text must not run on those files.
  - The host test image `wmt-test/app:main` was rebuilt from main `8f45ba5` on 2026-10-02. It does not hold this branch.

---

- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-10-06
- Branch: `feat/publisher-wmf-pictures`, based on main `77c46c3` (#192, deployed to Cloud Run that day). Not merged.
- Objective: a school's 28-page Publisher booklet converted to Slides badly. Its clipart was missing.
- Files changed: new `app/workspace_toolkit/metafile.py` (a bounded WMF renderer: filled polygons, polypolygons with holes, rectangles, ellipses, solid brushes, plain pens; refuses a metafile needing text, a bitmap or an arc); `publisher_art.py` (`_open` draws a WMF); new `tests/platform/test_metafile.py` (metafiles built in code).
- Completed:
  - The booklet's six WMF pictures (pages 16 and 17) were `UNSUPPORTED: picture-missing`; they now convert (0 unsupported). Drawn and looked at: clipart illustrations, correct way up. A negative window extent (Publisher's own) was the bug the first run found; there is a test for it.
  - Run through the container with this branch: 28 pages, status counts NATIVE 130, SUBSTITUTED 155, IGNORED 96, FLATTENED 2.
- Checks: 814 platform tests pass; Ruff, format, mypy and the secret scan clean.
- Known failures: none in the code. Not checked in Google.
- Unresolved, all on the same booklet and all unseen in Slides:
  - 29 tables over 12 pages. 11 had their text made 75% smaller and may still overflow (pages 5, 9, 19, 20, 21, 24, 27); 21 narrow columns were widened (pages 10, 12, 16, 17, 19 to 21, 24). Borders are Publisher's default grid, as the file stores none.
  - 74 shapes are drawn as separate lines.
  - What the teacher meant by "a lot of pages to redo" needs the converted deck or screenshots next to the original.
- Decisions: none new.
- Next task: none claimed.
- Warnings: the booklet is the owner's file, kept on the test host only and removed afterwards; never put its contents in issues, PRs or tests. The test image `wmt-test/app:wmf` on the test host is from this branch; `wmt-test/app:main` is main `77c46c3`.


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/Publisher)
- Date: 2026-10-06
- Branch: `fix/publisher-empty-table-cells`, based on main `c6689e2`. Merged as #194 (`49ddb92`) and deployed to Cloud Run (revision 00007).
- Objective: the school's 28-page Publisher booklet came out of Slides with tables running over each other and off the page.
- Files changed: `publisher_slides.py` (`_blank_cell_style`, `_blank_cell`; `deleteText` added to `KNOWN` and to `check`), new `tests/platform/test_publisher_table_cells.py`.
- Completed:
  - Cause: 30 of 45 cells in one table were empty tick boxes. Publisher stores no font for an empty cell; Slides sets an unstyled one in 18 pt, so every row was about 31 pt tall, not the planned 20.5 pt, and a table planned at 307 pt came out near 450 pt.
  - Fix: an empty cell is given the font and size most of its table's text uses (scaled as the text is), by putting a space in, styling it and deleting it.
  - Tested against the real Slides API: styling an empty cell directly is refused ("The object has no text"), so that route was dropped before shipping. With the space in and out, rows render about 23 pt. Page 19 of the booklet was replayed, old plan against new, onto scratch decks (290 requests accepted): the table's rows are visibly shorter. The scratch decks and the temporary sign-in are gone.
- Checks: 817 platform tests pass; Ruff, format, mypy and the secret scan clean.
- Known failures: none.
- Unresolved:
  - Only page 19 was replayed. Pages 20, 21 and 5 (overlapping tables, a table running off the page) should improve for the same reason; they need a real conversion to confirm.
  - Text still made 75% smaller on 11 tables (pages 5, 9, 19, 20, 21, 24, 27) and may overflow; not touched.
  - Tables' borders are Publisher's default grid (the file stores none).
- Decisions: none new.
- Next task: none claimed.
- Warnings: the booklet is the owner's file; it lived on the test host only while testing and was removed. A request Google refuses fails a whole page, so any new request kind is tried against the live API first.


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/PPTX)
- Date: 2026-10-20
- Branch: `feat/pptx-youtube-videos`, based on main `49ddb92`. Merged as #195 (`924cf4e`) and deployed to Cloud Run (revision 00008).
- Objective: an online video in a PowerPoint deck (the owner's "Insert Online Video" case) was lost in the conversion with no word. Map YouTube natively.
- Files changed: new `app/workspace_toolkit/online_video.py` (`classify` reads a video address: provider, YouTube id, start time; `apply` puts videos back after the import); `pptx.py` (`_online_video`: a `p:pic` whose `a:videoFile` link is an external video relationship gets `onlineVideo` and an `online_video` warning); `google.py` (`slides_batch`; `convert` calls `online_video.apply` after the checks and records `onlineVideos` in the report); new `tests/platform/test_online_video.py` (34 tests).
- Completed:
  - Before: only embedded video files were handled; an online video's link was skipped, and Google's import kept the still picture and dropped the link, with nothing reported.
  - Now: a YouTube video is added with the Slides `createVideo` request (source YOUTUBE) at the still picture's place and size, the picture removed, and a start time set from `start=` or `t=`. Other providers (Vimeo, SharePoint, OneDrive, SlideShare) cannot play in Slides, so the still picture gets the link (`updateImageProperties`). Each video is its own batch, so a refused one costs only that video, and a failure is reported, never raised.
  - Tested against the real Slides API on a synthetic deck (one YouTube, one Vimeo, one logo): `createVideo` accepted, the right picture replaced, the logo kept, the Vimeo picture linked. Then on the owner's own PowerPoint file: found, replaced, and Google drew the video's thumbnail in place. The test decks, folder and sign-in were deleted and revoked.
- Checks: 851 platform tests pass; Ruff, format, mypy and the secret scan clean.
- Known failures: none.
- Unresolved:
  - Only a YouTube address is mapped. A video embedded in the deck as a file is still saved to Drive with its still picture left. The same `createVideo` (source DRIVE) could embed that Drive copy; not tried (viewers would need access).
  - Animations are not touched: detected and reported as ignored. Ideas costed in the conversation: build-up slides for click-to-reveal effects; an internal PowerPoint-to-MP4 job.
- Decisions: DECISIONS 2026-10-20.
- Next task: none claimed.
- Warnings:
  - This Windows PC blocks newly created virtual-environment `python.exe` files. Tests were run on the base Python 3.14 with a temporary `.pth` in its site-packages (the worker subprocess needs it); remove `wmt-dev-temp.pth` there.
  - A request Google refuses fails a whole batch, so a new request kind is tried against the live API first: this one was.

---


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/PPTX)
- Date: 2026-10-21
- Branch: `feat/animation-video-prototype`, based on main `924cf4e`. Draft PR #196, not merged, not deployed, not wired into the hosted conversion.
- Objective: a deck's slide 6 is a 77-second narrated scene (96 effects over 55 pictures and groups, 8 motion paths, 12 sound cues). Slides cannot take animation and the API cannot create it. Keep it as a video beside the converted file, and put it on the slide.
- Files changed:
  - New `app/workspace_toolkit/animation_video.py`: reads one slide (shapes, groups with their own coordinate spaces, cropped/turned/flipped/outlined pictures, text boxes in a stand-in font) and its timing tree (absolute-time effects and sound cues, clip volume and trim); plays it with Pillow and encodes with ffmpeg. `select_slides`, `match_recordings`, and `attach` (saves the MP4 in the conversion folder, then puts a Drive video on the converted slide in place of its pictures). Commands: `python -m workspace_toolkit.animation_video render|select|attach`.
  - `pptx.py`: the check calls out a slide with 20 or more effects (`heavy_animation`) and says to record it as a video in PowerPoint beforehand.
  - New `docs/recording-animations.md`: the staff guide (which slides, how to record in PowerPoint, how to name the file `DECK - slide N.mp4`, where to put it, what the migration does, fixes).
  - New `tests/platform/test_animation_video.py` (55 tests, synthetic slides only).
- Completed:
  - Against PowerPoint's own MP4 of the same slide (made through PowerPoint's COM `CreateVideo` on the owner's PC): the same length, scene, positions and timing at 14 moments (mean pixel difference 2 to 10 out of 255) and sound level within about 0.1 dB.
  - Homelab, in a container limited to 2 CPUs and 2 GB as Cloud Run is: 45 s to make the 77 s video, 62 CPU-seconds, about 210 and 255 MB peak, a 5.4 MB MP4. Recording three times and uploading three times all worked.
  - Live, against real Google, on the owner's deck: `createVideo` with a Drive source is accepted, the slide's pictures are removed, and a video element (source DRIVE) is left. Done twice: with the player's video, and with PowerPoint's own recording named by the guide's rule.
  - A recording staff made is used as it is (named `DECK - slide N.mp4`, found by deck name exactly); a slide without one is played by the tool. A slide that cannot be recorded or placed costs only itself; a saved video that cannot be placed stays in the folder with the slide as it was. Failures name their reason in the log, not in the report.
- Checks: 921 platform tests pass (70 of them the animation and embedded-media tests); Ruff, format, mypy and the secret scan clean.
- Known failures: one live player run did not save a video and its cause was not seen (the next run, and three more recordings and uploads, were fine). Failures are logged with their reason now.
- Unresolved:
  - Playback in the Slides editor was not seen, only that Google accepted the request and the file is processed. The thumbnail API draws a grey placeholder for any private Drive video, PowerPoint's included, so it proves nothing. The owner is to open the two test decks and press play.
  - Drive takes a few minutes to process a new video (about 2.5 minutes in one measurement, longer for another); until then the slide shows a placeholder. The guide says so.
  - The video is private to its owner: whoever plays the deck needs access to it. The migration would need to share it (not done).
  - Not wired into the hosted conversion, and the hosted image has no ffmpeg (the test image added `imageio-ffmpeg`, about 60 MB). Whether it joins the hosted app or stays a tool for migrations we run is a decision; the staff-recording path needs no ffmpeg.
  - Not drawn or played: layout and master shapes, shape fills and lines, the exact font of text, theme colours for outlines, filters other than fade, wipe and wheel (played as a fade), animations of a shape inside a group.
- Embedded media (same branch): new `embedded_media.py`. `place_videos` puts each embedded video back on its slide from its saved Drive copy (a Drive `createVideo` where the still picture was; the still removed), and runs inside the hosted conversion (`google.convert`, after the online videos), needing no ffmpeg; it never stops a conversion. `place_sounds` wraps each visible sound in a short video (its own icon on a dark card, the audio at its trim) and puts that on the slide in place of the icon, because the Slides API cannot add a sound; it needs ffmpeg, so it is for the tool we run (`python -m workspace_toolkit.embedded_media sounds DECK PRESENTATION FOLDER`). `find_clips` lists them; a sound hidden off the slide is left alone. 15 new tests.
  - Live, through the app's real conversion code on a synthetic deck (a real embedded mp4 and a real embedded sound with a visible icon): the video was placed (`embeddedVideos: placed 1`), the sound wrapped, saved and placed, the slide holds two Drive videos, and Drive processed both (the wrapped sound 480x270 and 2.000 s, exactly its trim; the video 3.999 s). The owner's L2 deck has no embedded video file on a visible slide: slide 14's video is a YouTube link (handled by the online-video step) and its sounds are hidden off slide 6.
- Decisions: DECISIONS 2026-10-21.
- Next task: none claimed.
- Warnings:
  - The test deck is the owner's and shows people. It was only on the test host and in the scratch folder, and is deleted. Two converted test decks ("WMT animation test ... (delete me)") are left in the owner's Drive on purpose, for the owner to check playback, then delete.
  - A request Google refuses fails a whole batch, so a new request kind is tried against the live API first: this one was.
  - Windows on this PC blocks newly created virtual-environment python executables; tests were run on the base Python 3.14 with the packages on its path.

---


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/PPTX)
- Date: 2026-10-21
- Branch: `hosted-animation-video`, based on main `1fce024`.
- Objective: the hosted conversion records heavy animations and wraps sounds itself, so staff no longer need to run anything.
- Files changed:
  - `animation_video.py`: `hosted_enabled()` (on unless `WMT_HOSTED_ANIMATION=off`, and only where ffmpeg exists) and `record_hosted()` (the heaviest 3 slides, each at most 120 s of video, 240 s in all; slides beyond 3 are named in a warning; never raises).
  - `google.convert`: after the embedded videos, records animations (`report["animationVideos"]`) and wraps sounds (`report["soundVideos"]`, skipping slides given a video). Each step is non-fatal.
  - `pyproject.toml`, both lock files: `imageio-ffmpeg==0.6.0`, whose wheel carries a static ffmpeg (about 60 MB on the image).
  - Tests: `test_hosted_animation.py` (3), five more in `test_animation_video.py`; `conftest.py` switches recording off for every other test.
- Checks: 926 platform tests pass; Ruff, format, mypy clean.
- Unresolved: not yet run against live Google through the deployed service; the Docker build with ffmpeg not yet checked; the wrapped-sound and animation videos are private to their owner (viewers need access); the cost of recording lands on Cloud Run (about 45 s of 2 vCPU for a 77 s slide), kept bounded by the caps above. `WMT_HOSTED_ANIMATION=off` is the switch if the bill needs it.
- Next task: none claimed.

---


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/DOCX)
- Date: 2026-11-10
- Branch: `docx-flowchart-boxes`, based on main `b15b382`.
- Objective: a one-page Word flowchart (13 text boxes and arrows, anchored to paragraphs) converted to three pages with its boxes in the wrong order.
- Files changed: `docs.py` -- `_in_page_order` puts boxes anchored in one paragraph top to bottom, then left to right (they were in the order drawn); `_side_by_side`/`_replace_pair` keep two boxes that share a band of the page beside each other, as two cells of a borderless table, instead of stacking them. `test_docx_page_textbox.py` (5 new), `test_docx_sections.py` (one test's boxes moved apart so they do not pair).
- Checks: platform tests pass; Ruff, format, mypy clean.
- Unresolved: not yet confirmed in Google; the flow arrows are still floating shapes that Docs keeps unchanged (they no longer sit by their boxes); Word cannot open the converted file (empty drawing shells), so Word is no proxy here.
- Next task: none claimed.

---


## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/DOCX)
- Date: 2026-11-10
- Branch: `docx-flow-arrows`, based on main `624d1b5`.
- Objective: after the flowchart fix (#201, live as revision 00013: right order, boxes side by side), the converted file was still 2 pages and its six flow arrows floated over the text of the boxes.
- Files changed: `docs.py` -- `_flow_arrows`/`_mark_flow`: arrow and connector shapes anchored in a paragraph with text boxes are removed and shown as a small blue arrow in the blank line between one box (or pair) and the next; counted as `arrows` in the conversion report. The arrows between the two boxes of a pair are not kept. Tests added; one exact-report test gains `arrows: 0`.
- Checks: platform tests pass; Ruff, format, mypy clean.
- Unresolved: not yet confirmed in Google; the page count may still be 2 (box heights and spacing); a diagonal connector becomes a plain down arrow.
- Next task: none claimed.

---

## Previous handoff

- Agent: Claude Code (Claude Sonnet 5.5, platform/DOCX)
- Date: 2026-11-23
- Branch: `rtf-and-boxed-equations`, based on main `d437d55`.
- Objective: the two ticket sample files -- an `.rtf` worksheet and a maths `.docx` that Google refused (HTTP 500 on upload).
- Files changed: `rtf.py` (new; checks the file is RTF, then hands it to Google's own import through `doc.import_document`, which `doc.py` now shares; report `rtf_not_repaired`), `package.py` (RTF format), `pipelines.py`, `worker.py`, `index.html`. `docs.py` -- `unwrap_equation_boxes`, run first in `transform`: Google Docs writes every equation inside `<m:box>`, and Google's importer returns HTTP 500 for a file holding one (found by bisecting the ticket file: one boxed equation fails, the same equation unboxed imports). Boxes, nested ones included, are replaced by their contents. Tests: `test_rtf_support.py` (9), one in `test_docx_equations.py`.
- Checked live (working-tree code on the homelab, the owner's Drive): the `.rtf` imports cleanly (coins, Venn diagram, fractions, page numbers all kept); the maths `.docx` now converts and its equations, brackets and powers render correctly. The sign-in token was revoked and shredded afterwards.
- Checks: 973 platform tests pass; Ruff, format, mypy clean.
- Unresolved: not deployed; the RTF output has no layout repair (same as `.doc`); the Drive test folders hold bisect files (`v_`, `w_`, `x_`, `y_`, `z_`, `q_` prefixes) in "RTF and DOCX ticket test - reports".
- Next task: none claimed.
