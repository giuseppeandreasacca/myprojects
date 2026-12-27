// Finestra di interesse per i rientri atriali. Tempi in ms; lo zero è la A sulla referenza.
// b = A sulla referenza meno inizio della P: positivo se la A viene dopo l'inizio della P.
(function () {
  function finestra({ cl, p, b, m = 'dp', cop = .95 }) {
    let da, a, sp = 0;
    if (m === 'dp') { // inizio a metà diastole (De Ponti 2007): (ciclo − P)/2 prima della P, riportato alla referenza
      const x = (cl - p) / 2 + b; da = x; while (da < 0) { da += cl; sp++; } while (da >= cl) { da -= cl; sp--; } da = Math.round(da); a = Math.floor(cl * cop + 1e-6) - da;
    } else { // inizio alla fine della P (2021), durata ciclo − 10 ms
      const x = cl - p + b; da = x; while (da < 0) { da += cl; sp++; } while (da >= cl) { da -= cl; sp--; } da = Math.round(da); a = cl - 10 - da;
    }
    return { da: -da, a, dur: a + da, sp, fuori: a < 0, min: Math.round(cl * .9) };
  }
  if (typeof module !== 'undefined') { module.exports = finestra; return; }
  const $ = i => document.getElementById(i), D = { cl: '', p: '', b: '', dopo: true, m: 'dp', cop: .95 };
  const sg = v => (v < 0 ? '−' : v > 0 ? '+' : '') + Math.abs(v), num = t => /^\s*\d+([.,]\d+)?\s*$/.test(t) ? parseFloat(t.replace(',', '.')) : NaN;
  const seg = (k, L) => `<div class="seg" role="radiogroup" aria-label="${k[1]}">${L.map(([v, t]) => `<button role="radio" data-k="${k[0]}" data-v="${v}" aria-checked="${String(D[k[0]]) === String(v)}">${t}</button>`).join('')}</div>`;
  const campo = (k, t, s) => `<label class="wr"><span>${t}<small>${s}</small></span><input class="nu" data-n="${k}" inputmode="decimal" autocomplete="off" value="${D[k]}" aria-describedby="wer"><i>ms</i></label>`;
  function disegna(cl, p, b, w) { // due cicli attorno alla referenza
    const t0 = Math.min(w.da, -cl * .5) - cl * .22, t1 = Math.max(w.a, cl * .5) + cl * .22, W = 320, X = t => (t - t0) / (t1 - t0) * W, f = v => v.toFixed(1); let P = '', A = '', e = `M0 44`;
    for (let k = -3; k <= 3; k++) { const s = X(-b + k * cl), q = X(-b + p + k * cl), h = q - s, r = X(k * cl); if (q > 0 && s < W) { e += `L${f(s)} 44C${f(s + h * .3)} 44 ${f(s + h * .3)} 24 ${f(s + h * .5)} 24S${f(q - h * .3)} 44 ${f(q)} 44`; if (s + h / 2 > 6 && s + h / 2 < W - 6) P += `<text x="${f(s + h / 2)}" y="18">P</text>`; } if (r > 0 && r < W) A += `M${f(r - 5)} 84l3 -4 3 -14 3 30 3 -15 3 3`; }
    const x0 = X(w.da), x1 = X(w.a), z = X(0);
    return `<svg class="wf" viewBox="0 0 ${W} 124" role="img" aria-label="Finestra da ${sg(w.da)} a ${sg(w.a)} ms attorno alla referenza"><rect x="${f(x0)}" y="4" width="${f(x1 - x0)}" height="98" rx="3"/><path class="e" d="${e}L${W} 44"/><path class="b" d="M0 84H${W}"/><path class="a" d="${A}"/><path class="z" d="M${f(z)} 58V104"/><path class="l" d="M${f(x0)} 4V104M${f(x1)} 4V104"/><g>${P}</g><g class="n"><text x="${f(Math.max(18, x0))}" y="119">${sg(w.da)}</text>${Math.min(z - x0, x1 - z) > 34 ? `<text x="${f(z)}" y="119">REF</text>` : ''}<text x="${f(Math.min(W - 18, x1))}" y="119">${sg(w.a)}</text></g></svg>`;
  }
  function calcola() {
    const v = { cl: num(D.cl), p: num(D.p), b: num(D.b) }, err = [], bad = {}; let att = false;
    for (const k of ['cl', 'p', 'b']) { if (!String(D[k]).trim()) att = true; else if (isNaN(v[k])) { bad[k] = 1; err.push('Scrivi solo numeri, senza segno.'); } }
    if (v.cl < 120 || v.cl > 800) { bad.cl = 1; err.push('Il ciclo deve stare tra 120 e 800 ms.'); }
    else if (v.p >= v.cl) { bad.p = 1; err.push('La P deve durare meno del ciclo.'); } else if (v.p < 20) { bad.p = 1; err.push('Durata della P troppo breve: ricontrolla la misura.'); }
    if (!bad.cl && v.b >= v.cl) { bad.b = 1; err.push('La distanza deve essere minore del ciclo.'); }
    document.querySelectorAll('#woi [data-n]').forEach(i => i.setAttribute('aria-invalid', !!bad[i.dataset.n])); $('wer').textContent = err[0] || '';
    if (err.length || att) { $('wris').innerHTML = err.length ? '' : '<p class="sub">Inserisci i tre valori: la finestra compare qui.</p>'; return; }
    const b = D.dopo ? v.b : -v.b, w = finestra({ cl: v.cl, p: v.p, b, m: D.m, cop: D.cop }), md = Math.round((v.cl - v.p) / 2);
    $('wris').innerHTML = `<div class="wo"><div><small>FROM</small><b>${sg(w.da)}</b></div><div><small>TO</small><b>${sg(w.a)}</b></div></div>` + disegna(v.cl, v.p, b, w)
      + (w.fuori ? '<p class="wa">La A di riferimento cade fuori dalla finestra. Prova un altro dipolo come referenza' + (D.m === 'dp' && D.cop < 1 ? ', oppure il 100% del ciclo' : '') + '.</p>' : '')
      + (w.sp ? '<p class="sub">Il risultato è riferito alla A del ciclo vicino: la finestra è la stessa.</p>' : '')
      + `<dl><dt>Durata della finestra</dt><dd>${w.dur} ms</dd>${D.m === 'dp' ? `<dt>Metà diastole</dt><dd>${md} ms</dd>` : ''}<dt>90% del ciclo da coprire</dt><dd>${w.min} ms</dd></dl>`;
  }
  function mostra() {
    $('woi').innerHTML = campo('cl', 'Ciclo della tachicardia', 'da A ad A sul seno coronarico') + campo('p', 'Durata della P', 'primo inizio e ultima fine sulle 12 derivazioni') + campo('b', 'Distanza tra inizio P e A', 'A sul dipolo di referenza')
      + `<p class="gt">La A della referenza viene</p>` + seg(['dopo', 'Posizione della A'], [[true, 'Dopo l\'inizio P'], [false, 'Prima della P']])
      + `<p class="wer" id="wer" role="alert"></p><div id="wris" aria-live="polite"></div>`
      + `<p class="gt">Dove inizia la finestra</p>` + seg(['m', 'Metodo'], [['dp', 'Metà diastole'], ['fp', 'Fine della P']])
      + (D.m === 'dp' ? `<p class="gt">Durata</p>` + seg(['cop', 'Durata'], [[.95, '95% del ciclo'], [1, '100% del ciclo']]) : '')
      + `<p class="sub">${D.m === 'dp' ? 'Metodo De Ponti: la P sta circa al centro e l\'istmo mesodiastolico cade ai due bordi, dove il precoce incontra il tardivo.' : 'La finestra parte dalla fine della P e dura il ciclo meno 10 ms. Studiata su 20 pazienti con tachicardia atriale sinistra.'}</p>`
      + `<button class="wide" id="waz" style="margin:8px 0;width:100%">Azzera i valori</button><details><summary>Fonti e limiti</summary><ul><li><a href="https://doi.org/10.1093/europace/eum055" target="_blank" rel="noopener">De Ponti et al., Istmo mesodiastolico nel macrorientro atriale, Europace 2007</a></li><li><a href="https://doi.org/10.1007/s10840-021-00940-0" target="_blank" rel="noopener">Finestra alla fine della P, J Interv Card Electrophysiol 2021</a></li></ul><p class="sub">Lo studio del 2007 non comprendeva il flutter tipico. La finestra cambia i colori, non la sequenza di attivazione: l'istmo va confermato con l'entrainment. Il calcolo vale quanto le misure inserite. Se il ciclo cambia, rimisura.</p></details>`;
    calcola();
  }
  window.FINESTRA = { calcola: finestra, apri: mostra };
  $('woi').addEventListener('input', e => { const k = e.target.dataset.n; if (k) { D[k] = e.target.value; calcola(); } });
  $('woi').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.id === 'waz') { D.cl = D.p = D.b = ''; D.dopo = true; mostra(); $('woi').querySelector('input').focus(); return; } const { k, v } = b.dataset; if (!k) return; D[k] = k === 'dopo' ? v === 'true' : k === 'cop' ? +v : v; mostra(); $('woi').querySelector(`[data-k="${k}"][data-v="${v}"]`).focus(); });
})();
