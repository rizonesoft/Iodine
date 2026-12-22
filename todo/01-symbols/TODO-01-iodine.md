---
schema_version: 1
id: iodine
domain: 01-symbols
status: active
title: "TODO-01 -- Iodine"
---

# TODO-01 -- Iodine

> **Goal:** Every interface symbol of Impossible OS can be browsed, searched and exported, and always equals what Impossible SDK drew.

> **Current state:** Started 2026-12-22. The repository holds the shared tooling and this plan. The symbols are in Impossible SDK (`icons/`), which goes on drawing them.

## Inputs

- Operator, 2026-12-22: a repository of its own for the glyphs, named after the font, with the treatment of the other repositories, a website that looks and works almost like Lucide's icons (browse, view, search, export as code, SVG, PNG), links between all of them, drift detection and automatic repair. The SDK's work on the glyphs stays uninterrupted; this side adds the sync.
- Impossible SDK `icons/README.md`, `icons/manifest.json` and `icons/index.json`: what a symbol is and what is known of it.
- Impossible Fonts `families/iodine/docs/README.md`: the font, and which symbols it has approved.

## Outcome

- A person finds a symbol by what it means and leaves with it in the form they need.
- A symbol finished in the SDK appears here without anyone doing anything.

**Adjacency:** all=not-applicable (a website over a copy that Impossible SDK owns)

**Adjacency rationale:** Nothing else is recorded.

## Implementation Order

| Order | Section | Deliverable | Depends On | Status |
| ----- | ------- | ----------- | ---------- | ------ |
| 1 | §1 | Copy of the symbols that repairs itself | -- | [ ] |
| 2 | §2 | Browser of all symbols | §1 | [ ] |
| 3 | §3 | Exports | §2 | [ ] |
| 4 | §4 | README, docs and website address | §2 | [ ] |
| 5 | §5 | Drift detection and repair of everything published | §3, §4 | [ ] |

## 1. Copy of the symbols that repairs itself

> **Started:** 2026-12-22T19:23:29Z

Impossible SDK draws on, undisturbed. This side fetches; the SDK needs no change and is never written to.

