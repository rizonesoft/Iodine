/* Speed and use of resources, each beside its limit in tools/limits.json.
 *
 *   node tools/browser/limits.mjs <built folder> <symbols folder> --build <report of website.py --measure> [a part [a file of limits]]
 *
 * One thing after another, in Chromium, and nothing beside it: run it when the
 * other checks are through. Ends with 1 when a limit is passed, a measurement
 * is missing or a page did not do what was measured. With the name of a part (weight,
 * keys, scroll, memory, zip) only that one is measured, to look closer at it, and
 * a file of limits of its own shows what the verdict does at one of them.
 */
import assert from 'node:assert/strict';
import {existsSync, readdirSync, readFileSync, statSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {chromium} from 'playwright-core';
import {serve} from './serve.mjs';
import {compare, limits} from './table.mjs';

const [folder, source, flag, report, only, own] = process.argv.slice(2);
if (flag !== '--build' || !report) throw new Error('limits.mjs <built folder> <symbols folder> --build <report>');
const known = limits(readFileSync(own ?? new URL('../limits.json', import.meta.url), 'utf8')), measured = new Map();
const symbols = JSON.parse(readFileSync(join(source, 'index.json'), 'utf8'));
const searches = JSON.parse(readFileSync(new URL('../../tests/searches.json', import.meta.url), 'utf8'));
const DESKTOP = {width: 1440, height: 900}, PHONE = {width: 390, height: 844}, MB = 2 ** 20;
const note = (name, value) => { assert.ok(!measured.has(name), `${name} measured twice`); measured.set(name, value); };

/* The build tells what it used, and has to be the one that lies here. */
const files = readdirSync(folder, {recursive: true, withFileTypes: true}).filter(f => f.isFile()).map(f => statSync(join(f.parentPath, f.name)).size);
const build = JSON.parse(readFileSync(report, 'utf8')), batch = JSON.parse(readFileSync(join(folder, 'data/symbols.json'), 'utf8')).batch;
assert.deepEqual([build.batch, build.files, build.bytes], [batch, files.length, files.reduce((a, b) => a + b)], `${report} tells of another build: build again with --measure`);
assert.ok(build.ms > 0 && build.memory > 0, `${report} lacks a measurement`);
note('a build', build.ms);
note('most memory of a build', build.memory / MB);
note('size of the website for each symbol', build.bytes / 1024 / symbols.length);
note('files of the website for each symbol', build.files / symbols.length);

/* A short sign of a whole drawing, every letter of it. Two things alone may differ from place to place: how a browser writes an empty
   element, and the names of the masks, for which their numbers in the drawing stand, where they are given and where they are used. */
const sign = inner => {
  const ids = [...inner.matchAll(/\bid="([^"]*)"/g)].map(m => m[1]);
  const whole = inner.trim().replace(/\s*\/>|><\/(?:path|rect)>/g, '>').replace(/\bid="([^"]*)"|url\((?:&quot;|["']?)#([^)"'&]*)(?:&quot;|["']?)\)/g, (_, is, uses) => (is === undefined ? 'uses ' : 'is ') + ids.indexOf(is ?? uses));
  return [...whole].reduce((sum, c) => Math.imul(sum, 31) + c.charCodeAt(0) | 0, 7);
};
const parts = Object.create(null), site = await serve(folder), browser = await chromium.launch();

/* A page whose every answer is counted. A failed one, one from elsewhere and an error in the page end the run. */
async function open(path, {view = DESKTOP, slow = false, before} = {}) {
  const context = await browser.newContext({viewport: view, hasTouch: view === PHONE, isMobile: view === PHONE}), page = await context.newPage(), line = await context.newCDPSession(page);
  page.setDefaultTimeout(60000);
  const faults = [], asked = new Map();
  page.on('pageerror', e => faults.push(e.message));
  line.on('Network.requestWillBeSent', ({requestId, request, timestamp, wallTime}) => {
    if (/^(data|blob):/.test(request.url)) return;
    if (!request.url.startsWith(site.address + '/')) faults.push(`asks elsewhere: ${request.url}`);
    asked.set(requestId, {url: request.url, bytes: 0, from: timestamp, wall: wallTime});
  });
  line.on('Network.responseReceived', ({requestId, response}) => { if (asked.has(requestId) && response.status >= 400) faults.push(`${response.status}: ${response.url}`); });
  line.on('Network.loadingFinished', ({requestId, encodedDataLength, timestamp}) => { if (asked.has(requestId)) Object.assign(asked.get(requestId), {bytes: encodedDataLength, done: timestamp}); });
  line.on('Network.loadingFailed', ({requestId, errorText}) => { if (asked.has(requestId)) faults.push(`${errorText}: ${asked.get(requestId).url}`); });
  await line.send('Network.enable');
  await line.send('Network.setCacheDisabled', {cacheDisabled: true});
  if (slow) await line.send('Network.emulateNetworkConditions', {offline: false, latency: 150, downloadThroughput: 2e5, uploadThroughput: 1e5});
  if (view === PHONE) await line.send('Emulation.setCPUThrottlingRate', {rate: 4});
  await before?.(page, line);
  await page.goto(site.address + path, {waitUntil: 'commit'});
  const right = () => assert.deepEqual(faults, [], path);
  return {page, line, asked, right, end: async () => { right(); await context.close(); }};
}
const ready = page => page.waitForSelector('[data-ready]', {state: 'attached'});
const quiet = async page => { await page.waitForLoadState('load'); await page.waitForLoadState('networkidle'); };
const weigh = (name, asked) => {
  note(`bytes ${name}`, asked.reduce((sum, a) => sum + a.bytes, 0) / 1024);
  note(`requests ${name}`, asked.length);
};

/* When the first symbols can be seen. Two things have to be so: every cell in the window has the name and the whole drawing of its own
   symbol, and the picture on the screen shows every cell as the finished page does. The pictures are those the browser itself paints, so
   whatever may hide or change a symbol counts, without a list of the ways to do it. */
async function watch(page, line) {
  const drawn = JSON.parse(readFileSync(join(folder, 'data/regular-20.json'), 'utf8')).drawings, frames = [];
  await page.addInitScript(({names, signs, sign}) => {
    sign = (0, eval)(sign);
    const look = () => {
      const cells = [...document.querySelectorAll('#grid .cell')].filter(c => c.getBoundingClientRect().top < innerHeight);
      const there = cells.every((c, i) => c.getAttribute('aria-label') === names[i] && sign(c.querySelector('svg')?.innerHTML ?? '') === signs[i]) ? cells.length : 0;
      requestAnimationFrame(there > (innerWidth > 800 ? 50 : 20) ? now => { window.symbolsAt = now; } : look);
    };
    requestAnimationFrame(look);
  }, {names: symbols.slice(0, 400).map(s => s.name), signs: drawn.slice(0, 400).map(sign), sign: `${sign}`});
  line.on('Page.screencastFrame', ({data, metadata, sessionId}) => { frames.push({data, at: metadata.timestamp}); line.send('Page.screencastFrameAck', {sessionId}).catch(() => {}); });
  await line.send('Page.enable');
  await line.send('Page.startScreencast', {format: 'png', everyNthFrame: 1});
  return frames;
}
/* The number of the first picture in which every cell is as in the last one, where each has to show something. */
async function seen(page, line, frames, view) {
  /* The finished page is the one of five seconds after its start, four times the longest limit. */
  await page.evaluate(() => new Promise(done => setTimeout(done, Math.max(300, 5000 - performance.now()))));
  await line.send('Page.stopScreencast');
  const cells = await page.$$eval('#grid .cell svg', all => all.map(s => s.getBoundingClientRect()).filter(b => b.top >= 0 && b.bottom <= innerHeight).map(b => [Math.floor(b.x), Math.floor(b.y), Math.ceil(b.width), Math.ceil(b.height)]));
  const beside = await browser.newPage();
  const said = await beside.evaluate(async ([frames, cells, width]) => {
    const look = async data => {
      const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob());
      if (image.width !== width) throw new Error(`a picture is ${image.width} wide, not ${width}`);
      const canvas = new OffscreenCanvas(image.width, image.height), on = canvas.getContext('2d', {willReadFrequently: true});
      on.drawImage(image, 0, 0);
      return cells.map(box => on.getImageData(...box).data);
    };
    const last = await look(frames.at(-1)), empty = last.filter(d => d.every((v, i) => v === d[i % 4])).length;
    if (!cells.length || empty) return {empty: empty || 'no'};
    for (let n = 0; n < frames.length; n++) if ((await look(frames[n])).every((d, c) => d.every((v, i) => v === last[c][i]))) return {n};
  }, [frames.map(f => f.data), cells, view.width]);
  await beside.close();
  assert.equal(said.empty, undefined, `${said.empty} cells of the finished page show nothing`);
  return said.n;
}

