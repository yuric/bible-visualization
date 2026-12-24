/* Word index: finds every word of the text, groups it into its family, and answers every count on the page.
   createIndex(D, TXT, X, W, orig, foretold) -> { fam, look, word, phrase, suggest, together, ... }
   D = book and chapter layout, X = verse links, W = { fam, lex, over }, orig = one byte per counted word.
   A family has h = headword, f = spellings, fo = spellings that belong to it only in single places listed in `over`. */
function createIndex(D, TXT, X, W, orig, foretold) {
  const { fam, lex } = W, N = TXT.length, form = new Map(); fam.forEach((f, i) => f.f.forEach(s => form.set(s, i)));
  const title = s => s[0].toUpperCase() + s.slice(1).toLowerCase(), bare = h => h.replace(/ \(.*/, '');
  /* family of one word of the text, or -1 */
  const token = raw => { const s = raw.replace(/’s$/i, ''); return form.get(s) ?? form.get(s.toLowerCase()) ?? form.get(title(s)) ?? -1; };
  // ---------- one pass over the text: where each counted word stands
  let cap = 420000, tF = new Uint16Array(cap), tS = new Uint16Array(cap), tE = new Uint16Array(cap), tV = new Uint16Array(cap), n = 0;
  const vOff = new Uint32Array(N + 1), total = new Uint32Array(fam.length), df = new Uint32Array(fam.length), last = new Int32Array(fam.length).fill(-1), plain = new Map(), met = new Map(); // plain: words that are not counted, and how often each stands in the text
  const grow = a => { const b = new Uint16Array(cap); b.set(a); return b; }, letter = c => (c | 32) > 96 && (c | 32) < 123;
  const over = W.over; let at = 0, v = 0, i = 0; // `over` lists single exceptions in reading order: verse, word, family
  const meet = raw => { let m = met.get(raw); if (!m) met.set(raw, m = { k: token(raw), skip: 0 }); return m; };
  const count = (raw, s, m) => {
    let k = m.k; while (at < over.length && (over[at] < v || over[at] === v && over[at + 1] < i)) at += 3;
    if (over[at] === v && over[at + 1] === i) k = over[at + 2]; i++;
    if (k < 0) { m.skip++; return; }
    if (n === cap) { cap *= 2; tF = grow(tF); tS = grow(tS); tE = grow(tE); tV = grow(tV); }
    tF[n] = k; tS[n] = s; tV[n] = v; tE[n++] = s + raw.length; total[k]++; if (last[k] !== v) { last[k] = v; df[k]++; } };
  for (; v < N; v++) { vOff[v] = n; i = 0; const t = TXT[v], end = t.length;
    for (let p = 0; p < end; p++) { if (!letter(t.charCodeAt(p))) continue; const s = p; let hyphen = false;
      for (p++; p < end; p++) { const c = t.charCodeAt(p); if (letter(c)) continue; if ((c === 45 || c === 8217) && letter(t.charCodeAt(p + 1))) { if (c === 45) hyphen = true; } else break; }
      const raw = t.slice(s, p), m = meet(raw); if (!hyphen || m.k >= 0) count(raw, s, m); else { let q = s; for (const part of raw.split('-')) { count(part, q, meet(part)); q += part.length + 1; } } } }
  met.forEach((m, raw) => { if (m.skip) { const s = raw.toLowerCase(); plain.set(s, (plain.get(s) || 0) + m.skip); } });
  vOff[N] = n; if (orig.length !== n) console.error(`word index: ${n} counted words, ${orig.length} original-word entries`);
  const pOff = new Uint32Array(fam.length + 1); for (let i = 0; i < fam.length; i++) pOff[i + 1] = pOff[i] + total[i];
  const pTok = new Uint32Array(n), fill = pOff.slice(); for (let i = 0; i < n; i++) pTok[fill[tF[i]]++] = i;
  /* counted words of one verse: [start, end, family] */
  const tokens = v => { const L = []; for (let i = vOff[v]; i < vOff[v + 1]; i++) L.push([tS[i], tE[i], tF[i]]); return L; };
  const name = k => { const h = fam[k].h; return h[0].toUpperCase() + h.slice(1); };
  const byHead = new Map(); fam.forEach((f, i) => { const h = f.h.toLowerCase(); if (!byHead.has(h)) byHead.set(h, i); });
  /* every spelling in lower case, a hyphen read as a space, and the families that have it, the most used first */
  const spaced = s => s.replace(/-/g, ' ').toLowerCase(), LOW = fam.map(f => ({ h: spaced(f.h), base: spaced(bare(f.h)), f: [...f.f, ...(f.fo || [])].map(spaced) })), sense = new Map();
  LOW.forEach((f, i) => { for (const s of new Set([f.base, ...f.f])) (sense.get(s) || sense.set(s, []).get(s)).push(i); }); sense.forEach(L => L.length > 1 && L.sort((a, b) => total[b] - total[a]));
  /* typed with a capital, a person comes before the ordinary word: Mark, Lot, Ram */
  const person = i => fam[i].h.endsWith(' (person)'), sensesOf = (s, typed) => { const L = sense.get(s) || []; return /^[A-Z][a-z]/.test(typed) ? [...L.filter(person), ...L.filter(i => !person(i))] : L; };
  /* every verse link, strongest first, so that the links of one word need no sorting */
  const nL = X.off[N], lA = new Uint16Array(nL), lB = new Uint16Array(nL), lI = new Uint32Array(nL); { const from = new Uint16Array(nL), I = new Uint32Array(nL), byTo = (x, y) => X.to[x] - X.to[y] || x - y; let top = 0;
    for (let a = 0; a < N; a++) { const s = X.off[a], e = X.off[a + 1]; let sorted = true; for (let q = s; q < e; q++) { from[q] = a; I[q] = q; if (X.votes[q] > top) top = X.votes[q]; if (q > s && X.to[q] < X.to[q - 1]) sorted = false; } if (!sorted) I.subarray(s, e).sort(byTo); }
    const slot = new Uint32Array(top + 2); for (let q = 0; q < nL; q++) slot[top - X.votes[q] + 1]++; for (let c = 1; c < slot.length; c++) slot[c] += slot[c - 1];
    for (let q = 0; q < nL; q++) { const x = I[q], z = slot[top - X.votes[x]]++; lI[z] = x; lA[z] = from[x]; lB[z] = X.to[x]; } }
  /* tK = the Hebrew or Greek dictionary word behind each counted word, 0 for none. H3069 is H3068 with other vowels.
     A hand-made group (hesed) has its dictionary words as the 4th entry in lex; a group of several stands for itself here. */
  const ids = new Map(), idOf = key => ids.get(key) ?? (ids.set(key, ids.size + 1), ids.size), exact = key => key === 'H3069' ? 'H3068' : lex[key]?.[3]?.length === 1 ? lex[key][3][0][0] : key, groups = []; // groups: [family, dictionary word, uses]
  const tK = new Uint16Array(n); { const own = fam.map((f, k) => f.g.map(([key]) => { return idOf(exact(key)); })); for (let i = 0; i < n; i++) if (orig[i] !== 255) tK[i] = own[tF[i]][orig[i]]; }
  fam.forEach((f, k) => f.g.forEach(([key]) => { const L = lex[key]?.[3]; if (L?.length > 1) for (const [no, , c] of L) groups.push([k, no, c]); }));
  /* How else the text translates the words `keys` of family k. Neighbours that share one original word are one translation (“put to death”, “mercy seat”).
     -> key => { within: the phrase it mostly stands in, also: up to three other translations } */
  const PRO = / (I|me|my|you|your|he|him|his|she|her|it|its|we|us|our|they|them|their|the|a|an) /i;
  function others(keys, k) {
    const want = new Array(ids.size + 1).fill(''), found = new Map(); for (const key of keys.map(exact)) { want[ids.get(key)] = key; found.set(key, new Map()); }
    const add = (key, L, text, c) => { const M = found.get(key), id = L.join('+'), o = M.get(id) || M.set(id, { L, c: 0, as: new Map() }).get(id); o.c += c; if (text) o.as.set(text, (o.as.get(text) || 0) + 1); };
    for (let i = 0; i < n; i++) { const key = want[tK[i]]; if (!key) continue; const L = [tF[i]], from = i, v = tV[i], t = TXT[v];
      while (i + 1 < n && tV[i + 1] === v && tK[i + 1] === tK[i] && !L.includes(tF[i + 1]) && /^[a-z ’-]*$/i.test(t.slice(tE[i], tS[i + 1])) && t.slice(tE[i], tS[i + 1]).split(' ').length < 4) L.push(tF[++i]);
      add(key, L, L.length > 1 ? t.slice(tS[from], tE[i]) : '', 1); }
    for (const [f, no, c] of groups) if (found.has(no)) add(no, [f], '', c);
    return keysOfRow => { const M = new Map(); for (const key of new Set(keysOfRow.map(exact))) for (const [id, o] of found.get(key)) { const p = M.get(id) || M.set(id, { L: o.L, c: 0, as: new Map() }).get(id); p.c += o.c; o.as.forEach((c, t) => p.as.set(t, (p.as.get(t) || 0) + c)); }
      const all = [...M.values()].sort((a, b) => b.c - a.c), sum = all.reduce((a, o) => a + o.c, 0), said = o => [...o.as].sort((a, b) => b[1] - a[1])[0][0], mine = all.filter(o => o.L.includes(k)), my = mine.reduce((a, o) => a + o.c, 0), W = mine.find(o => o.L.length > 1 && o.c > 1 && o.c * 2 > my && !PRO.test(said(o)));
      /* a rare one may be a slip of the alignment, so it must stand three times and in more than one place of seventy, or twice where that is a good part; “show you compassion” is no translation */
      const L = all.filter(o => !o.L.includes(k) && (o.c > 2 && o.c > sum * .015 || o.c === 2 && sum <= 8) && !(o.L.length > 1 && PRO.test(said(o)))).slice(0, 3), one = L.filter(o => o.L.length === 1).map(o => o.L[0]), twin = i => [k, ...one].filter(j => LOW[j].base === LOW[i].base).length > 1;
      return { within: W ? said(W) : '', also: L.map(o => o.L.length > 1 ? said(o) : twin(o.L[0]) ? fam[o.L[0]].h : bare(fam[o.L[0]].h)) }; }; // “(untruth)” stays only beside another sense of the same spelling
  }
  // ---------- one word or phrase, ready for the page
  const ref = D.ref, nt = v => v >= D.ot, fmt = x => String(x).replace(/\B(?=(\d{3})+$)/g, ','), CAP = 2900, EITHER = 1500, FORE = new Set(['Jesus', 'Christ']);
  const NUM = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'], list = L => L.length < 2 ? L.join('') : `${L.slice(0, -1).join(', ')} and ${L[L.length - 1]}`, times = c => c === 1 ? 'once' : c === 2 ? 'twice' : `${fmt(c)} times`;
  /* no line break inside “3 John” or “Genesis 19:19” */
  const glue = s => s.replace(/\b([123]) (?=[A-Z])/g, '$1\u00a0').replace(/ (?=\d+:\d)/g, '\u00a0');
  /* hand-written sentences; each number in them is counted, and a sentence that stops being true gives way to facts() */
  const SAY = { __proto__: null,
    Jesus(w) { const not = D.books.map((b, i) => i).filter(i => i > 38 && !w.per[i]); return !w.ot && not.length < 4 && `Named in every New Testament book${not.length ? ` except ${list(not.map(i => D.books[i].n))}` : ''}. The Old Testament never mentions Him by name, but ${w.foretold.length} passages that Christians read as foretelling the Messiah are linked here.`; },
    Christ: w => `“Christ” is Greek for “Anointed One”, the same title as the Hebrew “Messiah”. The ${w.foretold.length} Old Testament passages that Christians read as foretelling Him are linked here.`,
    Adam: w => w.per[0] > 1 && w.per[44] && w.per[45] && `${NUM[w.per[0]] || fmt(w.per[0])} of the ${fmt(w.total)} are in Genesis. Paul brings him back in Romans and 1 Corinthians to explain Christ.` };
  const SEE = { Jesus: ['christ', 'messiah'], Christ: ['jesus', 'messiah', 'anoint'], Messiah: ['christ', 'jesus', 'anoint'] };
  const made = new Map();
  function keep(k, w) { made.set(k, w); if (made.size > 40) made.delete(made.keys().next().value); return w; }
  function word(k) {
    if (made.has(k)) return made.get(k); const f = fam[k], spelled = [...f.f, ...(f.fo || [])], cnt = new Map(), mask = new Map();
    for (let p = pOff[k]; p < pOff[k + 1]; p++) { const i = pTok[p], v = tV[i], m = mask.get(v); if (m) m.push(orig[i]); else mask.set(v, [orig[i]]); cnt.set(v, (cnt.get(v) || 0) + 1); }
    /* one row for each original word; two dictionary words with the same sound in the same language share a row, which then filters to both */
    const G = []; f.g.forEach(([key, c], g) => { const [t, lang, , parts] = lex[key], same = parts ? null : G.find(r => !r.parts && r.t === t && r.lang === lang); if (same) { same.keys.push([key, t, c]); same.n += c; same.gs.add(g); } else G.push({ t, lang, parts, keys: [[key, t, c]], n: c, gs: new Set([g]) }); }); G.sort((a, b) => b.n - a.n);
    const top = G.slice(0, G.length > 9 ? 8 : 9), rest = new Set([255, ...G.slice(top.length).flatMap(r => [...r.gs])]), nTop = top.reduce((a, g) => a + g.n, 0), told = others(top.filter(r => !r.parts).flatMap(r => r.keys.map(x => x[0])), k);
    const orgs = top.map(r => { const key = r.keys[0][0], o = { name: r.t, lang: r.lang, n: r.n, gs: r.gs, key: r.parts ? key : exact(key), d: lex[key][2] || '' }, words = r.parts || r.keys.filter(x => exact(x[0]) === x[0] || r.keys.length === 1); if (words.length > 1 || r.parts) o.parts = words;
      if (!r.parts) { const { within, also } = told(r.keys.map(x => x[0])); o.d = [within && `Mostly in “${within}”.`, also.length && `Also translated ${also.join(', ')}.`, words.length > 1 && `${words.length === 2 ? 'Two' : words.length} dictionary words with this sound: ${list(words.map(x => x[0]))}.`].filter(Boolean).join(' '); } return o; });
    if (total[k] > nTop) orgs.push({ name: 'other', lang: '', n: total[k] - nTop, gs: rest, d: top.length ? 'Rarer words, and places where English adds or repeats the word for clarity.' : 'No single original word matched here.' });
    const spans = v => { const L = []; for (let i = vOff[v]; i < vOff[v + 1]; i++) if (tF[i] === k) L.push([tS[i], tE[i]]); return L; };
    return keep(k, finish({ k, name: name(k), p: f.p, note: f.note || '', head: f.h, forms: spelled.length > 1 || spelled[0] !== bare(f.h) ? spelled.join(', ') : '', cnt, mask, orig: orgs, spans, kin: [...(SEE[f.h] || []).map(h => byHead.get(h)), ...(f.r || [])].filter((x, i, A) => x >= 0 && x !== k && A.indexOf(x) === i) }));
  }
  /* What the reader typed, without accents, quotes, brackets, emoji and other signs around or between the words. Case is kept. */
  const curl = q => q.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/['‘`´]/g, '’').replace(/[‐‑]/g, '-');
  const tidy = q => curl(q).replace(/(\d),(?=\d)/g, '$1\n').replace(/[^A-Za-z0-9’\n-]+/g, ' ').replace(/\n/g, ',').split(' ').map(x => x.replace(/^[’-]+|-+$/g, '').replace(/([^s])’+$/i, '$1')).filter(Boolean).join(' ').replace(/’+$/, '');
  /* family of a word as a reader types it: “Moses’”, “love.”, “lie (untruth)”, “son in law”. Of several senses, the most used. */
  const look = q => { const h = q.includes('(') ? byHead.get(q.trim().toLowerCase()) : undefined, t = tidy(q); return h ?? sensesOf(spaced(t).replace(/’s$/, ''), t)[0] ?? -1; };
  /* Several words in a row, as written. A hyphen is as good as a space, and 7000 as 7,000. Commas, opening quotes and brackets between the words do not matter;
     the end of a sentence or of a quotation ends the phrase. `open`: the last word may be unfinished. */
  const between = '(?:’?[,;:)]*[ —][“‘(]*|-)', digits = w => /^[\d,]+$/.test(w), inNumber = (t, i) => i > 1 && /\d,\d/.test(t.slice(i - 2, i + 1));
  const pattern = (q, open) => { const P = q.split(/[ -]/), z = P[P.length - 1], end = digits(z) ? '((?:,?\\d)*)(?![A-Za-z])' : '([A-Za-z0-9]*)'; return new RegExp(`\\b${P.map(w => digits(w) ? w.replace(/,/g, '').split('').join(',?') : w).join(between)}${open ? end : '(?![A-Za-z0-9]|,\\d)'}`, 'gi'); };
  let row = { q: '' };
  function rowOf(q) {
    if (row.q === q) return row; const cnt = new Map(), rx = pattern(q);
    const spans = v => { const L = [], t = TXT[v]; let m; rx.lastIndex = 0; while (m = rx.exec(t)) if (!inNumber(t, m.index)) L.push([m.index, m.index + m[0].length]); return L; };
    for (let v = 0; v < N; v++) { rx.lastIndex = 0; if (rx.test(TXT[v])) { const c = spans(v).length; if (c) cnt.set(v, c); } } return row = { q, cnt, spans };
  }
  /* the phrase itself, or, when its last word is unfinished, the phrases that begin so, the most used first: [[phrase, times], ...] */
  function begun(q) {
    const rx = pattern(q, true), M = new Map(), cutAt = Math.max(q.lastIndexOf(' '), q.lastIndexOf('-')) + 1, z = q.slice(cutAt), num = digits(z);
    for (let v = 0; v < N; v++) { const t = TXT[v]; let m; rx.lastIndex = 0; while (m = rx.exec(t)) { if (inNumber(t, m.index)) continue; const tail = num ? m[1].replace(/,/g, '') : m[1].toLowerCase(), o = M.get(tail) || M.set(tail, { n: 0, as: new Map() }).get(tail); o.n++; if (tail) { const end = num ? m[0].match(/[\d,]+$/)[0] : /[A-Za-z0-9]+$/.exec(m[0])[0]; o.as.set(end, (o.as.get(end) || 0) + 1); } } }
    if (M.has('')) return [[q, M.get('').n]];
    return [...M.values()].sort((a, b) => b.n - a.n).slice(0, 4).map(o => [q.slice(0, cutAt) + [...o.as].sort((a, b) => b[1] - a[1])[0][0], o.n]);
  }
  function phrase(raw) {
    const q = tidy(raw), k = 'p:' + q.toLowerCase(); if (!q) return null; if (/^[A-Za-z’]+$/.test(q)) { const f = look(q); return f < 0 ? null : word(f); } if (made.has(k)) return made.get(k);
    const { cnt, spans } = rowOf(q); if (!cnt.size) return null;
    return keep(k, finish({ k, name: q[0].toUpperCase() + q.slice(1), head: q, p: 0, note: '', phrase: true, forms: '', cnt, mask: new Map([...cnt].map(([v, c]) => [v, Array(c).fill(255)])), orig: [], spans, kin: [] }));
  }
  function finish(w) {
    const { cnt } = w, has = new Uint8Array(N), per = new Uint32Array(66), perV = new Uint32Array(66), hits = new Map(); let t = 0, ot = 0, first = N; w.fore = new Set(); w.foretold = [];
    for (const [v, c] of cnt) { has[v] = 1; per[D.bookOf[v]] += c; perV[D.bookOf[v]]++; t += c; if (v < D.ot) ot += c; if (v < first) first = v; hits.set(v, Math.min(1.5, .75 + .25 * c)); }
    Object.assign(w, { per, hits, total: t, verses: cnt.size, books: per.reduce((a, x) => a + !!x, 0), ot, nt: t - ot });
    const scan = need => { const L = [], { w: W, votes: V } = X; for (let z = 0; z < nL; z++) if (has[lA[z]] + has[lB[z]] >= need) { const q = lI[z]; L.push([lA[z], lB[z], W[q], V[q]]); } return L; }; // need: how many of the two verses must have the word
    const same = scan(2), isFore = FORE.has(w.head) && !w.phrase, either = isFore || same.length < 150, full = either ? scan(1) : same, joins = e => e[0] < D.ot && e[1] >= D.ot, wt = e => [e[0], e[1], Math.min(1, e[2] / 230)];
    const inText = w.phrase || w.p && !/ \((person|nation)\)$/.test(w.head) ? w.head : bare(w.head), cap = inText[0].toUpperCase() + inText.slice(1), q = `“${inText}”`, what = either ? `links to verses with ${q}` : `links between two verses that both have ${q}`; w.q = q; w.short = cap !== inText && fam.some(f => f.h === cap) ? name(w.k) : cap; /* “God (other gods)” keeps its label: the capital alone would say God */ w.full = full; w.either = either; w.rule = `${either ? 'either verse has' : 'both verses have'} ${q}`;
    /* What the lines show when n lines are drawn, for `total` links that fit the filter. For Jesus and Christ, n includes the foretelling passages (told of them). */
    w.sayThreads = (n, total, told = isFore ? Math.max(0, n - Math.min(total, EITHER)) : 0) => {
      if (isFore && n === w.threads.length && total === full.length) return w.threadSay;
      const links = n - told, one = `the one ${what.replace('links', 'link').replace('verses with', 'a verse with')}`, all = total === 1 ? one : links < total ? `the strongest ${fmt(links)} of ${fmt(total)} ${what}` : total === 2 ? `both ${what}` : `all ${fmt(total)} ${what}`;
      const s = told ? `lines show the ${told === 1 ? 'one passage' : `${told} passages`}${total && links ? ` and ${all}` : ''}.` : !total ? `no verse links touch this ${w.phrase ? 'phrase' : 'word'}.` : !links ? 'no lines are drawn.' : links === 1 ? `the line shows ${total === 1 ? one : `the strongest of ${fmt(total)} ${what}`}.` : `lines show ${all}.`;
      return total < full.length ? `With this filter, ${s}` : s[0].toUpperCase() + s.slice(1); };
    if (isFore) { w.foretold = foretold; w.fore = new Set(foretold.map(f => f[0])); const cross = full.filter(e => joins(e) && !has[e[0]]), F = foretold.map(f => [f[0], f[1], 1, .5]);
      w.threads = [...F, ...cross.slice(0, 1000).map(e => [e[0], e[1], Math.min(1, e[2] / 230) * .7]), ...same.slice(0, 700).map(wt)]; w.capped = true; w.pairs = foretold;
      w.threadSay = `Lines show the 32 passages, the ${fmt(Math.min(1000, cross.length))} strongest links from the Old Testament, and the ${fmt(Math.min(700, same.length))} strongest between verses that both have ${q}. In all, ${fmt(full.length)} links touch the name.`;
      for (const [a, b] of foretold) { hits.set(a, 1.6); if (!hits.has(b)) hits.set(b, 1); }
    } else {
      const lim = either ? EITHER : CAP; w.capped = full.length > lim; w.threads = full.slice(0, lim).map(wt);
      w.threadSay = w.sayThreads(w.threads.length, full.length);
      let P = full.filter(joins); w.pairBoth = !either; if (!either && !P.length) { P = scan(1).filter(joins); w.pairBoth = false; } w.pairs = P.map(e => [e[0], e[1]]);
    }
    w.say = glue(!w.phrase && SAY[w.head]?.(w) || facts(w, perV, first)); w.note = glue(w.note); return w;
  }
  function facts(w, perV, first) {
    const B = D.books, S = [], R = [...w.per].map((c, b) => [c, b]).filter(x => x[0]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    if (w.verses === 1) return `Only in ${ref(first)}${w.total > 1 ? `, ${times(w.total)}` : ''}.`;
    const most = R[0][0], tied = R.filter(x => x[0] === most), names = list(tied.map(x => B[x[1]].n)), named = tied.length === R.length && R.length < 4; // named: the first sentence already gives every book
    if (R.length === 1) S.push(`Only in ${names}.`); else if (named) S.push(`${title(times(most))} each in ${names}.`); else if (tied.length === 1) S.push(`${names} has it most, ${times(most)}.`); else if (tied.length < 4 && most > 1) S.push(`${names} have it most, ${times(most)} each.`);
    if (w.total >= 40) { let b = -1, m = 0; for (let i = 0; i < 66; i++) if (perV[i] >= 5 && perV[i] / D.bookLen[i] > m) { m = perV[i] / D.bookLen[i]; b = i; } if (b >= 0 && b !== R[0][1] && m >= .05 && m > 3 * w.verses / N) S.push(`In ${B[b].n} it is in ${fmt(perV[b])} of ${fmt(D.bookLen[b])} verses.`); }
    if (!named && !w.nt) S.push('It is only in the Old Testament.'); else if (!named && !w.ot) S.push('It is only in the New Testament.');
    S.push(`First in ${ref(first)}.`); return S.join(' ');
  }
  /* words that share verses with this one more often than chance (log-likelihood) */
  function together(w) {
    if (w.mates) return w.mates; const co = new Map(), skip = new Set([w.k, ...w.kin]), A = w.verses; if (w.phrase) for (const v of [w.cnt.keys().next().value]) for (const [s, e] of w.spans(v)) for (const t of tokens(v)) if (t[0] >= s && t[1] <= e) skip.add(t[2]);
    for (const v of w.cnt.keys()) { const seen = new Set(); for (let i = vOff[v]; i < vOff[v + 1]; i++) if (!skip.has(tF[i])) seen.add(tF[i]); for (const k of seen) co.set(k, (co.get(k) || 0) + 1); }
    const h = (o, e) => o ? o * Math.log(o / e) : 0, out = [];
    for (const [k, o] of co) { const B = df[k], e = A * B / N; if (o < 3 || o <= e * 1.5) continue; out.push([k, o, 2 * (h(o, e) + h(A - o, A - e) + h(B - o, B - e) + h(N - A - B + o, N - A - B + e))]); }
    return w.mates = out.sort((a, b) => b[2] - a[2]).slice(0, 12).sort((a, b) => b[1] - a[1] || b[2] - a[2]);
  }
  // ---------- search: references, books, words, phrases, and near misses
  /* Short forms of the books, in Bible order; those with spaces stand after a colon. The start of a full name works too, from two letters on. */
  const SHORT = `gen ge gn|exod exo ex|lev le lv|num nu nm nb|deut deu de dt|josh jos jsh|judg jdg jdgs jgs jg|ruth rut rth ru|sam sa sm s|sam sa sm s|kings kgs kin ki kg k|kings kgs kin ki kg k|chron chr ch|chron chr ch|ezra ezr|neh ne|esth est es|job jb|ps psa psalm psalms pslm psm pss|prov pro prv pr|eccl eccles eccle ecc ec qoh qoheleth|song so sg sng sos canticles canticle cant:s o s:song of songs:canticle of canticles|isa is|jer je jr|lam la|ezek eze ezk|dan da dn|hos ho|joel joe jl|amos amo am|obad oba ob|jonah jon jnh|mic mi mc|nah na|hab hb|zeph zep zp|hag hg|zech zec zc|mal ml|matt mat mt|mark mar mrk mk mr|luke luk lk|john joh jhn jn|acts act ac:acts of the apostles|rom ro rm|cor co|cor co|gal ga|eph ephes|phil php pp|col|thess thes th|thess thes th|tim ti tm|tim ti tm|tit|philem phlm phm pm|heb|jas jam jm|pet pe pt p|pet pe pt p|john joh jhn jn jo j|john joh jhn jn jo j|john joh jhn jn jo j|jude jd|rev re rv revelations apocalypse apoc`.split('|');
  const books = D.books.map((b, i) => { const m = /^([123]) (.*)/.exec(b.n), [a, ...long] = SHORT[i].split(':'); return { no: m ? +m[1] : 0, n: (m ? m[2] : b.n).toLowerCase(), also: new Set([...a.split(' '), ...long]) }; });
  const findBooks = (name, no, loose) => { const L = books.map((b, i) => i).filter(i => books[i].no === no), hit = L.filter(i => books[i].n === name || books[i].also.has(name)); if (hit.length) return hit; const more = L.filter(i => books[i].n.startsWith(name) || [...books[i].also].some(s => s.includes(' ') && s.startsWith(name))); return no || loose ? more.slice(0, no ? 8 : 1) : name.length > 1 ? more.slice(0, 1) : []; }; // “1 c” is still open between Chronicles and Corinthians
  const ORD = { i: 1, ii: 2, iii: 3, first: 1, second: 2, third: 3 };
  /* “John 3:16”, “jn 3 16”, “II Kings 2”, “Jude 5” -> suggestions, with msg when the place does not exist; null when it is no reference.
     whole: the full name of the book was typed; weak: it may as well be the start of other words (“I the …”, “first c”) */
  function reference(raw) {
    let q = curl(raw).toLowerCase().replace(/[–—―−]/g, '-').replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '').replace(/\s+/g, ' '), no = 0, sure = true, loose = false, m;
    if (m = /^(?:([123])(?:st|nd?|rd?)?|(ii|iii))$/.exec(q)) return { out: findBooks('', m[1] ? +m[1] : ORD[m[2]]).map(b => ({ type: 'book', b })) };
    if (m = /^(?:the )?(?:book|gospel|letter|epistle) (?:of|to|according to) (?:the )?|^the /.exec(q)) { q = q.slice(m[0].length); sure = false; loose = / of | to /.test(m[0]); }
    if (m = /^([123])(?:(?:st|nd|rd)\b)?[ .]*(?=[a-z])/.exec(q)) no = +m[1]; else if (m = /^(iii|ii|i|first|second|third)[ .]+(?=[a-z])/.exec(q)) { no = ORD[m[1]]; if (m[1][1] !== 'i') sure = false; } if (m) q = q.slice(m[0].length);
    m = /^([a-z]+(?:[ .]+[a-z]+)*?)[ .,]*(?:c(?:h(?:a(?:p(?:t(?:e(?:rs?)?)?)?)?)?)?[ .]*)?(?:(\d+)(.*))?$/.exec(q); if (!m) return null; // also “chapter” half typed
    const name = m[1].replace(/[ .]+/g, ' ').trim(), t = m[3] || '', x = /^(?: ?(?:[:.,;]|(?:verses?|ver|vv|vss?|v)\.?) ?| )(\d+)([a-f]{0,2}(?: ?(?:[-,;:.&]|to|and) ?\d+[a-f]{0,2})*)$/.exec(t);
    if (t && !x && !/^(?: ?(?:[-,;:.&]|to|and) ?\d+)+$|^ ?(?:v(?:e(?:r(?:s(?:es?)?)?)?)?|vv|vss?)$/.test(t)) return null;
    let L = findBooks(name, no, loose); if (!L.length && !no && (m[2] || books.some(b => b.no && b.n === name))) { L = [1, 2].flatMap(i => findBooks(name, i)); if (!m[2] && L.length) return { out: L.map(b => ({ type: 'book', b })), whole: false }; } if (!L.length) return null; // “Corinthians 13” and “Kings” offer both books
    if (!m[2]) { const b = books[L[0]], whole = !no && (b.n === name || D.books[L[0]].n.toLowerCase() === name); return { out: L.map(b => ({ type: 'book', b })), whole, weak: q !== m[1] || !(sure || b.n === name || name.length > 2 && b.also.has(name) || no && name.length > 3) }; }
    const at = L.map(b => { const C = D.books[b].c; let c = +m[2], v = x ? +x[1] : 0; if (C.length === 1 && !x && c > 1) { v = c; c = 1; }
      if (c < 1 || c > C.length) return { bad: true, out: { type: 'book', b }, msg: `${D.books[b].n} has ${C.length === 1 ? 'only one chapter' : `${C.length} chapters`}.` };
      if (v > C[c - 1] || x && !v) return { bad: true, out: { type: 'chap', b, c }, msg: `${D.books[b].r}${C.length === 1 ? '' : ' ' + c} has ${C[c - 1]} verses.` };
      return { out: v ? { type: 'verse', v: D.verseStart[D.chapStart[b] + c - 1] + v - 1 } : { type: 'chap', b, c } }; }), good = at.filter(a => !a.bad);
    return good.length ? { out: good.map(a => a.out) } : { out: at.map(a => a.out), msg: at.map(a => a.msg).join(' ') };
  }
  const near = (a, b, max) => { if (Math.abs(a.length - b.length) > max) return 9; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const c = [i]; let lo = i; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1])); if (c[j] < lo) lo = c[j]; } if (lo > max) return 9; p = c; } return p[b.length]; };
  /* words of older translations: [typed, a word here, a phrase here] */
  const ELSE = [['lovingkindnesses', 'kindness', 'loving devotion'], ['loving kindnesses', 'kindness', 'loving devotion'], ['holy ghost', '', 'Holy Spirit']];
  /* -> { out, msg? }. With a msg nothing in out is the answer, so nothing should be chosen beforehand. */
  function suggest(raw) {
    const said = raw.trim().replace(/\s+/g, ' ').replace(/^["“”'‘’]+(.+?)["“”'‘’]*$/, '$1').replace(/["“”]+$/, '').replace(/'/g, '’'); if (!raw.trim()) return { out: [] };
    if (/^\d{1,3} ?[:.] ?[\d–-]*$|^\d{1,3} \d{1,3}$/.test(said)) return { out: [], msg: glue('Add a book, such as John 3:16.') };
    const q = tidy(raw), missing = more => `“${said}” is not in this translation.${more ? ' Did you mean:' : ''}`; if (/[^\x00-\x7f]/.test(curl(raw).replace(/[^\p{L}]/gu, ''))) return { out: [], msg: missing() }; if (!q) return { out: [], msg: glue('Type a word, a phrase, or a verse such as John 3:16.') };
    const R0 = reference(raw), R = R0?.weak ? null : R0; if (R && (R.msg || R.out[0].type !== 'book')) return R.msg ? { out: R.out, msg: glue(R.msg) } : { out: R.out };
    const full = raw.trim().toLowerCase().replace(/\s+/g, ' '), label = full.includes(' (') && fam.some(f => f.h.toLowerCase().startsWith(full)), l = label ? spaced(full) : spaced(q).replace(/’s$/, ''), one = label || !/[ \d]/.test(l), exact = label ? [] : sensesOf(l, q), L = [];
    /* a spelling of this very word, in any sense; then words whose headword begins so, or that have a spelling that begins so */
    if (!/\d/.test(l)) LOW.forEach((f, i) => { if (!exact.includes(i) && (f.h.startsWith(l) || f.f.some(x => x.startsWith(l)))) L.push(i); }); L.sort((a, b) => total[b] - total[a]);
    const row = (i, very) => { const f = [...fam[i].f, ...(fam[i].fo || [])], j = LOW[i].h.startsWith(l) ? -1 : LOW[i].f.findIndex(x => x.startsWith(l)); return { type: 'word', k: i, n: total[i], via: j < 0 ? '' : f[j], top: (very || LOW[i].h === l) && !(fam[i].p && q === l && plain.get(l) > total[i]) }; }; // “on” is the little word, “On” the city
    const W = [...exact.map(i => row(i, true)), ...L.map(i => row(i, false))].slice(0, 8), top = W.filter(w => w.top), rest = W.filter(w => !w.top), B = R ? R.out : [];
    /* the phrase; not a second time where a hyphenated word already gives the same places */
    const P = !label && /[ \d-]/.test(q) ? begun(q).map(([q, n]) => ({ type: 'phrase', q, n })) : [], done = P.length && P[0].q === q, hyphen = top.some(w => done && w.n >= P[0].n && [...fam[w.k].f, ...(fam[w.k].fo || []), fam[w.k].h].some(s => s.includes('-') && spaced(s) === l)), ps = hyphen || R && !done ? [] : P;
    /* The full name of a book means the book (Romans, Job); only “mark” in small letters is the ordinary word first. The word stays right below. */
    const out = R?.whole && q !== 'mark' ? [...B, ...top] : [...(one || hyphen ? top : []), ...B]; if (R?.whole || one || hyphen) out.push(...ps, ...rest); else out.push(...ps, ...top, ...rest);
    const small = [...plain.keys()].find(s => s === l) || !out.length && [...plain.keys()].find(s => l.length > 2 && s.startsWith(l));
    if (small && !top.length && !R?.whole && one) return { out, msg: `Small linking words such as “${small === l ? said : small}” are not mapped.${out.length ? ' These begin the same way:' : ' Try a word such as love, sin or mercy.'}` };
    if (out.length) return { out }; if (R0) return { out: R0.out };
    const old = ELSE.find(e => l.length > 6 && e[0].startsWith(l)); if (old) { if (old[1]) { const k = byHead.get(old[1]); out.push({ type: 'word', k, n: total[k], via: '' }); } if (old[2]) out.push({ type: 'phrase', q: old[2], n: begun(old[2])[0][1] }); }
    else if (one && l.length > 3) { const max = l.length > 6 ? 2 : 1, C = []; LOW.forEach((f, i) => { let d = 9; for (const x of f.f) d = Math.min(d, near(l, x, max)); if (d <= max) C.push([d, i]); }); C.sort((a, b) => a[0] - b[0] || total[b[1]] - total[a[1]]); for (const [, i] of C.slice(0, 4)) out.push({ type: 'word', k: i, n: total[i], via: '' }); }
    return { out, msg: missing(out.length) };
  }
  return { fam, look, word, phrase, suggest, together, tokens, name, total, df, byHead, count: n, families: fam.length };
}
