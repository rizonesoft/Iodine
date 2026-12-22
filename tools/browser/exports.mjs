/* Every form a symbol can be taken in, taken with the site's own buttons in Chromium.
 *
 *   node tools/browser/exports.mjs <built folder> <symbols folder> <new folder>
 *
 * What the browser hands over goes to the new folder, with `made.json`, which says of each
 * file how it was asked for, and with the pixels it should have. tests/test_exports.py reads them.
 * What only a browser can show (HTML, components, the sprite) is compared here.
 */
import assert from 'node:assert/strict';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
import {compile} from 'svelte/compiler';
import {compileScript, compileTemplate, parse} from 'vue/compiler-sfc';
import {file as called} from '../../site/export.js';
import {serve} from './serve.mjs';

const [folder, source, out] = process.argv.slice(2), modules = fileURLToPath(new URL('node_modules', import.meta.url));
const symbols = JSON.parse(readFileSync(join(source, 'index.json'), 'utf8')), SIZES = [16, 20, 24, 32, 40, 48, 60, 64, 80, 96, 128, 256, 512];
const read = (name, style, n) => { const own = `${style}/${name}${n === 20 ? '.20' : ''}.svg`; try { return readFileSync(join(source, own), 'utf8'); } catch { return readFileSync(join(source, 'more', own), 'utf8'); } };
mkdirSync(join(out, 'pixels'), {recursive: true});
const masked = symbols.find(s => !s.codepoint && s.styles.includes('accent') && read(s.name, 'accent', 16).includes('<mask') && read(s.name, 'accent', 20).includes('<mask')).name;
/* Both parts, all styles, masks, one that turns, with and without colours. */
const CASES = [
  {name: 'Save', style: 'regular'}, {name: 'Save', style: 'filled', colour: '#107c10', sizes: [16, 20, 24]}, {name: 'Back', style: 'regular', rtl: true, colour: '#c42b1c', sizes: [16, 20, 24]},
  {name: masked, style: 'accent', colour: '#0b1830', accent: '#ff8c00'}, {name: 'TooltipQuoteOff', style: 'accent', sizes: [16, 20, 24]}];
const site = await serve(folder), browser = await chromium.launch(), context = await browser.newContext({viewport: {width: 1440, height: 1000}, acceptDownloads: true});
const paper = await context.newPage(), made = [];
let count = 0;
await paper.goto(site.address + '/404.html');

/* The pixels of an SVG at a size, by hand from the SDK's own file: colours put in, turned pixel by pixel. */
const pixels = async (svg, size, back = '', turn = false) => Buffer.from(await paper.evaluate(async ({svg, size, back, turn}) => {
  const image = new Image(), canvas = Object.assign(document.createElement('canvas'), {width: size, height: size}), on = canvas.getContext('2d');
  image.src = svg.startsWith('data:') ? svg : 'data:image/svg+xml,' + encodeURIComponent(svg);
  await image.decode();
  if (back) { on.fillStyle = back; on.fillRect(0, 0, size, size); }
  if (turn) { on.translate(size, 0); on.scale(-1, 1); }
  on.drawImage(image, 0, 0, size, size);
  const {data} = on.getImageData(0, 0, size, size);
  let text = '';
  for (let i = 0; i < data.length; i += 8192) text += String.fromCharCode(...data.subarray(i, i + 8192));
  return btoa(text);
}, {svg, size, back, turn}), 'base64');
const drawnAt = size => [20, 40, 60, 80].includes(size) ? 20 : 16;
const wanted = (c, size, back) => pixels(read(c.name, c.style, drawnAt(size)).replace(/width="\d+" height="\d+">/, `width="${size}" height="${size}">`)
  .replace(/<path data-layer="accent"[^>]*>/g, p => p.replaceAll('currentColor', c.accent ?? '#0078d4')).replaceAll('currentColor', c.colour ?? '#000000'), size, back, c.rtl);
