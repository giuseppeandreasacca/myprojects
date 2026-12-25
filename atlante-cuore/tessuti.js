// Aspetto realistico e movimento del cuore. Texture procedurali, contrazione simulata (campo unico: pareti, vasi, grasso e conduzione si muovono insieme).
window.TESSUTI = async (T3, R) => {
const N = 512;
function texture() { // R nuvole, G lobuli di grasso, B capillari, A fibre. Ripetibile sui bordi
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const grid = n => Float32Array.from({ length: n * n }, rnd), sm = t => t * t * (3 - 2 * t);
  const val = (g, n, m, x, y) => { const i = Math.floor(x), j = Math.floor(y), u = sm(x - i), v = sm(y - j), a = i % n, b = (i + 1) % n, c = j % m, d = (j + 1) % m; return (g[c * 97 % (n * n) + a >= n * n ? (c * n + a) % (n * n) : (c * n + a) % (n * n)] * (1 - u) + g[(c * n + b) % (n * n)] * u) * (1 - v) + (g[(d * n + a) % (n * n)] * (1 - u) + g[(d * n + b) % (n * n)] * u) * v; };
  const F = [8, 16, 32, 64, 128].map(n => [n, grid(n)]), C = [6, 13, 28].map(n => [n, grid(n), grid(n)]), Q = 26, cx = grid(Q), cy = grid(Q), fi = [[4, 64], [8, 128], [16, 256]].map(([a, b]) => [a, b, Float32Array.from({ length: a * b }, rnd)]);
  const d = new Uint8Array(N * N * 4), hA = new Float32Array(N * N), hB = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x / N, v = y / N, k = (y * N + x) * 4; let f = 0, a = .5; for (const [n, g] of F) { f += a * val(g, n, n, u * n, v * n); a *= .5; }
    let e1 = 9, e2 = 9; const wx = u * Q + (f - .5) * .9, wy = v * Q + (f - .5) * .9, ix = Math.floor(wx), iy = Math.floor(wy); for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const c = ((iy + j + Q) % Q) * Q + (ix + i + Q) % Q, q = Math.hypot(ix + i + cx[c] - wx, iy + j + cy[c] - wy); if (q < e1) { e2 = e1; e1 = q; } else if (q < e2) e2 = q; }
    let c = 0; C.forEach(([n, g, h], i) => { const w = val(g, n, n, u * n, v * n) + .25 * (val(h, n, n, u * n, v * n) - .5) + (f - .5) * .35, r = 1 - Math.min(1, Math.abs(w - .5) * [34, 22, 14][i]); c = Math.max(c, r * [1, .75, .5][i]); });
    let b = 0; fi.forEach(([p, q, g], i) => { const X = u * p, Y = v * q, i0 = Math.floor(X), j0 = Math.floor(Y), U = sm(X - i0), W = sm(Y - j0), G = (m, o) => g[(o % q) * p + m % p]; b += [.45, .35, .2][i] * ((G(i0, j0) * (1 - U) + G(i0 + 1, j0) * U) * (1 - W) + (G(i0, j0 + 1) * (1 - U) + G(i0 + 1, j0 + 1) * U) * W); });
    const lo = sm(Math.min(1, (e2 - e1) * 1.7)); hA[k / 4] = f; hB[k / 4] = lo; d[k] = f * 255; d[k + 1] = lo * 255; d[k + 2] = Math.max(0, c) * 255; d[k + 3] = b * 255; }
  const G = new Uint16Array(N * N * 4), hf = T3.DataUtils.toHalfFloat, at = (h, x, y) => h[((y + N) % N) * N + (x + N) % N]; // pendenze: rilievo liscio anche da vicino
  const bl = h => { const o = new Float32Array(N * N); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) o[y * N + x] = (at(h, x, y) * 4 + (at(h, x - 1, y) + at(h, x + 1, y) + at(h, x, y - 1) + at(h, x, y + 1)) * 2 + at(h, x - 1, y - 1) + at(h, x + 1, y - 1) + at(h, x - 1, y + 1) + at(h, x + 1, y + 1)) / 16; return o; }, A2 = bl(bl(hA)), B2 = bl(bl(hB));
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const k = (y * N + x) * 4; [A2, B2].forEach((h, i) => { G[k + i * 2] = hf((at(h, x + 1, y) - at(h, x - 1, y)) * N / 2); G[k + i * 2 + 1] = hf((at(h, x, y + 1) - at(h, x, y - 1)) * N / 2); }); }
  const fin = t => { t.wrapS = t.wrapT = T3.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T3.LinearMipmapLinearFilter; t.magFilter = T3.LinearFilter; t.anisotropy = Math.min(8, R.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; };
  return [fin(new T3.DataTexture(d, N, N, T3.RGBAFormat)), fin(new T3.DataTexture(G, N, N, T3.RGBAFormat, T3.HalfFloatType))]; }
