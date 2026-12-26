/* Bible galaxy: 3D scene. Every verse of the Bible and every paragraph of a volume beside it is a star; two shapes share the same stars.
   What can be turned on and off is a source: 0 Old Testament, 1 New Testament, 2 … one for each volume (see library.js).
   createScene(canvas, D, { shape, sources }) -> { setShape, setSources, setHits, setArcs, fly…, on, … } */
const TAU = Math.PI * 2, GOLDEN = 2.399963229728653;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
const smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = r => Math.sqrt(-2 * Math.log(1 - r() * 0.99999)) * Math.cos(TAU * r());

/* ---------- Shapes: where each chapter sits, and how the dust follows it ---------- */
const PITCH = 0.287, R0 = 15, R1 = 100;
function spiralArm(cx, cy, cz, tiltX, tiltZ, r0, r1, pitch, phase) {
  const sn = pitch / Math.hypot(1, pitch), len = (r1 - r0) / sn;
  const cX = Math.cos(tiltX), sX = Math.sin(tiltX), cZ = Math.cos(tiltZ), sZ = Math.sin(tiltZ);
  return { len, at(s, lat, up, out) {
    const r = r0 + s * sn, th = Math.log(r / r0) / pitch + phase, rr = r + lat;
    let x = rr * Math.cos(th), y = up, z = rr * Math.sin(th);
    let y1 = y * cX - z * sX, z1 = y * sX + z * cX; const x1 = x * cZ - y1 * sZ; y1 = x * sZ + y1 * cZ;
    out[0] = x1 + cx; out[1] = y1 + cy; out[2] = z1 + cz; return r;
  } };
}
const SHAPES = {
  milkyway: { label: 'Milky Way', arms: [
      { books: [0, 5], arm: spiralArm(0, 0, 0, 0, 0, R0, R1, PITCH, Math.PI * 1.5), w: 5.6 },
      { books: [5, 17], arm: spiralArm(0, 0, 0, 0, 0, R0, R1, PITCH, Math.PI), w: 5.6 },
      { books: [17, 39], arm: spiralArm(0, 0, 0, 0, 0, R0, R1, PITCH, Math.PI * .5), w: 6.2 },
      { books: [39, 66], arm: spiralArm(0, 0, 0, 0, 0, R0, R1, PITCH, 0), w: 5.6 }],
    thick: 1.5, home: { dist: 232, az: 0.42, pol: 0.86 }, span: [.75, .25],
    discs: [{ m: 4, pitch: PITCH, r0: R0, phase: 0, size: 100, pos: [0, 0, 0], rot: [0, 0], tint: [1, 1, 1] }] },
  twin: { label: 'Two galaxies', arms: [
      { books: [0, 17], arm: spiralArm(-54, -6, -14, .3, .2, 9, 72, .31, 2.4), w: 4.6 },
      { books: [17, 39], arm: spiralArm(-54, -6, -14, .3, .2, 9, 72, .31, 2.4 + Math.PI), w: 4.6 },
      { books: [39, 44], arm: spiralArm(66, 12, 22, .2, -.34, 6, 46, .33, .4), w: 3.4 },
      { books: [44, 66], arm: spiralArm(66, 12, 22, .2, -.34, 6, 46, .33, .4 + Math.PI), w: 3.4 }],
    thick: 1.2, home: { dist: 238, az: 0.1, pol: 0.8 }, span: [.52, .21],
    discs: [{ m: 2, pitch: .31, r0: 9, phase: 2.4, size: 72, pos: [-54, -6, -14], rot: [.3, .2], tint: [1.12, .95, .78] },
            { m: 2, pitch: .33, r0: 6, phase: .4, size: 46, pos: [66, 12, 22], rot: [.2, -.34], tint: [.78, .94, 1.18] }] },
};
const DUST = 72000, CLOUDS = 260, MOSTDUST = 90000, AWAY = 1e5; // AWAY: how high above the sky a star waits whose source is off, so nothing ever finds it by distance
/* chapters c0 … c1 of book b along an arm, from s on over a length of L. Each chapter is its own small spiral, verse 1 at the centre. */
function sow(D, b, c0, c1, arm, s, L, w, thick, grow, r, pos, chap) {
  const pad = Math.min(1.6 * grow, L * .1), chs = D.books[b].c, tmp = [0, 0, 0]; let ct = 0;
  for (let c = c0; c < c1; c++) ct += chs[c] + 8; let cs = s + pad; const span = L - pad * 2;
  for (let c = c0; c < c1; c++) {
    const n = chs[c], cl = span * (n + 8) / ct, ci = D.chapStart[b] + c, lane = ((c * .61803 + .37) % 1) * 2 - 1;
    const taper = chs.length < 3 ? .25 : 1, rad = Math.min(.27 * Math.sqrt(n), 2.4) * grow;
    arm.at(cs + cl / 2, lane * w * .8 * taper + gauss(r) * .9 * grow, gauss(r) * thick * .55, tmp); cs += cl;
    const cx = tmp[0], cy = tmp[1], cz = tmp[2]; chap[ci * 4] = cx; chap[ci * 4 + 1] = cy; chap[ci * 4 + 2] = cz; chap[ci * 4 + 3] = rad;
    const ax = (r() - .5) * 1.1, az = (r() - .5) * 1.1, ph = r() * TAU, v0 = D.verseStart[ci];
    for (let v = 0; v < n; v++) {
      const q = rad * Math.pow((v + .4) / n, .62), th = v * GOLDEN + ph, x = q * Math.cos(th), z = q * Math.sin(th), i = (v0 + v) * 3;
      pos[i] = cx + x; pos[i + 1] = cy + x * ax + z * az + gauss(r) * .05 * grow; pos[i + 2] = cz + z;
    }
  }
}
/* the middle of a book's stretch of arm, drawn towards the middle of its chapters, and how far it reaches from there */
function heart(D, b, chap, mid) {
  let mx = 0, my = 0, mz = 0; const c0 = D.chapStart[b], cn = D.books[b].c.length;
  for (let c = 0; c < cn; c++) { mx += chap[(c0 + c) * 4]; my += chap[(c0 + c) * 4 + 1]; mz += chap[(c0 + c) * 4 + 2]; }
  mx /= cn; my /= cn; mz /= cn; let far = 0;
  for (let c = 0; c < cn; c++) { const d = Math.hypot(chap[(c0 + c) * 4] - mx, chap[(c0 + c) * 4 + 1] - my, chap[(c0 + c) * 4 + 2] - mz) + chap[(c0 + c) * 4 + 3]; far = Math.max(far, d); }
  return !mid ? [mx, my, mz, far] : [lerp(mx, mid[0], .5), lerp(my, mid[1], .5), lerp(mz, mid[2], .5), far];
}
/* faint stars that follow arms [{ arm, w }] and their core, in the same way for every galaxy. core(i): the disc whose core star i belongs to. of(i, k): what it belongs to */
function layoutShape(key, D, S = SHAPES[key]) { // the Bible
  const r = rng(77 + key.length), pos = new Float32Array(D.bible * 3), tmp = [0, 0, 0];
  const chap = new Float32Array(D.chapStart[66] * 4), book = new Float32Array(66 * 4);
  for (const A of S.arms) {
    const [b0, b1] = A.books; let tot = 0; const w = [];
    for (let b = b0; b < b1; b++) { const x = Math.pow(D.bookLen[b], .8) + 14; w.push(x); tot += x; }
    let s = 0;
    for (let b = b0; b < b1; b++) {
      const L = A.arm.len * w[b - b0] / tot; sow(D, b, 0, D.books[b].c.length, A.arm, s, L, A.w, S.thick, 1, r, pos, chap);
      A.arm.at(s + L / 2, 0, 0, tmp); book.set(heart(D, b, chap, tmp), b * 4); s += L;
    }
  }
  // dust: faint stars that follow the same arms, plus disc and core
  const dust = new Float32Array(DUST * 3), dustOf = new Uint8Array(DUST), clouds = new Float32Array(CLOUDS * 3), cloudOf = new Uint8Array(CLOUDS), tot = S.arms.reduce((a, x) => a + x.arm.len * x.w, 0); // dustOf: 0 Old Testament, 1 New Testament, 2 both
  const place = (i, arr, spread, f, of) => {
    let k = r() * tot, A = S.arms[0]; for (const x of S.arms) { k -= x.arm.len * x.w; if (k <= 0) { A = x; break; } }
    const s = A.arm.len * Math.pow(r(), f); A.arm.at(s, gauss(r) * A.w * spread, gauss(r) * S.thick * (spread > 1 ? 1.5 : 1), tmp); arr.set(tmp, i * 3); of[i] = A.books[0] < 39 ? 0 : 1;
  };
  for (let i = 0; i < DUST; i++) {
    const q = i / DUST;
    if (q < .62) place(i, dust, .85, .9, dustOf); else if (q < .84) place(i, dust, 2.1, .8, dustOf);
    else { const j = S.discs.length > 1 ? (r() < .66 ? 0 : 1) : 0, d = S.discs[j], rr = Math.abs(gauss(r)) * d.size * .13, a = r() * TAU, y = gauss(r) * d.size * .035 * Math.exp(-rr / (d.size * .16));
      let x = rr * Math.cos(a), z = rr * Math.sin(a), yy = y; const cX = Math.cos(d.rot[0]), sX = Math.sin(d.rot[0]), cZ = Math.cos(d.rot[1]), sZ = Math.sin(d.rot[1]);
      let y1 = yy * cX - z * sX; z = yy * sX + z * cX; const x1 = x * cZ - y1 * sZ; y1 = x * sZ + y1 * cZ; dustOf[i] = S.discs.length > 1 ? j : 2;
      dust[i * 3] = x1 + d.pos[0]; dust[i * 3 + 1] = y1 + d.pos[1] + 0; dust[i * 3 + 2] = z + d.pos[2]; }
  }
  for (let i = 0; i < CLOUDS; i++) place(i, clouds, .7, 1, cloudOf);
  return { pos, chap, book, dust, dustOf, clouds, cloudOf };
}

/* ---------- The library: a galaxy for each source that is on, or one for all ---------- */
/* The galaxy light is baked four times, neutral: two, three and four arms. Everything else that makes a galaxy itself (size, tilt, turn, way of winding, tightness of the arms, colour) is done as it is drawn. */
const LIGHT = {
  mw: { m: 4, pitch: PITCH, r0: R0, phase: 0, size: 100, tint: [1, 1, 1] }, ot: { m: 2, pitch: .31, r0: 9, phase: 2.4, size: 72, tint: [1.12, .95, .78] },
  nt: { m: 2, pitch: .33, r0: 6, phase: .4, size: 46, tint: [.78, .94, 1.18] }, tri: { m: 3, pitch: .32, r0: 13, phase: 1, size: 100, tint: [1, 1, 1] } };
/* builds for her volumes, taken in turn: light, tightness of the arms, their width, thickness, share of the core, winding (1 or -1), openness to the home view (1 = seen from above, 0 = from the edge) and the direction in which it leans on the screen */
const BUILDS = [
  { light: 'ot', pitch: .3, w: .066, thick: .018, core: .15, wind: -1, open: .86, lean: 2.5 },
  { light: 'tri', pitch: .34, w: .06, thick: .016, core: .17, wind: 1, open: .72, lean: .5 },
  { light: 'nt', pitch: .37, w: .072, thick: .02, core: .13, wind: -1, open: .58, lean: 1.2 },
  { light: 'mw', pitch: .33, w: .054, thick: .016, core: .16, wind: 1, open: .92, lean: 4 },
  { light: 'ot', pitch: .4, w: .075, thick: .022, core: .19, wind: 1, open: .64, lean: 3.6 },
  { light: 'nt', pitch: .28, w: .06, thick: .016, core: .14, wind: 1, open: .8, lean: 5.6 },
  { light: 'tri', pitch: .29, w: .056, thick: .02, core: .2, wind: -1, open: .5, lean: 1.9 }];
