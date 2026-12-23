<!-- page: sources="site/export.js,symbols/regular/Save.20.svg" reviewed=2026-12-23 of=72b3b69238b5 -->
# How to use a symbol

Find a symbol at <https://iodine.impossibleos.co>, open it, and choose under "As" what you need. "Copy" puts it on the clipboard and "Save" gives a file. Everything is made in your own browser.

The examples here are Save, Regular, 20 pixels, exactly as the site gives them. A test takes each one from the site, compares it with this page and runs it.

## Which size

Each symbol is drawn twice, for 16 and for 20 pixels. Sizes that are a multiple of 20 up to 80 use the 20 pixel drawing, all others the 16 pixel one. A whole multiple stays sharp: 16, 20, 32, 40, 48, 60, 64, 80, 96, 128, 256 and 512. 24 is one and a half times the 16 pixel drawing, so its edges are softer.

## Pictures

| As | What you get |
| --- | --- |
| SVG | The drawing in your size, colours and direction. |
| SVG as drawn | The file of Impossible SDK, byte for byte. |
| PNG | A picture in your size, clear or on a background colour. |
| Windows icon (ICO) | One file with 16, 20, 24, 32, 40, 48, 64 and 256 pixels. |

The files as drawn also have an address of their own: `https://iodine.impossibleos.co/svg/regular/Save.svg` for 16 pixels and `https://iodine.impossibleos.co/svg/regular/Save.20.svg` for 20.

## On a page

### HTML

Paste it where the symbol should stand. Without a chosen colour it takes the colour of the text around it.

```html
<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M1.5 2A0.5 0.5 0 0 1 2 1.5L14.5 1.5L18.5 5.5L18.5 18A0.5 0.5 0 0 1 18 18.5L2 18.5A0.5 0.5 0 0 1 1.5 18Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/><path d="M5.5 1.5L5.5 6.5L13.5 6.5L13.5 1.5" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 10.5H14A0.5 0.5 0 0 1 14.5 11V16A0.5 0.5 0 0 1 14 16.5H6A0.5 0.5 0 0 1 5.5 16V11A0.5 0.5 0 0 1 6 10.5Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/></svg>
```

It is hidden from screen readers, because a symbol nearly always stands beside its word. A button that has only the symbol needs a name of its own: `<button aria-label="Save">`.

### Data address

```text
data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' width='20' height='20'%3E%3Cpath d='M1.5 2A0.5 0.5 0 0 1 2 1.5L14.5 1.5L18.5 5.5L18.5 18A0.5 0.5 0 0 1 18 18.5L2 18.5A0.5 0.5 0 0 1 1.5 18Z' fill='none' stroke='currentColor' stroke-width='1.0' stroke-linejoin='round'/%3E%3Cpath d='M5.5 1.5L5.5 6.5L13.5 6.5L13.5 1.5' fill='none' stroke='currentColor' stroke-width='1.0' stroke-linecap='round' stroke-linejoin='round'/%3E%3Cpath d='M6 10.5H14A0.5 0.5 0 0 1 14.5 11V16A0.5 0.5 0 0 1 14 16.5H6A0.5 0.5 0 0 1 5.5 16V11A0.5 0.5 0 0 1 6 10.5Z' fill='none' stroke='currentColor' stroke-width='1.0' stroke-linejoin='round'/%3E%3C/svg%3E
```

Use it as the address of a picture or a background. A picture has no text around it to take a colour from, so choose a colour first or it is black.

### React

`SaveIcon.jsx`:

```jsx
export function SaveIcon(props) {
  return (
    <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" {...props}><path d="M1.5 2A0.5 0.5 0 0 1 2 1.5L14.5 1.5L18.5 5.5L18.5 18A0.5 0.5 0 0 1 18 18.5L2 18.5A0.5 0.5 0 0 1 1.5 18Z" fill="none" stroke="currentColor" strokeWidth="1.0" strokeLinejoin="round"/><path d="M5.5 1.5L5.5 6.5L13.5 6.5L13.5 1.5" fill="none" stroke="currentColor" strokeWidth="1.0" strokeLinecap="round" strokeLinejoin="round"/><path d="M6 10.5H14A0.5 0.5 0 0 1 14.5 11V16A0.5 0.5 0 0 1 14 16.5H6A0.5 0.5 0 0 1 5.5 16V11A0.5 0.5 0 0 1 6 10.5Z" fill="none" stroke="currentColor" strokeWidth="1.0" strokeLinejoin="round"/></svg>
  );
}
```

```jsx
import {SaveIcon} from './SaveIcon.jsx';

export const App = () => <SaveIcon className="mine"/>;
```

### Vue

`SaveIcon.vue`:

