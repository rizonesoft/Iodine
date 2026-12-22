/* Every symbol in every form it can be taken in, against the SDK's own files.
 *
 *   node tools/browser/every.mjs <built folder> <symbols folder> [--text] [a symbol ...]
 *
 * The code of the built site makes them: text here in Node, pictures in Chromium (not with --text).
 * Prints one line of JSON for each fault: {symbol, form, what}.
 */
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [folder, source, ...more] = process.argv.slice(2), only = more.filter(w => w !== '--text'), STYLES = ['regular', 'filled', 'accent'], json = path => JSON.parse(readFileSync(path, 'utf8'));
const {KINDS} = await import(pathToFileURL(resolve(folder, 'export.js')));
const {symbols} = json(join(folder, 'data/symbols.json')), parts = Object.fromEntries(STYLES.flatMap(s => [16, 20].map(n => [`${s}-${n}`, json(join(folder, `data/${s}-${n}.json`)).drawings])));
const theirs = new Map(json(join(source, 'index.json')).map(s => [s.name, s])), at = new Map(symbols.map((s, i) => [s[0], i]));
const read = (name, style, n) => { const own = `${style}/${name}${n === 20 ? '.20' : ''}.svg`; try { return readFileSync(join(source, own), 'utf8'); } catch { return readFileSync(join(source, 'more', own), 'utf8'); } };
let faults = 0;
const fault = (symbol, form, what) => { faults++; console.log(JSON.stringify({symbol, form, what})); };
/* The shapes in the order they are drawn, whatever language is around them. */
const shapes = text => [...text.replace(/^[^]*?<svg[^>]*>/, '').matchAll(/<(path|rect|mask|g)\b([^>]*)/g)].map(([, tag, more]) =>
  tag + [...more.matchAll(/\s(d|x|y|width|height|stroke-?width)=["']([^"']*)["']/gi)].map(([, k, v]) => ` ${k.toLowerCase().replace('-', '')}=${v}`).sort().join('')).join('\n');
const letter = {character: d => String.fromCodePoint(parseInt(d.code, 16)), css: d => `"\\${d.code}"`, xaml: d => `"&#x${d.code};"`, win32: d => `L"\\x${d.code}"`, c: d => d.c};
const jobs = [];
for (const [name, about] of theirs) {
  if (only.length && !only.includes(name)) continue;
  if (!at.has(name)) { fault(name, 'all', 'is not in the list of the website'); continue; }
  const row = symbols[at.get(name)];
  for (const style of about.styles) {
    const want = {16: read(name, style, 16), 20: read(name, style, 20)}, inner = Object.fromEntries([16, 20].map(n => [n, parts[`${style}-${n}`][at.get(name)] ?? '']));
    /* A code of its own stands for one the font or the SDK may not have: only the writing of it is looked at. */
    const d = {name, style, mirror: about.mirror, inner, code: (about.codepoint ?? 'U+E000').slice(2), c: about.c ?? 'IM_ICON_NONE'};
    for (const [kind, {text}] of Object.entries(KINDS)) if (text) for (const size of [16, 20]) {
      let made = '';
      try { made = text(d, {size, colour: '', accent: '', rtl: false}); } catch (e) { made = String(e); }
      if (kind === 'data') made = decodeURIComponent(made);
      if (kind in letter ? !made.includes(letter[kind](d)) : shapes(made) !== shapes(want[size]) || !shapes(made)) fault(name, kind, `${style}, ${size} pixels: not the drawing of the SDK`);
    }
    jobs.push({name, style, d, want});
  }
  if (row[4] !== +about.mirror) fault(name, 'all', 'turns, or does not, unlike the SDK says');
}
if (!more.includes('--text')) {
  const {chromium} = await import('playwright-core'), {serve} = await import('./serve.mjs');
  const site = await serve(folder), browser = await chromium.launch(), total = jobs.length;
  try {
    await Promise.all([0, 1].map(async () => {
      const page = await browser.newPage();
      await page.goto(site.address + '/404.html');
      while (jobs.length) for (const [name, form, what] of await page.evaluate(async some => {
        const {png, ico} = await import('/export.js'), found = [];
        const canvas = document.createElement('canvas'), on = canvas.getContext('2d', {willReadFrequently: true});
        const seen = async (address, size) => {
          const image = new Image(); image.src = address; await image.decode();
          canvas.width = canvas.height = size; on.drawImage(image, 0, 0, size, size);
          return on.getImageData(0, 0, size, size).data;
        };
        const from = async blob => { const address = URL.createObjectURL(blob); try { return await seen(address, (await createImageBitmap(blob)).width); } finally { URL.revokeObjectURL(address); } };
        const same = (a, b) => { let ink = 0; for (let i = 0; i < b.length; i++) { if (i % 4 === 3) ink = Math.max(ink, b[i]); if (Math.abs(a[i] - b[i]) > 3 && b[i | 3] > 3) return 'not the drawing of the SDK'; } return ink > 100 ? a.length === b.length ? '' : 'another size' : 'draws nothing'; };
        for (const {name, style, d, want} of some) {
          const look = {colour: '#0b1830', accent: '#0078d4', back: '', rtl: false}, right = {};
          for (const size of [16, 20]) {
            const own = want[size].replace(/<path data-layer="accent"[^>]*>/g, p => p.replaceAll('currentColor', look.accent)).replaceAll('currentColor', look.colour);
            right[size] = await seen('data:image/svg+xml,' + encodeURIComponent(own), size);
            const wrong = same(await from(await png(d, {...look, size})), right[size]);
            if (wrong) found.push([name, 'png', `${style}, ${size} pixels: ${wrong}`]);
          }
          const icon = new DataView(await (await ico(d, {...look, size: 16})).arrayBuffer());
          for (const [frame, size] of [[0, 16], [1, 20]]) { /* the frame turned back into a picture */
            const start = icon.getUint32(6 + 16 * frame + 12, true) + 40, data = new Uint8ClampedArray(size * size * 4);
            for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
              const i = start + ((size - 1 - y) * size + x) * 4, o = (y * size + x) * 4;
              data.set([icon.getUint8(i + 2), icon.getUint8(i + 1), icon.getUint8(i), icon.getUint8(i + 3)], o);
            }
            const wrong = same(data, right[size]);
            if (wrong) found.push([name, 'ico', `${style}, ${size} pixels: ${wrong}`]);
          }
        }
        return found;
      }, jobs.splice(0, 100))) fault(name, form, what);
    }));
  } finally { await browser.close(); site.close(); }
  console.error(`${total} drawings in their styles: ${faults} faults`);
}
process.exitCode = faults ? 1 : 0;
