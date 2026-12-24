/* Bible galaxy: 3D scene. Every verse is a star; two shapes share the same stars.
   Exposes createScene(canvas, data) -> { setShape, setWord, setFocus, showVerse, burst, flyTo..., on } */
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
const DUST = 72000, CLOUDS = 260;
function layoutShape(key, D) {
  const S = SHAPES[key], r = rng(77 + key.length), N = D.n, pos = new Float32Array(N * 3), tmp = [0, 0, 0];
  const chap = new Float32Array(D.nChap * 4), book = new Float32Array(66 * 4);
  for (const A of S.arms) {
    const [b0, b1] = A.books; let tot = 0; const w = [];
    for (let b = b0; b < b1; b++) { const x = Math.pow(D.bookLen[b], .8) + 14; w.push(x); tot += x; }
    let s = 0;
    for (let b = b0; b < b1; b++) {
      const L = A.arm.len * w[b - b0] / tot, pad = Math.min(1.6, L * .1), chs = D.books[b].c; let ct = 0;
      for (const n of chs) ct += n + 8; let cs = s + pad; const span = L - pad * 2;
      for (let c = 0; c < chs.length; c++) {
        const n = chs[c], cl = span * (n + 8) / ct, ci = D.chapStart[b] + c, lane = ((c * .61803 + .37) % 1) * 2 - 1;
        const taper = chs.length < 3 ? .25 : 1, rad = Math.min(.27 * Math.sqrt(n), 2.4);
        A.arm.at(cs + cl / 2, lane * A.w * .8 * taper + gauss(r) * .9, gauss(r) * S.thick * .55, tmp); cs += cl;
        const cx = tmp[0], cy = tmp[1], cz = tmp[2]; chap[ci * 4] = cx; chap[ci * 4 + 1] = cy; chap[ci * 4 + 2] = cz; chap[ci * 4 + 3] = rad;
        const ax = (r() - .5) * 1.1, az = (r() - .5) * 1.1, ph = r() * TAU, v0 = D.verseStart[ci];
        for (let v = 0; v < n; v++) { // each chapter is its own small spiral, verse 1 at the centre
          const q = rad * Math.pow((v + .4) / n, .62), th = v * GOLDEN + ph, x = q * Math.cos(th), z = q * Math.sin(th), i = (v0 + v) * 3;
          pos[i] = cx + x; pos[i + 1] = cy + x * ax + z * az + gauss(r) * .05; pos[i + 2] = cz + z;
        }
      }
      // book centre and reach
      let mx = 0, my = 0, mz = 0; const c0 = D.chapStart[b], cn = chs.length;
      for (let c = 0; c < cn; c++) { mx += chap[(c0 + c) * 4]; my += chap[(c0 + c) * 4 + 1]; mz += chap[(c0 + c) * 4 + 2]; }
      mx /= cn; my /= cn; mz /= cn; let far = 0, best = 1e9, bi = c0;
      for (let c = 0; c < cn; c++) { const d = Math.hypot(chap[(c0 + c) * 4] - mx, chap[(c0 + c) * 4 + 1] - my, chap[(c0 + c) * 4 + 2] - mz) + chap[(c0 + c) * 4 + 3]; far = Math.max(far, d); }
      A.arm.at(s + L / 2, 0, 0, tmp); book.set([lerp(mx, tmp[0], .5), lerp(my, tmp[1], .5), lerp(mz, tmp[2], .5), far], b * 4);
      s += L;
    }
  }
  // dust: faint stars that follow the same arms, plus disc and core
  const dust = new Float32Array(DUST * 3), clouds = new Float32Array(CLOUDS * 3), tot = S.arms.reduce((a, x) => a + x.arm.len * x.w, 0);
  const place = (i, arr, spread, f) => {
    let k = r() * tot, A = S.arms[0]; for (const x of S.arms) { k -= x.arm.len * x.w; if (k <= 0) { A = x; break; } }
    const s = A.arm.len * Math.pow(r(), f); A.arm.at(s, gauss(r) * A.w * spread, gauss(r) * S.thick * (spread > 1 ? 1.5 : 1), tmp); arr.set(tmp, i * 3);
  };
  for (let i = 0; i < DUST; i++) {
    const q = i / DUST;
    if (q < .62) place(i, dust, .85, .9); else if (q < .84) place(i, dust, 2.1, .8);
    else { const d = S.discs[S.discs.length > 1 ? (r() < .66 ? 0 : 1) : 0], rr = Math.abs(gauss(r)) * d.size * .13, a = r() * TAU, y = gauss(r) * d.size * .035 * Math.exp(-rr / (d.size * .16));
      let x = rr * Math.cos(a), z = rr * Math.sin(a), yy = y; const cX = Math.cos(d.rot[0]), sX = Math.sin(d.rot[0]), cZ = Math.cos(d.rot[1]), sZ = Math.sin(d.rot[1]);
      let y1 = yy * cX - z * sX; z = yy * sX + z * cX; const x1 = x * cZ - y1 * sZ; y1 = x * sZ + y1 * cZ;
      dust[i * 3] = x1 + d.pos[0]; dust[i * 3 + 1] = y1 + d.pos[1] + 0; dust[i * 3 + 2] = z + d.pos[2]; }
  }
  for (let i = 0; i < CLOUDS; i++) place(i, clouds, .7, 1);
  return { key, S, pos, chap, book, dust, clouds };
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
  const L = {}; const shapeOf = k => L[k] || (L[k] = layoutShape(k, D));
  let cur = shapeOf(opts.shape || 'milkyway'), prev = cur, morph = 1, morphing = false, queued = null;
  const N = D.n, live = Float32Array.from(cur.pos); // current star positions on the CPU (picking, arcs, labels)
  const U = { uTime: { value: 0 }, uRes: { value: new T.Vector2(1, 1) }, uRing: { value: new T.Vector4(0, 0, 1, 2) }, uRingK: { value: new T.Vector3(0, 1, 0) }, uMorph: { value: 1 }, uPx: { value: 1 }, uDpr: { value: 1 }, uWord: { value: 0 }, uVs: { value: 1 }, uFar: { value: 1 }, uReveal: { value: reduced ? 1 : 0 },
    uCrowd: { value: new T.Vector3(1, 1, 1) }, uSpot: { value: 0 }, uAim: { value: new T.Vector4(0, 0, 0, 1) } }; // uCrowd: size, light and halo of a lit star; uSpot: one book is chosen; uAim: camera target and distance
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
  const discs = {};
  function discsOf(key) {
    if (discs[key]) return discs[key];
    return discs[key] = SHAPES[key].discs.map(d => { const m = new T.Mesh(discGeo, new T.ShaderMaterial({ ...add, side: T.DoubleSide, uniforms: { uTex: { value: bake(d) }, uA: { value: 0 }, uS: { value: d.size }, uWord: U.uWord },
      vertexShader: `varying vec2 vUv; uniform float uS; void main(){ vUv=uv; vec3 p=position*uS; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`,
      fragmentShader: `varying vec2 vUv; uniform sampler2D uTex; uniform float uA,uWord; void main(){ vec3 c=texture2D(uTex,vUv).rgb; float l=dot(c,vec3(.3,.55,.15)); c=mix(c,vec3(l)*vec3(1.,.9,.8),uWord*.3)*mix(vec3(1.),vec3(1.,.92,.81),uWord*smoothstep(.25,1.1,l)); gl_FragColor=vec4(c*uA,1.); }` }));
      m.position.set(...d.pos); m.rotation.set(d.rot[0], 0, d.rot[1], 'ZYX'); m.frustumCulled = false; m.renderOrder = 1; scene.add(m); return m; });
  }

  const HUSH = `uniform vec4 uRing; uniform vec3 uRingK; uniform vec2 uRes; float hush(){ if(uRingK.z<=0.) return 1.; float q=length(((gl_Position.xy/gl_Position.w*.5+.5)*uRes-uRing.xy)*vec2(1.,uRingK.y)); return mix(1.,.22,uRingK.z*smoothstep(uRing.z*.75,uRing.z,q)*(1.-smoothstep(uRing.w,uRing.w*1.12,q))); }`; // stars behind the words of a verse

  // --- background sky
  { const n = 5200, p = new Float32Array(n * 3), a = new Float32Array(n * 2), r = rng(5); for (let i = 0; i < n; i++) { const z = r() * 2 - 1, t = r() * TAU, q = Math.sqrt(1 - z * z); p.set([q * Math.cos(t) * 1500, z * 1500, q * Math.sin(t) * 1500], i * 3); a.set([Math.pow(r(), 5) * 2.2 + .28, r()], i * 2); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('a', new T.BufferAttribute(a, 2));
    const m = new T.Points(g, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${HUSH} attribute vec2 a; varying vec3 vC; uniform float uDpr,uWord; void main(){ vC=mix(vec3(1.,.8,.62),vec3(.68,.8,1.),a.y)*min(a.x,1.4)*(.55-.25*uWord); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_PointSize=(1.5+a.x*1.1)*uDpr; vC*=hush(); }`, fragmentShader: `varying vec3 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC*smoothstep(1.,.1,d),1.); }` })); m.frustumCulled = false; scene.add(m); }

  const MORPH = `uniform float uMorph; attribute vec3 pTo; attribute vec4 aR;
   vec3 place(){ float k=clamp(uMorph*1.55-aR.x*.55,0.,1.); k=k*k*(3.-2.*k); vec3 p=mix(position,pTo,k); float w=sin(3.14159*k); float a=w*.9*(aR.y-.25); float c=cos(a),s=sin(a); p.xz=mat2(c,-s,s,c)*p.xz; p.y+=w*(aR.z-.5)*26.; return p; }`;
  const starRand = (n, seed) => { const r = rng(seed), a = new Float32Array(n * 4); for (let i = 0; i < n; i++) a.set([r(), r(), r(), r()], i * 4); return a; };
  // --- dust stars
  const dustGeo = new T.BufferGeometry(); dustGeo.setAttribute('position', new T.BufferAttribute(cur.dust.slice(), 3)); dustGeo.setAttribute('pTo', new T.BufferAttribute(cur.dust.slice(), 3)); dustGeo.setAttribute('aR', new T.BufferAttribute(starRand(DUST, 3), 4));
  const dust = new T.Points(dustGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${MORPH} ${HUSH} uniform float uPx,uDpr,uWord,uFar,uSpot; varying vec3 vC; void main(){ vec3 p=place(); vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; float b=pow(aR.w,7.); float s=(.075+.14*b)*uPx/max(.1,-mv.z); float m=(1.05+.9*b)*uDpr; float f=min(1.,s/m); gl_PointSize=clamp(s,m,7.*uDpr);
     vec3 c=aR.y<.5?mix(vec3(1.,.68,.44),vec3(1.,.93,.84),aR.y*2.):mix(vec3(.93,.95,1.),vec3(.5,.67,1.),aR.y*2.-1.); if(aR.z>.985) c=vec3(1.,.36,.5); vC=c*(.13+1.1*b)*mix(1.,.24,uWord)*mix(.4,1.,uFar)*mix(1.,.6,min(uSpot,1.))*smoothstep(.6,3.,-mv.z)*hush(); }`,
    fragmentShader: `varying vec3 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC*exp(-d*d*3.2)*step(d,1.),1.); }` })); dust.frustumCulled = false; dust.renderOrder = 2; scene.add(dust);
  // --- soft gas clouds that keep close views from looking empty
  const cloudGeo = new T.InstancedBufferGeometry(); cloudGeo.setAttribute('corner', new T.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2)); cloudGeo.setAttribute('position', new T.BufferAttribute(new Float32Array(12), 3)); cloudGeo.setIndex([0, 1, 2, 0, 2, 3]);
  cloudGeo.setAttribute('pFrom', new T.InstancedBufferAttribute(cur.clouds.slice(), 3)); cloudGeo.setAttribute('pTo', new T.InstancedBufferAttribute(cur.clouds.slice(), 3)); cloudGeo.setAttribute('aR', new T.InstancedBufferAttribute(starRand(CLOUDS, 9), 4)); cloudGeo.instanceCount = CLOUDS;
  const clouds = new T.Mesh(cloudGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `attribute vec2 corner; attribute vec3 pFrom,pTo; attribute vec4 aR; uniform float uMorph,uWord,uFar; varying vec2 vP; varying vec4 vR; varying float vA; void main(){ vP=corner; vR=aR; vec3 p=mix(pFrom,pTo,smoothstep(0.,1.,uMorph)); vec4 mv=modelViewMatrix*vec4(p,1.); float s=5.+11.*aR.x; float z=-mv.z; vA=(1.-uFar)*smoothstep(s*.35,s*1.6,z)*mix(1.,.45,uWord)*(1.-sin(3.14159*uMorph)); mv.xy+=corner*s; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vP; varying vec4 vR; varying float vA; ${NOISE} void main(){ float d=dot(vP,vP); if(d>1.||vA<.004) discard; float n=fbm(vec3(vP*1.5+vR.xy*40.,vR.z*30.)); float a=(1.-d)*(1.-d)*smoothstep(.34,.8,n); vec3 c=vR.y<.25?vec3(.9,.62,.45):vR.y<.95?vec3(.3,.46,.95):vec3(.9,.32,.48); gl_FragColor=vec4(c*a*.017*vA,1.); }` })); clouds.frustumCulled = false; clouds.renderOrder = 2; scene.add(clouds);

  // --- the verses
  const sState = new Float32Array(N * 2), sGoal = new Float32Array(N * 2), sWait = new Float32Array(N), tone = new Float32Array(N); let stateBusy = false;
  for (let i = 0; i < N; i++) { tone[i] = i < D.ot ? 0 : 1; sState[i * 2 + 1] = sGoal[i * 2 + 1] = 1; }
  const starGeo = new T.BufferGeometry(); starGeo.setAttribute('position', new T.BufferAttribute(cur.pos.slice(), 3)); starGeo.setAttribute('pTo', new T.BufferAttribute(cur.pos.slice(), 3)); starGeo.setAttribute('aR', new T.BufferAttribute(starRand(N, 21), 4));
  starGeo.setAttribute('aTone', new T.BufferAttribute(tone, 1)); const stateAttr = new T.BufferAttribute(sState, 2); stateAttr.setUsage(T.DynamicDrawUsage); starGeo.setAttribute('aS', stateAttr);
  const stars = new T.Points(starGeo, new T.ShaderMaterial({ ...add, uniforms: U, vertexShader: `${MORPH} ${HUSH} attribute float aTone; attribute vec2 aS; uniform float uPx,uDpr,uWord,uTime,uReveal,uFar,uVs,uSpot; uniform vec3 uCrowd; varying vec3 vC; varying vec4 vK; void main(){ vec3 p=place(); vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; float z=max(.05,-mv.z);
     float hit=aS.x, em=aS.y; float b=.35+.65*pow(aR.w,4.); float world=(.022+.016*b)*uPx/z*(1.+hit*.22); float b2=pow(aR.w,6.); float isHit=step(.01,hit); vec3 cw=mix(uCrowd,vec3(1.),smoothstep(1.52,1.6,hit)); // a few chosen stars always keep their full light
     float chosen=uSpot*smoothstep(.8,1.,em); float mn=mix((.95+.85*b2)*mix(.55,1.,uVs)*(1.+mix(.35,.22,uWord)*chosen),max((2.2+1.15*min(hit,1.4))*mix(.7,1.,uVs)*cw.x,.85),isHit)*uDpr; float core=max(world,mn); float dimW=min(1.,world/mn*1.4+.42);
     vec3 warm=mix(vec3(1.,.62,.3),vec3(1.,.84,.62),aR.z), cool=mix(vec3(.3,.55,1.),vec3(.66,.82,1.),aR.z); vec3 c=mix(warm,cool,aTone);
     float base=mix(.5+.7*b,.13+1.5*b2,uFar)*mix(1.,mix(.34,.3,uFar),uWord)*mix(.35,1.,em)*(1.+mix(1.5,1.1,uWord)*chosen); float tw=1.+.22*sin(uTime*(1.1+aR.x*2.3)+aR.y*40.);
     vec3 hot=mix(vec3(1.,.72,.34),vec3(.36,.63,1.),aTone); vC=mix(c*base*dimW*mix(.45,1.,uVs),hot*(1.15+.9*min(hit,1.6))*mix(1.,1.05*mix(.4,1.,uVs),uFar)*cw.y*mix(.02,1.,em),isHit)*tw*uReveal*hush(); float k=mix(5.,mix(5.5,9.5,cw.z),isHit); vK=vec4(core,hit*em,k,cw.z); gl_PointSize=min(core*k,150.*uDpr); }`,
    fragmentShader: `varying vec3 vC; varying vec4 vK; void main(){ vec2 q=(gl_PointCoord-.5)*2.; float d=length(q); if(d>1.) discard; float isHit=step(.01,vK.y); float k=vK.z; float x=d*k; float core=exp(-x*x*.9); float halo=(1./(1.+x*x*.7)-1./(1.+k*k*.7)); halo=max(0.,halo)*mix(.3,.42*mix(.45,1.,vK.w),isHit);
     float sp=isHit*smoothstep(3.,9.,vK.x)*(exp(-abs(q.x)*34.)*(1.-abs(q.y))+exp(-abs(q.y)*34.)*(1.-abs(q.x)))*.32*(1.-d); vec3 w=mix(vC,vec3(dot(vC,vec3(.4)))+vC*.4,core*.62*mix(1.,mix(.3,1.,vK.w),isHit)); gl_FragColor=vec4(w*core*1.5+vC*(halo+sp),1.); }` })); stars.frustumCulled = false; stars.renderOrder = 4; scene.add(stars);

  // --- threads
  const MAXA = 3400, arcs = { n: 0, a: new Uint16Array(MAXA), b: new Uint16Array(MAXA), w: new Float32Array(MAXA), t0: new Float32Array(MAXA), dur: new Float32Array(MAXA), goal: new Float32Array(MAXA), rest: new Float32Array(MAXA), vis: new Float32Array(MAXA), kind: 0, born: 0, busy: false };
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
    fragmentShader: `precision highp float; varying float vT,vE,vW,vNear; varying vec4 vP; varying vec2 vTone; uniform float uTime,uFlow,uVeil; uniform vec4 uRing; uniform vec3 uRingK; void main(){ if(vP.y<.004||vT>vP.z) discard; float e=exp(-vE*vE*4.5); vec3 g=vec3(1.,.7,.33), u=vec3(.34,.62,1.); vec3 c=mix(mix(g,u,vTone.x),mix(g,u,vTone.y),smoothstep(.25,.75,vT));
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
  function bend(ai, bi, k) { // threads leave a book together, travel as a bundle, and split again on arrival
    const A = V3(live, ai), B = V3(live, bi), ba = D.bookOf[ai], bb = D.bookOf[bi], K = cur.book, d = Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]), same = ba === bb;
    const pull = same || arcs.kind === 2 ? 0 : .62, ca = [], cb = [];
    for (let j = 0; j < 3; j++) { ca[j] = lerp(A[j], K[ba * 4 + j], pull); cb[j] = lerp(B[j], K[bb * 4 + j], pull); }
    
    { const h = same ? d * .55 + .15 : d * .36 + 2.5; ca[1] += h; cb[1] += h; const m = same ? 0 : .16; if (cur.key === 'milkyway') { ca[0] *= 1 - m; ca[2] *= 1 - m; cb[0] *= 1 - m; cb[2] *= 1 - m; } }
    iA.array.set(A, k * 3); iB.array.set(B, k * 3); iC.array.set([lerp(ca[0], cb[0], .12), ca[1], lerp(ca[2], cb[2], .12)], k * 3); iD.array.set([lerp(cb[0], ca[0], .12), cb[1], lerp(cb[2], ca[2], .12)], k * 3);
  }
  function startShape(key) { keep = -1; prev = cur; cur = shapeOf(key); discsOf(key); const s = (g, a, b, f = 'position') => { g.attributes[f].array.set(a); g.attributes.pTo.array.set(b); g.attributes[f].needsUpdate = g.attributes.pTo.needsUpdate = true; }; s(starGeo, prev.pos, cur.pos); s(dustGeo, prev.dust, cur.dust); s(cloudGeo, prev.clouds, cur.clouds, 'pFrom'); morph = 0; U.uMorph.value = 0; morphing = true; }
  const bendAll = () => { for (let k = 0; k < arcs.n; k++) bend(arcs.a[k], arcs.b[k], k); iA.needsUpdate = iB.needsUpdate = iC.needsUpdate = iD.needsUpdate = true; };
  /* list: [a, b, weight 0..1, brightness?]; kind 0 = word web, 1 = one verse's links, 2 = burst */
  const dimOf = (n, kind) => lerp(.42, 1, U.uVs.value) * (cur.key === 'twin' ? .8 : 1) * (kind ? clamp(1.9 / Math.sqrt(n + 1), .052, .8) : clamp(2.5 / Math.sqrt(n + 1), .046, .55));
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
  let W = 1, H = 1, dpr = 1, maxDpr = Math.min(devicePixelRatio || 1, 2), inset = { l: 0, b: 0 }, frames = 0; const eye = { l: 0, b: 0, age: 0 }; // eye follows inset softly, so a panel that changes size never jolts the sky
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
  /* The whole-Bible view: the camera distance and target that put the outline of the shape inside the free part of the screen with even margins.
     With lines showing, the outline includes the arches they make above the stars. */
  const outlines = {}, framed = new Map();
  function outline(key, arched) {
    const id = key + arched; if (outlines[id]) return outlines[id]; const L = shapeOf(key), P = [];
    if (key === 'milkyway') { // a ring, so the frame still fits as the galaxy turns
      const R = []; for (let i = 0; i < N; i += 7) R.push(Math.hypot(L.pos[i * 3], L.pos[i * 3 + 2])); R.sort((a, b) => a - b); const q = R[Math.floor(R.length * .997)]; for (let i = 0; i < 72; i++) P.push(q * Math.cos(i * TAU / 72), 0, q * Math.sin(i * TAU / 72));
      if (arched) for (let i = 0; i < 24; i++) P.push(62 * Math.cos(i * TAU / 24), 34, 62 * Math.sin(i * TAU / 24));
    } else { for (let i = 0; i < N; i += 5) P.push(L.pos[i * 3], L.pos[i * 3 + 1], L.pos[i * 3 + 2]); if (arched) P.push(-62, 38, -20, -20, 48, 0, 20, 48, 6, 50, 40, 14); }
    return outlines[id] = P;
  }
  function homeOf(key) {
    const h = SHAPES[key].home, arched = arcs.n > 0, id = [key, arched, W, H, inset.l, inset.b].join(); if (framed.has(id)) { const g = framed.get(id); return { ...g, t: g.t.slice() }; }
    const P = outline(key, arched), sp = Math.sin(h.pol), cp = Math.cos(h.pol), sa = Math.sin(h.az), ca = Math.cos(h.az), f = H / (2 * Math.tan(cam.fov * Math.PI / 360)), slim = W - inset.l < 620;
    const box = { l: slim ? 14 : 34, r: slim ? 14 : 46, t: slim ? 62 : 58, b: slim ? 14 : 30 }, bw = Math.max(60, W - inset.l - box.l - box.r), bh = Math.max(60, H - inset.b - box.t - box.b), mx = (box.l - box.r) / 2, my = (box.b - box.t) / 2; // box centre, measured from the free centre, y up
    let tr = 0, tu = 0, d = h.dist;
    for (let n = 0; n < 16; n++) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < P.length; i += 3) { const x = P[i], y = P[i + 1], z = P[i + 2], q = f / Math.max(1, d - (x * sp * sa + y * cp + z * sp * ca)), u = (x * ca - z * sa - tr) * q, v = (-x * cp * sa + y * sp - z * cp * ca - tu) * q; if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v; }
      tr += ((x0 + x1) / 2 - mx) * d / f; tu += ((y0 + y1) / 2 - my) * d / f; d *= lerp(1, Math.max((x1 - x0) / bw, (y1 - y0) / bh), .8); }
    // a target on the turning axis keeps the slow drift from carrying the galaxy sideways
    const t = key === 'milkyway' ? [tr * ca, tu / sp, -tr * sa] : [tr * ca - tu * cp * sa, tu * sp, -tr * sa - tu * cp * ca]; if (key === 'milkyway') d -= t[1] * cp;
    const g = { t, d, az: h.az, pol: h.pol }; if (framed.size > 60) framed.clear(); framed.set(id, g); return { ...g, t: t.slice() };
  }
  /* the shape the stars are in, or are on their way to. The camera always aims there, never at a star in mid-flight. */
  const next = () => queued ? shapeOf(queued) : cur, spot = i => V3(next().pos, i);
  const C = { t: [0, 0, 0], d: 232, az: 0, pol: .8 }, G = { t: [0, 0, 0], d: 232, az: 0, pol: .8 }; let flight = null, idle = 0, clock = 0, drift = 0, sway = 0;
  const D_MIN = .42, far = () => Math.max(620, homeOf(next().key).d * 1.3);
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
  function pick(mx, my, radius, only, at = live) { let best = -1, bd = radius * radius; const e = pv.elements; for (let i = 0; i < N; i++) { if (only && !(sGoal[i * 2] > 0)) continue; const x = at[i * 3], y = at[i * 3 + 1], z = at[i * 3 + 2], w = e[3] * x + e[7] * y + e[11] * z + e[15]; if (w < .02) continue; const sx = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * W - mx; if (sx > radius || sx < -radius) continue; const sy = (.5 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5) * H - my, d = sx * sx + sy * sy + w * .02; if (d < bd) { bd = d; best = i; } } return best; }

  function middle() { // the star nearest the middle of the free screen, preferring those about as far away as the camera's target
    const mx = (W + inset.l) / 2, my = (H - inset.b) / 2, e = pv.elements, at = next().pos; let best = -1, bd = 1e12; for (let i = 0; i < N; i++) { const x = at[i * 3], y = at[i * 3 + 1], z = at[i * 3 + 2], w = e[3] * x + e[7] * y + e[11] * z + e[15]; if (w < C.d * .3) continue; const sx = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * W - mx, sy = (.5 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5) * H - my, sz = (w / C.d - 1) * 160, d = sx * sx + sy * sy + sz * sz; if (d < bd) { bd = d; best = i; } } return best; }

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
    if (f < 1 && anchor >= 0) for (let j = 0; j < 3; j++) G.t[j] = lerp(G.t[j], next().pos[anchor * 3 + j], clamp(k * 1.25, 0, 1)); else if (f > 1 && G.d > 60) { const h = homeOf(next().key).t, q = clamp(-k * .8, 0, .5) * smooth((G.d - 60) / 140); for (let j = 0; j < 3; j++) G.t[j] = lerp(G.t[j], h[j], q); }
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
        if (cur.key === 'twin' || arcs.kind === 1) { sway += v / .26; G.az += v * Math.cos(sway); } else G.az += v; } else drift = 0; const k = 1 - Math.exp(-dt * 11); for (let j = 0; j < 3; j++) C.t[j] += (G.t[j] - C.t[j]) * k; C.d *= Math.exp((Math.log(G.d) - Math.log(C.d)) * k); C.az += (G.az - C.az) * k; C.pol += (G.pol - C.pol) * k; }
    placeCamera(); const near = C.d / Math.max(1, fit()); // distance as it feels on this screen: a phone stands further back to see the same thing
    U.uFar.value = smooth((near - 22) / 120); U.uAim.value.set(C.t[0], C.t[1], C.t[2], near); crowd(dt, near); ringStep(dt);
    arcMesh.geometry = strips[arcs.n <= 100 ? 3 : arcs.n <= 420 || near < 135 && arcs.n <= 1400 ? 2 : near < 135 ? 1 : 0];
    // morph between shapes
    if (morphing) { morph = Math.min(1, morph + dt / (reduced ? .01 : queued ? .5 : 2.4)); U.uMorph.value = morph; const R = starGeo.attributes.aR.array, A = prev.pos, B = cur.pos; for (let i = 0; i < N; i++) { let k = clamp(morph * 1.55 - R[i * 4] * .55, 0, 1); k = k * k * (3 - 2 * k); const j = i * 3; let x = A[j] + (B[j] - A[j]) * k, y = A[j + 1] + (B[j + 1] - A[j + 1]) * k, z = A[j + 2] + (B[j + 2] - A[j + 2]) * k; const w = Math.sin(3.14159 * k), a = w * .9 * (R[i * 4 + 1] - .25), c = Math.cos(a), s = Math.sin(a); live[j] = c * x + s * z; live[j + 2] = -s * x + c * z; live[j + 1] = y + w * (R[i * 4 + 2] - .5) * 26; }
      if (morph >= 1) { morphing = false; live.set(cur.pos); if (arcs.n) bendAll(); if (queued) { const q = queued; queued = null; startShape(q); emit('reshape', q); } else { emit('shape', cur.key); reframe(); } } }
    for (const k in discs) discs[k].forEach(m => { const on = k === cur.key ? smooth((morph - .35) / .65) : k === prev.key ? smooth(1 - morph / .5) : 0; const a = on * lerp(.006, .62, smooth((near - 46) / 150)) * (1 - .52 * U.uWord.value) * (1 - .55 * Math.min(1, U.uSpot.value) * (arcs.kind === 1 ? 0 : 1 - smooth((near - 130) / 70))) * lerp(.65, 1, U.uVs.value); m.material.uniforms.uA.value = a; m.visible = a > .002; });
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
  let wordGoal = 0, spotGoal = 0; const lit = [0, 0], own = { n: 0, r: 1 }; // lit verses in each Testament, and inside the chosen book
  /* The more verses a word has, the closer its lit stars stand on screen. Past the point where their light would run together,
     each one gets smaller and softer, so the arms, the dense books and the gold and blue stay readable. Rare words are left alone. */
  function crowd(dt, near) {
    const px = U.uPx.value / dpr / C.d, sp = cur.S.span, n = Math.max(lit[0] / sp[0], lit[1] / sp[1], 1), area = 10200 * px * px / n, r = 3.2 * lerp(.7, 1, U.uVs.value), load = 24 * r * r * lerp(.4, 1, U.uVs.value) * Math.max(1 / area, own.n / (own.r * own.r * 1.5 * px * px)), q = 1 / Math.pow(1 + Math.pow(load / 1.1, 1.5), .667);
    const size = clamp(Math.pow(q, .42), .3, 1), k = frames < 2 || reduced ? 1 : 1 - Math.exp(-dt * 5), c = U.uCrowd.value, m = 1 - smooth((q - .08) / .5);
    c.x += (size - c.x) * k; c.y += (clamp(q / (size * size), .3, 1) - c.y) * k; c.z += (1 - m - c.z) * k; const f = final.uniforms, w = Math.max(m, .8 * Math.min(1, U.uSpot.value)) * U.uWord.value;
    f.uHue.value += (Math.max(.72 * w, .4 * (1 - U.uVs.value) * (1 - U.uWord.value)) - f.uHue.value) * k; f.uGlow.value += (lerp(.15, .09, w) - f.uGlow.value) * k; const v = arcMat.uniforms.uVeil; v.value += (lerp(1, .32, arcs.kind === 1 ? 0 : m) * (1 - .35 * Math.min(1, U.uSpot.value) * (arcs.kind ? 0 : 1 - smooth((near - 130) / 70))) - v.value) * k; U.uSpot.value += (spotGoal * smooth((near - 10) / 30) - U.uSpot.value) * k; // a chosen book stands out from afar; among its own verses it needs no help
  }
  const ro = new ResizeObserver(() => { if ((canvas.clientWidth || innerWidth) === W && (canvas.clientHeight || innerHeight) === H) return; resize(); reframe(); }); ro.observe(canvas); resize();
  const whole = () => homeOf(next().key); function open() { const h = whole(); Object.assign(C, h); Object.assign(G, { ...h, t: h.t.slice() }); aim = whole; if (!reduced) { C.d *= 1.55; C.pol = .5; C.az -= .5; fly(h, 3200); } }
  open();
  discsOf(cur.key); requestAnimationFrame(step); document.addEventListener('visibilitychange', () => { last = performance.now(); });
  canvas.addEventListener('webglcontextrestored', () => { bakes.forEach(f => f()); last = performance.now(); }); // the baked light lives only in graphics memory
  calm.addEventListener?.('change', () => { reduced = calm.matches; arcMat.uniforms.uFlow.value = reduced ? 0 : 1; if (reduced) { U.uReveal.value = 1; stopFlight(); } });

  const onArc = (k, t) => { const u = 1 - t, a = u * u * u, c = 3 * u * u * t, d = 3 * u * t * t, b = t * t * t, j = k * 3, q = n => a * iA.array[j + n] + c * iC.array[j + n] + d * iD.array[j + n] + b * iB.array[j + n]; return [q(0), q(1), q(2)]; };
  return {
    on(e, f) { (listeners[e] = listeners[e] || []).push(f); }, project, pick, C, G, live, shapes: SHAPES, get reduced() { return reduced; },
    get shape() { return queued || cur.key; }, get layout() { return cur; }, get size() { return [W, H]; }, get flying() { return !!flight; }, get morphing() { return morphing; }, get dpr() { return dpr; },
    /* the part of the screen the panels cover. Whatever the camera was last asked to show is reframed for the part that is left. */
    setInset(l, b) { if (l === inset.l && b === inset.b) return; inset = { l, b }; eye.age = 0; if (!frames) { Object.assign(eye, inset); view(); if (aim === whole && flight?.ms === 3200) { open(); return; } } reframe(); },
    /* a choice made while the stars are still moving is honoured as soon as they settle, which they then do faster */
    setShape(key) { if (morphing) { queued = key === cur.key ? null : key; return true; } if (key === cur.key) return false; startShape(key); return true; },
    home(ms) { go(whole, ms); },
    flyBook(b, ms) { go(() => { const K = next().book, r = K[b * 4 + 3], k = fit(); return { t: [K[b * 4], K[b * 4 + 1], K[b * 4 + 2]], d: clamp(r * 3.9, 47, 128) * k, pol: .66 }; }, ms); },
    flyChapter(ci, ms) { go(() => { const K = next().chap; return { t: [K[ci * 4], K[ci * 4 + 1], K[ci * 4 + 2]], d: Math.max(3.2, K[ci * 4 + 3] * 3.6) * fit(), pol: .74 }; }, ms); },
    flyVerse(i, ms, d = 1.35) { go(() => ({ t: spot(i), d, pol: .7 }), ms); },
    /* A few stars and the lines between them. Close enough that they fill a good part of the free sky, far enough that the galaxy around them still says where they are;
       stars far apart keep the whole view. */
    fitPoints(ids, ms) { go(() => {
      const h = whole(), P = [], pol = .8, sp = Math.sin(pol), cp = Math.cos(pol), sa = Math.sin(C.az), ca = Math.cos(C.az), f = H / (2 * Math.tan(cam.fov * Math.PI / 360)), slim = W - inset.l < 620, c = [0, 0, 0]; for (const i of ids) { const p = spot(i); P.push(p); for (let j = 0; j < 3; j++) c[j] += p[j] / ids.length; }
      if (!morphing) for (let k = 0; k < Math.min(arcs.n, 60); k++) if (ids.includes(arcs.a[k]) && ids.includes(arcs.b[k])) for (let t = .1; t < .95; t += .1) P.push(onArc(k, t));
      const bw = Math.max(60, W - inset.l - (slim ? 28 : 80)), bh = Math.max(60, H - inset.b - (slim ? 76 : 88)), my = slim ? -24 : -14; let tr = 0, tu = 0, d = h.d, hw = 0, hh = 0; const at = (x, y) => [x * ca - y * cp * sa, y * sp, -x * sa - y * cp * ca];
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
    setHits(hits, wave = true) { wordGoal = hits ? 1 : 0; spotGoal = own.n = 0; if (hits) { lit[0] = lit[1] = 0; for (const i of hits.keys()) lit[tone[i]]++; } for (let i = 0; i < N; i++) { const h = hits ? hits.get(i) || 0 : 0; sGoal[i * 2] = h; sGoal[i * 2 + 1] = 1; sWait[i] = wave && !reduced && h ? Math.hypot(live[i * 3], live[i * 3 + 1], live[i * 3 + 2]) / 115 * .75 : 0; } stateBusy = true; },
    emphasise(test, lift = true) {
      let all = 0; if (test) for (let i = 0; i < N; i++) all += !!test(i); spotGoal = test && lift ? 1 + 1.7 * clamp(1 - all / 160, 0, 1) : 0; own.n = 0; // the smallest books shine brightest, or they would be lost
      if (test && lift && wordGoal) { const c = [0, 0, 0], L = []; for (let i = 0; i < N; i++) if (sGoal[i * 2] > 0 && test(i)) { L.push(i); for (let j = 0; j < 3; j++) c[j] += live[i * 3 + j]; } own.n = L.length; let q = 0; for (const i of L) q += (live[i * 3] - c[0] / L.length) ** 2 + (live[i * 3 + 2] - c[2] / L.length) ** 2; own.r = Math.max(2, Math.sqrt(q / (L.length || 1)) * 1.5); }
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