const seed = s => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
const viewOf = (az, pol) => { const sa = Math.sin(az), ca = Math.cos(az), sp = Math.sin(pol), cp = Math.cos(pol); return { az, pol, x: [ca, 0, -sa], y: [-cp * sa, sp, -cp * ca], z: [sp * sa, cp, sp * ca] }; };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/* A place in the sky: centre c, size k, tilt rx and rz, turn, winding. at() carries a point of a flat galaxy round the origin there. */
function carrier({ c, k, rx, rz, turn, wind }) {
  const cX = Math.cos(rx), sX = Math.sin(rx), cZ = Math.cos(rz), sZ = Math.sin(rz), cT = Math.cos(turn), sT = Math.sin(turn);
  const col = (x, y, z) => { const z0 = z * wind, x1 = x * cT + z0 * sT, z1 = -x * sT + z0 * cT, y2 = y * cX - z1 * sX, z2 = y * sX + z1 * cX; return [(x1 * cZ - y2 * sZ) * k, (x1 * sZ + y2 * cZ) * k, z2 * k]; };
  const X = col(1, 0, 0), Y = col(0, 1, 0), Z = col(0, 0, 1);
  return { X, Y, Z, c, move(from, to, stride = 3) { for (let i = 0; i < from.length; i += stride) { const x = from[i], y = from[i + 1], z = from[i + 2]; for (let j = 0; j < 3; j++) to[i + j] = c[j] + X[j] * x + Y[j] * y + Z[j] * z; if (stride > 3) to[i + 3] = from[i + 3] * k; } } };
}
function createSky(D) {
  const N = D.n, kinds = D.sources, base = {}, own = [], HOME = viewOf(.1, .8);
  const stars = s => kinds[s].to - kinds[s].from, reach = s => s === 0 ? 72 : s === 1 ? 46 : Math.max(9.5, 72 * Math.pow(stars(s) / 23145, .42));
  const dustOf = R => Math.round(Math.min(9.6 * R * R + 500, 14000)); // how many faint stars a volume's galaxy of that size has
  const bibleIn = key => base[key] || (base[key] = layoutShape(key.split(' ')[0], D, SPLIT[key]));
  /* one Testament alone takes all four arms of the one galaxy */
  const four = bs => bs.map((b, i) => ({ books: b, arm: spiralArm(0, 0, 0, 0, 0, R0, R1, PITCH, Math.PI * (1.5 - i * .5)), w: 5.8 }));
  const SPLIT = { 'milkyway ot': { ...SHAPES.milkyway, arms: four([[0, 5], [5, 17], [17, 22], [22, 39]]) }, 'milkyway nt': { ...SHAPES.milkyway, arms: four([[39, 41], [41, 43], [43, 48], [48, 66]]) } };

  /* a volume's galaxy, flat, round the origin, at its natural size: chapters in order along each arm in turn, from the core outwards */
  function galaxy(s) {
    if (own[s]) return own[s]; const src = kinds[s], b = src.books[0], B = BUILDS[(s - 2) % BUILDS.length], l = LIGHT[B.light], R = reach(s), chs = D.books[b].c, r = rng(seed(src.id));
    const arms = Array.from({ length: l.m }, (_, j) => ({ arm: spiralArm(0, 0, 0, 0, 0, R * l.r0 / l.size, R, B.pitch, l.phase + j * TAU / l.m), w: R * B.w })), thick = R * B.thick;
    const pos = new Float32Array(stars(s) * 3), chap = new Float32Array(chs.length * 4), P = { subset: null };
    // chapters are cut into one run for each arm, as even as they come
    const tot = chs.reduce((a, n) => a + n + 8, 0), cuts = [0]; { let run = 0; chs.forEach((n, c) => { run += n + 8; if (cuts.length < l.m && run >= tot * cuts.length / l.m - (n + 8) / 2) cuts.push(c + 1); }); while (cuts.length <= l.m) cuts.push(chs.length); }
    const shift = { books: { [b]: D.books[b] }, chapStart: { [b]: 0 }, verseStart: D.verseStart.slice(D.chapStart[b], D.chapStart[b + 1]).map(v => v - src.from) };
    arms.forEach((A, j) => { if (cuts[j + 1] > cuts[j]) sow(shift, b, cuts[j], cuts[j + 1], A.arm, 0, A.arm.len, A.w, thick, 1, r, pos, chap); });
    const nc = Math.round(clamp(R * .4, 4, 14)), clouds = new Float32Array(nc * 3), tmp = [0, 0, 0], place = (r, i, arr, spread, f) => { const A = arms[Math.floor(r() * l.m)]; A.arm.at(A.arm.len * Math.pow(r(), f), gauss(r) * A.w * spread, gauss(r) * thick * (spread > 1 ? 1.5 : 1), tmp); arr.set(tmp, i * 3); };
    for (let i = 0; i < nc; i++) place(r, i, clouds, .7, 1);
    const G = own[s] = { R, B, l, pos, chap, clouds, dust: [], look: [], faint(n) { // n faint stars, always the same ones first
      if (G.look.length >= n * 4) return G; const r = rng(seed(src.id) + 7), dust = G.dust = new Float32Array(n * 3), look = G.look = new Float32Array(n * 4);
      for (let i = 0; i < n; i++) { const q = r(); if (q < .62) place(r, i, dust, .85, .9); else if (q < 1 - B.core) place(r, i, dust, 2.1, .8); else { const rr = Math.abs(gauss(r)) * R * .13, a = r() * TAU; dust.set([rr * Math.cos(a), gauss(r) * R * .035 * Math.exp(-rr / (R * .16)), rr * Math.sin(a)], i * 3); } look.set([r(), r(), r(), r()], i * 4); } return G; } };
    return G;
  }

  /* ---------- places for the galaxies ---------- */
  /* The two Testaments stay where they have always been. Each volume looks for the free place nearest to them, as seen on the screen from the home view, largest first;
     those that were on already stay where they are, unless the picture as a whole would suffer. */
  const VIEWS = [HOME, viewOf(.1, .48), viewOf(-.15, .8), viewOf(.35, .8)], TURNS = 12, DIRS = Array.from({ length: TURNS }, (_, i) => [Math.cos(i * Math.PI / TURNS), Math.sin(i * Math.PI / TURNS)]); // seen from home, from higher up (a phone held upright), and at both ends of the slow sway
  /* a galaxy as an outline: at = where its middle falls in each view, wide = how far it reaches there in each direction, near = how much larger it looks for standing nearer */
  function body(s, k, rx, rz, turn, wind, c) {
    const n = [-Math.cos(rx) * Math.sin(rz), Math.cos(rx) * Math.cos(rz), Math.sin(rx)], R = reach(s) * k, edge = s < 2 ? R + 4 : R * 1.04, wide = new Float64Array(VIEWS.length * TURNS), slim = [], p = { s, k, R, rx, rz, turn, wind, wide, slim, at: new Float64Array(VIEWS.length * 2), near: new Float64Array(VIEWS.length) };
    VIEWS.forEach((v, j) => { const a = dot(n, v.x), b = dot(n, v.y); for (let i = 0; i < TURNS; i++) wide[j * TURNS + i] = edge * Math.sqrt(Math.max(0, 1 - (a * DIRS[i][0] + b * DIRS[i][1]) ** 2)); slim.push(R * Math.sqrt(Math.max(0, 1 - a * a - b * b))); }); return stand(p, c || [0, 0, 0]);
  }
  let eyes = [300, 900, 300, 300]; const copy = p => ({ ...p, c: p.c.slice(), at: p.at.slice(), near: p.near.slice() }); // eyes: how far away the camera stands in each view, about
  function stand(p, c) { p.c = c; for (let v = 0; v < VIEWS.length; v++) { const V = VIEWS[v], f = p.near[v] = eyes[v] / Math.max(90, eyes[v] - dot(c, V.z)); p.at[v * 2] = dot(c, V.x) * f; p.at[v * 2 + 1] = dot(c, V.y) * f; } return p; }
  /* how far two galaxies stand clear of each other, over and above the gap they need, in the view where that is least. They stand clear if there is a direction on the screen in which their outlines leave a gap. Less than 0: too close by that much. */
  function clear(p, q, gap) {
    let least = 1e9; for (let v = 0; v < VIEWS.length; v++) { const x = p.at[v * 2] - q.at[v * 2], y = p.at[v * 2 + 1] - q.at[v * 2 + 1], d = Math.sqrt(x * x + y * y), f = p.near[v], e = q.near[v], g = v > 1 ? gap * .3 : gap; if (d - p.R * f - q.R * e > g) continue;
      let best = -1e9; for (let i = 0, j = v * TURNS; i < TURNS; i++, j++) { const w = Math.abs(x * DIRS[i][0] + y * DIRS[i][1]) - p.wide[j] * f - q.wide[j] * e; if (w > best) best = w; } if (best - g < least) least = best - g; if (least < -40) return least; } return least;
  }
  const BIBLE = [body(0, 1, .3, .2, 0, 1, [-54, -6, -14]), body(1, 1, .2, -.34, 0, 1, [66, 12, 22])];
  function leaning(s, k) { // the tilt that gives the galaxy the look its build asks for, seen from home
    const B = BUILDS[(s - 2) % BUILDS.length], o = B.open, q = Math.sqrt(1 - o * o), l = B.lean + Math.floor((s - 2) / BUILDS.length) * 1.3, n = [0, 1, 2].map(j => HOME.z[j] * o + q * (Math.cos(l) * HOME.x[j] + Math.sin(l) * HOME.y[j]));
    return body(s, k, Math.asin(clamp(n[2], -1, 1)), Math.atan2(-n[0], n[1]), (s - 2) * 2.1 + .7, B.wind);
  }
  /* The box round them on a wide screen and on an upright one, and how large the picture has to be to hold it. */
  const NOBOX = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9, 1e9, -1e9], H2 = TURNS / 2, boxed = (b, p, o = []) => { for (let v = 0; v < 2; v++) { const x = p.at[v * 2], y = p.at[v * 2 + 1], w = p.wide[v * TURNS] * p.near[v], h = p.wide[v * TURNS + H2] * p.near[v], j = v * 4; o[j] = Math.min(b[j], x - w); o[j + 1] = Math.max(b[j + 1], x + w); o[j + 2] = Math.min(b[j + 2], y - h); o[j + 3] = Math.max(b[j + 3], y + h); } return o; };
  const need = b => Math.max((b[1] - b[0]) / 1.45, b[3] - b[2]) + .5 * Math.max((b[5] - b[4]) / .85, b[7] - b[6]);
  function arrange(on, was) {
    const bible = on.filter(s => s < 2), hers = on.filter(s => s > 1).sort((a, b) => stars(b) - stars(a) || a - b), area = hers.reduce((a, s) => a + (reach(s) + 5) ** 2, 0), k = bible.length ? .92 * Math.min(1, Math.sqrt(12500 / Math.max(1, area))) : 1;
    const e = 230 + .0155 * Math.min(12500, area); eyes = [e, 900, e, e]; const u = bible.length ? 1 : clamp(Math.sqrt(area) / 80, .35, 1) /* a few small ones by themselves stand closer together */, fixed = bible.map(s => stand(BIBLE[s], BIBLE[s].c)), mid = bible.length === 2 ? [-6, 3, 2] : bible.length ? fixed[0].c : [0, 0, 0], lean = hers.map(s => leaning(s, k)), mx = dot(mid, HOME.x), my = dot(mid, HOME.y), tmp = [];
    function settle(kept, seedy) { // one way to place them, each where it asks for least room; which ways are tried is always the same
      const P = [...fixed, ...kept], r = rng(seedy); let box = NOBOX, bad = 0; for (const p of P) box = boxed(box, p);
      for (const g of lean) { if (kept.some(p => p.s === g.s)) continue; const gap = 7 * u + g.R * .16, h = (r() - .5) * 50 * u; let best = null, bc = 1e9;
        if (!P.length) best = stand(copy(g), mid.slice()); else { const base = need(box), a0 = r() * TAU; for (let i = 0; i < 36; i++) { const a = a0 + i * TAU / 36, C = Math.cos(a), S = Math.sin(a), nudge = r() * 24 * u; for (let q = 8 + r() * 5, step = 0, last = 0; q < 900; q += step) {
          if (q * .12 + nudge > bc) break; stand(g, [mid[0] + q * C, mid[1] + h, mid[2] + q * S]); step = 0; let e0 = clear(g, P[last], gap); for (let j = 0; j < P.length && e0 >= 0; j++) { e0 = clear(g, P[j], gap); if (e0 < 0) last = j; } if (e0 < 0) { step = Math.max(3 * u, -e0 * .8); continue; }
          let row = 0; for (const p of P) if (p.s > 1) { const x = Math.abs(p.at[0] - g.at[0]), y = Math.abs(p.at[1] - g.at[1]); row += Math.max(0, 1 - y / 22) * Math.max(0, 1 - x / 190) * 50; } // no rows
          const e = need(boxed(box, g, tmp)) - base + q * .12 + nudge + row; if (e < bc) { bc = e; best = copy(g); best.cost = row; } break; } } }
        P.push(best); bad += best.cost || 0; box = boxed(box, best); }
      return { P, bad: need(box) + bad * .5 + (bible.length ? .3 * Math.hypot(...[0, 1].map(j => { let a = 0, n = 0; for (const p of P) if (p.s > 1) { a += (p.at[j] - (j ? my : mx)) * p.R; n += p.R; } return a / (n || 1); })) + .5 * Math.hypot((box[0] + box[1]) / 2 - mx, (box[2] + box[3]) / 2 - my) : 0) }; }
    const choose = (kept, tries) => { let best = null; for (let i = 0; i < tries; i++) { const x = settle(kept, 11 + i); if (!best || x.bad < best.bad) best = x; } return best; };
    const tries = hers.length ? clamp(Math.round(170 / hers.length), 3, 24) : 1; let best = choose([], tries);
    if (was) { const kept = hers.map(s => was.get(s)?.home).filter(p => p && Math.abs(p.k / k - 1) < .04).map(p => stand(copy(p), p.c)); if (kept.length) { const K = choose(kept, Math.min(tries, 8)); if (K.bad < best.bad * 1.09) best = K; } }
    const P = best.P.map(p => ({ ...p, home: p })); // home: where it stands before any enlarging
    if (!on.includes(0) || on.length === 1) { // a small sky is drawn larger, so that it fills the view as the Bible does; the fewer its stars, the less
      const c = [0, 1, 2].map(j => { let a = 1e9, b = -1e9; for (const p of P) { a = Math.min(a, p.c[j] - p.R); b = Math.max(b, p.c[j] + p.R); } return P.length > 1 ? (a + b) / 2 : P[0].c[j]; }), far = Math.max(...P.map(p => Math.hypot(p.c[0] - c[0], p.c[2] - c[2]) + p.R)), g = clamp(lerp(56, 82, smooth(on.reduce((a, s) => a + stars(s), 0) / 7000)) / far, 1, 6);
      for (const p of P) { p.c = p.c.map((x, j) => (x - c[j]) * g); p.k *= g; p.R *= g; if (P.length === 1 && p.s) { p.rx = .14; p.rz = -.1; } } }
    return new Map(P.map(p => [p.s, p]));
  }
  /* Her part of the one galaxy: further arms, wound like the Bible's own and lying between them, further out. Alone, her books are the galaxy; a few of them then share its arms between them, chapter by chapter.
     Returns the arms and, for each volume, its runs of chapters c0 … c1 on them: from at on, l long. */
  function outer(on) {
    const hers = on.filter(s => s > 1), bible = hers.length < on.length, m = bible ? 4 : clamp(hers.length, 2, 4), chs = s => D.books[kinds[s].books[0]].c, len = s => stars(s) + 60, tot = hers.reduce((a, s) => a + len(s), 0), full = new Array(m).fill(0), runs = new Map(hers.map(s => [s, []]));
    const add = (s, j, c0, c1, n) => { if (c1 > c0) runs.get(s).push({ j, c0, c1, at: full[j], l: n }); full[j] += n; };
    if (bible || hers.length > 3) for (const s of hers) { let j = 0; for (const i of [0, 2, 1, 3]) if (full[i] < full[j]) j = i; add(s, j, 0, chs(s).length, len(s)); } // to the arm with most room, opposite arms first
    else { let j = 0, sum = 0; for (const s of hers) { const c = chs(s), more = 60 / c.length; let c0 = 0, n = 0; for (let i = 0; i < c.length; i++) { const x = c[i] + more; if (j < m - 1 && sum + x / 2 > tot * (j + 1) / m) { add(s, j++, c0, i, n); c0 = i; n = 0; } n += x; sum += x; } add(s, j, c0, c.length, n); } }
    const sn = PITCH / Math.hypot(1, PITCH), r0 = bible ? 74 : R0, unit = bible ? Math.max(24, tot / 1400) : Math.max(...full) * sn / (R1 - R0); for (const L of runs.values()) for (const x of L) { x.at /= unit; x.l /= unit; } // unit: paragraphs to one length of arm
    return { m, tot, bible, runs, unit, far: r0 + Math.max(...full) / unit * sn, arms: full.map((n, j) => spiralArm(0, 0, 0, 0, 0, r0, r0 + n / unit * sn, PITCH, bible ? Math.log(r0 / R0) / PITCH + Math.PI * (.25 + j * .5) : j * TAU / m)) };
  }

  /* everything the scene needs to know about one arrangement of the stars */
  function layout(key, on, was) {
    const S = SHAPES[key], L = { key, on, S, isOn: new Uint8Array(kinds.length), pos: new Float32Array(N * 3), chap: new Float32Array(D.nChap * 4), book: new Float32Array(D.books.length * 4), source: new Float32Array(kinds.length * 4), room: new Float32Array(kinds.length), hers: new Map(), discs: [], frames: new Map(), at: null };
    for (const s of on) L.isOn[s] = 1; const [ot, nt] = L.isOn, hers = on.filter(s => s > 1), both = ot && nt; L.plain = both && !hers.length; L.turns = key === 'milkyway' || on.length === 1;
    kinds.forEach((s, i) => { if (L.isOn[i]) return; for (let j = s.from * 3 + 1; j < s.to * 3; j += 3) L.pos[j] = AWAY; for (let b = s.books[0]; b < s.books[1]; b++) { L.book[b * 4 + 1] = AWAY; for (let c = D.chapStart[b]; c < D.chapStart[b + 1]; c++) L.chap[c * 4 + 1] = AWAY; } L.source[i * 4 + 1] = AWAY; });
    const B = L.bible = bibleIn(key === 'twin' || both || !ot && !nt ? key : ot ? 'milkyway ot' : 'milkyway nt'); L.dust = B.dust; L.clouds = B.clouds;
    const span = kinds.map(s => [[s.from * 3, s.to * 3], [D.chapStart[s.books[0]] * 4, D.chapStart[s.books[1]] * 4], [s.books[0] * 4, s.books[1] * 4]]);
    const carry = (s, f) => { L.pos.set(f.pos, span[s][0][0]); L.chap.set(f.chap, span[s][1][0]); };
    if (key === 'twin') {
      const P = L.at = arrange(on, was); L.mid = ot && nt ? [6, 3, 4] : [0, 0, 0];
      for (const s of on) { const p = P.get(s); L.source.set([...p.c, p.R], s * 4); L.room[s] = s < 2 ? S.span[s] * 10200 * p.k * p.k : .325 * Math.PI * p.R * p.R;
        if (s < 2) { const o = BIBLE[s], still = p.k === 1 && p.c.every((x, j) => x === o.c[j]), [a, c, b] = span[s], g = (from, to, [i0, i1], n) => { if (still) { to.set(from.subarray(i0, i1), i0); return; } for (let i = i0; i < i1; i += n) { for (let j = 0; j < 3; j++) to[i + j] = p.c[j] + (from[i + j] - o.c[j]) * p.k; if (n > 3) to[i + 3] = from[i + 3] * p.k; } };
          g(B.pos, L.pos, a, 3); g(B.chap, L.chap, c, 4); g(B.book, L.book, b, 4);
          if (!still) for (const [f, t, of] of [['dust', 'dust', B.dustOf], ['clouds', 'clouds', B.cloudOf]]) { if (L[t] === B[t]) L[t] = B[f].slice(); const F = B[f], T = L[t]; for (let i = 0; i < of.length; i++) if (of[i] === s) for (let j = 0; j < 3; j++) T[i * 3 + j] = p.c[j] + (F[i * 3 + j] - o.c[j]) * p.k; }
          L.discs.push({ id: 's' + s, light: s ? 'nt' : 'ot', ...p, a: 1 }); }
        else { const n = dustOf(p.R), G = galaxy(s).faint(n), m = carrier(p), f = { pos: new Float32Array(G.pos.length), chap: new Float32Array(G.chap.length), dust: new Float32Array(n * 3), clouds: new Float32Array(G.clouds.length) }; m.move(G.pos, f.pos); m.move(G.chap, f.chap, 4); m.move(G.dust.subarray(0, n * 3), f.dust); m.move(G.clouds, f.clouds); carry(s, f);
          L.book.set([...p.c, p.R], span[s][2][0]); L.hers.set(s, { dust: f.dust, clouds: f.clouds, look: G.look, k: Math.min(1, p.R / 40), big: Math.pow(Math.max(1, p.k), .5) /* a galaxy drawn larger has larger stars */ }); L.discs.push({ id: 's' + s, light: G.B.light, twist: 1 / G.B.pitch - 1 / G.l.pitch, rose: 1, ...p, a: 1 }); } }
    } else {
      if (ot) { L.pos.set(B.pos.subarray(0, D.ot * 3)); L.chap.set(B.chap.subarray(0, span[0][1][1])); L.book.set(B.book.subarray(0, 39 * 4)); L.room[0] = both ? S.span[0] * 10200 : 10200; }
      if (nt) { L.pos.set(B.pos.subarray(D.ot * 3), D.ot * 3); L.chap.set(B.chap.subarray(span[1][1][0]), span[1][1][0]); L.book.set(B.book.subarray(39 * 4), 39 * 4); L.room[1] = both ? S.span[1] * 10200 : 10200; }
      if (ot || nt) L.discs.push({ id: 'mw', light: 'mw', c: [0, 0, 0], k: 1, R: 100, rx: 0, rz: 0, turn: 0, wind: 1, a: 1 });
      if (hers.length) {
        const O = outer(on), w = O.bible ? 6.4 : 5.8, big = O.bible ? 1 : clamp(Math.pow(4000 / O.tot, .25), 1, 2), tmp = [0, 0, 0]; L.far = O.far;
        for (const s of hers) {
          const b = kinds[s].books[0], R = O.runs.get(s), l = R.reduce((a, x) => a + x.l, 0), r = rng(seed(kinds[s].id) + 1), nd = Math.round(l * w * 7), G = galaxy(s).faint(nd), dust = new Float32Array(nd * 3), clouds = new Float32Array(G.clouds.length);
          for (const x of R) sow(D, b, x.c0, x.c1, O.arms[x.j], x.at, x.l, w, S.thick, O.bible ? 1 : clamp(18 / Math.sqrt(O.unit * 4), 1, 2.5), r, L.pos, L.chap);
          if (R.length === 1) O.arms[R[0].j].at(R[0].at + l / 2, 0, 0, tmp); L.book.set(heart(D, b, L.chap, R.length === 1 ? tmp : null), b * 4);
          const put = (i, arr, spread) => { let q = r() * l, x = R[0]; for (const y of R) { x = y; if ((q -= y.l) <= 0) break; } O.arms[x.j].at(x.at + x.l * (r() * 1.08 - .04), gauss(r) * w * spread, gauss(r) * S.thick * (spread > 1 ? 1.5 : 1), tmp); arr.set(tmp, i * 3); };
          for (let i = 0; i < nd; i++) put(i, dust, r() < .72 ? .85 : 2.1); for (let i = 0; i < clouds.length / 3; i++) put(i, clouds, .7);
          L.hers.set(s, { dust, clouds, look: G.look, k: 1, big }); L.room[s] = 1.48 * l * w; }
        if (O.bible) { const k = L.far / 100 * 1.02; L.discs.push({ id: 'her', light: 'mw', c: [0, 0, 0], k, R: 100 * k, rx: 0, rz: 0, turn: -Math.log(k) / PITCH - Math.PI / 4, wind: 1, rose: 1, hole: 62 / (100 * k), a: lerp(.35, .8, smooth(O.tot / 7000)) }); }
        else { const light = { 2: 'ot', 3: 'tri', 4: 'mw' }[O.m], l = LIGHT[light]; L.discs.push({ id: 'mine' + O.m, light, twist: 1 / PITCH - 1 / l.pitch, c: [0, 0, 0], k: 1, R: 100, rx: 0, rz: 0, turn: l.phase + Math.log(R0 * l.size / l.r0 / 100) / PITCH, wind: 1, rose: 1, a: 1 }); } }
      for (const s of on) { const { from, to } = kinds[s], c = [0, 0, 0], n = to - from; for (let i = from; i < to; i++) for (let j = 0; j < 3; j++) c[j] += L.pos[i * 3 + j] / n; const q = []; for (let i = from; i < to; i += Math.max(1, n >> 9)) q.push(Math.hypot(L.pos[i * 3] - c[0], L.pos[i * 3 + 1] - c[1], L.pos[i * 3 + 2] - c[2])); q.sort((a, b) => a - b); L.source.set([...c, q[Math.floor(q.length * .97)]], s * 4); }
    }
    return L;
  }
  return { layout, dustOf };
}

