// Sezione: mostra solo la metà della camera che contiene l'origine, vista dalla cavità.
// Il piano di taglio è parallelo alla parete dell'origine; il resto è tolto dal piano di taglio generale (app.js).
window.INTERNO = ({ T3, O, scene, X, cam, need }) => {
  const V = a => new T3.Vector3(...a), ray = new T3.Raycaster(), I = { on: null, n: [0, 0, 1], d: 0 };
  function togli() { if (I.on) { I.on = null; need(); } }
  function apri(s, stretto) { togli(); const p = V(s.p), n = V(s.n3).normalize(); let q = s.t;
    if (!q) { ray.set(p.clone().addScaledVector(n, 5), n); const h = ray.intersectObjects(s.k.map(k => O[k].mesh[0])).find(h => h.distance > 3); q = Math.max(7, Math.min(20, ((h?.distance ?? 25) + 5) * .5)); }
    const su = Math.abs(n.y) > .93 ? V([0, 0, -Math.sign(n.y)]) : V([0, 1, 0]), dx = su.clone().cross(n).normalize(), al = n.clone().cross(dx), O_ = p.clone().addScaledVector(n, q), v = V([0, 0, 0]);
    Object.assign(I, { on: s, n: n.toArray(), d: O_.dot(n) });
    // inquadratura: ingombro della metà rimasta, visto lungo la normale
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const k of s.k) { const a = O[k].mesh[0].geometry.attributes.position; for (let i = 0; i < a.count; i += 3) { v.fromBufferAttribute(a, i).sub(O_); if (v.dot(n) > 0) continue; const x = v.dot(dx), y = v.dot(al); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
    // il centro sta a metà tra l'origine e il centro della sezione: l'origine resta sempre ben visibile
    const c = O_.clone().addScaledVector(dx, (x0 + x1) / 4).addScaledVector(al, (y0 + y1) / 4), z = Math.max(130, Math.min(400, Math.max((x1 - x0) * (stretto ? 2.6 : 1.7), (y1 - y0) * (stretto ? 3 : 2.3)) + 40)); need();
    return { th: Math.atan2(n.x, n.z) * 180 / Math.PI, ph: Math.max(-88, Math.min(88, Math.asin(n.y) * 180 / Math.PI)), at: c.toArray(), z }; }
  return Object.assign(I, { apri, togli });
};
