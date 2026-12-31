# Dossier 02 — Monitoraggio atmosferico

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** gestori dei dati EEA Air Quality/Eionet, ARPA regionali e Comuni editori, scienziati dell'atmosfera, statistici del monitoraggio, geoinformatici.
> **Domande primarie:** `air-eea-coverage` (#3), `air-national-eea-units-and-sentinels` (#7), `lazio-air-network-and-drinking-water-scope` (#11, parte aria e radioattività; per contesto acque e privacy si vedano i dossier 03 e 08), `puglia-air-duplicate-rows` (#14), `ws3-grins-variable-support` (#17), `ws3-toscana-sensor-publication-scope` (#19).

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo | Conteggi e stato |
|---|---|---|---|
| `eea-air-quality` | EEA Air Quality Download Service; E1a validato, CC BY 4.0; pilota Roma NO2 | 2024-01-01T00:00Z–2024-01-02T00:00Z (filtro richiesto, ora) | 312 record in 13 file Parquet; il summary non filtrato ne riporta 14 |
| `eea-air-quality-it-2024-01` | EEA; estratto nazionale E1a, gennaio 2024 | gennaio 2024 | 1.352.057 righe/12 colonne; 88.974 negativi di cui 87.663 `-9999`; unità `ug.m-3` 1.212.713 / `mg.m-3` 139.344; validity 1, -1, 2, 3, -99; verification tutti 1 |
| `arpa-puglia-qualita-aria-2023-01` … `-12` | ARPA Puglia (Direzione Scientifica Centro Regionale Aria / UOS Sistemi Informativi); CKAN mensile, CC BY 4.0; validazione giornaliera non definitiva/revisabile; versione N/A | 2023 | 258.055 righe/131.035 duplicati nel complesso; gennaio 21.917 righe/10.788 distinte/11.129 duplicate/max 11 (Taranto CISI CO); body CSV con Content-Type `application/json` |
| `arpa-lazio-rete-monitoraggio-aria-2024` | ARPA Lazio; CKAN `arpaaria2024.csv` | 2024 (registro) | 54 stazioni/9 colonne, nessuna osservazione; pacchetto CKAN "Nessuna licenza trovata", risorsa 2024 CC BY 4.0, risorsa 2023 Pubblico Dominio |
| `arpa-lazio-radioattivita-acque-potabili-2024` | ARPA Lazio; CSV 2024 (byte Latin-1) | marzo–dicembre 2024 | 392 righe/21 colonne; 13 radionuclidi; `MAR` con `<` in 13 righe; incertezza vuota; 5 zone vs 117 codici; codice matrice 181; licenza conflittuale (pagina assente / 2022 pubblico dominio / CKAN `cc-by4`) |
| `arpa-toscana-qualita-aria-2025-02` … `-06` | Comune di Monsummano Terme (organization CKAN C_f384), non ARPAT; licenza generica `cc-by` senza versione | febbraio–giugno 2025 | 5 risorse mensili; febbraio 2.679 righe/8 colonne; 15 minuti; giugno termina il 3 giugno; maggio/giugno "NON validati dal Sistema Regionale" |
| `grins-aqclim-2013-2014` … `-2023` | GRINS (Zenodo 17605148 v2.0.3; Scientific Data 13:1491, DOI 10.1038/s41597-026-07712-3); CC BY 4.0 | 2013–2023 | 744 stazioni, 4.017 giorni, 2.988.648 righe; 48 colonne AQ + 9 CL; `AQ_mean_NO2` 898.834 `NA`/2.089.814 finiti; `AQ_mean_NH3` 2.986.930 `NA`/1.718 finiti; companion incertezza non acquisito |

## 3. Il problema metodologico

Sei problemi distinti si intrecciano:

1. **Copertura EEA.** Il servizio Summary/List of URLs **ignora i filtri** `datetime` e `aggregationType`; ogni Parquet è una serie completa per *sampling point*. Il conteggio del summary non è quindi un denominatore di copertura. Il layer stazioni EEA ha 8 campi e **nessuna data di attività**. I criteri EEA (6 giugno 2024) indicano >75% di dati validi/anno in generale, 13% per benzene/BaP/metalli/PM casuale, minimo 90% per la compliance, con stazioni sotto copertura elencate.
2. **Unità, sentinelle e flag.** L'estratto nazionale mescola `ug.m-3` e `mg.m-3`; contiene 88.974 valori negativi (87.663 `-9999`; nel 2023 90.172/88.536) e più codici validity. Il vocabolario Eionet documenta i codici inquinante (1 SO2, 5 PM10, 7 O3, 8 NO2, 10 CO, 20 benzene, 6001 PM2.5) e le unità (`ug.m-3` = µg/m³, `mg.m-3` = mg/m³). La IPR Guidance 2.0.1 (2018, Annex II E pts 12–13, §E(3) p. 49) e la direttiva 2011/850/UE definiscono validity 1 valido, 2 valido sotto DL, 3 sostituito 0,5×DL, -99 manutenzione/calibrazione non valido, -1 altro/mancante non valido; verification 1/2/3; i negativi ≥ −DL sono accettati con validity 2, quelli < −DL scartati; un PM continuo negativo può essere fisico (validity 2). **`-9999` non è documentato nelle fonti ufficiali esaminate** (solo `-999` come sentinella di cancellazione) e **`DataCapture` null non è dichiarato esplicitamente** (esempio ufficiale orario vuoto): non va letto come 0%. La Direttiva 2024/2881 ha disposizioni chiave dal 12 dicembre 2026 e non è retroattiva.
3. **Duplicati Puglia e FVG.** Puglia 2023: 21.917 righe/10.788 distinte/11.129 duplicate/max 11 a gennaio; il pacchetto CKAN è owner ARPA Puglia Direzione Scientifica Centro Regionale Aria, mensile, CC BY 4.0, con validazione giornaliera non definitiva/revisabile e versione N/A; la guida API elenca campi (`eionet_concept_uri`, `value null`, `unit`, …) ma non una chiave univoca, regole duplicati, flag di validità o Content-Type. FVG NO2 (dossier 04): 113.458 duplicati esatti su 311.169, max 45.
4. **Registro Lazio.** Il CSV 2024 è un registro di 54 stazioni, non osservazioni; il report 2024 parla di 55 stazioni di rete, 41 nel programma regionale, 14 escluse, 45 fisse pianificate con 4 da sistemare, spostamento Santa Marinella→Santa Severa, Tarquinia non operativa, interruzione Fiumaretta agosto 2024 e 53 localizzazioni attive.
5. **Sensori Toscana e griglia GRINS.** Le risorse 2025 sono del Comune di Monsummano Terme, a 15 minuti, con campi `PM2.5, PM10, AQI, CO2, Temp.Sens., Hum.Sens.`; maggio/giugno non validati, giugno termina il 3 giugno, metadati di maggio descrivono un riassunto giornaliero (mismatch), ID pacchetto live `df8d334b-1a5d-4daf-8da9-cb7036087a34` vs ID registrato nel profilo `…b9b9…`. Non sono rete ARPAT. ARPAT pubblica una pagina oraria validata 2008–2025; le note legali ARPAT riguardano l'accesso ambientale (D.Lgs. 195/2005), non una licenza aperta, mentre Open Data è IODL 2.0 e il report 2024 è CC BY-NC-SA 4.0. GRINS: la griglia 744×4.017 è completa ma non prova osservazione; gap orari imputati con local-level model + Kalman smoother; >5 ore mancanti consecutive rendono il giorno mancante; outlier estremi e validity -99/-1 posti a mancante; unità CO in conflitto (mg/m³ nell'articolo, µg/m³ nella caption Zenodo); `NA` non definito; companion incertezza `GRINS_AQCLIM_imputation_uncertainty.csv` non acquisito (cap 250 MiB; `sd_` zero/NaN/positivo; ~47% station-days esclusi).
6. **Radioattività acque potabili Lazio.** Il CSV 2024 usa byte Latin-1 e ha 392 righe/21 colonne, 13 radionuclidi (T-ALFA, T-BETA, Rn-222, Ra-226, Ra-228, U-238, Pb-210, Co-60, Cs-134, Cs-137, Am-241, I-131, K-40). La legenda dice che `MAR` è la "Minima attività rilevabile" e che `<` è inserito se il valore è ≤ MAR; in 13 righe la colonna MAR contiene `<` e sotto `Attività specifica` compare un numero che sembra il limite di rilevazione (0,044 T-ALFA; 0,17 T-BETA; 0,002 Co-60), ma la legenda non lo dichiara; l'incertezza è vuota; 5 zone vs 117 codici; il codice matrice è 181. La pagina/dataset ha licenza conflittuale e contiene indirizzi/zone/coordinate. Quadro: D.Lgs. 28/2016 Allegato I (radon 100 Bq/L, trizio 100, dose 0,10 mSv) e Allegato III (screening alpha 0,1, beta 0,5 Bq/L, ISO 11929, k=1,96); WHO 2018 (dose indicativa 0,1 mSv/anno; alpha 0,5/beta 1 Bq/L; radon 100–1000 possibile) non è legge italiana. Un singolo campione non dimostra conformità; privacy e pubblicazione sono trattate nel dossier 08.

