/* Checks which word src/words.js puts first when several have the spelling that was typed, for every spelling with 5 or more uses, and what it does with titles typed wrong and with very long pastes.
   How often a spelling stands for a word is counted here from the texts, exceptions included.   node tests/library-senses.mjs [SOURCE_DIR DATA_DIR] */
import { ok, same, finish, LIB, FAM, TEXT, S, ALL, HERS, TOKENS, make, root1, uses, sum, fmt, flat, random } from './library-data.mjs';
const IX = make(), rnd = random(13), any = L => L[Math.floor(rnd() * L.length)], bare = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/æ/gi, 'ae').replace(/œ/gi, 'oe'), key = s => bare(s).toLowerCase().replace(/-/g, ' '), first = HERS[0], last = HERS[HERS.length - 1];

// ---------- 1. the word a spelling mostly stands for comes first; the family whose headword it is counts with all its uses
/* STANDS[s]: spelling -> Map family -> times, for each source */
const STANDS = S.map(src => { const M = new Map(); for (let v = src.from; v < src.to; v++) for (const [, , k, raw] of TOKENS(v)) { const l = key(root1(raw)), m = M.get(l) || M.set(l, new Map()).get(l); m.set(k, (m.get(k) || 0) + 1); } return M; }), heads = new Map(); FAM.forEach((f, k) => { const h = key(f.h); (heads.get(h) || heads.set(h, []).get(h)).push(k); });
const person = k => / \(person\)$/.test(FAM[k].h); let seen = 0, usual = 0, asHead = 0;
for (const on of [ALL, [0, 1, first], [0, 1, last], HERS, [1]]) {
  IX.use(on); const all = new Set(on.flatMap(s => [...STANDS[s].keys()]));
  for (const l of all) { const n = new Map(); for (const s of on) for (const [k, c] of STANDS[s].get(l) || []) n.set(k, (n.get(k) || 0) + c); const small = n.get(-1) || 0; n.delete(-1); const times = sum(n.values()); if (times < 5) continue;
    const most = Math.max(...n.values()), score = new Map(n); for (const k of heads.get(l) || []) { const u = uses(k, on); if (u) score.set(k, u); } const top = Math.max(...score.values()), best = [...score].filter(x => x[1] === top).map(x => x[0]), show = k => `${FAM[k]?.h} ${n.get(k) || 0} of ${times}`;
    const got = IX.look(l); ok(`“${l}” with ${on}`, best.includes(got), `${show(got)}, expected ${best.map(show)}`); const named = best.filter(person); if (rnd() < .2) { const cap = l[0].toUpperCase() + l.slice(1), who = [...score.keys()].filter(person); ok(`“${cap}”, with a capital: a person first`, who.length ? person(IX.look(cap)) : best.includes(IX.look(cap)), show(IX.look(cap))); }
    if (on !== ALL) continue; seen++; if (n.get(got) === most) usual++; else { asHead++; ok(`“${l}”: only its own headword may stand before the usual word`, key(FAM[got].h) === l && uses(got, on) >= most, show(got)); }
    const r = IX.suggest(l), row = r.out.find(o => o.type === 'word'); if (small > times || FAM[got].p && small || / /.test(l) && r.out[0].type === 'phrase' && r.out[0].n > row?.n) continue; ok(`Enter after “${l}”`, row?.k === got && r.out.slice(0, r.out.indexOf(row)).every(o => o.type === 'book'), JSON.stringify(r).slice(0, 300)); } }
ok('nearly always the usual word', usual > seen * .995, `${usual} of ${seen}`);

