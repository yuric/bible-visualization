/* What the two library checks share: the texts, the layout and an index as the page makes them, and a second count of every word that uses none of the page's code.
   Used by library-recount.mjs and library-index.mjs [SOURCE_DIR DATA_DIR] */
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import crypto from 'node:crypto'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'); export const [, , SOURCE = path.join(root, 'src'), DATA = path.join(root, 'data')] = process.argv;
const read = f => fs.readFileSync(path.join(DATA, f)), gunzip = f => zlib.gunzipSync(read(f)), code = (f, name) => new Function(fs.readFileSync(path.join(SOURCE, f), 'utf8') + `;return ${name}`)();

// ---------- checks
let done = 0, failed = 0; const show = x => JSON.stringify(x) ?? String(x);
export const ok = (name, good, detail = '') => { done++; if (!good && ++failed < 60) console.log(`FAILED  ${name}${detail ? `: ${typeof detail === 'function' ? detail() : detail}` : ''}`); return good; };
export const same = (name, got, want) => ok(name, show(got) === show(want), () => `got ${show(got)?.slice(0, 400)}, expected ${show(want)?.slice(0, 400)}`);
export const finish = text => { console.log(`${(done - failed).toLocaleString('en-US')} of ${done.toLocaleString('en-US')} checks passed. ${text}`); process.exit(failed ? 1 : 0); };

// ---------- the data
export const INFO = JSON.parse(read('data.json')), LIB = JSON.parse(read('library/index.json')), TEXT = gunzip('text.gz').toString().split('\n'), WORDS = JSON.parse(gunzip('words.gz')), MORE = JSON.parse(gunzip('library/' + LIB.words.file)), ORIG = new Uint8Array(gunzip('orig.gz')), N = TEXT.length;
export const VOLS = LIB.vols.map(v => JSON.parse(gunzip(`library/${v.file}`))), stamp = f => { const b = read(`library/${f}`); return [b.length, crypto.createHash('sha256').update(b).digest('hex')]; };
const x = new Uint8Array(gunzip('xref.gz')).buffer, nLinks = new DataView(x).getUint32(0, true), from = 4 + (N + 1) * 4;
const X = { off: new Uint32Array(x.slice(4, from)), to: new Uint16Array(x.slice(from, from + nLinks * 2)), votes: new Uint16Array(x.slice(from + nLinks * 2, from + nLinks * 4)) }; X.w = Uint8Array.from(X.votes, v => Math.min(255, Math.round(Math.log2(v + 1) * 25)));
const createLayout = code('library.js', 'createLayout'); export const D = createLayout(INFO, LIB), place = v => `${D.books[D.bookOf[v]].r} ${D.chapOf[v] - D.chapStart[D.bookOf[v]] + 1}:${v - D.verseStart[D.chapOf[v]] + 1}`; D.ref = place;
export const S = D.sources, ALL = S.map((_, s) => s), HERS = ALL.slice(2), textOf = star => star < N ? TEXT[star] : VOLS[D.srcOf[star] - 2].t[star - S[D.srcOf[star]].from];
const createIndex = code('words.js', 'createIndex');
/* an index with her words and volumes, or with the Bible alone */
export const make = (vols = HERS) => { const IX = createIndex(D, TEXT, X, structuredClone(WORDS), ORIG, INFO.foretold, vols.length ? structuredClone(MORE) : undefined); vols.forEach(s => IX.addVolume(s, VOLS[s - 2])); return IX; };

/* the same for a catalogue made up in a test */
export function makeFrom(catalogue, texts) { const D = createLayout(INFO, { vols: catalogue }); D.ref = v => String(v); const IX = createIndex(D, TEXT, X, structuredClone(WORDS), ORIG, INFO.foretold, structuredClone(MORE)); texts.forEach((t, i) => IX.addVolume(i + 2, t)); return { D, IX }; }

