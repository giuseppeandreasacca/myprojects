// Visore dell'atlante. Coordinate in mm: +x sinistra del paziente, +y craniale, +z anteriore.
(async () => {
const $ = id => document.getElementById(id), S = CUORE.schede;
const files = [['three.min.js', 'il motore 3D'], ['dati-conduzione.js', 'la conduzione'], ['dati-camere.js', 'le camere'], ['dati-vasi.js', 'i vasi'], ['dati-moto.js', 'il movimento'], ['dati-texture.js', 'le texture'], ['tessuti.js', 'i tessuti']];
for (let i = 0; i < files.length; i++) {
  $('wt').textContent = 'Carico ' + files[i][1] + '…'; $('wait').style.setProperty('--w', (i + 1) * 13 + '%');
  await new Promise((ok, no) => { const s = document.createElement('script'); s.src = files[i][0]; s.onload = ok; s.onerror = no; document.head.append(s); })
    .catch(() => { $('wt').textContent = 'Non riesco a caricare ' + files[i][1] + '. Ricarica la pagina.'; throw 0; });
}
THREE.ColorManagement.legacyMode = false;
const T3 = THREE, V = (x, y, z) => new T3.Vector3(x, y, z), T = CUORE.tempi, reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
let R;
try { R = new T3.WebGLRenderer({ canvas: $('cv'), powerPreference: 'high-performance' }); } catch (e) { $('wt').textContent = 'Questo browser non ha la grafica 3D (WebGL) attiva.'; return; }
let pr = Math.min(devicePixelRatio, 2); R.setPixelRatio(pr); R.setClearColor(0, 0); R.localClippingEnabled = true;
$('wt').textContent = 'Preparo i tessuti…'; const X = await TESSUTI(T3, R), WU = X.U;
const scene = new T3.Scene(), cam = new T3.PerspectiveCamera(28, 1, 15, 1800); scene.environment = X.env;
scene.add(new T3.HemisphereLight(0xfff4ee, 0x5a4a48, .14)); const key = new T3.DirectionalLight(0xfff1e2, 1.75), fill = new T3.DirectionalLight(0xbfd4ff, .5); scene.add(key, fill);

// ---- colori e vettori di esplosione
const COL = { right_cardiac_atrium: 0x7d97c4, left_cardiac_atrium: 0xd98a7c, heart_right_ventricle: 0x5b7cb8, heart_left_ventricle: 0xc4525a, interventricular_septum: 0xa9718f, epicardial_fat: 0xe3c679 };
const color = k => COL[k] || (/valve/.test(k) ? 0xe9d9b0 : /papill/.test(k) ? 0xc98a6a : /^pulmonary_vein/.test(k) ? 0xe5574f : /pulmonary/.test(k) ? 0x4f7fd0 : S[k].g === 'ven' ? 0x3f63c8 : 0xd8342f);
const CC = { SAN: 0xffe14a, INT: 0xc9b45a, BB: 0x9be05a, AVN: 0xff9a2e, NEI: 0xffb870, HIS: 0xff5a3c, LBB: 0xffc21f, LAF: 0xffc21f, LSF: 0xffc21f, LPF: 0xffc21f, RBB: 0x5fd4f0, MB: 0x5fd4f0, PKJ: 0xf0d48a, ESO: 0xc08a5a, PHR: 0xf5e663, PHL: 0xf5e663 };
const EX = { right_cardiac_atrium: [-1, .1, .1], left_cardiac_atrium: [-.15, .75, -1], heart_left_ventricle: [1.1, -.1, -.3], heart_right_ventricle: [0, -.35, 1.3], tricuspid_valve: [-.35, -.35, .15], mitral_valve: [.25, .25, -.45], aortic_valve: [-.15, .8, .1], pulmonary_valve: [-.05, .75, .9],
  papillary_muscle_of_heart_anterolateral: [.55, .05, -.1], papillary_muscle_of_heart_posteromedial: [.5, -.15, -.15], papillary_muscle_of_heart_anterior: [0, -.2, .7], papillary_muscle_of_heart_medial: [0, -.2, .6], papillary_muscle_of_heart_posterior: [0, -.3, .7],
  superior_vena_cava: [-1.2, .8, 0], inferior_vena_cava_a: [-1.2, -.7, -.2], pulmonary_vein_L_sup: [.35, 1, -1.2], pulmonary_vein_L_inf: [.35, .7, -1.5], pulmonary_vein_R_sup: [-.6, .9, -1.2], pulmonary_vein_R_inf: [-.6, .7, -1.5],
  coronary_sinus: [.35, -.3, -1.3], great_cardiac_vein: [1.3, 0, .8], middle_cardiac_vein: [.4, -1.1, .2], anterior_cardiac_vein: [-.7, -.2, 1.5], small_cardiac_vein: [-.6, -1.1, .4],
  left_coronary_artery: [.5, .9, .5], left_anterior_descending_artery: [1.2, .1, .9], diagonal_branch_of_left_anterior_descending_artery: [1.4, .35, -.5], diagonal_branch_of_anterior_descending_branch_of_left_coronary_artery: [1.5, .2, .5], left_marginal_branch: [1.6, .3, -.4], right_coronary_artery: [-.7, -.4, 1.2], right_marginal_artery: [-.7, -.5, 1.4], right_posterior_descending_artery: [.4, -1.2, .4],
  ascending_aorta: [-.15, 1.3, .3], aortic_arch: [-.15, 1.7, .3], descending_aorta_a: [.2, .6, -2], pulmonary_trunk: [.1, 1.3, .9], pulmonary_artery_L: [.5, 1.6, -.6], pulmonary_artery_R: [-.4, 1.6, -.6], ESO: [0, .4, -1.8], PHR: [-1.7, 0, 0], PHL: [1.8, 0, 0], SUM: [1.3, .2, 0] };
const clip = new T3.Plane(V(0, 0, -1), 0), uT = { value: 0 }, uLat = { value: 0 }, uRun = { value: 0 }, uAll = { value: 1 };

const kind = k => k === 'VLV' ? 6 : CUORE.rami[k] ? 5 : k === 'epicardial_fat' ? 8 : /ventric/.test(k) ? 0 : /atrium/.test(k) ? 1 : /papill/.test(k) ? 9 : /valve/.test(k) ? 7 : /^pulmonary_vein/.test(k) ? 10 : /pulmonary/.test(k) ? 3 : /aort/.test(k) ? 2 : /vena_cava/.test(k) ? 4 : S[k].g === 'ven' ? 6 : 5;
function wave(m, r0, r1) { // conduzione: segue il battito e si accende al passaggio dell'impulso
  X.follow(m); m.customProgramCacheKey = () => 'onda-tubo'; const f = m.onBeforeCompile;
  m.onBeforeCompile = s => { f(s); Object.assign(s.uniforms, { uT, uRun });
    s.vertexShader = 'attribute float aT;varying float vT;\n' + s.vertexShader.replace('vec3 transformed=beat(position);', 'vec3 transformed=beat(position);vT=aT;');
    s.fragmentShader = 'varying float vT;uniform float uT,uRun;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif(uRun>.5){float d=uT-vT;float g=d<0.?exp(-d*d/18.):exp(-d*d/500.);totalEmissiveRadiance+=mix(diffuseColor.rgb,vec3(1.),.65)*g*1.6;}'); };
}
const dec = (s, A) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new A(u.buffer); };
const O = {}; // id -> {mesh:[], c, on, wall}
const mk = (id, col, wall) => O[id] || (O[id] = { mesh: [], col, on: true, wall, ex: V(...(EX[id] || EX[S[id].h] || [0, 0, 0])), c: V(0, 0, 0) });
for (const [k, p, f, t] of CUORE.parti) {
  const q = dec(CUORE.sost[k] || p, Int16Array), pos = new Float32Array(q.length); for (let i = 0; i < q.length; i++) pos[i] = q[i] / 100;
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.BufferAttribute(pos, 3)); g.setIndex(new T3.BufferAttribute(dec(f, Uint16Array), 1)); g.computeVertexNormals();
  const n = pos.length / 3, kd = kind(k), m = new T3.MeshPhysicalMaterial({ color: color(k), roughness: .62, metalness: 0, clearcoat: kd === 8 ? .45 : .6, clearcoatRoughness: .17, envMapIntensity: .75, side: 2, transparent: true, clippingPlanes: [] }), w = { u: { uT, uLat, uRun, uAll }, wave: !!t, r0: /atrium/.test(k) ? 0 : T.V, r1: /atrium/.test(k) ? T.atri : T.fine, pect: k === 'right_cardiac_atrium' };
  const ai = new Float32Array(n), it = CUORE.interno[k] && dec(CUORE.interno[k], Uint8Array); for (let i = 0; i < n; i++) ai[i] = it ? it[i] / 255 : k === 'interventricular_septum' ? 1 : 0; g.setAttribute('aI', new T3.BufferAttribute(ai, 1)); const af = new Float32Array(n), vl = CUORE.velo[k] && dec(CUORE.velo[k], Uint8Array); if (vl) for (let i = 0; i < n; i++) af[i] = vl[i] / 255; g.setAttribute('aF', new T3.BufferAttribute(af, 1)); X.tissue(m, kd, w);
  if (t) { const a = dec(t, Uint16Array), b = new Float32Array(a.length); for (let i = 0; i < a.length; i++) b[i] = a[i] / 4; g.setAttribute('aT', new T3.BufferAttribute(b, 1)); }
  const o = mk(k, color(k), S[k].g === 'cam' || S[k].g === 'val' || S[k].g === 'ven' || S[k].g === 'art' || S[k].g === 'tes'); const e = new T3.Mesh(g, m); e.userData.id = k; o.mesh.push(e); scene.add(e);
  g.computeBoundingSphere(); let best = 1e9; const bc = g.boundingSphere.center; for (let i = 0; i < pos.length; i += 9) { const d = (pos[i] - bc.x) ** 2 + (pos[i + 1] - bc.y) ** 2 + (pos[i + 2] - bc.z) ** 2 - pos[i + 2] * 12; if (d < best) { best = d; o.c.set(pos[i], pos[i + 1], pos[i + 2]); } }
}
const AN = { heart_left_ventricle: [1, .1, .25], heart_right_ventricle: [-.35, .05, 1], right_coronary_artery: [-1, .1, .5], right_cardiac_atrium: [-1, 0, .7], left_cardiac_atrium: [.1, .2, -1], ascending_aorta: [-.4, .1, 1], pulmonary_trunk: [.2, 0, 1], superior_vena_cava: [-1, -.1, .4] }; // etichetta sulla parete esterna
for (const k in AN) { const a = O[k].mesh[0].geometry.attributes.position, d = V(...AN[k]), v = V(0, 0, 0); let b = -1e9; for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); const q = v.dot(d); if (q > b) { b = q; O[k].c.copy(v); } } }
// lembi valvolari: posizione di riposo più spostamento verso chiuso (-1) o aperto (+1)
const LEM = Object.entries(CUORE.lembi).map(([k, [c, a]]) => { const g = O[k].mesh[0].geometry; return { k, g, p: g.attributes.position.array.slice(), c: dec(c, Int16Array), a: dec(a, Int16Array), v: 9, s: /mitral|tricusp/.test(k) ? 0 : 1 }; });
function valves(q) { for (const l of LEM) { const v = q[l.s]; if (!O[l.k].on || Math.abs(v - l.v) < .004) continue; l.v = v; const d = v < 0 ? l.c : l.a, f = Math.abs(v) / 100, P = l.g.attributes.position.array; for (let i = 0; i < P.length; i++) P[i] = l.p[i] + d[i] * f; l.g.attributes.position.needsUpdate = true; l.g.computeVertexNormals(); } }
delete CUORE.parti; delete CUORE.lembi; delete CUORE.sost; delete CUORE.velo; delete CUORE.interno;
function tube(p, t, r, seg, flat) { // tubo con tempi per vertice
  const n = p.length / 3, P = [], N = [], A = [], I = [], a = V(0, 0, 0), u = V(0, 0, 0), w = V(0, 0, 0), at = i => V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]); let ref = V(.3, .5, .8).normalize();
  for (let i = 0; i < n; i++) { a.copy(at(Math.min(n - 1, i + 1))).sub(at(Math.max(0, i - 1))).normalize(); u.crossVectors(ref, a); if (u.lengthSq() < .01) u.crossVectors(V(1, .2, 0), a); u.normalize(); w.crossVectors(a, u); ref.copy(w).negate(); ref.crossVectors(a, u);
    const c = at(i), rr = r.length ? r[i] : r; for (let j = 0; j < seg; j++) { const h = j / seg * 6.2832, x = Math.cos(h), y = Math.sin(h); N.push(u.x * x + w.x * y, u.y * x + w.y * y, u.z * x + w.z * y); P.push(c.x + N[N.length - 3] * rr, c.y + N[N.length - 2] * rr, c.z + N[N.length - 1] * rr * (flat || 1)); A.push(t ? t[i] : -9999); if (i) { const b = i * seg, k = (j + 1) % seg; I.push(b - seg + j, b + j, b - seg + k, b + j, b + k, b - seg + k); } } }
  return { P, N, A, I };
}
function join(L) { const P = [], N = [], A = [], I = []; for (const g of L) { const b = P.length / 3; for (const x of g.P) P.push(x); for (const x of g.N) N.push(x); for (const x of g.A) A.push(x); for (const i of g.I) I.push(i + b); }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T3.Float32BufferAttribute(N, 3)); g.setAttribute('aT', new T3.Float32BufferAttribute(A, 1)); g.setIndex(I); return g; }
function lines(id, L, col, anchor, ghost) {
  const o = mk(id, col, false), g = join(L), m = new T3.MeshStandardMaterial({ color: col, roughness: .5, side: 2, emissive: col, emissiveIntensity: .28 }); wave(m);
  const e = new T3.Mesh(g, m), x = new T3.Mesh(g, X.follow(new T3.MeshBasicMaterial({ color: col, transparent: true, opacity: ghost, depthTest: false, depthWrite: false }))); x.renderOrder = 5; e.userData.id = x.userData.id = id; o.mesh.push(e, x); o.ghost = x; o.c.set(...anchor); scene.add(e, x);
}
for (const id in CUORE.rami) { const g = join(CUORE.rami[id].map(([p, r]) => { const q = tube(p, null, r, 8); for (let i = 0; i < q.I.length; i += 3) [q.I[i], q.I[i + 1]] = [q.I[i + 1], q.I[i]]; return q; })), n = g.attributes.position.count; for (const a of ['aI', 'aF']) g.setAttribute(a, new T3.BufferAttribute(new Float32Array(n), 1)); // rami coronarici e venosi (schematici)
  const kd = id === 'VLV' ? 6 : 5, col = kd === 6 ? 0x3f63c8 : 0xd8342f, m = X.tissue(new T3.MeshPhysicalMaterial({ color: col, roughness: .5, clearcoat: .6, clearcoatRoughness: .2, envMapIntensity: .75, side: 2, clippingPlanes: [] }), kd, { u: { uT, uLat, uRun, uAll } }), o = mk(id, col, true), e = new T3.Mesh(g, m); e.userData.id = id; o.mesh.push(e); scene.add(e); const L = CUORE.rami[id].reduce((a, b) => a[0].length > b[0].length ? a : b)[0], h = Math.floor(L.length / 6) * 3; o.c.set(L[h], L[h + 1], L[h + 2]); }
