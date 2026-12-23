## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-22T23:22:07Z
- Candidate: 4ae4f308f6bd9708d49cf019d0c2e31a2515c90b
- Effort: medium
- Lenses: plan
- Lines: 34
- Digest: fe77460d5a343182

1. **P1.** Repair can publish a different commit from the one tested. **Path:** An operator pushes to main between the repair tests and publication. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:261`, `.github/workflows/sync.yml:42-57` and `.github/workflows/pages.yml:29-31`. The referenced sync runs tests and publication independently, and Pages checks out the latest main. Require successful tests of the exact repair commit before deployment, bind publication to that commit and its checked artifact, and test a competing push and failed tests.

2. **P1.** The threat model omits common disk failures and recovery across multiple repairs. **Path:** A local repair replaces the identity files, then a full disk, Windows sharing violation or interrupted process prevents the remaining writes. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:242,261,265`, `tools/identity.py:39-48` and `tools/shortcuts.py:146-161`. The helpers protect their own operations independently. Define the repair transaction boundary, recovery after interruption, preservation of existing local edits and refusal on locked or unwritable destinations. Test failures between replacements and recovery on the next invocation.

3. **P1.** Identity repair can discard files outside its permitted write set. **Path:** The operator has an additional file in `identity/` when Brand publishes an icon update. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:242,265,267` and `tools/identity.py:39-55`. `put()` replaces the entire directory while retaining only `README.md` and the enumerated assets and record. Require preservation or explicit refusal before replacing a directory containing unmanaged files. Test that an unlisted file survives repair.

4. **P1.** The proposed foreign-input limits are insufficiently specified for the helpers the section delegates to. **Path:** Impossible Fonts publishes an oversized archive or an unusually large decompressed font, or Brand supplies an oversized repository object. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:242,246`, `tools/font.py:36-39,79-86` and `tools/identity.py:26-33,65-69`. The font download and decompressed font lack an upper bound, and Brand's size check follows retrieval. Require bounded transfer, decompression, parsing and execution time, with refusal tests demonstrating that excessive or incomplete foreign data leaves the previous state intact.

5. **P1.** Live comparison cannot prove the absence of orphaned pages. **Path:** A removed or renamed symbol leaves an old page on the deployed website. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:250,262` and `tools/live.py:49-57,77-84`. The live checker enumerates only files present in the expected build. Require an independently verifiable deployed inventory and checks for previously published paths, with a planted live-only orphan that fails before repair and disappears afterward.

6. **P1.** The orphan rule conflicts with deliberately retained symbol URLs. **Path:** Impossible SDK renames or removes a symbol during ordinary synchronization. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:262` and `tools/website.py:175-183`. The website intentionally generates redirect and removal pages from `symbols/moved.json`. Define the permitted historical pages separately from current symbols and genuine orphans. Test all three cases, including their destinations and exclusion from current listings.

7. **P1.** The proposed export proof cannot detect every wrong picture export. **Path:** A particular symbol produces an incorrect PNG or ICO because of its drawing, size, colour or direction. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:168,183-186,250,262`. Sampling one symbol per picture format cannot establish the stated per-symbol guarantee. The acceptance test plants failures only in text exports. Require per-symbol verification of the drawing-dependent picture output, including ICO frames and archive contents, or explicitly narrow the guarantee. Plant a failure outside the sampled symbol and verify detection by name.

8. **P1.** Font classification lacks a complete source-to-character comparison contract. **Path:** A symbol has multiple legacy code points, a renamed source, or a release map entry belonging to another drawing set. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:170,249,264`, `tools/font.py:91-101` and `tools/website.py:49-56,121-128`. The existing font reader discards source provenance and the website selects the first available code point. Specify how each code point is associated with its actual release drawing, how multiple outcomes are resolved, and how a missing or truncated release tree differs from a missing glyph. Test conflicting aliases, unavailable evidence and the character actually offered for export.