/* ---------- Shaders ---------- */
const NOISE = `
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*vn(p);p=p*2.03+vec3(17.1,3.7,9.2);a*=.5;}return s;}
float ridge(vec3 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*(1.-abs(2.*vn(p)-1.));p=p*2.1+vec3(5.3,11.9,2.8);a*=.5;}return s;}`;
const DISC_FRAG = `precision highp float; varying vec2 vUv; uniform float uM,uPitch,uR0,uPhase; uniform vec3 uTint; ${NOISE}
void main(){ vec2 p=(vUv-.5)*2.7; float r=length(p)+1e-4, th=atan(p.y,p.x), R=r*100.;
 float wind = log(max(R,2.)/uR0)/uPitch;
 vec3 sp=vec3(cos(th-wind),sin(th-wind),0.); // sheared space: noise streaks follow the arms
 float warp=fbm(vec3(p*3.1,2.)) - .5; float ph=uM*(th-uPhase-wind)+warp*1.5;
 float c=max(0.,.5+.5*cos(ph)), arm=pow(c,2.6);
 float fil=fbm(vec3(sp.xy*2.4,r*9.)+warp*1.4), fine=fbm(vec3(p*15.,4.)+fil), streak=ridge(vec3(sp.xy*1.7,r*13.)+warp*2.);
 float c2=max(0.,.5+.5*cos(ph+1.05)), lane=pow(c2,3.2)*smoothstep(.05,.2,r)*smoothstep(1.2,.5,r);
 float dust=lane*smoothstep(.36,.82,streak)*3.4 + smoothstep(.52,.9,streak*fine*1.7)*1.5*smoothstep(1.1,.3,r);
 float edge=smoothstep(1.34,.62,r);
 vec3 warm=vec3(1.,.74,.46), pale=vec3(1.,.9,.78), blue=vec3(.42,.6,1.);
 vec3 col=warm*exp(-r*5.2)*.62;
 col+=mix(pale,blue,smoothstep(.12,.72,r))*arm*(.25+1.5*fil*fil)*exp(-r*1.75)*1.02;
 col+=blue*pow(fine,3.)*arm*1.5*smoothstep(.12,.45,r)*exp(-r*1.2);
 float kn=smoothstep(.66,.84,fbm(vec3(p*24.,9.)))*arm*smoothstep(.16,.36,r)*smoothstep(1.05,.6,r);
 col+=vec3(1.,.27,.42)*kn*.75;
 col*=exp(-dust*vec3(.62,.95,1.35));
 vec2 q=mat2(.86,.5,-.5,.86)*p; float bar=length(q*vec2(1.,1.75));
 float core=1.;
 col+=vec3(1.,.77,.49)*exp(-pow(bar/.105,.92))*1.9*core; col+=vec3(1.,.93,.82)*exp(-pow(r/.03,1.05))*3.2*core;
 gl_FragColor=vec4(col*uTint*edge,1.); }`;
const FS_VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';