const byId = {}; for (const c of CUORE.conduzione) (byId[c[0]] ||= []).push(c);
const mid = (p, f = .5) => { const i = Math.round((p.length / 3 - 1) * f) * 3; return [p[i], p[i + 1], p[i + 2]]; };
for (const id in byId) lines(id, byId[id].map(c => tube(c[2], c[3], c[1], id === 'PKJ' ? 5 : 10)), CC[id], mid(byId[id][0][2], { LAF: .85, LPF: .85, RBB: .6, BB: .7, INT: .5 }[id] || .5), id === 'PKJ' ? .1 : .35);
for (const id in CUORE.reperi) { const r = CUORE.reperi[id], th = { ESO: 6.5, PHR: 1.1, PHL: 1.1 }[id] || .75; lines(id, r.map(p => tube(p, null, th, id === 'ESO' ? 20 : 8, id === 'ESO' ? .55 : 1)), CC[id] || (/^(CTI|ROOF|MI)$/.test(id) ? 0xff4fa3 : 0xe39bff), id === 'ESO' || id[0] === 'P' && id[1] === 'H' ? mid(r[0], .72) : mid(r[0], id === 'KOCH' ? .3 : id === 'CT' ? .4 : .5), id === 'ESO' ? .08 : .4); }

// ---- scene pronte
const ids = Object.keys(O), G = g => ids.filter(i => S[i].g === g), cond = G('cond'), cam_ = G('cam'), rx = r => ids.filter(i => r.test(i));
const RA_ = ['right_cardiac_atrium', 'tricuspid_valve', 'superior_vena_cava', 'inferior_vena_cava_a', 'coronary_sinus'], LA_ = ['left_cardiac_atrium', 'mitral_valve', 'coronary_sinus', ...rx(/^pulmonary_vein/)];
const PIENO = ['descending_aorta_a', 'SETT', 'AVNA'];
const SC = [
  ['Cuore che batte', { on: [...cam_, ...G('val'), ...G('ven'), ...G('art'), 'epicardial_fat'], op: 100, v: [8, 6], real: 1, lab: ['right_cardiac_atrium', 'heart_right_ventricle', 'heart_left_ventricle', 'ascending_aorta', 'pulmonary_trunk', 'left_anterior_descending_artery', 'right_coronary_artery'], sel: 'heart_left_ventricle', z: 400 }],
  ['Cuore aperto: camere e valvole', { on: [...cam_, ...G('val'), 'superior_vena_cava', 'inferior_vena_cava_a', 'ascending_aorta', 'pulmonary_trunk', 'coronary_sinus', ...rx(/^pulmonary_vein|^left_anterior|^right_coronary/), 'epicardial_fat'], op: 100, v: [4, 52], cut: ['q', 0, 1], real: 1, lab: ['mitral_valve', 'tricuspid_valve', 'heart_left_ventricle', 'heart_right_ventricle', 'interventricular_septum', 'right_cardiac_atrium', 'left_cardiac_atrium', 'papillary_muscle_of_heart_anterolateral'], sel: 'mitral_valve', z: 340 }],
  ['Cuore e conduzione', { on: [...cam_, ...cond, ...G('val'), 'superior_vena_cava', 'inferior_vena_cava_a', 'ascending_aorta', 'pulmonary_trunk', ...rx(/^pulmonary_vein|^coronary_sinus/)], op: 26, v: [-18, 8], lab: ['SAN', 'BB', 'AVN', 'HIS', 'LAF', 'LPF', 'RBB'], sel: 'HIS', z: 430 }],
  ['Cuore esploso', { on: [...cam_, ...cond, ...G('val')], op: 100, v: [-28, 14], ex: 62, lab: [...cam_, 'HIS', 'LPF'], sel: 'interventricular_septum', z: 560 }],
  ['Solo conduzione', { on: [...cond, 'interventricular_septum'], op: 18, v: [-22, 6], lab: cond.filter(i => !/PKJ|INT|MB|LSF/.test(i)), sel: 'SAN', z: 330 }],
  ['Atrio destro e triangolo di Koch', { on: ['right_cardiac_atrium', 'tricuspid_valve', 'coronary_sinus', 'SAN', 'AVN', 'NEI', 'HIS', 'CTI', 'CT', 'EV', 'KOCH', 'CSO', 'FO'], op: 100, v: [-60, 5], cut: ['x', 42, 1], lab: ['CTI', 'EV', 'CSO', 'FO', 'HIS', 'AVN', 'NEI', 'SAN', 'KOCH'], sel: 'KOCH', z: 270, at: [-30, 2, -6] }],
  ['Atrio sinistro e vene polmonari', { on: [...LA_, 'BB', 'PVL', 'PVR', 'RIDGE', 'ROOF', 'MI', 'VOM', 'diagonal_branch_of_left_anterior_descending_artery'], op: 100, v: [160, 12], lab: ['PVL', 'PVR', 'ROOF', 'coronary_sinus', 'MI', 'VOM', 'RIDGE'], sel: 'left_cardiac_atrium', z: 280, at: [-10, 20, -30] }],
  ['Ventricolo sinistro e fascicoli', { on: ['heart_left_ventricle', 'interventricular_septum', 'mitral_valve', 'aortic_valve', 'papillary_muscle_of_heart_anterolateral', 'papillary_muscle_of_heart_posteromedial', 'HIS', 'LBB', 'LAF', 'LSF', 'LPF', 'PKJ'], op: 100, v: [118, 12], cut: ['x', 24, -1], lab: ['LBB', 'LAF', 'LPF', 'LSF', 'mitral_valve', 'aortic_valve'], sel: 'LPF', z: 300, at: [10, -8, 5] }],
  ['Efflussi, cuspidi e LV summit', { on: ['heart_right_ventricle', 'heart_left_ventricle', 'interventricular_septum', 'aortic_valve', 'pulmonary_valve', 'left_coronary_artery', 'left_anterior_descending_artery', 'diagonal_branch_of_left_anterior_descending_artery', 'right_coronary_artery', 'great_cardiac_vein', 'coronary_sinus', 'HIS', 'RCC', 'LCC', 'NCC', 'RVOT', 'SUM', 'AMC', 'MS'], op: 26, v: [28, 48], lab: ['RCC', 'LCC', 'NCC', 'RVOT', 'SUM', 'AMC', 'HIS'], sel: 'SUM', z: 270, at: [2, 14, 0] }],
  ['Coronarie, vista anteriore', { on: [...cam_, ...G('art').filter(i => !PIENO.includes(i)), ...G('ven')], op: 100, v: [24, 14], real: 1, lab: ['left_anterior_descending_artery', 'RLAD', 'right_coronary_artery', 'RRCA', 'SNA', 'great_cardiac_vein'], sel: 'left_anterior_descending_artery', z: 375, at: [0, 8, 5] }],
  ['Vena cardiaca media e crux', { on: [...cam_, ...G('art').filter(i => !PIENO.includes(i)), ...G('ven')], op: 100, v: [172, -34], real: 1, lab: ['middle_cardiac_vein', 'coronary_sinus', 'right_posterior_descending_artery', 'RPDA', 'VLV', 'diagonal_branch_of_left_anterior_descending_artery'], sel: 'middle_cardiac_vein', z: 370, at: [2, 0, -10] }],
  ['Coronarie in trasparenza', { on: [...cam_, ...G('art').filter(i => !/aort|pulm/.test(i)), 'coronary_sinus', 'great_cardiac_vein', 'middle_cardiac_vein', 'anterior_cardiac_vein', 'small_cardiac_vein'], op: 16, v: [30, 10], lab: ['LM', 'left_anterior_descending_artery', 'SETT', 'diagonal_branch_of_left_anterior_descending_artery', 'right_coronary_artery', 'SNA', 'AVNA', 'coronary_sinus'], sel: 'SETT', z: 340 }],
  ['Esofago e nervi frenici', { on: [...cam_, 'superior_vena_cava', 'inferior_vena_cava_a', ...rx(/^pulmonary_vein/), 'descending_aorta_a', 'ESO', 'PHR', 'PHL'], op: 100, v: [205, 8], lab: ['ESO', 'PHR', 'PHL', 'descending_aorta_a', 'pulmonary_vein_R_sup', 'superior_vena_cava'], sel: 'ESO', z: 420 }]
];
// ---- camera
let spdUser = false, th = -.3, ph = .1, dist = 400, tgt = V(0, 0, 0), go = null, dirty = true, sel = null, labs = new Set(), names = true, userN = false, scelto = false, keep = 1;
const pv = V(0, 0, 0), D2 = Math.PI / 180, need = () => { dirty = true; };
function place() { const r = dist / Math.min(1, cam.aspect * 1.05), c = Math.cos(ph); cam.position.set(Math.sin(th) * c * r, Math.sin(ph) * r, Math.cos(th) * c * r).add(tgt); cam.up.set(0, 1, 0); cam.lookAt(tgt); cam.updateMatrixWorld(); key.position.copy(cam.position).add(V(-60, 160, 60)); fill.position.set(-cam.position.x, 40, -cam.position.z);
  let a = Math.round(th / D2) % 360; if (a > 180) a -= 360; if (a < -180) a += 360; const b = Math.round(ph / D2); $('ang').textContent = (a === 0 ? 'AP' : Math.abs(a) === 180 ? 'PA' : (Math.abs(a) > 90 ? 'Posteriore ' + (a < 0 ? 'dx ' : 'sin ') + (180 - Math.abs(a)) : (a < 0 ? 'RAO ' : 'LAO ') + Math.abs(a)) + '°') + (b ? (b > 0 ? ' · CRA ' : ' · CAU ') + Math.abs(b) + '°' : ''); }
