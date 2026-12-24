// Estrae mesh e conduzione dai file dati: node estrai.js dump.json
const fs=require('fs'),vm=require('vm');global.window=global;global.CUORE={parti:[]};
for(const f of ['dati-conduzione','dati-camere','dati-vasi','dati-moto','dati-reperi'])vm.runInThisContext(fs.readFileSync(''+__dirname+'/../'+f+'.js','utf8'));
const dec=(s,A)=>{const b=Buffer.from(s,'base64');return Array.from(new A(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)))};const o={};
for(const [k,p,f] of CUORE.parti)if(/ventric|papill|atrium/.test(k))o[k]={p:dec(CUORE.sost[k]||p,Int16Array).map(x=>x/100),f:dec(f,Uint16Array),cavo:CUORE.cavo[k]?dec(CUORE.cavo[k],Uint8Array):null,int:CUORE.interno[k]?dec(CUORE.interno[k],Uint8Array):null};
fs.writeFileSync(process.argv[2],JSON.stringify({o,C:CUORE.conduzione}));for(const k in o)console.log(k,o[k].p.length/3,!!o[k].cavo,!!o[k].int)
