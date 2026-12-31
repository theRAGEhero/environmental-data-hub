# 07 — Bozza outreach: ARPA Lombardia URP / PEC

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `urp@arpalombardia.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C14 (ARPA Lombardia URP/PEC); C15 (Guido Lanzani, U.O.C. Aria) solo tramite C14, senza email personale verificata
- **Domande coda:** #6 `water-lombardia-qualifiers-units-and-limits`; #13 `regional-socrata-duplicates-and-long-format`
- **Dossier di riferimento:** `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`; `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`
- **Lingua:** Italian
- **Canale:** email (URP; PEC alternativa `arpa@pec.regione.lombardia.it` solo se approvata dal titolare)
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://www.arpalombardia.it/contatti/contatti-e-sedi/ ; https://www.dati.lombardia.it/Ambiente/Dato-analitico-puntuale-relativo-a-ciascun-punto-d/ixjj-e763 (shortlist C14, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 03 e 04 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Richiesta di chiarimento sui campi del dataset acque superficiali 2016 `ixjj-e763` e sui duplicati Socrata

Gentile URP ARPA Lombardia,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi scriviamo come canale d'ufficio di ARPA Lombardia per un chiarimento circoscritto sui dati analitici storici e sui duplicati Socrata, chiedendovi cortesemente di instradare la richiesta al Settore Monitoraggi Ambientali / U.O.C. Aria competente.

Esaminiamo il dataset Socrata `ixjj-e763` (acque superficiali 2016; 226.346 righe, 31 colonne, date 2016-01-07–2016-12-29, CC0 1.0), con 4 duplicati esatti e i campi `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità e limiti. Le descrizioni delle colonne su Socrata sono vuote; le pagine tematiche ARPA Lombardia definiscono SQA-MA come media aritmetica annuale, SQA-CMA come "mai superare nel sito" e il LOQ come `<`, senza un dizionario specifico del dataset. Il D.M. 260/2010 distingue SQA-MA/SQA-CMA dal LOQ analitico e un singolo campione non dimostra conformità. Le viste più recenti `ixjj-f553` e `kr6i-f553` non sono state acquisite; anche i dataset `arpa-lombardia-acque-sotterranee-qualita-2013` (81.605 righe, 39 duplicati) e `arpa-lombardia-acque-sotterranee-analitico` (64.536 righe, 89 duplicati) presentano duplicati.

Vorremmo un chiarimento scritto su:

1. Un dizionario di campo versionato per `ixjj-e763`: significato di `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità e limiti.
2. Qual è la formula/definizione di `valore_numerico_normalizzato` e dei campi `sqama`/`sqacma`? Quale base legale, frazione (disciolto/totale/acqua intera) e media si applicano ai limiti?
3. Qual è la causa dei 4 duplicati esatti di `ixjj-e763` e dei 39/89 duplicati dei dataset sotterranei 2013/analitico? Esiste una chiave stabile o un row ID da usare al posto della deduplicazione automatica?
4. Quali metadati, versione e stato hanno le viste `ixjj-f553` e `kr6i-f553`, e sostituiscono il dataset 2016?
5. Potete confermare la licenza e l'attribuzione applicabili (CC0 1.0?) e il referente competente per un eventuale seguito?

I dossier 03 e 04 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C14 è l'ufficio del produttore regionale e può instradare a Settore Monitoraggi Ambientali/U.O.C. Aria e chiarire campi, normalizzazione, limiti e duplicati (Tier 1, #6/#13).
- **Allegato suggerito:** dossier 03 e 04, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** nessun contatto dedicato per le acque superficiali è verificato; C15 (Guido Lanzani) è referente aria senza email personale, da attivare solo tramite C14. La PEC `arpa@pec.regione.lombardia.it` è pubblicata ma va usata solo con approvazione umana. `sqama`/`sqacma` non sono LOQ; la deduplicazione automatica senza chiave del publisher non è difendibile; le viste `ixjj-f553`/`kr6i-f553` non sono acquisite.
- **Ufficio vs persona:** usare URP C14 (email o PEC secondo indicazione del titolare); nessun nominativo diretto.