function fly(a, b, z, at) { let d = a * D2 - th; d = Math.atan2(Math.sin(d), Math.cos(d)); go = { t: 0, a0: th, a1: th + d, b0: ph, b1: b * D2, z0: dist, z1: z || dist, c0: tgt.clone(), c1: at ? V(...at) : tgt.clone() }; if (reduce) go.t = .999; need(); }
[['AP', 0, 0], ['PA', 180, 0], ['RAO', -30, 0], ['LAO', 45, 0], ['RL', -90, 0], ['LL', 90, 0], ['SUP', 0, 89], ['INF', 0, -89]].forEach(([n, a, b]) => { const e = document.createElement('button'); e.textContent = n; e.title = { AP: 'Antero-posteriore', PA: 'Postero-anteriore', RAO: 'Obliqua anteriore destra 30°', LAO: 'Obliqua anteriore sinistra 45°', RL: 'Laterale destra', LL: 'Laterale sinistra', SUP: 'Dall\'alto', INF: 'Dal basso' }[n]; e.onclick = () => fly(a, b); $('proj').append(e); });
const pt = new Map(); let moved = 0, pinch = 0; const cv = $('cv');
cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); pt.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; pinch = 0; go = null; });
cv.addEventListener('pointermove', e => { const p = pt.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; pt.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy);
  const pan = () => { const k = dist * .5 / cv.clientHeight / pt.size; tgt.addScaledVector(V(1, 0, 0).applyQuaternion(cam.quaternion), -dx * k).addScaledVector(V(0, 1, 0).applyQuaternion(cam.quaternion), dy * k); };
  if (pt.size > 1) { const [a, b] = [...pt.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) dist = Math.min(900, Math.max(60, dist * pinch / d)); pinch = d; pan(); } else if (e.shiftKey || e.buttons === 2) pan(); else { th -= dx * .008; ph = Math.max(-1.55, Math.min(1.55, ph + dy * .008)); } need(); });