9. **P1.** Font status changes have no complete browser acceptance proof. **Path:** A visitor filters symbols, opens a result, copies its address or returns through browser history after a new font release. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:128,241,264`, `tools/website.py:229-231` and `site/app.js:103,232,487-488`. The browser reduces font coverage to a Boolean. Define the four statuses in the website data, page, interactive detail, filter semantics and counts, including existing saved URLs. Exercise those states in a browser and verify the static page independently. Correct the `Surface: no` declaration for this user-visible change.

10. **P1.** The delayed issue policy has no durable first-failure mechanism. **Path:** A source remains unreachable across four six-hour GitHub runs, or a link fails twice with a fresh checkout each time. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:247,252,267-268`. The issue is supposed to retain the first failure time but is only opened after the delay. Specify where the initial observation and retry state persist before an issue exists, how recovery resets them, and how unavailable checks avoid closing an existing issue. Test successive clean runners, elapsed thresholds, recovery and repeated failures.

11. **P1.** The repair contract conflates generated drift, unreachable evidence and source defects. **Path:** A wrong SDK drawing, a stale guide or an unavailable upstream release is found alongside a generated change. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:247,257-263,266-268` and `tools/sync.py:148-174,260-263`. Step 2 requires drift to disappear automatically, while subsequent requirements prohibit repairing several categories. Define the action, exit status, retained state and issue lifecycle for each category. Specify what establishes a wrong but structurally valid drawing and test a mixed run, including the required notification to Impossible SDK.

12. **P2.** Description and topic repair lacks its configuration and read-back contract. **Path:** The operator changes repository metadata or runs local repair without permission to update it. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:248,260` and `family.json:1-8`. The file currently contains only family links. Add the expected description and topics, validation, comparison rules, local authorization failure handling, read-back and repeat-run tests. Prove that GitHub reports differences without attempting an unauthorized update.

13. **P2.** Guide acknowledgement can clear stale status without proving the correct sources were recorded. **Path:** An operator runs `--read` for one guide after reviewing it, while another guide remains stale or a referenced source is missing. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:252,266`. Define guide and part identifiers, source coverage, initial digest creation, refusal for unknown or unreadable sources, atomic persistence and independent read-back. Test that only the selected guide changes and a subsequent source edit makes it stale again.

14. **P2.** Shortcut checking has no owned startup integration. **Path:** The operator starts a runner after the identity files or shortcut targets change. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:253,265` and `tools/shortcuts.py:176-184`. The helper provides explicit check and write modes, but the section names no startup caller or handling for its three exit statuses. Identify the supported local entry points, specify when repair runs, and test startup with a missing shortcut, wrong target, inaccessible desktop and successful repair.

15. **P2.** The workflow and checkpoint do not prove scheduled operation or recovery after a partial publication. **Path:** A scheduled repair overlaps hourly sync, is interrupted after pushing, or encounters a deployment failure before live verification. **Evidence:** traced `todo/01-symbols/TODO-01-iodine.md:242,246,261,271`, `.github/workflows/sync.yml:15-17,39-52` and `.github/workflows/pages.yml:16-19`. Require the shared concurrency group, explicit workflow permissions, recovery of an unpublished repair even when the next comparison produces no commit, and an integration test of the actual workflow dependencies. The Python checkpoint alone does not establish these properties.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention

## Writer note: what became of the plan review