const TX = texture();
// texture ad alta risoluzione (dati-texture.js): colore di muscolo E, grasso F, endocardio D, parete vasale W; rilievi H1 (E,F) e H2 (D,W)
const im = {}; await Promise.all(['E', 'F', 'D', 'W', 'H1', 'H2'].map(k => new Promise((ok, no) => { const i = new Image(); i.onload = () => { im[k] = i; ok(); }; i.onerror = no; i.src = CUORE.tex[k]; })));
const rep = t => { t.wrapS = t.wrapT = T3.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T3.LinearMipmapLinearFilter; t.magFilter = T3.LinearFilter; t.anisotropy = Math.min(8, R.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; };
const colT = k => { const t = new T3.Texture(im[k]); t.encoding = T3.sRGBEncoding; t.flipY = false; return rep(t); };
const gradT = (k, s0, s1) => { const M = 1024, c = document.createElement('canvas'); c.width = c.height = M; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im[k], 0, 0); const d = x.getImageData(0, 0, M, M).data, hf = T3.DataUtils.toHalfFloat, G = new Uint16Array(M * M * 4), w = i => (i + M) % M;
  for (let y = 0; y < M; y++) { const u = w(y - 1) * M, v = w(y + 1) * M, o = y * M; for (let i = 0; i < M; i++) { const l = w(i - 1), r = w(i + 1), q = (o + i) * 4; for (let ch = 0; ch < 2; ch++) { const e = (a, b) => d[(a + b) * 4 + ch], sc = (ch ? s1 : s0) * M / 8; G[q + ch * 2] = hf(((e(o, r) - e(o, l)) * 2 + e(u, r) - e(u, l) + e(v, r) - e(v, l)) * sc); G[q + ch * 2 + 1] = hf(((e(v, i) - e(u, i)) * 2 + e(v, l) - e(u, l) + e(v, r) - e(u, r)) * sc); } } }
  return rep(new T3.DataTexture(G, M, M, T3.RGBAFormat, T3.HalfFloatType)); };
const MAP = { tE: { value: colT('E') }, tF: { value: colT('F') }, tD: { value: colT('D') }, tW: { value: colT('W') }, g1: { value: gradT('H1', CUORE.tex.s[0], CUORE.tex.s[1]) }, g2: { value: gradT('H2', CUORE.tex.s[2], CUORE.tex.s[3]) } }; delete CUORE.tex;
const U = { uTx: { value: TX[0] }, uTg: { value: TX[1] }, uVs: { value: 0 }, uAs: { value: 0 }, uReal: { value: 1 }, uGlow: { value: 1 }, uFat: { value: 1 }, uEpi: { value: 1 }, uEndo: { value: 1 }, ...MAP, uPl: { value: new T3.Vector4(0, 0, -1, 0) }, uVP: { value: new T3.Matrix4() } };

