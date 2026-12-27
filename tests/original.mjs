/* Independent check of heb.gz, grk.gz and original.js: counts everything again straight from the source table.
   usage: node tests/original.mjs      (needs tools/index/sources/bsb_tables.tsv, see tools/index/README.md) */
import fs from 'node:fs'; import z from 'node:zlib'; import { fileURLToPath } from 'node:url'; import path from 'node:path';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), B = ROOT + '/data', INDEX = ROOT + '/tools/index', TABLE = INDEX + '/sources/bsb_tables.tsv';
if (!fs.existsSync(TABLE)) { console.log('Skipped: tools/index/sources/bsb_tables.tsv is not here. See tools/index/README.md for the download.'); process.exit(0); }
const gz = f => z.gunzipSync(fs.readFileSync(`${B}/${f}`)), load = (f, n) => new Function(fs.readFileSync(f, 'utf8') + ';return ' + n)();
let good = 0, bad = 0; const ok = (c, ...m) => { if (c) good++; else { bad++; if (bad <= 60) console.log('  FAIL', ...m); } }, head = s => console.log('\n' + s);

// ---------- the page's data and both indexes
const createIndex = load(ROOT + '/src/words.js', 'createIndex'), createOriginal = load(ROOT + '/src/original.js', 'createOriginal');
const J = JSON.parse(fs.readFileSync(B + '/data.json')), TXT = gz('text.gz').toString().split('\n'), N = TXT.length, books = J.books;
const D = { n: N, ot: J.otVerses, books, bookLen: books.map(b => b.c.reduce((a, x) => a + x, 0)), chapStart: [], verseStart: [], bookOf: new Uint8Array(N), chapOf: new Uint16Array(N) };
{ let v = 0, c = 0; books.forEach((b, i) => { D.chapStart.push(c); b.c.forEach(n => { D.verseStart.push(v); D.bookOf.fill(i, v, v + n); D.chapOf.fill(c, v, v + n); v += n; c++; }); }); D.chapStart.push(c); D.verseStart.push(v); }
D.ref = v => `${books[D.bookOf[v]].r} ${D.chapOf[v] - D.chapStart[D.bookOf[v]] + 1}:${v - D.verseStart[D.chapOf[v]] + 1}`;
const xb = gz('xref.gz'), ab = xb.buffer.slice(xb.byteOffset, xb.byteOffset + xb.byteLength), xn = new DataView(ab).getUint32(0, true), xp = 4 + (N + 1) * 4;
const X = { off: new Uint32Array(ab.slice(4, xp)), to: new Uint16Array(ab.slice(xp, xp + xn * 2)), votes: new Uint16Array(ab.slice(xp + xn * 2, xp + xn * 4)) }; X.w = Uint8Array.from(X.votes, v => Math.min(255, Math.round(Math.log2(v + 1) * 25)));
const EN = createIndex(D, TXT, X, JSON.parse(gz('words.gz')), new Uint8Array(gz('orig.gz')), J.foretold), I = {};
const TIMED = process.env.TIMED; // TIMED=1 also checks speed: only on a computer that is doing nothing else
head('Build time'); for (const c of ['heb', 'grk']) { const b = gz(c + '.gz'); let best = 1e9; for (let i = 0; i < 3; i++) { const t = performance.now(); I[c] = createOriginal(D, X, b, EN, c); best = Math.min(best, performance.now() - t); } console.log(`  ${c} ${best.toFixed(0)} ms, ${I[c].count.toLocaleString('en-US')} words, ${I[c].families.toLocaleString('en-US')} numbers`); ok(!TIMED || best < 150, c, 'builds in', best); }
{ const want = Object.keys(EN), miss = ['code', 'dir', 'fam', 'TXT', 'look', 'word', 'phrase', 'suggest', 'together', 'tokens', 'tongue', 'english', 'name', 'total', 'df', 'byHead', 'byKey', 'count', 'families', 'first', 'n'].filter(k => !(k in I.heb)); ok(!miss.length, 'missing from the index:', miss, want.length); }

