# Design of iodine.impossibleos.co

The family's website style (Impossible SDK `site/style.css`), with one thing of its own: the pixel. Every symbol here is drawn for 16 and for 20 pixels, so the site shows the pixels themselves, large, wherever one symbol is looked at. Everything around that stays quiet.

The way of working is that of lucide.dev/icons: search on top, settings for all symbols at the side, a dense grid, a detail panel. No file, text or artwork of Lucide is used.

## Tokens

All colours, fonts and radii are custom properties at the top of `site/style.css`; nothing else holds a colour, except the drawings themselves.

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--bg` | `#f5f8fd` | `#0a0f1c` | page |
| `--bg2` | `#e9f0fa` | `#0e1628` | bands, pressed |
| `--card` | `#ffffff` | `#141e33` | fields, panel |
| `--ink` | `#0b1830` | `#eef4ff` | text, symbols |
| `--ink2` | `#3b4d69` | `#b4c3da` | second text |
| `--mut` | `#5a6b85` | `#93a4bf` | hints, counts |
| `--line` | `#d3dfee` | `#243249` | lines, pixel grid |
| `--acc` | `#0a5fc4` | `#5fcdff` | accent, focus, chosen |
| `--lit` | `#d6ebff` | `#12365a` | chosen cell |

Type: Plus Jakarta Sans 700 for the name of a symbol and page headings, Inter for everything else, the system's monospace for code. Both fonts are served from this site. Sizes: 32, 20, 16, 14, 13. Radius: 5 for controls, 9 for the panel. No shadow except under the sheet of a phone.

## Header