## 4. Esempi dai dati reali

- Pilota Roma: 312 record in 13 Parquet contro 14 righe del summary; l'estratto gennaio 2024 ha 1.352.057 righe.
- Nel gennaio 2024: 87.663 celle `-9999`, 1.212.713 righe in `ug.m-3` e 139.344 in `mg.m-3`; validity -1 e -99 presenti insieme a 1/2/3.
- Puglia gennaio: 11.129 righe duplicate; Taranto CISI CO ripetuto fino a 11 volte a inizio gennaio; risposta CSV con body `application/json` e senza `Content-Length`.
- Lazio: 54 righe nel CSV vs 55 stazioni nel report vs 53 localizzazioni attive; pacchetto senza licenza e risorsa CC BY 4.0.
- Toscana: 5 risorse febbraio–giugno 2025, 15 minuti; giugno si ferma al 3; `VALIDITA'` 1/0, `NaN`, ZIP in latin-1.
- GRINS: `AQ_mean_NO2` 898.834 `NA` su 2.988.648; `AQ_mean_NH3` 2.986.930 `NA`; STA.IT0063A Piombino NO2 117 `NA`/3.900 finiti e NH3 4.017 `NA`; 0 corrispondenze letterali su 1.821 token tra sampling point EEA e stazioni GRINS; 41 discrepanze codice/geometria e 2 punti fuori dai confini 2026 (dettaglio nel dossier 06).

