/* Bible galaxy: search, panel, labels, quick view and the choice of text (English, Hebrew, Greek).
   Talks to the scene only through its public methods. */
(async () => {
  const $ = id => document.getElementById(id), esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), fmt = n => n.toLocaleString('en-US'), many = (n, a, b) => `${fmt(n)} ${n === 1 ? a : b || a + 's'}`;
  const sum = L => { let n = 0; for (const x of L) n += x; return n; }, between = (x, a, b) => Math.min(b, Math.max(a, x)), cap1 = s => s[0].toUpperCase() + s.slice(1), cut = (t, n) => { if (t.length <= n) return t; const at = t.lastIndexOf(' ', n); return t.slice(0, at > n / 2 ? at : n) + '\u00a0…'; };
  const prog = w => { $('load').querySelector('i').style.width = w + '%'; };
  const fail = (title, m) => { if ($('load')) $('load').innerHTML = `<b role="alert">${esc(title)}</b><span>${esc(m)}</span>`; }; // the page itself may have said so already
  if (!window.DecompressionStream) return fail('This browser is too old for the galaxy', 'It needs Safari or iOS 16.4 or later, or a current version of Chrome, Edge or Firefox.');
  const gunzip = async id => { const s = atob($(id).textContent.trim()), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
  let started = false; addEventListener('unhandledrejection', () => { if (!started) fail('The galaxy could not open', 'Reload the page to try again.'); });
  // ---------- data
  const J = JSON.parse($('d-main').textContent); prog(35);
  /* “1 John” and “John 3:16” never break at the end of a line */
  const glue = s => s.replace(/\b([123]) (?=[A-Z])/g, '$1\u00a0').replace(/ (?=\d+:\d)/g, '\u00a0');
  const [tb, xb, wb, ob] = await Promise.all(['d-text', 'd-xref', 'd-words', 'd-orig'].map(gunzip)); prog(60);
  const BSB = new TextDecoder().decode(tb).split('\n'), N = BSB.length; // N: the verses of the Bible. D.n: all stars, the paragraphs of every volume with them
  const LIB = JSON.parse($('d-lib')?.textContent || 'null'), D = createLayout(J, LIB), SRC = D.sources, books = D.books.map(b => ({ ...b, n: glue(b.n), r: glue(b.r) }));
  const X = (() => { const dv = new DataView(xb), n = dv.getUint32(0, true), off = new Uint32Array(xb.slice(4, 4 + (N + 1) * 4)); let p = 4 + (N + 1) * 4; const to = new Uint16Array(xb.slice(p, p + n * 2)); p += n * 2; const votes = new Uint16Array(xb.slice(p, p + n * 2)), w = Uint8Array.from(votes, v => Math.min(255, Math.round(Math.log2(v + 1) * 25)));
    const deg = new Uint32Array(N + 1); for (let a = 0; a < N; a++) for (let k = off[a]; k < off[a + 1]; k++) { deg[a + 1]++; deg[to[k] + 1]++; } for (let i = 0; i < N; i++) deg[i + 1] += deg[i]; const at = deg.slice(), T = new Uint16Array(n * 2), Wt = new Uint8Array(n * 2), Vt = new Uint16Array(n * 2); for (let a = 0; a < N; a++) for (let k = off[a]; k < off[a + 1]; k++) { T[at[a]] = to[k]; Vt[at[a]] = votes[k]; Wt[at[a]++] = w[k]; T[at[to[k]]] = a; Vt[at[to[k]]] = votes[k]; Wt[at[to[k]]++] = w[k]; }
    return { off, to, w, votes, start: deg, T, W: Wt, of(v) { const o = []; for (let k = deg[v]; k < deg[v + 1]; k++) o.push([T[k], Wt[k], Vt[k]]); return o.sort((a, b) => b[2] - a[2] || a[0] - b[0]); } }; })();
  const chapNo = v => D.chapOf[v] - D.chapStart[D.bookOf[v]] + 1, verseNo = v => v - D.verseStart[D.chapOf[v]] + 1, nt = v => v >= D.ot && v < N, chapName = c => { let b = 0; while (D.chapStart[b + 1] <= c) b++; return [b, c - D.chapStart[b] + 1]; };
  /* what Ellen G. White wrote: hers(star) a paragraph, volume(book) one of her volumes. tone: the class of the colour, gold, blue or rose */
  const hers = v => v >= N, volume = b => b > 65, srcB = b => b < 39 ? 0 : b < 66 ? 1 : b - 64, TONE = ['', ' nt', ' ew'], toneB = b => TONE[Math.min(2, srcB(b))], tone = v => toneB(D.bookOf[v]), SIDE = ['ot', 'nt', 'ew'], sideOf = v => SIDE[Math.min(2, D.srcOf[v])], unit = b => volume(b) ? 'paragraph' : 'verse', chapterUnit = b => books[b]?.n === 'Psalms' ? 'psalm' : 'chapter';
  /* her chapters have a name, and a few of them (an introduction) no number. c counts from 0 */
  const chapterPart = (b, c) => volume(b) ? EN.part(D.verseStart[D.chapStart[b] + c]) : '', namedPart = (name, t) => name ? `${name}, ${t}` : t;
  const chNo = (b, c) => books[b].ct ? String(books[b].ct[c]?.[0] || '') : String(c + 1), chTitle = (b, c) => glue(books[b].ct?.[c]?.[1] || ''), chSay = (b, c) => chNo(b, c) ? `${cap1(chapterUnit(b))} ${chNo(b, c)}` : chTitle(b, c), chIn = (b, c) => chSay(b, c).replace(/^C(?=hapter \S+$)/, 'c'), chRef = (b, c) => volume(b) ? `${books[b].n}, ${namedPart(chapterPart(b, c), chIn(b, c))}` : `${books[b].r}\u00a0${c + 1}`;
  /* A place in her books is a page, as her readers give it: “Desire of Ages, p. 22” in the sky and in the path, “The Desire of Ages, page 22” in the panel. Without a page (some introductions, or a text still on its way) the chapter stands for it */
  /* In the sky there is only one line. Keep the printed part names in the panel, and number the parts beside their stars. */
  const skyPart = v => { const pt = SRC[D.srcOf[v]].vol?.pt; if (!pt) return ''; const i = pt.findIndex(([, name]) => name === EN.part(v)); return i < 0 ? '' : `Part ${i + 1}`; };
  const whereIn = (v, long, sky) => { const p = pageOf(v); return namedPart(sky ? skyPart(v) : EN.part(v), p ? `${long ? 'page' : 'p.'}\u00a0${p}` : chIn(D.bookOf[v], chapNo(v) - 1)); };
  const ref = (v, sky = false) => { const b = D.bookOf[v]; return volume(b) ? `${books[b].r}, ${whereIn(v, false, sky)}` : `${books[b].r}\u00a0${chapNo(v)}:${verseNo(v)}`; }, refLong = v => hers(v) ? `${books[D.bookOf[v]].n}, ${whereIn(v, true)}` : ref(v);
  /* “Luke 2:1–20”, “Acts 4:32 to 5:11”, “Psalm 139” */
  const span = (a, b) => a === b ? ref(a) : D.chapOf[a] === D.chapOf[b] ? verseNo(a) === 1 && b + 1 === D.verseStart[D.chapOf[b] + 1] && b - a > 4 ? chRef(D.bookOf[a], chapNo(a) - 1) : `${ref(a)}–${verseNo(b)}` : `${ref(a)} to ${chapNo(b)}:${verseNo(b)}`;
  // ---------- the three texts. LG is the one on screen; IX (its word index) and TXT (its verses) always belong to it
  D.ref = ref; const EN = createIndex(D, BSB, X, JSON.parse(new TextDecoder().decode(wb)), new Uint8Array(ob), J.foretold); prog(85);
  const LANGS = {
    en: { code: 'en', name: 'English', IX: EN, TXT: BSB, from: 0, to: D.n, tag: 'en', dir: 'ltr', root: 'Bible', ask: 'Search a word or verse', start: ['love', 'jesus', 'sin', 'kindness', 'adam', 'faith', 'mercy', 'light'] },
    heb: { code: 'heb', name: 'Hebrew', data: 'd-heb', from: 0, to: D.ot, tag: 'he', dir: 'rtl', root: 'Hebrew Old Testament', part: 'Old Testament', of: 39, letters: 'Hebrew letters', ask: 'Search Hebrew or English', start: ['H157', 'H2617', 'H2403', 'H7965', 'H8451', 'H7307', 'H120', 'H4899'] },
    grk: { code: 'grk', name: 'Greek', data: 'd-grk', from: D.ot, to: N, tag: 'el', dir: 'ltr', root: 'Greek New Testament', part: 'New Testament', of: 27, letters: 'Greek letters', ask: 'Search Greek or English', start: ['G26', 'G2424', 'G5485', 'G4102', 'G3056', 'G4151', 'G266', 'G5457'] } };
  let LG = LANGS.en, IX = EN, TXT = BSB;
  const english = () => LG === LANGS.en, within = v => v >= LG.from && v < LG.to, bookIn = b => within(D.verseStart[D.chapStart[b]]), native = v => hers(v) ? LANGS.en : nt(v) ? LANGS.grk : LANGS.heb, at = (b, c, v) => D.verseStart[D.chapStart[b] + c - 1] + v - 1, has = L => ($(L.data)?.textContent.trim().length || 0) > 100;
  // ---------- sources: what is in the sky. ON = their numbers; the text of a volume that is on may still be on its way (inHand says when it has come)
  let ON = [0, 1]; const srcOn = new Uint8Array(SRC.length), setMask = L => { ON = L; srcOn.fill(0); for (const s of L) srcOn[s] = 1; }, isOn = v => srcOn[D.srcOf[v]] === 1, bookOn = b => srcOn[srcB(b)] === 1, vols = () => ON.filter(s => s > 1), bibleOnly = () => ON.length === 2 && ON[1] === 1, both = () => srcOn[0] + srcOn[1] === 2, inHand = s => s < 2 || !!EN.has?.(s), /* a passage of more than 12 verses says little about one of them: the index has the rule */ wide = (a, z) => EN.wide ? EN.wide(a, z) : z - a >= 12; setMask(ON);
  const useNow = () => EN.use?.(ON.filter(inHand));
  /* The texts of her books. busy: volume -> how much of it has come, 0 to 1. bad: volume -> why it did not come. A text that was asked for before the sky is drawn (S) is there from the first moment */
  const loader = LIB && createLoader(LIB), busy = new Map(), bad = new Map(), line = [], early = new Set(), moment = () => window.scheduler?.yield ? scheduler.yield() : new Promise(r => setTimeout(r, 0));
  /* wish = what a link asks for and cannot be shown yet, a word { find } or a place { place }. It is carried out from any page once the text has come, unless the reader has gone elsewhere (carry: a page only drawn again is not elsewhere) */
  let S = null, running = 0, wordsIn = null, wish = null, carry = false, came = [], failed = [], comeAt = 0, comeT, failT, allIn = null;
  /* The sky shows what is on and has come. A book whose text is still on its way has no galaxy yet, unless the visitor has gone to that very book (early) */
  let SKY = [0, 1]; const inSky = () => { const L = ON.filter(s => inHand(s) || early.has(s)); return L.length ? L : ON; }, plainSky = () => SKY.length === 2 && SKY[1] === 1;
  /* the Hebrew and Greek pages are about the Bible alone: whatever they ask the English index is answered from the Bible */
  const withBible = fn => { if (bibleOnly()) return fn(); EN.use?.([0, 1]); try { return fn(); } finally { useNow(); } };
  const textOf = v => hers(v) ? inHand(D.srcOf[v]) ? EN.text(v) || '' : '' : BSB[v], pageOf = v => hers(v) && inHand(D.srcOf[v]) ? EN.page(v) || 0 : 0, citesOf = v => hers(v) && inHand(D.srcOf[v]) ? EN.cites(v) || [] : [], notesOf = v => hers(v) && inHand(D.srcOf[v]) ? EN.notes(v).map((x, i) => ({ ...x, len: 0, no: i + 1 })) : [], citing = v => !hers(v) && vols().length ? EN.citedBy(v) || [] : [];
  /* what is on, in few words: on the button and at the head of the path */
  function scope() { const n = vols().length, T = ON.length - n, head = T === 2 ? 'Bible' : T ? SRC[ON[0]].n : ''; return !n ? head : !T ? n === 1 ? books[ON[0] + 64].r : many(n, 'book') : `${head} + ${many(n, 'book')}`; }
  /* the parts written in Aramaic: Ezra 4:8 to 6:18 and 7:12 to 26, Jeremiah 10:11, Daniel 2:4 (from its fifth word) to 7:28 */
  const ARAM = [[14, 4, 8, 6, 18], [14, 7, 12, 7, 26], [23, 10, 11, 10, 11], [26, 2, 5, 7, 28]].map(([b, c, v, d, w]) => [at(b, c, v), at(b, d, w)]), TURN = at(26, 2, 4), tongue = v => nt(v) ? 'Greek' : v === TURN ? 'Hebrew and Aramaic' : ARAM.some(a => v >= a[0] && v <= a[1]) ? 'Aramaic' : 'Hebrew', tongueOf = b => volume(b) ? 'English' : b === 14 || b === 26 ? 'Hebrew and Aramaic' : b > 38 ? 'Greek' : 'Hebrew';
  /* the name for use inside a sentence, without the sense in brackets that tells two words apart in a title */
  const short = w => w.short || w.name;
  /* a phrase goes by the spelling the texts print most often: “Holy Ghost”, “The love of God” */
  const word = k => { const w = typeof k === 'string' ? IX.phrase(k.slice(2)) : IX.word(k); if (w?.shown && w.asked == null) { w.asked = w.q; w.name = cap1(w.shown); w.q = `“${w.shown}”`; } return w; };
  /* a word of the text on screen, in its own script and font */
  const own = s => english() ? esc(s) : `<bdi lang="${LG.tag}">${esc(s)}</bdi>`, about = k => { const f = IX.fam[k]; return `${f.m}, ${many(IX.total[k], 'time')}`; };
  const GONE = 'This verse is not in the oldest manuscripts, so the Berean Standard Bible leaves it out.', scriptOf = s => /[\u0590-\u05ff\ufb1d-\ufb4f]/.test(s) ? 'he' : /[\u0370-\u03ff\u1f00-\u1fff]/.test(s) ? 'el' : 'en';
  /* a sentence as HTML: Hebrew and Greek in it keep their own script and font, and references stay whole */
  /* a sentence of the index, ready for the page. A phrase is written there as it was typed */
  const tell = t => esc(glue(st.w?.asked ? t.split(st.w.asked).join(st.w.q) : t)).replace(/[\u0590-\u05ff\ufb1d-\ufb4f]+(?:[ \u05be][\u0590-\u05ff\ufb1d-\ufb4f]+)*|[\u0370-\u03ff\u1f00-\u1fff]+(?:[ ’][\u0370-\u03ff\u1f00-\u1fff]+)*/g, m => `<bdi lang="${scriptOf(m)}">${m}</bdi>`);
  /* the places of the word in a verse; with a filter on, only those of the chosen original word or spelling */
  const spans = (v, w) => { const L = w ? w.spans(v) : [], m = w && st.org >= 0 && w === st.w && w.mask.get(v); return m && m.length === L.length ? L.filter((_, i) => w.orig[st.org].gs.has(m[i])) : L; };
  /* her text prints the lines of a poem with “ / ” between them: a new line where there is room for it (br), else a space */
  const poem = (html, br) => html.replace(/(^| )\/( |$)/g, br ? '<br>' : ' '), prose = t => t.replace(/ \/ /g, ' ');
  /* verse text with the current word marked; len trims long verses around the first match */
  const mark = (t, sp, len) => { let a = 0, b = t.length; if (len && b > len) { a = Math.max(0, (sp[0]?.[0] || 0) - len * .45); if (a) a = t.indexOf(' ', a) + 1; b = Math.min(t.length, a + len); if (b < t.length) b = t.lastIndexOf(' ', b); } let o = a ? '…\u00a0' : '', i = a; for (const [s, e] of sp) if (s >= a && e <= b) { o += esc(t.slice(i, s)) + '<mark>' + esc(t.slice(s, e)) + '</mark>'; i = e; } return poem(o + esc(t.slice(i, b))) + (b < t.length ? '\u00a0…' : ''); };
  const plain = (v, len) => { const t = textOf(v); return t ? esc(len ? cut(prose(t), len) : prose(t)) : hers(v) ? '<i>The text is still loading.</i>' : `<i>${GONE}</i>`; };
  /* the part of a long text around a place in it, where no word is marked */
  const around = (t, i, len) => { if (t.length <= len) return poem(esc(t)); let a = between(i - len * .6, 0, t.length - len); if (a) a = t.indexOf(' ', a) + 1; let b = Math.min(t.length, a + len); if (b < t.length) b = t.lastIndexOf(' ', b); return (a ? '…\u00a0' : '') + poem(esc(t.slice(a, b))) + (b < t.length ? '\u00a0…' : ''); };
  /* one verse for a list or a tip: English as it is; an original with its English beneath; English alone where the text on screen has no such book */
  /* a paragraph is long: a list shows PART letters of it, around the word */
  const PART = 230, verse = (v, w, len, sub = len) => { if (hers(v)) len ||= PART; const t = textOf(v); return english() ? t ? mark(t, spans(v, w), len) : plain(v) : within(v) && TXT[v] ? `<span class="orig" lang="${LG.tag}" dir="${LG.dir}">${mark(TXT[v], spans(v, w), len)}</span><span class="en" lang="en">${plain(v, sub)}</span>` : plain(v, len); };
  /* where a paragraph stands: the book and the page, or the page alone on the book's own page */
  const heading = v => { const t = EN.heading(v); return t ? `<strong class="subhead">${esc(t)}</strong>` : ''; };
  const spot = (v, full) => `<em class="at">${full ? '<i class="dot ew"></i>' : ''}<span>${esc(full ? refLong(v) : cap1(whereIn(v, true)))}</span></em>${heading(v)}`;
  const row = (v, inner, dot) => `<button class="verse${tone(v)}${!english() && within(v) ? ' ' + LG.code : ''}" data-verse="${v}">${hers(v) ? spot(v, dot) : dot ? `<em style="display:flex;align-items:center;gap:6px"><i class="dot${tone(v)}"></i>${esc(ref(v))}</em>` : `<em>${esc(ref(v))}</em>`}${inner}</button>`;
  // ---------- scene
  /* #twin-ot.nt.da-love: a shape, a text, the sources and a word, each of them optional. #da.2.3 is a paragraph: chapter 2, paragraph 3 */
  /* ids that this page does not know are passed over: a link or a stored choice may be older or newer than the catalogue. Something must be left, and what is unknown must at least look like an id */
  /* A shared group grows with the catalogue. A choice remembered on this device is always a list of the exact volumes chosen. */
  const ALL = SRC.map((_, i) => i), VOLS = ALL.slice(2), GROUPS = (LIB?.groups || []).map(({ id, n }) => ({ id, n, members: VOLS.filter(s => SRC[s].vol.g === id) })).filter(g => g.members.length);
  const other = VOLS.filter(s => !GROUPS.some(g => g.members.includes(s)));
  if (other.length) GROUPS.push({ id: '', n: GROUPS.length ? 'Other books' : 'Books', members: other });
  const groupOf = s => GROUPS.find(g => g.members.includes(s)), srcId = L => L.map(s => SRC[s].id).join('.');
  const standaloneGroup = id => id === 'all' || GROUPS.some(g => g.id && g.id === id);
  function shortId() {
    if (ON.length === SRC.length) return 'all';
    return ON.map(s => { const g = groupOf(s); return g?.id && g.members.every(i => srcOn[i]) ? s === g.members[0] ? g.id : '' : SRC[s].id; }).filter(Boolean).join('.');
  }
  function srcOfId(t, link = false) {
    const L = [];
    for (const id of t.toLowerCase().split('.')) {
      const s = SRC.findIndex(x => x.id === id), g = link && GROUPS.find(g => g.id && g.id === id);
      if (s >= 0) L.push(s); else if (link && id === 'all') L.push(...ALL); else if (g) L.push(...g.members); else if (!/[a-z]/.test(id)) return null;
    }
    return L.length ? [...new Set(L)].sort((a, b) => a - b) : null;
  }
  /* #gc.intro.1 or #gc.introduction.1 is the chapter without a number. Where a link asks for more than the book has, the book or the chapter opens, and `miss` says what is not there */
  function placeOf(h) {
    const m = /^([a-z0-9]+)\.([a-z0-9]+)(?:\.(\d+))?$/i.exec(h), s = m ? SRC.findIndex(x => x.id === m[1].toLowerCase()) : -1; if (s < 2) return null;
    const b = s + 64, C = books[b].c, id = m[2].toLowerCase().replace(/^0+(?=\d)/, ''), intro = /^intro(duction)?$/.test(id), c = C.findIndex((_, i) => intro ? !chNo(b, i) : chNo(b, i).toLowerCase() === id);
    if (c < 0) return intro || /^\d+$/.test(id) ? { b, c: -1, miss: `${books[b].n} has no ${intro ? 'introduction' : `chapter ${id}`}.` } : null;
    if (!m[3]) return { b, c: D.chapStart[b] + c }; if (+m[3] > 0 && +m[3] <= C[c]) return { v: at(b, c + 1, +m[3]) }; return { b, c: D.chapStart[b] + c, miss: `${chNo(b, c) ? `Chapter ${chNo(b, c)} of ${books[b].n}` : `“${chTitle(b, c)}” in ${books[b].n}`} has ${many(C[c], 'paragraph')}.` };
  }
  const srcP = p => srcB(p.b ?? D.bookOf[p.v]); // the source a place lies in
  function address() {
    let h = location.hash.slice(1), m, shape = null, lang = null, src = null, place = null; try { h = decodeURIComponent(h); } catch { /* a stray % sign */ }
    for (;;) {
      if (m = /^(milkyway|twin|en|heb|grk)(?:-|$)/i.exec(h)) {
        const t = m[1].toLowerCase(); if (LANGS[t]) lang = t; else shape = t;
      } else {
        if (src || placeOf(h)) break;
        m = /^([a-z0-9]+(?:\.[a-z0-9]+)*)(--?|$)/i.exec(h); const L = m && srcOfId(m[1], true);
        if (!L) break;
        /* “all things” and “church of God” are old Bible links. A group by itself has a trailing hyphen, then another before a search. */
        if (standaloneGroup(m[1].toLowerCase())) { if (!m[2] || m[2] === '-' && m[0] !== h) break; }
        else if (!m[2] && !m[1].includes('.') && EN.look(m[1]) >= 0) break;
        src = L;
      }
      h = h.slice(m[0].length);
    }
    if (place = placeOf(h)) h = ''; else if (/^[a-z0-9]+(?:\.[a-z0-9]+)+$/i.test(h) && SRC.findIndex(s => s.id === h.split('.')[0].toLowerCase()) > 1) h = ''; // a chapter that the book does not have
    return { shape, lang, src, place, find: h.replace(/[-_+]/g, ' ').trim() };
  }
  function seek(h, I) { if (!h) return null; const k = I.look(h); if (k >= 0) return k; if (I === EN) return I.byHead.get(h.toLowerCase()) ?? I.phrase(h)?.k ?? null; const R = I.suggest(h); return R.msg ? null : R.out.find(o => o.type === 'word')?.k ?? I.phrase(h)?.k ?? null; }
  /* what the visitor chose by hand; where the browser stores nothing (a private window) it holds for this visit */
  const kept0 = {}, memory = (k, v) => { if (v !== undefined) kept0[k] = v; try { return v === undefined ? kept0[k] ?? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return kept0[k] ?? null; } };
  /* a link shows what it names: with a word and no sources in it, that is the Bible */
  const A0 = address(), kept = srcOfId(memory('galaxy-books') || ''); setMask([...new Set([...(A0.src || !A0.find && !A0.place && kept || [0, 1]), ...(A0.place ? [srcP(A0.place)] : [])])].sort((a, b) => a - b)); useNow();
  /* the texts the page opens with get a moment to come, so that the first sight of the sky is the whole of it */
  if (vols().length) { ON.forEach(bring); if (busy.size) await Promise.race([new Promise(r => { allIn = r; }), new Promise(r => setTimeout(r, 1200))]); useNow(); if (A0.find) await EN.warm(moment); } if (A0.place) early.add(srcP(A0.place)); SKY = inSky();
  /* a galaxy for each book, unless the visitor chose a shape by hand, or the address names one for these very books */
  const natural = () => plainSky() ? 'milkyway' : 'twin', byHand = () => { const k = memory('galaxy-shape'); return k === 'twin' || k === 'milkyway' ? k : ''; };
  let fixed = A0.shape;
  try { S = createScene($('sky'), D, { shape: A0.shape || byHand() || natural(), sources: SKY }); } catch (e) { console.error(e); return fail('This view needs WebGL 2', 'Try a current version of Safari, Chrome, Edge or Firefox.'); } prog(100);
  const st = { view: 'home', w: null, book: -1, verse: -1, side: '', org: -1, chap: -1, src: -1, quotes: [], rays: [], by: [], byN: 3, all: 0, open: new Set(), tab: 'books', sort: 'count', burst: false, pair: -1, at: -1, see: -1, hover: -1, links: [], linkN: 24, near: new Set(), drawn: [0, 0, 0] };
  const box = e => { const r = e?.getBoundingClientRect(); return r && r.width && r.height ? r : null; };
  /* three layouts, with the limits of the style sheet: a sheet on upright phones and small tablets, a panel at the side without the strip on short screens, and the wide one */
  const small = matchMedia('(max-width:559.98px),(max-width:820px) and (min-height:500.02px)'), lying = matchMedia('(max-height:500px) and (min-width:560px)'), flow = () => small.matches || lying.matches; // flow: the whole panel scrolls as one
  /* how much further back the camera stands on this screen than on a wide one; the scene goes by the same measure */
  let cover = [0, 0]; const lens = () => Math.max(1, 1.2 * innerHeight / Math.max(1, innerWidth - cover[0]), .86 * innerHeight / Math.max(1, innerHeight - cover[1]));
  const overview = () => st.view === 'home' || st.view === 'word' || st.burst;
  function inset() {
    const sheet = small.matches, H = innerHeight, l = sheet ? 0 : $('side').getBoundingClientRect().right; let b = sheet ? !$('shelf').hidden ? $('shelf').offsetHeight + 8 : st.view === 'home' ? $('side').offsetHeight + 8 : H * .46 : lying.matches ? vols().length ? 0 : -52 : vols().length ? $('strip').offsetHeight - 3 : 118;
    /* The smaller of the two galaxies hangs at the lower right, where small screens have the zoom buttons: the pair moves up, and shrinks a little if it must, until it hangs clear of them */
    if (flow() && S.shape === 'twin' && bibleOnly() && overview()) { const top = sheet ? Math.max(70, H - b - 144) : $('zoom').getBoundingClientRect().top, w = innerWidth - l, h = .43 * (w - (w < 620 ? 28 : 80)); b = Math.max(b, Math.min(H + 64 - 2 * top + h, H - top - 6, H - 76 - .75 * h)); }
    /* small galaxies hang close to the top edge, so with volumes on the picture begins below the buttons */
    cover = [l, b]; S.setInset(l, b, vols().length && (overview() || st.view === 'source') ? Math.max(0, ...['lang', 'shape', 'books'].map(k => box($(k))?.bottom || 0)) : 0);
  }
  function setSheet(full) { $('side').classList.toggle('full', full); $('grab').setAttribute('aria-expanded', full); $('grab').setAttribute('aria-label', full ? 'Shrink the panel' : 'Expand the panel'); }
  { let y0 = 0, dragged = false; $('grab').addEventListener('pointerdown', e => { y0 = e.clientY; dragged = false; $('grab').setPointerCapture(e.pointerId); }); $('grab').addEventListener('pointerup', e => { const dy = e.clientY - y0; if (Math.abs(dy) > 14) { dragged = true; setSheet(dy < 0); } }); $('grab').addEventListener('click', () => { if (!dragged) setSheet(!$('side').classList.contains('full')); dragged = false; }); }
  // ---------- what is lit
  const orgHas = (v, i = st.org) => !hers(v) && !!st.w.mask.get(v)?.some(g => st.w.orig[i].gs.has(g)), allow = v => (!st.side || st.side === sideOf(v)) && (st.org < 0 || orgHas(v));
  const nOrg = (v, i) => st.w.mask.get(v).filter(g => st.w.orig[i].gs.has(g)).length, nOf = v => !st.w.cnt.has(v) || !allow(v) ? 0 : st.org < 0 ? st.w.cnt.get(v) : nOrg(v, st.org);
  /* how often the word stands in each Testament and in her books, under the chosen original word or spelling. She wrote in English: with an original word chosen, her books are left out */
  function sides(i = st.org) { const w = st.w; if (i < 0) return { ot: w.ot, nt: w.nt, ew: w.lw || 0 }; let a = 0, b = 0; for (const v of w.cnt.keys()) if (nt(v)) b += nOrg(v, i); else if (!hers(v)) a += nOrg(v, i); return { ot: a, nt: b, ew: 0 }; }
  const foreOn = () => st.org < 0 && (!st.side || st.side === 'ot');
  /* one rule for every list, count, sentence and line while a filter is on: the link belongs to the word (w.rule), and at least one of its two verses passes the filter */
  const filtered = () => st.side !== '' || st.org >= 0, passes = e => !filtered() || nOf(e[0]) > 0 || nOf(e[1]) > 0;
  function tally() { const w = st.w; st.per = new Uint32Array(books.length); st.anch = []; st.told = !!w && w.fore.size > 0 && st.side === 'ot'; st.pairs = !w ? [] : w.fore.size || !filtered() ? w.pairs : w.pairs.filter(passes); st.quotes = !w?.cites || st.told ? [] : filtered() ? w.cites.filter(passes) : w.cites; if (!w) return; if (st.told) for (const v of w.fore) st.per[D.bookOf[v]]++; else for (const v of w.cnt.keys()) st.per[D.bookOf[v]] += nOf(v);
    const g = new Map(), add = v => { const c = D.chapOf[v]; (g.get(c) || g.set(c, []).get(c)).push(v); }; if (!st.told) for (const v of w.cnt.keys()) if (nOf(v)) add(v); if (foreOn()) for (const v of w.fore) add(v); for (const [c, L] of g) { const b = chapName(c)[0]; if (!st.anch[b] || L.length > st.anch[b].length) st.anch[b] = L; } }
  const foreIn = b => !st.w || !foreOn() ? [] : [...st.w.fore].filter(v => D.bookOf[v] === b).sort((x, y) => x - y);
  /* stars outside the text on screen stay, but dim */
  const emph = test => S.emphasise(test || (english() ? null : within), !!test); // the second value: a chosen book is lifted, a whole language is not
  function light(wave) { tally(); st.lit = new Map(); if (!st.w) { S.setHits(null); S.clearArcs(); return; } for (const [v, s] of st.w.hits) if (st.w.cnt.has(v) ? allow(v) : !filtered() || st.told && v < D.ot) st.lit.set(v, s); S.setHits(st.lit, wave); }
  const thin = e => [e[0], e[1], Math.min(1, e[2] / 230)];
  const foretelling = () => st.w.fore.size && foreOn() ? st.w.threads.slice(0, st.w.fore.size) : [];
  function threads(spread) { const w = st.w; if (!w) return; let L = w.threads; if (filtered()) { const F = foretelling(), M = st.told ? [] : w.full.filter(passes); L = [...F, ...M.slice(0, w.either ? 1500 : 2900).map(thin)]; st.drawn = [L.length, M.length, F.length]; const R = w.roses?.(st.quotes); st.rose = R?.say || ''; if (R) L.push(...R.lines); } S.setArcs(L, 0, spread ?? 1.3, .45); }
  /* the sentences about the lines on screen; under a filter only the index can say it rightly. Hers are told apart from the readers' links */
  const lines = () => { const w = st.w, f = filtered(); return [(srcOn[0] || srcOn[1]) && mixed() && !inBible(w) ? '' : f ? st.side === 'ew' ? '' : w.sayThreads ? w.sayThreads(...st.drawn) : '' : w.threadSay, f ? st.rose : w.sayCites].filter(Boolean).join(' '); };
  /* the places where volume b cites the Bible, or where Bible book b is cited: [paragraph, verse, weight]. With a word on, those that touch the word, the strongest first */
  function quoted(b) {
    if (st.w) return st.quotes.filter(e => D.bookOf[e[0]] === b || D.bookOf[e[1]] === b); if (!volume(b)) return [];
    return inHand(srcB(b)) ? EN.citedIn(srcB(b)).list.map(([p, v]) => [p, v, .5]) : [];
  }
  /* a book page draws the strongest links between that book and the others (or, when there are none, those inside it), few enough that its own stars stay the subject */
  const MOST = 200;
  function bookThreads(b) {
    const Q = english() && !st.told ? quoted(b) : [], some = (L, n) => L.length <= n ? L : Array.from({ length: n }, (_, i) => L[Math.floor(i * L.length / n)]); // of many equal ones an even choice, so that no chapter is left out
    if (volume(b)) { const use = st.w ? Q.slice(0, MOST) : some(Q, MOST); st.mine = { b, out: Q, out0: Q, n: 0, drawn: 0, told: 0, hers: Q.length, shown: use.length }; if (use.length) S.setArcs(st.w ? use : use.map(e => [...e, .24 / Math.sqrt(use.length + 1)]), 0, .7, .1); else S.clearArcs(); return; } // without a word her lines are a quiet veil: the book itself is the subject
    const inB = v => D.bookOf[v] === b, out = [], inner = []; if (!st.told) for (const e of st.w.full) { const p = inB(e[0]), q = inB(e[1]); if ((p || q) && passes(e)) (p && q ? inner : out).push(e); }
    const F = foretelling().filter(e => inB(e[0]) || inB(e[1])), L = out.length ? out : inner, use = L.slice(0, Math.max(0, MOST - F.length)), k = use.length > 60 ? .7 : 1; const cite = Q.slice(0, 80); st.mine = { b, out, n: L.length, drawn: use.length, told: F.length, inside: !out.length, out0: Q, hers: Q.length, shown: cite.length }; S.setArcs([...F, ...use.map(e => { const t = thin(e); t[2] *= k; return t; }), ...cite], 0, .7, .1);
  }
  const focusSource = s => { emph(v => D.srcOf[v] === s); if (st.w) S.arcFocus((x, y) => D.srcOf[x] === s || D.srcOf[y] === s, 1.5); };
  function focusBook(b, gain) { if (b < 0) { emph(null); if (st.w) S.arcFocus(null); return; } emph(v => D.bookOf[v] === b); if (st.w) S.arcFocus((x, y) => D.bookOf[x] === b || D.bookOf[y] === b, gain); }
  function hoverBook(b) { if (b === st.hover) return; st.hover = b; if (SKY.length > 12) tick = 0; $('strip').querySelectorAll('#bars .on,#vols .on').forEach(e => e.classList.remove('on')); const on = b >= 0 ? b : st.book; if (on >= 0) $('strip').querySelector(`[data-book="${on}"]`)?.classList.add('on'); if (st.pair >= 0) return; if (st.view === 'word' || st.view === 'home') focusBook(b); else if (st.view === 'source') { if (b < 0) focusSource(st.src); else focusBook(b); } else if (st.view === 'book') { if (b < 0 || b === st.book) focusBook(st.book, 1.5); else { emph(v => D.bookOf[v] === st.book || D.bookOf[v] === b); if (st.w) S.arcFocus((x, y) => { const p = D.bookOf[x], q = D.bookOf[y]; return p === b && q === st.book || q === b && p === st.book; }, 3); } } else if (st.burst) S.arcFocus(b < 0 ? null : (x, y) => D.bookOf[y] === b); }
  // ---------- navigation
  const untip = () => $('tip').classList.remove('v'), sync = () => { const q = $('q'); q.value = st.w ? st.w.name : ''; q.lang = scriptOf(q.value); $('clear').hidden = !q.value; };
  /* where the reader was on the word's page and on the book's page, for the way back */
  const seat = {}, pageId = view => [view, LG.code, st.w?.k ?? '', view === 'book' ? st.book : view === 'source' ? st.src : ''].join('|'); let shown = null;
  const VIEW = {}; let zoomT;
  /* every page goes through here. Focus lands on `aim` when that is named, else on the new heading; it never falls to the bare page */
  function show(view, back, aim) {
    if (shown?.el.isConnected && (shown.view === 'word' || shown.view === 'book')) seat[shown.view] = { id: shown.id, sc: (flow() ? shown.el : shown.el.querySelector('.scroll')).scrollTop, at: shown.view === 'book' ? shown.at : -1 };
    clearTimeout(zoomT); closeFind(); untip(); if (!carry) wish = null; hush(); settle(); setSheet(false); st.view = view; st.hover = -1; $('side').classList.toggle('idle', view === 'home'); sync();
    const a = document.activeElement, B = $('body'), had = started && (!a || a === document.body || B.contains(a) || $('crumb').contains(a) || a === $('q') && view !== 'home');
    const el = document.createElement('div'); el.className = 'view' + (back ? ' back' : ''); el.innerHTML = VIEW[view](); B.replaceChildren(el); shown = { view, id: pageId(view), el, at: -1 }; if (view === 'home') trim(); if (had) land(aim && el.querySelector(aim)); bars(); crumb(); if (flow()) inset();
  }
  /* back on a page: the place in its list, and the row the reader came from */
  function resume(aim) {
    const s = seat[st.view], el = scr(), a = document.activeElement, e = $('body').querySelector(aim); if (el && s?.id === pageId(st.view)) el.scrollTop = s.sc; if (!e) return; if (a === document.body || $('body').contains(a)) e.focus({ preventScroll: true });
    const r = e.getBoundingClientRect(), p = (flow() ? $('body') : el).getBoundingClientRect(); if (r.top < p.top + 8 || r.bottom > p.bottom - 24) e.scrollIntoView({ block: 'center' });
  }
  function toBook() { const v = st.verse, s = seat.book, c = s?.id === pageId('book') && s.at >= 0 ? D.chapOf[v] : -1; goBook(st.book, true, false, { at: c, quiet: true }); resume(`.verse[data-verse="${v}"]`); }
  function toWord() { const b = st.view === 'source' ? -1 : st.book; goWord(st.w.k, true); if (b >= 0) resume(`.row[data-book="${b}"]`); }
  /* the start buttons carry as many meanings as fit, never half a word */
  function trim() { for (const e of $('body').querySelectorAll('.start small')) { const L = (e.dataset.all ||= e.textContent).split(', '); e.textContent = e.dataset.all; while (L.length > 1 && e.scrollWidth > e.clientWidth) { L.pop(); e.textContent = L.join(', '); } } }
  function land(e) { if (!e || e.disabled) { e = $('body').querySelector('h1'); if (e) e.tabIndex = -1; } e?.focus({ preventScroll: true }); }
  function goHome(stay) { trail = null; Object.assign(st, { w: null, book: -1, src: -1, verse: -1, side: '', org: -1, burst: false, pair: -1 }); light(); emph(null); if (stay !== true) S.home(); show('home', true); if (started && !stay && !bibleOnly()) readdress(); }
  function goWord(k, back, stay) { const W0 = st.w, W = word(k); if (!W) return; Object.assign(st, { w: W, book: -1, src: -1, verse: -1, all: back ? st.all : false, burst: false, pair: -1 }); if (!back || W0?.k !== k) Object.assign(st, { side: '', org: -1, tab: 'books', pairN: 40, open: new Set() }); if (!tabs().some(t => t[0] === st.tab)) st.tab = 'books'; light(!back); threads(); emph(null); if (!stay) S.home(back ? undefined : 1500); show('word', back); }
  /* o.at: the chapter to open, o.quiet: without scrolling to it, o.focus: with the focus on its name */
  function goBook(b, back, stay, o = {}) { need(srcB(b)); Object.assign(st, { book: b, src: -1, verse: -1, at: -1, burst: false, pair: -1, rest: 0, settling: !stay, mine: null }); if (st.w) { light(); bookThreads(b); } else { S.setHits(null); if (volume(b)) { tally(); bookThreads(b); } else S.clearArcs(); } const c = o.at >= 0 && books[b].c.length > 1 ? o.at - D.chapStart[b] : -1; if (!stay && c < 0) S.flyBook(b); show('book', back); focusBook(b, 1.5); if (c >= 0) toChapter(c, { fly: !stay, top: true, ...o }); }
  /* where the lines of a page about one star go, as [star, weight]: from a verse to the verses linked to it and to the paragraphs that cite it; from a paragraph to the verses it cites */
  function rays(v) {
    if (hers(v)) { const L = [], seen = new Set(); for (const c of citesOf(v)) for (const [a, z] of c.ranges) for (let x = a; x <= (wide(a, z) ? a : z) && L.length < 60; x++) if (isOn(x) && !seen.has(x)) { seen.add(x); L.push([x, 150]); } st.links = L; st.hid = st.cut = 0; st.by = []; return L.slice(); }
    const all = X.of(v); st.links = all.filter(x => isOn(x[0])); st.hid = all.length - st.links.length; st.by = citing(v); const near = st.by.filter(c => !c.wide), seen = new Set(); st.cut = Math.min(60, st.links.length); return [...st.links.slice(0, 60), ...(near.length ? near : st.by).filter(c => !seen.has(c.star) && seen.add(c.star)).slice(0, 40).map(c => [c.star, 110])];
  }
  function raise(v) { st.rays = rays(v); const L = st.rays; if (st.w) light(); return () => { const near = new Set(L.map(x => x[0])); near.add(v); const h = new Map(st.w ? st.lit : null); for (const [x] of L) if (!h.has(x)) h.set(x, .8); h.set(v, 1.7); S.setHits(h, false); S.emphasise(x => near.has(x)); S.setArcs(L.map(([b, w]) => [v, b, Math.min(1, w / 200)]), 1, .7, .1); }; }
  function goVerse(v, fly = true, aim) { need(D.srcOf[v]); Object.assign(st, { verse: v, book: D.bookOf[v], src: -1, burst: false, pair: -1, linkN: 24, byN: 3 }); const glow = raise(v); if (st.by.length) st.linkN = 5; show('verse', false, aim); glow(); if (fly) S.flyVerse(v); }
  /* a whole Testament: its galaxy, and its books in order */
  function goSource(s, back, stay) { if (s > 1) { goBook(s + 64, back, stay); return; } need(s); Object.assign(st, { src: s, book: -1, verse: -1, at: -1, burst: false, pair: -1, rest: 0, settling: !stay }); if (st.w) { light(); threads(.6); } else { S.clearArcs(); S.setHits(null); } if (!stay) S.flySource(s); show('source', back); focusSource(s); }
  /* after a scroll or pinch settles, the panel follows: inward to the book and the verse, outward to the book, then the word or the whole Bible */
  const resting = () => { const { C, G } = S; return !S.flying && !S.morphing && Math.abs(Math.log(C.d / G.d)) < .02 && Math.hypot(C.t[0] - G.t[0], C.t[1] - G.t[1], C.t[2] - G.t[2]) < C.d * .02; };
  function follow() {
    if (!resting()) { zoomT = setTimeout(follow, 120); return; } if (finding) return; // the view still glides after the last press: only where it stops counts
    const d = S.C.d, v = d < 2.6 ? focusVerse() : -1; if (v >= 0) { if (v !== st.verse) goVerse(v, false); return; } if (st.burst || st.pair >= 0) return;
    const c = nearChap(), seen = inView(c), b = chapName(c)[0], out = Math.max(85, Math.min(210, (st.rest || 0) * 1.25)), whole = () => st.w ? goWord(st.w.k, true, true) : goHome(true), into = (q, back) => goBook(q, back, true, { at: q === b && atChapter(c) ? c : -1 });
    if (st.view === 'home' || st.view === 'word') { if (d < 45 && seen) into(b); }
    else if (st.view === 'source') { if (d > Math.max(140, (st.rest || 0) * 1.2)) whole(); else if (d < 45 && seen) into(b); }
    else if (st.view === 'book') { if (d > out) whole(); else if (d < 45 && seen && b !== st.book) into(b); else if (b === st.book && atChapter(c)) { if (st.at !== c) toChapter(c - D.chapStart[b], { fly: false, top: true }); } else if (st.at >= 0 && !atChapter(c)) closeChapter(); }
    else if (d > 85) whole(); else if (d > 6) into(seen && d < 45 && Math.hypot(...[0, 1, 2].map(j => S.live[st.verse * 3 + j] - S.C.t[j])) > d * .5 ? b : st.book, true);
  }
  const place = () => [st.view, st.w?.k, st.src, st.book, st.at, st.verse, st.burst, st.pair].join();
  S.on('zoom', () => { st.homeward = null; untip(); clearTimeout(zoomT); zoomT = setTimeout(follow, 620); });
  /* lines from one verse to every verse with the word */
  function burst(v, stay, aim) { if (!st.w) return; if (filtered() && (!st.w.cnt.has(v) || !allow(v) || st.told)) { st.side = ''; st.org = -1; light(); toast('This place is outside the filter, so the filter was cleared.'); } st.burst = true; if (!st.rays.length || st.verse !== v) st.rays = []; st.pair = -1; const T = [...st.w.cnt.keys()].filter(x => x !== v && allow(x)), CAP = 2400, A = T.length > CAP ? Array.from({ length: CAP }, (_, i) => T[Math.floor(i * T.length / CAP)]) : T; st.burstN = T.length + (st.w.cnt.has(v) ? 1 : 0); st.burstA = A.length; const h = new Map(T.map(x => [x, st.w.hits.get(x)])); h.set(v, 2); S.setHits(h, false); emph(null); S.setArcs(A.map(b => [v, b, .35]), 2, 1.5, .5); if (!stay) S.home(2400); if (st.view === 'verse') show('verse', true, aim); else crumb(); }
  /* a word chosen inside a verse becomes the search, and its lines run out from that verse */
  function follows(k, v) { const from = st.verse; if (st.w?.k !== k) goWord(k, false, true); if (from !== v || st.view !== 'verse') goVerse(v, false); burst(v); }
  // ---------- changing the text
  /* what the reader chooses here counts more than the address the page was opened with */
  /* A single name can be a Bible word. The final separator in #all- or #life- means a shelf with no search. */
  function readdress() {
    const a = address(), id = bibleOnly() ? '' : shortId(), w = !id || !st.w || st.view !== 'word' ? '' : english() ? st.w.head : st.w.num;
    if (!id && !location.hash) return;
    const tag = standaloneGroup(id) || id && !id.includes('.') && !w && EN.look(id) >= 0 ? id + '-' : id;
    const h = [a.shape && S.shape, id && !english() && LG.code, tag, w && encodeURIComponent(w.replace(/ /g, '-'))].filter(Boolean).join('-');
    try { history.replaceState(null, '', h ? '#' + h : location.pathname + location.search); } catch { /* a page inside another page */ }
  }
  /* the original words behind an English one, row by row as in the Words tab: { code: the text it belongs to, parts: [Strong's number, its sound, how often] }. A row may join several dictionary words. */
  const behind = w => w.phrase ? [] : w.orig.map(o => !o.key ? null : { code: o.lang === 'Greek' ? 'grk' : 'heb', parts: o.parts?.length ? o.parts : [[o.key, o.name, o.n]] });
  const numbered = (L, key) => L.IX.byKey.get(L.IX.open?.[key] ?? key);
  /* The words of the three texts that belong together on this walk, { en, heb, grk } with null where there is none, and the verse of the last change (v). Going away and coming back leads to the very word the reader left. */
  let trail = null, asked = 0;
  /* The same word in another text: the original it mostly stands for, or the English it mostly becomes.
     On a verse that has the word (at), the word standing there comes first: “loved” in John 3:16 is ἠγάπησεν, not the noun ἀγάπη */
  const SAME = { Christ: { heb: 'H4899' } }; // the same title: the Anointed One
  function twin(w, from, to, org = -1, at = -1) {
    const here = at >= 0 && w.cnt.has(at) ? to.IX.tokens(at).map(t => t[2]) : [], most = L => L.length ? L.sort((a, b) => b[1] - a[1])[0][0] : null;
    if (to === LANGS.en) return most((w.en || []).filter(e => here.includes(e[0])).map(e => [e[0], e[2]])) ?? w.main ?? null;
    if (from !== LANGS.en) { const e = trail?.en ?? w.main; return e == null ? null : twin(EN.word(e), LANGS.en, to); }
    if (here.length && org < 0) { const k = most(here.map(k => [k, sum(to.IX.fam[k].en.filter(e => e[0] === w.k).map(e => e[1]))]).filter(e => e[1])); if (k != null) return k; }
    const all = behind(w), L = all.filter(o => o?.code === to.code); if (all[org]?.code === to.code) L.unshift(all[org]); for (const o of L) for (const [key] of [...o.parts].sort((a, b) => b[2] - a[2])) { const k = numbered(to, key); if (k !== undefined) return k; }
    return numbered(to, SAME[w.head]?.[to.code]) ?? null;
  }
  /* why the word has no counterpart there */
  function why(w, from, to) { if (to === LANGS.en) return `“${w.name}” has no single English word.`; const e = from === LANGS.en ? w : trail?.en ?? w.main, x = typeof e === 'number' ? EN.word(e) : e; if (!x) return `“${w.name}” has no single ${to.name} word.`; const heb = to === LANGS.heb; if (!x.ot && !x.nt) return `${x.q} is only in Ellen White’s books, which are in English.`; return heb ? !x.ot ? `${x.q} is only in the New Testament, which was written in Greek.` : `${x.q} has no single Hebrew word behind it.` : !x.nt ? `${x.q} is only in the Old Testament, which was written in Hebrew and Aramaic.` : `${x.q} has no single Greek word behind it.`; }
  async function open(L) { if (!L.IX) { L.IX = await (L.wait ||= gunzip(L.data).then(b => withBible(() => createOriginal(D, X, b, EN, L.code)))); L.TXT = L.IX.TXT; } return L; }
  function paintLang(code, busy) { const g = $('lang'); if (!g) return; if (busy) g.setAttribute('aria-busy', 'true'); else g.removeAttribute('aria-busy'); g.querySelectorAll('[data-lang]').forEach(b => { const on = b.dataset.lang === code; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; }); }
  /* go: { k: a word of the new text, find: text to look up in it, key: the number of an original word }. Without it the reader keeps their place */
  async function setLang(code, go = null) {
    const L = LANGS[code], me = ++asked, box = $('q').value, typed = finding && !go && box.trim() && box !== st.w?.name ? box : ''; if (!L) return; hush(true); if (L === LG && !go) { paintLang(code); return; } paintLang(code, !L.IX);
    try { await open(L); } catch (e) { console.error(e); L.wait = null; if (me === asked) { paintLang(LG.code); toast(`The ${L.name} text could not be opened.`); } return; } if (me !== asked) return;
    const from = LG, w = from === LANGS.en && L !== from && st.w ? withBible(() => word(st.w.k)) || st.w : st.w, was = { view: st.view, v: st.verse, b: st.book, s: st.src, c: st.at, burst: st.burst }, mine = trail && trail[from.code] === (w ? w.k : null) ? trail : null; let k = null;
    if (go && 'key' in go) k = numbered(L, go.key) ?? null; else if (go && 'k' in go) k = go.k; else if (go?.find) k = L === LANGS.en ? seek(go.find, L.IX) : withBible(() => seek(go.find, L.IX)); else if (L === from) k = w?.k ?? null;
    else if (mine?.[code] != null && (!w || was.v === mine.v || was.v < 0)) k = mine[code]; else if (w) k = withBible(() => twin(w, from, L, st.org, was.view === 'verse' ? was.v : -1)) ?? mine?.[code] ?? null; else if (mine?.en != null) k = withBible(() => twin(EN.word(mine.en), LANGS.en, L));
    const lost = w && k == null && !go ? withBible(() => why(w, from, L)) : '', walk = go?.find || !w && !mine ? null : { ...(go ? {} : mine), [from.code]: w ? w.k : null, [code]: k, v: was.v };
    LG = L; IX = L.IX; TXT = L.TXT; ring = null; memory('galaxy-lang', code); document.documentElement.dataset.text = code; paintLang(code); const lack = code === 'heb' && !srcOn[0] ? 0 : code === 'grk' && !srcOn[1] ? 1 : -1; if (lack >= 0) sky([...ON, lack]); paintTop();
    Object.assign(st, { w: k == null ? null : word(k), side: '', org: -1, pair: -1, pairN: 40, tab: 'books', chap: -1 });
    if (!started) return; if (!go?.find) readdress(); if (lost) toast(lost); else if (lack >= 0) toast(`The ${SRC[lack].n} is on again, to show it in ${L.name}.`);
    if (go && k != null) goWord(k); else if (was.view === 'verse') { goVerse(was.v, was.burst && !(st.w?.cnt.has(was.v))); if (was.burst && st.w?.cnt.has(was.v)) burst(was.v); } else if (was.view === 'source') goSource(was.s, false, true); else if (was.view === 'book') goBook(was.b, false, true, { at: was.c }); else if (k != null) goWord(k); else goHome();
    trail = walk; if (typed) { $('q').value = typed; $('side').classList.add('finding'); openFind(); if (!document.activeElement?.matches?.(':focus-visible')) { $('q').focus(); $('q').setSelectionRange(typed.length, typed.length); } }
  }
  // ---------- turning books on and off
  /* the words of her books that the Bible does not have; wanted once, before the first volume is counted */
  function libWords() { return wordsIn ||= loader.load('words').then(w => { EN.setLibraryWords(w); }).catch(e => { wordsIn = null; throw e; }); }
  /* no more than four texts come at a time, in the order they were asked for */
  function bring(s) { if (s < 2 || !loader || inHand(s) || busy.has(s) || bad.has(s)) return; busy.set(s, 0); line.push(s); pull(); } // one that failed comes again only when the visitor asks for it
  /* busy is the only word on what is still awaited: news of an attempt that was given up finds nothing there, and changes nothing */
  function onward(id, p) { const s = SRC.findIndex(x => x.vol?.id === id); if (busy.has(s)) { busy.set(s, p); paintRow(s); } }
  async function pull() {
    if (running > 3 || !line.length) return; const s = line.shift(); if (!srcOn[s]) { busy.delete(s); paintRow(s); if (!busy.size) allIn?.(); pull(); return; } running++;
    try { const [vol] = await Promise.all([loader.load(SRC[s].vol.id, onward), libWords()]); await moment(); await EN.addVolumeSoon(s, vol, moment); busy.delete(s); arrived(s); }
    catch (e) { console.warn(e); busy.delete(s); lost(s, e.kind || 'broken'); } running--; pull();
  }
  /* several texts that come close together are shown in one go, but none waits long for the others */
  function arrived(s) { came.push(s); early.delete(s); paintRow(s); if (!S) { if (!busy.size) allIn?.(); return; } const t = performance.now(); comeAt ||= t; clearTimeout(comeT); comeT = setTimeout(settleIn, busy.size ? between(comeAt + 2500 - t, 0, 700) : 0); }
  function settleIn() {
    if (!started) { comeT = setTimeout(settleIn, 60); return; } comeAt = 0; const any = came.some(s => srcOn[s]), f = wish; came = []; useNow(); paintTop(); paintWait(); if (!any) return; if (!busy.size && !st.w && !finding) EN.warm(moment); const moves = heavens();
    if (f?.place) { const s = srcP(f.place); if (srcOn[s] && inHand(s)) { wish = null; if (!finding && !(f.place.v != null ? st.view === 'verse' && st.verse === f.place.v : st.view === 'book' && st.book === f.place.b)) { goPlace(f.place); return; } } }
    else if (f && english()) { const k = seek(f.find, IX); if (k != null && word(k)?.total) { wish = null; if (!finding) { goWord(k); return; } } else if (!busy.size && !bad.size) { wish = null; missing(f.find, k); } }
    refresh(true); if (moves) rejoin();
  }
  /* the galaxies have taken new places: the camera goes along to what the page is about */
  function rejoin() { if (overview()) S.home(2300); else if (st.view === 'source') S.flySource(st.src); else if (st.view === 'verse') S.flyVerse(st.verse); else if (st.at >= 0) S.flyChapter(st.at); else S.flyBook(st.book); }
  /* a word from a link that is in none of the books that are on. The page of the Bible alone keeps silent, as it always did */
  function missing(f, k) { if (k != null || !bibleOnly()) toast(IX.suggest(cut(f, 60)).msg || `“${cut(f, 60)}” is not in the books you have turned on.`); }
  /* When the line is dead the texts still waiting for their turn will not come either. The visitor gets one message for all, and one button */
  function lost(s, kind) { early.delete(s); const miss = s => { if (srcOn[s]) { bad.set(s, kind); failed.push(s); } }; miss(s); if (kind === 'quiet' || kind === 'local' || navigator.onLine === false) for (const x of line.splice(0)) { busy.delete(x); miss(x); } if (!busy.size) allIn?.(); paintRow(s); clearTimeout(failT); failT = setTimeout(giveUp, 250); }
  function giveUp() { if (!started) { failT = setTimeout(giveUp, 60); return; } const F = failed.filter(s => srcOn[s]), rest = ON.filter(s => !F.includes(s)); failed = []; if (!F.length) return; setOn(rest.length ? rest : [0, 1], { save: false, link: true }); if ($('shelf').hidden || $('shelf').classList.contains('browsing')) toast(faultSay()); }
  const faultOf = () => { const K = new Set(bad.values()); return K.has('gone') || K.has('broken') ? 'old' : K.has('local') ? 'local' : 'line'; };
  const faultSay = () => { const F = [...bad.keys()], k = faultOf(); return k === 'old' ? 'This page has been updated since you opened it. Reload it to open more books.' : k === 'local' ? 'Opened as a file, this page cannot load her books. Open it on the web.' : `${F.length === 1 ? SRC[F[0]].n : many(F.length, 'book')} could not be loaded. Check your connection.`; };
  /* the sky follows what is on and has come. true: it moves */
  function heavens() { const was = natural(); SKY = inSky(); const moved = !byHand() && !fixed && natural() !== was && S.setShape(natural()), turned = S.setSources(SKY); return !!(moved || turned); }
  /* another choice of sources, for the index, the sky and the buttons; the page itself is drawn by refresh */
  function sky(L, save = true) { setMask([...new Set(L)].sort((a, b) => a - b)); useNow(); if (save) memory('galaxy-books', srcId(ON)); for (const s of [...early]) if (!srcOn[s]) early.delete(s); const moves = heavens(); paintTop(); ON.forEach(bring); return moves; }
  function setOn(L, { save = true, link = false } = {}) {
    L = [...new Set(L)].sort((a, b) => a - b); if (!L.length || L.join() === ON.join()) return false; for (const s of L) bad.delete(s);
    const moved = sky(L, save);
    /* A dropped book cancels the requested place. A failed download may still be retried at that place. */
    if (wish && !link && (wish.place && !srcOn[srcP(wish.place)] || !busy.size && !bad.size)) wish = null;
    const alone = !english() && !srcOn[LG === LANGS.heb ? 0 : 1]; if (started && !link) readdress(); if (alone) { const t = LG; setLang('en').then(() => toast(`The ${t.part} is off, so the text is English again.`)); } else if (started) refresh(); if (flow()) inset(); if (moved && started) { untip(); S.home(2300); st.homeward = place(); } return true;
  }
  /* The visitor goes to a page that lies in source s. One that is off comes on, and a line says so; one whose text is still on its way shows its stars already */
  function need(s) { if (!inHand(s)) early.add(s); if (!srcOn[s]) bad.delete(s); if (srcOn[s]) { if (!SKY.includes(s)) heavens(); return; } sky([...ON, s]); renew(); if (started) readdress(); toast(`${SRC[s].n} is on now.`); }
  /* After every change of the books the word on screen is asked for again: its numbers are new, and its original words may stand in another order, or be gone. Returns the word when it is no longer there */
  function renew() {
    const w0 = st.w, o = w0?.orig[st.org]; let gone = null; if (w0 && english()) { const w = word(w0.k); if (w?.total || w && !w0.total) { st.w = w; st.org = o ? w.orig.findIndex(x => x.key || o.key ? x.key === o.key : x.name === o.name && x.lang === o.lang) : -1; } else { gone = w0; Object.assign(st, { w: null, side: '', org: -1 }); } }
    if (st.side && !(st.side === 'ew' ? vols().length : srcOn[SIDE.indexOf(st.side)])) st.side = ''; if (st.w && !tabs().some(t => t[0] === st.tab)) st.tab = 'books'; return gone;
  }
  /* what the visitor is typing, the place in it and the chosen line of the list stay as they are while the page changes behind them */
  const lineId = s => s && [s.type, s.k, s.q, s.v, s.b, s.c].join('|');
  function undisturbed(fn) {
    const was = carry; carry = true; try { calmly(fn); } finally { carry = was; }
  }
  function calmly(fn) {
    const q = $('q'), open = finding, had = document.activeElement === q, text = q.value, typed = open || had && text !== (st.w?.name || ''), from = q.selectionStart, to = q.selectionEnd, id = lineId(sug[pickI]); fn(); if (!typed) return;
    if (had && document.activeElement !== q) q.focus(); q.value = text; if (had) q.setSelectionRange(from, to); if (!open) return; openFind(); const i = sug.findIndex(s => lineId(s) === id); if (i >= 0 && i !== pickI) { pickI = i; point(); }
  }
  /* The page on screen, drawn again after books were turned on or off or a text has come. What is no longer there gives way to the page above it. */
  const refresh = wave => undisturbed(() => {
    const sc = scr()?.scrollTop || 0; paintTop(); const w0 = renew(), gone = w0 ? `${w0.q} is not in the books you have turned on.` : ''; st.pair = -1;
    const off = (st.view === 'book' || st.view === 'verse') && !bookOn(st.book) || st.view === 'source' && !srcOn[st.src];
    if (off || gone && st.view === 'word') { if (st.w) goWord(st.w.k, true, true); else goHome(true); }
    else if (st.view === 'home') { light(); emph(null); repaint(sc); }
    else if (st.view === 'word') { light(wave); threads(.6); emph(null); repaint(sc); }
    else if (st.view === 'source') { light(); if (st.w) threads(.6); repaint(sc); focusSource(st.src); }
    else if (st.view === 'book') { const c = st.at; if (st.w) light(); else { S.setHits(null); tally(); } if (st.w || volume(st.book)) bookThreads(st.book); else S.clearArcs(); repaint(sc); focusBook(st.book, 1.5); if (c >= 0) { toChapter(c - D.chapStart[st.book], { fly: false, quiet: true }); scr().scrollTop = sc; } }
    else { const b = st.burst && st.w?.cnt.has(st.verse); st.burst = false; const glow = raise(st.verse); if (b) burst(st.verse, true); else glow(); repaint(sc); }
    if (gone) toast(gone); bars(); crumb(); if (!$('shelf').hidden && $('shelf').classList.contains('browsing')) browseBooks();
  });
  function repaint(sc) { hold(() => { const el = $('body').firstChild; el.innerHTML = VIEW[st.view](); el.style.animation = 'none'; if (st.view === 'home') trim(); }); const e = scr(); if (e) e.scrollTop = sc; shown.id = pageId(st.view); }
  /* the names of the shapes, the button of the books and the search box follow what is on */
  function paintTop() {
    const V = vols(), t = scope(), b = $('books'), lib = V.length > 0; document.documentElement.classList.toggle('lib', lib); document.documentElement.classList.toggle('solo', !srcOn[0] && !srcOn[1]); document.documentElement.classList.toggle('one', ON.length === 1); b.querySelector('.long').textContent = lib ? t : 'Books'; b.querySelector('.brief').innerHTML = `Books${lib ? `<b>${ON.length}</b>` : ''}`; b.classList.toggle('count', lib); b.setAttribute('aria-label', `Books: ${t}. Choose what is in the sky.`); if (busy.size) b.setAttribute('aria-busy', 'true'); else b.removeAttribute('aria-busy');
    $('q').placeholder = english() && lib ? srcOn[0] || srcOn[1] ? 'Search a word, verse or book' : 'Search a word or place' : LG.ask; paintShape(); $('strip').setAttribute('aria-label', lib ? 'Quick view of the books' : 'Quick view of all 66 books'); $('zoom').querySelector('[data-z="0"]').setAttribute('aria-label', bibleOnly() ? 'Show the whole Bible' : 'Show everything'); $('strip').querySelector('[data-crumb=home]')?.replaceChildren(root());
    if (!$('shelf').hidden) paintShelf();
  }
  const NAMES = { milkyway: 'Milky Way', twin: 'Separate galaxies' }, root = () => english() && !bibleOnly() ? scope() : LG.root;
  function paintShape() { $('shape').querySelectorAll('button').forEach(b => { const on = b.dataset.shape === S.shape, t = NAMES[b.dataset.shape]; b.textContent = b.title = t; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; }); }
  // ---------- panel views
  const chevron = '<svg width="10" height="16" viewBox="0 0 10 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 1.5 1.8 8 8 14.5"/></svg>', cross = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="8.5" fill="rgba(255,255,255,.28)"/><path d="m6 6 6 6m0-6-6 6" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/></svg>';
  const credit = () => !srcOn[0] && !srcOn[1] ? `<p class="small">Text: Ellen G. White, ${vols().length < 4 ? vols().map(s => `${esc(SRC[s].n)}, ${esc(edition(SRC[s].vol).slice(4))}`).join('. ') : many(vols().length, 'book')}. <button class="ln" data-shelf="about">About ${vols().length === 1 ? 'this book' : 'her books'}</button></p>` : `<p class="small">${english() ? 'Text: Berean Standard Bible, public domain.' : `${LG.name} text and word numbers: Berean Standard Bible tables, public domain.`} Verse links, ranked by readers’ votes: <a href="https://www.openbible.info/labs/cross-references/" target="_blank" rel="noopener">OpenBible.info</a>, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC\u00a0BY</a>.${vols().length ? ' <button class="ln" data-shelf="about">About Ellen White’s books</button>' : ''}</p>`;
  const waiting = () => { const L = ON.filter(s => busy.has(s)); return L.length ? `<div data-wait="${L.length}"><div class="wait"><i style="width:${share(L)}%"></i></div><p class="small">Loading ${L.length === 1 ? esc(SRC[L[0]].n) : many(L.length, 'book')}${wish?.find ? `, then “${esc(cut(wish.find, 60))}”.` : ''}</p></div>` : ''; }, share = L => Math.max(4, L.reduce((a, s) => a + (busy.get(s) || 0), 0) / L.length * 100);
  /* the line on the page about texts still on their way: it counts down, and goes when nothing is awaited any more */
  function paintWait() {
    const e = $('body').querySelector('[data-wait]'), shelf = $('shelf'), h = !shelf.hidden && shelf.querySelector('[data-loading]'); if (!e && !h) return;
    const L = ON.filter(s => busy.has(s)); if (h) { const t = L.length ? `Loading ${many(L.length, 'book')}` : ''; if (h.textContent !== t) h.textContent = t; }
    if (!e) return; if (!L.length) e.remove(); else if (+e.dataset.wait !== L.length || wish?.find && !e.textContent.includes(cut(wish.find, 60))) e.outerHTML = waiting(); else e.querySelector('i').style.width = share(L) + '%';
  }
  const h2 = (t, style = '', id = '') => `<h2 class="h"${id ? ` id="${id}"` : ''}${style ? ` style="${style}"` : ''}>${t}</h2>`, back = to => `<button data-back aria-label="Back to ${esc(to)}">${chevron}${st.w && st.view === 'book' ? own(to) : esc(to)}</button>`;
  /* where the text on screen has no such book */
  const outside = (v, book) => { if (hers(v)) return `<div class="out-note"><p>Ellen White wrote in English, so her books are not part of the ${LG.name} view.</p><button data-lang="en">${book ? 'Search it in English' : 'Show the English page'}</button></div>`; const L = native(v), t = book ? tongueOf(D.bookOf[v]) : tongue(v); return `<div class="out-note"><p>This ${book ? 'part of the Bible' : 'verse'} was written in ${t}.</p>${has(L) ? `<button data-lang="${L.code}">Read it in ${book || v === TURN ? L.name : t}</button>` : ''}</div>`; };
  const orgName = o => o.name === 'other' ? english() ? 'other original words' : 'other spellings' : o.name, nameOf = i => { const o = st.w.orig[i]; return `${orgName(o)}${o.lang ? ` (${o.lang})` : ''}`; };
  const half = () => st.side && ({ ot: 'Old Testament', nt: 'New Testament', ew: 'Ellen White’s books' })[st.side];

  /* what the links on the page have in common, with the filter named */
  function rule() { const w = st.w, o = w.orig[st.org], q = tell(w.q), by = !o ? '' : english() ? `with ${esc(orgName(o))}` : o.name === 'other' ? 'in another spelling' : `in the spelling ${own(o.name)}`, side = half(), at = side && `in the ${side}`; return w.either ? side ? `a verse ${at} has ${q} ${by}`.trim() : `either verse has ${q} ${by}`.trim() : `both verses have ${q}${by || at ? `, at least one ${[by, at].filter(Boolean).join(' ')}` : ''}`; }
  /* how many of a book's links the lines show */
  function drawn() { const m = st.mine; if (!m || !m.n && !m.told) return ''; const F = m.told ? `the ${many(m.told, 'foretelling passage')}` : '', L = !m.drawn ? '' : m.drawn < m.n ? `the strongest ${fmt(m.drawn)} of ${fmt(m.n)} links` : m.n === 1 ? 'the one link' : `all ${fmt(m.n)} links`; return `Lines show ${[F, L].filter(Boolean).join(' and ')}${m.inside && m.n ? ` inside ${esc(books[m.b].n)}` : ''}.`; }
  /* the same for her citations: how many of them the rose lines show */
  function drawnHers() { const m = st.mine; if (!m?.hers) return ''; if (!st.w && volume(m.b)) { const { left, refs } = EN.citedIn(srcB(m.b)), T = srcOn[0] && srcOn[1] ? '' : ` in the ${srcOn[0] ? 'Old' : 'New'} Testament`; return `${refs === 1 ? 'One Bible reference is' : `${fmt(refs)} Bible references are`} printed in this book. Lines show ${m.shown < m.hers ? `${fmt(m.shown)} of the ${many(m.hers, 'passage')}` : m.hers === 1 ? 'the one passage' : `the ${many(m.hers, 'passage')}`} they name${T}.${left ? ' Passages longer than 12 verses are not drawn.' : ''}`; } const w = st.w, vol = volume(m.b), n = many(m.hers, 'place'), at = w ? m.out0.filter(e => w.cnt.has(e[1])).length : 0, who = vol ? 'she' : 'Ellen White', it = vol ? 'a verse' : esc(books[m.b].n), q = w && tell(w.q); return `Lines from ${vol ? 'this book' : 'her books'} show ${m.shown < m.hers ? `${fmt(m.shown)} of the ${n}` : m.hers === 1 ? 'the one place' : n} where ${who} cites ${!w ? 'the Bible' : !at ? `${it} in a paragraph with ${q}` : at === m.hers && vol ? `a verse with ${q}` : `${it}, and she or the verse has ${q}`}.`; }
  function filterChip() { const w = st.w; if (!w || !filtered()) return ''; const o = w.orig[st.org], side = half(), t = [o && nameOf(st.org), side].filter(Boolean).join(', '), html = [o && (english() || o.name === 'other' ? esc(nameOf(st.org)) : own(o.name)), side].filter(Boolean).join(', '), n = st.view === 'book' && bookIn(st.book) ? st.per[st.book] : sum(st.per); return `<button class="flt" data-unfilter aria-label="Showing only ${esc(t)}. Show all." style="padding-block:8px"><span style="white-space:normal">Only ${html}</span><b>${many(n, st.told ? 'passage' : 'time')}</b>${cross}</button>`; }
  /* the head of the first page: what is in the sky and what a star is */
  function hello() {
    if (!english()) return [`The ${LG.part} in ${LG.name}`, `Search in ${LG.letters}, by sound or by English meaning, or start with one of these.`]; if (bibleOnly()) return ['The Bible, every verse a star', 'Search any word to see everywhere it reaches, or start with one of these.'];
    const n = vols().length, T = ON.length - n, B = T === 2 ? 'The Bible' : T ? `The ${SRC[ON[0]].n}` : '', star = !n ? 'verse' : T ? 'verse or a paragraph' : 'paragraph'; return [!n ? B : B ? `${B} and ${n === 1 ? SRC[ON[ON.length - 1]].n : `${n}\u00a0books by Ellen White`}` : n === 1 ? SRC[ON[0]].n : `${n}\u00a0books by Ellen White`, `Every star is a ${star}. Search any word to see everywhere it reaches, or start with one of these.`];
  }
  VIEW.home = () => { const [t, sub] = hello(), V = english() ? vols() : [], start = LG.start.map(h => english() ? IX.byHead.get(h) : IX.byKey.get(h)).filter(k => k >= 0 && IX.total[k]); return `<div class="pad"><h1 class="big"${t.length > 30 ? ' style="white-space:normal"' : ''}>${esc(t)}</h1><p class="sub">${sub}</p>${waiting()}</div>
    <div class="start">${start.map(k => `<button data-word="${k}"><b>${own(IX.name(k))}</b><span>${fmt(IX.total[k])}</span>${english() ? '' : `<small>${esc(IX.fam[k].m)}</small>`}</button>`).join('')}</div>${english() && VOLS.length && !V.length ? `<button class="add" data-shelf="list"><i class="dot ew"></i><span>Add books by Ellen G. White</span>${chevron}</button>` : ''}${V.length ? `<h2 class="h byher" style="padding:8px 20px 8px">By Ellen G. White</h2><div class="chips byher" style="padding-bottom:10px">${V.slice(0, V.length > 9 ? 5 : 9).map(s => `<button data-book="${s + 64}"><i class="dot ew"></i>${esc(books[s + 64].n)}</button>`).join('')}${V.length > 9 ? `<button data-shelf="volumes">Show all ${V.length}</button>` : ''}</div>` : ''}
    <div style="padding:4px 20px 18px">${busy.size && english() ? IX.families ? `<p class="small" style="margin-bottom:6px">${fmt(IX.families)} words mapped so far.</p>` : '' : `<p class="small" style="margin-bottom:6px">${fmt(IX.families)} ${english() ? '' : LG.name + ' '}words mapped. ${mixed() ? 'The number counts all the books you have turned on.' : `The number is how often each appears${english() ? '' : ` in the ${LG.part}`}.`}</p>`}${credit()}</div>`; };
  /* the tabs of a word's page: only those that have something to show with the sources that are on */
  const mixed = () => english() && !bibleOnly(), inBible = w => w.ot + w.nt > 0 || w.fore.size > 0, tabs = () => { const w = st.w, V = english() && vols().length > 0, T = srcOn[0] + srcOn[1]; return [['books', 'Books'], both() && (!V || inBible(w)) && ['links', w.fore.size ? 'Foretold' : V ? 'Links' : 'Old to New'], V && T && ['cited', 'Citations'], ['orig', 'Words']].filter(Boolean); };
  /* total, then the share of each: gold, blue, rose, each with its name */
  function shares(n, part2) {
    const w = st.w, told = w.fore.size && !w.ot && srcOn[0], P = [srcOn[0] && ['ot', n.ot, told ? `${w.fore.size} passages` : fmt(n.ot), told ? 'Foretold in the Old Testament' : 'Old Testament'], srcOn[1] && ['nt', n.nt, told ? many(n.nt, 'time') : fmt(n.nt), told ? 'Named in the New Testament' : 'New Testament'], vols().length && ['ew', n.ew, told ? many(n.ew, 'time') : fmt(n.ew), told ? 'Named by Ellen White' : 'Ellen White']].filter(Boolean); if (P.length < 2) return '';
    return `<div class="split three${st.side ? ' f' : ''}${told ? ' told' : ''}">${P.map(([k, c, t, l]) => part2(k, t, l, !c && !(told && k === 'ot') || k === 'ew' && st.org >= 0)).join('')}</div>`;
  }
  /* a phrase of hers that this translation puts in other words */
  const printedAs = w => w.bible?.q && w.bible.n ? `<p class="as">This translation says <button class="ln" data-phrase="${esc(w.bible.q)}">“${esc(w.bible.q)}”</button>, ${many(w.bible.n, 'time')}.</p>` : '';
  /* a word from a link that is only in books that are off: where it is, and one touch to turn that on */
  function nowhere(w) { const off = (EN.suggest(w.head).off || []).filter(s => !srcOn[s]), t = !off.length ? 'Choose more books' : `Turn on ${off.length === 1 ? esc(SRC[off[0]].n) : off.length === 2 ? off.map(s => esc(SRC[s].n)).join(' and ') : `these ${off.length} books`}`;
    return `<div class="pad"><h1 class="big${w.name.length > 16 ? ' long' : ''}">${esc(w.name)}</h1><p class="note">${tell(w.say)}</p></div>${busy.size ? `<div class="pad">${waiting()}</div>` : `<button class="cta" ${off.length ? `data-on="${off.join()}"` : 'data-shelf="list"'}>${t}</button>`}<div style="height:16px;flex:none"></div>`; }
  VIEW.word = () => {
    if (!st.w.total && english()) return nowhere(st.w);
    const w = st.w, n = sides(), o = st.w.orig[st.org], mix = mixed(), none = mix ? '' : !n.ot ? 'nt' : !n.nt ? 'ot' : '';
    const part2 = (side, count, label, dead) => `<button class="${{ ot: 'o', nt: 'n', ew: 'e' }[side]}" data-side="${side}" ${dead ? 'aria-disabled="true" style="background:none;box-shadow:inset 0 0 0 1px var(--line);color:var(--ink2);opacity:1;cursor:default"' : ''} aria-pressed="${st.side === side}"><b>${count}</b><small>${label}</small></button>`;
    const split = mix ? shares(n, part2) : !english() ? '' : w.fore.size && !w.ot ? `<div class="split${st.side ? ' f' : ''}" style="grid-template-columns:1fr 1fr;height:66px">${part2('ot', `${w.fore.size} passages`, 'Foretold in the<br>Old Testament')}${part2('nt', many(n.nt, 'time'), 'Named in the<br>New Testament')}</div>` : `<div class="split${st.side ? ' f' : ''}" style="grid-template-columns:minmax(114px,${n.ot}fr) minmax(114px,${n.nt}fr)">${part2('ot', fmt(n.ot), 'Old Testament', !n.ot)}${part2('nt', fmt(n.nt), 'New Testament', !n.nt)}</div>`;
    const title = english() ? `<h1 class="big${w.name.length > 16 ? ' long' : ''}">${esc(w.name)}</h1>` : `<div class="orig-title ${LG.code}${w.phrase ? ' long' : ''}"><h1 lang="${LG.tag}" dir="${LG.dir}">${esc(w.name)}</h1>${w.phrase ? '' : `<p><i class="tr">${esc(w.tr)}</i> <span>${esc(w.m)}</span> <small>${[w.num && `Strong’s number ${esc(w.num)}`, w.aram && 'Aramaic'].filter(Boolean).join(', ')}</small></p>`}</div>`;
    const filt = filtered(), all = st.told ? 39 : !english() ? LG.of : st.side === 'nt' ? 27 : st.side ? 39 : 66, nb = st.per.reduce((a, x) => a + !!x, 0), part = english() ? half() : LG.part, hold = filt ? [...w.cnt.keys()].filter(allow) : [], nV = !mix ? 0 : filt ? hold.filter(v => !hers(v)).length : w.verses, nP = !mix ? 0 : filt ? hold.length - nV : w.paras, inAll = [nV && many(nV, 'verse'), nP && many(nP, 'paragraph')].filter(Boolean).join(' and '), reach = !part ? `${nb} of 66 books` : nb === all ? `all ${all} ${part} books` : `${nb} of the ${all} ${part} books`;
    const count = st.told ? many(sum(st.per), 'passage') : filt ? `${many(sum(st.per), 'time')} in ${mix ? inAll : many(hold.length, 'verse')}` : `${many(w.total, 'time')} in ${mix ? inAll : many(w.verses, 'verse')}`, across = mix && (st.told || st.side !== 'ot' && st.side !== 'nt') ? st.side === 'ew' ? nb === 1 ? ' in one of her books' : `, across ${nb} of her books` : '' : `, ${nb === 1 ? 'in' : 'across'} ${reach}`;
    const only = english() && o && o.lang && none && !st.side && !w.fore.size ? `<p class="small" style="margin-top:8px">${esc(o.name)} is ${o.lang}, so all of these are in the ${none === 'ot' ? 'Old' : 'New'} Testament.</p>` : '';
    return `<div class="pad">${title}<p class="sub">${count}${across}</p>${mix ? waiting() : ''}${split}${filt ? filterChip() + only : `<p class="note">${tell(w.say)}</p>${printedAs(w)}`}
    <div class="seg" role="tablist" aria-label="${esc(w.name)}">${tabs().map(([k, n]) => `<button role="tab" id="tab-${k}" data-tab="${k}" aria-controls="panel" aria-selected="${st.tab === k}" ${st.tab === k ? '' : 'tabindex="-1"'}>${n}</button>`).join('')}</div></div><div class="scroll" id="panel" role="tabpanel" aria-labelledby="tab-${st.tab}">${TAB[st.tab]()}</div>`; };
  const rowsOf = () => { const r = [...st.per].map((n, b) => [b, n]).filter(x => x[1]); return st.sort === 'count' ? r.sort((a, b) => b[1] - a[1] || a[0] - b[0]) : r; }, tag = b => `<span class="vh">${volume(b) ? 'Ellen White' : b > 38 ? 'New Testament' : 'Old Testament'}, </span>`;
  /* The Bible and her volumes are two groups, each with a scale of its own: her volumes are far longer than any book of the Bible. */
  const FEW = 8, bars2 = (r, tagged) => { const mx = Math.max(1, ...r.map(x => x[1])), one = mixed() && r.length < 2; return ([b, n]) => `<button class="row${toneB(b)}" data-book="${b}"><span>${esc(books[b].n)}</span><i style="width:${n / mx * 100}%${!n ? ';min-width:0' : ''}${one ? ';visibility:hidden' : ''}"></i><b>${tagged ? tag(b) : ''}${n == null ? '<small>Loading</small>' : fmt(n)}</b></button>`; }, group = (t, cls = '', note = '') => `<div class="grp${cls}" role="heading" aria-level="2">${t}${note ? `<small>${note}</small>` : ''}</div>`;
  /* Short lists keep their order. In larger collections each group has its own heading, with the same scale throughout. */
  function volumeRows(L, all = true, scale = L) {
    const bar = bars2(scale, false);
    if (vols().length <= FEW && !all) return L.map(bar).join('');
    return GROUPS.map(g => {
      const rows = L.filter(([b]) => g.members.includes(srcB(b)));
      return rows.length ? (g.id ? group(esc(g.n), ' section') : '') + rows.map(bar).join('') : '';
    }).join('');
  }
  function rows() {
    const r = rowsOf(), grouped = st.sort === 'bible' && english(), bar = bars2(r.filter(x => !volume(x[0])), !grouped && english()), one = ([b, n], i) => `${grouped && (!i || (b > 38) !== (r[i - 1][0] > 38)) ? group(`${b > 38 ? 'New' : 'Old'} Testament`, b > 38 ? ' nt' : '') : ''}${bar([b, n])}`; if (!mixed() || !vols().length) return r.map(one).join('');
    const A = r.filter(x => !volume(x[0])), B = r.filter(x => volume(x[0])), cutA = !grouped && !(st.all & 1) && A.length > FEW + 2, cutB = !(st.all & 2) && B.length > FEW, more = (L, k) => `<button class="link" data-all="${k}" style="padding:0 10px;min-height:44px">Show all ${L.length} books</button>`, bk = (L, n) => many(L.length, 'book');
    return `<div class="mix">${A.length ? `${grouped ? '' : group('Bible', ' all', B.length ? bk(A) : '')}${(cutA ? A.slice(0, FEW) : A).map(one).join('')}${cutA ? more(A, 1) : ''}` : ''}${B.length ? group('Ellen G. White', ' ew', A.length ? bk(B) : '') + (A.length && B.length > 1 ? '<p class="small own">These bars have a scale of their own.</p>' : '') + volumeRows(cutB ? B.slice(0, FEW) : B, false, B) + (cutB ? more(B, 2) : '') : ''}</div>`;
  }
  /* the same spelling under another word, each a way to it: a link opened from outside never passes through the search list that tells them apart */
  const apart = w => { const L = w.apart || [], many = L.length > 6 ? L.slice(0, 5) : L; return L.length ? `Not counted here: ${many.map(([k, n]) => `<button class="ln" data-word="${k}">${esc(IX.name(k)[0] === IX.fam[k].h[0] ? IX.name(k) : IX.fam[k].h)}</button> ${fmt(n)}`).join(', ')}${L.length > many.length ? ` and ${L.length - many.length} more` : ''}. ` : ''; };
  /* her books beside the Bible: the counts say little without the lengths */
  const lengths = w => { if (!mixed() || !w.lw || !(w.ot + w.nt) || !vols().every(inHand)) return ''; const B = ON.filter(s => s < 2), n = L => { const x = L.reduce((a, s) => a + EN.length(s), 0); return x < 999500 ? fmt(Math.round(x / 1000) * 1000) : `${(x / 1e6).toFixed(1)} million`; }; return ` For comparison: ${B.length === 2 ? 'the Bible' : `the ${SRC[B[0]].n}`} has about ${n(B)} words, ${vols().length === 1 ? esc(SRC[vols()[0]].n) : `these ${vols().length} books by Ellen White`} about ${n(vols())}.`; };
  const TAB = {
    books() { const w = st.w, r = rowsOf(), headBooks = r => { const n = r.filter(x => volume(x[0])).length, m = r.length - n; return n && m ? `${m} Bible ${m === 1 ? 'book' : 'books'}, ${n} by Ellen White` : many(r.length, 'book'); }, none = st.told || st.side === 'ew' ? [] : books.map((b, i) => i).filter(i => i < 66 && bookOn(i) && !st.per[i] && bookIn(i) && (!st.side || (st.side === 'nt') === i > 38)), V = english() && vols().length; return `<div class="bar"><span>${headBooks(r)}${st.told ? ', by number of passages' : ''}</span>${V && r.length < 2 ? '' : `<button class="link" data-sort>${st.sort === 'count' ? V ? 'Book order' : 'Bible order' : 'Most first'}</button>`}</div>${rows()}
      ${(t => t && `<div style="padding:12px 10px 0" class="small">${t}</div>`)(`${none.length <= 6 && none.length ? `Not in ${none.map(i => esc(books[i].n)).join(', ')}. ` : ''}${w.forms ? `Counts ${esc(w.forms)}. ` : ''}${apart(w)}${w.note ? tell(w.note) + ' ' : ''}${tell(lines())}${lengths(w)}`)}<div style="padding:8px 10px 0">${credit()}</div>`; },
    links() { const w = st.w, all = st.pairs, P = all.slice(0, st.pairN), top = all.length > P.length ? ` The strongest ${P.length}, by readers’ votes at OpenBible.info:` : '', one = all.length === 1, side = half(), only = st.org >= 0 ? ` Only those with ${orgName(w.orig[st.org])}${side && english() ? ` in the ${side}` : ''}.` : side && !w.pairBoth ? ` Only those where the ${side} verse has it.` : '', to = LG === LANGS.grk ? 'Old' : 'New';
      const head = w.fore.size ? 'Old Testament passages Christians read as pointing to Jesus, each with a New Testament match.' : !english() ? all.length ? `${many(all.length, 'link')} ${one ? 'joins' : 'join'} verses with ${w.q} to the ${to} Testament.${only}${top}` : `No verse with ${w.q} is linked to the ${to} Testament${st.org >= 0 ? ' with this filter' : ''}.` : !all.length ? `No verse with ${w.q} is linked across the Testaments${filtered() ? ' with this filter' : ''}.` : w.pairBoth ? `${many(all.length, 'link')} ${one ? 'joins' : 'join'} an Old Testament verse and a New Testament verse that both have ${w.q}.${only}${top}` : `${many(all.length, 'link')} ${one ? 'joins' : 'join'} the Testaments where either verse has ${w.q}.${only}${top}`;
      return `<p class="small" style="padding:4px 10px 8px">${tell(head)}</p>${P.map(([a, b, cap], i) => `<div class="pair${st.pair === i ? ' on' : ''}"><button data-pair="${i}" aria-expanded="${st.pair === i}">${cap ? `<div class="cap">${esc(cap)}</div>` : ''}<div class="ref"><i class="dot"></i>${ref(a)}<span>to</span><i class="dot nt"></i>${ref(b)}</div></button>${st.pair === i ? `<div class="full"><button data-verse="${a}"><em>${ref(a)}</em>${verse(a, w)}</button><button class="nt" data-verse="${b}"><em>${ref(b)}</em>${verse(b, w)}</button></div>` : ''}</div>`).join('')}${all.length > P.length ? `<button class="link" data-more style="padding:0 10px;min-height:44px">Show ${Math.min(40, all.length - P.length)} more</button>` : ''}`; },
    /* where she cites a verse, and she or the verse has the word: book by book, in each the places where both have it first */
    cited() { const w = st.w, all = st.quotes, n = all.length, q = tell(w.q), at = all.filter(e => w.cnt.has(e[1])).length, two = all.filter(e => w.cnt.has(e[0]) && w.cnt.has(e[1])).length, by = new Map(); all.forEach((e, i) => { const s = D.srcOf[e[0]]; (by.get(s) || by.set(s, []).get(s)).push(i); }); const first = by.size > 1 ? 5 : 40;
      const place = i => { const [p, v] = all[i], on = st.pair === i; return `<div class="pair${on ? ' on' : ''}"><button data-pair="${i}" aria-expanded="${on}"><div class="ref two"><b>${esc(cap1(whereIn(p, true)))}</b><span aria-label="cites" role="img">→</span><i class="dot${tone(v)}"></i><b>${ref(v)}</b></div></button>${on ? `<div class="full"><button class="ew" data-verse="${p}">${spot(p, true)}${verse(p, w)}</button><button class="${tone(v)}" data-verse="${v}"><em>${ref(v)}</em>${verse(v, w)}</button></div>` : ''}</div>`; };
      return `<p class="small" style="padding:4px 10px 8px">${!n ? `Ellen White cites no verse where she or the verse has ${q}${filtered() ? ' with this filter' : ''}.` : `${n === 1 ? 'One place' : `${fmt(n)} places`} where Ellen White cites ${!at ? `a verse in a paragraph with ${q}` : at === n && two < n ? `a verse with ${q}` : `a verse, and she or the verse has ${q}`}.${two && two < n ? ' Those where both have it come first.' : ''}`}</p>${[...by].sort((x, y) => x[0] - y[0]).map(([s, L]) => `${group(esc(SRC[s].n), ' ew', many(L.length, 'place'))}${(st.open.has(s) ? L : L.slice(0, first)).map(place).join('')}${L.length > first && !st.open.has(s) ? `<button class="link" data-cites="${s}" style="padding:0 10px;min-height:44px">Show all ${fmt(L.length)}</button>` : ''}`).join('')}`; },
    orig() { const w = st.w, M = IX.together(w), chips = (L, f) => `<div class="chips" style="padding:0 10px 10px">${L.map(f).join('')}</div>`, chip = (k, n) => `<button data-word="${k}">${own(IX.name(k))}${english() ? '' : ` <i class="tr">${esc(IX.fam[k].tr)}</i>`}<small>${fmt(n)}</small></button>`, src = english() ? behind(w) : [];
      const list = w.orig.map((o, i) => { const key = src[i], b = `<button class="org" data-org="${i}" aria-pressed="${st.org === i}"><b>${o.name === 'other' ? 'Other' : own(o.name)}</b><span>${fmt(o.n)}</span>${o.lang || o.d ? `<small>${o.lang ? o.lang + '. ' : ''}${esc(o.d)}</small>` : ''}</button>`; if (!key || !has(LANGS[key.code])) return b; const P = key.parts, to = LANGS[key.code].name;
        return P.length < 2 ? `<div class="orow">${b}<button class="map" data-map="${P[0][0]}" aria-label="Map every use of ${esc(P[0][1])} in ${to}">Map every use</button></div>` : `${b}<div class="chips" role="group" aria-label="Map every use of one of these in ${to}" style="padding:2px 10px 12px;align-items:center"><span class="small">Map every use of</span>${P.map(([no, tr]) => `<button data-map="${no}" aria-label="Map every use of ${esc(tr)} in ${to}">${esc(tr)}</button>`).join('')}</div>`; }).join('');
      const grammarOnly = english() && IX.fam[w.k]?.grammar && w.orig.length && w.orig.every(o => o.name === 'other');
      const say = grammarOnly ? ['English word', 'This word is mapped in English. Individual uses have no Hebrew or Greek alignment.'] : english() ? [`In Hebrew and Greek`, `The original words behind ${w.q}. Choose one to see only its stars. “Map every use” opens the word itself, with every place it stands, however it is translated.`] : ['Spellings in the text', w.spellings === 1 ? 'Always written this way.' : 'Choose one to see only its stars.'];
      return `${w.orig.length ? `${h2(say[0], 'padding:6px 10px 0')}<p class="small" style="padding:0 10px 4px">${say[1]}</p>${grammarOnly ? '' : list}` : ''}${w.en?.length ? `${h2('In English', 'padding:14px 10px 0')}<p class="small" style="padding:0 10px 8px">What this word becomes in the Berean Standard Bible.${w.twice ? ' One place can count under two English words.' : ''}</p>${chips(w.en, ([k, name, n]) => `<button data-en="${k}">${esc(name)}<small>${fmt(n)}</small></button>`)}` : ''}${w.kin.length ? `${h2('Related words', 'padding:14px 10px 6px')}${chips(w.kin, k => chip(k, IX.total[k]))}` : ''}${M.length ? `${h2(`Often in the same ${!w.lw ? 'verse' : inBible(w) ? 'verse or paragraph' : 'paragraph'}`, 'padding:14px 10px 0')}<p class="small" style="padding:0 10px 8px">With the number of ${!w.lw ? 'verses' : inBible(w) ? 'verses and paragraphs' : 'paragraphs'} they share</p>${chips(M, ([k, n]) => chip(k, n))}` : ''}${!w.orig.length && !w.kin.length && !M.length ? '<p class="small" style="padding:6px 10px">Too rare to compare with other words.</p>' : ''}`; } };
  /* how often the lit word (or how many verses) each chapter of the open book has */
  const chapters = b => books[b].c.map((n, c) => { if (!st.w || !bookIn(b)) return n; if (st.told) return 0; const ci = D.chapStart[b] + c; let k = 0; for (let v = D.verseStart[ci]; v < D.verseStart[ci + 1]; v++) k += nOf(v); return k; });
  /* every verse of a chapter, to read */
  const chapterText = ci => Array.from({ length: D.verseStart[ci + 1] - D.verseStart[ci] }, (_, i) => row(D.verseStart[ci] + i, verse(D.verseStart[ci] + i, null))).join('');
  /* a chapter of hers to read through: whole paragraphs, the page of the printed edition where it turns, and the way on to the next chapter */
  function chapterPage(ci) {
    const [b, n] = chapName(ci), c = n - 1, v0 = D.verseStart[ci], v1 = D.verseStart[ci + 1], more = n < books[b].c.length; let was = 0;
    const text = !inHand(srcB(b)) ? '<p class="small" style="padding:4px 10px">The text is still loading. It will appear here.</p>' : Array.from({ length: v1 - v0 }, (_, i) => { const v = v0 + i, p = pageOf(v), turn = p && p !== was; was = p || was; return `<button class="verse whole ew" data-verse="${v}">${turn ? `<em>${esc(cap1(whereIn(v, true)))}</em>` : ''}${heading(v)}${poem(esc(textOf(v)), true)}</button>`; }).join('');
    return `<div class="chhead"><h2 class="h" id="chapter" tabindex="-1" style="padding:8px 10px 6px;scroll-margin-top:-8px;outline:0">${esc(chHead(b, c))}</h2><button class="link" data-toc>All chapters</button></div>${basis(v0, 10)}${text}${more ? `<button class="toc" data-chap="${c + 1}" style="margin-top:6px"><b></b><span style="color:var(--link)">Next: ${esc(namedPart(chapterPart(b, c + 1), chTitle(b, c + 1)))}</span><small></small></button>` : ''}`;
  }
  /* “60 chapters and an introduction”; with the uses of each chapter: “12 of 60 chapters and the introduction” */
  const chapSay = (b, uses) => { const own = books[b].c.map((_, c) => !!chNo(b, c)), all = own.filter(Boolean).length || own.length, front = all < own.length ? own.indexOf(false) : -1; if (!uses) return many(all, 'chapter') + (front < 0 ? '' : ' and an introduction'); const n = uses.filter((x, c) => x && c !== front).length, f = front >= 0 && uses[front]; return !n && f ? 'the introduction' : `${n} of ${many(all, 'chapter')}${f ? ' and the introduction' : ''}`; };
  const chHead = (b, c) => namedPart(chapterPart(b, c), chNo(b, c) ? `${chNo(b, c)}. ${chTitle(b, c)}` : chTitle(b, c));
  /* “This chapter is based on Luke 2:1–20.” stands with the first paragraph of a chapter */
  const basis = (v0, pad = 20) => citesOf(v0).filter(c => c.at < 0).map(c => `<p class="basis" style="padding-inline:${pad}px">${citeHTML(c)}</p>`).join('');
  const chapterHead = (ci, n, unit) => `<h2 class="h" id="chapter" tabindex="-1" style="padding:8px 10px 6px;scroll-margin-top:4px;outline:0">${books[chapName(ci)[0]].r}\u00a0${chapName(ci)[1]}${n ? `, ${many(n, unit)}` : ''}</h2>`;
  const intro = b => volume(b) ? contents(b) : books[b].c.length > 1 ? `<p class="small" style="padding:0 10px">Each bar represents ${chapterUnit(b) === 'psalm' ? 'ten psalms' : 'a chapter'}. Its height shows the number of verses. Choose one to read it, or search a word.</p>` : chapterText(D.chapStart[b]);
  /* the page of a volume without a word: its most used words, its chapters by title, where the text comes from */
  const often = new Map(); function usual(s) {
    if (often.has(s)) return often.get(s);
    const counts = EN.counts(s), L = []; counts.forEach((n, k) => { if (n) L.push([k, n]); });
    const top = L.sort((a, b) => b[1] - a[1]).slice(0, 10); often.set(s, top); return top;
  }
  function contents(b) {
    const s = srcB(b), set = inHand(s) && english(), w = st.w && bookIn(b);
    return `${set && !w ? `${h2('Most used words', 'padding:4px 10px 8px')}<div class="chips" style="padding:0 10px 6px">${usual(s).map(([k, n]) => `<button data-word="${k}">${esc(EN.name(k))}<small>${fmt(n)}</small></button>`).join('')}</div>` : ''}${h2('Chapters', 'padding:12px 10px 4px')}${books[b].c.map((n, c) => `${chapterPart(b, c) && (!c || chapterPart(b, c) !== chapterPart(b, c - 1)) ? group(esc(chapterPart(b, c)), ' ew') : ''}<button class="toc" data-chap="${c}"><b>${esc(chNo(b, c))}</b><span>${esc(chTitle(b, c) || chSay(b, c))}</span><small aria-label="${many(n, 'paragraph')}">${n}</small></button>`).join('')}${source(s)}`;
  }
  /* the year of the book, and of the printing the text follows where that is another one */
  const again = V => printing(V)[0] !== String(V.y), hosts = L => { const N = { 'gutenberg.org': 'Project Gutenberg', 'ccel.org': 'CCEL', 'archive.org': 'Internet Archive' }, A = [...new Set(L.map(V => V.src && site(V.src)).filter(Boolean).map(h => N[h] || h))]; return A.length > 1 ? `${A.slice(0, -1).join(', ')} and ${A[A.length - 1]}` : A[0] || ''; };
  const site = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return 'the source'; } }, printing = V => { const [, head, rest] = /^([^,]*)(.*)$/s.exec(String(V.ed || V.y)); return [head.trim(), rest]; },
    /* An edition is a year, "1909", a year with a note, "1909, without pages 28 and 29", or a phrase of its own, "1893 printing of the 1882 book". The word "edition" belongs behind a bare year and before the note; where there is little room the note stays away */
    edition = (V, short) => { const [head, rest] = printing(V); return `the ${head}${/[a-z]/i.test(head) ? '' : ' edition'}${short ? '' : rest}`; };
  const source = s => { const V = SRC[s].vol; return `<p class="small" style="padding:16px 10px 0">${again(V) ? `First published ${V.y}. Text of ${esc(edition(V))}.` : `Text of ${esc(edition(V))}.`}${V.y > 1915 ? ' It was published after her death in 1915.' : ''}${V.src ? ` Source: <a href="${esc(V.src)}" target="_blank" rel="noopener">${esc(hosts([V]))}</a>.` : ''} Free of copyright in the United States. This page is not made by or tied to the Ellen G. White Estate or the Seventh-day Adventist Church.</p>`; };
  VIEW.book = () => {
    const b = st.book, w = st.w, on = w && bookIn(b), B = books[b], C = B.c.length, chs = chapters(b), v0 = D.verseStart[D.chapStart[b]], her = volume(b), set = inHand(srcB(b)), unit = on && set ? 'time' : her ? 'paragraph' : 'verse', tot = !on ? D.bookLen[b] : st.told ? 0 : st.per[b], by = C > 100 ? 10 : 1;
    /* a bar for ten Psalms leads to the first of them that has the word */
    const grp = Array.from({ length: Math.ceil(C / by) }, (_, g) => { const L = chs.slice(g * by, g * by + by); return [sum(L), g * by + Math.max(0, L.findIndex(Boolean)), by === 1 ? her ? chHead(b, g) : chSay(b, g) : `${cap1(chapterUnit(b))}s ${g * by + 1} to ${g * by + L.length}`]; }), gmx = Math.max(1, ...grp.map(x => x[0]));
    const hist = C > 1 ? `<div class="chs" role="group" aria-label="${cap1(chapterUnit(b))}s of ${esc(B.n)}. The left and right arrow keys move between them." style="touch-action:pan-y">${grp.map(([k, c, t], i) => `<button data-chap="${c}" data-lo="${i * by}" data-hi="${i * by + by}" data-say="${esc(t)}, ${many(k, unit)}" aria-label="${esc(t)}, ${many(k, unit)}" ${i ? 'tabindex="-1"' : ''}><i style="height:${k / gmx * 100}%"></i></button>`).join('')}</div><div class="axis"><span>${her && !chNo(b, 0) ? 'Start' : esc(chSay(b, 0))}</span><span data-now aria-hidden="true" style="color:var(--ink)"></span><span>${her ? esc(chNo(b, C - 1)) || 'End' : C}</span></div>` : '';
    const page = (sub, mid, top, list, text) => `<div class="nav">${back(w ? w.name : root())}</div><div class="${toneB(b).trim()}" style="display:contents"><div class="pad" style="padding-top:6px">${her ? `<p class="over"><i class="dot ew"></i>Ellen G. White, ${esc(edition(SRC[srcB(b)].vol, true).slice(4))}</p>` : ''}<h1 class="big${B.n.length > 22 ? ' long' : ''}">${esc(B.n)}</h1><p class="sub">${sub}</p>${her && !on ? `<p class="facts">${fmt(SRC[srcB(b)].vol.words)} words</p>` : ''}${her && !set ? waiting() : ''}${filterChip()}</div>${bookIn(b) ? '' : outside(v0, true)}${mid}<div class="scroll" style="padding-top:10px">${top}<div data-list="${text ? 'text' : 'word'}">${list}</div></div></div>`;
    if (her && !(on && set && tot)) return page(on && set ? `${own(short(w))} ${w.per[b] && filtered() ? 'is hidden here by the filter' : 'does not appear here'}` : `${chapSay(b)}, ${many(D.bookLen[b], 'paragraph')}`, hist, !w && drawnHers() ? `<p class="small" style="padding:0 10px 8px">${drawnHers()}</p>` : '', contents(b), true);
    if (her) return page(`${own(short(w))} appears ${many(tot, 'time')}, in ${chapSay(b, chs)}`, hist, quotes(b), found(b), false);
    if (!on) return page(`${many(C, chapterUnit(b))}, ${many(D.bookLen[b], 'verse')}`, hist, w ? `<p class="small" style="padding:0 10px 8px">${own(short(w))} is ${w.lang === 'Aramaic' ? 'an Aramaic' : `a ${w.lang || LG.name}`} ${w.phrase ? 'phrase' : 'word'}, so it is not in ${esc(B.n)}.</p>` : '', intro(b), true);
    const vs = [...w.cnt.keys()].filter(v => D.bookOf[v] === b && allow(v)), F = foreIn(b), inCh = chs.filter(Boolean).length, top = linked(), all = [...F, ...vs].sort((x, y) => x - y); st.near = new Set(top.map(x => x[0]));
    return page(tot ? `${own(short(w))} appears ${many(tot, 'time')}${C > 1 ? `, in ${inCh} of ${many(C, chapterUnit(b))}` : ''}` : F.length ? foretold(F.length) : filtered() && w.per[b] ? `Nothing here with this filter. Without it, ${own(short(w))} appears ${many(w.per[b], 'time')}.` : `${own(short(w))} does not appear here`, tot ? hist : '',
      top.length ? `${h2('Linked most with', 'padding:6px 10px 0')}<p class="small" style="padding:0 10px 8px">Links to other books where ${rule()}. ${drawn()}${drawnHers() ? ' ' + drawnHers() : ''}</p><div class="chips" style="padding:0 10px 8px">${top.map(([q, n]) => `<button data-book="${q}"><i class="dot${q > 38 ? ' nt' : ''}"></i>${esc(books[q].n)}<small>${tag(q)}${fmt(n)}</small></button>`).join('')}</div>` : drawn() || drawnHers() ? `<p class="small" style="padding:6px 10px 8px">${[drawn(), drawnHers()].filter(Boolean).join(' ')}</p>` : '', all.map(v => row(v, verse(v, w, 0, 140))).join(''), !all.length); };
  /* a volume with a word on: the books of the Bible she cites there, then every paragraph that has it, chapter by chapter */
  function quotes(b) { const N0 = new Map(); for (const [, v] of st.mine?.out || []) { const q = D.bookOf[v]; N0.set(q, (N0.get(q) || 0) + 1); } const top = [...N0].sort((x, y) => y[1] - x[1] || x[0] - y[0]).slice(0, 5); return top.length ? `${h2('Bible books cited most here', 'padding:6px 10px 0')}<p class="small" style="padding:0 10px 8px">${drawnHers()}</p><div class="chips" style="padding:0 10px 8px">${top.map(([q, n]) => `<button data-book="${q}"><i class="dot${toneB(q)}"></i>${esc(books[q].n)}<small>${tag(q)}${fmt(n)}</small></button>`).join('')}</div>` : ''; }
  function found(b) { const w = st.w; let was = -1, out = ''; const chs = chapters(b); for (const v of [...w.cnt.keys()].filter(v => D.bookOf[v] === b && allow(v)).sort((x, y) => x - y)) { const ci = D.chapOf[v], c = ci - D.chapStart[b]; if (ci !== was) { out += `<h2 class="h keep" data-ch="${ci}" tabindex="-1">${esc(chHead(b, c))}<small>${many(chs[c], 'time')}</small></h2>`; was = ci; } out += row(v, verse(v, w)); } return out; }
  /* a whole Testament */
  VIEW.source = () => {
    const s = st.src, [b0, b1] = SRC[s].books, w = st.w, read = bookIn(b0), L = Array.from({ length: b1 - b0 }, (_, i) => b0 + i), n = L.map(b => w && read ? st.per[b] : D.bookLen[b]), tot = sum(n), mx = Math.max(1, ...n), C = sum(L.map(b => books[b].c.length));
    return `<div class="nav">${back(w ? w.name : root())}</div><div style="display:contents"><div class="pad" style="padding-top:6px"><h1 class="big">${SRC[s].n}</h1><p class="sub">${w && read ? tot ? `${own(short(w))} appears ${many(tot, 'time')}, in ${n.filter(Boolean).length} of ${b1 - b0} books` : `${own(short(w))} does not appear here` : `${b1 - b0} books, ${fmt(C)} chapters, ${fmt(SRC[s].to - SRC[s].from)} verses`}</p>${filterChip()}</div>${read ? '' : outside(SRC[s].from, true)}<div class="scroll" style="padding-top:10px"><p class="small" style="padding:0 10px 6px">${w && read ? 'How often each book has it' : 'Verses in each book'}</p>${L.map((b, i) => `<button class="row${toneB(b)}" data-book="${b}"><span>${books[b].n}</span><i style="width:${n[i] / mx * 100}%${n[i] ? '' : ';visibility:hidden'}"></i><b>${fmt(n[i])}</b></button>`).join('')}</div></div>`;
  };
  /* Jesus and Christ in the Old Testament */
  const foretold = n => `${st.told ? '' : 'Not named here. '}Christians read ${many(n, 'passage')} as pointing to Him.`;
  function linked() { const link = new Map(); for (const [x, y] of st.mine.out) { const p = D.bookOf[x], o = p === st.mine.b ? D.bookOf[y] : p; link.set(o, (link.get(o) || 0) + 1); } return [...link].sort((x, y) => y[1] - x[1]).slice(0, 5); }
  /* the verse with every mapped word as a button; a word and its punctuation never part at the end of a line */
  /* neighbouring verses of one reference (“Isa. 14:13, 14”) are one passage: [{ a, z }] with the first and the last verse */
  const passages = c => { const R = []; for (const [a, z] of c.ranges) { const e = R[R.length - 1]; if (e && e.z + 1 === a && D.chapOf[e.z] === D.chapOf[a]) { e.z = z; e.n++; } else R.push({ a, z, n: 1 }); } return R; }, shorn = t => { const end = /[.;,]*$/.exec(t)[0], s = t.slice(0, t.length - end.length); return /\b(?:R\. ?V|Ver|Ibid)$/.test(s) ? [s + '.', end.replace('.', '')] : [s, end]; }, printed = c => c.right ? `printed as ${shorn(c.label)[0]}` : ''; // “Rom. 16:25, R. V.” keeps the stop of its abbreviation
  /* Her printed references: small links in their places, one for each passage where the label can be parted. Where the book has a misprint, the right reference stands here. */
  function citeHTML(c, tab = '') {
    if (c.prose) return passages(c).map(({ a, z }) => {
      const name = span(a, z);
      return `<button class="cite" data-ref="${a}" data-to="${z}" ${tab} aria-label="${esc(c.label)}, open ${esc(name)}" title="${esc(name)}">${c.label.includes(name) ? '↗' : esc(glue(name))}</button>`;
    }).join(' ');
    const txt = c.right || c.label, pre = /^This chapter is based on (?:the )?/i.exec(txt)?.[0] || '', R = passages(c), was = printed(c), parts = txt.slice(pre.length).split(/(?<=[;,])\s+/), out = [];
    const put = (t, r) => { const [s0, end] = shorn(t), s = glue(s0); out.push(`<button class="cite" data-ref="${r.a}" data-to="${r.z}"${was ? ` data-was="${esc(was)}"` : ''} ${tab} aria-label="${esc(s)}, open ${esc(span(r.a, r.z))}${was && ', ' + esc(was)}">${esc(s)}</button>${end}`); };
    if (R.length < 2 || parts.filter(p => /\d/.test(p)).length !== c.ranges.length) put(txt.slice(pre.length), R[0]);
    else { let i = 0, n = 0, t = ''; for (const p of parts) { if (/\d/.test(p) && n === R[i].n) { put(t, R[i++]); n = 0; t = ''; } if (/\d/.test(p)) n++; t += (t && ' ') + p; } put(t, R[i]); }
    return esc(pre) + out.join(' ');
  }
  // Keep instructions like “Read” and conjunctions outside the verse buttons.
  function inlineCites(c) {
    if (!c.len || c.right) return [c];
    const prefix = /^(?:Read|See)\s+/i.exec(c.label)?.[0].length || 0;
    const label = c.label.slice(prefix), at = c.at + prefix;
    if (c.ranges.length === 2 && /\d+:\d+/.test(label)) {
      const pair = label.split(' and ');
      if (pair.length === 2 && pair.every(s => /\d/.test(s))) {
        return pair.map((s, i) => ({ at: at + (i ? pair[0].length + 5 : 0), len: s.length, label: s, ranges: [c.ranges[i]] }));
      }
    }
    return [{ ...c, at, label, len: c.len - prefix }];
  }
  function words(v, w) {
    const her = hers(v), t = her ? textOf(v) : TXT[v], visible = her && !english() ? [] : IX.tokens(v, true);
    // When a reference is also prose, preserve all its word buttons and put
    // the passage link immediately after it, before any closing punctuation.
    const cites = her ? citesOf(v).filter(c => c.at >= 0).flatMap(inlineCites).map(c => {
      if (!c.len || c.right || !visible.some(([s, e]) => s < c.at + c.len && e > c.at)) return c;
      return { ...c, at: c.at + shorn(c.label)[0].length, len: 0, prose: true };
    }) : [];
    const C = her ? [...cites, ...notesOf(v)].sort((a, b) => a.at - b.at) : [],
      free = k => !C.some(c => c.len && k[0] < c.at + c.len && k[1] > c.at),
      cur = !w?.cnt.has(v) ? [] : her && english() && !w.phrase && Number.isInteger(w.k) ? visible.filter(k => k[2] === w.k && free(k)).map(([s, e]) => [s, e]) : spans(v, w).filter(free),
      inside = (s, e) => cur.some(c => s < c[1] && e > c[0]), all = [...visible.filter(k => !inside(k[0], k[1]) && free(k)), ...cur.map(c => [...c, -1])].sort((a, b) => a[0] - b[0]), stop = Math.max(0, all.findIndex(k => k[2] < 0)); let out = '', at = 0, ci = 0, done = 0;
    /* the plain text from i to j, with the references that stand in it. nb: inside a piece that must not break, which a reference may do */
    const raw = (i, j, last, nb) => { let o = ''; i = Math.max(i, done); for (; ci < C.length && (C[ci].at < j || last && C[ci].at <= j); ci++) { const c = C[ci], p = Math.max(i, c.at); if (c.no) { o += poem(esc(t.slice(i, p)), true) + `<sup class="fn" aria-hidden="true">${c.no}</sup>`; done = i = p; continue; } const x = citeHTML(c, 'tabindex="-1"'), gap = !c.len && p && !/[\s(]/.test(t[p - 1]) ? ' ' : '', gap2 = !c.len && /[A-Za-z“‘]/.test(t[p] || '') ? ' ' : ''; o += poem(esc(t.slice(i, p)), true) + (nb ? `</span>${gap}${x}${gap2}<span class="nb">` : gap + x + gap2); done = i = p + c.len; } return o + poem(esc(t.slice(i, Math.max(i, j))), true); };
    all.forEach(([s, e, k], i) => { const g = t.slice(at, s), tail = i ? /^[^\s—–־-]*[—–־-]?/.exec(g)[0] : '', rest = g.slice(tail.length), lead = /[^\s—–־-]*$/.exec(rest)[0], x = t.slice(s, e), f = IX.fam[k], tab = i === stop ? '' : 'tabindex="-1"', m = s - lead.length;
      out += `${i ? raw(at, at + tail.length, false, true) + '</span>' : ''}${raw(at + tail.length, m, !lead)}<span${/\s/.test(x) ? '' : ' class="nb"'}>${raw(m, s, !!lead, true)}${k < 0 ? `<button data-burst ${tab} aria-label="${esc(x)}, ${english() || w.phrase ? '' : `${esc(w.tr)}, ${esc(w.m)}, `}show everywhere ${english() ? esc(w.q) : 'it'} appears">${esc(x)}</button>` : `<button class="w" data-fam="${k}" ${tab} aria-label="${esc(x)}, ${english() ? '' : `${esc(f.tr)}, ${esc(f.m)}, `}${many(IX.total[k], 'time')}">${esc(x)}</button>`}`; at = e; });
    if (!all.length) return raw(0, t.length, true); const g = t.slice(at), tail = /^\S*/.exec(g)[0]; return `${out}${raw(at, at + tail.length, false, true)}</span>${raw(at + tail.length, t.length, true)}`;
  }
  /* the word everywhere, seen from one star: the lines on screen, and the books behind them */
  const places = n => mixed() && vols().length ? many(n, 'place') : many(n, 'verse'), burstList = (w, times) => `${h2(`${own(short(w))}, ${many(times, 'time')} in ${places(st.burstN)}`, `padding-bottom:${st.burstA < st.burstN - 1 ? 0 : 6}px`)}${st.burstA < st.burstN - 1 ? `<p class="small" style="padding:0 20px 6px">Lines go to ${fmt(st.burstA)} of ${mixed() ? 'them, spread evenly through what is on' : `the verses, spread evenly ${english() ? 'through the Bible' : `through the ${LG.part}`}`}.</p>` : ''}<div style="padding:0 10px 16px">${rows()}</div>`;
  /* her paragraphs that cite this verse, apart from the readers' links. Those that cite a long passage around it come last and say so */
  function citedBy(v, w) {
    const L = st.by; if (!L.length) return ''; const far = L.filter(c => c.wide).length, n = L.length, left = n - st.byN, that = 'that includes this verse', it = far === 1 ? `cites a longer passage ${that}` : `cite longer passages ${that.replace('includes', 'include')}`;
    return `${h2('Cited by Ellen White', 'padding-bottom:0')}<p class="small" style="padding:0 20px 6px">${n === 1 ? 'One paragraph' : `${fmt(n)} paragraphs`}${!far ? '' : far === n ? ` ${it}` : `. The last ${far === 1 ? 'one' : fmt(far)} ${it}`}. Only references printed in her books are listed.</p><div style="padding:0 10px 4px">${L.slice(0, st.byN).map(c => { const t = textOf(c.star), all = citesOf(c.star).flatMap(x => x.ranges.map(r => [x, r])).filter(([, r]) => v >= r[0] && v <= r[1]), [x, r] = all[0] || []; return `<button class="verse ew" data-verse="${c.star}">${spot(c.star, true)}${w && english() && w.cnt.has(c.star) ? verse(c.star, w) : around(t, x?.at ?? 0, PART)}${c.wide && r ? `<small>${x.at < 0 ? 'The whole chapter is about' : 'Cites'} ${esc(span(r[0], r[1]))}</small>` : x?.right ? `<small>${esc(cap1(printed(x)))} in the book</small>` : ''}</button>`; }).join('')}${left > 0 ? `<button class="link" data-by style="padding:0 10px;min-height:44px">Show ${left > 20 ? `20 more of ${fmt(left)}` : `${left} more`}</button>` : ''}</div>`;
  }
  /* a paragraph of hers: where it stands, its text with her references in their places, and the verses they name */
  function paragraph() {
    const v = st.verse, w = st.w, b = st.book, V = SRC[srcB(b)].vol, c = chapNo(v) - 1, t = textOf(v), p = pageOf(v), here = english(), on = here && !!w?.cnt.has(v), seen = new Set(), refs = citesOf(v).flatMap(c => passages(c).map(r => ({ ...r, c }))).filter(r => !seen.has(r.a + '-' + r.z) && seen.add(r.a + '-' + r.z)), noted = st.burst ? [] : notesOf(v);
    const act = on ? st.burst ? `<button class="cta off" data-links>${refs.length === 1 ? 'Show the verse she cites' : refs.length ? 'Show the verses she cites' : 'Back to this paragraph'}</button>` : `<button class="cta" data-burst>See everywhere ${esc(w.q)} appears</button>` : here && t ? '<p class="small" style="padding:8px 20px 0">Choose any word to see everywhere it appears.</p>' : '';
    const cited = ({ a, z, c }) => { const n = z - a + 1, full = n < 4; return `<button class="verse${tone(a)}" data-verse="${a}"><em class="at"><i class="dot${tone(a)}"></i><span>${span(a, z)}</span>${c.right ? `<span class="pg">${esc(printed(c))}</span>` : ''}</em>${full ? Array.from({ length: n }, (_, i) => verse(a + i, w, 0, 200)).join(' ') : verse(a, w, 0, 200)}${full ? '' : `<small>and ${n - 1} more verses</small>`}</button>`; };
    return `<div class="nav">${back(books[b].n)}<span style="display:flex"><button class="sq" data-step="-1" ${next(v, -1) < 0 ? 'disabled' : ''} aria-label="Previous paragraph">${chevron}</button><button class="sq" data-step="1" ${next(v, 1) < 0 ? 'disabled' : ''} aria-label="Next paragraph" style="transform:scaleX(-1)">${chevron}</button></span></div><div class="scroll ew" style="padding-inline:0"><div class="pad" style="padding-top:6px"><p class="over"><i class="dot ew"></i>Ellen G. White, ${esc(books[b].n)}</p><h1 class="big" style="font-size:24px">${esc(chTitle(b, c) || chSay(b, c))}</h1><p class="sub">${esc(cap1([EN.part(v), chNo(b, c) && `Chapter ${chNo(b, c)}`, p ? V.pn === 'now' ? `page\u00a0${p} in the numbering used today` : `page\u00a0${p} of ${edition(V, true)}` : edition(V, true)].filter(Boolean).join(', ')))}</p>${filterChip()}</div>${here ? '' : outside(v)}${verseNo(v) === 1 ? basis(v) : ''}
      ${t ? `${heading(v)}<p class="read ew par${t.length > 700 ? ' long' : ''}" ${here ? `role="group" aria-label="${esc(refLong(v))}. The left and right arrow keys move from word to word."` : ''}>${words(v, w)}</p>` : `<div style="padding:0 20px">${waiting() || '<p class="small" style="padding-top:12px">The text could not be loaded.</p>'}</div>`}<p class="small" data-keys hidden style="padding:4px 20px 0">Left and right arrows move between words. Return chooses one.</p>${act}${noted.length ? `${h2(noted.length === 1 ? 'Source named in the book' : 'Sources named in the book', 'padding-bottom:0')}<ol class="fns">${noted.map(x => `<li>${esc(x.note)}</li>`).join('')}</ol>` : ''}
      ${st.burst ? burstList(w, sum(st.per)) : refs.length ? `${h2(refs.length === 1 ? 'The verse she cites' : 'Verses she cites')}<div style="padding:0 10px 16px">${refs.map(cited).join('')}</div>` : t ? '<p class="small" style="padding:14px 20px 16px">No Bible reference is printed in this paragraph.</p>' : ''}</div>`;
  }
  /* the star before or after this one: verses run on from one Testament to the other, paragraphs stay in their volume */
  const next = (v, by) => { const x = v + by; return x < 0 || x >= D.n || hers(v) !== hers(x) || !isOn(x) || hers(v) && D.srcOf[x] !== D.srcOf[v] ? -1 : x; };
  VIEW.verse = () => {
    if (hers(st.verse)) return paragraph();
    const v = st.verse, w = st.w, here = within(v), t = here ? TXT[v] : BSB[v], L = st.links, on = here && !!w?.cnt.has(v), aram = !english() && here && t ? { Aramaic: 'This verse is written in Aramaic.', 'Hebrew and Aramaic': 'Part of this verse is in Aramaic.' }[tongue(v)] : '';
    /* the sound and the meaning of the chosen word, for readers who do not know the script */
    const gloss = on && !english() && !w.phrase ? `<p class="gloss" style="margin-top:4px;font-size:16px;line-height:1.4;text-wrap:pretty">${own(w.name)} <i class="tr" style="color:var(--ink)">${esc(w.tr)}</i> <span style="color:var(--ink2)">${esc(w.m)}${w.aram ? ', Aramaic' : ''}</span></p>` : '';
    const role = `role="group" aria-label="${ref(v)}. The left and right arrow keys move from word to word."`, side = nt(v) ? 'nt' : 'ot';
    const text = !here ? `${outside(v)}<p class="read ${nt(v) ? '' : 'ot'} ${t.length > 220 ? 'long' : ''}">${plain(v)}</p>` : english() || !t && !BSB[v] ? `<p class="read ${nt(v) ? '' : 'ot'} ${t.length > 220 ? 'long' : ''}" ${t ? role : ''}>${t ? words(v, w) : plain(v)}</p>`
      : `<div class="read ${LG.code} ${side} ${t.length > 170 ? 'long' : ''}">${t ? `<p lang="${LG.tag}" dir="${LG.dir}" ${role}>${words(v, w)}</p>` : `<p class="small">The ${LG.name} text leaves this verse out.</p>`}<p class="en" lang="en">${plain(v)}</p></div>`;
    const times = st.burst ? sum(st.per) : 0, act = on ? st.burst ? '<button class="cta off" data-links>Show this verse’s links</button>' : `<button class="cta" data-burst>See everywhere ${english() ? esc(w.q) : own(w.name)} appears</button>` : here && t ? '<p class="small" style="padding:6px 20px 0">Choose any word to see everywhere it appears.</p>' : '';
    return `<div class="nav">${back(books[st.book].n)}<span style="display:flex"><button class="sq" data-step="-1" ${next(v, -1) < 0 ? 'disabled' : ''} aria-label="Previous verse">${chevron}</button><button class="sq" data-step="1" ${next(v, 1) < 0 ? 'disabled' : ''} aria-label="Next verse" style="transform:scaleX(-1)">${chevron}</button></span></div><div class="scroll ${nt(v) ? 'nt' : ''}" style="padding-inline:0"><div class="pad" style="padding-top:4px"><h1 class="big" style="font-size:26px">${ref(v)}</h1>${gloss}${filterChip()}</div>${text}
      ${aram ? `<p class="small" style="padding:4px 20px 0">${aram}</p>` : ''}<p class="small" data-keys hidden style="padding:4px 20px 0">Left and right arrows move between words. Return chooses one.</p>${act}
      ${st.burst ? burstList(w, times) : `${h2(L.length || st.hid ? 'Linked verses' : 'No linked verses for this one', L.length > 1 || st.hid ? 'padding-bottom:0' : '')}${st.hid ? `<p class="small" style="padding:0 20px 2px">${many(st.hid, 'more verse')} in the ${SRC[srcOn[0] ? 1 : 0].n}, which is off. <button class="ln" data-on="${srcOn[0] ? 1 : 0}">Turn it on</button></p>` : ''}${L.length > 1 ? `<p class="small" style="padding:0 20px 6px">${L.length > 60 ? `${L.length}, strongest first by readers’ votes. Lines go to the first 60.` : `${L.length}, strongest first by readers’ votes`}</p>` : ''}<div style="padding:0 10px ${st.by.length ? 4 : 16}px">${L.slice(0, st.linkN).map(([x]) => row(x, verse(x, w, 130, 100), 1)).join('')}${L.length > st.linkN ? `<button class="link" data-more style="padding:0 10px;min-height:44px">Show ${st.by.length ? `all ${L.length}` : `${L.length - st.linkN} more`}</button>` : ''}</div>${citedBy(v, w)}`}</div>`; };
  // ---------- quick view of the books
  $('bars').setAttribute('role', 'group'); $('bars').setAttribute('aria-label', 'Books of the Bible. The left and right arrow keys move between them.'); $('tip').setAttribute('aria-hidden', 'true'); // it repeats what the buttons already say
  $('bars').innerHTML = books.slice(0, 66).map((b, i) => `<button data-book="${i}" tabindex="-1" class="${i > 38 ? 'nt ' : ''}${J.sections.some(s => s.a === i && i) ? 'gap' : ''}"><i></i></button>`).join('');
  $('sect').innerHTML = J.sections.map((s, i) => `<span style="flex:${s.b - s.a};${i ? 'margin-inline-start:9px' : ''}">${s.n}</span>`).join('');
  /* the 66 books, and on a line of their own the volumes that are on, each line with a scale of its own */
  $('vols').setAttribute('role', 'group'); $('vols').setAttribute('aria-label', 'Books by Ellen White. The left and right arrow keys move between them.');
  function bars() {
    const per = st.w ? st.per : D.bookLen.map((n, b) => bookIn(b) && bookOn(b) ? n : 0), mx = Math.max(1, ...[...per].slice(0, 66)), stop = st.book >= 0 && st.book < 66 ? st.book : Math.max(0, [...per].slice(0, 66).findIndex(Boolean)), aria = b => `${books[b].n}, ${bookSay(b)}`.replace(/, (?=Not named|Christians)/, '. ');
    [...$('bars').children].forEach((el, i) => { const n = per[i]; el.classList.toggle('z', !n); el.classList.toggle('on', i === st.book); el.firstChild.style.height = n ? Math.max(3, n / mx * 42) + 'px' : '2px'; el.tabIndex = i === stop ? 0 : -1; el.setAttribute('aria-label', aria(i)); });
    /* Her volumes stand beside the 66 books, as bars like theirs, over her own name; the quick view keeps its height whatever is on. One volume alone needs no bar: its number says it, over its title */
    const V = vols().map(s => s + 64), box = $('vols'), key = V.join(); $('show-vols').hidden = V.length <= FEW; if (box.dataset.k !== key) { box.dataset.k = key; box.dataset.t = V.length === 1 ? books[V[0]].r : 'Ellen G. White'; box.dataset.own = V.length > 1 && srcOn[0] + srcOn[1] ? ', own scale' : ''; box.innerHTML = V.map((b, i) => `<button data-book="${b}" tabindex="-1"${i && groupOf(srcB(b)) !== groupOf(srcB(V[i - 1])) ? ' class="gap"' : ''}><i></i><b></b></button>`).join(''); box.style.setProperty('--n', V.length); box.classList.toggle('one', V.length === 1); }
    const vx = Math.max(1, ...V.map(b => per[b])); [...box.children].forEach((el, i) => { const b = V[i], n = per[b]; el.classList.toggle('z', !n); el.classList.toggle('on', b === st.book); el.firstChild.style.height = n ? Math.max(3, n / vx * 42) + 'px' : '2px'; el.lastChild.innerHTML = V.length > 1 ? '' : !inHand(b - 64) ? '…' : st.w ? fmt(n) : `${fmt(n)}<small> paragraphs</small>`; el.tabIndex = (V.includes(st.book) ? b === st.book : !i) ? 0 : -1; el.setAttribute('aria-label', namedPart(groupOf(srcB(b))?.n, aria(b))); });
  }
  function crumb() { const p = [[root(), 'home']]; if (st.w) p.push([st.w.name, 'word']); if (st.burst) p.push([`${places(st.burstN)}, from ${ref(st.verse)}`, 'verse']); const nm = b => volume(b) ? books[b].r : books[b].n; if (st.see >= 0 && (st.burst || st.pair >= 0)) p.push([nm(st.see), 'seen']); if (!st.burst) { if (st.view === 'source') p.push([SRC[st.src].n, 'source']); if (st.book >= 0) p.push([nm(st.book), 'book']); if (st.verse >= 0) p.push([hers(st.verse) ? cap1(whereIn(st.verse, true)) : ref(st.verse).slice(books[st.book].r.length).replace(/^[\u00a0, ]+/, ''), 'verse']); else if (st.chap >= 0 && st.view === 'book') p.push([namedPart(EN.part(D.verseStart[st.chap]), chSay(st.book, chapName(st.chap)[1] - 1)), 'chap']); }
    const a = document.activeElement, key = $('crumb').contains(a) && a.dataset.crumb; $('crumb').innerHTML = p.map(([n, k]) => `<button data-crumb="${k}">${k === 'word' ? own(n) : esc(n)}</button>`).join('<i>›</i>'); if (key) ($('crumb').querySelector(`[data-crumb=${key}]`) || $('crumb').lastChild).focus({ preventScroll: true }); }
  $('shape').innerHTML = Object.keys(NAMES).map(k => `<button role="radio" data-shape="${k}"></button>`).join(''); paintShape();
  // ---------- events
  let toastT, toastAt = 0; const toast = m => { $('toast').textContent = m; $('toast').lang = 'en'; $('toast').classList.add('v'); toastAt = performance.now(); clearTimeout(toastT); toastT = setTimeout(() => $('toast').classList.remove('v'), 5200); };
  /* a message belongs to the page it came with */
  const hush = now => { if (now || performance.now() - toastAt > 500) $('toast').classList.remove('v'); };
  /* suggestions take the place of the panel while the reader types. A message stands above the list, not in it */
  let sug = [], pickI = -1, finding = false; const box0 = $('sug'), note = document.createElement('p'); note.id = 'sugmsg'; note.setAttribute('role', 'status'); note.hidden = true; box0.before(note);
  function closeFind() { if (!finding) return; finding = false; box0.hidden = note.hidden = true; $('body').hidden = false; sug = []; pickI = -1; $('q').setAttribute('aria-expanded', 'false'); $('q').removeAttribute('aria-activedescendant'); }
  const placed = q => /\d\W*$/.test(q); // “DA 5” is a place, “the dedication” is a title
  const via = s => !s.via || s.via === IX.fam[s.k]?.m ? '' : english() ? `includes “${esc(s.via)}”` : /[a-z]/i.test(s.via) ? `“${esc(s.via)}” in English` : `written ${own(s.via)}`;
  /* whose words they are, when her books are among those counted */
  const byWhom = s => !s.her || !srcOn[0] && !srcOn[1] ? '' : s.her === s.n ? 'only by Ellen White' : `${fmt(s.n - s.her)} in the Bible, ${fmt(s.her)} by Ellen White`;
  const LINE = { word: s => { const f = IX.fam[s.k]; return english() ? [esc(IX.name(s.k)), many(s.n, 'time'), [via(s), byWhom(s)].filter(Boolean).map((x, i) => i ? cap1(x) : x).join('. ')] : [`${own(f.h)} <i class="tr">${esc(f.tr)}</i>`, many(s.n, 'time'), [[esc(f.m), s.aram && 'Aramaic'].filter(Boolean).join(', '), 'note' in s ? tell(s.note.replace(/^[a-z]/, c => c.toUpperCase())) : via(s)].filter(Boolean).join('. ')]; }, phrase: s => [english() ? `“${esc(s.shown || s.q)}”` : own(s.q), many(s.n, 'time'), ['as a phrase', byWhom(s)].filter(Boolean).join(s.her === s.n ? ', ' : '. ')], verse: s => hers(s.v) ? [esc(s.page ? refLong(s.v) : `${chRef(D.bookOf[s.v], chapNo(s.v) - 1)}, paragraph\u00a0${verseNo(s.v)}`), s.page?.[1] > 1 ? `paragraph ${s.page[1]}` : '', esc(cut(prose(textOf(s.v)), 64)) || 'Ellen G. White'] : [ref(s.v), '', within(s.v) && TXT[s.v] ? own(cut(TXT[s.v], 64)) : esc(cut(BSB[s.v], 64))], chap: s => volume(s.b) && !placed($('q').value) ? [esc(chTitle(s.b, s.c - 1)), many(books[s.b].c[s.c - 1], 'paragraph'), esc([books[s.b].n, chapterPart(s.b, s.c - 1)].filter(Boolean).join(', ')) + (chNo(s.b, s.c - 1) ? `, chapter ${esc(chNo(s.b, s.c - 1))}` : '')] : [esc(chRef(s.b, s.c - 1)), many(books[s.b].c[s.c - 1], unit(s.b)), esc(volume(s.b) ? chTitle(s.b, s.c - 1) : chapterUnit(s.b))], book: s => [esc(books[s.b].n), many(books[s.b].c.length, chapterUnit(s.b)), volume(s.b) ? `by Ellen G. White, ${SRC[srcB(s.b)].vol.y}` : 'book of the Bible'] };
  function openFind() {
    const q = $('q').value; $('q').lang = scriptOf(q); $('clear').hidden = !q; if (!q.trim()) { closeFind(); if (flow()) inset(); return; } const R = english() ? IX.suggest(q) : withBible(() => IX.suggest(q)), w = st.w; let msg = R.msg; sug = R.out; const wait = english() ? ON.filter(s => busy.has(s)) : [];
    /* her books are found with every text on screen: a typed place first, a chapter known by its title after the words */
    if (!english() && vols().length && !R.out.some(s => s.type === 'verse' || s.type === 'chap')) { const E = EN.suggest(q), w0 = E.out.findIndex(s => s.type === 'word' || s.type === 'phrase'), P = E.out.filter(s => s.type === 'verse' ? hers(s.v) : (s.type === 'chap' || s.type === 'book') && volume(s.b)), first = s => placed(q) || s.type !== 'chap' && (w0 < 0 || E.out.indexOf(s) < w0); if (P.length) { if (msg || !sug.length) { sug = P; msg = E.msg && placed(q) ? E.msg : ''; } else sug = [...P.filter(first), ...sug, ...P.filter(s => !first(s))]; } }
    if (w && q === w.name && !sug.some(s => s.type === 'phrase' ? w.phrase : s.k === w.k)) { sug = [w.phrase ? { type: 'phrase', q: w.k.slice(2), n: w.total } : { type: 'word', k: w.k, n: w.total }, ...sug]; msg = ''; }
    if (msg && wait.length) msg = `Loading ${wait.length === 1 ? SRC[wait[0]].n : many(wait.length, 'book')}. ${wait.length === 1 ? 'Its' : 'Their'} words can be found in a moment.`;
    msg = msg?.replace(/“([^”]{61,})”/, (_, s) => `“${cut(s, 60)}”`);
    finding = true; pickI = sug.length && !msg ? 0 : -1; const off = wait.length ? [] : (R.off || []).filter(s => !srcOn[s]); note.innerHTML = tell(msg || '') + (msg && off.length ? `<button type="button" class="link" data-off="${off.join()}">Turn on ${off.length === 1 ? esc(SRC[off[0]].n) : off.length === 2 ? off.map(s => esc(SRC[s].n)).join(' and ') : `these ${off.length} books`}</button>` : msg && !wait.length && !sug.length && !bibleOnly() && ON.length < SRC.length ? '<button type="button" class="link" data-off="">Choose more books</button>' : ''); note.hidden = !msg; $('body').hidden = true;
    box0.innerHTML = sug.map((s, i) => { const [a, n, d] = LINE[s.type](s); return `<div role="option" id="s${i}" data-i="${i}" aria-selected="${i === pickI}" class="sg${s.type === 'verse' && hers(s.v) || (s.type === 'chap' || s.type === 'book') && volume(s.b) ? ' ew' : ''}"><b>${a}</b><span>${n}</span>${d ? `<small>${d}</small>` : ''}</div>`; }).join(''); box0.hidden = !sug.length; $('q').setAttribute('aria-expanded', !!sug.length); point(); if (flow()) inset();
  }
  function point() { box0.querySelectorAll('.sg').forEach((e, i) => { e.setAttribute('aria-selected', i === pickI); if (i === pickI) e.scrollIntoView({ block: 'nearest' }); }); if (pickI >= 0) $('q').setAttribute('aria-activedescendant', 's' + pickI); else $('q').removeAttribute('aria-activedescendant'); }
  /* a typed reference is a new search: the word stays only when it is found there */
  const forget = found => { if (!st.w || found) return; trail = null; Object.assign(st, { w: null, side: '', org: -1, pair: -1, burst: false }); light(); };
  function choose(s) {
    if (s.type === 'word' || s.type === 'phrase') { goWord(s.type === 'word' ? s.k : IX.phrase(s.q).k); if (!bibleOnly()) readdress(); } else if (s.type === 'verse') { forget(st.w?.cnt.has(s.v)); goVerse(s.v); }
    else { forget(st.w?.per[s.b] || foreIn(s.b).length); goBook(s.b, false, false, s.type === 'chap' ? { at: D.chapStart[s.b] + s.c - 1, focus: true } : {}); }
  }
  /* the bar of the open chapter is lit, and the line below the bars names it, or the bar under the pointer (t) */
  const now = t => { const n = $('body').querySelector('[data-now]'), c = st.at - D.chapStart[st.book]; if (n && st.book >= 0) n.textContent = t || (chapters(st.book)[c] === undefined ? '' : `${volume(st.book) ? chHead(st.book, c) : chSay(st.book, c)}, ${many(chapters(st.book)[c], st.w && bookIn(st.book) && inHand(srcB(st.book)) ? 'time' : unit(st.book))}`); };
  function barOn(lit) { const c = st.at - D.chapStart[st.book]; $('body').querySelectorAll('.chs button').forEach(b => { const on = lit ? b === lit : st.at >= 0 && c >= +b.dataset.lo && c < +b.dataset.hi; b.classList.toggle('on', on); if (on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); }); now(lit?.dataset.say); }
  /* A chapter chosen by search, by its bar or in the sky: the panel names it and shows its verses, or says that the word is not in it; the camera goes there unless it is there already */
  function toChapter(c, { fly = true, focus = false, top = false, quiet = false } = {}) {
    const b = st.book, ci = D.chapStart[b] + c, B = $('body'), list = B.querySelector('[data-list]'), text = list?.dataset.list === 'text', had = B.contains(document.activeElement); if (!list) return; st.at = shown.at = ci; if (fly) S.flyChapter(ci); barOn(); tidyChapter(B);
    if (text && volume(b)) list.innerHTML = chapterPage(ci); else if (text) list.innerHTML = chapterHead(ci, D.verseStart[ci + 1] - D.verseStart[ci], 'verse') + chapterText(ci);
    else { const L = [...list.querySelectorAll('.verse')], kept = list.querySelector(`.keep[data-ch="${ci}"]`), hit = L.find(x => +x.dataset.verse >= D.verseStart[ci]), near = hit || L[L.length - 1], v = +near.dataset.verse;
      if (kept) kept.id = 'chapter'; else if (hit && v < D.verseStart[ci + 1]) hit.insertAdjacentHTML('beforebegin', chapterHead(ci, chapters(b)[c], 'time'));
      else { const p = document.createElement('p'); p.className = 'small miss'; p.tabIndex = -1; p.setAttribute('role', 'status'); p.style.cssText = 'padding:12px 10px 4px;color:var(--ink);font-size:15px;scroll-margin-top:8px;outline:0'; p.innerHTML = `${own(short(st.w))} is not in ${volume(b) ? chNo(b, c) ? `chapter ${esc(chNo(b, c))}` : `“${esc(chTitle(b, c))}”` : `${books[b].r}\u00a0${c + 1}`}${filtered() ? ' with this filter' : ''}. ${hit ? 'Next' : 'Last'} in ${esc(volume(b) ? chIn(b, chapNo(v) - 1) : ref(v))}.`; if (hit) (volume(b) && hit.previousElementSibling?.matches('.keep') ? hit.previousElementSibling : hit).before(p); else near.after(p); } }
    const head = B.querySelector('.miss,#chapter'); if (focus || had && !B.contains(document.activeElement)) head.focus({ preventScroll: true }); if (quiet) return;
    const r = head.getBoundingClientRect(), p = B.getBoundingClientRect(); if (top || !text || !flow()) head.scrollIntoView({ block: 'start' }); else if (r.bottom > p.bottom - 120 || r.top < p.top) head.scrollIntoView({ block: 'center' });
  }
  const tidyChapter = B => B.querySelectorAll('.miss,#chapter').forEach(e => { if (e.matches('.keep')) e.removeAttribute('id'); else e.remove(); });
  function closeChapter() { const B = $('body'), list = B.querySelector('[data-list]'), had = B.contains(document.activeElement); st.at = shown.at = -1; barOn(); tidyChapter(B); if (list?.dataset.list === 'text') list.innerHTML = intro(st.book); if (had && !B.contains(document.activeElement)) land(); }
  $('find').addEventListener('submit', e => { e.preventDefault(); if (!finding) { if (st.w && $('q').value === st.w.name) { goWord(st.w.k); return; } openFind(); } if (pickI >= 0) choose(sug[pickI]); });
  $('q').addEventListener('input', () => { wish = null; openFind(); }); $('q').addEventListener('focus', () => { $('q').select(); $('side').classList.add('finding'); });
  /* Leaving the box moves the panel and tidies the box. When a press took the focus away, this waits for its click, or the button under the finger would have moved. */
  let press = false, leaveT; const leave = () => { press = false; if (!$('side').classList.contains('finding') || $('find').contains(document.activeElement)) return; $('side').classList.remove('finding'); closeFind(); sync(); if (flow()) inset(); }, leaveIn = ms => { clearTimeout(leaveT); leaveT = setTimeout(leave, ms); };
  $('find').addEventListener('focusout', e => { if (!press && !$('find').contains(e.relatedTarget)) leaveIn(0); });
  addEventListener('pointerdown', e => { press = !$('find').contains(e.target) || !!e.target.closest?.('#clear'); clearTimeout(leaveT); }, true); addEventListener('click', () => leaveIn(0), true); for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { if (press) leaveIn(500); }, true);
  /* on phones the panel rises while typing, so the keyboard never covers the suggestions */
  if (window.visualViewport) { const fit = () => document.documentElement.style.setProperty('--vvh', visualViewport.height + 'px'); visualViewport.addEventListener('resize', fit); fit(); }
  $('q').addEventListener('keydown', e => { const s = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (s && sug.length) { e.preventDefault(); pickI = pickI < 0 ? s > 0 ? 0 : sug.length - 1 : (pickI + s + sug.length) % sug.length; point(); } });
  for (const t of ['pointerdown', 'mousedown']) note.addEventListener(t, e => e.preventDefault()); note.addEventListener('click', e => { const b = e.target.closest('[data-off]'); if (!b) return; if (b.dataset.off) setOn([...ON, ...b.dataset.off.split(',').map(Number)]); else openShelf(); });
  box0.addEventListener('pointerdown', e => e.preventDefault()); box0.addEventListener('mousedown', e => e.preventDefault()); box0.addEventListener('click', e => { const o = e.target.closest('.sg'); if (o) choose(sug[+o.dataset.i]); });
  $('clear').addEventListener('click', () => { $('q').focus(); goHome(); });
  function up() { if (st.view === 'verse') toBook(); else if (st.view === 'book') { if (st.w) toWord(); else goHome(); } else if (st.view === 'source') { if (st.w) toWord(); else goHome(); } else if (st.view === 'word' && st.pair >= 0) { const sc = scr().scrollTop; unpair(); retab(); scr().scrollTop = sc; } else if (st.view === 'word') goHome(); else S.home(); }
  const scr = () => flow() ? $('body').firstChild : $('body').querySelector('.scroll'), roving = (el, on) => { el.tabIndex = on ? 0 : -1; };
  /* redraws a part of the panel and gives focus back to the same control, or to the next best one */
  const hold = (fn, next) => { const a = document.activeElement, d = $('body').contains(a) ? Object.entries(a.dataset || {})[0] : null; fn(); if (d) { const e = $('body').querySelector(d[1] ? `[data-${d[0]}="${d[1]}"]` : `[data-${d[0]}]`) || next && $('body').querySelector(next); if (e) e.focus({ preventScroll: true }); else land(); } };
  const retab = next => hold(() => { const sc = $('panel'); $('body').querySelectorAll('[data-tab]').forEach(b => { const on = b.dataset.tab === st.tab; b.setAttribute('aria-selected', on); roving(b, on); }); sc.setAttribute('aria-labelledby', 'tab-' + st.tab); sc.innerHTML = TAB[st.tab](); }, next);
  const redraw = (sc, next) => hold(() => { const el = $('body').firstChild; el.innerHTML = VIEW.word(); el.style.animation = 'none'; scr().scrollTop = sc; bars(); }, next);
  const unpair = () => { if (st.pair < 0) return; st.pair = -1; light(); threads(.5); emph(null); S.home(); };
  /* every change of the filter on a word's page: an open pair closes, and the galaxy is whole again */
  function refilter(sc, next) { const open = st.pair >= 0; Object.assign(st, { pair: -1, pairN: 40, open: new Set() }); light(); threads(.6); emph(null); if (open) S.home(); redraw(sc, next); }
  function unfilter() { Object.assign(st, { side: '', org: -1 }); if (st.view === 'word') refilter(0, `[data-tab=${st.tab}]`); else if (st.view === 'book') goBook(st.book, true, true); else if (st.burst) { light(); burst(st.verse, true, '[data-links]'); } else goVerse(st.verse, false, '[data-burst]'); }
  /* two filters that would leave nothing: the newer one stays, and a line says why the other went */
  function pickSide(side) { const w = st.w; st.side = st.side === side ? '' : side; if (st.side === 'ot' && w.fore.size && st.org >= 0) { st.org = -1; toast(`The foretold passages do not use the name, so every ${w.q} is shown again.`); } if (st.side === 'ew' && st.org >= 0) { st.org = -1; toast(`Ellen White wrote in English, so every ${w.q} is shown again.`); } if ((st.side === 'nt' || st.side === 'ew') && w.fore.size && st.tab === 'links') st.tab = 'books'; refilter(scr().scrollTop); }
  function pickOrg(i) { const w = st.w; st.org = st.org === i ? -1 : i; if (st.org >= 0 && st.side) { const n = sides(), told = w.fore.size && !w.ot && st.side === 'ot'; if (st.side === 'ew') { st.side = ''; toast('Original words are for the Bible, so the filter was cleared.'); } else if (told || !n[st.side]) { st.side = ''; const only = n.ot ? 'Old' : 'New'; toast(`${w.orig[i].name === 'other' ? 'These words are' : `${w.orig[i].name} is`} only in the ${only} Testament, so that filter was cleared.`); } } refilter(scr().scrollTop); }
  /* the two texts of the open pair: verse and verse, or her paragraph and the verse it cites */
  const duo = () => (st.tab === 'cited' ? st.quotes : st.pairs)[st.pair].slice(0, 2);
  function pickPair(i) { const sc = scr().scrollTop; if (st.pair === i) unpair(); else { st.pair = i; const [p, q] = duo(); S.setHits(new Map([[p, 2], [q, 2]]), false); S.emphasise(v => v === p || v === q); S.setArcs([[p, q, 1, .95]], 1, 0, .1); S.fitPoints([p, q]); } retab(); scr().scrollTop = sc; if (st.pair >= 0) $('body').querySelector('.pair.on').scrollIntoView({ block: flow() ? 'start' : 'nearest' }); }
  function pickTab(t) { const w = st.w, only = w.fore.size && t === 'links' && (st.org >= 0 ? `The foretold passages do not use the name, so every ${w.q} is shown again.` : (st.side === 'nt' || st.side === 'ew') && 'The foretold passages are in the Old Testament, so that filter was cleared.'); st.tab = t; if (only) { Object.assign(st, { org: -1, side: '' }); toast(only); refilter(0); } else { unpair(); retab(); } if (!flow()) scr().scrollTop = 0; }
  function more() { const sc = scr().scrollTop; if (st.view === 'verse') { const n = st.linkN; st.linkN = 1e4; hold(() => { const el = $('body').firstChild; el.innerHTML = VIEW.verse(); el.style.animation = 'none'; }, `[data-verse="${st.links[n][0]}"]`); } else { const n = st.pairN; st.pairN += 40; retab(`[data-pair="${n}"]`); } scr().scrollTop = sc; }
  /* A page that opens or changes under a resting pointer keeps what it shows lit, and opens no tip, until the pointer really moves */
  let mouse = null, put = null; for (const t of ['pointermove', 'pointerdown']) addEventListener(t, e => { mouse = [e.clientX, e.clientY]; if (put && Math.hypot(e.clientX - put[0], e.clientY - put[1]) > 3) put = null; }, true);
  const settle = () => { put = mouse; }, still = (x, y) => !!put && Math.hypot(x - put[0], y - put[1]) <= 3;
  $('body').addEventListener('click', e => { untip(); if (e.detail) settle();
    const b = e.target.closest('button'); if (!b || b.getAttribute('aria-disabled') === 'true') return; const d = b.dataset;
    if (d.lang) setLang(d.lang); else if (d.map) setLang(d.map[0] === 'G' ? 'grk' : 'heb', { key: d.map }); else if (d.en) setLang('en', { k: +d.en }); else if (d.word) { goWord(+d.word); if (!bibleOnly()) readdress(); } else if (d.phrase) { const k = seek(d.phrase, IX); if (k != null) goWord(k); } else if (d.fam) follows(+d.fam, st.verse); else if ('more' in d) more(); else if ('back' in d) up(); else if (d.tab) pickTab(d.tab); else if (d.side) pickSide(d.side); else if (d.org) pickOrg(+d.org);
    else if ('unfilter' in d) unfilter(); else if ('sort' in d) { st.sort = st.sort === 'count' ? 'bible' : 'count'; retab(); } else if (d.pair) pickPair(+d.pair); else if (d.cites) { const s = +d.cites, sc = scr().scrollTop, L = st.quotes.map((e, i) => [D.srcOf[e[0]], i]).filter(x => x[0] === s); st.open.add(s); retab(`[data-pair="${L[Math.min(5, L.length - 1)][1]}"]`); scr().scrollTop = sc; }
    else if ('burst' in d) burst(st.verse); else if ('links' in d) goVerse(st.verse); else if (d.step) { const x = next(st.verse, +d.step); if (x >= 0) goVerse(x, true, `[data-step="${d.step}"]`); } else if (d.ref) goVerse(+d.ref); else if ('toc' in d) closeChapter(); else if (d.shelf) openShelf(d.shelf); else if (d.on) setOn([...ON, ...d.on.split(',').map(Number)]);
    else if ('by' in d) { const n = st.byN; st.byN += 20; repaint(scr().scrollTop); $('body').querySelector(`.ew[data-verse="${st.by[n].star}"]`)?.focus({ preventScroll: true }); } else if (d.all) { st.all |= +d.all; repaint(scr().scrollTop); $('body').querySelectorAll(d.all === '2' ? '.row.ew' : '.row')[FEW]?.focus({ preventScroll: true }); } else if (d.chap) toChapter(+d.chap, { focus: !e.detail, top: volume(st.book) }); else if (d.verse) goVerse(+d.verse); else if (d.book) goBook(+d.book); });
  $('body').addEventListener('pointerover', e => { const b = e.target.closest('.row[data-book],.chips [data-book]'); if (b?.dataset.book && !still(e.clientX, e.clientY)) hoverBook(+b.dataset.book); }); $('body').addEventListener('pointerleave', () => { hoverBook(-1); untip(); }); $('body').addEventListener('pointerout', e => { if (e.target.closest('.row,.chips') && !e.relatedTarget?.closest?.('.row,.chips')) hoverBook(-1); });
  // the number of the chapter bar under the pointer or the keyboard; the sound and sense of an original word
  let tipN = 0; const tipAt = (x, y, html) => { const t = $('tip'); tipN++; t.classList.remove('nt', 'ew'); t.innerHTML = html; const w = t.offsetWidth, h = t.offsetHeight; t.style.transform = `translate(${between(x + 18, 10, Math.max(10, innerWidth - w - 10))}px,${y + h + 26 > innerHeight ? y - h - 14 : y + 16}px)`; t.classList.add('v'); };
  const tipOver = (el, html) => { const t = $('tip'), r = el.getBoundingClientRect(); tipAt(r.left - 18, r.bottom, html); if (r.top > t.offsetHeight + 16) t.style.transform = `translate(${between(r.left + r.width / 2 - t.offsetWidth / 2, 10, Math.max(10, innerWidth - t.offsetWidth - 10))}px,${r.top - t.offsetHeight - 8}px)`; };
  /* the verse of a reference stands beside the panel, at the height of the reference, so it covers none of the text the visitor reads */
  const tipBeside = (el, html) => { tipOver(el, html); if (flow()) return; const t = $('tip'), r = el.getBoundingClientRect(); t.style.transform = `translate(${$('side').getBoundingClientRect().right + 10}px,${between(r.top + r.height / 2 - 24, 10, Math.max(10, innerHeight - t.offsetHeight - 10))}px)`; };
  const wordTip = (k, s) => `<b class="ow" lang="${LG.tag}">${esc(s)}</b><i class="tr">${esc(IX.fam[k].tr)}</i><small style="display:block">${esc(about(k))}</small>`;
  const tint = v => { $('tip').classList.toggle('nt', nt(v)); $('tip').classList.toggle('ew', hers(v)); }, citeTip = b => `<b>${span(+b.dataset.ref, +b.dataset.to)}</b>${b.dataset.was ? `<small>${esc(b.dataset.was)}</small>` : ''}<span>${plain(+b.dataset.ref, 170)}</span>`;
  const near = e => { if (e.type === 'pointerover' && still(e.clientX, e.clientY)) return; const b = e.target.closest?.('button'), key = e.type === 'focusin'; if (!b || key && !b.matches(':focus-visible')) return; if (b.dataset.say) { const n = $('body').querySelector('[data-now]'); if (key) b.title = b.dataset.say; if (n) now(key || b.parentNode.querySelector(':focus-visible') ? '' : b.dataset.say); } else if (b.dataset.ref) { if (key || e.pointerType === 'mouse') tipBeside(b, citeTip(b)); } else if (b.closest('.read')) { const k = b.dataset.fam ?? (st.w && !st.w.phrase ? st.w.k : null); if (!english() && k != null && (key || e.pointerType === 'mouse')) tipOver(b, wordTip(+k, b.textContent)); if (key) { const n = $('body').querySelector('[data-keys]'); if (n) n.hidden = false; } } };
  const away = e => { const b = e.target.closest?.('button'); if (b?.dataset.say) { if (e.type === 'focusout') b.removeAttribute('title'); if (!slide) now(); } else if (b?.dataset.ref || b?.closest('.read') && !english()) untip(); };
  for (const t of ['pointerover', 'focusin']) $('body').addEventListener(t, near); for (const t of ['pointerout', 'focusout']) $('body').addEventListener(t, away);
  /* a finger sliding over the bars names the chapter under it, and opens it when it lets go */
  let slide = null; const barUnder = e => { const L = slide.box.children, r = slide.box.getBoundingClientRect(); return L[between(Math.floor((e.clientX - r.left) / r.width * L.length), 0, L.length - 1)]; };
  $('body').addEventListener('pointerdown', e => { const box = e.pointerType !== 'mouse' && e.target.closest?.('.chs'); if (!box) return; slide = { box, id: e.pointerId, x: e.clientX, far: false }; barOn(barUnder(e)); });
  $('body').addEventListener('pointermove', e => { if (slide?.id !== e.pointerId) return; slide.far ||= Math.abs(e.clientX - slide.x) > 8; barOn(barUnder(e)); });
  for (const t of ['pointerup', 'pointercancel']) addEventListener(t, e => { if (slide?.id !== e.pointerId) return; const b = barUnder(e), go = slide.far && t === 'pointerup'; slide = null; if (go) toChapter(+b.dataset.chap); else barOn(); });
  /* what a book has, in a few words; html: with the word in its own script */
  function bookSay(b, html) { const w = st.w, n = st.per?.[b], x = !w ? '' : html ? own(short(w)) : short(w); if (!bookOn(b)) return 'turned off'; if (volume(b) && !inHand(srcB(b))) return 'still loading'; if (!bookIn(b)) return `written in ${tongueOf(b)}`; if (!w) return `${many(books[b].c.length, chapterUnit(b))}, ${many(D.bookLen[b], unit(b))}`; const F = st.told ? n : n ? 0 : foreIn(b).length; return F ? foretold(F) : n ? `${x}, ${many(n, 'time')}` : w.per[b] && filtered() ? 'Hidden by the filter' : `${x} does not appear`; }
  const bookTip = b => `<b>${esc(books[b].n)}</b>${volume(b) ? `<small style="display:block">Ellen G. White, ${SRC[srcB(b)].vol.y}${groupOf(srcB(b))?.id ? ` · ${esc(groupOf(srcB(b)).n)}` : ''}</small>` : ''}<small>${cap1(bookSay(b, true))}</small>`;
  const verseTip = v => hers(v) ? `<b>${esc(refLong(v))}</b><small>Ellen G. White</small>${heading(v)}<span>${english() ? verse(v, st.w, 170) : plain(v, 170)}</span>` : `<b>${ref(v)}</b><span${!english() && within(v) && TXT[v] ? ` lang="${LG.tag}" dir="${LG.dir}">${mark(TXT[v], spans(v, st.w), 120)}</span><small style="display:block;margin-top:4px">${plain(v, 120)}</small>` : `>${verse(v, st.w, 150)}</span>`}`;
  const sourceSay = s => { const [a, z] = SRC[s].books, w = st.w; return w && bookIn(a) ? `${own(short(w))}, ${many(sum([...st.per].slice(a, z)), 'time')}` : `${z - a} books, ${fmt(SRC[s].to - SRC[s].from)} verses`; }, sourceTip = s => `<b>${esc(SRC[s].n)}</b><small>${sourceSay(s)}</small>`;
  const barTip = b => { hoverBook(+b.dataset.book); const r = b.getBoundingClientRect(); tipAt(r.left - 8, r.top - 74, bookTip(+b.dataset.book)); }, barAt = e => e.target.closest('[data-book]');
  for (const el of [$('bars'), $('vols')]) { el.addEventListener('pointerover', e => { const b = barAt(e); if (b && !still(e.clientX, e.clientY)) barTip(b); }); el.addEventListener('focusin', e => { const b = barAt(e); if (b?.matches(':focus-visible')) barTip(b); }); for (const t of ['pointerleave', 'focusout']) el.addEventListener(t, () => { hoverBook(-1); untip(); }); el.addEventListener('click', e => { const b = barAt(e); if (b) goBook(+b.dataset.book); }); }
  $('crumb').addEventListener('click', e => { const k = e.target.closest('[data-crumb]')?.dataset.crumb; if (k === 'home') goHome(); else if (k === 'word') toWord(); else if (k === 'book') { if (st.view === 'verse') toBook(); else goBook(st.book, true); } else if (k === 'source') goSource(st.src, true); else if (k === 'seen') goBook(st.see); else if (k === 'verse') goVerse(st.verse); else if (k === 'chap') S.flyChapter(st.chap); });
  function chooseShape(k, link = false) {
    if (!k || !S.setShape(k)) return;
    if (!link) memory('galaxy-shape', k);
    paintShape(); untip(); if (flow()) inset(); S.home(2300); st.homeward = place(); if (!link) readdress();
  }
  $('shape').addEventListener('click', e => chooseShape(e.target.closest('[data-shape]')?.dataset.shape));
  $('lang')?.addEventListener('click', e => { const k = e.target.closest('[data-lang]')?.dataset.lang; if (k) setLang(k); });
  /* the whole-Bible button leads the panel out too, to the word or to the start */
  $('zoom').addEventListener('click', e => { const z = e.target.closest('button')?.dataset.z; if (z === '0') { if (st.view === 'home' || st.view === 'word' || st.burst) S.home(); else if (st.w) toWord(); else goHome(); } else if (z) S.zoomBy(+z); });
  addEventListener('keydown', e => {
    const a = document.activeElement, q = $('q'); if (e.key === 'Escape' && !$('shelf').hidden) { e.preventDefault(); closeShelf(true); return; } if (a !== q && a?.tagName === 'INPUT') return;
    if (e.key === '/' && a !== q) { e.preventDefault(); q.focus(); } else if (e.key === 'Escape') { if (finding || a === q && q.value !== (st.w?.name || '')) { e.preventDefault(); closeFind(); sync(); q.focus(); q.select(); if (flow()) inset(); } else { if (a === q) e.preventDefault(); up(); } }
    else if (a !== q && !e.metaKey && !e.ctrlKey && !e.altKey) { if (e.key === '+' || e.key === '=') S.zoomBy(.55); else if (e.key === '-') S.zoomBy(1.8); else if (a === $('sky')) { const k = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.09], ArrowDown: [0, .09] }[e.key]; if (k) { S.G.az += k[0]; S.G.pol = Math.min(1.5, Math.max(.08, S.G.pol + k[1])); e.preventDefault(); } } } });
  /* arrows move inside a group of controls that is one stop for the Tab key; in Hebrew the left arrow leads on */
  addEventListener('keydown', e => {
    const a = document.activeElement, box = a?.closest?.('[role=tablist],[role=radiogroup],.chs,.read,#bars,#vols'); if (!box || a.tagName !== 'BUTTON' || e.metaKey || e.ctrlKey || e.altKey) return; const radio = box.matches('[role=radiogroup]'), step = { ArrowLeft: -1, ArrowRight: 1, ...(radio && { ArrowUp: -1, ArrowDown: 1 }) }[e.key], end = { Home: 0, End: -1 }[e.key]; if (!step && end === undefined) return;
    const L = [...box.querySelectorAll('button')], rtl = a.closest('[dir=rtl]') ? -1 : 1, n = end === undefined ? L[(L.indexOf(a) + step * rtl + L.length) % L.length] : L.at(end); e.preventDefault(); if (!box.matches('.read')) L.forEach(b => roving(b, b === n)); else { roving(a, false); roving(n, true); } n.focus(); if (radio || box.matches('[role=tablist]')) n.click(); });
  // a way past long lists, seen only when the Tab key reaches it
  { const s = document.createElement('button'), on = v => { s.className = v ? 'link' : 'vh'; s.style.cssText = v ? 'flex:none;margin:8px 20px 0;padding:0 8px;min-height:36px;text-align:center' : ''; }; s.type = 'button'; s.textContent = 'Skip to the map controls'; on(false); s.addEventListener('focus', () => on(true)); s.addEventListener('blur', () => on(false)); s.addEventListener('click', () => (document.querySelector('#lang [aria-checked=true],#shape [aria-checked=true]'))?.focus()); $('body').before(s); }
  /* A lit book gets a name, and that name may appear right under the pointer. The sky and its labels are one surface: the light goes out only when the pointer has left both. */
  let hoverQ = null, offT; const off = () => { hoverQ = null; const n = tipN; clearTimeout(offT); offT = setTimeout(() => { if (over != null) return; if (n === tipN) untip(); if (n === tipN || !document.querySelector('#bars :hover,#vols :hover,.row:hover,.chips :hover')) hoverBook(-1); }, 60); }, onSky = p => { clearTimeout(offT); hoverQ = p; }; S.on('hover', onSky); S.on('leave', off); $('sky').addEventListener('pointerover', e => onSky([e.clientX, e.clientY, e.pointerType]));
  function under(x, y) { let v = -1; if (st.w || st.view === 'verse') v = S.pick(x, y, 11, true); if (v < 0 && S.C.d < 34) v = S.pick(x, y, 16, false); if (v >= 0) return { v, b: D.bookOf[v] }; const n = S.pick(x, y, 34, false); return n >= 0 ? { v: -1, b: D.bookOf[n] } : null; }
  function hover() { if (!hoverQ) return; const [x, y, type] = hoverQ; hoverQ = null; if (type === 'touch' || S.morphing || S.flying || still(x, y)) return; let u = under(x, y); if (u && u.v >= 0 && u.v === st.verse && S.C.d < 2.6) u = null; $('sky').classList.toggle('point', !!u); if (!u) { untip(); hoverBook(-1); return; } if (u.v >= 0) { tipAt(x, y, verseTip(u.v)); tint(u.v); if (S.C.d > 60) hoverBook(u.b); } else { tipAt(x, y, bookTip(u.b)); if (S.C.d > 40) hoverBook(u.b); } }
  S.on('tap', ([x, y, type]) => { if (dragged) { dragged = false; return; } untip(); if (!$('shelf').hidden) { closeShelf(); if (small.matches) return; } const o = type === 'touch' ? labelAt(x, y, 14) : null; if (o && act(o)) return; const u = under(x, y); if (!u) return; if (u.v >= 0) goVerse(u.v); else goBook(u.b); });
  // ---------- labels in space
  const pool = new Map(), layer = $('labels'), P = [0, 0, 0]; let tick = 0, ring = null, dragged = false;
  /* a label opens what it names. The pointer goes by the label it is on, never by the stars beneath */
  function labelAt(x, y, slack = 0) { let best = null, m = slack + .5; for (const [, e] of pool) { if (e.dead || !e.o?.opens) continue; const q = Math.max(Math.abs(x - e.x) - e.w / 2, Math.abs(y - e.y) - e.h / 2, 0); if (q < m) { m = q; best = e.o; } } return best; }
  function act(o) { if (!o.opens) return false; untip(); closeShelf(); const { v, b, s, k, lit, at } = o.opens; if (v != null) goVerse(v); else if (s != null) goSource(s); else if (b != null) goBook(b); else if (lit) { if (st.verse !== at) goVerse(at, false); burst(at); } else follows(k, at); return true; }
  const labelOf = e => (e.detail !== 0 && labelAt(e.clientX, e.clientY, 10)) || e.target.closest('.lb')?.entry?.o;
  layer.addEventListener('click', e => { if (dragged) { dragged = false; return; } const o = labelOf(e); if (o) act(o); });
  layer.addEventListener('mousedown', e => e.preventDefault());
  /* a Testament lights up under the pointer, like a book */
  let lampOn = false; const lamp = s => { if (s < 0 && !lampOn) return; lampOn = s >= 0; if (st.pair < 0 && (st.view === 'home' || st.view === 'word')) { if (s >= 0) focusSource(s); else focusBook(-1); } };
  let over = null; for (const t of ['pointermove', 'pointerover']) layer.addEventListener(t, e => { if (e.pointerType === 'touch' || held || S.flying || S.morphing || still(e.clientX, e.clientY)) return; clearTimeout(offT); const o = labelAt(e.clientX, e.clientY, 10), key = o?.key; if (key === over) return; over = key; lamp(-1); if (!o) { untip(); hoverBook(-1); return; } const { v, b, s, k } = o.opens; if (k != null) { if (english() || k < 0) untip(); else tipAt(e.clientX, e.clientY, wordTip(k, o.say)); } else if (v != null) { tipAt(e.clientX, e.clientY, verseTip(v)); tint(v); if (o.cls.startsWith('bk')) hoverBook(D.bookOf[v]); } else if (s != null) { tipAt(e.clientX, e.clientY, sourceTip(s)); lamp(s); } else { tipAt(e.clientX, e.clientY, bookTip(b)); hoverBook(b); } });
  layer.addEventListener('pointerout', e => { if (e.relatedTarget?.closest?.('.lb')) return; over = null; lamp(-1); off(); });
  /* a drag or a pinch that starts on a label is handed to the galaxy beneath */
  const fingers = new Set(); let held = null; addEventListener('pointerdown', e => fingers.add(e.pointerId), true); for (const t of ['pointerup', 'pointercancel']) addEventListener(t, e => { fingers.delete(e.pointerId); if (held?.pointerId === e.pointerId) held = null; }, true);
  const lend = e => { held = null; dragged = true; untip(); $('sky').dispatchEvent(new PointerEvent('pointerdown', { pointerId: e.pointerId, pointerType: e.pointerType, isPrimary: e.isPrimary, clientX: e.clientX, clientY: e.clientY, button: 0, buttons: e.buttons, shiftKey: e.shiftKey })); };
  $('sky').addEventListener('pointerdown', e => { if (e.isTrusted) dragged = false; }, true); layer.style.touchAction = 'none';
  layer.addEventListener('pointerdown', e => { dragged = false; if (fingers.size > 1) { if (held) lend(held); lend(e); } else held = e; }); layer.addEventListener('pointermove', e => { if (held?.pointerId === e.pointerId && Math.hypot(e.clientX - held.clientX, e.clientY - held.clientY) > 5) lend(e); });
  layer.addEventListener('wheel', e => { e.preventDefault(); $('sky').dispatchEvent(new WheelEvent('wheel', { deltaY: e.deltaY, deltaMode: e.deltaMode, clientX: e.clientX, clientY: e.clientY, ctrlKey: e.ctrlKey, cancelable: true })); }, { passive: false });
  /* true sizes: every kind of label is drawn once, unseen, and measured */
  const SIZE = new Map(); function measure(L) { const T = L.filter(o => !SIZE.has(o.look = `${LG.code}|${o.cls}|${o.html}`)); if (!T.length) return; if (SIZE.size > 6000) SIZE.clear(); const els = T.map(o => { const el = document.createElement('div'); el.className = 'lb ' + o.cls; if (o.lang) el.lang = o.lang; el.innerHTML = o.html; el.style.visibility = 'hidden'; return el; }); layer.append(...els); T.forEach((o, i) => { const c = o.word ? getComputedStyle(els[i]) : null; SIZE.set(o.look, { w: els[i].offsetWidth, h: els[i].offsetHeight, px: c ? parseFloat(c.fontSize) : 0, pad: c ? parseFloat(c.paddingLeft) * 2 : 0 }); }); els.forEach(e => e.remove()); }
  const LEAD = new Set([0, 1, 18, 22, 25, 39, 42, 43, 44, 65]);
  /* the part of the screen that nothing covers, and the zoom buttons inside it */
  let free = [0, 0, 0, 0], bar = null;
  function room() { const [W, H] = S.size, a = box($('shelf').hidden ? $('side') : $('shelf')), strip = box($('strip')), zoom = box($('zoom')), sheet = small.matches, tops = ['books', 'lang', 'shape'].map(k => box($(k))).filter(Boolean); free = [sheet || !a ? 8 : a.right + 8, Math.max(0, ...tops.map(r => r.bottom)) + 12, W - 8, (sheet && a ? a.top : strip ? strip.top : H) - 12]; bar = zoom && zoom.bottom > 0 && zoom.top < free[3] ? zoom : null; return tops; }
  /* the pieces of a verse for the ring, split just as the panel splits them: Baal-hanan is two words there, so it is two here */
  function pieces(v, w) {
    const here = within(v), t = here && !hers(v) ? TXT[v] : textOf(v), fams = here && t ? IX.tokens(v) : [], cur = here && w?.cnt.has(v) ? spans(v, w) : [], cuts = new Set(); for (const m of t.matchAll(here && !english() ? /[^\s־]+־?/g : /[^\s—]+—?|—/g)) cuts.add(m.index);
    fams.forEach(([s, e], i) => { let open = false; for (const c of cuts) if (c > s && c < e) cuts.delete(c); else if (i && c > fams[i - 1][0] && c <= s) open = true; if (i && !open) cuts.add(s); });
    const at = [...cuts].sort((a, b) => a - b), kind = here && !english() ? ' ' + LG.code : '';
    return at.map((a, i) => { const b = at[i + 1] ?? t.length, f = fams.find(x => x[0] >= a && x[0] < b), h = cur.some(c => a < c[1] && b > c[0]), k = f ? f[2] : -1; return { html: esc(t.slice(a, b).trim()), cls: `wd${kind}${h ? ' h' + tone(v) : k >= 0 ? ' m' : ''}`, lang: kind ? LG.tag : 'en', word: true, lit: h, k, say: f ? t.slice(f[0], f[1]) : '' }; }).filter(o => o.html && o.html !== '/');
  }
  /* words on one oval around the star, in reading order, every box at its true size and clear of all the others.
     B = boxes { w, h, loud }, R = free room { l, r, t, b } from the middle, Z = the zoom buttons { t, b, x }, dir = -1 when the text runs from right to left */
  function lay(B, R, Z, dir, rx, ry, gx, gy, from, to, fixed) {
    const L = [], hit = (x, y, b) => { for (const o of fixed) if (Math.abs(o.x - x) < (o.w + b.w) / 2 + 6 && Math.abs(o.y - y) < (o.h + b.h) / 2 + 3) return true; for (const o of L) { const loud = o.loud || b.loud; if (Math.abs(o.x - x) < (o.w + b.w) / 2 + Math.max(gx, loud ? 10 : 0) && Math.abs(o.y - y) < (o.h + b.h) / 2 + Math.max(gy, loud ? 7 : 0)) return true; } return false; };
    let a = from; for (const b of B) { let x, y, ok = false; for (; a <= to; a += .01) { const c = Math.cos(a) * dir, s = Math.sin(a); y = s * (ry + b.h / 2); x = between(c * (rx + b.w / 2), b.w / 2 - R.l, (Z && y + b.h / 2 > Z.t && y - b.h / 2 < Z.b ? Z.x : R.r) - b.w / 2); if (!hit(x, y, b)) { ok = true; break; } } if (!ok) return null; L.push({ x, y, w: b.w, h: b.h, loud: b.loud }); }
    return { L, end: a };
  }
  function oval(B, R, Z, dir, tight, name) {
    const TOP = -Math.PI / 2, H = Math.max(...B.map(b => b.h)), wide = B.map(b => b.w).sort((a, b) => a - b), usual = wide[Math.floor(wide.length * .8)], mx = Math.min(R.l, R.r) - usual, my = Math.min(R.t, R.b) - H; let rx = Math.min(tight ? 84 : 140, mx), ry = Math.min(tight ? 66 : 112, my), gx = tight ? 8 : 13, gy = tight ? 1 : 6; if (rx < 58 || ry < 50) return null;
    /* a short verse is an arch over the star */
    let from = TOP - 1.2, A = null; for (let i = 0; i < 7; i++) { A = lay(B, R, Z, dir, rx, ry, gx * 2.2, gy + 6, from, from + TAU, [name]); if (!A) break; from = TOP - (A.end - from) / 2; } if (A && A.end - from < 3.3) return A.L;
    /* a longer one a closed ring, no larger than it needs, with a gap at the top where it begins */
    const ring = (gx, gy) => lay(B, R, Z, dir, rx, ry, gx, gy, TOP, TOP + TAU, [name, { x: 0, y: -(ry + H / 2), w: 26, h: H }]); let best; while (!(best = ring(gx, gy))) { if (rx >= mx && ry >= my) return null; rx = Math.min(mx, rx * 1.05); ry = Math.min(my, ry * 1.05); }
    for (let lo = 0, hi = 60, i = 0; i < 8; i++) { const m = (lo + hi) / 2, r = ring(gx + m, gy + m * .5); if (r) { best = r; lo = m; } else hi = m; } return best.L;
  }
  function wordRing(v) {
    const w = st.w, [W, H] = S.size; S.project(S.C.t[0], S.C.t[1], S.C.t[2], P); const sx = P[0], sy = P[1], up = between((free[1] + free[3]) / 2 - sy, 0, 34), cy = sy + up, key = [LG.code, v, w?.k, st.org, W, H, ...[...free, sx, sy, bar?.top, bar?.left].map(x => Math.round(x / 6))].join(); if (ring?.key === key) return ring;
    const all = pieces(v, w), dots = { html: '…', cls: 'wd', lang: 'en', word: true, lit: false, k: -1, say: '' }, R = { l: sx - free[0], r: free[2] - sx, t: cy - free[1], b: free[3] - cy }, Z = bar && { t: bar.top - 6 - cy, b: bar.bottom + 6 - cy, x: bar.left - 6 - sx }, tight = Math.min(R.l + R.r, R.t + R.b) < 480, dir = within(v) && LG.dir === 'rtl' ? -1 : 1; measure([...all, dots]);
    /* long verses are set a little smaller, but no word under 13 px: then fewer of them stand in the ring */
    const px = Math.min(...[...all, dots].map(o => SIZE.get(o.look).px)), steps = (tight ? [1, .95, .9, .86] : [1, .92]).filter((f, i) => !i || px * f >= 13);
    const name = { x: 0, y: 30 - up, w: ref(v, true).length * 7.4 + 18, h: 24 }, take = n => { if (n >= all.length) return all; const i = Math.max(0, all.findIndex(o => o.lit)), a = between(i - Math.floor(n * .35), 0, all.length - n); return [...(a ? [dots] : []), ...all.slice(a, a + n), ...(a + n < all.length ? [dots] : [])]; };
    let n = Math.min(all.length, tight ? 44 : 56), out = [], f = 1; for (let L = null; n > 0 && !L; n = n > all.length - 1 && n < 12 ? 0 : Math.floor(n * .9)) { const use = take(n); for (f of steps) { L = oval(use.map(o => { const s = SIZE.get(o.look); return { w: s.w * f + s.pad * (1 - f), h: s.h * f, loud: o.lit }; }), R, Z, dir, tight, name); if (L) { out = use.map((o, i) => ({ ...o, ...L[i], px: f === 1 ? 0 : SIZE.get(o.look).px * f })); break; } } }
    const ex = Math.max(0, ...out.map(o => Math.abs(o.x) + o.w / 2)), ey = Math.max(0, ...out.map(o => Math.abs(o.y) + o.h / 2)), side = s => Math.max(0, ...out.map(o => o.x * s + o.w / 2)), tall = s => Math.max(0, ...out.map(o => o.y * s + o.h / 2));
    /* the band the words fill, for the lines behind them: from the nearest edge of a word to the farthest, on an oval of the ring's own shape */
    const flat = ex ? ey / ex : 1, band = [Math.min(ex, ...out.map(o => Math.hypot(Math.max(0, Math.abs(o.x) - o.w / 2), Math.max(0, Math.abs(o.y) - o.h / 2) / flat))), Math.max(ex, ...out.map(o => Math.hypot(o.x, o.y / flat) + 14)), flat];
    return ring = { key, v, out, up, ex, ey, band, sx, sy, all: all.length, slack: [side(-1) - R.l, R.r - side(1), tall(-1) - R.t, R.b - tall(1)].map((x, i) => i % 2 ? Math.max(0, x) : Math.min(0, x)) };
  }
  /* the ring keeps to its star, but never leaves the free part of the screen */
  const ringMid = (R, x, y) => [R.sx + between(x - R.sx, R.slack[0], R.slack[1]), R.sy + R.up + between(y - R.sy, R.slack[2], R.slack[3])];
  /* the point where thread k leaves the free part of the screen, or null when its far end is in view */
  const E = [0, 0, 0];
  function edge(k, tw, back = 0) { const [l, t, r, b] = free, ok = q => { S.arcAt(k, q, E); return E[2] > .002 && E[0] > l + tw && E[0] < r - tw && E[1] > t + 13 && E[1] < b - 13; }; if (!ok(0)) return null; let a = 0, z = -1; for (let i = 1; i <= 48; i++) { const q = .5 - .5 * Math.cos(Math.PI * i / 48); if (ok(q)) a = q; else { z = q; break; } } if (z < 0) return null; for (let i = 0; i < 11; i++) { const m = (a + z) / 2; if (ok(m)) a = m; else z = m; } S.arcAt(k, a, E); if (back) { const x = E[0], y = E[1]; let q = a; for (let i = 0; i < 60 && q > 0; i++) { q -= a / 60; S.arcAt(k, q, E); if (Math.hypot(E[0] - x, E[1] - y) > back * 34) break; } if (q <= a * .2) return null; } return [E[0], E[1]]; }
  function plan() {
    const d = S.C.d, far = d / lens(), tops = room(), [W] = S.size, K = S.layout.book, w = st.w, c = [], sm = flow(), book = st.view === 'book', vv = st.view === 'verse' && !st.burst, V = S.live;
    const G = S.layout.source, apart = S.shape === 'twin' && !plainSky() && d > 55 && st.view !== 'verse', discs = [], many1 = SKY.length > 12, most1 = sm ? !$('shelf').hidden ? 2 : many1 ? 6 : 9 : many1 ? 16 : 99, there0 = new Uint8Array(SRC.length); for (const s of SKY) there0[s] = 1; let gals = 0, herN = 0; const big = new Set(vols().map(s => s + 64).sort((x, y) => D.bookLen[y] - D.bookLen[x]).slice(0, sm ? 5 : 9));
    /* the path names the chapter in view, and, while lines spread from one verse or a pair is open, the book in view */
    const nc = d < 46 && !S.morphing ? nearChap() : -1, there = nc >= 0 && inView(nc), named = nc >= 0 && atChapter(nc), chp = book && there && named ? nc : -1, see = there && (st.burst || st.pair >= 0) && !S.flying ? chapName(nc)[0] : -1; if (!S.morphing && (chp !== st.chap || see !== st.see)) { st.chap = chp; st.see = see; crumb(); }
    const push = (key, x, y, z, html, cls, pr, dy, more) => { const o = { key, x, y, z, html, cls, pr, dy, ...more }; c.push(o); return o; }, star = (key, v, cls, pr, dy, more) => push(key, V[v * 3], V[v * 3 + 1], V[v * 3 + 2], esc(ref(v, true)), cls + tone(v), pr, dy, more); let R = null;
    if (!S.morphing) {
      const wv = d < 2.5 ? focusVerse() : -1; if (wv >= 0) R = wordRing(wv);
      /* the names at the ends of the lines: the strongest links, and a few of her paragraphs */
      if (vv) { const all = st.rays, K = sm ? 7 : 14, m = hers(st.verse) ? all.length : st.cut, q = Math.min(all.length - m, sm ? 2 : 5); all.forEach(([v], i) => { if (i < Math.min(m, K - q) || i >= m && i < m + q) star('g' + v, v, 'end go', 900 - (i < m ? i : (i - m) * 3 + .5), -20, { opens: { v }, arc: i }); }); }
      if (d > 5 && st.pair >= 0) for (const v of duo()) star('e' + v, v, 'end', 950, -20, { pair: true });
      if (st.view === 'verse' && d > 3) star('e' + st.verse, st.verse, 'end', 999, -22);
      /* separate galaxies: each has its title. The Testaments come first, then the volumes that have the word most often, or else the longest. A title once shown keeps a small lead, so names do not come and go while the sky turns.
         The edge of a galaxy is where its stars are: each lies at a slant of its own */
      if (apart && G) { const N1 = SKY.map(s => w ? s < 2 ? sum(st.per.subarray(...SRC[s].books)) : st.per[s + 64] : s < 2 ? 0 : D.bookLen[s + 64]), top1 = Math.max(1, ...N1.filter((_, i) => SKY[i] > 1)); SKY.forEach((s, i) => { const j = s * 4, b = SRC[s].books[0], v0 = SRC[s].from, nv = SRC[s].to - v0, hot = s > 1 ? st.book === b || st.hover === b : st.src === s, xs = [], ys = []; S.project(G[j], G[j + 1], G[j + 2], P); if (P[2] <= 0) return; const mx = P[0], my = P[1];
        for (let k = 0; k < 48; k++) { const v = (v0 + Math.floor((k + .5) * nv / 48)) * 3; S.project(V[v], V[v + 1], V[v + 2], E); if (E[2] > 0) { xs.push(Math.abs(E[0] - mx)); ys.push(Math.abs(E[1] - my)); } } if (xs.length < 24) return; const at = A => A.sort((x, y) => x - y)[Math.floor(A.length * .93)], disc = { s, mx, my, hw: Math.max(5, at(xs)), hh: Math.max(5, at(ys)) }; discs.push(disc); if (!hot && (sm && w && !N1[i] || mx < free[0] - 10 || mx > free[2] + 10 || my < 0 || my > free[3] + 10)) return;
        push('s' + s, G[j], G[j + 1], G[j + 2], `${esc(s < 2 ? SRC[s].n : books[b].r)}${w && N1[i] ? `<small>${fmt(N1[i])}</small>` : ''}`, `bk ct go gal${TONE[Math.min(2, s)]}${sm || many1 ? ' lil' : ''}`, hot ? 1300 : s < 2 ? 1200 - s : w ? N1[i] === top1 ? 1150 : 1000 + 90 * N1[i] / top1 : 1000 + 60 * N1[i] / top1 + (pool.has('s' + s) ? 9 : 0) + Math.min(30, 200 * disc.hw / W), 0, { opens: s > 1 ? { b } : { s }, disc }); }); }
      /* a book page without a word: the book, and quietly the three that lie closest around it */
      const beside = new Set(book && !w && d < 130 ? books.map((_, b) => [Math.hypot(K[b * 4] - S.C.t[0], K[b * 4 + 1] - S.C.t[1], K[b * 4 + 2] - S.C.t[2]), b]).filter(x => x[1] !== st.book && x[0] < d * .7).sort((x, y) => x[0] - y[0]).slice(0, 3).map(x => x[1]) : []);
      if (d > 13 && !vv && st.pair < 0) for (let b = 0; b < books.length; b++) { if (!there0[srcB(b)] || apart && (volume(b) || (sm && SKY.length > 3 || many1) && far > 90 && b !== st.hover && b !== st.book)) continue;
        const n = w ? st.per[b] : 0, F = w?.fore.size && !st.burst ? foreIn(b).length : 0, hot = b === st.hover || book && b === st.book; if (!hot && (!bookIn(b) && far > 60 || (w ? !n && !F && far > 60 || book && !st.near.has(b) : book ? !beside.has(b) : far > 95 && !(volume(b) ? big : LEAD).has(b) && LG !== LANGS.grk))) continue;
        const an = w && st.anch[b], one = an && n === 1 && an.length === 1 ? an[0] : -1; let x = K[b * 4], y = K[b * 4 + 1], z = K[b * 4 + 2]; if (an) { x = y = z = 0; for (const v of an) { x += V[v * 3] / an.length; y += V[v * 3 + 1] / an.length; z += V[v * 3 + 2] / an.length; } }
        push('b' + b, x, y, z, one >= 0 ? esc(ref(one, true)) : `${esc(volume(b) ? books[b].r : books[b].n)}${w && n ? `<small>${fmt(n)}</small>` : ''}`, 'bk ct go' + toneB(b) + (sm && vols().length ? ' lil' : '') + (hot ? ' hot' : beside.has(b) ? ' dim' : ''), hot ? 990 : w ? 100 + Math.min(700, n + F * 9) : D.bookLen[b] / 10, -16, { opens: one >= 0 ? { v: one } : { b } }); }
      if (d < 46 && d > 1.9 && !R) { const A = S.layout.chap, L = []; for (let i = 0; i < D.nChap; i++) { if (!there0[D.srcOf[D.verseStart[i]]]) continue; const q = Math.hypot(A[i * 4] - S.C.t[0], A[i * 4 + 1] - S.C.t[1], A[i * 4 + 2] - S.C.t[2]); if (q < d * .85 + 2) L.push([q, i]); } L.sort((x, y) => x[0] - y[0]); for (const [q, i] of L.slice(0, 80)) { const [b, n] = chapName(i); if (d >= 13 && book && b !== st.book) continue; const as = d < 13 || named; push('c' + i, A[i * 4], A[i * 4 + 1] + A[i * 4 + 3] * (as ? .95 : .55), A[i * 4 + 2], as ? volume(b) ? esc(cut(namedPart(skyPart(D.verseStart[i]), chTitle(b, n - 1) || chSay(b, n - 1)), 30)) : `${books[b].r}\u00a0${n}` : esc(chNo(b, n - 1)) || '•', as ? 'ch' + toneB(b) : 'num', 60 - q / d * 10, as ? -14 : -8); } }
      if (d < 7.5 && !R) { const ci = nearChap(); for (let i = D.verseStart[ci]; i < D.verseStart[ci + 1]; i++) { if (hers(i) && (!pageOf(i) || i > D.verseStart[ci] && pageOf(i) === pageOf(i - 1))) continue; const q = Math.hypot(V[i * 3] - S.C.t[0], V[i * 3 + 1] - S.C.t[1], V[i * 3 + 2] - S.C.t[2]); if (q < d) push('v' + i, V[i * 3], V[i * 3 + 1], V[i * 3 + 2], hers(i) ? esc(whereIn(i, false, true)) : String(verseNo(i)), 'num', 40 - q, 15); } }
      if (R) star('e' + R.v, R.v, 'end', 2000, 30);
    }
    document.documentElement.classList.toggle('afar', apart); const used = [], keep = [], stop = [...tops, bar].filter(Boolean), clash = (x, y, a, b) => used.some(u => Math.abs(u[0] - x) < u[2] + a + 5 && Math.abs(u[1] - y) < u[3] + b + 2) || stop.some(r => x + a > r.left - 5 && x - a < r.right + 5 && y + b > r.top - 5 && y - b < r.bottom + 5);
    /* labels at the ends of lines stay outside the ring */
    let mid = null; const inRing = (x, y) => { if (!mid) return false; const [mx, my] = mid; return ((x - mx) / R.ex) ** 2 + ((y - my) / R.ey) ** 2 < .8; };
    if (R?.out.length) { const at = [V[R.v * 3], V[R.v * 3 + 1], V[R.v * 3 + 2]], m = S.project(...at, P) && ringMid(R, P[0], P[1]), [x, y, z] = at; mid = m;
      R.out.forEach((o, i) => { used.push([m[0] + o.x, m[1] + o.y, o.w / 2, o.h / 2]); keep.push({ ...o, key: `w${R.v}.${i}`, x, y, z, ring: R, at: [o.x, o.y], opens: o.lit || o.k >= 0 ? { k: o.k, lit: o.lit, at: R.v } : null }); }); }
    c.sort((a, b) => b.pr - a.pr); measure(c); const most = sm ? 26 : 90, few = w ? !st.burst && st.per.reduce((a, x) => a + !!x, 0) + (w.fore.size && !st.side ? 13 : 0) <= 24 : far <= 95 && st.view === 'home'; let bk = 0, seen = 0;
    for (const o of c) {
      if (seen > most) break; const s = SIZE.get(o.look), a = s.w / 2, b = s.h / 2; o.w = s.w; o.h = s.h; S.project(o.x, o.y, o.z, P); let x = P[0], y = P[1] + o.dy; const q = o.arc != null ? edge(o.arc, a) : null; if (q) { o.edge = o.arc; [x, y] = q; } else if (P[2] <= 0) continue;
      if (!q && !o.disc) { /* a label near the rim moves in as a whole; one whose star is hidden goes */
        if (x < free[0] - 12 || x > W + 12) continue; let lim = W - 8; if (bar && y + b > bar.top - 5 && y - b < bar.bottom + 5 && x < bar.left) lim = bar.left - 8; x = Math.max(free[0] + a, Math.min(lim - a, x)); if (y - b < 8 || y + b > free[3]) continue; }
      if (o.cls.startsWith('bk') && !o.cls.includes('hot') && far > 90 && !o.disc && bk >= (sm ? vols().length ? 5 : 9 : apart ? 15 : 22)) continue; if (sm && !apart && far > 90 && o.cls.includes(' ew lil') && ++herN > 3) continue;
      /* the names of a pair stand beside their line, not on it */
      if (o.pair) { const on = (X, Y) => { let n = 0; for (let k = 1; k < 100; k++) { S.arcAt(0, k / 100, E); if (Math.abs(E[0] - X) < a + 3 && Math.abs(E[1] - Y) < b + 2) n++; } return n; }, sides = [[0, -20], [0, 22], [a + 14, 0], [-a - 14, 0], [0, -34], [0, 36]], was = pool.get(o.key)?.o?.turn || 0; let best = 1e9; for (const i of [was, 0, 1, 2, 3, 4, 5]) { const X = P[0] + sides[i][0], Y = P[1] + sides[i][1]; if (X - a < free[0] || X + a > W - 8 || Y - b < 8 || Y + b > free[3] || clash(X, Y, a, b)) continue; const n = on(X, Y); if (n < best) { best = n; o.turn = i; x = X; y = Y; o.dy = sides[i][1]; } if (!n) break; } }
      /* the title of a galaxy stands below its disc, or above or beside it, wherever there is room: never over the heart of a galaxy, and never where the reader would take it for the title of a neighbour. What finds no room goes without: its galaxy still opens, and tells its name under the pointer */
      if (o.disc) { const { s: own1, mx, my, hw, hh } = o.disc, must = o.pr >= 1100, lie = (X, Y, q) => Math.hypot((X - q.mx) / q.hw, (Y - q.my) / q.hh), over1 = (X, Y, q) => Math.hypot(Math.max(0, Math.abs(X - q.mx) - a) / q.hw, Math.max(0, Math.abs(Y - q.my) - b) / q.hh);
        const spots = [[mx, my + hh + b + 3], [mx, my - hh - b - 3], [mx + a * .35, my + hh + b + 3], [mx - a * .35, my + hh + b + 3], [mx + a * .35, my - hh - b - 3], [mx - a * .35, my - hh - b - 3], [mx + a * .7, my + hh + b + 3], [mx - a * .7, my + hh + b + 3], [mx + a * .7, my - hh - b - 3], [mx - a * .7, my - hh - b - 3], [mx + hw + a + 4, my], [mx - hw - a - 4, my], [mx + hw * .72 + a, my + hh * .72 + b], [mx - hw * .72 - a, my + hh * .72 + b], [mx + hw * .72 + a, my - hh * .72 - b], [mx - hw * .72 - a, my - hh * .72 - b]], was = pool.get(o.key)?.o?.turn ?? -1;
        const fit1 = (i, near) => { const X = between(spots[i][0], free[0] + a, free[2] - a), Y = spots[i][1], d0 = lie(X, Y, o.disc); return Math.abs(X - spots[i][0]) > a * 1.2 || Y - b < free[1] - 8 || Y + b > free[3] || over1(X, Y, o.disc) < .72 || discs.some(q => q.s !== own1 && (near < 2 && lie(X, Y, q) < Math.min(.96, d0) || over1(X, Y, q) < (near === 2 ? q.s < 2 ? .5 : 0 : q.s < 2 && own1 > 1 ? near ? .86 : 1 : near ? .62 : .9))) || clash(X, Y, a, b) ? null : [X, Y]; };
        let ok = null; if (must || gals < most1) for (const [near, i0, i1] of [[0, 0, 12], [1, 0, 12], [0, 12, 16], [1, 12, 16], ...(must ? [[2, 0, 16]] : [])]) { if (was >= i0 && was < i1 && (ok = fit1(was, near))) break; for (let i = i0; i < i1 && !ok; i++) if (ok = fit1(i, near)) o.turn = i; if (ok) break; }
        if (ok && o.turn == null) o.turn = was;
        if (!ok) continue; gals++; [x, y] = ok; o.dy = y - P[1]; }
      /* where a word is in few books, each of them gets its name: above its star, or else below or beside it */
      if (!q && !o.disc && few && o.cls.startsWith('bk')) { const sides = [[0, o.dy], [0, 18], [a + 12, 0], [-a - 12, 0]], was = pool.get(o.key)?.o?.turn || 0, free1 = i => { const X = P[0] + sides[i][0], Y = P[1] + sides[i][1]; return !(X - a < free[0] || X + a > W - 8 || Y - b < 8 || Y + b > free[3]) && !clash(X, Y, a, b); }, i = clash(x, y, a, b) || was ? [was, 0, 1, 2, 3].find(free1) : 0; if (i) { o.turn = i; x = P[0] + sides[i][0]; y = P[1] + sides[i][1]; o.dy = sides[i][1]; } }
      if (clash(x, y, a, b) || q && inRing(x, y)) { if (!q) continue; let ok = 0; for (let k = 1; k < 4 && !ok; k++) { const p = edge(o.edge, a, k); if (p && !clash(p[0], p[1], a, b) && !inRing(p[0], p[1])) { ok = k; [x, y] = p; } } if (!ok) continue; o.back = ok; }
      o.dx = q ? 0 : x - P[0]; if (o.cls.startsWith('bk')) bk++; seen++; used.push([x, y, a, b]); keep.push(o);
    }
    const live = new Set(); for (const o of keep) { live.add(o.key); let e = pool.get(o.key); if (!e) { const el = document.createElement('div'); layer.append(el); e = { el, html: '', cls: '', px: 0 }; el.entry = e; pool.set(o.key, e); requestAnimationFrame(() => { if (!e.dead) el.classList.add('v'); }); } if (e.html !== o.html) { e.el.innerHTML = o.html; e.html = o.html; } if (e.cls !== o.cls) { const v = e.el.classList.contains('v'); e.el.className = 'lb ' + o.cls + (v ? ' v' : ''); e.cls = o.cls; } if (o.word && e.lang !== o.lang) e.el.lang = e.lang = o.lang; if (e.px !== (o.px || 0)) { e.px = o.px || 0; e.el.style.fontSize = e.px ? e.px.toFixed(2) + 'px' : ''; } e.o = o; e.w = o.w; e.h = o.h; if (e.dead) { e.dead = 0; e.el.style.pointerEvents = ''; e.el.classList.add('v'); } }
    for (const [k, e] of pool) if (!live.has(k)) { if (!e.dead) { e.dead = performance.now(); e.el.classList.remove('v'); e.el.style.pointerEvents = 'none'; } else if (performance.now() - e.dead > 350) { e.el.remove(); pool.delete(k); } }
  }
  const nearChap = () => { const A = S.layout.chap; let b = 0, m = 1e9; for (let i = 0; i < D.nChap; i++) { if (!srcOn[D.srcOf[D.verseStart[i]]]) continue; const q = (A[i * 4] - S.C.t[0]) ** 2 + (A[i * 4 + 1] - S.C.t[1]) ** 2 + (A[i * 4 + 2] - S.C.t[2]) ** 2; if (q < m) { m = q; b = i; } } return b; };
  const inView = c => { const A = S.layout.chap; return Math.hypot(A[c * 4] - S.C.t[0], A[c * 4 + 1] - S.C.t[1], A[c * 4 + 2] - S.C.t[2]) < S.C.d * .55 + A[c * 4 + 3]; };
  /* near enough that one chapter fills the view; on a phone the camera stands further back for the same sight */
  const atChapter = c => S.C.d < Math.min(45, Math.max(13, S.layout.chap[c * 4 + 3] * 4.9 * lens()));
  const focusVerse = () => { let b = -1, m = 1e9; for (let i = 0; i < D.n; i++) { const q = (S.live[i * 3] - S.C.t[0]) ** 2 + (S.live[i * 3 + 1] - S.C.t[1]) ** 2 + (S.live[i * 3 + 2] - S.C.t[2]) ** 2; if (q < m) { m = q; b = i; } } return m < .09 ? b : -1; };
  let said = ''; function hint() {
    const d = S.C.d, v = st.verse, words = v >= 0 && within(v) && (hers(v) ? english() && textOf(v) : TXT[v]), near = st.links.length && !st.burst; let l = d > 60 ? 'Drag to turn. Scroll to dive in.' : d > 13 ? 'Each cluster is a chapter' : `Each star is a ${unit(chapName(nearChap())[0])}`;
    if (d <= 2.6 && v >= 0) l = words ? near && !st.w?.cnt.has(v) ? 'Choose a word, or a verse at the edge to follow its line' : 'Choose any word to see everywhere it appears' : near ? 'Choose a verse at the edge to follow its line' : `Scroll out to see the ${hers(v) ? 'paragraphs' : 'verses'} around it`; if (l !== said) $('hint').textContent = said = l; }
  S.on('frame', ({ now }) => {
    if (st.settling && !S.flying) { st.settling = false; st.rest = S.C.d; } hover(); if (now - tick > 110) { tick = now; plan(); hint(); } let mid = null;
    for (const [, e] of pool) { const o = e.o; if (!o) continue; let x, y, on = true; if (o.ring) { if (!mid || mid.R !== o.ring) { S.project(o.x, o.y, o.z, P); mid = { R: o.ring, on: P[2] > 0, at: ringMid(o.ring, P[0], P[1]) }; } on = mid.on; x = mid.at[0] + o.at[0]; y = mid.at[1] + o.at[1]; } else { S.project(o.x, o.y, o.z, P); on = P[2] > 0; x = P[0] + (o.dx || 0); y = P[1] + o.dy; if (o.edge != null) { const q = edge(o.edge, o.w / 2, o.back); if (q) { [x, y] = q; on = true; } } }
      e.x = on ? x : -999; e.y = y; const s = on ? `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) translate(-50%,-50%)` : 'translate(-999px,0)'; if (e.tr !== s) e.el.style.transform = e.tr = s; }
    if (S.ringFade) { if (mid?.on) S.ringFade(mid.at[0], mid.at[1], ...mid.R.band); else S.ringFade(null); } }); // lines sink where words stand on them
  /* a change of shape is watched from outside, then the view returns to where it was. A place chosen meanwhile, or a move by hand, is left alone: the engine arrives there by itself */
  S.on('shape', () => { if (st.view === 'word' && st.pair < 0) threads(.4); const back = st.homeward === place() && !fingers.size; st.homeward = null; if (!back) return;
    if (st.view === 'word' && st.pair >= 0) S.fitPoints(duo()); else if (st.view === 'source') S.flySource(st.src); else if (st.view === 'book') { if (st.at >= 0) S.flyChapter(st.at); else S.flyBook(st.book); } else if (st.view === 'verse' && !st.burst) S.flyVerse(st.verse, undefined, 1.35); });
  // ---------- the panel of books
  const LONG = 12, say = (m, still) => { const e = $('shelf').querySelector('.say'); if (e) { e.textContent = m || ''; e.classList.toggle('vh', !!still); } }, size = n => n < 1e6 ? `${Math.max(1, Math.round(n / 1e3))} KB` : `${(n / 1e6).toFixed(1).replace(/\.0$/, '')} MB`;
  const facts = s => { const [a, z] = SRC[s].books; return s < 2 ? `${z - a} books, ${fmt(SRC[s].to - SRC[s].from)} verses` : `${cap1(edition(SRC[s].vol, true).slice(4))}, ${many(D.bookLen[a], 'paragraph')}`; };
  const rowHTML = s => `<div class="src${TONE[Math.min(2, s)]}" data-row="${s}"><button type="button" role="switch" data-src="${s}"><i class="dot${TONE[Math.min(2, s)]}"></i><span><b>${esc(SRC[s].n)}</b><small></small></span><i class="sw"></i></button></div>`;
  const aboutTexts = () => `<details><summary>About these texts</summary><p>The Bible is the Berean Standard Bible, public domain.</p>${VOLS.length ? `<p>Ellen G. White (1827 to 1915) wrote the other books. Gold and blue are the Bible, rose is Ellen White.</p><p>The verses she quotes are part of her books and are counted with her words. They follow older translations, so the wording can differ from the verses shown here.</p>
    ${GROUPS.map(g => `${g.id ? `<h4>${esc(g.n)}</h4>` : ''}<ul>${g.members.map(s => { const V = SRC[s].vol; return `<li>${V.src ? `<a href="${esc(V.src)}" target="_blank" rel="noopener">${esc(V.t)}</a>` : esc(V.t)}, ${again(V) ? `first published ${V.y}, text of ${esc(edition(V))}` : esc(printing(V).join(''))}</li>`; }).join('')}</ul>`).join('')}
    <p>Her text is free of copyright in the United States. This page is not made by or tied to the Ellen G. White Estate or the Seventh-day Adventist Church.</p>` : ''}</details>`;
  /* A disclosure opens the titles. The neighbouring checkbox always controls the whole group, even when it is closed. */
  const closed = new Set(VOLS.length > LONG ? GROUPS.map(g => g.id) : []);
  function shelfGroup({ id, n, members }, i) {
    const open = !closed.has(id);
    return `<section class="collection" data-group="${i}"><header><h3><button type="button" data-fold="${i}" aria-expanded="${open}" aria-controls="group-${i}">${chevron}<span>${esc(n)}</span><small></small></button></h3><button type="button" role="checkbox" data-many="${i}" aria-label="All books in ${esc(n)}"><i></i></button></header>
      <div id="group-${i}" class="card"${open ? '' : ' hidden'}>${members.map(rowHTML).join('')}</div></section>`;
  }
  function buildShelf() {
    const all = sum(VOLS.map(s => SRC[s].vol.bytes || 0)) + (LIB?.words?.bytes || 0), shelf = $('shelf');
    shelf.innerHTML = `<header><h2>Books</h2><small class="small" data-loading></small><button type="button" class="done" data-done>Done</button></header>
      <div class="quick" role="group" aria-label="Quick choices"><button type="button" data-quick="bible">Only the Bible</button>${VOLS.length ? `<button type="button" data-quick="all">Everything${all > 5e6 ? `<small>${size(all)}</small>` : ''}</button>` : ''}</div>
      <p class="say" role="status"></p><div class="fault" role="status" hidden><p></p><button type="button" data-again></button></div>
      ${VOLS.length ? '<input class="find" type="search" placeholder="Find a book" aria-label="Find a book" autocomplete="off" spellcheck="false">' : ''}
      <div class="list"><section><div class="gh"><h3>Bible</h3></div><div class="card">${[0, 1].map(rowHTML).join('')}</div></section>
      ${VOLS.length ? `<div class="author"><div class="gh"><h3>Ellen G. White</h3><small data-only hidden>English only</small></div>${GROUPS.map(shelfGroup).join('')}</div>` : ''}
      <p class="none" hidden>No book by that name.</p>${all ? `<p class="small" style="padding:12px 10px 0">Each book loads when you first turn it on. Together they take ${size(all)}.</p>` : ''}${aboutTexts()}</div><div class="list browse mix"></div>`;
    shelf.querySelector('.find')?.addEventListener('input', filterShelf);
  }
  /* Search opens just the groups that match. Clearing it restores the reader’s own folds. Never switch invisible books from a filtered list. */
  function filterShelf() {
    const shelf = $('shelf'), flat = t => t.normalize('NFD').toLowerCase().replace(/[^a-z0-9 ]/g, ''), terms = flat(shelf.querySelector('.find').value).split(' ').filter(Boolean);
    /* A sign also reads in reverse (1T). A single digit identifies a volume. Two or more can also be part of an edition year. */
    const sign = terms.join('').replace(/^(\d+)([a-z]+)$/, '$2$1'), exact = SRC.find(o => o.id === sign);
    let any = false;
    for (const x of shelf.querySelectorAll('.src')) {
      const s = +x.dataset.row, o = SRC[s], t = flat(`${o.n} ${o.id} ${o.vol?.y || 'bible'} ${groupOf(s)?.n || ''}`);
      x.hidden = exact ? o !== exact : !terms.every(w => /^\d$/.test(w) ? t.split(' ').includes(w) : t.includes(w)); if (!x.hidden) any = true;
    }
    for (const el of shelf.querySelectorAll('section')) {
      el.hidden = !el.querySelector('.src:not([hidden])');
      if (!el.classList.contains('collection')) continue;
      const group = GROUPS[el.dataset.group], b = el.querySelector('[data-fold]'), open = terms.length > 0 || !closed.has(group.id);
      b.setAttribute('aria-expanded', open); el.querySelector('.card').hidden = !open;
      el.querySelector('[data-many]').hidden = !!el.querySelector('.src[hidden]');
    }
    const author = shelf.querySelector('.author'); author.hidden = !author.querySelector('section:not([hidden])');
    shelf.querySelector('.none').hidden = any; shelf.querySelector('.list').scrollTop = 0;
  }
  /* one row: on or off, how much of the text has come, or that it did not come */
  function paintRow(s, waitToo = true) {
    if (waitToo) paintWait(); if ($('shelf').hidden || $('shelf').classList.contains('browsing')) return; const el = $('shelf').querySelector(`[data-row="${s}"]`), p = busy.get(s), wrong = bad.has(s) && !srcOn[s], wait = p !== undefined && srcOn[s] === 1; if (!el) return;
    const b = el.firstChild, t = wrong ? 'Could not be loaded' : wait ? p < 1 ? `Loading, ${Math.round(p * 100)}%` : 'Counting the words' : facts(s), sm = b.querySelector('small'); b.setAttribute('aria-checked', srcOn[s] === 1); if (sm.textContent !== t) sm.textContent = t; el.classList.toggle('bad', wrong); if (wait) b.setAttribute('aria-busy', 'true'); else b.removeAttribute('aria-busy');
    let r = el.querySelector('.run'); if (wait) { if (!r) { r = document.createElement('div'); r.className = 'run'; r.innerHTML = '<i></i>'; el.append(r); } r.firstChild.style.width = Math.max(4, p * 100) + '%'; } else r?.remove();
  }
  function browseBooks() {
    const el = $('shelf').querySelector('.browse'), w = english() && st.w, V = vols(), active = el.contains(document.activeElement) && document.activeElement.dataset.book;
    /* A downloaded volume can still be waiting for the next count of this word. */
    const counted = w && new Set(w.bySource.map(o => o.s)), records = V.map(s => [s + 64, !w ? D.bookLen[s + 64] : counted.has(s) ? st.per[s + 64] : null]);
    el.innerHTML = `<p class="small">${w ? `Uses of ${esc(short(w))}` : 'Paragraphs'} in ${many(V.length, 'book')} by Ellen G. White</p>${volumeRows(records)}`;
    if (active) (el.querySelector(`[data-book="${active}"]`) || $('shelf').querySelector('.done')).focus({ preventScroll: true });
  }
  function paintShelf() {
    paintWait(); if ($('shelf').classList.contains('browsing')) { browseBooks(); return; }
    SRC.forEach((_, s) => paintRow(s, false));
    { const e = $('shelf').querySelector('.fault'), k = faultOf(), t = bad.size ? faultSay() : '', b = e.querySelector('button'); e.hidden = !t; if (t && e.firstChild.textContent !== t) e.firstChild.textContent = t; b.hidden = k === 'local'; b.textContent = k === 'old' ? 'Reload' : 'Try again'; }
    for (const b of $('shelf').querySelectorAll('[data-quick]')) b.setAttribute('aria-pressed', b.dataset.quick === 'bible' ? bibleOnly() : ON.length === SRC.length);
    for (const e of $('shelf').querySelectorAll('[data-only]')) e.hidden = english();
    for (const b of $('shelf').querySelectorAll('[data-many]')) {
      const L = GROUPS[b.dataset.many].members, n = L.filter(s => srcOn[s]).length;
      b.setAttribute('aria-checked', !n ? 'false' : n === L.length ? 'true' : 'mixed');
      b.parentNode.querySelector('small').textContent = `${n} of ${L.length}`;
    }
  }
  /* the panel of books takes the place of the search panel, so nothing in the sky is covered while the galaxies come and go */
  let opener = null;
  function openShelf(part) {
    const e = $('shelf'); if (!e.hidden) { const same = e.classList.contains('browsing') === (part === 'volumes'); closeShelf(true); if (same) return; }
    if (!e.firstChild) buildShelf(); e.classList.toggle('browsing', part === 'volumes'); const find = e.querySelector('.find'); if (find?.value) { find.value = ''; filterShelf(); }
    opener = document.activeElement === $('show-vols') ? 'strip' : document.activeElement?.dataset?.shelf || null; untip(); say(''); e.hidden = false; $('books').setAttribute('aria-expanded', 'true'); paintShelf(); e.scrollTop = 0;
    if (part === 'about') { e.querySelector('details').open = true; e.querySelector('details').scrollIntoView({ block: 'start' }); } else e.querySelector(part === 'volumes' ? '.browse' : '.list').scrollTop = 0; e.focus({ preventScroll: true }); if (small.matches) inset();
  }
  function closeShelf(back) { const e = $('shelf'); if (e.hidden) return; const had = e.contains(document.activeElement); e.hidden = true; $('books').setAttribute('aria-expanded', 'false'); if (back || had) (opener === 'strip' ? $('show-vols') : (opener && $('body').querySelector(`[data-shelf=${opener}]`)) || $('books')).focus({ preventScroll: true }); if (small.matches) inset(); }
  if (VOLS.length) new ResizeObserver(() => { if (!$('shelf').hidden && small.matches) inset(); }).observe($('shelf'));
  $('books').addEventListener('click', () => openShelf());
  $('show-vols').addEventListener('click', () => openShelf('volumes'));
  $('shelf').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const d = b.dataset; if ('done' in d) { closeShelf(true); return; } say('');
    if (d.book) { closeShelf(); goBook(+d.book); }
    else if (d.src) { const s = +d.src; if (srcOn[s] && ON.length === 1) say('One book must stay on.'); else setOn(srcOn[s] ? ON.filter(x => x !== s) : [...ON, s]); }
    else if ('again' in d) { if (faultOf() === 'old') { location.reload(); return; } const F = [...bad.keys()]; setOn([...ON, ...F], wish ? { save: false, link: true } : {}); $('shelf').querySelector(`[data-src="${F[0]}"]`)?.focus({ preventScroll: true }); } else if (d.quick) setOn(d.quick === 'bible' ? [0, 1] : ALL);
    else if (d.fold) { const card = $(b.getAttribute('aria-controls')), g = GROUPS[d.fold]; card.hidden = !card.hidden; b.setAttribute('aria-expanded', !card.hidden); if (!$('shelf').querySelector('.find').value) { if (card.hidden) closed.add(g.id); else closed.delete(g.id); } }
    else if (d.many) { const L = GROUPS[d.many].members, rest = L.every(s => srcOn[s]) ? ON.filter(s => !L.includes(s)) : [...ON, ...L]; if (rest.length) setOn(rest); else say('One book must stay on.'); } });
  /* up and down lead from switch to switch */
  $('shelf').addEventListener('keydown', e => { const s = { ArrowDown: 1, ArrowUp: -1 }[e.key], a = document.activeElement, L = [...$('shelf').querySelectorAll('[role=switch],[data-fold],[data-many]')].filter(x => x.offsetParent), i = L.indexOf(a); if (!s || i < 0 && a !== $('shelf') && !a.matches('.find')) return; e.preventDefault(); L[between(i + s, 0, L.length - 1)]?.focus(); });
  /* a press outside puts it away. The sky may still be turned: only a tap on it closes the panel */
  addEventListener('pointerdown', e => { if ($('shelf').hidden || [$('shelf'), $('books'), $('show-vols'), $('sky'), layer, $('zoom')].some(x => x.contains(e.target))) return; closeShelf(); }, true);
  $('shelf').addEventListener('focusout', e => { const to = e.relatedTarget; if (to && ![$('shelf'), $('books'), $('show-vols'), $('sky'), $('zoom')].some(x => x.contains(to))) closeShelf(); });
  const ready = L => L === LANGS.en || has(L);
  /* a word from a link. While texts are still on their way, or have failed and may be tried again, it may be a word of theirs, and waits for them */
  function goFind(f) { if (!f) return; const k = seek(f, IX); const W = k == null ? null : word(k); if (W?.total) { if (st.w?.k !== k || st.view !== 'word') goWord(k); } else if (english() && ON.some(s => !inHand(s))) { wish = { find: f }; if (!busy.size) return; if ($('body').querySelector('[data-wait]')) paintWait(); else { const L = ON.filter(s => busy.has(s)); toast(`Loading ${L.length === 1 ? SRC[L[0]].n : many(L.length, 'book')}, then “${cut(f, 60)}”.`); } } else if (W && !W.phrase && english()) goWord(k); else missing(f, k); }
  const goPlace = p => { forget(false); if (p.v != null) goVerse(p.v); else goBook(p.b, false, false, { at: p.c }); if (p.miss) toast(p.miss); if (!inHand(srcP(p))) wish = { place: p }; };
  addEventListener('hashchange', () => {
    const a = address(), L = LANGS[a.lang || (a.find ? 'en' : LG.code)], to = a.src || (a.find && !a.place ? [0, 1] : null);
    wish = null; fixed = a.shape; if (a.shape) chooseShape(a.shape, true);
    if (a.src && !a.find && !a.place) { goHome(true); S.home(); }
    if (to || a.place) setOn([...(to || ON), ...(a.place ? [srcP(a.place)] : [])], { save: false, link: true });
    if (L !== LG && ready(L)) setLang(L.code, a.find ? { find: a.find } : null).then(() => { if (LG !== L) return; if (a.place) goPlace(a.place); else if (a.find && !st.w) goFind(a.find); });
    else if (a.place) goPlace(a.place); else if (a.find) goFind(a.find);
  });
  // ---------- start
  { const g = $('lang'); if (g) { g.querySelectorAll('[data-lang]').forEach(b => { b.disabled = !ready(LANGS[b.dataset.lang]); }); if (!has(LANGS.heb) && !has(LANGS.grk)) g.style.display = 'none'; } }
  const L0 = LANGS[A0.lang || (A0.find ? 'en' : memory('galaxy-lang'))]; if (L0 && L0 !== LANGS.en && has(L0)) await setLang(L0.code);
  new ResizeObserver(() => { $('zoom').style.setProperty('--sheet', $('side').offsetHeight + 'px'); if (!small.matches) inset(); }).observe($('side')); // the panel is narrower in narrow windows
  // the panel grows and shrinks softly when its content changes; the sheet of a phone keeps its height
  { const side = $('side'), still = matchMedia('(prefers-reduced-motion:reduce)'); let was = side.offsetHeight, run = null; addEventListener('resize', () => { was = side.offsetHeight; });
    new MutationObserver(() => { const from = run ? side.offsetHeight : was; run?.cancel(); run = null; const h = was = side.offsetHeight; if (Math.abs(h - from) < 2 || small.matches || still.matches) return;
      run = side.animate([{ height: from + 'px' }, { height: h + 'px' }], { duration: 320, easing: 'cubic-bezier(.32,.72,0,1)' }); run.onfinish = () => { run = null; }; }).observe(side, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] }); }
  emph(null); show('home'); inset(); for (const m of [small, lying]) m.addEventListener('change', () => { SIZE.clear(); ring = null; inset(); }); addEventListener('resize', () => { inset(); trim(); if (vols().length) bars(); }); paintTop(); ON.forEach(bring); if (vols().length) repaint(0); if (A0.place) goPlace(A0.place); else if (A0.find) goFind(A0.find); started = true;
  setTimeout(() => { $('load').classList.add('gone'); setTimeout(() => $('load').remove(), 900); }, 250);
  window.__galaxy = { S, st, D, J, X, EN, get IX() { return IX; }, get TXT() { return TXT; }, get lang() { return LG.code; }, setLang, get on() { return ON; }, setOn, busy, SRC, LIB, goSource, openShelf, get size() { return SIZE; }, word: k => word(k), goWord, goBook, goVerse, burst, tongue, edition, ref: v => ref(v).replace(/\u00a0/g, ' '), get ring() { return ring; } };
})();
