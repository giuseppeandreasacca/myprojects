// Controllo delle 12 derivazioni simulate contro i criteri pubblicati (fonti in contenuti.js). Uso: node verifica-ecg.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: 420, height: 300 }, reducedMotion: 'reduce' });
  p.on('pageerror', e => console.log('ERRORE', e.message));
  await p.goto('file://' + require('path').resolve(__dirname, '../index.html')); await p.waitForFunction(() => window.__atlante, null, { timeout: 80000 });
  const r = await p.evaluate(() => {
    const EP = __atlante.EP, L = EP.LEAD, AR = CUORE.aritmie, out = [], ko = (n, c, d) => out.push([c ? 'ok' : 'NO', n, d]);
    const onda = (q, l, n = 260) => Array.from({ length: n }, (_, t) => q.reduce((a, [c, w, x, y, z, v]) => a + (L[l][0] * x + L[l][1] * y + L[l][2] * z + (v?.[l] || 0)) * Math.exp(-(((t - 30 - c) / w) ** 2)), 0));
    const mis = q => { const o = {}; for (const l in L) { const B = onda(q, l), R = Math.max(0, ...B), S = -Math.min(0, ...B), iR = B.indexOf(Math.max(...B)), iS = B.indexOf(Math.min(...B)), pre = -Math.min(0, ...B.slice(0, iR)), r1 = Math.max(0, ...B.slice(0, iS)), r2 = Math.max(0, ...B.slice(iS)); o[l] = { R, S, q: pre, r1, r2, n: R - S, a: B.reduce((x, y) => x + y, 0) }; } o.asse = Math.round(Math.atan2(o.aVF.n / .87 * .87, o.I.n) * 180 / Math.PI); o.tr = ['V1', 'V2', 'V3', 'V4', 'V5', 'V6'].findIndex(l => o[l].R >= o[l].S) + 1 || 7; return o; };
    const Q = Object.fromEntries(Object.entries(EP.QRS).map(([k, v]) => [k, { d: v.d, ...mis(v.q) }])), P = Object.fromEntries(Object.entries(EP.PW).map(([k, v]) => [k, mis(v)]));
    const s = (o, piu, meno) => piu.every(l => o[l].n > 0) && meno.every(l => o[l].n < 0), f = o => ['I', 'II', 'III', 'aVR', 'aVL', 'aVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6'].map(l => l + ' ' + o[l].R.toFixed(2) + '/' + o[l].S.toFixed(2)).join('  ') + `  asse ${o.asse} tr V${o.tr}`;
    const T = (k, n, c) => ko(k + ': ' + n, c, f(Q[k] || P[k]));
    T('N', 'asse −30..90, aVR neg, transizione V3–V4, q in V6, <110', Q.N.asse > -30 && Q.N.asse < 90 && Q.N.aVR.n < 0 && [3, 4].includes(Q.N.tr) && Q.N.V6.q > .02 && Q.N.d < 110);
    T('RB', 'rsR\' V1, S in I e V6, ≥120', Q.RB.d >= 120 && Q.RB.V1.r2 > Q.RB.V1.r1 && Q.RB.I.S > .15 && Q.RB.V6.S > .15);
    T('LB', 'V1 neg, I/V6 pos senza q, ≥120', Q.LB.d >= 120 && s(Q.LB, ['I', 'V6'], ['V1', 'V2']) && Q.LB.V6.q < .03 && Q.LB.I.q < .03);
    T('LAF', 'asse −45..−90, q in aVL, rS inferiori, <120', Q.LAF.asse <= -45 && Q.LAF.asse >= -90 && Q.LAF.aVL.q > .03 && ['II', 'III', 'aVF'].every(l => Q.LAF[l].S > Q.LAF[l].R && Q.LAF[l].r1 > .03) && Q.LAF.d < 120);
    T('RVOT', 'inferiori +, aVR/aVL −, V1 rS/QS, transizione V3–V4', s(Q.RVOT, ['II', 'III', 'aVF', 'I'], ['aVR', 'aVL', 'V1', 'V2']) && [3, 4].includes(Q.RVOT.tr) && Q.RVOT.II.R > 1.2);
    const zh = { RVOT: { I: [1.6, 0], II: [17, 0], III: [15.9, 0], aVR: [0, 9.1], aVL: [0, 7.4], aVF: [16.1, 0], V1: [1.2, 11.8], V2: [3.3, 19], V3: [6.8, 7.8], V4: [10.2, 0], V5: [14, 0], V6: [14.5, 0] }, CUSP: { I: [2.5, 0], II: [20.05, 0], III: [17.45, 0], aVR: [0, 11], aVL: [0, 8], aVF: [19.3, 0], V1: [1.8, 8.1], V2: [6.95, 14], V3: [12.55, 2.75], V4: [18.5, 0], V5: [20.4, 0], V6: [16.85, 0] } };
    for (const k in zh) { let m = 0, w = ''; for (const l in zh[k]) { const d = Math.max(Math.abs(Q[k][l].R / .085 - zh[k][l][0]), Math.abs(Q[k][l].S / .085 - zh[k][l][1])); if (d > m) { m = d; w = l; } } ko(k + ': scarto massimo dalle mediane pubblicate < 4 mm', m < 4, m.toFixed(1) + ' in ' + w); }
    const ix = k => (Q[k].V2.R + Q[k].V3.R + Q[k].V4.R - Q[k].V1.S) / .085; ko('indice R−S: efflusso ≤20,9, cuspide >20,9', ix('RVOT') <= 20.9 && ix('CUSP') > 20.9, ix('RVOT').toFixed(1) + ' / ' + ix('CUSP').toFixed(1));
    T('CUSP', 'inferiori +, transizione ≤V3', s(Q.CUSP, ['II', 'III', 'aVF'], ['aVR', 'aVL', 'V1']) && Q.CUSP.tr <= 3);
    T('SUM', 'inferiori +, aVR/aVL −, transizione ≤V3', s(Q.SUM, ['II', 'III', 'aVF'], ['aVR', 'aVL']) && Q.SUM.tr <= 3);
    T('FAS', 'V1 +, asse superiore, aVR +, V6 R/S ≤1, ≤140', Q.FAS.V1.n > 0 && s(Q.FAS, ['aVR'], ['II', 'III', 'aVF']) && Q.FAS.V6.R <= Q.FAS.V6.S && Q.FAS.d <= 140);
    T('FASA', 'V1 +, I −, inferiori +, ≤140', s(Q.FASA, ['V1', 'II', 'III', 'aVF'], ['I', 'aVL']) && Q.FASA.d <= 140);
    T('EPI', 'q in I, nessuna q inferiori, >140', Q.EPI.I.S > Q.EPI.I.R && ['II', 'III', 'aVF'].every(l => Q.EPI[l].q < .03) && Q.EPI.d > 140);
    T('LAP', 'V1 +, inferiori +, I/aVL −', s(Q.LAP, ['V1', 'II', 'III', 'aVF'], ['aVL']) && Q.LAP.I.n < .15);
    const delta = (k, l) => { const [c, w, x, y, z, v] = EP.QRS[k].q[0]; return L[l][0] * x + L[l][1] * y + L[l][2] * z + (v?.[l] || 0); };
    ko('WPW lat. sin.: delta + in V1 e inferiori, ≤0 in aVL', delta('WPW', 'V1') > 0 && delta('WPW', 'III') > 0 && delta('WPW', 'aVL') <= 0, ['I', 'II', 'III', 'aVL', 'V1'].map(l => l + ' ' + delta('WPW', l).toFixed(2)).join(' '));
    ko('WPS: delta − in ≥2 inferiori, + in I/aVL, V1 R<S, V2 R>S', ['II', 'III', 'aVF'].filter(l => delta('WPS', l) < 0).length >= 2 && delta('WPS', 'I') > 0 && delta('WPS', 'aVL') > 0 && Q.WPS.V1.R < Q.WPS.V1.S && Q.WPS.V2.R > Q.WPS.V2.S, f(Q.WPS));
    T('MAH', 'asse 0..−75, R in I, rS V1, transizione >V4, ≤150', Q.MAH.asse <= 0 && Q.MAH.asse >= -75 && Q.MAH.I.R > .4 && Q.MAH.V1.r1 > .03 && Q.MAH.V1.S > Q.MAH.V1.R && Q.MAH.tr > 4 && Q.MAH.d <= 150);
    const B = k => Object.fromEntries(['V1', 'V2', 'V3', 'I', 'V6'].map(l => [l, onda(EP.QRS[k].q, l)])), b1 = B('BRU'), b2 = B('BR2'), J = b => b.V2[30 + 108];
    ko('Brugada 1: J ≥2 mm in V2, discendente, T −, nessuna S larga in I/V6', J(b1) >= .17 && b1.V2[138] > b1.V2[178] && b1.V2[178] > b1.V2[208] && EP.QRS.BRU.tl.V2 < -.3 && -Math.min(...b1.I.slice(110)) < .05 && -Math.min(...b1.V6.slice(110)) < .05, 'J ' + (J(b1) / .085).toFixed(1) + ' mm');
    ko('Brugada 2: r\' ≥2 mm, ST a sella ≥0,5 mm, T +', Math.max(...b2.V2.slice(105, 135)) >= .17 && b2.V2[30 + 145] > .04, 'r\' ' + (Math.max(...b2.V2.slice(105, 135)) / .085).toFixed(1) + ' ST ' + (b2.V2[175] / .085).toFixed(1));
    // vie accessorie e TV: ogni QRS schematico deve tornare alla propria zona con le regole pubblicate
    for (const k in CUORE.origini) { const o = CUORE.origini[k]; if (o.g !== 'VA' && o.g !== 'TV') continue; const q = EP.QRS[EP.sede(k, o)], X = CUORE.vie, W = {}, R = {}, S = {}; for (const l of X.L12) { W[l] = onda(q.q, l, q.d + 30).slice(30).filter((_, i) => i % 2 === 0).map(v => v * 12); R[l] = Math.max(0, ...W[l]); S[l] = Math.max(0, ...W[l].map(v => -v)); } const r = o.g === 'VA' ? X.wpw(W, R, S).k : X.tv(R, S).P.map(i => 'T' + i).join(); ko(o.n + ': zona dalle regole', r === k, r); }
    // onde P
    for (const [k, n, piu, meno] of [['CT', 'cresta: I II + aVR −', ['I', 'II'], ['aVR']], ['PV', 'vena polm. sup. sin.: V1–V6 + inferiori + aVL −', ['V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'II', 'III', 'aVF'], ['aVL', 'aVR']], ['CSOS', 'ostio CS: inferiori −, aVL aVR +', ['aVL', 'aVR'], ['II', 'III', 'aVF']], ['RET', 'retrograda: inferiori −, V1 +', ['V1', 'aVR'], ['II', 'III', 'aVF']], ['LL', 'via sin.: I aVL −, V1 +', ['V1'], ['I', 'aVL']], ['N', 'sinusale: I II + aVR −', ['I', 'II'], ['aVR']]]) P[k] ? T(k, 'P ' + n, s(P[k], piu, meno)) : ko('P ' + k + ' assente', 0, Object.keys(P).join());
    // flutter: segno nelle inferiori, V1 e V6 lungo il ciclo
    const seg = (id) => { const e = EP.crea(AR[id]); return [e, EP.segnali(e, AR[id])]; };
    out.push(['--', 'durata costruzione', Object.keys(AR).map(k => { const t = performance.now(); seg(k); return [Math.round(performance.now() - t), k]; }).sort((a, b) => b[0] - a[0]).slice(0, 3).join(' ')]);
    for (const k in AR) { const [e, S] = seg(k); for (const c in S) if (S[c].some(v => !isFinite(v))) ko(k + ' valori non finiti ' + c, 0, ''); }
    { const [e, S] = seg('AVN1'), v = e.V[2][0]; ko('AVNRT tipica: falsa r\' in V1 visibile', Math.max(...S.V1.slice(v + 70, v + 120)) > .06, Math.max(...S.V1.slice(v + 70, v + 120)).toFixed(3)); }
    { const [e] = seg('AVN1'), v = e.V[2][0], d = Math.min(...e.A.map(x => x[0] - v).filter(x => x > -100 && x < 200).map(Math.abs)); ko('AVNRT tipica: A e V simultanei (VA settale <70 ms)', d < 70, d); }
    for (const k of ['GIA', 'GIB']) { const [e] = seg(k), n = e.V.filter(v => !e.A.some(a => a[0] > v[0] - 300 && a[0] < v[0] + 70)).length; ko(k + ': V senza A', n === (k === 'GIA' ? 0 : 3), n); }
    { const [e] = seg('FAP'), rr = e.V.slice(1).map((v, i) => v[0] - e.V[i][0]); ko('FA preeccitata: RR minimo ≤250, irregolare', Math.min(...rr) <= 250 && Math.max(...rr) - Math.min(...rr) > 150, Math.min(...rr) + '–' + Math.max(...rr)); }
    // foglio di tutte le 12 derivazioni
    const K = Object.keys(AR), DO = ['I', 'II', 'III', 'aVR', 'aVL', 'aVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6'], cw = 300, chh = 330, nc = 6, cv = document.createElement('canvas'); cv.width = cw * nc; cv.height = chh * Math.ceil(K.length / nc); const x = cv.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height);
    K.forEach((k, n) => { const [e, S] = seg(k), X0 = n % nc * cw, Y0 = (n / nc | 0) * chh; x.fillStyle = '#c00'; x.font = 'bold 13px sans-serif'; x.fillText(k, X0 + 4, Y0 + 13); DO.forEach((l, i) => { const m = Y0 + 32 + i * 25; x.fillStyle = '#555'; x.font = '9px sans-serif'; x.fillText(l, X0 + 2, m); x.strokeStyle = '#000'; x.lineWidth = .9; x.beginPath(); for (let q = 0; q < 270; q++) { const t = q * 1200 / 270; x.lineTo(X0 + 24 + q, m - S[l][Math.floor(t) % e.dur] * 17); } x.stroke(); }); });
    return { out, img: cv.toDataURL() };
  });
  for (const [a, n, d] of r.out) console.log(a, n, a === 'ok' && !/mediane|indice|falsa|RR/.test(n) ? '' : '| ' + d);
  if (process.argv[2]) require('fs').writeFileSync(process.argv[2], Buffer.from(r.img.split(',')[1], 'base64')); await b.close(); process.exit(r.out.some(o => o[0] === 'NO') ? 1 : 0);
})();
