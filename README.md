<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="identity/banner-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="identity/banner-light.png">
  <img alt="Impossible Iodine: the interface symbols of Impossible OS, drawn pixel by pixel in three styles. Beside it fifteen of the symbols with their names and code points." src="identity/banner-light.png" width="100%">
</picture>

# Iodine

**The interface symbols of Impossible OS.**<br>Drawn pixel by pixel for 16 and 20 pixels, in three styles.

[![Checks](https://github.com/rizonesoft/Iodine/actions/workflows/pre-commit-commits.yml/badge.svg?branch=main)](https://github.com/rizonesoft/Iodine/actions/workflows/pre-commit-commits.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Sizes: 16 and 20 px](https://img.shields.io/badge/sizes-16%20and%2020%20px-262D3A)](#what-makes-them-different)
[![Styles: Regular, Filled, Accent](https://img.shields.io/badge/styles-Regular%20%7C%20Filled%20%7C%20Accent-0078D4)](#which-styles-are-there)
[![For Impossible OS](https://img.shields.io/badge/for-Impossible%20OS-1B6FE0)](https://github.com/rizonesoft/impossible-os)

[Impossible OS](https://impossibleos.co/) · [Impossible SDK](https://sdk.impossibleos.co/) · [Impossible Fonts](https://fonts.impossibleos.co/) · [Impossible Brand](https://github.com/rizonesoft/ImpossibleBrand)

</div>

## Where do I find a symbol?

**[iodine.impossibleos.co](https://iodine.impossibleos.co/)** shows them all. Search by what you mean ("trash", "a bell that is off"), by name or by code point, and see the pixels of each drawing.

## How do I use the symbols today?

- **As SVG:** copy a file from [`icons/`](https://github.com/rizonesoft/ImpossibleSDK/tree/main/icons) of Impossible SDK. `Save.svg` is the drawing for 16 pixels and `Save.20.svg` the one for 20.
- **As a font:** [download Iodine](https://github.com/rizonesoft/ImpossibleFonts/releases/latest/download/iodine.zip) from Impossible Fonts. Its code points are those of Segoe Fluent Icons.
- **In a program:** Impossible SDK draws them for you, by name.

## Which styles are there?

- **Regular** is the outline, for almost everything.
- **Filled** shows what is selected.
- **Accent** is the outline with the one part that names the action in the accent colour.

A symbol has Filled or Accent only where it means something.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/symbols-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/symbols-light.png">
  <img alt="Seventy of the interface symbols of Impossible OS in their three styles: Regular outlines, Filled shapes, and Accent, where one part is in the accent colour. Among them a house, a magnifying glass, a gear, a camera and a microphone." src="docs/images/symbols-light.png" width="100%">
</picture>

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

This repository copies the drawings and never changes them. See [how to report a symbol](CONTRIBUTING.md).

## What comes next?

The [work list](todo/implementation-plan.md) has the copy that keeps itself equal to its source, the browser of all symbols, the exports and the website.

## Licence

[MIT](LICENSE). Use the symbols in any project, also a commercial one.
