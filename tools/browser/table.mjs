/* The measurements beside their limits. */

/* The limits as the file has them: a number above 0, a unit and a reason, each name once. */
export function limits(text) {
  const all = JSON.parse(text), known = new Map();
  if (!Array.isArray(all) || !all.length) throw new Error('limits.json holds no limits');
  for (const {name, limit, unit, why} of all) {
    if (![name, unit, why].every(s => typeof s === 'string' && s.trim()) || !Number.isFinite(limit) || limit <= 0) throw new Error(`limits.json: ${name} needs a limit above 0, a unit and a reason`);
    if (known.has(name)) throw new Error(`limits.json: ${name} stands there twice`);
    known.set(name, {limit, unit});
  }
  return known;
}

/* What was measured, held against the limits: the lines to print, and what is wrong. Neither list may have a name the other lacks. */
export function compare(known, measured) {
  const lines = [], wrong = [];
  for (const [name, value] of measured) {
    if (!known.has(name)) wrong.push(`${name}: has no limit`);
    else if (!Number.isFinite(value) || value < 0) wrong.push(`${name}: ${value} is no measurement`);
    else {
      const {limit, unit} = known.get(name), said = `${name}: ${Math.round(value * 10) / 10} of ${limit} ${unit}`;
      lines.push(`${value > limit ? 'OVER' : 'ok  '} ${said}`);
      if (value > limit) wrong.push(said);
    }
  }
  for (const name of known.keys()) if (!measured.has(name)) wrong.push(`${name}: was not measured`);
  return {lines, wrong};
}