- Implemented: gap 1, what is tested is what is published and pages.yml takes the commit, in d790b91db3cf at .github/workflows/pages.yml:36; `test_drift` -> pass
- Implemented: gap 2, each repair writes beside its place and one that fails leaves the old state, in ec905ca15fe1 at tools/drift.py:413; `test_drift` -> pass
- Implemented: gap 3, a file in identity that nobody lists stops the repair and becomes an issue, in d790b91db3cf at tools/identity.py:88; `test_identity` -> pass
- Implemented: gap 4, downloads have limits of time and size, in d790b91db3cf at tools/font.py:26; `test_website` -> pass
- Implemented: gap 5, each publication lists its files and the next one looks for those that are gone, in d790b91db3cf at tools/website.py:210; `test_drift` -> pass
- Implemented: gap 6, the page of an old name is allowed and has to lead on, in d790b91db3cf at tools/drift.py:305; `test_drift` -> pass
- Implemented: gap 7, every symbol is held against its SDK file as PNG and ICO and in each code, in d790b91db3cf at tools/browser/every.mjs:58; `test_drift` -> pass
- Implemented: gap 8, the font is compared by the drawing each code point was made from, in d790b91db3cf at tools/font.py:59; `test_website` -> pass
- Implemented: gap 9, the four states are filtered and saved and told in a browser, in d790b91db3cf at tools/browser/check.mjs:197; `check.mjs filters` -> pass
- Implemented: gap 10, since when a finding stands is kept between runs, in d790b91db3cf at tools/drift.py:425; `test_drift` -> pass
- Implemented: gap 11, a finding says who puts it right and only what is made or taken is repaired, in d790b91db3cf at tools/drift.py:38; `test_drift` -> pass
- Implemented: gap 12, description and topics stand in family.json and are read again after writing, in d790b91db3cf at tools/drift.py:325; `test_drift` -> pass
- Implemented: gap 13, a guide that was read renews its own sources alone and none that is missing, in d790b91db3cf at tools/drift.py:226; `test_drift` -> pass
- Implemented: gap 14, each run of the plan starts with the look at the operator's computer, in d790b91db3cf at docs/unattended-prompt.md:9; read in both briefs -> pass
- Implemented: gap 15, both workflows share one group and a run after a stop finds what is left, in d790b91db3cf at .github/workflows/drift.yml:17; `test_drift` -> pass

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-22T23:44:09Z
- Candidate: d790b91db3cf1f82d32f7764824df4bd73892439
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 56
- Digest: f7ee91d74447017e

## adversarial: needs-attention

1. **P1.** A failed repair can commit partially replaced pictures. **Path:** A disk error or file lock interrupts the replacement of regenerated screenshots while another row has been repaired successfully. **Evidence:** traced `tools/readme.py:112-113`, `tools/readme.py:134-135`, `tools/drift.py:382-388`, `tools/drift.py:420`, `tools/sync.py:520-527`. Fail the second `replace()` after the first succeeds. The exception is recorded, but the entire pictures directory is still staged and pushed alongside the successful repair.

2. **P1.** Losing the previous website inventory silently disables removal verification. **Path:** GitHub Pages times out or rate-limits the inventory request during deployment. **Evidence:** traced `.github/workflows/pages.yml:87-88,106`, `tools/live.py:173-176`. Return HTTP 503 for the inventory request and leave a removed symbol page online. The workflow substitutes an empty inventory, deploys and never checks that page.

3. **P1.** A truncated link response can count as success. **Path:** A linked website sends HTTP 200 and disconnects before completing its response. **Evidence:** ran `PYTHONPATH=tools python3 -B` with `subprocess.run` mocked to return curl exit 18 and stdout `200`. `At.status()` returned `200`. `tools/drift.py:340-345` ignores the exit status, so `guides()` accepts the incomplete response.

4. **P1.** Foreign SDK downloads have no effective repository-size bound. **Path:** An upstream SDK commit includes large unrelated files. **Evidence:** traced `tools/drift.py:77-81`, `tools/sync.py:235-253`. Add a large file outside `icons/` to the upstream commit. The full shallow fetch transfers it before any drawing-size checks run. The repair repeats the fetch.

## integration: needs-attention

5. **P1.** A missing copied drawing prevents the workflow from reaching its own repair. **Path:** A tracked SVG is accidentally deleted, an identity file disappears, or Impossible Fonts becomes unreachable. **Evidence:** traced `.github/workflows/drift.yml:45-61`, `tools/website.py:64,198,289-296`. Remove a required SVG or make `font.coverage()` raise `Unreached`. The build exits 2, skipping comparison, repair, issue maintenance and the recording of the outage.

6. **P1.** The documented check reports unexamined rows as equal. **Path:** An operator runs `python3 tools/drift.py --check` without the optional build argument. **Evidence:** ran `PYTHONPATH=tools python3 -B` with an `At` instance without a build and a valid latest-release response. Applying `state()` to `release()` and `website()` returned `['in step', 'in step']`. `tools/drift.py:108-109,124-125,365-367` turns skipped comparisons into affirmative results.