## 5. Documentazione autorevole disponibile

**Fonti primarie.** EEA *How to use Air Quality Downloads* (maggio 2026, pp. 7–9 e 14): comportamento di Summary/List of URLs, Parquet per sampling point, campi, limiti di estrazione, E1a validato vs E2a real-time. EEA eReporting Guide schema 5.02, Submission procedures 2024 §6.8 (`-999` con validity -1) e AURA Data Aggregation Guide 0.1. IPR Guidance 2.0.1, vocabolari Eionet (pollutant, validity, primaryObservation, unità), direttive 2011/850/UE, 2008/50/CE e 2024/2881. Criteri EEA sulle stazioni (6 giugno 2024) e layer stazioni. Documentazione GRINS (Zenodo 17605148, articolo, repository). Pagine e metadati CKAN di Puglia, Lazio, Toscana e ARPAT.

**Già chiaro.** Filtri ignorati dal summary; struttura e limiti dei Parquet; codici inquinante/unità/validity/verification e trattamento dei negativi rispetto a −DL; assenza di date di attività nel layer stazioni; conteggi e duplicati; ownership municipale delle risorse Toscana; definizioni e limiti della griglia GRINS.

**Incerto.** Perché 13 vs 14 file nel pilota; filtri esatti del summary; attività e denominatori per gennaio 2024; significato di `-9999` per inquinante/unità/statistica; `DataCapture` null; combinazioni ammesse per mappe/trend; causa dei duplicati Puglia; chiave univoca e statistica temporale; riconciliazione 54/55/53; significato di `<` in `MAR` e del numero sotto `Attività specifica`, incertezza vuota, 5 zone vs 117 codici; operatore, statistiche, fuso, validazione e licenza Toscana; unità CO, `NA`, fuso/giorno, altitudine, `Area comune` e accuratezza registro GRINS; accesso al companion di incertezza.

## 6. Domande per gli esperti

