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
| 1 | §1 | Copy of the symbols that repairs itself | -- | [x] |
| 2 | §2 | Browser of all symbols | §1 | [x] |
| 3 | §3 | Exports | §2 | [x] |
| 4 | §4 | README, docs and website address | §2 | [x] |
| 5 | §5 | Drift detection and repair of everything published | §3, §4 | [x] |
| 6 | §6 | Speed and resource limits | §3 | [x] |
| 7 | §7 | Rows of the family list, read and answered here | §5 | [x] |
| 8 | §8 | The row of the website in the family list | §7 | [ ] |

## 1. Copy of the symbols that repairs itself

> **Started:** 2026-12-22T19:23:29Z

Impossible SDK draws on, undisturbed. This side fetches; the SDK needs no change and is never written to.

**Phase:** 1
**Needs:** none
**Surface:** no
**Threat model:** Linux (WSL and GitHub's runner), Python 3.13 or newer, git and `gh`. Two runs at once, on one machine or two, are expected, and so is a run killed at any point, a full disk and no network. What the SDK's repository holds is input from outside: names, JSON and SVG are checked before anything is replaced. People who may push to this repository are trusted, but slip: a hand edit, a deletion, a stray file or a link inside `symbols/` is expected and repaired. A person who may push and forges the record on purpose is outside the model.

**Corrected 2026-12-22:** the section asked for a website and for old addresses before §2 builds a website. The record of old names stays here; §2 makes the pages from it and publishes after a sync. The SDK's Icons run starts only when `icons/` or its check changes, so "Icons is green" is read from the newest Icons run over the same `icons/` tree. A workflow that runs this repository's own tests was missing and is added.

Within that model the sync also holds with two runs that carry different batches, a push whose answer is lost, and a link in place of a file, a folder or `symbols/` itself; no link is ever followed or its target touched.

**Corrected 2026-12-22, after the plan review:** the record carries a seal and is itself restored from history; only pushes to `main` count as green; the shape of the three JSON files and of a drawing is written out; full disk, links at every level, different batches at once, a lost answer and local work are tested; and `sync.yml` runs `tests.yml` on what it pushed, because GitHub starts nothing for a push of its own token.

What it writes, in `symbols/`: `manifest.json`, `index.json`, `legacy-aliases.json`, `regular/`, `filled/`, `accent/` and `more/` with the same three, all byte for byte; `moved.json`, old names and where they lead; and `sync.json`, the SDK commit, the SHA-256 of every other file and a seal over the record. The new copy is built whole in `build/symbols.new`, read back, and exchanged with the old one in one step (`renameat2`), so a run that stops or fails leaves the old copy or the new one, never a mixture; a leftover in `build/` is thrown away by the next run. `build/sync.lock` keeps a second run on the machine out.

A record whose seal does not fit is not trusted: the newest whole record in the history of this repository, with its `moved.json`, stands in, and its commit and names count. Without any record, and none in history, it is a first copy. With a history that holds no whole record the run refuses.

What it accepts from the SDK: `index.json` is a list of symbols with a plain name, a role and a meaning, styles in the order Regular, Filled, Accent and always Regular, sizes that include 16 and 20, `mirror`, a code point or `null` that stands once, and Fluent names. `manifest.json` lists the first part, whose rows agree with it; every other symbol is of the second part in `more/` and has no code point. Aliases lead to symbols that are there. A drawing has only `svg`, `defs`, `mask`, `rect`, `g` and `path`, only the known attributes with known values, whole path commands `M L H V A C Z`, the size its name says, and masks that are there.

`--push` works in a worktree of its own in `build/`, made from the newest `main` of GitHub, so the operator's index, files and unpushed commits are never touched. A push that loses the race starts again from the new `main`, choice of commit and old names included.

**Build order:**

1. Write the sync, `tools/sync.py`. Done when: the copy equals the SDK commit it names, file by file.
2. Write the workflows `.github/workflows/sync.yml` and `.github/workflows/tests.yml`. Done when: a new batch arrives without a person.

- [x] Choose the commit in `tools/sync.py`: the newest commit of the SDK's `main` whose newest Build run is green and whose `icons/` tree has a green newest Icons run, counting only runs of pushes to `main`, and never one older than the commit recorded here. Done when: tests with recorded answers pass over a red, a cancelled, a running and a missing run and a newer red Icons run over the same tree, ask for pushes to `main` alone, keep the present commit when nothing newer is green, and refuse with exit 2 and the copy untouched when GitHub does not answer. Cheaper substitute: the newest commit, green or not.
- [x] Read that commit with git and check it in `tools/sync.py`: the drawings must be exactly those `index.json` names, in both parts, styles and sizes. Done when: a missing, an extra, a linked and a damaged file, a name that differs only in case or is no plain name, a broken JSON file, a symbol both files describe differently, a wrong field of each kind, a dangling alias, and an SVG with a script, an event, a style, an unknown path command, a wrong size or a missing mask are each refused by name with exit 2 and the old copy untouched. Cheaper substitute: a copy of the folder unread.
- [x] Write `symbols/` with `symbols/sync.json` in one exchange. Done when: two runs give the same bytes, a run killed and a disk full before, during and after the writes and at the exchange leave a whole copy that the next run accepts, on a first copy and over an old one, and a second run on the machine waits for the lock. Cheaper substitute: files written over the old ones one at a time.
- [x] Tell drift from news in `tools/sync.py`: a file in `symbols/` that differs from the recorded commit is drift and is put back, a newer green commit is news and is taken. Done when: a planted edit, a deleted file, a stray file and folder, a link in place of a file, a style folder and `symbols/` itself, and an edited, truncated and deleted `sync.json` are each repaired in a test and named in the log, also when there is no news, and what a link led to is unchanged. Cheaper substitute: a check that only reports.
- [x] Keep every name that was ever published in `symbols/moved.json`, with the present name of a renamed symbol, or `null` for one that is gone. A rename is a new name with the same code point, else the same drawing, else a shared Fluent name; a sign that fits several symbols counts only when one of them is new in this batch, and otherwise leads nowhere. Done when: a planted rename of each kind and a removal are recorded, two symbols with one drawing are told apart or lead nowhere, a rename of a rename leads to the last name, a name that comes back leaves the record, and a damaged `moved.json` is restored from the last whole record in history, past later commits of drift. Cheaper substitute: a dead link.
- [x] Commit and push a changed copy with `tools/sync.py --push`. Done when: two clones that sync the same batch into one repository leave one commit, a clone with an older batch never takes the newer one back, a commit someone else pushed meanwhile stays, a lost answer makes no second commit, only files in `symbols/` are in it, staged work and unpushed commits of the checkout are untouched, and a run without a change makes none. Cheaper substitute: a push that fails when it loses the race.
- [x] Run it every hour in `.github/workflows/sync.yml`, one at a time, and by hand, with the whole history and `contents: write`. Done when: a run on GitHub takes a newer batch over an older copy and a fresh clone holds the recorded commit file by file, a second run changes nothing, and a refusal makes the run red. Cheaper substitute: a daily run.
- [x] Run `python3 -m unittest discover -s tests`, `scripts/todo-graph.py validate` and `plan --check` in `.github/workflows/tests.yml` on every push, and as a part of each run of `sync.yml`, on the very commit it pushed. Done when: its run of a commit made by `sync.yml` is green with more than no test, and a failing test makes the step fail. Cheaper substitute: tests run by hand.
- [x] Commit: `sync: symbols of Impossible SDK, copied and repaired`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-22 | §1 | ffd321eba7d9d9e6f82b9793385f6a6d631ba365
> **Review:** `docs/reviews/d01-t01-s1.json`

## 2. Browser of all symbols

> **Started:** 2026-12-22T19:36:26Z

Looks and works almost like lucide.dev/icons (operator, 2026-12-22), in the look of the Impossible family. Our own design and code: no file, text or artwork of Lucide is copied.

**Phase:** 1
**Needs:** none
**Surface:** yes
**Fidelity:** `design/SPEC.md`
**Job:** find a symbol by what it means and see it exactly as drawn.
**Treatment:** one page with the grid as its picture; quiet controls around it.
**Chrome:** family header, search, filters, settings for all symbols, grid and a detail panel.
**Threat model:** the build runs on Linux with Python 3.13 or newer; the browser tests need Node 24 and Chromium. One build at a time writes one folder. Names, meanings and drawings come from `symbols/`, which §1 checked, and are escaped again on their way into a page. The address and the search field hold whatever a visitor or a foreign link puts there; it is never run or shown as markup. Readers use current Chrome, Edge, Firefox and Safari, with or without scripts, by mouse, touch, keys and screen reader, on slow and lost connections. The font list comes from the latest release of Impossible Fonts over HTTPS; without it the build fails and the old site stays.

**Corrected 2026-12-22:** the design is written out in `design/SPEC.md`; each item names its files; publishing and old addresses came here from §1. The style filter and the style setting are one control, because a symbol without a Filled drawing cannot be shown Filled. Settings live in the address, so one address holds the whole view. Exports of a size, a colour and a style are §3's; here the settings change the grid, the panel and the symbol's page.

**Corrected 2026-12-22, after the plan review:**

- The site is built in a folder beside its place, read back, and exchanged with the old one in one step; a build that is stopped, or meets a full disk, leaves the old site, and the next build throws its leftover away. The builder is `tools/website.py`, because `site` is a module of Python itself.
- Sizes 20, 40, 60 and 80 use the 20 pixel drawing; 16, 32, 48 and 64 the 16 pixel one. Cells grow with the size.
- Each drawing in the data is compared with the SDK's file, all of them; pixels are compared in the browser for both sizes, all styles, both parts, masks and flipped symbols.
- The address and the search get hostile values in a test; what is valid beside them stays.
- Data that is lost, damaged, refused or of another batch than the page shows "Try again" beside a list that works without scripts. Every data file carries its batch, so no old name ever stands over a new drawing.
- Without scripts, or when the script does not load, the settings and the search are not there and the first 160 symbols and the list are.
- History: opening, closing and a related symbol are steps; search, settings, previous and next replace the step. A filter that leaves the open symbol out keeps it open, without previous and next.
- Settings change the grid. In the panel the style, the colours and the direction count too; it always shows both drawings. The page of a symbol shows it as published. The style shown large is chosen there as well.
- The font list is read from the release's own archive after its digest is compared; one reading serves the whole build and its version stands on the page.
- Checked in Chromium, Firefox and WebKit (Edge is Chromium, Safari is WebKit): search, filters, pixels, colours, direction, keys, touch, history, theme and the three layouts.

**Build order:**

1. Design it at desktop and phone width, light and dark. Done when: the frames stand in `design/`.
2. Build the pages from the copy with `tools/website.py`. Done when: every symbol is on the page and has a page.
3. Make it work with `site/app.js` and `site/search.js`. Done when: the browser tests pass.
4. Publish. Done when: the address shows every symbol.

- [x] Draw the frames of `design/SPEC.md` with real symbols: `design/desktop-light.png`, `design/desktop-dark.png`, `design/phone-light.png` and `design/phone-dark.png`. Done when: each shows the grid and a chosen symbol. Cheaper substitute: words alone.
- [x] Build the site with `tools/website.py --out <folder>` from `symbols/` and the templates in `site/`: the browser, the list of all symbols `/icons/`, a page for each symbol, `404.html`, `robots.txt` and `sitemap.xml`. Done when: two builds give the same bytes, every symbol has one page with its own title, description and both drawings and stands in the sitemap, and no link inside the site is dead. Cheaper substitute: a panel without an address.
- [x] Read which code points the font has from the latest release of Impossible Fonts in `tools/font.py`. Done when: a test with a small release tells a symbol that is in the font from one that is not, and a damaged or missing release fails the build by name. Cheaper substitute: every symbol with a code point called "in the font".
- [x] Show every symbol in a grid that stays quick in `site/app.js`: only what is in view is drawn. Done when: all symbols of the copy can be scrolled to, the first picture stands within a second at 1.6 Mbit/s and 150 ms, and in a recorded scroll through the whole grid no script task is longer than 50 ms. Cheaper substitute: pages of a hundred.
- [x] Search as one types in `site/search.js`, in names, meanings, roles, Fluent names, Segoe names, old names and code points, with small typing errors forgiven and common other words in `site/words.json` ("bell", "trash", "gear"). Done when: twenty recorded searches in `tests/searches.json` each have the expected symbol among the first five, within 50 ms of the key. Cheaper substitute: names alone.
- [x] Filter by role, style (Regular, Filled, Accent) and whether the font has it, with counts, and keep search, filters, settings and symbol in the address. Done when: a copied address opens the same view, Back undoes the opening of a symbol, an unknown value is ignored, and an empty result offers to drop what empties it. Cheaper substitute: a filter lost on reload.
- [x] Change size, colour, accent colour, style and direction for all symbols at once; 16 and 20 pixel drawings are shown as drawn, never scaled into each other. Done when: a browser test sees each setting in the grid and in the panel, and each size uses the drawing it is a whole multiple of. Cheaper substitute: settings for one symbol.
- [x] Open a symbol with a large pixel view of both drawings, its styles, names, meaning, code point and related symbols, the same in the panel and on its page `/icons/<Name>/`. Done when: a test compares the two, the pixel view of `Save` at 16 has the pixels Chromium gives the SDK's file, and both work without scripts as far as `design/SPEC.md` says. Cheaper substitute: a panel with other content than the page.
- [x] Keep the old address of every name in `symbols/moved.json`: a page that leads to the present symbol, or says that it is gone. Done when: a planted rename and removal still answer at the old address in the built site. Cheaper substitute: a dead link.
- [x] Everything works by keyboard, by touch and with a screen reader. Done when: `tools/browser/check.mjs` finds no axe fault on the browser with and without panel, a symbol's page, the list and the 404, at desktop and phone width in both themes, sees a planted fault, and a recorded keyboard run finds, opens and closes a symbol and comes back to its cell. Cheaper substitute: mouse alone.
- [x] Publish with `.github/workflows/pages.yml` on a push and after a sync that brought a new batch, once the tests of the built site pass. One run builds, tests in Chromium, Firefox and WebKit, and deploys that very folder; runs wait for each other, and each takes the newest `main` when it starts, so an old one never comes back. Done when: every symbol stands on `iodine.impossibleos.co`, a run started by `sync.yml` published a batch without a person, the live batch is that of the build, and a failing browser test in a trial run deploys nothing. Cheaper substitute: a publish by hand.
- [x] Commit: `site: browser of all symbols`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-23 | §2 | d69249f79ddb84e815aba4ce1142b66bf6058ba0
> **Review:** `docs/reviews/d01-t01-s2.json`

## 3. Exports

> **Started:** 2026-12-22T20:42:00Z

What a person sees is what they get: the size, colour and style they chose.

**Phase:** 1
**Needs:** none
**Surface:** yes
**Fidelity:** `design/SPEC.md`
**Job:** leave with the symbol in the form one needs.
**Treatment:** part of the detail panel of section 2 and of its selection bar.
**Chrome:** copy and download for each kind; nothing else.
**Threat model:** everything is made in the visitor's own browser from the data of the page; nothing is sent anywhere. Names come from `symbols/`, which §1 checked, colours and sizes only from the known values of §2, so no text of a visitor gets into a file or into code. A refused clipboard, a lost connection and a browser without scripts are expected; the pages of §2 work without them. Readers use current Chrome, Edge, Firefox and Safari, by mouse, touch, keys and screen reader. The tests run on Linux with Python 3.13, Node 24 and clang.

**Corrected 2026-12-22, before and after the plan review:**

- Expected besides, after the plan review: a browser that takes no pictures, a picture that cannot be made, drawings that do not load, a blocked download and a very large choice. Each says what happened, keeps the choice and can be tried again. A browser does not tell a page whether a file reached the disk, so the page says that it was handed over, not that it is saved.
- One module, `site/export.js`, makes every kind from the drawing and the settings; the panel, a symbol's page and the selection call it. It draws nothing itself: a drawing comes from the data of §2.
- The export has a size of its own: at first that of the settings, or 20 on a symbol's page, and then any of 16, 20, 24, 32, 40, 48, 60, 64, 80, 96, 128, 256 and 512. 20, 40, 60 and 80 use the 20 pixel drawing, all others the 16 pixel one, as in §2. Only 24 is no whole multiple; it is the 16 pixel drawing one and a half times as large, and the page says so.
- "As drawn" is the SDK's own file, byte for byte. The build publishes all of them, `/svg/<style>/<Name>.svg` and `<Name>.20.svg`, so each has an address of its own and is a plain link that works without scripts. "For a page" has the chosen size and colours, takes the colour of the text when none was chosen, needs no `xmlns` and has masks with names of their own.
- In an Accent drawing the part named accent gets the chosen accent colour, or `#0078D4` when none was chosen, because a file has no theme.
- The direction counts: right to left gives the flipped drawing of a symbol that flips.
- C names the drawing, because `im_icon_draw` chooses it by size and would take the 20 pixel one at 32: `im_icon_draw_grid` with `IM_ICON_GRID_16` or `IM_ICON_GRID_20`. The identifiers come from the SDK's own `icons/index.json`, field `c`, which `tools/sync.py` checks, never from a rule of our own; until a batch has the field, C is not offered, and the tests prove the code with the names of five drawings against the SDK's headers at the recorded commit. A symbol of the second part also gets its header and `im_icon_add_more()`.
- The selection is a choice of names, kept while one searches and filters, and not in the address. "Choose" turns it on; then a click, a tap, Enter or Space chooses a cell or lets it go, Shift with a click or an arrow takes the range from the last one, "All shown" takes what the search shows. The bar says how many are chosen and how many of them the filters hide. Escape closes an open symbol first, then leaves the choice and goes back to the cell; Ctrl+K works on.
- A chosen symbol without the chosen style is never swapped in silence: the bar says how many have no such drawing before the export, and those come in Regular, named so in the list.
- What a selection gives: ZIP, `<style>/<Name>.svg` and `<Name>.20.svg` as drawn, `LICENSE.txt` and `symbols.json`; sprite, one `<symbol id="<Name>">` each with the drawing of the chosen size and masks named after the symbol; JSON, a list with name, meaning, role, code points, style and both drawings, with the SDK commit.
- Actions: every code and SVG is copied or saved as a file; PNG is copied as a picture or saved; ICO, ZIP and sprite are saved only, because no clipboard takes them, and the copy button is not there for them; JSON is both.
- When the clipboard refuses text, the text stands selected in a field; when it refuses a picture, the save button gets the focus and the page says why.
- The page's data lists which code points the font has. Font code uses the first of the symbol's own code points, in the order the page lists them, that the font has.
- The font is that of the release the page names, not of "latest": `releases/download/<release>/iodine.zip`, whose digest and font the build has checked.
- Windows opens the files in a job of its own in `tests.yml` on GitHub's Windows machine; React, Vue and Svelte are compiled with versions pinned in `tools/browser/package-lock.json`, and the headers come from the SDK at the recorded commit. A tool that is missing fails the run.

**Build order:**

1. Write one function for each kind in `site/export.js`. Done when: its result is checked by reading it back.
2. Put them on the symbol and on a selection. Done when: copy and download both work.
3. Offer the whole set. Done when: one address gives all symbols.

- [x] Write the design of the exports and of the selection into `design/SPEC.md`: where each control stands in the panel, on the page and on a phone, its words, and what it says after a copy, a download and a refusal. Done when: the built site matches it in both themes at the three widths. Cheaper substitute: buttons placed while building.
- [x] Publish the SDK's files at `/svg/` with `tools/website.py`, and link them on each symbol's page. Done when: every file of the copy answers there byte for byte, also without scripts. Cheaper substitute: links to GitHub.
- [x] Make SVG for a page in `site/export.js`. Done when: it renders the same pixels as the page shows for both parts, all styles, masks, a flipped symbol, chosen colours and each size, and two of them on one page do not share a mask. Cheaper substitute: the raw file alone.
- [x] Save PNG in each size, with a clear or a chosen background, copy it as a picture, and save ICO with 16, 20, 24, 32, 40, 48, 64 and 256. Done when: each file is read back at the right size by Python, its pixels equal the large view's drawing of that size with the chosen colours, direction and background, each frame of the ICO equals the PNG of its size, and Windows opens the ICO in each size. Cheaper substitute: one size.
- [x] Give code: C for Impossible UI, HTML, CSS with the font, a data address, React, Vue and Svelte, and the character for XAML and Win32 where the font has it. Done when: C compiles against the SDK's headers and draws the same pixels as the SDK's own call, HTML, data address and the three components are rendered in a browser and equal the drawing, the character read back from CSS, XAML and Win32 is one the font has, and a symbol the font lacks offers no font code. Cheaper substitute: C alone.
- [x] Choose many symbols and take them as one ZIP, one SVG sprite or a JSON list. Done when: a browser test chooses and lets go by mouse, range, touch, key and "All shown", across rows that were not drawn and across a filter; the ZIP opens in Python and in Windows and holds exactly the choice; a page with the whole sprite shows each symbol as drawn; a mixed choice names what comes in Regular; and leaving the choice brings grid and focus back. Cheaper substitute: one at a time.
- [x] Offer the whole set as `/download/iodine-symbols.zip`, made by `tools/website.py`, and the font of the release the page names. Done when: the archive holds every drawing of the copy, byte for byte, with the licence and the commit, two builds give the same bytes, and the font address answers with the archive the build has checked. Cheaper substitute: a link to the SDK's folder.
- [x] Say what happened after each copy and download, also to a screen reader. Done when: browser tests see the word after a copy, a hand-over, a refused clipboard for text and for a picture, a picture that cannot be made and drawings that do not load, each with the choice kept and a way to try again, by keys and touch, in the panel, on the page and in the bar, and axe finds nothing in any of them. Cheaper substitute: silence.
- [x] Write `docs/use.md`: how each export is used. Done when: each example in it is run by a test and is what the site gives. Cheaper substitute: a list of buttons.
- [x] Commit: `site: exports`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-23 | §3 | 40a3ff9f3887030bc16b9a6a1da99fa644f6a59d
> **Review:** `docs/reviews/d01-t01-s3.json`

## 4. README, docs and website address

> **Started:** 2026-12-22T22:21:00Z

The treatment of the SDK, Fonts, Brand and OS repositories. Impossible SDK owns the shared kit; what it lacks for a symbol site is written here and offered to it.

**Phase:** 1
**Needs:** none
**Surface:** no
**Threat model:** `tools/readme.py` and `tools/live.py` run on Linux with Python 3.13 or newer, one at a time, on this repository alone. The README is ours; its marked parts are written by the tool and everything else is left byte for byte. Names, counts and the release of the font come from files that §1 and §2 checked. The live website, a redirect and the pages of the family are foreign text: they are compared or searched, never run and never written into a file. A missing marker, a doubled marker, a site that does not answer, an answer that is cut off and a full disk stop the tool and leave what was there.

**Corrected 2026-12-23, before the build:**

- The banner, the badges, the icon of the page and the social card are there since Brand's commit 5c4bd872. What is typed by hand still: the sizes, the styles, "Seventy of the interface symbols" and a picture made once from the SDK's folder.
- `tools/readme.py` writes the marked parts of `README.md`: badges, the sentence with the counts of symbols, drawings and symbols in the font, the pictures and the links of the family. `--check` compares and changes nothing. Prose stays the writer's.
- The pictures are of the real website in both themes, made by `tools/browser/pictures.mjs` from the built folder, with one symbol open. They replace the picture made once. Their source is recorded with them, because two machines do not draw text in the same pixels.
- The family is one list, `links` in `family.json`: name, short name, address and repository. The header of the website and the README are made from it. Impossible SDK plans a published list (its section 26); when it is there, this file is taken from it.
- A link here from the other four sites and READMEs is theirs to make. Each is asked by Heliograph, and `tools/live.py --family` says which link back. This section is done with the links from here and the four requests; §5 holds the check.
- The address of Impossible Brand is `https://brand.impossibleos.co/`; the one linked now only leads there.
- `tools/shortcuts.py` runs in WSL and writes six files on the operator's Windows desktop through PowerShell: one may be locked, stand there already or fail half way, and then the six that were there are put back.
- After the plan review of 2026-12-22: a change of `family.json` alone builds and publishes the website, so the file belongs to the paths of the workflow and to the batch. The workflow compares the live website with the very files it deployed, not only the name of the batch. The README is written whole or not at all, and only after all its marks are found in order. The font has no count in the README: its own release says what it holds.
- `tools/live.py` compares every file of a built folder with the live address byte for byte, and says by name what is missing, changed or cut.

**Build order:**

1. Write what only this repository can say. Done when: a newcomer finds and uses a symbol from the README.
2. Publish. Done when: the address answers over HTTPS.

- [x] Finish `README.md` with `tools/readme.py`: light and dark banner from Impossible Brand, badges, pictures of the real website in both themes, computed counts, how a symbol is used now with a link to `docs/use.md`, licence. Done when: no count, version or status is typed by hand, a second run changes nothing, a changed count and a changed link are found by `--check`, the counts equal a count of the files in `symbols/` made by the test itself, and a missing, doubled or reversed marker and a failed write leave the file as it was. The pictures are taken only when all drawings in view and the open symbol are there, in the theme asked for, and the two themes differ. Cheaper substitute: a plain README.
- [x] Publish at `https://iodine.impossibleos.co/` with social card, sitemap and 404. GitHub Pages, the claim of the address and DNS are set since 2026-12-22. Done when: `tools/live.py` finds the live copy equal to the build byte for byte, in the publishing workflow too, which fails when one file differs though the batch has the right name, an unknown address answers 404 with our page, HTTP leads to HTTPS, and a test with a missing, a changed and a cut file names each. Cheaper substitute: the github.io address.
- [x] Link the family from its one shared list `family.json`, and ask the SDK, Fonts, Brand and OS to link here. Done when: the website and the README link the other four from that list, each address answers, the four are asked, and `tools/live.py --family` says for the website and for the README of each whether it links here. Only a real link counts, an address that does not answer is told apart from one without a link, and an answer is read for 20 seconds and 5 MB at most, over HTTPS, from its own domain. Changing `family.json` alone changes the header, the README and the batch. Cheaper substitute: links typed in two places.
- [x] Take the icon of Iodine from the commit Impossible Brand sent, 5c4bd872, with `tools/identity.py`: `identity/icon.ico`, `identity/icon-256.png` and `identity/icon-64.png`, with the Brand commit and digests recorded in `identity/brand.json`. Done when: each file equals Brand's at that commit, and `identity/README.md` names Brand as the source. Cheaper substitute: the logo of Impossible OS kept.
- [x] Write all six desktop shortcuts again with `tools/shortcuts.py`: `scripts/unattended-shortcut.ps1` and `scripts/project-shortcuts.ps1` with `-ShortcutDir` on the desktop itself, and the runner of `scripts/codex-runner.sh install`, which writes into `Impossible Runners` where that folder exists, moved to the desktop. Done when: six shortcuts of this project stand on the desktop, none is doubled in `Impossible Runners`, the icon each one names is read back and holds the new picture, each starts the command meant for it in this folder of this distribution, a wrong target with the right icon is found, and a run that fails half way leaves the shortcuts that were there. Cheaper substitute: the files changed and the shortcuts left. (Asked for by the watcher, from the operator, 2026-12-22.)
- [x] Commit: `docs: README, docs and address`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-23 | §4 | 376073cfc9d0a805c91caa7bcd2efdd99c0db3b2
> **Review:** `docs/reviews/d01-t01-s4.json`

## 5. Drift detection and repair of everything published

> **Started:** 2026-12-23T02:30Z

**Corrected 2026-12-23:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-23T02:21Z; its review chain is kept as `docs/reviews/01-symbols/D01-T01-s5-chain2.md`. That plan review had read the commit before this section's new start, so it could not begin a chain; its twelve findings are answered in the code and in the list below.

**Corrected 2026-12-23:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-22T23:20:01Z; its review chain is kept as `docs/reviews/01-symbols/D01-T01-s5-chain1.md`. The build stands and was reviewed as complete; its one round had run without the design lens, which a section with a surface needs. So the review runs again over the same build, with that lens. What this section shows people is: the words about the font on a symbol's page and in the panel, the filter "In the Iodine font" with its four choices in one row, and the issue for a drift.

§1 holds the copy of the drawings. This section holds everything made from it.

**Phase:** 1
**Needs:** none
**Surface:** yes
**Fidelity:** `design/SPEC.md`
**Job:** A programmer sees before copying a character whether the font shows this very drawing.
**Treatment:** as the filter and the facts of §2
**Chrome:** as §2
**Threat model:** `tools/drift.py` runs on GitHub every six hours with the token of this repository alone, one run at a time and never beside the hourly sync, and on the operator's computer for the shortcuts. Commits, releases, icons and pages of the other repositories are foreign: they are read with limits, held against the rules of `tools/sync.py`, `tools/font.py` and `tools/identity.py` before anything here is replaced, and never run. Names and text that come from them are escaped in an issue. A network that fails, an answer that is cut off, a limit of GitHub, a push that meets another one, a run that is cut off and two runs that meet leave the old state, and nothing is reported as equal that was not compared. On the operator's computer (WSL and Windows) `--here` runs alone; when it is cut off, or Windows holds a file, the next one compares again and writes what is still wrong. The repair may write only the files `family.json` calls made, copied or pinned, never `symbols/` by any way but the sync, and never prose.

**Corrected 2026-12-23, before the build:**

- One tool, `tools/drift.py`, with `--check` (names each drift and changes nothing) and `--repair`, and one workflow, `.github/workflows/drift.yml`, every six hours. `tools/sync.py`, `tools/identity.py`, `tools/font.py`, `tools/readme.py`, `tools/live.py` and `tools/shortcuts.py` do the work; `drift.py` only asks each of them and joins the answers.
- `family.json` keeps the list `links` and gets `rows`: each with name, owner, path there, place here, kind (copy, pin, made, live, docs) and the check that answers for it. The four kinds of answer are in step, behind, changed and unreachable. An unreachable row keeps the last good copy and becomes an issue when it lasts a day; since when is kept in `build/drift.json`, which GitHub's cache carries from run to run.
- The token of a workflow cannot change the description and the topics of a repository. They are compared with `family.json`; a difference becomes an issue, and `python3 tools/drift.py --here` on the operator's computer writes them with their own right.
- Impossible Fonts keeps the very SVG files a font was built from in its repository at the tag of the release (`families/iodine/source/sdk/icons/regular/<Name>.20.svg`), and `iodine-map.json` says which code points come from them. So each symbol is one of four: the font has the present drawing, an older one, a drawing from another set, or none. This is compared by the digest git keeps, with one request.
- Every export of every symbol cannot be made in a browser every six hours: that is about 100,000 files. Each export is a function of the drawing and the settings, tested in §3. So the proof has two parts: for each symbol the page, the cell, the list, the sitemap, the data and the SVG files by digest, in the built website and, through `tools/live.py`, in the live one; and the export code itself, run in Node for each symbol in each text format, with one symbol in each picture format in a browser.
- GitHub answered "too many requests" after 8,748 files in 36 seconds. The live copy is read at 40 files a second, about six minutes for all, and a file that was not read is unreachable, never equal and never changed.
- A guide is compared through `docs/sources.json`: each guide or part names the files it speaks of with their digest when a person or an agent last read the text against them. A changed source makes the guide stale until it is read again and the digest is written with `tools/drift.py --read <guide>`. Links are asked with a limit of 20 seconds; one that fails is asked again in the next run before it becomes an issue.
- The operator's own shortcuts are checked by `tools/shortcuts.py --check` on their computer at each start of a run, because GitHub cannot see them.
- After the plan review of 2026-12-22, these are settled:
  - **What each finding leads to.** Generated or copied and not equal: made or taken again, committed and published. Published and not equal: published again. A source with a fault (a drawing the rules of the sync refuse, one that draws nothing, a symbol without a file), a stale guide, a dead link, the description and the topics: an issue and nothing else. Not reached: the last good copy stays, and an issue when it lasts a day. One finding never keeps another from its own way. The run is red only when a repair failed or the tool itself did.
  - **One repair, one commit.** The repair works in a worktree of the newest main, as the sync does, so an edit that is not committed is never touched, a full disk or a stop in between leaves nothing behind but that worktree, and the next run clears it. A file in `identity/` that nobody lists stops that repair.
  - **What is tested is what is published.** `pages.yml` takes the commit to build. The sync and the drift run call it only after the tests of that very commit passed. When main has moved on in what the website is made of, it stops there, because the push that moved it publishes for itself. A repair that was pushed and not published is found by the next run as a difference of the live copy.
  - **Limits.** The archive of the font holds at most 16 MB and its font 8 MB. Brand's files are listed with size and digest by GitHub's API first, 8 MB each at most, and fetched one by one against that digest, so no repository is fetched whole.
  - **Old pages.** A name in `symbols/moved.json` keeps its page that leads on or says it is gone, and stands in no list. Every other page needs a symbol. The website publishes `data/files.json`, the list of its files; after each publication every file that the earlier list had and the new one has not must answer 404.
  - **Pictures.** Every symbol in each style and both drawings is made as PNG by the site's own code in a browser and compared in pixels with the SDK's file; the frames of ICO are those pictures, compared for each symbol at 16 and 20 pixels. The ZIP is read back by name and digest.
  - **The font.** For each code point `iodine-map.json` says which drawing it has and from which set. Same: from the SDK, under this symbol's name, with the very bytes of the present 20 pixel drawing. Older: under this name with other bytes. Other: from another set or under another name. None. A symbol with more than one code point offers the best one, in this order. A list of the release that is cut off, or that lacks a file the map names, is refused.
  - **On the website.** The filter is called "In the Iodine font" with All, Same, Other and No. Other holds the older drawings too, whose page says "An older drawing". The word `yes`, which the filter had for its first five hours, is gone: such an address shows all symbols and the filter says All.
  - **Since when.** `build/drift.json` holds for each finding when it was first seen. The cache of GitHub's runs carries it from run to run; a lost cache starts the day anew. A finding that is gone leaves it; one that could not be looked at stays as it was, and so does its issue.
  - **Description and topics** stand in `family.json` as `about`. GitHub's own run compares. `python3 tools/drift.py --here`, which every run of the plan starts with on the operator's computer, writes them, reads them back, and checks and repairs the shortcuts. Without the right to write it says so.
  - **Guides.** A part is `file` or `file#heading`. `--read` changes that part alone, refuses a part or a source it does not know, and is written whole.
  - **After the first round of 2026-12-23**: a repair writes only what its row of `family.json` holds, and what a failed one had begun is put back. What was not looked at is said to be so. The look at the forms ends with a line that tells how much it saw. An issue is closed by a run that finds nothing, never by a repair that says it worked. A dead link has to be dead in two runs. The website is read back for 15 minutes at most. `tools/drift.py --here` also starts a workflow that GitHub has not started by its clock.
  - **After the plan review of 2026-12-23 at 04:25**, kept in `docs/reviews/01-symbols/D01-T01-s5-chain2.md`:
    - The website is built, tested in three browsers, measured and published as one folder in one run of `pages.yml`, with the font release that run fetched. What the drift run tested before is the code. So a font that comes out in between is tested too, before anybody sees it.
    - The forms a symbol can be taken in stand in `tools/drift.py` a second time. The look at the forms tells how many drawings it saw in each; a form that is gone, new without a check, or looked at in text alone is found.
    - A wrong export has two causes. A damaged file of the website is published again. A fault in the code of the export would come back with each build, so it becomes an issue here and nothing is published, because the same checks stand before each publication.
    - GitHub Pages replaces the whole website at once, so a page that is gone cannot be left behind by a run that was cut off. That each one answers 404 is looked at after each publication as a proof, and needs no memory.
    - The 15 minutes hold for the whole look at the live website, the first one included. A file that was not asked for by then is unreachable.
    - `family.json` names the owners the tools really take from; another one is refused before anything is compared.
    - Since when is held for each row, not for each file. A cache that is lost costs a day of waiting and no finding.
    - A shortcut that cannot be read is not written over.
    - Each guide named in `family.json`, or each part of it, stands in `docs/sources.json`, also one that speaks of no file; a link to a heading that is not there is found.
    - That a red test stops the publication is the order of the jobs, held by a test on the workflow files and seen on GitHub: run 51217330646 stopped at a limit and published nothing.

  - **After the plan review of 2026-12-23 at 04:32** (its record is the section's present one):
    - Before each publication the export code is held against the SDK for every symbol in every form of text, on the folder that is published. The pictures of every symbol take six minutes and stay with the drift run; the browser tests before a publication look at PNG and ICO of a few.
    - How many symbols have a character is counted from the release of the font and the code points of the SDK, never from what the website says of itself.
    - A shortcut or an icon is put back whole or not at all, so a full disk or a file that Windows holds leaves what stood there, and the copy of before stays until all is back. `--check` tells of a run that was cut off, and the next `--here` puts back first and reads afterwards. Every other file this section writes is written beside its place and then moved there.
    - The sync refuses to run when the row of `family.json` names another owner or another place, as the drift run does.
    - A dead link is known by its guide and address, whatever number it answers with.
    - The issue is the hand-over of a wrong drawing. GitHub has no way to Impossible SDK's agents, so the next run on the operator's computer asks `impossible/apps`, as its brief says; the issue stays open and is one, so nothing is lost or asked twice in the meantime.
    - Where the third item says "gone after a repair" of an export, it means a damaged file of the website. A fault in the export code itself is an issue, stops each publication, and is gone when the code is right.

**Build order:**

1. Compare every asset with its source. Done when: each planted drift is found.
2. Repair. Done when: it is gone without a person.

- [x] Compare counts, pictures, README parts, the family links, the GitHub description and topics, and the live website with their sources every six hours. Done when: one planted drift of each kind is found by name, and a source that does not answer is never reported as equal. Cheaper substitute: the website alone.
- [x] Repair what is generated: make it again, commit only generated files, publish and check the live copy. Done when: each planted drift is repaired in a test, a second run changes nothing, a failed repair leaves the old state and a red run, and a commit of the repair is tested before it is published, as one of the sync is. Cheaper substitute: a report.
- [x] Prove that every symbol has its place, in the built site and in the live one: for each symbol of `symbols/index.json` a cell in the browser, a page, a line in the list and the sitemap and every export of §3, and none of these without a symbol; each drawing is that of the SDK, by digest where the bytes are equal and by pixels where they are drawn anew. Done when: a planted loss and a planted change of a cell, a page, a line of the list and of the sitemap, a data file, an SVG file, an export of each text format and a file of the live copy are each found by the symbol's name and are gone after a repair, a page without a symbol is found, and no count is typed anywhere. Cheaper substitute: a count of the files.
- [x] Never change a source by a repair: a wrong drawing or a symbol without one becomes an issue that names it, and is asked of Impossible SDK. Done when: a planted wrong source leaves `symbols/` as the SDK has it and opens one issue. Cheaper substitute: a corrected copy.
- [x] Compare the symbols with the font of the latest Impossible Fonts release, and show on each page whether the font has the present drawing. Done when: a present, an older, a foreign and a missing drawing are told apart in a test and on the symbol's page, the words beside the character and in the filter are true for each, and the difference is shown and never repaired here. Cheaper substitute: a note in the README.
- [x] Compare `identity/` with the icon of Iodine on the newest main of Impossible Brand, and each desktop shortcut with `identity/` and with what it should start. Done when: a planted older icon is found by name; on GitHub the repair takes the files, and on the operator's machine `tools/shortcuts.py` writes the shortcuts again, both tested. Cheaper substitute: the files compared and the shortcuts forgotten.
- [x] Name in every guide and README part the files, commands and settings it speaks of, in `docs/sources.json`, with their digest when the text was last read against them. Done when: a planted change of a command, a path, a version and a number is found by the name of the guide, a dead link is found, what is generated is made again, and prose becomes one issue and is never rewritten by the machine. Cheaper substitute: links alone.
- [x] Hold in `family.json` one row for each thing taken from another repository (symbols and their data from Impossible SDK, the font list from Impossible Fonts, the icon from Impossible Brand, the family links) with owner, path, place here and kind, in the words of the operator's family map (copy, pin, made, live, docs), and let `tools/sync.py` and the checks of this section read it, so that Impossible SDK's map can take the rows over. Done when: a copied file without a row fails the check, a fetch that fails for a day is reported while the last good copy stays, and a status names each row as in step, behind, changed or unreachable. Cheaper substitute: a second list.
- [x] Open one issue for what a machine cannot repair, and close it when it is gone. Done when: a planted case opens one issue, not two, and closes it. Cheaper substitute: a red run alone.
- [x] Commit: `tools: drift detection and repair`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-23 | §5 | 8d4a63c4162165171a7a106c69660ea88d418f55
> **Review:** `docs/reviews/d01-t01-s5.json`

## 6. Speed and resource limits

> **Started:** 2026-12-22T23:36:53Z

The operator wants tests of speed and of low resource use in every repository of the family (2026-12-22, 20:44). Some limits stand already in `tools/browser/check.mjs`: `firstPicture` (the first symbols within 1000 ms on a line of 1.6 Mbit/s), `answersQuickly` (each key press answered within 50 ms) and `everySymbolInTheGrid` (50 ms of work for a step). This section puts all limits in one place and adds what is not measured yet.

**Phase:** 1
**Needs:** none
**Surface:** no
**Threat model:** the measurements run on GitHub's Linux machine before each publication and on a developer's own computer, which may be busy: a time is compared as it is measured and never corrected, and the size of a file or of memory does not depend on the load. The built folder is ours. A missing measurement, a limit without a measurement and a measurement without a limit are failures, not passes.

**Corrected 2026-12-23, before the build:**

- Three limits stand in `check.mjs`, not two: the first picture (1000 ms), each key (50 ms) and one step of scrolling through the grid (50 ms of work). All three move into `tools/limits.json`.
- The measurements are a tool of their own, `tools/browser/limits.mjs <built> <symbols> --build <report>`, in Chromium only, because only its tools give the bytes that travelled, a slower processor and the memory after a clean-up. It does one thing after another and nothing beside it. The three measurements of `check.mjs` move there; what they prove besides time stays in `check.mjs`. The build is measured by `tools/website.py --measure <report>`, and the tool reads that report, so one table shows all.
- One helper, `within(name, value)`, compares. It refuses a name that is not in the file, collects each value, and at the end the run fails when a limit of the file was not measured. So neither list can outgrow the other.
- Bytes are those `serve.mjs` sends, compressed as GitHub Pages compresses, counted by the browser's own tools with an empty cache. A request to another address is a fault of its own.
- Memory is the used heap after the browser's collector has run twice, taken after a first round of the same work, so that what is kept once is not counted as growth.
- The time of a build is told and has a wide limit, because GitHub's machines differ; its highest memory and its size are exact. Two builds in a row are not made for this.
- Room for 5,000 symbols: the site of today has 2,549. What grows with the number of symbols is measured with the present ones, and its limit is the measured value times two, rounded up; what does not grow gets a quarter more.
- After the round of 2026-12-23: the size and the number of files of the website are counted for each symbol, with a quarter more as room, so that a file made twice is not hidden by the room for 5,000 symbols. Memory and the time of a ZIP keep the rule above.
- A planted fault is a changed copy of the built site or a slower page, in `tests/test_limits.py`, small enough to run in the queue. That a failing check stops the publication follows from the order of the steps in `pages.yml` and is tested on that file; no trial branch is needed.
- After the plan review of 2026-12-22, these are settled:
  - **The report of a build** is written whole after the website took its place, and names its batch. A report that is missing, not whole or of another batch is refused.
  - **Which limits there are** stands three times on purpose: in the file, in the tool that measures, and by name in `tests/test_limits.py`. Taking one out of any place fails. A limit has to be a number above 0, with a unit and a reason; a measurement has to be a number, and one that could not be made ends the run.
  - **Standing promises stay.** 1000 ms for the first symbols and 50 ms for a key and for a step of scrolling are never widened. Room for growth is given to bytes and to memory alone.
  - **On a phone**: a window of 390 by 844, a cold start, 150 ms and 1.6 Mbit/s, the processor four times slower. The clock stops at the frame in which the right symbols can be seen, for a key too: the first cell has to be the expected one.
  - **Bytes** are taken three times, each with an empty cache: up to the first symbols, until the browser is ready, and for one symbol's own page. A failed answer or another address ends the run.
  - **Memory** is taken for searches, for opened symbols and for exports apart, each round proven by what the page shows, from the same state of the page before and after.
  - **The ZIP** holds all symbols in one style, made by the browser; its end and the number of its files are read. Its memory is the most that Chromium's process for the page held while it was made.
  - **Each limit has its own fault** in the test: the comparison is tried with each value just above its limit, and the measurements with a site changed for the purpose.

**Build order:**

1. Name each limit with its reason in one file. Done when: no limit stands in the code of a check.
2. Measure and compare. Done when: a planted fault fails each.

- [x] Write the limits into `tools/limits.json`: name, limit, unit and why it is that number, each taken from a measurement of the present site with room for growth to 5,000 symbols. Done when: every check of this section and the three older ones read their limit there, and a limit nobody measures fails. Cheaper substitute: numbers in the checks.
- [x] Limit the weight of the pages: bytes that travel, compressed, for the first picture, for the whole browser and for one symbol's page, and the number of requests. Done when: a planted picture of 300 KB and a planted extra request each fail by name. Cheaper substitute: the size of the folder.
- [x] Limit the time on a phone: with the processor four times slower and a line of 1.6 Mbit/s, the time to the first symbols and from a key to its result. Done when: planted work, longer than what is left of each limit, fails it by name, also when the count is right at once and the grid comes late. Cheaper substitute: the desktop alone.
- [x] Limit the memory of the browser: after 1,000 searches, 200 opened symbols and 100 exports the page holds no more than at the start plus a fixed amount, after the browser has cleaned up. Done when: a planted list that keeps every search fails it. Cheaper substitute: the memory at the start.
- [x] Limit what a build uses: the time, the highest memory and the size of the result of `tools/website.py`, and the time and memory of an export of all symbols as one ZIP in the browser. The font is built, and measured, by Impossible Fonts. Done when: a planted doubled result and a planted held copy fail. Cheaper substitute: the time limit of the job.
- [x] Run them in `.github/workflows/pages.yml` before each publication, after the other checks and with nothing beside them, and print each measurement beside its limit. Done when: the step stands before the publication and nothing lets the run go on after it fails, which a test holds. Cheaper substitute: a run by hand.
- [x] Commit: `test: speed and resource limits`

**Test checkpoint:** `python3 tools/website.py --out build/site --measure build/measured.json`, `node tools/browser/limits.mjs build/site symbols --build build/measured.json` and `python3 -m unittest discover -s tests` exit 0, and each planted fault above fails.

> **Verified:** 2026-12-23 | §6 | e415fd01b32d7fbfbb367bd1f466c60502f344a9
> **Review:** `docs/reviews/d01-t01-s6.json`

## 7. Rows of the family list, read and answered here

> **Started:** 2026-12-23T09:40Z

**Corrected 2026-12-23:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-23T08:55:36Z; its review chain is kept as `docs/reviews/01-symbols/D01-T01-s7-chain1.md`. The first look at the live website showed that the row of the website cannot be kept yet. `live` of the SDK holds every link of a page against `site.json` and reads every file named there. Each symbol's page links to its drawings, so the list needs all 14,568 files, and GitHub Pages answered 429 for 1,287 of the first 2,717, and then to everybody at the operator's address. So the tool here never reads the website, which `tools/live.py` already holds against the build on GitHub, file by file, and the row of the website is §8, which waits for the SDK. The build of this section stands; what it says below is corrected to that.

Impossible SDK keeps one list of what each repository of the family takes from another, `site/family.json`, compares it with `tools/family_sync.py` and shows it on <https://sdk.impossibleos.co/docs/family.html>. Its request (Heliograph 1798015429040723-13b67d, 2026-12-23) asks for three things: the rows that are missing for this repository, a look at the rows in the checks that are here, so that no second list goes its own way, and their daily repair. The operator asked on 2026-12-22 that nothing drifts between the repositories.

What is true on 2026-12-23: the list has 18 rows for Iodine (nine of symbols, eight of the icon, README.md), and all are in step since the sync of 407903a. It has no row for the website and none for the guide `docs/use.md`. `family.json` here holds the links to the family a second time.

**Phase:** 1
**Needs:** none
**Surface:** no
**Threat model:** `tools/drift.py` runs on GitHub's Linux with Python 3.13, one run at a time and never beside the sync, and on the operator's computer. The code of `tools/family_sync.py` comes from the main branch of Impossible SDK, a repository of the same owner, and is trusted as the SDK's own reusable workflow is; it still runs in a process of its own without any token or secret, in a folder that is thrown away, and it writes nothing here. Its answer is foreign text: it is read with a limit and a fixed shape, and escaped in an issue. A silent network, an answer that is cut off or has another shape, and a list the SDK itself calls faulty are "unreachable", never "in step". Nothing outside the repository is written but that temporary folder.

**Settled before the build:**

- **The repair stays with `sync.yml` and `drift.yml`**, which the request allows. The reusable workflow `program-repair.yml` would take each commit of the SDK's main, also one whose Build is red, and would leave `symbols/sync.json` and `identity/brand.json` behind, so the sync would call its work damaged. Going back costs one workflow file.
- **Whose word counts.** The SDK's list says what is taken from whom. `family.json` here says how it is looked at and what a repair may write. A new check, `family`, holds one against the other, so neither can go its own way unseen: each copy row of the SDK for Iodine lies in a place of a row here with the same owner; each picture, drawing or font here that a row takes from a member of the family has a row there; each link here is a member there with the same name, short name, address and repository, and each member of the kind `family` but Iodine is linked here.
- **What each word leads to.** `in step`: nothing. `behind`: the row's own check here repairs it or waits for a green Build of the SDK, so it is told and opens no issue. `not looked at`, which `tools/family.py` says of a website and of nothing else: nothing. An answer that says it of another row, or judges a website, has the wrong shape. `changed`, `missing`, `gone`: an issue when the next run says the same, because the run that sees it may repair it itself. `unreachable`, or no answer of the right shape: an issue after a day. Two lists that disagree, or no row at all: an issue at once, one for each place and one for each member whose link differs.
- **Only the rows of Iodine are judged**, with the functions `load`, `Family` and `judge`, from a clone of the newest commit with only `tools/` and `site/`. The whole table asks for every repository of the family and is the SDK's own work.
- **The website names its commit.** The first page carries the address of the commit it was built from in a `meta` element, which nobody sees, so no picture and no design changes. `site.json` holds that commit and the SHA-256 of the files, as the SDK reads it. The drawings under `svg/` are left out of it until §8.
- **The guide.** `docs/use.md` starts with the line the SDK reads, `<!-- page: sources="..." reviewed=... -->`. It is made from `docs/sources.json` by `tools/drift.py --read docs/use.md`, never written by hand, and the check `guides` finds one that differs. `README.md` and `CONTRIBUTING.md` are read here part by part, which that line cannot say, so they get no row.
- **The pictures of the README and the font get no row**: the pictures need a browser and a built website, which the SDK's tool does not have, and no file here holds a commit of the fonts.

**Corrected 2026-12-23, after the plan review of 08:58 UTC; where these differ from the lines above, these hold:**

- **Exact rows, not coverage.** The rows this repository should have follow from what its tools do: each style of the sync and each of its data files, each file of `identity.FILES`, README.md by `tools/readme.py`, and each guide that carries the line of the SDK. Kind, owner, source and place of these are compared with the rows of the SDK as a whole. A row that is missing, one too many and one with another source are each told by name. A list with two rows for one place is refused whole by the SDK's own `load`, so it is no answer: "unreachable", and after a day an issue with the words of the SDK, which name the row.
- **The day of a guide** stands in its own first line and nowhere else. That line also holds `of=`, twelve characters of the digest of what `docs/sources.json` records for the guide, so a second reading on one day changes the line, and with it the commit the SDK compares with. `--read` writes the guide and the record together, both on the disk before the first is replaced; cut off between the two they disagree, `guides` tells it, and `--read` again puts it right.
- **Which guides carry the line** is a list in `tools/drift.py`, today `docs/use.md` alone. A listed guide without the line is found, and `--read` puts it in. A guide that is not listed is never given one. The line stands at the head of the guide alone: `--read` replaces what stands there and leaves every byte below it, an example of such a line too.
- **The answer of the SDK's tool.** Both streams go to temporary files and at most 1 MB is read. The environment is a list of what is let through, with a home and a cache in the temporary folder. The process leads a group of its own that is ended as a whole, after success too. No room for that folder is no answer; a folder that cannot be removed is left to the system and stops nothing.
- **Each relationship has its own memory and its own issue**, "Drift: family: <place>". A finding of `family` is known by its place, whatever words the SDK adds: seen in two runs in a row it becomes an issue, and silence counts its day for each place apart. The other checks keep their one memory for a row.
- **The order at the end**: the tests, the commit and the push, then `python3 tools/family.py <list>` with the new row of `docs/use.md`, then the pull request. That the SDK took it, and says "in step" for the rows of its own main, is an item of §8.
- **`site.json` is exact**: a test compares its names with the files of the build less `svg/` and itself. The commit of the SDK stays where it is on the page and in the data.

**Build order:**

1. The website names its commit. Done when: a build holds `site.json` and the address.
2. The check `family` and the line of the guide. Done when: each planted difference is found by name.
3. Committed and pushed, then the row of the guide is sent to the SDK. Done when: `family_sync.py` with this row says "in step" for each row of Iodine.

- [x] Give `tools/website.py` the commit of its checkout and write it as `<meta name="commit" content="https://github.com/rizonesoft/Iodine/commit/...">` into `index.html` alone. Done when: a build in a checkout names `git rev-parse HEAD` in that element and in `site.json`, no other page has the element, and `Site` refuses a word that is no full commit. Cheaper substitute: the commit of the SDK, which the page shows already.
- [x] Write `site.json` in `tools/website.py`: `commit`, and `files` with the SHA-256 of every file of the site but itself and `svg/`, listed in `data/files.json`. Done when: a test finds exactly those names with the digest of each built file, and two builds of one commit are equal. Source: `tools/family_sync.py`, `live`, of Impossible SDK 8a4589b7. Cheaper substitute: a list without digests.
- [x] Ask the SDK's functions in `tools/family.py`: clone, run `judge` for the rows of Iodine in a process without tokens and with a time limit, and refuse an answer of another shape. Done when: a list the SDK refuses, a clone that fails, a process that runs too long an answer that is cut off, one that is too long and one of another shape each raise `Unreached`, a planted `GH_TOKEN` and a planted other secret are not in the environment of the process, a child that hangs is gone afterwards, and a website is "not looked at" while the SDK's function is never called for it. Cheaper substitute: reading the published page of the family.
- [x] Add the check `family` to `tools/drift.py` and its row to `family.json`. Done when: each word above leads where it should, in a test for each, and over several runs with the memory read back an issue is opened, stays, and is closed for the right place alone. Cheaper substitute: printing the table.
- [x] Hold the two lists against each other in that check: rows and links. Done when: a row taken away, one more and one with another source, for each kind, a link with another address and a new member are each found by name, and two links that differ open two issues that close apart. Cheaper substitute: comparing the number of rows.
- [x] Make the first line of `docs/use.md` in `tools/drift.py --read` and compare it in `guides`. Done when: a line that is missing, a source or a day changed by hand is found, `--read` puts each right and leaves the rest of the text as it is, a second reading on one day after a changed source is the newest one by the questions the SDK asks git, an example of the line in the text stays, and a guide that is not listed gets none. Source: `tools/site/pages.py`, `DIRECTIVE`, of Impossible SDK. Cheaper substitute: a line written by hand.
- [x] Commit, push, and send the row of `docs/use.md` to `site/family.json` as a pull request of Impossible SDK. Done when: `tools/family.py` with that list says "in step" for all 19 rows, the new one among them, and the pull request holds nothing but that row. Cheaper substitute: asking for it in a message.
- [x] Commit: `family: the SDK's rows are read here, and the website names its commit`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0 on GitHub, each planted fault above fails its check by name, and `python3 tools/family.py <list>` names 19 rows, all in step, `docs/use.md` among them.

> **Deferred:** the row of the website -> XREF: D01 T01 §8

> **Verified:** 2026-12-23 | §7 | 6bc80a80fa59562fa604b0b6cee046ca635e40ea
> **Review:** `docs/reviews/d01-t01-s7.json`

## 8. The row of the website in the family list

> **Started:** 2026-12-23T20:35:32Z

`site/family.json` of Impossible SDK has no row that says which commit <https://iodine.impossibleos.co/> shows. The first page and `site.json` name it since §7, and `site.json` leaves out the 11,850 drawings under `svg/`, so a link of a page to one of them reads as leading nowhere. The SDK now reads a large website in turns: `turns` is how many files one look on GitHub reads, and away from GitHub a look is the first page and the page for what is not there (`tools/family_sync.py`, `_turn` and `live`, SDK main 8656d070).

**Corrected 2026-12-23:** the Need `third-party` is gone, because the SDK answered (Heliograph 1798026663008343-fba683) and asked for the full list and the row (1798057112126065-8436ae). Three claims of the first plan were wrong and are replaced:

- **"in step" is not what such a row says.** A look that read a part says "in part" with how many files, and that is right for this website. "changed", "behind", "missing" and "unreachable" are not.
- **An older website is published again already.** `tools/drift.py` builds main and compares every live file with it. `index.html` and `site.json` name the commit, so a website of an older one differs in these two and is published. It runs every six hours, and the SDK calls a website behind after 24. What was missing is a test.
- **The SDK adds the row itself** and asked for the commit only, so no pull request is sent: the commit and the exact row go to it as a request.

**The row:** `{"kind": "live", "owner": "Iodine", "consumer": "Iodine", "to": "https://iodine.impossibleos.co/", "record": true, "turns": 500}`. `record` says that the repository itself builds its site again and compares it, which `drift.yml` does with every file four times a day. The other form, `names`, needs a tool that names the files from a bare copy without git, and this build needs its commit and the font's release: it would say less for more code. Going back costs one word in the row and that tool.

**Phase:** 1
**Needs:** third-party
**Surface:** no
**Threat model:** platforms: Python 3.13 on GitHub's Ubuntu and on WSL; the SDK's tool runs in its own checkout. Concurrent writers: none new, publications wait for each other in the group `pages`, and the drift run and the sync in the group `sync`. Hostile or special files: none new, the names in `site.json` are those of the build. Input: the answer of the SDK's tool is foreign and keeps the shape check of §7. The website is never read by the look at the family list from this computer.

**Corrected 2026-12-23, after the plan review of 20:39 UTC; where these differ from the lines above, these hold:**

- **The SDK's own look is the proof**, not only our list. Away from GitHub it asks for the first page, `site.json` and the page for what is not there, so it may be run by hand once, before the row is asked for. On GitHub it reads 500 files, and its word stands in <https://sdk.impossibleos.co/family-status.json>.
- **A row without `record`, `names` and `from` never gets here**: the SDK refuses the whole list, which is "unreachable" as §7 says. What is compared is a row the SDK allows and that differs.
- **A row that differs gives two findings and one issue**: the row that is missing and the one that is too many, both under the address of the website, as for every other kind.
- **The live list is compared as a whole** with that of a build of the same commit: names and digests. An answer that is not 200, is cut off or is no JSON is no proof.
- **A row is asked for with a message**, not a pull request, so the words of the issue in `WHOSE` of `tools/drift.py` change.

**State 2026-12-24, 02:15 UTC:** the row stands in the list of the SDK's main as it was asked for (4fb440c4, Heliograph 1798062213821612-e491bd), and `tools/family.py` reads 20 rows with nothing against the website. Two proofs still wait, both for a green run at Impossible SDK, whose Build 51453425838 and Site 51476159514 are red on a test of its own plan: `family-status.json` is older than the row, and four rows of the symbols are "behind" until the hourly sync may take the next batch. So the Need `third-party` stays. Asked for in Heliograph 1798077986879739-69be24. When its Site has published: read `family-status.json`, run `python3 tools/family.py`, tick the two open items, take the Need away, then the completion review and the stamp.

**Build order:**

1. `site.json` lists every file. Done when: no link of a page leads outside the list.
2. The older website and the row are held by tests. Done when: each test fails with its behaviour taken away.
3. Published, looked at by the SDK's tool, and the row asked for. Done when: the SDK's page says "in part" for the website of Iodine.

- [x] List every file but itself in `site.json`, in `tools/website.py`, `svg/` too. Done when: a test finds exactly the names of the build with the digest of each, and every `href` of every built page that leads to the website itself is found in that list. Source: `live` in `tools/family_sync.py` of the SDK. Cheaper substitute: the two drawings the SDK named.
- [x] Test in `tests/test_drift.py` that `website` asks for a publication when the live copy is of an older commit. Done when: a live copy built from another commit gives `index.html` and `site.json` with "publish" and nothing else, and the same commit gives nothing. Cheaper substitute: a test of one changed file, which stands there already.
- [x] Expect the row in `relations` of `tools/drift.py`. Done when: the row above, "not looked at", gives no finding, a list without it gives one, and one with other `turns` or with `names` for `record` gives two, all under the address of the website. Cheaper substitute: leaving the row out of the comparison.
- [x] Bring the shared rows of `tests/test_drift.py` and `tests/test_family.py` to 20, with the website "not looked at". Done when: both files pass, and each case that has to fail still does. Cheaper substitute: a list of its own for the new test.
- [x] Say in `WHOSE` of `tools/drift.py` that a row is asked for with `helio ask impossible/apps`. Done when: a test reads it in the issue of a website whose row is missing, beside the exact row. Cheaper substitute: none, it is one sentence.
- [ ] Correct what `tools/family.py` says of the website: it is held on GitHub, by the SDK in turns and by `tools/live.py` whole. Done when: its first text no longer says that the SDK reads every file, and `python3 tools/family.py <list with the row>` names 20 rows, 19 "in step" and the website "not looked at". Cheaper substitute: none, it is one sentence.
- [x] Publish and compare the live `site.json` with that of a build of the pushed commit. Done when: commit, names and digests are equal as a whole. Cheaper substitute: the number of files and one digest.
- [x] Run `live` of `tools/family_sync.py` of the SDK once with the row. Done when: it says "in part" and names no file and no link. Cheaper substitute: reading its code.
- [ ] Ask Impossible SDK for the row with `helio ask impossible/apps`, naming the commit, and finish its request. Done when: the list of its main has the row with all six fields, `of_family` of `tools/drift.py` finds nothing about the website there, and `family-status.json` of the SDK says "in part" for it. Cheaper substitute: an answer without the exact row.
- [ ] Commit: `family: site.json names every file, and the website has its row in the SDK's list`

**Test checkpoint:** `python3 -m unittest discover -s tests` exits 0 on GitHub; `python3 tools/family.py` names 20 rows of the SDK's main, 19 in step; and <https://sdk.impossibleos.co/family-status.json> says "in part" for <https://iodine.impossibleos.co/>.

## Verification

- Ten people's questions ("the one for saving", "a bell that is off") each lead to the right symbol on the live website.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