/* The first symbols, on a slow line with nothing cached, and what had travelled by then. */
parts.weight = async () => {
  for (const view of [DESKTOP, PHONE]) {
    let frames;
    const {page, line, asked, end} = await open('/', {view, slow: true, before: async (...both) => { frames = await watch(...both); }});
    await page.waitForFunction(() => window.symbolsAt);
    await ready(page); await quiet(page);
    const [there, began] = await page.evaluate(() => [window.symbolsAt, performance.timeOrigin]);
    const n = await seen(page, line, frames, view), painted = frames.map(f => f.at * 1000 - began), at = Math.max(there, painted[n]);
    note(`first symbols${view === PHONE ? ' on a phone' : ''}`, at);
    if (view === DESKTOP) {
      /* Everything asked for by then counts whole, also what was still on its way. While the very next picture is painted the page may ask
         on, more or less of it on a fast or a busy machine, and that keeps nobody waiting: it does not count. */
      const next = painted.findIndex(t => t >= there), by = n <= next ? there : at;
      const all = [...asked.values()], until = all[0].from + (began + by) / 1000 - all[0].wall, early = all.filter(a => a.from <= until);
      assert.equal(all[0].url, site.address + '/');
      assert.ok(early.every(a => a.done), 'an answer did not end');
      weigh('to the first symbols', early);
    }
    await end();
  }
  for (const [name, path] of [['of the browser', '/'], ["of a symbol's page", '/icons/Save/']]) {
    const {page, asked, end} = await open(path);
    if (path === '/') await ready(page);
    await quiet(page);
    assert.ok([...asked.values()].every(a => a.done), 'an answer did not end');
    weigh(name, [...asked.values()]);
    await end();
  }
};

