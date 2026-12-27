/* Counts every word again from the text, by the rules in tools/index/README.md and without the page's own code,
   and compares each family and each original word behind it.   node tests/recount.mjs [DATA_DIR] */
import fs from 'node:fs'; import z from 'node:zlib'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const dir = process.argv[2] || path.join(path.dirname(fileURLToPath(import.meta.url)), '../data'), gz = f => z.gunzipSync(fs.readFileSync(path.join(dir, f)));
const W = JSON.parse(gz('words.gz')), D = JSON.parse(fs.readFileSync(path.join(dir, 'data.json'))), orig = gz('orig.gz'), text = gz('text.gz').toString().split('\n');
const book = D.books.flatMap((b, i) => Array(b.c.reduce((a, x) => a + x, 0)).fill(i)), forms = new Map(), over = new Map(); let bad = 0, p = 0;
const fail = (...m) => { bad++; if (bad < 40) console.log('FAILED', ...m); };
W.fam.forEach((f, i) => f.f.forEach(x => { if (forms.has(x)) fail('spelling in two families', x); forms.set(x, i); }));
for (let i = 0; i < W.over.length; i += 3) over.set(`${W.over[i]}:${W.over[i + 1]}`, W.over[i + 2]);
const find = raw => { const s = raw.toLowerCase() === 'it’s' ? raw : raw.replace(/’s$/, ''); for (const x of [s, s.toLowerCase(), s[0].toUpperCase() + s.slice(1).toLowerCase()]) if (forms.has(x)) return forms.get(x); return -1; };
const seen = W.fam.map(() => ({ n: 0, verses: new Set(), books: new Set(), ot: 0, g: {} }));
text.forEach((t, v) => { let k = 0;
  for (const [w] of t.matchAll(/[A-Za-z]+(?:[’\-][A-Za-z]+)*/g)) for (const x of w.includes('-') && find(w) < 0 ? w.split('-') : [w]) {
    const key = `${v}:${k++}`, f = over.has(key) ? over.get(key) : find(x); if (f < 0) continue;
    const s = seen[f], o = orig[p++]; s.n++; s.verses.add(v); s.books.add(book[v]); if (v < D.otVerses) s.ot++; s.g[o] = (s.g[o] || 0) + 1; } });
if (p !== orig.length) fail('counted words', p, 'original-word entries', orig.length); if (text.length !== 31102 || book.length !== 31102) fail('verses', text.length);
W.fam.forEach((f, i) => f.g.forEach(([key, n], j) => { if (n !== (seen[i].g[j] || 0) || !W.lex[key]) fail(f.h, key, 'listed', n, 'counted', seen[i].g[j] || 0); }));
const known = { love: [855, 749, 61, 488], Jesus: [1428, 1380, 26, 0], Adam: [22, 20, 9, 13] };
for (const h in known) { const s = seen[W.fam.findIndex(f => f.h === h)], got = [s.n, s.verses.size, s.books.size, s.ot]; if (String(got) !== String(known[h])) fail(h, got, 'expected', known[h]); }
console.log(`${text.length.toLocaleString('en-US')} verses, ${W.fam.length.toLocaleString('en-US')} words, ${p.toLocaleString('en-US')} uses counted, ${bad} mismatches`); process.exitCode = bad ? 1 : 0;