// ---------- the source table, read again from the start
const at = new Map(); for (let v = 0; v < N; v++) at.set(D.ref(v), v);
const fixed = new Map(JSON.parse(fs.readFileSync(INDEX + '/corrections.json')).map(([ref, row, was, now]) => [row, { ref, was, now }]));
const HEB = s => s.normalize('NFD').replace(/[^\u05d0-\u05ea\u05b0-\u05bc\u05c1\u05c2\u05c7]/g, '').replace(/\u05ba/g, '\u05b9').replace(/\u05c7/g, '\u05b8').normalize('NFC'), letters = s => s.normalize('NFD').replace(/[^\u05d0-\u05ea\u0391-\u03c9]/g, '').toLowerCase().replace(/ς/g, 'σ');
const src = { heb: new Map(), grk: new Map() }; let v = -1, rows = 0, used = 0;
fs.readFileSync(TABLE, 'utf8').split('\n').slice(1).forEach((l, line) => {
  const f = l.replace(/\r$/, '').split('\t'); if (f.length < 19) return; if (f[12].trim()) v = at.get(f[12].trim()); if (!f[5].trim()) return; rows++;
  const g = f[4] === 'Greek'; let key = f[10].trim() ? 'H' + f[10].trim() : f[11].trim() ? 'G' + f[11].trim() : ''; const c = fixed.get(line); if (c) { used++; ok(c.ref === D.ref(v) && c.was === key, 'correction does not fit its row', line, c, key, D.ref(v)); key = c.now; }
  const m = src[g ? 'grk' : 'heb']; (m.get(v) || m.set(v, []).get(v)).push({ o: +f[g ? 1 : 0], w: f[5].trim(), key, line });
});
head('Source table'); console.log(`  ${rows.toLocaleString('en-US')} words, ${fixed.size} corrected rows`); ok(used === fixed.size, 'corrections used', used, fixed.size);
// rows that are not one word (see SPLIT and MERGE in tools/index/original.py)
// words of one part in the dictionary that some verses print in two, such as Chedorlaomer in Genesis 14:17
const SPLIT = new Set('H350 H3540 H4648 H5018 H6214 H6301 H6598 H6701 H8272 H8310'.split(' '));
const TWO = { 'Mark 3:4': [['αγαθον', 'G18'], ['ποιησαι', 'G4160']], 'John 8:8': [['κατω', 'G2736'], ['κυψας', 'G2955']] };