7. **P1.** An incomplete browser audit can be accepted as complete. **Path:** Chromium crashes or the exporter aborts after emitting its first finding. **Evidence:** traced `.github/workflows/drift.yml:50`, `tools/browser/every.mjs:18,46-49,81-84`, `tools/drift.py:542`. Terminate the audit after one valid JSON line. The shell accepts the nonempty file and the consumer has no completion record or expected drawing count to detect the missing comparisons.

8. **P2.** Issue reconciliation can close an unresolved problem. **Path:** A previously reported source fault becomes repairable, but the repair fails on the current run. **Evidence:** traced `tools/drift.py:425-434,445-449,549-566`. Supply a previously open issue, a current `repair` finding and a failed repair. `remember()` removes the row and `issues()` comments “In step again.” and closes it before the command reports failure.

## source-defect: needs-attention

9. **P1.** A drawing that renders nothing can enter the copied symbols. **Path:** Impossible SDK supplies a structurally valid SVG containing only a move command. **Evidence:** ran `PYTHONPATH=tools python3 -B` calling `sync.check_drawing()` with a correctly sized SVG containing `<path d="M1 1"/>`. It returned successfully. `tools/drift.py:79-86,413-415` accepts the incoming batch using that structural check. `tools/browser/every.mjs:58-65` checks rendered ink only against the previous checkout. This violates the explicit source-fault treatment in `todo/01-symbols/TODO-01-iodine.md:259`.

10. **P1.** Losing every initial browser cell escapes detection. **Path:** A website template or generator regression drops the initial grid. **Evidence:** ran `PYTHONPATH=tools python3 -B` against the existing `build/site`, substituting an empty `index.html` through an in-memory `Path.read_text` mock. `drift.places()` returned `[]`. `tools/drift.py:262-265` pads missing cells with `None` and checks only present names. It also never compares the actual SVG inside each initial cell.

11. **P2.** The guide dependency record omits the drawing used throughout its examples. **Path:** Impossible SDK changes Save's regular 20-pixel drawing while the export implementation remains unchanged. **Evidence:** traced `docs/use.md:5,29,37`, `docs/sources.json:19-21`, `tools/drift.py:165-173`. Change that SVG alone. The guide continues to pass its digest check because its only registered source is `site/export.js`.

12. **P2.** A dead guide link opens an issue on the first observation. **Path:** A documentation host temporarily returns 404 during publication. **Evidence:** traced `tools/drift.py:180-184,430-431,451-458`. Return 404 once with empty prior memory. The finding immediately becomes a person-owned issue, contrary to the next-run confirmation required by `todo/01-symbols/TODO-01-iodine.md:256`.

## consistency: needs-attention

13. **P1.** The repair does not enforce the ownership map. **Path:** A maintainer changes the kind or destination of a row in the user-edited `family.json`. **Evidence:** traced `tools/drift.py:42-56,390-420`, `tools/sync.py:520-521`. Change the README row from `made` to `docs` while retaining its destination and introduce a stale generated count. The table accepts the configuration and repair still rewrites and stages README.md. The ownership declarations do not constrain writes.

14. **P2.** The contracted repair command is absent. **Path:** An operator follows §5 and invokes `python3 tools/drift.py --repair`. **Evidence:** traced `tools/drift.py:528-537`. The parser accepts `--push`, `--check`, `--here` and `--read` only. The documented section interface fails argument parsing.

## quality: needs-attention

15. **P1.** The pixel comparison accepts additional opaque content. **Path:** A PNG or ICO export regression paints a background or stray pixels outside the intended drawing. **Evidence:** ran the `same()` function from `tools/browser/every.mjs:58` in Node with identical first pixels and an opaque second pixel where the reference was transparent. It returned `""`, the success result. The comparison suppresses differences wherever the reference alpha is at most three, including differences in alpha itself.

