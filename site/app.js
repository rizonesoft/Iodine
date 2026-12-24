import {find, prepare} from '/search.js';
import {drawnAt, copyText, hand, list, pack, sprite, take, teller} from '/export.js';

const $ = (s, from = document) => from.querySelector(s), $$ = (s, from = document) => [...from.querySelectorAll(s)];
const root = document.documentElement;

/* Header: light and dark follow the system until the reader chooses; the menu of a narrow screen. */
const repaint = new Set();
$('#theme').onclick = () => {
  const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  root.dataset.theme = dark ? 'light' : 'dark';
  try { localStorage.setItem('im-theme', root.dataset.theme); } catch { /* it lasts for this page */ }
  repaint.forEach(f => f());
};
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => repaint.forEach(f => f()));
$('#menu').onclick = () => $('#menu').setAttribute('aria-expanded', $('#tools').classList.toggle('open'));

/* A drawing. Its masks get names of their own: two drawings on one page may not share them. */
let count = 0;
const svg = (inner, drawn, size) => {
  const own = `k${++count}-`;
  return `<svg viewBox="0 0 ${drawn} ${drawn}" width="${size}" height="${size}" aria-hidden="true" focusable="false">${inner.replace(/(\bid="|url\(#)/g, '$1' + own)}</svg>`;
};

/* The pixels of a drawing at its own size, as this browser draws them. */
export async function pixels(picture, n) {
  const look = getComputedStyle(picture), copy = picture.cloneNode(true);
  copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  copy.setAttribute('width', n); copy.setAttribute('height', n);
  copy.style.color = look.color;
  const layers = $$('[data-layer=accent]', picture);
  $$('[data-layer=accent]', copy).forEach((part, i) => {
    const is = getComputedStyle(layers[i]);
    for (const key of ['stroke', 'fill']) if (part.getAttribute(key) === 'currentColor') part.setAttribute(key, is[key]);
  });
  const image = new Image();
  image.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = n;
  canvas.getContext('2d').drawImage(image, 0, 0, n, n);
  return canvas;
}

