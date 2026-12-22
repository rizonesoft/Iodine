/* The pictures of README.md: the built website in both themes, with one symbol open.

   node pictures.mjs <built site> <folder>    (tools/readme.py --pictures runs it) */
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {chromium} from 'playwright-core';
import {serve} from './serve.mjs';

const [folder, out] = process.argv.slice(2), site = await serve(folder), browser = await chromium.launch(), made = [];
for (const theme of ['light', 'dark']) {
  const page = await browser.newPage({viewport: {width: 1280, height: 860}, deviceScaleFactor: 2, colorScheme: theme, reducedMotion: 'reduce'});
  await page.goto(`${site.address}/?symbol=Camera&style=accent&size=32`);
  await page.waitForSelector('[data-ready]', {state: 'attached'});
  await page.waitForSelector('#panel .see pre');
  await page.evaluate(() => document.fonts.ready);
  const seen = await page.evaluate(() => {
    const shown = [...document.querySelectorAll('#grid .cell')].filter(c => { const r = c.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; });
    const light = colour => { const [r, g, b] = colour.match(/[\d.]+/g).map(Number); return r + g + b > 382; };
    return {cells: shown.length, empty: shown.filter(c => !c.querySelector('svg')?.childElementCount).length, open: document.querySelector('#chosen').textContent,
      pixels: document.querySelectorAll('#panel .px svg > *').length, light: light(getComputedStyle(document.body).backgroundColor)};
  });
  assert.ok(seen.cells > 50 && seen.empty === 0 && seen.open === 'Camera' && seen.pixels > 0, JSON.stringify(seen));
  assert.equal(seen.light, theme === 'light');
  made.push(await page.screenshot());
}
assert.ok(!made[0].equals(made[1]));
['light', 'dark'].forEach((theme, i) => writeFileSync(join(out, `site-${theme}.png`), made[i]));
await browser.close(); site.close();