const near = (a, b, what) => {
  let ink = 0, most = 0;
  for (let i = 0; i < a.length; i += 4) { /* where nothing is seen a colour does not count */
    ink = Math.max(ink, b[i + 3]);
    for (let k = 0; k < 4; k++) most = Math.max(most, k === 3 ? Math.abs(a[i + 3] - b[i + 3]) : Math.abs(a[i + k] * a[i + 3] - b[i + k] * b[i + 3]) / 255);
  }
  assert.ok(ink > 100 && most <= 3 && a.length === b.length, `${what}: ${ink > 100 ? `off by ${Math.round(most)}` : 'nothing drawn'}`);
};

/* Chromium drops the eleventh file of a page without a word when each came within a second of the last. No person is that quick, this is. */
const burst = new Map();
const taken = async (page, press, about) => {
  burst.set(page, (burst.get(page) ?? 0) + 1);
  if (burst.get(page) % 9 === 0) await page.waitForTimeout(1200);
  const own = String(++count).padStart(3, '0'), [file] = await Promise.all([page.waitForEvent('download'), page.click(press)]).catch(async e => { throw new Error(`${JSON.stringify(about)}: the page says ${JSON.stringify(await page.locator('.told').allTextContents())}; ${e.message.slice(0, 90)}`); }), name = `${own}-${file.suggestedFilename()}`;
  await file.saveAs(join(out, name));
  made.push({file: name, ...about});
  return join(out, name);
};
async function one(c) {
  const own = await chromium.launch(), page = await own.newPage({viewport: {width: 1440, height: 1000}}), hex = v => v.slice(1);
  await page.goto(`${site.address}/?symbol=${c.name}&style=${c.style}${c.colour ? '&colour=' + hex(c.colour) : ''}${c.accent ? '&accent=' + hex(c.accent) : ''}${c.rtl ? '&dir=rtl' : ''}&size=32`);
  await page.waitForSelector('#panel [name=as]');
  assert.equal(await page.inputValue('#panel [name=size]'), '32');
  const texts = {}, offered = await page.$$eval('#panel [name=as] option', all => all.map(o => o.value));
  await page.selectOption('[name=as]', 'png');
  for (const size of c.sizes ?? SIZES) for (const back of size === 48 ? ['', '#ffe600'] : ['']) {
    await page.selectOption('[name=size]', String(size));
    await page.setChecked('[name=back-on]', !!back);
    if (back) await page.fill('[name=back]', back);
    const about = {...c, kind: 'png', size, back, pixels: `pixels/${c.name}-${c.style}-${size}${back && '-back'}.rgba`};
    writeFileSync(join(out, about.pixels), await wanted(c, size, back));
    await taken(page, '[name=save]', about);
  }
  for (const kind of offered.filter(k => k !== 'png')) {
    await page.selectOption('[name=as]', kind);
    if (await page.isVisible('[name=size]')) await page.selectOption('[name=size]', '20');
    const path = await taken(page, '[name=save]', {...c, kind, size: 20});
    if (kind !== 'ico') texts[kind] = readFileSync(path, 'utf8');
  }
  await own.close();
  return {c, texts, offered};
}
const all = [];
/* Two browsers at a time on a computer that others work on too. */
const waiting = CASES.map((c, n) => [n, c]);
await Promise.all(Array.from({length: process.env.CI ? 5 : 2}, async () => { while (waiting.length) { const [n, c] = waiting.shift(); all[n] = await one(c); } }));

