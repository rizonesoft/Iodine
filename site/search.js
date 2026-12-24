/* Search over names, meanings, roles, other names and code points. It knows nothing of the page. */

/* Words of a question that say nothing about the symbol. */
const EMPTY = new Set('a an the of for to is are be that this which who one some any my your me i it its with and or symbol symbols icon icons glyph button thing something'.split(' '));
const plain = text => text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/* "SaveAs2" is save, as, 2; "MobWifi1" is mob, wifi, 1. */
export const split = name => plain(name.replace(/([a-z])([A-Z0-9])|([A-Z]+)(?=[A-Z][a-z])|([0-9])(?=[A-Za-z])/g, (_, a, b, c, d) => (a ? a + ' ' + b : (c ?? d) + ' '))).match(/[a-z0-9]+/g) ?? [];

/* The part that save, saves, saved and saving share. */
export function stem(word) {
  if (/^sett?ings?$/.test(word)) return 'setting'; /* it is not a kind of "set" */
  if (word.length < 4) return word;
  const cut = word.replace(/ies$/, 'y').replace(/(?<=[a-z]{3})(ings?|ed|es|s|e)$/, '');
  if (cut === word || cut.length < 3) return word;
  return cut.length > 3 ? cut.replace(/([bcdfgkmnprt])\1$/, '$1') : cut;
}

/* Letters to change, add, drop or swap; more than `most` is as good as endless. */
let two = new Uint8Array(64), one = new Uint8Array(64), now = new Uint8Array(64);
export function distance(a, b, most) {
  if (Math.abs(a.length - b.length) > most || b.length > 60 || a.length > 60) return most + 1;
  for (let j = 0; j <= b.length; j++) one[j] = j;
  for (let i = 1; i <= a.length; i++) {
    let least = now[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const same = a.charCodeAt(i - 1) === b.charCodeAt(j - 1);
      let cost = Math.min(one[j] + 1, now[j - 1] + 1, one[j - 1] + (same ? 0 : 1));
      if (i > 1 && j > 1 && a.charCodeAt(i - 1) === b.charCodeAt(j - 2) && a.charCodeAt(i - 2) === b.charCodeAt(j - 1)) cost = Math.min(cost, two[j - 2] + 1);
      now[j] = cost;
      if (cost < least) least = cost;
    }
    if (least > most) return most + 1;
    [two, one, now] = [one, now, two];
  }
  return one[b.length];
}

/* symbols: [{name, meaning, role, fluent: [], codes: ['E74E'], other: []}]; words: {bell: ['notification']}, where a
   key of several words, 'throw away', is a way to say its first word. */
export function prepare(symbols, words = {}) {
  const book = new Map(), codes = new Map(), length = [], called = [];
  symbols.forEach((s, at) => {
    const mine = new Map(), put = (word, weight) => { if ((mine.get(word) ?? 0) < weight) mine.set(word, weight); };
    const own = split(s.name);
    length.push(own.length);
    called.push(new Set([...s.fluent, ...s.other].map(n => split(n).join(''))));
    put(plain(s.name), 14);
    put(stem(plain(s.name)), 14);
    own.forEach(w => put(stem(w), 10));
    for (const name of [...s.fluent, ...s.other]) {
      put(split(name).join(''), 9);
      split(name).forEach(w => put(stem(w), 7));
    }
    /* What stands first in a meaning is what the symbol is; the rest explains the drawing. */
    split(s.meaning).forEach((w, i) => { if (!EMPTY.has(w)) put(stem(w), i < 6 ? 6 : 3); });
    put(stem(s.role), 2);
    for (const [word, weight] of mine) book.has(word) ? book.get(word).push([at, weight]) : book.set(word, [[at, weight]]);
    s.codes.forEach(c => codes.set(c, at));
  });
  const several = Object.entries(words).filter(([w]) => w.includes(' ')).map(([w, [first]]) => [w.split(' '), first.split(' ')]);
  const also = new Map(Object.entries(words).filter(([w]) => !w.includes(' ')).map(([w, others]) => [stem(plain(w)), others.map(o => stem(plain(o)))]));
  return {book, codes, also, several, length, called, name: symbols.map(s => plain(s.name))};
}

function matches(index, token) {
  const found = new Map();
  const take = (word, share) => { for (const [at, weight] of index.book.get(word)) if ((found.get(at) ?? 0) < weight * share) found.set(at, weight * share); };
  const look = (word, share) => {
    for (const known of index.book.keys()) {
      if (known === word) take(known, share);
      else if (known.startsWith(word)) take(known, share * (word.length > 2 ? .6 : .4));
      else if (word.length > 2 && known.includes(word)) take(known, share * .4);
    }
  };
  const root = stem(token);
  if (root !== token && index.book.has(token)) take(token, 1);
  look(root, 1);
  for (const other of index.also.get(root) ?? []) if (index.book.has(other)) take(other, .85);
  if (found.size || token.length < 4) return found;
  /* Nothing is spelled like this: the nearest words, those with the fewest slips alone. */
  const most = token.length > 7 ? 2 : 1;
  let best = most, near = [];
  for (const known of [...index.book.keys(), ...index.also.keys()]) {
    const d = Math.min(distance(root, known, best), distance(token, known, best));
    if (d < best) [best, near] = [d, []];
    if (d === best) near.push(known);
  }
  for (const known of near) {
    if (index.book.has(known)) take(known, .6);
    for (const other of index.also.get(known) ?? []) if (index.book.has(other)) take(other, .5);
  }
  return found;
}

/* The places of the symbols that answer a question, the best first. */
export function find(index, question) {
  const text = question.trim();
  const code = /^(?:u\+|0x|\\u|\\|&#x)?([0-9a-f]{4,6});?$/i.exec(text)?.[1].toUpperCase()
    ?? ([...text].length === 1 && text.codePointAt(0) > 0xdfff ? text.codePointAt(0).toString(16).toUpperCase() : undefined);
  if (index.codes.has(code)) return [index.codes.get(code)];
  let tokens = split(text);
  for (const [way, words] of index.several)
    for (let i = 0; i <= tokens.length - way.length; i++) if (way.every((w, k) => tokens[i + k] === w)) tokens.splice(i, way.length, ...words);
  /* "look for the settings": what is looked for counts, the looking does not. */
  for (let i = tokens.length - 2; i >= 0; i--)
    if (/^look(ing)?$/.test(tokens[i]) && tokens[i + 1] === 'for' && tokens.slice(i + 2).some(t => !EMPTY.has(t))) tokens.splice(i, 2);
  if (tokens.some(t => !EMPTY.has(t))) tokens = tokens.filter(t => !EMPTY.has(t));
  const whole = tokens.join(''), said = split(text).join('');   /* "AddTo" is a name, though "to" says nothing */
  const hits = new Map();
  for (const token of new Set(tokens))
    for (const [at, score] of matches(index, token)) {
      const hit = hits.get(at) ?? [0, 0];
      hits.set(at, [hit[0] + 1, hit[1] + score]);
    }
  const most = Math.max(0, ...[...hits.values()].map(h => h[0]));
  return [...hits].filter(([at, h]) => h[0] === most)
    .map(([at, h]) => [at, h[1] + (index.name[at] === said ? 60 : index.name[at] === whole ? 30 : index.called[at].has(whole) ? 20 : 0) - index.length[at] * .5]).sort((a, b) => b[1] - a[1] || a[0] - b[0]).map(([at]) => at);
}