**Phase:** 1
**Needs:** none
**Surface:** no
**Threat model:** Linux (WSL and GitHub's runner), Python 3.13 or newer, git and `gh`. Two runs at once, on one machine or two, are expected, and so is a run killed at any point, a full disk and no network. What the SDK's repository holds is input from outside: names, JSON and SVG are checked before anything is replaced. People who may push to this repository are trusted, but slip: a hand edit, a deletion, a stray file or a link inside `symbols/` is expected and repaired. A person who may push and forges the record on purpose is outside the model.

**Corrected 2026-12-22:** the section asked for a website and for old addresses before §2 builds a website. The record of old names stays here; §2 makes the pages from it and publishes after a sync. The SDK's Icons run starts only when `icons/` or its check changes, so "Icons is green" is read from the newest Icons run over the same `icons/` tree. A workflow that runs this repository's own tests was missing and is added.

What it writes, in `symbols/`: `manifest.json`, `index.json`, `legacy-aliases.json`, `regular/`, `filled/`, `accent/` and `more/` with the same three, all byte for byte; `moved.json`, old names and where they lead; and `sync.json`, the SDK commit and the SHA-256 of every other file. The new copy is built whole in `build/`, checked, and exchanged with the old one in one step, so a run that stops leaves the old copy or the new one, never a mixture. `build/sync.lock` keeps a second run on the machine out, and a push that loses a race starts again from the new `main`.

**Build order:**

1. Write the sync, `tools/sync.py`. Done when: the copy equals the SDK commit it names, file by file.
2. Write the workflows `.github/workflows/sync.yml` and `.github/workflows/tests.yml`. Done when: a new batch arrives without a person.

- [ ] Choose the commit in `tools/sync.py`: the newest commit of the SDK's `main` whose newest Build run is green and whose `icons/` tree has a green newest Icons run, and never one older than the commit recorded here. Done when: tests with recorded answers pass over a red, a cancelled, a running and a missing run, keep the present commit when nothing newer is green, and refuse with exit 2 and the copy untouched when GitHub does not answer. Cheaper substitute: the newest commit, green or not.
- [ ] Read that commit with git and check it in `tools/sync.py`: the drawings must be exactly those `index.json` names, in both parts, styles and sizes. Done when: a missing, an extra, a linked and a damaged file, a name that differs only in case or is no plain name, a broken JSON file, a symbol both files describe differently, and an SVG with anything but plain paths are each refused by name with exit 2 and the old copy untouched. Cheaper substitute: a copy of the folder unread.
- [ ] Write `symbols/` with `symbols/sync.json` in one exchange. Done when: two runs give the same bytes, a run killed before, between and after the writes leaves a whole copy that the next run accepts, and a second run on the machine waits for the lock. Cheaper substitute: files written over the old ones one at a time.
- [ ] Tell drift from news in `tools/sync.py`: a file in `symbols/` that differs from the recorded commit is drift and is put back, a newer green commit is news and is taken. Done when: a planted edit, a deleted file, a stray file, a link and an edited `sync.json` are each repaired in a test and named in the log, also when there is no news. Cheaper substitute: a check that only reports.
- [ ] Keep every name that was ever published in `symbols/moved.json`, with the present name of a renamed symbol, or `null` for one that is gone. A rename is a new name with the same code point, else the same drawing, else the one new name that a Fluent name of the old symbol leads to. Done when: a planted rename of each kind and a removal are recorded, a rename of a rename leads to the last name, a name that comes back leaves the record, and a damaged `moved.json` is restored from the history of this repository. Cheaper substitute: a dead link.
- [ ] Commit and push a changed copy with `tools/sync.py --push`. Done when: two clones that sync the same batch into one repository leave one commit, only files in `symbols/` are in it, and a run without a change makes none. Cheaper substitute: a push that fails when it loses the race.
- [ ] Run it every hour in `.github/workflows/sync.yml`, one at a time, and by hand. Done when: a run started by hand on GitHub is green, names the commit, and leaves the copy as it was when there is no news. Cheaper substitute: a daily run.
- [ ] Run `python3 -m unittest discover -s tests` and the plan check on every push in `.github/workflows/tests.yml`. Done when: its run of this section's commit is green. Cheaper substitute: tests run by hand.
- [ ] Commit: `sync: symbols of Impossible SDK, copied and repaired`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

## 2. Browser of all symbols

Looks and works almost like lucide.dev/icons (operator, 2026-12-22), in the look of the Impossible family. Our own design and code: no file, text or artwork of Lucide is copied.

**Phase:** 1
**Needs:** none
**Surface:** yes
**Fidelity:** the family's website style; the way of working of lucide.dev/icons, with nothing copied from it.
**Job:** find a symbol by what it means and see it exactly as drawn.
**Treatment:** one page with the grid as its picture; quiet controls around it.
**Chrome:** family header, search, filters, settings for all symbols, grid and a detail panel.

**Build order:**

1. Design it at desktop and phone width, light and dark. Done when: the frames stand in `design/`.
2. Build it from the copy. Done when: every symbol is on the page.

- [ ] Show every symbol in a grid that stays quick: only what is in view is drawn. Done when: all symbols of the copy are reachable, the first picture stands within a second on a throttled connection and scrolling drops no frame in the recorded trace. Cheaper substitute: pages of a hundred.
- [ ] Search as one types, in names, meanings, roles, Fluent names and Segoe names and code points, with small typing errors forgiven. Done when: twenty recorded searches each have the expected symbol among the first five, within 50 ms of the key. Cheaper substitute: names alone.
- [ ] Filter by role, style (Regular, Filled, Accent) and whether the font has it; the address keeps search, filter and symbol. Done when: a copied address opens the same view. Cheaper substitute: a filter lost on reload.
- [ ] Change size, colour, accent colour, style and direction for all symbols at once; 16 and 20 pixel drawings are shown as drawn, never scaled into each other. Done when: each setting is seen in the grid and in the export. Cheaper substitute: settings for one symbol.
- [ ] Open a symbol with a large pixel view, both grids, its styles, names, meaning, code point and related symbols, on a page of its own that search engines can read. Done when: every symbol has its page in the sitemap. Cheaper substitute: a panel without an address.
- [ ] Everything works by keyboard, by touch and with a screen reader. Done when: the axe check has no finding in both themes and a recorded keyboard run opens, exports and closes a symbol. Cheaper substitute: mouse alone.
- [ ] Keep the old address of every name in `symbols/moved.json`: a page that leads to the present symbol, or says that it is gone. Done when: a planted rename and removal still answer at the old address in the built site. Cheaper substitute: a dead link.
- [ ] Publish the site in `.github/workflows/pages.yml`, on a push and after a sync that brought a new batch. Done when: every symbol stands on `https://iodine.impossibleos.co/` and a batch taken by `sync.yml` is published without a person. Cheaper substitute: a publish by hand.
- [ ] Commit: `site: browser of all symbols`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

## 3. Exports

What a person sees is what they get: the size, colour and style they chose.

**Phase:** 1
**Needs:** none
**Surface:** yes
**Fidelity:** the files and code equal the drawing shown.
**Job:** leave with the symbol in the form one needs.
**Treatment:** part of the detail panel of section 2 and of its selection bar.
**Chrome:** copy and download for each kind; nothing else.

**Build order:**

1. Write one function for each kind. Done when: its result is checked by reading it back.
2. Put them on the symbol and on a selection. Done when: copy and download both work.

- [ ] Copy or download SVG, as drawn and tidied for a page. Done when: the exported file renders equal to the SDK drawing at 16 and 20 pixels. Cheaper substitute: the raw file alone.
- [ ] Save PNG at 16 to 512 pixels, with a clear or a chosen background, and ICO with the sizes of Windows. Done when: each file is read back at the right size, and 16 and 20 equal the pixels of the SDK. Cheaper substitute: one size.
- [ ] Copy code: C for Impossible UI (`im_icon`), HTML, CSS with the font, a data address, React, Vue and Svelte, and the character for XAML and Win32 where a code point exists. Done when: each piece is compiled or run in a test, and a symbol the font lacks offers no font code. Cheaper substitute: C alone.
- [ ] Choose many symbols and take them as one ZIP, one SVG sprite or a JSON list, and offer the whole set and the font of the latest Impossible Fonts release. Done when: the ZIP opens in Windows and holds exactly the choice, with the licence. Cheaper substitute: one at a time.
- [ ] Write `docs/use.md`: how each export is used. Done when: each example in it is run by a test. Cheaper substitute: a list of buttons.
- [ ] Commit: `site: exports`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

## 4. README, docs and website address

The treatment of the SDK, Fonts, Brand and OS repositories. Impossible SDK owns the shared kit; what it lacks for a symbol site is written here and offered to it.

**Phase:** 1
**Needs:** none
**Surface:** no

**Build order:**

1. Write what only this repository can say. Done when: a newcomer finds and uses a symbol from the README.
2. Publish. Done when: the address answers over HTTPS.

- [ ] Finish `README.md`: light and dark banner from Impossible Brand, badges, pictures of the real website in both themes, computed counts, licence. Done when: no count, version or status is typed by hand. Cheaper substitute: a plain README.
- [ ] Publish at `https://iodine.impossibleos.co/` with social card, sitemap and 404. GitHub Pages, the claim of the address and DNS are set since 2026-12-22. Done when: the live copy equals the build byte for byte. Cheaper substitute: the github.io address.
- [ ] Link the family from its one shared list, and ask the SDK, Fonts, Brand and OS to link here. Done when: each of the five sites and READMEs links the others, read from the live pages. Cheaper substitute: links from here alone.
- [ ] Commit: `docs: README, docs and address`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

## 5. Drift detection and repair of everything published

§1 holds the copy of the drawings. This section holds everything made from it.

**Phase:** 1
**Needs:** none
**Surface:** no

**Build order:**

1. Compare. Done when: each planted drift is found.
2. Repair. Done when: it is gone without a person.

- [ ] Compare exports, counts, pictures, README parts, the family links, the GitHub description and topics, and the live website with their sources every six hours. Done when: one planted drift of each kind is found by name. Cheaper substitute: the website alone.
- [ ] Repair what is generated: make it again, commit only generated files, publish and check the live copy. Done when: each planted drift is repaired in a test, a second run changes nothing, and a failed repair leaves the old state and a red run. Cheaper substitute: a report.
- [ ] Compare the symbols with the font of the latest Impossible Fonts release, and show on each page whether the font has the present drawing. Done when: a missing and an older glyph are told apart, and the difference is shown and never repaired here. Cheaper substitute: a note in the README.
- [ ] Open one issue for what a machine cannot repair, and close it when it is gone. Done when: a planted case opens one issue, not two, and closes it. Cheaper substitute: a red run alone.
- [ ] Commit: `tools: drift detection and repair`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

## Verification

- Ten people's questions ("the one for saving", "a bell that is off") each lead to the right symbol on the live website.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