/* SVG, HTML and data address as they are; components as a program has them. */
const plugin = {name: 'components', setup(b) {
  b.onLoad({filter: /\.vue$/}, a => {
    const {descriptor: d} = parse(readFileSync(a.path, 'utf8'), {filename: a.path});
    return {contents: d.scriptSetup ? compileScript(d, {id: 'x', inlineTemplate: true}).content : compileTemplate({source: d.template.content, filename: a.path, id: 'x'}).code + '\nexport default {render}'};
  });
  b.onLoad({filter: /\.svelte$/}, a => ({contents: compile(readFileSync(a.path, 'utf8'), {filename: a.path, generate: 'client'}).js.code}));
}};
const PLACE = "document.querySelector('#place')", uses = {
  react: f => `import {createRoot} from 'react-dom/client'; import {flushSync} from 'react-dom'; import * as All from ${f}; const Icon = Object.values(All)[0]; const root = createRoot(${PLACE}); flushSync(() => root.render(<Icon className="mine"/>));`,
  vue: f => `import {createApp, h} from 'vue'; import Icon from ${f}; createApp({render: () => h(Icon, {class: 'mine'})}).mount(${PLACE});`,
  svelte: f => `import {mount, flushSync} from 'svelte'; import Icon from ${f}; mount(Icon, {target: ${PLACE}, props: {class: 'mine'}}); flushSync();`,
};
const bundled = async (kind, path) => (await build({stdin: {contents: uses[kind](JSON.stringify(path)), resolveDir: out, loader: 'jsx'},
  bundle: true, write: false, format: 'iife', jsx: 'automatic', nodePaths: [modules], conditions: ['browser'], plugins: [plugin], logLevel: 'error',
  define: {'process.env.NODE_ENV': '"production"', __VUE_OPTIONS_API__: 'true', __VUE_PROD_DEVTOOLS__: 'false', __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: 'false'}})).outputFiles[0].text;