/* ---------- Scene ---------- */
function createScene(canvas, D, opts = {}) {
  const T = THREE, calm = matchMedia('(prefers-reduced-motion: reduce)'); let reduced = calm.matches;
  const renderer = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.toneMapping = T.NoToneMapping; renderer.outputColorSpace = T.LinearSRGBColorSpace; renderer.autoClear = false;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(45, 1, .01, 4000), listeners = {};
  const emit = (e, x) => (listeners[e] || []).forEach(f => f(x));
  if (!D.sources) { const at = D.verseStart, src = (id, n, a, b, kind) => ({ id, n, books: [a, b], from: at[D.chapStart[a]], to: at[D.chapStart[b]], kind }); D = { ...D, bible: D.n, sources: [src('ot', 'Old Testament', 0, 39, 0), src('nt', 'New Testament', 39, 66, 1)] }; }
  const N = D.n, kinds = D.sources, sky = createSky(D), clean = l => [...new Set(l || [])].filter(s => kinds[s]).sort((a, b) => a - b); let places = null; // places: where each galaxy stood when they last stood apart
  const shapeOf = (key, on) => { const L = sky.layout(key, on, places); if (L.at) places = L.at; return L; }, same = (L, key, on) => L.key === key && L.on.join() === on.join();
  let cur = shapeOf(opts.shape || 'milkyway', clean(opts.sources).length ? clean(opts.sources) : [0, 1]), prev = cur, morph = 1, morphing = false, queued = null; // queued: the layout asked for while the stars were still moving
  const live = Float32Array.from(cur.pos); // current star positions on the CPU (picking, arcs, labels)
  const U = { uTime: { value: 0 }, uRes: { value: new T.Vector2(1, 1) }, uRing: { value: new T.Vector4(0, 0, 1, 2) }, uRingK: { value: new T.Vector3(0, 1, 0) }, uMorph: { value: 1 }, uPx: { value: 1 }, uDpr: { value: 1 }, uWord: { value: 0 }, uVs: { value: 1 }, uFar: { value: 1 }, uReveal: { value: reduced ? 1 : 0 },
    uCrowd: { value: new T.Vector3(1, 1, 1) }, uSpot: { value: 0 }, uAim: { value: new T.Vector4(0, 0, 0, 1) }, uAir: { value: 1 }, uEach: { value: Array.from({ length: Math.min(200, kinds.length) }, () => new T.Vector4(1, 1, 1, 1)) } }; // uCrowd: size, light and halo of a lit star, uEach: the same for each of her volumes; uAir: stars dim a little when a wide sky brings them closer together; uSpot: one book is chosen; uAim: camera target and distance
  const add = { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, transparent: true, depthTest: false, depthWrite: false };

  // --- baked galaxy light, one texture per distinct disc
  const quadCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new T.Mesh(new T.PlaneGeometry(2, 2)); quad.frustumCulled = false; const qs = new T.Scene(); qs.add(quad);
  const pass = (mat, rt) => { quad.material = mat; renderer.setRenderTarget(rt); renderer.render(qs, quadCam); };
  const texSize = Math.min(2048, renderer.capabilities.maxTextureSize);
  const bakes = [];
  function bake(d) {
    const rt = new T.WebGLRenderTarget(texSize, texSize, { type: T.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter });
    rt.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    const m = new T.ShaderMaterial({ vertexShader: FS_VERT, fragmentShader: DISC_FRAG, depthTest: false, depthWrite: false, uniforms: { uM: { value: d.m }, uPitch: { value: d.pitch || 1 }, uR0: { value: d.r0 * 100 / d.size }, uPhase: { value: d.phase }, uTint: { value: new T.Vector3(...d.tint) } } });
    const draw = () => { pass(m, rt); renderer.setRenderTarget(null); }; draw(); bakes.push(draw); return rt.texture;
  }
  const discGeo = (() => { const nr = 90, nt = 160, p = [], uv = [], ix = []; for (let i = 0; i <= nr; i++) { const r = Math.pow(i / nr, 1.5) * 1.34; for (let j = 0; j <= nt; j++) { const a = j / nt * TAU, x = r * Math.cos(a), z = r * Math.sin(a); p.push(x, 0, z); uv.push(x / 2.7 + .5, z / 2.7 + .5); } }
    for (let i = 0; i < nr; i++) for (let j = 0; j < nt; j++) { const a = i * (nt + 1) + j, b = a + nt + 1; ix.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(uv), 2)); g.setIndex(ix); return g; })();
  /* one mesh for each galaxy; the light it shows is one of the four baked ones, turned, wound and coloured to suit */
  const baked = {}, discs = {}, lightOf = k => baked[k] || (baked[k] = bake(LIGHT[k]));
  function discsOf(L) { for (const d of L.discs) if (!discs[d.id]) {
    const m = discs[d.id] = new T.Mesh(discGeo, new T.ShaderMaterial({ ...add, side: T.DoubleSide, uniforms: { uTex: { value: null }, uA: { value: 0 }, uWord: U.uWord, uTwist: { value: new T.Vector2() }, uRose: { value: 0 }, uHole: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader: `varying vec2 vUv; uniform sampler2D uTex; uniform float uA,uWord,uRose,uHole; uniform vec2 uTwist; void main(){ vec2 uv=vUv; float r=length(vUv-.5)*2.7; if(uTwist.x!=0.){ float a=uTwist.x*log(max(r,.04)/uTwist.y), c=cos(a), s=sin(a); uv=mat2(c,-s,s,c)*(uv-.5)+.5; } // tighter or looser arms than the baked ones
        vec3 c=texture2D(uTex,uv).rgb; float l=dot(c,vec3(.3,.55,.15)); if(uRose>0.) c=mix(c,l*mix(mix(vec3(1.46,.42,.72),vec3(1.36,.64,.8),smoothstep(.03,.3,l)),vec3(1.16,.94,.76),smoothstep(.22,.8,l)),uRose)*(uHole>0.?smoothstep(uHole*.8,uHole*1.25,r):1.);
        c=mix(c,vec3(l)*vec3(1.,.9,.8),uWord*.3)*mix(vec3(1.),vec3(1.,.92,.81),uWord*smoothstep(.25,1.1,l)); gl_FragColor=vec4(c*uA,1.); }` }));
    m.matrixAutoUpdate = false; m.frustumCulled = false; m.renderOrder = 1; m.visible = false; scene.add(m); } }
  function seat(m, d) { const { X, Y, Z, c } = carrier({ ...d, k: d.R }), u = m.material.uniforms; m.matrix.set(X[0], Y[0], Z[0], c[0], X[1], Y[1], Z[1], c[1], X[2], Y[2], Z[2], c[2], 0, 0, 0, 1); u.uTex.value = lightOf(d.light); u.uTwist.value.set(d.twist || 0, LIGHT[d.light].r0 / LIGHT[d.light].size); u.uRose.value = d.rose || 0; u.uHole.value = d.hole || 0; }
  /* galaxies that stay on glide to their new place; the others fade */
  function drawDiscs(near) {
    const light = near => lerp(.006, .62, smooth((near - 46) / 150)) * (1 - .52 * U.uWord.value) * (1 - .55 * Math.min(1, U.uSpot.value) * (arcs.kind === 1 ? 0 : 1 - smooth((near - 130) / 70))) * lerp(.65, 1, U.uVs.value); // light: it fades as the camera comes close; a small galaxy is close only when it fills the picture
    for (const id in discs) { const a = prev.discs.find(d => d.id === id), b = cur.discs.find(d => d.id === id), m = discs[id], q = smooth(morph); let on = 0, d = b || a;
      if (a && b) { on = lerp(a.a, b.a, q); if (a !== b && q < 1) d = { ...b, c: b.c.map((x, j) => lerp(a.c[j], x, q)), R: lerp(a.R, b.R, q), rx: lerp(a.rx, b.rx, q), rz: lerp(a.rz, b.rz, q), turn: lerp(a.turn, b.turn, q), hole: lerp(a.hole || 0, b.hole || 0, q) }; } else if (b) on = b.a * smooth((morph - .35) / .65); else if (a) on = a.a * smooth(1 - morph / .5);
      on *= light(d && d.rose ? near * clamp(95 / d.R, 1, 6) : near); m.visible = on > .002; if (m.visible) { seat(m, d); m.material.uniforms.uA.value = on; } }
  }

  const HUSH = `uniform vec4 uRing; uniform vec3 uRingK; uniform vec2 uRes; float hush(){ if(uRingK.z<=0.) return 1.; float q=length(((gl_Position.xy/gl_Position.w*.5+.5)*uRes-uRing.xy)*vec2(1.,uRingK.y)); return mix(1.,.22,uRingK.z*smoothstep(uRing.z*.75,uRing.z,q)*(1.-smoothstep(uRing.w,uRing.w*1.12,q))); }`; // stars behind the words of a verse

  // --- background sky
  { const n = 5200, p = new Float32Array(n * 3), a = new Float32Array(n * 2), r = rng(5); for (let i = 0; i < n; i++) { const z = r() * 2 - 1, t = r() * TAU, q = Math.sqrt(1 - z * z); p.set([q * Math.cos(t) * 1500, z * 1500, q * Math.sin(t) * 1500], i * 3); a.set([Math.pow(r(), 5) * 2.2 + .28, r()], i * 2); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('a', new T.BufferAttribute(a, 2));
    const m = new T.Points(g, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${HUSH} attribute vec2 a; varying vec3 vC; uniform float uDpr,uWord; void main(){ vC=mix(vec3(1.,.8,.62),vec3(.68,.8,1.),a.y)*min(a.x,1.4)*(.55-.25*uWord); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_PointSize=(1.5+a.x*1.1)*uDpr; vC*=hush(); }`, fragmentShader: `varying vec3 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC*smoothstep(1.,.1,d),1.); }` })); m.frustumCulled = false; scene.add(m); }

  const MORPH = `uniform float uMorph; attribute vec3 pTo; attribute vec4 aR,aV; float seen; // aV: seen before and after (0 or 1), how much it swirls on the way, and for faint stars whether it is one of hers
   vec3 place(){ float k=clamp(uMorph*1.55-aR.x*.55,0.,1.); k=k*k*(3.-2.*k); seen=mix(aV.x,aV.y,k); vec3 p=mix(position,pTo,k); float w=sin(3.14159*k)*aV.z; float a=w*.9*(aR.y-.25); float c=cos(a),s=sin(a); p.xz=mat2(c,-s,s,c)*p.xz; p.y+=w*(aR.z-.5)*26.; return p; }`;
  const starRand = (n, seed) => { const r = rng(seed), a = new Float32Array(n * 4); for (let i = 0; i < n; i++) a.set([r(), r(), r(), r()], i * 4); return a; };
  // --- dust stars
  const HERS = kinds.length > 2 ? Math.min(MOSTDUST, (kinds.length - 2) * 14000) : 0, attr = (n, k, A = Float32Array, norm) => new T.BufferAttribute(new A(n * k), k, norm); // hers: room for the faint stars of her volumes, after those of the Bible
  const dustGeo = new T.BufferGeometry(); dustGeo.setAttribute('position', attr(DUST + HERS, 3)); dustGeo.setAttribute('pTo', attr(DUST + HERS, 3)); dustGeo.setAttribute('aV', attr(DUST + HERS, 4, Uint8Array, true)); dustGeo.setAttribute('aR', attr(DUST + HERS, 4)); dustGeo.attributes.aR.array.set(starRand(DUST, 3));
  const dust = new T.Points(dustGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${MORPH} ${HUSH} uniform float uPx,uDpr,uWord,uFar,uSpot,uAir; varying vec3 vC; void main(){ vec3 p=place(); if(seen<=0.){ gl_Position=vec4(2.,2.,2.,1.); return; } vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; float b=pow(aR.w,7.); float s=(.075+.14*b)*uPx/max(.1,-mv.z); float m=(1.05+.9*b)*uDpr; float f=min(1.,s/m); gl_PointSize=clamp(s,m,7.*uDpr);
     vec3 c=aR.y<.5?mix(vec3(1.,.68,.44),vec3(1.,.93,.84),aR.y*2.):mix(vec3(.93,.95,1.),vec3(.5,.67,1.),aR.y*2.-1.); if(aR.z>.985) c=vec3(1.,.36,.5); if(aV.w>0.) c=mix(vec3(1.,.36,.58),vec3(1.,.86,.88),aR.y*aR.y); vC=c*seen*uAir*(.13+1.1*b)*mix(1.,.24,uWord)*mix(.4,1.,uFar)*mix(1.,.6,min(uSpot,1.))*smoothstep(.6,3.,-mv.z)*hush(); }`,
    fragmentShader: `varying vec3 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC*exp(-d*d*3.2)*step(d,1.),1.); }` })); dust.frustumCulled = false; dust.renderOrder = 2; scene.add(dust);
  // --- soft gas clouds that keep close views from looking empty
  const cloudGeo = new T.InstancedBufferGeometry(); cloudGeo.setAttribute('corner', new T.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2)); cloudGeo.setAttribute('position', new T.BufferAttribute(new Float32Array(12), 3)); cloudGeo.setIndex([0, 1, 2, 0, 2, 3]);
  const PUFFS = CLOUDS + (HERS ? 240 : 0); for (const [n, k] of [['pFrom', 3], ['pTo', 3], ['aR', 4], ['aK', 4]]) cloudGeo.setAttribute(n, new T.InstancedBufferAttribute(new Float32Array(PUFFS * k), k)); cloudGeo.attributes.aR.array.set(starRand(PUFFS, 9)); cloudGeo.instanceCount = CLOUDS; // aK: seen before and after, size, hers
  const clouds = new T.Mesh(cloudGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `attribute vec2 corner; attribute vec3 pFrom,pTo; attribute vec4 aR,aK; uniform float uMorph,uWord,uFar; varying vec2 vP; varying vec4 vR; varying float vA,vH; void main(){ vP=corner; vR=aR; vH=aK.w; vec3 p=mix(pFrom,pTo,smoothstep(0.,1.,uMorph)); vec4 mv=modelViewMatrix*vec4(p,1.); float s=(5.+11.*aR.x)*aK.z; float z=-mv.z; vA=(uMorph<.5?aK.x:aK.y)*(1.-uFar)*smoothstep(s*.35,s*1.6,z)*mix(1.,.45,uWord)*(1.-sin(3.14159*uMorph)); mv.xy+=corner*s; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vP; varying vec4 vR; varying float vA,vH; ${NOISE} void main(){ float d=dot(vP,vP); if(d>1.||vA<.004) discard; float n=fbm(vec3(vP*1.5+vR.xy*40.,vR.z*30.)); float a=(1.-d)*(1.-d)*smoothstep(.34,.8,n); vec3 c=vR.y<.25?vec3(.9,.62,.45):vR.y<.95?vec3(.3,.46,.95):vec3(.9,.32,.48); if(vH>0.) c=vR.y<.3?vec3(.9,.62,.55):vec3(.82,.3,.5); gl_FragColor=vec4(c*a*.017*vA,1.); }` })); clouds.frustumCulled = false; clouds.renderOrder = 2; scene.add(clouds);

  // --- the verses
  const sState = new Float32Array(N * 2), sGoal = new Float32Array(N * 2), sWait = new Float32Array(N), tone = new Float32Array(N); let stateBusy = false;
  for (let i = 0; i < N; i++) { tone[i] = Math.min(2, kinds[D.srcOf ? D.srcOf[i] : i < D.ot ? 0 : 1].kind); sState[i * 2 + 1] = sGoal[i * 2 + 1] = 1; } const srcOf = D.srcOf || tone; // the source of each star
  const starGeo = new T.BufferGeometry(); starGeo.setAttribute('position', attr(N, 3)); starGeo.setAttribute('pTo', attr(N, 3)); starGeo.setAttribute('aV', attr(N, 4, Uint8Array, true)); starGeo.setAttribute('aR', new T.BufferAttribute(starRand(N, 21), 4));
  starGeo.setAttribute('aTone', new T.BufferAttribute(tone, 1)); const stateAttr = new T.BufferAttribute(sState, 2); stateAttr.setUsage(T.DynamicDrawUsage); starGeo.setAttribute('aS', stateAttr);
  const stars = new T.Points(starGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${MORPH} ${HUSH} attribute float aTone; attribute vec2 aS; uniform float uPx,uDpr,uWord,uTime,uReveal,uFar,uVs,uSpot,uAir; uniform vec3 uCrowd; uniform vec4 uEach[${U.uEach.value.length}]; varying vec3 vC; varying vec4 vK; void main(){ vec3 p=place(); if(seen<=0.){ gl_Position=vec4(2.,2.,2.,1.); return; } vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; float z=max(.05,-mv.z);
     float hit=aS.x, em=aS.y; vec4 her=aTone>1.5?uEach[int(aV.w*255.+.5)%${U.uEach.value.length}]:vec4(uCrowd,1.); float b=.35+.65*pow(aR.w,4.); float world=(.022+.016*b)*uPx/z*(1.+hit*.22)*her.w; float b2=pow(aR.w,6.); float isHit=step(.01,hit); vec3 cw=mix(her.xyz,vec3(1.),smoothstep(1.52,1.6,hit)); // a few chosen stars always keep their full light
     float chosen=uSpot*smoothstep(.8,1.,em); float mn=mix((.95+.85*b2)*mix(.55,1.,uVs)*(1.+mix(.35,.22,uWord)*chosen),max((2.2+1.15*min(hit,1.4))*mix(.7,1.,uVs)*cw.x,.85),isHit)*uDpr; mn*=her.w; float core=max(world,mn); float dimW=min(1.,world/mn*1.4+.42);
     vec3 warm=mix(vec3(1.,.62,.3),vec3(1.,.84,.62),aR.z), cool=mix(vec3(.3,.55,1.),vec3(.66,.82,1.),aR.z); vec3 c=aTone>1.5?mix(vec3(1.,.27,.52),vec3(1.,.66,.8),aR.z):mix(warm,cool,aTone); // gold, blue, and rose for her
     float base=mix(.5+.7*b,.13+1.5*b2,uFar)*mix(1.,mix(.34,.3,uFar),uWord)*mix(.35,1.,em)*(1.+mix(1.5,1.1,uWord)*chosen)*uAir; float tw=1.+.22*sin(uTime*(1.1+aR.x*2.3)+aR.y*40.);
     vec3 hot=aTone>1.5?vec3(1.,.3,.56):mix(vec3(1.,.72,.34),vec3(.36,.63,1.),aTone); vC=mix(c*base*dimW*mix(.45,1.,uVs),hot*(1.15+.9*min(hit,1.6))*mix(1.,1.05*mix(.4,1.,uVs),uFar)*cw.y*mix(.02,1.,em),isHit)*tw*seen*uReveal*hush(); float k=mix(5.,mix(5.5,9.5,cw.z),isHit); vK=vec4(core,hit*em,k,cw.z); gl_PointSize=min(core*k,150.*uDpr); }`,
    fragmentShader: `varying vec3 vC; varying vec4 vK; void main(){ vec2 q=(gl_PointCoord-.5)*2.; float d=length(q); if(d>1.) discard; float isHit=step(.01,vK.y); float k=vK.z; float x=d*k; float core=exp(-x*x*.9); float halo=(1./(1.+x*x*.7)-1./(1.+k*k*.7)); halo=max(0.,halo)*mix(.3,.42*mix(.45,1.,vK.w),isHit);
     float sp=isHit*smoothstep(3.,9.,vK.x)*(exp(-abs(q.x)*34.)*(1.-abs(q.y))+exp(-abs(q.y)*34.)*(1.-abs(q.x)))*.32*(1.-d); vec3 w=mix(vC,vec3(dot(vC,vec3(.4)))+vC*.4,core*.62*mix(1.,mix(.3,1.,vK.w),isHit)); gl_FragColor=vec4(w*core*1.5+vC*(halo+sp),1.); }` })); stars.frustumCulled = false; stars.renderOrder = 4; scene.add(stars);

  // --- threads
  const MAXA = 5200, arcs = { n: 0, a: new Uint32Array(MAXA), b: new Uint32Array(MAXA), w: new Float32Array(MAXA), t0: new Float32Array(MAXA), dur: new Float32Array(MAXA), goal: new Float32Array(MAXA), rest: new Float32Array(MAXA), vis: new Float32Array(MAXA), kind: 0, born: 0, busy: false };
  const strip = (n, ease) => { const g = new T.InstancedBufferGeometry(), c = new Float32Array((n + 1) * 2 * 3), ix = []; for (let i = 0; i <= n; i++) { const t = ease ? .5 - .5 * Math.cos(Math.PI * i / n) : i / n; c.set([t, -1, 0, t, 1, 0], i * 6); if (i < n) { const k = i * 2; ix.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } } g.setAttribute('position', new T.BufferAttribute(c, 3)); g.setIndex(ix); g.instanceCount = 0; return g; };
  const strips = [strip(40, false), strip(96, true), strip(160, true), strip(480, true)]; // from many lines seen from afar to the few lines of one verse, which may pass right beside the viewer
  const mk = (name, n) => { const at = new T.InstancedBufferAttribute(new Float32Array(MAXA * n), n); at.setUsage(T.DynamicDrawUsage); for (const g of strips) g.setAttribute(name, at); return at; };
  const iA = mk('iA', 3), iB = mk('iB', 3), iC = mk('iC', 3), iD = mk('iD', 3), iT = mk('iT', 2), iP = mk('iP', 4);
  const arcMat = new T.ShaderMaterial({ ...add, side: T.DoubleSide, uniforms: { ...U, uWide: { value: 1 }, uFlow: { value: reduced ? 0 : 1 }, uVeil: { value: 1 } }, vertexShader: `attribute vec3 iA,iB,iC,iD; attribute vec2 iT; attribute vec4 iP; uniform vec2 uRes; uniform vec4 uAim; uniform float uDpr,uWide,uFar; varying float vT,vE,vW,vNear; varying vec4 vP; varying vec2 vTone;
     vec3 bz(float t){ float u=1.-t; return u*u*u*iA+3.*u*u*t*iC+3.*u*t*t*iD+t*t*t*iB; }
     vec3 way(float t){ float u=1.-t; return u*u*(iC-iA)+2.*u*t*(iD-iC)+t*t*(iB-iD); }
     void main(){ float t=position.x; vT=t; vE=position.y; vP=iP; vTone=iT; if(iP.y<.004){ gl_Position=vec4(2.,2.,2.,1.); return; } float away=min(distance(iA,uAim.xyz),distance(iB,uAim.xyz))/uAim.w; vNear=mix(mix(1.,.12,smoothstep(.45,1.3,away)),1.,smoothstep(0.,.25,uFar)); // close up, lines that only pass by step back
      // the direction on screen is worked out before dividing by the depth, so it holds on both sides of the viewer and the graphics chip can cut a line cleanly where it passes behind
      vec4 a=projectionMatrix*modelViewMatrix*vec4(bz(t),1.), v=projectionMatrix*modelViewMatrix*vec4(way(t),0.); vec2 d=(v.xy*a.w-a.xy*v.w)*uRes; float l=length(d); d=l>1e-12?d/l:vec2(1.,0.);
      float w=(1.1+2.6*iP.x)*uDpr*uWide; vW=w; gl_Position=a; gl_Position.xy+=vec2(-d.y,d.x)*position.y*w/uRes*2.*a.w; }`,
    fragmentShader: `precision highp float; varying float vT,vE,vW,vNear; varying vec4 vP; varying vec2 vTone; uniform float uTime,uFlow,uVeil; uniform vec4 uRing; uniform vec3 uRingK; void main(){ if(vP.y<.004||vT>vP.z) discard; float e=exp(-vE*vE*4.5); vec3 g=vec3(1.,.7,.33), u=vec3(.34,.62,1.); vec3 h=vec3(1.18,.4,.62); vec3 c=mix(vTone.x>1.5?h:mix(g,u,vTone.x),vTone.y>1.5?h:mix(g,u,vTone.y),smoothstep(.25,.75,vT));
      float head=exp(-pow((vP.z-vT)*22.,2.))*step(vP.z,.999)*3.; float f=fract(vT*1.15-uTime*(.07+.05*vP.w)+vP.w*7.); float pulse=uFlow*exp(-pow((f-.5)*13.,2.))*1.5; float ends=.55+.45*smoothstep(0.,.1,vT)*smoothstep(1.,.9,vT);
      float q=length((gl_FragCoord.xy-uRing.xy)*vec2(1.,uRingK.y)), calm=smoothstep(uRing.z*.2,uRing.z,q)*(1.-smoothstep(uRing.w,uRing.w*1.5,q)); // calm: the band where words stand on the lines
      gl_FragColor=vec4(c*e*vP.y*uVeil*vNear*(ends+pulse+head)*exp(-calm*uRingK.x),1.); }` });
  const arcMesh = new T.Mesh(strips[0], arcMat); arcMesh.frustumCulled = false; arcMesh.renderOrder = 3; scene.add(arcMesh);
  /* words standing on the lines: the lines sink to a glow in that band and keep their colour, and the few stars behind the words step back */
  const band = { on: false, x: 0, y: 0, a: 1, b: 2, tall: 1, k: 0 };
  function ringStep(dt) {
    const deep = Math.log(clamp(3.1 * Math.sqrt(arcs.n), 5, 24)); band.k += ((band.on ? deep : 0) - band.k) * (reduced ? 1 : 1 - Math.exp(-dt * 6)); if (!band.on && band.k < .004) band.k = 0;
    U.uRing.value.set(band.x * dpr, (H - band.y) * dpr, band.a * dpr, band.b * dpr); U.uRingK.value.set(band.k, 1 / band.tall, Math.min(1, band.k / deep));
  }
  const V3 = (a, i) => [a[i * 3], a[i * 3 + 1], a[i * 3 + 2]];
  /* Between a volume and another galaxy the lines run like the field between two magnets: they leave upwards from the core's side, those for one book of the Bible together,
     bow to the side on which that book stands, and split again on arrival. So they open into a wide airy sheaf and never all cross in one point. s, t: galaxies (their place in layout.source); K, k: the book that B belongs to. Returns the two handles of the curve. */
  function sheaf(A, B, s, t, K, k, Q = cur.source, mid = cur.mid) {
    const x = Q[t] - Q[s], z = Q[t + 2] - Q[s + 2], l = Math.hypot(x, z) || 1, px = -z / l, pz = x / l, side = (X, Z, j) => clamp((px * (X - Q[j]) + pz * (Z - Q[j + 2])) / Q[j + 3], -1, 1), out = px * ((Q[s] + Q[t]) / 2 - mid[0]) + pz * ((Q[s + 2] + Q[t + 2]) / 2 - mid[2]), d = Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]);
    const bow = (.2 * side(A[0], A[2], s) + .75 * (K ? side(K[k], K[k + 2], t) : side(B[0], B[2], t)) + .4 * clamp(out / 40, -1, 1)) * d * .29, h = d * .31 + 2.5, a = [], b = [];
    for (let j = 0; j < 3; j++) { const e = j === 1 ? h : (j ? pz : px) * bow; a[j] = lerp(A[j] + (A[j] - Q[s + j]) * .3, Q[s + j], .48) + e; b[j] = lerp(B[j], K ? K[k + j] : Q[t + j], K ? .48 : .3) + e; } return [a, b];
  }
  function bend(ai, bi, k) { // threads leave a book together, travel as a bundle, and split again on arrival
    const A = V3(live, ai), B = V3(live, bi), ba = D.bookOf[ai], bb = D.bookOf[bi], K = cur.book, d = Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]), same = ba === bb; let ca = [], cb = [], near = .12;
    if (!(d < 5000)) { for (const x of [iA, iB, iC, iD]) x.array.fill(0, k * 3, k * 3 + 3); return; } // one end is in a galaxy that is off
    if (cur.key === 'twin' && srcOf[ai] !== srcOf[bi] && (tone[ai] > 1 || tone[bi] > 1)) { near = .18; if (tone[ai] > 1) [ca, cb] = sheaf(A, B, srcOf[ai] * 4, srcOf[bi] * 4, tone[bi] > 1 ? null : K, bb * 4); else [cb, ca] = sheaf(B, A, srcOf[bi] * 4, srcOf[ai] * 4, K, ba * 4); }
    else {
      const pull = same || arcs.kind === 2 ? 0 : .62; for (let j = 0; j < 3; j++) { ca[j] = lerp(A[j], K[ba * 4 + j], pull); cb[j] = lerp(B[j], K[bb * 4 + j], pull); }
      const h = same ? d * .55 + .15 : d * .36 + 2.5; ca[1] += h; cb[1] += h; const m = same ? 0 : .16; if (cur.key === 'milkyway') { ca[0] *= 1 - m; ca[2] *= 1 - m; cb[0] *= 1 - m; cb[2] *= 1 - m; }
    }
    iA.array.set(A, k * 3); iB.array.set(B, k * 3); iC.array.set([lerp(ca[0], cb[0], near), ca[1], lerp(ca[2], cb[2], near)], k * 3); iD.array.set([lerp(cb[0], ca[0], near), cb[1], lerp(cb[2], ca[2], near)], k * 3);
  }
  /* From one arrangement to the next. A star whose source stays on flies to its new place; one that comes gathers into its galaxy out of a wide slow whirl; one that goes drifts back into it and fades. */
  function whirl(L, s, from, i, to, j, x, y, z) { // where a star of source s comes from or goes to
    const c = L.key === 'twin' ? [0, 1, 2].map(k => L.source[s * 4 + k]) : [0, 0, 0], R = L.key === 'twin' ? L.source[s * 4 + 3] : 60, a = .7 + .9 * x, q = 1.35 + 1.1 * y, u = from[i] - c[0], v = from[i + 2] - c[2], C = Math.cos(a) * q, S = Math.sin(a) * q;
    to[j] = c[0] + u * C + v * S; to[j + 1] = from[i + 1] + (z - .5) * R * .9; to[j + 2] = c[2] - u * S + v * C;
  }
  function flow(geo, from, to, n, at, s, was, is, rose, still) { // n points from place `at` on: from and to are where they stand before and after, or null when their source is off
    const g = geo.attributes, A = g.position.array, B = g.pTo.array, V = g.aV.array, R = g.aR.array; if (from) A.set(from, at * 3); if (to) B.set(to, at * 3);
    for (let i = at, j = at * 3, v = at * 4; i < at + n; i++, j += 3, v += 4) {
      if (!from && to) whirl(is, s, B, j, A, j, R[v + 1], R[v + 2], R[v + 3]); else if (from && !to) whirl(was, s, A, j, B, j, R[v + 1], R[v + 2], R[v + 3]);
      V[v] = from ? 255 : 0; V[v + 1] = to ? 255 : 0; V[v + 2] = !from || !to ? 0 : still ? Math.min(255, 5 * Math.hypot(B[j] - A[j], B[j + 1] - A[j + 1], B[j + 2] - A[j + 2])) : 255; V[v + 3] = rose; }
  }
  function startShape(L) {
    keep = -1; if (!(morphing && morph === 0)) prev = cur; cur = L; discsOf(cur); const still = !(prev.plain && cur.plain), was = s => prev.isOn[s], is = s => cur.isOn[s]; // still: a star that hardly moves does not swirl either
    let last = 0; kinds.forEach((k, s) => { if (!was(s) && !is(s)) { const V = starGeo.attributes.aV.array; V.fill(0, k.from * 4, k.to * 4); return; } last = k.to; flow(starGeo, was(s) ? prev.pos.subarray(k.from * 3, k.to * 3) : null, is(s) ? cur.pos.subarray(k.from * 3, k.to * 3) : null, k.to - k.from, k.from, s, prev, cur, s, still); });
    starGeo.setDrawRange(0, last); for (const k of ['position', 'pTo', 'aV']) starGeo.attributes[k].needsUpdate = true;
    // faint stars: first the Bible's, then hers, as many of each volume as there is room for
    const bible = L => L.isOn[0] || L.isOn[1], g = dustGeo.attributes, V = g.aV.array, seenOf = (L, o) => bible(L) && (o > 1 || L.isOn[o]) ? 255 : 0; g.position.array.set(prev.dust); g.pTo.array.set(cur.dust);
    for (let i = 0, v = 0, a = prev.bible.dustOf, b = cur.bible.dustOf; i < DUST; i++, v += 4) { V[v] = seenOf(prev, a[i]); V[v + 1] = seenOf(cur, b[i]); V[v + 2] = 255; V[v + 3] = 0; if (still) { const j = i * 3, A = g.position.array, B = g.pTo.array; V[v + 2] = Math.min(255, 5 * Math.hypot(B[j] - A[j], B[j + 1] - A[j + 1], B[j + 2] - A[j + 2])); } }
    const share = L => { let n = 0; for (const x of L.hers.values()) n += x.dust.length / 3; return Math.min(1, HERS / Math.max(1, n)); }, ids = [...new Set([...prev.hers.keys(), ...cur.hers.keys()])].sort((a, b) => a - b), q = Math.min(share(prev), share(cur)); let at = DUST, puff = CLOUDS;
    for (const s of ids) { const a = prev.hers.get(s), b = cur.hers.get(s), look = !a || b && b.look.length > a.look.length ? b.look : a.look, n = Math.min(Math.floor(Math.max(a?.dust.length || 0, b?.dust.length || 0) / 3 * q), DUST + HERS - at); g.aR.array.set(look.subarray(0, n * 4), at * 4); const na = a ? Math.min(n, a.dust.length / 3) : 0, nb = b ? Math.min(n, b.dust.length / 3) : 0, both = Math.min(na, nb); // a galaxy that grows gains faint stars, one that shrinks loses some
      if (both) flow(dustGeo, a.dust.subarray(0, both * 3), b.dust.subarray(0, both * 3), both, at, s, prev, cur, 255, still); if (n > both) flow(dustGeo, na > both ? a.dust.subarray(both * 3, n * 3) : null, nb > both ? b.dust.subarray(both * 3, n * 3) : null, n - both, at + both, s, prev, cur, 255, still); at += n; }
    dustGeo.setDrawRange(0, at); for (const k of ['position', 'pTo', 'aV', 'aR']) if (k !== 'aR' || ids.length) g[k].needsUpdate = true;
    const c = cloudGeo.attributes; c.pFrom.array.set(prev.clouds); c.pTo.array.set(cur.clouds); for (let i = 0; i < CLOUDS; i++) c.aK.array.set([seenOf(prev, prev.bible.cloudOf[i]) / 255, seenOf(cur, cur.bible.cloudOf[i]) / 255, 1, 0], i * 4);
    for (const s of ids) { const a = prev.hers.get(s), b = cur.hers.get(s), m = (a || b).clouds.length / 3; for (let i = 0; i < m && puff < PUFFS; i++, puff++) { c.pFrom.array.set((a || b).clouds.subarray(i * 3, i * 3 + 3), puff * 3); c.pTo.array.set((b || a).clouds.subarray(i * 3, i * 3 + 3), puff * 3); c.aK.array.set([a ? 1 : 0, b ? 1 : 0, (b || a).k, 1], puff * 4); } }
    cloudGeo.instanceCount = puff; for (const k of ['pFrom', 'pTo', 'aK']) c[k].needsUpdate = true;
    for (let k = 0; k < arcs.n; k++) if (!is(srcOf[arcs.a[k]]) || !is(srcOf[arcs.b[k]])) { arcs.goal[k] = arcs.rest[k] = 0; arcs.busy = true; } // lines to a galaxy that goes, go first
    morph = 0; U.uMorph.value = 0; morphing = true;
  }
  const arrive = () => { morphing = false; morph = 1; U.uMorph.value = 1; live.set(cur.pos); if (arcs.n) bendAll(); };
  /* a choice made while the stars are still moving is honoured as soon as they settle, which they then do faster; one made before they have moved at all simply takes its place */
  function ask(key, on) {
    if (morphing && morph > 0) { queued = same(cur, key, on) ? null : same(next(), key, on) ? queued : shapeOf(key, on); return true; }
    if (same(cur, key, on)) return morphing; if (morphing && same(prev, key, on)) { cur = prev; startShape(cur); arrive(); return false; }
    startShape(shapeOf(key, on)); if (!(prev.plain && cur.plain)) { if (aim) fly(aim(), 2300); if (reduced) fadeT = 0; } return true; // the camera goes along; with less motion the new sky fades in
  }
  function advance() { // the same way for the stars on the CPU as on the graphics chip
    const g = starGeo.attributes, R = g.aR.array, A = g.position.array, B = g.pTo.array, V = g.aV.array;
    for (let s = 0; s < kinds.length; s++) if (prev.isOn[s] || cur.isOn[s]) for (let i = kinds[s].from; i < kinds[s].to; i++) { let k = clamp(morph * 1.55 - R[i * 4] * .55, 0, 1); k = k * k * (3 - 2 * k); const j = i * 3; let x = A[j] + (B[j] - A[j]) * k, y = A[j + 1] + (B[j + 1] - A[j + 1]) * k, z = A[j + 2] + (B[j + 2] - A[j + 2]) * k;
      const w = Math.sin(3.14159 * k) * (V[i * 4 + 2] / 255), a = w * .9 * (R[i * 4 + 1] - .25), c = Math.cos(a), t = Math.sin(a); live[j] = c * x + t * z; live[j + 2] = -t * x + c * z; live[j + 1] = y + w * (R[i * 4 + 2] - .5) * 26; }
  }
  const bendAll = () => { for (let k = 0; k < arcs.n; k++) bend(arcs.a[k], arcs.b[k], k); iA.needsUpdate = iB.needsUpdate = iC.needsUpdate = iD.needsUpdate = true; };
  /* list: [a, b, weight 0..1, brightness?]; kind 0 = word web, 1 = one verse's links, 2 = burst */
  const dimOf = (n, kind) => lerp(.42, 1, U.uVs.value) * (cur.turns ? 1 : .8) * (kind ? clamp(1.9 / Math.sqrt(n + 1), .052, .8) : clamp(2.5 / Math.sqrt(n + 1), .046, .55));
  function setArcs(list, kind = 0, spread = 1.1, wait = .15) {
    const n = arcs.n = Math.min(MAXA, list.length); arcs.kind = kind; arcs.born = clock; arcs.busy = true; const r = rng(31 + n), dim = arcs.dim = dimOf(n, kind);
    for (let k = 0; k < n; k++) { const [a, b, w, g] = list[k]; arcs.a[k] = a; arcs.b[k] = b; arcs.w[k] = w; arcs.goal[k] = arcs.rest[k] = g ?? dim * (.45 + 1.1 * w); arcs.vis[k] = 0; arcs.t0[k] = wait + (kind === 2 ? r() * spread * .7 : k / n * spread); arcs.dur[k] = .8 + r() * .7;
      iT.array.set([tone[a], tone[b]], k * 2); iP.array.set([w, 0, 0, r()], k * 4); }
    iT.needsUpdate = iP.needsUpdate = true; for (const g of strips) g.instanceCount = n; arcMat.uniforms.uWide.value = kind === 1 ? 1.5 : 1; bendAll();
  }
  function arcFocus(test, gain = 2.8) { for (let k = 0; k < arcs.n; k++) { const w = arcs.w[k], base = arcs.dim; arcs.goal[k] = !test ? arcs.rest[k] : test(arcs.a[k], arcs.b[k]) ? Math.max(arcs.rest[k], Math.min(.6, base * gain * (.45 + .8 * w))) : base * .05; } arcs.busy = true; }

  // --- light bloom and film response
  let rtMain, mips = []; const BL = 6;
  const down = new T.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: null }, px: { value: new T.Vector2() }, first: { value: 0 } }, vertexShader: FS_VERT, fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float first; vec3 s(vec2 o){ vec3 c=texture2D(t,vUv+o*px).rgb; if(first>.5){ c=min(c,vec3(9.)); } return c; } void main(){ vec3 a=s(vec2(-1.,-1.))+s(vec2(1.,-1.))+s(vec2(-1.,1.))+s(vec2(1.,1.)); vec3 b=s(vec2(-2.,0.))+s(vec2(2.,0.))+s(vec2(0.,-2.))+s(vec2(0.,2.)); vec3 e=s(vec2(-2.,-2.))+s(vec2(2.,-2.))+s(vec2(-2.,2.))+s(vec2(2.,2.)); gl_FragColor=vec4(s(vec2(0.))*.125+a*.125+b*.0625+e*.03125,1.); }` });
  const up = new T.ShaderMaterial({ ...add, uniforms: { t: { value: null }, px: { value: new T.Vector2() }, k: { value: 1 } }, vertexShader: FS_VERT, fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c=texture2D(t,vUv).rgb*4.; c+=2.*(texture2D(t,vUv+vec2(px.x,0.)).rgb+texture2D(t,vUv-vec2(px.x,0.)).rgb+texture2D(t,vUv+vec2(0.,px.y)).rgb+texture2D(t,vUv-vec2(0.,px.y)).rgb); c+=texture2D(t,vUv+px).rgb+texture2D(t,vUv-px).rgb+texture2D(t,vUv+vec2(px.x,-px.y)).rgb+texture2D(t,vUv+vec2(-px.x,px.y)).rgb; gl_FragColor=vec4(c/16.*k,1.); }` });
  const final = new T.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: null }, b: { value: null }, uTime: U.uTime, uFade: { value: 0 }, uHue: { value: 0 }, uGlow: { value: .15 }, uAsp: { value: 1 }, uC: { value: new T.Vector2(.5, .5) } }, vertexShader: FS_VERT, fragmentShader: `precision highp float; varying vec2 vUv; uniform sampler2D t,b; uniform float uTime,uFade,uAsp,uHue,uGlow; uniform vec2 uC;
     vec3 film(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); } float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+uTime)*43758.5453); }
     void main(){ vec2 q=(vUv-uC)*vec2(uAsp,1.); float v=length(q); vec3 sky=mix(vec3(.0068,.0082,.0165),vec3(.0016,.0019,.0042),smoothstep(0.,1.,v)); vec3 c=texture2D(t,vUv).rgb+texture2D(b,vUv).rgb*uGlow+sky; c*=1.-.42*smoothstep(.45,1.25,v); c*=.92; float pk=max(c.r,max(c.g,c.b)); vec3 f=film(c); c=mix(f,c/max(pk,1e-4)*film(vec3(pk)).r,uHue*smoothstep(.25,.9,pk)); c=pow(c,vec3(1./2.2)); c+=(h(gl_FragCoord.xy)-.5)/150.; gl_FragColor=vec4(c*uFade,1.); }` });

  // --- size, camera
  let W = 1, H = 1, dpr = 1, maxDpr = Math.min(devicePixelRatio || 1, 2), inset = { l: 0, b: 0, t: 0 }, frames = 0; const eye = { l: 0, b: 0, age: 0 }; // eye follows inset softly, so a panel that changes size never jolts the sky
  function resize() {
    W = canvas.clientWidth || innerWidth; H = canvas.clientHeight || innerHeight; dpr = maxDpr; renderer.setPixelRatio(dpr); renderer.setSize(W, H, false);
    rtMain?.dispose(); mips.forEach(m => m.dispose()); const w = Math.floor(W * dpr), h = Math.floor(H * dpr), o = { type: T.HalfFloatType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter };
    rtMain = new T.WebGLRenderTarget(w, h, o); mips = []; let mw = w, mh = h; for (let i = 0; i < BL; i++) { mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1); mips.push(new T.WebGLRenderTarget(mw, mh, o)); }
    U.uDpr.value = dpr; U.uPx.value = h / (2 * Math.tan(cam.fov * Math.PI / 360)); arcMat.uniforms.uRes.value.set(w, h); final.uniforms.uAsp.value = W / H; view();
  }
  function view() {
    cam.aspect = W / H; cam.setViewOffset(W, H, -eye.l / 2, eye.b / 2, W, H); cam.updateProjectionMatrix();
    U.uVs.value = clamp((Math.min(W - eye.l, (H - eye.b) * 1.25) - 300) / 560, 0, 1); final.uniforms.uC.value.set(.5 + eye.l / 2 / W, .5 + eye.b / 2 / H);
  }
  const fit = () => { const aw = W - inset.l, ah = H - inset.b; return Math.max(.92, 1.2 * H / aw, .86 * H / ah); };
  /* The view of the whole: the camera distance and target that put the outline of the shape inside the free part of the screen with even margins.
     With lines showing, the outline includes the arches they make above the stars. */
    const V3b = (a, i) => [a[i * 4], a[i * 4 + 1], a[i * 4 + 2]];
  function outline(L, arched) {
    const id = 'outline' + arched; if (L[id]) return L[id]; const P = [], some = L.on.reduce((a, s) => a + kinds[s].to - kinds[s].from, 0), each = (n, f) => { const by = Math.max(1, Math.round(some / n)); for (let i = 0; i < N; i += by) if (L.isOn[srcOf[i]]) f(i * 3); }, A = L.pos;
    if (L.turns) { // a ring, so the frame still fits as the galaxy turns
      const R = []; each(4443, i => R.push(Math.hypot(A[i], A[i + 2]))); R.sort((a, b) => a - b); const q = R[Math.floor(R.length * .997)]; for (let i = 0; i < 72; i++) P.push(q * Math.cos(i * TAU / 72), 0, q * Math.sin(i * TAU / 72));
      if (arched) for (let i = 0; i < 24; i++) P.push(62 * Math.cos(i * TAU / 24), 34, 62 * Math.sin(i * TAU / 24));
    } else { each(6220, i => P.push(A[i], A[i + 1], A[i + 2])); if (arched && L.isOn[0] && L.isOn[1]) P.push(-62, 38, -20, -20, 48, 0, 20, 48, 6, 50, 40, 14); }
    if (arched && L.at) for (const s of L.on) if (s > 1) for (const t of [0, 1]) if (L.isOn[t]) { const Q = L.source, A = V3b(Q, s), B = V3b(Q, t), r = Q[t * 4 + 3] * .5; for (const j of [-r, r]) { const E = [B[0] + j, B[1], B[2] + j * .4], [a, b] = sheaf(A, E, s * 4, t * 4, null, 0, Q, L.mid); for (const q of [.25, .5, .75]) for (let i = 0, u = 1 - q; i < 3; i++) P.push(u * u * u * A[i] + 3 * u * u * q * a[i] + 3 * u * q * q * b[i] + q * q * q * E[i]); } }
    return L[id] = P;
  }
  function homeOf(L) {
    const h = SHAPES[L.key].home, arched = arcs.n > 0, id = [arched, W, H, inset.l, inset.b, inset.t].join(), framed = L.frames; if (framed.has(id)) { const g = framed.get(id); return { ...g, t: g.t.slice() }; }
    let pol = h.pol; const P = outline(L, arched), sa = Math.sin(h.az), ca = Math.cos(h.az), f = H / (2 * Math.tan(cam.fov * Math.PI / 360)), slim = W - inset.l < 620;
    const name = L.at && !L.plain ? 20 : 0 /* each galaxy has its name beside it */, box = { l: slim ? 14 : 34, r: slim ? 14 : 46, t: Math.max(slim ? 62 : 58, inset.t ? inset.t + 14 : 0) + name, b: (slim ? 14 : 30) + name }, bw = Math.max(60, W - inset.l - box.l - box.r), bh = Math.max(60, H - inset.b - box.t - box.b), mx = (box.l - box.r) / 2, my = (box.b - box.t) / 2; // box centre, measured from the free centre, y up
    if (L.at && !L.plain && !L.turns) pol = lerp(pol, .48, smooth((1.3 - bw / bh) / .3)); const sp = Math.sin(pol), cp = Math.cos(pol); // on an upright screen a sky of many galaxies is seen from higher up, which makes the picture taller
    let tr = 0, tu = 0, d = h.dist;
    for (let n = 0; n < 16; n++) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < P.length; i += 3) { const x = P[i], y = P[i + 1], z = P[i + 2], q = f / Math.max(1, d - (x * sp * sa + y * cp + z * sp * ca)), u = (x * ca - z * sa - tr) * q, v = (-x * cp * sa + y * sp - z * cp * ca - tu) * q; if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v; }
      tr += ((x0 + x1) / 2 - mx) * d / f; tu += ((y0 + y1) / 2 - my) * d / f; d *= lerp(1, Math.max((x1 - x0) / bw, (y1 - y0) / bh), .8); }
    // a target on the turning axis keeps the slow drift from carrying the galaxy sideways
    const t = L.turns ? [tr * ca, tu / sp, -tr * sa] : [tr * ca - tu * cp * sa, tu * sp, -tr * sa - tu * cp * ca]; if (L.turns) d -= t[1] * cp;
    const g = { t, d, az: h.az, pol }; if (framed.size > 60) framed.clear(); framed.set(id, g); return { ...g, t: t.slice() };
  }
  /* the shape the stars are in, or are on their way to. The camera always aims there, never at a star in mid-flight. */
  const next = () => queued || cur, spot = i => V3(next().pos, i);
  const C = { t: [0, 0, 0], d: 232, az: 0, pol: .8 }, G = { t: [0, 0, 0], d: 232, az: 0, pol: .8 }; let flight = null, idle = 0, clock = 0, drift = 0, sway = 0;
  const D_MIN = .42, far = () => Math.max(620, homeOf(next()).d * 1.3);
  /* aim: what the camera was last asked to show. While the visitor has not steered away from it, a change of window or panel size reframes it. */
  let aim = null; const go = (goal, ms) => { aim = goal; keep = -1; wake(); fly(goal(), ms); };
  function reframe() {
    if (!aim) return; const g = aim(), a = flight ? flight.goal : G, l = Math.log(clamp(g.d, D_MIN, far()) / a.d), t = g.t.map((x, j) => x - a.t[j]); if (Math.abs(l) < .004 && Math.hypot(...t) < a.d * .002) return;
    if (!flight) { const f = fadeT; fly({ t: g.t, d: g.d }, 800); if (reduced) fadeT = f; return; } if ((1 - flight.t) * flight.ms < 350) { flight.late = true; return; }
    flight.fix.push({ at: flight.t, t, l }); flight.goal = { t: g.t.slice(), d: a.d * Math.exp(l) }; // bend the path already under way towards the new end
  }
  function fly(goal, ms) { // smooth zoom-and-pan: pull back just enough to keep your bearings, then dive in
    const t0 = C.t.slice(), t1 = goal.t.slice(), w0 = C.d, w1 = clamp(goal.d, D_MIN, far()), u1 = Math.hypot(t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2]), rho = 1.1, az0 = C.az; let az1 = goal.az ?? C.az; while (az1 - az0 > Math.PI) az1 -= TAU; while (az0 - az1 > Math.PI) az1 += TAU; const p0 = C.pol, p1 = goal.pol ?? C.pol;
    if (reduced) { Object.assign(C, { t: t1, d: w1, az: az1, pol: p1 }); Object.assign(G, { t: t1.slice(), d: w1, az: az1, pol: p1 }); flight = null; fadeT = 0; return; }
    let Sx, f; if (u1 < 1e-4) { Sx = Math.log(w1 / w0) / rho; f = s => [0, w0 * Math.exp(rho * s)]; Sx = Math.abs(Sx); const sg = w1 < w0 ? -1 : 1; f = s => [0, w0 * Math.exp(sg * rho * s)]; }
    else { const r2 = rho * rho, b = i => { const w = i ? w1 : w0; return (w1 * w1 - w0 * w0 + (i ? -1 : 1) * r2 * r2 * u1 * u1) / (2 * w * r2 * u1); }, r = i => Math.log(-b(i) + Math.sqrt(b(i) ** 2 + 1)), r_0 = r(0); Sx = (r(1) - r_0) / rho; const ch = Math.cosh(r_0), sh = Math.sinh(r_0); f = s => [w0 / (r2 * u1) * (ch * Math.tanh(rho * s + r_0) - sh), w0 * ch / Math.cosh(rho * s + r_0)]; }
    flight = { f, S: Sx, t: 0, ms: ms || clamp(Sx * 620, 700, 2300), t0, t1, az0, az1, p0, p1, goal: { t: t1.slice(), d: w1 }, fix: [], late: false };
  }
  const stopFlight = () => { if (flight) { flight = null; G.t = C.t.slice(); G.d = C.d; G.az = C.az; G.pol = C.pol; } };
  const cameraDirty = { v: true }; const pv = new T.Matrix4();
  function placeCamera() { const sp = Math.sin(C.pol), x = C.d * sp * Math.sin(C.az), y = C.d * Math.cos(C.pol), z = C.d * sp * Math.cos(C.az); cam.position.set(C.t[0] + x, C.t[1] + y, C.t[2] + z); cam.up.set(0, 1, 0); cam.lookAt(C.t[0], C.t[1], C.t[2]); cam.near = Math.max(.004, C.d * .01); cam.far = 4000; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); }
  function project(x, y, z, o) { const e = pv.elements, w = e[3] * x + e[7] * y + e[11] * z + e[15]; o[2] = w; if (w <= .001) { o[0] = o[1] = -9999; return o; } o[0] = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * W; o[1] = (.5 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5) * H; return o; }

  // --- picking
  const tp = [0, 0, 0];
  function pick(mx, my, radius, only, at = live) { let best = -1, bd = radius * radius; const e = pv.elements; const on = (at === live ? cur : next()).isOn; for (let i = 0; i < N; i++) { if (only && !(sGoal[i * 2] > 0) || !on[srcOf[i]]) continue; const x = at[i * 3], y = at[i * 3 + 1], z = at[i * 3 + 2], w = e[3] * x + e[7] * y + e[11] * z + e[15]; if (w < .02) continue; const sx = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * W - mx; if (sx > radius || sx < -radius) continue; const sy = (.5 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5) * H - my, d = sx * sx + sy * sy + w * .02; if (d < bd) { bd = d; best = i; } } return best; }

  function middle() { // the star nearest the middle of the free screen, preferring those about as far away as the camera's target
    const mx = (W + inset.l) / 2, my = (H - inset.b + inset.t) / 2, e = pv.elements, { pos: at, isOn: on } = next(); let best = -1, bd = 1e12; for (let i = 0; i < N; i++) { if (!on[srcOf[i]]) continue; const x = at[i * 3], y = at[i * 3 + 1], z = at[i * 3 + 2], w = e[3] * x + e[7] * y + e[11] * z + e[15]; if (w < C.d * .3) continue; const sx = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * W - mx, sy = (.5 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5) * H - my, sz = (w / C.d - 1) * 160, d = sx * sx + sy * sy + sz * sz; if (d < bd) { bd = d; best = i; } } return best; }

  // --- input
  const ptr = new Map(); let moved = 0, anchor = -1, anchorT = 0, pinch = 0, downAt = null, keep = -1; // keep: the star the plus button is travelling to
  const wake = () => { idle = 0; };
  canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; downAt = [e.clientX, e.clientY, performance.now()]; stopFlight(); wake(); canvas.classList.add('drag'); });
  canvas.addEventListener('pointermove', e => {
    const p = ptr.get(e.pointerId); if (!p) { emit('hover', [e.clientX, e.clientY, e.pointerType]); return; }
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy); wake(); if (moved > 5) aim = null;
    if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoomAt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, pinch / d); pinch = d; pan(dx / 2, dy / 2); return; }
    if (e.shiftKey || e.buttons === 2) { keep = -1; pan(dx, dy); } else { G.az -= dx * .0052; G.pol = clamp(G.pol - dy * .0042, .08, 1.5); }
  });
  const upFn = e => { if (!ptr.has(e.pointerId)) return; ptr.delete(e.pointerId); if (ptr.size < 2) pinch = 0; if (!ptr.size) canvas.classList.remove('drag'); if (e.type === 'pointerup' && moved < 6 && !ptr.size) emit('tap', [e.clientX, e.clientY, e.pointerType]); };
  canvas.addEventListener('pointerup', upFn); canvas.addEventListener('pointercancel', upFn); canvas.addEventListener('pointerleave', () => emit('leave')); canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('wheel', e => { e.preventDefault(); stopFlight(); wake(); const k = e.deltaMode === 1 ? 18 : 1; zoomAt(e.clientX, e.clientY, Math.exp(clamp(e.deltaY * k, -160, 160) * (e.ctrlKey ? .009 : .0021))); }, { passive: false });
  function pan(dx, dy) { const s = G.d / U.uPx.value * dpr, m = cam.matrixWorld.elements; for (let j = 0; j < 3; j++) G.t[j] += (-dx * m[j] + dy * m[4 + j]) * s; }
  function zoomAt(x, y, f) { // zoom towards the star nearest the pointer, so diving in always lands somewhere
    emit('zoom'); aim = null; keep = -1; const now = performance.now(), d0 = G.d; G.d = clamp(G.d * f, D_MIN, far()); const k = 1 - G.d / d0; if (now - anchorT > 320) anchor = pick(x, y, morphing ? 1e4 : 260, false, next().pos); anchorT = now;
    if (f < 1 && anchor >= 0) for (let j = 0; j < 3; j++) G.t[j] = lerp(G.t[j], next().pos[anchor * 3 + j], clamp(k * 1.25, 0, 1)); else if (f > 1 && G.d > 60) { const h = homeOf(next()).t, q = clamp(-k * .8, 0, .5) * smooth((G.d - 60) / 140); for (let j = 0; j < 3; j++) G.t[j] = lerp(G.t[j], h[j], q); }
  }

  // --- frame
  let last = performance.now(), slow = 0, steady = 0, patience = 420, fadeT = 0, running = true; const sharpest = maxDpr;
  function step(now) {
    if (!running) return; requestAnimationFrame(step); let dt = Math.min(.05, (now - last) / 1000); const raw = (now - last) / 1000; last = now; clock += dt; idle += dt; frames++;
    if (frames > 40 && raw < .4 && (!reduced || ptr.size)) { // a still sky has no frame rate to protect
      slow = raw > .024 ? slow + 1 : Math.max(0, slow - .5); if (slow > 45 && maxDpr > .8) { maxDpr = Math.max(.75, maxDpr * .8); slow = steady = 0; resize(); }
      steady = raw < .019 ? steady + 1 : Math.max(0, steady - 40); if (maxDpr < sharpest && steady > patience && idle > .6 && !flight) { maxDpr = Math.min(sharpest, maxDpr * 1.25); steady = 0; patience *= 2; resize(); } } // sharp again after some smooth seconds, more slowly each time
    U.uTime.value = reduced ? 0 : clock % 1000; // a still sky when the visitor asks for less motion
    U.uReveal.value = Math.min(1, U.uReveal.value + dt * .8); fadeT = Math.min(1, fadeT + dt * 1.1); final.uniforms.uFade.value = smooth(fadeT);
    if (eye.l !== inset.l || eye.b !== inset.b) { eye.age += dt; const k = frames < 2 || reduced ? 1 : 1 - Math.exp(-dt * 9 * Math.min(1, eye.age * 4)); for (const j of ['l', 'b']) eye[j] = Math.abs(inset[j] - eye[j]) < .3 ? inset[j] : lerp(eye[j], inset[j], k); view(); }
    // camera
    if (flight) { flight.t += dt * 1000 / flight.ms; const e = smooth(smooth(flight.t) * .55 + flight.t * .45), done = flight.t >= 1, k = done ? 1 : e, [u, w] = flight.f(k * flight.S), L1 = Math.hypot(flight.t1[0] - flight.t0[0], flight.t1[1] - flight.t0[1], flight.t1[2] - flight.t0[2]), q = done || L1 < 1e-4 ? (done ? 1 : k) : clamp(u, 0, 1);
      const qq = L1 < 1e-4 ? k : done ? 1 : clamp(u / 1, 0, 1); for (let j = 0; j < 3; j++) C.t[j] = lerp(flight.t0[j], flight.t1[j], qq); C.d = Math.max(w, D_MIN); for (const x of flight.fix) { const q = done ? 1 : smooth((flight.t - x.at) / (1 - x.at)); for (let j = 0; j < 3; j++) C.t[j] += x.t[j] * q; C.d *= Math.exp(x.l * q); } C.az = lerp(flight.az0, flight.az1, e); C.pol = lerp(flight.p0, flight.p1, e);
      G.t = C.t.slice(); G.d = C.d; G.az = C.az; G.pol = C.pol; if (done) { const late = flight.late; flight = null; if (late) reframe(); } }
    else { const wide = smooth((C.d - 40) / 120); if (!reduced && idle > 3.5 && !ptr.size) {
        if (!drift) sway = 0; drift = Math.min(1, drift + dt * .4); const v = dt * .018 * drift * (.25 + .75 * wide); // one galaxy turns for ever; two of them sway, and so does a chosen pair, so nothing slides behind a panel
        if (!cur.turns || arcs.kind === 1) { sway += v / .26; G.az += v * Math.cos(sway); } else G.az += v; } else drift = 0; const k = 1 - Math.exp(-dt * 11); for (let j = 0; j < 3; j++) C.t[j] += (G.t[j] - C.t[j]) * k; C.d *= Math.exp((Math.log(G.d) - Math.log(C.d)) * k); C.az += (G.az - C.az) * k; C.pol += (G.pol - C.pol) * k; }
    placeCamera(); const near = C.d / Math.max(1, fit()); // distance as it feels on this screen: a phone stands further back to see the same thing
    U.uFar.value = smooth((near - 22) / 120); U.uAim.value.set(C.t[0], C.t[1], C.t[2], near); crowd(dt, near); ringStep(dt);
    arcMesh.geometry = strips[arcs.n <= 100 ? 3 : arcs.n <= 420 || near < 135 && arcs.n <= 1400 ? 2 : near < 135 ? 1 : 0];
    // morph between shapes
    if (morphing) { morph = Math.min(1, morph + dt / (reduced ? .01 : queued ? .5 : 2.4)); U.uMorph.value = morph; advance();
      if (morph >= 1) { morphing = false; live.set(cur.pos); if (arcs.n) bendAll(); if (queued) { const q = queued; queued = null; startShape(q); emit('reshape', q.key); } else { emit('shape', cur.key); reframe(); } } }
    drawDiscs(near);
    // star brightness easing
    if (stateBusy) { let busy = false; const k = 1 - Math.exp(-dt * 7); for (let i = 0; i < N * 2; i++) { const g = sGoal[i], c = sState[i]; if (c !== g) { const v = i >> 1; if (sWait[v] > 0) { if (!(i & 1)) sWait[v] -= dt; busy = true; continue; } const d = g - c; sState[i] = Math.abs(d) < .006 ? g : c + d * k; busy = true; } } stateAttr.needsUpdate = true; stateBusy = busy; }
    U.uWord.value += (wordGoal - U.uWord.value) * (1 - Math.exp(-dt * 3.2));
    // threads grow, then flow
    if (arcs.busy) { let busy = false; const age = clock - arcs.born, k = 1 - Math.exp(-dt * 8); for (let i = 0; i < arcs.n; i++) { const g = clamp((age - arcs.t0[i]) / arcs.dur[i], 0, 1), gr = reduced ? 1 : 1 - Math.pow(1 - g, 2.4); arcs.vis[i] += (arcs.goal[i] - arcs.vis[i]) * k; iP.array[i * 4 + 1] = arcs.vis[i]; iP.array[i * 4 + 2] = g >= 1 ? 1.01 : gr; if (g < 1 || Math.abs(arcs.goal[i] - arcs.vis[i]) > .001) busy = true; } iP.needsUpdate = true; arcs.busy = busy; }
    if (morphing && arcs.n) bendAll();
    renderer.setRenderTarget(rtMain); renderer.setClearColor(0, 1); renderer.clear(); renderer.render(scene, cam);
    let src = rtMain; for (let i = 0; i < BL; i++) { down.uniforms.t.value = src.texture; down.uniforms.px.value.set(1 / src.width, 1 / src.height); down.uniforms.first.value = i ? 0 : 1; pass(down, mips[i]); src = mips[i]; }
    for (let i = BL - 1; i > 0; i--) { up.uniforms.t.value = mips[i].texture; up.uniforms.px.value.set(1.2 / mips[i].width, 1.2 / mips[i].height); up.uniforms.k.value = .92; pass(up, mips[i - 1]); }
    final.uniforms.t.value = rtMain.texture; final.uniforms.b.value = mips[0].texture; pass(final, null);
    emit('frame', { dt, now });
  }
  let wordGoal = 0, spotGoal = 0; let litIn = new Uint32Array(kinds.length); const own = { n: 0, r: 1, her: 0 }; // lit stars in each source, and inside the chosen book (her: the volume it is, if it is one)
  /* The more places a word has, the closer its lit stars stand on screen. Past the point where their light would run together,
     each one gets smaller and softer, so the arms, the dense books and the gold and blue stay readable. Rare words are left alone. */
  function crowd(dt, near) {
    const k = frames < 2 || reduced ? 1 : 1 - Math.exp(-dt * 5), px = U.uPx.value / dpr / C.d, vs = U.uVs.value, r = 3.2 * lerp(.7, 1, vs), room = cur.room, chosen = own.n / (own.r * own.r * 1.5 * px * px);
    // n lit stars in a part of the sky of size a -> how much room each has (1: plenty), and from that its size, light and halo
    const free = (n, a, own, least = .3) => { const load = 24 * r * r * lerp(.4, 1, vs) * Math.max(n / (a * px * px), own), q = 1 / Math.pow(1 + Math.pow(load / 1.1, 1.5), .667), size = clamp(Math.pow(q, .42), .3, 1); return [size, clamp(q / (size * size), least, 1), smooth((q - .08) / .5), q]; };
    const on = s => cur.isOn[s] ? litIn[s] / room[s] : 0, B = free(Math.max(on(0), on(1), 1 / 10200), 1, own.her ? 0 : chosen), c = U.uCrowd.value; c.x += (B[0] - c.x) * k; c.y += (B[1] - c.y) * k; c.z += (B[2] - c.z) * k;
    let all = 0, sum = 0; for (let s = 2; s < kinds.length; s++) if (cur.isOn[s]) { const F = free(litIn[s], room[s], own.her === s ? chosen : 0, .07), e = U.uEach.value[s % U.uEach.value.length]; e.x += (Math.min(F[0], B[0] * 1.2 + .06) - e.x) * k; e.y += (F[1] - e.y) * k; e.z += (Math.min(F[2], B[2] + .25) - e.z) * k; e.w += (cur.hers.get(s).big - e.w) * k; all += litIn[s]; sum += litIn[s] * F[2]; }
    const m = Math.max(1 - B[2], all ? 1 - sum / all : 0), f = final.uniforms, w = Math.max(m, .8 * Math.min(1, U.uSpot.value)) * U.uWord.value;
    f.uHue.value += (Math.max(.72 * w, .4 * (1 - vs) * (1 - U.uWord.value)) - f.uHue.value) * k; f.uGlow.value += (lerp(.15, .09, w) - f.uGlow.value) * k; const v = arcMat.uniforms.uVeil; v.value += (lerp(1, .32, arcs.kind === 1 ? 0 : m) * (1 - .35 * Math.min(1, U.uSpot.value) * (arcs.kind ? 0 : 1 - smooth((near - 130) / 70))) - v.value) * k; U.uSpot.value += (spotGoal * smooth((near - 10) / 30) - U.uSpot.value) * k; // a chosen book stands out from afar; among its own verses it needs no help
    U.uAir.value += ((cur.hers.size ? clamp(Math.pow(200 / near, 1.3), .3, 1) : 1) - U.uAir.value) * k;
  }
  const ro = new ResizeObserver(() => { if ((canvas.clientWidth || innerWidth) === W && (canvas.clientHeight || innerHeight) === H) return; resize(); reframe(); }); ro.observe(canvas); resize();
  const whole = () => homeOf(next()); function open() { const h = whole(); Object.assign(C, h); Object.assign(G, { ...h, t: h.t.slice() }); aim = whole; if (!reduced) { C.d *= 1.55; C.pol = .5; C.az -= .5; fly(h, 3200); } }
  open();
  startShape(cur); arrive(); requestAnimationFrame(step); document.addEventListener('visibilitychange', () => { last = performance.now(); });
  canvas.addEventListener('webglcontextrestored', () => { bakes.forEach(f => f()); last = performance.now(); }); // the baked light lives only in graphics memory
  calm.addEventListener?.('change', () => { reduced = calm.matches; arcMat.uniforms.uFlow.value = reduced ? 0 : 1; if (reduced) { U.uReveal.value = 1; stopFlight(); } });

  const onArc = (k, t) => { const u = 1 - t, a = u * u * u, c = 3 * u * u * t, d = 3 * u * t * t, b = t * t * t, j = k * 3, q = n => a * iA.array[j + n] + c * iC.array[j + n] + d * iD.array[j + n] + b * iB.array[j + n]; return [q(0), q(1), q(2)]; };
  return {
    on(e, f) { (listeners[e] = listeners[e] || []).push(f); }, project, pick, C, G, live, shapes: SHAPES, get reduced() { return reduced; },
    get shape() { return next().key; }, get sources() { return next().on.slice(); }, get layout() { return cur; }, get size() { return [W, H]; }, get flying() { return !!flight; }, get morphing() { return morphing; }, get dpr() { return dpr; },
    /* the part of the screen the panels cover: at the left, at the bottom and, when a bar needs more than the usual margin, at the top. Whatever the camera was last asked to show is reframed for the part that is left. */
    setInset(l, b, t = 0) { if (l === inset.l && b === inset.b && t === inset.t) return; inset = { l, b, t }; eye.age = 0; if (!frames) { Object.assign(eye, inset); view(); if (aim === whole && flight?.ms === 3200) { open(); return; } } reframe(); },
    /* a choice made while the stars are still moving is honoured as soon as they settle, which they then do faster */
    setShape(key) { return ask(key, next().on); },
    /* which sources are on, as an array of their numbers. Both can be asked for at once: setShape(…), setSources(…) make one movement. */
    setSources(list) { const on = clean(list); return on.length > 0 && ask(next().key, on); },
    home(ms) { go(whole, ms); },
    flyBook(b, ms) { const s = kinds.findIndex(s => b >= s.books[0] && b < s.books[1]); if (s > 1 && next().key === 'twin') { this.flySource(s, ms); return; } go(() => { const K = next().book, r = K[b * 4 + 3], k = fit(); return !next().isOn[s] ? whole() : { t: [K[b * 4], K[b * 4 + 1], K[b * 4 + 2]], d: clamp(r * 3.9, 47, 128) * k, pol: .66 }; }, ms); },
    /* the whole galaxy of a source, or in the one galaxy its part of the arms */
    flySource(s, ms) { go(() => { const K = next().source, r = K[s * 4 + 3]; return !next().isOn[s] ? whole() : { t: [K[s * 4], K[s * 4 + 1], K[s * 4 + 2]], d: Math.max(r * 3.1, 24) * fit(), pol: .66 }; }, ms); },
    flyChapter(ci, ms) { go(() => { const K = next().chap; return K[ci * 4 + 1] >= AWAY ? whole() : { t: [K[ci * 4], K[ci * 4 + 1], K[ci * 4 + 2]], d: Math.max(3.2, K[ci * 4 + 3] * 3.6) * fit(), pol: .74 }; }, ms); },
    flyVerse(i, ms, d = 1.35) { go(() => next().isOn[srcOf[i]] ? { t: spot(i), d, pol: .7 } : whole(), ms); },
    /* A few stars and the lines between them. Close enough that they fill a good part of the free sky, far enough that the galaxy around them still says where they are;
       stars far apart keep the whole view. */
    fitPoints(all, ms) { go(() => {
      const ids = all.filter(i => next().isOn[srcOf[i]]), h = whole(); if (!ids.length) return h; const P = [], pol = .8, sp = Math.sin(pol), cp = Math.cos(pol), sa = Math.sin(C.az), ca = Math.cos(C.az), f = H / (2 * Math.tan(cam.fov * Math.PI / 360)), slim = W - inset.l < 620, c = [0, 0, 0]; for (const i of ids) { const p = spot(i); P.push(p); for (let j = 0; j < 3; j++) c[j] += p[j] / ids.length; }
      if (!morphing) for (let k = 0; k < Math.min(arcs.n, 60); k++) if (ids.includes(arcs.a[k]) && ids.includes(arcs.b[k])) for (let t = .1; t < .95; t += .1) P.push(onArc(k, t));
      const bw = Math.max(60, W - inset.l - (slim ? 28 : 80)), bar = Math.max(0, inset.t ? inset.t + 14 - (slim ? 62 : 58) : 0), bh = Math.max(60, H - inset.b - (slim ? 76 : 88) - bar), my = (slim ? -24 : -14) - bar / 2; let tr = 0, tu = 0, d = h.d, hw = 0, hh = 0; const at = (x, y) => [x * ca - y * cp * sa, y * sp, -x * sa - y * cp * ca];
      const see = ([X, Y, Z]) => { const x = X - c[0], y = Y - c[1], z = Z - c[2], q = f / Math.max(1, d - (x * sp * sa + y * cp + z * sp * ca)); return [(x * ca - z * sa - tr) * q, (-x * cp * sa + y * sp - z * cp * ca - tu) * q - my]; };
      for (let n = 0; n < 16; n++) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const p of P) { const [u, v] = see(p); if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v; }
        hw = (x1 - x0) / 2; hh = (y1 - y0) / 2; tr += (x0 + x1) / 2 * d / f; tu += (y0 + y1) / 2 * d / f; d = clamp(d * lerp(1, Math.max(hw / bw, hh / bh) / .21, .8), h.d * .44, h.d * .96); }
      { const [u, v] = see([0, 0, 0]), sx = Math.max(0, bw * .4 - hw), sy = Math.max(0, bh * .4 - hh); tr += clamp(u - clamp(u, -bw * .36, bw * .36), -sx, sx) * d / f; tu += clamp(v - clamp(v, -bh * .32, bh * .32), -sy, sy) * d / f; } // bring the bright core into the picture as far as the pair allows
      const w = smooth((.96 - d / h.d) / .3), m = at(tr, tu); return { t: h.t.map((x, j) => lerp(lerp(x, c[j], .16), c[j] + m[j], w)), d, pol }; }, ms); },
    /* one press of plus or minus. Plus travels to the star nearest the middle of the free screen and stays with it, so it always arrives at a verse. */
    zoomBy(f) {
      emit('zoom'); wake(); const mine = flight && flight.step, a = mine ? flight.goal : G, t = a.t.slice(), d = clamp(a.d * f, D_MIN, far()), k = 1 - d / a.d; aim = null;
      if (f < 1) { if (keep < 0) keep = middle(); if (keep >= 0) { const s = spot(keep), q = d < 12 ? 1 : clamp(k * 1.25, 0, 1); for (let j = 0; j < 3; j++) t[j] = lerp(t[j], s[j], q); } }
      else if (d > 60) { const h = whole().t, q = clamp(-k * .8, 0, .5) * smooth((d - 60) / 140); for (let j = 0; j < 3; j++) t[j] = lerp(t[j], h[j], q); }
      fly({ t, d }, 460); if (flight) flight.step = true;
    },
    /* hits: Map star -> strength. Lights ripple out from the centre. */
    setHits(hits, wave = true) { wordGoal = hits ? 1 : 0; spotGoal = own.n = 0; litIn.fill(0); if (hits) for (const i of hits.keys()) litIn[srcOf[i]]++; for (let i = 0; i < N; i++) { const h = hits ? hits.get(i) || 0 : 0; sGoal[i * 2] = h; sGoal[i * 2 + 1] = 1; sWait[i] = wave && !reduced && h ? Math.hypot(live[i * 3], live[i * 3 + 1], live[i * 3 + 2]) / 115 * .75 : 0; } stateBusy = true; },
    emphasise(test, lift = true) {
      let all = 0; const on = i => cur.isOn[srcOf[i]]; if (test) for (let i = 0; i < N; i++) all += !!(on(i) && test(i)); spotGoal = test && lift ? 1 + 1.7 * clamp(1 - all / 160, 0, 1) : 0; own.n = 0; // the smallest books shine brightest, or they would be lost
      if (test && lift && wordGoal) { const c = [0, 0, 0], L = []; for (let i = 0; i < N; i++) if (sGoal[i * 2] > 0 && on(i) && test(i)) { L.push(i); for (let j = 0; j < 3; j++) c[j] += live[i * 3 + j]; } own.n = L.length; own.her = L.length && tone[L[0]] > 1 ? srcOf[L[0]] : 0; let q = 0; for (const i of L) q += (live[i * 3] - c[0] / L.length) ** 2 + (live[i * 3 + 2] - c[2] / L.length) ** 2; own.r = Math.max(2, Math.sqrt(q / (L.length || 1)) * 1.5); }
      for (let i = 0; i < N; i++) { sGoal[i * 2 + 1] = !test || test(i) ? 1 : .22; sWait[i] = 0; } stateBusy = true;
    },
    /* The band around a star where words stand on the lines, in CSS pixels: centre, inner and outer radius (sideways), and height over width when it is an oval.
       Between the radii the lines sink to a faint glow of their own colour, with a soft edge on both sides. null clears it. Cheap: call it on every frame while the ring moves. */
    ringFade(x, y, rInner, rOuter, tall = 1) { band.on = x != null; if (band.on) Object.assign(band, { x, y, a: Math.max(1, rInner), b: Math.max(rInner + 1, rOuter), tall: tall || 1 }); },
    setArcs, arcFocus, /* where point t (0..1) of thread k falls on screen */
    arcAt(k, t, o) { return project(...onArc(k, t), o); },
    clearArcs() { arcs.n = arcs.kind = 0; for (const g of strips) g.instanceCount = 0; }, get arcCount() { return arcs.n; },
    stop() { running = false; }, layers: { dust, clouds, stars, arcMesh, discs },
  };
}
