/* The library: the Bible, and Ellen G. White's books beside it. One numbering for all of them.
   A star is a verse of the Bible (0 … 31,101) or a paragraph of a book (from 31,102 on, in the order of the catalogue), whether or not its text is loaded.
   A “book” is one of the 66 books of the Bible (0 … 65) or one volume of the library (66 …). A “source” is what the visitor turns on and off, and what gets a galaxy of its own:
   0 = Old Testament, 1 = New Testament, 2 … = one volume each.
   createLayout(J, LIB): J = data/data.json, LIB = data/library/index.json (or null: the Bible alone) */
function createLayout(J, LIB) {
  const vols = LIB?.vols || [], books = [...J.books.slice(0, 66).map(b => ({ ...b })), ...vols.map(v => ({ n: v.t, r: v.s, c: v.c, ct: v.ct, vol: v }))];
  const bookLen = books.map(b => b.c.reduce((a, x) => a + x, 0)), n = bookLen.reduce((a, x) => a + x, 0), bible = J.books.slice(0, 66).reduce((a, b) => a + b.c.reduce((x, y) => x + y, 0), 0);
  const D = { n, ot: J.otVerses, bible, books, bookLen, chapStart: [], verseStart: [], bookOf: new Uint8Array(n), chapOf: new Uint16Array(n), srcOf: new Uint8Array(n), nChap: 0 };
  let v = 0, c = 0; books.forEach((b, i) => { D.chapStart.push(c); b.c.forEach(k => { D.verseStart.push(v); D.bookOf.fill(i, v, v + k); D.chapOf.fill(c, v, v + k); v += k; c++; }); }); D.nChap = c; D.chapStart.push(c); D.verseStart.push(v);
  /* sources: id as it stands in the address, books [from, to), stars [from, to), kind 0 = Old Testament, 1 = New Testament, 2 = Ellen G. White */
  const src = (id, n, b0, b1, kind) => ({ id, n, books: [b0, b1], from: D.verseStart[D.chapStart[b0]], to: D.verseStart[D.chapStart[b1]], kind });
  D.sources = [src('ot', 'Old Testament', 0, 39, 0), src('nt', 'New Testament', 39, 66, 1), ...vols.map((x, i) => ({ ...src(x.id.toLowerCase(), x.t, 66 + i, 67 + i, 2), vol: x }))];
  D.sources.forEach((s, i) => D.srcOf.fill(i, s.from, s.to));
  return D;
}
/* Texts of the library, fetched when they are first wanted. load('DA') -> { t: [paragraph], pg: [page], c: [[paragraph, position, length, label, [v0,v1,…]]], over: [paragraph,word,family,…], n: [[paragraph, position, printed note that names a book of history]] }
   load('words') -> the words the Bible index lacks. A file is asked for once; after a failure it can be asked for again. progress(id, 0..1) is called while it arrives.
   The names of the files hold a sum of their content, so an old page never gets a newer text. A failure says what happened in error.kind:
   'quiet' = nothing came for so long that it was given up, 'line' = no connection, 'gone' = the server has no such file any more (the page is older than the site),
   'broken' = what came is no text of ours, 'local' = the page was opened as a file, where a browser may not read other files */
function createLoader(LIB, base = 'books/', patience = 25000) {
  const asked = new Map(), failed = new Set(), file = id => id === 'words' ? LIB.words : LIB.vols.find(v => v.id === id), fail = (kind, why) => Object.assign(new Error(why), { kind });
  async function fetched(id, f, progress, anew) {
    if (location.protocol === 'file:') throw fail('local', f.file);
    const stop = new AbortController(); let quiet, given = false; const wait = () => { clearTimeout(quiet); quiet = setTimeout(() => { given = true; stop.abort(); }, patience); };
    try {
      wait(); let r = await fetch(base + f.file, { signal: stop.signal, cache: anew ? 'reload' : 'default' }); if ((r.status === 404 || r.status === 410) && !anew) { wait(); r = await fetch(base + f.file, { signal: stop.signal, cache: 'reload' }); } /* a browser may have kept an old “not found” */ if (!r.ok) throw fail(r.status === 404 || r.status === 410 ? 'gone' : 'line', `${f.file}: ${r.status}`);
      const parts = [], rd = r.body.getReader(); let got = 0; for (;;) { wait(); const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; progress?.(id, Math.min(1, got / f.bytes)); }
      const u = new Uint8Array(got); let at = 0; for (const p of parts) { u.set(p, at); at += p.length; } return u;
    } catch (e) { throw e.kind ? e : fail(given ? 'quiet' : 'line', `${f.file}: ${e.message}`); } finally { clearTimeout(quiet); }
  }
  async function get(id, progress, anew) {
    const f = file(id), own = document.getElementById('b-' + id), u = own ? Uint8Array.from(atob(own.textContent.trim()), c => c.charCodeAt(0)) : await fetched(id, f, progress, anew);
    let x; try { x = JSON.parse(u[0] === 0x1f && u[1] === 0x8b ? await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).text() : new TextDecoder().decode(u)); } catch (e) { throw fail('broken', `${f.file}: ${e.message}`); } // a server may already have unpacked it
    if (id === 'words' ? !Array.isArray(x?.fam) : x?.id !== id || x.t?.length !== f.c.reduce((a, k) => a + k, 0)) throw fail('broken', `${f.file} does not fit the list of books`); return x;
  }
  return { load(id, progress) { if (!asked.has(id)) asked.set(id, get(id, progress, failed.has(id)).catch(e => { asked.delete(id); failed.add(id); throw e; })); return asked.get(id); } };
}