That of impossibleos.co and the SDK, so that nothing moves between the sites: 69 high, the icon of Iodine (Brand's drawing for small sizes) 36 square, 24 in and 16 down, "Impossible Iodine", then the short names of the family in the order of `family.json`, GitHub, and the light and dark switch. Below 1100 wide the links stand 18 apart, from 800 to 939 they stand 8 apart without letter spacing, so that all of them fit on one line.

## The browser, `/`

Desktop, 1100 wide and more:

```text
| header                                                                       |
| Look            | [ search by name, meaning or code point            ] 2392  |
|  Size  o----    | . . . . . . . . . . . .            | Save              x   |
|  Style R F A    | . . . . . . . . . . . .            | [16 px, pixels large] |
|  Colour Accent  | . . . . # . . . . . . .            | [20 px, pixels large] |
|  Direction      | . . . . . . . . . . . .            | styles, meaning, code |
| Show            | . . . . . . . . . . . .            | point, other names    |
|  In the font    | . . . . . . . . . . . .            | related symbols       |
|  All roles 2392 |                                    |                       |
|  Devices    382 |                                    |                       |
```

- The side (240) and the panel (380) stay in view; the page scrolls the grid. Without a chosen symbol there is no panel and the grid has its room.
- Above the search stands one line, "The symbols of Impossible OS", and under it "Drawn pixel by pixel for 16 and for 20." Both scroll away; the search stays.
- Cells are 72 high and at least 72 wide, without borders or gaps; a size over 56 makes them 16 larger than the symbol. Hovered: `--bg2`. Focused: the ring. Chosen: `--lit`. The name of a symbol is its label and its tooltip, and stands under it when "Names" is on.
- 800 to 1099: the settings move behind the button "Look and filter" beside the search, so that the grid and the panel stand side by side.
- The open symbol's cell is always in sight, beside the panel or above the sheet. A line stands under the search as soon as symbols pass below it.

Phone, below 800: search under the header, stays in view; a button "Look and filter" opens the settings above the grid; cells are 64 or more; the panel is a sheet from the bottom, at most 72 percent high, with its own scroll and a close button.

Settings, one row each:

- **Size**: 16, 20, 32, 40, 48, 60, 64, 80. 20, 40, 60 and 80 use the 20 pixel drawing, the others the 16 pixel one, always a whole number of times. The text under it says which: "The 20 px drawing, twice as large". At first 40.
- **Style**: Regular, Filled, Accent. Shows the symbols that have the style.
- **Colour** and **Accent colour**: a row each, label at the start and the colour field at the end, the two fields under each other whatever the labels do; colour fields, with "Reset" when changed. At first the theme's text and accent.
- **Direction**: left to right, right to left. Right to left turns the symbols that flip.
- **Names**: hidden, shown. At first hidden.
- **In the font**: all, same (the font shows this very drawing), other (it shows an older or another one), no. The four stand in one row.
- **Role**: all or one, with counts under the present search and filters; a role without a symbol is dimmed.

## A symbol

One article, the same in the panel and on the page `/icons/<Name>/`:

1. The name, and its meaning as a sentence.
2. The pixel view: the 16 and the 20 pixel drawing side by side, each shown 160 large (320 on its page) as real pixels over the grid lines, so that a pixel is a whole number of the screen's. A switch shows the outline instead.
3. The styles, each at its true size of 16 and 20. The chosen one is shown large above; in the panel it is at first the style of the settings.
4. Copy or save, see below.
5. Facts: role, code points or "None", whether the Iodine font has it and which version, Fluent names, other and old names, whether it flips right to left.
6. Related symbols, 12 at most, as cells.

On a page of its own, 1000 wide and more, the styles and the facts stand beside the drawings, and "Copy or save" is a band under them over the whole width, its controls on the left and what one gets on the right. A meaning that only repeats the name is left out.

The panel has "Open its page", previous and next, and close.

## Copy or save

One place on each symbol, the same in the panel and on its page:

```text
| Copy or save                  |
| As [SVG            v] Size [v]|
| [ ] Background                |  only for PNG
| From the 20 px drawing.       |
| <svg xmlns=...                |  what one gets: the text, or the picture
| [   Copy   ] [   Save   ]     |
| Copied: SVG of Save           |  said after each press, also to a screen reader
| As drawn  Regular 16 20 ...   |  the files of the SDK, plain links, also without scripts
```

- **As**, in three groups. Picture: SVG, SVG as drawn, PNG, Windows icon (ICO). Code: HTML, Data address, React, Vue, Svelte, and C for Impossible UI where the SDK names the symbol in C. Iodine font, only when the font has the symbol: Character, CSS, XAML, Win32. The last choice is kept for the next symbol.
- **Size**: 16, 20, 24, 32, 40, 48, 60, 64, 80, 96, 128, 256, 512. At first the size of the settings, on a page 20. The line under it names the drawing used, and says of 24 that it is no whole multiple. "SVG as drawn" has 16 and 20, an icon has all its sizes and shows no control.
- Colours and direction are those of the settings. On a symbol's own page there are none, so "Colour" stands here, and with the Accent style "Accent colour", each off at first; what is chosen also colours the large view. Without a colour an SVG takes that of the text around it, a PNG or an icon is black and says so, and an accent is `#0078D4`.
- What one gets stands in full before one takes it: code in a field of its own scroll, ten lines high, with a shade at its foot while there is more, C, CSS and Win32 with their lines unbroken, a picture on white with squares where it is clear.
- "Copy" is the main action, in `--acc`. An icon has none, because no clipboard takes it: there "Save" is the main one, as in the bar of a choice.

What is said: "Copied: SVG of Save". "Handed to the browser: Save-32.png", because a page is not told whether a file reached the disk. A clipboard that refuses text: "The browser did not allow copying. The text is selected: copy it with Ctrl+C.", with the text in a field that takes the place of the preview. What went wrong is said in `--ink` and semibold. One that refuses a picture: "The browser did not take the picture. Save it instead.", with the focus on "Save". A picture that cannot be made or a file that does not load: it says so, with "Try again" in the place of the preview. A drawing that is another one by now, because the site was published anew: "The site has a new drawing of this symbol since the page was opened.", with "Load the page again". When something else was chosen while it was made: "Not made: SVG as drawn of Save. Choose it again to try once more.", and the preview of the new choice stays. A browser that does not take a file: "The browser did not take the file. Save it once more, or use another browser.", and the choice stays.

## Choosing many

"Choose", between the search and the count, turns the choosing on. Each cell gets a quiet box of 12 pixels in its corner, a chosen one a tick and `--lit`, with a hair of space to the next cell, and a bar stands at the foot of the window, also when few symbols are shown:

- on the left "18 chosen", with how many of them the search and the filters hide, and under it what is special: which drawings a sprite takes, how many symbols have no drawing in the chosen style and come in Regular;
- "All shown" and "None";
- "As": ZIP of SVG files, SVG sprite, JSON list; "Copy" for the list, "Save", "Done".

A click, a tap, Enter or Space chooses a symbol or lets it go; Shift with a click, an arrow or Space takes everything from the last one. The choice stays while one searches and filters, and after "Done" until the page is left. On a phone the bar takes three lines (the count with "All shown" and "None", what is special, "As" with "Save" and "Done") and an open sheet closes first. Data that does not load: "The drawings could not be loaded. Your choice is still here: try again."

## States

- Under the grid, "All drawings as a ZIP" gives every file of the copy at once, and "Iodine" the font of the release the site was built with.
- Before the script runs: the first 160 symbols are in the page as links. Without scripts they stay, with a link to the list of all symbols, `/icons/`.
- Nothing found: "No symbol for “xyz”" with buttons that drop the search or the filter that empties it. When no symbol at all answers to the words, three other words to try as well.
- The search has a button that clears it.
- Data that does not load: "The symbols could not be loaded" with "Try again". A site published anew while the page was open says so, and "Try again" loads the page.
- A filter that leaves the open symbol out: the panel stays, without previous and next.
- Without scripts, or when the script fails to load: the settings, the search and the switch of light and dark are not shown.
- An address with an unknown symbol, role or setting: ignored, the rest applies.
- An old name: its page leads to the present symbol; a name that is gone says so and offers the search.

## The list, `/icons/`

Every symbol with its 20 pixel drawing and its name, in columns by role, with links to the roles on top.

## Keys

`/` or Ctrl+K goes to the search. Down from the search enters the grid. Arrows, Home, End, Page Up and Page Down move in it; Enter opens the panel and moves into it; Escape closes the panel and goes back to the cell, or clears the search, or ends the choosing.

## Motion

The sheet of a phone slides in 160 ms. Nothing else moves, and nothing at all with reduced motion.
