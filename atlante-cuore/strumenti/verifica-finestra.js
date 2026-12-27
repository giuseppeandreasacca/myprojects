// Controlli del calcolatore della finestra: node strumenti/verifica-finestra.js
const f = require('../finestra.js'); let n = 0, ko = 0; const t = (nome, ok) => { n++; if (!ok) { ko++; console.log('NO', nome); } };
const eq = (o, da, a) => { const w = f(o); t(JSON.stringify(o) + ' -> ' + w.da + ' ' + w.a, w.da === da && w.a === a); };
eq({ cl: 250, p: 110, b: 40 }, -110, 127); eq({ cl: 250, p: 110, b: -20 }, -50, 187); eq({ cl: 250, p: 100, b: 135, cop: 1 }, -210, 40); eq({ cl: 300, p: 100, b: 0, cop: 1 }, -100, 200); eq({ cl: 250, p: 110, b: 40, m: 'fp' }, -180, 60);
for (let cl = 180; cl <= 500; cl += 40) for (let p = 40; p < cl - 40; p += 30) for (let b = -cl + 10; b < cl; b += 17) for (const cop of [.95, 1]) {
  const w = f({ cl, p, b, cop }), md = -b - (cl - p) / 2, r = ((w.da - md) % cl + cl) % cl; // il bordo sinistro coincide con una metà diastole
  t('metà diastole ' + [cl, p, b], Math.min(r, cl - r) <= .5); t('durata ' + [cl, p, b], w.dur === Math.floor(cl * cop + 1e-6)); t('referenza ' + [cl, p, b], w.da <= 0 && (w.fuori ? cop < 1 : w.a >= 0));
  if (cop === 1) { const c = ((w.da + w.a) / 2 - (-b + p / 2)) % cl; t('P al centro ' + [cl, p, b], Math.min(Math.abs(c), cl - Math.abs(c)) <= 1); }
  const q = f({ cl, p, b, m: 'fp' }), z = ((q.da - (-b + p)) % cl + cl) % cl; t('fine P ' + [cl, p, b], Math.min(z, cl - z) <= .5 && q.dur === cl - 10);
}
console.log(`${n - ko} ok su ${n}`); process.exit(ko ? 1 : 0);
