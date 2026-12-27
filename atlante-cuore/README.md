# Atlante EP del cuore

Atlante 3D interattivo per elettrofisiologia. Aprire `index.html` nel browser: funziona anche senza rete (i font tornano a quelli di sistema).

- `contenuti.js`: testi delle schede e fonti. È il file da modificare per aggiungere o correggere contenuti.
- `origini.js`: 23 sedi di origine dei BEV, con ECG schematico e fonti. `interno.js`: sezione che mostra solo la metà con l'origine. Per le vie accessorie la vista è invece dall'alto, sulle valvole senza atri.
- `vie.js`: vie accessorie (7 zone) e uscita delle TV da cicatrice (16 segmenti AHA), con le regole pubblicate per leggerle dall'ECG.
- `bev.js`: pannello ECG (BEV, WPW, TV) da foto o CSV e modello per i BEV, tutto nel dispositivo.
- `app.js`: visore, scene pronte, battito, pannello Problemi (compare solo se i dati privati lo contengono).
- `dati-*.js`: geometria e tempi, generati da `strumenti/`.
- `tessuti.js`: aspetto realistico (texture procedurali, luci, occlusione) e contrazione.
- `dati-texture.js`: texture sintetiche, generate da `strumenti/texture.py`.
- `three.min.js`: three.js 0.147.0 (licenza MIT).

## Cosa è reale e cosa è schematico
Camere, setto, valvole, papillari e vasi: HuBMAP/HRA 3D Reference Organs v1.3, Visible Human Male (Browne, Schlehlein et al., CC BY 4.0), semplificati. L'oggetto etichettato in origine `diagonal_branch_of_left_anterior_descending_artery` è mostrato come circonflessa perché decorre nel solco AV sinistro.
Calibri di coronarie e vene (ingrossati rispetto ai dati di origine, troppo sottili) e tutti i loro rami minori: ricostruiti.
Colori e superfici dei tessuti, grasso epicardico, contrazione, torsione e movimento dei lembi valvolari: simulati.
Sistema di conduzione, reperi EP, esofago, nervi frenici, tempi di attivazione, ECG ed elettrogrammi: aggiunti qui, didattici.

Non è un dispositivo medico e non va usato per decisioni sul paziente.

## Rigenerare i dati
Con `numpy scipy scikit-image pillow trimesh fast_simplification networkx`: mettere `VH_M_Heart.glb` e `VH_M_Blood_Vasculature.glb` (repository `hubmapconsortium/ccf-releases`, `v1.3/models`) in `strumenti/m/`, poi da `strumenti/` eseguire `python3 prepm.py && python3 build.py && python3 moto.py && python3 texture.py`.

Dopo `moto.py`, `node lembi-leggi.js > raw.json && python3 lembi.py raw.json` corregge riposo, chiusura e apertura delle quattro valvole perché i lembi restino nella cavità (scrive `dati-lembi.js` e stampa quanti punti toccano il muscolo, prima e dopo).

All'avvio `app.js` (funzione `chiudi`) toglie i frammenti staccati, chiude i bordi aperti di vasi, papillari e anuli e dà spessore all'aorta.

Strati della parete: il modello ha una parete unica. `strumenti/griglia.py` ricostruisce il volume del sangue; `strumenti/strati.py` ne ricava un endocardio continuo (cuore destro e sinistro) e dalla superficie del cuore pieno un epicardio unico, con bocche nette agli sbocchi venosi (`node lembi-leggi.js > raw.json && python3 strati.py raw.json`, scrive `dati-strati.js`). Gli spessori sono maggiori del reale.

Papillari e corde: nel modello di partenza i due papillari sinistri non toccano la parete e le corde mancano. `strumenti/papillari.py` fonde la base nella parete più vicina e aggiunge corde schematiche fino al margine libero dei lembi, mosse con la valvola (`node lembi-leggi.js dopo > raw.json && python3 papillari.py raw.json`, scrive `dati-papillari.js`). `strumenti/contatti.py` verifica che nessun pezzo resti sospeso (`node lembi-leggi.js dopo tutto > raw.json && python3 contatti.py raw.json`).

## Verifica e dati privati

