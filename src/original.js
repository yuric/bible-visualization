/* The Hebrew and the Greek text: every word numbered, every count, link and search for one exact word.
   createOriginal(D, X, buf, EN, code) -> the same shape as createIndex in words.js
   buf = the unzipped heb.gz or grk.gz (layout in tools/index/README.md), EN = the English index, code = 'heb' or 'grk'. */
function createOriginal(D, X, buf, EN, code) {
  const grk = code === 'grk', N = D.bible || D.n || D.bookOf.length, u8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf), dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength), dec = new TextDecoder(), up4 = x => (x + 3) & ~3;
  let at = 4, len = dv.getUint32(0, true); const J = JSON.parse(dec.decode(u8.subarray(at, at + len))); at = up4(at + len); len = dv.getUint32(at, true); at += 4;
  const { first, n: count } = J, end = first + count, lex = J.lex, F = lex.length, lines = dec.decode(u8.subarray(at, at + len)).split('\n'); at = up4(at + len);
  const n = (u8.byteLength - at) >> 1, id = (u8.byteOffset + at) % 2 ? new Uint16Array(u8.slice(at).buffer, 0, n) : new Uint16Array(u8.buffer, u8.byteOffset + at, n);
  const TXT = Array(N).fill(''); for (let i = 0; i < count; i++) TXT[first + i] = lines[i];
  const LANG = grk ? 'Greek' : 'Hebrew', PART = grk ? 'Greek New Testament' : 'Hebrew Old Testament', langOf = k => fam[k].aram ? 'Aramaic' : LANG;
  /* num = the Strong's number to print, '' where the key is this page's own (G2112b); en = every English word it becomes, ph = its renderings of several words */
  const fam = lex.map(([key, h, tr, m, kind, en, ph]) => ({ h, key, num: /\d$/.test(key) ? key : '', tr, m, p: kind[0] === 'n' ? 1 : 0, fn: kind[0] === 'f' ? 1 : 0, aram: kind.endsWith('a') ? 1 : 0, en, ph: ph || [] }));
  const name = k => fam[k].h, byKey = new Map(); fam.forEach((f, i) => byKey.set(f.key, i));
  // ---------- one pass over the text: where each word stands. A name of several words (Bethel) is one word: `on` marks its later parts
  const on = new Uint8Array(n); { let p = 0; for (const d of J.join || []) on[p += d] = 1; }
  const vOff = new Uint32Array(N + 1), tS = new Uint16Array(n), tE = new Uint16Array(n), total = new Uint32Array(F), df = new Uint32Array(F), last = new Int32Array(F).fill(-1); let c = 0;
  for (let v = 0; v < N; v++) {
    vOff[v] = c; const t = TXT[v], L = t.length; if (!L) continue;
    for (let i = 0, s = 0; i <= L; i++) { const x = i < L ? t.charCodeAt(i) : 32; if (x !== 32 && x !== 0x5BE) continue; if (i > s) { tS[c] = s; tE[c] = i; const k = id[c] - 1; if (k >= 0 && !on[c]) { total[k]++; if (last[k] !== v) { last[k] = v; df[k]++; } } c++; } s = i + 1; }
  }
  vOff[N] = c; if (c !== n) console.error(`${code}: ${c} words in the text, ${n} numbers`);
  const pOff = new Uint32Array(F + 1); for (let i = 0; i < F; i++) pOff[i + 1] = pOff[i] + total[i];
  const pTok = new Uint32Array(pOff[F]), fill = pOff.slice(); for (let i = 0; i < n; i++) if (id[i] && !on[i]) pTok[fill[id[i] - 1]++] = i;
  const stop = i => { while (i + 1 < n && on[i + 1]) i++; return tE[i]; };
  /* numbered words of one verse: [start, end, word] */
  const tokens = v => { const L = []; for (let i = vOff[v]; i < vOff[v + 1]; i++) if (id[i] && !on[i]) L.push([tS[i], stop(i), id[i] - 1]); return L; };
  /* the language of one verse: 'Greek', 'Hebrew', 'Aramaic', or 'part' where a verse begins in Hebrew and goes on in Aramaic (Daniel 2:4); '' outside this Testament */
  const tongue = v => v < first || v >= end ? '' : grk ? LANG : J.part.includes(v) ? 'part' : J.aram.some(([a, c]) => v >= a && v < a + c) ? 'Aramaic' : LANG;
  // ---------- spelling: without vowels, accents, capitals and final forms
  const FIN = { 'ך': 'כ', 'ם': 'מ', 'ן': 'נ', 'ף': 'פ', 'ץ': 'צ' }, bare = grk ? s => s.normalize('NFD').replace(/[^\u0370-\u03ff]/g, '').toLowerCase().replace(/ς/g, 'σ') : s => s.replace(/[^א-ת]/g, '').replace(/[ךםןףץ]/g, x => FIN[x]);
  /* one spelling, however the sentence bends it: Greek grave for acute, a second accent, the capital of a first word; Hebrew the dot in the first letter (not in ו, where it is the vowel u) */
  const acute = s => s.normalize('NFD').replace(/\u0300/g, '\u0301').replace(/([\u0301\u0342].*)\u0301/, '$1').normalize('NFC'), same = grk ? (s, p) => p ? acute(s) : acute(s).toLowerCase() : s => s.replace(/^([א-הז-ת][\u05b0-\u05bb]?)\u05bc/, '$1');
  // ---------- one word or phrase, ready for the page
  const ref = D.ref, fmt = x => x.toLocaleString('en-US'), CAP = 2900, EITHER = 1500, made = new Map();
  function keep(k, w) { made.set(k, w); if (made.size > 40) made.delete(made.keys().next().value); return w; }
  function word(k) {
    if (made.has(k)) return made.get(k); const f = fam[k], cnt = new Map(), mask = new Map(), raw = new Map(), S = new Map(), who = [];
    for (let p = pOff[k], v = first; p < pOff[k + 1]; p++) { const i = pTok[p]; while (vOff[v + 1] <= i) v++; const s = TXT[v].slice(tS[i], stop(i)); let r = raw.get(s); if (!r) { const key = same(s, f.p); let e = S.get(key); if (!e) S.set(key, e = { i: S.size, n: 0, g: 0, as: [] }); raw.set(s, r = { s, e, n: 0 }); e.as.push(r); } r.n++; r.e.n++; who.push([v, r.e]); cnt.set(v, (cnt.get(v) || 0) + 1); }
    const all = [...S.values()].sort((a, b) => b.n - a.n || a.i - b.i); all.forEach((e, g) => { e.g = g; }); for (const [v, e] of who) { const m = mask.get(v); if (m) m.push(e.g); else mask.set(v, [e.g]); }
    const label = e => { const L = e.as.sort((a, b) => b.n - a.n); if (!grk) return L[0].s; const low = !f.p && L.find(x => x.s[0] === x.s[0].toLowerCase()); return acute((low || L[0]).s); };
    const top = all.slice(0, all.length > 9 ? 8 : 9), nTop = top.reduce((a, e) => a + e.n, 0), orig = top.map(e => ({ name: label(e), lang: '', n: e.n, gs: new Set([e.g]), d: '' }));
    if (nTop < total[k]) orig.push({ name: 'other', lang: '', n: total[k] - nTop, gs: new Set(all.slice(top.length).map(e => e.g)), d: `${fmt(all.length - top.length)} rarer spellings.` });
    const spans = v => { const L = []; for (let i = vOff[v]; i < vOff[v + 1]; i++) if (id[i] === k + 1 && !on[i]) L.push([tS[i], stop(i)]); return L; };
    return keep(k, finish({ k, name: f.h, tr: f.tr, m: f.m, key: f.key, num: f.num, aram: f.aram, lang: langOf(k), fn: f.fn, p: f.p, note: '', head: f.h, forms: '', spellings: all.length, cnt, mask, orig, spans, ...english(k) }));
  }
  /* What a word becomes in English: en = [English word, text, places] with renderings such as “loving devotion” as one entry; main = the English word it mostly becomes, or null (אֵת has none); twice = one place can count under two entries */
  function english(k) {
    const f = fam[k], left = new Map(f.en), L = []; for (const [t, c, F] of f.ph) { L.push([F[0], t[0].toUpperCase() + t.slice(1), c]); for (const i of F) left.set(i, left.get(i) - c); }
    for (const [i, c] of left) if (c > 0) L.push([i, EN.name(i), c]); L.sort((a, b) => b[2] - a[2]); const en = L.slice(0, 7).filter(e => e[2] >= L[0][2] * .02 && (e[2] > 1 || L[0][2] < 10));
    return { en, main: f.en.length && f.en[0][1] * 4 >= total[k] ? f.en[0][0] : null, twice: en.reduce((a, e) => a + e[2], 0) > total[k] };
  }
  // ---------- several words in a row, without vowels and accents
  let seq = null; const words = () => { if (seq) return seq; const ids = new Map(), S = new Uint32Array(n), raw = new Map(); let c = 0; for (let v = first; v < end; v++) for (const t = TXT[v]; c < vOff[v + 1]; c++) { const s = t.slice(tS[c], tE[c]); let x = raw.get(s); if (x === undefined) { const b = bare(s); x = ids.get(b); if (x === undefined) ids.set(b, x = ids.size); raw.set(s, x); } S[c] = x; } return seq = { ids, S }; };
  function phrase(q) {
    const P = String(q).trim().split(/[\s־]+/).map(bare).filter(Boolean); if (!P.length) return null; const k = 'p:' + P.join(' '); if (made.has(k)) return made.get(k);
    const { ids, S } = words(), I = P.map(x => ids.get(x)), m = I.length, cnt = new Map(), hit = new Map(); if (I.includes(undefined)) return null; let as = '';
    for (let v = first; v < end; v++) for (let i = vOff[v], z = vOff[v + 1] - m; i <= z; i++) { let j = 0; while (j < m && S[i + j] === I[j]) j++; if (j < m) continue; if (!as) as = TXT[v].slice(tS[i], tE[i + m - 1]); cnt.set(v, (cnt.get(v) || 0) + 1); (hit.get(v) || hit.set(v, []).get(v)).push([tS[i], tE[i + m - 1]]); i += m - 1; }
    if (!cnt.size) return null;
    return keep(k, finish({ k, name: as, tr: '', m: '', key: '', num: '', aram: 0, lang: LANG, fn: 0, p: 0, note: '', head: as, phrase: true, forms: '', spellings: 0, cnt, mask: new Map([...cnt].map(([v, c]) => [v, Array(c).fill(255)])), orig: [], spans: v => hit.get(v) || [], en: [], main: null, twice: false }));
  }
  function finish(w) {
    const { cnt } = w, has = new Uint8Array(N), per = new Uint32Array(66), perV = new Uint32Array(66), hits = new Map(); let t = 0, ot = 0, one = N; w.kin = []; w.fore = new Set(); w.foretold = [];
    for (const [v, c] of cnt) { has[v] = 1; per[D.bookOf[v]] += c; perV[D.bookOf[v]]++; t += c; if (v < D.ot) ot += c; if (v < one) one = v; hits.set(v, Math.min(1.5, .75 + .25 * c)); }
    Object.assign(w, { per, hits, total: t, verses: cnt.size, books: per.reduce((a, x) => a + !!x, 0), ot, nt: t - ot });
    const strong = L => L.sort((x, y) => y[3] - x[3] || x[0] - y[0] || x[1] - y[1]), both = [], any = [], { off, to } = X, edge = (a, q) => [a, to[q], X.w[q], X.votes[q]];
    for (let a = 0; a < N; a++) for (let q = off[a], z = off[a + 1], h = has[a]; q < z; q++) if (h && has[to[q]]) both.push(edge(a, q));
    const either = both.length < 150; if (either) for (let a = 0; a < N; a++) for (let q = off[a], z = off[a + 1], h = has[a]; q < z; q++) if (h || has[to[q]]) any.push(edge(a, q));
    const full = strong(either ? any : both), q = `“${w.head}”`; w.q = q; w.full = full; w.either = either; w.rule = `${either ? 'either verse has' : 'both verses have'} ${q}`;
    const lim = either ? EITHER : CAP, what = either ? `links to verses with ${q}` : `links between two verses that both have ${q}`; w.capped = full.length > lim; w.threads = full.slice(0, lim).map(e => [e[0], e[1], Math.min(1, e[2] / 230)]);
    /* What the lines show when n lines are drawn, for `total` links that fit the filter; the same words as in words.js */
    w.sayThreads = (n, total) => {
      const all = total === 1 ? `the one ${what.replace('links', 'link').replace('verses with', 'a verse with')}` : n < total ? `the strongest ${fmt(n)} of ${fmt(total)} ${what}` : `all ${fmt(total)} ${what}`;
      const s = !total ? 'no verse links touch this one.' : !n ? 'no lines are drawn.' : total === 1 ? 'the line shows its one link.' : n === 1 ? `the line shows the strongest of ${fmt(total)} ${what}.` : `lines show ${all}.`;
      return total < full.length ? `With this filter, ${s}` : s[0].toUpperCase() + s.slice(1); };
    w.threadSay = w.sayThreads(w.threads.length, full.length);
    let P = any.filter(e => e[0] < D.ot && e[1] >= D.ot); if (!either) { P = []; for (let a = 0; a < D.ot; a++) for (let q = off[a], z = off[a + 1], h = has[a]; q < z; q++) if (to[q] >= D.ot && (h || has[to[q]])) P.push(edge(a, q)); strong(P); }
    w.pairBoth = false; w.pairs = P.map(e => [e[0], e[1]]); w.say = facts(w, perV, one); return w;
  }
  /* about the books of this language only */
  function facts(w, perV, one) {
    const B = D.books, S = [], R = [...w.per].map((c, b) => [c, b]).filter(x => x[0]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    if (w.total === 1) return `Only in ${ref(one)}.`; if (w.verses === 1) return `Only in ${ref(one)}, ${w.total === 2 ? 'twice' : fmt(w.total) + ' times'}.`;
    if (R.length === 1) S.push(`Only in ${B[R[0][1]].n}.`); else if (R[0][0] > R[1][0]) S.push(`${B[R[0][1]].n} has it most, ${fmt(R[0][0])} times.`); else if (R[0][0] > 1 && (!R[2] || R[2][0] < R[0][0])) S.push(`${B[R[0][1]].n} and ${B[R[1][1]].n} have it most, ${fmt(R[0][0])} times each.`);
    if (w.total >= 40) { let b = -1, m = 0; for (let i = 0; i < 66; i++) if (perV[i] >= 5 && perV[i] / D.bookLen[i] > m) { m = perV[i] / D.bookLen[i]; b = i; } if (b >= 0 && b !== R[0][1] && m >= .05 && m > 3 * w.verses / count) S.push(`In ${B[b].n} it is in ${fmt(perV[b])} of ${fmt(D.bookLen[b])} verses.`); }
    S.push(`First in ${ref(one)}.`); return S.join(' ');
  }
  /* words that share verses with this one more often than chance (log-likelihood), function words left out */
  function together(w) {
    if (w.mates) return w.mates; const co = new Map(), skip = new Set([w.k]), A = w.verses, T = count; if (w.phrase) { const v = w.cnt.keys().next().value; for (const [s, e] of w.spans(v)) for (const t of tokens(v)) if (t[0] >= s && t[1] <= e) skip.add(t[2]); }
    for (const v of w.cnt.keys()) { const seen = new Set(); for (let i = vOff[v]; i < vOff[v + 1]; i++) if (id[i]) seen.add(id[i] - 1); for (const k of seen) if (!fam[k].fn && !skip.has(k)) co.set(k, (co.get(k) || 0) + 1); }
    const h = (o, e) => o > 0 ? o * Math.log(o / e) : 0, out = [];
    for (const [k, o] of co) { const B = df[k], e = A * B / T; if (o < 3 || o <= e * 1.5) continue; out.push([k, o, 2 * (h(o, e) + h(A - o, A - e) + h(B - o, B - e) + h(T - A - B + o, T - A - B + e))]); }
    return w.mates = out.sort((a, b) => b[2] - a[2]).slice(0, 12).sort((a, b) => b[1] - a[1] || b[2] - a[2]);
  }
  // ---------- search: the script, a transliteration, a number, an English meaning, a reference
  /* transliterations in one plain alphabet; where readers write one sound in several ways, `ask` tries each */
  const flat = s => s.toLowerCase().normalize('NFC').replace(/š/g, 'sh').replace(/ṣ/g, 'ts').replace(/[əĕ]/g, 'E').normalize('NFD').replace(/[^a-zE]/g, '');
  const plainH = s => s.replace(/tz|ts/g, 'C').replace(/sh/g, 'S').replace(/th/g, 't').replace(/ph|f/g, 'p').replace(/ow/g, 'o').replace(/ayi|ai/g, 'ay').replace(/ei/g, 'e').replace(/v/g, 'w').replace(/q/g, 'k').replace(/(.)\1+/g, '$1').replace(/(.)h$/, '$1'), plainG = s => s.replace(/kh/g, 'ch').replace(/f/g, 'ph').replace(/rh/g, 'r').replace(/[vw]/g, 'u').replace(/c(?!h)/g, 'k').replace(/j/g, 'i').replace(/(.)\1+/g, '$1');
  const plain = grk ? plainG : plainH;
  const ask = q => { let A = [flat(q)]; const fork = (rx, ...to) => { A = A.flatMap(s => s.search(rx) >= 0 ? to.map(t => s.replace(rx, t)) : [s]); }; if (grk) fork(/(?<![aeo])u/g, 'u', 'y'); else { fork(/tz|ts/g, 'ts', 's'); fork(/[ck]h/g, 'h', 'k'); fork(/c/g, 'k'); fork(/v/g, 'w', 'b'); } return [...new Set(A.map(plain))].filter(Boolean); };
  let keys = null; const table = () => keys ||= fam.map(f => { const t = flat(f.tr), a = plain(t.replace(/E/g, 'e')); return { s: bare(f.h), a, b: plain(t.replace(/E/g, '')), c: grk && a[0] === 'h' ? a.slice(1) : a.replace(/C/g, 's') }; });
  let forms = null; const spelled = () => { if (forms) return forms; const M = new Map(), raw = new Map(); for (let v = first, i = 0; v < end; v++) for (const t = TXT[v]; i < vOff[v + 1]; i++) if (id[i] && !on[i]) { const s = t.slice(tS[i], tE[i]); let m = raw.get(s); if (!m) { const b = bare(s); m = M.get(b); if (!m) M.set(b, m = new Map()); raw.set(s, m); } const k = id[i] - 1; m.set(k, (m.get(k) || 0) + 1); } return forms = M; };
  const byHead = new Map(); fam.forEach((f, i) => { for (const h of [bare(f.h), f.tr.toLowerCase(), f.tr.normalize('NFD').toLowerCase().replace(/[^a-z]/g, '')]) if (h && !byHead.has(h)) byHead.set(h, i); });
  const script = grk ? /[\u0370-\u03ff\u1f00-\u1fff]/ : /[א-ת]/, other = grk ? /[א-ת]/ : /[\u0370-\u03ff\u1f00-\u1fff]/, ours = grk ? 'G' : 'H', number = q => /^([GH]?)\s*0*(\d+)([a-z]?)$/i.exec(q);
  const best = L => L.length ? L.reduce((a, b) => (fam[b].fn - fam[a].fn || total[a] - total[b]) < 0 ? b : a) : -1;
  /* the word a reader means: a spelling, a number, an English meaning, a transliteration; -1 when there is none */
  const ALIAS = { H3069: 'H3068', H2941: 'H2942', H2890: 'H2889' }; // numbers whose every place now stands under another number
  const byNumber = m => { const k = (m[1] || ours).toUpperCase() + m[2] + m[3].toLowerCase(); return byKey.get(k) ?? byKey.get(ALIAS[k]) ?? -1; };
  function look(raw) {
    const q = String(raw).trim(); if (!q) return -1; const m = number(q); if (m) return byNumber(m);
    if (script.test(q)) { const s = q.normalize('NFC'), i = fam.findIndex(f => f.h === s); if (i >= 0) return i; const b = bare(q), L = []; table().forEach((t, k) => { if (t.s === b) L.push(k); }); if (L.length) return best(L); const g = spelled().get(b); return g ? [...g].sort((x, y) => y[1] - x[1])[0][0] : -1; }
    if (/\d/.test(q) || !roman(q)) return -1; const L = [...latin(q).L].sort(rank)[0]; return L && L[1].s > 2 ? L[0] : -1;
  }
  /* English spellings -> the English words that have them */
  let says = null;
  function saying() {
    if (says) return says;
    const M = new Map(), forms = EN.fam.map(f => [[f.h.replace(/ \(.*/, '')], f.f, f.fo || []]);
    // Resolve lexical headwords, forms and local spellings before indexing grammar families.
    for (const grammar of [false, true]) for (const n of [0, 1, 2]) {
      const has = new Set(M.keys());
      forms.forEach((f, i) => {
        if (Boolean(EN.fam[i].grammar) !== grammar) return;
        for (const form of f[n]) {
          const s = form.toLowerCase();
          if (has.has(s)) continue;
          const L = M.get(s);
          if (!L) M.set(s, [i]); else if (!L.includes(i)) L.push(i);
        }
      });
    }
    return says = M;
  }
  /* names and church words that this translation does not write: word -> [number, what to say of it] */
  const KNOWN = grk ? { charity: ['G26', 'older Bibles write “charity”'], 'holy ghost': ['G4151', 'older Bibles write “Holy Ghost”'], messiah: ['G5547', 'Greek for “Messiah”'] }
    : { lovingkindness: ['H2617', 'older Bibles write “lovingkindness”'], 'loving kindness': ['H2617', 'older Bibles write “lovingkindness”'], jehovah: ['H3068', 'older Bibles write “Jehovah”'], christ: ['H4899', 'the Hebrew word behind “Christ”'], alleluia: ['H1984', 'part of “Hallelujah”, praise the LORD'], halleluyah: ['H1984', 'part of “Hallelujah”, praise the LORD'] };
  const roman = q => /[a-z]/i.test(q.normalize('NFD'));
  const seg = x => x.toLowerCase().replace(/^(to|a|an|the) (?=.)/, ''), ones = x => x.replace(/s(?= |$)/g, '');
  /* Everything that Latin letters can mean. s: 6 the very transliteration, 5 its English in this translation or its dictionary meaning is what was typed, 4 one of the words behind that English word,
     3 it sounds like it (3.5 letter for letter), 2 a rarer word behind that English word, or the word stands inside the meaning, 1 it begins that way.
     how: 'english', 'meaning', 'sound' or 'begins'; note: a few words that tell why, true as they stand, or ''. e: the English words found */
  let memo = { q: null }; function latin(raw) {
    const q = String(raw).trim(); if (memo.q === q) return memo; const L = new Map(), l = q.toLowerCase().normalize('NFC').replace(/[-\s]+/g, ' ').replace(/['‘`´]/g, '’').replace(/’s$/, ''), one = seg(l), marks = /[^\x00-\x7f’]/.test(l), said = `“${q}”`;
    const put = (k, s, n, how, note, via) => { const o = L.get(k); if (!o || s > o.s || s === o.s && n > o.n) L.set(k, { s, n, how, note: note || '', via: via || '' }); };
    // the meaning
    const spellings = marks ? [] : [l, one, one.replace(/our/, 'or'), one.replace(/ /g, '-')].map(s => saying().get(s)).filter(Boolean);
    const e = spellings.find(ids => !EN.fam[ids[0]].grammar) || spellings[0] || [], C = new Map(), M = new Map(), old = KNOWN[l] || KNOWN[one];
    if (old && byKey.has(old[0])) { const k = byKey.get(old[0]); put(k, 5, total[k], 'meaning', old[1]); }
    if (!marks) {
      fam.forEach((f, k) => { f.m.split(/\s*[,;:()]\s*/).forEach((x, i) => { if (seg(x) === one && !M.has(k) && !(i && f.p)) M.set(k, i ? .05 : .5); }); for (const [t, c] of f.ph) if (ones(t.toLowerCase()) === ones(one)) C.set(k, [c, -1, t]); for (const [i, c] of f.en) if (e.includes(i)) { const o = C.get(k); if (!o || c > o[0]) C.set(k, [c, i, EN.name(i).replace(/ \(.*/, '')]); } });
      const weak = []; let top = 0; for (const k of new Set([...C.keys(), ...M.keys()])) {
        const f = fam[k], [c, i, t] = C.get(k) || [0, -1, ''], name = i >= 0 && EN.fam[i].p, tells = !c || f.m.toLowerCase().split(/[^a-z’]+/).some(x => x === one || x === t.toLowerCase()), note = tells ? '' : `“${t}” in English`, v = Math.max(c, (M.get(k) || 0) * total[k]);
        /* for a name (Jesus) half of a word's places, since translators often write a name where the text has only a verb */
        if (M.has(k) || (name ? c * 2 >= total[k] && (f.p || c > 4) : c * (f.p ? 2 : 6) >= total[k])) { top = Math.max(top, v); put(k, 5, v, c ? 'english' : 'meaning', note, tells ? '' : t); } else if (!name || f.p) weak.push([k, c, note, tells ? '' : t]);
      }
      for (const [k, c, note, t] of weak.sort((a, b) => b[1] - a[1]).filter((x, i, W) => x[1] * 8 >= W[0][1]).slice(0, 8)) put(k, !top ? 4 : c >= 3 * top ? 5 : 2, c, 'english', note, t);
    }
    // the sound
    const A = /\d|([a-z])\1\1/i.test(q) ? [] : ask(q), abc = q.normalize('NFD').toLowerCase().replace(/[^a-z]/g, ''), exact = t => t.normalize('NFD').toLowerCase().replace(/[^a-z]/g, ''), sound = `sounds like ${said}`;
    if (A.length) table().forEach((t, k) => { const f = fam[k]; if (marks && f.tr.toLowerCase().replace(/-/g, ' ') === l) put(k, 6, total[k], 'sound'); else if (A.includes(t.a) || A.includes(t.b) || A.includes(t.c)) { const x = exact(f.tr), y = x === abc || x.replace(/ow/g, 'o') === abc; put(k, y ? 3.5 : 3, total[k], 'sound', y ? '' : sound); } else if (A.some(a => t.a.startsWith(a) || t.b.startsWith(a) || t.c.startsWith(a))) put(k, 1, total[k], 'begins'); });
    /* a common word goes before a rare name of the same sound: melech is “king”, though one man was called Melech */
    const lead = [...L].sort(rank)[0]; if (lead && lead[1].s === 5 && fam[lead[0]].p) for (const [k, t] of table().entries()) if (A.includes(t.a) && total[k] > 200 * total[lead[0]]) put(k, 5.5, total[k], 'sound');
    const none = m => ![...L.values()].some(o => o.s >= m);
    if (none(2) && one.length > 3 && /^[a-z ’]+$/.test(one)) { const rx = new RegExp(`(^|[^a-z])${one}($|[^a-z])`, 'i'); fam.forEach((f, k) => { if (rx.test(f.m)) put(k, 2, total[k], 'meaning'); }); }
    if (!grk && !e.length && none(2) && A.length) {
      const bones = x => x.replace(/[aeiouE]/g, ''); if (abc.length > 2 && !/[aeiou]/.test(abc)) { const B = A.map(bones).filter(b => b.length > 1); table().forEach((t, k) => { if (B.includes(bones(t.a))) put(k, 3, total[k], 'sound', `written with the consonants ${said}`); }); }       // yhwh, dbr
      const c = abc.replace(/^(she|be|ba|bi|ha|he|le|la|li|ve|va|we|wa|mi|me|ke|ka)/, ''); if (none(2) && c !== abc && c.length > 3) { const B = ask(c); table().forEach((t, k) => { if (B.includes(t.a) || B.includes(t.b)) put(k, 3, total[k], 'sound', `“${c}” with a prefix`); }); }   // bereshit: "in" + reshit
    }
    return memo = { q, L, e, one };
  }
  const rank = (a, b) => b[1].s - a[1].s || (a[1].s === 5 ? 0 : fam[a[0]].fn - fam[b[0]].fn) || b[1].n - a[1].n || a[0] - b[0];
  const near = (a, b, max) => { if (Math.abs(a.length - b.length) > max) return 9; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const c = [i]; let lo = i; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1])); if (c[j] < lo) lo = c[j]; } if (lo > max) return 9; p = c; } return p[b.length]; };
  const row = ([k, o]) => ({ type: 'word', k, n: total[k], via: o.via, top: o.s >= 3, how: o.how, note: o.note, lang: langOf(k), aram: fam[k].aram });
  /* { out, msg }. A word has k, n, top, how and note (see latin()), and lang: 'Aramaic' tells a twin of a Hebrew word apart */
  function suggest(raw) {
    const q = String(raw).trim(), out = []; if (!q) return { out }; const m = number(q), L = new Map(), put = (k, s, n, how, note, via) => { const o = L.get(k); if (!o || s > o.s) L.set(k, { s, n, how, note: note || '', via: via || '' }); };
    const done = L => { const W = [...L].sort(rank).slice(0, 8).map(row); if (out[0]?.type === 'book' && W[0]?.top) out.unshift(W.shift()); out.push(...W); return out; };
    if (m) {
      const K = (m[1] || ours).toUpperCase(); if (K !== ours) return { out, msg: `${K}${m[2]} is the number of a ${grk ? 'Hebrew' : 'Greek'} word.` }; const p = K + m[2] + m[3].toLowerCase(), k = byNumber(m); if (k >= 0) put(k, 6, total[k], 'number'); fam.forEach((f, k) => { if (f.key.startsWith(p)) put(k, 1, total[k], 'number'); });
      return done(L).length ? { out } : { out, msg: `${p} is not in the ${PART}.` };
    }
    if (other.test(q)) return { out, msg: `This is the ${LANG} text. Type a ${LANG} word, its sound or its meaning.` };
    if (script.test(q)) {
      const b = bare(q), s = q.normalize('NFC'), P = q.split(/[\s־]+/).map(bare).filter(Boolean); if (P.length > 1) { const p = phrase(q); if (p) out.push({ type: 'phrase', q: p.name, n: p.total }); }
      table().forEach((t, k) => { if (t.s === b) put(k, fam[k].h === s ? 6 : 3, total[k], 'spelling'); else if (P.length < 2 && t.s.startsWith(b)) put(k, 1, total[k], 'begins'); });
      if (P.length < 2) { const g = spelled().get(b); if (g) for (const [k, c] of g) put(k, 2, c, 'form', `written ${q}`, q); }
      return done(L).length ? { out } : { out, msg: `“${q}” is not in the ${PART}.` };
    }
    if (!roman(q)) return { out, msg: `“${q}” is not in the ${PART}.` };
    const R = EN.suggest(q), place = o => o.type === 'verse' || o.type === 'chap' || o.type === 'book'; if (R.msg && R.out.length && R.out.every(place)) return R; // “John 3 has 36 verses.”
    out.push(...R.out.filter(place)); if (/\d/.test(q)) return out.length ? { out } : { out, msg: `“${q}” is not in the ${PART}.` };
    const { L: F, e, one } = latin(q), sure = [...F.values()].some(o => o.s >= 3), part = grk ? 'New Testament' : 'Old Testament', many = /[\s-]/.test(one);
    if (/^(hallelujah|halleluyah|alleluia)$/.test(one) && !grk) { const p = phrase('הללו יה'); if (p) { done(F); out.splice(1, 0, { type: 'phrase', q: p.name, n: p.total }); return { out }; } }
    if (many && !sure) { /* an English phrase: the words behind its words */
      const G = new Map(), W = one.split(/[\s-]+/), use = W.filter(w => saying().has(w)); for (const w of use) { let c = 0; for (const [k, o] of [...latin(w).L].sort(rank)) if (o.s >= 4 && o.how !== 'sound' && !G.has(k) && c++ < 2) { const t = fam[k].m.toLowerCase().split(/[^a-z’]+/).includes(w) ? '' : w; G.set(k, { ...o, s: 5, note: t && `“${w}” in English`, via: t }); } }
      const inEN = !!EN.phrase(q), heard = !inEN && use.length < W.length; if (heard) for (const w of W) { let c = 0; for (const [k, o] of [...latin(w).L].sort(rank)) if (o.s >= 3 && o.how === 'sound' && !G.has(k) && c++ < 2) G.set(k, { ...o, s: 5, note: `sounds like “${w}”` }); }
      out.push(...[...G].slice(0, 8).map(row).map(o => ({ ...o, top: false })));
      if (inEN) return { out, msg: `English phrases are searched in the English text.${G.size ? ` ${LANG} words behind “${q}”:` : ''}` };
      if (!out.some(place)) return { out, msg: `“${q}” is not in the ${heard ? PART : 'English text'}. Type a phrase in ${LANG} letters.${G.size ? ' Its words one by one:' : ''}` };
    }
    /* what begins that way in English too: sabb… */
    if (!many) R.out.filter(o => o.type === 'word' && !o.top && !R.msg).slice(0, 4).forEach(o => { const w = EN.name(o.k).replace(/ \(.*/, ''), k = fam.reduce((b, f, k) => { const c = f.en.find(x => x[0] === o.k)?.[1] || 0; return c && c * 6 >= total[k] && c > b[1] ? [k, c] : b; }, [-1, 0]); if (k[0] >= 0 && !F.has(k[0])) F.set(k[0], { s: 1, n: k[1], how: 'begins', note: `“${w}” in English`, via: w }); });
    done(F); const found = [...F.values()].some(o => o.how === 'english' || o.how === 'meaning' || o.s >= 5);
    if (!found && !many) {
      const here = e.reduce((a, i) => a + EN.word(i)[grk ? 'nt' : 'ot'], 0), common = !e.length && !!R.msg && !/ is not in /.test(R.msg); // common: a small linking word
      if (here || common) return { out, msg: `No single ${LANG} word stands behind “${q}”.${out.length ? ' These sound or begin like it:' : ''}` };
      if (e.length) return { out, msg: `“${q}” is not in the English ${part}.${out.length ? ' These sound or begin like it:' : ''}` };
    }
    if (out.length) return { out };
    if (q.length > 3 && !many) {
      const A = /([a-z])\1\1/i.test(q) ? [] : ask(q).filter(a => a.length > 2), max = q.length > 6 ? 2 : 1, C = []; table().forEach((t, k) => { let d = 9; for (const a of A) d = Math.min(d, near(a, t.a, max)); if (d <= max) C.push([d, k]); }); C.sort((a, b) => a[0] - b[0] || fam[a[1]].fn - fam[b[1]].fn || total[b[1]] - total[a[1]]);
      const w = R.out.find(o => o.type === 'word'), t = w && EN.name(w.k).replace(/ \(.*/, ''), D = w ? [...latin(t).L].filter(x => x[1].s >= 4 && x[1].how !== 'sound').sort(rank).slice(0, 3) : [];
      out.push(...D.map(row).map(o => ({ ...o, top: false, note: `“${t}” in English`, via: t })), ...C.filter(x => !D.some(y => y[0] === x[1])).slice(0, 4).map(([, k]) => row([k, { s: 1, how: 'sound', note: `sounds like “${q}”`, via: '' }])));
    }
    return { out, msg: `“${q}” is not in the ${PART}.${out.length ? ' Did you mean:' : ''}` };
  }
  return { code, dir: grk ? 'ltr' : 'rtl', fam, TXT, look, word, phrase, suggest, together, tokens, tongue, english, name, total, df, byHead, byKey, open: J.open, count: n, families: F, first, n: count };
}