// ---- luci: sala buia con pannelli diffusi, per i riflessi bagnati
const room = new T3.Scene(), box = (x, y, z, w, h, i, c = 0xffffff) => { const m = new T3.Mesh(new T3.PlaneGeometry(w, h), new T3.MeshBasicMaterial({ color: new T3.Color(c).multiplyScalar(i), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); };
room.add(new T3.Mesh(new T3.SphereGeometry(20, 32, 16), new T3.MeshBasicMaterial({ color: new T3.Color(.075, .066, .064), side: 1 })));
box(0, 11, 2, 5, 5, 11, 0xfff6ea); for (let a = 0; a < 6; a++) { const t = a / 6 * 6.283 + .5; box(Math.sin(t) * 11, a % 2 ? 5 : 2, Math.cos(t) * 11, a % 2 ? 1.8 : .8, a % 2 ? 1.8 : 6, a % 2 ? 9 : 5, a % 2 ? 0xffffff : 0xdfeaff); } box(0, -11, 0, 8, 8, .5, 0xff9a80);
const env = new T3.PMREMGenerator(R).fromScene(room, .02).texture;

// ---- movimento
const B = [3, 3, -22], D = [.38803, -.49716, .77606], LEN = 82.47, RA = [-37, 3, -3], LA = [-12, 24, -32];
const MOVE = `uniform float uVs,uAs;
vec3 atr(vec3 p,vec3 c,float k){vec3 a=p-c;return -a*exp(-dot(a,a)/1100.)*k*(.2*uAs-.05*uVs);}
vec3 beat(vec3 p){const vec3 B=vec3(${B}),D=vec3(${D});vec3 q=p-B;float h=dot(q,D);vec3 v=q-h*D;float r=max(length(v),1e-3),s=h/${LEN};
float ax=11.*uVs*(s<0.?exp(-s*s/.14):1.-smoothstep(0.,1.05,s));float w=smoothstep(-.14,.22,s)*(1.-.45*smoothstep(.75,1.15,s));
float x=min(r/20.,1.);float d=6.6*x*(2.-x)-3.3*smoothstep(20.,34.,r)+4.6*smoothstep(34.,60.,r);v*=(r-d*w*uVs)/r;
float a=uVs*w*(.24*s-.08),c=cos(a),n=sin(a);v=v*c+cross(D,v)*n;
float k=1.-smoothstep(-.05,.3,s);vec3 o=B+D*(h+ax)+v;return o+atr(p,vec3(${RA}),k)+atr(p,vec3(${LA}),k);}
`;
const ss = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const beatJS = (v, uV = U.uVs.value, uA = U.uAs.value) => { // stesso campo, per le etichette
  const p = [v.x, v.y, v.z], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], q = p.map((x, i) => x - B[i]), h = dot(q, D); let e = q.map((x, i) => x - h * D[i]); const r = Math.max(Math.hypot(...e), 1e-3), s = h / LEN, ax = 11 * uV * (s < 0 ? Math.exp(-s * s / .14) : 1 - ss(0, 1.05, s)), w = ss(-.14, .22, s) * (1 - .45 * ss(.75, 1.15, s)), x = Math.min(r / 20, 1), d = 6.6 * x * (2 - x) - 3.3 * ss(20, 34, r) + 4.6 * ss(34, 60, r), m = (r - d * w * uV) / r, a = uV * w * (.24 * s - .08), c = Math.cos(a), n = Math.sin(a); e = e.map(y => y * m);
  const X = [D[1] * e[2] - D[2] * e[1], D[2] * e[0] - D[0] * e[2], D[0] * e[1] - D[1] * e[0]], k = 1 - ss(-.05, .3, s), at = c0 => { const g = p.map((y, i) => y - c0[i]), f = -Math.exp(-dot(g, g) / 1100) * k * (.2 * uA - .05 * uV); return g.map(y => y * f); }, f1 = at(RA), f2 = at(LA); const o = p.map((_, i) => B[i] + D[i] * (h + ax) + e[i] * c + X[i] * n + f1[i] + f2[i]); return v.set(...o); };
const vert = (s, extra = '') => { s.uniforms.uVs = U.uVs; s.uniforms.uAs = U.uAs; s.vertexShader = extra + MOVE + s.vertexShader.replace('#include <beginnormal_vertex>', `vec3 objectNormal=normal;{vec3 t1=normalize(abs(normal.y)<.9?cross(normal,vec3(0.,1.,0.)):cross(normal,vec3(1.,0.,0.))),t2=cross(normal,t1),pp=position,b0=beat(pp);objectNormal=normalize(cross(beat(pp+t1*.5)-b0,beat(pp+t2*.5)-b0));}`).replace('#include <begin_vertex>', 'vec3 transformed=beat(position);' + (extra ? '\nMOREV' : '')); };

// ---- tessuti. tipo: 0 ventricolo 1 atrio 2 aorta 3 arteria polmonare 4 vena 5 coronaria 6 vena cardiaca 7 valvola 8 grasso 9 papillare 10 vena polmonare
const LATF = 'vec3 lat(float x){vec3 a=vec3(1.,.04,.04),b=vec3(1.,.72,0.),c=vec3(.04,.6,.09),d=vec3(0.,.6,.8),e=vec3(.03,.08,1.),f=vec3(.42,.03,.8);return x<.25?mix(a,b,x*4.):x<.45?mix(b,c,(x-.25)*5.):x<.62?mix(c,d,(x-.45)/.17):x<.8?mix(d,e,(x-.62)/.18):mix(e,f,(x-.8)*5.);}\n';
const FR = `varying vec3 vP,vN0,vW;varying float vI;uniform sampler2D uTx,uTg;uniform float uReal,uGlow;uniform vec4 uPl;uniform mat4 uVP;
#define C3(r,g,b) pow(vec3(r,g,b),vec3(2.2))
vec4 tri(vec3 p,vec3 n,float k){vec3 w=pow(abs(n),vec3(4.));w/=w.x+w.y+w.z;p*=k;return texture2D(uTx,p.zy,.8)*w.x+texture2D(uTx,p.xz+.37,.8)*w.y+texture2D(uTx,p.xy+.71,.8)*w.z;}
void triG(vec3 p,vec3 n,float k,out vec3 A,out vec3 B){vec3 w=pow(abs(n),vec3(4.));w/=w.x+w.y+w.z;p*=k;vec4 a=texture2D(uTg,p.zy)*w.x,b=texture2D(uTg,p.xz+.37)*w.y,c=texture2D(uTg,p.xy+.71)*w.z;A=k*(vec3(0.,a.y,a.x)+vec3(b.x,0.,b.y)+vec3(c.x,c.y,0.));B=k*(vec3(0.,a.w,a.z)+vec3(b.z,0.,b.w)+vec3(c.z,c.w,0.));}
vec3 str(vec3 p){const vec3 D=vec3(${D});return p-D*dot(p,D)*.6;}
float fib(vec3 p,float ang,float kx,float ky){vec3 q=p-vec3(${B});float h=dot(q,vec3(${D}));vec3 e=q-h*vec3(${D});vec3 ux=normalize(cross(vec3(${D}),vec3(0.,1.,0.))),uy=cross(vec3(${D}),ux);float t=atan(dot(e,uy),dot(e,ux))/6.28318;vec2 a=vec2(t*kx+h*ang,h*ky-t*2.);vec2 b=vec2(fract(t+.5)*kx+h*ang,h*ky-fract(t+.5)*2.);vec2 dx=dFdx(a),dy=dFdy(a),ex=dFdx(b),ey=dFdy(b);if(dot(ex,ex)<dot(dx,dx))dx=ex;if(dot(ey,ey)<dot(dy,dy))dy=ey;return textureGrad(uTx,a,dx*1.7,dy*1.7).a;}
#define K .0182
uniform float uEpi,uEndo,uFat;uniform sampler2D tE,tF,tD,tW,g1,g2;varying float vF;
vec3 wei(vec3 n){vec3 w=pow(abs(n),vec3(5.));return w/(w.x+w.y+w.z);}
vec3 triT(sampler2D s,vec3 p,vec3 w,float k){p*=k;return texture2D(s,p.zy).rgb*w.x+texture2D(s,p.xz+.37).rgb*w.y+texture2D(s,p.xy+.71).rgb*w.z;}
vec3 triH(sampler2D s,vec3 p,vec3 w,float k,float ch){p*=k;vec4 a=texture2D(s,p.zy)*w.x,b=texture2D(s,p.xz+.37)*w.y,c=texture2D(s,p.xy+.71)*w.z;vec2 A=ch<.5?a.xy:a.zw,B=ch<.5?b.xy:b.zw,Q=ch<.5?c.xy:c.zw;return k*(vec3(0.,A.y,A.x)+vec3(B.x,0.,B.y)+vec3(Q.x,Q.y,0.));}
const vec3 AY=vec3(${D});
void base(out vec3 X,out vec3 Z){X=normalize(cross(AY,vec3(0.,1.,0.)));Z=cross(X,AY);}
vec3 bump(vec3 n,vec3 p,float h){vec3 sx=dFdx(p),sy=dFdy(p),r1=cross(sy,n),r2=cross(n,sx);float d=dot(sx,r1);vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(d)*n-g);}
`;
const VELO = 'vec3 ft=triT(tF,vP,wn,K);float fm=smoothstep(.40,.72,vF*uFat+(ft.g-.42)*.55+(t1.r-.5)*.8)*ep*(opacity<.98?.3:1.);col=mix(col,ft*.95,fm*.94);gg=mix(gg,triH(g1,vP,wn,K,1.)*.2,fm);ro=mix(ro,.4,fm);';
const FIBRE = 'vec3 bx,bz;base(bx,bz);vec3 q=vec3(dot(vP,bx),dot(vP,AY),dot(vP,bz)),nq=wei(vec3(dot(n0,bx),dot(n0,AY),dot(n0,bz)));q.y+=.38*(q.x+q.z);vec3 mu=triT(tE,q,nq,K),gm=triH(g1,q,nq,K,0.);gm.xz+=.38*gm.y;gm=bx*gm.x+AY*gm.y+bz*gm.z;';
const LOOK = [ // vec3 col, vec3 gg (pendenza del rilievo), float ro
`float ep=1.-smoothstep(.35,.6,vI);${FIBRE}col=mu*(.62+.5*t1.r);gg=gm*.12;
vec3 sp=str(vP);vec4 t4=tri(sp,n0,.0095);vec3 ga,gb;triG(sp,n0,.0095,ga,gb);vec3 en=mix(triT(tD,sp,wn,K),vec3(.42,.16,.12),.4)*(.42+.62*t4.g);col=mix(en,col,ep);gg=mix(str(gb)*1.35+triH(g2,sp,wn,K,0.)*.09,gg,ep);ro=.33+.2*t1.r;${VELO}`,
`float ep=1.-smoothstep(.35,.6,vI);vec3 mu=triT(tE,vP.yxz,wn.yxz,K*1.15),en=mix(triT(tD,vP,wn,K),vec3(.50,.25,.19),.45);vec3 gm=triH(g1,vP.yxz,wn.yxz,K*1.15,0.).yxz;col=mix(mu*1.25,en*.9,.42)*(.68+.4*t1.r);gg=gm*.085;
float pc=uPect>.5?texture2D(uTx,vec2(vP.z*.0016,vP.y*.0052+vP.x*.0018)).a:.5;en*=.78+.5*t1.r;if(uPect>.5)en*=.72+.56*smoothstep(.3,.7,pc);col=mix(en,col,ep);gg=mix(triH(g2,vP,wn,K,0.)*.1,gg,ep);hh=uPect>.5?pc*1.3*(1.-ep):0.;ro=.34+.2*t1.r;${VELO}`,
`col=triT(tW,vP,wn,K)*vec3(1.,.95,.88)*(.8+.4*t1.r);gg=triH(g2,vP,wn,K,1.)*.075;ro=.4+.12*t1.r;`,
`col=triT(tW,vP,wn,K)*vec3(.95,.76,.74)*(.8+.4*t1.r);gg=triH(g2,vP,wn,K,1.)*.075;ro=.4+.12*t1.r;`,
`col=triT(tW,vP,wn,K)*vec3(.36,.27,.36)*(.7+.6*t1.r);gg=triH(g2,vP,wn,K,1.)*.075;ro=.36+.12*t1.r;`,
`col=triT(tW,vP,wn,K*1.6)*vec3(.80,.20,.15)*(.75+.5*t2.r);gg=triH(g2,vP,wn,K*1.6,1.)*.03;ro=.32+.12*t2.r;`,
`col=triT(tW,vP,wn,K*1.6)*vec3(.20,.13,.27)*(.75+.5*t2.r);gg=triH(g2,vP,wn,K*1.6,1.)*.03;ro=.32+.12*t2.r;`,
`col=pow(triT(tW,vP,wn,K*1.3),vec3(.8))*vec3(1.,.93,.82);gg=triH(g2,vP,wn,K*1.3,1.)*.06;ro=.32;`,
`col=triT(tF,vP,wn,K)*(.78+.42*t1.r);gg=triH(g1,vP,wn,K,1.)*.2;ro=.38+.14*t1.r;`,
`${FIBRE}col=mix(mu*1.3,triT(tD,vP,wn,K),.45);gg=gm*.12;ro=.36;`,
`col=mix(triT(tW,vP,wn,K)*vec3(.9,.62,.58),triT(tD,vP,wn,K),.45);gg=triH(g2,vP,wn,K,1.)*.075;ro=.38;`];
const NUDO = tr => `${FIBRE}float ep=1.-smoothstep(.35,.6,vI);vec3 sp=str(vP);vec4 t4=tri(sp,n0,.0095);vec3 ga,gb;triG(sp,n0,.0095,ga,gb);col=mu*vec3(1.06,.86,.82)*(.62+.5*t1.r)*mix(.62+.5*t4.g,1.,ep);gg=gm*.2+str(gb)*${tr}*(1.-ep);ro=.5+.12*t1.r;`;
// il muscolo visibile accanto al bordo di uno strato prende l'aspetto dello strato stesso, così la giunzione non si vede
const FUSO = (tr, fin) => `float qz=mix(uEndo,uEpi,1.-smoothstep(.35,.6,vI));vec3 cB=vec3(0.),gB=vec3(0.);float rB=.5;if(qz<.99){${NUDO(tr)}cB=col;gB=gg;rB=ro;}if(qz>.01){${fin}}else{col=cB;gg=gB;ro=rB;}`;
LOOK[11] = LOOK[0]; LOOK[12] = LOOK[1]; LOOK[0] = FUSO('1.35', LOOK[11]); LOOK[1] = FUSO('.5', LOOK[12]);
const CAP = [`triT(tE,X,wei(uPl.xyz),K)*C3(.72,.6,.58)*(.75+.5*c1.r)`, `triT(tE,X,wei(uPl.xyz),K)*C3(.9,.78,.74)*(.8+.4*c1.r)`, `C3(.90,.76,.66)`, `C3(.86,.72,.68)`, `C3(.6,.42,.5)`, `C3(.8,.5,.42)`, `C3(.45,.3,.45)`, `C3(.93,.82,.70)`, `triT(tF,X,wei(uPl.xyz),K)*1.05`, `triT(tE,X,wei(uPl.xyz),K)*1.3`, `C3(.78,.52,.48)`, `mix(C3(.90,.74,.42),C3(.95,.84,.78),vI)`, `mix(C3(.90,.74,.42),C3(.95,.84,.78),vI)`], THICK = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
const RIC = new WeakMap(); // ricetta di ogni materiale: serve a farne una copia con un altro piano di taglio
function tissue(m, k, o) { RIC.set(m, [k, o]); // o: r0,r1 finestra LAT se il tessuto si attiva; pect; cut
  const cap = () => m.userData.cut && THICK.includes(k); m.customProgramCacheKey = () => 'tes' + k + (o.wave ? 'w' : '') + (cap() ? 'c' : '') + (o.solid ? 's' : '') + (o.corde ? 'o' : '');
  m.onBeforeCompile = s => { vert(s, `${o.wave ? 'attribute float aT;varying float vT;' : ''}attribute float aI,aF;varying vec3 vP,vN0,vW;varying float vI,vF;${o.corde ? 'attribute vec4 aCo;varying vec4 vCo;' : ''}\n`); s.vertexShader = s.vertexShader.replace('MOREV', `vP=position;vN0=normal;vI=aI;vF=aF;vW=(modelMatrix*vec4(transformed,1.)).xyz;${o.wave ? 'vT=aT;' : ''}${o.corde ? 'vCo=vec4((modelMatrix*vec4(aCo.xyz,1.)).xyz,aCo.w);' : ''}`);
    Object.assign(s.uniforms, U, o.u, { uR: o.uR || { value: new T3.Vector2(0, 1) }, uPect: { value: o.pect ? 1 : 0 } });
    let f = `uniform float uT,uLat,uRun,uAll,uPect;uniform vec2 uR;${o.corde ? 'varying vec4 vCo;' : ''}${o.wave ? 'varying float vT;' : ''}\n` + FR + LATF + s.fragmentShader;
    f = f.replace('#include <color_fragment>', `${o.corde && cap() ? 'if(vCo.w>.5&&dot(uPl.xyz,vCo.xyz)+uPl.w<0.)discard;' : ''}vec3 gg=vec3(0.);float hh=0.,ro=.5;bool cap=false;vec3 X=vW;
if(uReal>.5){vec3 n0=normalize(vN0),wn=wei(n0),col=vec3(1.);vec4 t1=tri(vP,n0,.013),t2=tri(vP,n0,.021);${LOOK[k]}
${cap() ? `if(!gl_FrontFacing){cap=true;vec3 ry=normalize(vW-cameraPosition);X=cameraPosition-ry*((dot(uPl.xyz,cameraPosition)+uPl.w)/dot(uPl.xyz,ry));vec4 c1=tri(X,uPl.xyz,.02);col=${CAP[k]};ro=.42;}` : ''}
diffuseColor.rgb=col;if(cap)gg*=0.;if(!gl_FrontFacing)gg=-gg;}
${o.wave ? 'if(uLat>.5){float seen=max(uAll,step(vT,uT));diffuseColor.rgb=mix(vec3(.16),lat(clamp((vT-uR.x)/(uR.y-uR.x),0.,1.)),seen);hh*=.4;}' : ''}`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=uReal>.5?ro:roughness;')
      .replace('#include <normal_fragment_maps>', `if(cap)normal=normalize((viewMatrix*vec4(-uPl.xyz,0.)).xyz);if(uReal>.5){vec3 gv=mat3(viewMatrix)*gg*(uLat>.5?.4:1.);normal=normalize(normal-(gv-dot(gv,normal)*normal));normal=bump(normal,cap?(viewMatrix*vec4(X,1.)).xyz:-vViewPosition,hh);}`)
      .replace('#include <clearcoat_normal_fragment_maps>', 'clearcoatNormal=normalize(mix(cap?normal:geometryNormal,normal,.75));')
      .replace('#include <emissivemap_fragment>', `float ndv=abs(dot(normal,normalize(vViewPosition)));if(uReal>.5){totalEmissiveRadiance*=pow(1.-ndv,2.)*(uLat>.5?0.:1.6);totalEmissiveRadiance+=diffuseColor.rgb*vec3(.16,.03,.02)*(1.-ndv);}
${o.wave ? 'if(uRun>.5&&uGlow>.01){float d=uT-vT;float g=d<0.?exp(-d*d/20.):exp(-d*d/(260.*max(1.,uGlow)));totalEmissiveRadiance+=vec3(1.,.42,.08)*g*uGlow*(uLat>.5?.2:.5);}' : ''}`)
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nif(uReal>.5)if(cap){material.diffuseColor*=C3(.86,.70,.65);material.specularColor*=.12;material.specularF90=.1;}material.clearcoat*=cap?.08:mix(1.,.4,smoothstep(.3,.7,vI));')
      .replace('#include <output_fragment>', `if(uReal>.5&&opacity<.98)diffuseColor.a=clamp(opacity*(.4+1.9*pow(1.-ndv,1.6)),0.,.96);\n#include <output_fragment>\n${cap() ? 'if(cap&&opacity>=.98)gl_FragColor.a=.9;gl_FragDepth=gl_FragCoord.z;if(cap){vec4 q=uVP*vec4(vW-normalize(vW-cameraPosition)*' + ({ 0: '3.5', 1: '1.4', 9: '1.' }[k] || '0.') + ',1.);gl_FragDepth=q.z/q.w*.5+.5;}' : ''}`);
    s.fragmentShader = f; }; return m; }
function follow(m) { m.customProgramCacheKey = () => 'segue'; m.onBeforeCompile = s => vert(s); return m; }

// ---- finitura: occlusione ambientale, curva filmica, vignettatura
const mkRT = (o) => new T3.WebGLRenderTarget(4, 4, o), main = mkRT({ type: T3.HalfFloatType, samples: devicePixelRatio > 1.6 ? 2 : 4 }), ao = mkRT({ minFilter: T3.LinearFilter }); main.depthTexture = new T3.DepthTexture(4, 4, T3.UnsignedIntType);
const Q = new T3.Mesh(new T3.PlaneGeometry(2, 2)), qs = new T3.Scene(), qc = new T3.OrthographicCamera(-1, 1, 1, -1, 0, 1); Q.frustumCulled = false; qs.add(Q);
const V2 = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', DZ = 'varying vec2 v;uniform sampler2D tD;uniform vec2 uZ,uS;uniform float uF,uK;vec2 sk(vec2 p){return clamp(p,.5/uS,1.-.5/uS)*uK;}float vz(vec2 p){float d=texture2D(tD,sk(p)).x;return uZ.x*uZ.y/(uZ.y-d*(uZ.y-uZ.x));}\n';
const pu = { tD: { value: main.depthTexture }, tC: { value: main.texture }, tA: { value: ao.texture }, uZ: { value: new T3.Vector2() }, uS: { value: new T3.Vector2() }, uF: { value: 1 }, uK: { value: 1 } };
const mA = new T3.ShaderMaterial({ uniforms: pu, vertexShader: V2, depthTest: false, depthWrite: false, fragmentShader: DZ + `void main(){float z=vz(v);if(z>uZ.y*.9){gl_FragColor=vec4(1.);return;}vec2 as=vec2(uS.y/uS.x,1.);float occ=0.;vec2 px=1./uS;
vec3 P=vec3((v-.5)*2.*z*uF/as,z);vec2 e=v+vec2(px.x,0.),f=v+vec2(0.,px.y);float ze=vz(e),zf=vz(f),zg=vz(v-vec2(px.x,0.)),zh=vz(v-vec2(0.,px.y));vec3 dx=abs(ze-z)<abs(zg-z)?vec3((e-.5)*2.*ze*uF/as,ze)-P:P-vec3((v-vec2(px.x,0.)-.5)*2.*zg*uF/as,zg);vec3 dy=abs(zf-z)<abs(zh-z)?vec3((f-.5)*2.*zf*uF/as,zf)-P:P-vec3((v-vec2(0.,px.y)-.5)*2.*zh*uF/as,zh);vec3 n=normalize(cross(dy,dx));if(n.z>0.)n=-n;
vec2 ip=mod(floor(gl_FragCoord.xy),4.);float ph=(ip.x*4.+ip.y)*.3927+ip.y*.9;for(int i=0;i<14;i++){float r=(float(i)+.5+fract(ph*1.7))/14.5;float R=mix(1.,15.,r*r);float a=float(i)*2.4+ph;vec2 o=vec2(cos(a),sin(a))*R/(2.*z*uF)*as;vec2 q=v+o;float zq=vz(q);vec3 S=vec3((q-.5)*2.*zq*uF/as,zq)-P;float l=length(S);occ+=max(0.,dot(S,n)/(l+.3)-.08)*(1.-smoothstep(9.,22.,l));}
gl_FragColor=vec4(vec3(clamp(1.-occ/14.*2.1,0.,1.)),1.);}` });
const mC = new T3.ShaderMaterial({ uniforms: pu, vertexShader: V2, depthTest: false, depthWrite: false, fragmentShader: DZ + `uniform sampler2D tC,tA;void main(){vec4 c=texture2D(tC,sk(v));float z=vz(v),s=0.,w=0.;for(int i=-2;i<2;i++)for(int j=-2;j<2;j++){vec2 q=v+(vec2(float(i),float(j))+.5)*2./uS;float k=1./(1.+abs(vz(q)-z)*1.5);s+=texture2D(tA,sk(q)).x*k;w+=k;}float a=s/w;if(c.a>.86&&c.a<.94){a=1.;c.a=1.;}
float r=length((v-vec2(.5,.55))*vec2(1.,.9));vec3 bg=mix(vec3(.052,.043,.042),vec3(.007,.005,.005),smoothstep(0.,.75,r));vec3 x=c.rgb*mix(vec3(a),vec3(1.),vec3(.16,.02,.02)*(1.-a));x+=bg*(1.-clamp(c.a,0.,1.));
x*=.92;x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);x=clamp(x,0.,1.);x=mix(x*12.92,1.055*pow(x,vec3(1./2.4))-.055,step(.0031308,x));gl_FragColor=vec4(x+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2)))*43758.5)-.5)/255.,1.);}` });
const size = (w, h) => { main.setSize(w, h); ao.setSize(Math.ceil(w / 2), Math.ceil(h / 2)); };
function render(scene, cam, k = 1) {
  const w = Math.max(2, Math.round(main.width * k)), h = Math.max(2, Math.round(main.height * k)); main.viewport.set(0, 0, w, h); main.scissor.set(0, 0, w, h); main.scissorTest = k < 1; ao.viewport.set(0, 0, Math.ceil(w / 2), Math.ceil(h / 2)); pu.uK.value = w / main.width;
  U.uVP.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); pu.uZ.value.set(cam.near, cam.far); pu.uS.value.set(w, h); pu.uF.value = Math.tan(cam.fov * Math.PI / 360) / cam.zoom; R.setRenderTarget(main); R.clear(); R.render(scene, cam); Q.material = mA; R.setRenderTarget(ao); R.render(qs, qc); Q.material = mC; R.setRenderTarget(null); R.render(qs, qc); }

// ---- ciclo meccanico (ms dal nodo del seno; V = inizio QRS)
function cycle(t, V) { U.uAs.value = ss(45, 125, t) * (1 - ss(150, 250, t)); U.uVs.value = ss(V + 25, V + 255, t) * (1 - ss(V + 300, V + 470, t));
  const av = t < V + 28 ? .45 + .4 * ss(50, 110, t) - .45 * ss(130, V + 28, t) : t < V + 360 ? .4 - 1.4 * ss(V + 28, V + 70, t) : -1 + 1.9 * ss(V + 360, V + 430, t) - .45 * ss(V + 480, V + 570, t); return [av, -1 + 2 * ss(V + 72, V + 120, t) - 2 * ss(V + 290, V + 345, t)]; }
// stesso ciclo per ritmi qualsiasi: ta, tv = ms dall'ultima attivazione atriale e ventricolare; k comprime la sistole alle frequenze alte
function ciclo(ta, tv, k, fa, fv, t) { const q = tv / k; U.uAs.value = fa ? .16 + .07 * Math.sin(t * .045) + .05 * Math.sin(t * .071) : ss(45, 125, ta) * (1 - ss(150, 250, ta)); U.uVs.value = fv ? .22 + .06 * Math.sin(t * .04) + .05 * Math.sin(t * .063) : ss(25, 255, q) * (1 - ss(300, 470, q)) * (.45 + .55 * k);
  if (fv) return [-.35 + .1 * Math.sin(t * .04), -1]; const kick = fa ? 0 : .4 * ss(50, 110, ta) * (1 - ss(130, 170, ta)), av = q < 360 ? .45 - 1.45 * ss(28, 70, q) + (q < 28 ? kick : 0) : -1 + 1.9 * ss(360, 430, q) - .45 * ss(480, 570, q) + kick; return [Math.min(1, av), -1 + 2 * ss(72, 120, q) - 2 * ss(290, 345, q)]; }
return { RIC, MOVE, ciclo, U, env, tissue, follow, beatJS, render, size, cycle, LATF };
};
