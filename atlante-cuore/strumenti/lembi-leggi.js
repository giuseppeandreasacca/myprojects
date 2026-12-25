// Geometria di camere e valvole per lembi.py, papillari.py e strati.py: node lembi-leggi.js > raw.json (con un argomento qualsiasi: valvole già corrette)
const fs = require('fs'), vm = require('vm'), R = __dirname + '/../'; global.window = global; global.CUORE = { parti: [] };
for (const f of ['contenuti.js', 'dati-camere.js', 'dati-vasi.js', 'dati-conduzione.js', 'dati-reperi.js', 'dati-moto.js', ...(process.argv[2] ? ['dati-lembi.js'] : []), ...(process.argv[3] ? ['dati-papillari.js'] : [])]) vm.runInThisContext(fs.readFileSync(R + f, 'utf8'), f);
const o = { p: {}, l: CUORE.lembi }; for (const r of CUORE.parti) if (process.argv[3] || /ventric|atrium|valve|papill|aort|pulmonary|cava|coronary_sinus/.test(r[0])) o.p[r[0]] = [CUORE.sost[r[0]] || r[1], r[2], r[3]];
process.stdout.write(JSON.stringify(o));
