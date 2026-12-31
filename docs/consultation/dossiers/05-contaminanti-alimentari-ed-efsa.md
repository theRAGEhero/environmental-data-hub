# Dossier 05 — Contaminanti alimentari ed EFSA

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** data steward EFSA (SSD2/ChemMon/Knowledge Junction), Ministero della Salute, esperti di residui alimentari e tossicologia alimentare, statistici del campionamento alimentare, specialisti di vocabolari FoodEx2/PARAM, legali per licenze.
> **Domande primarie:** `food-pesticides-qualifiers` (#1), `food-pesticides-coverage` (#2). Per l'identità chimica e i vocabolari si veda il dossier 04; per privacy e licenze il dossier 08.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo | Conteggi e stato |
|---|---|---|---|
| `efsa-pesticides-it` | Ministero della Salute via EFSA Knowledge Junction (Zenodo 20035740 v10, 5 maggio 2026); CC BY 4.0; file unico `MOPER_ALL_DATA_SSD2_2024_IT.ZIP`, 30.080.989 B | pagina: collezioni MOPER 2011–2024; **file: solo `sampY` 2024**, `repYear` vuoto | 937.309 righe/215 colonne; `resVal` 4.530 (4.527 `VAL` + 3 `LOQ`); `resValRec` 156.350; `resLOD` vuoto; `resUnit` G061A; `repCountry` = `N_A` |
| Contaminanti EFSA Italia (Zenodo 24262120 v7, 15 novembre 2026; CC BY 4.0) | EFSA Knowledge Junction | 7 file `sampY` 2019–2024; 268.944 righe | 2020 con due archivi: `OCC_CHEMMON2021_IT_2020` (1.210.063 B) e `OCC_CHEMMON2022_IT_2020` (9.876 B; 103 righe/89 colonne; 103 `resId_A` presenti anche nell'originale 2020) |

## 3. Il problema metodologico

### 3.1 Come si leggono i campi SSD2

Lo standard SSD2 v2.0 (EFSA Journal 2013;11(10):3424) e lo structural metadata (Zenodo 1215987) definiscono i campi:

| Campo | Significato documentato | Attenzione |
|---|---|---|
| `resType` | Tipo di risultato: `VAL` (quantificato), `LOQ` (misurato sotto LOQ), `LOD`, `BIN` (binario), `CCA`, `CCB`, `AWR` | Non tutti i codici implicano una concentrazione numerica |
| `resVal` | Valore del risultato | Presente con `VAL`; con `LOQ` dipende dalla versione ChemMon |
| `resLOQ` | Limite di quantificazione del risultato | Obbligatorio secondo ChemMon 2025; può essere > `resVal` per picchi sotto LOQ |
| `resLOD` | Limite di rilevazione | **Vuoto in tutte le 937.309 righe del file 2024** |
| `resValRec` | **Percentuale di recupero** (100 = 100%) | **Non è un valore di risultato né una detection**; 156.350 righe lo contengono |
| `resValRecCorr` | Correzione del recupero | Default non corretto salvo `Y`; i pesticidi non sono corretti |
| `resUnit` | Unità di misura (catalogo UNIT) | `G061A` = mg/kg per pesticidi, inclusi i liquidi (1 L = 1 kg) secondo ChemMon 2025 |
| `sampY` / `repYear` | Anno di campionamento / anno di reporting | Campi distinti; non confondere con anno di pubblicazione |
| `repCountry` | Paese dichiarante | Nel file 2024 è il letterale `N_A`; non prova origine del prodotto |
| `sampId` / `resId_A` | Identificativi campione/risultato | `sampId` pseudonimizzato; `resId_A` unico solo localmente allo snapshot |

**Correzione documentale importante:** EN-1544 riguarda pubblicazione, redazione e versioning (nuova collection per dataset nuovo/aggiornato o cambio metodologico), **non** è il dizionario dei campi/codici SSD2. Il dizionario è lo structural metadata e SSD2 v2.0.

### 3.2 Regole ChemMon 2025 vs 2026 e stato del file 2024

- **ChemMon 2025 (EN-9245).** `resLOQ` obbligatorio; `resVal` obbligatorio se `VAL` e >0; un picco sotto LOQ può avere `resLOQ` > `resVal` con `resType=LOQ`; warning se il recupero è <1 o fuori 50–150%; si riportano LB/UB.
- **ChemMon 2026 (EN-9911).** `resVal` deve essere **vuoto** quando `resType` è `LOQ`/`LOD`/`BIN`. La regola **non va applicata retroattivamente** senza verificare la versione della submission guidance applicabile all'anno di campionamento.
- **ChemMon 2020 (EN-1796).** Qualsiasi `sampY` è trasmissibile, ma solo i campioni dell'anno corrente entrano nel report annuale; `sampY` e `repYear` restano distinti.
- **EN-7082 (2021).** Un valore `LOD < resVal < LOQ` è trattato come **non quantificato** (LB = LOD, UB = LOQ) e senza LOD/LOQ il dato è inutilizzabile; la guidance include regole su duplicati/pulizia e correzione del recupero (pesticidi non corretti; contaminanti ove richiesto).
- **Stato 2024.** 4.527 righe `VAL`, 3 righe `LOQ` con `resVal` numerico, `resValRec` in 156.350 righe, `resLOD` vuoto. Le 3 righe `LOQ` sono compatibili con ChemMon 2025 se `resVal < resLOQ`; con ChemMon 2026 sarebbero un errore di formato. Non etichettarle come errore o come concentrazione senza fixture e verifica di versione. Restano incerti: significato esatto delle 3 righe, presenza/valore di `resValRecCorr`, denominatori e frazione censurata, versione applicabile al 2024, assenza di `resLOD`.

### 3.3 Copertura, release e sovrapposizioni

La pagina Zenodo 20035740 elenca le collezioni MOPER 2011–2024, ma il file v10 contiene **solo il 2024** (`sampY=2024` in tutte le righe, `repYear` vuoto). La history mostra v7 (2023) multi-anno 2011–2021 e v8/v9/v10 con il solo ultimo anno. Non esiste un sampling frame/design nel record; `repCountry` è `N_A`. Pertanto il landing 2011–2024 **non** può sostenere una serie storica o una prevalenza nazionale.

Nei contaminanti (24262120 v7) il 2020 ha due archivi: `OCC_CHEMMON2021_IT_2020` (1.210.063 B) e `OCC_CHEMMON2022_IT_2020` (9.876 B, 103 righe/89 colonne); tutti i 103 `resId_A` sono già nell'archivio originale 2020. La relazione tra i due (emendamento, sostituzione o duplicato) non è documentata; SOP-008 S2 e la Guidance on Data Exchange 2014 descrivono operazioni di correzione/emendamento, ma non è noto se vecchio e modificato siano pubblicati entrambi. Non sommare i due archivi.

### 3.4 Trattamento statistico dei non-detect

La letteratura e le linee guida EFSA non offrono una sostituzione universale: i dati left-censored vanno rappresentati per categorie, con denominatore esplicito, frazione censurata, LB/UB e frequenza di detection. EFSA 2010 raccomanda LB/UB e sensibilità; Helsel 2006 mostra che la sostituzione arbitraria distorce media, DS, correlazione e trend, con alternative KM/ROS/MLE; Helsel 2010 avverte che nelle somme i non-detect con DL alto dominano; EFSA 2011 (TDS) segnala il bias del middle bound; EFSA 2018 (EN-1452) introduce il cut-off LOQ; EFSA 2019 segnala l'incertezza della sostituzione nell'esposizione combinata; USGS TM4-A3 2020 tratta limiti di reporting multipli e ricensura al DL più alto; WHO EHC 240 cap. 6 §6.5.4 discute LB/UB/mid bound.

### 3.5 Vocabolari e licenze

FoodEx2 MTX 12.0 (gennaio 2021, EN-7220) è la versione storica usata; il DCF record v5 (29 gennaio 2021, Zenodo 4495166) **non mostra licenza**; v6 (febbraio 2022, Zenodo 5949025) e v7–v10 sono CC BY 4.0; il catalogo corrente (EN-10069, 2026, MTX 16.1–17.0) non concede automaticamente licenza retroattiva su MTX 12.0. La licenza di MTX 12.0 resta irrisolta: non pubblicare vocabolario o mapping derivati finché EFSA non conferma o si adotta una release allineata CC BY 4.0. PARAM 17.1 (26 febbraio 2026; Zenodo 779880 v10, 30 gennaio 2026, CC BY 4.0) contiene esempi di somme/gruppi: `RF-0155-001-PPP` Endosulfan somma alfa+beta+solfato vs `-002`/`-003`/`-004`; `RF-0119-001-PPP` DDT somma vs componenti; `RF-0162-001-PPP` candidato Ethirimol da verificare (non etichettato nella fonte).

### 3.6 Documentazione autorevole, già chiaro e incerto

**Documentazione.** Record Zenodo 20035740 (v10) e 24262120 (v7); SSD2 v2.0 e structural metadata (Zenodo 1215987); EN-1544 (versioning); ChemMon 2020/2025/2026, e05655, EN-918, EN-7082, SOP-008 S2, Guidance on Data Exchange 2014; EFSA 2010/2011/2018/2019; Helsel 2006/2010; USGS TM4-A3 2020; WHO EHC 240 cap. 6; FoodEx2 MTX 12.0/DCF v5 e versioni successive; PARAM 17.1.

**Già chiaro.** `resValRec` = % recupero (non risultato/detection); `resType`/`resLOQ`/`resVal`/`resUnit`/`sampY`/`repYear`; `G061A` = mg/kg (1 L = 1 kg); ChemMon 2025 ammette `resVal` con `LOQ` se `resVal<resLOQ`, ChemMon 2026 richiede `resVal` vuoto e non è retroattiva; EN-7082 tratta `LOD<resVal<LOQ` come non quantificato; EN-1544 non è dizionario SSD2; il file v10 2024 contiene solo `sampY` 2024; 2020 ha due archivi con 103 `resId_A` sovrapposti; nessun sampling frame; MTX 12.0 senza licenza.

**Incerto.** Significato esatto delle 3 righe `LOQ`; `resValRecCorr`; denominatori e frazione censurata; versione ChemMon 2024; assenza di `resLOD`; sampling frame/design e criteri di inclusione; significato di `repCountry=N_A`; relazione v10 vs 2011–2021; natura dell'archivio 2020; regola di trattamento dei non-detect; licenza MTX 12.0; `RF-0162-001-PPP`.

## 4. Domande per gli esperti

1. **EFSA SSD2/ChemMon e tossicologo alimentare.** *"How should EFSA result types (e.g., VAL vs LOQ) be represented statistically and visually?"*
2. **EFSA e statistico ambientale.** *"What denominator and treatment of non-detects should be used for residue summaries?"*
3. **EFSA / Ministero della Salute (casi concreti).** Per le 3 righe `resType=LOQ` del file Zenodo 20035740, quale versione ChemMon si applica e `resVal` è un valore misurato sotto LOQ, un limite o un errore di formato? `resValRec` è usato come correzione o solo come informazione? Quali sono i tre stati canonici e i denominatori validi?
4. **EFSA Knowledge Junction / Ministero / statistico del campionamento.** *"What sampling-frame metadata should accompany EFSA occurrence datasets to make coverage claims valid?"*
5. **EFSA / Ministero (release e sovrapposizioni).** La distribuzione v10 2024 rappresenta un programma/quadro di campionamento distinto dalle collezioni 2011–2024? Cosa significano `repCountry=N_A`, `sampY` e `repYear`? I 103 record `OCC_CHEMMON2022_IT_2020` sono un emendamento, una sostituzione o un duplicato dell'archivio 2020?
6. **EFSA / statistico (limiti e recupero).** Con `resLOD` vuoto in tutte le righe 2024, come si costruiscono LB/UB e il cut-off LOQ? Le 156.350 righe con `resValRec` vanno trattate come informazioni di recupero (non detection) e mai come concentrazione? Quale frazione censurata e quali denominatori sono pubblicabili?
7. **EFSA / legale.** Quale licenza si applica a FoodEx2 MTX 12.0 e ai mapping derivati? `RF-0162-001-PPP` è Ethirimol nella PARAM 17.1? Quali condizioni di attribuzione si applicano a PARAM/SSD2?
8. **EFSA / Ministero (disegno).** Quali campi descrivono strategia e programma di campionamento (`sampStrategy`, `progType`, `progLegalRef`, `sampPoint`) e sono presenti nel file? La release v7 2011–2021 è confrontabile con v10 2024 o sono edizioni diverse?

## 5. Alternative scientificamente legittime e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Stati separati e nessuna sostituzione** (fallback sicuro) | Mostrare quantificato (`VAL`), sotto-LOQ, non quantificato (`LOD<resVal<LOQ`), mancante e sconosciuto come categorie distinte; `resValRec` solo come informazione; niente scala continua né riepiloghi | Metadati e schede descrittive possibili; riepiloghi numerici, censoring e confronti cross-release bloccati |
| **B. LB/UB con sensibilità** | Solo con LOQ/LOD documentati, denominatore e frazione censurata espliciti, regola versionata e test; mostrare LB e UB affiancati | Dopo approvazione: tabelle e grafici a intervallo; nessuna media unica né trend |
| **C. Stima avanzata (KM/ROS/MLE)** | Solo con campione adeguato, diagnostica e confronto con LB/UB; non default | Analisi esperta separata; nessuna pubblicazione automatica |
| **D. Zero, LOD/2 o limite legale come sostituzione universale** | **Non difendibile / solo per illustrare il rischio:** distorce media/DS/correlazioni/trend; nelle somme i DL alti dominano | Rifiutare come regola; test negativi |
| **E. `resValRec` come concentrazione o detection** | **Non difendibile:** è percentuale di recupero | Escludere da ogni calcolo di concentrazione |
| **F. Applicare ChemMon 2026 al file 2024** | **Non difendibile senza verifica di versione:** la regola non è retroattiva | Fixture e test negativo |
| **G. Usare il landing 2011–2024 come periodo osservato** | **Non difendibile:** il file v10 contiene solo 2024; nessun sampling frame | Ogni grafico etichettato 2024; nessun trend/prevalenza |
| **H. Sommare i due archivi 2020** | **Non difendibile:** 103 `resId_A` sovrapposti; relazione irrisolta | Ledger duplicati/emendamenti; nessun doppio conteggio |
| **I. Pubblicare MTX 12.0 o mapping derivati** | **Non difendibile finché la licenza è irrisolta** | Attendere conferma EFSA o release CC BY 4.0 approvata |

**Conseguenze per la piattaforma.** Bloccati: riepiloghi numerici alimentari, gestione censoring, confronti cross-release, trend multi-anno, prevalenze e pooling di release; pubblicazione di MTX 12.0 e mapping derivati. Consentiti: metadati e schede descrittive; descrizione dello snapshot 2024 come campionamento 2024 con denominatore/unità/stato; fixture e test. Ogni grafico deve portare il periodo osservato (2024), non la copertura dichiarata 2011–2024.

## 6. Implicazioni implementative e di validazione

- Campi: `resVal`, `resLOQ`, `resLOD`, `resType`, `resValRec`, `resValRecCorr`, `resUnit` conservati come testo grezzo e separati dal valore interpretato; `release`, `edition`, `member`, `sampY`, `repYear`, `repCountry` separati; `resId_A`/`sampId_A` come identificativi snapshot-locali; ledger duplicati/emendamenti 2020; flag `release_basis` (`observed_sampling_year_2024`).
- Stati: `val`, `censored_lt`, `below_LOQ`, `missing`, `unknown`; nessuna coercizione; `resValRec` in campo separato (`recovery_percent`); `lb`/`ub` solo con regola approvata.
- Test/fixture: 4.527 `VAL` + 3 `LOQ`, `resLOQ>resVal`, `resValRec=100`, `resValRecCorr=Y`, `resVal` vuoto, `resLOD` vuoto; un valore `<LOQ` non diventa zero o missing; una riga con `resValRec` non è una concentrazione; ChemMon 2026 non applicata al 2024 senza versione esplicita; 937.309 righe/215 colonne; `sampY=2024` e `repYear` vuoto in tutte le righe; `repCountry=N_A` non mappato a Italia; 103 `resId_A` sovrapposti senza doppio conteggio; nessun trend multi-anno generato.
- Nessuna approvazione automatica; fail-closed su licenza MTX 12.0 e su eventuali dati personali; `sampId` resta pseudonimizzato e separato da `resId_A`.

## 7. Esempi visivi

**A. Pesticidi Italia 2024: tipi di risultato e recupero (dati reali, 937.309 righe).**

| Categoria | Righe | Visualizzazione ammessa | Errore da evitare |
|---|---:|---|---|
| `resVal` con `resType=VAL` | 4.527 | Valore quantificato con unità G061A (mg/kg) | Trattare come prevalenza |
| `resVal` con `resType=LOQ` | 3 | Categoria "sotto LOQ" con `resLOQ` e verifica ChemMon | Zero, missing o concentrazione piena |
| `resValRec` presente | 156.350 | Metadato di recupero (%) separato | **Non è una detection né una concentrazione** |
| `resLOD` presente | 0 | "Limite di rilevazione non disponibile" | Inventare LOD o LB/UB |

```text
Righe con resVal (4.530)     │█████ 4.527 VAL + 3 LOQ
Righe con resValRec (156.350)│████████████████████████████████████████ 156.350 (solo recupero %)
```

**B. Copertura: landing vs file (dati reali).**

| Release | Periodo dichiarato nella pagina/landing | Contenuto effettivo del file |
|---|---|---|
| v7 (2023) | 2011–2021 (multi-anno) | 2011–2021 |
| v8/v9/v10 | 2011–2024 | solo ultimo anno; v10 = `sampY` 2024, `repYear` vuoto |
| Contaminanti v7 | 2019–2024 | 7 file; 2020 con due archivi sovrapposti (103 `resId_A`) |

Nessuna linea di trend 2011–2024 è tracciabile dal solo v10: il grafico corretto è una singola barra "campionamento 2024".

**C. Sensibilità LB/UB (esempio sintetico, solo illustrativo):** 10 risultati, 5 quantificati a 0,05 mg/kg e 5 censurati `<0,01 mg/kg`.

| Metodo | Media | Stato |
|---|---:|---|
| LB (censurati = 0) | 0,0250 | Sensibilità |
| UB (censurati = 0,01) | 0,0300 | Sensibilità |
| Middle bound (0,005) | 0,0275 | **Non raccomandato come unica stima (EFSA 2011)** |
| Zero | 0,0250 | **Non difendibile come regola generale** |
| LOD/2 (0,005) | 0,0275 | **Non difendibile come regola generale** |

## 8. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 937.309 righe; 4.527 VAL + 3 LOQ; 156.350 `resValRec`; 103 `resId_A` sovrapposti | Verifica documentale |
| Definizione documentata | `resValRec` = % recupero; `G061A` = mg/kg; `sampY` vs `repYear`; ChemMon 2025/2026 | EFSA / SSD2 |
| Scelta statistica | LB/UB, denominatori, cut-off, trattamento non-detect | Statistico + revisione umana |
| Giudizio scientifico | rappresentatività del campionamento, prevalenza, idoneità al trend | Esperto di dominio |
| Decisione legale | licenza FoodEx2 MTX 12.0, pubblicazione vocabolari/mapping | Responsabile umano / legale |

## Fonti principali

- EFSA pesticidi Italia v10: https://zenodo.org/records/20035740 ; contaminanti Italia v7: https://zenodo.org/records/24262120
- EFSA SSD2 v2.0: https://doi.org/10.2903/j.efsa.2013.3424 ; structural metadata: https://zenodo.org/records/1215987 ; PARAM 17.1: https://www.efsa.europa.eu/sites/default/files/2026-02/PARAM_17.1_chemAnalysis%20hierarchy.xlsx
- EFSA EN-1544 (versioning): https://doi.org/10.2903/sp.efsa.2019.EN-1544
- ChemMon 2025: https://doi.org/10.2903/sp.efsa.2025.EN-9245 ; ChemMon 2026: https://doi.org/10.2903/sp.efsa.2026.EN-9911 ; ChemMon 2020: https://doi.org/10.2903/sp.efsa.2020.EN-1796
- EFSA EN-7082: https://doi.org/10.2903/sp.efsa.2021.EN-7082 ; EN-918: https://doi.org/10.2903/sp.efsa.2015.EN-918 ; Guidance Data Exchange 2014: https://doi.org/10.2903/j.efsa.2014.3945 ; SOP-008 S2: https://www.efsa.europa.eu/sites/default/files/corporate_publications/files/SOP-008_S2.pdf
- EFSA 2010: https://doi.org/10.2903/j.efsa.2010.1557 ; EFSA 2011 TDS: https://doi.org/10.2903/j.efsa.2011.2450 ; EN-1452: https://doi.org/10.2903/sp.efsa.2018.EN-1452 ; EFSA 2019: https://doi.org/10.2903/j.efsa.2019.5634
- Helsel 2006: https://doi.org/10.1016/j.chemosphere.2006.04.051 ; USGS TM4-A3: https://doi.org/10.3133/tm4a3 ; WHO EHC 240 cap. 6: https://cdn.who.int/media/docs/default-source/food-safety/publications/chapter6-dietary-exposure.pdf
- FoodEx2 MTX 12.0 / DCF v5: https://zenodo.org/records/4495166 ; v6: https://zenodo.org/records/5949025 ; EN-7220: https://doi.org/10.2903/sp.efsa.2022.EN-7220 ; EN-10069: https://doi.org/10.2903/sp.efsa.2026.EN-10069
- EFSA legal notice: https://www.efsa.europa.eu/en/legalnotice
