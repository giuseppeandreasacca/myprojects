# Atlante EP del cuore

Atlante 3D interattivo per elettrofisiologia. Aprire `index.html` nel browser: funziona anche senza rete (i font tornano a quelli di sistema).

- `contenuti.js`: testi delle schede e fonti. È il file da modificare per aggiungere o correggere contenuti.
- `origini.js`: 23 sedi di origine dei BEV, con ECG schematico e fonti. `interno.js`: vista dall'interno, con la camera aperta a libro.
- `app.js`: visore, scene pronte, battito.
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

Strati della parete: il modello ha una parete unica. Endocardio ed epicardio sono lamine ricavate in `app.js` dalle due facce della parete (classificate da `strumenti/moto.py`), più spesse del reale.

## Verifica e dati privati

- `strumenti/verifica-ecg.js` controlla le 12 derivazioni simulate contro i criteri degli studi elencati in `contenuti.js`.
- `strumenti/condotto.py` ricostruisce il sistema di conduzione come un unico albero (parte dai percorsi estratti con `strumenti/estrai.js`).
- `dati-carto.js` è facoltativo, privato ed escluso da git. Se manca, l'app funziona lo stesso e permette di aprirlo dal pannello Aritmie, senza inviarlo.