/* One symbol, on its page or in the panel: real pixels over the outline, and the switch between them. */
function enliven(article, first, ask) {
  const styles = $$('.styles label', article);
  const wear = label => $$('.px svg', article).forEach((old, i) => {
    /* Its masks get names of their own: a mask in a drawing that is hidden, as this one is under its pixels, shows nothing elsewhere. */
    const large = $$('svg', label)[i].cloneNode(true);
    large.innerHTML = large.innerHTML.replace(/(\bid="|url\((?:&quot;)?#)/g, '$1large-');
    old.replaceWith(large);
  });
  const style = styles.some(l => l.control.value === first) ? first : 'regular'; /* not every symbol has every style */
  styles.forEach(label => {
    label.control.disabled = false;
    label.control.checked = label.control.value === style;
    if (label.control.checked) wear(label);
  });
  let turn = 0;
  const draw = async () => {
    const mine = ++turn;
    for (const box of $$('.px', article)) {
      try {
        const canvas = await pixels($('svg', box), +box.dataset.n);
        if (mine !== turn) return;
        canvas.setAttribute('aria-hidden', 'true');
        $('canvas', box)?.remove();
        box.append(canvas);
        box.classList.add('drawn');
      } catch { /* the outline is there */ }
    }
  };
  const view = $('.view', article);
  if (view) {
    view.hidden = false;
    view.onchange = e => article.classList.toggle('outline', e.target.value === 'outline');
  }
  const tint = look => { /* on its own page a symbol takes the colours chosen for it */
    for (const [name, colour] of [['--draw', look.colour], ['--second', look.accent]]) colour ? article.style.setProperty(name, colour) : article.style.removeProperty(name);
    draw();
  };
  const offer = take(article, ask, tint); /* which draws, on a page of its own */
  $('.styles', article).onchange = e => { wear(e.target.closest('label')); if (ask) draw(); offer(); };
  if (ask) draw();
  return () => { if (ask) draw(); offer(); };
}

const alone = $('.page .symbol');
if (alone) repaint.add(enliven(alone));
if ($('#grid')) browse();

function browse() {
  const SIZES = [16, 20, 32, 40, 48, 60, 64, 80], STYLES = ['regular', 'filled', 'accent'];
  const START = {q: '', role: '', style: 'regular', font: '', size: 40, colour: '', accent: '', dir: 'ltr', names: '', symbol: ''};
  const TIMES = ['', '', 'twice', 'three times', 'four times'];
  const grid = $('#grid'), work = $('#work'), panel = $('#panel'), q = $('#q'), look = $('#look'), none = $('#none'), bar = $('.bar');
  let symbols = [], commit = '', at = new Map(), index, shown = [], state = {...START}, cell = 72, wide = 72, tall = 72, columns = 1, active = 0, renewed = false;
  const pictures = new Map(), rows = new Map();

  /* The address holds the whole view; what it does not know is ignored. */
  const known = {
    q: v => v.slice(0, 200), role: v => roles().includes(v) && v, style: v => STYLES.includes(v) && v, font: v => ['same', 'other', 'no'].includes(v) && v,
    size: v => SIZES.includes(+v) && +v, colour: v => /^[0-9a-f]{6}$/i.test(v) && '#' + v.toLowerCase(), accent: v => /^[0-9a-f]{6}$/i.test(v) && '#' + v.toLowerCase(),
    dir: v => v === 'rtl' && v, names: v => v === 'yes' && v, symbol: v => at.has(v) && v,
  };
  const roles = () => $$('input[name=role]').map(i => i.value).filter(Boolean);
  const fromAddress = () => {
    const from = new URLSearchParams(location.search);
    return Object.fromEntries(Object.entries(START).map(([k, first]) => [k, from.has(k) && known[k](from.get(k)) || first]));
  };
  const address = (s = state) => {
    const to = new URLSearchParams();
    for (const [k, first] of Object.entries(START)) if (s[k] !== first) to.set(k, k === 'colour' || k === 'accent' ? s[k].slice(1) : s[k]);
    return '/' + (to.size ? '?' + to : '');
  };

  const load = async name => {
    const reply = await fetch(`/data/${name}.json?v=${root.dataset.batch}`);
    if (!reply.ok) throw new Error(`${name}: ${reply.status}`);
    const data = await reply.json();
    /* The site was published anew while this page was open: its drawings are in another order. */
    if (data.batch !== root.dataset.batch) { renewed = true; throw new Error(`${name}: another batch`); }
    return data;
  };
  const drawings = (style, drawn) => {
    const name = `${style}-${drawn}`;
    if (!pictures.has(name)) pictures.set(name, load(name).then(d => d.drawings).catch(e => { pictures.delete(name); throw e; }));
    return pictures.get(name);
  };
  /* A drawing for each symbol that has the style, and none for the others. */
  const fits = (all, style) => Array.isArray(all) && all.length === symbols.length && all.every((d, i) => symbols[i].styles.includes(style) ? typeof d === 'string' : d === null);

  /* The grid: rows in view and a few around them; the page itself scrolls. */
  let ink = [], frame = 0, top = 0, width = 0;
  const place = () => {
    cell = parseFloat(getComputedStyle(grid).getPropertyValue('--cell'));
    if (state.size > cell - 16) cell = state.size + 16;
    tall = state.names ? state.size + 48 : cell;
    columns = Math.max(1, Math.floor(grid.clientWidth / cell));
    width = grid.clientWidth;
    wide = width / columns;
    grid.style.height = Math.ceil(shown.length / columns) * tall + 'px';
    grid.setAttribute('aria-rowcount', Math.ceil(shown.length / columns));
    grid.setAttribute('aria-colcount', columns);
    top = grid.getBoundingClientRect().top + scrollY;
  };
  const row = n => {
    const line = document.createElement('div');
    line.className = 'gr';
    line.setAttribute('role', 'row');
    line.setAttribute('aria-rowindex', n + 1);
    line.style.top = n * tall + 'px';
    const drawn = drawnAt(state.size);
    line.innerHTML = shown.slice(n * columns, (n + 1) * columns).map((i, c) => {
      const s = symbols[i], here = n * columns + c;
      return `<div role="gridcell" aria-colindex="${c + 1}"${picking ? ` aria-selected="${picked.has(i)}"` : ''}><a class="cell${s.mirror ? ' flips' : ''}" style="width:${wide}px;height:${tall}px" href="/icons/${s.name}/" data-at="${here}" tabindex="${here === active ? 0 : -1}"`
        + ` aria-label="${s.name}" title="${s.name}"${s.name === state.symbol ? ' aria-current="true"' : ''}>${svg(ink[i], drawn, state.size)}${state.names && `<b>${s.name}</b>`}</a></div>`;
    }).join('');
    return line;
  };
  const paint = (spare = 3) => {
    frame = 0;
    bar.classList.toggle('over', scrollY > top - bar.offsetHeight - (innerWidth < 800 ? 0 : 69) + 4);
    const last = Math.ceil(shown.length / columns) - 1, held = document.activeElement?.closest?.('.gr');
    const from = Math.max(0, Math.floor((scrollY - top) / tall) - spare), to = Math.min(last, Math.ceil((scrollY + innerHeight - top) / tall) - 1 + spare);
    for (const [n, line] of rows) if ((n < from || n > to) && line !== held) { line.remove(); rows.delete(n); }
    let after = null, fresh = false;
    for (const [n, line] of rows) if (n > to) after = line;
    for (let n = to; n >= from; n--) {
      let line = rows.get(n);
      if (!line) { line = row(n); grid.insertBefore(line, after); rows.set(n, line); fresh = true; }
      after = line;
    }
    if (fresh) stop(Math.max(from, Math.ceil((scrollY + bar.offsetHeight + (innerWidth < 800 ? 0 : 69) - top) / tall)));
  };
  /* Tab always finds one cell: the active one, or the first in view while that one is scrolled away. */
  const stop = first => {
    const cells = $$('.cell', grid), one = cells.find(c => +c.dataset.at === active) ?? cells.find(c => +c.dataset.at >= first * columns) ?? cells.at(-1);
    cells.forEach(c => c.tabIndex = c === one ? 0 : -1);
  };
  const afresh = () => {
    const held = grid.contains(document.activeElement);
    rows.clear(); grid.replaceChildren(); place(); paint(0);
    frame ||= requestAnimationFrame(() => { frame = requestAnimationFrame(() => paint()); }); /* what is in view first, the rows around it when that is seen */
    if (held && shown.length) focus(active);
  };
  addEventListener('scroll', () => { frame ||= requestAnimationFrame(() => paint()); }, {passive: true});
  /* In the next frame: drawn at once, the grid would change its own height while its size is being told. */
  new ResizeObserver(() => requestAnimationFrame(() => { if (index && !grid.hidden && grid.clientWidth !== width) afresh(); })).observe(grid);

  const reveal = n => {
    active = Math.max(0, Math.min(shown.length - 1, n));
    const y = top + Math.floor(active / columns) * tall, small = innerWidth < 800, cover = $('.bar').offsetHeight + (small ? 0 : 69), end = small && !panel.hidden ? panel.offsetTop : innerHeight - pick.offsetHeight;
    if (y < scrollY + cover) scrollTo(0, y - cover);
    else if (y + tall > scrollY + end) scrollTo(0, y + tall - end + 8);
    paint();
  };
  const focus = n => {
    reveal(n);
    $$('.cell[tabindex="0"]', grid).forEach(c => c.tabIndex = -1);
    const target = $(`.cell[data-at="${active}"]`, grid);
    if (target) { target.tabIndex = 0; target.focus({preventScroll: true}); }
  };
  grid.onkeydown = e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (picking && e.key === ' ') { e.preventDefault(); return e.shiftKey ? range(active) : toggle(active); }
    const page = Math.max(1, Math.floor((innerHeight - 200) / tall)) * columns, start = active - active % columns;
    const to = {ArrowRight: active + 1, ArrowLeft: active - 1, ArrowDown: active + columns, ArrowUp: active - columns, Home: start, End: start + columns - 1, PageDown: active + page, PageUp: active - page}[e.key];
    if (to === undefined) return;
    e.preventDefault();
    if (e.key === 'ArrowUp' && active < columns) return q.focus();
    if (picking && e.shiftKey && anchor < 0) anchor = active;
    focus(to);
    if (picking && e.shiftKey) range(active);
  };
  grid.addEventListener('focusin', e => { const c = e.target.closest('.cell'); if (c?.dataset.at) active = +c.dataset.at; });
  let keyed = false;
  addEventListener('keydown', () => { keyed = true; }, true);
  addEventListener('pointerdown', () => { keyed = false; }, true);
  grid.onclick = e => {
    const c = e.target.closest('.cell');
    if (!c || !index || e.ctrlKey || e.metaKey || e.shiftKey && !picking || e.button) return;
    e.preventDefault();
    active = +c.dataset.at;
    if (picking) { focus(active); return e.shiftKey ? range(active) : toggle(active); }
    entered = keyed || e.detail === 0; /* by key: the panel takes the focus */
    set({symbol: symbols[shown[active]].name}, true);
  };

  /* What is shown: search, then filters. The counts of the roles leave their own filter out. */
  const passes = (s, skip) => s.styles.includes(state.style) && (!state.font || s.font === state.font) && (skip === 'role' || !state.role || s.role === state.role);
  const choose = () => {
    const all = state.q.trim() ? find(index, state.q) : symbols.map((_, i) => i);
    const open = all.filter(i => passes(symbols[i], 'role')), each = {};
    for (const i of open) each[symbols[i].role] = (each[symbols[i].role] ?? 0) + 1;
    $$('.roles label').forEach(l => {
      const n = l.control.value ? each[l.control.value] ?? 0 : open.length;
      $('span', l).textContent = n.toLocaleString('en');
      l.classList.toggle('empty', !n);
    });
    shown = open.filter(i => passes(symbols[i]));
    const say = n => n.toLocaleString('en');
    $('#count').textContent = shown.length === symbols.length ? `${say(symbols.length)} symbols` : `${say(shown.length)} of ${say(symbols.length)} symbols`;
    none.hidden = shown.length > 0;
    grid.hidden = !shown.length;
    if (!shown.length) empty(all.length);
    anchor = -1;
    tally();
  };
  const empty = found => {
    const names = {role: state.role && `Show every role`, style: state.style !== 'regular' && 'Show Regular', font: state.font && 'With and without the font'};
    none.replaceChildren(Object.assign(document.createElement('h2'), {textContent: state.q.trim() ? `No symbol for “${state.q.trim()}”${found ? ' with these filters' : ''}` : 'No symbol with these filters'}));
    const button = (text, change) => none.append(Object.assign(document.createElement('button'), {type: 'button', className: 'btn', textContent: text, onclick: () => { set(change); q.focus(); }}));
    if (!found) {
      none.append(Object.assign(document.createElement('p'), {textContent: 'Try another word for what it means:'}));
      for (const word of ['delete', 'message', 'settings']) button(word, {q: word});
    }
    else for (const [k, text] of Object.entries(names)) if (text) button(text, {[k]: START[k]});
    if (state.q) button('Clear the search', {q: ''});
  };

  /* A choice of symbols. It stays while one searches and filters, and when the choosing is left and taken up again. */
  let picking = false, anchor = -1;
  const picked = new Set(), pick = $('#pick'), as = $('#pick-as'), told = teller($('#pick-told')), field = $('#pick-text');
  const styled = (i, style = state.style) => symbols[i].styles.includes(style);
  const tally = () => {
    if (!picking) return;
    const say = n => n.toLocaleString('en'), here = new Set(shown), hidden = [...picked].filter(i => !here.has(i)).length, plain = [...picked].filter(i => !styled(i)).length;
    $('#picked').textContent = `${say(picked.size)} chosen` + (hidden ? `, ${say(hidden)} of them not shown here` : '');
    const as16 = drawnAt(state.size) === 16;
    $('#pick-says').textContent = [plain && `${say(plain)} without a ${state.style === 'filled' ? 'Filled' : 'Accent'} drawing ${plain === 1 ? 'comes' : 'come'} in Regular.`,
      as.value === 'sprite' ? `With the ${as16 ? 16 : 20} px drawings.` : 'With both drawings of each.'].filter(Boolean).join(' ');
    for (const id of ['#pick-none', '#pick-copy', '#pick-save']) $(id).disabled = !picked.size;
    $('#pick-copy').hidden = as.value !== 'json';
    $$('.gr>*', grid).forEach(c => c.setAttribute('aria-selected', picked.has(shown[c.firstChild.dataset.at])));
  };
  const toggle = n => { const i = shown[n]; if (!picked.delete(i)) picked.add(i); anchor = n; tally(); };
  const range = n => { const from = anchor < 0 ? n : anchor; for (let k = Math.min(from, n); k <= Math.max(from, n); k++) picked.add(shown[k]); anchor = from; tally(); };
  const choosing = on => {
    picking = on;
    $('#choose').setAttribute('aria-pressed', on);
    work.classList.toggle('picking', on);
    pick.hidden = !on;
    on ? grid.setAttribute('aria-multiselectable', 'true') : grid.removeAttribute('aria-multiselectable');
    anchor = -1; field.hidden = true; told('');
    if (on && innerWidth < 800 && state.symbol) set({symbol: ''});
    if (shown.length) { afresh(); focus(active); }
    tally();
  };
  /* The chosen symbols with both drawings; one without the style of the settings comes in Regular. */
  const gather = async (all, wanted) => {
    const worn = i => styled(i, wanted) ? wanted : 'regular', needed = [...new Set(all.map(worn))], sets = {};
    await Promise.all(needed.flatMap(style => [16, 20].map(async n => {
      sets[style + n] = await drawings(style, n);
      if (!fits(sets[style + n], style)) { pictures.delete(`${style}-${n}`); throw new Error('damaged'); }
    })));
    return all.map(i => {
      const {name, meaning, role, codes, mirror} = symbols[i], style = worn(i);
      return {name, style, mirror, inner: {16: sets[style + 16][i], 20: sets[style + 20][i]}, about: {name, meaning, role, codepoints: codes.map(code => 'U+' + code)}};
    });
  };
  const deliver = async act => {
    field.hidden = true;
    /* What was asked for is what comes, whatever is changed while the drawings load. */
    const kind = as.value, now = state, chosen = [...picked].sort((a, b) => a - b);
    try {
      const all = await gather(chosen, now.style);
      if (kind === 'json') return await act(list(all, commit), 'iodine-symbols.json', all.length);
      if (kind === 'sprite') return await act(sprite(all, {size: now.size, colour: now.colour, accent: now.accent, rtl: now.dir === 'rtl'}), 'iodine-symbols.svg');
      const licence = await fetch('/LICENSE.txt');
      if (!licence.ok) throw new Error(licence.status);
      await act(pack(all, commit, await licence.text()), 'iodine-symbols.zip');
    } catch { told(renewed ? 'The site has new symbols since this page was opened. Load the page again to export.' : 'The drawings could not be loaded. Your choice is still here: try again.', true); }
  };
  $('#choose').onclick = () => choosing(!picking);
  $('#pick-done').onclick = () => choosing(false);
  $('#pick-all').onclick = () => { shown.forEach(i => picked.add(i)); tally(); };
  $('#pick-none').onclick = () => { picked.clear(); anchor = -1; tally(); $('#pick-all').focus(); };
  as.onchange = () => { told(''); field.hidden = true; tally(); };
  $('#pick-save').onclick = () => deliver((content, name) => hand(name, content, told));
  $('#pick-copy').onclick = () => deliver((content, name, many) => copyText(content, field, told, `JSON of ${many.toLocaleString('en')} symbols`));

  /* Every change goes through here: state, address, page. */
  let entered = false, newest = 0, painted = null, opened = {symbol: '', style: ''}, asked;
  const tint = () => [state.colour, state.accent, state.size, state.dir, getComputedStyle(root).getPropertyValue('--ink')].join();
  let tinted = '';
  /* A browser takes some hundred addresses in a few seconds; then Safari throws and Chrome says nothing. The page goes on, and the addresses follow in their order. */
  let late = 0, owed = [];
  const here = () => location.pathname + location.search;
  function written(step) {
    const to = address(), last = owed.at(-1);
    if (to !== (last?.to ?? here())) step || !last ? owed.push({to, step}) : last.to = to;
    follow();
  }
  function follow() {
    clearTimeout(late);
    for (; owed.length; owed.shift()) {
      const {to, step} = owed[0];
      if (to !== here()) try { history[step ? 'pushState' : 'replaceState'](null, '', to); } catch { /* below */ }
      if (to !== here()) { late = setTimeout(follow, 1000); return; }
    }
  }
  async function set(change, step = false) {
    state = {...state, ...change};
    written(step);
    await show();
  }
  /* What the grid and the panel show is compared with the state, so a change that overtakes another loses nothing. */
  async function show(anew = false) {
    const mine = ++newest;
    const changed = (from, keys) => anew || !from || keys.some(k => from[k] !== state[k]);
    if (q.value !== state.q) q.value = state.q;
    for (const k of ['role', 'style', 'font', 'dir', 'names']) $$(`input[name=${k}]`).forEach(i => i.checked = i.value === state[k]);
    const drawn = drawnAt(state.size), times = state.size / drawn;
    $('#size').value = SIZES.indexOf(state.size);
    $('#size').setAttribute('aria-valuetext', `${state.size} pixels`);
    $('#size-now').textContent = `${state.size} px`;
    $('#size-says').textContent = times === 1 ? `The ${drawn} px drawing as it is` : `The ${drawn} px drawing, ${TIMES[times]} as large`;
    for (const [k, name, token] of [['colour', '--draw', '--ink'], ['accent', '--second', '--acc']]) {
      state[k] ? root.style.setProperty(name, state[k]) : root.style.removeProperty(name);
      $('#' + k).value = state[k] || getComputedStyle(root).getPropertyValue(token).trim();
    }
    $('#reset').hidden = !(state.colour || state.accent);
    work.classList.toggle('rtl', state.dir === 'rtl');
    work.classList.toggle('named', !!state.names);
    $('#clear').hidden = !state.q;
    if (changed(painted, ['q', 'role', 'style', 'font', 'size', 'names'])) {
      let next;
      try {
        next = await drawings(state.style, drawn);
        if (!fits(next, state.style)) { pictures.delete(`${state.style}-${drawn}`); throw new Error('damaged'); }
      } catch { return mine === newest ? failed() : undefined; }
      if (mine !== newest) return;
      ink = next;
      choose();
      ways();
      if (painted && changed(painted, ['q', 'role', 'style', 'font'])) { active = 0; if (scrollY > 0) scrollTo(0, 0); }
      painted = state;
      afresh();
    }
    if (changed(opened, ['symbol', ...state.symbol ? ['style'] : []])) await open(mine);
    else if (tinted !== tint()) redraw();
    tinted = tint();
    tally();
  }
  const failed = () => {
    painted = null;
    none.hidden = false; grid.hidden = true;
    none.replaceChildren(Object.assign(document.createElement('h2'), {textContent: 'The symbols could not be loaded'}),
      Object.assign(document.createElement('p'), {textContent: renewed ? 'The site has new symbols since this page was opened.' : 'The connection may be gone.'}),
      Object.assign(document.createElement('button'), {type: 'button', className: 'btn', textContent: 'Try again', onclick: () => renewed ? location.reload() : index ? show(true) : begin()}));
  };

  /* The panel shows the article of the symbol's own page. */
  const ways = () => { /* on from the open symbol */
    const here = shown.indexOf(at.get(state.symbol));
    $('#back').disabled = here <= 0;
    $('#next').disabled = here < 0 || here === shown.length - 1;
    return here;
  };
  let redraw = () => {};
  repaint.add(() => show());
  async function open(mine) {
    asked?.abort();
    asked = new AbortController();
    const {signal} = asked;
    const mark = () => $$('.cell', grid).forEach(c => c.getAttribute('aria-label') === state.symbol ? c.setAttribute('aria-current', 'true') : c.removeAttribute('aria-current'));
    mark();
    if (!state.symbol) {
      const had = panel.contains(document.activeElement);
      panel.hidden = true;
      work.classList.remove('chosen');
      afresh();
      if (had) focus(active); else if (opened.symbol) reveal(active);
      opened = {symbol: '', style: ''};
      redraw = () => {};
      return;
    }
    let article, whole = true, other = false;
    try {
      const reply = await fetch(`/icons/${state.symbol}/`, {signal});
      if (!reply.ok) throw new Error(reply.status);
      const page = new DOMParser().parseFromString(await reply.text(), 'text/html');
      if (mine !== newest) return;
      other = page.documentElement.dataset.batch !== root.dataset.batch;
      article = !other && $('.symbol', page);
      if (!article || !$('.styles', article)) throw new Error('damaged');
      document.adoptNode(article);
    } catch {
      if (mine !== newest) return;
      whole = false;
      article = document.createElement('article');
      article.className = 'symbol';
      article.innerHTML = '<h1></h1><p class="says"></p><button type="button" class="btn">Try again</button>';
      $('h1', article).textContent = state.symbol;
      $('p', article).textContent = 'This symbol could not be loaded. ' + (other ? 'The site has new symbols since this page was opened.' : 'The connection may be gone.');
      $('button', article).onclick = () => { if (other) location.reload(); else { entered = true; open(newest); } };
    }
    const title = document.createElement('h2');
    title.className = 'h1'; title.id = 'chosen'; title.tabIndex = -1;
    title.textContent = $('h1', article).textContent;
    $('h1', article).replaceWith(title);
    article.classList.toggle('flips', symbols[at.get(state.symbol)].mirror);
    $('.symbol', panel)?.remove();
    panel.append(article);
    panel.hidden = false;
    panel.scrollTop = 0;
    $('#own').href = `/icons/${state.symbol}/`;
    const here = ways();
    if (!work.classList.contains('chosen')) { work.classList.add('chosen'); afresh(); }
    if (here >= 0) reveal(here);
    opened = whole ? {symbol: state.symbol, style: state.style} : {symbol: state.symbol, style: null};
    redraw = whole ? enliven(article, state.style, () => ({size: state.size, colour: state.colour, accent: state.accent, rtl: state.dir === 'rtl'})) : () => {};
    if (entered) title.focus({preventScroll: true});
    entered = false;
  }
  const beside = by => {
    const here = shown.indexOf(at.get(state.symbol)) + by;
    if (here < 0 || here >= shown.length) return;
    active = here;
    set({symbol: symbols[shown[here]].name});
  };
  const close = () => { active = Math.max(0, shown.indexOf(at.get(state.symbol))); set({symbol: ''}, true); };
  $('#back').onclick = () => beside(-1);
  $('#next').onclick = () => beside(1);
  $('#close').onclick = close;
  panel.onclick = e => { /* a related symbol opens here, not on its page */
    const to = e.target.closest('.few .cell')?.getAttribute('href').split('/')[2];
    if (!to || !at.has(to) || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    entered = true;
    set({symbol: to}, true);
  };

  q.oninput = () => set({q: q.value});
  q.onkeydown = e => {
    if (e.key === 'ArrowDown' && shown.length) { e.preventDefault(); focus(0); }
    else if (e.key === 'Enter' && shown.length) { active = 0; entered = true; set({symbol: symbols[shown[0]].name}, true); }
  };
  $('#clear').onclick = () => { set({q: ''}); q.focus(); };
  $('#search').onsubmit = e => e.preventDefault();
  look.onchange = e => { if (['role', 'style', 'font', 'dir', 'names'].includes(e.target.name)) set({[e.target.name]: e.target.value}); };
  $('#size').oninput = e => set({size: SIZES[e.target.value]});
  for (const k of ['colour', 'accent']) $('#' + k).oninput = e => set({[k]: e.target.value});
  $('#reset').onclick = () => { set({colour: '', accent: ''}); $('#colour').focus(); };
  $('#open-look').onclick = () => { $('#open-look').setAttribute('aria-expanded', look.classList.toggle('open')); afresh(); };
  addEventListener('keydown', e => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && document.activeElement.type !== 'radio';
    if ((e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey) && !e.shiftKey)) { e.preventDefault(); q.focus(); q.select(); }
    else if (e.key === 'Escape' && !e.defaultPrevented) {
      if (state.symbol) { e.preventDefault(); close(); }
      else if (document.activeElement === q && state.q) { e.preventDefault(); set({q: ''}); }
      else if (picking) { e.preventDefault(); choosing(false); }
    }
  });
  addEventListener('popstate', () => { clearTimeout(late); owed = []; state = fromAddress(); show(); });

  async function begin() {
    try {
      const [data, words] = await Promise.all([load('symbols'), load('words'), drawings('regular', 20)]);
      commit = data.commit;
      symbols = data.symbols.map(([name, meaning, role, styles, mirror, codes, fluent, font, other]) =>
        ({name, meaning, role: data.roles[role], styles: STYLES.filter((_, i) => styles >> i & 1), mirror: !!mirror, codes, fluent, font: ['no', 'other', 'other', 'same'][font], other}));
      at = new Map(symbols.map((s, i) => [s.name, i]));
      index = prepare(symbols, words.words);
    } catch { return failed(); }
    const typed = q.value; /* before this script was ready */
    state = fromAddress();
    if (typed && !state.q) state.q = typed;
    grid.classList.remove('first');
    grid.setAttribute('role', 'grid');
    grid.setAttribute('aria-label', 'Symbols');
    await show(true);
    root.dataset.ready = '';
  }
  begin();
}
