/* The built site in a real browser.
 *
 *   node tools/browser/check.mjs <built folder> <symbols folder> [part of a check's name]
 *
 * Every check opens pages of its own; four run at a time. The first line of a
 * failure names the check. Chromium runs them all, Firefox and WebKit the ones
 * marked `every`, unless CHECK_BROWSERS names fewer.
 */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import axe from 'axe-core';
import * as browsers from 'playwright-core';
import {serve} from './serve.mjs';

const [folder, source, only = ''] = process.argv.slice(2);
const symbols = JSON.parse(readFileSync(join(source, 'index.json'), 'utf8'));
const searches = JSON.parse(readFileSync(new URL('../../tests/searches.json', import.meta.url), 'utf8'));
const site = await serve(folder);
const DESKTOP = {width: 1440, height: 900}, TABLET = {width: 900, height: 800}, PHONE = {width: 390, height: 844};
const sleep = ms => new Promise(done => setTimeout(done, ms));

async function open(browser, path = '/', {view = DESKTOP, ready = true, before, ...more} = {}) {
  const context = await browser.newContext({viewport: view, ...more}), page = await context.newPage();
  page.faults = [];
  page.on('pageerror', e => page.faults.push(e.message));
  /* Chromium keeps some errors to the page's own event, such as a size that changes while it is being told. */
  await page.exposeFunction('fault', text => page.faults.push(text));
  await page.addInitScript(() => addEventListener('error', e => { if (e.message) window.fault(e.message); }));
  page.setDefaultTimeout(15000);
  await before?.(page);
  await page.goto(site.address + path);
  if (ready) await page.waitForSelector('[data-ready]', {state: 'attached'});
  return page;
}
const names = page => page.$$eval('#grid .cell', all => all.map(a => a.getAttribute('aria-label')));
const count = page => page.textContent('#count');
const chosen = (page, name) => page.waitForFunction(n => document.querySelector('#chosen')?.textContent === n, name);
const query = page => new URL(page.url()).searchParams;
const pick = (page, name, value) => page.locator(`input[name=${name}][value="${value}"]`).locator('xpath=..').click();
const settled = page => page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));

/* Presses a button as somebody without a mouse does. */
const hands = (page, how) => async at => { if (how === 'touch') return page.tap(at); await page.focus(at); await page.keyboard.press('Enter'); };

/* A clipboard that keeps what it gets, and refuses when it is told to. */
const clipboard = page => page.addInitScript(() => {
  const take = async what => { if (window.refuse) throw new DOMException('no', 'NotAllowedError'); window.board = what; };
  window.ClipboardItem = class { constructor(data) { this.data = data; } };
  Object.defineProperty(navigator, 'clipboard', {value: {writeText: take, write: async ([item]) => { const [[type, blob]] = Object.entries(item.data); const made = await blob; if (made.type !== type) throw new Error(made.type); await take(type); }}});
});

/* What a page works, in milliseconds of its own processor time: other work on the machine does not count.
   `waited` is what the same tasks stood still, ready to run, because other programs had the processor. */
async function worker(page) {
  const lines = [];
  for (const timeDomain of ['threadTicks', 'timeTicks']) { lines.push(await page.context().newCDPSession(page)); await lines.at(-1).send('Performance.enable', {timeDomain}); }
  const all = () => Promise.all(lines.map(async line => (await line.send('Performance.getMetrics')).metrics.find(m => m.name === 'TaskDuration').value * 1000));
  const work = async act => { const from = await all(); await act(); const to = await all(); work.waited = Math.max(0, to[1] - from[1] - (to[0] - from[0])); return to[0] - from[0]; };
  return work;
}

async function faults(page) {
  await page.evaluate(axe.source);
  /* The shapes inside a drawing are no content, as long as each drawing is hidden: that is seen first, and then axe is spared thousands of them. */
  const open = await page.$$eval('svg:not([aria-hidden=true])', all => all.length);
  if (open) return [`${open} drawings are not hidden`];
  return page.evaluate(async () => {
    const all = [...document.querySelectorAll('svg')].map(s => [s, [...s.childNodes]]);
    all.forEach(([s]) => s.replaceChildren());
    try { return (await window.axe.run(document, {resultTypes: ['violations']})).violations.map(v => `${v.id}: ${v.nodes.slice(0, 3).map(n => n.target).join(' | ')}`); }
    finally { all.forEach(([s, inside]) => s.replaceChildren(...inside)); }
  });
}
/* The only way to wait for what a copy, a file or a refusal says: once the words stand there, nothing about that very state may keep anybody out. */
const telling = (page, where) => async text => {
  await page.waitForFunction(([s, text]) => document.querySelector(s).textContent.includes(text), [where, text]);
  assert.deepEqual(await faults(page), [], text);
};
/* The only way to take a file: it arrives, the words that stood there make room for its name, and that state is checked like any other. */
const taking = (page, where) => async act => {
  const [file] = await Promise.all([page.waitForEvent('download'), act()]);
  await telling(page, where)(`Handed to the browser: ${file.suggestedFilename()}`);
  return file;
};

