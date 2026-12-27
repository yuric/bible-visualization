/* The page itself, in a real browser: addresses, books turned on and off, downloads that stall or break, counts against a count of our own, stars that are off, small screens.
   node tests/page.mjs     Needs playwright-core and a Chromium; without them it says “skipped” and checks nothing.
   It looks for playwright-core beside this project, then in NODE_PATH and in the folder PLAYWRIGHT_CORE; for the browser in CHROMIUM_PATH, then among those Playwright has installed, then for Google Chrome. ONLY=counts,off runs some parts. */
import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import path from 'node:path'; import zlib from 'node:zlib'; import { createRequire } from 'node:module'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');

// ---------- the browser, or a word that there is none
const skip = why => { console.log(`skipped: ${why}. Nothing was checked in a browser.`); process.exit(0); };
let chromium; for (const from of ['playwright-core', 'playwright', process.env.PLAYWRIGHT_CORE].filter(Boolean)) try { chromium ||= createRequire(import.meta.url)(from).chromium; } catch { /* the next one */ }
if (!chromium) skip('playwright-core is not here');
const home = os.homedir(), stores = [process.env.PLAYWRIGHT_BROWSERS_PATH, path.join(home, 'Library/Caches/ms-playwright'), path.join(home, '.cache/ms-playwright'), path.join(home, 'AppData/Local/ms-playwright')].filter(d => d && fs.existsSync(d));
const inside = ['chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing', 'chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing', 'chrome-mac/Chromium.app/Contents/MacOS/Chromium', 'chrome-linux64/chrome', 'chrome-linux/chrome', 'chrome-win64/chrome.exe', 'chrome-win/chrome.exe'];
const own = (() => { try { return chromium.executablePath(); } catch { return ''; } })(), kept = stores.flatMap(d => fs.readdirSync(d).filter(f => /^chromium-\d+$/.test(f)).sort((a, b) => b.slice(9) - a.slice(9)).flatMap(f => inside.map(i => path.join(d, f, i))));
const exe = [process.env.CHROMIUM_PATH, own, ...kept, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find(f => f && fs.existsSync(f)); if (!exe) skip('no Chromium is here');
const { ok, same, finish, LIB, VOLS, FAM, N, D, S, HERS, make, uses, stars, fmt, flat, random, textOf } = await import('./library-data.mjs');

// ---------- a build of its own, with a loader that loses patience sooner, and a server that can be told to misbehave
const out = fs.mkdtempSync(path.join(os.tmpdir(), 'bible-galaxy-')), index = path.join(out, 'index.html'); process.on('exit', () => fs.rmSync(out, { recursive: true, force: true }));
execFileSync(process.execPath, [path.join(root, 'tools/build.mjs'), path.join(root, 'data'), index], { env: { ...process.env, EMBED: '' } });
{ const s = fs.readFileSync(index, 'utf8'), q = s.replace('patience = 25000', 'patience = 4000'); if (!ok('the loader has a time limit', s !== q)) finish(''); fs.writeFileSync(index, q); }
/* rules(name of the file) -> { stall: half of it, then silence | code: an answer of the server | cut: half of it | gate: a promise | wait: milliseconds } */
async function serve(rules = () => null) {
  const log = [], srv = http.createServer(async (q, r) => {
    const f = q.url === '/' ? '/index.html' : decodeURIComponent(q.url.split('?')[0]), book = f.startsWith('/books/'), R = book && rules(path.basename(f)) || {}; if (book) log.push(path.basename(f)); let b; try { b = fs.readFileSync(path.join(out, path.normalize(f))); } catch { r.writeHead(404); return r.end(); }
    if (R.gate) await R.gate; if (R.wait) await new Promise(z => setTimeout(z, R.wait)); if (R.code) { r.writeHead(R.code); return r.end(); } const half = b.subarray(0, b.length >> 1); r.writeHead(200, { 'content-type': f.endsWith('.html') ? 'text/html' : 'application/octet-stream', 'content-length': R.cut ? half.length : b.length }); if (R.stall) r.write(half); else r.end(R.cut ? half : b); });
  await new Promise(z => srv.listen(0, '127.0.0.1', z)); return { url: `http://127.0.0.1:${srv.address().port}/`, log, close: () => { srv.closeAllConnections(); srv.close(); } };
}
/* Release both texts from the test only once the reader has made a choice. */
function gate() { let release; const gate = new Promise(r => { release = r; }); return { gate, release }; }
const browser = await chromium.launch({ executablePath: exe, headless: true, args: ['--ignore-gpu-blocklist', '--enable-gpu', '--enable-unsafe-swiftshader', '--hide-scrollbars', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])] });
const wait = ms => new Promise(z => setTimeout(z, ms)), good = await serve(), T = 60000;
/* a page at an address: what it shows, what it says, and every error it reports */
async function open(hash = '', { site = good, w = 1440, h = 900, touch = false, motion = false, before } = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: motion ? 'no-preference' : 'reduce', isMobile: touch, hasTouch: touch }), p = await ctx.newPage(), errs = []; p.setDefaultTimeout(T); if (before) await ctx.addInitScript(before);
  p.on('pageerror', e => errs.push(e.stack?.slice(0, 300) || e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.goto(site.url + hash); await p.waitForFunction(() => window.__galaxy, null, { timeout: T });
  const q = { p, ctx, errs, name: hash || 'the first page', idle: async (ms = 350) => { await p.waitForFunction(() => !__galaxy.busy.size, null, { timeout: T }); await wait(ms); }, text: async (e = '#body') => flat(await p.evaluate(e => document.querySelector(e)?.innerText || '', e)).replace(/\s*\n\s*/g, '\n').trim(), toast: async () => flat(await p.evaluate(() => { const t = document.querySelector('#toast'); return t && t.classList.contains('v') ? t.textContent : ''; })), hash: () => p.evaluate(() => location.hash),
    st: () => p.evaluate(() => { const { st, on, S, lang } = __galaxy; return { view: st.view, word: st.w?.name ?? '', verse: st.verse, book: st.book, at: st.at, side: st.side, org: st.org, on: on.join(), sky: S.sources.join(), shape: S.shape, lang }; }), go: h => p.evaluate(h => { location.hash = h; }, h), set: L => p.evaluate(L => { __galaxy.setOn(L); }, L), turn: async s => { const sw = p.locator(`[data-src="${s}"]`); if (!await sw.isVisible()) await p.locator(`.collection:has([data-src="${s}"]) [data-fold]`).click(); await sw.click(); }, shelf: async on => { if (await p.isVisible('#shelf') !== on) await p.click(on ? '#books' : '[data-done]'); },
    done: async () => { same(`${q.name}: no errors on the page`, errs, []); await ctx.close(); } }; return q;
}
const ids = L => L.map(s => S[s].id).join('.'), title = s => S[s].n, small = HERS.slice().sort((a, b) => LIB.vols[a - 2].bytes - LIB.vols[b - 2].bytes), [s1, s2] = small.slice(0, 2).sort((a, b) => a - b), file = s => LIB.vols[s - 2].file, vol = s => LIB.vols[s - 2], chapter = (s, c) => D.verseStart[D.chapStart[s + 64] + c], head = h => FAM.findIndex(f => f.h === h), both = [0, 1];
/* Of the two smallest volumes in catalogue order, a word in the first that nothing in the Bible resembles, nor the second */
const rare = FAM.findIndex((f, k) => /^[a-z]{6,}$/.test(f.h) && uses(k, [s1]) > 1 && !uses(k, [0, 1, s2]) && !FAM.some((g, j) => j !== k && uses(j, both) && [g.h, ...g.f].some(x => x.toLowerCase().startsWith(f.h.slice(0, 5))))), word = FAM[rare]?.h; if (!word) throw new Error('no word to try');
const total = (k, L) => `${fmt(uses(k, L))} ${uses(k, L) === 1 ? 'time' : 'times'}`, reach = (k, L) => { const v = stars(k, L.filter(s => s < 2)), p = stars(k, L.filter(s => s > 1)), n = (x, w) => `${fmt(x)} ${w}${x === 1 ? '' : 's'}`; return `${total(k, L)} in ${[v && n(v, 'verse'), p && n(p, 'paragraph')].filter(Boolean).join(' and ')}`; };

/* Printed references and note numbers can split even the first line. Check the entire paragraph, with the text the printed links put in its midst. */
function paragraphText(s, star) {
  const v = VOLS[s - 2], p = star - S[s].from, inserts = v.c.filter(c => c[0] === p && c[1] >= 0).map(([, at, len, label, , right]) => [at, len, right || label]);
  (v.n || []).filter(n => n[0] === p).forEach(([, at], i) => inserts.push([at, 0, String(i + 1)]));
  let t = textOf(star); for (const [at, n, text] of inserts.sort((a, b) => a[0] - b[0]).reverse()) t = t.slice(0, at) + text + t.slice(at + n);
  return flat(t.replace(/ \/ /g, ' ')).replace(/\s/g, '');
}

const parts = {
  async psalmsLabels() {
    const site = await serve(), q = await open('', { site }), { p } = q;
    try {
      const ps = D.books.findIndex(b => b.n === 'Psalms'), ge = D.books.findIndex(b => b.n === 'Genesis');
      const book = async name => {
        await p.fill('#q', name);
        await p.locator('#sug').getByText(name, { exact: true }).first().click();
        await p.waitForFunction(() => __galaxy.st.view === 'book');
      };
      await p.fill('#q', 'Psalms');
      ok('Psalms search result counts psalms', (await q.text('#sug')).includes('150 psalms'));
      await book('Psalms');
      ok('Psalms book summary counts psalms', (await q.text('#body .sub')).includes('150 psalms'));
      ok('Psalms histogram groups use psalms', (await p.locator('#body .chs button').first().getAttribute('aria-label')).startsWith('Psalms 1 to 10'));
      ok('Psalms axis says Psalm 1', (await q.text('#body .chs + .axis')).startsWith('Psalm 1'));
      await p.fill('#q', 'Psalms 151');
      ok('Out-of-range Psalm message says psalms', (await q.text('#sugmsg')).includes('150 psalms'));
      await p.fill('#q', 'love');
      await p.press('#q', 'Enter');
      await p.waitForFunction(() => __galaxy.st.view === 'word');
      await book('Psalms');
      ok('Psalms word summary counts psalms', /in \d+ of 150 psalms/.test(await q.text('#body .sub')));
      same('Psalms selected', (await q.st()).book, ps);
      const control = await open('', { site });
      try {
        await control.p.evaluate(b => __galaxy.goBook(b), ge);
        ok('Genesis still says chapters', (await control.text('#body .sub')).includes('50 chapters'));
        same('Genesis selected', (await control.st()).book, ge);
      } finally { await control.done(); }
    } finally { await q.done(); site.close(); }
  },

  /* 1. with only the Bible on: today's page, and nothing of the library is asked for */
  async bible() {
    const site = await serve(), love = head('love'), all = both, t = `${reach(love, all)}`;
    const L = [['', 'home', /^The Bible, every verse a star/, 'milkyway', 'en'], ['#love', 'word', new RegExp(`^Love\n${t}, across`), 'milkyway', 'en'], ['#twin-love', 'word', /^Love\n/, 'twin', 'en'], ['#milkyway-son-of-man', 'word', /^Son of man\n/i, 'milkyway', 'en'], ['#grk-agape', 'word', /agapē/, 'milkyway', 'grk'], ['#twin-heb-H157', 'word', /H157/, 'twin', 'heb'], ['#xyzzy', 'home', /^The Bible, every verse a star/, 'milkyway', 'en'], ['#%', 'home', /^The Bible/, 'milkyway', 'en']];
    await many(L, async ([h, view, re, shape, lang]) => { const q = await open(h, { site }); await wait(600); const s = await q.st(); same(`${q.name}: page, shape, text`, [s.view, s.shape, s.lang, s.on, s.sky], [view, shape, lang, '0,1', '0,1']); const x = await q.text(); ok(`${q.name}: what it says`, re.test(x), x.slice(0, 160)); same(`${q.name}: the address stays`, await q.hash(), h); same(`${q.name}: no message`, await q.toast(), ''); await q.done(); });
    same('no file of the library is asked for', site.log, []); site.close();
  },
  /* A group or “all” on its own can still be a Bible search. A shared selection can expand, a remembered one cannot. */
  async groups() {
    const site = await serve(), q = await open('#all', { site }), { p } = q;
    for (const term of ['all', 'life', 'health', 'church', 'story', 'early']) {
      await q.go('#' + term); await wait(120); same(`#${term}: no volumes`, (await q.st()).on, '0,1');
    }
    same('no library downloads for ordinary words', site.log, []);
    await q.go('#twin-love'); await p.waitForFunction(() => __galaxy.st.w?.head === 'love'); await q.shelf(true);
    const groups = (LIB.groups || []).filter(g => LIB.vols.some(v => v.g === g.id)), g = groups.find(g => HERS.filter(s => vol(s).g === g.id).length > 1);
    const total = LIB.vols.reduce((a, v) => a + v.bytes, LIB.words.bytes);
    if (total > 5e6) ok('Everything gives its size before loading', (await q.text('[data-quick=all]')).includes(`${+(total / 1e6).toFixed(1)} MB`));
    for (const s of HERS) {
      const v = vol(s), m = /^([A-Z]+)(\d+)$/.exec(v.id); if (!m) continue;
      for (const query of [m[2] + m[1], ...(/\d$/.test(v.s) ? [v.s] : [])]) {
        await p.fill('#shelf .find', query);
        same(`${query} in the picker identifies one volume`, await p.locator('#shelf .src:visible').evaluateAll(A => A.map(e => +e.dataset.row)), [s]);
      }
    }
    const prefix = String(vol(HERS[0]).y).slice(0, 3);
    await p.fill('#shelf .find', prefix);
    const matches = await p.locator('#shelf .src:visible').evaluateAll(A => A.map(e => +e.dataset.row));
    ok('partial years still find matching editions', HERS.filter(s => String(vol(s).y).startsWith(prefix)).every(s => matches.includes(s)));
    await p.fill('#shelf .find', '');
    if (g) {
      same('group names and order', await p.locator('[data-fold] span').allTextContents(), groups.map(g => g.n));
      const L = HERS.filter(s => vol(s).g === g.id), i = groups.indexOf(g), fold = p.locator(`[data-fold="${i}"]`), all = p.locator(`[data-many="${i}"]`), state = () => all.getAttribute('aria-checked');
      same('group starts off', await state(), 'false'); await q.turn(L[0]); await fold.click();
      same('closed group shows the partial selection', [await state(), await fold.getAttribute('aria-expanded'), await fold.locator('small').textContent()], ['mixed', 'false', `1 of ${L.length}`]);
      await p.fill('#shelf .find', title(L[1])); ok('search reveals a hidden title', await p.isVisible(`[data-src="${L[1]}"]`));
      await p.fill('#shelf .find', S[L[1]].id);
      same('an exact book abbreviation takes priority', await p.locator('#shelf .src:visible').evaluateAll(A => A.map(e => +e.dataset.row)), [L[1]]);
      await p.fill('#shelf .find', 'zyxzyx'); ok('a failed search says so', await p.isVisible('#shelf .none')); await p.fill('#shelf .find', '');
      same('clearing restores the fold', await fold.getAttribute('aria-expanded'), 'false');
      await all.click(); await q.idle(); const A = [...both, ...L], hash = `#twin-ot.nt.${g.id}-love`;
      same('all in a group, short address, exact saved choice', [await state(), (await q.st()).on, await q.hash(), await p.evaluate(() => localStorage.getItem('galaxy-books'))], ['true', A.join(), hash, ids(A)]);
      await all.click(); same('one click turns them off', (await q.st()).on, '0,1'); await q.shelf(false);
      await q.go(hash); await p.waitForFunction(n => __galaxy.on.length === n, A.length); same('group in a link expands', (await q.st()).on, A.join());
      await q.set(L); await q.shelf(true); await all.click(); same('even a whole group cannot leave an empty sky', (await q.st()).on, L.join());
    }
    await p.click('[data-quick=all]'); await q.idle(); await q.shelf(false);
    same('Everything has a short address', await q.hash(), '#twin-all--love');
    const r = await open('#all--love'); await r.idle();
    same('all includes the Bible and every volume', [(await r.st()).on, (await r.st()).word], [S.map((_, i) => i).join(), 'Love']);
    if (HERS.length > 8) {
      await r.p.click('#show-vols'); same('Show all leads to every volume', await r.p.locator('.browse .row.ew').count(), HERS.length);
      same('Show all follows the shelf', await r.p.locator('.browse .grp.section').allTextContents(), groups.map(g => g.n)); await r.shelf(false);
      const more = r.p.locator('#panel [data-all="2"]'); if (await more.count()) await more.click();
      same('groups with this word, once each', await r.p.locator('#panel .grp.section').allTextContents(), groups.filter(g => HERS.some(s => vol(s).g === g.id && uses(head('love'), [s]))).map(g => g.n));
    }
    await r.p.click('#clear'); same('all without a query is unambiguous', await r.hash(), '#all-');
    await r.p.reload(); await r.p.waitForFunction(() => window.__galaxy); await r.idle();
    same('that address opens every source with no query', [(await r.st()).on, (await r.st()).view], [S.map((_, i) => i).join(), 'home']);
    await r.done(); await q.done(); site.close();
  },
  /* A hyphen in a Bible phrase does not select a group. Double hyphens after a group are explicit. */
  async routes() {
    const site = await serve(), q = await open('#all-things', { site }), { p } = q;
    const at = async h => { await q.go(h); await wait(120); await q.idle(100); };
    for (const [h, count] of [['#all-things', 82], ['#all-the-earth', 65], ['#all-nations', 21], ['#all-love', 2]]) {
      if (h !== '#all-things') await at(h);
      same(`${h} stays a Bible phrase`, await p.evaluate(() => [__galaxy.on.join(), __galaxy.st.w?.phrase, __galaxy.st.w?.total]), ['0,1', true, count]);
    }
    for (const h of ['#life-everlasting', '#health-and-strength', '#church-of-god']) { await at(h); same(`${h} only searches the Bible`, (await q.st()).on, '0,1'); }
    same('no book files for Bible phrases', site.log, []);
    await at(`#milkyway-ot.nt.${S[s1].id}-love`); same('a new address keeps its shape when a book arrives', (await q.st()).shape, 'milkyway');
    await at('#twin-love'); same('the requested shape holds when the book goes away', (await q.st()).shape, 'twin');
    const g = LIB.groups?.find(g => g.id === 'life');
    if (g) {
      await at(`#${g.id}--love`); same('standalone group and query', [(await q.st()).on, (await q.st()).word], [HERS.filter(s => vol(s).g === g.id).join(), 'Love']);
    }
    await at('#all--things'); same('all plus a word', [(await q.st()).on, (await q.st()).word], [S.map((_, i) => i).join(), 'Thing']);
    await at('#twin-all--the');
    same('the shared address opens the common word in every source', await p.evaluate(() => {
      const { st, on, S } = __galaxy;
      return [location.hash, S.shape, on.join(), st.view, st.w?.head, st.w?.total];
    }), ['#twin-all--the', 'twin', S.map((_, i) => i).join(), 'word', 'the', uses(head('the'), S.map((_, i) => i))]);
    await at('#all-'); same('a source-only hash clears the old search', [(await q.st()).view, await p.inputValue('#q'), await q.hash()], ['home', '', '#all-']);
    await at('#twin-all--love'); await at(`#twin-all--${S[s1].id}.1.1`); same('a paragraph link with all sources', (await q.st()).view, 'verse');
    same('a paragraph address clears the previous word', (await q.st()).word, '');
    await at('#twin-all--love'); await at(`#twin-all--${S[s1].id}.1`);
    same('a chapter address clears the previous word', [(await q.st()).view, (await q.st()).word], ['book', '']);
    await at('#twin-all--love'); same('a link to the current word returns to its word page', [(await q.st()).view, (await q.st()).word], ['word', 'Love']);
    await q.done(); site.close();
  },
  async saintHead() {
    if (!LIB.vols.some(v => v.id === 'CET')) return;
    const q = await open('#cet-');
    try {
      await q.idle();
      for (const term of ['St. Kilda Road', 'St Kilda Road']) {
        await q.p.fill('#q', term);
        await q.p.waitForFunction(() => (document.querySelector('#sug')?.innerText || '').includes('St. Kilda Road'), null, { timeout: 5000 });
        ok(`${term}: existing printed name is visible in search suggestions`, (await q.text('#sug')).includes('St. Kilda Road'));
      }
    } finally { await q.done(); }
  },
  /* Use published-style paragraph URLs and the actual visible word controls. */
  async t2words() {
    if (!LIB.vols.some(v => v.id === 'T2')) return;
    const q = await open('#t2.38.4');
    try {
      const read = '.read.ew';
      for (const [url, spelling, family] of [['#t2.38.4', 'spare', 'spare (scanty)'], ['#t2.52.10', 'line', 'line']]) {
        if (await q.hash() !== url) await q.go(url);
        await q.idle();
        const word = q.p.locator(`${read} [data-fam="${head(family)}"]`).filter({ hasText: new RegExp(`^${spelling}$`, 'i') });
        ok(`${url}: printed ${spelling} is a visible ${family} control`, await word.first().isVisible());
      }
      await q.go('#t2.53.12'); await q.idle();
      const body = q.p.locator(read);
      const regard = body.locator(`[data-fam="${head('regard (in regard to)')}"]`).filter({ hasText: /^regard$/i });
      ok('T2 prints in regard to and indexes regard in its own sense', /in regard to health reform/i.test(await body.innerText()) && await regard.first().isVisible());
      await q.go('#t2.2.19'); await q.idle();
      ok('T2 incoming reply is excluded while the surviving text and source note are visible', /dated at Denmark, April 11, 1868/i.test(await body.innerText()) && !/Yours of the 23d ult/i.test(await body.innerText()) && /separately authored incoming letter/i.test(await q.text('.fns')));
    } finally { await q.done(); }
  },
  async t3office() {
    if (!LIB.vols.some(v => v.id === 'T3')) return;
    const q = await open('#t3.1.28');
    try {
      await q.idle();
      const body = q.p.locator('.read.ew');
      const office = body.locator(`[data-fam="${head('office (place of business)')}"]`).filter({ hasText: /^Office$/ });
      same('T3 publishing office has three corrected visible controls', await office.count(), 3);
      ok('T3 printing office remains printed in context', /Office, in Rochester/.test(await body.innerText()));
      await q.go('#t3.53.47'); await q.idle();
      ok('T3 Black Hawk dateline remains a reader note', /Black Hawk, Colorado, Aug\. 12, 1873/.test(await q.text('.fns')));
    } finally { await q.done(); }
  },
  async offExactWord() {
    const k = head('whet'), holders = HERS.filter(s => k >= 0 && uses(k, [s]));
    if (!holders.length || uses(k, both)) return;
    const q = await open('#' + ids([...both, ...holders]) + '-');
    try {
      await q.idle();
      const suggestion = re => q.p.locator('#sug [role="option"] b').filter({ hasText: re });
      await q.p.fill('#q', 'whet');
      const whet = suggestion(/^whet$/i);
      await whet.waitFor({ state: 'visible', timeout: 5000 });
      ok('a selected exact whet result appears', await whet.isVisible());
      await q.p.fill('#q', ''); await q.set(both); await q.idle();
      await q.p.fill('#q', 'whet');
      await q.p.waitForFunction(() => /Not in the books you have turned on/.test(document.querySelector('#sugmsg')?.textContent || ''), null, { timeout: 5000 });
      ok('unselected exact whet reports the disabled books', /Not in the books you have turned on/.test(await q.text('#sugmsg')));
      await q.p.fill('#q', 'whether');
      const whether = suggestion(/^whether$/i);
      await whether.waitFor({ state: 'visible', timeout: 5000 });
      ok('the Bible offers the exact word whether without a search message', await whether.isVisible() && !await q.p.isVisible('#sugmsg'));
    } finally { await q.done(); }
  },
  async t4words() {
    if (!LIB.vols.some(v => v.id === 'T4')) return;
    const q = await open('#t4.27.10');
    try {
      for (const [url, spelling, family] of [
        ['#t4.27.10', 'standard', 'standard (banner)'],
        ['#t4.36.35', 'tenderer', 'tender'],
        ['#t4.76.9', 'lay', 'lay'],
        ['#t4.33.5', 'will', 'will (purpose)']
      ]) {
        if (await q.hash() !== url) await q.go(url);
        await q.idle();
        const word = q.p.locator(`.read.ew [data-fam="${head(family)}"]`).filter({ hasText: new RegExp(`^${spelling}$`, 'i') });
        ok(`${url}: printed ${spelling} links to ${family}`, await word.first().isVisible());
      }
      await q.go('#t4.73.15'); await q.idle();
      ok('T4 retains the witnessed reading of Psalm 128', /thou shalt meet the labor/i.test(await q.text('.read.ew')));
      await q.go('#t4.52.24'); await q.idle();
      ok('T4 preserves the separately printed stanza attribution as a reader note', /Thomas Kelly/i.test(await q.text('.fns')));
    } finally { await q.done(); }
  },
  async t5source() {
    if (!LIB.vols.some(v => v.id === 'T5')) return;
    const q = await open('#t5.54.18');
    try {
      await q.idle();
      const par = q.p.locator('.read.ew');
      ok('T5 preserves “seeing that ye know these things before”', /seeing that ye know these things before/i.test(await par.innerText()));
      const seeing = par.locator('[data-fam]').filter({ hasText: /^seeing$/i });
      same('T5 causal seeing is indexed only under seeing (since)', await seeing.evaluateAll(L => L.map(e => +e.dataset.fam)), [head('seeing (since)')]);
      await q.go('#t5.32.21'); await q.idle();
      ok('T5 Wilcox credit stays visible as a reader note', /Carlos Wilcox/i.test(await q.text('.fns')));
      await q.go('#t5.73.25'); await q.idle();
      ok('T5 Sawyer credit stays visible as a reader note', /Caroline M\. Sawyer/i.test(await q.text('.fns')));
      await q.go('#t5.63.1'); await q.idle();
      ok('T5 Your Reasonable Service remains a public paragraph route', /Your Reasonable Service/i.test(await q.text()));
    } finally { await q.done(); }
  },
  async t9source() {
    if (!LIB.vols.some(v => v.id === 'T9')) return;
    const q = await open('#t9.33.13');
    try {
      await q.idle();
      const cite = q.p.locator('.read.ew button.cite[data-was="printed as Matt. 11:20-30"]');
      ok('T9 retains the witnessed Matthew label while the reader identifies the actual opening verse', await cite.first().isVisible() && /open Matthew\s+11:28/i.test(await cite.first().getAttribute('aria-label')));
      await cite.first().click(); await q.idle();
      ok('T9 printed Matthew label opens verse 28, not verse 20', /^Matthew\s+11:28$/i.test(await q.text('#body h1')));
      await q.go('#t9.11.4'); await q.idle();
      ok('T9 damaged line-end reading is restored only in context', /felt the burden, but in comparison/i.test(await q.text('.read.ew')));
      await q.go('#t9.26.2'); await q.idle();
      const issue = q.p.locator(`.read.ew [data-fam="${head('number (issue)')}"]`).filter({ hasText: /^number$/i });
      ok('T9 a recent number in a periodical uses the issue sense', await issue.first().isVisible());
      await q.go('#t9.37.8'); await q.idle();
      ok('T9 final reader chapter remains accessible', /The Reward of Earnest Effort/i.test(await q.text()));
    } finally { await q.done(); }
  },
  async mbSource() {
    if (!LIB.vols.some(v => v.id === 'MB')) return;
    const q = await open('#mb.2.23');
    try {
      await q.idle();
      const cites = label => q.p.locator(`.read.ew button.cite[data-was="printed as ${label}"]`);
      const john = cites('John 17:40');
      ok('MB discloses the printed John reference and opens John 17:4', await john.first().isVisible() && /open John\s+17:4\b/i.test(await john.first().getAttribute('aria-label')));
      await john.first().click(); await q.idle();
      ok('MB printed John 17:40 opens the actual verse in the reader', /^John\s+17:4$/i.test(await q.text('#body h1')));
      await q.go('#mb.3.36'); await q.idle();
      ok('MB keeps the first Jude citation and swaps only the two misplaced labels', await q.p.locator('.read.ew button.cite').count() === 3 && /open Revelation\s+12:10/i.test(await cites('Jude 9').first().getAttribute('aria-label')) && /open Jude\s+(?:1:)?9/i.test(await cites('Revelation 12:10').first().getAttribute('aria-label')));
      await q.go('#mb.2.70'); await q.idle();
      const prose = await q.text('.read.ew');
      ok('MB p. 46 prose continues without the plate caption or credit', /fiery furnace for His sake/i.test(prose) && !/Gabriel Max/i.test(prose));
      await q.go('#mb.6.69'); await q.idle();
      ok('MB keeps the lines introduced by the author as a quotation', /With Him surviveth all/i.test(await q.text('.read.ew')));
      const buildings = family => q.p.locator(`.read.ew [data-fam="${head(family)}"]`).filter({ hasText: /^building$/i });
      ok('MB 6.69 indexes both structures as buildings', await buildings('building').count() === 2);
      await q.go('#mb.6.70'); await q.idle();
      ok('MB 6.70 the erected structure is a building', await buildings('building').count() === 1);
      await q.go('#mb.6.65'); await q.idle();
      ok('MB retains the actual action of building in the verb family', await buildings('build').count() === 2);

    } finally { await q.done(); }
  },
  async tmSource() {
    if (!LIB.vols.some(v => v.id === 'TM')) return;
    const q = await open('#tm.22.4');
    try {
      await q.idle();
      ok('TM keeps the original author prose at the contributor boundary', /Let the language of the soul be/i.test(await q.text('.read.ew')));
      ok('TM preserves the Wesley attribution as a reader note', /Charles Wesley/i.test(await q.text('.fns')));
      await q.go('#tm.23.1'); await q.idle();
      ok('TM keeps the following independent author article', /Idleness/i.test(await q.text('#body')));
      await q.go('#tm.55.6'); await q.idle();
      ok('TM restores the visibly printed word boundary without changing its wording', /What a work!/i.test(await q.text('.read.ew')));
      await q.go('#tm.52.13'); await q.idle();
      const undefinedPerson = q.p.locator('.read.ew');
      ok('TM preserves “Surely one intrusted”', /Surely one intrusted/i.test(await undefinedPerson.innerText()));
      const indefiniteOne = undefinedPerson.locator('[data-fam]').filter({ hasText: /^one$/i });
      same('TM indefinite one is indexed only under one (pronoun)', await indefiniteOne.evaluateAll(L => L.map(e => +e.dataset.fam)), [head('one (pronoun)')]);
      await q.go('#tm.29.12'); await q.idle();
      ok('TM cardinal one stays mapped in “one taper”', await q.p.locator(`.read.ew [data-fam="${head('one')}"]`).filter({ hasText: /^one$/i }).first().isVisible());
      await q.go('#tm.73.1'); await q.idle();
      ok('TM final author article remains reachable', /The Victorious Life/i.test(await q.text('#body')));
    } finally { await q.done(); }
  },
  async feSource() {
    if (!LIB.vols.some(v => v.id === 'FE')) return;
    const q = await open('#fe.72.1');
    try {
      await q.idle();
      const thisRef = q.p.locator('.read.ew button.cite');
      ok('FE starts after W. C. White’s editorial introduction and links the written-out author phrase', /^I will read/i.test(await q.text('.read.ew')) && await thisRef.first().isVisible() && /open 2\s+Corinthians\s+6\b/i.test(await thisRef.first().getAttribute('aria-label')));
      await thisRef.first().click(); await q.idle();
      ok('FE printed chapter phrase opens the start of the actual Bible chapter', /^2 Corinthians\s+6:1$/i.test(await q.text('#body h1')));
      await q.go('#fe.69.12'); await q.idle();
      const school = q.p.locator(`.read.ew [data-fam="${head('San Fernando')}"]`).filter({hasText: /^San Fernando$/});
      ok('Both parts of San Fernando open one place', await school.count() === 1);
      await q.go('#t1.59.8'); await q.idle();
      const command = q.p.locator(`.read.ew [data-fam="${head('read')}"]`).filter({hasText: /^Read$/});
      ok('Read has its own map beside the verse link', await command.first().isVisible() && /^1\s+Tim/.test(await q.p.locator('.read.ew .cite').first().innerText()));
      await q.go('#gc.19.26'); await q.idle();
      const refs = await q.p.locator('.read.ew .cite').allInnerTexts();
      ok('Two separate reference links around the conjunction', refs.some(s => /^Dan\.\s+8:14/.test(s)) && refs.some(s => /^Rev\.\s+14:7/.test(s)));
      await q.go('#fe.19.32'); await q.idle();
      ok('FE retains the witnessed spacing on the continuation page', /bring them up as they ought to go/i.test(await q.text('.read.ew')));
      await q.go('#fe.20.10'); await q.idle();
      ok('FE retains the short page 166 continuation', /with the Scriptures\.$/i.test(await q.text('.read.ew')));
      await q.go('#fe.47.18'); await q.idle();
      ok('FE retains the short page 389 continuation', /received in our schools\.$/i.test(await q.text('.read.ew')));
      await q.go('#fe.60.16'); await q.idle();
      ok('FE retains Son rather than importing the early periodical’s Sun', /Son of Righteousness/i.test(await q.text('.read.ew')));
      await q.go('#fe.3.7'); await q.idle();
      const duty = q.p.locator('.read.ew');
      ok('FE prints minute men with its original space and indexes the one compound', /minute men, faithful sentinels/i.test(await duty.innerText()) && await duty.locator(`[data-fam="${head('minuteman')}"]`).count() === 1);
      ok('FE the adjacent men is not counted twice, while men and women later stays indexed', await duty.locator('[data-fam]').filter({ hasText: /^men$/i }).count() === 1);
      await q.go('#fe.16.1'); await q.idle();
      const reference = q.p.locator('.read.ew');
      const regard = reference.locator(`[data-fam="${head('regard (in regard to)')}"]`).filter({ hasText: /^regard$/i });
      ok('FE prints in regard to and indexes regard in its own sense', /in regard to the occurrences/i.test(await reference.innerText()) && await regard.count() === 1);
      await regard.click({ timeout: 5000 });
      same('clicking regard selects that word in the current paragraph', await q.p.evaluate(() => {
        const { st } = __galaxy;
        return [st.view, st.w?.head, st.w?.cnt.get(st.verse), st.burst];
      }), ['verse', 'regard (in regard to)', 1, true]);
      await q.go('#fe.74.11'); await q.idle();
      ok('FE final signed article stops before the further-reading list', /duty to say these things\.$/i.test(await q.text('.read.ew')));
    } finally { await q.done(); }
  },
  async mypSource() {
    if (!LIB.vols.some(v => v.id === 'MYP')) return;
    const q = await open('#myp.1.8');
    try {
      await q.idle();
      ok('MYP printed contribution credit remains readable, outside the paragraph word map', /Youth’s Instructor, November 21, 1911/i.test(await q.text('.fns')) && !/November 21, 1911/i.test(await q.text('.read.ew')));
      await q.go('#myp.i.1'); await q.idle();
      ok('MYP Roman section address opens its author-attributed selection with credit', /God’s Purpose for the Youth/i.test(await q.text('#body')) && /Gospel Workers/i.test(await q.text('.fns')));
      for (const [loc, omitted] of [['93.4',/last message for our young people/i],['114.3',/Addressed to two young men/i],['149.3',/From a personal testimony/i]]) {
        await q.go(`#myp.${loc}`); await q.idle();
        ok(`MYP ${loc} retains the author text without its separate compiler footer`, (await q.text('.read.ew')).length > 50 && !omitted.test(await q.text('#body')));
      }
      for (const [loc, spelling, family] of [['98.3', 'invest', 'invest'], ['123.2', 'means', 'means (money)']]) {
        await q.go(`#myp.${loc}`); await q.idle();
        const word = q.p.locator(`.read.ew [data-fam="${head(family)}"]`).filter({ hasText: new RegExp(`^${spelling}$`, 'i') });
        ok(`MYP ${loc}: printed ${spelling} links to financial family ${family}`, await word.first().isVisible());
      }
      await q.go('#myp.157.8'); await q.idle();
      ok('MYP final printed author text and its separate source credit both remain', /will be only its beginning/i.test(await q.text('.read.ew')) && /Patriarchs and Prophets/i.test(await q.text('.fns')));
    } finally { await q.done(); }
  },
  async afuSource() {
    if (!LIB.vols.some(v => v.id === 'AFU')) return;
    const q = await open('#afu.1.1');
    try {
      await q.idle();
      ok('AFU starts the March address with White’s own words', /^As we were coming from Los Angeles/i.test(await q.text('.read.ew')));
      await q.go('#afu.1.13'); await q.idle();
      ok('AFU March address retains its witnessed closing quotation', /unto the end of the world/i.test(await q.text('.read.ew')));
      await q.go('#afu.2.1'); await q.idle();
      ok('AFU April address starts after the separate reporter introduction', /^There are lessons in this chapter that we have not yet learned/i.test(await q.text('.read.ew')));
      await q.go('#afu.2.15'); await q.idle();
      const ref=q.p.locator('.read.ew button.cite[aria-label*="sixth chapter of Matthew" i]');
      ok('The written chapter stays readable with a clickable preposition', /sixth chapter of Matthew/i.test(await q.text('.read.ew')) && await q.p.locator(`.read.ew [data-fam="${head('of')}"]`).first().isVisible());
      ok('AFU retains the reference in White’s own address', await ref.first().isVisible() && /open Matthew\s+6\b/i.test(await ref.first().getAttribute('aria-label')));
      await ref.first().click(); await q.idle();
      ok('AFU visible reference opens Matthew 6 in the reader', /^Matthew\s+6:1$/i.test(await q.text('#body h1')));
      await q.go('#afu.2.22'); await q.idle();
      ok('AFU April address preserves the final prayer', /May God bless you every one, is my prayer/i.test(await q.text('.read.ew')));
      await q.shelf(true);
      ok('AFU is shelved separately under Supplemental Pamphlets', LIB.vols.find(v => v.id === 'AFU').g === 'supp' && /Supplemental Pamphlets/i.test(await q.text('#shelf')));

    } finally { await q.done(); }
  },
  async masonDash() {
    if (!LIB.vols.some(v => v.id === 'T9')) return;
    const q = await open('#t9-');
    try {
      await q.idle();
      for (const term of ['Mason–Dixon line', 'Mason-Dixon line', 'Mason Dixon line']) {
        await q.p.fill('#q', term);
        const option = q.p.locator('#sug [role="option"] b').filter({hasText: /^Mason–Dixon line$/i}).first();
        await option.waitFor({state:'visible',timeout:6000});
        ok(`${term}: search shows the named head with printed punctuation`, await option.isVisible());
      }
    } finally { await q.done(); }
  },
  async hsSource() {
    if (!LIB.vols.some(v => v.id === 'HS')) return;
    const q = await open('#hs.1.1');
    try {
      await q.idle();
      ok('HS opens the attributed Practical Addresses, not the earlier collective matter', /^Dear brethren and sisters/i.test(await q.text('.read.ew')));
      await q.go('#hs.9.15'); await q.idle();
      ok('HS draws a distinction between White’s lighthouse framing and the omitted quoted story', /Christians may learn a lesson/i.test(await q.text('.read.ew')) && /quoted lighthouse story.*omitted/i.test(await q.text('.fns')));
      await q.go('#hs.15.7'); await q.idle();
      ok('HS within-paragraph Luther cut carries a separate reader note', /Luther’s letter to Spalatin.*omitted/i.test(await q.text('.fns')));
      await q.go('#hs.22.34'); await q.idle();
      ok('HS White author note is visible but not added to her main text', /both French and English/i.test(await q.text('.read.ew')) && /misstatements of my position/i.test(await q.text('.fns')) && !/Notwithstanding the fact that his misstatements/i.test(await q.text('.read.ew')));
      await q.go('#hs.26.21'); await q.idle();
      ok('HS stops at White’s final witnessed prose', /the faith of martyrs\.$/i.test(await q.text('.read.ew')));
      await q.shelf(true);
      ok('HS sits on separate supplemental shelf after AFU', LIB.vols[LIB.vols.findIndex(v => v.id === 'HS') - 1]?.id === 'AFU' && /Supplemental Early Selections/i.test(await q.text('#shelf')));
    } finally { await q.done(); }
  },
  async stb1Source() {
    if (!LIB.vols.some(v => v.id === 'STB1')) return;
    const q = await open('#stb1.1.1');
    try {
      await q.idle();
      ok('Series B No. 1 opens at its own 1903 author dateline', /St. Helena, Cal., June 25, 1903/.test(await q.text('.read.ew')));
      await q.go('#stb1.4.16'); await q.idle();
      const cite = q.p.locator('.read.ew button.cite[data-was="printed as Rev. 14:16"]');
      ok('Series B discloses the printed 14:16 label and opens Revelation 14:6', await cite.first().isVisible() && /open Revelation\s+14:6\b/i.test(await cite.first().getAttribute('aria-label')));
      await q.go('#stb1.6.15'); await q.idle();
      ok('Series B No. 1 ends in the witnessed final advice, not its facing No. 2', /aim high in all his plans.*hearts of those with whom they associate\.$/i.test(await q.text('.read.ew')));
      await q.shelf(true);
      ok('Series B No. 1 follows HS in its own shelf without moving AFU', LIB.vols.slice(LIB.vols.findIndex(v => v.id === 'STB1') - 2, LIB.vols.findIndex(v => v.id === 'STB1') + 1).map(v => v.id).join(',') === 'AFU,HS,STB1' && /Supplemental Series B Pamphlets/i.test(await q.text('#shelf')));
    } finally { await q.done(); }
  },
  async stb3Source() {
    const ST = LIB.vols.find(v => v.id === 'STB3');
    if (!ST) return;
    const q = await open('#stb3.1.1');
    try {
      await q.idle();
      ok('STB3 opens at the first traceable White paragraph', /Places that have been neglected are now to receive attention/i.test(await q.text('.read.ew')));
      await q.go('#stb3.5.23'); await q.idle();
      const cite = q.p.locator('.read.ew button.cite');
      ok('STB3 leaves the witnessed Isaiah wording visible', /fifty-fifth and sixty-sixth chapters of Isaiah/i.test(await q.text('.read.ew')));
      same('STB3 opens the Isaiah 55–56 range, not chapter 66', [await cite.first().getAttribute('data-ref'), await cite.first().getAttribute('data-to')], ['18741', '18765']);
      await q.go('#stb3.6.26'); await q.idle();
      ok('STB3 closes at White’s signature, before Irwin’s material', /^Ellen G\. White\.$/i.test(await q.text('.read.ew')));
      await q.shelf(true);
      ok('STB3 follows STB1 under the same isolated Series B shelf and discloses scope', ST.g === 'suppseries' && LIB.vols.at(-2).id === 'STB1' && LIB.vols.at(-1).id === 'STB3' && /White-only selection/.test(ST.ed) && /Supplemental Series B Pamphlets/i.test(await q.text('#shelf')));
    } finally { await q.done(); }
  },
  /* An incoming paragraph link can be superseded by the reader before either book has loaded. */
  async pending() {
    const wanted = HERS.find(s => S[s].id === 'mh') ?? s1, other = HERS.find(s => S[s].id === 'ct') ?? s2;
    const a = gate(), b = gate(), site = await serve(f => f === file(wanted) ? a : f === file(other) ? b : null), q = await open('', { site });
    try {
      await q.go(`#${ids([0, 1, wanted, other])}-${S[wanted].id}.1.1`);
      await q.p.waitForFunction(() => __galaxy.st.view === 'verse' && __galaxy.busy.size === 2);
      await q.shelf(true); same('pending books in the shelf heading', await q.text('[data-loading]'), 'Loading 2 books');
      await q.turn(wanted); same('only books still on count as pending', await q.text('[data-loading]'), 'Loading 1 book');
      const hash = await q.hash(); same('turning off the pending paragraph goes home', [(await q.st()).view, (await q.st()).on], ['home', `0,1,${other}`]);
      a.release(); await q.p.waitForFunction(s => __galaxy.EN.has(s), wanted); b.release(); await q.idle(450);
      same('the shelf count clears when ready', await q.text('[data-loading]'), '');
      const st = await q.st(), keep = [0, 1, other];
      same('a late download cannot reopen a dismissed paragraph or save it again', [st.view, st.on, st.sky, await q.hash(), await q.p.evaluate(() => localStorage.getItem('galaxy-books'))], ['home', keep.join(), keep.join(), hash, ids(keep)]);
    } finally { a.release(); b.release(); await q.done(); site.close(); }
  },
  /* A zero is a count. While words are still being counted, keep the open list usable. */
  async drawer() {
    if (HERS.length <= 8) return;
    const s = HERS[0], hold = gate(), site = await serve(f => f === file(s) ? hold : null), q = await open('#love', { site }), { p } = q;
    try {
      await q.set([...both, ...HERS]); await p.click('#show-vols');
      const pending = `.browse [data-book="${s + 64}"] b`, chosen = HERS[1] + 64;
      await p.focus(`.browse [data-book="${chosen}"]`); same('pending volume is marked as loading', await q.text(pending), 'Loading');
      hold.release(); await q.idle();
      same('the count replaces loading without moving focus', [await q.text(pending), await p.evaluate(() => +document.activeElement.dataset.book)], [fmt(uses(head('love'), [s])), chosen]);
    } finally { hold.release(); await q.done(); site.close(); }
  },
  /* In a short window a long error message must leave both the list and the retry button within reach. */
  async fault() {
    const s = HERS.reduce((a, b) => title(a).length >= title(b).length ? a : b), id = S[s].id;
    let sick = true; const site = await serve(f => sick && f === file(s) ? { code: 503 } : null), q = await open(`#ot.nt.${id}-${id}.1.1`, { site, w: 568, h: 320, touch: true }), { p } = q;
    try {
      await q.idle(600); await q.shelf(true); ok('the failed book is named', (await q.text('.fault')).includes(title(s)));
      await p.tap('#shelf .find', { timeout: 3000 }); await p.fill('#shelf .find', id);
      const row = p.locator(`[data-src="${s}"]`); await row.scrollIntoViewIfNeeded({ timeout: 3000 });
      ok('a touch can reach the failed book', await row.evaluate(e => { const r = e.getBoundingClientRect(); return e.closest('.list').clientHeight >= r.height && e.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); }));
      await p.tap('#books'); await p.tap('#books');
      same('reopening the shelf starts at the top', await p.evaluate(() => document.querySelector('#shelf').scrollTop), 0);
      sick = false; await p.tap('[data-again]', { timeout: 3000 }); await q.idle(500);
      same('retry on the short screen opens the requested book', [(await q.st()).view, (await q.st()).book, await p.isVisible('.fault')], ['verse', s + 64, false]);
    } finally { await q.done(); site.close(); }
    if (HERS.length <= 8) return;
    const hold = gate(), lost = await serve(f => f === file(s) ? { gate: hold.gate, code: 503 } : null), drawer = await open('#love', { site: lost });
    try {
      await drawer.set([...both, ...HERS]); await drawer.p.click('#show-vols'); hold.release(); await drawer.idle(600);
      ok('Show all explains why a book disappeared', await drawer.p.isVisible('#shelf .browse') && (await drawer.toast()).includes(title(s)));
    } finally { hold.release(); await drawer.done(); lost.close(); }
  },
  /* Headings belong above the text, without being counted. A page number can recur in several booklets. */
  async headings() {
    const s = HERS.find(s => VOLS[s - 2].h?.length), part = HERS.find(s => vol(s).pt?.length);
    if (s == null && part == null) return;
    const q = await open('#' + ids([...both, ...new Set([s, part].filter(Boolean))])), { p } = q; await q.idle();
    if (s != null) {
      const [i, h] = VOLS[s - 2].h[0], v = S[s].from + i;
      await p.evaluate(v => __galaxy.goVerse(v), v);
      same('printed subheading above the paragraph', await p.locator('.subhead + .read').count(), 1);
      same('subheading and unaltered text', await p.evaluate(v => [document.querySelector('.subhead').textContent, __galaxy.EN.text(v)], v), [h, textOf(v)]);
      await p.evaluate(([b, at]) => __galaxy.goBook(b, false, false, { at }), [s + 64, D.chapOf[v]]);
      same('subheading in the chapter', await p.locator(`[data-verse="${v}"] .subhead`).textContent(), h);
    }
    if (part != null) {
      const v = vol(part), pages = new Map(); for (const [i, pg] of VOLS[part - 2].pg.entries()) {
        const name = v.pt.filter(([c]) => chapter(part, c) <= S[part].from + i).at(-1)?.[1];
        if (pg && name) (pages.get(pg) || pages.set(pg, new Set()).get(pg)).add(name);
      }
      const found = [...pages].find(([, L]) => L.size > 1);
      if (found) {
        const [pg, L] = found; await p.fill('#q', `${v.id} p ${pg}`);
        const t = await q.text('#sug'); for (const name of L) ok(`page ${pg} names ${name}`, t.includes(`${name}, page ${pg}`), t.slice(0, 200));
      }
    }
    await q.done();
  },
  /* 2. every view opened by its address: chapter, paragraph, word, in every volume */
  async address() {
    const rnd = random(5), q = await open(`#${S[s1].id}.1`); await q.idle(); same('a volume in the address is on beside the Bible', (await q.st()).on, `0,1,${s1}`); same('and is not remembered', await q.p.evaluate(() => localStorage.getItem('galaxy-books')), null);
    for (const s of HERS) { const V = vol(s), b = s + 64, C = V.c.map((n, c) => [n, c, V.ct[c][0]]).filter(x => x[0]);
      for (const [n, c, no] of [C[0], C[C.length - 1], C[Math.floor(rnd() * C.length)]]) { const id = `#${S[s].id}.${no || 'intro'}`, k = 1 + Math.floor(rnd() * n), star = chapter(s, c) + k - 1; await q.go(`${id}.${k}`); await q.idle(150); await q.p.waitForFunction(v => __galaxy.st.verse === v, star, { timeout: 4000 }).catch(() => {}); const st = await q.st(); same(`${id}.${k}: the paragraph`, [st.view, st.verse, st.book], ['verse', star, b]);
        const x = await q.text(), page = VOLS[s - 2].pg[star - S[s].from]; ok(`${id}.${k}: its book, chapter, page and words`, x.includes(`Ellen G. White, ${flat(V.t)}`) && x.includes(flat(V.ct[c][1])) && (!page || new RegExp(`[Pp]age ${page} ${V.pn ? 'in the numbering used today' : 'of the'}`).test(x)) && x.replace(/\s/g, '').includes(paragraphText(s, star)), x.slice(0, 260));
        await q.go(id); await q.p.waitForFunction(b => __galaxy.st.view === 'book' && __galaxy.st.book === b, b, { timeout: 4000 }).catch(() => {}); const s2 = await q.st(); same(`${id}: the chapter`, [s2.view, s2.book, s2.at], ['book', b, V.c.length > 1 ? D.chapStart[b] + c : s2.at]);
        if (c === 0 && V.c.length > 1) same(`${id}: first printed chapter on the axis`, await q.p.locator('#body .chs + .axis span').first().textContent(), no ? `Chapter ${no}` : 'Start');
      } }
    for (const s of HERS) { const M = VOLS[s - 2].n; if (!M) continue; const c0 = S[s].from, of = p => M.filter(x => x[0] === p), p = M.map(x => x[0]).reduce((a, b) => of(b).length > of(a).length ? b : a), star = c0 + p, c = D.chapOf[star]; await q.go(`#${S[s].id}.${vol(s).ct[c - D.chapStart[s + 64]][0] || 'intro'}.${star - D.verseStart[c] + 1}`); await q.p.waitForFunction(v => __galaxy.st.verse === v, star, { timeout: 4000 }).catch(() => {}); await wait(200);
      same(`${S[s].id}: the sources named in a paragraph, in their order, each with its number`, await q.p.evaluate(() => [[...document.querySelectorAll('.fns li')].map(x => x.textContent), [...document.querySelectorAll('.read sup.fn')].map(x => +x.textContent)]), [of(p).map(x => x[2]), of(p).map((_, i) => i + 1)]); }
    const unknown = HERS.find(s => VOLS[s - 2].pg.includes(0));
    if (unknown != null) {
      const v = S[unknown].from + VOLS[unknown - 2].pg.indexOf(0); await q.p.evaluate(v => __galaxy.goVerse(v), v);
      const line = await q.p.evaluate(v => __galaxy.ref(v), v); ok('an unknown page has no page zero', !/\b(?:page|p\.)\s*0\b/i.test(line + ' ' + await q.text('#body .sub')), line);
    }
    const V = vol(s1), last = Math.max(...V.ct.map(c => +c[0] || 0)), n1 = V.c[V.ct.findIndex(c => c[0] === '1')], miss = [[`#${S[s1].id}.${last + 1}.1`, `has no chapter ${last + 1}`], [`#${S[s1].id}.1.${n1 + 1}`, `has ${n1} paragraph`]]; for (const [h, say] of miss) { await q.go(h); await wait(500); ok(`${h}: says what is not there`, (await q.toast()).includes(say) && (await q.st()).book === s1 + 64, await q.toast()); } await q.done();
    const r = await open(`#twin-${ids([0, 1, s1, s2])}-grace`); await r.idle(); same('a word with sources', [(await r.st()).on, (await r.text()).split('\n').slice(0, 2)], [`0,1,${s1},${s2}`, ['Grace', reach(head('grace'), [0, 1, s1, s2])]]); await r.done();
    const x = await open(`#${ids([0, 1, s1])}.qqq-grace`); await x.idle(); same('an id that nobody knows is passed over', [(await x.st()).on, (await x.st()).word], [`0,1,${s1}`, 'Grace']); await x.done();
  },
  /* 3. what the page counts, for any choice of sources, against a count that uses none of its code */
  async counts() {
    const rnd = random(23), pick = L => L[Math.floor(rnd() * L.length)], q = await open(`#${ids(S.map((_, s) => s))}`, { h: 1400 }); await q.idle(); const words = ['love', 'grace', 'moses', 'sabbath', 'steal', 'papacy'].map(head).filter(k => k >= 0);
    for (let i = 0; i < 16; i++) { const L = S.map((_, s) => s).filter(() => rnd() < .5); if (!L.length) L.push(pick([0, 1, s1])); const k = i < words.length ? words[i] : pick(FAM.map((_, k) => k).filter(k => uses(k, L) > 2 && !/^(Jesus|Christ)$/.test(FAM[k].h))); if (!uses(k, L)) continue; await q.set(L); await q.idle(60); await q.p.evaluate(k => __galaxy.goWord(k), k); await wait(120);
      const name = `${FAM[k].h} in ${ids(L)}`, x = await q.text(), lines = x.split('\n'); same(`${name}: the sources`, [(await q.st()).on, (await q.st()).sky], [L.join(), L.join()]); ok(`${name}: total, verses, paragraphs`, x.includes(reach(k, L)), `${lines.slice(0, 3).join(' / ')}, expected ${reach(k, L)}`);
      const box = await q.p.evaluate(() => Object.fromEntries([...document.querySelectorAll('.split [data-side]')].map(e => [e.dataset.side, e.querySelector('b').textContent]))), want = { ...(L.includes(0) && { ot: fmt(uses(k, [0])) }), ...(L.includes(1) && { nt: fmt(uses(k, [1])) }), ...(L.some(s => s > 1) && { ew: fmt(uses(k, L.filter(s => s > 1))) }) }; if (Object.keys(want).length > 1) same(`${name}: the boxes`, box, want); // one source alone has no boxes
      for (;;) { const more = q.p.locator('#panel [data-all]'); if (!await more.count()) break; await more.first().click(); } const rows = await q.p.evaluate(() => [...document.querySelectorAll('#panel [data-book]')].map(e => [+e.dataset.book, e.innerText.match(/[\d,]+\s*$/)?.[0].trim()])); for (const s of L.filter(s => s > 1)) same(`${name}: the row of ${title(s)}`, rows.find(r => r[0] === s + 64)?.[1], uses(k, [s]) ? fmt(uses(k, [s])) : undefined); ok(`${name}: no row of a book that is off`, rows.every(([b]) => L.includes(b < 39 ? 0 : b < 66 ? 1 : b - 64)));
      if (want.ew && want.ew !== '0' && Object.keys(want).length > 1) { await q.p.click('[data-side=ew]'); await wait(80); const y = await q.text(); ok(`${name}: only by Ellen White`, y.includes(reach(k, L.filter(s => s > 1))), y.slice(0, 200)); await q.p.click('[data-side=ew]'); } }
    await q.done();
  },
  /* 4. the switches: on, off, the last one, a bar whose book is off, a chosen original word whose Testament goes */
  async off() {
    const q = await open(); same('without her books the root has no .lib', await q.p.evaluate(() => document.documentElement.classList.contains('lib')), false); await q.shelf(true); for (const s of [s1, s2]) await q.turn(s); await q.idle(); let s = await q.st(); same('two volumes on, and in the sky', [s.on, s.sky, s.shape], [`0,1,${s1},${s2}`, `0,1,${s1},${s2}`, 'twin']); same('the switches say so', await q.p.evaluate(() => [...document.querySelectorAll('[role=switch]')].filter(e => e.getAttribute('aria-checked') === 'true').map(e => +e.dataset.src)), [0, 1, s1, s2]);
    same('it is remembered', await q.p.evaluate(() => localStorage.getItem('galaxy-books')), ids([0, 1, s1, s2])); for (const x of [0, 1, s2]) await q.turn(x); await wait(250); s = await q.st(); same('one volume alone', [s.on, s.sky], [`${s1}`, `${s1}`]); await q.turn(s1); await wait(100); same('one book stays on', [(await q.st()).on, /One book must stay on\./.test(await q.text('#shelf'))], [`${s1}`, true]);
    await q.turn(1); await wait(200); await q.shelf(false); await q.p.evaluate(() => document.querySelector('#bars [data-book="0"]').click()); await wait(500); s = await q.st(); same('the bar of a book that is off turns its Testament on', [s.on, s.sky, s.view, s.book], [`0,1,${s1}`, `0,1,${s1}`, 'book', 0]);
    /* stars that are off cannot be picked: anywhere on the screen, with a wide reach, from several places */
    for (const L of [[0], [1], [s1], [0, 1, s2], [1, s1, s2]]) { await q.set(L); await q.idle(300); for (const at of ['home', 'book']) { const wrong = await q.p.evaluate(([b, L, at]) => { const { S, D } = __galaxy; if (at === 'home') S.home(0); else S.flyBook(b, 0); return new Promise(z => setTimeout(() => { const bad = new Set(); let n = 0; for (let x = 20; x < innerWidth; x += 90) for (let y = 20; y < innerHeight; y += 80) for (const r of [30, 4000]) { const v = S.pick(x, y, r, false); if (v < 0) continue; n++; if (!L.includes(D.srcOf[v])) bad.add(D.sources[D.srcOf[v]].id); } z([n > 0, [...bad]]); }, 250)); }, [D.bookOf[S[L[0]].from], L, at]); same(`${ids(L)}, ${at}: only stars that are on are picked`, wrong, [true, []]); } }
    /* and not while they fly away, either */
    { const m = await open(`#${ids([0, 1, s1, s2])}`, { motion: true }); m.name = 'stars on the move'; await m.idle(); await m.p.waitForFunction(() => !__galaxy.S.flying && !__galaxy.S.morphing, null, { timeout: T }); for (const L of [[s1, s2], [0, 1], [1, s1]]) { const [n, wrong] = await m.p.evaluate(async L => { const { S, D, setOn } = __galaxy, bad = new Set(); let n = 0; setOn(L); for (let i = 0; i < 14; i++) { for (let x = 380; x < innerWidth; x += 60) for (let y = 60; y < innerHeight; y += 60) { const v = S.pick(x, y, 40, false); if (v < 0) continue; n++; if (!L.includes(D.srcOf[v])) bad.add(D.sources[D.srcOf[v]].id); } await new Promise(z => setTimeout(z, 60)); } return [n, [...bad]]; }, L); same(`${ids(L)}: a star that is leaving is not picked`, [n > 0, wrong], [true, []]); await m.p.waitForFunction(() => !__galaxy.S.flying && !__galaxy.S.morphing, null, { timeout: T }); } await m.done(); }
    /* an original word chosen in the Words tab */
    await q.set([0, 1, s1]); await q.idle(100); await q.p.evaluate(k => __galaxy.goWord(k), head('love')); await q.p.click('[data-tab=orig]'); const orig = await q.p.evaluate(() => __galaxy.st.w.orig.map((o, i) => [i, o.key, o.lang])), heb = orig.find(o => o[2] === 'Hebrew'), grk = orig.find(o => o[2] === 'Greek'), chosen = () => q.p.evaluate(() => { const o = __galaxy.st.w.orig[__galaxy.st.org]; return o ? o.key : null; });
    for (const [o, gone, name] of [[heb, 1, 'Hebrew'], [grk, 0, 'Greek']]) { await q.p.click(`[data-org="${o[0]}"]`); await wait(100); same(`${name} word chosen`, await chosen(), o[1]); await q.set([1 - gone, s1]); await wait(250); same(`${name} word: still the same one when the other Testament goes`, await chosen(), o[1]); await q.set([0, 1, s1]); await wait(200); same(`${name} word: and when it comes back`, await chosen(), o[1]); await q.set([gone, s1]); await wait(250); same(`${name} word: dropped with its own Testament`, await chosen(), null); await q.set([0, 1, s1]); await wait(200); await q.p.evaluate(k => __galaxy.goWord(k), head('love')); await q.p.click('[data-tab=orig]'); }
    /* a word that only her books have, when they go: the first page; by a link: where it is, and a way to turn that on */
    await q.set([0, 1, s1]); await q.idle(50); await q.p.evaluate(k => __galaxy.goWord(k), rare); await q.set(both); await wait(300); same('a word that is gone gives way to the first page', (await q.st()).view, 'home');
    await q.p.evaluate(k => __galaxy.goWord(k), rare); await wait(200); const y = await q.text(); ok('a word that is off says where it is', y.includes(flat(title(s1))) && !/\b0 (times|books)/.test(y), y); await q.p.click('#body .cta'); await q.idle(); same('and the button brings it', [(await q.st()).on, (await q.text()).includes(total(rare, [s1]))], [`0,1,${s1}`, true]); await q.done();
  },
  /* 5. Hebrew and Greek stay what they are when her books are on */
  async original() {
    const all = ids([0, 1, s1, s2]), see = async h => { const q = await open(h); await q.idle(600); const r = { page: (await q.text()).replace(/\n?(Lines from her|About Ellen White)[\s\S]*/, ''), n: await q.p.evaluate(() => [__galaxy.IX.families, __galaxy.st.w?.total, __galaxy.st.w?.verses, __galaxy.st.w?.cnt.size, Math.max(-1, ...(__galaxy.st.w?.cnt.keys() || []))]), verses: await q.p.evaluate(() => __galaxy.TXT.length), typed: [] }; for (const t of ['love', 'king', 'john 3:16']) { await q.p.fill('#q', t); await wait(150); r.typed.push(await q.text('#sug')); } await q.done(); return r; };
    for (const [lang, w] of [['heb', 'H157'], ['grk', 'agape']]) { const [a, b] = await Promise.all([see(`#${lang}-${w}`), see(`#${lang}-${all}-${w}`)]); same(`${lang}: the same counts with her books on`, b.n, a.n); same(`${lang}: the same head of the page`, b.page.split('\n').slice(0, 6), a.page.split('\n').slice(0, 6)); same(`${lang}: the text has the verses of the Bible and nothing after them`, [a.verses, b.verses], [N, N]); ok(`${lang}: no star past the Bible`, b.n[4] < N && b.n[4] >= 0, b.n[4]); ok(`${lang}: the same answers while typing, her chapters after them`, b.typed.every((x, i) => x.startsWith(a.typed[i])), JSON.stringify([b.typed, a.typed]).slice(0, 300)); }
    const q = await open(`#heb-${all}`); await q.idle(300); const v = S[s1].from + 3; await q.p.evaluate(v => __galaxy.goVerse(v), v); await wait(200); ok('a paragraph beside the Hebrew text', (await q.text()).includes(textOf(v).slice(0, 30)), (await q.text()).slice(0, 200)); await q.done();
  },
  /* 6. downloads that stall, break, are gone or refused: what is said, that nothing hangs, and that it can be tried again */
  async broken() {
    const K = [['stall', { stall: 1 }, 'Check your connection.', 'Try again'], ['server', { code: 503 }, 'Check your connection.', 'Try again'], ['gone', { code: 404 }, 'This page has been updated since you opened it. Reload it to open more books.', 'Reload'], ['cut', { cut: 1 }, 'This page has been updated since you opened it. Reload it to open more books.', 'Reload']];
    await many(K, async ([name, rule, say, button]) => { let sick = true; const site = await serve(f => sick && f === file(s1) ? rule : null), q = await open('', { site }); q.name = `download: ${name}`; await q.shelf(true); await q.turn(s1); await q.idle(700); const t = await q.text('#shelf .fault'); ok(`${q.name}: is said`, t.includes(say) && t.includes(button), t); same(`${q.name}: its galaxy is not there`, [(await q.st()).on, (await q.st()).sky], ['0,1', '0,1']); same(`${q.name}: nothing says “Loading”`, /Loading/.test(await q.text('#shelf')), false);
      sick = false; if (button === 'Try again') { await q.p.click('[data-again]'); await q.idle(500); } else { await q.turn(s1); await q.idle(500); } same(`${q.name}: comes at the second try`, [(await q.st()).on, (await q.st()).sky, await q.p.isVisible('.fault')], [`0,1,${s1}`, `0,1,${s1}`, false]); await q.done(); site.close(); });
    /* several at once: one line, one button */
    { let sick = true; const site = await serve(f => sick && f.startsWith(vol(s1).id) || sick && f.startsWith(vol(s2).id) ? { code: 503 } : null), q = await open('', { site }); q.name = 'two downloads fail'; await q.shelf(true); await q.turn(s1); await q.turn(s2); await q.idle(700); same('two fail: one line and one button', [(await q.text('#shelf .fault')).split('\n')[0], await q.p.locator('[data-again]').count()], ['2 books could not be loaded. Check your connection.', 1]); sick = false; await q.p.click('[data-again]'); await q.idle(); same('two fail: both come', (await q.st()).on, [0, 1, ...[s1, s2].sort((a, b) => a - b)].join()); await q.done(); site.close(); }
    /* a link outlives a failure: the address stays, and the second try carries it out */
    for (const [h, there] of [[`#${ids([0, 1, s1])}-${word}`, s => s.view === 'word' && s.word.toLowerCase() === word], [`#${S[s1].id}.1.2`, s => s.view === 'verse' && s.verse === chapter(s1, vol(s1).ct.findIndex(c => c[0] === '1')) + 1]]) { let sick = true, asked = 0; const site = await serve(f => sick && f === file(s1) ? { code: 503, wait: asked++ ? 1500 : 0 } : null), q = await open(h, { site }); await q.idle(800); same(`${h}: its book fails, the address stays, and it is asked for once`, [await q.hash(), (await q.st()).on, asked], [h, '0,1', 1]); ok(`${h}: and it is said`, /could not be loaded\. Check your connection\./.test(await q.toast()), await q.toast()); sick = false; await q.shelf(true); await q.p.click('[data-again]'); await q.idle(700); const s = await q.st(); ok(`${h}: the second try opens it`, there(s), JSON.stringify(s)); same(`${h}: at the same address`, await q.hash(), h); await q.done(); site.close(); }
  },
  /* 7. while a text is on its way */
  async slow() {
    await many([['word', q => q.p.evaluate(k => __galaxy.goWord(k), head('love'))], ['verse', q => q.p.evaluate(() => __galaxy.goVerse(26136))], ['home', () => 0]], async ([from, first]) => { const site = await serve(f => f === file(s1) ? { wait: 1600 } : null), q = await open('', { site }); q.name = `a link while on ${from}`; await first(q); await q.go(`#${ids([0, 1, s1])}-${word}`); await wait(300); const said = `${await q.text()} ${await q.toast()}`; ok(`${q.name}: waiting is said`, said.includes(`Loading ${flat(title(s1))}, then “${word}”`), said.slice(0, 200)); await q.idle(600); same(`${q.name}: carried out when the book is there`, [(await q.st()).view, (await q.st()).word.toLowerCase()], ['word', word]); await q.done(); site.close(); });
    { const site = await serve(f => f === file(s1) ? { wait: 1800 } : null), q = await open('', { site }); q.name = 'typing while a book comes'; await q.set([0, 1, s1]); await q.p.click('#q'); await q.p.keyboard.type(word); await wait(150); ok('typing: it says that the book is loading', /^Loading .* found in a moment\.$/.test(await q.text('#sugmsg')), await q.text('#sugmsg')); await q.p.fill('#q', ''); await q.p.keyboard.type('mercy s'); await q.idle(600); same('typing: what was typed is still there, and so is the cursor', await q.p.evaluate(() => [document.querySelector('#q').value, document.activeElement.id]), ['mercy s', 'q']); await q.done(); site.close(); }
    { const site = await serve(f => f === file(s1) ? { wait: 1200 } : f === file(s2) ? { wait: 2800 } : null), q = await open('', { site }); q.name = 'a book turned off while another loads'; await q.set([0, 1, s1, s2]); await wait(200); await q.set([0, 1, s1]); await q.p.waitForFunction(s => __galaxy.EN.has(s), s1, { timeout: T }); await wait(700); ok('turned off while loading: nothing waits any more', !/Loading/.test(await q.text()) && !await q.p.evaluate(() => document.querySelector('[data-wait]')), (await q.text()).slice(0, 200)); await q.idle(300); same('turned off while loading: it does not come on by itself', [(await q.st()).on, (await q.st()).sky], [`0,1,${s1}`, `0,1,${s1}`]); await q.done(); site.close(); }
    { const q = await open('', { before: () => { const no = () => { throw new DOMException('no', 'SecurityError'); }; Object.defineProperty(window, 'localStorage', { get: no }); } }); q.name = 'a browser that stores nothing'; await q.p.click('[data-shape=twin]'); await wait(300); await q.p.click('[data-shape=milkyway]'); await wait(300); await q.set([0, 1, s1]); await q.idle(700); same('nothing stored: a shape chosen by hand holds', (await q.st()).shape, 'milkyway'); await q.done(); }
  },
  /* A long title beside the two buttons must leave space to move to the next paragraph. */
  async arrows() {
    const s = HERS.reduce((a, b) => title(a).length >= title(b).length ? a : b), q = await open(`#${S[s].id}.${vol(s).ct[0][0] || 'intro'}.1`, { w: 568, h: 320, touch: true });
    await q.idle(); const next = q.p.locator('[data-step="1"]');
    ok('the next paragraph button fits beside the title', await next.evaluate(e => e.getBoundingClientRect().right <= document.querySelector('#side').getBoundingClientRect().right));
    await next.tap({ timeout: 3000 }); same('the next paragraph opens', (await q.st()).verse, S[s].from + 1); await q.done();
  },
  /* 8. small and odd screens: the top row in one line, tabs and boxes inside the panel */
  async screens() {
    const q = await open(`#${ids(S.map((_, s) => s))}-love`); await q.idle(); for (const word of ['love', 'Jesus']) {
      if (word === 'Jesus') { await q.go('#all--Jesus'); await q.p.waitForFunction(() => __galaxy.st.w?.name === 'Jesus'); }
      for (const [w, h] of [[320, 568], [360, 740], [390, 844], [560, 400], [568, 320], [667, 375], [720, 450], [768, 1024], [821, 900], [1024, 768], [1280, 720], [1440, 900], [1920, 1080]]) { await q.p.setViewportSize({ width: w, height: h });
        const flaws = () => q.p.evaluate(() => { const bad = [], R = e => e.getBoundingClientRect(), ink = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); }, top = ['books', 'lang', 'shape'].map(i => R(document.getElementById(i))), side = R(document.querySelector('#side')); if (document.documentElement.scrollWidth > innerWidth) bad.push('page'); top.forEach((r, i) => { if (r.left < 0 || r.right > innerWidth || i && r.left < top[i - 1].right) bad.push('top row ' + i); }); const tabs = [...document.querySelectorAll('#body .seg button')].map(ink); tabs.forEach((r, i) => { if (r.right > side.right || i && r.left < tabs[i - 1].right + 4) bad.push('tab ' + i); }); document.querySelectorAll('#body .split button').forEach((b, i) => { for (const e of b.children) if (ink(e).right > R(b).right || ink(e).bottom > R(b).bottom + 1 || R(b).right > side.right) bad.push('box ' + i); }); return bad; }); let bad; for (let i = 0; i < 20; i++) { await wait(150); if (!(bad = await flaws()).length) break; } same(`${word} at ${w}×${h}: nothing sticks out or overlaps`, bad, []);
      }
    } await q.done();
  },
};
/* several pages side by side, but not so many that a slow machine runs out of time */
async function many(L, fn, n = 4) { const rest = [...L]; await Promise.all(Array.from({ length: n }, async () => { while (rest.length) await fn(rest.shift()); })); }
const only = process.env.ONLY?.split(','), run = Object.entries(parts).filter(([k]) => !only || only.includes(k)), t0 = Date.now();
await many(run, async ([k, fn]) => { const t = Date.now(); try { await fn(); } catch (e) { ok(`part “${k}” ran to its end`, false, e.message.split('\n').slice(0, 6).join(' | ')); } if (process.env.TIMES) console.log(k, ((Date.now() - t) / 1000).toFixed(1) + ' s'); }, 4);
await browser.close(); good.close(); finish(`Pages opened in a browser in ${Math.round((Date.now() - t0) / 1000)} s.`);