const shown = () => [document.querySelector('#count').textContent, ...[...document.querySelectorAll('#grid .cell')]
  .filter(c => { const box = c.getBoundingClientRect(); return box.top < innerHeight && box.bottom > 0 && c.querySelector('svg').childElementCount && c.querySelector('svg').checkVisibility({opacityProperty: true, visibilityProperty: true}); }).slice(0, 12).map(c => c.getAttribute('aria-label'))].join('|');
const settled = page => page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
/* From a key to the grid that answers it: the expected symbols, drawn and to be seen, not only their number. */
parts.keys = async () => {
  for (const view of [DESKTOP, PHONE]) {
    const {page, end} = await open('/', {view, slow: view === PHONE});
    await ready(page); await quiet(page);
    await page.addScriptTag({content: `window.shown = ${shown}; addEventListener('keydown', e => { if (e.key.length > 1) return; const from = e.timeStamp; window.took = null;
      const look = () => requestAnimationFrame(() => { if (document.querySelector('#q').value === window.text && window.shown() === window.want) window.took = performance.now() - from; else look(); }); look(); }, true);`});
    const times = [];
    for (const [text, name] of searches) {
      await page.fill('#q', text); await settled(page);
      const want = await page.evaluate(() => window.shown());
      assert.ok(want.split('|').includes(name), `${text} does not show ${name}: ${want}`);
      for (let n = 0; n < (view === PHONE ? 2 : 5); n++) {
        await page.fill('#q', text.slice(0, -1)); await settled(page);
        await page.evaluate(([want, text]) => Object.assign(window, {want, text}), [want, text]);
        await page.locator('#q').press('End'); await settled(page);
        await page.keyboard.type(text.at(-1));
        await page.waitForFunction(() => window.took);
        times.push([await page.evaluate(() => window.took), text]);
      }
    }
    assert.equal(times.length, searches.length * (view === PHONE ? 2 : 5));
    if (process.env.LIMITS_TIMES) console.log(times.map(([ms, text]) => `${text} ${Math.round(ms)}`).join(", "));
    const [most, text] = times.sort((a, b) => b[0] - a[0])[0];
    console.log(`the slowest of ${times.length} keys${view === PHONE ? ' on a phone' : ''} ended "${text}"`);
    note(`a key${view === PHONE ? ' on a phone' : ''}`, most);
    await end();
  }
};

