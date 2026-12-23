## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T08:58:26Z
- Candidate: a7f03bd90b89477c1e0634de724a3409865b5d36
- Effort: medium
- Lenses: plan
- Lines: 18
- Digest: 452f4f57241b551c

1. **P1.** Missing SDK rows can still pass the family check. Section lines 387, 405 and 410 require reverse coverage for pictures, drawings and fonts only. Path: The SDK removes the `symbols/manifest.json`, README, website or guide row while retaining the other rows. Evidence: traced `../SDK/site/family.json:52-63`, `family.json:10-19` and `todo/01-symbols/TODO-01-iodine.md:387-388`. None of those omissions necessarily violates the stated coverage rules or leaves zero rows. Require matching ownership, source, destination and kind for every expected relationship, with deletion and substitution tests for each kind.

2. **P1.** The guide has no authoritative review date. Section lines 392 and 406 require generating and checking the review day from a record that contains only digests. Path: An operator reads the guide, runs the check the following day, or reviews a second source change on the same day. Evidence: traced `docs/sources.json:20-23`, `tools/drift.py:272-283` and `../SDK/tools/site/pages.py:75-85`. Persist the actual review date, specify how same-day rereviews advance the SDK's Git-based comparison, and test both cases across separate runs. Require recovery from interrupted writes between the source record and guide.

3. **P1.** A missing guide directive can escape repair. Section line 406 requires leaving a guide without the line unchanged, although line 392 requires that line on `docs/use.md`. Path: The existing guide receives its first directive, or an editor deletes it. Evidence: traced `todo/01-symbols/TODO-01-iodine.md:392,406` and `../SDK/tools/family_sync.py:384-400`. Explicitly distinguish the opted-in guide from other guides. Test initial insertion, deletion detection, restoration and preservation of unrelated prose.

4. **P1.** The foreign-answer and process isolation requirements lack effective proof. Section lines 382 and 403 test truncation and one environment variable only. Path: The SDK returns valid JSON with missing, duplicate or unexpected rows, an unknown verdict, excessive output or issue markup. A network timeout can also leave Git descendants running. Evidence: traced `../SDK/tools/family_sync.py:143-158,238-256,304-312` and `.github/workflows/drift.yml:60-64`. Require bounded reads of both streams, exact row identity and verdict validation, an environment allowlist, explicit temporary cache and home paths, whole-process-tree termination and cleanup. Test malformed but complete answers, oversized output, issue escaping, additional secret variables and stalled descendants. Include temporary storage and cleanup failures in the threat model.

5. **P2.** The issue lifecycle can conflate independent SDK findings. Section lines 388 and 404 require a test per verdict without specifying persisted identity or simultaneous findings. Path: One SDK row remains unreachable while another recovers, changes its diagnostic text or becomes unreachable later. Evidence: traced `tools/drift.py:523-559,665-675`. Existing confirmation compares diagnostic text, and the elapsed-time record is keyed by the local row, which would be `family` for all SDK findings. Require stable per-relationship confirmation and timing, with tests that reload memory across runs and verify issue creation, update, recovery and closure.

6. **P2.** The publication sequence depends on a commit that has not been made. Section lines 399 and 407 require live verification before line 408 commits the implementation. Path: The operator follows the build order and publishes through the existing Pages workflow. Evidence: traced `.github/workflows/pages.yml:6-15,34-52` and `../SDK/tools/family_sync.py:323-338`. Commit and push the tested Iodine changes before publication, verify the published commit and manifest, then submit the SDK rows. Distinguish verification against the proposed SDK list from verification after adoption on SDK main. The checkpoint must establish that the production check actually judged both new rows.

7. **P2.** The website proof can pass with an incomplete manifest or broken publication trigger. Section lines 391, 401-402 and 410 do not require exact manifest membership, preservation of SDK provenance, or a publication after a commit that changes no page. Path: A documentation-only push advances main without starting Pages, or the manifest writer omits an existing asset. Evidence: traced `.github/workflows/pages.yml:7-9`, `tools/website.py:49,169-171,210`, `tools/drift.py:130-144,659-664` and `../SDK/tools/family_sync.py:335-341`. Assert exact file-set equality with the stated exclusions, inclusion of `site.json` in `data/files.json`, distinct SDK and Iodine commits, and a repair run that requests publication for an older live commit and stops requesting it after read-back.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention

- Planned: gap 1, the rows are compared exactly with what the tools here do, in 8a3fc5fa46d5
- Planned: gap 2, the day stands in the line alone and of= follows the record, in 8a3fc5fa46d5
- Planned: gap 3, the guides that carry the line are listed and a missing one is found, in 8a3fc5fa46d5
- Planned: gap 4, bounded streams, a list of the environment and a process group, each tested, in 8a3fc5fa46d5
- Planned: gap 5, each place has its own memory, in 8a3fc5fa46d5
- Planned: gap 6, commit, push, publish, judge with the new list, then the pull request, in 8a3fc5fa46d5
- Planned: gap 7, exact names in site.json and a publication for an older commit, in 8a3fc5fa46d5

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: claude
- Writer model: claude-opus-5-6
- Run: 2026-12-23T09:13:01Z
- Candidate: 5aa21decbf71389433f6e9de12c9dabdc9988f47
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 37
- Digest: 2e667f2f3af81104

## Adversarial: needs-attention