const up = e => { if (pt.has(e.pointerId) && e.type === 'pointerup' && moved < 6 && pt.size === 1) hit(e); pt.delete(e.pointerId); pinch = 0; };
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('wheel', e => { e.preventDefault(); dist = Math.min(900, Math.max(60, dist * Math.exp(e.deltaY * .001))); go = null; need(); }, { passive: false });
const ray = new T3.Raycaster();
function hit(e) { const i = at3(e); if (i) pickId(i); }
function at3(e) { const b = cv.getBoundingClientRect(); ray.setFromCamera({ x: (e.clientX - b.left) / b.width * 2 - 1, y: 1 - (e.clientY - b.top) / b.height * 2 }, cam);
  const L = ray.intersectObjects(ids.filter(i => O[i].on).map(i => O[i].mesh[0])).filter(h => !$('axis').value || clip.distanceToPoint(h.point) >= 0 || !O[h.object.userData.id].wall); if (!L.length) return;
  const thin = L.find(h => !O[h.object.userData.id].wall && h.object.userData.id !== 'PKJ'); // la conduzione ha priorità se le pareti sono trasparenti
  return (+$('opa').value < 70 && thin || L[0]).object.userData.id; }

// ---- stato visivo
const Q4 = { n: [0.1475, 0.8414, 0.5198], d: -4.300 }; // piano quattro camere: passa per gli atri, le valvole AV e l'apice
function look() {
  const x = +$('exp').value / 100 * 62, op = +$('opa').value / 100, ax = $('axis').value, v = +$('cut').value; const n = { x: [1, 0, 0], y: [0, -1, 0], z: [0, 0, -1], q: Q4.n.map(x => -x) }[ax];
  if (n) { clip.normal.set(...n).multiplyScalar(keep); clip.constant = ax === 'q' ? keep * (Q4.d + v) : -clip.normal[ax] * v; WU.uPl.value.set(...clip.normal.toArray(), clip.constant); }
  for (const i of ids) { const o = O[i]; for (const m of o.mesh) { m.visible = o.on; m.position.copy(o.ex).multiplyScalar(x);
      if (o.wall) { const kd = kind(i), a = kd === 5 || kd === 6 ? 1 : i === sel ? Math.max(op, .55) : op; m.material.opacity = a; const tr = a < .98; if (m.material.transparent !== tr) { m.material.transparent = tr; m.material.needsUpdate = true; } m.material.depthWrite = !tr; m.renderOrder = tr ? 1 : 0; const c = n && (S[i].g !== 'art' || kind(i) === 5 || ax === 'q') ? 1 : 0; if (m.material.clippingPlanes.length !== c) { m.material.clippingPlanes = c ? [clip] : []; m.material.userData.cut = !!c; m.material.needsUpdate = true; } m.material.emissive.setHex(i === sel ? 0x4a1c10 : 0); } }
    if (i === 'PKJ') for (const m of o.mesh) if (m.material.clippingPlanes?.length !== (n ? 1 : 0)) { m.material.clippingPlanes = n ? [clip] : []; m.material.needsUpdate = true; }
    if (!o.wall && o.ghost) { o.mesh[0].material.emissiveIntensity = i === sel ? .5 : .28; if (i === 'ESO') o.ghost.visible = false; } }
  for (const i of ids) { const o = O[i]; o.cc = null; if (!n || !o.on || !o.mesh[0].material.clippingPlanes?.length || clip.distanceToPoint(pv.copy(o.c).addScaledVector(o.ex, x)) > 0) continue; // etichetta sul taglio se il punto è stato rimosso
    const a = o.mesh[0].geometry.attributes.position, L = []; for (let j = 0; j < a.count; j += 2) { pv.fromBufferAttribute(a, j).addScaledVector(o.ex, x); const d = clip.distanceToPoint(pv); if (d > 0 && d < 5) L.push(j); } if (!L.length) { o.cc = 0; continue; }
    const m = V(0, 0, 0); for (const j of L) m.add(pv.fromBufferAttribute(a, j)); m.divideScalar(L.length); let b = 1e9; o.cc = V(0, 0, 0); for (const j of L) { const d = pv.fromBufferAttribute(a, j).distanceTo(m); if (d < b) { b = d; o.cc.copy(pv); } } }
  $('cut').disabled = !n; need();
}
function setScene(k) { const s = SC[k][1], on = new Set(s.on); for (const i of ids) O[i].on = on.has(i); $('scena').value = k; $('opa').value = s.op; $('exp').value = s.ex || 0; $('axis').value = s.cut ? s.cut[0] : ''; $('cut').value = s.cut ? -s.cut[1] * (s.cut[2] > 0 ? 1 : -1) : 0; keep = 1;
  if (s.cut) { const [a, v, d] = s.cut; $('cut').value = d > 0 ? -v : v; keep = d; if (a === 'q') { keep = d; $('cut').value = v; } else if (a !== 'x') keep = -d; } labs = new Set(s.lab); scelto = false; if (!userN) setNames(!s.real); if (!spdUser) $('spd').value = s.real ? 1 : 10; WU.uGlow.value = s.real ? 0 : 1; $('onda').setAttribute('aria-pressed', !s.real); pickId(s.sel, true); checks(); fly(s.v[0], s.v[1], s.z, s.at || [0, 4, -4]); look(); }
