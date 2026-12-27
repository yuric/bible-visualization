/* Word index: finds every word of the text, groups it into its family, and answers every count on the page.
   createIndex(D, TXT, X, W, orig, foretold, LIBW) -> { fam, look, word, phrase, suggest, together, part, heading, titles, ... }
   D = book and chapter layout (library.js), TXT = the verses of the Bible, X = verse links, W = { fam, lex, over }, orig = one byte per counted word of the Bible.
   A family has h = headword, f = spellings, fo = spellings that belong to it only in single places listed in `over`.
   Ellen G. White's books: LIBW = the words they add (or later, with setLibraryWords), addVolume(s, volume) counts one of them, use([sources]) says what is on.
   Counting takes a tenth of a second and more on a phone, so `await addVolumeSoon(s, volume, rest)` does it in slices and gives the browser a moment, await rest(), between them; `await warm(rest)` prepares the first answer after a change in the same way.
   part(star) = the booklet that a paragraph stands in, heading(star) = the subheading above it, titles([sources], most) = her volumes by name for a sentence.
   Every answer covers exactly what is on. A place in the texts is a star: a verse (below N) or a paragraph (from N on). Without D.sources there is only the Bible. */
function createIndex(D, TXT, X, W, orig, foretold, LIBW) {
  const { lex } = W, N = TXT.length, STARS = Math.max(N, D.n || 0), SRC = D.sources || [{ n: 'Old Testament', books: [0, 39], from: 0, to: D.ot }, { n: 'New Testament', books: [39, 66], from: D.ot, to: N }], fam = W.fam.slice(), nFam = fam.length;
  /* letters without their accents: a search for Munzer finds Münzer */
  const LIG = { æ: 'ae', Æ: 'Ae', œ: 'oe', Œ: 'Oe', ø: 'o', Ø: 'O', ß: 'ss', ł: 'l', Ł: 'L', đ: 'd', Đ: 'D', ð: 'd', Ð: 'D', þ: 'th', Þ: 'Th', ı: 'i' }, unmark = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, ''), fold = s => /[À-ɏ]/.test(s) ? unmark(s).replace(/[À-ɏ]/g, x => LIG[x] || x) : s;
  const title = s => s[0].toUpperCase() + s.slice(1).toLowerCase(), bare = h => h.replace(/ \(.*/, ''), spaced = s => fold(s.replace(/-/g, ' ').toLowerCase()), letter = c => (c | 32) > 96 && (c | 32) < 123 || c > 191 && c < 592 && c !== 215 && c !== 247;
  /* every spelling has a number: sp = as written, spK = its family, spL = in lower case with a hyphen read as a space; own[k] = the spellings of family k.
     under: spelling in lower case -> the families that have it, whatever is on. It is made when first needed, and again when her words come */
  let under = null; const enlist = (s, k) => { const L = under.get(s); if (!L) under.set(s, [k]); else if (!L.includes(k)) L.push(k); };
  const sp = [], spK = [], spL = [], own = [], form = new Map(), spell = (k, s) => { own[k].push(sp.length); spK.push(k); const l = spaced(s); spL.push(l); if (under) enlist(l, k); return sp.push(s) - 1; };
  fam.forEach((f, k) => { own.push([]); f.f.forEach(s => form.set(s, spell(k, s))); f.fo?.forEach(s => spell(k, s)); }); const nSp = sp.length;
  /* the spelling that one word of a text is counted under, or -1 */
  const stem = raw => /^(it|there|their)’s$/i.test(raw) ? raw : raw.replace(/’s$/i, '');
  const token = (raw, forms) => { const s = stem(raw); return forms.get(s) ?? forms.get(s.toLowerCase()) ?? forms.get(title(s)) ?? -1; };
  /* Reads texts word by word, by the one rule for all of them. `over` lists single exceptions in reading order: text, word, family; `at` = where in that list to begin.
     emit(family, start, end) for each counted word. met: each word as written -> { id, k, n = times counted there, skip = times not counted } */
  function reader(forms, over, emit, at = 0) {
    const met = new Map(), odd = new Map(); let v = 0, i = 0;
    const meet = raw => { let m = met.get(raw); if (!m) { const id = token(raw, forms); met.set(raw, m = { raw, id, k: id < 0 ? -1 : spK[id], n: 0, skip: 0 }); } return m; };
    const count = (raw, s, m) => {
      let k = m.k; while (at < over.length && (over[at] < v || over[at] === v && over[at + 1] < i)) at += 3;
      if (over[at] === v && over[at + 1] === i && over[at + 2] !== k) { k = over[at + 2]; if (k >= fam.length) k = -1; /* her words are not here yet; they are counted again when they come */ if (k >= 0) { const x = `${k} ${raw}`; odd.set(x, (odd.get(x) || 0) + 1); } } else if (k >= 0) m.n++; i++;
      if (k < 0) m.skip++; else emit(k, s, s + raw.length); };
    const read = (t, no) => { v = no; i = 0;
      for (let p = 0, end = t.length; p < end; p++) { if (!letter(t.charCodeAt(p))) continue; const s = p; let hyphen = false;
        for (p++; p < end; p++) { const c = t.charCodeAt(p); if (letter(c)) continue; if ((c === 45 || c === 8217) && letter(t.charCodeAt(p + 1))) { if (c === 45) hyphen = true; } else break; }
        const raw = t.slice(s, p), m = meet(raw); if (!hyphen || m.k >= 0) count(raw, s, m); else { let q = s; for (const part of raw.split('-')) { count(part, q, meet(part)); q += part.length + 1; } } } };
    return { read, met, odd };
  }
  /* How often each spelling of each family stands in a text (65,535 at most). n(m) = how often an entry was counted. A spelling that belongs to a family only in single places is found among its own, or, with `add`, joins them */
  const seenIn = (met, odd, n, add) => { const L = []; met.forEach(m => { if (m.id >= 0 && n(m)) L.push([m.id, n(m)]); }); for (const [x, c] of odd) { const at = x.indexOf(' '), k = +x.slice(0, at), s = stem(x.slice(at + 1)), low = spaced(s); const id = own[k].find(i => spL[i] === low) ?? (add ? spell(k, fam[k].p ? s : s.toLowerCase()) : -1); if (id >= 0) L.push([id, c]); } const S = new Uint16Array(sp.length); for (const [i, c] of L) S[i] = Math.min(65535, S[i] + c); return S; };
  /* the words that are not counted, and how often each stands in the text */
  const smallIn = (met, n) => { const P = new Map(); met.forEach(m => { const c = n(m); if (c) { const s = fold(m.raw.toLowerCase()); P.set(s, (P.get(s) || 0) + c); } }); return P; };
  // ---------- one pass over the Bible: where each counted word stands
  let cap = orig.length || 420000, tF = new Uint16Array(cap), tS = new Uint16Array(cap), tE = new Uint16Array(cap), tV = new Uint32Array(cap), n = 0, v = 0;
  const vOff = new Uint32Array(N + 1), sum = new Uint32Array(nFam), inV = new Uint32Array(nFam), last = new Int32Array(nFam).fill(-1), T = []; // sum, inV: uses and verses of each family; T = the same for each Testament
  const grow = a => { const b = new a.constructor(cap); b.set(a); return b; };
  const bib = reader(form, W.over, (k, s, e) => { if (n === cap) { cap *= 2; tF = grow(tF); tS = grow(tS); tE = grow(tE); tV = grow(tV); }
    tF[n] = k; tS[n] = s; tV[n] = v; tE[n++] = e; sum[k]++; if (last[k] !== v) { last[k] = v; inV[k]++; } });
  const half = () => { T.push({ n, total: sum.slice(), df: inV.slice(), met: [...bib.met.values()].map(m => ({ ...m })), odd: [...bib.odd] }); bib.odd.clear(); }; // the Old Testament alone
  for (; v < N; v++) { if (v === D.ot) half(); vOff[v] = n; bib.read(TXT[v], v); } if (!T.length) half();
  { const [o] = T, was = new Map(o.met.map(m => [m.raw, m])); T.push({ n: n - o.n, total: sum.map((x, k) => x - o.total[k]), df: inV.map((x, k) => x - o.df[k]), met: [...bib.met.values()].map(m => ({ ...m, n: m.n - (was.get(m.raw)?.n || 0), skip: m.skip - (was.get(m.raw)?.skip || 0) })), odd: [...bib.odd] }); }
  const small = smallIn(bib.met, m => m.skip);
  vOff[N] = n; if (orig.length !== n) console.error(`word index: ${n} counted words, ${orig.length} original-word entries`);
  const pOff = new Uint32Array(nFam + 1); for (let i = 0; i < nFam; i++) pOff[i + 1] = pOff[i] + sum[i];
  const pTok = new Uint32Array(n), fill = pOff.slice(); for (let i = 0; i < n; i++) pTok[fill[tF[i]]++] = i;
  // ---------- her books, each counted once
  /* The words they add: families after the Bible's, spellings that join a family of the Bible (add), spellings of the Bible that are no word of that family with her (stop). The Bible itself is always read with its own spellings only */
  /* Search strips punctuation from queries: match printed St. and internal
     en dashes in name keys without changing their display or family. */
  const nameKey = (s, name) => name ? spaced(s).replace(/^st\. (?=[a-z])/, 'st ').replace(/([a-z])\s*–\s*(?=[a-z])/g, '$1 ') : spaced(s);
  let forms = form, rel = {}; const V = new Map(), low = [], byHead = new Map(), lowOf = k => ({ h: nameKey(fam[k].h, fam[k].p), base: nameKey(bare(fam[k].h), fam[k].p), f: own[k].map(i => spL[i]), ids: own[k].slice() });
  const heads = () => { byHead.clear(); fam.forEach((f, i) => { const h = f.h.toLowerCase(); if (!byHead.has(h)) byHead.set(h, i); }); }; fam.forEach((f, k) => low.push(lowOf(k))); heads();
  function setLibraryWords(L) {
    fam.length = low.length = own.length = nFam; for (const a of [sp, spK, spL]) a.length = nSp; own.forEach((o, k) => { own[k] = low[k].ids.slice(); });
    forms = new Map(form); (L.stop || []).forEach(s => forms.delete(s)); for (const k in L.add) for (const s of L.add[k]) forms.set(s, own[k].find(i => sp[i] === s) ?? spell(+k, s));
    L.fam.forEach((f, i) => { const k = nFam + i; fam.push({ ...f, g: [] }); own.push([]); f.f.forEach(s => forms.set(s, spell(k, s))); f.fo?.forEach(s => spell(k, s)); low.push(lowOf(k)); });
    rel = L.rel || {}; heads(); era++; under = null; kindsOf.length = 0; for (const t of T) t.seen = null; const had = [...V.values()]; V.clear(); had.forEach(o => V.set(o.s, atOnce(count(o.s, o.vol)))); apply();
  }
  const wide = (a, b) => b - a > 11; // verses a to b are a long passage: 13 or more. Such a reference says too little about one word or one verse
  /* A second reading of the same letters, for phrases: S has each run of letters, in order, as the number of its spelling in `atoms`, and in the bits above how it joins the one before:
     JOIN = a space, comma, dash, hyphen or quotation mark that a phrase may run across, INNER = an apostrophe inside a word, 0 = a phrase ends here; above them which sign of GLUE it is, and FREE = nothing but one space after a letter, so that a capital there belongs to the word and not to the start of a sentence, and OWNS = an apostrophe right after the word before (“righteousness’ sake”). Paragraphs with digits stand in `dig`, for a number is no run of letters: their runs stand in S after the `main` ones. Where a letter touches a digit (“1st”) or has an accent (rough), and for a phrase with a number, the text itself is searched.
     has, free = the atoms of a source and how often each is FREE there; atomN = how often each stands in all that is loaded, mains = those of the texts without digits, in the order in which they first came */
  const atoms = [], atomLow = [], atomAs = [], atomN = [], atomIn = [], mains = [], atomNo = new Map(), alike = new Map(), JOIN = 1 << 22, INNER = 2 << 22, FIT = JOIN | INNER, NO = JOIN - 1, FREE = 1 << 27, OWNS = 1 << 28, GLUE = [' ', ', ', '; ', ': ', '-', '—', '’ '];
  const GLUES = /’?[,;:)]*[ —][“‘(]*|-/g, glueOf = g => g === '-' ? 4 : g.includes('—') ? 5 : { ',': 1, ';': 2, ':': 3 }[/[,;:]/.exec(g)?.[0]] || (g[0] === '’' ? 6 : 0); // quotation marks and brackets are left out
  const atom = s => { let i = atomNo.get(s); if (i === undefined) { atomNo.set(s, i = atoms.push(s) - 1); const l = fold(s.toLowerCase()); atomLow.push(l); atomAs.push(Math.min(31, (alike.get(l) || alike.set(l, []).get(l)).push(i))); atomN.push(0); atomIn.push(false); } return i; }; // atomAs: which of the spellings that differ only in capitals and accents
  const joint = new Map(), jointOf = g => { let j = joint.get(g); if (j === undefined) joint.set(g, j = /^(?:’?[,;:)]*[ —][“‘(]*|-)$/.test(g) ? JOIN | glueOf(g) << 24 | (g[0] === '’' ? OWNS : 0) : g === '’' ? INNER : 0); return j; };
  /* Counting is work for a tenth of a second and more on a phone. It is therefore written as steps of a millisecond or less: `yield` stands where it may rest, `yield true` where it rests in any case. atOnce does them in one go; inSlices rests whenever 8 ms of work are done, and gives up (null) when still() says that the count is out of date.
     spare = working space that no count is using. A count takes it and gives it back, so that one that begins while another rests has its own */
  const atOnce = steps => { for (;;) { const { done, value } = steps.next(); if (done) return value; } }, spare = [], taken = () => spare.pop() || { F: new Uint32Array(0), C: new Uint16Array(0), S: new Int32Array(0), N: new Uint32Array(0) }, larger = (a, n) => { if (a.length >= n) return a; const b = new a.constructor(Math.ceil(n * 1.4)); b.set(a); return b; };
  const pause = () => new Promise(done => setTimeout(done)); async function inSlices(steps, rest = pause, still = () => true) { for (let t = performance.now(); ;) { const { done, value } = steps.next(); if (done) return value; if (!value && performance.now() - t < 8) continue; await rest(); if (!still()) return null; t = performance.now(); } }
  function* runsIn(texts) {
    const R = taken(), sOff = new Uint32Array(texts.length + 1), dig = [], met = []; let { S, N } = R, a = 0;
    const run = (x, how) => { const i = atomNo.get(x) ?? atom(x); if (i >= N.length) N = larger(N, i + 1); if (!N[i]) { N[i] = 1; met.push(i); } if (how & FREE) N[i]++; atomN[i]++; S[a++] = i | how; return i; };
    for (let p = 0; p < texts.length; p++) { const t = texts[p]; S = larger(S, a + (t.length >> 1) + 1); if (/[\d_]/.test(t)) dig.push(p); else for (let i = 0, end = t.length, was = -1; i < end; i++) { if (!letter(t.charCodeAt(i))) continue; const s = i; while (++i < end && letter(t.charCodeAt(i))); const x = run(t.slice(s, i), was < 0 ? 0 : s === was + 1 && t.charCodeAt(was) === 32 ? JOIN | FREE : jointOf(t.slice(was, s))); if (!atomIn[x]) { atomIn[x] = true; mains.push(x); } was = i; } sOff[p + 1] = a; if (!(p & 7)) yield; }
    const main = a, dOff = new Uint32Array(dig.length + 1).fill(a), rough = new Uint8Array(dig.length), digit = c => c > 47 && c < 58; for (let d = 0; d < dig.length; d++) { const t = texts[dig[d]]; S = larger(S, a + (t.length >> 1) + 1); if (/[A-Za-z][\d_]|[\d_][A-Za-z]|[A-Za-z],\d|[À-ɏ]/.test(t)) rough[d] = 1; for (let i = 0, end = t.length, was = -1; i < end; i++) { if (!letter(t.charCodeAt(i))) continue; const s = i; while (++i < end && letter(t.charCodeAt(i))); const c = s > 1 && t.charCodeAt(s - 1) === 32 ? t.charCodeAt(s - 2) : 0, z = i < end ? t.charCodeAt(i) : 0, g = was < 0 ? '1' : t.slice(was, s); run(t.slice(s, i), (/[\d_]/.test(g) ? 0 : jointOf(g)) | ((letter(c) || digit(c)) && !digit(z) && z !== 215 && z !== 247 ? FREE : 0)); was = i; } dOff[d + 1] = a; if (!(d & 7)) yield; }
    const has = Uint32Array.from(met), free = has.map(i => N[i] - 1); for (const i of met) N[i] = 0; const o = { S: S.slice(0, a), sOff, main, dig, dOff, rough, has, free }; spare.push({ ...R, S, N }); return o;
  }
  function* count(s, vol) {
    const R = taken(); let { F, C } = R;
    const texts = vol.t, P = texts.length, K = fam.length, tot = new Uint32Array(K), first = new Uint32Array(K + 1), last = new Int32Array(K).fill(-1), slot = new Uint32Array(K), fOff = new Uint32Array(P + 1); let p = 0, m = 0, words = 0;
    const { read, met, odd } = reader(forms, vol.over || [], k => { words++; tot[k]++; if (last[k] === p) C[slot[k]]++; else { last[k] = p; first[k + 1]++; F[m] = k; C[m] = 1; slot[k] = m++; } });
    for (; p < P; p++) { const most = m + (texts[p].length >> 1) + 1; F = larger(F, most); C = larger(C, most); read(texts[p], p); fOff[p + 1] = m; if (!(p & 7)) yield; }
    let top = 0; for (let i = 0; i < m; i++) if (C[i] > top) top = C[i]; const fF = (K < 65536 ? Uint16Array : Uint32Array).from(F.subarray(0, m)); yield;
    for (let k = 0; k < K; k++) first[k + 1] += first[k]; const at = first.slice(), pP = new (P < 65536 ? Uint16Array : Uint32Array)(m), pC = new (top < 256 ? Uint8Array : Uint16Array)(m); for (p = 0; p < P; p++) { for (let i = fOff[p]; i < fOff[p + 1]; i++) { const x = at[F[i]]++; pP[x] = p; pC[x] = C[i]; } if (!(p & 255)) yield; } spare.push({ ...R, F, C });
    /* her references: cOff = the first entry of c for each paragraph; refs = five numbers for each: paragraph, first verse, last verse, entry, wide (1 or 0). Verses that follow one another in one label (Isa. 14:13, 14) are one reference */
    let c = vol.c || []; const late = (x, y) => x[0] - y[0] || x[1] - y[1]; if (c.some((x, i) => i && late(c[i - 1], x) > 0)) c = [...c].sort(late);
    const cOff = new Uint32Array(P + 1), L = []; for (let i = 0; i < c.length; i++) { const [p, pos, , , R] = c[i]; cOff[p + 1]++; let z = -1; for (let q = 0; q < R.length; q += 2) { const a = R[q], b = R[q + 1], far = pos < 0 || wide(a, b); if (z >= 0 && !far && !L[z + 4] && a >= L[z + 1] && a <= L[z + 2] + 1 && D.chapOf[a] === D.chapOf[L[z + 2]]) L[z + 2] = Math.max(L[z + 2], b); else { z = L.length; L.push(p, a, b, i, +far); } } if (!(i & 255)) yield; } for (p = 0; p < P; p++) cOff[p + 1] += cOff[p];
    const refs = Int32Array.from(L), runs = yield* runsIn(texts); yield; const small = smallIn(met, m => m.skip); yield true; /* no rest from here on: new spellings and the volume that has them come together */
    return { s, vol, from: SRC[s].from, b: SRC[s].books[0], name: SRC[s].n, texts, words, tot, fOff, fF, pOff: first, pP, pC, ...runs, c, cOff, refs, small, seen: seenIn(met, odd, m => m.n, true) };
  }
  /* the runs of one source; those of the Bible are made before the first volume is counted (alone, the Bible is searched letter by letter) */
  function* bibleRuns(L = [0, 1]) { for (const s of L) if (!T[s].runs) { const texts = TXT.slice(s && D.ot, s ? N : D.ot), runs = yield* runsIn(texts); T[s].runs ||= { texts, from: s && D.ot, ...runs }; } }
  const runsOf = s => { if (s > 1) return V.get(s); if (!T[s].runs) atOnce(bibleRuns([s])); return T[s].runs; };
  function* adding(s, vol) { yield* bibleRuns(); return yield* count(s, vol); }
  /* a volume that comes while it is off changes no count, but a word that was found nowhere may be in it: its sentence is made anew */
  const put = o => { V.set(o.s, o); if (want.includes(o.s)) apply(); else for (const [k, w] of made) if (!w.total) made.delete(k); };
  function addVolume(s, vol) { put(atOnce(adding(s, vol))); }
  /* The same, but counted in slices of about 8 ms, with `await rest()` between them. Until the last step the index answers as if the volume were not there. Volumes are counted one after the other, in the order of the calls. When her words change meanwhile (era), the count begins anew */
  let era = 0, line = Promise.resolve(), queued = 0;
  function addVolumeSoon(s, vol, rest) {
    queued++; const job = line.then(async () => { for (let o = null; ;) { const now = era; o = await inSlices(adding(s, vol), rest, () => now === era); if (o) return put(o); } });
    line = job.catch(() => {}).then(() => { if (!--queued) spare.length = 0; }); return job;
  }
  // ---------- what is on. Everything below answers for these sources only
  let want = [0, 1], on, vols, ot, nt, whole, bible, total, her, dfB, dfH, nOn, pOn, live, cited; // whole: both Testaments; bible: they and nothing else; total = uses, her = those in her books, dfB and dfH = verses and paragraphs with each family; nOn, pOn = verses and paragraphs that are on
  function use(list) { const L = [...new Set(list)].filter(s => SRC[s]).sort((a, b) => a - b); if (String(L) === String(want)) return false; want = L; apply(); return true; }
  function apply() {
    on = want.filter(s => s < 2 || V.has(s)); vols = on.filter(s => s > 1).map(s => V.get(s)); ot = on.includes(0); nt = on.includes(1); whole = ot && nt; bible = whole && !vols.length; nOn = (ot && D.ot) + (nt && N - D.ot); pOn = vols.reduce((a, o) => a + o.texts.length, 0); live = cited = null; made.clear(); kept = 0; alone.clear(); row = { q: '' }; trail = { q: '' };
    const K = fam.length; if (total?.length !== K) [total, her, dfB, dfH] = [0, 0, 0, 0].map(() => new Uint32Array(K)); else for (const a of [total, her, dfB, dfH]) a.fill(0);
    for (const { tot, pOff } of vols) for (let k = 0; k < K; k++) { her[k] += tot[k]; dfH[k] += pOff[k + 1] - pOff[k]; } if (vols.length) total.set(her);
    for (const s of on) if (s < 2) { const { total: t, df } = T[s]; for (let k = 0; k < nFam; k++) { total[k] += t[k]; dfB[k] += df[k]; } }
  }
  const allUnder = s => { if (!under) { under = new Map(); low.forEach((o, k) => { enlist(o.base, k); for (const i of own[k]) enlist(spL[i], k); }); } return under.get(s) || []; };
  /* What can be found now, made when first needed: LOW[k].f = the spellings of family k in lower case (null when none of it is on), sense(s) = the families that have a spelling: first the one it mostly stands for (“elders” is elder and seldom old). A family whose headword it is counts with all its uses, for who types “elder” means the word and not the form. With the Bible alone the most used family is first, small = the words that are not counted */
  function now() {
    if (live) return live; const see = new Uint32Array(sp.length), here = j => see[j] || whole && j < nSp, told = new Map();
    for (const s of on) { const S = seenBy(s); for (let i = 0; i < S.length; i++) see[i] += S[i]; }
    const LOW = fam.map((f, k) => { if (!total[k]) return null; const o = low[k]; if (bible || own[k].length === o.ids.length && o.ids.every(here)) return o; const ids = own[k].filter(here); return { h: o.h, base: o.base, ids, f: ids.map(i => spL[i]) }; });
    const sense = s => { let L = told.get(s); if (L) return L; told.set(s, L = allUnder(s).filter(k => LOW[k] && (LOW[k].base === s || LOW[k].f.includes(s))).sort((a, b) => a - b)); if (L.length > 1) { const n = new Map(L.map(k => [k, bible || low[k].h === s ? total[k] : spelt(k, s)])); L.sort((a, b) => n.get(b) - n.get(a) || total[b] - total[a]); } return L; };
    const plain = whole ? new Map(small) : new Map(); if (!whole) for (const s of on) if (s < 2) smallIn(T[s].met, m => m.skip).forEach((c, x) => plain.set(x, c)); for (const o of vols) o.small.forEach((c, s) => plain.set(s, (plain.get(s) || 0) + c));
    return live = { LOW, sense, plain, see };
  }
  const seenBy = s => s < 2 ? T[s].seen ||= seenIn(T[s].met, T[s].odd, m => m.n) : V.get(s).seen;
  /* how often family k stands here in the spelling s. A volume that was counted while it is off may have brought spellings that `see` does not know: they stand nowhere */
  const spelt = (k, s) => own[k].reduce((a, i) => a + (spL[i] === s && live.see[i] || 0), 0);
  const spelledNow = k => now().LOW[k]?.ids.map(i => sp[i]) || [], volOf = star => star < N ? null : V.get(D.srcOf[star]), textOf = star => star < N ? TXT[star] : volOf(star)?.texts[star - volOf(star).from] ?? '';
  /* What the next question would have to make first, in slices: after a change of what is on, or before the first word */
  function* warming() { do { for (const s of [0, 1]) if (!T[s].seen) { seenBy(s); yield; } allUnder(''); yield; now(); yield; if (vols.length) citing(); yield; } while (!live); }
  const warm = rest => inSlices(warming(), rest);
  /* Where the spellings of a word are counted under another one: [family, times], the most used first. A word with the same headword is another sense and counts whole (“state” beside “state (nation)”), any other only with the shared spelling (“blessing” beside “bless”) */
  const apart = k => { const { sense, LOW } = now(), o = LOW[k] || low[k], M = new Map(); for (const s of new Set([o.base, ...o.f])) for (const j of sense(s)) { if (j === k) continue; if (low[j].base === o.base) { M.set(j, total[j]); continue; } const c = spelt(j, s); if (c) M.set(j, (M.get(j) || 0) + c); } return [...M].sort((a, b) => b[1] - a[1]); };
  /* the spellings a word counts; one that mostly belongs to another word says how many of its uses are meant here */
  const counted = k => (now().LOW[k]?.ids || []).map(i => { const m = spelt(k, spL[i]), all = now().sense(spL[i]).reduce((a, j) => a + spelt(j, spL[i]), 0); return vols.length && m && all > 2 * m ? `${sp[i]} (${fmt(m)} of ${fmt(all)} uses)` : sp[i]; });
  /* counted words of one verse or paragraph: [start, end, family] */
  const tokens = (v, reading = false) => { const L = [], o = volOf(v); if (v < N) for (let i = vOff[v]; i < vOff[v + 1]; i++) L.push([tS[i], tE[i], tF[i]]);
    if (o) { const p = v - o.from, over = o.vol.over || []; let a = 0, b = over.length / 3; while (a < b) { const m = a + b >> 1; if (over[m * 3] < p) a = m + 1; else b = m; } reader(forms, over, (k, s, e) => L.push([s, e, k]), a * 3).read(o.texts[p], p); }
    // Link every part of a name in the reader, retaining a single position for counts.
    const links = reading && o?.vol.joins?.[v - o.from];
    if (!links) return L;
    const anchor = new Map(links.map(([s, , a]) => [s, a])), family = new Map(L.map(([s, , k]) => [s, k]));
    for (const [s, e, a] of links) if (family.has(a)) L.push([s, e, family.get(a)]);
    const spans = []; let last;
    for (const piece of L.sort((a, b) => a[0] - b[0])) {
      const a = anchor.get(piece[0]) ?? piece[0];
      if (a === last) spans[spans.length - 1][1] = piece[1];
      else spans.push(piece);
      last = a;
    }
    return spans;
  };
  const name = k => { const h = fam[k].h; return h[0].toUpperCase() + h.slice(1); };
  /* typed with a capital, a person comes before the ordinary word: Mark, Lot, Ram */
  const person = i => fam[i].h.endsWith(' (person)'), sensesOf = (s, typed) => { const L = now().sense(s); return /^[A-Z][a-z]/.test(typed) ? [...L.filter(person), ...L.filter(i => !person(i))] : L; };
  /* every verse link, strongest first, so that the links of one word need no sorting */
  const nL = X.off[N], lA = new Uint32Array(nL), lB = new Uint32Array(nL), lI = new Uint32Array(nL); { const from = new Uint32Array(nL), I = new Uint32Array(nL), byTo = (x, y) => X.to[x] - X.to[y] || x - y; let top = 0;
    for (let a = 0; a < N; a++) { const s = X.off[a], e = X.off[a + 1]; let sorted = true; for (let q = s; q < e; q++) { from[q] = a; I[q] = q; if (X.votes[q] > top) top = X.votes[q]; if (q > s && X.to[q] < X.to[q - 1]) sorted = false; } if (!sorted) I.subarray(s, e).sort(byTo); }
    const slot = new Uint32Array(top + 2); for (let q = 0; q < nL; q++) slot[top - X.votes[q] + 1]++; for (let c = 1; c < slot.length; c++) slot[c] += slot[c - 1];
    for (let q = 0; q < nL; q++) { const x = I[q], z = slot[top - X.votes[x]]++; lI[z] = x; lA[z] = from[x]; lB[z] = X.to[x]; } }
  /* the same for one Testament alone: the links that stay inside it */
  const inside = [], links = () => { if (whole) return { A: lA, B: lB, I: lI, n: nL }; if (!ot && !nt) return { A: [], B: [], I: [], n: 0 }; const s = ot ? 0 : 1; if (!inside[s]) { const L = []; for (let z = 0; z < nL; z++) if (ot ? lB[z] < D.ot && lA[z] < D.ot : lA[z] >= D.ot && lB[z] >= D.ot) L.push(z); const of = a => Uint32Array.from(L, z => a[z]); inside[s] = { A: of(lA), B: of(lB), I: of(lI), n: L.length }; } return inside[s]; };
  /* tK = the Hebrew or Greek dictionary word behind each counted word, 0 for none. H3069 is H3068 with other vowels.
     A hand-made group (hesed) has its dictionary words as the 4th entry in lex; a group of several stands for itself here. */
  const ids = new Map(), idOf = key => ids.get(key) ?? (ids.set(key, ids.size + 1), ids.size), exact = key => key === 'H3069' ? 'H3068' : lex[key]?.[3]?.length === 1 ? lex[key][3][0][0] : key, groups = []; // groups: [family, dictionary word, uses]
  const tK = new Uint16Array(n); { const own = fam.map((f, k) => f.g.map(([key]) => { return idOf(exact(key)); })); for (let i = 0; i < n; i++) if (orig[i] !== 255) tK[i] = own[tF[i]][orig[i]]; }
  fam.forEach((f, k) => f.g.forEach(([key]) => { const L = lex[key]?.[3]; if (L?.length > 1) for (const [no, , c] of L) groups.push([k, no, c]); }));
  /* How else the text translates the words `keys` of family k. Neighbours that share one original word are one translation (“put to death”, “mercy seat”).
     -> key => { within: the phrase it mostly stands in, also: up to three other translations } */
  const PRO = / (I|me|my|you|your|he|him|his|she|her|it|its|we|us|our|they|them|their|the|a|an) /i;
  function others(keys, k) {
    const want = new Array(ids.size + 1).fill(''), wanted = new Uint8Array(ids.size + 1), found = new Map(); for (const key of keys.map(exact)) { want[ids.get(key)] = key; wanted[ids.get(key)] = 1; found.set(key, new Map()); }
    const add = (key, L, text, c) => { const M = found.get(key), id = L.join('+'), o = M.get(id) || M.set(id, { L, c: 0, as: new Map() }).get(id); o.c += c; if (text) o.as.set(text, (o.as.get(text) || 0) + 1); };
    for (let i = 0; i < n; i++) { if (!wanted[tK[i]]) continue; const key = want[tK[i]], L = [tF[i]], from = i, v = tV[i], t = TXT[v];
      // A mapped connector can sit inside one translation, as in “put to death”.
      for (let j = i + 1; j < n && tV[j] === v; j++) {
        if (fam[tF[j]].grammar) continue;
        const gap = t.slice(tE[i], tS[j]);
        if (tK[j] !== tK[i] || L.includes(tF[j]) || !/^[a-z ’-]*$/i.test(gap) || gap.split(' ').length >= 4) break;
        L.push(tF[j]); i = j;
      }
      add(key, L, L.length > 1 ? t.slice(tS[from], tE[i]) : '', 1); }
    for (const [f, no, c] of groups) if (found.has(no)) add(no, [f], '', c);
    return keysOfRow => { const M = new Map(); for (const key of new Set(keysOfRow.map(exact))) for (const [id, o] of found.get(key)) { const p = M.get(id) || M.set(id, { L: o.L, c: 0, as: new Map() }).get(id); p.c += o.c; o.as.forEach((c, t) => p.as.set(t, (p.as.get(t) || 0) + c)); }
      const all = [...M.values()].sort((a, b) => b.c - a.c), sum = all.reduce((a, o) => a + o.c, 0), said = o => [...o.as].sort((a, b) => b[1] - a[1])[0][0], mine = all.filter(o => o.L.includes(k)), my = mine.reduce((a, o) => a + o.c, 0), W = mine.find(o => o.L.length > 1 && o.c > 1 && o.c * 2 > my && !PRO.test(said(o)));
      /* a rare one may be a slip of the alignment, so it must stand three times and in more than one place of seventy, or twice where that is a good part; “show you compassion” is no translation */
      const L = all.filter(o => !o.L.includes(k) && (o.c > 2 && o.c > sum * .015 || o.c === 2 && sum <= 8) && !(o.L.length > 1 && PRO.test(said(o)))).slice(0, 3), one = L.filter(o => o.L.length === 1).map(o => o.L[0]), twin = i => [k, ...one].filter(j => low[j].base === low[i].base).length > 1;
      return { within: W ? said(W) : '', also: L.map(o => o.L.length > 1 ? said(o) : twin(o.L[0]) ? fam[o.L[0]].h : bare(fam[o.L[0]].h)) }; }; // “(untruth)” stays only beside another sense of the same spelling
  }
  // ---------- one word or phrase, ready for the page
  const ref = v => D.ref(v), fmt = x => String(x).replace(/\B(?=(\d{3})+$)/g, ','), CAP = 2900, EITHER = 1500, FORE = new Set(['Jesus', 'Christ']);
  const NUM = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'], list = L => L.length < 2 ? L.join('') : `${L.slice(0, -1).join(', ')} and ${L[L.length - 1]}`, times = c => c === 1 ? 'once' : c === 2 ? 'twice' : `${fmt(c)} times`;
  /* Her volumes by name in a sentence. Volumes of one work stand together: “Testimonies for the Church, volumes 1 to 5 and 9”. Of more than `most` names only the first `named` are given, then how many volumes are left: “and 12 more”. Where a title holds a comma itself, “; ” stands between the names */
  const WORKS = SRC.map((o, s) => s > 1 && /^(.+?),? (volume|vol\.) (\d+)$/i.exec(o.n) || null), numbers = L => { const S = [...new Set(L)].sort((a, b) => a - b), R = []; for (let i = 0, j; i < S.length; i = j) { for (j = i + 1; S[j] === S[j - 1] + 1;) j++; if (j - i > 2) R.push(`${S[i]} to ${S[j - 1]}`); else R.push(...S.slice(i, j)); } return list(R); };
  const listed = L => { const A = L.slice(0, -1), z = L[A.length]; return !(A.length === 1 ? A : L).some(x => /, /.test(x)) || !A.length ? list(L) : A.length === 1 && /\d$/.test(A[0]) ? `${A[0]}, and ${z}` : `${A.join('; ')}; and ${z}`; };
  function namesOf(L, most, named, more) {
    const G = new Map(); for (const s of L) { const w = WORKS[s], key = w ? `${w[1]}, ${w[2]}`.toLowerCase() : s; (G.get(key) || G.set(key, []).get(key)).push(s); }
    const all = [...G.values()], some = all.length > most ? all.slice(0, named) : all, left = all.slice(some.length).reduce((a, x) => a + x.length, 0); return [...some.map(S => { const w = WORKS[S[0]]; return S.length < 2 ? SRC[S[0]].n : `${w[1]}, ${w[2].replace(/(?=\.?$)/, 's')} ${numbers(S.map(s => +WORKS[s][3]))}`; }), ...left ? [more(left)] : []];
  }
  const bookNames = (L, most = 3) => listed(namesOf(L, Math.max(2, most), Math.max(2, most) - 1, n => `${fmt(n)} more`));
  /* no line break inside “3 John” or “Genesis 19:19” */
  const glue = s => s.replace(/\b([123]) (?=[A-Z])/g, '$1\u00a0').replace(/ (?=\d+:\d)/g, '\u00a0');
  /* hand-written sentences; each number in them is counted, and a sentence that stops being true gives way to facts() */
  const SAY = { __proto__: null,
    Jesus(w) { const not = D.books.map((b, i) => i).filter(i => i > 38 && i < 66 && !w.per[i]); return !w.ot && not.length < 4 && `Named in every New Testament book${not.length ? ` except ${list(not.map(i => D.books[i].n))}` : ''}. The Old Testament never mentions Him by name, but ${w.foretold.length} passages that Christians read as foretelling the Messiah are linked here.`; },
    Christ: w => `“Christ” is Greek for “Anointed One”, the same title as the Hebrew “Messiah”. The ${w.foretold.length} Old Testament passages that Christians read as foretelling Him are linked here.`,
    Adam: w => w.per[0] > 1 && w.per[44] && w.per[45] && `${NUM[w.per[0]] || fmt(w.per[0])} of the ${fmt(w.ot + w.nt)}${w.lw ? ' in the Bible' : ''} are in Genesis. Paul brings him back in Romans and 1 Corinthians to explain Christ.` };
  const SEE = { Jesus: ['christ', 'messiah'], Christ: ['jesus', 'messiah', 'anoint'], Messiah: ['christ', 'jesus', 'anoint'] };
  /* the last 40 words asked for, or fewer when they stand in very many places: “God” in all her books takes 7 MB */
  const made = new Map(); let kept = 0;
  function keep(k, w) { made.set(k, w); kept += w.cnt.size; while (made.size > 40 || kept > 150000 && made.size > 1) { const [old, x] = made.entries().next().value; made.delete(old); kept -= x.cnt.size; } return w; }
  /* one mark for each use, as in the Bible's masks, but 256: her books are English only, so no Hebrew or Greek word stands behind them */
  const marks = [], hers = c => marks[c] ||= Array(c).fill(256);
  function word(k) {
    if (made.has(k)) return made.get(k); const f = fam[k], spelled = spelledNow(k), cnt = new Map(), mask = new Map(), inB = total[k] - her[k]; let lw = her[k]; // inB: uses in the Bible. mask is only asked for when the page shows one original word, so hers are put in then
    if (inB) for (let p = pOff[k]; p < pOff[k + 1]; p++) { const i = pTok[p], v = tV[i]; if (!whole && v < D.ot !== ot) continue; const m = mask.get(v); if (m) m.push(orig[i]); else mask.set(v, [orig[i]]); cnt.set(v, (cnt.get(v) || 0) + 1); }
    for (const o of vols) for (let i = o.pOff[k]; i < o.pOff[k + 1]; i++) cnt.set(o.from + o.pP[i], o.pC[i]);
    /* one row for each original word; two dictionary words with the same sound in the same language share a row, which then filters to both */
    const G = []; if (inB) f.g.forEach(([key, c], g) => { const [t, lang, , parts] = lex[key]; if (!whole && lang === 'Greek' !== nt) return; const same = parts ? null : G.find(r => !r.parts && r.t === t && r.lang === lang); if (same) { same.keys.push([key, t, c]); same.n += c; same.gs.add(g); } else G.push({ t, lang, parts, keys: [[key, t, c]], n: c, gs: new Set([g]) }); }); G.sort((a, b) => b.n - a.n);
    const top = G.slice(0, G.length > 9 ? 8 : 9), rest = new Set([255, ...G.slice(top.length).flatMap(r => [...r.gs])]), nTop = top.reduce((a, g) => a + g.n, 0), told = top.length ? others(top.filter(r => !r.parts).flatMap(r => r.keys.map(x => x[0])), k) : null;
    const orgs = top.map(r => { const key = r.keys[0][0], o = { name: r.t, lang: r.lang, n: r.n, gs: r.gs, key: r.parts ? key : exact(key), d: lex[key][2] || '' }, words = r.parts || r.keys.filter(x => exact(x[0]) === x[0] || r.keys.length === 1); if (words.length > 1 || r.parts) o.parts = words;
      if (!r.parts) { const { within, also } = told(r.keys.map(x => x[0])); o.d = [within && `Mostly in “${within}”.`, also.length && `Also translated ${also.join(', ')}.`, words.length > 1 && `${words.length === 2 ? 'Two' : words.length} dictionary words with this sound: ${list(words.map(x => x[0]))}.`].filter(Boolean).join(' '); } return o; });
    if (inB > nTop) orgs.push({ name: 'other', lang: '', n: inB - nTop, gs: rest, d: top.length ? 'Rarer words, and places where English adds or repeats the word for clarity.' : 'No single original word matched here.' });
    const spans = v => tokens(v).filter(t => t[2] === k).map(t => [t[0], t[1]]), other = vols.length ? apart(k) : [];
    return keep(k, finish({ k, name: name(k), p: f.p, note: vols.length && /^Not counted here: /.test(f.note) ? '' : f.note || '', apart: other, head: f.h, forms: spelled.length > 1 || spelled[0] !== bare(f.h) ? counted(k).join(', ') : '', cnt, get mask() { if (lw) { for (const [v, c] of cnt) if (v >= N) mask.set(v, hers(c)); lw = 0; } return mask; }, orig: orgs, spans, kin: [...(SEE[f.h] || []).map(h => byHead.get(h)), ...(f.r || []), ...(vols.length ? [...rel[k] || [], ...other.map(x => x[0]).filter(j => low[j].base === low[k].base)] : [])].filter((x, i, A) => x !== k && total[x] > 0 && A.indexOf(x) === i) }));
  }
  /* What the reader typed, without accents, quotes, brackets, emoji and other signs around or between the words. Case is kept. */
  const curl = q => { const s = unmark(q).replace(/['‘`´]/g, '’').replace(/[‐‑]/g, '-'); return vols.length ? fold(s) : s; };
  /* A pasted page is cut after some 600 letters: no sentence of the Bible is so long, and a pattern of many thousand letters cannot be searched */
  const cut = s => s.length > 600 ? `${s.trim().slice(0, 600).replace(/\s\S*$/, '')}…` : s;
  const tidy = q => curl(q).replace(/(\d),(?=\d)/g, '$1\n').replace(/[^A-Za-z0-9’\n-]+/g, ' ').replace(/\n/g, ',').split(' ').map(x => x.replace(/^[’-]+|-+$/g, '').replace(/([^s])’+$/i, '$1')).filter(Boolean).join(' ').replace(/’+$/, '');
  /* family of a word as a reader types it: “Moses’”, “love.”, “lie (untruth)”, “son in law”. Of several senses, the most used. */
  const look = raw => { const q = cut(raw), h = q.includes('(') ? byHead.get(q.trim().toLowerCase()) : undefined, t = tidy(q); return total[h] ? h : sensesOf(stem(spaced(t)), t)[0] ?? -1; };
  /* Several words in a row, as written. A hyphen is as good as a space, and 7000 as 7,000. Commas, opening quotes and brackets between the words do not matter;
     the end of a sentence or of a quotation ends the phrase. `open`: the last word may be unfinished. */
  const between = '(?:’?[,;:)]*[ —][“‘(]*|-)', digits = w => /^[\d,]+$/.test(w), inNumber = (t, i) => i > 1 && /\d,\d/.test(t.slice(i - 2, i + 1));
  const accents = {}; for (let c = 192; c < 592; c++) { const x = String.fromCharCode(c), l = letter(c) ? fold(x).toLowerCase() : x; if (/^[a-z]+$/.test(l)) accents[l] = (accents[l] || '') + x; } const loosely = w => w.replace(/ae|oe|ss|th|[a-z]/gi, x => { const one = [...x].map(y => `[${y}${accents[y.toLowerCase()] || ''}]`).join(''); return x.length > 1 && accents[x.toLowerCase()] ? `(?:${one}|[${accents[x.toLowerCase()]}])` : one; });
  /* wide: for her books, whose letters may have accents that the reader did not type. JavaScript's \b knows only plain letters, so the sign before the phrase is matched too and left out again by `places` */
  const pattern = (q, open, wide) => { const P = q.split(/[ -]/), z = P[P.length - 1], A = wide ? 'A-Za-z0-9À-ÖØ-öø-ɏ' : 'A-Za-z0-9', end = digits(z) ? '((?:,?\\d)*)(?![A-Za-z])' : `([${A}]*)`; const rx = new RegExp(`${wide ? `(^|[^${A}_])` : '\\b'}${P.map(w => digits(w) ? w.replace(/,/g, '').split('').join(',?') : wide ? loosely(w) : w).join(between)}${open ? end : `(?![${A}]|,\\d)`}`, 'gi'); rx.wide = wide; return rx; };
  /* every place of a pattern in one text: [start, end, the letters that finish an unfinished word] */
  const places = (rx, t) => { const L = []; let m; rx.lastIndex = 0; while (m = rx.exec(t)) { const s = rx.wide ? m.index + m[1].length : m.index; if (!inNumber(t, s)) L.push([s, m.index + m[0].length, m[rx.wide ? 2 : 1] || '']); } return L; };
  /* A phrase over the runs of letters of one source: flag = the runs that fit one word of it, join = what must stand before; an apostrophe typed at the end of a word must be there, one that was left out may be. each(paragraph, last run, place) with a run, or with a place [start, end, rest] from a paragraph with digits */
  const chain = (q, open) => /\d/.test(q) ? null : q.toLowerCase().split(/[ -]/).flatMap((w, i, W) => w.replace(/’$/, '').split('’').map((x, j) => [x, j ? INNER : i && W[i - 1].endsWith('’') ? JOIN | OWNS : JOIN])).map(([x, join], j, A) => { const flag = new Uint8Array(atoms.length), ids = []; if (open && j === A.length - 1) atomLow.forEach((l, i) => { if (l.startsWith(x)) ids.push(i); }); else ids.push(...alike.get(x) || []); let n = 0; for (const i of ids) { flag[i] = 1; n += atomN[i]; } return { flag, join, any: ids.length > 0, n, ids, size: x.length }; });
  /* bits: which words of the phrase an atom fits, all: every one of them (the first 31 do). rare: the word that stands least often; the search goes from one of these to the next */
  const aim = Q => { if (Q.bits) return; Q.bits = new Uint32Array(atoms.length); Q.all = 0; Q.rare = 0; Q.forEach((x, j) => { if (x.n < Q[Q.rare].n) Q.rare = j; if (j > 30) return; Q.all |= 1 << j; for (const i of x.ids) Q.bits[i] |= 1 << j; }); };
  /* the places in S, from lo to before hi, where the phrase Q begins, in order: first every place of its rarest word (looked for four at a time, for nearly none is one), or the places it had before the last letter was typed; then only those stay that have the other words around them */
  let found = new Int32Array(0);
  function begins(S, lo, hi, Q, from) {
    const m = Q.length, { rare } = Q, last = hi - m, one = Q[rare].flag; let n = 0; if (last < lo) return []; found = larger(found, from ? from.length : last - lo + 1);
    if (from) for (const i of from) { if (i <= last) found[n++] = i; } else { let i = lo; const z = last - 3, A = S.subarray(rare, rare + last + 1); for (; i <= z; i += 4) if (one[A[i] & NO] | one[A[i + 1] & NO] | one[A[i + 2] & NO] | one[A[i + 3] & NO]) for (let j = i; j < i + 4; j++) if (one[A[j] & NO]) found[n++] = j; for (; i <= last; i++) if (one[A[i] & NO]) found[n++] = i; }
    for (let j = 0; j < m && n; j++) { const { flag, join } = Q[j]; let k = 0; for (let x = 0; x < n; x++) { const i = found[x], r = S[i + j]; if (flag[r & NO] && (!j || (r & (FIT | join)) === join)) found[k++] = i; } n = k; } return found.slice(0, n);
  }
  function follow(s, q, Q, rx, each) {
    const o = runsOf(s), { S, sOff, main, dOff, rough, has, dig, texts } = o, m = Q?.length; let keep = [], near, p = 0, free = 0, bits = 0, x = 0;
    if (Q) { if (!Q.every(x => x.any)) return keep; aim(Q); for (let i = 0; i < has.length && bits !== Q.all; i++) bits |= Q.bits[has[i]]; if (bits !== Q.all) return keep; // a word of it stands nowhere, or not in this source
      near = begins(S, main, S.length, Q); keep = begins(S, 0, main, Q, trail.q && q.toLowerCase().startsWith(trail.q) && trail.at.get(s)); for (let x = 0; x < keep.length; x++) { const i = keep[x]; if (i < free) continue; free = i + m; while (sOff[p + 1] <= i) p++; each(p, S[free - 1] & NO); } }
    for (let d = 0; d < dig.length; d++) {
      if (Q && rough[d]) { bits = 0; for (let i = dOff[d]; i < dOff[d + 1]; i++) bits |= Q.bits[S[i] & NO]; if (bits !== Q.all) continue; } if (!Q || rough[d]) { for (const y of places(rx, texts[dig[d]])) each(dig[d], -1, y); continue; }
      while (x < near.length && near[x] < dOff[d]) x++; if (x >= near.length || near[x] >= dOff[d + 1]) continue; const t = texts[dig[d]]; let r = dOff[d] - 1, a = 0, z = 0; const go = i => { for (; r < i; r++) { a = z; while (!letter(t.charCodeAt(a))) a++; z = a + 1; while (letter(t.charCodeAt(z))) z++; } }; // go: a to z = the letters of run i
      for (free = 0; x < near.length && near[x] < dOff[d + 1]; x++) { const i = near[x]; if (i < free) continue; free = i + m; go(i); const from = a; go(free - 1); each(dig[d], -1, [from, z, t.slice(a + Q[m - 1].size, z)]); }
    } return keep;
  }
  let trail = { q: '' }; // the unfinished phrase typed last and where it stands in S for each source: while the reader types on, only these places can still fit
  /* How the texts that are on print a phrase most often: its letters, commas and hyphens, without quotation marks. M: form -> { n: times, free: those that stand right after another word }.
     The first letter is the one it has inside a sentence, for at the start of one every word has a capital; where the phrase never stands inside, the first word is looked up alone */
  const putText = (M, t, a, z) => { const c = a > 1 && t[a - 1] === ' ' ? t.charCodeAt(a - 2) : 0, key = t.slice(a, z); let e = M.get(key); if (!e) M.set(key, e = { n: 0, free: 0, as: key.replace(GLUES, g => GLUE[glueOf(g)]) }); e.n++; if (letter(c) || c > 47 && c < 58) e.free++; };
  const printed = (S, i, m) => { let x = atoms[S[i] & NO]; for (let j = 1; j < m; j++) { const r = S[i + j]; x += ((r & FIT) === INNER ? '’' : GLUE[r >> 24 & 7]) + atoms[r & NO]; } return x; };
  /* the places that `follow` kept: at = source -> places; into(last run) = the M they belong to. Up to four words the form is a small number: the spelling of each word and the sign before it */
  function putRuns(at, Q, into) {
    const m = Q?.length; let was = 0, wasM = null, e = null; for (const [s, keep] of at) { const { S } = runsOf(s); let free = 0; for (const i of keep) { if (i < free) continue; free = i + m; const z = S[free - 1], M = into(z & NO); if (!M) continue; let key = 0; if (m > 4) key = printed(S, i, m); else for (let j = 0; j < m; j++) { const r = S[i + j]; key = key << 8 | atomAs[r & NO] << 3 | (j && r >> 24 & 7); } if (key !== was || M !== wasM) { was = key; wasM = M; e = M.get(key); if (!e) M.set(key, e = { n: 0, free: 0, as: printed(S, i, m) }); } e.n++; if (S[i] & FREE) e.free++; } }
  }
  const alone = new Map(); function firstWord(up, low) {
    if (alone.has(low)) return alone.get(low); const c = { up: 0, low: 0 }; alone.set(low, c); const rx = new RegExp(` ([${up[0]}${low[0]}])${low.slice(1)}(?![A-Za-z0-9À-ɏ])`, 'g'), see = t => { let m; rx.lastIndex = 0; while (m = rx.exec(t)) { const x = m.index ? t.charCodeAt(m.index - 1) : 0; if (letter(x) || x > 47 && x < 58) c[m[1] === up[0] ? 'up' : 'low']++; } }; if (!vols.length) { verses(see); return c; }
    const u = atomNo.get(up), l = atomNo.get(low); for (const s of on) { const { has, free } = runsOf(s), n = a => a === undefined ? 0 : free[has.indexOf(a)] || 0; c.up += n(u); c.low += n(l); } return c;
  }
  function usual(M) {
    const G = new Map(); let top; for (const { n, free, as } of M.values()) { const low = as[0].toLowerCase() + as.slice(1), g = G.get(low) || G.set(low, { low, as, n: 0, up: 0, down: 0 }).get(low); g.n += n; g[as === low ? 'down' : 'up'] += free; } for (const g of G.values()) if (!top || g.n > top.n) top = g;
    const up = top.low[0].toUpperCase() + top.low.slice(1); if (up === top.low) return up; if (top.up + top.down) return top.up > top.down ? up : top.low; const w = /^[A-Za-zÀ-ɏ]+/.exec(up)[0], c = firstWord(w, w[0].toLowerCase() + w.slice(1)); return c.up + c.low ? c.up > c.low ? up : top.low : top.as;
  }
  const verses = f => { for (let v = ot ? 0 : D.ot, end = nt ? N : ot ? D.ot : 0; v < end; v++) f(TXT[v], v); };
  let row = { q: '' };
  function rowOf(q) {
    if (row.q === q) return row; const cnt = new Map(), M = new Map(), rx = pattern(q), far = pattern(q, false, true), spans = v => places(v < N ? rx : far, textOf(v)).map(x => [x[0], x[1]]);
    if (!vols.length) verses((t, v) => { rx.lastIndex = 0; if (rx.test(t)) { const L = places(rx, t); if (L.length) cnt.set(v, L.length); for (const x of L) putText(M, t, x[0], x[1]); } });
    else { on.forEach(runsOf); const Q = chain(q), at = new Map(); for (const s of on) { const o = runsOf(s), C = new Uint16Array(o.texts.length); at.set(s, follow(s, q, Q, far, (p, a, x) => { C[p]++; if (x) putText(M, o.texts[p], x[0], x[1]); })); C.forEach((c, p) => { if (c) cnt.set(o.from + p, c); }); } putRuns(at, Q, () => M); } return row = { q, cnt, spans, shown: cnt.size ? usual(M) : '' };
  }
  /* the phrase itself, or, when its last word is unfinished, the phrases that begin so, the most used first: [[phrase, times, times in her books, as it is printed most often], ...] */
  function begun(q) {
    const rx = pattern(q, true), M = new Map(), cutAt = Math.max(q.lastIndexOf(' '), q.lastIndexOf('-')) + 1, z = q.slice(cutAt), num = digits(z), skip = /[^’]*$/.exec(z)[0].length;
    const add = (rest, end, c, hers, t, x) => { const tail = num ? rest.replace(/,/g, '') : fold(rest.toLowerCase()), o = M.get(tail) || M.set(tail, { n: 0, her: 0, as: new Map(), forms: new Map() }).get(tail); o.n += c; if (t) putText(o.forms, t, x[0], x[1]); if (hers) o.her += c; if (tail) o.as.set(end, (o.as.get(end) || 0) + c); }, last = s => num ? s.match(/[\d,]+$/)[0] : /[A-Za-z0-9À-ɏ]+$/.exec(s)[0];
    let Q, at; if (!vols.length) verses(t => { for (const x of places(rx, t)) add(x[2], x[2] && last(t.slice(x[0], x[1])), 1, false, t, x); });
    else { on.forEach(runsOf); const far = pattern(q, true, true); Q = chain(q, true); at = new Map(); for (const hers of [false, true]) { const got = new Uint32Array(atoms.length); for (const s of on) if (s > 1 === hers) { const { texts } = runsOf(s); at.set(s, follow(s, q, Q, far, (p, a, x) => { if (a >= 0) got[a]++; else add(x[2], x[2] && last(texts[p].slice(x[0], x[1])), 1, hers, texts[p], x); })); } for (const a of mains) if (got[a]) add(atomLow[a].slice(skip), atoms[a], got[a], hers); } trail = Q ? { q: q.toLowerCase(), at } : { q: '' }; }
    const whole = M.get(''), L = whole ? [whole] : [...M.values()].sort((a, b) => b.n - a.n).slice(0, 4); if (Q && L.length) { const of = new Uint8Array(atoms.length), no = new Map([...M].map(([tail, o]) => [tail, L.indexOf(o) + 1])); Q[Q.length - 1].flag.forEach((f, a) => { if (f) of[a] = no.get(atomLow[a].slice(skip)) || 0; }); putRuns(at, Q, a => of[a] && L[of[a] - 1].forms); }
    return L.map(o => [whole ? q : q.slice(0, cutAt) + [...o.as].sort((a, b) => b[1] - a[1])[0][0], o.n, o.her, usual(o.forms)]);
  }
  function phrase(raw) {
    const q = tidy(cut(raw)), k = 'p:' + q.toLowerCase(); if (!q) return null; if (/^[A-Za-z’]+$/.test(q)) { const f = look(q); return f < 0 ? null : word(f); } if (made.has(k)) return made.get(k);
    const { cnt, spans, shown } = rowOf(q); let mask; if (!cnt.size) return null;
    return keep(k, finish({ k, name: q[0].toUpperCase() + q.slice(1), head: q, shown, p: 0, note: '', phrase: true, forms: '', cnt, get mask() { return mask ||= new Map(Array.from(cnt, ([v, c]) => [v, v < N ? Array(c).fill(255) : hers(c)])); }, orig: [], spans, kin: [] }));
  }
  /* words of older translations: [typed, a word here, a phrase here, how her books spell it] */
  const ELSE = [['lovingkindnesses', 'kindness', 'loving devotion', 'loving-kindness'], ['loving kindnesses', 'kindness', 'loving devotion'], ['holy ghost', '', 'Holy Spirit']];
  /* w.bible = the phrase this translation has for such a word of her books, and how often: { q, n, phrase: true } */
  function inTheBible(w) {
    if (!vols.length || w.verses || !ot && !nt) return; const L = w.phrase ? [spaced(w.head)] : low[w.k].f, e = ELSE.find(e => L.some(x => e[0] === x || e[0] === x + 'es')); if (!e) return; const q = e[2], Q = chain(q), far = pattern(q, false, true); let n = 0; for (const s of on) if (s < 2) follow(s, q, Q, far, () => { n++; }); return n ? { q, n, phrase: true } : undefined;
  }
  /* w.total covers everything that is on; w.verses and w.books are the Bible's, w.paras and w.vols hers */
  function finish(w) {
    const { cnt } = w, has = new Uint8Array(STARS), per = new Uint32Array(D.books.length), perV = new Uint32Array(D.books.length), hits = new Map(); let t = 0, before = 0, lw = 0, paras = 0, first = N; w.fore = new Set(); w.foretold = [];
    cnt.forEach((c, v) => { const b = D.bookOf[v]; has[v] = 1; per[b] += c; perV[b]++; t += c; if (v < D.ot) before += c; if (v < first) first = v; if (v >= N) { lw += c; paras++; } hits.set(v, c > 2 ? 1.5 : .75 + .25 * c); });
    const within = (A, [a, b]) => { let c = 0; for (; a < b; a++) c += A[a]; return c; };
    Object.assign(w, { per, hits, total: t, verses: cnt.size - paras, books: per.reduce((a, x, b) => a + (b < 66 && !!x), 0), ot: before, nt: t - before - lw, lw, paras, vols: vols.filter(o => per[o.b]).length, bySource: on.map(s => ({ s, total: within(per, SRC[s].books), verses: within(perV, SRC[s].books) })) });
    const scan = need => { const L = [], { w: W, votes: V } = X, { A, B, I, n } = links(); for (let z = 0; z < n; z++) if (has[A[z]] + has[B[z]] >= need) { const q = I[z]; L.push([A[z], B[z], W[q], V[q]]); } return L; }; // need: how many of the two verses must have the word
    const same = scan(2), isFore = FORE.has(w.head) && !w.phrase && whole, either = isFore || same.length < 150, full = either ? scan(1) : same, joins = e => e[0] < D.ot && e[1] >= D.ot, wt = e => [e[0], e[1], Math.min(1, e[2] / 230)];
    const inText = w.phrase || w.p && !/ \((person|nation)\)$/.test(w.head) ? w.head : bare(w.head), cap = inText[0].toUpperCase() + inText.slice(1), q = `“${inText}”`, what = either ? `links to verses with ${q}` : `links between two verses that both have ${q}`; w.q = q; w.short = cap !== inText && fam.some((f, i) => total[i] && f.h === cap) ? name(w.k) : cap; /* “God (other gods)” keeps its label: the capital alone would say God */ w.full = full; w.either = either; w.rule = `${either ? 'either verse has' : 'both verses have'} ${q}`;
    /* What the lines show when n lines are drawn, for `total` links that fit the filter. For Jesus and Christ, n includes the foretelling passages (told of them). */
    w.sayThreads = (n, total, told = isFore ? Math.max(0, n - Math.min(total, EITHER)) : 0) => {
      if (!ot && !nt) return w.threadSay; if (!w.verses) return ''; if (isFore && (n === w.linkN || n === w.threads.length) && total === full.length) return w.threadSay;
      const links = n - told, one = `the one ${what.replace('links', 'link').replace('verses with', 'a verse with')}`, all = total === 1 ? one : links < total ? `the strongest ${fmt(links)} of ${fmt(total)} ${what}` : total === 2 ? `both ${what}` : `all ${fmt(total)} ${what}`;
      const s = told ? `lines show the ${told === 1 ? 'one passage' : `${told} passages`}${total && links ? ` and ${all}` : ''}.` : !total ? `no verse links touch this ${w.phrase ? 'phrase' : 'word'}.` : !links ? 'no lines are drawn.' : links === 1 ? `the line shows ${total === 1 ? one : `the strongest of ${fmt(total)} ${what}`}.` : `lines show ${all}.`;
      return total < full.length ? `With this filter, ${s}` : s[0].toUpperCase() + s.slice(1); };
    if (isFore) { w.foretold = foretold; w.fore = new Set(foretold.map(f => f[0])); const cross = full.filter(e => joins(e) && !has[e[0]]), F = foretold.map(f => [f[0], f[1], 1, .5]);
      w.threads = [...F, ...cross.slice(0, 1000).map(e => [e[0], e[1], Math.min(1, e[2] / 230) * .7]), ...same.slice(0, 700).map(wt)]; w.capped = true; w.pairs = foretold;
      w.threadSay = `Lines show the 32 passages, the ${fmt(Math.min(1000, cross.length))} strongest links from the Old Testament, and the ${fmt(Math.min(700, same.length))} strongest between verses that both have ${q}. In all, ${fmt(full.length)} links touch the name.`;
      for (const [a, b] of foretold) { hits.set(a, 1.6); if (!hits.has(b)) hits.set(b, 1); }
    } else {
      const lim = either ? EITHER : CAP; w.capped = full.length > lim; w.threads = full.slice(0, lim).map(wt);
      w.threadSay = ot || nt ? w.sayThreads(w.threads.length, full.length) : 'No lines are drawn, because they lead to the Bible, which is turned off.';
      let P = full.filter(joins); w.pairBoth = !either; if (!either && !P.length) { P = scan(1).filter(joins); w.pairBoth = false; } w.pairs = P.map(e => [e[0], e[1]]);
    }
    /* Her citations come after the links of the Bible: w.linkN = where they begin in w.threads, w.cites = all of them, w.citeN = how many. w.roses(list) = what to draw and say when a filter leaves only some of w.cites */
    w.linkN = w.threads.length; w.roses = L => { const n = L.length, m = Math.min(n, roseCap()); return { lines: spread(L, m), n, say: n ? sayRoses(L, m) : '' }; };
    const sayRoses = (L, m) => { const n = L.length, v = L.filter(e => has[e[1]]).length, one = x => x === 1 ? 'one' : fmt(x), does = v === n ? `cites a verse with ${q}` : v ? 'cites the Bible' : `cites the Bible in a paragraph with ${q}`;
      return `${n === 1 ? 'The line from her book shows the place' : `Lines from her book${vols.length === 1 ? '' : 's'} show ${m < n ? `${fmt(m)} of ` : ''}${fmt(n)} places`} where Ellen White ${does}${v && v < n ? `: in ${one(v)} the verse has ${q}, in the other ${n - v === 1 ? '' : fmt(n - v) + ' '}only her paragraph has it` : ''}.`; };
    w.cites = vols.length && (ot || nt) ? citations(has) : []; w.citeN = w.cites.length; const R = w.roses(w.cites); w.sayCites = R.say; for (const e of R.lines) w.threads.push(e);
    w.sayBible = glue(inBible(w, perV, first)); w.sayHers = glue(inHers(w)); w.say = [w.sayBible, w.sayHers].filter(Boolean).join(' '); if (!t) w.say = w.sayBible = glue(`Not in the books you have turned on.${itIsIn(homes(w.k))}`); const there = inTheBible(w); if (there) w.bible = there; w.note = glue(w.note); return w;
  }
  /* Her citations that touch the word, [paragraph, verse, weight], those with the word at both ends first. A reference to several verses is one line, to the first verse that has the word, else to its first verse; two references of one paragraph that end at the same verse are one line.
     A whole chapter's basis and a range of more than 12 verses say too little about one word: they are never drawn. */
  function citations(has, of = vols) {
    const both = [], one = []; for (const { refs, from } of of) for (let q = 0; q < refs.length; q += 5) { if (refs[q + 4]) continue; const star = from + refs[q], a = refs[q + 1], b = refs[q + 2]; let v = a; while (v <= b && !has[v]) v++; if (v > b) { if (!has[star]) continue; v = a; while (v <= b && !(v < D.ot ? ot : nt)) v++; if (v > b) continue; }
      const L = has[star] && has[v] ? both : one; let j = L.length - 1; while (j >= 0 && L[j][0] === star && L[j][1] !== v) j--; if (j < 0 || L[j][0] !== star) L.push([star, v, L === both ? .7 : .4]); } return both.concat(one);
  }
  /* all the passages one volume cites in what is on, in reading order, by the same rule: { list, left = references too long to draw, refs = references printed in the book } */
  function citedIn(s) { const o = V.get(s); if (!o) return { list: [], left: 0, refs: 0 }; const has = new Uint8Array(STARS); for (const x of [...on, s]) has.fill(1, SRC[x].from, SRC[x].to); return { list: citations(has, [o]), left: o.refs.filter((x, i) => i % 5 === 4 && x).length, refs: o.c.length }; }
  /* how many words a source has, counted or not */
  const lengths = new Map(), length = s => { if (s > 1) return SRC[s].vol.words; if (!lengths.has(s)) { let n = 0; for (const m of T[s].met) n += m.n + m.skip; for (const [, c] of T[s].odd) n += c; lengths.set(s, n); } return lengths.get(s); };
  /* how many of her lines are drawn at most: 1,200 up to seven volumes, 700 with 38, never fewer than 600, for each volume brings a galaxy that they have to cross */
  const roseCap = () => Math.max(600, 1200 - 10 * Math.round(Math.max(0, vols.length - 7) * 50 / 31));
  /* m of the lines: the strongest, and among lines of one strength an even choice from the first volume to the last */
  function strongest(L, m, of = e => e[2]) { if (L.length <= m) return L; const cut = L.findIndex(e => of(e) < of(L[0])), n = cut < 0 ? L.length : cut; return n >= m ? Array.from({ length: m }, (_, i) => L[Math.floor(i * n / m)]) : [...L.slice(0, n), ...strongest(L.slice(n), m - n, of)]; }
  /* The same, but fair to each volume: it gets at least half of what its part of all the lines comes to, and at least four, or all it has; so no galaxy stands without a line while others have hundreds. The places for that are given up by the weakest lines of the volumes that have more than so much */
  function spread(L, m) {
    const some = strongest(L, m); if (some === L) return L; const count = M => { const n = new Uint32Array(SRC.length); for (const e of M) n[D.srcOf[e[0]]]++; return n; }, has = count(L), want = count(some), S = vols.map(o => o.s).filter(s => has[s]), few = Math.min(4, Math.floor(m / S.length / 2)), least = has.map(n => Math.min(n, Math.max(few, Math.ceil(m * n / L.length / 2)))), spare = s => want[s] - least[s]; if (S.every(s => spare(s) >= 0)) return some;
    const by = SRC.map(() => []), of = i => L[i][2], weakest = s => of(by[s][want[s] - 1]); L.forEach((e, i) => { by[D.srcOf[e[0]]].push(i); }); // by volume, the numbers of its lines
    for (const s of S) while (want[s] < least[s]) { const rich = S.filter(s => spare(s) > 0).reduce((a, b) => (weakest(b) - weakest(a) || spare(a) - spare(b)) < 0 ? b : a); want[rich]--; want[s]++; }
    return S.flatMap(s => strongest(by[s], want[s], of)).sort((a, b) => a - b).map(i => L[i]);
  }
  /* The sentence about the Bible. As long as nothing else has the word it needs no “in the Bible”; when her books have it too, or one Testament is off, it says where it is true.
     A few words of hers stand in the Bible's text all the same: wax, which there is never “to grow”, engaging, which is counted with engage, or Ben, a part of Ben-hadad.
     inText = the Bible's words in lower case, and the parts of its joined names as they are written */
  let inText = null;
  function inBible(w, perV, first) {
    if (!ot && !nt) return ''; if (!w.verses) { if (!w.lw) return ''; const part = `The ${ot ? 'Old' : 'New'} Testament`; if (!w.phrase && w.k >= nFam) {
      if (low.some((f, j) => j < nFam && dfB[j] && f.base === low[w.k].base)) return `${whole ? 'The Bible' : part} has this word only in another sense.`;
      if (!inText) {
        // Count printed spellings here. A split prefix like co- in co-heirs is
        // unrelated to the abbreviation Co. used in a county name.
        inText = new Set();
        for (const t of TXT) for (const raw of t.match(/[A-Za-z]+(?:[’-][A-Za-z]+)*/g) || []) {
          inText.add(raw.toLowerCase()); inText.add(stem(raw).toLowerCase());
          if (/^[A-Z].*-/.test(raw)) for (const part of stem(raw).split('-')) if (/^[A-Z]/.test(part)) inText.add(part);
        }
      }
      if (spelledNow(w.k).some(s => inText.has(s.toLowerCase()) || w.p && inText.has(s))) return 'In the Bible it is not counted as a word of its own.'; }
      return whole ? 'It is not in this translation of the Bible.' : `It is not in t${part.slice(1)}.`; }
    return whole && !w.phrase && SAY[w.head]?.(w) || facts(w, perV, first, !whole ? `the ${ot ? 'Old' : 'New'} Testament` : w.lw ? 'the Bible' : '');
  }
  function inHers(w) {
    if (!vols.length || !w.total) return ''; if (!w.lw) return notHers(w, vols.length === 1 ? vols[0].name : `the ${fmt(vols.length)} books you have turned on`);
    const it = w.p && SAY[w.head] ? 'the name' : 'it', U = vols.filter(o => w.per[o.b]).sort((a, b) => w.per[b.b] - w.per[a.b]), most = w.per[U[0].b], top = U.filter(o => w.per[o.b] === most); quoted = w.lw < 10 ? '' : ' The verses she quotes are counted too.'; if (U.length === 1) return `Ellen White has ${it} ${times(w.lw)} in ${U[0].name}.${quoted}`;
    return `Ellen White has ${it} ${times(w.lw)} in ${fmt(U.length)} books${top.length === U.length ? `, ${times(most)} in each` : top.length < 4 ? `, most in ${bookNames(top.map(o => o.s))}` : ''}.${quoted}`;
  }
  /* a word of the Bible that is not counted in her books: she may have it in another sense, under another headword, or as part of a name */
  function notHers(w, where) {
    const no = `Ellen White does not use it in ${where}.`; if (w.phrase) return no; const { base, f } = low[w.k], S = low.map((x, j) => j).filter(j => j !== w.k && her[j] && low[j].base === base).sort((a, b) => her[b] - her[a]);
    if (S.length) return `In ${where}, Ellen White has this word only in ${S.length === 1 ? 'another sense' : 'other senses'}: ${list(S.slice(0, 4).map(j => `${fam[j].h} ${times(her[j])}`))}.`;
    /* a name only by its whole headword, and never a spelling that is the other word itself: “ground” says nothing about grind */
    let best = null; for (const s of new Set([base, ...(w.p ? [] : f)])) fam.forEach((_, j) => { if (!her[j] || j === w.k || low[j].base === s) return; let c = 0; for (const i of own[j]) if (spL[i] === s) for (const o of vols) c += o.seen[i] || 0; if (c && (!best || c > best[0])) best = [c, s, j]; });
    if (best) return `In ${where}, “${best[1]}” is counted with “${fam[best[2]].h}”, ${times(best[0])}.`; return vols.some(o => o.small.has(fold(base))) ? `In ${where} it is not counted as a word of its own.` : no;
  }
  function facts(w, perV, first, there) {
    const B = D.books, S = [], R = [...w.per.subarray(0, 66)].map((c, b) => [c, b]).filter(x => x[0]).sort((a, b) => b[0] - a[0] || a[1] - b[1]), n = w.ot + w.nt, In = there && `In ${there}`, say = s => S.push(there && !S.length ? `${In}, ${s}` : s[0].toUpperCase() + s.slice(1));
    if (w.verses === 1) return `${there ? `${In} only` : 'Only'} in ${ref(first)}${n > 1 ? `, ${times(n)}` : ''}.`;
    const most = R[0][0], tied = R.filter(x => x[0] === most), names = list(tied.map(x => B[x[1]].n)), named = tied.length === R.length && R.length < 4, half = whole && (!w.nt ? 'Old' : !w.ot ? 'New' : ''); // named: the first sentence already gives every book
    const lead = tied.length === 1 ? `${names} has it most, ${times(most)}` : tied.length < 4 && most > 1 ? `${names} have it most, ${times(most)} each` : '';
    if (R.length === 1) S.push(`${there ? `${In} only` : 'Only'} in ${names}.`); else if (named) say(`${times(most)} each in ${names}.`); else if (there && half) S.push(`${In} it is only in the ${half} Testament${lead && `, and ${lead}`}.`); else if (lead) say(`${lead}.`);
    if (n >= 40) { let b = -1, m = 0; for (let i = 0; i < 66; i++) if (perV[i] >= 5 && perV[i] / D.bookLen[i] > m) { m = perV[i] / D.bookLen[i]; b = i; } if (b >= 0 && b !== R[0][1] && m >= .05 && m > 3 * w.verses / nOn) S.push(`In ${B[b].n} it is in ${fmt(perV[b])} of ${fmt(D.bookLen[b])} verses.`); }
    if (!there && !named && half) S.push(`It is only in the ${half} Testament.`);
    S.push(whole ? `First in ${ref(first)}.` : S.length ? `The first is in ${ref(first)}.` : `The first in ${there} is in ${ref(first)}.`); return S.join(' ');
  }
  /* Words that share verses or paragraphs with this one more often than chance (log-likelihood): [family, shared, score], and with her books on also [.., shared verses, shared paragraphs].
     A paragraph is several times as long as a verse, so any two words meet there more often. Each kind is therefore measured against itself: how many verses would share the two words by chance among the verses, how many paragraphs among the paragraphs.
     The two scores are then added (independent log-likelihoods add up), one below chance counting against the other, and the number shared is compared with the sum of both expectations. */
  function together(w) {
    if (w.mates) return w.mates; const K = fam.length, skip = new Set([w.k, ...w.kin]), O = new Uint32Array(K), P = new Uint32Array(K), at = new Int32Array(K).fill(-1), order = []; if (w.phrase) for (const v of [w.cnt.keys().next().value]) for (const [s, e] of w.spans(v)) for (const t of tokens(v)) if (t[0] >= s && t[1] <= e) skip.add(t[2]);
    for (const v of w.cnt.keys()) { const o = volOf(v), F = o ? o.fF : tF, C = o ? P : O, x = o ? v - o.from : v, off = o ? o.fOff : vOff; for (let i = off[x]; i < off[x + 1]; i++) { const k = F[i]; if (at[k] === v) continue; if (at[k] < 0) order.push(k); at[k] = v; C[k]++; } }
    const h = (o, e) => o ? o * Math.log(o / e) : 0, out = [], score = (o, A, B, N) => { const e = A * B / N, x = 2 * (h(o, e) + h(A - o, A - e) + h(B - o, B - e) + h(N - A - B + o, N - A - B + e)); return o < e ? -x : x; };
    for (const k of order) { if (skip.has(k)) continue; const o = O[k] + P[k], e = (nOn && w.verses * dfB[k] / nOn) + (pOn && w.paras * dfH[k] / pOn); if (o < 3 || o <= e * 1.5) continue; const x = (w.verses && dfB[k] ? score(O[k], w.verses, dfB[k], nOn) : 0) + (w.paras && dfH[k] ? score(P[k], w.paras, dfH[k], pOn) : 0); if (bible) out.push([k, o, x]); else if (x > 0) out.push([k, o, x, O[k], P[k]]); }
    return w.mates = out.sort((a, b) => b[2] - a[2]).slice(0, 12).sort((a, b) => b[1] - a[1] || b[2] - a[2]);
  }
  // ---------- her references to the Bible
  /* the subheading printed above a paragraph (vol.h), or ''. It is no part of the text: never counted, never searched */
  const headingOf = star => { const o = volOf(star); if (!o?.vol.h) return ''; o.heads ||= new Map(o.vol.h); return o.heads.get(star - o.from) || ''; };
  const refsOf = star => { const o = volOf(star), p = star - (o?.from || 0); return o ? o.c.slice(o.cOff[p], o.cOff[p + 1]) : []; }, pairs = R => { const L = []; for (let i = 0; i < R.length; i += 2) L.push([R[i], R[i + 1]]); return L; };
  /* the references printed in one paragraph, in reading order. at -1: the basis of the whole chapter; len 0: the label stood at that place and is no longer in the text; right: the reference meant, where the printed one is a misprint */
  const cites = star => refsOf(star).map(([, at, len, label, R, right]) => ({ at, len, label, ranges: pairs(R), right }));
  /* the printed notes of one paragraph that name a book of history or a paper: [{ at, note }] in reading order */
  const notes = star => { const o = volOf(star); if (!o?.vol.n) return []; o.notes ||= o.vol.n.reduce((M, [p, at, note]) => (M.get(p)?.push({ at, note }) || M.set(p, [{ at, note }]), M), new Map()); return o.notes.get(star - o.from) || []; };
  /* which references include a verse: entries off[verse] to off[verse + 1], each the number of a volume in `vols` and the place of a reference in its refs; those that mean a whole chapter or more than 12 verses last */
  function citing() {
    if (cited) return cited; const off = new Uint32Array(N + 1); for (const { refs } of vols) for (let q = 0; q < refs.length; q += 5) for (let v = refs[q + 1]; v <= refs[q + 2]; v++) off[v + 1]++; for (let v = 0; v < N; v++) off[v + 1] += off[v];
    const at = off.slice(), who = new Uint8Array(off[N]), ref = new Uint32Array(off[N]); for (const wide of [0, 1]) vols.forEach(({ refs }, o) => { for (let q = 0; q < refs.length; q += 5) if (refs[q + 4] === wide) for (let v = refs[q + 1]; v <= refs[q + 2]; v++) { who[at[v]] = o; ref[at[v]++] = q; } }); return cited = { off, who, ref };
  }
  /* the paragraphs that cite a verse, each once */
  const citedBy = v => { const { off, who, ref } = citing(), L = []; for (let i = off[v]; i < off[v + 1]; i++) { const { refs, from, c } = vols[who[i]], q = ref[i], star = from + refs[q], wide = !!refs[q + 4], x = c[refs[q + 3]]; if (!(wide ? L.some(x => x.star === star) : L.length && L[L.length - 1].star === star)) L.push({ star, label: x[3], wide, right: x[5] }); } return L; }, citedN = v => citedBy(v).length;
  // ---------- search: references, books, words, phrases, and near misses
  /* Short forms of the books, in Bible order; those with spaces stand after a colon. The start of a full name works too, from two letters on. */
  const SHORT = `gen ge gn|exod exo ex|lev le lv|num nu nm nb|deut deu de dt|josh jos jsh|judg jdg jdgs jgs jg|ruth rut rth ru|sam sa sm s|sam sa sm s|kings kgs kin ki kg k|kings kgs kin ki kg k|chron chr ch|chron chr ch|ezra ezr|neh ne|esth est es|job jb|ps psa psalm psalms pslm psm pss|prov pro prv pr|eccl eccles eccle ecc ec qoh qoheleth|song so sg sng sos canticles canticle cant:s o s:song of songs:canticle of canticles|isa is|jer je jr|lam la|ezek eze ezk|dan da dn|hos ho|joel joe jl|amos amo am|obad oba ob|jonah jon jnh|mic mi mc|nah na|hab hb|zeph zep zp|hag hg|zech zec zc|mal ml|matt mat mt|mark mar mrk mk mr|luke luk lk|john joh jhn jn|acts act ac:acts of the apostles|rom ro rm|cor co|cor co|gal ga|eph ephes|phil php pp|col|thess thes th|thess thes th|tim ti tm|tim ti tm|tit|philem phlm phm pm|heb|jas jam jm|pet pe pt p|pet pe pt p|john joh jhn jn jo j|john joh jhn jn jo j|john joh jhn jn jo j|jude jd|rev re rv revelations apocalypse apoc`.split('|');
  const books = D.books.slice(0, 66).map((b, i) => { const m = /^([123]) (.*)/.exec(b.n), [a, ...long] = SHORT[i].split(':'); return { no: m ? +m[1] : 0, n: (m ? m[2] : b.n).toLowerCase(), also: new Set([...a.split(' '), ...long]) }; });
  let anyBook = false; const bookOn = b => b < 39 ? ot : nt, findBooks = (name, no, loose) => { const L = books.map((b, i) => i).filter(i => books[i].no === no && (anyBook || bookOn(i))), hit = L.filter(i => books[i].n === name || books[i].also.has(name)); if (hit.length) return hit; const more = L.filter(i => books[i].n.startsWith(name) || [...books[i].also].some(s => s.includes(' ') && s.startsWith(name))); return no || loose ? more.slice(0, no ? 8 : 1) : name.length > 1 ? more.slice(0, 1) : []; }; // “1 c” is still open between Chronicles and Corinthians
  const ORD = { i: 1, ii: 2, iii: 3, first: 1, second: 2, third: 3 };
  /* “John 3:16”, “jn 3 16”, “II Kings 2”, “Jude 5” -> suggestions, with msg when the place does not exist; null when it is no reference.
     whole: the full name of the book was typed; weak: it may as well be the start of other words (“I the …”, “first c”) */
  function reference(raw) {
    let q = curl(raw).toLowerCase().replace(/[–—―−]/g, '-').replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '').replace(/\s+/g, ' '), no = 0, sure = true, loose = false, m;
    if (m = /^(?:([123])(?:st|nd?|rd?)?|(ii|iii))$/.exec(q)) { const L = findBooks('', m[1] ? +m[1] : ORD[m[2]]); return L.length ? { out: L.map(b => ({ type: 'book', b })) } : null; } // “3” with the New Testament off
    if (m = /^(?:the )?(?:book|gospel|letter|epistle) (?:of|to|according to) (?:the )?|^the /.exec(q)) { q = q.slice(m[0].length); sure = false; loose = / of | to /.test(m[0]); }
    if (m = /^([123])(?:(?:st|nd|rd)\b)?[ .]*(?=[a-z])/.exec(q)) no = +m[1]; else if (m = /^(iii|ii|i|first|second|third)[ .]+(?=[a-z])/.exec(q)) { no = ORD[m[1]]; if (m[1][1] !== 'i') sure = false; } if (m) q = q.slice(m[0].length);
    m = /^([a-z]+(?:[ .]+[a-z]+)*?)[ .,]*(?:c(?:h(?:a(?:p(?:t(?:e(?:rs?)?)?)?)?)?)?[ .]*)?(?:(\d+)(.*))?$/.exec(q); if (!m) return null; // also “chapter” half typed
    const name = m[1].replace(/[ .]+/g, ' ').trim(), t = m[3] || '', x = /^(?: ?(?:[:.,;]|(?:verses?|ver|vv|vss?|v)\.?) ?| )(\d+)([a-f]{0,2}(?: ?(?:[-,;:.&]|to|and) ?\d+[a-f]{0,2})*)$/.exec(t);
    if (t && !x && !/^(?: ?(?:[-,;:.&]|to|and) ?\d+)+$|^ ?(?:v(?:e(?:r(?:s(?:es?)?)?)?)?|vv|vss?)$/.test(t)) return null;
    let L = findBooks(name, no, loose); if (!L.length && !no && (m[2] || books.some(b => b.no && b.n === name))) { L = [1, 2].flatMap(i => findBooks(name, i)); if (!m[2] && L.length) return { out: L.map(b => ({ type: 'book', b })), whole: false }; } if (!L.length) return null; // “Corinthians 13” and “Kings” offer both books
    if (!m[2]) { const b = books[L[0]], whole = !no && (b.n === name || D.books[L[0]].n.toLowerCase() === name); return { out: L.map(b => ({ type: 'book', b })), whole, weak: q !== m[1] || !(sure || b.n === name || name.length > 2 && b.also.has(name) || no && name.length > 3) }; }
    const at = L.map(b => { const C = D.books[b].c; let c = +m[2], v = x ? +x[1] : 0; if (C.length === 1 && !x && c > 1) { v = c; c = 1; }
      if (c < 1 || c > C.length) return { bad: true, out: { type: 'book', b }, msg: `${D.books[b].n} has ${D.books[b].n === 'Psalms' ? `${C.length} psalms` : C.length === 1 ? 'only one chapter' : `${C.length} chapters`}.` };
      if (v > C[c - 1] || x && !v) return { bad: true, out: { type: 'chap', b, c }, msg: `${D.books[b].r}${C.length === 1 ? '' : ' ' + c} has ${C[c - 1]} verses.` };
      return { out: v ? { type: 'verse', v: D.verseStart[D.chapStart[b] + c - 1] + v - 1 } : { type: 'chap', b, c } }; }), good = at.filter(a => !a.bad);
    return good.length ? { out: good.map(a => a.out) } : { out: at.map(a => a.out), msg: at.map(a => a.msg).join(' ') };
  }
  /* how many letters must change, come or go to make b of a; 9 when it is more than max. Each such step brings at most one letter that the other word has not, so the letters alone tell most pairs apart */
  const kinds = s => { let m = 0; for (let i = 0; i < s.length; i++) m |= 1 << (s.charCodeAt(i) & 31); return m; }, ones = m => { let n = 0; for (; m; m &= m - 1) n++; return n; }, kindsOf = []; let nearP = new Uint16Array(64), nearC = new Uint16Array(64);
  const near = (a, b, max, A = kinds(a), B = kinds(b)) => { const n = b.length; if (Math.abs(a.length - n) > max || ones(A & ~B) > max || ones(B & ~A) > max) return 9; if (n >= nearP.length) { nearP = new Uint16Array(n + 64); nearC = new Uint16Array(n + 64); } let p = nearP, c = nearC; for (let j = 0; j <= n; j++) p[j] = j;
    for (let i = 1; i <= a.length; i++) { const x = a.charCodeAt(i - 1); let lo = c[0] = i; for (let j = 1; j <= n; j++) { let d = p[j - 1] + (x !== b.charCodeAt(j - 1) ? 1 : 0); if (p[j] + 1 < d) d = p[j] + 1; if (c[j - 1] + 1 < d) d = c[j - 1] + 1; c[j] = d; if (d < lo) lo = d; } if (lo > max) return 9; [p, c] = [c, p]; } return p[n]; };
  /* Her volumes by title, by the words of a title, or by their short sign (DA, 1T), and places in them: “DA 2” = chapter 2, “DA 2:3” = its third paragraph, “DA p 19” and “DA 19.1” = the first paragraph that begins on page 19. A row found by its page has page: [19, 1].
     rank: 3 = the sign in capitals, 2 = the whole title or sign, 1 = the title begins so, 0 = a later word of the title begins so */
  const flat = s => fold(unmark(s)).toLowerCase().replace(/['‘`´’]/g, '').replace(/[–—‐‑]/g, '-').replace(/[^a-z0-9.:-]+/g, ' ').replace(/\.(?= |$)/g, '').trim(), noThe = s => s.replace(/^the /, '');
  const SHELF = SRC.map((o, s) => { if (s < 2 || !o.vol) return null; const id = o.vol.id, m = /^([A-Z]+)(\d+)$/i.exec(id), names = new Set([o.vol.t, o.vol.s || o.vol.t].map(t => noThe(flat(t)).replace(/[.:-]/g, ' ').replace(/ +/g, ' ').trim())); for (const t of [...names]) { const x = /^(.*?)(?: vol(?:ume)?)? (\d+)$/.exec(t); if (x) x[1].split(' ').forEach((_, i, A) => { for (const v of [' ', ' vol ', ' volume ']) names.add(A.slice(0, i + 1).join(' ') + v + x[2]); }); } // “Testimonies 3” and “Testimonies vol. 3” for “Testimonies for the Church, vol. 3”
     return { s, b: o.books[0], id, ids: [id, ...(m ? [m[2] + m[1]] : [])], names: [...names] }; }).filter(Boolean);
  /* A volume may be made of booklets, each with page numbers and often chapter numbers of its own; the catalogue names them (`pt`: [index of the chapter it begins with, name]). PARTS[s] = { n, c, end: its chapters, from, to: its stars }; a volume that is one piece is one part without a name.
     BOOKLETS: those with a name, found by all of it (“Testimony No. 32”, “Testimony 32”) or by its number alone where no other has the same (“No. 32”) */
  const PARTS = SRC.map((o, s) => { if (s < 2 || !o.vol) return []; const [b] = o.books, n = D.books[b].c.length, pt = o.vol.pt || [], L = pt[0]?.[0] === 0 ? pt : [[0, ''], ...pt]; return L.map(([c, name], i) => { const end = L[i + 1]?.[0] ?? n; return { n: name, c, end, from: D.verseStart[D.chapStart[b] + c], to: D.verseStart[D.chapStart[b] + end] }; }); });
  const partOf = star => star < N ? '' : PARTS[D.srcOf[star]]?.find(p => star < p.to)?.n || '';
  const BOOKLETS = SHELF.flatMap(o => PARTS[o.s].filter(p => p.n).map(part => { const printed = noThe(flat(part.n)), n = printed.replace(/[.:-]/g, ' ').replace(/ +/g, ' ').trim(); return { ...o, part, no: / no \d+$/.exec(n)?.[0].trim() || '', names: [...new Set([printed, n, n.replace(/ no (?=\d+$)/, ' ')])] }; })); BOOKLETS.forEach(o => { if (o.no && BOOKLETS.filter(x => x.no === o.no).length < 2) o.names.push(o.no); });
  const start = (n, x) => x.startsWith(n) && !/^[a-z]/.test(x.slice(n.length)) && !(/\d$/.test(n) && /^\d/.test(x.slice(n.length))), longest = (o, q) => o.names.filter(n => start(n, q)).sort((a, b) => b.length - a.length)[0];
  const OWN = new Set(D.books.slice(0, 66).flatMap(b => [b.n, b.r, b.s || b.n]).map(flat)); // the Bible's usual names win even over a sign in capitals: Col is Colossians
  /* at most n of the rows [volume, row], in their order: where there are more, the volumes give one each in turn, so that the booklets of one leave room for the others */
  const inTurn = (L, n) => { const had = new Map(), turn = L.map(([s]) => { const x = had.get(s) || 0; had.set(s, x + 1); return x; }); return L.map((_, i) => i).sort((a, b) => turn[a] - turn[b] || a - b).slice(0, n).sort((a, b) => a - b).map(i => L[i][1]); };
  /* every: look among the volumes that are off or not loaded yet */
  function shelf(raw, every) {
    const q = noThe(flat(raw).replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '').replace(/([a-z])-(?=[a-z])/g, '$1 ')), typed = raw.trim(), L = []; if (q.length < 2 || q === 'the') return null;
    for (const o of SHELF) { if (every ? on.includes(o.s) : !on.includes(o.s)) continue; let rank = -1, rest = ''; const sign = o.ids.find(i => start(i.toLowerCase(), q)), full = longest(o, q), words = q.replace(/[ .:]*(?:\b(?:p|pg|page|ch|chap|chapter)[ .]*)?\d.*$/, '').replace(/[.:-]/g, ' ');
      if (full) { rank = 2; rest = q.slice(full.length); } else if (sign) { rank = o.ids.some(i => typed.startsWith(i)) && !OWN.has(sign.toLowerCase()) ? 3 : 2; rest = q.slice(sign.length); } else if (words.length > (words === q ? 1 : 2)) { rest = q.slice(words.length); rank = o.names.some(n => n.startsWith(words)) ? 1 : words.length > 2 && o.names.some(n => ` ${n}`.includes(` ${words}`)) ? 0 : -1; }
      if (rank >= 0) { const at = place(o, rest); if (at) L.push({ s: o.s, rank, ...at }); } }
    for (const o of BOOKLETS) { const n = (every ? on.includes(o.s) : !on.includes(o.s)) ? '' : longest(o, q), at = n && place(o, q.slice(n.length)); if (at) L.push({ s: o.s, rank: /\d/.test(n) ? 2 : 1, ...at }); } // “Supplement” may be meant as a word
    if (!L.length) return null; L.sort((a, b) => b.rank - a.rank); const best = L[0].rank, from = L.filter(x => x.rank === best).map(x => x.s), there = L.filter(x => best < 2 || x.rank > 1).filter(x => !x.bare); if (!there.length) return { rank: best, books: L.filter(x => x.bare), from };
    const good = there.filter(x => !x.msg), top = good.length ? good : there.filter(x => x.rank === best), most = top.length > 1 ? 8 : Infinity, rows = inTurn(top.flatMap(x => [x.out, ...x.more || []].map(r => [x.s, r])), most), also = top.flatMap(x => (x.also || []).map(r => [x.s, r])); return { rank: best, place: true, from, exactPage: top.every(x => x.exactPage), also: also.map(x => x[1]), out: [...rows, ...inTurn(also, most - rows.length)], msg: good.length ? undefined : top.slice(0, 2).map(x => x.msg).join(' ') };
  }
  /* What stands at a place of a volume or of one of its booklets: { out, more: the same place in its other booklets, also: what may be meant too, msg, bare: no place was typed } */
  function place(o, rest) {
    const { s, b, part } = o, B = D.books[b], t = rest.replace(/^[ .:]+/, ''), booklet = x => longest(x, t) || start(x.no || '-', t) && x.no, inner = !part && BOOKLETS.find(x => x.s === s && booklet(x)); if (inner) return place(inner, t.slice(booklet(inner).length)); // “T5 No. 32 p 45”
    const named = part ? `${part.n} in ${B.n}` : B.n, home = part ? { type: 'chap', b, c: part.c + 1, part: part.n } : { type: 'book', b }, several = L => ({ out: L[0], more: L.slice(1) }), rooms = part ? [part] : PARTS[s]; let m; if (/^(?:p(?:a(?:ge?)?|g)?|c(?:h(?:a(?:p(?:t(?:er?)?)?)?)?)?)?$/.test(t)) return { out: home, bare: true }; // also “page” and “chapter” half typed
    const from = SRC[s].from, pg = V.get(s)?.vol.pg || [], pages = rooms.map(r => { let lo = 0, hi = 0; for (let p = r.from - from; p < r.to - from; p++) if (pg[p]) { lo ||= pg[p]; hi = Math.max(hi, pg[p]); } return { r, lo, hi }; }).filter(x => x.hi), row = (p, ...page) => ({ type: 'verse', v: from + p, page }), who = L => L.length > 1 ? `in any part of ${named}` : `of ${L[0].r.n && !part ? `${L[0].r.n} in ` : ''}${named}`, many = n => `${n === 1 ? 'one' : NUM[n]?.toLowerCase() || fmt(n)} paragraph${n === 1 ? ' begins' : 's begin'}`;
    /* paragraph i of those that begin on a page, in each booklet: { rows, good: they are what was asked for, say }. Where no booklet has so many, the first of the page; where none begins there, the last one before it with the place it has itself: such pages are often pictures or blank, so nobody can say that it runs over them. null: the book has no such page. 0 is no page: in pg it marks a paragraph whose page is not known */
    const onPage = (no, i) => {
      if (no < 1) return null; const all = pages.map(x => { const L = []; let over = -1, n = 0; for (let p = x.r.from - from; p < x.r.to - from; p++) { const q = pg[p]; if (q === no) L.push(p); else if (q && q < no) { n = over >= 0 && pg[over] === q ? n + 1 : 1; over = p; } } return { ...x, L, over, n }; }), good = all.filter(x => x.L[i - 1] !== undefined), some = all.filter(x => x.L.length), near = all.filter(x => x.over >= 0 && no <= x.hi), top = Math.max(...some.map(x => x.L.length));
      if (good.length) return { good: true, rows: good.map(x => row(x.L[i - 1], no, i)) }; if (some.length) return { rows: some.map(x => row(x.L[0], no, 1)), say: `${some.length > 1 ? `At most ${many(top)}` : many(top)[0].toUpperCase() + many(top).slice(1)} on page ${no} ${who(some)}.` };
      return near.length ? { rows: near.map(x => row(x.over, pg[x.over], x.n)), say: `No paragraph begins on page ${no} ${who(near)}. The one${near.length > 1 ? 's' : ''} before it:` } : null; };
    if (m = /^(?:p(?:age|g)?[. ]*(\d+)|(\d+)(?=\.\d))(?:\.(\d+)|[ :]+(?:par(?:agraph|a)?[. ]*)?(\d+))?$/.exec(t)) { const no = +(m[1] || m[2]), i = +(m[3] || m[4] || 1), P = onPage(no, i), C = m[2] && place(o, `${no}:${i}`), also = C && !C.msg ? [C.out, ...C.more].filter(x => !P?.rows.some(y => y.v === x.v)) : []; // “DA 22.1” is page 22, the first paragraph that begins there, for readers who cite her pages; chapter 22, paragraph 1, comes after it
      if (P) return { ...several(P.rows), also, msg: P.say };
      return also.length ? several(also) : { out: home, msg: pages.length ? `The paragraphs of ${named} begin on pages ${Math.min(...pages.map(x => x.lo))} to ${Math.max(...pages.map(x => x.hi))}${pages.length > 1 ? ', counted anew in each part' : ''}.` : `The pages of ${named} are not known.` }; }
    m = /^(?:c(?:h(?:ap(?:ter)?)?)?[. ]*)?(\d+)(?:(?: ?: ?| )(?:par(?:agraph|a)?[. ]*)?(\d+)(?: ?- ?\d*)?|-\d*)?$/.exec(t); if (!m) return null; const [c0, c1] = part ? [part.c, part.end] : [0, B.c.length], nos = Array.from({ length: c1 - c0 }, (_, i) => B.ct ? String(B.ct[c0 + i][0]) : String(i + 1)), nums = nos.filter(x => /^\d+$/.test(x)), L = nos.flatMap((x, i) => x === m[1] ? [c0 + i] : []), chap = c => ({ type: 'chap', b, c: c + 1 }); // booklets may each have a chapter 1
    const P = m[2] ? null : onPage(+m[1], 1), alone = /^\d+$/.test(t), one = !(P?.rows.length > 1); if (!L.length) { const has = !nums.length ? `The chapters of ${named} have no numbers.` : +m[1] && +m[1] <= nums.length ? `No chapter of ${named} has the number ${m[1]}.` : `${named} has ${nums.length === 1 ? 'one chapter' : `${nums.length} chapters`}.`; return P?.good || P && alone ? { ...several(P.rows), exactPage: alone && P.good, msg: `${has} ${P.good ? `The first paragraph${one ? ' that begins' : 's that begin'} on page ${m[1]}${one ? '' : ', one for each part that has it'}:` : `No paragraph begins on page ${m[1]}. The one${one ? '' : 's'} before it:`}` } : { out: home, msg: has }; }
    if (!m[2]) return { ...several(L.map(chap)), also: P?.good && alone ? P.rows : [] }; // “DA 22” may be the page too
    const p = +m[2], fit = L.filter(c => p && p <= B.c[c]), top = Math.max(...L.map(c => B.c[c]));
    return fit.length ? several(fit.map(c => ({ type: 'verse', v: D.verseStart[D.chapStart[b] + c] + p - 1 }))) : { ...several(L.map(chap)), msg: `${L.length > 1 ? 'The longest chapter' : 'Chapter'} ${m[1]} of ${named} has ${top === 1 ? 'one paragraph' : `${top} paragraphs`}.` };
  }
  /* Chapters of her books by title, as [0, row]: the title is what was typed; [1, row]: it begins so; [2, row]: it has the words in a row. Marks, hyphens and a the or a in front do not matter.
     From four letters on, at most four rows. After the title or sign of a volume (“GC introduction”) only its own chapters are meant */
  const heading = s => flat(s).replace(/[.:-]+/g, ' ').replace(/ +/g, ' ').trim().replace(/^(?:the|an?) /, ''), size = s => s.replace(/[^a-z]/g, '').length;
  const titlesOf = o => o.titles ||= (D.books[o.b].ct || []).map(x => heading(x[1] || ''));
  function chaptersBy(raw) {
    const q = heading(raw), L = []; if (!vols.length || size(q) < 4) return L; const fit = (t, x, words) => t === x ? 0 : t.startsWith(x) ? 1 : words && ` ${t} `.includes(` ${x} `) ? 2 : 3;
    for (const o of SHELF) { if (!on.includes(o.s)) continue; const sign = [...o.ids.map(i => i.toLowerCase()), ...o.names].filter(n => q.startsWith(n + ' ')).sort((a, b) => b.length - a.length)[0], own = sign && heading(q.slice(sign.length));
      titlesOf(o).forEach((t, i) => { if (!t) return; const r = Math.min(fit(t, q, true), own ? fit(t, own, size(own) > 3) : 3); if (r < 3) L.push([r, { type: 'chap', b: o.b, c: i + 1 }]); }); }
    return L.sort((a, b) => a[0] - b[0]).slice(0, 4);
  }
  /* Volumes and chapters whose title was typed with a slip (“steps to crist”, “desire of the ages 22.1”), the nearest first: up to two letters wrong, one in a short title */
  function slips(raw) {
    const strip = s => ` ${s}`.replace(/ (?:the|an?)(?= )/g, '').trim(), q = heading(raw), whole = noThe(flat(raw)), L = [];
    /* the title, or the title and a place; the first number may belong to the title (“testimonys 2 3:1”). A wrong number is no slip: it is another volume */
    const tries = [[q, ''], ...[/^(.*?[a-z] \d+)((?: (?:p|pg|page|ch|chap|chapter))? \d[\d .:]*)$/, /^(.*?[a-z])((?: (?:p|pg|page|ch|chap|chapter))? \d[\d .:]*)$/].map(x => x.exec(whole)).filter(Boolean).map(m => [heading(m[1]), m[2]])], digits = s => String(s.match(/\d+/g)); if (!vols.length || size(q) < 5) return L;
    const far = (a, t) => { const x = strip(a), max = x.length > 8 ? 2 : 1, d = Math.min(near(x, strip(t), max), near(a, t, max), near(a, `the ${t}`, max)); return d > max ? 9 : d; }; // without the small words, as it is, and with a the in front (“thee desire of ages”)
    // Heading normalization removes articles. Recover a single typo in a
    // printed “A” or “An” only when the rest is exactly the chapter title.
    const shortArticle = (o, i, t) => { const m = /^(an?) /.exec(flat(D.books[o.b].ct[i][1])), lead = /^([a-z]+) (.+)$/.exec(q); return m && lead && lead[2] === t ? near(lead[1], m[1], 1) : 9; };
    for (const o of SHELF) { if (!on.includes(o.s)) continue; for (const [x, rest] of tries) { const d = Math.min(9, ...o.names.filter(n => digits(n) === digits(x)).map(n => far(x, n))), at = d < 9 && (place(o, rest) || { out: { type: 'book', b: o.b } }); if (at) for (const r of [at.out, ...at.more || []]) L.push([d, r]); if (at) break; } titlesOf(o).forEach((t, i) => { const d = t ? Math.min(far(q, t), shortArticle(o, i, t)) : 9; if (d < 9) L.push([d + .5, { type: 'chap', b: o.b, c: i + 1 }]); }); }
    return L.sort((a, b) => a[0] - b[0]).slice(0, 4).map(x => x[1]);
  }
  /* The sources that are off and have a family (homes), or what was typed (elsewhere): that very spelling, or else a word whose headword it is. The Bible is always known, her books once they are loaded */
  const shutNow = () => SRC.map((_, s) => s).filter(s => !on.includes(s) && (s < 2 || V.has(s))), uses = (s, k) => (s < 2 ? T[s].total : V.get(s).tot)[k] > 0, homes = k => shutNow().filter(s => uses(s, k));
  function elsewhere(q, l) {
    const L = shutNow(); if (!L.length) return L; now(); if (!/[ \d-]/.test(q)) { const ids = []; spL.forEach((x, i) => { if (x === l) ids.push(i); }); const by = L.filter(s => ids.some(i => seenBy(s)[i])); if (by.length) return by; const as = low.flatMap((f, k) => f.base === l ? [k] : []); return L.filter(s => as.some(k => uses(s, k))); }
    L.forEach(runsOf); const far = pattern(q, false, true), Q = chain(q); return L.filter(s => { let n = 0; follow(s, q, Q, far, () => { n++; }); return n > 0; });
  }
  const itIsIn = off => { if (!off.length) return ''; const L = off.includes(0) && off.includes(1) ? ['the Bible'] : off.filter(s => s < 2).map(s => `the ${SRC[s].n}`); return ` It is in ${listed([...L, ...namesOf(off.filter(s => s > 1), 3 - L.length, 2, n => `${fmt(n)} more of Ellen White’s books`)])}.`; };
  /* -> { out, msg?, off?, loading? }. With a msg nothing in out is the answer, so nothing should be chosen beforehand. off = the sources that are off and would have it. loading = the volumes meant by a title that are wanted (use) but not here yet. */
  function suggest(typed) {
    const raw = cut(typed), said = raw.trim().replace(/\s+/g, ' ').replace(/^["“”'‘’]+(.+?)["“”'‘’]*$/, '$1').replace(/["“”]+$/, '').replace(/'/g, '’'); if (!raw.trim()) return { out: [] };
    const example = () => { if (nt || !ot && !vols.length) return 'John 3:16'; if (ot) return 'Genesis 3:16'; const o = SHELF.find(o => o.s === vols[0].s), page = vols[0].vol.pg?.find(x => x); return `${o.id} ${page && place(o, '2:3').msg ? `p ${page}` : '2:3'}`; };
    if (/^\d{1,3} ?[:.] ?[\d–-]*$|^\d{1,3} \d{1,3}$/.test(said)) return { out: [], msg: glue(`Add a book, such as ${example()}.`) };
    const q = tidy(raw), missing = more => `${bible ? `“${said}” is not in this translation.` : `“${said}” is not in the books you have turned on.`}${more ? ' Did you mean:' : ''}`; if (/[^\x00-\x7f]/.test(curl(raw).replace(/[^\p{L}]/gu, ''))) return { out: [], msg: missing() }; if (!q) return { out: [], msg: glue(`Type a word, a phrase, or a ${ot || nt ? 'verse' : 'place'} such as ${example()}.`) };
    const R0 = reference(raw), R = R0?.weak ? null : R0, H = vols.length ? shelf(raw) : null, sure = H?.place && H.rank > 1, hit = !(H?.rank > 1) || H.msg ? null : H.place ? H.out : H.books.filter(x => x.rank > 1).map(x => x.out), titles = chaptersBy(raw), CH = titles.map(x => x[1]); // hit: what the full title or the sign of a volume leads to
    // “SG4 1” can name Song of Songs 4:1 and a printed page even though SG4 starts at chapter 22.
    if (sure && H.exactPage && R && !R.msg) return { out: H.rank > 2 ? [...H.out, ...R.out] : [...R.out, ...H.out] };
    if (R && (R.msg || R.out[0].type !== 'book')) return hit ? { out: R.msg ? hit : H.rank > 2 ? [...hit, ...R.out] : [...R.out, ...hit] } : R.msg && sure ? H.rank > 2 || H.out[0].type !== 'book' ? { out: H.out, msg: glue(H.msg) } : { out: [...R.out, ...H.out], msg: glue(`${R.msg} ${H.msg}`) } : R.msg ? { out: R.out, msg: glue(R.msg) } : { out: [...R.out, ...(sure ? H.also : []), ...CH] };
    if (sure) return H.msg ? { out: H.out, msg: glue(H.msg) } : { out: H.out };
    /* a place in the Testament that is off */
    let shut = null; if (!whole && !R0) { anyBook = true; const F = reference(raw); anyBook = false; if (F && !F.weak && (F.whole || F.msg || F.out[0].type !== 'book')) { const o = F.out[0], b = o.type === 'verse' ? D.bookOf[o.v] : o.b; shut = { out: [], msg: glue(`${D.books[b].n} is in the ${SRC[b < 39 ? 0 : 1].n}, which is not turned on.`), off: [b < 39 ? 0 : 1] }; if (!F.whole) return shut; } }
    const { LOW, plain } = now();
    const full = raw.trim().toLowerCase().replace(/\s+/g, ' '), label = full.includes(' (') && fam.some((f, k) => total[k] && f.h.toLowerCase().startsWith(full)), l = label ? spaced(full) : stem(spaced(q)), one = label || !/[ \d]/.test(l), exact = label ? [] : sensesOf(l, q), L = [];
    /* a spelling of this very word, in any sense; then words whose headword begins so, or that have a spelling that begins so */
    if (!/\d/.test(l)) LOW.forEach((f, i) => { if (f && !exact.includes(i) && (f.h.startsWith(l) || f.f.some(x => x.startsWith(l)))) L.push(i); }); L.sort((a, b) => total[b] - total[a]);
    const row = (i, very) => { const j = LOW[i].h.startsWith(l) ? -1 : LOW[i].f.findIndex(x => x.startsWith(l)); return { type: 'word', k: i, n: total[i], via: j < 0 ? '' : sp[LOW[i].ids[j]], top: (very || LOW[i].h === l) && !(fam[i].p && q === l && plain.get(l) > total[i]), ...(vols.length && { her: her[i] }) }; }; // “on” is the little word, “On” the city
    const W = [...exact.map(i => row(i, true)), ...L.map(i => row(i, false))].slice(0, 8), top = W.filter(w => w.top), rest = W.filter(w => !w.top), B = R ? R.out : [];
    /* the phrase; not a second time where a hyphenated word already gives the same places */
    const P = !label && /[ \d-]/.test(q) ? begun(q).map(([q, n, her, shown]) => ({ type: 'phrase', q, n, ...(vols.length && { her }), shown })) : [], done = P.length && P[0].q === q, hyphen = top.some(w => done && w.n >= P[0].n && [...spelledNow(w.k), fam[w.k].h].some(s => s.includes('-') && spaced(s) === l)), ps = hyphen || R && !done ? [] : P;
    /* Her volumes: a sign in capitals stands first, a whole title after the Bible's own names, the beginning of a title before the phrases, a later word of one after them */
    const vol = r => !H?.books || label || !r && plain.has(l.split(' ')[0]) ? [] : H.books.filter(x => x.rank === r).map(x => x.out).slice(0, q.length > 5 ? 9 : 3), full3 = vol(3), full2 = vol(2), starts = vol(1), later = vol(0);
    /* The full name of a book means the book (Romans, Job); only “mark” in small letters is the ordinary word first. The word stays right below. */
    const lead = one || hyphen ? top : [], out = R?.whole && q !== 'mark' ? [...full3, ...B, ...full2, ...starts, ...top] : full2.length && B.length ? [...full3, ...B, ...full2, ...lead, ...starts] : [...full3, ...full2, ...lead, ...B, ...starts]; out.push(...ps, ...later); if (!(R?.whole || one || hyphen)) out.push(...top);
    const some = out.length + rest.length > 0, found = top.length || done || titles[0]?.[0] === 0; // found: a word, a phrase or a title is typed in full. Then chapters stand above the words that only begin so; else (“solom”) below them
    // An indexed connector such as “whether” can be a prefix suggestion for a
    // different word. Keep the exact match in disabled books discoverable.
    if (one && !found && !CH.length && !out.length && rest.length && allUnder(l).length) {
      const off = elsewhere(q, l);
      if (off.length) return { out: rest, msg: glue(`Not in the books you have turned on.${itIsIn(off)}`), off };
    }
    if (some) {
      // A newly indexed closed spelling must not hide the established
      // hyphenated reading in the selected books.
      if (l === 'lovingkindness' && top.length && vols.length) {
        const old = ELSE[0][3], O = begun(old)[0];
        if (O?.[0] === old) out.push({ type: 'phrase', q: O[0], n: O[1], her: O[2], shown: O[3] });
      }
      return { out: found ? [...out, ...CH, ...rest] : [...out, ...rest, ...CH] };
    } if (R0) return { out: [...R0.out, ...CH] }; if (H?.place && !(H.msg && CH.length)) return H.msg ? { out: H.out, msg: glue(H.msg) } : { out: [...H.out, ...CH] }; if (shut && !CH.length) return shut;
    const old = ELSE.find(e => l.length > 6 && e[0].startsWith(l)); if (old) { const k = byHead.get(old[1]), P = old[2] && begun(old[2])[0], O = vols.length && old[3] && begun(old[3])[0]; if (O) out.push({ type: 'phrase', q: O[0], n: O[1], her: O[2], shown: O[3] }); if (total[k]) out.push({ type: 'word', k, n: total[k], via: '', ...(vols.length && { her: her[k] }) }); if (P) out.push({ type: 'phrase', q: old[2], n: P[1], ...(vols.length && { her: P[2] }), shown: P[3] }); }
    const off = elsewhere(q, l), known = off.length > 0 && one && spL.flatMap((x, i) => x === l && total[spK[i]] ? [spK[i]] : []); // known: the word is in a book that is off, and other spellings of it are here (loveth, love)
    if (!out.length && one && l.length > 3 && (bible || !off.length)) { const max = l.length > 6 ? 2 : 1, C = [], have = kinds(l); LOW.forEach((f, i) => { if (!f) return; let d = 9; for (const j of f.ids) if (Math.abs(spL[j].length - l.length) <= max) d = Math.min(d, near(l, spL[j], max, have, kindsOf[j] ??= kinds(spL[j]))); if (d <= max) C.push([d, i]); }); C.sort((a, b) => a[0] - b[0] || total[b[1]] - total[a[1]]); for (const [, i] of C.slice(0, 4)) out.push({ type: 'word', k: i, n: total[i], via: '', ...(vols.length && { her: her[i] }) }); }
    if (known && !out.length) for (const k of new Set(known)) out.push({ type: 'word', k, n: total[k], via: '', ...(vols.length && { her: her[k] }) });
    if (CH.length) { // A near-complete shared title should still offer the volume.
      const qh = heading(raw), shared = SHELF.filter(o => CH.some(c => c.b === o.b)).filter(o => o.names.some(n => { const h = heading(n); return h.startsWith(qh) && h.length > qh.length && h.length - qh.length <= 2 && size(qh) >= 12 && titlesOf(o).includes(h); }));
      return { out: [...shared.map(o => ({ type: 'book', b: o.b })), ...CH, ...out] };
    }
    out.push(...slips(raw));
    const away = shelf(raw, true), titled = () => { const A = [...new Set(away.from)], late = A.filter(s => want.includes(s)), L = A.filter(s => !want.includes(s)), say = [L.length && `${bookNames(L)} ${L.length === 1 ? 'is' : 'are'} not turned on.`, late.length && `${bookNames(late)} ${late.length === 1 ? 'has' : 'have'} not loaded yet.`].filter(Boolean).join(' '); return { out, msg: bible && !late.length ? missing(out.length) : `${say}${out.length ? ' Did you mean:' : ''}`, ...(L.length && { off: L }), ...(late.length && { loading: late }) }; }; if (away?.rank > 1 && !one) return titled();
    if (off.length) return { out, msg: glue(`Not in the books you have turned on.${itIsIn(off)}${out.length ? ' Did you mean:' : ''}`), off };
    if (away?.rank > 0) return titled();
    return { out, msg: missing(out.length) };
  }
  if (LIBW) setLibraryWords(LIBW); else apply();
  return { fam, look, word, phrase, suggest, together, tokens, name, byHead, part: partOf, heading: headingOf, titles: bookNames, setLibraryWords, addVolume, addVolumeSoon, warm, use, counts: s => V.get(s)?.tot, has: s => s < 2 || V.has(s), text: textOf, page: star => volOf(star)?.vol.pg?.[star - volOf(star).from] || 0, notes, cites, citedIn, length, citedBy, citedN, wide,
    /* these follow what is on: uses of each family, those in her books, verses and paragraphs with it, counted words, families that are found, sources */
    get total() { return total; }, get her() { return her; }, get df() { return vols.length ? dfB.map((x, k) => x + dfH[k]) : dfB; }, get count() { return on.reduce((a, s) => a + (s < 2 ? T[s].n : V.get(s).words), 0); }, get families() { return total.reduce((a, x) => a + (x > 0), 0); }, get sources() { return on.slice(); } };
}
