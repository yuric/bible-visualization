/* Checks src/words.js against the text itself.
     node tests/english.mjs [SOURCE_DIR DATA_DIR]
   Every expected number is counted here from the text, by simpler and slower means than the index uses.
   One line per failed check, then a summary; the exit code is 1 when a check failed. */
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), [, , SOURCE = path.join(root, 'src'), DATA = path.join(root, 'data')] = process.argv;

// ---------- checks
let done = 0, failed = 0;
const show = x => JSON.stringify(x) ?? String(x);
const ok = (name, good, detail = '') => { done++; if (!good) { failed++; console.log(`FAILED  ${name}${detail ? `: ${detail}` : ''}`); } };
const same = (name, got, want) => ok(name, show(got) === show(want), `got ${show(got)}, expected ${show(want)}`);
const flat = s => s?.replace(/\u00a0/g, ' '), message = q => flat(IX.suggest(q).msg); // without the no-break spaces, which are checked on their own
const fmt = n => String(n).replace(/\B(?=(\d{3})+$)/g, ',');

// ---------- the data, laid out as the page does it
const gunzip = f => zlib.gunzipSync(fs.readFileSync(path.join(DATA, f)));
const TEXT = gunzip('text.gz').toString().split('\n'), INFO = JSON.parse(fs.readFileSync(path.join(DATA, 'data.json')));
const WORDS = JSON.parse(gunzip('words.gz')), ORIG = gunzip('orig.gz'), BOOKS = INFO.books, N = TEXT.length;

const D = { n: N, ot: INFO.otVerses, books: BOOKS, bookLen: BOOKS.map(b => b.c.reduce((a, x) => a + x, 0)), bookOf: new Uint8Array(N), chapStart: [], verseStart: [] };
const REF = [], AT = new Map(); // verse number -> "John 3:16", and back
BOOKS.forEach((b, i) => {
  D.chapStart.push(D.verseStart.length);
  b.c.forEach((verses, c) => {
    D.verseStart.push(REF.length);
    for (let v = 1; v <= verses; v++) { D.bookOf[REF.length] = i; AT.set(`${b.r} ${c + 1}:${v}`, REF.length); REF.push(`${b.r} ${c + 1}:${v}`); }
  });
});
D.ref = v => REF[v];

const x = new Uint8Array(gunzip('xref.gz')).buffer, nLinks = new DataView(x).getUint32(0, true), from = 4 + (N + 1) * 4;
const X = { off: new Uint32Array(x.slice(4, from)), to: new Uint16Array(x.slice(from, from + nLinks * 2)), votes: new Uint16Array(x.slice(from + nLinks * 2, from + nLinks * 4)) };
X.w = Uint8Array.from(X.votes, v => Math.min(255, Math.round(Math.log2(v + 1) * 25)));
const LINKS = []; for (let a = 0; a < N; a++) for (let q = X.off[a]; q < X.off[a + 1]; q++) LINKS.push([a, X.to[q]]);

const createIndex = new Function(fs.readFileSync(path.join(SOURCE, 'words.js'), 'utf8') + ';return createIndex')();
const make = () => createIndex(D, TEXT, X, WORDS, ORIG, INFO.foretold);
// TIMED=1 also checks speed: only on a computer that is doing nothing else
const timed = f => { const t = performance.now(); f(); return performance.now() - t; };
const buildTime = Math.min(...[1, 2, 3].map(() => timed(make))), IX = make();