const checks = {
  /* Every symbol can be scrolled to, none twice, and only what is near the screen is there. */
  async everySymbolInTheGrid(browser) {
    const page = await open(browser);
    await page.evaluate(() => {
      const frame = () => new Promise(done => requestAnimationFrame(done));
      window.seen = {found: new Map(), most: 0, blank: 0};
      window.go = async y => { scrollTo(0, y); await frame(); await frame(); };
      window.look = () => {
        const cells = [...document.querySelectorAll('#grid .cell')], grid = document.querySelector('#grid').getBoundingClientRect();
        seen.most = Math.max(seen.most, cells.length);
        for (const c of cells) {
          const box = c.getBoundingClientRect(), key = c.getAttribute('aria-label'), place = Math.round(box.left) + ',' + Math.round(box.top + scrollY);
          if (!c.querySelector('svg').childElementCount || (seen.found.get(key) ?? place) !== place) seen.blank++;
          seen.found.set(key, place);
        }
        const y = Math.min(innerHeight - 5, grid.bottom - 30);
        if (y > 250 && !document.elementFromPoint(grid.left + 30, y)?.closest('.cell')) seen.blank++;
        return document.body.scrollHeight;
      };
    });
    const work = await worker(page);
    let most = 0;
    for (let y = 0, end = 1; y <= end; y += 630) {
      most = Math.max(most, await work(() => page.evaluate(y => go(y), y)));
      end = await page.evaluate(() => look());
    }
    const seen = await page.evaluate(() => ({names: [...window.seen.found.keys()], places: new Set(window.seen.found.values()).size, most: window.seen.most, blank: window.seen.blank}));
    assert.deepEqual(seen.names.sort(), symbols.map(s => s.name).sort());
    assert.equal(seen.places, symbols.length);
    assert.equal(seen.blank, 0);
    assert.ok(seen.most < 450, `${seen.most} cells at once`);
    assert.ok(most <= 50, `${Math.round(most)} ms of work for one step`);
  },

  /* The first picture on a slow line: 1.6 Mbit/s, 150 ms, nothing cached. */
  async firstPicture(browser) {
    const page = await open(browser, '/404.html', {ready: false});
    const line = await page.context().newCDPSession(page);
    await line.send('Network.emulateNetworkConditions', {offline: false, latency: 150, downloadThroughput: 2e5, uploadThroughput: 1e5});
    await line.send('Network.setCacheDisabled', {cacheDisabled: true});
    /* The time of the symbols themselves: the frame after the one in which they stand. */
    await page.addInitScript(() => {
      const look = () => {
        const there = [...document.querySelectorAll('#grid .cell svg')].filter(c => c.childElementCount && c.getBoundingClientRect().top < innerHeight && c.checkVisibility()).length;
        requestAnimationFrame(there > 50 ? now => { window.symbolsAt = now; } : look);
      };
      requestAnimationFrame(look);
    });
    await page.goto(site.address + '/', {waitUntil: 'commit'});
    await page.waitForFunction(() => window.symbolsAt);
    const [paint, cells] = await page.evaluate(() => [window.symbolsAt, [...document.querySelectorAll('#grid .cell svg')].filter(c => c.getBoundingClientRect().top < innerHeight && c.childElementCount).length]);
    assert.ok(cells > 50, `${cells} symbols in the first picture`);
    assert.ok(paint < 1000, `${Math.round(paint)} ms`);
    await page.waitForSelector('[data-ready]', {state: 'attached'});
  },

  async search(browser) {
    const page = await open(browser);
    for (const [text, name] of searches) {
      await page.fill('#q', text);
      await settled(page);
      const first = (await names(page)).slice(0, 5);
      assert.ok(first.includes(name), `${text}: ${first}, not ${name}`);
    }
    /* A name is found under its own name, also one that holds a word like "to" or "my". */
    for (const s of symbols.filter(s => /^(My|Add|Go|Back|In|On)[A-Z]|(To|In|On|Of|The)([A-Z]|$)/.test(s.name))) {
      await page.fill('#q', s.name);
      assert.equal((await names(page))[0], s.name);
    }
  },

  /* From the key to the grid that answers it: five times each, each counts, and nothing is taken off.
     On a computer busy with other things it can fail; the wait for the processor in its words tells. */
  async answersQuickly(browser) {
    const page = await open(browser), work = await worker(page), say = all => all.map(Math.round);
    await page.evaluate(() => {
      let from;
      addEventListener('keydown', e => { from = e.timeStamp; window.took = null; }, true);
      new MutationObserver(() => { if (from) { const start = from; from = 0; requestAnimationFrame(() => { window.took = performance.now() - start; }); } })
        .observe(document.querySelector('#count'), {childList: true, characterData: true, subtree: true});
    });
    for (const [text] of searches) {
      const times = [], waits = [];
      for (let n = 0; n < 5; n++) {
        await page.fill('#q', text.slice(0, -1)); await settled(page); await page.locator('#q').press('End');
        await work(async () => { await page.keyboard.type(text.at(-1)); await page.waitForFunction(() => window.took); });
        times.push(await page.evaluate(() => window.took)); waits.push(work.waited);
      }
      if (process.env.CHECK_TIMES) console.log(text, say(times), say(waits));
      assert.ok(times.every(t => t <= 50), `${text}: ${say(times)} ms, of which it waited ${say(waits)} for the processor`);
    }
  },

  async filters(browser) {
    const page = await open(browser);
    const data = JSON.parse(readFileSync(join(folder, 'data/symbols.json'), 'utf8'));
    const inFont = new Map(data.symbols.map(s => [s[0], ['no', 'other', 'older', 'same'][s[7]]]));
    const fits = (name, font) => !font || (font === 'other' ? ['other', 'older'] : [font]).includes(inFont.get(name));
    const say = n => n.toLocaleString('en');
    for (const [style, role, font] of [['regular', 'devices', ''], ['filled', 'devices', ''], ['accent', 'time', 'other'], ['accent', '', 'no'], ['regular', '', 'same'], ['regular', '', 'other'], ['regular', 'file', 'no'], ['regular', '', '']]) {
      await pick(page, 'style', style); await pick(page, 'role', role); await pick(page, 'font', font);
      await settled(page);
      const open = symbols.filter(s => s.styles.includes(style) && fits(s.name, font));
      const want = open.filter(s => !role || s.role === role);
      await page.waitForFunction(t => document.querySelector('#count').textContent.startsWith(t), say(want.length) + ' ');
      assert.deepEqual((await names(page)).slice(0, 20), want.slice(0, 20).map(s => s.name));
      const shown = await page.$$eval('.roles label', all => Object.fromEntries(all.map(l => [l.control.value, l.querySelector('span').textContent])));
      for (const r of Object.keys(shown)) assert.equal(shown[r], say(open.filter(s => !r || s.role === r).length), `${r} in ${style}`);
    }
    /* An address saved before the font was compared means: it has the character. */
    const saved = await open(browser, '/?font=yes');
    await saved.waitForFunction(t => document.querySelector('#count').textContent.startsWith(t), say(symbols.filter(s => inFont.get(s.name) !== 'no').length) + ' ');
    /* One of each kind: the page and the export say the same as the list. */
    const says = {same: [/^This drawing, in/, /shows the Regular drawing at/], older: [/^An older drawing, in/, /shows an older drawing of this symbol at/], other: [/^Another drawing, in/, /shows another drawing at/]};
    for (const [kind, [fact, hint]] of Object.entries(says)) {
      const name = [...inFont].find(([, k]) => k === kind)?.[0];
      if (!name) continue;
      await page.goto(`${site.address}/icons/${name}/`); await page.waitForSelector('.see pre');
      assert.match(await page.evaluate(() => [...document.querySelectorAll('.facts dt')].find(d => d.textContent === 'Iodine font').nextElementSibling.textContent), fact, name);
      await page.selectOption('[name=as]', 'character'); await page.waitForFunction(() => /The font shows/.test(document.querySelector('.hint').textContent));
      assert.match(await page.textContent('.hint'), hint, name);
    }
  },

  async nothingFound(browser) {
    const page = await open(browser, '/?q=xqzw');
    assert.match(await page.textContent('#none'), /No symbol for “xqzw”/);
    await page.click('#none button:has-text("message")');
    assert.equal(await page.inputValue('#q'), 'message');
    await page.fill('#q', 'xqzw');
    await page.click('#none button:has-text("Clear")');
    assert.equal(await count(page), `${symbols.length.toLocaleString('en')} symbols`);
    await page.goto(site.address + '/?q=trash&role=time&size=32&symbol=Save');
    await page.click('#none button:has-text("Show every role")');
    assert.ok((await names(page)).includes('Delete'));
    assert.deepEqual([query(page).get('q'), query(page).get('role'), query(page).get('size')], ['trash', null, '32']);
  },

  async sizes(browser) {
    for (const view of [DESKTOP, PHONE]) {
      const page = await open(browser, '/', {view});
      if (view === PHONE) await page.click('#open-look');
      for (const [i, size] of [16, 20, 32, 40, 48, 60, 64, 80].entries()) {
        await page.fill('#size', String(i));
        await page.$eval('#grid', g => g.scrollIntoView());
        await page.waitForFunction(s => document.querySelector('#grid .cell svg')?.getAttribute('width') === String(s), size);
        const [box, cell, apart, wide] = await page.evaluate(() => {
          const cells = [...document.querySelectorAll('#grid .gr:first-child .cell')], c = cells[0].getBoundingClientRect();
          return [cells[0].querySelector('svg').getAttribute('viewBox'), Math.min(c.width, c.height), cells[1].getBoundingClientRect().left - c.right, document.documentElement.scrollWidth - innerWidth];
        });
        const drawn = size % 20 ? 16 : 20;
        assert.equal(box, `0 0 ${drawn} ${drawn}`);
        assert.equal(size % drawn, 0);
        assert.ok(cell >= size + 8 && apart > -.1 && wide <= 0, `${size} in ${cell}, ${apart} apart, ${wide} too wide`);
        const says = await page.textContent('#size-says');
        assert.match(says, new RegExp(`The ${drawn} px drawing`));
      }
    }
  },

  async colours(browser) {
    const page = await open(browser, '/?q=ringer&style=accent&symbol=Ringer');
    await chosen(page, 'Ringer');
    const seen = () => page.evaluate(() => ['#grid .cell', '.px'].flatMap(w => [getComputedStyle(document.querySelector(w + ' svg')).color, getComputedStyle(document.querySelector(w + ' svg [data-layer=accent]')).fill, getComputedStyle(document.querySelector(w + ' svg [data-layer=accent]')).stroke]));
    const plain = await seen();
    await page.fill('#colour', '#ff0000'); await page.fill('#accent', '#00ff00'); await settled(page);
    const dyed = await seen();
    assert.ok(dyed[0] === 'rgb(255, 0, 0)' && dyed[3] === 'rgb(255, 0, 0)' && dyed.slice(1, 3).includes('rgb(0, 255, 0)') && dyed.slice(4).includes('rgb(0, 255, 0)'), dyed);
    await page.waitForFunction(() => { const c = document.querySelector('.px canvas'), d = c?.getContext('2d').getImageData(0, 0, c.width, c.height).data; return d && [...Array(d.length / 4).keys()].some(i => d[4 * i] > 250 && !d[4 * i + 1] && d[4 * i + 3] > 250) && [...Array(d.length / 4).keys()].some(i => d[4 * i + 1] > 250 && !d[4 * i]); });
    assert.deepEqual([query(page).get('colour'), query(page).get('accent')], ['ff0000', '00ff00']);
    await page.click('#reset'); await settled(page);
    assert.deepEqual(await seen(), plain);
    assert.equal(await page.isVisible('#reset'), false);
  },

  async direction(browser) {
    const turns = symbols.find(s => s.mirror).name, stays = symbols.find(s => !s.mirror).name;
    for (const [name, flips] of [[turns, true], [stays, false]]) {
      const page = await open(browser, `/?dir=rtl&q=${name}&symbol=${name}`);
      await chosen(page, name);
      const how = await page.evaluate(n => [`#grid .cell[aria-label="${n}"] svg`, '.symbol .px canvas', '.symbol .true svg'].map(w => getComputedStyle(document.querySelector(w)).transform), name).catch(() => null)
        ?? await page.waitForSelector('.px canvas').then(() => page.evaluate(n => [`#grid .cell[aria-label="${n}"] svg`, '.symbol .px canvas', '.symbol .true svg'].map(w => getComputedStyle(document.querySelector(w)).transform), name));
      assert.deepEqual(how, Array(3).fill(flips ? 'matrix(-1, 0, 0, 1, 0, 0)' : 'none'), name);
      await pick(page, 'dir', 'ltr');
      assert.equal(await page.$eval('.symbol .true svg', s => getComputedStyle(s).transform), 'none');
    }
  },

  /* What the site shows, in pixels, against the SDK's own file drawn by the same browser. */
  async pixels(browser) {
    const some = [];
    for (const part of [s => s.codepoint, s => !s.codepoint]) for (const style of ['regular', 'filled', 'accent']) for (const size of [16, 20]) {
      const fit = symbols.filter(s => part(s) && s.styles.includes(style)), masked = fit.filter(s => file(s, style, size).includes('<mask')), turned = fit.filter(s => s.mirror);
      for (const from of [fit, masked, turned]) if (from.length) some.push([from[Math.floor(from.length / 3)], style, size], [from[from.length - 1], style, size]);
    }
    some.push([symbols.find(s => s.name === 'Save'), 'regular', 16]);
    const page = await open(browser, '/icons/Save/', {ready: false});
    for (const [s, style, size] of some) {
      const [same, ink] = await page.evaluate(async ({name, style, size, svg}) => {
        const doc = new DOMParser().parseFromString(await (await fetch(`/icons/${name}/`)).text(), 'text/html');
        const article = document.adoptNode(doc.querySelector('.symbol')), label = article.querySelector(`.styles input[value=${style}]`).closest('label');
        document.querySelector('.symbol').replaceWith(article);
        const {pixels} = await import(document.querySelector('script[type=module]').src);
        const mine = (await pixels(label.querySelectorAll('svg')[size === 16 ? 0 : 1], size)).getContext('2d').getImageData(0, 0, size, size).data;
        const ink = getComputedStyle(article.querySelector('.true')).color, second = getComputedStyle(document.documentElement).getPropertyValue('--acc').trim();
        const xml = new DOMParser().parseFromString(svg, 'image/svg+xml');
        xml.querySelectorAll('[data-layer=accent]').forEach(e => ['stroke', 'fill'].forEach(k => e.getAttribute(k) === 'currentColor' && e.setAttribute(k, second)));
        xml.documentElement.setAttribute('color', ink);
        const image = new Image(), canvas = Object.assign(document.createElement('canvas'), {width: size, height: size});
        image.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(xml));
        await image.decode();
        canvas.getContext('2d').drawImage(image, 0, 0);
        const theirs = canvas.getContext('2d').getImageData(0, 0, size, size).data;
        return [theirs.every((v, i) => Math.abs(v - mine[i]) <= 1), theirs.some((v, i) => i % 4 === 3 && v > 100)];
      }, {name: s.name, style, size, svg: file(s, style, size)});
      assert.ok(ink && same, `${s.name}, ${style}, ${size}: ${ink ? 'other pixels' : 'nothing drawn'}`);
    }
  },

  async panelIsThePage(browser) {
    const read = root => { const a = document.querySelector(root + ' .symbol').cloneNode(true); a.querySelector('h1,.h1').remove(); a.querySelector('.take form').remove(); /* the panel has the colours of the settings, the page its own */ a.querySelectorAll('canvas').forEach(c => c.remove()); a.querySelectorAll('.px').forEach(p => p.classList.remove('drawn')); return a.innerHTML; };
    const plain = symbols.find(s => !s.codepoint && s.styles.length === 1).name;
    for (const name of ['Save', 'ActionCenter', plain]) {
      const panel = await open(browser, `/?symbol=${name}`), page = await open(browser, `/icons/${name}/`, {ready: false});
      await chosen(panel, name);
      for (const p of [panel, page]) await p.waitForFunction(() => document.querySelectorAll('.px.drawn').length === 2);
      assert.equal(await panel.evaluate(read, '#panel'), await page.evaluate(read, 'main'));
      const s = symbols.find(s => s.name === name), text = await page.innerText('.facts');
      assert.match(text, s.codepoint ? new RegExp(`Code point\\s+U\\${s.codepoint.slice(1)}`) : /Code point\s+None/);
      assert.match(text, s.mirror ? /Right to left\s+Flips/ : /Right to left\s+Stays/);
      assert.equal(await page.locator('.styles label').count(), s.styles.length);
      assert.ok(await page.locator('.few .cell').count() <= 12);
      /* The outline, and another style shown large. */
      await page.click('.view label:has-text("Outline")');
      assert.equal(await page.$eval('.px svg', e => getComputedStyle(e).visibility), 'visible');
      if (s.styles.includes('filled')) {
        const was = await page.$eval('.px svg', e => e.innerHTML);
        await page.click('.styles label:has-text("Filled")');
        assert.notEqual(await page.$eval('.px svg', e => e.innerHTML), was);
      }
    }
  },

  /* Whatever stands in the address is text or nothing. */
  async foreignAddress(browser) {
    const bad = '"><zzqxj/zzqxj="zzqxj">\'{{zzqxj}}', markup = '<img src=x onerror=window.hit=1>';
    for (const path of [`/?q=${encodeURIComponent(markup)}&size=40`, `/?symbol=${encodeURIComponent('../../' + markup)}&role=__proto__&style=toString&size=17&colour=${encodeURIComponent('red;}')}&dir=up&font=maybe`, '/?q=%E0%A4%A&size=%00', `/?q=${'a'.repeat(5000)}`, '/?symbol=constructor&size=64&q=%u0041']) {
      const page = await open(browser, path);
      assert.equal(await page.evaluate(() => window.hit), undefined);
      assert.equal(await page.locator('main img, main zzqxj').count(), 0);
      assert.deepEqual(page.faults, []);
      assert.equal(await page.isVisible('#panel'), false);
      await page.fill('#q', 'save');
      assert.equal((await names(page))[0], 'Save');
    }
    const page = await open(browser, `/?q=${encodeURIComponent(bad)}`);
    assert.ok((await page.textContent('#none h2')).includes(bad));
    const kept = await open(browser, '/?q=save&size=64&role=nowhere');
    assert.deepEqual([await kept.inputValue('#q'), await kept.textContent('#size-now'), await kept.$eval('input[name=role]:checked', i => i.value)], ['save', '64 px', '']);
  },

  async lostConnection(browser) {
    for (const [what, how] of [['**/data/symbols.json*', r => r.abort()], ['**/data/regular-20.json*', r => r.fulfill({status: 200, contentType: 'application/json', body: '{"batch":"x","draw'})], ['**/data/words.json*', r => r.fulfill({status: 503, body: ''})]]) {
      const page = await open(browser, '/', {ready: false, before: p => p.route(what, how)});
      await page.waitForSelector('#none button');
      assert.match(await page.textContent('#none'), /could not be loaded/);
      assert.ok(await page.isVisible('a[href="/icons/"]'));
      await page.unroute(what);
      await page.click('#none button:has-text("Try again")');
      await page.waitForSelector('[data-ready]', {state: 'attached'});
      const all = await names(page);
      assert.ok(all.length > 50 && new Set(all).size === all.length);
    }
    const page = await open(browser);
    await page.route('**/data/filled-*', r => r.abort()); await page.route('**/icons/**', r => r.abort());
    await page.click('#grid .cell[aria-label=Save]');
    await page.waitForSelector('#panel button:has-text("Try again")');
    assert.match(await page.textContent('#panel'), /connection may be gone/);
    await page.unroute('**/icons/**');
    await page.click('#panel button:has-text("Try again")');
    await page.waitForSelector('#panel .pixels');
    await pick(page, 'style', 'filled');
    await page.waitForSelector('#none button');
    await page.unroute('**/data/filled-*');
    await page.click('#none button');
    await page.waitForFunction(() => !document.querySelector('#grid').hidden);
  },

  /* What was asked for first may answer last, or never. */
  async overtaken(browser) {
    const page = await open(browser);
    const cell = () => page.$eval('#grid .cell[aria-label=Save]', c => c.innerHTML.replace(/k\d+m/g, ''));
    let go = [];
    const hold = () => page.route('**/data/filled-20*', async r => { if (await new Promise(done => go.push(done))) await r.continue(); else await r.abort(); });
    const regular = await cell();
    await hold();
    await pick(page, 'style', 'filled'); await pick(page, 'dir', 'rtl');
    while (!go.length) await sleep(20);
    go.forEach(f => f(true));
    await page.waitForFunction(() => /of/.test(document.querySelector('#count').textContent));
    await settled(page);
    assert.notEqual(await cell(), regular);
    const second = await open(browser);
    go = [];
    await second.route('**/data/filled-20*', async r => { await new Promise(done => go.push(done)); await r.abort(); });
    await pick(second, 'style', 'filled');
    while (!go.length) await sleep(20);
    await pick(second, 'style', 'regular'); await settled(second);
    go.forEach(f => f()); await sleep(200);
    assert.ok(await second.isVisible('#grid .cell[aria-label=Save]') && !await second.isVisible('#none'));
    /* The panel shows the last symbol asked for, and the earlier question is dropped. */
    const third = await open(browser), dropped = [];
    third.on('requestfailed', r => dropped.push(new URL(r.url()).pathname));
    let late;
    await third.route('**/icons/Save/', async r => { await new Promise(done => { late = done; }); await r.continue().catch(() => 0); });
    await third.click('#grid .cell[aria-label=Save]'); await third.click('#grid .cell[aria-label=Folder]');
    await chosen(third, 'Folder'); late(); await sleep(300);
    assert.equal(await third.textContent('#chosen'), 'Folder');
    assert.deepEqual(dropped, ['/icons/Save/']);
  },

  /* Whole JSON with half the drawings is damaged all the same. */
  async halfTheDrawings(browser) {
    const page = await open(browser);
    let half = true;
    await page.route('**/data/filled-20*', async r => { const reply = await r.fetch(), data = await reply.json(); if (half) data.drawings.length = 100; r.fulfill({response: reply, json: data}); });
    await pick(page, 'style', 'filled');
    await page.waitForSelector('#none button:has-text("Try again")');
    half = false;
    await page.click('#none button:has-text("Try again")');
    await page.waitForFunction(() => !document.querySelector('#grid').hidden);
  },

  /* The site was published anew while the page was open: no old names over new drawings. */
  async newBatch(browser) {
    const page = await open(browser);
    let other = true;
    await page.route('**/data/filled-20*', async r => { const reply = await r.fetch(), data = await reply.json(); if (other) data.batch = 'newer'; r.fulfill({response: reply, json: data}); });
    await pick(page, 'style', 'filled');
    await page.waitForSelector('#none button:has-text("Try again")');
    assert.match(await page.textContent('#none'), /new symbols since/);
    other = false;
    await Promise.all([page.waitForEvent('load'), page.click('#none button:has-text("Try again")')]);
    await page.waitForSelector('[data-ready]', {state: 'attached'});
    assert.equal(query(page).get('style'), 'filled');
    const panel = await open(browser);
    await panel.route('**/icons/Save/', async r => { const reply = await r.fetch(); r.fulfill({response: reply, body: (await reply.text()).replace(/data-batch="\w+"/, 'data-batch="newer"')}); });
    await panel.click('#grid .cell[aria-label=Save]');
    await panel.waitForSelector('#panel button:has-text("Try again")');
    assert.match(await panel.textContent('#panel'), /new symbols since/);
    assert.equal(await panel.locator('#panel .pixels').count(), 0);
    await Promise.all([panel.waitForEvent('load'), panel.click('#panel button:has-text("Try again")')]);
  },

  async withoutScripts(browser) {
    const page = await open(browser, '/', {ready: false, javaScriptEnabled: false});
    assert.equal(await page.locator('#grid .cell:visible').count(), 160);
    for (const what of ['#q', '#look', '#theme']) assert.equal(await page.isVisible(what), false, what);
    await page.click('a[href="/icons/"]'); await page.waitForURL('**/icons/', {waitUntil: 'load'});
    const links = await page.$$eval('.all a', all => all.map(a => a.getAttribute('href')));
    assert.deepEqual(links.sort(), symbols.map(s => `/icons/${s.name}/`).sort());
    await page.click('.all a[href="/icons/Save/"]'); await page.waitForURL('**/Save/', {waitUntil: 'load'});
    assert.equal(await page.textContent('h1'), 'Save');
    assert.equal(await page.locator('.px svg:visible').count(), 2);
    const broken = await open(browser, '/', {ready: false, before: p => p.route('**/app.js*', r => r.abort())});
    await broken.waitForSelector('[data-broken]', {state: 'attached'});
    assert.equal(await broken.isVisible('#q'), false);
    assert.ok(await broken.isVisible('#grid .cell'));
  },

  async keys(browser) {
    const page = await open(browser), at = () => page.evaluate(() => document.activeElement.getAttribute('aria-label') ?? document.activeElement.id);
    const press = async (...keys) => { for (const k of keys) { await page.keyboard.press(k); await settled(page); } };
    const columns = +await page.getAttribute('#grid', 'aria-colcount'), name = i => symbols[i].name;
    await press('/'); assert.equal(await at(), 'q');
    await press('ArrowDown'); assert.equal(await at(), name(0));
    await press('ArrowRight', 'ArrowRight', 'ArrowLeft'); assert.equal(await at(), name(1));
    await press('ArrowDown'); assert.equal(await at(), name(1 + columns));
    await press('Home'); assert.equal(await at(), name(columns));
    await press('End'); assert.equal(await at(), name(2 * columns - 1));
    for (let i = 0; i < 6; i++) await press('PageDown');
    const here = await at(), now = symbols.findIndex(s => s.name === here);
    assert.ok(now > 25 * columns && now % columns === columns - 1, `${here}, ${now}`);
    assert.ok(await page.evaluate(() => { const b = document.activeElement.getBoundingClientRect(); return b.top >= 69 && b.bottom <= innerHeight; }));
    await press('Enter'); await chosen(page, here); assert.equal(await at(), 'chosen');
    await press('Tab'); await press('Escape');
    await page.waitForFunction(() => document.querySelector('#panel').hidden);
    assert.equal(await at(), here);
    await press('PageUp'); assert.notEqual(await at(), here);
    await press('Control+k'); assert.equal(await at(), 'q');
    await page.keyboard.type('ringer'); await settled(page); assert.equal(await page.inputValue('#q'), 'ringer');
    await press('Enter'); await chosen(page, 'Ringer'); await press('Escape'); assert.equal(await at(), 'Ringer');
    await press('ArrowUp'); assert.equal(await at(), 'q');
    await press('Escape'); assert.equal(await page.inputValue('#q'), '');
    await page.keyboard.type('x'); await page.click('#clear'); assert.deepEqual([await page.inputValue('#q'), await at()], ['', 'q']);
    assert.equal(await page.locator('#grid .cell[tabindex="0"]').count(), 1);
  },

  async touch(browser) {
    const page = await open(browser, '/', {view: PHONE, hasTouch: true, isMobile: browser.browserType().name() !== 'firefox'});
    await page.tap('#open-look'); await page.tap('.roles label:has-text("Time")'); await page.tap('#open-look');
    assert.equal(await page.isVisible('#look'), false);
    const want = symbols.filter(s => s.role === 'time');
    assert.equal(await count(page), `${want.length} of ${symbols.length.toLocaleString('en')} symbols`);
    await page.tap(`#grid .cell[aria-label="${want[1].name}"]`); await chosen(page, want[1].name);
    await page.tap('#next'); await chosen(page, want[2].name);
    await page.tap('#back'); await page.tap('#back'); await chosen(page, want[0].name);
    assert.ok(await page.isDisabled('#back'));
    await page.tap('#close');
    assert.equal(await page.isVisible('#panel'), false);
    const small = await page.$$eval('button, .seg label, .roles label, .cell', all => all.filter(e => e.offsetParent && (e.offsetWidth < 24 || e.offsetHeight < 24)).map(e => e.outerHTML.slice(0, 80)));
    assert.deepEqual(small, []);
  },

  async history(browser) {
    const page = await open(browser, '/?q=calendar&size=32');
    await page.click('#grid .cell[aria-label=Calendar]'); await chosen(page, 'Calendar');
    const link = page.url();
    await page.locator('#panel .few .cell').first().click();
    await page.waitForFunction(() => document.querySelector('#chosen').textContent !== 'Calendar');
    const other = await page.textContent('#chosen');
    await page.goBack(); await chosen(page, 'Calendar');
    await page.goBack(); await page.waitForFunction(() => document.querySelector('#panel').hidden);
    assert.equal(await page.inputValue('#q'), 'calendar');
    await page.goForward(); await chosen(page, 'Calendar');
    await page.goForward(); await chosen(page, other);
    await page.goto(link); await chosen(page, 'Calendar');
    assert.deepEqual([await page.inputValue('#q'), await page.textContent('#size-now')], ['calendar', '32 px']);
    await page.reload(); await chosen(page, 'Calendar');
    /* A filter that leaves the open symbol out keeps the panel, without a way on from it. */
    await pick(page, 'role', 'devices'); await settled(page);
    assert.ok(await page.isVisible('#panel') && await page.isDisabled('#back') && await page.isDisabled('#next'));
  },

  async theme(browser) {
    const page = await open(browser, '/?symbol=Save', {colorScheme: 'dark'}), ground = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    const dark = await ground();
    assert.equal(dark, 'rgb(10, 15, 28)');
    await page.click('#theme');
    assert.equal(await ground(), 'rgb(245, 248, 253)');
    assert.equal(await page.inputValue('#colour'), '#0b1830');
    await page.goto(site.address + '/icons/Save/');
    assert.equal(await ground(), 'rgb(245, 248, 253)');
    await page.click('#theme');
    assert.equal(await ground(), dark);
    const links = await page.$$eval('.links a', all => all.map(a => a.href));
    const family = JSON.parse(readFileSync(new URL('../../family.json', import.meta.url), 'utf8')).links;
    assert.deepEqual(links, [...family.map(m => m.address), 'https://github.com/rizonesoft/Iodine']);
    const away = [];
    page.on('request', r => { if (!r.url().startsWith(site.address) && !r.url().startsWith('data:')) away.push(r.url()); });
    await page.goto(site.address + '/?symbol=Save'); await chosen(page, 'Save');
    await page.evaluate(() => document.fonts.ready);
    assert.ok(await page.evaluate(() => document.fonts.check('700 20px "Plus Jakarta Sans"') && document.fonts.check('14px Inter')));
    assert.deepEqual(away, []);
  },

  async names(browser) {
    const page = await open(browser, '/?names=yes&size=64');
    const labels = await page.$$eval('#grid .cell', all => all.slice(0, 60).map(c => { const b = c.querySelector('b'), s = c.querySelector('svg').getBoundingClientRect(); return [b.textContent, c.getAttribute('aria-label'), b.getBoundingClientRect().top >= s.bottom, b.getBoundingClientRect().bottom <= c.getBoundingClientRect().bottom + 1]; }));
    assert.ok(labels.every(([a, b, under, inside]) => a === b && under && inside), JSON.stringify(labels[0]));
    await pick(page, 'names', '');
    assert.equal(await page.locator('#grid .cell b').count(), 0);
  },

  /* The open symbol's cell stays in sight beside the panel and above the sheet. */
  async chosenInSight(browser) {
    for (const view of [DESKTOP, TABLET, PHONE]) for (const name of ['Save', symbols[1500].name, symbols.at(-1).name]) {
      const page = await open(browser, `/?symbol=${name}`, {view, reducedMotion: 'reduce'});
      await chosen(page, name); await settled(page);
      assert.ok(await page.evaluate(() => { const b = document.querySelector('#grid [aria-current=true]').getBoundingClientRect(); return [[b.left + 4, b.top + 4], [b.right - 4, b.bottom - 4]].every(([x, y]) => document.elementFromPoint(x, y)?.closest('[aria-current=true]')); }), `${name} at ${view.width}`);
    }
  },

  /* Tab finds the grid also when the active cell was scrolled away. */
  async oneStop(browser) {
    const page = await open(browser), stops = () => page.$$eval('#grid .cell[tabindex="0"]', all => all.map(c => { const b = c.getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight; }));
    assert.deepEqual(await stops(), [true]);
    await page.focus('#q');
    await page.evaluate(() => scrollTo(0, 6000)); await settled(page); await settled(page);
    assert.deepEqual(await stops(), [true]);
    await page.evaluate(() => scrollTo(0, 0)); await settled(page); await settled(page);
    assert.deepEqual(await page.$$eval('#grid .cell[tabindex="0"]', all => all.map(c => c.dataset.at)), ['0']);
  },

  /* Only what flips is flipped, also inside the article of a symbol that flips; a pixel is a whole number of the screen's. */
  async flippedAlone(browser) {
    const page = await open(browser, '/?dir=rtl&symbol=Back'); await chosen(page, 'Back');
    const flipped = await page.$$eval('#panel .few .cell', all => all.map(c => [c.getAttribute('aria-label'), getComputedStyle(c.querySelector('svg')).transform !== 'none']));
    const mirror = new Map(symbols.map(s => [s.name, s.mirror]));
    assert.ok(flipped.some(([n]) => !mirror.get(n)), 'no related symbol that stays');
    for (const [name, is] of flipped) assert.equal(is, mirror.get(name), name);
    assert.equal(await page.$eval('#panel .px svg', s => getComputedStyle(s).transform !== 'none'), true);
    for (const width of [320, 360, 390, 412, 600, 820]) {
      const own = await open(browser, '/icons/Save/', {view: {width, height: 800}, ready: false});
      for (const [n, w] of await own.$$eval('.px', all => all.map(p => [+p.dataset.n, p.getBoundingClientRect().width]))) assert.ok(w >= n && w % n === 0, `${w} wide for ${n} at ${width}`);
    }
  },

  async everyAddress(browser) {
    for (const text of ['#save', '#', '?a=b&c', '50%', '\u{e74e}']) {
      const page = await open(browser);
      await page.fill('#q', text); await settled(page);
      await page.reload(); await page.waitForSelector('[data-ready]', {state: 'attached'});
      assert.equal(await page.inputValue('#q'), text);
    }
  },

  /* The small drawings beside the large one: each is there, whatever style is chosen, also where masks cut it. */
  async tilesAreDrawn(browser) {
    for (const path of ['/?symbol=Save', '/icons/Save/']) {
      const page = await open(browser, path, {ready: false});
      await page.waitForSelector('.take form');
      for (const style of ['Regular', 'Filled', 'Accent']) {
        await page.click(`.styles label:has-text("${style}")`);
        for (const tile of await page.locator('.styles label svg').all()) {
          const seen = await tile.screenshot();
          await tile.evaluate(s => { s.style.opacity = 0; });
          assert.notDeepEqual(seen, await tile.screenshot(), `${path}, ${style} chosen: a drawing is missing`);
          await tile.evaluate(s => { s.style.opacity = ''; });
        }
      }
    }
  },

  /* The same for the bar: what fails keeps the choice, and the same button does it the next time. */
  async barRecovers(browser) {
    for (const how of ['keys', 'touch']) {
      const page = await open(browser, '/', {before: clipboard, view: how === 'touch' ? PHONE : DESKTOP, hasTouch: how === 'touch'}), act = hands(page, how);
      const told = telling(page, '#pick-told'), taken = taking(page, '#pick-told');
      const kept = async () => { assert.equal(await page.textContent('#picked'), '2 chosen'); };
      await act('#choose'); await act('.cell[data-at="1"]'); await act('.cell[data-at="2"]');
      await page.route('**/data/regular-16*', r => r.abort());
      await act('#pick-save'); await told('could not be loaded'); await kept();
      await page.unroute('**/data/regular-16*');
      assert.equal((await taken(() => act('#pick-save'))).suggestedFilename(), 'iodine-symbols.zip'); await kept();
      await page.evaluate(() => { window.address = URL.createObjectURL; URL.createObjectURL = () => { throw new Error('no'); }; });
      await act('#pick-save'); await told('did not take the file'); await kept();
      await page.evaluate(() => { URL.createObjectURL = window.address; });
      await taken(() => act('#pick-save')); await kept();
      await page.selectOption('#pick-as', 'json');
      await page.evaluate(() => { window.refuse = true; });
      await act('#pick-copy'); await told('did not allow copying'); await kept();
      await page.evaluate(() => { window.refuse = false; });
      await act('#pick-copy'); await told('Copied: JSON of 2 symbols'); await kept();
    }
  },

  /* What is said after a copy, a hand-over and each refusal: in the panel and on the page, each by key and by touch. */
  async copyAndSave(browser) {
    for (const [path, root, how] of [['/?symbol=Save', '#panel', 'keys'], ['/icons/Save/', 'main', 'touch'], ['/?symbol=Save', '#panel', 'touch'], ['/icons/Save/', 'main', 'keys']]) {
      const page = await open(browser, path, {ready: false, before: clipboard, view: how === 'touch' ? PHONE : DESKTOP, hasTouch: how === 'touch'}), at = s => `${root} .take ${s}`;
      const act = hands(page, how), press = name => act(at(`[name=${name}]`)), again = () => act(at('.see button'));
      const told = telling(page, at('.told')), taken = taking(page, at('.told'));
      await page.waitForSelector(at('.see pre'));
      assert.equal(await page.getAttribute(at('.told'), 'role'), 'status');
      await press('copy'); await told('Copied: SVG of Save');
      assert.equal(await page.evaluate(() => window.board), await page.textContent(at('pre')));
      await taken(() => press('save'));
      /* A browser that does not take the file: the words say it, and the same button tries again. */
      await page.evaluate(() => { window.address = URL.createObjectURL; URL.createObjectURL = () => { throw new Error('no'); }; });
      await press('save'); await told('did not take the file');
      await page.evaluate(() => { URL.createObjectURL = window.address; });
      await taken(() => press('save'));
      /* Text the clipboard refuses stands there, selected; the next copy works again. */
      await page.evaluate(() => { window.refuse = true; });
      await press('copy'); await told('did not allow copying');
      assert.deepEqual(await page.evaluate(() => { const a = document.activeElement; return [a.className, a.value.slice(a.selectionStart, a.selectionEnd)]; }), ['refused', await page.textContent(at('pre'))]);
      await page.evaluate(() => { window.refuse = false; });
      await press('copy'); await told('Copied');
      assert.equal(await page.isVisible(at('.refused')), false);
      /* A picture. */
      await page.selectOption(at('[name=as]'), 'png'); await page.waitForSelector(at('.see img'));
      await press('copy'); await told('Copied: PNG of Save');
      assert.equal(await page.evaluate(() => window.board), 'image/png');
      await page.evaluate(() => { window.refuse = true; });
      await press('copy'); await told('did not take the picture');
      assert.equal(await page.evaluate(() => document.activeElement.name), 'save');
      await page.evaluate(() => { window.refuse = false; window.real = HTMLCanvasElement.prototype.toBlob; HTMLCanvasElement.prototype.toBlob = done => done(null); });
      for (const name of ['save', 'copy']) { await press(name); await told('could not be made'); }
      await page.evaluate(() => { HTMLCanvasElement.prototype.toBlob = window.real; });
      await again(); await told('Copied: PNG of Save'); await page.waitForSelector(at('.see img'));
      /* A file that does not load. */
      await page.route('**/svg/**', r => r.abort());
      await page.selectOption(at('[name=as]'), 'raw'); await told('could not be loaded');
      await page.unroute('**/svg/**');
      await again(); await page.waitForSelector(at('.see pre')).catch(async () => assert.fail(await page.textContent(at(''))));
      /* An icon goes to no clipboard, and what was asked for last is offered next. */
      await page.selectOption(at('[name=as]'), 'ico'); await page.waitForSelector(at('.see img'));
      assert.deepEqual([await page.isVisible(at('[name=copy]')), await page.isVisible(at('[name=size]'))], [false, false]);
      await page.reload(); await page.waitForSelector(at('.see img'));
      assert.equal(await page.inputValue(at('[name=as]')), 'ico');
      /* Quick changes: what stands there is what was asked for last. */
      await page.selectOption(at('[name=as]'), 'svg');
      for (const n of ['512', '24']) await page.selectOption(at('[name=size]'), n);
      await page.waitForFunction(s => document.querySelector(s)?.textContent.includes('width="24"'), at('pre'));
      assert.match(await page.textContent(at('.hint')), /one and a half times/);
    }
    /* The other kind chosen while a file is on its way is not the one that was copied. */
    const late = await open(browser, '/?symbol=Save', {before: clipboard}); let go;
    await late.waitForSelector('#panel .see pre'); await late.selectOption('#panel [name=as]', 'raw'); await late.waitForFunction(() => /xmlns/.test(document.querySelector('#panel pre').textContent));
    await late.route('**/svg/**', async r => { await new Promise(done => { go = done; }); await r.continue(); });
    await late.click('#panel [name=copy]'); while (!go) await sleep(20);
    await late.selectOption('#panel [name=as]', 'react'); go();
    await telling(late, '#panel .told')('Copied');
    assert.equal(await late.textContent('#panel .told'), 'Copied: SVG as drawn of Save');
    /* When such a file does not come, what is chosen by now stays, and the words name what is missing. */
    for (const act of ['copy', 'save']) {
      await late.unroute('**/svg/**'); await late.selectOption('#panel [name=as]', 'raw'); await late.waitForSelector('#panel .see pre');
      let stop; await late.route('**/svg/**', async r => { await new Promise(done => { stop = done; }); await r.abort(); });
      await late.click(`#panel [name=${act}]`); while (!stop) await sleep(20);
      await late.selectOption('#panel [name=as]', 'react'); await late.waitForFunction(() => /SaveIcon/.test(document.querySelector('#panel pre')?.textContent)); stop();
      await telling(late, '#panel .told')('Not made: SVG as drawn of Save');
      assert.match(await late.textContent('#panel .see pre'), /SaveIcon/);
      /* Still chosen, it is offered again, and that does what was asked for. */
      await late.unroute('**/svg/**'); await late.selectOption('#panel [name=as]', 'raw'); await late.waitForSelector('#panel .see pre');
      await late.route('**/svg/**', r => r.abort()); await late.click(`#panel [name=${act}]`);
      await late.waitForSelector('#panel .see button'); await late.unroute('**/svg/**');
      const saved = act === 'save' && late.waitForEvent('download');
      await late.click('#panel .see button');
      if (act === 'save') assert.equal((await saved).suggestedFilename(), 'Save.20.svg');
      else await telling(late, '#panel .told')('Copied: SVG as drawn of Save');
      await late.waitForSelector('#panel .see pre');
    }
    /* A file that is no longer the drawing on the page is not given for it. */
    await late.unroute('**/svg/**');
    await late.route('**/svg/**', async r => { const reply = await r.fetch(); await r.fulfill({response: reply, body: (await reply.text()).replace('1.5', '2.5')}); });
    await late.selectOption('#panel [name=as]', 'raw');
    await telling(late, '#panel .told')('new drawing');
    assert.equal(await late.locator('#panel .see pre').count(), 0);
    /* A symbol without the style of the settings is shown and given in Regular. */
    const plain = symbols.find(s => s.styles.length === 1).name;
    for (const how of ['address', 'setting']) {
      const p = await open(browser, how === 'address' ? `/?symbol=${plain}&style=filled` : `/?symbol=${plain}`);
      await p.waitForSelector('#panel .see pre');
      if (how === 'setting') { await pick(p, 'style', 'filled'); await settled(p); }
      assert.equal(await p.locator('#panel .styles :checked').count(), 1);
      const [file] = await Promise.all([p.waitForEvent('download'), p.click('#panel [name=save]')]);
      assert.equal(file.suggestedFilename(), `${plain}-40.svg`);
    }
    /* The settings of the browser reach the panel; a symbol's own page has colours of its own. */
    const page = await open(browser, '/?symbol=Back&size=32'), code = () => page.textContent('#panel pre');
    await page.waitForSelector('#panel pre');
    assert.match(await code(), /width="32"/);
    await page.fill('#colour', '#ff0000'); await pick(page, 'dir', 'rtl');
    await page.waitForFunction(() => /#ff0000/.test(document.querySelector('#panel pre').textContent) && /matrix\(-1/.test(document.querySelector('#panel pre').textContent));
    const own = await open(browser, '/icons/Save/', {ready: false});
    await own.check('[name=colour-on]'); await own.fill('[name=colour]', '#c42b1c');
    await own.waitForFunction(() => /#c42b1c/.test(document.querySelector('pre').textContent));
    assert.equal(await own.$eval('.px svg', s => getComputedStyle(s).color), 'rgb(196, 43, 28)');
  },

  /* A choice by mouse, range, touch, key and all at once, over rows that were not there and over a filter. */
  async choosing(browser) {
    const page = await open(browser, '/', {before: clipboard}), chosen = () => page.textContent('#picked');
    const press = async (...keys) => { for (const k of keys) { await page.keyboard.press(k); await settled(page); } };
    const label = () => page.evaluate(() => document.activeElement.getAttribute('aria-label') ?? document.activeElement.id);
    await page.click('#choose');
    assert.equal(await page.getAttribute('#grid', 'aria-multiselectable'), 'true');
    assert.ok(await page.isDisabled('#pick-save'));
    await page.click('.cell[data-at="2"]'); await page.click('.cell[data-at="5"]'); await page.click('.cell[data-at="5"]');
    assert.equal(await chosen(), '1 chosen');
    assert.equal(page.url(), site.address + '/');                       /* nothing opened, nothing in the address */
    await page.click('.cell[data-at="5"]'); await page.click('.cell[data-at="9"]', {modifiers: ['Shift']});
    assert.equal(await chosen(), '6 chosen');
    assert.deepEqual(await page.$$eval('#grid [aria-selected=true] .cell', a => a.map(c => +c.dataset.at)), [2, 5, 6, 7, 8, 9]);
    await press('Space'); assert.equal(await chosen(), '5 chosen');
    await press('ArrowRight', 'Enter', 'Shift+ArrowRight', 'Shift+ArrowRight'); assert.equal(await chosen(), '8 chosen');
    /* A range whose middle was never drawn. */
    const columns = +await page.getAttribute('#grid', 'aria-colcount'), far = columns * 60;
    await page.click('#pick-none'); assert.equal(await chosen(), '0 chosen');
    await page.evaluate(() => scrollTo(0, 0)); await settled(page);
    await page.click('.cell[data-at="0"]');
    await page.evaluate(n => scrollTo(0, n * 72), 60); await page.waitForSelector(`.cell[data-at="${far}"]`);
    await page.click(`.cell[data-at="${far}"]`, {modifiers: ['Shift']});
    assert.equal(await chosen(), `${far + 1} chosen`);
    /* Over a search, a filter, and "All shown". */
    await page.click('#pick-none'); await page.fill('#q', 'calendar'); await settled(page);
    const calendars = (await names(page)).length;
    await page.click('#pick-all');
    await page.fill('#q', 'ringer'); await settled(page);
    assert.match(await chosen(), /not shown here/);
    await page.fill('#q', ''); await settled(page);
    await pick(page, 'style', 'filled'); await settled(page);
    const plain = symbols.filter(s => !s.styles.includes('filled')).length;
    await pick(page, 'style', 'regular'); await page.click('#pick-all');
    assert.equal(await chosen(), `${symbols.length.toLocaleString('en')} chosen`);
    await pick(page, 'style', 'filled'); await settled(page);
    assert.match(await page.textContent('#pick-says'), new RegExp(`^${plain.toLocaleString('en')} without a Filled drawing come in Regular`));
    await page.click('#pick-none'); await pick(page, 'style', 'regular'); await page.fill('#q', 'calendar'); await settled(page); await page.click('#pick-all');
    /* Drawings that do not load, and a clipboard that refuses. */
    const told = telling(page, '#pick-told');
    const fresh = await open(browser, '/', {before: clipboard});
    await fresh.click('#choose'); await fresh.click('.cell[data-at="1"]');
    await fresh.route('**/data/regular-16*', r => r.abort()); await fresh.click('#pick-save');
    await telling(fresh, '#pick-told')('could not be loaded');
    assert.equal(await fresh.textContent('#picked'), '1 chosen');
    await fresh.unroute('**/data/regular-16*');
    const zip = await taking(fresh, '#pick-told')(() => fresh.click('#pick-save'));
    assert.equal(zip.suggestedFilename(), 'iodine-symbols.zip');
    await page.selectOption('#pick-as', 'json'); await page.click('#pick-copy'); await told(`Copied: JSON of ${calendars} symbols`);
    assert.equal(JSON.parse(await page.evaluate(() => window.board)).symbols.length, calendars);
    await page.evaluate(() => { window.refuse = true; }); await page.click('#pick-copy'); await told('did not allow copying');
    assert.equal(await label(), 'Text to copy');
    assert.deepEqual(await faults(page), []);
    /* What is changed while the drawings load changes nothing in what was asked for. */
    const slow = await open(browser, '/?style=filled'); let go;
    await slow.click('#choose'); await slow.click('.cell[data-at="0"]'); await slow.selectOption('#pick-as', 'sprite');
    await slow.route('**/data/filled-16*', async r => { await new Promise(done => { go = done; }); await r.continue(); });
    const file = slow.waitForEvent('download'); await slow.click('#pick-save');
    while (!go) await sleep(20);
    await pick(slow, 'style', 'accent'); await pick(slow, 'dir', 'rtl'); await slow.fill('#colour', '#ff0000'); await slow.click('#pick-none'); go();
    const sprite = readFileSync(await (await file).path(), 'utf8');
    assert.ok(/<symbol /.test(sprite) && !/#ff0000|matrix\(-1|data-layer/i.test(sprite), sprite.slice(0, 400));
    /* By key down the rows: the cell that has the focus is never behind the bar. */
    for (const view of [DESKTOP, PHONE]) {
      const p = await open(browser, '/', {view});
      await p.click('#choose'); await p.focus('.cell[data-at="0"]');
      for (let n = 0; n < 16; n++) {
        await p.keyboard.press('ArrowDown'); await settled(p);
        const [cell, bar] = await p.evaluate(() => [document.activeElement.getBoundingClientRect().bottom, document.querySelector('#pick').getBoundingClientRect().top]);
        assert.ok(cell <= bar, `row ${n + 1}: the cell ends at ${cell}, the bar starts at ${bar}`);
      }
    }
    /* An open symbol closes first, then the choice; the cell has the focus, and the choice is still there. */
    await page.click('#choose'); await page.click('.cell[data-at="0"]');
    await page.waitForSelector('#panel h2.h1'); await page.click('#choose');
    await page.evaluate(() => scrollTo(0, 150)); await settled(page);
    const box = await page.evaluate(() => [document.querySelector('#panel').getBoundingClientRect().bottom, document.querySelector('#pick').getBoundingClientRect().top]);
    assert.ok(box[0] <= box[1], `the panel ends at ${box[0]}, the bar starts at ${box[1]}`);
    await page.focus('.cell[data-at="1"]');
    await press('Escape'); assert.deepEqual([await page.isVisible('#panel'), await page.isVisible('#pick')], [false, true]);
    await press('Escape'); assert.equal(await page.isVisible('#pick'), false);
    assert.ok((await names(page)).includes(await label()));
    assert.equal(await page.locator('#grid [aria-selected]').count(), 0);
    await page.click('#choose'); assert.equal(await chosen(), `${calendars} chosen`);

    const phone = await open(browser, '/', {view: PHONE, hasTouch: true});
    await phone.tap('#choose');
    await phone.tap('.cell[data-at="3"]'); await phone.tap('.cell[data-at="7"]');
    assert.equal(await phone.textContent('#picked'), '2 chosen');
    assert.ok(await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('#pick').getBoundingClientRect().bottom <= innerHeight + 1));
    assert.deepEqual(await faults(phone), []);
  },

  async layouts(browser) {
    for (const [view, how] of [[DESKTOP, 'beside'], [TABLET, 'beside'], [PHONE, 'sheet']]) {
      const page = await open(browser, '/', {view});
      const width = () => page.$eval('#grid', g => g.clientWidth), wide = await width();
      await page.click('#grid .cell[aria-label=Folder]'); await chosen(page, 'Folder');
      await page.waitForFunction(() => document.querySelectorAll('.px.drawn').length === 2);
      await sleep(250);
      const box = await page.$eval('#panel', p => { const b = p.getBoundingClientRect(); return {left: b.left, right: b.right, top: b.top, bottom: b.bottom, scrolls: p.scrollHeight > p.clientHeight}; });
      if (how === 'beside') assert.ok(await width() < wide - 300 && box.right <= view.width);
      else assert.equal(await width(), wide);
      if (how === 'sheet') assert.ok(box.left === 0 && box.right === view.width && Math.round(box.bottom) === view.height && box.bottom - box.top <= view.height * .72 + 1 && box.scrolls, JSON.stringify(box));
      const grid = await page.evaluate(() => [...document.querySelectorAll('.px')].map(p => p.clientWidth / +p.dataset.n));
      assert.ok(grid.every(Number.isInteger), `a pixel is ${grid} wide`);
      await page.evaluate(() => scrollTo(0, 2500)); await settled(page);
      assert.ok(await page.evaluate(() => document.elementFromPoint(150, innerWidth < 800 ? 30 : 110)?.closest('.bar,.side')));
      await page.click('#close');
      assert.equal(await width(), wide);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      /* The bar of a choice: at the foot, as wide as the grid's place, nothing in it covers another thing. */
      await page.click('#choose'); await page.click('#grid .cell');
      await page.waitForFunction(() => /chosen/.test(document.querySelector('#picked').textContent));
      assert.deepEqual(await page.evaluate(() => {
        const bar = document.querySelector('#pick').getBoundingClientRect(), parts = [...document.querySelectorAll('#pick :is(button,select,p)')].map(e => e.getBoundingClientRect()).filter(b => b.width && b.height);
        const over = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
        return [Math.round(bar.bottom) === innerHeight, bar.left >= 0 && bar.right <= innerWidth, document.documentElement.scrollWidth <= innerWidth,
          parts.some((a, i) => parts.slice(i + 1).some(b => over(a, b))), parts.every(b => b.left >= bar.left && b.right <= bar.right)];
      }), [true, true, true, false, true]);
    }
    const still = await open(browser, '/?symbol=Save', {view: PHONE, reducedMotion: 'reduce'});
    assert.equal(await still.$eval('#panel', p => getComputedStyle(p).animationName), 'none');
  },

  /* The settings stay in line beside a scroll bar as wide as that of Windows (a headless browser hides it),
     zoomed in, with large text and with labels of two lines. */
  async settingsInLine(browser) {
    const CASES = {asIs: '', scrollBar: '.side{padding-right:37px}', twoLines: '.colours label{max-width:52px}',
      largeText: '.side{padding-right:37px}.side *{font-size:20px!important}', largerText: '.side{padding-right:37px}.side *{font-size:26px!important}'};
    for (const zoom of [1, 1.25, 1.5]) {
      const page = await open(browser, '/', {view: {width: Math.round(1360 / zoom), height: Math.round(800 / zoom)}, deviceScaleFactor: zoom});
      if (await page.isVisible('#open-look')) await page.click('#open-look');
      for (const [name, css] of Object.entries(CASES)) {
        await page.evaluate(text => { (document.querySelector('#trial') ?? document.head.appendChild(Object.assign(document.createElement('style'), {id: 'trial'}))).textContent = text; }, css);
        const at = await page.evaluate(() => {
          const box = e => { const b = e.getBoundingClientRect(); return [b.left, b.right, b.top, b.bottom]; }, side = document.querySelector('.side');
          const lines = e => { const r = document.createRange(); r.selectNodeContents(e); return new Set([...r.getClientRects()].map(b => Math.round(b.top))).size; };
          return {fields: ['colour', 'accent'].map(i => box(document.getElementById(i))), labels: ['colour', 'accent'].map(i => box(document.querySelector(`label[for=${i}]`))),
            lines: lines(document.querySelector('label[for=accent]')), wide: side.scrollWidth - side.clientWidth,
            cut: [...document.querySelectorAll('.side .seg')].filter(s => s.scrollWidth > s.clientWidth || s.scrollHeight > s.clientHeight).length,
            uneven: [...document.querySelectorAll('.side .seg')].filter(s => { const rows = new Map(); for (const l of s.children) { const b = l.getBoundingClientRect(); if (rows.has(b.top) && rows.get(b.top) !== b.bottom) return true; rows.set(b.top, b.bottom); } return false; }).length};
        });
        const where = `${name} at ${zoom * 100} %: ${JSON.stringify(at)}`, [a, b] = at.fields;
        assert.ok(a[0] === b[0] && a[1] === b[1] && a[3] - a[2] === b[3] - b[2] && a[3] < b[2], where);
        at.fields.forEach((f, i) => assert.ok(Math.abs((f[2] + f[3]) - (at.labels[i][2] + at.labels[i][3])) <= 2 && at.labels[i][1] <= f[0], where));
        assert.ok(at.wide <= 0 && !at.cut && !at.uneven, where);
        if (name === 'twoLines') assert.equal(at.lines, 2, where);
        if (name === 'scrollBar') assert.equal(at.lines, 1, where);
      }
      await page.context().close();
    }
  },

  async axeSeesAFault(browser) {
    const page = await open(browser, '/icons/Save/', {ready: false});
    await page.$eval('main', m => m.insertAdjacentHTML('beforeend', '<button></button><p style="color:#ccc;background:#fff">pale</p>'));
    assert.equal((await faults(page)).length, 2);
    /* What a screen reader is told. */
    const grid = await open(browser);
    assert.deepEqual(await grid.$eval('#grid', g => [g.getAttribute('role'), g.getAttribute('aria-label'), g.querySelector('.gr').getAttribute('role'), g.querySelector('.gr>*').getAttribute('role'), g.getAttribute('aria-rowcount') * g.getAttribute('aria-colcount') >= 2000]), ['grid', 'Symbols', 'row', 'gridcell', true]);
    assert.equal(await grid.getAttribute('#count', 'role'), 'status');
  },
};
for (const colorScheme of ['light', 'dark']) for (const view of [DESKTOP, PHONE]) checks[`axe ${colorScheme} ${view.width}`] = async browser => {
  for (const path of ['/', '/?symbol=Save&q=save&names=yes', '/?q=xqzw', '/icons/Save/', '/404.html']) {
    const page = await open(browser, path, {view, colorScheme, ready: path.startsWith('/?') || path === '/', reducedMotion: 'reduce'});
    if (path.includes('symbol=')) await chosen(page, 'Save');
    else if (view === PHONE && path === '/') await page.click('#open-look');
    assert.deepEqual(await faults(page), [], path);
    await page.context().close();
  }
};
/* The long list takes axe the longest, so it has checks of its own. */
for (const colorScheme of ['light', 'dark']) for (const view of [DESKTOP, PHONE]) checks[`axe list ${colorScheme} ${view.width}`] = async browser =>
  assert.deepEqual(await faults(await open(browser, '/icons/', {view, colorScheme, ready: false})), []);
checks.firstPicture.alone = checks.answersQuickly.alone = true;  /* it measures time as it passes */
for (const name of ['search', 'pixels', 'filters', 'colours', 'direction', 'keys', 'touch', 'history', 'theme', 'layouts', 'chosenInSight', 'settingsInLine', 'overtaken', 'halfTheDrawings', 'oneStop', 'flippedAlone', 'everyAddress', 'copyAndSave', 'choosing']) checks[name].every = true;

const file = (s, style, size) => {
  const own = `${style}/${s.name}${size === 20 ? '.20' : ''}.svg`;
  try { return readFileSync(join(source, own), 'utf8'); } catch { return readFileSync(join(source, 'more', own), 'utf8'); }
};
const wanted = (process.env.CHECK_BROWSERS ?? 'chromium,firefox,webkit').split(','), work = [];
const launched = Object.fromEntries(await Promise.all(wanted.map(async n => [n, await browsers[n].launch()])));
for (const n of wanted) for (const [name, check] of Object.entries(checks)) if (name.includes(only) && (n === 'chromium' || check.every)) work.push([n, name, check]);
let failed = 0;
if (!work.length) throw new Error(`no check is named like "${only}"`);
async function one([n, name, check]) {
  const from = Date.now(), made = [];
  const watched = {newContext: async o => { const c = await launched[n].newContext(o); made.push(c); return c; }, browserType: () => launched[n].browserType()};
  try {
    await check(watched);
    assert.deepEqual(made.flatMap(c => c.pages()).flatMap(p => p.faults ?? []), [], 'errors in the page');
    console.log(`ok ${n} ${name} ${Date.now() - from} ms`); }
  catch (error) { failed++; console.log(`FAILED ${n} ${name}\n${String(error.stack).slice(0, 1500)}`); }
  await Promise.all(made.map(c => c.close().catch(() => 0)));
}
const together = work.filter(w => !w[2].alone);
/* Two at a time on a computer that others work on too. */
await Promise.all(Array.from({length: process.env.CI ? 4 : 2}, async () => { while (together.length) await one(together.shift()); }));
for (const w of work.filter(w => w[2].alone)) await one(w);
await Promise.all(Object.values(launched).map(b => b.close()));
site.close();
console.log(failed ? `${failed} failed` : `all ${work.length} passed`);
process.exitCode = failed ? 1 : 0;
