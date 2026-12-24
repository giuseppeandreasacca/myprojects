// Vista dall'interno: apre a libro la camera che contiene l'origine. Il piano di taglio è parallelo alla parete dell'origine;
// la metà opposta (il coperchio) ruota attorno a una cerniera, così si vedono le due facce interne insieme.
window.INTERNO = ({ T3, O, scene, X, cam, need }) => {
  const V = a => new T3.Vector3(...a), g = new T3.Group(), pl = new T3.Plane(), uPl = { value: new T3.Vector4() }, ray = new T3.Raycaster(), I = { on: null, n: [0, 0, 1], d: 0 }; g.visible = false; scene.add(g);
  let apre = 1, da = 1, a1 = 1, t = 1;
  function togli() { if (!I.on) return; I.on = null; g.visible = false; for (const m of [...g.children]) { g.remove(m); m.material.dispose(); } need(); }
  function apri(s, stretto) { togli(); const p = V(s.p), n = V(s.n3).normalize(); let q = s.t;
    if (!q) { ray.set(p.clone().addScaledVector(n, 5), n); const h = ray.intersectObjects(s.k.map(k => O[k].mesh[0])).find(h => h.distance > 3); q = Math.max(7, Math.min(20, ((h?.distance ?? 25) + 5) * .5)); }
    const su = Math.abs(n.y) > .93 ? V([0, 0, -Math.sign(n.y)]) : V([0, 1, 0]), dx = su.clone().cross(n).normalize(), al = n.clone().cross(dx), O_ = p.clone().addScaledVector(n, q), v = V([0, 0, 0]);
    // lato della cerniera: quello con meno tessuto tra origine e bordo, così le due facce restano vicine
    const lato = stretto ? [al, al.clone().negate()] : [dx, dx.clone().negate()], est = lato.map(l => { let m = -1e9; for (const k of s.k) { const a = O[k].mesh[0].geometry.attributes.position; for (let i = 0; i < a.count; i += 3) { v.fromBufferAttribute(a, i).sub(O_); if (v.dot(n) > -2) m = Math.max(m, v.dot(l)); } } return m; }), j = est[0] <= est[1] ? 0 : 1, l = lato[j], e = est[j] + 2;
    Object.assign(I, { on: s, n: n.toArray(), d: O_.dot(n), H: O_.clone().addScaledVector(l, e), as: n.clone().cross(l), pl0: new T3.Plane(n.clone(), -O_.dot(n)) });
    for (const k of s.k) for (const m of O[k].mesh) { const R = X.RIC.get(m.material); if (!R) continue; const c = m.material.clone(); X.tissue(c, R[0], { ...R[1], u: { ...R[1].u, uPl } }); c.clippingPlanes = [pl]; c.userData.cut = true; const e2 = new T3.Mesh(m.geometry, c); e2.userData = { id: k, lay: m.userData.lay, di: m }; g.add(e2); }
    const c = O_.clone().addScaledVector(l, e), z = Math.max(140, Math.min(430, (2 * e + 64) * (stretto ? 2.3 : 2.05))); g.visible = true; apre = 0; posa(); vai(1); return { th: Math.atan2(n.x, n.z) * 180 / Math.PI, ph: Math.max(-88, Math.min(88, Math.asin(n.y) * 180 / Math.PI)), at: c.toArray(), z }; }
  function posa() { if (!I.on) return; const a = apre * Math.PI * .96, q = new T3.Quaternion().setFromAxisAngle(I.as, a); g.quaternion.copy(q); g.position.copy(I.H).sub(I.H.clone().applyQuaternion(q)); g.updateMatrixWorld(true); pl.copy(I.pl0).applyMatrix4(g.matrixWorld); uPl.value.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); need(); }
  function vai(v, subito) { da = apre; a1 = v; t = subito ? 1 : 0; if (subito) { apre = v; posa(); } }
  function passo(dt) { if (t >= 1 || !I.on) return false; t = Math.min(1, t + dt / 1100); const k = t * t * (3 - 2 * t); apre = da + (a1 - da) * k; posa(); return true; }
  function agg() { for (const m of g.children) { const o = m.userData.di; m.visible = o.visible; m.material.side = o.material.side; } }
  return Object.defineProperty(Object.assign(I, { apri, togli, vai, moto: () => !!I.on && t < 1, passo, agg }), 'apre', { get: () => apre, set: v => vai(v, true) });
};