16. **P2.** The text-export proof misses changes that alter the rendered drawing. **Path:** An exporter drops a stroke, changes a fill or disconnects a mask while retaining the path geometry. **Evidence:** traced `tools/browser/every.mjs:20-21,35-36`, `tests/test_drift.py:460-469`. Replace an exported `stroke="currentColor"` with `stroke="none"` without changing geometry. The extracted shapes remain identical. The regression test replaces the entire output with `x`, so it cannot expose this false pass.

17. **P2.** The font-export audit tests invented or unselected code points. **Path:** A symbol has multiple code points and the release supplies its best drawing through a legacy alias. **Evidence:** traced `tools/website.py:50-52,68,130`, `tools/browser/every.mjs:30-36`. Supply an older primary drawing and a matching alias. The website chooses the alias, while the audit constructs its own primary code point or substitutes `E000` and checks that value against itself. It never verifies the character actually offered to the programmer.

## optimization: needs-attention

18. **P2.** Rate-limit recovery repeats local file reads and can exhaust the workflow deadline. **Path:** GitHub repeatedly throttles the live comparison, a condition already recorded in §5. **Evidence:** traced `tools/drift.py:127-132`, `tools/live.py:57-65,84-90`, `.github/workflows/drift.yml:24`. Each retry enumerates the complete build and reads pending files before checking the shared rate-limit flag. The existing build contains 11,264 SVGs alone. Twenty retry sleeps consume 1,200 seconds before transfer time, against the section's approximately six-minute comparison target and the job's 60-minute deadline.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: findings
LENS quality: findings
LENS optimization: findings
HIGHEST: P1
OVERALL: needs-attention

## Writer note: what became of the round

- Implemented: gap 1, a repair that stops half way is put back and only rows that are done are staged, in ec905ca15fe1 at tools/drift.py:413; `test_drift` -> pass
- Implemented: gap 2, a list that is not answered stops the publication, in 8ef9a8ecdad1 at .github/workflows/pages.yml:90; `test_drift.Workflows` -> pass
- Implemented: gap 3, an answer that was cut off is no answer, in ec905ca15fe1 at tools/drift.py:365; `test_drift` -> pass
- Implemented: gap 4, what is too large to be an icon file is not fetched, in 8ef9a8ecdad1 at tools/sync.py:241; `test_sync.Input` -> pass
- Implemented: gap 5, a build that fails is a finding and the repair goes on, in 8ef9a8ecdad1 at .github/workflows/drift.yml:47; `test_drift.Workflows` -> pass
- Implemented: gap 6, what was not looked at says so, in ec905ca15fe1 at tools/drift.py:333; `test_drift` -> pass
- Implemented: gap 7, the look at the forms ends with how much it saw, in ec905ca15fe1 at tools/drift.py:138; `test_drift` -> pass
- Implemented: gap 8, an issue closes when a run finds nothing and a failed repair is part of it, in ec905ca15fe1 at tools/drift.py:488; `test_drift` -> pass
- Implemented: gap 9, a path that draws nothing is refused, in ec905ca15fe1 at tools/sync.py:179; `test_sync` -> pass
- Implemented: gap 10, every cell of the first page is there with its drawing, in ec905ca15fe1 at tools/drift.py:281; `test_drift` -> pass
- Implemented: gap 11, the drawing of the examples is a source of the guide, in ec905ca15fe1 at docs/sources.json:21; `test_drift` -> pass
- Implemented: gap 12, a dead link is dead in two runs before it becomes an issue, in ec905ca15fe1 at tools/drift.py:461; `test_drift` -> pass
- Implemented: gap 13, a repair writes only what its row holds and only for what is made or taken, in ec905ca15fe1 at tools/drift.py:412; `test_drift` -> pass
- Implemented: gap 14, the command is --repair as the section says, in ec905ca15fe1 at tools/drift.py:573; `test_drift` -> pass
- Implemented: gap 15, ink outside the drawing is a difference, in 8ef9a8ecdad1 at tools/browser/every.mjs:71; `test_drift.Website` -> pass
- Implemented: gap 16, each shape counts with its group and paint and mask and size, in ec905ca15fe1 at tools/browser/every.mjs:24; `test_drift` -> pass
- Implemented: gap 17, the character and the C identifier are those the page offers, in ec905ca15fe1 at tools/browser/every.mjs:38; `test_drift` -> pass
- Implemented: gap 18, a file is read after its turn and the look back ends after 15 minutes, in ec905ca15fe1 at tools/live.py:99; `test_readme` -> pass

