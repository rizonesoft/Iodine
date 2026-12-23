/* Every symbol in every form it can be taken in, against the SDK's own files.
 *
 *   node tools/browser/every.mjs <built folder> <symbols folder> [--text] [a symbol ...]
 *
 * The code of the built site makes them: text here in Node, pictures in Chromium (not with --text).
 * Prints one line of JSON for each fault: {symbol, form, what}. The last line, {looked, forms}, tells how many drawings
 * were looked at, and how many in each form: without it the look was cut short.
 */
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [folder, source, ...more] = process.argv.slice(2), only = more.filter(w => w !== '--text'), STYLES = ['regular', 'filled', 'accent'], json = path => JSON.parse(readFileSync(path, 'utf8'));
const {KINDS} = await import(pathToFileURL(resolve(folder, 'export.js')));
const {symbols} = json(join(folder, 'data/symbols.json')), parts = Object.fromEntries(STYLES.flatMap(s => [16, 20].map(n => [`${s}-${n}`, json(join(folder, `data/${s}-${n}.json`)).drawings])));
const theirs = new Map(json(join(source, 'index.json')).map(s => [s.name, s])), at = new Map(symbols.map((s, i) => [s[0], i]));
const read = (name, style, n) => { const own = `${style}/${name}${n === 20 ? '.20' : ''}.svg`; try { return readFileSync(join(source, own), 'utf8'); } catch { return readFileSync(join(source, 'more', own), 'utf8'); } };
const own = name => { try { return readFileSync(join(folder, 'icons', name, 'index.html'), 'utf8'); } catch { return ''; } }, offers = (page, what) => page.match(new RegExp(`<div class="take"[^>]* data-${what}="([^"]*)"`))?.[1] ?? '';
const FORMS = JSON.parse(readFileSync(new URL('../forms.json', import.meta.url), 'utf8'));
const aliases = new Map();
for (const [code, name] of Object.entries(json(join(source, 'legacy-aliases.json')))) aliases.set(name, [...(aliases.get(name) ?? []), code.replace('U+', '')]);
let faults = 0;
const forms = {}, count = kind => { forms[kind] = (forms[kind] ?? 0) + 1; };
const fault = (symbol, form, what) => { faults++; console.log(JSON.stringify({symbol, form, what})); };
/* The whole drawing, whatever language is around it: every shape in its order and its group, with all it says of itself. A mask counts by its place, because each language names it anew. */
const shapes = text => {
  const ids = [];
  return [...text.replace(/^[^]*?(?=<svg)/, '').matchAll(/<(\/?)(svg|defs|mask|g|rect|path)\b([^>]*)/g)].map(([, end, tag, more]) => end + tag + [...more.matchAll(/\s:?([a-zA-Z-]+)=(?:"([^"]*)"|'([^']*)'|\{`([^`]*)`\})/g)]
    .map(([, k, ...v]) => [k.toLowerCase().replaceAll('-', ''), v.find(x => x !== undefined).replaceAll('`', '')])
    .filter(([k]) => tag !== 'svg' || k === 'viewbox' || k === 'width' || k === 'height')
    .map(([k, v]) => { if (k === 'id') ids.push(v); return ` ${k}=${k === 'id' ? ids.length : k === 'mask' ? ids.indexOf(v.slice(5, -1)) + 1 : k === 'd' ? v : v.toLowerCase()}`; }).sort().join('')).join('\n');
};
const ACCENT = '#0078d4', asked = svg => svg.replace(/<path data-layer="accent"([^>]*)>/g, (_, more) => `<path${more.replaceAll('currentColor', ACCENT)}>`);
const letter = {character: d => String.fromCodePoint(parseInt(d.code, 16)), css: d => `"\\${d.code}"`, xaml: d => `"&#x${d.code};"`, win32: d => `L"\\x${d.code}"`, c: d => d.c};
const jobs = [];
/* The forms are said a second time in tools/forms.json: one the website lost, or got without a check, is found. SVG as drawn is the file itself. */
const meant = Object.values(FORMS).flat();
for (const kind of new Set([...meant, ...Object.keys(KINDS)])) if (kind !== 'raw' && (!KINDS[kind] || !meant.includes(kind))) fault('every symbol', kind, KINDS[kind] ? 'is offered, and nobody checks it' : 'is not offered');
for (const [needs, all] of Object.entries(FORMS)) for (const kind of all) if (KINDS[kind] && KINDS[kind].needs !== (needs === 'all' ? undefined : needs)) fault('every symbol', kind, `is offered to those with ${KINDS[kind].needs ?? 'anything'}, not with ${needs}`);
for (const [name, about] of theirs) {
  if (only.length && !only.includes(name)) continue;
  if (!at.has(name)) { fault(name, 'all', 'is not in the list of the website'); continue; }
  const row = symbols[at.get(name)], page = own(name), codes = [about.codepoint?.slice(2), ...(aliases.get(name) ?? [])];
  if (offers(page, 'code') && !codes.includes(offers(page, 'code'))) fault(name, 'character', `U+${offers(page, 'code')} is not its own`);
  if (row[7] && !offers(page, 'code')) fault(name, 'character', 'the font has it, and its page does not offer it');
  if (offers(page, 'c') !== (about.c ?? '')) fault(name, 'c', `${offers(page, 'c') || 'nothing'} is offered, not ${about.c}`);
  for (const style of about.styles) {
    const want = {16: read(name, style, 16), 20: read(name, style, 20)}, inner = Object.fromEntries([16, 20].map(n => [n, parts[`${style}-${n}`][at.get(name)] ?? '']));
    /* The character and the C identifier are the ones its page offers, and none when it offers none. */
    const d = {name, style, mirror: about.mirror, inner, code: offers(page, 'code'), c: offers(page, 'c')};
    /* What has to be there is asked for, not what the website happens to have. The two pictures come below, in a browser. */
    for (const kind of [...FORMS.all.filter(k => k !== 'png' && k !== 'ico'), ...(d.c ? FORMS.c : []), ...(d.code ? FORMS.code : [])]) { const text = KINDS[kind]?.text; if (typeof text !== 'function') { fault(name, kind, `${style}: is not made`); continue; } count(kind); for (const size of [16, 20]) {
      let made = '';
      try { made = text(d, {size, colour: '', accent: ACCENT, rtl: false}); } catch (e) { made = String(e); }
      if (kind === 'data') made = decodeURIComponent(made);
      if (kind in letter ? !made.includes(letter[kind](d)) : shapes(made) !== shapes(asked(want[size]))) fault(name, kind, `${style}, ${size} pixels: not the drawing of the SDK`);
    } }
    jobs.push({name, style, d, want});
  }
  if (row[4] !== +about.mirror) fault(name, 'all', 'turns, or does not, unlike the SDK says');
}
const total = jobs.length;
if (!more.includes('--text')) {
  const {chromium} = await import('playwright-core'), {serve} = await import('./serve.mjs');
  const site = await serve(folder), browser = await chromium.launch();
  try {
    const take = () => { const some = jobs.splice(0, 100); some.forEach(() => { count('png'); count('ico'); }); return some; };
    await Promise.all([0, 1].map(async () => {
      const page = await browser.newPage();
      await page.goto(site.address + '/404.html');
      while (jobs.length) for (const [name, form, what] of await page.evaluate(async some => {
        const {KINDS, png, ico} = await import('/export.js'), found = [];
        if (!KINDS.png || !KINDS.ico) return some.map(d => [d.name, KINDS.png ? 'ico' : 'png', 'is not offered']);
        const canvas = document.createElement('canvas'), on = canvas.getContext('2d', {willReadFrequently: true});
        const seen = async (address, size) => {
          const image = new Image(); image.src = address; await image.decode();
          canvas.width = canvas.height = size; on.drawImage(image, 0, 0, size, size);
          return on.getImageData(0, 0, size, size).data;
        };
        const from = async blob => { const address = URL.createObjectURL(blob); try { return await seen(address, (await createImageBitmap(blob)).width); } finally { URL.revokeObjectURL(address); } };
        const same = (a, b) => { let ink = 0; for (let i = 0; i < b.length; i++) { if (i % 4 === 3) ink = Math.max(ink, b[i]); if (Math.abs(a[i] - b[i]) > 3 && (i % 4 === 3 || b[i | 3] > 3)) return 'not the drawing of the SDK'; } return ink > 100 ? a.length === b.length ? '' : 'another size' : 'draws nothing'; };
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
      }, take())) fault(name, form, what);
    }));
  } finally { await browser.close(); site.close(); }
  }
console.log(JSON.stringify({looked: total, forms}));
process.exitCode = faults ? 1 : 0;