```vue
<template>
  <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M1.5 2A0.5 0.5 0 0 1 2 1.5L14.5 1.5L18.5 5.5L18.5 18A0.5 0.5 0 0 1 18 18.5L2 18.5A0.5 0.5 0 0 1 1.5 18Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/><path d="M5.5 1.5L5.5 6.5L13.5 6.5L13.5 1.5" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 10.5H14A0.5 0.5 0 0 1 14.5 11V16A0.5 0.5 0 0 1 14 16.5H6A0.5 0.5 0 0 1 5.5 16V11A0.5 0.5 0 0 1 6 10.5Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/></svg>
</template>
```

```vue
<script setup>
import SaveIcon from './SaveIcon.vue';
</script>

<template><SaveIcon class="mine"/></template>
```

### Svelte

`SaveIcon.svelte`, for Svelte 5:

```svelte
<script>
  let props = $props();
</script>

<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" {...props}><path d="M1.5 2A0.5 0.5 0 0 1 2 1.5L14.5 1.5L18.5 5.5L18.5 18A0.5 0.5 0 0 1 18 18.5L2 18.5A0.5 0.5 0 0 1 1.5 18Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/><path d="M5.5 1.5L5.5 6.5L13.5 6.5L13.5 1.5" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 10.5H14A0.5 0.5 0 0 1 14.5 11V16A0.5 0.5 0 0 1 14 16.5H6A0.5 0.5 0 0 1 5.5 16V11A0.5 0.5 0 0 1 6 10.5Z" fill="none" stroke="currentColor" stroke-width="1.0" stroke-linejoin="round"/></svg>
```

```svelte
<script>
  import SaveIcon from './SaveIcon.svelte';
</script>

<SaveIcon class="mine"/>
```

Some drawings, most of them Filled or Accent, cut one shape out of another with a mask. Each use of a component names its masks itself, so a component may stand on a page as often as you like. That needs React 18, Vue 3.5 or Svelte 5.20. HTML has fixed names: use a symbol with a mask twice in one page only when you copied it twice with different settings, or take the sprite.

A component in another style has the style at its end: `SaveIconFilled`.

## In C, with Impossible UI

```c
#include "icon.h"

/* Save, 20 pixels, from its 20 pixel drawing. False when memory ran out. */
bool draw_save(im_surface *surface, im_allocator alloc, im_fixed left, im_fixed top)
{
    im_rect bounds = { left, top, left + 20 * IM_ONE, top + 20 * IM_ONE };
    return im_icon_draw_grid(surface, alloc, IM_ICON_SAVE,
                             IM_ICON_REGULAR, IM_ICON_GRID_20, bounds,
                             0xFF000000, 0xFF0078D4, false);
}
```

Call it with your surface, your allocator and the place of the top left corner. The drawing is named, because the SDK would otherwise choose one by size. A symbol of the second part also includes `icon_more_data.h` and calls `im_icon_add_more()`. The site offers C once the copied batch names its symbols in C.

## With the Iodine font

The font holds fewer symbols than the site. Where it has the symbol, the site also offers its character. It says beside it whether the font shows this very drawing, an older one or another one. The font of the release that the site was built with is linked on every symbol's page.

### Character

The one character itself, to paste into a text that is set in Iodine.

### CSS

```css
@font-face {
  font-family: Iodine;
  src: url("Iodine-Regular.woff2") format("woff2");
}
.icon-save::before {
  content: "\E74E";
  font: 20px/1 Iodine;
}
```

```html
<i class="icon-save" aria-hidden="true"></i>
```

### XAML

```xml
<FontIcon Glyph="&#xE74E;" FontFamily="ms-appx:///Assets/Iodine-Regular.ttf#Iodine" FontSize="20"/>
```

### Win32

```c
/* Iodine-Regular.ttf is installed, or added with AddFontResourceExW. */
HFONT font = CreateFontW(-20, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET,
                         OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Iodine");
HGDIOBJ old = SelectObject(dc, font);
TextOutW(dc, x, y, L"\xE74E", 1);
SelectObject(dc, old);
DeleteObject(font);
```

## Many symbols at once

"Choose" above the grid starts a choice. Click or tap symbols, hold Shift for a range, or take "All shown" after a search. The choice stays while you search on. A symbol without the chosen style comes in Regular, and the bar says how many do.

| As | What you get |
| --- | --- |
| ZIP of SVG files | Both drawings of each symbol, the licence and `symbols.json`. |
| SVG sprite | One file for a website, each symbol under its name. |
| JSON list | Name, meaning, role, code points and both drawings, for a program. |

A symbol out of the sprite, which has to come from the same site as the page:

```html
<svg width="20" height="20" aria-hidden="true"><use href="iodine-symbols.svg#Save"/></svg>
```

The whole set is one file: <https://iodine.impossibleos.co/download/iodine-symbols.zip>.

## Licence

The symbols are free to use under the [licence](../LICENSE) of this repository.