$('scena').innerHTML = SC.map((s, i) => `<option value="${i}">${s[0]}</option>`).join(''); $('scena').onchange = e => setScene(+e.target.value);
for (const i of ['exp', 'opa', 'cut']) $(i).oninput = look; $('axis').onchange = () => { keep = 1; $('cut').value = 0; look(); };
function setNames(v) { names = v; $('names').setAttribute('aria-pressed', v); need(); }
$('names').onclick = () => { userN = true; setNames(!names); };
$('reg').onclick = e => { const v = $('ctl').hidden; $('ctl').hidden = !v; e.currentTarget.setAttribute('aria-pressed', v); size(); };
$('full').onclick = e => { const v = $('app').classList.toggle('full'); e.currentTarget.setAttribute('aria-pressed', v); e.currentTarget.textContent = v ? 'Riduci' : 'Intero'; };
// nome al passaggio del puntatore
let tipT = 0; $('cv').addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; if (e.buttons) { $('tip').hidden = true; return; } clearTimeout(tipT); const x = e.offsetX, y = e.offsetY, q = { clientX: e.clientX, clientY: e.clientY }; tipT = setTimeout(() => { const i = at3(q); $('tip').hidden = !i; if (i) { $('tip').textContent = S[i].n; $('tip').style.transform = `translate(${Math.min(x + 14, cv.clientWidth - $('tip').offsetWidth - 8)}px,${y + 16}px)`; } }, 70); }); $('cv').addEventListener('pointerleave', () => { clearTimeout(tipT); $('tip').hidden = true; });