## Done-when check:

- Candidate: ab491e5978b11f6dc5872c12e5f363ab6d947a14

1. [PASS] Compare counts, pictures, README parts, the family links, the GitHub description and topics, and the live website with their sources every six hours -> tests/test_drift.py Check (17 planted kinds, each by name, and silence of every source), Drift run 51203143833 on GitHub -> pass, it told each row and found the newer symbols, the redrawn icon, the older pictures and a file GitHub never publishes
2. [PASS] Repair what is generated -> tests/test_drift.py Repair and Workflows, Drift run 51203143833 -> pass, the run pushed 76f91663, tested that commit on Linux and Windows, built it, tested it in three browsers, published it and read the live copy back
3. [PASS] Prove that every symbol has its place, in the built site and in the live one -> tests/test_drift.py Website (places, forms in text and pictures, live copy), tools/browser/every.mjs on all symbols -> 5,631 drawings looked at, 0 faults
4. [PASS] Never change a source by a repair -> tests/test_drift.py Repair.test_a_wrong_source_is_told_and_nothing_of_it_is_taken and Issues -> pass, symbols/ stays as it was and one issue is opened
5. [PASS] Compare the symbols with the font of the latest Impossible Fonts release -> tests/test_website.py, tools/browser/check.mjs filters, the panel and a page seen at 1440 and 390 pixels in both themes -> pass, 193 same, 6 older, 821 other, 1,529 none; the four choices of the filter now stand in one row, held by check.mjs settingsInLine
6. [PASS] Compare identity/ with the icon of Iodine on the newest main of Impossible Brand, and each desktop shortcut with identity/ and with what it should start -> tests/test_identity.py, tests/test_drift.py Here, Drift run 51203143833 and tools/drift.py --here on the operator's computer -> pass, GitHub took Brand 56f9265 and the six shortcuts were then found by name and written again
7. [PASS] Name in every guide and README part the files, commands and settings it speaks of, in docs/sources.json -> tests/test_drift.py Check -> pass, a changed command, path, version and number and a dead link are found by the name of the guide, and prose is never written
8. [PASS] Hold in family.json one row for each thing taken from another repository -> tests/test_drift.py Check (the table, a file without a row) and Issues (a day of silence) -> pass, ten rows, each in step, behind, changed or unreachable
9. [PASS] Open one issue for what a machine cannot repair, and close it when it is gone -> tests/test_drift.py Issues -> pass

## Completion review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T00:58:50Z
- Candidate: ab491e5978b11f6dc5872c12e5f363ab6d947a14
- Effort: low
- Lenses: plan-delivery, record
- Lines: 48
- Digest: da3e41913a2220ed

## Part 1. Completeness

**The candidate is incomplete.** Three delivery gaps remain, including a comparison that can report success without examining exports. The review covers commit `ab491e5978b11f6dc5872c12e5f363ab6d947a14`, independently of the newer checkout.