// ---------- the word rule, followed literally: spelling -> family for the Bible, and for her books (its spellings - stop + add + new families)
export const FAM = [...WORDS.fam, ...MORE.fam], nBible = WORDS.fam.length, hers = new Map(), bible = new Map(), twice = [];
WORDS.fam.forEach((f, k) => f.f.forEach(s => { bible.set(s, k); hers.set(s, k); })); MORE.stop.forEach(s => hers.delete(s));
const join = (s, k) => { if (hers.has(s) && hers.get(s) !== k) twice.push(s); hers.set(s, k); }; for (const k in MORE.add) MORE.add[k].forEach(s => join(s, +k)); MORE.fam.forEach((f, i) => f.f.forEach(s => join(s, nBible + i)));
export const WORD = /[A-Za-zÀ-ÖØ-öø-ɏ]+(?:[’\-][A-Za-zÀ-ÖØ-öø-ɏ]+)*/g, root1 = s => ['it’s', 'there’s', 'their’s'].includes(s.toLowerCase()) ? s : s.replace(/’s$/, ''), find = (M, raw) => { const s = root1(raw); for (const t of [s, s.toLowerCase(), s[0].toUpperCase() + s.slice(1).toLowerCase()]) if (M.has(t)) return M.get(t); return -1; };
/* every word and part of one text: [start, end, family or -1, as written] */
export function* wordsOf(t, M, over) { let i = 0; for (const m of t.matchAll(WORD)) { let at = m.index; for (const raw of m[0].includes('-') && find(M, m[0]) < 0 ? m[0].split('-') : [m[0]]) { yield [at, at + raw.length, over?.get(i++) ?? find(M, raw), raw]; at += raw.length + 1; } } }
const listed = over => { const M = new Map(); for (let i = 0; i < over.length; i += 3) (M.get(over[i]) || M.set(over[i], new Map()).get(over[i])).set(over[i + 1], over[i + 2]); return M; };
/* FOUND[s][family] = Map star -> times; SPELT[s][family] = its spellings there in lower case; TOKENS(star) */
const OVER = [listed(WORDS.over), ...VOLS.map(v => listed(v.over))]; export const TOKENS = star => star < N ? [...wordsOf(TEXT[star], bible, OVER[0].get(star))] : [...wordsOf(textOf(star), hers, OVER[D.srcOf[star] - 1].get(star - S[D.srcOf[star]].from))];
export const FOUND = S.map(() => []), SPELT = S.map(() => []), COUNT = S.map(() => 0), LOOSE = S.map(() => new Map());
S.forEach((src, s) => { for (let star = src.from; star < src.to; star++) for (const [, , k, raw] of TOKENS(star)) { if (k < 0) { const l = raw.toLowerCase(); LOOSE[s].set(l, (LOOSE[s].get(l) || 0) + 1); continue; } COUNT[s]++; const M = FOUND[s][k] ||= new Map(); M.set(star, (M.get(star) || 0) + 1); (SPELT[s][k] ||= new Set()).add(root1(raw).toLowerCase()); } });
export const sum = L => { let n = 0; for (const x of L) n += x; return n; }, uses = (k, on) => sum(on.map(s => FOUND[s][k] ? sum(FOUND[s][k].values()) : 0)), stars = (k, on) => sum(on.map(s => FOUND[s][k]?.size || 0));
export const plainHead = h => h.replace(/ \(.*/, ''), fmt = n => String(n).replace(/\B(?=(\d{3})+$)/g, ','), flat = s => s?.replace(/\u00a0/g, ' ');
export const names = L => L.length < 2 ? L.join('') : `${L.slice(0, -1).join(', ')} and ${L[L.length - 1]}`;
/* Volumes of the catalogue as a sentence names them: those of one work together, “; ” between them where a name holds a comma. before: names that stand first; with more than `room` names only `few` volumes or works are named, then left(how many volumes are left) */
export function naming(V, { before = [], room = 3, few = room - 1, left = n => `${fmt(n)} more` } = {}) {
  const works = []; for (const v of V) { const m = v.t.match(/^(.*), (volume|vol\.) (\d+)$/i), w = m && works.find(w => w.key === `${m[1]}, ${m[2]}`); if (w) w.nos.push(+m[3]); else works.push({ key: m ? `${m[1]}, ${m[2]}` : '', nos: m ? [+m[3]] : [], t: v.t }); }
  const said = works.map(w => { if (w.nos.length < 2) return w.t; let t = ` ${w.nos.sort((a, b) => a - b).join(' ')} `; for (let a = 0; a < Math.max(...w.nos); a++) for (let z = Math.max(...w.nos); z > a + 1; z--) t = t.replace(` ${Array.from({ length: z - a + 1 }, (_, i) => a + i).join(' ')} `, ` ${a}_to_${z} `); return `${w.key.replace(/(\.?)$/, 's$1')} ${names(t.trim().split(' ')).replace(/_/g, ' ')}`; });
  const L = before.length + works.length > room ? [...before, ...said.slice(0, few), left(V.length - works.slice(0, few).reduce((a, w) => a + Math.max(1, w.nos.length), 0))] : [...before, ...said]; if (L.length === 2 && /, /.test(L[0])) return L.join(/\d$/.test(L[0]) ? ', and ' : '; and '); return L.length > 2 && L.some(x => /, /.test(x)) ? `${L.slice(0, -1).join('; ')}; and ${L.at(-1)}` : names(L);
}
/* the parts of a volume: one without a name, or the booklets it is made of. c to end: its chapters, a to z: its paragraphs, counted from the first of the volume */
export const partsOf = v => { const at = c => sum(v.c.slice(0, c)), L = v.pt?.length && v.pt[0][0] === 0 ? v.pt : [[0, ''], ...v.pt || []]; return L.map(([c, n], i) => { const end = L[i + 1]?.[0] ?? v.c.length; return { n, c, end, a: at(c), z: at(end) }; }); };
/* how many lines of her citations are drawn at most */
export const drawn = on => Math.max(600, 1200 - 10 * Math.round(Math.max(0, on.filter(s => s > 1).length - 7) * 50 / 31));
/* the same numbers every time */
export const random = seed => () => (seed = seed * 16807 % 2147483647) / 2147483647;