/* Down the whole grid: the page's own processor time for a step, so that other work on the machine does not count. */
parts.scroll = async () => {
  const {page, line, end} = await open('/');
  await ready(page); await quiet(page);
  await line.send('Performance.enable', {timeDomain: 'threadTicks'});
  const worked = async () => (await line.send('Performance.getMetrics')).metrics.find(m => m.name === 'TaskDuration').value * 1000;
  let most = 0, steps = 0;
  for (let y = 0, last = 1; y <= last; y += 630, steps++) {
    const from = await worked();
    last = await page.evaluate(async y => { scrollTo(0, y); for (let n = 0; n < 2; n++) await new Promise(done => requestAnimationFrame(done)); return document.body.scrollHeight; }, y);
    most = Math.max(most, await worked() - from);
  }
  assert.ok(steps > 10, 'the grid was not scrolled');
  assert.ok((await page.$$eval('#grid .cell', all => all.map(c => c.getAttribute('aria-label')))).includes(symbols.at(-1).name), 'the end was not reached');
  note('a step of scrolling', most);
  await end();
};

/* What stays in memory after much use, on one page: a first round of each is made before the first look, so that what is kept once does not count. */
parts.memory = async () => {
  const {page, line, right, end} = await open('/?symbol=Save');
  await ready(page); await page.waitForSelector('#panel .see pre');
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', {value: {writeText: async text => { window.board = text; }}}));
  const held = async () => {
    for (let n = 0; n < 2; n++) await line.send('HeapProfiler.collectGarbage');
    return (await line.send('Runtime.getHeapUsage')).usedSize / MB;
  };
  const words = [...new Set(searches.map(s => s[0]).concat(symbols.map(s => s.name)))], work = {
    /* Every answer has to be the same as the first time it was asked for. */
    'memory kept by 1,000 searches': [1000, n => page.evaluate(async ([words, n]) => {
      const q = document.querySelector('#q'), frame = () => new Promise(done => requestAnimationFrame(done)), seen = {};
      const type = async text => { q.value = text; q.dispatchEvent(new Event('input', {bubbles: true})); await frame(); await frame(); return window.answer(); };
      window.answer = () => document.querySelector('#count').textContent + document.querySelector('#grid .cell')?.getAttribute('aria-label');
      const whole = await type('');
      for (let i = 0; i < n; i++) {
        const text = words[i % 50], now = await type(text);
        if (now === whole || now !== (seen[text] ??= now)) throw new Error(`the search for ${text} says ${now}`);
      }
      if (await type('') !== whole) throw new Error('the grid did not come back');
    }, [words, n])],
    'memory kept by 200 opened symbols': [200, n => page.evaluate(async ([some, n]) => {
      const until = async (what, act) => { act(); for (let i = 0; i < 600; i++) { if (document.querySelector('#chosen')?.textContent === what && document.querySelector('#panel .see pre')?.textContent) return; await new Promise(done => requestAnimationFrame(done)); } throw new Error(`${what} did not open`); };
      const q = document.querySelector('#q'), go = async name => {
        q.value = name; q.dispatchEvent(new Event('input', {bubbles: true}));
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        await until(name, () => document.querySelector(`#grid .cell[aria-label="${name}"]`).click());
      };
      for (let i = 0; i < n; i++) await go(some[i % some.length]);
      await go('Save');
      q.value = ''; q.dispatchEvent(new Event('input', {bubbles: true}));
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    }, [['Home', 'Add', 'Delete', 'Settings', 'Mail', 'Camera', 'Calendar', 'Print', 'Lock', 'Undo'], n])],
    /* Text into the clipboard and pictures as files, in turn. */
    'memory kept by 100 exports': [100, async n => {
      for (let i = 0; i < n; i++) {
        const as = ['svg', 'png', 'react', 'ico'][i % 4], picture = as === 'png' || as === 'ico';
        await page.selectOption('#panel [name=as]', as);
        const file = picture ? page.waitForEvent('download') : null;
        await page.evaluate(() => { window.board = ''; });
        await page.click(`#panel [name=${picture ? 'save' : 'copy'}]`);
        if (picture) { const made = await file.catch(async e => { throw new Error(`export ${i + 1}, ${as}: ${await page.textContent('#panel .told')}: ${e.message}`); }); assert.ok(statSync(await made.path()).size > 50, `${as}: an empty file`); await made.delete(); }
        else await page.waitForFunction(as => as === 'svg' ? window.board.startsWith('<svg') : window.board.includes('export function'), as);
      }
      await page.selectOption('#panel [name=as]', 'svg'); await page.waitForSelector('#panel .see pre');
    }],
  };
  for (const [name, [many, act]] of Object.entries(work)) {
    await act(Math.ceil(many / 10));
    const from = await held();
    await act(many);
    note(name, Math.max(0, await held() - from));
    right();
  }
  await end();
};