1. **present** Six-hour comparison and coordination with the hourly sync. `.github/workflows/drift.yml:7-18`, `tests/test_drift.py:125,217`.
2. **present** Generated and copied asset repair, isolation of local edits, rollback and repeatability. `tools/drift.py:404-459`, `tests/test_drift.py:255-340`.
3. **present** Tested publication and live comparison. `.github/workflows/drift.yml:65-89`, `tests/test_drift.py:217-236,592-618`.
4. **missing-in-scope, P1** A local comparison with `--built` but without `--forms` can report the website in step without examining exports. `tools/drift.py:125-150,386-395,576-590`.
5. **missing-in-scope, P2** The required proof of recovery after planted export and live-file defects is incomplete. `tests/test_drift.py:555-564,592-618` establishes detection without demonstrating repair and a clean subsequent comparison.
6. **present** Built-site membership, drawing comparison, obsolete pages and regeneration. `tests/test_drift.py:503-553`.
7. **present** Refusal of faulty SDK drawings, preservation of the existing copy and referral to the owning project. `tests/test_drift.py:281-288`, `docs/codex-runner-prompt.md:71`.
8. **present** Font drawing distinctions and the filter layout. `tests/test_website.py:110-113`, `tools/browser/check.mjs:820-832`.
9. **present** Brand identity and operator shortcut repair. `tests/test_drift.py:270-280,290-297,472`.
10. **present** Guide source records, selective acknowledgement and repeated dead-link detection. `tools/drift.py:175-253`, `tests/test_drift.py:158,418`.
11. **present** Family ownership records, unlisted-file detection and unreachable-source persistence. `tools/drift.py:45-66,467-476`, `tests/test_drift.py:205,396`.
12. **present** Issue creation, deduplication and closure following a clean comparison. `tests/test_drift.py:385-425`.
13. **missing-in-scope, P2** The check command truncates its report after 20 findings per row, despite the explicit requirement to name each drift. `tools/drift.py:391-396`.
14. **present** The implementation checklist remains visibly unearned at the candidate. `todo/01-symbols/TODO-01-iodine.md:277-288`. I found no falsely recorded completion. The commit and stamp entries are excluded as instructed.

The read-only environment prevented an independent full-suite run. Test references above establish coverage by inspection. They do not constitute a fresh passing receipt.

## Part 2. Excellence

The strongest alternative for this particular job is a deterministic rebuild followed by a complete file comparison, combined with the existing browser export verifier. It gives the operator an independently reproducible comparison and a complete list of differing files.

1. **in-scope, P1** Comparison confidence falls below that alternative when export evidence is omitted. Target zero successful full comparisons with an unexamined export category.
2. **in-scope, P2** Diagnostic completeness falls below a complete file comparison. Target 100% of detected differences identifiable from one `--check` invocation, including rows containing more than 20 differences.
3. **in-scope, P2** Recovery evidence falls short of a rebuild followed by another comparison. Target every required planted export and live-file defect demonstrated absent after repair, with a subsequent unchanged run.

## Gap list

1. **P1.** Missing export evidence permits a false clean result. `missing-in-scope`, `in-scope`.
   Class: omitted-export-evidence
   Path: An operator runs `python3 tools/drift.py --check --built build/site` without supplying the optional forms report.
   Evidence: traced `tools/drift.py:125-150,386-395,576-590`. `forms()` returns an empty finding list when its input is absent, allowing an otherwise clean website comparison to return success. `tests/test_drift.py:610-613` explicitly expects this incomplete comparison to be clean.
2. **P2.** Required export and live-file recovery proof stops at detection. `missing-in-scope`, `in-scope`.
   Class: incomplete-repair-proof
   Path: A generated export changes or a published symbol file disappears during normal publication.
   Evidence: traced `todo/01-symbols/TODO-01-iodine.md:279`, `tests/test_drift.py:555-564,592-618`. The tests check the detected defects without running repair and proving their disappearance. The built-site test at `tests/test_drift.py:548-553` demonstrates the missing second half of the obligation.
3. **P2.** Check output omits individual drift names beyond the twentieth finding. `missing-in-scope`, `in-scope`.
   Class: truncated-drift-report
   Path: An SDK batch, stale publication or damaged generated directory produces more than 20 differences in one row.
   Evidence: traced `todo/01-symbols/TODO-01-iodine.md:250`, `tools/drift.py:391-396,587-590`. The sole check report slices the findings to 20 and replaces the remaining names with a count.

LENS plan-delivery: findings
LENS record: clean
HIGHEST: P1
COMPLETION: gaps

## Writer note: what became of the completion review

- Implemented: gap 1, a look without the exports is told as not looked at and is no clean result, in c2f6d1cc4e88 at tools/drift.py:141; `test_drift.Website` -> pass
- Implemented: gap 2, after a wrong export and a lost live file the next build and publication are compared again and twice found equal, in c2f6d1cc4e88 at tests/test_drift.py:625; `test_drift.Website` -> pass
- Implemented: gap 3, every drift of a row is named however many there are, in c2f6d1cc4e88 at tools/drift.py:395; `test_drift.Check.test_every_drift_of_a_row_is_named` -> pass

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T01:21:46Z
- Candidate: c2f6d1cc4e88f65daf1e23f057c1f7be16c749f8
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 22
- Digest: f7de096d853f0cd7

