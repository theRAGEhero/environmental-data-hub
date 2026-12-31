# 15 — Bozza outreach: Alessandro Fassò e Alessandro Fusta Moro (GRINS / Università di Bergamo)

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `alessandro.fasso@unibg.it`; `alessandro.fustamoro@unibg.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C24 (Alessandro Fassò, professore ordinario Economia, UniBg; GRINS WP0.2/AQCLIM project manager); C25 (Alessandro Fusta Moro, DISA UniBg; primo autore e corresponding author del data descriptor GRINS AQCLIM, ruolo di data manager da confermare); C23 (ufficio GRINS `info@grins.it`) per richiesta formale
- **Domande coda:** #17 `ws3-grins-variable-support`; #18 `ws3-grins-station-territory-context`; #13 `regional-socrata-duplicates-and-long-format`
- **Dossier di riferimento:** `docs/consultation/dossiers/02-monitoraggio-atmosferico.md`; `docs/consultation/dossiers/06-geografia-identita-e-storia-amministrativa.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** C24 https://www.unibg.it/ugov/person/3901 ; C25 https://www.nature.com/articles/s41597-026-07712-3 e https://grins.it/newsroom/workshop-grins-i-dati-ambientali-nellecosistema-digitale-amelia ; shortlist C24/C25, verifica 2026-12-31
- **Allegati suggeriti:** solo dossier 02 e 06 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Consultazione breve su GRINS AQCLIM: unità, convenzioni temporali, token `NA` e incertezza

Gentili Alessandro Fassò e Alessandro Fusta Moro,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, valori modellati/imputati e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi scriviamo come referenti GRINS WP0.2/AQCLIM, avendo letto il record Zenodo 17605148 v2.0.3 e l'articolo Scientific Data sul dataset giornaliero di qualità dell'aria 2013–2023 (DOI 10.1038/s41597-026-07712-3), per una consultazione breve e circoscritta, senza richiesta di endorsement.

Il dataset AQCLIM ha 744 stazioni, 4.017 giorni, 2.988.648 righe e 48 colonne AQ (8 inquinanti × min/q1/mean/med/q3/max) più 9 covariate CL; la griglia è completa ma non prova osservazione. I gap orari sono imputati con local-level model e Kalman smoother; oltre 5 ore mancanti consecutive rendono il giorno mancante; outlier estremi e validity -99/-1 sono posti a mancante. Le unità AQ sono µg/m³ tranne il CO, indicato in mg/m³ nell'articolo e in µg/m³ (incl. CO) nella caption Zenodo. Il companion `GRINS_AQCLIM_imputation_uncertainty.csv` non è stato acquisito per il limite di 250 MiB (`sd_` zero/NaN/positivo; solo giorni con imputazione, ~47% station-days esclusi). Inoltre `AQ_mean_NO2` ha 898.834 `NA` e 2.089.814 valori finiti; `AQ_mean_NH3` 2.986.930 `NA` e 1.718 finiti. Il registro stazioni (744 righe) e il file LAU mostrano `Area comune` etichettata km² ma coerente con m², quota senza unità, `PRO_COM` a 5 cifre e `PRO_COM_T` temporaneo incoerente con i codici a 6 cifre; il registro dichiarato statico è stato corretto per 3 coordinate duplicate e 32 record con area duplicata senza data/accuratezza/ricollocazione.

Vorremmo un chiarimento scritto su:

1. Potete indicare il dizionario dei campi AQ/CL, la statistica giornaliera, la convenzione temporale (fuso, ora legale, confine giorno), i token non-valore (`NA` letterale e altri) e i flag per valori modellati/imputati?
2. Qual è l'unità corretta del CO (mg/m³ nell'articolo vs µg/m³ nella caption Zenodo) e per quali variabili/unità vale?
3. Il companion di incertezza è disponibile con un accesso alternativo? Come si mappa ai campi AQ e come va mostrata l'incertezza?
4. Per registro stazioni e LAU: data di riferimento, accuratezza coordinate, storia di ricollocazione, unità dell'altitudine, `Area comune` (km² vs m²), `PRO_COM` a 5 cifre vs `PRO_COM_T` e vintage dei confini 2025?
5. Per un giorno `NA` e uno popolato (es. NO2/NH3), quale evidenza separa disponibilità tecnica, eleggibilità e incertezza? Come trattare i 41 casi discordanti codice/geometria e i 2 fuori dai confini?

Preferiremmo una risposta scritta oppure, se disponibili, una breve consultazione di 30–45 minuti. I dossier 02 e 06 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C24/C25 sono i referenti scientifici/tecnici GRINS AQCLIM e possono chiarire variabili, unità CO, tempi, `NA`, incertezza, registro stazioni e LAU (Tier 1, #17/#18/#13).
- **Allegato suggerito:** dossier 02 e 06, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare consenso a eventuale registrazione e confermare le conclusioni con i partecipanti.
- **Caveat:** non attribuire disponibilità o adesione; nessun compenso/contratto; C23 (`info@grins.it`) è l'ufficio per la richiesta formale, C24/C25 sono referenti tecnici; il companion incertezza non è acquisito (cap 250 MiB); la griglia completa non equivale a osservazione; `NA`/imputazione non sono definiti completamente; per C25 il ruolo di data manager è da confermare (autorialità DOI 10.1038/s41597-026-07712-3).
- **Ufficio vs persona:** contatto individuale pubblico per domanda circoscritta; per richiesta formale usare l'ufficio GRINS C23.