- `strumenti/verifica-ecg.js` controlla le 12 derivazioni simulate contro i criteri degli studi elencati in `contenuti.js`.
- `strumenti/condotto.py` ricostruisce il sistema di conduzione come un unico albero (parte dai percorsi estratti con `strumenti/estrai.js`).
- `dati-carto.js` è facoltativo, privato ed escluso da git. Se manca, l'app funziona lo stesso e permette di aprirlo dal pannello Aritmie, senza inviarlo.

## Origine del BEV dall'ECG
Regressione logistica calibrata, addestrata su 332 dei 334 pazienti di Zheng et al. 2020 ([10.1038/s41597-020-0440-8](https://doi.org/10.1038/s41597-020-0440-8), dati su figshare, raccolta 4668086), con origine nell'efflusso confermata dall'ablazione. Due tracciati sono esclusi perché il BEV non era riconoscibile. Qui ci sono solo coefficienti e mediane, non i tracciati: la pagina dei file non indica una licenza, quindi non vanno ridistribuiti.

- Destro contro sinistro, convalida incrociata per paziente: AUC 0,95 (IC 95% 0,92–0,97), sensibilità per il sinistro 74% e specificità 96% con soglia 50%.
- Sotto-sede: AUC 0,63 a destra, non distinguibile a sinistra. Le percentuali seguono soprattutto le frequenze dello studio.
- Fuori dall'efflusso il modello non dà probabilità: l'app confronta l'ECG con i criteri pubblicati in `origini.js`.
- Lettura da foto provata solo su immagini simulate. Nessuna convalida su altri centri.
- Controllo indipendente, solo con V1 negativa: S in V2 / R in V3 ([10.1111/jce.12392](https://doi.org/10.1111/jce.12392), 207 pazienti) e R in V2+V3+V4 meno S in V1 ([10.3389/fphys.2022.1002926](https://doi.org/10.3389/fphys.2022.1002926), 259 pazienti). Sui 286 pazienti con V1 negativa: 0 indici a sinistra, origine sinistra in 4 su 200; uno, 5 su 35; due, 28 su 51.

## Via accessoria e TV dall'ECG
Sono regole pubblicate, non un modello addestrato. Le percentuali mostrate (WPW 45% esatta, 27% accanto; TV 39% esatta, 36% vicina) sono le quote degli studi citati sotto, uguali per ogni ECG: non sono calcolate sul singolo tracciato. Per i BEV la percentuale è invece la stima del modello su quell'ECG.

- WPW: EASY-WPW ([10.1093/europace/euac216](https://doi.org/10.1093/europace/euac216)). Zona corretta nel 93% nello studio degli autori, ma 45% esatta e 72% esatta o accanto in una casistica indipendente ([10.1016/j.jelectrocard.2024.02.007](https://doi.org/10.1016/j.jelectrocard.2024.02.007)). L'inizio della delta è cercato in automatico e la zona è calcolata su più finestre; se cambia, compaiono le alternative. Provato su 79 ECG con WPW di PTB-XL (CC BY 4.0, [10.13026/kfzx-aw45](https://doi.org/10.13026/kfzx-aw45)): senza sede di ablazione, quindi misura solo la stabilità della lettura.
- TV da cicatrice: parete dai piani di Kuchar ([10.1016/0735-1097(89)90232-5](https://doi.org/10.1016/0735-1097(89)90232-5)), livello da V3 e V4 come Andreu ([10.1016/j.hrthm.2018.06.013](https://doi.org/10.1016/j.hrthm.2018.06.013)). La combinazione non è stata convalidata. Con V1 negativa il livello è meno affidabile.
- TV su cuore sano: stesso modello dei BEV.
- III, aVR, aVL e aVF si calcolano da I e II. Non migliorano il modello dei BEV (AUC 0,95 con 8 e con 12 derivazioni), ma le regole per WPW e TV le leggono direttamente.

Finestra di interesse: `finestra.js` calcola FROM e TO per i rientri atriali da ciclo, durata della P e distanza tra inizio P e A di referenza (metodo De Ponti, Europace 2007, oppure inizio alla fine della P, 2021). Controlli: `node strumenti/verifica-finestra.js`.