// ---- elenco
const hex = c => '#' + c.toString(16).padStart(6, '0');
function list() { const q = $('q').value.trim().toLowerCase(), nq = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''), open = new Set([...document.querySelectorAll('#list details[open]')].map(d => d.dataset.g)); const first = !$('list').children.length;
  $('list').innerHTML = CUORE.gruppi.map(([g, n]) => { const L = G(g).filter(i => !q || nq(S[i].n + ' ' + S[i].d + ' ' + (S[i].e || '')).includes(nq(q))).sort((a, b) => !!nq(S[b].n).includes(nq(q)) - !!nq(S[a].n).includes(nq(q))); return L.length ? `<details data-g="${g}" ${q || open.has(g) || first && (g === 'cond' || g === 'ep') ? 'open' : ''}><summary><input class="sw" type="checkbox" data-all="${g}" aria-label="Mostra tutto: ${n}"><span>${n}</span></summary>${L.map(i => `<div class="it" data-i="${i}"><input class="sw" type="checkbox" data-t="${i}" style="--c:${hex(O[i].col)}" aria-label="Mostra ${S[i].n}"><button>${S[i].n}</button></div>`).join('')}</details>` : ''; }).join('') || '<p style="padding:12px">Nessuna struttura trovata. Prova con un termine più breve.</p>'; checks(); }
function checks() { document.querySelectorAll('[data-t]').forEach(e => { e.checked = O[e.dataset.t].on; }); document.querySelectorAll('[data-all]').forEach(e => { const L = G(e.dataset.all), n = L.filter(i => O[i].on).length; e.checked = n === L.length; e.indeterminate = n > 0 && n < L.length; }); document.querySelectorAll('.it').forEach(e => e.classList.toggle('on', e.dataset.i === sel)); }
$('q').oninput = list;
$('list').addEventListener('change', e => { const d = e.target.dataset; if (d.t) O[d.t].on = e.target.checked; if (d.all) G(d.all).forEach(i => { O[i].on = e.target.checked; }); checks(); look(); });
$('list').addEventListener('click', e => { const b = e.target.closest('.it>button'); if (b) { const i = b.parentNode.dataset.i; O[i].on = true; pickId(i); look(); } });

// ---- scheda
function pickId(i, quiet) { sel = i; const s = S[i], P = (h, t) => t ? `<h3>${h}</h3><p>${t}</p>` : '';
  $('right').innerHTML = `<h2>${s.n}</h2><p class="sub">${CUORE.gruppi.find(g => g[0] === s.g)[1]}${s.x ? ' · posizione schematica' : ''}</p><div class="act"><button id="iso">Isola</button><button id="cen">Centra</button><button id="hid">Nascondi</button></div>` + P('Anatomia', s.d) + P('Elettrofisiologia', s.e) + P('In mappa CARTO', s.c) + (s.m ? '<h3>Misure</h3><dl>' + s.m.map(m => `<dt>${m[0]}</dt><dd>${m[1]}</dd>`).join('') + '</dl>' : '') + (s.w ? `<div class="w"><h3>Attenzione</h3><p>${s.w}</p></div>` : '') +
    `<h3>Fonti</h3>` + (s.s ? '<ul>' + s.s.map(k => `<li><a href="https://doi.org/${CUORE.fonti[k][1]}" target="_blank" rel="noopener">${CUORE.fonti[k][0]}</a></li>`).join('') + '</ul>' : '<p class="sub">Anatomia di base, senza fonte specifica.</p>') +
    `<h3>Limiti</h3><p class="sub">Strumento di studio: non è un dispositivo medico e non sostituisce IFU, protocolli o giudizio del medico. Le fonti citate non coprono ogni frase: le note su CARTO e i valori di uso comune vanno verificati sulla documentazione ufficiale. Colori, texture, grasso epicardico, calibri e rami minori delle coronarie, contrazione e movimento delle valvole sono ricostruiti al computer, non ripresi da un paziente. Il battito è una simulazione su un singolo cuore; la mappa LAT usa scale separate per atri e ventricoli. Geometria: HuBMAP/HRA, Visible Human Male (<a href="https://humanatlas.io/3d-reference-library" target="_blank" rel="noopener">CC BY 4.0</a>), semplificata; conduzione, reperi e nervi aggiunti.</p>`;
  $('right').scrollTop = 0; $('iso').onclick = () => { const L = ids.filter(j => j === i || S[i].h === j); const only = ids.every(j => O[j].on === L.includes(j)); for (const j of ids) O[j].on = L.includes(j); if (only) setScene(+$('scena').value); else { checks(); look(); } };
  $('cen').onclick = () => fly(th / D2, ph / D2, Math.min(dist, 200), O[i].c.clone().addScaledVector(O[i].ex, +$('exp').value / 100 * 62).toArray()); $('hid').onclick = () => { O[i].on = false; checks(); look(); };
  checks(); if (!quiet) { scelto = true; look(); panel('r'); } }