/* All symbols as one ZIP, made by the page: from the button to the whole file, and the most memory the page's process held on the way. */
parts.zip = async () => {
  const {page, end} = await open('/');
  await ready(page); await quiet(page);
  await page.click('#choose'); await page.click('#pick-all');
  assert.equal(await page.textContent('#picked'), `${symbols.length.toLocaleString('en')} chosen`);
  await page.selectOption('#pick-as', 'zip');
  const all = await browser.newBrowserCDPSession(), pids = async () => (await all.send('SystemInfo.getProcessInfo')).processInfo.filter(p => p.type === 'renderer').map(p => p.id);
  assert.ok(existsSync('/proc/self/clear_refs'), 'the most memory of a process is told by Linux alone');
  for (const pid of await pids()) writeFileSync(`/proc/${pid}/clear_refs`, '5');                      /* from here the peak counts anew */
  const from = performance.now(), wait = page.waitForEvent('download');
  await page.click('#pick-save');
  const path = await (await wait).path();
  note('a ZIP of all symbols', performance.now() - from);
  note('most memory for a ZIP of all symbols', Math.max(...(await pids()).map(pid => +readFileSync(`/proc/${pid}/status`, 'utf8').match(/VmHWM:\s+(\d+)/)[1])) / 1024);
  const zip = readFileSync(path), last = zip.lastIndexOf(Buffer.from('PK\x05\x06', 'latin1'));
  assert.ok(last > 0 && zip.readUInt16LE(last + 10) === symbols.length * 2 + 2, 'the ZIP does not hold every symbol');
  await end();
};

assert.ok(!only || parts[only], `no part is called ${only}`);
for (const [name, part] of Object.entries(parts)) if (!only || name === only) await part();
await browser.close();
site.close();
const {lines, wrong} = compare(only ? new Map([...known].filter(([name]) => measured.has(name))) : known, measured);
console.log(lines.join('\n'));
if (wrong.length) { console.log(`\nnot right:\n${wrong.join('\n')}`); process.exitCode = 1; }
