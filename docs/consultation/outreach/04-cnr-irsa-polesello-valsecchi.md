# 04 — Bozza outreach: Stefano Polesello e Sara Valsecchi (CNR-IRSA Brugherio)

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `polesello@irsa.cnr.it`; `valsecchi@irsa.cnr.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C38 (Stefano Polesello); C39 (Sara M. Valsecchi)
- **Domande coda:** #10 `water-pesticides-and-pfas-qualifiers`; #6 `water-lombardia-qualifiers-units-and-limits`; #5 `water-regional-classification-comparability`; #22 `ws3-source-term-identity-evidence`
- **Dossier di riferimento:** `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`; `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: C38 https://www.cnr.it/en/research-projects/project/26281/life-phoenix-dta-ad-301 ; http://www-old.irsa.cnr.it/ShPerso_en.php?id=57 ; https://www.irsa.cnr.it/2024/11/05/stefano-polesello-protagonista-della-serie-podcast-ehi-erica-parliamo-di-pfas/ ; C39 http://www-old.irsa.cnr.it/index.php/ita/component/k2/item/99-personale-sede-di-brugherio (shortlist C38/C39, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 04 e 03 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Richiesta di chiarimento scientifico su qualificatori PFAS/pesticidi, somme e comparabilità (dataset ARPA Veneto e ARPA Lombardia)

Gentili Stefano Polesello e Sara Valsecchi,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo i byte e i valori grezzi delle fonti e teniamo distinti valori mancanti, sotto il limite di quantificazione (LOQ) e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Seguiamo il vostro lavoro di chimica analitica ambientale su PFAS, pesticidi, EQS e LC-MS/MS presso CNR-IRSA Brugherio e vi contattiamo per un chiarimento circoscritto, senza alcuna richiesta di endorsement.

Stiamo esaminando i dataset ARPA Veneto (`arpa-veneto-pfas-acque-prelevate`: 16.204 righe/55 colonne, campioni 2013-07-02–2026-10-29, qualificatori `< LOQ` 7.831, `<10` 24.476, `(-)` 366.038 su 46 campi, unità ng/L, µg/L e TFA µg/L, colonne `Somma di 4 PFAS` e `Somma di 30 PFAS`; `arpa-veneto-fiumi-pesticidi`: 64.053 righe/113 colonne, 16.902 righe popolate e 47.151 righe vuote, µg/L; laghi: 847 righe) e il dataset ARPA Lombardia `ixjj-e763` (226.346 righe/31 colonne; campi `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`). Il D.M. 260/2010 distingue SQA-MA (media aritmetica annuale) e SQA-CMA (mai superare nel sito) dal LOQ analitico; DWD 2020/2184, D.Lgs. 18/2023, D.Lgs. 102/2025 ed EQS 2008/105/EC–2013/39/UE definiscono limiti e somme (es. PFOS e tutti gli isomeri; Endosulfan alfa+beta; DDT quattro isomeri).

Vorremmo porvi cinque domande:

1. Per colonna, matrice e anno ARPAV, cosa significano esattamente `< LOQ`, `<10`, `(-)` e le righe vuote (non rilevato, sotto LOQ, non applicabile, altro)? Quale LOQ si applica per composto, matrice e periodo?
2. Le colonne `Somma di 4 PFAS` e `Somma di 30 PFAS`, e le colonne di isomeri lineari/ramificati, quali composti o isomeri includono e con quale unità e limite? Sono confrontabili con le definizioni di DWD 2020/2184, D.Lgs. 102/2025 e degli EQS?
3. Quali unità (ng/L, µg/L, TFA µg/L) e matrici sono comparabili tra acque superficiali/prelevate e periodi 2013–2026, e quali no? Come trattare statisticamente i valori censurati senza una sostituzione universale?
4. In ARPA Lombardia `ixjj-e763`, cosa significano `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma` e i limiti? `sqama`/`sqacma` vanno letti come SQA-MA/SQA-CMA e non come LOQ?
5. Su identità vs comparabilità analitica, potreste fornire esempi concreti (es. PFOA/PFOS lineare vs somma di isomeri; Endosulfan somma alfa+beta+solfato vs singolo componente; DDT somma vs isomeri) in cui lo stesso nome o la stessa etichetta non implicano confrontabilità?

Preferiremmo una risposta scritta oppure, se disponibili, una breve consultazione di 30–45 minuti. I dossier 04 e 03 sono disponibili su richiesta; non alleghiamo dati grezzi, righe, campioni o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica e non richiede un parere legale. Decisioni scientifiche e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C38/C39 sono una coppia scientifica Tier 1 CNR-IRSA Brugherio (chimica analitica, PFAS/pesticidi, EQS, LC-MS/MS); possono chiarire qualifier, somme/isomeri, unità e comparabilità, oltre ai campi Lombardia (Tier 1, #10/#6/#5/#22).
- **Allegato suggerito:** dossier 04 (e dossier 03 per `ixjj-e763`), solo su richiesta o dopo approvazione; nessun dato grezzo, riga o campione.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato dal titolare; registrare consenso a eventuale registrazione e confermare le conclusioni con i partecipanti.
- **Caveat:** non attribuire disponibilità o adesione; nessun compenso/contratto; il contatto è individuale e pubblico ; gli URL di verifica sono nei metadati; eventuale risposta = opinione esperta/documentale, non approvazione scientifica né autorizzazione alla pubblicazione.
- **Ufficio vs persona:** contatto individuale in coppia, come da shortlist (C39 per PFAS, C38 per pesticidi/EQS/qualifier); nessuna PEC.