1. **EEA Air Quality team (copertura).** *"What minimum station and period metadata are required before visualising EEA air extracts as monitoring coverage?"* Quali filtri applicano esattamente Summary/List of URLs rispetto al download? Quali date di attività/supporto e denominatori esistono per le stazioni del gennaio 2024? `DataCapture` null significa dato mancante, 0% o non applicabile?
2. **EEA e chimico atmosferico (sentinelle e flag).** *"What are the valid physical ranges and sentinel/validity-code semantics for EEA E1a pollutants and units?"* *"Which validity and verification flag combinations are suitable for maps and trend visuals?"* `-9999` è un sentinel non valido o un valore fisico, per quali inquinanti/unità? `DataCapture` null è ammesso e significa 0% o dato assente?
3. **ARPA Puglia UOS Sistemi Informativi / Centro Regionale Aria.** *"Are repeated rows in the Puglia monthly air-quality endpoint genuine repeated records or an API export artifact?"* Qual è la chiave univoca e il meccanismo di ripetizione (max 11 a Taranto CISI CO)? Quali unità, statistica temporale, validità e revisione si applicano a `value null` e alle righe? Perché il body è `application/json` su contenuto CSV?
4. **ARPA Lazio (rete aria e radioattività).** *"What does the Lazio air station registry imply about active network coverage in 2024?"* Quali stazioni erano attive e in quale data, e come si riconciliano 54, 55 e 53? Quale licenza si applica (pacchetto vs risorsa) e quali restrizioni privacy valgono per coordinate/indirizzi? *"What quality and uncertainty fields are required before visualising drinking-water radioactivity results?"* Cosa significa `<` nella colonna `MAR` e il numero sotto `Attività specifica`? Quali zone/codici e incertezze sono associati, e quali restrizioni privacy si applicano a indirizzi, coordinate e zone?
5. **GRINS (supporto variabili e incertezza).** *"For a named AQ or CL field, what are units, daily statistic/time convention, non-value lexemes, and flags for modelled or imputed values?"* *"For one literal NA and one populated day, what evidence separates availability from eligibility and what uncertainty is mandatory?"* Chiarire il conflitto unità CO, il significato di `NA`, il fuso/giorno, l'altitudine, `Area comune`, la data/accuratezza del registro e l'accesso al companion di incertezza.
6. **Comune di Monsummano Terme / ARPAT / legale.** *"Who published and operated each resource and what measurement statistic, time convention and validation process apply?"* *"Which periods were expected, why is June partial, and which documentation states the exact resource licence?"* Confermare l'ID pacchetto (live vs profilo), la relazione con ARPAT e se la licenza è CC BY 4.0 o un'altra versione.
7. **EEA / GRINS (identità stazione).** Con quali metadati (codice, coordinate, data di riferimento, accuratezza, storia di ricollocazione) si può stabilire o escludere una corrispondenza tra sampling point EEA, stazione GRINS e stazione regionale? Il match letterale 0/1.821 è solo un'assenza di token o indica identità distinte?
8. **Tutti i produttori (gate di rilasciabilità).** Quali combinazioni di flag, unità, validazione, incertezza e date di attività devono essere approvate e versionate prima di pubblicare mappe, trend o affermazioni di copertura? Come vanno mostrati i casi esclusi e le stazioni sotto copertura EEA?

## 7. Alternative scientificamente legittime e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Source inspection / bounded extract** (fallback sicuro) | Mostrare finestra richiesta, data di download, versione, record e stazioni restituiti, missingness; nessuna affermazione di copertura; stazione come identità distinta | Mappe/trend bloccati; metadati e schede di disponibilità tecnica possibili |
| **B. Mappa/stazione con flag sorgente** | Solo dopo regola su unità, validity/verification, `DataCapture`, sentinelle e date di attività; mostrare flag e denominatori; mai sommare unità diverse | Dopo approvazione: mappa per singolo inquinante/unità con legenda e flag; trend solo con regola approvata |
| **C. Copertura dichiarata** | Richiede denominatori di stazioni attive, criteri EEA, dati di attività e test di missing interval vs unrequested interval | Possibile solo con evidenza del publisher; altrimenti bloccata |
| **D. Grafico `-9999` come concentrazione** | **Non difendibile / solo per illustrare il rischio:** valore sentinella non documentato, non fisico | Va rifiutato; il controllo deve impedire il plot |
| **E. `DataCapture` null = 0%** | **Non difendibile:** null non è dichiarato come 0 | Deve restare "assente/non interpretato" |
| **F. Somma `ug.m-3` + `mg.m-3` senza conversione** | **Non difendibile:** unità diverse, conversione non approvata | Nessuna aggregazione cross-unit/pollutant |
| **G. Deduplicare Puglia/FVG o trattare duplicati come osservazioni indipendenti** | **Non difendibile senza chiave del publisher** | Preservare tutte le righe; mostrare raw/distinct/max multiplicity; nessuna statistica pesata |
| **H. Sensori Toscana come rete regolamentata/validata o giugno come mese completo** | **Non difendibile:** owner comunale, "NON validati", giugno termina il 3 | Solo metadati/scope; nessun badge di validazione né serie regolamentata |
| **I. Griglia GRINS completa = osservazioni complete** | **Non difendibile:** griglia, token `NA` e imputazione non equivalgono a osservazione | Solo tabella di disponibilità tecnica; `eligible_values=null`; nessuna serie giornaliera |
| **J. Radioattività Lazio: preservare byte Latin-1, qualifier `<`, incertezza vuota distinta; nessun flag di conformità; sopprimere indirizzi/zone/coordinate** | Solo con metadati di qualità/incertezza e decisione privacy; `<` non diventa numero; un singolo campione non è conformità | Scheda descrittiva/aggregata possibile; trend, mappa di conformità e dettaglio localizzativo bloccati |
| **K. Trattare `<` in `MAR` come numero, incertezza vuota come zero, o dichiarare conformità da 392 righe** | **Non difendibile:** la legenda non dichiara il numero sotto `Attività specifica`; incertezza assente ≠ zero | Rifiutare; test di regressione |