function panel(p) { $('app').classList.remove('p-l', 'p-r'); $('app').classList.add('p-' + p); document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.p === p)); }
document.querySelectorAll('#tabs button').forEach(b => { b.onclick = () => panel(b.dataset.p); });

// ---- etichette
const pool = {};
const lc = document.createElement('canvas'), lx = lc.getContext('2d'); lc.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'; $('lab').append(lc);
function labels() { const W = cv.clientWidth, H = cv.clientHeight, ex = +$('exp').value / 100 * 62, small = W < 560, r = Math.min(devicePixelRatio, 2);
  if (lc.width !== W * r || lc.height !== H * r) { lc.width = W * r; lc.height = H * r; } lx.setTransform(r, 0, 0, r, 0, 0); lx.clearRect(0, 0, W, H);
  let L = names ? [...new Set([sel, ...labs])].filter(i => i && O[i].on && O[i].cc !== 0) : scelto && O[sel].on ? [sel] : []; $('lab').style.opacity = pt.size ? .2 : 1; if (small) L = L.slice(0, 4);
  for (const i in pool) if (!L.includes(i)) { pool[i].remove(); delete pool[i]; }
  const topY = small ? 108 : 90, bot = H - ($('ctl').hidden ? 34 : $('ctl').offsetHeight + 42), rl = small ? 6 : $('proj').offsetWidth + 20, col = { l: [], r: [] };
  for (const i of L) { X.beatJS(pv.copy(O[i].cc || O[i].c)).addScaledVector(O[i].ex, ex).project(cam); const e = pool[i] || (pool[i] = Object.assign(document.createElement('b'), { textContent: S[i].n.replace(/ \((RCC|LCC|NCC|RVOT|VS|VD)\)/, ' $1').replace('Nodo atrioventricolare compatto', 'Nodo AV').replace(/Osti delle vene polmonari/, 'Vene polmonari') })); if (!e.parentNode) $('lab').append(e); e.className = i === sel ? 's' : ''; const x = (pv.x + 1) / 2 * W, y = (1 - pv.y) / 2 * H; col[x < W / 2 ? 'l' : 'r'].push({ i, e, x, y, w: e.offsetWidth || 100 }); }
  for (const k in col) { const C = col[k].sort((a, b) => a.y - b.y); let y = topY - 22; C.forEach(o => { y = o.ly = Math.max(y + 22, Math.min(bot, o.y - 12)); }); let m = bot + 22; for (let n = C.length - 1; n >= 0; n--) m = C[n].ly = Math.min(m - 22, C[n].ly);
    for (const o of C) { const under = k === 'r' && o.ly > (small ? 0 : 238) ? 10 : rl, lxp = k === 'l' ? 10 : W - o.w - under; o.e.style.transform = `translate(${lxp | 0}px,${o.ly | 0}px)`; const ax = k === 'l' ? lxp + o.w : lxp, ay = o.ly + 10; for (const [c, w] of [[o.i === sel ? '#ffffffa0' : '#ffffff4d', .8]]) { lx.strokeStyle = c; lx.lineWidth = w; lx.beginPath(); lx.moveTo(ax, ay); lx.lineTo(o.x, o.y); lx.stroke(); } lx.fillStyle = o.i === sel ? '#fff' : '#ffffffb0'; lx.beginPath(); lx.arc(o.x, o.y, o.i === sel ? 2.8 : 1.8, 0, 7); lx.fill(); } } }

// ---- battito, ECG ed elettrogrammi (didattici, tempi presi dal modello)
const RR = 800, PH = [[0, 'Impulso dal nodo del seno'], [8, 'Onda P: attivazione dell\'atrio destro'], [T.A, 'Atrio sinistro via Bachmann; ingresso nel nodo AV'], [T.atri, 'Ritardo nel nodo AV (intervallo AH)'], [T.H - 6, 'Fascio di His e branche (intervallo HV)'], [T.V, 'QRS: setto, poi pareti dei ventricoli'], [T.fine, 'Tratto ST: ventricoli depolarizzati'], [330, 'Onda T: ripolarizzazione'], [500, 'Diastole elettrica']];
const g = (t, c, w, a) => a * Math.exp(-(((t - c) / w) ** 2)), sp = (t, c, a, w = 4) => { const x = (t - c) / w; return Math.abs(x) > 5 ? 0 : a * Math.sin(x * 1.6) * Math.exp(-x * x / 2.2); };
const TR = [['II', '#fff', t => g(t, T.atri * .5, 27, .16) + g(t, T.V + 7, 5, -.1) + g(t, T.V + 27, 9, 1) + g(t, T.V + 46, 6, -.2) + g(t, 400, 46, .26), 1.2], ['HRA', '#ffe14a', t => sp(t, T.HRA, 1) + sp(t, T.V + 30, .12, 9)], ['His', '#ff9a6a', t => sp(t, T.A, .75) + sp(t, T.H, .4, 2.6) + sp(t, T.V + 12, 1, 6)], ['CS p', '#9be05a', t => sp(t, T.CS[0], .9) + sp(t, T.V + 30, .5, 6)], ['CS d', '#9be05a', t => sp(t, T.CS[3], .9) + sp(t, T.V + 38, .55, 6)], ['RVa', '#5fd4f0', t => sp(t, T.RVA, 1, 5)]];
let tm = 0, run = false, last = 0; const ec = $('ecg'), cx = ec.getContext('2d'), X0 = 46; const TW = 520; // finestra mostrata in ms
function ecg() { const r = Math.min(devicePixelRatio, 2), W = ec.clientWidth, H = ec.clientHeight; if (ec.width !== W * r || ec.height !== H * r) { ec.width = W * r; ec.height = H * r; } cx.setTransform(r, 0, 0, r, 0, 0); cx.clearRect(0, 0, W, H); const x = t => X0 + t / TW * (W - X0 - 6), top = 17, tr = H < 100 ? TR.filter((_, i) => i !== 1 && i !== 4) : TR, u = (H - top) / (tr.length + .7);
  cx.font = '13px "Atkinson Hyperlegible",system-ui,sans-serif'; cx.textBaseline = 'middle';
  [[T.A, T.H, 'AH ' + Math.round(T.H - T.A)], [T.H, T.V, 'HV ' + Math.round(T.V - T.H)]].forEach(([a, b, n], i) => { cx.fillStyle = i ? '#b3202a55' : '#ffffff1c'; cx.fillRect(x(a), 0, x(b) - x(a), H); cx.fillStyle = '#fff'; if (x(b) - x(a) > cx.measureText(n).width) cx.fillText(n, x(a) + 3, 9); else cx.fillText(n, x(b) + 3, 9); });
  let y = top; tr.forEach(([n, c, f, k = 1], i) => { const h = u * (i ? 1 : 1.7), m = y + h * (i ? .5 : .78); cx.fillStyle = c; cx.fillText(n, 2, m); cx.strokeStyle = c; cx.lineWidth = 1.4; cx.beginPath(); for (let p = X0; p < W - 4; p += .7) { const v = m - f((p - X0) / (W - X0 - 6) * TW) * h * (i ? .62 : .72); p === X0 ? cx.moveTo(p, v) : cx.lineTo(p, v); } cx.stroke(); y += h; });
  if (tm < TW) { cx.fillStyle = '#ffb400'; cx.fillRect(x(tm) - 1, 0, 2, H); } }
