# Dossier 04 — Chimica ambientale, PFAS e pesticidi

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** chimici analitici ambientali, ARPA Veneto (U.O. Qualità Acque e tutela Risorsa Idrica/DRQA), ARPA Lombardia, ARPA FVG, ARPA Puglia (per i duplicati NO₂), ISS per PFAS/acqua potabile, specialisti di vocabolari chimici (EFSA/Eionet), legali per licenze CAS/MTX.
> **Domande primarie:** `water-pesticides-and-pfas-qualifiers` (#10), `regional-socrata-duplicates-and-long-format` (#13), `ws3-source-term-identity-evidence` (#22). Per i campi Lombardia `segno`/`sqama`/`sqacma` si veda anche il dossier 03; per duplicati e ordinamento Socrata il dossier 01; per licenze/privacy il dossier 08.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo | Conteggi e stato |
|---|---|---|---|
| `arpa-veneto-fiumi-pesticidi` | ARPA Veneto; CSV, CC BY 4.0, file combinato 2026-04-27 | 2010–2025 | 64.053 righe/113 colonne in µg/L; 16.902 righe popolate + 47.151 righe tutte vuote (virgole) |
| `arpa-veneto-laghi-pesticidi` | ARPA Veneto; CSV, CC BY 4.0, file combinato 2026-04-28 | 2010–2025 | 847 righe |
| `arpa-veneto-pfas-acque-prelevate` | ARPA Veneto; ODS, CC BY 4.0 (pagina 2026-10-31) | campioni 2013-07-02..2026-10-29 | 16.204 righe dati/55 colonne; qualificatori `< LOQ` 7.831, `<10` 24.476, `(-)` 366.038 su 46 campi; unità ng/L, µg/L, TFA µg/L; colonne `Somma di 4 PFAS`, `Somma di 30 PFAS`, isomeri lineari/ramificati |
| `arpa-lombardia-acque-superficiali` (`ixjj-e763`) | ARPA Lombardia; Socrata, CC0 1.0 | 2016-01-07..2016-12-29 | 226.346 righe/31 colonne; 4 duplicati esatti; campi `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità/limiti |
| `arpa-lombardia-acque-sotterranee-qualita-2013` / `-analitico` | ARPA Lombardia; Socrata | 2013 / serie | 81.605 righe/39 duplicati; 64.536 righe/89 duplicati |
| `arpa-fvg-acque-sotterranee` / `-superficiali-interne` / `-marino-costiere-transizione` / `-sedimenti` | ARPA FVG; Socrata, IODL 2.0 | serie storiche | 518.643 / 959.573 / 277.147 / 5.577 righe in formato lungo; CAS, parametro, unità, matrice, risultato; nessun duplicato esatto |
| `arpa-fvg-aria-no2` | ARPA FVG; Socrata `ke9b-p6z2`, IODL 2.0 | serie oraria | 311.169 righe/16 colonne; 197.711 distinte; 113.458 duplicati esatti; max 45 (2023-09-29); unità `ug/m3` |

## 3. Il problema metodologico

### 3.1 Qualificatori e righe vuote (ARPA Veneto)

I file ARPA Veneto non hanno un dizionario dei qualificatori o dei LOQ. I pesticidi fluviali dichiarano µg/L ma contengono 47.151 righe fisiche di sole virgole accanto a 16.902 righe popolate: vanno preservate come righe vuote, non riempite né trattate come zeri. I PFAS mescolano **composti, matrici, unità e qualificatori**: `< LOQ` (7.831 celle), `<10` (24.476 celle: manca l'unità e il LOQ di riferimento), `(-)` (366.038 celle: significato non documentato). Le somme sorgente `Somma di 4 PFAS` e `Somma di 30 PFAS` e le colonne di isomeri lineari/ramificati non hanno definizione documentata di quali composti includano, con quale unità e quale limite; la pagina dichiara dati grezzi/non processati e copertura non sempre completa; le classi WebGIS citano il D.Lgs. 102/2025.

### 3.2 Formato lungo e duplicati (FVG, Lombardia, Puglia)

ARPA FVG in formato lungo (4 dataset, ~1,76 milioni di righe complessive) mescola CAS, parametro, unità, matrice e risultato in un'unica struttura senza dizionario di campo. La pagina dichiara una conversione a unità comune, ma si osservano unità miste; i PDF di laboratorio elencano LOQ ma non sono mappati. `Matrice` è la categoria del corpo idrico (sotterraneo, superficiale, marino, sedimento), mentre la matrice di campione è in campi come profondità/granulometria/specie; il CAS è vuoto per le somme; esiste una chiave composita.

Duplicati esatti: FVG NO₂ 113.458 su 311.169 (max 45), Lombardia acque sotterranee 2013 39, analitico 89, superficiali 2016 4; Puglia gennaio 2023 11.129 su 21.917 (max 11). La causa non è stabilita. Socrata non garantisce un ordine implicito: servono `$order` o `:id`; le acquisizioni non usavano `$order` né confrontavano `rowsUpdatedAt` prima/dopo, ma i conteggi correnti coincidevano in 12/12 dataset. WISE SoE methodology §3.5 e WISE QC rules v2.2 indicano priorità dei duplicati e chiavi di unicità; GRINS riporta duplicati EEA ma non ne stabilisce la causa.

### 3.3 Identità chimica vs comparabilità

Nel profilo dei termini del progetto: 2.352 termini sorgente (EFSA 904, EEA 7, FVG 1.339, ARPAV 102); 637 CAS FVG superano il **solo check digit sintattico**; 0 identità candidate; 0 relazioni semantiche approvate. Esempi reali:
- EFSA `paramCode.base.param` `RF-0155-001-PPP` = Endosulfan somma alfa+beta+solfato, distinto da `-002`/`-003`/`-004`; `RF-0119-001-PPP` = DDT somma, distinto dai componenti; `RF-0162-001-PPP` candidato Ethirimol non etichettato nella fonte, da verificare su PARAM 17.1.
- EEA `Pollutant` 8 = NO2.
- FVG “Sodio” CAS 7440-23-5; FVG “PFOA totale (somma di isomeri espressi come PFOA lineare)”; ARPAV “Endosulfan (somma isomeri alfa e beta) µg/l”.

Lo stesso nome o lo stesso CAS **non** stabiliscono identità né comparabilità: contano matrice, frazione, residuo/gruppo, limite, metodo, unità, periodo e disegno. Vocabolari candidati: EFSA PARAM 17.1/SSD2, Eionet, WISE SoE ICM, WISE GIS, INSPIRE/ISTAT, CAS/ECHA/PubChem/QUDT; nessuna equivalenza è approvata. Il check digit CAS verifica solo la sintassi. La pubblicazione e la ricerca pubblica di CAS RN richiedono una licenza CAS; Common Chemistry è CC BY-NC 4.0; la licenza di FoodEx2 MTX 12.0 è irrisolta (le versioni successive v6/v7–v10 sono CC BY 4.0, ma il catalogo corrente non è retroattivo).

### 3.4 Limiti legali vs LOQ e regime storico

Il quadro normativo è distinto per matrice e periodo (DWD 2020/2184; D.Lgs. 18/2023; D.Lgs. 102/2025; D.Lgs. 31/2001 abrogato; D.Lgs. 172/2015; D.M. 260/2010; Direttiva 2026/805):
- **Acqua potabile.** DWD 2020/2184: PFAS Total 0,50 µg/L, Sum PFAS 0,10 µg/L (20 PFAS: 10 PFCAs C4–C13 + 10 PFSAs C4–C13, isomeri lineari+ramificati; TFA/ultra-short esclusi; conformità dal 12 gennaio 2026; linee guida C/2024/4910). D.Lgs. 18/2023: stesso quadro più pesticidi 0,10/0,50 e aldrin/dieldrin/heptachlor 0,030 µg/L; abroga D.Lgs. 31/2001; monitoraggio PFAS dal 12 gennaio 2026. D.Lgs. 102/2025 Allegato I Parte B: Sum PFAS 0,10, Sum 4 PFAS (PFOA, PFOS, PFNA, PFHxS) 0,02 µg/L, TFA 10 µg/L; ISS CeNSIA indica Sum PFAS estesa a 30 sostanze incl. sei isomeri ADV, LOQ 1 ng/L, scadenze 13 gennaio 2026/13 gennaio 2027 per TFA (Allegato III 30-PFAS non recuperato integralmente).
- **Acque superficiali.** EQS 2008/105/EC + 2013/39/EU: PFOS AA-EQS 0,00065 µg/L acque interne / 0,00013 altre, MAC 36/7,2 µg/L, biota 9,1 µg/kg, tutti gli isomeri; D.Lgs. 172/2015 aggiunge PFBA/PFPeA/PFHxA/PFBS/PFOA SQA-MA efficaci dal 22 dicembre 2018; D.M. 260/2010: pesticidi singolo 0,1 µg/L, totali 1 µg/L (0,5 risorse idropotabili), Endosulfan somma alfa+beta, DDT somma 4 isomeri, SQA-MA media aritmetica annuale mensile, SQA-CMA mai superare nel sito, campione whole water (metalli dissolti 0,45 µm); Direttiva (UE) 2026/805 aggiunge PFAS sum 25 (incl. TFA RPF) AA-EQS 0,0044 µg/L e PFOA-eq biota 0,077 µg/kg (recepimento italiano non verificato).
- Un **limite legale non è un LOQ analitico**; un **singolo campione non dimostra conformità** (SQA-MA annuale, SQA-CMA sul sito). I campioni ARPAV 2013–2026 attraversano regimi diversi e la normativa non è retroattiva; il D.Lgs. 31/2001 è applicabile solo al periodo precedente alla sua abrogazione (fino al 21 marzo 2023).

### 3.5 Documentazione autorevole, già chiaro e incerto

**Documentazione.** Pagine e ODS ARPA Veneto (pesticidi fiumi/laghi e PFAS); Socrata e pagine ARPA Lombardia e ARPA FVG, PDF di laboratorio; documentazione Socrata (`$order`, LIMIT, row identifier, system fields); WISE SoE methodology §3.5 e WISE QC rules v2.2; DWD 2020/2184, D.Lgs. 18/2023, D.Lgs. 102/2025, D.Lgs. 31/2001, D.Lgs. 172/2015, D.M. 260/2010, Direttiva 2026/805; EFSA PARAM 17.1/SSD2 ed Eionet; policy CAS e Common Chemistry; letteratura su dati censurati.

**Già chiaro.** Conteggi, unità miste, qualificatori presenti, somme/isomeri, righe vuote; esistenza di duplicati e assenza di chiave univoca; Socrata non garantisce ordine implicito; il check digit CAS è solo sintattico; identità chimica ≠ comparabilità; limiti legali ≠ LOQ; normativa non retroattiva; licenza CAS e MTX 12.0.

**Incerto.** Significato di `< LOQ`, `<10`, `(-)`, righe vuote e LOQ per composto/matrice; definizione delle somme 4/30 PFAS e isomeri; unità per cella/colonna; causa dei duplicati; chiave univoca; semantica dei campi long-format; `Matrice` vs matrice di campione; regola per CAS vuoto/somme; regime legale per periodo; correlazione con classi WebGIS D.Lgs. 102/2025; Allegato III 30-PFAS.

## 4. Domande per gli esperti

1. **ARPA Veneto DRQA / chimico analitico / statistico.** *"How should ARPA Veneto pesticide and PFAS censoring qualifiers and `<` values be interpreted statistically?"* Per ogni colonna/matrice/anno, `< LOQ`, `<10`, `(-)` e righe vuote significano non rilevato, sotto LOQ, non applicabile o altro?
2. **ARPA Veneto / chimico / statistico.** *"What units and compound sums are comparable across water matrices and sampling periods?"* Le somme di 4/30 PFAS includono quali isomeri/composti e con quale unità/limite?
3. **ARPA FVG / ARPA Lombardia / statistico.** *"Are repeated Socrata rows genuine repeated observations or publication artifacts, and what evidence distinguishes them?"* Fornire un record ID/chiave univoca e spiegare i duplicati (NO2 max 45); definire i campi long-format, unità, matrice, qualifier e regola per CAS vuoto/somme.
4. **ARPA FVG / ARPA Lombardia / chimico.** *"What preprocessing and aggregation rules are valid for FVG/Lombardia long-format chemistry?"* Per `ixjj-e763`: dizionario di `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità e limiti; chiarire i 4 duplicati (dettaglio anche nel dossier 03).
5. **Specialista vocabolari / data steward EFSA-Eionet.** *"Which authority code and edition can substantiate one specific source-term mapping given matrix, fraction and residue/group definition?"*
6. **Chimico analitico / tossicologo / legale CAS.** *"Provide a false-positive example involving a same-name or same-CAS candidate, and distinguish identity from result comparability."* `RF-0162-001-PPP` è Ethirimol in PARAM 17.1? Quale licenza consente pubblicazione/ricerca di CAS RN?
7. **ARPA FVG / ARPA Lombardia / ARPA Puglia (acquisizione stabile).** Per le acquisizioni future: quale chiave stabile e quale ordinamento (`$order=:id`) adottare su Socrata, e quali campi `rowsUpdatedAt`/conteggio registrare prima e dopo? Le righe ripetute sono emendamenti/revisioni o repliche?
8. **ARPA Veneto / ISS (PFAS e periodo legale).** Come correlare le classi WebGIS che citano il D.Lgs. 102/2025 ai dati grezzi ODS 2013–2026 senza applicazione retroattiva? Qual è la formulazione completa dell'Allegato III 30-PFAS e del LOQ 1 ng/L, e quale regime vale per ciascun campione?

## 5. Alternative scientificamente legittime e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Categorie e conteggi grezzi, nessuna coercizione** (fallback sicuro) | Conservare riga grezza (incluso empty flag), qualifier, unità, matrice, composto, data; classificare `<L`, `< LOQ`, `(-)`, empty, valore senza coercizione; mostrare conteggi popolati/vuoti | Metadati e conteggi possibili; concentrazioni, somme e trend bloccati |
| **B. Visualizzazione per singola matrice/unità/epoca legale** | Dopo definizione sorgente; mostrare unità per cella/colonna; LB/UB solo con LOQ documentati; regime legale separato per periodo | Pannelli separati possibili dopo approvazione; nessuna somma cross-matrix |
| **C. Formato lungo preservato con chiave composita** | Unità per cella, `Matrice` ≠ matrice di campione, CAS vuoto non mappato; pivot solo con mapping approvato | Consultazione sorgente possibile; nessuna aggregazione senza regole |
| **D. Indice lessicale sorgente con mapping non approvato** | Stringhe originali integre; `mapping_status=source_claim_only_unmapped`; `candidate_identity=null`; nessuna espansione di somme/isomeri | Ricerca e schede termine possibili; nessun grafico condiviso né join canonico |
| **E. `(-)`/`< LOQ`/`<10` convertiti in zero o missing** | **Non difendibile / solo per illustrare il rischio:** azzera o cancella informazione; `<10` non ha unità/LOQ | Rifiutare; test di regressione |
| **F. Somma 4/30 PFAS o somma di composti con unità/matrici miste senza definizione** | **Non difendibile:** composizione, isomeri, unità e limiti ignoti | Bloccare somme e aggregazioni |
| **G. Deduplicazione automatica delle righe Socrata** | **Non difendibile senza chiave/evidenza del publisher:** può perdere repliche legittime o nascondere errori | Preservare tutto; mostrare raw/distinct/max multiplicity |
| **H. Stesso nome/CAS = stessa identità o stessa concentrazione** | **Non difendibile:** identità ≠ comparabilità; CAS è solo sintassi; PFOA lineare ≠ PFOA totale; Endosulfan somma ≠ singolo isomero | Nessun join automatico; etichette integre; CAS nascosto finché non autorizzato |
| **I. Applicare D.Lgs. 102/2025/DWD a campioni 2013–2024 o dichiarare conformità da un campione** | **Non difendibile:** normativa non retroattiva; SQA-MA/CMA richiedono media annuale/sito | Separare le epoche; nessun flag di conformità |

**Conseguenze per la piattaforma.** Bloccati: analisi quantitative cross-matrix, sostituzioni, somme, trend, pivot/aggregazioni senza mapping, deduplicazione automatica, join chimico canonico, grafici di concentrazione condivisi, pubblicazione/ricerca di CAS RN e MTX 12.0 non autorizzati. Consentiti: categorie e conteggi raw, profili tecnici, indice lessicale source-scoped, pannelli separati per matrice/unità/epoca dopo approvazione.

## 6. Implicazioni implementative e di validazione

- Campi: `raw_row`, `empty_flag`, `qualifier` (`< LOQ`, `<10`, `(-)`, `nd`, `blank`, `numeric`), `unit`, `matrix` (corpo idrico vs matrice di campione separate), `compound_label`, `cas_claim`, `cas_syntax_status`, `period`, `legal_regime`, `lb`, `ub`, `n_raw`, `n_distinct`, `max_multiplicity`, `mapping_status`, `candidate_identity=null`, `approved_relationship=false`, `measurement_comparability=not_assessed`.
- Regole: nessun pivot/somma/conversione senza definizione sorgente + unità + matrice + LB/UB approvati; nessuna espansione di somme/isomeri; nessun uso di `sqama`/`sqacma` come LOQ; Socrata: registrare `rowsUpdatedAt`, `$order` e conteggi per le acquisizioni future; CAS visibile solo dopo autorizzazione legale.
- Test/fixture: `< LOQ`, `<10`, `(-)`, riga vuota, unità ng/L vs µg/L; somma 4/30 PFAS non calcolata; campione 2013 vs 2026 con regimi separati; FVG NO₂ 113.458 duplicati/max 45; Lombardia 39/89/4; CAS vuoto non mappato; `Matrice` non usata come matrice di campione; stesso testo in due scope → risultati distinti; check digit errato non diventa identità; nessun mapping approvato automaticamente.
- Nessuna approvazione automatica; fail-closed su licenze (CAS RN, MTX 12.0, unità/PDF laboratorio non mappati) e privacy.

## 7. Esempio visivo

**A. Qualificatori PFAS nelle acque prelevate ARPA Veneto (dati reali, 46 campi).**

| Stato cella | Conteggio | Visualizzazione ammessa | Sbagliato (solo per illustrare il rischio) |
|---|---:|---|---|
| `(-)` | 366.038 | Categoria distinta "non documentato/qualificatore sorgente" | Zero o missing |
| `< LOQ` | 7.831 | Categoria "sotto LOQ" con LOQ se disponibile; LB/UB solo dopo regola | Zero |
| `<10` | 24.476 | Categoria "sotto soglia 10 (unità/LOQ da chiarire)" | 10 o zero |
| Valore numerico | conteggio separato | Valore con unità e matrice; nessuna somma automatica | Somma con altre unità/matrici |
| Vuoto / riga vuota | 47.151 righe vuote nei fiumi (contesto) | "vacuo/non popolato", preservato | Zero o osservazione |

**B. Composizione sintetica di 100 celle PFAS (esempio sintetico, solo illustrativo) per mostrare l'effetto della coercizione.**

```text
Reale (categorie distinte)     │ 60 (-) ████████████████████████████  │ 20 <LOQ ██████████ │ 11 <10 █████ │ 9 val ████
Zero/missing (non difendibile) │ 91 "0/missing" █████████████████████████████████████████ │ 9 val ████
```
La seconda barra cancella la differenza fra qualificatore, sotto-soglia e assenza: non va usata.

**C. Identità vs comparabilità (matrice di esempio).**

| Confronto | Identità chimica | Comparabilità del risultato | Motivo |
|---|---|---|---|
| “PFOA totale (somma isomeri)” vs “PFOA lineare” (e analogamente PFOS lineare vs somma) | Non stabilita senza authority/edition | **No** | Definizione di residuo/gruppo e isomeri diverse |
| Endosulfan somma alfa+beta+solfato vs singolo componente | Non stabilita | **No** | La somma non si espande |
| Stesso CAS 7440-23-5 in due matrici/unità | Sintassi valida, identità non approvata | **No** automaticamente | Matrice, frazione, unità, metodo, periodo |
| Stessa etichetta in EFSA e ARPAV | Non stabilita | **No** | Scope e definizioni sorgente distinti |

## 8. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 16.204 righe; 7.831 `< LOQ`; 366.038 `(-)`; 113.458 duplicati; 637 CAS | Verifica documentale |
| Definizione documentata | SQA-MA/CMA; DWD Sum PFAS 0,10; D.Lgs. 102/2025 Sum 4 0,02; LOQ 1 ng/L | Norma / ISS / ARPAV |
| Scelta statistica | LB/UB, trattamento qualificatori, deduplica, aggregazione | Esperto + revisione umana |
| Giudizio scientifico | identità chimica, comparabilità, idoneità delle somme | Esperto di dominio |
| Decisione legale | licenza CAS RN, MTX 12.0, pubblicazione e ricerca | Responsabile umano / legale |

## Fonti principali

- ARPA Veneto pesticidi fiumi: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/fiumi-concentrazione-di-pesticidi ; laghi: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/laghi/laghi-concentrazione-di-pesticidi ; PFAS: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/concentrazione-di-sostanze-perfluoroalchiliche-pfas-nelle-acque-prelevate-da-arpav
- ARPA Lombardia `ixjj-e763`: https://www.dati.lombardia.it/api/views/ixjj-e763.json
- ARPA FVG acque sotterranee: https://www.dati.friuliveneziagiulia.it/d/wthn-aebz ; NO₂: https://www.dati.friuliveneziagiulia.it/d/ke9b-p6z2
- Socrata ORDER: https://dev.socrata.com/docs/queries/order.html ; row identifiers: https://dev.socrata.com/docs/row-identifiers
- EFSA PARAM 17.1: https://www.efsa.europa.eu/sites/default/files/2026-02/PARAM_17.1_chemAnalysis%20hierarchy.xlsx ; SSD2: https://doi.org/10.2903/j.efsa.2013.3424
- DWD 2020/2184: https://eur-lex.europa.eu/eli/dir/2020/2184/oj/eng ; EQS: https://eur-lex.europa.eu/eli/dir/2008/105/2013-09-13/eng ; D.Lgs. 18/2023: https://www.normattiva.it/ ; D.M. 260/2010: https://www.gazzettaufficiale.it/eli/id/2011/02/07/011G0035/sg
- CAS policy: https://www.cas.org/training/documentation/chemical-substances/cas-rn-verified-partner-program ; Common Chemistry: https://commonchemistry.cas.org/
- EFSA FoodEx2 MTX 12.0 (DCF v5): https://zenodo.org/records/4495166
