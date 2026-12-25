// Geometria di camere e valvole per lembi.py: node lembi-leggi.js > raw.json
const fs = require('fs'), vm = require('vm'), R = __dirname + '/../'; global.window = global; global.CUORE = { parti: [] };
for (const f of ['contenuti.js', 'dati-camere.js', 'dati-vasi.js', 'dati-conduzione.js', 'dati-reperi.js', 'dati-moto.js']) vm.runInThisContext(fs.readFileSync(R + f, 'utf8'), f);
const o = { p: {}, l: CUORE.lembi }; for (const r of CUORE.parti) if (/ventric|atrium|valve|papill|ascending_aorta|pulmonary_trunk/.test(r[0])) o.p[r[0]] = [CUORE.sost[r[0]] || r[1], r[2]];
process.stdout.write(JSON.stringify(o));