function beat() { uT.value = tm; let p = PH[0][1]; for (const [t, n] of PH) if (tm >= t) p = n; valves(X.cycle(tm, T.V)); const f = +$('spd').value; const q = run && f < 4 ? 'Battito simulato, 75/min' + (f === 1 ? ', tempo reale' : ', a metà velocità') : Math.round(tm) + ' ms · ' + p; if ($('phase').textContent !== q) $('phase').textContent = q; need(); }
function setRun(v) { run = v; uRun.value = 1; uAll.value = 0; $('play').textContent = v ? 'Pausa' : 'Avvia battito'; $('play').setAttribute('aria-pressed', v); last = 0; look(); }
$('play').onclick = () => setRun(!run); $('spd').onchange = () => { spdUser = true; };
$('onda').onclick = e => { const v = WU.uGlow.value ? 0 : 1; WU.uGlow.value = v; e.currentTarget.setAttribute('aria-pressed', !!v); need(); };
$('real').onclick = e => { const v = WU.uReal.value ? 0 : 1; WU.uReal.value = v; e.currentTarget.setAttribute('aria-pressed', !!v); need(); }; $('lat').onclick = e => { const v = uLat.value ? 0 : 1; uLat.value = v; e.currentTarget.setAttribute('aria-pressed', v === 1); if (v) { uAll.value = run ? 0 : 1; if (+$('opa').value < 60) $('opa').value = 100; if (!cam_.some(i => O[i].on)) for (const i of cam_) O[i].on = true; checks(); } look(); };
const scrub = e => { if (e.type === 'pointermove' && !e.buttons) return; const b = ec.getBoundingClientRect(); setRun(false); tm = Math.max(0, Math.min(TW, (e.clientX - b.left - X0) / (b.width - X0 - 6) * TW)); beat(); }; ec.addEventListener('pointerdown', e => { ec.setPointerCapture(e.pointerId); scrub(e); }); ec.addEventListener('pointermove', scrub);
addEventListener('keydown', e => { if (/INPUT|SELECT|BUTTON|TEXTAREA|SUMMARY/.test(e.target.tagName)) return; const k = { ArrowLeft: () => { th -= .1; }, ArrowRight: () => { th += .1; }, ArrowUp: () => { ph = Math.min(1.55, ph + .1); }, ArrowDown: () => { ph = Math.max(-1.55, ph - .1); }, '+': () => { dist = Math.max(60, dist * .9); }, '-': () => { dist = Math.min(900, dist * 1.1); }, ' ': () => $('play').click() }[e.key]; if (k) { e.preventDefault(); k(); need(); } });
const size = () => { const w = $('view').clientWidth, h = $('view').clientHeight; if (!w || !h) return; R.setPixelRatio(pr); R.setSize(w, h, false); X.size(Math.round(w * pr), Math.round(h * pr)); cam.aspect = w / h; const lo = $('ctl').hidden ? 6 : $('ctl').offsetHeight + 10, up = 48, f = h / Math.max(120, h - lo - up); cam.setViewOffset(w, h, 0, (lo - up) / 2, w, h); cam.zoom = 1 / Math.min(1.5, f * .9); cam.updateProjectionMatrix(); need(); }; const ro = new ResizeObserver(size); ro.observe($('view')); ro.observe($('time'));
let slow = 16, ln = 0, nf = 0;
function loop(n) { requestAnimationFrame(loop); if (run) { if (last) tm += Math.min(60, n - last) / +$('spd').value; last = n; if (tm > RR) tm = 0; beat(); }
  if (go) { go.t = Math.min(1, go.t + .035); const k = go.t < .5 ? 2 * go.t ** 2 : 1 - (2 - 2 * go.t) ** 2 / 2; th = go.a0 + (go.a1 - go.a0) * k; ph = go.b0 + (go.b1 - go.b0) * k; dist = go.z0 + (go.z1 - go.z0) * k; tgt.lerpVectors(go.c0, go.c1, k); if (go.t >= 1) go = null; dirty = true; }
  if (dirty) { dirty = false; place(); X.render(scene, cam); labels(); ecg(); }
  slow = run && n - ln < 400 ? slow * .95 + (n - ln) * .05 : 16; ln = n; if (slow > 42 && ++nf > 40 && pr > .7) { pr = Math.max(.7, pr * .75); nf = 0; slow = 16; size(); } }
list(); size(); setScene(0); setRun(!reduce); if (reduce) tm = T.A; beat(); $('wait').hidden = true; window.__atlante = { setScene, set t(v) { setRun(false); tm = v; beat(); }, O, X, look, fly }; requestAnimationFrame(loop);
document.fonts?.ready.then(need);
})();