1. **closed.** Missing export evidence now prevents a clean comparison.
   Class: omitted-export-evidence
   `tools/drift.py:140-141` returns an unreachable finding when the forms report is absent. `tools/drift.py:590` makes the check fail. `tests/test_drift.py:628-629` verifies the missing-report case. The resolving commit and passing check are recorded at `docs/reviews/01-symbols/D01-T01-s5.md:230`.

2. **open, P2.** Export recovery still lacks two independently verified clean comparisons (recurring: completion, reconciliation 1).
   Class: incomplete-repair-proof
   Path: The website rebuild regenerates exports after a planted export defect.
   Evidence: traced `tests/test_drift.py:568-570`. The first comparison checks only the final record's key, allowing preceding faults. The second checks only the number of records, allowing a single fault or an incomplete drawing count. Neither checks the subprocess exit status. Both comparisons should independently assert the complete expected report already constructed at `tests/test_drift.py:560`. Live-file recovery is demonstrated at `tests/test_drift.py:625-627`. The claim of two clean export comparisons at `docs/reviews/01-symbols/D01-T01-s5.md:231` exceeds the evidence.

3. **closed.** Check output names every detected finding in a row.
   Class: truncated-drift-report
   `tools/drift.py:395` removes the twenty-item limit. `tests/test_drift.py:192-193` verifies all fifty names in order. The resolving commit and passing check are recorded at `docs/reviews/01-symbols/D01-T01-s5.md:232`.

The §5 contract is unchanged. The TODO amendment at `todo/01-symbols/TODO-01-iodine.md:310` belongs to §6. No additional §5 regression was identified. Review was by inspection of the candidate and complete repair diff. The supplied candidate CI run was still pending.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
RECURRING: 2
RECONCILIATION: gaps

## Writer note: what became of the reconciliation review

- Implemented: gap 2, each of the two comparisons after the next build is held against the whole expected answer and the exit status, in 839ff094faa1 at tests/test_drift.py:574; `test_drift.Website` -> pass

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T01:23:05Z
- Candidate: 839ff094faa13bfe3a910f2f5d5b00c454d81bad
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 21
- Digest: c35991488fef8555

1. **closed.** Missing export evidence prevents a clean comparison.
   Class: omitted-export-evidence
   `tools/drift.py:140-141` returns an unreachable finding, and `tools/drift.py:590` fails the check. `tests/test_drift.py:632-633` verifies the omitted report. The resolving commit and passing check are recorded at `docs/reviews/01-symbols/D01-T01-s5.md:230`.

2. **closed.** Export and live-file recovery now have two independently verified clean comparisons.
   Class: incomplete-repair-proof
   `tests/test_drift.py:559-564` checks the subprocess exit status and constructs the complete expected report. After rebuilding, `tests/test_drift.py:572-574` compares both fresh results against that report. `tests/test_drift.py:629-631` verifies live-file recovery twice. The resolving commits and passing checks are recorded at `docs/reviews/01-symbols/D01-T01-s5.md:231` and `docs/reviews/01-symbols/D01-T01-s5.md:270`.

3. **closed.** Check output names every detected drift.
   Class: truncated-drift-report
   `tools/drift.py:395` emits every finding. `tests/test_drift.py:192-193` verifies all 50 names in order. The resolving commit and passing check are recorded at `docs/reviews/01-symbols/D01-T01-s5.md:232`.

The §5 contract is unchanged. The amendment at `todo/01-symbols/TODO-01-iodine.md:310` belongs to §6. No additional §5 regression was identified. Verification was by static inspection of both repair ranges and the supplied test evidence. I did not independently rerun the suite in the read-only environment.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: clean
LENS record: clean
HIGHEST: none
RECURRING: none
RECONCILIATION: complete