const shown = async (html, script) => { /* put on a page, and read from it */
  const page = await context.newPage();
  await page.setContent(`<body style="color:#000"><div id="place">${html}</div>`);
  if (script) await page.evaluate(script);
  const [svg, own] = await page.$eval('#place svg', s => { s.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); return [new XMLSerializer().serializeToString(s), s.getAttribute('class')]; });
  await page.close();
  return [svg, own];
};
for (const {c, texts} of all) {
  const want = await wanted(c, 20), what = kind => `${c.name}, ${c.style}, ${kind}`;
  assert.equal(texts.raw, read(c.name, c.style, 20));
  near(await pixels(texts.svg, 20), want, what('SVG'));
  near(await pixels(texts.data, 20), want, what('data address'));
  near(await pixels((await shown(texts.html))[0], 20), want, what('HTML'));
  for (const kind of Object.keys(uses)) {
    const file = made.find(m => m.kind === kind && m.name === c.name && m.style === c.style).file, [svg, own] = await shown('', await bundled(kind, './' + file));
    assert.equal(own, 'mine', `${what(kind)} passes on what it is given`);
    near(await pixels(svg, 20), want, what(kind));
  }
}
/* docs/use.md: what stands under a kind's heading is what the site gives, and the lines that use it work. */
const guide = readFileSync(new URL('../../docs/use.md', import.meta.url), 'utf8'), said = {};
for (const [, title, text] of guide.matchAll(/^##+ (.*)\n([^]*?)(?=^##|$(?![^]))/gm)) said[title] = [...text.matchAll(/^```\w+\n([^]*?)^```$/gm)].map(m => m[1].trimEnd());
{
  const {c, texts} = all[0], want = await wanted(c, 20), own = join(out, 'guide');
  const titles = {html: 'HTML', data: 'Data address', react: 'React', vue: 'Vue', svelte: 'Svelte', c: 'In C, with Impossible UI', css: 'CSS', xaml: 'XAML', win32: 'Win32'};
  for (const [kind, title] of Object.entries(titles)) assert.equal(said[title][0], texts[kind].trimEnd(), `docs/use.md, ${title}`);
  mkdirSync(own);
  for (const [kind, end] of [['react', 'jsx'], ['vue', 'vue'], ['svelte', 'svelte']]) {
    writeFileSync(join(own, `SaveIcon.${end}`), said[titles[kind]][0]); writeFileSync(join(own, `App.${end}`), said[titles[kind]][1]);
    const [svg, name] = await shown('', await bundled(kind, `./guide/App.${end}`));
    assert.equal(name, 'mine'); near(await pixels(svg, 20), want, `docs/use.md, use in ${kind}`);
  }
}
/* Two of one symbol on a page, the first hidden: the second has masks of its own, so it is still whole. */
{
  const page = await context.newPage(), c = all.find(({c}) => c.name === masked).c, html = [], marks = text => [...text.matchAll(/ id="([^"]+)"/g)].map(m => m[1]);
  await page.goto(`${site.address}/icons/${masked}/`);
  await page.waitForSelector('.take form');
  await page.selectOption('[name=as]', 'html');
  for (const [style, size, colour] of [['accent', 16, ''], ['accent', 32, ''], ['accent', 20, ''], ['accent', 32, '#c42b1c'], ['filled', 32, '']]) {
    if (!symbols.find(s => s.name === masked).styles.includes(style)) continue;
    await page.click(`.styles label:has([value=${style}])`);
    await page.setChecked('[name=colour-on]', !!colour); if (colour) await page.fill('[name=colour]', colour);
    await page.selectOption('[name=size]', String(size));
    await page.waitForFunction(([size, colour]) => { const t = document.querySelector('.see pre')?.textContent ?? ''; return t.includes(`width="${size}"`) && t.includes(colour || 'currentColor'); }, [size, colour]);
    html.push(await page.textContent('.see pre'));
  }
  const ids = html.flatMap(marks);
  assert.ok(html.length >= 4 && ids.length >= html.length && new Set(ids).size === ids.length, `masks: ${ids}`);
  const whole = async (first, wait) => {
    await page.setContent(`<body style="margin:0;color:#000;background:#fff"><div id="one" style="visibility:hidden;height:40px">${first}</div><div id="two">${html[1]}</div>`);
    return page.locator('#two').screenshot();
  };
  assert.deepEqual(await whole(html[0]), await whole(''), 'a hidden drawing empties the other');
  await page.close();
  for (const [kind, end] of [['react', 'jsx'], ['vue', 'vue'], ['svelte', 'svelte']]) {
    const file = made.find(m => m.kind === kind && m.name === masked).file, page = await context.newPage();
    const twice = {react: "import * as All from './F'; const I = Object.values(All)[0]; export default () => <><I/><I/></>;",
      vue: "<script setup>\nimport I from './F';\n</script>\n<template><I/><I/></template>", svelte: "<script>\nimport I from './F';\n</script>\n<I/><I/>"}[kind].replace('./F', '../' + file);
    mkdirSync(join(out, 'twice'), {recursive: true}); writeFileSync(join(out, 'twice', `App.${end}`), twice);
    await page.setContent('<div id="place"></div>'); await page.evaluate(await bundled(kind, `./twice/App.${end}`));
    const both = await page.$$eval('#place svg', all => all.map(s => [[...s.querySelectorAll('[id]')].map(e => e.id), [...s.querySelectorAll('[mask]')].map(e => e.getAttribute('mask').slice(5, -1))]));
    assert.equal(both.length, 2, kind);
    assert.ok(both.every(([own, asked]) => own.length && asked.every(id => own.includes(id))) && !both[0][0].some(id => both[1][0].includes(id)), `${kind}: ${JSON.stringify(both)}`);
    await page.close();
  }
}
/* No two exports of all symbols have one file name, also where names differ only in capitals. */
for (const kind of ['svg', 'png', 'react', 'vue', 'svelte']) {
  const names = symbols.flatMap(s => s.styles.map(style => called({name: s.name, style}, kind, {size: 16}).toLowerCase()));
  assert.equal(new Set(names).size, names.length, `${kind}: ${names.filter((n, i) => names.indexOf(n) !== i)}`);
}
/* The character is one the font has, and only then is there font code. */
const table = JSON.parse(readFileSync(join(folder, 'data/symbols.json'), 'utf8')).symbols;
for (const {c, texts, offered} of all) {
  const code = readFileSync(join(folder, 'icons', c.name, 'index.html'), 'utf8').match(/ data-code="(\w+)"/)?.[1] ?? '';
  assert.equal(table.find(s => s[0] === c.name)[7] > 0, !!code);
  assert.equal(offered.includes('character'), !!code);
  if (!code) continue;
  assert.equal(texts.character, String.fromCodePoint(parseInt(code, 16)));
  const page = await context.newPage();
  await page.setContent(`<style>${texts.css}</style>${c.name === 'Save' ? said.CSS[1] : `<i class="${/\.(icon-[\w-]+)::before/.exec(texts.css)[1]}"></i>`}`);
  assert.equal(await page.$eval('i', i => getComputedStyle(i, '::before').content), `"${texts.character}"`);
  await page.setContent(`<body>${texts.xaml.replace(/<(\w+)/, '<div').replace('/>', '></div>')}`);
  assert.equal(await page.getAttribute('div', 'glyph'), texts.character);
  assert.equal(/L"\\x([0-9A-F]+)"/.exec(texts.win32)[1], code);
  await page.close();
}

/* A choice, by hand and across a search, in the Filled style, which not all of them have. */
const page = await context.newPage(), press = async name => { await page.fill('#q', name); await page.click(`#grid .cell[aria-label="${name}"]`); };
await page.goto(site.address + '/'); await page.waitForSelector('[data-ready]', {state: 'attached'});
await page.click('#choose');
for (const c of ['Save', 'Back', masked, 'TooltipQuoteOff']) await press(c);
await page.fill('#q', 'calendar'); await page.click('#pick-all');
const chosen = new Set(['Save', 'Back', masked, 'TooltipQuoteOff', ...await page.$$eval('#grid .cell', a => a.map(c => c.getAttribute('aria-label')))]);
await page.fill('#q', ''); await page.click('input[name=style][value=filled] >> xpath=..');
const about = {names: [...chosen], style: 'filled', plain: [...chosen].filter(n => !symbols.find(s => s.name === n).styles.includes('filled'))};
assert.ok(about.plain.length && about.plain.length < chosen.size);
await page.waitForFunction(n => new RegExp(`^${n} without a Filled drawing comes? in Regular`).test(document.querySelector('#pick-says').textContent), about.plain.length);
for (const kind of ['zip', 'json', 'sprite']) {
  await page.selectOption('#pick-as', kind);
  const path = await taken(page, '#pick-save', {kind, ...about});
  if (kind !== 'sprite') continue;
  const sprite = readFileSync(path, 'utf8');
  assert.equal((sprite.match(/<symbol /g)).length, chosen.size);
  for (const name of chosen) near(await pixels(sprite.replace('<svg ', '<svg width="20" height="20" color="#000" ').replace('</svg>', `<use href="#${name}" width="20" height="20"/></svg>`), 20),
    await wanted({name, style: about.plain.includes(name) ? 'regular' : 'filled'}, 20), `${name} in the sprite`);
  /* From a file of the same site, as docs/use.md has it. */
  await paper.route('**/iodine-symbols.svg', r => r.fulfill({contentType: 'image/svg+xml', body: sprite}));
  await paper.evaluate(html => { document.body.innerHTML = html; document.body.style.cssText = 'margin:0;background:#fff;color:#000'; }, said['Many symbols at once'][0]);
  await paper.waitForTimeout(500);
  assert.notDeepEqual(await paper.screenshot({clip: {x: 0, y: 0, width: 20, height: 20}}), await paper.screenshot({clip: {x: 30, y: 30, width: 20, height: 20}}), 'the sprite from a file shows nothing');
}
writeFileSync(join(out, 'made.json'), JSON.stringify(made, null, 1));
await browser.close(); site.close();
console.log(`${made.length} files taken`);
