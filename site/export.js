/* Every form a symbol can be taken in. Nothing is drawn here: a drawing comes from the page or its data, and nothing leaves the browser.
   A drawing: {name, style, mirror, inner: {16: '…', 20: '…'}, c, more, code}. A look: {size, colour, accent, rtl, back}; '' is no choice. */

export const SIZES = [16, 20, 24, 32, 40, 48, 60, 64, 80, 96, 128, 256, 512];
export const drawnAt = size => size % 20 ? 16 : 20;
const ACCENT = '#0078D4', ICON = [16, 20, 24, 32, 40, 48, 64, 256];
const big = word => word[0].toUpperCase() + word.slice(1);

/* The drawing in its colours, turned if it has to be. Its masks are named after all that was chosen, so two different exports never share one:
   a mask in a drawing that is hidden shows nothing, and would empty the other. */
const named = (d, look) => [d.name, d.style, look.size, look.colour?.slice(1), look.accent?.slice(1), look.rtl && d.mirror && 'rtl'].filter(Boolean).join('-');
function inside(d, look, own = named(d, look)) {
  const n = drawnAt(look.size), ids = [...d.inner[n].matchAll(/\bid="([^"]+)"/g)].map(m => m[1]);
  const inner = d.inner[n].replace(/(\bid="|url\(#)([^")]+)/g, (_, open, id) => `${open}${own}-${ids.indexOf(id) + 1}`)
    .replace(/<[^>]*data-layer="accent"[^>]*>/g, part => part.replace(' data-layer="accent"', '').replaceAll('currentColor', look.accent || ACCENT))
    .replaceAll('currentColor', look.colour || 'currentColor');
  return look.rtl && d.mirror ? `<g transform="matrix(-1 0 0 1 ${n} 0)">${inner}</g>` : inner;
}
const open = (d, look, more) => `<svg ${more}viewBox="0 0 ${drawnAt(look.size)} ${drawnAt(look.size)}" width="${look.size}" height="${look.size}"`;
export const svg = (d, look) => `${open(d, look, 'xmlns="http://www.w3.org/2000/svg" ')}>${inside(d, look)}</svg>`;
const html = (d, look, own) => `${open(d, look, '')} aria-hidden="true">${inside(d, look, own)}</svg>`;
const address = (d, look) => 'data:image/svg+xml,' + svg(d, look).replaceAll('"', "'").replace(/[%#<>]/g, encodeURIComponent);
const jsx = text => text.replace(/ stroke-(width|linecap|linejoin)=/g, (_, what) => ` stroke${big(what)}=`);

const c = (d, look) => {
  const n = drawnAt(look.size), argb = (colour, without) => '0xFF' + (colour || without).slice(1).toUpperCase();
  return `#include "icon.h"\n${d.more ? '#include "icon_more_data.h"\n' : ''}
/* ${d.name}, ${look.size} pixels, from its ${n} pixel drawing. False when memory ran out. */
bool draw_${d.c.slice(8).toLowerCase()}(im_surface *surface, im_allocator alloc, im_fixed left, im_fixed top)
{
${d.more ? '    im_icon_add_more(); /* this symbol is of the second part; once is enough */\n' : ''}    im_rect bounds = { left, top, left + ${look.size} * IM_ONE, top + ${look.size} * IM_ONE };
    return im_icon_draw_grid(surface, alloc, ${d.c},
                             IM_ICON_${d.style.toUpperCase()}, IM_ICON_GRID_${n}, bounds,
                             ${argb(look.colour, '#000000')}, ${argb(look.accent, ACCENT)}, ${!!look.rtl});
}
`;
};
const slug = d => 'icon-' + d.name.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase();
/* The style stands after "Icon": there is a symbol MobSnoozeFilled beside MobSnooze in Filled. */
const component = d => big(d.name) + 'Icon' + (d.style === 'regular' ? '' : big(d.style));
/* A component is used many times on a page, so each use names its masks itself: `write` puts the name into an attribute. */
const masked = (d, look, write) => html(d, look, '@').replace(/([\w-]+)="(url\(#)?@-(\d+)\)?"/g, (_, key, url, n) => write(key, url ? ['url(#', `-${n})`] : ['', `-${n}`]));
const uses = d => d.inner[16].includes(' id=') || d.inner[20].includes(' id=');

/* What is offered: its name, the end of its file, and what it is made of. `needs` leaves out what a symbol cannot give. */
export const KINDS = {
  svg: {group: 'Picture', label: 'SVG', end: 'svg', text: svg},
  raw: {group: 'Picture', label: 'SVG as drawn', end: 'svg', sizes: [16, 20], plain: true},
  png: {group: 'Picture', label: 'PNG', end: 'png'},
  ico: {group: 'Picture', label: 'Windows icon (ICO)', end: 'ico', sizes: [], save: true},
  html: {group: 'Code', label: 'HTML', end: 'html', text: html},
  data: {group: 'Code', label: 'Data address', end: 'txt', text: address},
  react: {group: 'Code', label: 'React', end: 'jsx', text: (d, look) => `${uses(d) ? "import {useId} from 'react';\n\n" : ''}export function ${component(d)}(props) {\n${uses(d) ? '  const id = useId();\n' : ''}  return (\n    ${jsx(masked(d, look, (key, [a, b]) => `${key}={\`${a}\${id}${b}\`}`)).replace('>', ' {...props}>')}\n  );\n}\n`},
  vue: {group: 'Code', label: 'Vue', end: 'vue', text: (d, look) => `${uses(d) ? "<script setup>\nimport {useId} from 'vue';\n\nconst id = useId();\n</script>\n\n" : ''}<template>\n  ${masked(d, look, (key, [a, b]) => `:${key}="\`${a}\${id}${b}\`"`)}\n</template>\n`},
  svelte: {group: 'Code', label: 'Svelte', end: 'svelte', text: (d, look) => `<script>\n  let props = $props();${uses(d) ? '\n  const id = $props.id();' : ''}\n</script>\n\n${masked(d, look, (key, [a, b]) => `${key}="${a}{id}${b}"`).replace('>', ' {...props}>')}\n`},
  c: {group: 'Code', label: 'C, Impossible UI', end: 'c', text: c, needs: 'c', wide: true},
  character: {group: 'Iodine font', label: 'Character', end: 'txt', text: d => String.fromCodePoint(parseInt(d.code, 16)), needs: 'code', sizes: []},
  css: {group: 'Iodine font', label: 'CSS', end: 'css', needs: 'code', wide: true, text: (d, look) => `@font-face {\n  font-family: Iodine;\n  src: url("Iodine-Regular.woff2") format("woff2");\n}\n.${slug(d)}::before {\n  content: "\\${d.code}";\n  font: ${look.size}px/1 Iodine;${look.colour ? `\n  color: ${look.colour};` : ''}\n}\n`},
  xaml: {group: 'Iodine font', label: 'XAML', end: 'xaml', needs: 'code', text: (d, look) => `<FontIcon Glyph="&#x${d.code};" FontFamily="ms-appx:///Assets/Iodine-Regular.ttf#Iodine" FontSize="${look.size}"${look.colour ? ` Foreground="${look.colour.toUpperCase()}"` : ''}/>`},
  win32: {group: 'Iodine font', label: 'Win32', end: 'c', needs: 'code', wide: true, text: (d, look) => `/* Iodine-Regular.ttf is installed, or added with AddFontResourceExW. */
