# Dossier 03 — Acque, fiumi e classificazioni ecologiche

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** ecologi acquatici e idrologi, responsabili del reporting WFD di ARPA Veneto/Lazio/Piemonte, ARPA Lombardia, ARPA FVG, ISS per le schede laghi, ARPA Veneto per il registro depuratori, autorità e ARPA Puglia per la balneazione, geoinformatici, legali/licensing.
> **Domande primarie:** `water-regional-classification-comparability` (#5), `water-lombardia-qualifiers-units-and-limits` (#6), `wastewater-register-scope-and-licence` (#12), `ws3-puglia-bathing-assessment-period` (#20). Per i qualificatori PFAS/pesticidi e il formato lungo FVG si veda il dossier 04; per privacy e licenze il dossier 08.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo | Conteggi e stato |
|---|---|---|---|
| `arpa-veneto-limeco` | ARPA Veneto; CSV, CC BY 4.0 | 2010–2025 | 5.111 righe fluviali; indicatore macrodescrittori nutrienti/ossigeno, **non** stato ecologico WFD completo |
| `arpa-veneto-acque-sotterranee-qualita-chimica-2025` | ARPA Veneto; CSV, CC BY 4.0 | 2025 | 291 righe; media annua vs D.Lgs. 30/2009 Allegato 3 (testo non verificato integralmente); distinto dallo stato chimico WFD |
| `arpa-lazio-fiumi-2021-2023`, `arpa-lazio-laghi-2021-2023`, `arpa-lazio-marino-costieri-2021-2023`, `arpa-lazio-acque-transizione-2021-2023`, `arpa-lazio-acque-sotterranee-2021-2023` | ARPA Lazio; CSV CKAN, CC BY 4.0 | 2021–2023, provvisorio | 110 fiumi, 14 laghi, 20 costieri, 6 transizione, 209 sotterranee (13 tutte nulle); etichette `ND` |
| `arpa-piemonte-classificazione-acqua` | ARPA Piemonte; ArcGIS `MapServer/2` | classificazioni 2014–2019 | 596 feature; licenza aperta non dichiarata nel servizio |
| `iss-lago-albano-2018-2019`, `iss-lago-bolsena-2019`, `iss-lago-trasimeno-2019`, `iss-lago-trasimeno-2020`, `iss-lago-vico-2005-2019` | ISS; schede laghi | 2005–2020 (per dataset) | Significato di tempo, profondità e unità del campione da chiarire; non comparabili con WFD senza revisione |
| `arpa-lombardia-acque-superficiali` (`ixjj-e763`) | ARPA Lombardia; Socrata, CC0 1.0 | 2016-01-07..2016-12-29 | 226.346 righe/31 colonne; 4 duplicati esatti |
| `arpa-fvg-acque-sotterranee` / `-superficiali-interne` / `-marino-costiere-transizione` / `-sedimenti` | ARPA FVG; Socrata, IODL 2.0 | serie storiche | 518.643 / 959.573 / 277.147 / 5.577 righe in formato lungo; unità miste |
| WISE WFD 2022 Italia (snapshot recuperato da AcquePulite) | EEA/WISE; snapshot read-only, wrapper metadata EEA/CC BY 4.0 | `cYear` 2022 | 6.876 record/16 campi; SHA-256 `73b4c6…`, 3.556.626 byte, snapshot ID `bd622283…`, upstream 2026-08-20T23:44:22.786Z; nessuna geometria |
| `arpa-veneto-depuratori-acque-reflue-urbane` | ARPA Veneto; CSV + GeoPortale `v_depuratori`, CC BY 3.0 Unported | gennaio 2024 | 454 righe/17 colonne; nessuna misura di performance |
| `arpa-puglia-balneazione-classificazione-2024` / `arpa-puglia-aree-balneazione` | Regione Puglia / ARPA Puglia Centro Regionale Mare; CSV + GeoJSON v1.0, CC BY 4.0 | pacchetto "Qualità 2024", pubblicato 18-11-2025; intestazione `QUALITÀ 2025` | CSV raw 999 righe/322 duplicati/6 colonne popolate; datastore 676 righe; GeoJSON 675 feature/9 proprietà; 674 match, 2 class ID e 1 geometria non abbinati |

## 3. Il problema metodologico

### 3.1 WISE WFD 2022 e definizioni ufficiali

La WFD (2000/60/EC, Allegato V §1.4.2) e le pagine EEA Freshwater stabiliscono: stato ecologico/potenziale distinto dallo stato chimico; **one-out-all-out** per lo stato ecologico; HMWB/AWB con "good potential" e non "good status"; categoria **Unknown** distinta; cicli RBMP di 6 anni; sostanze 34–45 considerate nello stato chimico solo dal 2027. La WISE Reporting Guidance 2022 (pp. 46–48, 59) e lo XSD `SWB_2022.xsd` definiscono codifiche 1–5/Unknown/Not applicable, assessment year `YYYY` o `YYYY--YYYY` (periodo di valutazione, non anno di monitoraggio), confidenza 0–3, stato chimico 2 Good/3 Failing/Unknown, `euSurfaceWaterBodyCode` = ISO2 + codice nazionale univoco (uguale al `thematicIdIdentifier` spaziale) e `naturalAWBHMWB` (1 non valido se non Natural).

**Snapshot recuperato.** Ecologico: 1=304, 2=2.669, 3=2.015, 4=1.007, 5=215, Unknown=666. Chimico: 2=5.346, 3=897, Unknown=633. Chimico senza uPBT: 2=5.685, 3=558, Unknown=633; differenza 339 corpi che falliscono con uPBT e sono buoni senza. Assessment years es. `2017--2019`, `2014--2019`; confidence Unknown/Low; `naturalAWBHMWB` "Natural water body". Il conteggio 6.876 corrisponde al Rapporto ISPRA 427/26 per i corpi fluviali (solo corroborazione nazionale). Problemi: `swChemicalStatusValueWithoutUPBT` **non è nello XSD SWB_2022**; la versione manifest AcquePulite `2022-v1.7-2024-07` differisce dalla v1.9 EEA (settembre 2025); il wrapper non è verificato byte-per-byte (endpoint EEA 403 il 2026-12-31); manca `wise-wfd-2022-it.geojson`.

### 3.2 Idrografia e associazione stazione–corpo idrico

Candidati idrografici: layer WISE WFD 2022 SurfaceWaterBodyLine (16), polygon (17), monitoring sites e centrelines; EEA WISE WFD Reference Spatial Datasets v1.9 (settembre 2025: `cYear` 2010/2016/2018/2022, 29 delivery 2019–2025, geometrie WGS84 non editate, possibili errori topologici/posizionali, CC BY 4.0); ECRINS 2012 (181.071 FEC, ~62 km², 1:250.000, CC BY 4.0, non corpi WFD); Copernicus EU-Hydro v1.3 (EPSG:3035, 1:30.000, MMU 1 ha, "Not yet validated", nessun ID WFD); MASE WFS `Aste_fluviali` (HTTP-only, metadati 2013 notConformant, licenza da verificare); ISPRA SGI/RNDT (WFS/GPKG 503, MapServer `sinacloud` solo polilinee Esri JSON); centrelines WISE opzionali e incomplete.

Regole WISE GIS v7.0.6: ogni sito di monitoraggio associato a **uno e un solo** corpo idrico; representative point interno al poligono o entro **200 m** da una linea; `featureOfInterestIdentifier` tematico con schema; preferire `euMonitoringSiteCode` a `eionetMonitoringSiteCode`; accuratezza adatta a 1:100.000; lifecycle `wiseEvolutionType` (creation, deletion, aggregation, splitting, change, changeCode, changeBothAggregationAndSplitting, changeExtendedArea/Depth, changeReducedArea/Depth, noChange, reactivation); stati identificatore valid-stable, valid-experimental, deprecated-superseded, deprecated-retired, invalid. Il limite di 200 m è una **regola di QC WISE**, non una soglia universale per abbinare stazioni EDH. AcquePulite usava 250 m accettati / 1.000 m review, raggruppava per NUTS + nome fiume e combinava ecologico/chimico in `wfd_status`: precedente da non adottare. La regola EDH proposta: **identificatore prima** (`euSurfaceWaterBodyCode` + versione + scheme), representative point, lifecycle; mai join per nome o coordinate; registro e candidato separati; nessuna inferenza di prossimità.

### 3.3 Comparabilità regionale

| Fonte | Schema / livello | Matrice | Periodo / stato | Comparabile con WFD 1–5? |
|---|---|---|---|---|
| WISE WFD 2022 | WFD ecologico/chimico | fiumi | 2022, assessment years | Sì, entro codifica WISE e Unknown distinto |
| ARPA Lazio 2021–23 | Etichette regionali WFD | fiumi, laghi, costieri, transizione, sotterranee | 2021–2023, **provvisorio**, `ND` | Solo dopo crosswalk esplicito per schema/matrice/livello/ciclo |
| ARPA Veneto LIMeco | Indicatore macrodescrittori nutrienti/ossigeno | fiumi | 2010–2025 | **No**: non è stato ecologico completo |
| ARPA Veneto acque sotterranee 2025 | Media annua vs D.Lgs. 30/2009 All. 3 | sotterranee | 2025 | No: distinto dallo stato chimico WFD |
| ARPA Piemonte Po | Classificazione regionale | bacino Po | 2014–2019 | Solo dopo crosswalk |
| ARPA Lombardia `ixjj-e763` | Dati analitici storici | acque superficiali | 2016 | No: misure, non classificazione |
| ARPA FVG long-format | Risultati analitici (CAS/parametro/unità) | sotterranee, superficiali, marino-costiere, sedimenti | serie storiche | No: misure, non classificazione; unità/matrici miste (dossier 04) |
| ARPA Veneto PFAS/pesticidi | Concentrazioni | acque superficiali/prelevate | 2010–2026 | No: misure; qualificatori non definiti (dossier 04) |
| Acqua potabile / balneazione / reflui | D.Lgs. 18/2023 e 102/2025; D.Lgs. 116/2008; UWWTD 91/271 | matrici diverse | periodi diversi | No: quadri normativi distinti, non classi WFD |

**ARPA Lombardia `ixjj-e763`.** 226.346 righe/31 colonne, 4 duplicati esatti; campi `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità e limiti. Le descrizioni colonne Socrata sono vuote; le pagine tematiche ARPA Lombardia definiscono SQA-MA come media aritmetica annuale, SQA-CMA come "mai superare nel sito" e il LOQ come `<`, ma **non** forniscono un dizionario dataset-specific. Il D.M. 260/2010 distingue SQA-MA/SQA-CMA (standard legali di qualità) dal LOQ analitico e stabilisce che un singolo campione non dimostra conformità. Le viste più recenti `ixjj-f553` e `kr6i-f553` non sono acquisite.

**Matrici e quadri normativi distinti.** Acque superficiali (WFD 2000/60/EC e D.M. 260/2010), acque sotterranee (D.Lgs. 30/2009), acqua potabile (D.Lgs. 18/2023 e D.Lgs. 102/2025; per i PFAS il dossier 04), acque di balneazione (Direttiva 2006/7/EC e D.Lgs. 116/2008), acque reflue urbane (UWWTD 91/271/EEC) e radioattività delle acque potabili (D.Lgs. 28/2016; dati Lazio nel dossier 02) sono quadri distinti: un valore di acqua potabile, balneazione o scarico non è una classe WFD e non va aggregato con essa.

**Regole di presentazione del contesto ambientale.** Mostrare small multiples per regione, matrice e periodo con legenda locale e etichette originali; `ND` e provvisorio come stati distinti (non buono/cattivo); nessuna scala colori nazionale unica, nessun conteggio pooled, nessuna aggregazione tra matrici; l'idrografia di contesto (ECRINS, EU-Hydro, MASE, ISPRA SGI) va tenuta separata dai corpi idrici WFD e dichiarata come non sostitutiva.

### 3.4 Registro depuratori ARPA Veneto

Il CSV di gennaio 2024 (454 righe/17 colonne, CC BY 3.0 Unported) contiene `SIT_ID`, `AE`, `stato`, `classificazione`, `corpo ricevente`, senza misure di performance. Il layer GeoPortale `v_depuratori` aggiunge impianti attivi/cessati e vasche Imhoff con `sit_id`, x/y WGS, `gbo`, denominazione, indirizzo, comune, provincia, `dep_classificaz_dp`, `classe`, `abitan_equiv`, `trattliqautor`, `trattliqcomun`, `stato`, `sit_georef`, `erroregeo_*`. La relazione CSV–layer non è documentata; il nome risorsa dice "anno 2023" mentre la pagina parla di gennaio 2024; esiste un indicatore di conformità ARPAV separato basato su AE. La UWWTD 91/271/EEC (art. 2: 1 p.e. = 60 g BOD5/giorno, carico massimo medio settimanale entrante esclusi eventi anomali; art. 15/ReportNet: carico generato, tassi di collettamento, `uwwCapacity` di progetto in p.e., `uwwLoadEntering`, flag trattamento) e il recast 2024/3019 (in vigore 1-1-2025, recepimento 31-7-2027, abrogazione 91/271 1-8-2027, non retroattivo al gennaio 2024) non trasformano il registro in una misura di performance; `abitan_equiv` non è automaticamente carico o capacità.

### 3.5 Balneazione Puglia

Il pacchetto CKAN "Classificazione … Qualità 2024" è pubblicato il 18 novembre 2025 (descrizione D.Lgs. 116/2008 art. 7(c), quadriennio 2021–2024), ma il CSV ha intestazione `QUALITÀ 2025`; il datastore ha 676 righe senza dizionario; il file raw ha 999 righe/322 duplicati/6 colonne popolate. Il GeoJSON ha 675 feature/9 proprietà/versione `OGC:CRS84`/v1.0; 674 match, 2 class ID non abbinati, 1 geometria non abbinata. La guida API (Rev 09/10/2023) indica mesi 4–9 e `version` = "versione del tracciato dati"; PugliaSalute indica stagione 1 maggio–30 settembre e campionamento ARPA 1 aprile–30 settembre. La Direttiva 2006/7/EC e il D.Lgs. 116/2008 prevedono valutazione di default corrente + 3 precedenti (quadriennio), opzione di usare solo le 3 precedenti con notifica preventiva alla Commissione non più spesso di ogni 5 anni, ≥16 campioni (12 casi speciali; ≥8 se stagione ≤8 settimane), classi eccellente/buona/sufficiente/scarsa, soglie 90°–95° percentile acque interne/costiere. Il conflitto 2024/2025 e la geometria non sono riconciliati.

### 3.6 Documentazione autorevole, già chiaro e incerto

**Documentazione.** WFD 2000/60/EC e direttive EQS; EEA Freshwater; WISE WFD Reporting Guidance 2022 (pp. 46–48, 59); XSD `SWB_2022.xsd`; WISE GIS Guidance v7.0.6 (200 m, lifecycle); EEA WISE WFD Reference Spatial Datasets v1.9; ISPRA Rapporto 427/26; D.M. 260/2010 e D.Lgs. 152/2006; pagine/CKAN di ARPA Veneto, Lazio, Piemonte, Lombardia, FVG; UWWTD 91/271/EEC, recast 2024/3019; Direttiva 2006/7/EC e D.Lgs. 116/2008; documentazione ISS sui laghi.

**Già chiaro.** Significato WFD di stato ecologico/potenziale e chimico, one-out-all-out, HMWB/AWB, Unknown distinto, assessment year e confidenza; LIMeco non è stato ecologico completo; Lazio 2021–23 è provvisorio con `ND`; Lombardia 2016 è dato analitico storico; il registro depuratori ARPAV è amministrativo e CC BY 3.0; il conflitto 2024/2025 della balneazione Puglia; la regola WISE dei 200 m è QC.

**Incerto.** Crosswalk etichetta-regione → classe WFD; significato di `ND`/provvisorio e confidenza; metodo LIMeco e D.Lgs. 30/2009; dizionario `ixjj-e763` e 4 duplicati; campi/relazione CSV-layer ARPAV; stagione/versione geometria e casi non abbinati Puglia; derivazione di `swChemicalStatusValueWithoutUPBT` e versione v1.7 vs v1.9; contenuto delle schede ISS lago.

## 4. Domande per gli esperti

1. **Ecologo acquatico / ARPA WFD.** *"Which regional status labels are semantically equivalent to WFD classes, and under what conditions?"*
2. **Ecologo acquatico / ARPA Lazio, Veneto, Piemonte, ISS.** *"How should provisional and missing (ND) classifications be visualised?"* Per Lazio 2021–23 e Veneto LIMeco/acque sotterranee, quali etichette condividono schema, matrice, livello e ciclo WFD? Per una scheda ISS lago, cosa significano tempo, profondità e unità del campione?
3. **ARPA Lombardia / chimico analitico / statistico.** *"What do Lombardia sign, normalization and limit fields mean for censored or qualified results?"* Fornire un dizionario di campo per `ixjj-e763` con esempi di `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, unità e limiti; indicare se un valore è `<LOQ`, non rilevato o conforme/non conforme e chiarire i 4 duplicati.
4. **ARPA Veneto / specialista depurazione / legale.** *"Which register fields can legitimately support service-coverage or treatment-performance visualisations?"* Definire `SIT_ID`, `AE`, `stato`, `classificazione`, `abitan_equiv`, `trattliqautor`/`trattliqcomun`, `dep_classificaz_dp`, `classe`, relazione CSV–layer e licenza esatta; confermare che il registro non misura performance/conformità.
5. **Regione/ARPA Puglia (balneazione).** *"What season, evaluation window, publication date and geometry version apply to this distribution?"* Il file 999 righe/322 duplicati e il GeoJSON 675 feature v1.0 sono la stessa release? La stagione è 2024 o 2025?
6. **Regione/ARPA Puglia (casi non abbinati).** *"For one unmatched class ID, is there an authoritative replacement, omission or scope explanation?"*
7. **EEA WISE / EEA SDI.** Da dove deriva `swChemicalStatusValueWithoutUPBT` (lista sostanze e versione)? Lo snapshot `2022-v1.7-2024-07` corrisponde byte-per-byte a una release EEA o alla v1.9 (settembre 2025)? Cosa significano confidence Unknown/Low e l'assenza di geometria nel baseline?
8. **Geoinformatico / WISE GIS.** Per l'associazione stazione–corpo idrico: come applicare identificatore, representative point, lifecycle e `wiseEvolutionType`? Il limite di 200 m resta regola di QC WISE e non soglia EDH? Quale idrografia usare tra WISE lines, ECRINS, EU-Hydro, MASE e ISPRA SGI, e con quali limiti dichiarati?

## 5. Alternative scientificamente legittime e non difendibili

| Alternativa | Condizioni e limiti | Conseguenze |
|---|---|---|
| **A. Pannelli separati per regione/matrice/periodo con legenda locale** (fallback sicuro) | Etichette originali, `scheme`, `matrix`, `assessment_period`, `confidence`, `provisional`, `label_raw` separati; `ND` e provvisorio come stati neutri; nessun conteggio pooled | Mappa/atlante multi-pannello possibile; confronti interregionali bloccati |
| **B. Scala WFD comune** | Solo dopo crosswalk approvato e verificato per schema/matrice/livello/ciclo; nessuna forzatura di `ND` | Possibile dopo revisione; richiede test e documentazione |
| **C. LIMeco come indicatore separato** | Mostrato come indicatore nutrienti/ossigeno con legenda propria, non come stato ecologico | Pannello dedicato; nessuna mappa WFD aggregata |
| **D. Mappare LIMeco su WFD / scala colori unica / somma tra matrici** | **Non difendibile / solo per illustrare il rischio:** LIMeco non è stato ecologico completo, `ND` non è buono/cattivo | Rifiutare; test di regressione |
| **E. Wastewater: registro amministrativo descrittivo** | Campi grezzi, stato e classificazione solo dopo definizioni; CC BY 3.0 separato; nessun indicatore derivato di performance/copertura | Scheda registro possibile; rating e mappe di conformità bloccati |
| **F. `abitan_equiv` = carico in ingresso / `uwwCapacity` o conformità dal registro** | **Non difendibile:** definizioni assenti e UWWTD distinta | Rifiutare |
| **G. Balneazione: claim separati (slug 2024, header 2025, v1.0, data pubblicazione)** | Nessun overlay né promozione d'anno; ledger match/unmatched/duplicati | Metadati e tabella classi senza geometria possibile; overlay bloccato |
| **H. Classe 2021–2024 come stagione singola / ID sostitutivo inventato** | **Non difendibile:** il quadriennio è finestra di valutazione; manca autorità per il rimpiazzo | Rifiutare |
| **I. Join stazione–corpo idrico per nome fiume o soglia metrica arbitraria** | **Non difendibile:** la regola WISE è QC a 200 m; il nome non è identificatore | Usare `euSurfaceWaterBodyCode` + versione; candidati separati; nessuna attribuzione automatica |

**Conseguenze per la piattaforma.** Bloccati: confronti interregionali e classifiche comuni, conteggi pooled, overlay interregionali, conversione/confronto di concentrazioni Lombardia, mappe di performance/conformità dei depuratori, overlay delle classi balneari e conclusioni di stagione. Consentiti: pannelli separati per regione/matrice/periodo con legenda locale, profilo tecnico e conteggi raw, scheda registro depuratori, metadati separati della balneazione, fonte con attribuzione.

## 6. Implicazioni implementative e di validazione

- Campi: `scheme`, `matrix`, `assessment_period`, `confidence`, `provisional`, `label_raw`, `water_body_code` (+ `code_version`), `monitoring_site_code` (preferire `euMonitoringSiteCode`), `feature_of_interest`, `wise_evolution_type`, `identifier_status`, `representative_point`, `candidate_status`; per Lombardia `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `segno`, `sqama`, `sqacma`, unità/limiti e `parse_status`; per wastewater `SIT_ID`, `AE`, `stato`, `classificazione`, `abitan_equiv`, `trattliq*` come campi separati, licenza `CC-BY-3.0`.
- Regole: nessuna mappatura automatica a 1–5; `ND`/provvisorio non diventano buono/cattivo; nessuna aggregazione tra matrici; nessun `sqama`/`sqacma` usato come LOQ; nessuna conformità da singolo campione; nessun overlay balneazione; CC BY 3.0 distinto da 4.0.
- Test/fixture: WISE 304/2.669/2.015/1.007/215/666, 5.346/897/633, 5.685/558/633, 339; LIMeco ≠ WFD; Lazio provvisorio vs WISE 2022; matrice distinta; Lombardia `<`/segno/testo/normalizzato e 4 duplicati; wastewater 454 righe, CC BY 3.0, `abitan_equiv` non capacità; balneazione MOLO/IT016110002001/eccellente con slug 2024 e header `QUALITÀ 2025`, 999/322/675/674/2/1; stazione 200 m QC vs join separati.
- Nessuna approvazione automatica; fail-closed su licenze (Piemonte MapServer, WISE wrapper) e privacy (indirizzi/coordinate impianti, geometrie balneari).

## 7. Esempi visivi

**A. LIMeco vs WFD: stessa legenda? No (dati reali; tabella).**

| Etichetta sorgente | Cosa misura | Mappa su classe WFD 1–5? | Visualizzazione ammessa |
|---|---|---|---|
| LIMeco ARPAV (5.111 righe, 2010–2025) | Macrodescrittori nutrienti/ossigeno nei corsi d'acqua | **No** — indicatore parziale | Pannello LIMeco con legenda locale |
| Lazio 2021–23 `ND` / provvisorio | Valutazione provvisoria regionale | **No** senza crosswalk | Stato "ND/provvisorio" neutro, separato |
| WISE 2022 Unknown=666 | Categoria WISE distinta | Unknown ≠ buono/cattivo | Simbolo/etichetta "Unknown" |
| WISE 2022 ecologico 304/2.669/2.015/1.007/215 | Stato/potenziale WFD 1–5 | Sì, con codifica WISE | Scala WFD con Unknown separato |

**B. Schema di mappa: separare ecologico, chimico e senza uPBT (schema illustrativo; conteggi reali dello snapshot).**

```text
CORRETTO (pannelli separati)               NON DIFENDIBILE / solo per illustrare il rischio
┌──────────────┬──────────────┐            ┌──────────────────────────────┐
│ Ecologico    │ Chimico      │            │  "wfd_status" combinato      │
│ 1..5/Unknown │ 2/3/Unknown  │            │  ecologico + chimico +       │
│ 304/2669/... │ 5346/897/633 │            │  senza uPBT → un solo colore │
└──────────────┴──────────────┘            └──────────────────────────────┘
┌──────────────┐  (senza uPBT: 5685/558/633; 339 corpi differiscono)
│ Senza uPBT   │  campo non presente in SWB_2022 → da chiarire con EEA
└──────────────┘
```

**C. Associazione stazione–corpo idrico: identificatore vs soglia (schema illustrativo).**

| Candidato | Evidenza | Esito |
|---|---|---|
| `euSurfaceWaterBodyCode` + versione + representative point/lifecycle | Regola WISE GIS (200 m è QC) | Candidato tracciabile, se identificatore coerente |
| Stazione entro 200 m da linea, senza codice | Vicinanza geometrica | Solo candidato da revisionare, non join |
| Stazione a 250/1.000 m (stile AcquePulite) | Soglia non WISE | **Non difendibile** come regola universale |
| Match per nome fiume pulito | Nome non univoco | **Non difendibile** |

**D. Balneazione Puglia: stagione e release incoerenti (dati reali).**

| Claim | Valore | Trattamento |
|---|---|---|
| Slug pacchetto CKAN | Qualità 2024 | Conservato come claim datato |
| Data pubblicazione | 18-11-2025 | Conservata |
| Intestazione CSV | `QUALITÀ 2025` | Conservata separatamente |
| GeoJSON | v1.0, 675 feature | Conservato; nessun overlay finché non confermato |
| Match | 674 / 675; 2 class ID + 1 geometria non abbinati | Ledger esplicito; nessun ID sostitutivo |

## 8. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 6.876 record; 304/2.669/2.015/1.007/215/666; 454 righe; 999/322/675 | Verifica documentale |
| Definizione documentata | one-out-all-out; 1–5/Unknown; assessment year; 1 p.e. = 60 g BOD5/giorno; stagione balneare | WFD/EEA/norma |
| Scelta statistica | crosswalk, aggregazioni, denominatori, soglie di join | Esperto + revisione umana |
| Giudizio scientifico | equivalenza semantica etichette; idoneità LIMeco; rappresentatività | Esperto di dominio |
| Decisione legale | licenza layer Piemonte/EEA, CC BY 3.0, privacy indirizzi/geometrie | Responsabile umano / legale |

## Fonti principali

- WFD 2000/60/EC e direttive EQS: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32000L0060
- EEA Freshwater: https://water.europa.eu/freshwater
- WISE WFD Reporting Guidance 2022: https://cdr.eionet.europa.eu/help/WFD/WFD_715_2022/Guidance%20documents/WFD%20Descriptive%20Reporting%20Guidance.pdf
- WISE WFD XSD: https://dd.eionet.europa.eu/schema/WFD2022/SWB_2022.xsd/view
- WISE GIS Guidance: https://cdr.eionet.europa.eu/help/WFD/WFD_780_2022/GISGuidance/WISE_GIS_Guidance.pdf
- EEA WISE WFD Reference Spatial Datasets v1.9: https://sdi.eea.europa.eu/catalogue/api/records/effd82dc-31cb-4bb6-8d8b-572322c124a2/attachments/WISE_WFD_ReferenceSpatialDataSets_2025-09%20v1.9.pdf
- ISPRA Rapporto 427/26: https://www.isprambiente.gov.it/files2026/pubblicazioni/rapporti/rapporto-427_26.pdf
- D.M. 260/2010: https://www.gazzettaufficiale.it/eli/id/2011/02/07/011G0035/sg ; D.Lgs. 152/2006: https://www.normattiva.it/
- ARPA Veneto LIMeco: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/limeco-livello-di-inquinamento-espresso-dai-macrodescrittori-per-lo-stato-ecologico-dei-corsi-dacqua
- ARPA Lazio fiumi: https://dati.lazio.it/dataset/stato-ecologico-e-stato-chimico-dei-corpi-idrici-di-acque-fluviali
- ARPA Veneto depuratori: https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/elenco-depuratori-pubblici
- Puglia balneazione: https://dati.puglia.it/v2/dataset/classificazione-delle-acque-di-balneazione-per-la-stagione-balneare-qualita-2024/risorsa/20b0381b-7356-4fd3-b369-e5a659dd56bb
- Direttiva 2006/7/EC: https://eur-lex.europa.eu/eli/dir/2006/7/2014-01-01 ; UWWTD 91/271: https://eur-lex.europa.eu/eli/dir/1991/271/oj/eng ; recast 2024/3019: https://eur-lex.europa.eu/eli/dir/2024/3019/oj/eng
- AcquePulite (riferimento read-only): https://github.com/theRAGEhero/acquepulite
