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

Impossible SDK draws on, undisturbed. This side fetches; the SDK needs no change and is never written to.

**Phase:** 1
**Needs:** none
**Surface:** no

**Build order:**

1. Write the sync. Done when: the copy equals the SDK commit it names, file by file.
2. Schedule it. Done when: a new batch arrives without a person.

- [ ] Copy both parts of `icons/` (`manifest.json`, `index.json`, `legacy-aliases.json` and every published SVG) with `tools/sync.py`, from the newest main commit of Impossible SDK whose Build and Icons runs are green, and record the commit and a digest of each file. Done when: two runs give the same bytes, and a missing, changed, extra or linked file is refused by name with the old copy untouched. Cheaper substitute: a copy by hand.
- [ ] Run it every hour in `.github/workflows/sync.yml`: commit a new batch, check it and publish. Done when: a batch pushed to the SDK stands on the website without a person, and two runs at once give one commit. Cheaper substitute: a daily run.
- [ ] Tell drift from news: a file here that differs from the recorded commit is drift and is put back; a newer SDK commit is news and is taken. Done when: a planted edit, a deleted file and a stray file are each repaired in a test, and the run log names them. Cheaper substitute: a check that only reports.
- [ ] Keep a name for good: a symbol renamed or removed in the SDK keeps its address, with a pointer to the new one. Done when: a planted rename and removal still answer at the old address. Cheaper substitute: a dead link.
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