## 8. Conseguenze per la piattaforma

Bloccati: affermazioni di copertura completa EEA; mappe/trend con `-9999` o flag non eleggibili; uso di `DataCapture` null come 0%; statistiche pesate/trend Puglia; copertura Lazio; trend/conclusioni di conformità e pubblicazione di indirizzi/zone/coordinate per la radioattività Lazio; badge di validazione o rete regolamentata Toscana; serie giornaliere/trend GRINS; join stazione EEA↔GRINS/regionali. Consentiti: metadati, registro stazioni con caveat, conteggi raw/distinct/multiplicity, tabella di disponibilità variabili, source inspection delimitata.

## 9. Implicazioni implementative e di validazione

- Campi: `requested_window`, `returned_window`, `record_count`, `sampling_points[]`, `missingness`, `DataCapture`, `Validity`, `Verification`, `Unit`, `Pollutant`, `AggType`, `source_version`, `extract_status` (`source_inspection`/`bounded_extract`); `variable_support` con `grid_slots`, `raw_missing_tokens`, `non_finite_tokens`, `finite_parse_values`, `eligible_values=null`; per la radioattività `encoding` (Latin-1), `mar_qualifier`, `activity_raw`, `uncertainty_nullable`, `zone`, `codice_matrice`, `licence_status`, `privacy_suppression`.
- Stati e regole: `-9999` registrato come sentinella non mappata fino a chiarimento; nessuna conversione finché non approvata; `NA`/vuoto/non finito distinti da zero; `VALIDITA'`/`NaN` preservati; Puglia parser CSV indipendente dal Content-Type; Toscana attribuzione separata da ARPAT.
- Test/fixture: Roma 312 record/13 file vs summary 14 (mai denominatore); estratto 1.352.057 righe; 88.974 negativi/87.663 `-9999` e 2023 90.172/88.536; `-9999` non plottato; `ug.m-3`/`mg.m-3` non sommati; Puglia 21.917/10.788/max 11 e `value null`; Lazio 54 vs 55 vs 53; radioattività Latin-1 leggibile senza alterare i byte, `<` in `MAR` non numero, incertezza vuota distinta da zero, 392 righe/13 radionuclidi, nessuna conclusione di conformità; Toscana 5 risorse, giugno 3 giugno, "NON validati", conflitto ID pacchetto; GRINS 2.988.648/4.017, Piombino, CO non assegnato, `eligible_values` null; 0/1.821 match EEA↔GRINS.
- Nessuna approvazione automatica; fail-closed su licenze/privacy (coordinate stazione, indirizzi Lazio, ecc.).

## 10. Esempio visivo (dati reali e sintetico dichiarato)

**A. `-9999` plottato vs classificato (gennaio 2024, dati reali).**

