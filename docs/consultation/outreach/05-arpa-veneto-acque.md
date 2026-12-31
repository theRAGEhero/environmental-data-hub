# 05 — Bozza outreach: ARPA Veneto DRQA / U.O. Qualità delle Acque e tutela della Risorsa Idrica

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `orac@arpa.veneto.it`; `drqa@arpa.veneto.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C11 (ARPA Veneto DRQA / U.O. Qualità delle Acque e tutela della Risorsa Idrica); alternativa formale C13 (URP/PEC)
- **Domande coda:** #5 `water-regional-classification-comparability`; #10 `water-pesticides-and-pfas-qualifiers`; #22 `ws3-source-term-identity-evidence`
- **Dossier di riferimento:** `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`; `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/concentrazione-di-sostanze-perfluoroalchiliche-pfas-nelle-acque-prelevate-da-arpav ; https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/fiumi-concentrazione-di-pesticidi ; https://www.arpa.veneto.it/arpav/contatti (shortlist C11, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 03 e 04 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Richiesta di chiarimento documentale su PFAS/pesticidi, LIMeco e acque sotterranee (dataset ARPA Veneto)

Gentile U.O. Qualità delle Acque e tutela della Risorsa Idrica / Direzione Regionale Qualità dell'Ambiente,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Ci rivolgiamo a voi come produttore dei dataset regionali delle acque per un chiarimento documentale circostanziato, senza richiesta di endorsement o parere legale.

Esaminiamo i dataset `arpa-veneto-fiumi-pesticidi` (64.053 righe/113 colonne, 2010–2025: 16.902 righe popolate e 47.151 righe di sole virgole) e `arpa-veneto-laghi-pesticidi` (847 righe); `arpa-veneto-pfas-acque-prelevate` (16.204 righe/55 colonne, campioni 2013-07-02–2026-10-29: `< LOQ` 7.831, `<10` 24.476, `(-)` 366.038 su 46 campi; unità ng/L, µg/L e TFA µg/L; colonne `Somma di 4 PFAS` e `Somma di 30 PFAS` con isomeri lineari/ramificati); `arpa-veneto-limeco` (5.111 righe, 2010–2025); `arpa-veneto-acque-sotterranee-qualita-chimica-2025` (291 righe, media annua vs D.Lgs. 30/2009 Allegato 3). Le pagine dichiarano dati grezzi/non processati e copertura non sempre completa; le classi WebGIS citano il D.Lgs. 102/2025, di cui il pacchetto segnala solo un quadro parziale (Sum 4 PFAS 0,02 µg/L; Sum PFAS 0,10 µg/L; TFA 10 µg/L; indicazioni CeNSIA su 30 sostanze e LOQ 1 ng/L).

Vorremmo un chiarimento scritto su:

1. Un dizionario/legenda versionato con LOQ per colonna × matrice × periodo: cosa significano `< LOQ`, `<10`, `(-)`, le celle vuote e le 47.151 righe vuote del file fiumi (vanno preservate come vuote, non come zero)?
2. Le colonne `Somma di 4 PFAS` e `Somma di 30 PFAS` (e le colonne di isomeri lineari/ramificati) quali composti includono, con quale unità e limite, e come si relazionano al D.Lgs. 102/2025 agli EQS?
3. LIMeco (5.111 righe) è un indicatore parziale di macrodescrittori nutrienti/ossigeno e non stato ecologico WFD completo: quali etichette sono equivalenti alle classi WFD e a quali condizioni? Come trattare `ND` e provvisorietà?
4. Le acque sotterranee 2025 (291 righe) sono distinte dallo stato chimico WFD: potete confermare definizioni, periodo, unità e limiti del D.Lgs. 30/2009 Allegato 3?
5. Qual è la licenza e l'attribuzione esatta applicabile ai dataset e ai metadati (CC BY 4.0) e come deve essere citata ARPA Veneto?

I dossier 03 e 04 sono disponibili su richiesta; non alleghiamo dati grezzi, righe, campioni o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche e pubblicazione restano umane e sospese. Ringrazio per la disponibilità.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C11 è il produttore regionale dei dataset acque e l'ufficio competente per LIMeco, acque sotterranee, qualifier PFAS/pesticidi e licenza CC BY 4.0 (Tier 1, #5/#10/#22).
- **Allegato suggerito:** dossier 03 e 04, solo su richiesta o dopo approvazione; nessun dato grezzo, riga o campione.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato dal titolare; registrare data, destinatario, oggetto, versione del testo e risposta. Per richieste formali usare C13 (URP/PEC) solo se approvato.
- **Caveat:** non usare la PEC senza approvazione umana; D.Lgs. 102/2025 e Allegato III 30-PFAS non sono completamente verificati nel pacchetto; `D.Lgs. 30/2009` non è stato riletto integralmente; la risposta non è parere legale né approvazione; il file PFAS mescola unità/matrici e qualificatori non documentati.
- **Ufficio vs persona:** usare l'ufficio C11; nessun nominativo personale verificato; C12/C13 sono alternative.