1. **P2.** The SDK process can leave temporary exports behind. `tools/family.py:41,48` preserves the caller's `TMPDIR` and inherits the repository working directory. Path: The SDK judges the README while a network operation stalls or the process reaches its timeout. Evidence: traced `../SDK/tools/family_sync.py:438` creates its export using the system temporary directory. The group kill at `tools/family.py:57` prevents normal cleanup, and the outer temporary directory at `tools/family.py:88` does not contain that export. Set both `TMPDIR` and the working directory to the disposable folder.

2. **P2.** Cancellation can orphan the SDK process tree. `tools/family.py:48-60` starts a separate session but relies on Python executing `finally` to terminate it. Path: The operator terminates the drift process with SIGTERM, or automation cancels the running job. Evidence: traced the subprocess launch and cleanup at `tools/family.py:48-60`. Default SIGTERM termination bypasses the cleanup, and the new session separates the descendants from the original process group.

## Integration: needs-attention

1. **P1.** Independent outages share an issue and retain recovered findings. `tools/drift.py:595-620` calculates the earliest outage across relationships, includes every unreachable relationship in the issue, and skips updates whenever an issue already exists and the row remains unseen. Path: Two SDK relationships become unreachable at different times, then the first recovers. Evidence: ran `PYTHONPATH=tools python3 -B` with `remember()` and `issues()` against an in-memory GitHub adapter. With A unreachable at hour 0 and B at hour 18, the issue contained both at hour 24. At hours 30 and 42 it still contained A and B despite A having recovered. B was reported 18 hours early and A remained incorrectly reported.

## Source-defect: needs-attention

1. **P1.** A full-copy relationship can silently become a partial copy. `tools/drift.py:210` compares only kind, owner, source and destination. Path: An SDK maintainer adds `"part": true` to the `symbols/regular` row, an existing supported SDK configuration. Evidence: ran `PYTHONPATH=tools python3 -B` with the SDK's local family list, the two proposed relationships and that field added to the regular-symbol row. `of_family()` returned `[]`. At `../SDK/tools/family_sync.py:290-299`, partial copies allow owner files to be absent from the consumer. The local comparison therefore accepts a materially weaker relationship.

## Consistency: needs-attention

1. **P3.** Guide repair can leave duplicate directives. `tools/drift.py:50,329-331` recognizes only a directive at byte zero with an LF terminator. Reproduce by inserting a blank line before the existing directive and running `--read docs/use.md`. The new directive is prepended while the old one survives. The guide check at `tools/drift.py:234` accepts the result.

## Quality: needs-attention

1. **P2.** The same-day rereading test can pass without exercising same-day rereading. `tests/test_family.py:228-246` compares the checked-in guide's date with the current clock. Path: CI runs on any day after the recorded review date. Evidence: traced `tools/drift.py:314,331` and `tests/test_family.py:230-245`. The date alone changes the generated directive, so removing the source digests from its calculation can still satisfy the final inequality. Freeze the clock and perform both readings on that date.

2. **P3.** The expected SDK rows are generated by the implementation under test. `tests/test_drift.py:32` constructs `ROWS` from `drift.relations()`, and `tests/test_family.py:115-123` feeds them back into the comparison. An incorrect source path that preserves the count passes the equality test. Use an independently specified fixture for the expected relationships.

## Optimization: approve

No measured performance target violation identified.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: findings
LENS quality: findings
LENS optimization: clean

HIGHEST: P1
OVERALL: needs-attention

## Writer note: what became of the plan review

- Implemented: gap 1, the rows are compared exactly with what the tools do, in dd53bdcd13fc at tools/drift.py:200; `test_family.Compared` -> pass
- Implemented: gap 2, the day stands in the line alone and of= follows the record, in dd53bdcd13fc at tools/drift.py:312; `test_family.Compared` -> pass
- Implemented: gap 3, a listed guide without the line is found and gets it, in dd53bdcd13fc at tools/drift.py:233; `test_family.Compared` -> pass
- Implemented: gap 4, a bounded answer of a fixed shape from a process without secrets that ends as a group, in dd53bdcd13fc at tools/family.py:58; `test_family.Asked` -> pass
- Implemented: gap 5, each place has its own memory and issue, in dd53bdcd13fc at tools/drift.py:584; `test_family.Compared` -> pass
- Implemented: gap 6, commit and push and publication come before the pull request, in dd53bdcd13fc at tools/family.py:1; `tools/family.py with the new list` -> pass
- Implemented: gap 7, site.json holds exactly the files less svg/ and an older commit asks for a publication, in dd53bdcd13fc at tools/website.py:216; `test_website.Commit` -> pass

## Writer note: what became of the round

- Implemented: gap 1, the process works in the thrown-away folder and its temporary files stand there, in dd53bdcd13fc at tools/family.py:62; `test_family.Asked` -> pass
- Implemented: gap 2, a program that is told to end cleans up first, in dd53bdcd13fc at tools/family.py:46; `test_family.Asked` -> pass
- Implemented: gap 3, each place is a row and an issue of its own, in dd53bdcd13fc at tools/drift.py:584; `test_family.Compared` -> pass
- Implemented: gap 4, what else a row says is compared, in dd53bdcd13fc at tools/drift.py:212; `test_family.Compared` -> pass
- Implemented: gap 5, a guide has the line once and --read takes out every other, in dd53bdcd13fc at tools/drift.py:332; `test_family.Compared` -> pass
- Implemented: gap 6, the clock stands still in the test of a second reading, in dd53bdcd13fc at tests/test_family.py:276; `test_family.Compared` -> pass
- Implemented: gap 7, the rows a test expects are written out, in dd53bdcd13fc at tests/test_drift.py:32; `test_family.Compared` -> pass
