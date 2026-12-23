## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T02:25:08Z
- Candidate: f9c96c1d1c4fc4897c3f4aa432f4706b8c886e05
- Effort: medium
- Lenses: plan
- Lines: 28
- Digest: 91202732fec56566

1. **P1.** The threat model omits local write failures and incomplete recovery. §5:249, 263, 271, 285. Path: The operator runs `--here` while Windows locks a shortcut, the disk fills, or the process stops between updating repository settings and replacing shortcuts. Evidence: traced `tools/drift.py:542-567` writes settings sequentially and `tools/shortcuts.py:128-161` restores shortcuts through individual writes. Extend the model to cover Windows and WSL, failed restoration, concurrent local runs and interrupted settings updates. Require recovery and read-back tests for each affected destination, including a second interruption during recovery.

2. **P1.** The tested commit does not identify the font that gets published. §5:256, 264, 268, 281, 284. Path: Impossible Fonts publishes a release between the drift comparison, tests and Pages build. Evidence: traced `tools/font.py:137-142` selects the latest release independently, `tools/website.py:297` fetches it whenever no font snapshot is supplied, and `.github/workflows/pages.yml:64` builds without that snapshot. Bind the tested release, archive digest and drawing inventory to publication, or deploy the tested artifact. Test a release change between stages and verify the published character, drawing status and download all belong to the tested release.

3. **P1.** Export coverage can pass when an entire format is missing. §5:257, 267, 273, 282, 291. Path: A change removes a format from the site's export registry or removes a character from a symbol page. Evidence: traced `tools/browser/every.mjs:38-48` derives the formats from the implementation under test and skips unavailable character exports. `tools/drift.py:142-150` accepts a count of drawings alone. Require an independent inventory of expected formats and eligibility from §3, the SDK and the font release. Test missing formats, missing eligible characters, duplicate results and a text-only result presented as complete.

4. **P1.** A detected export defect has no working repair path. §5:262, 278, 282. Path: An error in `site/export.js` produces incorrect output on every build. Evidence: traced `tools/drift.py:146` assigns export defects to a person, while `tests/test_drift.py:565-574` changes the built copy and calls the fixture's rebuild directly. This passes without exercising repair. Separate damaged generated output from defective generator code. Require the real repair command to restore the former and verify it, and require an issue, preservation of the last good publication and a named owner for the latter.

5. **P1.** The previous publication's inventory can disappear before obsolete files are verified. §5:264, 266, 281-282. Path: Pages deploys successfully and the run stops before checking removed URLs, or the previous inventory returns 404. Evidence: traced `.github/workflows/pages.yml:91-92,111` treats 404 as an empty inventory and checks the earlier list after deployment. `tools/drift.py:125-134` subsequently checks only the current build. Persist pending removals across runs until each returns 404. Distinguish a first deployment from a missing inventory, validate the inventory before replacement and test interrupted publication followed by a surviving obsolete page.

6. **P1.** The fifteen-minute live verification limit does not bound the actual scan. §5:258, 273, 280-281. Path: The live host responds slowly across thousands of files or repeatedly times out. Evidence: traced `tools/live.py:30-47,90-105` waits for the entire first scan before consulting the deadline and can start another full scan just before expiry. Require the deadline inside request scheduling and retries, stop outstanding work within the budget, record unfinished files as unreachable and test a slow host without losing independent findings.

7. **P1.** The family map is not proven to control the sync or constrain repairs. §5:249, 254, 273, 287. Path: A maintainer changes an owner, source path, destination or kind in `family.json`. Evidence: traced `tools/sync.py:31,247-249` selects a fixed SDK and `icons/` path. `tools/drift.py:45-59,409-417` checks row structure and accepts `pin` as writable despite the threat model permitting only made or copied files. Require the consumers to use or explicitly refuse inconsistent map values before writing. Test changed destinations, omitted files, overlapping ownership, invalid kinds and preservation of README prose.

8. **P2.** Finding history has conflicting persistence rules and loses individual failures. §5:254, 259, 270, 273, 287-288. Path: GitHub evicts the cache during an outage, or two different links in one guide fail on different runs. Evidence: traced `tools/drift.py:461-476,601-611` stores one timestamp per row and confirmation text for the previous run. The plan first assigns persistence to the issue, then explicitly restarts the clock after cache loss. Specify one durable source of history, track each outstanding finding independently and test eviction, alternating failures, interrupted saves and recovery without premature closure or indefinite postponement.

9. **P2.** A shortcut inspection failure is treated as permission to rewrite shortcuts. §5:260, 271, 285. Path: PowerShell cannot read the desktop or a shortcut is temporarily inaccessible. Evidence: traced `tools/shortcuts.py:176-192` distinguishes drift with exit 1 from refusal with exit 2, while `tools/drift.py:563-566` invokes the writer for either. `tests/test_drift.py:475-486` does not require the writer to remain unused after refusal. Specify distinct equal, changed and unavailable outcomes and test that only confirmed drift initiates a write.

10. **P2.** Guide coverage can silently shrink. §5:259, 272, 286. Path: A contributor adds a guide or README heading, removes a source entry, or changes a linked heading. Evidence: traced `tools/drift.py:175-191,206-223` iterates only registered passages and discards link fragments. The proposed planted source changes cannot detect an omitted passage or broken anchor. Require comparison against an independent inventory of governed documentation, validate local headings and test new, removed and renamed passages alongside `--read` persistence and refusal.

11. **P2.** Legacy font-filter addresses have no specified selected control. §5:269, 284. Path: A programmer opens a saved `?font=yes` address and then changes filters or navigates back. Evidence: traced `site/app.js:103,232,338` accepts `yes` and applies its distinct predicate, but selects a radio only when its value matches the state. `design/SPEC.md:61` supplies no `yes` choice, and `tools/browser/check.mjs:141-142` checks only the result count. Specify a visible, accessible representation of the legacy selection and test changing it, clearing it, reloading and navigating back.

12. **P2.** Publication proof can pass without exercising the workflow's failure decisions. §5:264, 281, 291. Path: A repair pushes successfully but tests fail, main advances, or publication fails after the push. Evidence: traced `tests/test_drift.py:220-237` checks workflow text and matching expressions without executing those decisions. Require behavioural proof that failed tests prevent deployment, superseded website inputs prevent stale publication, push collisions preserve concurrent work, and a later run completes an interrupted publication.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention
