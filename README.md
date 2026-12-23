<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="identity/banner-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="identity/banner-light.png">
  <img alt="Impossible Iodine: the interface symbols of Impossible OS, drawn pixel by pixel in three styles. Beside it fifteen of the symbols with their names and code points." src="identity/banner-light.png" width="100%">
</picture>

# Iodine

**The interface symbols of Impossible OS.**<br>Drawn pixel by pixel, in three styles.

<!-- made:badges -->
[![Tests](https://github.com/rizonesoft/Iodine/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/rizonesoft/Iodine/actions/workflows/tests.yml)
[![Site](https://github.com/rizonesoft/Iodine/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/rizonesoft/Iodine/actions/workflows/pages.yml)
[![Sync](https://github.com/rizonesoft/Iodine/actions/workflows/sync.yml/badge.svg?branch=main)](https://github.com/rizonesoft/Iodine/actions/workflows/sync.yml)
[![Symbols: 3,235](https://img.shields.io/badge/Symbols-3%2C235-0078D4)](https://iodine.impossibleos.co/)
[![Sizes: 16 and 20 px](https://img.shields.io/badge/Sizes-16%20and%2020%20px-262D3A)](#what-makes-them-different)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)
<!-- /made:badges -->

<!-- made:family -->
[Impossible OS](https://impossibleos.co/) · [Impossible SDK](https://sdk.impossibleos.co/) · [Impossible Brand](https://brand.impossibleos.co/) · [Impossible Icons](https://icons.impossibleos.co/) · [Impossible Cursors](https://cursors.impossibleos.co/) · [Impossible Wallpapers](https://wallpapers.impossibleos.co/) · [Impossible Sounds](https://sounds.impossibleos.co/) · [Impossible Fonts](https://fonts.impossibleos.co/)
<!-- /made:family -->

</div>

## Where do I find a symbol?

**[iodine.impossibleos.co](https://iodine.impossibleos.co/)** shows them all. Search by what you mean ("trash", "a bell that is off"), by name or by code point, and see the pixels of each drawing.

<!-- made:pictures -->
<a href="https://iodine.impossibleos.co/"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/site-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/site-light.png">
  <img alt="The website: a search over a grid of the symbols, and beside it one symbol with each of its pixels, its styles and the form to copy or save it in." src="docs/images/site-light.png" width="100%">
</picture></a>
<!-- /made:pictures -->

<!-- made:counts -->
**3,235 symbols, 14,668 drawings:** 3,235 in Regular, 1,804 in Filled, 2,295 in Accent, each drawn for 16 and 20 pixels.
<!-- /made:counts -->

## How do I use a symbol?

1. Find it on [the website](https://iodine.impossibleos.co/), for example [Save](https://iodine.impossibleos.co/?symbol=Save).
2. Choose its style, its size and its colour.
3. Choose what you need, then copy or save it: SVG, PNG, an icon for Windows, a component for React, Vue or Svelte, code for C, XAML or CSS, or the character of the font.

[How to use each of them](docs/use.md) has the code to paste.

**Many at once?** Press "Choose" and take your choice as one ZIP, one sprite or a list. [All drawings](https://iodine.impossibleos.co/download/iodine-symbols.zip) are one ZIP too.

**As a font?** [Download Iodine](https://github.com/rizonesoft/ImpossibleFonts/releases/latest/download/iodine.zip) from Impossible Fonts. Its code points are those of Segoe Fluent Icons.

## Which styles are there?

- **Regular** is the outline, for almost everything.
- **Filled** shows what is selected.
- **Accent** is the outline with the one part that names the action in the accent colour.

A symbol has Filled or Accent only where it means something.

## What makes them different?

- **Sharp at small sizes.** Each symbol is drawn twice, once for 16 and once for 20 pixels, and never scaled from one to the other.
- **Checked one by one.** Each drawing passes pixel checks and a review of its own before it is published.
- **Our own work.** No drawing is traced or copied from another set.

## Where does each part come from?

| Part | Made in |
| --- | --- |
| Drawings | [Impossible SDK](https://github.com/rizonesoft/ImpossibleSDK) |
| Iodine font | [Impossible Fonts](https://github.com/rizonesoft/ImpossibleFonts) |
| Website, search and exports | Here |

This repository copies the drawings and never changes them. What each repository of the family takes from another, and whether it is up to date, stands on [the page of the family](https://sdk.impossibleos.co/docs/family.html). See [how to report a symbol](CONTRIBUTING.md).

## Licence

[MIT](LICENSE). Use the symbols in any project, also a commercial one.