// ---------- an independent count of every word, following the data format literally
const forms = new Map(); WORDS.fam.forEach((f, i) => f.f.forEach(s => forms.set(s, i)));
const lookup = raw => { const s = raw.toLowerCase() === 'it’s' ? raw : raw.replace(/’s$/, ''); return [s, s.toLowerCase(), s[0].toUpperCase() + s.slice(1).toLowerCase()].map(t => forms.get(t)).find(k => k !== undefined) ?? -1; };
const single = new Map(); for (let i = 0; i < WORDS.over.length; i += 3) single.set(`${WORDS.over[i]} ${WORDS.over[i + 1]}`, WORDS.over[i + 2]);
const FOUND = WORDS.fam.map(() => new Map()); // family -> verse -> times
const loose = new Set(); // uncounted words
TEXT.forEach((t, v) => {
  let i = 0;
  for (const [whole] of t.matchAll(/[A-Za-z]+(?:[’-][A-Za-z]+)*/g))
    for (const raw of whole.includes('-') && lookup(whole) < 0 ? whole.split('-') : [whole]) {
      const k = single.get(`${v} ${i++}`) ?? lookup(raw);
      if (k < 0) loose.add(raw.toLowerCase()); else FOUND[k].set(v, (FOUND[k].get(v) || 0) + 1);
    }
});
const sum = L => [...L].reduce((a, n) => a + n, 0), totalOf = k => sum(FOUND[k].values());
const plainHead = h => h.replace(/ \(.*/, ''), spellings = f => [plainHead(f.h), ...f.f, ...(f.fo || [])].map(s => s.toLowerCase());
const head = h => WORDS.fam.findIndex(f => f.h === h), senses = s => WORDS.fam.map((f, k) => k).filter(k => spellings(WORDS.fam[k]).includes(s)).sort((a, b) => totalOf(b) - totalOf(a));

/* a phrase: cut the verse at the ends of sentences and quotations, drop all other signs, and compare word by word */
const cut = s => s.toLowerCase().replace(/(\d),(?=\d)/g, '$1').replace(/-/g, ' ').replace(/[^a-z0-9’]+/g, ' ').trim().split(' ');
const pieces = TEXT.map(t => t.split(/[.!?…”]|[,;:]’/).map(s => cut(s).map(w => w.replace(/^’+|’+$/g, ''))));
const countPhrase = q => { const want = cut(q).map(w => w.replace(/’+$/, '')); let n = 0, verses = 0;
  for (const P of pieces) { let c = 0; for (const words of P) for (let i = 0; i + want.length <= words.length; i++) if (want.every((w, j) => words[i + j] === w || j === want.length - 1 && words[i + j] === w + '’s')) c++; n += c; verses += c > 0; }
  return [n, verses]; };

// ---------- 1. the index
same('counted words', IX.count, sum(FOUND.map(m => sum(m.values())))); same('original words listed', ORIG.length, IX.count);
WORDS.fam.forEach((f, k) => { if (IX.total[k] !== totalOf(k) || IX.df[k] !== FOUND[k].size) ok(`count of “${f.h}”`, false, `index ${IX.total[k]} in ${IX.df[k]} verses, text ${totalOf(k)} in ${FOUND[k].size}`); }); ok('all totals', true);
const bare = (rx, skip = 0) => sum(TEXT.map(t => (t.match(rx) || []).length)) - skip;
same('Jesus, from the text alone', IX.total[head('Jesus')], bare(/(?<![A-Za-z-])Jesus(?![A-Za-z-])/gi, 1)); // one is Jesus called Justus
same('mercy, from the text alone', IX.total[head('mercy')], bare(/\bmerc(?:y|ies)\b/gi));
for (const [ref, family, spelling] of [
  ['Matthew 14:26', 'it’s', 'It’s'], ['Acts 17:29', 'being (creature)', 'Being'], ['2 Kings 24:18', 'one', 'one']
]) {
  const v = AT.get(ref);
  ok(`${ref} maps ${spelling} to ${family}`, IX.word(head(family)).spans(v).some(([a, b]) => TEXT[v].slice(a, b) === spelling));
}
for (const q of ["it's", 'it’s']) same(`${q} is a contraction`, IX.look(q), head('it’s'));
for (const s of ['the', 'and', 'not', 'whether']) {
  const k = head(s), rx = new RegExp(`\\b${s}\\b`, 'gi');
  same(`${s}: every occurrence in the Bible`, IX.total[k], bare(rx));
  same(`${s}: every verse in the Bible`, IX.df[k], TEXT.filter(t => t.toLowerCase().search(rx) >= 0).length);
}
for (const [ref, h, want] of [
  ['Genesis 13:9', 'will (auxiliary)', ['will', 'will']],
  ['Matthew 6:10', 'will (purpose)', ['will']],
  ['Hebrews 9:16', 'will (testament)', ['will']],
]) {
  const v = AT.get(ref), k = head(h);
  same(`${ref}: the text marks ${h}`, k < 0 ? [] : IX.word(k).spans(v).map(([a, b]) => TEXT[v].slice(a, b)), want);
  for (const other of ['will (auxiliary)', 'will (purpose)', 'will (testament)']) {
    if (other !== h) same(`${ref}: no use of ${other}`, FOUND[head(other)]?.get(v) || 0, 0);
  }
}

// ---------- 2. search
const suggest = q => IX.suggest(q).out.map(o => o.type === 'word' ? `${WORDS.fam[o.k].h} ${o.n}` : o.type === 'phrase' ? `“${o.q}” ${o.n}` : o.type === 'verse' ? REF[o.v] : o.type === 'chap' ? `${BOOKS[o.b].r} ${o.c}` : BOOKS[o.b].n);
const first = q => suggest(q)[0], word = h => `${h} ${totalOf(head(h))}`;

for (const [typed, clean] of [['"son of man"', 'son of man'], ['“son of man”', 'son of man'], ['‘son of man’', 'son of man'], ["'son of man'", 'son of man'], ['(son) [of] man 😀', 'son of man'], ['"love your neighbor"', 'love your neighbor'], ['in the beginning', 'in the beginning'], ['love, joy', 'love joy'],
  ['the God of Abraham, Isaac', 'the God of Abraham Isaac'], ["God's love", 'God’s love'], ["sons' wives", 'sons’ wives'], ['thus says the lord', 'thus says the lord'], ['holy  spirit!', 'holy spirit'], ['burnt-offering', 'burnt-offering'], ['burnt offering', 'burnt offering'], ['double edged sword', 'double edged sword'], ['God breathed', 'God breathed'], ['seed bearing', 'seed bearing'], ['7000', '7000'], ['7,000', '7,000'], ['144000', '144000'], ['God said', 'God said'], ['the LORD said', 'the LORD said'], ['truly I tell you', 'truly I tell you'], ['seed-bearing', 'seed-bearing'], ['144,000', '144,000'], ['666', '666'], ['1,260 days', '1,260 days']]) {
  const [n, verses] = countPhrase(clean), w = IX.phrase(typed); ok(`the text has “${clean}”`, n > 0); ok(`${typed} is offered`, suggest(typed).includes(`“${clean}” ${n}`), show(suggest(typed)));
  same(`${typed} as a phrase`, w && [w.head, w.total, w.verses], [clean, n, verses]); same(`${typed} opens again by its key`, w && IX.phrase(w.k.slice(2))?.total, n);
  if (w) for (const [v, c] of w.cnt) if (w.spans(v).length !== c || w.spans(v).some(([s, e]) => TEXT[v].slice(s, e).toLowerCase().replace(/[^a-z0-9]/g, '') !== clean.toLowerCase().replace(/[^a-z0-9]/g, ''))) ok(`${typed} marked in ${REF[v]}`, false);
}
for (const q of ['love 😀', 'love [', 'love.', 'love,', 'love?', 'love!', '“love”', '"love"', '(love)', '…love…', 'LOVE', "love's"]) { same(`${q} is love`, first(q), word('love')); same(`look ${q}`, IX.look(q), head('love')); same(`phrase ${q}`, IX.phrase(q)?.k, head('love')); same(`no message for ${q}`, IX.suggest(q).msg, undefined); }
for (const [q, h] of [["Jesus'", 'Jesus'], ['Jesus’', 'Jesus'], ['Jesus’s', 'Jesus'], ["Moses'", 'Moses'], ["Moses's", 'Moses'], ["sons'", 'son'], ["God's", 'God'], ['jesus', 'Jesus'], ["“Moses’”", 'Moses']]) { same(q, first(q), word(h)); same(`look ${q}`, IX.look(q), head(h)); }
for (const q of ['***', '"', '😀', '’']) { same(`${q} finds nothing`, suggest(q), []); ok(`${q} asks for a word`, /^Type a word/.test(IX.suggest(q).msg)); same(`phrase ${q}`, IX.phrase(q), null); }
same('nothing typed', IX.suggest('  '), { out: [] }); same('260 is only part of 1,260', IX.phrase('260'), null);
for (const q of ['son of men of', 'love me my', 'xyzzy']) { const n = countPhrase(q)[0]; same(`the text lacks “${q}”`, n, 0); same(q, IX.phrase(q), null); same(`message for ${q}`, message(q), `“${q}” is not in this translation.`); }
same('near miss', [first('jerusalen'), IX.suggest('jerusalen').msg], [word('Jerusalem'), '“jerusalen” is not in this translation. Did you mean:']);

// ---------- 3. every sense of a spelling, the most used first
for (const s of ['lie', 'left', 'well', 'one', 'kind', 'right', 'spring', 'scale', 'bow', 'rose', 'lord', 'mark', 'sin', 'lying', 'put']) {
  const want = senses(s); same(`senses of ${s}`, suggest(s).filter(o => !BOOKS.some(b => b.n === o)).slice(0, want.length), want.map(k => word(WORDS.fam[k].h))); same(`look ${s}`, IX.look(s), want[0]); }
for (const f of WORDS.fam) if (/\(/.test(f.h)) same(`${f.h} by its full name`, [first(f.h), IX.look(f.h)], [word(f.h), head(f.h)]);
for (const f of WORDS.fam) if (/ /.test(plainHead(f.h))) ok(`${f.h}, a headword of two words`, suggest(f.h).includes(word(f.h)) && suggest(f.h.slice(0, -2)).includes(word(f.h)), show(suggest(f.h)));
ok('lie has two senses', senses('lie').length === 2);
for (const s of ['on', 'the', 'and', 'he', 'is', 'am', 'so', 'nowhere', 'somebody', 'whatsoever', 'unto', 'don’t', 'not', 'whether', 'will']) {
  const r = IX.suggest(s), exact = senses(s);
  ok(`${s}: every written occurrence has a word family`, !loose.has(s));
  ok(`${s}: an exact word suggestion with its count`, r.out.some(o => o.type === 'word' && o.top && exact.includes(o.k) && o.n === totalOf(o.k)));
  same(`${s}: no search message`, flat(r.msg), undefined);
}
for (const h of ['will (auxiliary)', 'will (purpose)', 'will (testament)']) {
  const k = head(h);
  ok(`will offers the distinct sense ${h}`, IX.suggest('will').out.some(o => o.type === 'word' && o.top && o.k === k && o.n === totalOf(k)));
  ok(`${h} opens directly`, k >= 0 && IX.look(h) === k);
}
for (const [s, b] of [['he', 'Hebrews'], ['is', 'Isaiah'], ['am', 'Amos'], ['so', 'Song of Solomon']]) ok(`${s} still offers ${b}`, suggest(s).includes(b));
/* two words that differ only by a capital */
for (const [typed, ...want] of [['mark', 'mark', 'Mark (person)'], ['Lot', 'Lot (person)', 'lot'], ['lot', 'lot', 'Lot (person)'], ['Ram', 'Ram (person)', 'ram'], ['ram', 'ram', 'Ram (person)'], ['God', 'God', 'god (other gods)'], ['god', 'God', 'god (other gods)'], ['Lord', 'Lord', 'lord (master)'], ['lord', 'Lord', 'lord (master)'], ['Put', 'put', 'Put (nation)']]) { same(`typing ${typed}`, suggest(typed).slice(0, 2), want.map(word)); same(`look ${typed}`, IX.look(typed), head(want[0])); }
same('typing Mark', suggest('Mark').slice(0, 3), ['Mark', word('Mark (person)'), word('mark')]);
/* hyphens, accents and unfinished words */
for (const q of ['son in law', 'son-in-law']) same(q, suggest(q), [word('son-in-law')]);
for (const h of ['Baal-peor', 'Maher-shalal-hash-baz']) for (const q of [h, h.replace(/-/g, ' ')]) same(`${q} is listed once`, suggest(q), [word(h)]);
same('Jésus', [first('Jésus'), IX.look('Jésus')], [word('Jesus'), head('Jesus')]); same('José', first('José'), first('Jose')); same('café', message('café')?.split('.')[0], '“café” is not in this translation'); same('Greek letters', message('ἀγάπη'), '“ἀγάπη” is not in this translation.');
for (const [q, full] of [['son of m', 'son of man'], ['son of ma', 'son of man'], ['fear of the Lo', 'fear of the LORD'], ['14', '144,000']]) same(`${q}, unfinished`, first(q), `“${full}” ${countPhrase(full)[0]}`);
for (const q of ['3:16', '3 16', '3:', '3:16-18']) same(q, [message(q), suggest(q)], ['Add a book, such as John 3:16.', []]);
for (const q of ['lovingkindness', 'loving kindness', 'loving-kindness']) same(q, [message(q), first(q)], [`“${q}” is not in this translation. Did you mean:`, word('kindness')]);
/* nothing flashes up on the way to a hit */
for (const q of ['son of man', 'fear of the Lord', '1 cor 13', '1st John 1', '2nd Samuel 7', 'II Kings 2', 'I Corinthians 13', 'first corinthians 13', 'john chapter 3 verse 16', 'jn 3 16', 'song of songs 2', 'jude 5', '3 john 4', 'love one another', 'lamb of God', 'book of job 3', 'letter to the romans 8', 'son-in-law', 'burnt-offering', 'burnt offering', '144,000', '7000', 'psalm 23', 'kingdom of heaven', 'holy spirit', 'first love', 'Baal-peor', 'double-edged sword', 'Jésus', 'loving devotion'])
  for (let i = 1; i <= q.length; i++) { const part = q.slice(0, i), m = message(part); if (m) ok(`${q}, typed as far as “${part}”`, false, m); }

// ---------- 4. references
const refs = { 'John 3:16': 'John 3:16', 'jn 3 16': 'John 3:16', 'jn3:16': 'John 3:16', 'John 3.16': 'John 3:16', 'John 3v16': 'John 3:16', 'john chapter 3 verse 16': 'John 3:16', 'John 3:16-18': 'John 3:16', 'John 3:16–18': 'John 3:16', 'John 3:16—18': 'John 3:16', 'John 3:16.': 'John 3:16', 'John 3:16,': 'John 3:16', '(John 3:16)': 'John 3:16', '“John 3:16”': 'John 3:16', 'John 3:': 'John 3', 'John 3-4': 'John 3', 'mt 5:3, 5': 'Matthew 5:3', 'mt 5:3b': 'Matthew 5:3',
  '1st John 1': '1 John 1', '1john 1 9': '1 John 1:9', 'I John 1:9': '1 John 1:9', 'II Kings 2': '2 Kings 2', 'I Corinthians 13': '1 Corinthians 13', 'first corinthians 13': '1 Corinthians 13', '2nd Timothy 3:16': '2 Timothy 3:16', 'Second Samuel 7': '2 Samuel 7', 'third john 4': '3 John 1:4', 'III John': '3 John',
  'Jude 5': 'Jude 1:5', 'Jude 5-7': 'Jude 1:5', 'Jude 1': 'Jude 1', 'Jude 1:5': 'Jude 1:5', 'Obadiah 3': 'Obadiah 1:3', 'Philemon 6': 'Philemon 1:6', '3 John 4': '3 John 1:4', '2 Jn 6': '2 John 1:6', 'Dt 6': 'Deuteronomy 6', 'Jhn 3': 'John 3', 'Nm 6': 'Numbers 6', 'Mr 1': 'Mark 1', 'Rv 1': 'Revelation 1', 'SoS 2': 'Song of Solomon 2', 'Song of Songs 2': 'Song of Solomon 2', 'Psalm 23': 'Psalm 23', 'Book of Job': 'Job', 'Gospel of John 3': 'John 3', 'the Acts 2': 'Acts 2', 'Acts 2': 'Acts 2', 'job 3': 'Job 3' };
for (const [q, want] of Object.entries(refs)) { same(q, first(q), want); same(`no message for ${q}`, IX.suggest(q).msg, undefined); }
same('Corinthians 13', suggest('Corinthians 13'), ['1 Corinthians 13', '2 Corinthians 13']);
/* common short forms, in Bible order (the full name is added below) */
const SHORT = `Gen Ge Gn|Exod Exo Ex|Lev Le Lv|Num Nu Nm Nb|Deut De Dt|Josh Jos Jsh|Judg Jdg Jg Jdgs|Rth Ru|1Sam 1Sa 1Sm|2Sam 2Sa 2Sm|1Kgs 1Kin 1Ki|2Kgs 2Kin 2Ki|1Chron 1Chr 1Ch|2Chron 2Chr 2Ch|Ezr|Neh Ne|Esth Est Es|Jb|Ps Psa Psalm Pslm Psm Pss|Prov Pro Prv Pr|Eccles Eccl Ecc Ec Qoh|Song So SOS Cant Canticles|Isa Is|Jer Je Jr|Lam La|Ezek Eze Ezk|Dan Da Dn|Hos Ho|Jl|Am|Obad Ob|Jnh Jon|Mic Mc|Nah Na|Hab Hb|Zeph Zep Zp|Hag Hg|Zech Zec Zc|Mal Ml|Matt Mat Mt|Mrk Mar Mk Mr|Luk Lk|Joh Jhn Jn|Act Ac|Rom Ro Rm|1Cor 1Co|2Cor 2Co|Gal Ga|Eph Ephes|Phil Php Pp|Col|1Thess 1Thes 1Th|2Thess 2Thes 2Th|1Tim 1Ti|2Tim 2Ti|Tit|Philem Phlm Phm Pm|Heb|Jas Jm|1Pet 1Pe 1Pt|2Pet 2Pe 2Pt|1Jn 1Jhn 1Joh 1Jo|2Jn 2Jhn 2Joh 2Jo|3Jn 3Jhn 3Joh 3Jo|Jud Jd|Rev Re Rv`.split('|');
same('books in the table', SHORT.length, 66);
BOOKS.forEach((b, i) => { for (const s of [b.n, b.r, b.s, ...SHORT[i].split(' ')]) { if (s === 'Jud') continue; // Judges or Jude: see below
  const numbered = /^([123]) ?(.*)/.exec(s), ways = numbered ? [s, `${numbered[1]} ${numbered[2]}`, `${numbered[1]}${['', 'st', 'nd', 'rd'][numbered[1]]} ${numbered[2]}`, `${'I'.repeat(numbered[1])} ${numbered[2]}`, `${['', 'First', 'Second', 'Third'][numbered[1]]} ${numbered[2]}.`] : [s, s.toLowerCase(), `${s}.`];
  for (const way of ways) { same(`${way} 1`, first(`${way} 1`), `${b.r} 1`); same(`${way} 1:2`, first(`${way} 1:2`), `${b.r} 1:2`); } } });
same('Jud 3 stays Judges, as it is typed towards', first('Jud 3'), 'Judges 3');
BOOKS.forEach(b => {
  const n = b.c.length, over = IX.suggest(`${b.n} ${n > 1 ? n + 1 : b.c[0] + 1}`), last = IX.suggest(`${b.n} ${n}:${b.c[n - 1] + 1}`);
  same(`${b.n}, one chapter too far`, [flat(over.msg), suggest(`${b.n} ${n > 1 ? n + 1 : b.c[0] + 1}`)], n > 1 ? [`${b.n} has ${n} ${b.n === 'Psalms' ? 'psalms' : 'chapters'}.`, [b.n]] : [`${b.r} has ${b.c[0]} verses.`, [`${b.r} 1`]]);
  same(`${b.n}, one verse too far`, [flat(last.msg), suggest(`${b.n} ${n}:${b.c[n - 1] + 1}`)], [`${b.r}${n > 1 ? ' ' + n : ''} has ${b.c[n - 1]} verses.`, [`${b.r} ${n}`]]); same(`${b.n}, last verse`, first(`${b.n} ${n}:${b.c[n - 1]}`), `${b.r} ${n}:${b.c[n - 1]}`); });
same('John 99', message('John 99'), 'John has 21 chapters.'); same('John 3:99', message('John 3:99'), 'John 3 has 36 verses.'); same('Jude 5:3', message('Jude 5:3'), 'Jude has only one chapter.');
/* the full name of a book opens the book, and the word stands right below it */
BOOKS.forEach(b => { for (const q of [b.n, b.n.toLowerCase()]) if (q !== 'mark') { same(`${q} is the book`, first(q), b.n); const w = senses(q.toLowerCase()); if (w.length > 0 && q !== 'Mark') same(`${q}: the word below`, suggest(q)[1], word(WORDS.fam[w[0]].h)); } });
for (const name of ['Samuel', 'Kings', 'Chronicles', 'Corinthians', 'Thessalonians', 'Timothy', 'Peter']) { const w = senses(name.toLowerCase()); same(`${name}: the word, then both books`, suggest(name).slice(0, 3), [word(WORDS.fam[w[0]].h), `1 ${name}`, `2 ${name}`]); }
same('act: the word, then the book', suggest('act').slice(0, 2), [word('act'), 'Acts']); same('1', suggest('1'), BOOKS.filter(b => /^1 /.test(b.n)).map(b => b.n)); same('1 c', suggest('1 c'), ['1 Chronicles', '1 Corinthians']);
for (const q of ['I', 'first', 'first love', 'I am', 'I the', 'first day', 'second time', 'is a', 'the la', 'Mark 3 times', 'John the Baptist']) ok(`${q} is no reference`, IX.suggest(q).out.every(o => o.type === 'word' || o.type === 'phrase'), show(suggest(q)));

// ---------- 5. what the lines show
const isLove = v => FOUND[head('love')].has(v), inOT = v => v < D.ot, CAP = 2900, EITHER = 1500;
{ const w = IX.word(head('love')), all = LINKS.filter(e => isLove(e[0]) && isLove(e[1])), ot = all.filter(e => inOT(e[0]) || inOT(e[1])), both = 'links between two verses that both have “love”';
  same('love: links', w.full.length, all.length); same('love: unfiltered', w.threadSay, `Lines show all ${fmt(all.length)} ${both}.`); same('love: unfiltered, asked', w.sayThreads(all.length, all.length), w.threadSay);
  same('love: Old Testament', w.sayThreads(Math.min(CAP, ot.length), ot.length), `With this filter, lines show all ${fmt(ot.length)} ${both}.`); ok('love: the filter hides lines', ot.length < all.length);
  same('love: capped', w.sayThreads(10, 1200), `With this filter, lines show the strongest 10 of 1,200 ${both}.`); same('love: none', w.sayThreads(0, 0), 'With this filter, no verse links touch this word.');
  same('love: one', w.sayThreads(1, 1), `With this filter, the line shows the one link between two verses that both have “love”.`); same('love: two', w.sayThreads(2, 2), `With this filter, lines show both ${both}.`); same('love: one of five', w.sayThreads(1, 5), `With this filter, the line shows the strongest of 5 ${both}.`); }
{ const w = IX.phrase('living water'), has = new Set(w.cnt.keys()), n = LINKS.filter(e => has.has(e[0]) || has.has(e[1])).length; ok('living water: either verse', w.either); same('living water: links', w.full.length, n);
  same('living water: unfiltered', w.threadSay, `Lines show all ${fmt(n)} links to verses with “living water”.`); same('living water: filtered', w.sayThreads(145, 145), 'With this filter, lines show all 145 links to verses with “living water”.'); same('living water: one', w.sayThreads(1, 1), 'With this filter, the line shows the one link to a verse with “living water”.'); same('living water: none', w.sayThreads(0, 0), 'With this filter, no verse links touch this phrase.'); }
for (const h of ['Jesus', 'Christ']) { const w = IX.word(head(h)), n = w.full.length, F = INFO.foretold.length, what = `links to verses with “${h}”`; same(`${h}: links`, n, LINKS.filter(e => FOUND[head(h)].has(e[0]) || FOUND[head(h)].has(e[1])).length); same(`${h}: passages`, w.fore.size, F);
  const m = /^Lines show the (\d+) passages, the ([\d,]+) strongest links from the Old Testament, and the ([\d,]+) strongest between verses that both have “.*”\. In all, ([\d,]+) links touch the name\.$/.exec(w.threadSay)?.slice(1).map(s => +s.replace(',', ''));
  same(`${h}: unfiltered`, m && [m[0], m[0] + m[1] + m[2], m[3]], [F, w.threads.length, n]); same(`${h}: unfiltered, asked`, w.sayThreads(w.threads.length, n), w.threadSay);
  same(`${h}: Old Testament`, w.sayThreads(F + 140, 140), `With this filter, lines show the ${F} passages and all 140 ${what}.`); same(`${h}: capped`, w.sayThreads(F + EITHER, 1600), `With this filter, lines show the ${F} passages and the strongest 1,500 of 1,600 ${what}.`); same(`${h}: passages alone`, w.sayThreads(F, 0), `With this filter, lines show the ${F} passages.`);
  same(`${h}: passages and one link`, w.sayThreads(F + 1, 1), `With this filter, lines show the ${F} passages and the one link to a verse with “${h}”.`); same(`${h}: nothing`, w.sayThreads(0, 0), 'With this filter, no verse links touch this word.'); same(`${h}: no passages`, w.sayThreads(145, 145), `With this filter, lines show all 145 ${what}.`); same(`${h}: passages given`, w.sayThreads(40, 8, F), `With this filter, lines show the ${F} passages and all 8 ${what}.`); }
{ const few = k => LINKS.reduce((n, e) => n + (FOUND[k].has(e[0]) || FOUND[k].has(e[1])), 0), once = WORDS.fam.map((f, k) => k).filter(k => FOUND[k].size === 1).slice(0, 400), none = once.find(k => !few(k)), one = once.find(k => few(k) === 1); same('no links at all', IX.word(none).threadSay, 'No verse links touch this word.'); same('one link', IX.word(one).threadSay, `The line shows the one link to a verse with ${IX.word(one).q}.`); const two = once.find(k => few(k) === 2); same('two links', IX.word(two).threadSay, `Lines show both links to verses with ${IX.word(two).q}.`); }

// ---------- 6. words in the same verse: the highest scores, in the order of the number shown
for (const h of ['lamb', 'love', 'mercy', 'sword', 'Moses', 'bread']) { const k = head(h), M = IX.together(IX.word(k)); ok(`${h}: twelve companions`, M.length === 12); same(`${h}: in order`, M.map(m => m[1]), M.map(m => m[1]).sort((a, b) => b - a));
  same(`${h}: shared verses`, M.map(m => m[1]), M.map(m => [...FOUND[k].keys()].filter(v => FOUND[m[0]].has(v)).length));
  const A = FOUND[k].size, H = (o, e) => o ? o * Math.log(o / e) : 0, kin = new Set([k, ...IX.word(k).kin]), best = WORDS.fam.map((f, j) => { const B = FOUND[j].size, o = kin.has(j) ? 0 : [...FOUND[k].keys()].filter(v => FOUND[j].has(v)).length, e = A * B / N; return o < 3 || o <= e * 1.5 ? [0, j] : [H(o, e) + H(A - o, A - e) + H(B - o, B - e) + H(N - A - B + o, N - A - B + e), j]; }).sort((a, b) => b[0] - a[0]).slice(0, 12);
  same(`${h}: chosen by score`, M.map(m => m[0]).sort((a, b) => a - b), best.map(b => b[1]).sort((a, b) => a - b)); }

// ---------- 7. the sentence about each word: 300 words of all sizes, plus the hand-written ones
const TIMES = s => s === 'once' ? 1 : s === 'twice' ? 2 : +s.replace(/ times$/, '').replace(',', ''), split = s => s.split(/, (?=[A-Z0-9])| and (?=[A-Z0-9])/);
function checkSay(k) {
  const w = IX.word(k), say = flat(w.say), per = BOOKS.map(() => 0), perV = BOOKS.map(() => 0); for (const [v, c] of FOUND[k]) { per[D.bookOf[v]] += c; perV[D.bookOf[v]]++; }
  const used = per.flatMap((n, b) => n ? [b] : []), most = Math.max(...per), top = used.filter(b => per[b] === most).map(b => BOOKS[b].n), verses = [...FOUND[k].keys()].sort((a, b) => a - b), bad = []; let left = say, m;
  const take = rx => { m = rx.exec(left); if (m) left = left.replace(m[0], '').trim(); return m; };
  if (verses.length === 1) { const n = totalOf(k); if (say !== `Only in ${REF[verses[0]]}${n === 1 ? '' : n === 2 ? ', twice' : `, ${n} times`}.`) bad.push('single verse'); left = ''; }
  else {
    if (take(/^Only in (.+?)\./)) { if (used.length > 1 || m[1] !== top[0]) bad.push(m[0]); } else if (take(/^([A-Z0-9][\w,]*(?: times)?) each in (.+?)\./)) { if (TIMES(m[1].toLowerCase()) !== most || show(split(m[2])) !== show(top) || top.length !== used.length) bad.push(m[0]); }
    else if (take(/^(.+?) (has|have) it most, (.+?)( each)?\./)) { if (TIMES(m[3]) !== most || show(split(m[1])) !== show(top) || (m[2] === 'has') !== (top.length === 1) || !!m[4] !== (top.length > 1) || top.length === used.length) bad.push(m[0]); }
    else if (used.length === 1 || top.length === 1) bad.push('the leading book is not named');
    if (take(/In ([^.]+?) it is in ([\d,]+) of ([\d,]+) verses\./)) { const b = BOOKS.findIndex(x => x.n === m[1]); if (perV[b] !== TIMES(m[2]) || D.bookLen[b] !== TIMES(m[3])) bad.push(m[0]); }
    if (take(/It is only in the (Old|New) Testament\./) && verses.some(v => inOT(v) !== (m[1] === 'Old'))) bad.push(m[0]);
    if (!take(/First in (.+?:\d+)\./) || m[1] !== REF[verses[0]]) bad.push('first place');
  }
  ok(`sentence for ${WORDS.fam[k].h}`, !bad.length && !left, `${say} [${bad.join('; ')}${left ? ` not understood: ${left}` : ''}]`);
}
const HAND = ['Jesus', 'Christ', 'Adam'].map(head), step = WORDS.fam.length / 200; new Set([...Array(100).keys(), ...Array.from({ length: 200 }, (_, i) => Math.floor(i * step))].filter(k => !HAND.includes(k))).forEach(checkSay);
{ const a = FOUND[head('Adam')], gen = sum([...a].filter(([v]) => D.bookOf[v] === 0).map(e => e[1])), names = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];
  ok('Adam: numbers', flat(IX.word(head('Adam')).say).startsWith(`${names[gen]} of the ${totalOf(head('Adam'))} are in Genesis.`), IX.word(head('Adam')).say); for (const b of ['Romans', '1 Corinthians']) ok(`Adam is in ${b}`, [...a.keys()].some(v => REF[v].startsWith(b)));
  const j = [...FOUND[head('Jesus')].keys()], not = BOOKS.filter((b, i) => i > 38 && !j.some(v => D.bookOf[v] === i)).map(b => b.n); same('Jesus: books without the name', not, ['3 John']); ok('Jesus: never in the Old Testament', !j.some(inOT));
  ok('Jesus: sentence', flat(IX.word(head('Jesus')).say).startsWith('Named in every New Testament book except 3 John. ') && IX.word(head('Jesus')).say.includes(` ${INFO.foretold.length} passages `), IX.word(head('Jesus')).say); ok('Christ: sentence', IX.word(head('Christ')).say.includes(`The ${INFO.foretold.length} Old Testament passages`)); }

for (const h of ['love', 'mercy', 'Jesus', 'Noah', 'Baal-peor', 'Adam']) { const w = IX.word(head(h)); ok(`${h}: no break inside a reference`, ![w.say, w.note].some(t => / \d+:\d|\b[123] [A-Z]/.test(t)), `${w.say} ${w.note}`); }

// ---------- 8. names in sentences, original words, and the spellings counted
for (const [h, q, short, name] of [['lie (untruth)', '“lie”', 'Lie', 'Lie (untruth)'], ['Adam (town)', '“Adam (town)”', 'Adam (town)', 'Adam (town)'], ['Mark (person)', '“Mark”', 'Mark', 'Mark (person)'], ['god (other gods)', '“god”', 'God (other gods)', 'God (other gods)']]) { const w = IX.word(head(h)); same(`${h} in a sentence`, [w.q, w.short, w.name], [q, short, name]); }
const rows = (h, name) => IX.word(head(h)).orig.filter(o => o.name === name), LEX = WORDS.lex;
WORDS.fam.forEach((f, k) => { const w = IX.word(k); // every row filters to exactly the places it counts, and no two rows look the same
  if (sum(w.orig.map(o => o.n)) !== IX.total[k]) ok(`${f.h}: rows add up`, false); const seen = new Set();
  for (const o of w.orig) { const n = sum([...w.mask.values()].map(m => m.filter(g => o.gs.has(g)).length)); if (n !== o.n) ok(`${f.h}: ${o.name}`, false, `${n} places, shows ${o.n}`); const look = `${o.name} ${o.lang}`; if (seen.has(look) && !LEX[o.key]?.[3]) ok(`${f.h}: ${look} once`, false); seen.add(look);
    if (o.parts && !LEX[o.key][3] && sum(o.parts.map(p => p[2])) !== o.n) ok(`${f.h}: parts of ${o.name}`, false); if (/undefined|“”/.test(o.d)) ok(`${f.h}: ${o.name}`, false, o.d);
    const L = /Also translated (.*?)\./.exec(o.d)?.[1].split(', ') || []; L.forEach((h, i) => { const twin = [f.h, ...L.filter((_, j) => j !== i)].some(x => plainHead(x).toLowerCase() === plainHead(h).toLowerCase()); if (/\(/.test(h) && !twin || h === f.h || L.indexOf(h) !== i) ok(`label in “${o.d}” of ${f.h}`, false); }); } });
same('love: parts', rows('love', LEX.agape[0])[0].parts, LEX.agape[3]); same('love: parts of one', rows('love', LEX.hesed[0])[0].parts, LEX.hesed[3]);
same('God: Yahweh is one row', rows('God', 'Yahweh').map(o => [o.n, o.key]), [[sum(WORDS.fam[head('God')].g.filter(g => g[0] === 'H3068' || g[0] === 'H3069').map(g => g[1])), 'H3068']]);
const told = (h, key) => IX.word(head(h)).orig.find(o => o.key === key).d;
same('kindness: ḥeseḏ', told('kindness', 'H2617'), 'Also translated loving devotion, favor.'); ok('friend: ʾāhaḇ', /translated love\b/.test(told('friend', 'H157')), told('friend', 'H157')); ok('die: no scrap of “put to death”', !/\bput\b(?! to death)/.test(told('die', 'H4191')), told('die', 'H4191'));
same('mercy: the mercy seat', told('mercy', 'H3727'), 'Mostly in “mercy seat”.'); ok('one: no “thing”', !/thing/.test(told('one', 'G1520')), told('one', 'G1520')); ok('mercy: no “two”', !/two/.test(told('mercy', 'H7356')), told('mercy', 'H7356'));
for (const h of ['leave', 'lie', 'lie (untruth)', 'love', 'well', 'left (direction)', 'frog']) { const f = WORDS.fam[head(h)], L = [...f.f, ...(f.fo || [])]; same(`${h}: spellings`, IX.word(head(h)).forms, L.length > 1 || L[0] !== plainHead(h) ? L.join(', ') : ''); }

// ---------- 9. speed, with the best of three runs
const wordTimes = Array.from({ length: 300 }, (_, k) => k), runs = [make(), make(), make()], worstWord = Math.max(...wordTimes.map(k => Math.min(...runs.map(I => timed(() => I.word(k)))))); let worstKey = 0, slowKey = '';
for (const q of ['jerusalen', 'righteousnes', 'love one another', 'lord of hosts', 'of the', 'and he said to them', '1 cor 13:4', '“son of man”', 'burnt-offering', 'the lord']) for (let i = 1; i <= q.length; i++) { const t = Math.min(...runs.map(I => timed(() => I.suggest(q.slice(0, i))))); if (t > worstKey) { worstKey = t; slowKey = q.slice(0, i); } }
ok('index in under 150 ms', !process.env.TIMED || buildTime < 150, `${buildTime.toFixed(0)} ms`); ok('a word in under 15 ms', !process.env.TIMED || worstWord < 15, `${worstWord.toFixed(1)} ms`); ok('suggestions in under 15 ms', !process.env.TIMED || worstKey < 15, `${worstKey.toFixed(1)} ms for “${slowKey}”`);

console.log(`${done - failed} of ${done} checks passed. Index ${buildTime.toFixed(0)} ms, slowest word ${worstWord.toFixed(1)} ms, slowest suggestion ${worstKey.toFixed(1)} ms (“${slowKey}”).`);
process.exit(failed ? 1 : 0);