// ---------- 2. titles typed with a slip
const slip = (t, two) => { const L = [...t.matchAll(/[a-z]/g)].map(m => m.index).filter(i => i > 0), i = any(L), x = t[i]; return any([t.slice(0, i) + t.slice(i + 1), t.slice(0, i) + x + t.slice(i), t.slice(0, i) + (x === 'e' ? 'a' : 'e') + t.slice(i + 1), ...(two && t[i + 1] && /[a-z]/.test(t[i + 1]) ? [t.slice(0, i) + t[i + 1] + x + t.slice(i + 2)] : [])]); };
const titles = HERS.flatMap(s => { const v = LIB.vols[s - 2], b = S[s].books[0]; return [...Array(12).fill([v.t, s, { type: 'book', b }]), ...Array(6).fill([v.s, s, { type: 'book', b }]), ...v.ct.map((x, c) => [x[1], s, { type: 'chap', b, c: c + 1 }])]; }), letters = t => key(t).replace(/^(?:the|an?) /, '').replace(/[^a-z]/g, '').length; let tried = 0; // from five letters on, a leading “the” not among them
for (const on of [ALL, [0, 1, first]]) { IX.use(on); for (const [t, s, want] of titles) { if (letters(t) < 5 || on !== ALL && rnd() > .3) continue; const q = slip(t.toLowerCase(), letters(t) > 12); if (letters(q) < 5) continue; const r = IX.suggest(q), has = r.out.some(o => JSON.stringify(o) === JSON.stringify(want)); if (!on.includes(s)) { ok(`${q}: not from a book that is off`, !has); continue; } if (!r.msg && !has) continue; /* the slip is a word or phrase of its own */ tried++; ok(`${q}: ${t}`, has || r.out.length >= 4, JSON.stringify(r)); if (r.msg) ok(`${q}: asks`, /Did you mean:$|begin the same way:$|in the title:$/.test(r.msg), r.msg); } }
ok('enough slips tried', tried > 200, tried); IX.use(ALL); for (const s of HERS) { const v = LIB.vols[s - 2], b = S[s].books[0]; if (v.t.length < 12) continue; const q = v.s.toLowerCase().replace(/[aeiou](?=[^aeiou]*$)/, 'y'), no = v.ct.some(x => x[0] === '2') ? '2' : v.ct.find(x => /^\d+$/.test(x[0]))[0], c = v.ct.findIndex(x => x[0] === no), r = IX.suggest(`${q} ${no}`); same(`${q} ${no}: the chapter`, [flat(r.msg), r.out[0]], [`“${q} ${no}” is not in the books you have turned on. Did you mean:`, { type: 'chap', b, c: c + 1 }]); }
const dream = titles.find(([t]) => t === 'An Impressive Dream');
if (dream) {
  const [t, s, want] = dream, isDream = o => o.type === 'chap' && o.b === want.b && o.c === want.c;
  IX.use([0, 1, s]);
  const typo = IX.suggest('ann impressive dream');
  ok('a typo in the printed article still offers the chapter', typo.out.some(isDream) && /Did you mean:$/.test(typo.msg));
  const exact = IX.suggest('an impressive dream');
  ok('the exact chapter title still opens without a correction hint', exact.out.some(isDream) && !exact.msg);
  IX.use([0, 1]);
  ok('the assisted title is not offered from a disabled volume', !IX.suggest('ann impressive dream').out.some(isDream));
}
IX.use([0, 1]); same('with only the Bible on as before', IX.suggest('steps to crist'), { out: [], msg: '“steps to crist” is not in this translation.' });

// ---------- 3. a very long paste
const long = TEXT.slice(0, 400).join(' '), clause = TEXT.flatMap(t => t.split(/[.!?;:…“”‘()]|’(?![a-z])/)).map(x => x.trim()).sort((a, b) => b.length - a.length)[0];
for (const on of [ALL, [0, 1], [first]]) { IX.use(on); for (const text of [long.replace(/[^A-Za-z ]/g, ''), long, 'x'.repeat(20000), 'x '.repeat(9000), '1 '.repeat(9000), ' '.repeat(9000) + 'love', '“'.repeat(9000), 'DA 22.'.repeat(3000)]) for (const n of [601, 3000, 14000]) { const q = text.slice(0, n); let e = ''; const t = performance.now(); try { const r = IX.suggest(q); IX.phrase(q); IX.look(q); if ((r.msg || '').length > 800) e = 'a message of ' + r.msg.length; } catch (x) { e = String(x).slice(0, 80); } ok(`${n} signs of “${q.trim().slice(0, 12)}” with ${on}`, !e && performance.now() - t < 3000, e || 'slow'); }
  if (on.includes(0)) ok('the longest sentence of the Bible is still found whole', IX.phrase(clause)?.verses > 0 && clause.length < 600, clause); }
finish(`${fmt(seen)} spellings of 5 or more uses with everything on: first the word that the spelling mostly stands for in ${fmt(usual)}, its own headword in the other ${asHead}.`);
