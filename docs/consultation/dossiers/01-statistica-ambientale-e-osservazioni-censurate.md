# Dossier 01 — Statistica ambientale e osservazioni censurate

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** statistici ambientali, metodologi della statistica ufficiale, data steward del Catasto Nazionale Rifiuti ISPRA e delle reti di monitoraggio.
> **Domanda primaria:** `ws3-municipal-waste-reporting-scope` (#16).
> **Temi statistici trasversali richiamati da:** `food-pesticides-qualifiers` (#1, dossier 05), `water-pesticides-and-pfas-qualifiers` (#10, dossier 04), `regional-socrata-duplicates-and-long-format` (#13, dossier 04), `puglia-air-duplicate-rows` (#14, dossier 02), `ws3-grins-variable-support` (#17, dossier 02).

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo | Conteggi e stato |
|---|---|---|---|
| `ispra-catasto-rifiuti-urbani-comunale-2024` | ISPRA — Catasto Nazionale Rifiuti; CSV `ISPRA_RUComunali_2024.csv`, `aa=2024`, CC BY 4.0 (nota legale ISPRA) | 2024 | 7.897 record non vuoti = 7.762 diretti + 114 rimandi + 20 aggregati + 1 footer; 1 vuoto fisico separato; 7.384 diretti e 114 rimandi con suffisso compatibile con codici ISTAT 2026; 378 diretti senza corrispondenza |
| `efsa-pesticides-it` (contesto) | Ministero della Salute via EFSA Knowledge Junction, Zenodo 20035740 v10, CC BY 4.0 | solo 2024 (nonostante la pagina elenchi 2011–2024) | 937.309 righe/215 colonne; `resVal` 4.530 (4.527 `VAL` + 3 `LOQ`); `resValRec` 156.350; `resLOD` vuoto |
| `arpa-veneto-pfas-acque-prelevate` (contesto) | ARPA Veneto; ODS, CC BY 4.0 | campioni 2013-07-02..2026-10-29 | 16.204 righe/55 colonne; `< LOQ` 7.831, `<10` 24.476, `(-)` 366.038 su 46 campi |
| `arpa-veneto-fiumi-pesticidi` (contesto) | ARPA Veneto; CSV, CC BY 4.0 | 2010–2025 | 64.053 righe/113 colonne; 16.902 righe popolate e 47.151 righe tutte vuote |
| `arpa-fvg-aria-no2` (contesto) | ARPA FVG; Socrata `ke9b-p6z2`, IODL 2.0 | serie oraria | 311.169 righe; 197.711 distinte; 113.458 duplicati esatti; molteplicità massima 45 |
| `arpa-puglia-qualita-aria-2023-01` (contesto) | ARPA Puglia; CKAN, CC BY 4.0 | gennaio 2023 | 21.917 righe; 10.788 distinte; 11.129 duplicate; massimo 11 |
| `grins-aqclim-2013-2014` … `-2023` (contesto) | GRINS; Zenodo 17605148, CC BY 4.0 | 2013–2023 | 744 stazioni × 4.017 giorni = 2.988.648 righe; `AQ_mean_NO2` 898.834 `NA`/2.089.814 finiti; `AQ_mean_NH3` 2.986.930 `NA`/1.718 finiti |

## 3. Il problema metodologico

I file contengono **osservazioni censurate o qualificate** (`< LOQ`, `<10`, `(-)`, `ND`, `-9999`), **token mancanti o non parsabili** (`-`, `inf`, vuoto, `NA`, `  64,79%`), **duplicati**, **repliche** e **artefatti di esportazione**. Inoltre mescolano **scope di rendicontazione** diversi (diretto, rimando, aggregato, footer) che un codice comunale lessicale non distingue.

Il quadro statistico documentato è chiaro su un punto: **non esiste una sostituzione universale dei dati sotto il limite di quantificazione** (EFSA 2010; Helsel 2006; USGS TM4-A3 2020; WHO EHC 240). Zero, LOD/2, LOD/√2 o il limite legale non sono stime neutre: distorcono media, deviazione standard, correlazione e trend; nelle somme i non-detect con limite alto possono dominare (Helsel 2010). La letteratura raccomanda di riportare bounding inferiore/superiore (LB/UB) come analisi di sensibilità, di dichiarare il denominatore e la frazione censurata, e di usare metodi di stima (Kaplan-Meier, ROS, MLE) solo con diagnostica e numerosità adeguate.

Per i rifiuti, la metodologia ISPRA (D.M. 26 maggio 2016; Rapporto Rifiuti Urbani 2022 §2.1.2–2.1.3) prevede questionari a ARPA/Regioni/Province/Osservatori e MUD, stime per fasce di popolazione quando il dato manca, RD non stimata (si usa l'anno precedente), aggregazione ad ATO/Comunità montane/Consorzi/Unioni, e le formule RU = ΣRD_i + RU_ind + I e RD(%) = ΣRD_i × 100 / RU. La popolazione è quella ISTAT provvisoria al 31 dicembre dell'anno di riferimento (nel 2021: 194 comuni solo aggregati, 2,5% di 7.903 comuni e 0,6% della popolazione; 2 stime; arrotondamenti e troncamenti). Per il 2024 restano da confermare denominatore, data popolazione, arrotondamenti e token mancanti (`-`, `inf`, vuoto).

Gli altri dataset sollevano questioni analoghe: `resValRec` (recupero %) non è una concentrazione; la griglia completa GRINS non prova osservazione né eleggibilità; i duplicati Socrata/Puglia non hanno causa documentata; i qualificatori ARPAV non hanno dizionario.

## 4. Esempi dai dati reali

- **Rifiuti 2024.** 7.897 record non vuoti si separano in 7.762 diretti, 114 rimandi (`Vedi aggregazione`), 20 aggregati (`Aggregazione`), 1 footer, più 1 vuoto fisico. La riga 1183 è un aggregato (`Aggregazione: UNITE' DES COMMUNES VALDOOTAINES MONT-EMILIUS`, etichetta ALLEIN, codice 02007001): non va attribuita al comune 007001. La riga 3 (codice 01001001, AGLIE') contiene il lessema grezzo `"  64,79%"`: non è parsabile con la grammatica decimale italiana stretta (perché include il suffisso `%`) e resta `unparseable`, valore nullo, **non zero**. Un vero zero deve restare distinguibile da `-`, vuoto o non parsabile.
- **EFSA 2024.** 4.527 righe `VAL` e 3 righe `LOQ` con `resVal` numerico; 156.350 righe hanno `resValRec` (percentuale di recupero, non detection). `resLOD` è vuoto. Le 3 righe `LOQ` sono compatibili con la regola ChemMon 2025 se `resVal < resLOQ`, mentre la regola ChemMon 2026 richiederebbe `resVal` vuoto: non applicarla retroattivamente senza verifica di versione.
- **ARPAV PFAS.** I qualificatori compaiono 366.038 volte (`(-)`), 24.476 (`<10`), 7.831 (`< LOQ`) su 46 campi. Le righe vuote del file fiumi (47.151 su 64.053) sono righe fisiche con sole virgole, non osservazioni mancanti da riempire.
- **Duplicati.** FVG NO2 ha 113.458 righe duplicate esatte (massimo 45 lo stesso giorno/ora); Puglia gennaio 2023 ha 11.129 duplicate (massimo 11, Taranto CISI CO); Lombardia acque superficiali 2016 ha 4 duplicati, acque sotterranee 2013 39, analitico 89. Senza chiave del publisher non si può decidere se siano repliche legittime o artefatti.
- **GRINS.** Su 2.988.648 slot, `AQ_mean_NO2` ha 898.834 token letterali `NA` e 2.089.814 valori finiti; `AQ_mean_NH3` 2.986.930 `NA` e 1.718 finiti. Per la stazione STA.IT0063A Piombino: NO2 117 `NA`/3.900 finiti, NH3 4.017 `NA`. I valori finiti possono essere elaborati/imputati e il companion di incertezza non è acquisito.

## 5. Documentazione autorevole disponibile

**Fonti primarie e cosa stabiliscono.** La metodologia ISPRA e la nota tabella `aa=2024` distinguono `Aggregazione` (solo informazione aggregata) da `Vedi aggregazione` (rimando, non copiare) e definiscono formule RU/RD e stime. Le linee guida EFSA (SSD2; ChemMon 2020/2025/2026; EN-7082) e la letteratura su dati censurati stabiliscono lessico, regole di reporting e limiti delle sostituzioni. La Direttiva 2009/90/EC art. 4 fissa LOQ ≤ 30% EQS e incertezza ≤ 50% (k=2); NIST 8.4.1.2 e ISO 5725-2 trattano rispettivamente verosimiglianza intervallare e repliche.

**Già chiaro:** gli scope presenti nel CSV rifiuti e i loro conteggi; l'esistenza di token non parsabili; il significato di `resValRec` come recupero; l'assenza di sostituzione universale per i non-detect; l'ordine non garantito e l'assenza di chiave univoca in Socrata; la differenza fra griglia completa e supporto osservato.

**Incerto:** denominatore e data popolazione 2024; notazione dei rimandi; token `-`/`inf`/vuoto; trattamento statistico dei qualificatori; causa dei duplicati; versione ChemMon applicabile al 2024; presenza/valore di `resValRecCorr`; companion incertezza GRINS; come mostrare i 378 diretti senza match.

## 6. Domande per gli esperti

1. **ISPRA Catasto Rifiuti (unità di reporting e denominatori).** *"Define the reporting unit, referral target notation, percent denominator, and missing tokens for the 2024 file."* In particolare: `RD(%)` è calcolato su RU comunale o su un totale diverso? `-`, `inf` e vuoto significano mancante, non applicabile o non rilevato?
2. **ISPRA Catasto Rifiuti (casi ed esempi).** *"Supply example direct, referral and aggregate cases, including what should be visible when a current territory code does not match."* Come trattare la riga 1183 e la riga 3 (`  64,79%`)? Quale anno/data popolazione si applica al 2024?
3. **Statistici ambientali (censura e qualificatori).** Per `< LOQ`, `<10`, `(-)`, `ND`, `-9999` e valori non numerici: quali sono gli stati canonici, quali denominatori sono validi e quando è lecito mostrare solo categorie/conteggi? Quali condizioni rendono lecita un'analisi LB/UB?
4. **Statistici ambientali (duplicati e repliche).** Quale evidenza distingue replica legittima, revisione e artefatto di esportazione? Con quale chiave (se esiste) e con quali conteggi raw/distinct/max multiplicity si deve presentare il dato senza deduplicare?
5. **Statistici ambientali e referenti scientifici GRINS/WP0.2 (griglia e supporto).** Per una griglia completa come GRINS: come separare disponibilità tecnica, supporto osservato e ammissibilità? Quali metadati di incertezza e flag observed/imputed/modelled sono obbligatori prima di pubblicare serie o trend?
6. **Statistici ambientali (somme e misure composte).** Nei dati PFAS/pesticidi e nelle tabelle a formato lungo, quando una somma o un aggregato è statisticamente definito? Come si trattano isomeri, gruppi, unità miste e frazione censurata?
7. **ISPRA / metodologi (scope aggregati).** Un aggregato multi-comune può essere mostrato in una tabella separata? Con quali etichette e quali testi pubblici evitano di attribuirlo ai singoli comuni?

## 7. Alternative scientificamente legittime e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Conteggi e stati grezzi, scope separati** (fallback sicuro) | Mostrare solo conteggi raw/distinct, categorie di qualificatore, flag `unparseable`, scope direct/referral/aggregate distinti; nessuna conversione o sostituzione | Metadati, tabelle di disponibilità e schede descrittive possibili; riepiloghi numerici e trend bloccati |
| **B. Intervalli LB/UB con sensibilità** | Richiede LOQ/LOD documentati, denominatore esplicito, frazione censurata dichiarata, regola versionata e test; mostrare sempre LB e UB affiancati, non una media unica | Dopo approvazione: grafici a intervallo e tabelle di sensibilità; nessuna scala continua né confronto cross-release |
| **C. Stima parametrica/non parametrica (KM/ROS/MLE)** | Solo con campione adeguato, diagnostica, percentuale di censura nota e confronto con LB/UB; non usabile come default visuale | Possibile analisi esperta separata; non sostituisce il dato grezzo né autorizza trend automatici |
| **D. Sostituzione con zero o LOD/2** | **Non difendibile come regola generale / solo per illustrare il rischio:** distorce media, DS, correlazioni e trend; nelle somme i non-detect con DL alto dominano | Va rifiutata come default; al massimo menzionata in una nota metodologica che spiega perché non è usata |
| **E. Deduplicazione automatica** | **Non difendibile senza chiave/evidenza del publisher** | Conteggi e grafici devono restare su raw/distinct documentati; nessuna riga eliminata |
| **F. Somma di aggregati ai comuni o rimandi come diretti** | **Non difendibile:** l'aggregato non è attribuibile e il rimando non è un valore | Bloccare schede comunali con aggregati/rimandi; tabella aggregati separata con etichetta "non attribuito" |

## 8. Conseguenze per la piattaforma

Bloccati: riepiloghi numerici alimentari, gestione censoring, confronti cross-release, trend multi-anno EFSA; statistiche pesate e trend su duplicati Puglia/FVG; somme PFAS; serie giornaliere GRINS; schede comunali rifiuti per righe aggregate/rimandi; percentuali non parsabili come zero. Consentiti senza approvare interpretazioni: metadati, profili tecnici, conteggi raw/distinct/missingness, tabelle di disponibilità, tabelle aggregate separate e rimandi al solo target. Ogni conteggio deve dichiarare filtro, denominatore, unità e stato.

## 9. Implicazioni implementative e di validazione

- Campi: `reporting_scope` (`direct`/`referral`/`aggregate`/`footer`/`blank`), `raw_lexeme`, `parse_status`, `value_nullable`, `denominator`, `lb`, `ub`, `detection_frequency`, `n_raw`, `n_distinct`, `max_multiplicity`, `grid_slots`, `raw_missing_tokens`, `finite_parse_values`, `eligible_values` (null finché non approvato).
- Stati: `val`, `censored_lt`, `below_LOQ`, `missing`, `unparseable`, `unknown`, `not_applicable`; nessuna coercizione a zero o missing.
- Test/fixture: 7.762/114/20/1/1; 7.384 diretti e 114 rimandi con suffisso 2026, 378 senza match; riga 1183 non attribuita; riga 3 `  64,79%` → `unparseable` e valore nullo; `< LOQ`, `<10`, `(-)`, riga vuota, unità miste; `resValRec` non diventa concentrazione; FVG NO2 113.458 duplicati/max 45; Puglia 21.917/10.788/max 11; GRINS 2.988.648/4.017 e Piombino; `eligible_values` resta null.
- Nessuna approvazione automatica; diritti/privacy fail-closed; ogni regola proposta ha versione, autore, data, esempi positivi/negativi e test di regressione.

## 10. Esempio visivo (dati reali)

**Rifiuti 2024: scope di rendicontazione e ciò che non va sommato** (conteggi reali delle righe non vuote).

```text
Dirette (Comune)           |██████████████████████████████████████| 7.762
  di cui match 2026        |██████████████████████████████████    | 7.384
  di cui senza match 2026  |██                                    |   378
Rimandi (Vedi aggreg.)     |█                                     |   114  solo target, nessun numero
Aggregati (Aggregazione)   |█                                     |    20  tabella separata, mai attribuiti
Footer + vuoto fisico      |▏                                     |  1 + 1  preservati separatamente
```

**Raw vs distinte vs duplicati (dati reali; distinte = raw − duplicati esatti; i duplicati restano nel raw e non sono deduplicati).**

| Dataset | Righe raw | Righe distinte | Duplicati esatti | Molteplicità max |
|---|---:|---:|---:|---:|
| ARPA FVG NO₂ | 311.169 | 197.711 | 113.458 | 45 |
| ARPA Puglia aria 2023-01 | 21.917 | 10.788 | 11.129 | 11 |
| ARPA Lombardia acque sotterranee 2013 | 81.605 | 81.566 | 39 | n.d. |
| ARPA Lombardia analitico | 64.536 | 64.447 | 89 | n.d. |
| ARPA Lombardia superficiali 2016 | 226.346 | 226.342 | 4 | n.d. |

**Censurati vs zero (esempio sintetico, solo illustrativo):** 10 risultati con 9 quantificati a 0,05 mg/kg e 1 censurato `<0,01 mg/kg`.

| Trattamento | Media | Stato |
|---|---:|---|
| LB (censurato = 0) | 0,0450 | Sensibilità, non stima unica |
| UB (censurato = 0,01) | 0,0460 | Sensibilità, non stima unica |
| Sostituzione con zero | 0,0450 | **Non difendibile come regola generale** (coincide con LB solo per caso) |
| Sostituzione con LOD/2 | 0,0455 | **Non difendibile come regola generale** |

## 11. Tipi di affermazione

| Tipo | Esempio in questo dossier | Chi decide |
|---|---|---|
| Fatto di fonte | 7.897 record = 7.762 + 114 + 20 + 1 | Verifica documentale |
| Definizione documentata | `resValRec` = % recupero; `Aggregazione` = informazione aggregata | Publisher / norma |
| Scelta statistica | LB/UB, denominatore, trattamento censura, stima KM | Esperto statistico + revisione umana |
| Giudizio scientifico | Idoneità di una serie a trend o confronto | Esperto di dominio |
| Decisione legale | Licenza, privacy, pubblicazione | Responsabile umano / legale |

## Fonti principali

- ISPRA Catasto Rifiuti, metodologia e CSV 2024: https://www.catasto-rifiuti.isprambiente.it/index.php?pg=metodoru · https://www.catasto-rifiuti.isprambiente.it/get/getDettaglioComunale.csv.php?aa=2024
- EFSA, dati pesticidi Italia v10: https://zenodo.org/records/20035740 ; contaminanti v7: https://zenodo.org/records/24262120
- EFSA 2010 (dati censurati): https://doi.org/10.2903/j.efsa.2010.1557 ; EFSA EN-1452: https://doi.org/10.2903/sp.efsa.2018.EN-1452 ; EFSA EN-7082: https://doi.org/10.2903/sp.efsa.2021.EN-7082
- Helsel 2006: https://doi.org/10.1016/j.chemosphere.2006.04.051 ; Helsel 2010: https://doi.org/10.1002/ieam.31 ; USGS TM4-A3: https://doi.org/10.3133/tm4a3
- Direttiva 2009/90/EC: https://eur-lex.europa.eu/eli/dir/2009/90 ; NIST 8.4.1.2: https://www.itl.nist.gov/div898/handbook/apr/section4/apr412.htm ; ISO 5725-2: https://www.iso.org/standard/90054.html
- GRINS AQCLIM: https://zenodo.org/records/17605148 ; https://doi.org/10.1038/s41597-026-07712-3
- Socrata ORDER: https://dev.socrata.com/docs/queries/order.html ; Socrata row identifiers: https://dev.socrata.com/docs/row-identifiers