| Visualizzazione | Valore mostrato | Stato |
|---|---:|---|
| Plot ingenuo del campo Value | 87.663 punti a −9999 µg/m³ | **Non difendibile / solo per illustrare il rischio** |
| Vista con sentinella e flag | 87.663 celle "sentinel non documentato, non plottato"; validity/verification visibili | Ammessa come source inspection |
| Valori fisici | 1.352.057 − 88.974 negativi = 1.263.083 celle non negative (di cui 1.212.713 `ug.m-3`, 139.344 `mg.m-3`) | Solo conteggio, nessuna aggregazione cross-unità |

**B. Sensore Toscana (15 min) vs serie ARPAT validata (oraria) — schema illustrativo.**

```text
Sensore comunale 2025-02..06  │▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮│ 5 mesi, 15 min, campi sensore
  giugno                      │▮▮▮│ fino al 3 giugno (parziale)
Serie ARPAT validata 2008-25  │▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬│ oraria, ciclo completo
```
Le due barre non sono confrontabili né sovrapponibili; nessun badge di validazione per il sensore.

**C. GRINS: slot della griglia vs finiti (dati reali, 4.017 slot per stazione).**

| Variabile / stazione | Slot | Token `NA` | Valori finiti | Eleggibili |
|---|---:|---:|---:|---:|
| `AQ_mean_NO2` (tutte) | 2.988.648 | 898.834 | 2.089.814 | null (ritenuto) |
| `AQ_mean_NH3` (tutte) | 2.988.648 | 2.986.930 | 1.718 | null (ritenuto) |
| STA.IT0063A Piombino NO2 | 4.017 | 117 | 3.900 | null (ritenuto) |
| STA.IT0063A Piombino NH3 | 4.017 | 4.017 | 0 | null (ritenuto) |

**D. Radioattività Lazio: qualifier `<` in `MAR` e incertezza (dati reali).**

| Campo / caso | Valore | Trattamento ammesso |
|---|---|---|
| Righe / colonne | 392 / 21, byte Latin-1 | Preservare byte e stato decodifica |
| Radionuclidi | 13 | Categorie distinte, nessun flag di conformità |
| Righe con `MAR` = `<` | 13 (es. T-ALFA, T-BETA, Co-60) | `mar_qualifier="<"`, non numero; il valore sotto `Attività specifica` resta qualificato come "da chiarire" |
| Incertezza | vuota | `null` distinto da zero; nessun calcolo di conformità |
| Zone / codici | 5 zone vs 117 codici; matrice 181 | Metadato da riconciliare; nessuna pubblicazione di indirizzi/coordinate |

## 11. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 87.663 `-9999`; 13 vs 14 file; 54 stazioni; 4.017 giorni | Verifica documentale |
| Definizione documentata | validity 1/2/3/-99/-1; `ug.m-3` = µg/m³; criteri EEA 75%/13%/90% | EEA / direttive |
| Scelta statistica | eligibilità mappe/trend, denominatori, trattamento negativi | Statistico + revisione umana |
| Giudizio scientifico | idoneità di un sensore o di una serie a rappresentare qualità dell'aria | Esperto di dominio |
| Decisione legale | licenza Toscana/ARPAT, pubblicazione coordinate e indirizzi | Responsabile umano / legale |

## Fonti principali

- EEA *How to use Air Quality Downloads*: https://eeadmz1-downloads-webapp.azurewebsites.net/content/documentation/How_To_Downloads.pdf
- EEA eReporting Guide 5.02: https://eeadata.github.io/AQ.Documentation.ReportingGuide/ ; IPR Guidance 2.0.1: https://www.eionet.europa.eu/aqportal/doc/IPR%20guidance_2.0.1_final.pdf
- Eionet pollutant vocabulary: https://dd.eionet.europa.eu/vocabulary/aq/pollutant/view ; validity: https://dd.eionet.europa.eu/vocabulary/aq/observationvalidity/view
- EEA criteri stazioni: https://www.eea.europa.eu/en/topics/in-depth/air-pollution/monitoring-station-classifications-and-criteria
- EEA Air Quality Datahub: https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d
- GRINS: https://zenodo.org/records/17605148 ; https://doi.org/10.1038/s41597-026-07712-3
- ARPA Puglia 2023: https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023
- ARPA Lazio rete aria: https://dati.lazio.it/dataset/rete-di-monitoraggio-della-qualita-dell-aria
- Toscana 2025: https://dati.toscana.it/dataset/df8d334b-1a5d-4daf-b9b9-cb7036087a34 ; ARPAT: https://www.arpat.toscana.it/note-legali/