HFONT font = CreateFontW(-${look.size}, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET,
                         OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Iodine");
HGDIOBJ old = SelectObject(dc, font);
TextOutW(dc, x, y, L"\\x${d.code}", 1);
SelectObject(dc, old);
DeleteObject(font);
`},
};
export const file = (d, kind, look) => {
  const {end, sizes} = KINDS[kind], style = d.style === 'regular' ? '' : '-' + d.style;
  if (kind === 'raw') return `${d.name}${style}${look.size === 20 ? '.20' : ''}.svg`;
  if (kind === 'react' || kind === 'vue' || kind === 'svelte') return `${component(d)}.${end}`;
  return `${d.name}${style}${sizes ? '' : '-' + look.size}.${end}`;
};

/* Pictures: the browser draws the SVG at its size, once. */
async function canvas(d, look) {
  const image = new Image(), made = document.createElement('canvas');
  image.src = 'data:image/svg+xml,' + encodeURIComponent(svg(d, look));
  await image.decode();
  made.width = made.height = look.size;
  const on = made.getContext('2d', {willReadFrequently: true});
  if (look.back) { on.fillStyle = look.back; on.fillRect(0, 0, look.size, look.size); }
  on.drawImage(image, 0, 0, look.size, look.size);
  return made;
}
export async function png(d, look) {
  const made = await canvas(d, look), blob = await new Promise(done => made.toBlob(done, 'image/png'));
  if (!blob) throw new Error('no picture');
  return blob;
}
/* A Windows icon: a bitmap for each size, and a PNG for 256, as Windows itself has them. */
export async function ico(d, look) {
  const frames = [];
  for (const size of ICON) {
    if (size === 256) { frames.push(new Uint8Array(await (await png(d, {...look, size})).arrayBuffer())); continue; }
    const {data} = (await canvas(d, {...look, size})).getContext('2d').getImageData(0, 0, size, size), line = Math.ceil(size / 32) * 4;
    const bytes = new Uint8Array(40 + size * size * 4 + line * size), head = new DataView(bytes.buffer);
    [[0, 40], [4, size], [8, size * 2], [20, size * size * 4 + line * size]].forEach(([at, v]) => head.setUint32(at, v, true));
    head.setUint16(12, 1, true); head.setUint16(14, 32, true);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { /* from the last line up, blue first; the mask says what is clear */
      const from = (y * size + x) * 4, up = size - 1 - y, to = 40 + (up * size + x) * 4;
      bytes[to] = data[from + 2]; bytes[to + 1] = data[from + 1]; bytes[to + 2] = data[from]; bytes[to + 3] = data[from + 3];
      if (!data[from + 3]) bytes[40 + size * size * 4 + up * line + (x >> 3)] |= 128 >> (x & 7);
    }
    frames.push(bytes);
  }
  const head = new DataView(new ArrayBuffer(6 + 16 * frames.length));
  head.setUint16(2, 1, true); head.setUint16(4, frames.length, true);
  let at = head.byteLength;
  frames.forEach((bytes, i) => {
    const row = 6 + 16 * i;
    head.setUint8(row, ICON[i] % 256); head.setUint8(row + 1, ICON[i] % 256);
    head.setUint16(row + 4, 1, true); head.setUint16(row + 6, 32, true);
    head.setUint32(row + 8, bytes.length, true); head.setUint32(row + 12, at, true);
    at += bytes.length;
  });
  return new Blob([head, ...frames], {type: 'image/x-icon'});
}

/* A ZIP of files as they are; nothing is packed, for a drawing is small. */
const table = Uint32Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? n >>> 1 ^ 0xEDB88320 : n >>> 1; return n; });
export function zip(files) {
  const parts = [], list = [], text = new TextEncoder();
  let at = 0;
  for (const [path, content] of files) {
    const name = text.encode(path), data = text.encode(content);
    let sum = -1;
    for (const byte of data) sum = sum >>> 8 ^ table[(sum ^ byte) & 255];
    const row = new DataView(new ArrayBuffer(46));
    /* version 2.0, names in UTF-8, stored, 1 January 1980 */
    [[0, 0x02014b50], [16, ~sum >>> 0], [20, data.length], [24, data.length], [42, at]].forEach(([o, v]) => row.setUint32(o, v, true));
    [[4, 20], [6, 20], [8, 0x800], [14, 33], [28, name.length]].forEach(([o, v]) => row.setUint16(o, v, true));
    const head = new Uint8Array(30);
    new DataView(head.buffer).setUint32(0, 0x04034b50, true);
    head.set(new Uint8Array(row.buffer, 6, 24), 4);
    parts.push(head, name, data);
    list.push(new Uint8Array(row.buffer), name);
    at += 30 + name.length + data.length;
  }
  const size = list.reduce((sum, p) => sum + p.length, 0), end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
  end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Blob([...parts, ...list, end], {type: 'application/zip'});
}

/* Many symbols: `all` holds drawings with `about`, what the data says of the symbol. */
const drawn = (inner, n) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n} ${n}" width="${n}" height="${n}">${inner}</svg>\n`;
const SOURCE = 'https://github.com/rizonesoft/ImpossibleSDK';
export const list = (all, commit) => JSON.stringify({source: SOURCE, commit, symbols: all.map(d => ({...d.about, style: d.style, drawings: {16: drawn(d.inner[16], 16), 20: drawn(d.inner[20], 20)}}))}, null, 1) + '\n';
export const sprite = (all, look) => `<svg xmlns="http://www.w3.org/2000/svg">\n${all.map(d => `<symbol id="${d.name}" viewBox="0 0 ${drawnAt(look.size)} ${drawnAt(look.size)}">${inside(d, look, d.name)}</symbol>\n`).join('')}</svg>\n`;
export const pack = (all, commit, licence) => {
  const path = (d, n) => `${d.style}/${d.name}${n === 20 ? '.20' : ''}.svg`;
  return zip([['LICENSE.txt', licence],
    ['symbols.json', JSON.stringify({source: SOURCE, commit, symbols: all.map(d => ({...d.about, style: d.style, files: [path(d, 16), path(d, 20)]}))}, null, 1) + '\n'],
    ...all.flatMap(d => [16, 20].map(n => [path(d, n), drawn(d.inner[n], n)]))]);
};

/* Out of the page. The browser does not tell whether a file reached the disk, so nobody says that it did. */
export function hand(name, content, say) {
  try {
    const blob = content instanceof Blob ? content : new Blob([content], {type: 'text/plain;charset=utf-8'}), link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = name;
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    say(`Handed to the browser: ${name}`);
  } catch { say('The browser did not take the file. Save it once more, or use another browser.', true); }
}
/* Said to the eye and to a screen reader, also when it is the same as before. */
export const teller = place => { let turn; return (text, bad = false) => { place.textContent = ''; clearTimeout(turn); turn = setTimeout(() => { place.textContent = text; place.classList.toggle('bad', bad); if (bad) place.scrollIntoView({block: 'nearest'}); }, 60); }; };
/* Text the clipboard refused stands in a field, selected. */
export async function copyText(text, field, say, what) {
  field.hidden = true;
  try { await navigator.clipboard.writeText(text); say(`Copied: ${what}`); } catch {
    field.hidden = false; field.value = text; field.focus(); field.select(); field.scrollTop = 0;
    say('The browser did not allow copying. The text is selected: copy it with Ctrl+C.', true);
  }
}

/* The controls on one symbol, in the panel and on its page. `ask` gives the look of the moment: {size, colour, accent, rtl}. */
let last = 'svg';
try { last = localStorage.getItem('iodine-as') ?? last; } catch { /* it lasts for this page */ }
export function take(article, ask, tint) {
  const $ = s => article.querySelector(s), box = $('.take'), own = !ask;
  const facts = box.dataset, kinds = Object.entries(KINDS).filter(([, k]) => !k.needs || facts[k.needs]);
  const options = [...new Set(kinds.map(([, k]) => k.group))].map(g => `<optgroup label="${g}">${kinds.filter(([, k]) => k.group === g).map(([v, k]) => `<option value="${v}">${k.label}</option>`).join('')}</optgroup>`).join('');
  const colour = (key, label) => `<label class="opt"><input type="checkbox" name="${key}-on"><span>${label}</span><input type="color" name="${key}" aria-label="${label}, value" value="${key === 'back' ? '#ffffff' : key === 'accent' ? ACCENT.toLowerCase() : '#000000'}"></label>`;
  const form = document.createElement('form');
  form.innerHTML = `<div class="two"><label>As<select name="as">${options}</select></label><label>Size<select name="size"></select></label></div>`
    + `<div class="opts">${own ? colour('colour', 'Colour') + colour('accent', 'Accent colour') : ''}${colour('back', 'Background')}</div>`
    + '<p class="hint"></p><div class="see"></div><textarea class="refused" readonly hidden aria-label="Text to copy"></textarea>'
    + '<div class="do"><button class="btn" type="button" name="copy">Copy</button><button class="btn" type="button" name="save">Save</button></div><p class="told" role="status"></p>';
  box.querySelector('h2').after(form);
  const at = form.elements, told = teller($('.told')), see = $('.see'), refused = $('.refused');
  let chosen = 0, turn = 0;
  at.as.value = kinds.some(([k]) => k === last) ? last : 'svg';

  const read = () => {
    const style = $('.styles input:checked').value, [small, large] = $('.styles input:checked').closest('label').querySelectorAll('svg');
    const inner = s => s.innerHTML.replace(/><\/(path|rect)>/g, '/>');
    return {name: facts.name, style, mirror: facts.mirror === 'yes', inner: {16: inner(small), 20: inner(large)}, c: facts.c, more: facts.more, code: facts.code};
  };
  const look = () => {
    const now = ask?.() ?? {}, pick = key => at[key + '-on']?.checked ? at[key].value : '';
    return {size: +at.size.value, colour: own ? pick('colour') : now.colour, accent: own ? pick('accent') : now.accent, rtl: now.rtl, back: at.as.value === 'png' ? pick('back') : ''};
  };
  /* What is asked for now, whatever is chosen while it is made: always anew from what the page shows. */
  const job = () => {
    const d = read(), l = look(), kind = at.as.value;
    return {kind, turn, said: `${KINDS[kind].label} of ${facts.name}`, name: file(d, kind, l), make: () => made(d, l, kind)};
  };
  const made = async (d, l, kind) => {
    if (kind === 'png') return png(d, l);
    if (kind === 'ico') return ico(d, l);
    if (kind === 'raw') {
      const reply = await fetch(`/svg/${d.style}/${d.name}${l.size === 20 ? '.20' : ''}.svg`);
      if (!reply.ok) throw new Error(reply.status);
      const text = await reply.text(), plain = inner => { const ids = []; return inner.replace(/(\bid="|url\(#)([^")]+)/g, (_, open, id) => { if (!ids.includes(id)) ids.push(id); return open + ids.indexOf(id); }); };
      /* The file has to be the drawing that stands here: the site may have been published anew since. */
      if (plain(text) !== plain(drawn(d.inner[l.size], l.size))) throw new Error('renewed');
      return text;
    }
    return KINDS[kind].text(d, l);
  };
  const show = async () => {
    const mine = ++turn, kind = at.as.value, {sizes = SIZES, plain, save} = KINDS[kind];
    const wanted = chosen || ask?.().size || 20, fit = sizes.includes(wanted) ? wanted : drawnAt(wanted);
    at.size.innerHTML = sizes.map(n => `<option value="${n}"${n === fit ? ' selected' : ''}>${n} px</option>`).join('');
    at.size.closest('label').hidden = !sizes.length;
    at.copy.hidden = !!save;
    refused.hidden = true;
    form.querySelectorAll('.opt').forEach(o => { const back = o.querySelector('[name=back]'); o.hidden = back ? kind !== 'png' : !!plain || kind === 'character' || !!o.querySelector('[name=accent]') && read().style !== 'accent'; o.querySelector('[type=color]').disabled = !o.querySelector('[type=checkbox]').checked; });
    if (own) tint(look());
    const d = read(), l = look(), font = KINDS[kind].group === 'Iodine font', picture = kind === 'png' || kind === 'ico';
    const says = [];
    if (kind === 'ico') says.push(`${ICON.slice(0, -1).join(', ')} and 256 px in one file.`);
    else if (!font && !plain) says.push(l.size % drawnAt(l.size) ? 'The 16 px drawing one and a half times as large, so its lines are not whole pixels.' : `From the ${drawnAt(l.size)} px drawing.`);
    if (plain) says.push('The file of Impossible SDK, unchanged.');
    if (picture && !l.colour) says.push('Black, as no colour is chosen.');
    const hint = $('.hint');
    hint.textContent = says.join(' ');
    if (font) { /* the font has one drawing for each character: Regular */
      const shows = {older: 'an older drawing of this symbol', other: 'another drawing'}[facts.shows] ?? 'the Regular drawing';
      hint.innerHTML = `The font shows ${shows} at ${'U+' + d.code}. <a href="${facts.font}">Get the Iodine font</a>.`;
    }
    try {
      const content = await job().make();
      if (mine !== turn) return;
      if (content instanceof Blob) {
        const shown = new Image();
        shown.alt = `${d.name}, as it will be saved`;
        const address = shown.src = URL.createObjectURL(content);
        shown.onload = shown.onerror = () => URL.revokeObjectURL(address);
        if (kind === 'png') shown.width = shown.height = Math.min(l.size, 128); else shown.width = shown.height = 48;
        see.replaceChildren(shown);
      } else {
        const text = document.createElement('pre');
        text.tabIndex = 0; text.setAttribute('role', 'region'); text.setAttribute('aria-label', KINDS[kind].label);
        text.textContent = content;
        text.className = kind === 'character' ? 'glyph' : KINDS[kind].wide ? 'wide' : '';
        see.replaceChildren(text);
      }
    } catch (e) { if (mine === turn) lost(kind, e); }
  };
  const lost = (kind, e, again) => {
    const other = e.message === 'renewed';
    const button = Object.assign(document.createElement('button'), {type: 'button', className: 'btn', textContent: other ? 'Load the page again' : 'Try again', onclick: () => { if (other) return location.reload(); told(''); show(); again?.click(); }});
    see.replaceChildren(button);
    told(other ? 'The site has a new drawing of this symbol since the page was opened.' : kind === 'raw' ? 'The file could not be loaded.' : 'The picture could not be made.', true);
  };
  /* It did not come. Where something else is chosen by now, its preview stays and the words say what is missing. */
  const missed = (asked, e, again) => asked.turn === turn ? lost(asked.kind, e, again) : told(`Not made: ${asked.said}. Choose it again to try once more.`, true);
  at.copy.onclick = async () => {
    const asked = job();
    if (asked.kind !== 'png') {
      let text;
      try { text = await asked.make(); } catch (e) { return missed(asked, e, at.copy); }
      return copyText(text, refused, told, asked.said);
    }
    /* The picture is made while the clipboard waits: Safari takes it only within the press of the button. */
    let failed;
    try {
      await navigator.clipboard.write([new ClipboardItem({'image/png': asked.make().catch(e => { failed = e; throw e; })})]);
      told(`Copied: ${asked.said}`);
    } catch {
      if (failed) return missed(asked, failed, at.copy);
      told('The browser did not take the picture. Save it instead.', true);
      at.save.focus();
    }
  };
  at.save.onclick = async () => {
    const asked = job();
    let content;
    try { content = await asked.make(); } catch (e) { return missed(asked, e, at.save); }
    hand(asked.name, content, told);
  };
  form.onsubmit = e => e.preventDefault();
  form.onchange = e => {
    if (e.target === at.size) chosen = +at.size.value;
    if (e.target === at.as) { last = at.as.value; try { localStorage.setItem('iodine-as', last); } catch { /* it lasts for this page */ } }
    told('');
    show();
  };
  form.oninput = e => { if (e.target.type === 'color') show(); };
  show();
  return show;
}