const PART = +process.env.PART || 0; // PART=1..3: a third of the words found by their own spelling; PART=4: the 1,500 English words; everything else runs in each part
for (const code of process.env.ONLY ? [process.env.ONLY] : ['heb', 'grk']) { // ONLY=heb or ONLY=grk checks one language, so both can run side by side
  const x = I[code], g = code === 'grk', m = src[code]; head(g ? 'Greek' : 'Hebrew'); ok(x.first === (g ? D.ot : 0) && x.n === (g ? N - D.ot : D.ot), 'range', x.first, x.n);
  const sum = new Map(), df = new Map(), has = new Map(), spell = new Map(), lem = new Map(x.fam.map(f => [f.key, f])); let zero = 0, n = 0, blank = 0;
  const b = gz(code + '.gz'), dv = new DataView(b.buffer, b.byteOffset, b.byteLength), up = q => q + 3 & ~3; let p = up(4 + dv.getUint32(0, true)); const tl = dv.getUint32(p, true), text = b.subarray(p + 4, p + 4 + tl).toString().split('\n'); p = up(p + 4 + tl); const ids = [...Array(b.length - p >> 1)].map((_, i) => dv.getUint16(p + 2 * i, true)), lex = JSON.parse(b.subarray(4, 4 + dv.getUint32(0, true))).lex; let c = 0;
  ok(text.length === x.n, 'lines', text.length);
  for (let v = x.first; v < x.first + x.n; v++) {
    let R = (m.get(v) || []).slice().sort((a, b) => a.o - b.o).map(r => ({ ...r })); const ref = D.ref(v), t = x.TXT[v], W = t.match(/[^ ־]+־?/g) || []; ok(t === text[v - x.first], 'text differs', ref);
    if (TWO[ref]) R = R.flatMap(r => r.w.includes('¦') ? TWO[ref].map(([w, key]) => ({ w, key })) : [r]); if (ref === 'Colossians 4:13') { const i = R.findIndex(r => r.w.endsWith('‿')); R[i].w = 'ἱεραπόλει'; R.splice(i + 1, 1); }
    ok(W.length === R.length, 'words of', ref, W.length, R.length); if (!R.length) blank++;
    ok(!/  |^ | $|־ |־$/.test(t) && !/[\u0591-\u05af\u05bd\u05bf\u05c0\u05c3\u200c-\u200f]/.test(t), 'signs left in', ref);
    R.forEach((r, i) => {
      const id = ids[c++], w = W[i], k = id ? lex[id - 1][0] : ''; ok(k === r.key && (id > 0 || !g), 'number of', ref, w, k, r.key); n++; if (!id) zero++;
      const a = letters(w), e = letters(r.w); ok(a === e || !g && e.startsWith(a) && /^[פס]$/.test(e.slice(a.length)), 'letters of', ref, w, r.w);
      if (!g) { const q = HEB(r.w.split('׃')[0]); ok(q.startsWith(HEB(w)), 'vowels of', ref, w, r.w); }
    });
    // every number of the verse, counted again. A name of several parts counts once
    const by = new Map(); for (const r of R) if (r.key) (by.get(r.key) || by.set(r.key, []).get(r.key)).push(letters(r.w));
    for (const [k, L] of by) {
      let q = L.length; const parts = lem.get(k).h.split(/[ ־]/).map(letters), whole = parts.join('');
      if (!g && L.length > 1) { if (parts.length > 1) { const mult = y => parts.filter(z => z === y).length; q = Math.max(1, ...parts.map(y => Math.ceil(L.filter(z => z.endsWith(y)).length / mult(y)))); } else if (SPLIT.has(k)) { const j = L.join(''), hit = j.split(whole).length - 1; if (hit * 2 === L.length && L.every(z => !z.includes(whole))) q = hit; } } else if (g && parts.length > 1 && L.length > 1) q = Math.ceil(L.length / parts.length); if (ref === 'Genesis 10:11' && k === 'H7344') q = 1; // Rehoboth-Ir is one name
      sum.set(k, (sum.get(k) || 0) + q); df.set(k, (df.get(k) || 0) + 1); (has.get(k) || has.set(k, new Map()).get(k)).set(v, q);
    }
    const T = x.tokens(v); ok(T.every(([s, e, k], i) => s < e && e <= t.length && t[e - 1] !== '־' && (!i || s >= T[i - 1][1]) && k >= 0 && k < x.families), 'tokens of', ref);
  }
  ok(n === x.count, 'word count', n, x.count); console.log(`  ${n.toLocaleString('en-US')} words, ${zero.toLocaleString('en-US')} without a number, ${blank} blank verses`);
  ok(sum.size === x.families, 'numbers', sum.size, x.families); let off = 0; x.fam.forEach((f, k) => { const a = sum.get(f.key), d = df.get(f.key); if (a !== x.total[k] || d !== x.df[k]) { off++; ok(false, 'total of', f.key, f.h, x.total[k], x.df[k], 'table', a, d); } else good++; }); console.log(`  totals and verses of ${x.families.toLocaleString('en-US')} numbers against the table: ${off} differ`);
  ok(x.fam.every((f, k) => !k || x.total[k] <= n), 'order');

  // ---------- every word object of the 40, and a sample of all others
  const known = g ? 'G26 G25 G3056 G2424 G5547 G4102 G5485 G4151 G2316 G2962 G5046 G1391 G932 G266 G1343 G1680 G5479 G1515 G2222 G2288 G956b G3877 G2261 G2112b G4218'.split(' ') : 'H157 H2617 H7965 H8451 H7307 H120 H4899 H3068 H430 H1285 H5315 H3820 H6944 H6664 H571 H8034 H1732 H3478 H4941 H1008 H884 H3540 H5804b H3885'.split(' ');
  const line = [], pick = new Set(known.map(k => x.byKey.get(k))); ok(!pick.has(undefined), 'known words', known.filter(k => !x.byKey.has(k))); for (let k = 0; k < x.families; k += 97) pick.add(k); let slow = 0, sumMs = 0;
  for (const k of pick) {
    const f = x.fam[k], H = has.get(f.key), t0 = performance.now(), w = x.word(k), ms = performance.now() - t0; slow = Math.max(slow, ms); sumMs += ms; if (known.includes(f.key)) line.push(`${f.tr} ${w.total}`);
    ok(w.total === sum.get(f.key) && w.verses === H.size && [...H].every(([v, q]) => w.cnt.get(v) === q), 'verses of', f.key); ok([...w.per].reduce((a, y) => a + y, 0) === w.total && w.books === new Set([...H.keys()].map(v => D.bookOf[v])).size, 'books of', f.key); ok(g ? w.ot === 0 && w.nt === w.total : w.nt === 0 && w.ot === w.total, 'Testament', f.key);
    ok(w.orig.reduce((a, o) => a + o.n, 0) === w.total, 'spellings add up', f.key, w.orig); ok(w.orig.length <= 9 && w.orig.slice(0, -1).every((o, i, a) => !i || a[i - 1].n >= o.n), 'spellings in order', f.key);
    const mk = new Map(); for (const L of w.mask.values()) for (const y of L) mk.set(y, (mk.get(y) || 0) + 1); ok(w.orig.every(o => [...o.gs].reduce((a, y) => a + (mk.get(y) || 0), 0) === o.n), 'mask', f.key); ok([...w.cnt].every(([v, q]) => w.spans(v).length === q && w.mask.get(v).length === q), 'spans', f.key);
    // links, the second way: over the list of all links with a set of verses
    let both = 0, any = 0, pair = 0; for (let a = 0; a < N; a++) for (let q = X.off[a]; q < X.off[a + 1]; q++) { const y = H.has(a), zz = H.has(X.to[q]); if (y && zz) both++; if (y || zz) { any++; if (a < D.ot && X.to[q] >= D.ot) pair++; } }
    const either = both < 150, want = either ? any : both, cap = either ? 1500 : 2900; ok(w.either === either && w.full.length === want && w.threads.length === Math.min(cap, want) && w.capped === want > cap, 'links of', f.key, w.full.length, want); ok(w.pairs.length === pair && w.pairBoth === false, 'pairs of', f.key, w.pairs.length, pair); ok(w.full.every((e, i) => !i || w.full[i - 1][3] >= e[3]), 'links in order', f.key);
    ok(w.q === `“${f.h}”` && w.lang === (g ? 'Greek' : f.aram ? 'Aramaic' : 'Hebrew') && w.kin.length === 0 && w.fore.size === 0 && w.num === (/\d$/.test(f.key) ? f.key : '') && w.en.length <= 7 && w.en.every((e, i) => (e[1] === EN.name(e[0]) || f.ph.some(p => p[2].includes(e[0]) && p[0].toLowerCase() === e[1].toLowerCase())) && e[2] > 0 && e[2] <= w.total && (!i || w.en[i - 1][2] >= e[2])), 'fields', f.key); ok(!/whole Bible|in the Bible/.test(w.say) && !/\b1 times|undefined|NaN/.test(w.say + w.threadSay), 'say', f.key, w.say); ok(x.together(w).every((y, i, a) => !x.fam[y[0]].fn && y[0] !== k && (!i || a[i - 1][1] >= y[1])), 'together', f.key); ok(w.sayThreads(w.threads.length, w.full.length) === w.threadSay && /^With this filter, (no verse links|the line shows its one)/.test(w.full.length > 1 ? w.sayThreads(1, 1) : 'With this filter, no verse links'), 'sayThreads', f.key);
  }
  console.log(`  ${pick.size} words in full: slowest ${slow.toFixed(0)} ms, mean ${(sumMs / pick.size).toFixed(1)} ms\n  ${line.join(', ')}`);

  // ---------- phrases, by searching the bare text
  const bareLine = v => ' ' + (x.TXT[v].match(/[^ ־]+/g) || []).map(letters).join(' ') + ' ', all = [...Array(x.n)].map((_, i) => bareLine(x.first + i)), times = q => { const y = ' ' + letters(q.split(/[ ־]+/)[0]) + q.split(/[ ־]+/).slice(1).map(z => ' ' + letters(z)).join('') + ' '; let c = 0; for (const l of all) for (let i = l.indexOf(y); i >= 0; i = l.indexOf(y, i + y.length - 1)) c++; return c; };
  for (const q of g ? ['ἐν ἀρχῇ', 'εν αρχη ην ο λογος', 'βασιλεία τοῦ θεοῦ', 'αγαπητοι', 'κύριος Ἰησοῦς', 'υιος του ανθρωπου'] : ['בראשית ברא אלהים', 'כֹּה אָמַר יְהוָה', 'יהוה אלהים', 'בית אל', 'בני ישראל', 'כי לעולם חסדו']) { const w = x.phrase(q), c = times(q); ok(w && w.total === c && c > 0, 'phrase', q, w && w.total, c); }
  ok(x.phrase(g ? 'λογος λογος λογος' : 'שלום שלום שלום') === null, 'phrase that is not there');

  // ---------- search
  const top = q => { const r = x.suggest(q).out.find(o => o.type === 'word'); return r && x.fam[r.k].key; }, list = q => x.suggest(q).out.filter(o => o.type === 'word').map(o => x.fam[o.k].key), is = (q, k) => ok(top(q) === k, 'search', q, 'gives', top(q), 'not', k);
  const Q = g ? { 'ἀγάπη': 'G26', 'αγαπη': 'G26', 'ΑΓΑΠΗ': 'G26', 'agapē': 'G26', agape: 'G26', G26: 'G26', g26: 'G26', 26: 'G26', logos: 'G3056', 'λόγος': 'G3056', 'λογον': 'G3056', iesous: 'G2424', 'ιησους': 'G2424', christos: 'G5547', pistis: 'G4102', charis: 'G5485', pneuma: 'G4151', theos: 'G2316', kyrios: 'G2962', kurios: 'G2962', hagios: 'G40', agios: 'G40', psyche: 'G5590', doxa: 'G1391', phos: 'G5457', fos: 'G5457', jesus: 'G2424', love: 'G25', faith: 'G4102', G956b: 'G956b', belone: 'G956b', sanctuary: 'G40', descend: 'G2597', sin: 'G266', messiah: 'G5547', 'high priest': 'G749', abba: 'G5', the: 'G3588', 'the lord': 'G2962' }
    : { 'שָׁלוֹם': 'H7965', 'שלום': 'H7965', shalom: 'H7965', 'šālōwm': 'H7965', 'חסד': 'H2617', hesed: 'H2617', chesed: 'H2617', khesed: 'H2617', 'ḥeseḏ': 'H2617', H2617: 'H2617', 2617: 'H2617', ahav: 'H157', torah: 'H8451', ruach: 'H7307', adam: 'H121', sin: 'H2403', sabbath: 'H7676', man: 'H376', messiah: 'H4899', faith: 'H530', savior: 'H3467', sanctify: 'H6942', repent: 'H7725', hallelujah: 'H1984', lovingkindness: 'H2617', 'loving devotion': 'H2617', 'šālôm': 'H7965', melech: 'H4428', H3069: 'H3068', jerusalem: 'H3389', god: 'H430', lord: 'H3068', tov: 'H2896', mashiach: 'H4899', yahweh: 'H3068', yhwh: 'H3068', elohim: 'H430', 'אלהים': 'H430', nefesh: 'H5315', nephesh: 'H5315', tzedek: 'H6664', tsedeq: 'H6664', david: 'H1732', moshe: 'H4872', berit: 'H1285', emet: 'H571', bethel: 'H1008', 'בית אל': 'H1008', 'בית־אל': 'H1008', love: 'H157', peace: 'H7965', king: 'H4428', yerushalayim: 'H3389', shabbat: 'H7676', adonai: 'H136', cohen: 'H3548', bereshit: 'H7225', 'burnt offering': 'H5930', selah: 'H5542' };
  for (const [q, k] of Object.entries(Q)) is(q, k);
  ok(x.suggest('John 3:16').out[0]?.type === 'verse' && D.ref(x.suggest('John 3:16').out[0].v ?? x.suggest('John 3:16').out[0].i ?? 26136) === 'John 3:16', 'reference'); ok(/Greek|Hebrew/.test(x.suggest(g ? 'H157' : 'G26').msg) && !x.suggest(g ? 'H157' : 'G26').out.length, 'number of the other language'); ok(x.suggest('').out.length === 0 && /is not in the/.test(x.suggest('xqzzyx').msg), 'nothing found');
  if (g) ok(['G25', 'G26', 'G5368'].every(k => list('love').includes(k)), 'love lists', list('love')); else ok(['H157', 'H2617', 'H160'].every(k => list('love').includes(k)), 'love lists', list('love'));
  // Grammar families can share a spelling with a lexical family that has original-language alignments.
  const alignedSearches = g ? {
    another: 'G243 G240 G4831', used: 'G5530 G2710 G671 G1838', provided: 'G4160 G4306 G5524',
  } : {
    another: 'H7453 H7468 H4237 H6151 H3907', used: 'H1961 H6213 H5656 H8334 H3947 H5130 H5647 H4100', provided: 'H3557',
  };
  for (const [q, keys] of Object.entries(alignedSearches)) {
    const { out, msg } = x.suggest(q), found = out.filter(o => o.type === 'word' && o.how === 'english').map(o => x.fam[o.k].key);
    ok(!msg && keys.split(' ').every(k => found.includes(k)), 'originals of', q, found, msg);
  }
  for (const q of ["it's", 'it’s']) is(q, g ? 'G846' : 'H1931');
  if (!g) ok(/^No single Hebrew word/.test(x.suggest('and').msg), 'grammar word without a single original');
  // every word is found by its own spelling, its transliteration and its number; an English word or a meaning spelled the same goes first
  const flatTr = s => s.normalize('NFD').toLowerCase().replace(/[^a-z]/g, ''); // typed without its marks, one transliteration can stand for several words
  let lost = []; x.fam.forEach((f, k) => { if (PART && PART !== k % 3 + 1) return; if (x.look(f.key) !== k) lost.push(f.key); const a = x.look(f.h), t = x.look(f.tr); if (a < 0 || letters(x.fam[a].h) !== letters(f.h)) lost.push(f.key + ' ' + f.h); if (t < 0 || (/^[ -~]+$/.test(f.tr) ? flatTr(x.fam[t].tr) !== flatTr(f.tr) : x.fam[t].tr.toLowerCase() !== f.tr.toLowerCase()) && !['english', 'meaning'].includes(x.suggest(f.tr).out.find(o => o.type === 'word').how)) lost.push(f.key + ' ' + f.tr); }); ok(!lost.length, 'not found by its own name:', lost.length, lost.slice(0, 8));

  // ---------- the second round of findings
  const say = q => x.suggest(q).msg || '', sum0 = k => sum.get(k) || 0;
  for (const [k, c] of Object.entries(g ? { G2396: 34, G3757: 24, G687: 3, G4412: 61 } : { H3068: 6828, H3069: 0, H8565: 13, H8577: 15, H6211: 7, H6211b: 5, H2009: 1059, H2005: 100, H2941: 0, H2890: 0 })) ok(sum0(k) === c, 'count of', k, sum0(k), c);
  if (!g) { let n = 0; for (let v = 0; v < x.n; v++) for (const r of m.get(v) || []) { const a = letters(r.w.split('׃')[0]); if (r.key === 'H376' && a.includes('אנש')) n++; if (r.key === 'H2005' && /^ו?הנ./.test(a)) n++; } ok(!n, 'plural of man, or behold with a suffix, under another number', n); }
  if (!g) { const w = x.word(x.byKey.get('H3068')); ok(w.orig.some(o => o.name === 'יְהוִה' && o.n > 200), 'the vowels of Elohim stay a spelling of their own', w.orig.map(o => o.name + ' ' + o.n)); }
  { const w = x.word(x.byKey.get(g ? 'G2112b' : 'H6211b')); ok(w.num === '', 'num'); ok(x.fam.every(f => /\d$/.test(f.key) ? f.num === f.key : f.num === ''), 'num of all'); }
  if (g) { const j = EN.look('Jesus'); ok(!x.word(x.byKey.get('G907')).en.some(e => e[0] === j), 'no supplied Jesus on baptizō'); } else { const w = x.word(x.byKey.get('H2617')); ok(w.en[0][1] === 'Loving devotion' && w.en[0][2] > 180 && !w.twice, 'loving devotion', w.en, w.twice); ok(x.word(x.byKey.get('H853')).main === null && x.word(x.byKey.get('H3068')).main === EN.byHead.get('lord'), 'main English word'); }
  for (const f of x.fam) { const w = x.english(x.byKey.get(f.key)); ok(w.twice === (w.en.reduce((a, e) => a + e[2], 0) > x.total[x.byKey.get(f.key)]) && (w.main === null || f.en[0][0] === w.main), 'english of', f.key); }
  ok(say('John 3:99') === 'John 3 has 36 verses.' && /has 50 chapters/.test(say('Genesis 60')) && x.suggest('John 3:99').out.length === 1, 'a verse that does not exist', say('John 3:99'));
  ok(!x.suggest('zzzz').out.length && /is not in the/.test(say('zzzz')), 'zzzz'); ok(/English phrases are searched in the English text/.test(say('kingdom of heaven')) && x.suggest('kingdom of heaven').out.length > 1, 'phrase'); ok(g || /not in the English Old Testament/.test(say('jesus')) && !x.suggest('jesus').out.length, 'jesus in Hebrew');
  { const T = new Map(); for (let v = x.first; v < x.first + x.n; v++) { const y = x.tongue(v); T.set(y, (T.get(y) || 0) + 1); } ok(g ? T.size === 1 && T.get('Greek') === x.n : T.get('Aramaic') === 267 && T.get('part') === 1 && x.tongue(at.get('Daniel 2:4')) === 'part' && x.tongue(at.get('Jeremiah 10:11')) === 'Aramaic', 'language of a verse', [...T]); ok(x.tongue(g ? 0 : N - 1) === '', 'language outside'); }
  if (!g) { const R = x.suggest('king').out; ok(R.some(o => o.lang === 'Aramaic') && R[0].lang === 'Hebrew', 'the Aramaic twin says so'); const w = x.word(x.byKey.get('H7965')); ok(w.orig.every((o, i) => w.orig.findIndex(p => p.name.replace(/^(.[\u05b0-\u05bb]?)\u05bc/, '$1') === o.name.replace(/^(.[\u05b0-\u05bb]?)\u05bc/, '$1')) === i), 'dagesh in the first letter'); }
  ok(x.fam.every(f => !/['"]/.test(f.m)), 'curly signs in meanings', x.fam.filter(f => /['"]/.test(f.m)).slice(0, 5).map(f => f.key + ' ' + f.m));
  // the 1,500 most used English words of this Testament: none is “not in” it, and the first word is one that becomes it or means it
  if (!PART || PART === 4) { const c = new Map(); for (let v = x.first; v < x.first + x.n; v++) for (const t of EN.tokens(v)) c.set(t[2], (c.get(t[2]) || 0) + 1); let not = 0, wrong = [], label = []; const plainOf = i => EN.name(i).replace(/ \(.*/, '');
    for (const [i] of [...c].sort((a, b) => b[1] - a[1]).slice(0, 1500)) { const q = plainOf(i), r = x.suggest(q), o = r.out.find(o => o.type === 'word'); if (/is not in/.test(r.msg || '')) { not++; continue; } if (/^No single/.test(r.msg || '')) continue;
      if (!o || o.how === 'sound' && o.n < 200 || !['english', 'meaning', 'sound'].includes(o.how)) wrong.push(q); for (const o of r.out) { const y = /^“(.*)” in English$/.exec(o.note || ''); if (y && !x.fam[o.k].en.some(e => plainOf(e[0]) === y[1]) && !x.fam[o.k].ph.some(p => p[0] === y[1])) label.push(q + ' ' + x.fam[o.k].tr); if (o.how === 'sound' && o.via) label.push(q + ' by sound'); } }
    ok(!not, '“not in” said of words that are there', not); ok(!wrong.length, 'first word neither becomes nor means it', wrong); ok(!label.length, 'false “in English”', label.length, label.slice(0, 6)); console.log(`  search: 1,500 English words, ${wrong.length} wrong, ${label.length} false labels`); }
  ok(x.fam.every(f => !f.p || f.tr.split(/[ -]/).every(y => /^[ʾʿ]?\p{Lu}/u.test(y))), 'names start with a capital', x.fam.filter(f => f.p && !f.tr.split(/[ -]/).every(y => /^[ʾʿ]?\p{Lu}/u.test(y))).slice(0, 5).map(f => f.tr)); ok(x.fam.every(f => f.h && f.tr && f.m), 'word, transliteration and meaning', x.fam.filter(f => !f.h || !f.tr || !f.m).length);
  for (const [c, k] of Object.entries(x.open)) ok(x.byKey.has(k), 'open', c, k);
}
console.log(`\n${good.toLocaleString('en-US')} checks passed, ${bad} failed`); process.exitCode = bad ? 1 : 0;
