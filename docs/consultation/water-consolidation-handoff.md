# Handoff per il consolidamento idrico (River Consolidation) — WISE WFD 2022, classificazioni regionali, idrografia e contesto

**Data:** 2026-12-31
**Stato:** handoff documentale per una futura milestone *River Consolidation*. **Non è un'implementazione**, non modifica il frontend, non modifica AcquePulite e non approva interpretazioni scientifiche, statistiche, geospaziali, legali o di pubblicazione. Tutti i **22 record** di `decisions/methodology.yaml` restano `awaiting_human_review`.
**Ambito:** preparare il lavoro futuro su acque superficiali e sotterranee a partire dallo snapshot WISE WFD 2022 recuperato, dalla semantica ufficiale WISE/WFD, dalla comparabilità regionale, dall'idrografia e dalle stazioni di monitoraggio, e dalle regole di rappresentazione del contesto ambientale.
**Evidenza di riferimento:** `decisions/methodology.yaml` (sola lettura), `docs/consultation/methodology-evidence.yaml`, `docs/consultation/methodology-research.md`, `docs/consultation/expert-shortlist.md`, `docs/consultation/expert-question-matrix.yaml`, `docs/ws3/consultation.md`, `docs/ws3/products.md`, `docs/ws3/architecture.md`, `docs/ws3/acquisition-handoff.md`, `reports/acquepulite-compatibility.md`, `reports/interoperability.md`, `catalog/datasets/*.yaml`. Nessuna approvazione e nessuna pubblicazione sono autorizzate da questo documento.

---

## 1. Sintesi esecutiva

- **Stato attuale dell'acqua.** EDH dispone di uno snapshot WISE WFD 2022 Italia recuperato localmente da AcquePulite (6.876 corpi idrici fluviali, campi descrittivi senza geometria) e di un insieme di dataset regionali ARPA Veneto/Lazio/Lombardia/FVG/Piemonte con schemi, matrici, periodi e qualificatori diversi. Nessun dataset idrico è approvato per pubblicazione, confronto nazionale aggregato o classificazione derivata.
- **Cosa è utilizzabile per lavoro interno e source-faithful.** Conservazione dei byte e dei metadati di provenienza; ispezione sorgente; conteggi raw; schede descrittive e metadati; profilazione strutturale; test e fixture; pannelli separati per fonte/matrice/periodo con etichette originali; indice lessicale dei termini sorgente. Lo snapshot WISE recuperato è utilizzabile come **artefatto a provenienza dichiarata** (wrapper AcquePulite + attributi ArcGIS), non come esportazione ufficiale EEA né come prova di conformità. Una preview interna source-faithful dei campi WISE è possibile solo dopo revisione di campi e diritti.
- **Cosa è bloccato.** Conteggi nazionali pooled tra regioni e WISE; scala colori comune; crosswalk etichetta-regione → classe WFD; sostituzione del baseline WISE da parte di adapter regionali; join per nome fiume o coordinate; associazioni stazione–corpo idrico non fondate su identificativi verificati; uso delle soglie 250 m/1.000 m di AcquePulite; combinazione ecologico+chimico in `wfd_status` o qualsiasi punteggio composito; mappe di performance/conformità; dichiarazioni di conformità da singolo campione; inferenze di prossimità, responsabilità o causalità; uso di `-9999`, `Unknown`/`ND` come valori fisici o come “buono/cattivo”.
- **Nessuna approvazione.** Non ci sono approvazioni scientifiche o legali; i 22 record della coda restano `awaiting_human_review`. Le proposte e i fallback sicuri sono descritti in `docs/consultation/methodology-evidence.yaml` e non sono decisioni approvate.
- **Priorità idriche della coda.** Le domande idriche prioritarie sono **#5** `water-regional-classification-comparability`, **#6** `water-lombardia-qualifiers-units-and-limits`, **#10** `water-pesticides-and-pfas-qualifiers`, **#12** `wastewater-register-scope-and-licence`, **#20** `ws3-puglia-bathing-assessment-period`, più le domande cross-domain **#9** `cross-domain-identifiers-and-comparisons` e **#22** `ws3-source-term-identity-evidence`. Restano attive le dipendenze sprint WISE `eea-wise-wfd-2022-it-status-recovered` e `wise-source-code-interpretation-and-acquepulite-transformation`, entrambe `awaiting_human_review`.
- **Confini di questa milestone.** Nessuna modifica al frontend, nessuna modifica ad AcquePulite, nessuna nuova acquisizione live, nessun contatto con publisher o esperti, nessun punteggio composito, nessuna pubblicazione. Le fasi della Sezione 8 sono una sequenza raccomandata per una milestone successiva, non lavoro svolto.

---

## 2. Snapshot WISE WFD 2022 recuperato — verifica e provenienza della trasformazione

### 2.1 Identità, byte e provenienza

| Attributo | Valore verificato |
|---|---|
| Dataset ID | `eea-wise-wfd-2022-it-status-recovered` |
| Snapshot ID | `bd6222831dba3a8767141784b8e68a08a07c57ddc531f76201f3d28bd23594a0` |
| File | `wise-wfd-2022-it-status.json` |
| Dimensione | 3.556.626 byte |
| SHA-256 | `73b4c6fd3980c6c5c214f7ae15eb473cdd38bcaf08c6d5551ae1526c953e8887` |
| `request_method` | `local_recovery` |
| `upstream_downloaded_at` | `2026-08-20T23:44:22.786Z` |
| Origine locale read-only | Clone AcquePulite, commit `8295e58b9aee05137cae8c88098d1eacfb4bf348`, path `backend/data/regional/wise-wfd-2022-it-status.json` |
| Accesso EEA diretto | Endpoint EEA MapServer/2 restituito **HTTP 403** il 2026-12-31 |
| Verifica wrapper vs byte EEA | **Non verificata in modo indipendente** byte-per-byte contro EEA |
| Natura del file | Wrapper creato da AcquePulite con attributi ArcGIS; **non è un'esportazione ufficiale EEA** |

Lo snapshot è quindi un artefatto recuperato con provenienza dichiarata e hash locale verificabile. Non va presentato come export ufficiale EEA né come prova di conformità o copertura completa. La fonte primaria per chiarire derivazione, versione e byte di riferimento resta EEA (`wise@eea.europa.eu`, `sdi@eea.europa.eu`; vedi `consultation-roadmap.md`).

### 2.2 Logica AcquePulite verificata (sola lettura)

La verifica read-only del commit `8295e58b9aee05137cae8c88098d1eacfb4bf348` (richiamata in `reports/acquepulite-compatibility.md`) ha accertato quanto segue.

- **Query.** `backend/fetchNationalBaseline.mjs` interroga
  `https://water.discomap.eea.europa.eu/arcgis/rest/services/WISE_WFD/WFD2022_SurfaceWaterBody_WM/MapServer/2`
  con `where=countryCode='IT'`.
- **Campi selezionati (16 `outFields` espliciti).** `OBJECTID`, `cYear`, `countryCode`, `euRBDCode`, `euSubUnitCode`, `euSurfaceWaterBodyCode`, `surfaceWaterBodyName`, `cLength`, `naturalAWBHMWB`, `swEcologicalStatusOrPotentialValue`, `swEcologicalAssessmentYear`, `swEcologicalAssessmentConfidence`, `swChemicalStatusValue`, `swChemicalAssessmentYear`, `swChemicalAssessmentConfidence`, `swChemicalStatusValueWithoutUPBT`.
- **Parametri di query.** `returnGeometry=false`, `orderBy=OBJECTID ASC`, paginazione da 2.000 record; controlli di accettazione: almeno 5.000 record e almeno 5.000 codici `euSurfaceWaterBodyCode` distinti.
- **Scrittura.** Wrapper con struttura
  `{metadata:{id,title,source_url,version:"2022 third River Basin Management Plan",license,downloaded_at,records}, records:[ArcGIS attributes]}`.
  **Nessuna trasformazione per record**: gli oggetti in `records` sono attributi ArcGIS grezzi.
- **Conseguenza.** I metadati del wrapper sono stati creati da AcquePulite; gli attributi provengono dalla risposta ArcGIS. La corrispondenza dei byte con un export EEA non è confermata (endpoint 403). Il campo `license` nel wrapper dichiara EEA/CC BY 4.0 ma non è una verifica di licenza indipendente.

### 2.3 Profilo dello snapshot e controlli di coerenza

Profilo dello snapshot recuperato:

- 6.876 record, 16 colonne; 0 duplicati esatti e 0 righe completamente nulle; `cYear` = 2022 in tutti i record; `countryCode` = `IT` in tutti; `euSurfaceWaterBodyCode` distinto in tutti i record (6.876 codici unici).
- **Stato ecologico/potenziale** (`swEcologicalStatusOrPotentialValue`): `1` = 304; `2` = 2.669; `3` = 2.015; `4` = 1.007; `5` = 215; `Unknown` = 666.
- **Stato chimico** (`swChemicalStatusValue`): `2` = 5.346; `3` = 897; `Unknown` = 633.
- **Stato chimico senza uPBT** (`swChemicalStatusValueWithoutUPBT`): `2` = 5.685; `3` = 558; `Unknown` = 633.
- **Differenza uPBT.** 339 corpi risultano in fallimento (`3`) con uPBT e buoni (`2`) senza uPBT; i conteggi `Unknown` restano invariati (633 in entrambi i campi).
- **Anni di valutazione.** Esempi osservati: `2017--2019`, `2014--2019`; non sono anni di monitoraggio né vanno rietichettati come “2022”.
- **Confidenza.** Valori `Unknown`/`Low` osservati; la mappatura tra etichetta e codice 0–3 resta da chiarire con EEA.
- **Tipo di corpo.** `naturalAWBHMWB` contiene l'etichetta “Natural water body”; `cLength` è presente come lunghezza stimata.
- **Geometria.** Assente nello snapshot (nessun campo/geometria; `returnGeometry=false`).

I conteggi sopra sono **controlli di coerenza aritmetica dello snapshot**, non statistiche ufficiali. Il totale di 6.876 corpi fluviali coincide con il totale nazionale della Tabella 4.2 del Rapporto ISPRA 427/26 per il terzo RBMP (RW 6.876; LW 347; TW 147; CW 393; totale 7.763), ma si tratta di **solo corroborazione nazionale aggregata**, non di validazione record-per-record. Non usare il conteggio come prova che ogni record o classe sia corretto.

### 2.4 Trasformazioni downstream AcquePulite (da non adottare né copiare)

La verifica read-only ha inoltre accertato le seguenti trasformazioni downstream, che **non vanno adottate né copiate** in EDH:

- `backend/wiseNational.js` mappa i codici ecologici 1–5 in `Elevato`/`Buono`/`Sufficiente`/`Scarso`/`Cattivo`; mappa lo stato chimico 2/3 in `Buono`/`Non buono`; converte `Unknown` in `null`; raggruppa per regione NUTS + nome fiume “pulito”.
- Il match con la geometria avviene solo tramite `euSurfaceWaterBodyCode` contro `SurfaceWaterBodyLine` (servizio WISE; layer 16), ma il file `wise-wfd-2022-it.geojson` è **assente** nel clone (manifest versione `2022-v1.7-2024-07`, SHA-256 `f58f982f...`, URL MapServer/16). Il baseline nazionale non è quindi caricabile in un clone.
- `backend/wfdClassification.js` combina classe ecologica e vincolo chimico in un `wfd_status` derivato di screening: **non è una classificazione WFD ufficiale** e non va adottato.
- Il README di AcquePulite documenta problemi noti: gli adapter regionali **sostituiscono** il baseline WISE (copertura 1.214/3.208; Toscana 11/831; Lombardia 18/551); 267 corpi non classificati; 270/478 stazioni non collegabili in modo affidabile; soglie stazione di 250 m accettate / 1.000 m in review (non la regola WISE dei 200 m); classificazioni 2014–2025 non separate; soglie di screening non tracciate a uno strumento legale; serie storiche Lombardia 2016 e ARPAE 2019 non comparabili con classificazioni 2014–2025.

**Regola EDH:** usare l'evidenza WISE per una lettura source-faithful dei campi e dei conteggi, separare sempre ecologico e chimico, preservare `Unknown` e non sostituire il baseline nazionale con adapter regionali.

---

## 3. Semantica ufficiale WISE WFD 2022 — campi, codici e regole

Fonti di riferimento: Direttiva 2000/60/CE (WFD) Allegato V §1.4.2 e direttive EQS 2008/105/CE e 2013/39/UE; pagine tematiche EEA Freshwater; **WISE WFD Reporting Guidance 2022 FINAL Draft V6.6** (26 ottobre 2023), pp. 46–48 e 59; **XSD `SWB_2022.xsd` / `WFDCommon_2022.xsd`**; **WISE GIS Guidance v7.0.6** (20 settembre 2023); **EEA WISE WFD Reference Spatial Datasets Technical Report v1.9** (1 settembre 2025). Lo snapshot recuperato va letto con queste regole, tenendo fermo che il wrapper non è un export EEA verificato.

### 3.1 Tabella dei campi e dei codici

| Campo | Valori / significato | Regola d'uso EDH | Fonte / limite |
|---|---|---|---|
| `swEcologicalStatusOrPotentialValue` | `1` Alto/High; `2` Buono/Good (stato o potenziale); `3` Moderato/Moderate; `4` Scarso/Poor; `5` Cattivo/Bad; `Unknown`; `Not applicable` (solo acque territoriali/TeW) | Preservare il token grezzo; separare sempre dallo stato chimico; `Unknown` e `Not applicable` non sono “buono” né “cattivo”. WFD Annex V §1.4.2: one-out-all-out per lo stato ecologico. Per HMWB/AWB si parla di **potenziale** (good potential), non di stato. | WFD; EEA Freshwater; Reporting Guidance pp. 46–48/59; XSD SWB_2022 |
| `naturalAWBHMWB` | `Natural`, `Artificial`, `Heavily Modified`; codice `1` non valido se non `Natural` | Distinguere Natural / AWB / HMWB; per AWB/HMWB usare “potenziale” e non “stato”. Conservare il valore originale. | XSD SWB_2022 |
| `swEcologicalAssessmentYear` | `YYYY` oppure `YYYY--YYYY` (es. `2017--2019`, `2014--2019`); `0000` per acque territoriali/TeW | È il **periodo di valutazione**, non l'anno di monitoraggio né `cYear`. Non rietichettare come 2022. | Reporting Guidance pp. 46–48 |
| `swEcologicalAssessmentConfidence` | `0` No info; `1` Low; `2` Medium; `3` High; `0` quando lo stato è `Unknown` | Preservare `Unknown`/`Low`; i criteri degli Stati membri possono variare. La mappatura tra etichetta (`Unknown`/`Low`) e codice numerico è **non risolta** e va chiesta a EEA. | Reporting Guidance pp. 46–48 |
| `swChemicalStatusValue` | `2` Good; `3` Failing to achieve good (il wording 2016 era “Poor”); `U`/`Unknown` | Separare dallo stato ecologico; non convertire `3` in “Poor” senza indicare la versione; `Unknown` distinto. Lo stato chimico 2022 **esclude** le sostanze 34–45 dal fallimento fino al 2027. | WFD; Reporting Guidance pp. 46–48/59; XSD SWB_2022 |
| `swChemicalStatusValueWithoutUPBT` | `2` Good; `3` Failing; `Unknown` (visti nello snapshot: 5.685 / 558 / 633) | **Non è definito nello XSD `SWB_2022`**. È una vista EEA aggiuntiva “without uPBT”, con base nella Direttiva 2013/39/UE: le uPBT possono essere mostrate separatamente, ma la mappa obbligatoria copre tutte le sostanze. Derivazione, elenco sostanze e versione sono **non risolti**: chiedere a EEA. Mostrare come campo derivato/separato con etichetta di provenienza, non come classificazione ufficiale. | XSD SWB_2022 (assenza); Direttiva 2013/39/UE; S06/S03 |
| `euSurfaceWaterBodyCode` | ISO2 + codice nazionale, univoco, 3–42 caratteri; uguale al `thematicIdIdentifier` dello spatial dataset | È l'identificativo primario del corpo idrico: usare per il join con geometrie e monitoraggio (insieme a versione/scheme), non il nome fiume. | XSD SWB_2022; WISE GIS Guidance v7.0.6 |
| `euRBDCode` | Codice del bacino idrografico/RBD di reporting | Unità di gestione/reporting, **non** un bacino idrografico idrologico né un confine di bacino. | XSD SWB_2022 |
| `euSubUnitCode` | Codice sub-unità; se non esiste sub-unità è uguale a `euRBDCode` | Unità di gestione/reporting distinta dal corpo idrico; non usare come identificativo di corpo. | XSD SWB_2022 |
| `cYear` | Ciclo RBMP: `2010`, `2016`, `2018`, `2022` | È l'anno di ciclo/reporting, **non** l'anno di monitoraggio né l'anno di valutazione. Nello snapshot è `2022` in tutti i record. | Technical Report v1.9 |
| `cLength` | Lunghezza stimata del corpo idrico (dove disponibile) | Stima opzionale: **non** è la lunghezza complessiva della rete fluviale. | Technical Report v1.9; snapshot |
| `surfaceWaterBodyName` | Nome visualizzato del corpo idrico | Solo display; **non** è un identificativo e non va usato per join. | XSD; evidenza locale |
| `swChemicalAssessmentYear` | Anno/periodo di valutazione chimica (presente tra i 16 campi) | Trattare come periodo di valutazione distinto da `cYear` e non come anno di monitoraggio. La semantica puntuale nel file non è stata verificata in questa sede: preservare il token grezzo. | Presenza nel file; analogia di reporting da verificare con EEA |
| `swChemicalAssessmentConfidence` | Confidenza della valutazione chimica (presente tra i 16 campi) | Preservare il token grezzo; non mappare automaticamente a 0–3 senza verifica EEA. | Presenza nel file; da verificare |
| `OBJECTID` | Identificativo record ArcGIS | Identificativo tecnico locale del servizio; non è un identificativo di corpo idrico e può cambiare tra release. | Risposta ArcGIS |
| `countryCode` | Codice paese ISO2 (`IT` nello snapshot) | Filtro di selezione `countryCode='IT'`; non sostituisce `euSurfaceWaterBodyCode`. | XSD/query |

### 3.2 Regole di lettura, versioni e limiti

1. **One-out-all-out.** Per lo stato ecologico WFD vale la regola one-out-all-out tra gli elementi di qualità; non ricombinare manualmente classi parziali in una classe complessiva. Non esiste un principio generale che autorizzi a combinare stato ecologico e stato chimico in un punteggio o in una classe unica.
2. **Stato vs potenziale.** Per HMWB/AWB la classificazione WISE è “ecological potential” (buono o migliore/migliore potenziale): usare il termine “potenziale” e non “stato ecologico”.
3. **Stato chimico e sostanze 34–45.** Nel reporting 2022 le sostanze 34–45 non causano fallimento dello stato chimico fino al 2027; non applicare retroattivamente regole future.
4. **Without uPBT.** Il campo non è nello XSD `SWB_2022`; la sua derivazione, l'elenco sostanze e la versione devono essere chiariti con EEA. Mostrarlo separatamente dallo stato chimico “ufficiale”, con evidenza del campo sorgente e della differenza (339 corpi nello snapshot).
5. **Anno di ciclo vs periodo di valutazione.** `cYear=2022` descrive il ciclo RBMP; `swEcologicalAssessmentYear` e `swChemicalAssessmentYear` descrivono il periodo di valutazione (es. `2017--2019`). Non rietichettare i periodi come “dati 2022”.
6. **Confidenza.** `Unknown`/`Low` non vanno convertiti in codici numerici senza chiarimento; i criteri nazionali possono variare. La confidenza è un attributo distinto dalla classe.
7. **Identificativi.** `euSurfaceWaterBodyCode` è univoco e corrisponde al `thematicIdIdentifier` spaziale; `euRBDCode`/`euSubUnitCode` sono unità di gestione/reporting, non bacini idrologici; `surfaceWaterBodyName` è solo display.
8. **Versioni e mismatch.** Il manifest idrografico AcquePulite riporta `2022-v1.7-2024-07` (SHA `f58f982f...`, URL MapServer/16), mentre il Technical Report EEA v1.9 è di settembre 2025 e descrive la release pubblica corrente (29 delivery 2019–2025; reporting WFD2022 completo). Il mismatch v1.7 vs v1.9 è **irrisolto**: non mescolare geometrie di versioni diverse con lo snapshot senza registrare versione e hashes.
9. **Geometrie.** Le geometrie WISE sono in WGS84 e **non sono editate né corrette** dalla EEA; possono contenere errori topologici o posizionali. Non vanno “riparate” silenziosamente; eventuali correzioni EDH devono essere separate, versionate e documentate.
10. **Esclusioni dalla pubblicazione.** I siti “not for publication” e i siti di **astrazione per acqua potabile** sono esclusi dai dataset spaziali WISE di riferimento. Non ricostruirli né pubblicarli.
11. **Limiti dello snapshot.** Lo snapshot non ha geometria, proviene da un wrapper AcquePulite non verificato byte-per-byte e non è un export ufficiale; va trattato come evidenza dichiarata, non come validazione EEA.

---

## 4. Matrice di comparabilità regionale

**Regole trasversali.** Nessuna scala colori comune e nessun conteggio nazionale pooled senza un crosswalk revisionato e approvato da un umano. Separare sempre matrice (fiume/lago/costiero/transizione/sotterraneo), periodo di valutazione, schema di classificazione, stato provvisorio e unità. `Unknown`, `ND`, `Not applicable`, vuoto, `<LOQ`, `<L`, `(-)`, `0` e valore numerico sono stati distinti. Nessuna conformità da un singolo campione; nessuna inferenza di prossimità, responsabilità o causalità. Le fonti e i limiti sono in `docs/consultation/methodology-evidence.yaml` e `reports/interoperability.md`.

| Fonte / dataset | Schema e cosa misura | Confronti legittimi (nello stato attuale) | Crosswalk necessario / fuorviante o bloccato |
|---|---|---|---|
| **WISE WFD 2022 Italia** (`eea-wise-wfd-2022-it-status-recovered`) | Stato ecologico/potenziale e stato chimico WFD 2022 per corpi fluviali; `cYear=2022`; periodi di valutazione variabili; campo without-uPBT derivato | Lettura field-level dello snapshot; distribuzioni interne per classe con `Unknown` distinto; confronto separato tra ecologico e chimico; differenza con/senza uPBT come campo derivato etichettato | Crosswalk verso etichette regionali, LIMeco e acque sotterranee; geometrie/versione v1.7 vs v1.9; join stazioni. **Bloccato:** conteggi nazionali pooled con regioni, scala colori unica, classe combinata/punteggio, rietichettatura 2022 |
| **ARPA Veneto LIMeco** (`arpa-veneto-limeco`) | Indicatore macrodescrittori nutrienti/ossigeno per corsi d'acqua; 5.111 righe fluviali 2010–2025; **non** è stato ecologico WFD completo | Pannelli separati Veneto per periodo/sito con etichette originali; conteggi raw | Crosswalk LIMeco → stato ecologico WFD necessario. **Fuorviante:** equiparare LIMeco a classe WFD, confrontarlo con WISE o aggregarlo in conteggi nazionali |
| **ARPA Lazio 2021–2023** (fiumi, laghi, marino-costieri, transizione, sotterranee) | Classificazioni WFD **provvisorie** 2021–2023 per matrice; 110 fiumi, 14 laghi, 20 costieri, 6 transizione, 209 sotterranee (13 righe tutte nulle); etichette `ND` | Pannelli separati per matrice, periodo e stato provvisorio; preservare `ND` come stato distinto | Crosswalk verso classi WISE e verso altri schemi regionali necessario. **Bloccato:** conteggi pooled nazionali, scala colori comune, trattare `ND` come buono/cattivo, fondere matrici |
| **ARPA Veneto acque sotterranee qualità chimica 2025** | 291 righe; qualità chimica acque sotterranee basata su media annua vs D.Lgs. 30/2009 Allegato 3 (affermazione della pagina; testo non verificato integralmente); distinta dallo stato chimico WFD | Pannello separato acque sotterranee Veneto 2025 con riferimento legale dichiarato e caveat | Crosswalk verso stato chimico WFD e verso Lazio/Piemonte necessario. **Fuorviante:** confronto diretto con WISE superficiale o con classi ecologiche |
| **ARPA Lombardia acque superficiali 2016** (`ixjj-e763`) | Dati analitici storici 2016: 226.346 righe, 31 colonne, 4 duplicati esatti, date 2016-01-07..2016-12-29; parametri/unità misti, campi `segno`, `valore_testuale`, `valore_numerico`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, limiti | Conteggi raw e ispezione sorgente; pannelli source-specific dopo dizionario campo/parametro/unità; mostrare il periodo storico 2016 | Crosswalk/dizionario di segno, normalizzazione, qualifier, limiti e unità necessario. **Bloccato:** conversioni, confronti di concentrazione, conformità, uso di `sqama`/`sqacma` come LOQ |
| **ARPA FVG chimica long-format e sedimenti** (`arpa-fvg-acque-*`) | 518.643 righe sotterranee, 959.573 superficiale interne, 277.147 marino-costiere-transizione, 5.577 sedimenti; formato lungo con CAS/parametro/unità/matrice/risultato; nessun duplicato esatto; nessun dizionario | Conteggi raw/distinct; pannelli per fonte e matrice dichiarata; preservare CAS vuoto e `Matrice` come categoria del corpo idrico | Crosswalk parametro/unità/matrice di campione/qualifier necessario. **Bloccato:** pivot/aggregazione, conversione tra unità assunte, confronti cross-regione |
| **ARPAV pesticidi e PFAS** (`arpa-veneto-fiumi-pesticidi`, `arpa-veneto-laghi-pesticidi`, `arpa-veneto-pfas-acque-prelevate`) | Fiumi: 64.053 righe/113 colonne (16.902 popolate + 47.151 righe vuote da virgole), µg/L; laghi 847 righe; PFAS: 16.204 righe/55 colonne, qualificatori `< LOQ`, `<10`, `(-)`, composti/matrici/unità miste (ng/L, µg/L, TFA µg/L), somme di 4/30 PFAS e isomeri | Conteggi popolati/vuoti; categorie di qualifier; pannelli separati per matrice/composto/unità | Crosswalk qualifier/LOQ/definizione somme/isomeri/matrice necessario. **Bloccato:** somme e aggregazioni cross-matrix/unità, sostituzioni, trend, uso retroattivo dei limiti D.Lgs 102/2025 |
| **Acqua potabile / conformità DWD** (DWD 2020/2184, D.Lgs 18/2023, D.Lgs 102/2025) | Parametri e valori parametrici per acqua destinata al consumo umano; regime distinto dalle EQS ambientali; D.Lgs 102/2025 prevede Sum PFAS 0,10, Sum 4 PFAS 0,02, TFA 10 µg/L (estratto; Allegato III 30-PFAS non recuperato integralmente) | Pannelli separati per periodo/regime legale e matrice; citare norma e data di efficacia; singolo campione non è conformità | Crosswalk verso EQS acque superficiali: **nessuno automatico** (scope e basi legali diversi). **Fuorviante:** applicare limiti DWD alle acque superficiali, applicare norme non retroattivamente, dichiarare conformità da un campione |
| **Balneazione** (Direttiva 2006/7/CE; D.Lgs. 116/2008; dati Puglia) | Classificazione stagionale/quadriennale delle acque di balneazione; classi eccellente/buona/sufficiente/scarsa; ≥16 campioni (o regole speciali) | Pannelli per stagione/area dopo chiarimento stagione e geometria; preservare `ND`/non abbinati | Crosswalk verso stato WFD: non automatico; **bloccato** overlay classi Puglia finché stagione 2024/2025 e geometria non sono confermate; nessuna conformità da singolo punto |
| **UWWTD e registro depuratori** (91/271/EEC; recast 2024/3019; D.Lgs 152/2006 Parte III; registro ARPAV gennaio 2024) | Registro amministrativo/tecnico di impianti pubblici (454 righe, 17 colonne, CC BY 3.0); 1 p.e. = 60 g BOD5/giorno; `uwwCapacity` capacità di progetto ≠ carico entrante `uwwLoadEntering` ≠ popolazione servita; `abitan_equiv` non è automaticamente capacità o carico | Pannello registro impianti/status separato da indicatori di performance; etichetta CC BY 3.0 distinta da CC BY 4.0 | Crosswalk definizioni SIT_ID/AE/stato/classificazione/`abitan_equiv` e relazione CSV–GeoPortale necessario. **Bloccato:** mappe di performance/conformità, copertura di servizio o ranking; recast non retroattivo al gennaio 2024 |
| **IED / E-PRTR / registri impianti** | Registri di impianti/installazioni e dichiarazioni di emissioni; non sono misure di qualità delle acque | Contesto separato per impianto/installazione, con identificativo e anno di reporting | Crosswalk identificativi impianto → scarico → corpo idrico/stazione necessario. **Bloccato:** equiparare emissioni o presenza impianto a qualità dell'acqua; inferenza per prossimità |
| **Registri eventi / contaminazione storica** | Eventi datati e attribuiti a una fonte (es. incidenti, contaminazione storica), distinti da monitoraggio e classificazione | Tabella eventi separata con data, fonte dichiarata, riferimento documentale e stato | Crosswalk verso corpi idrici/stazioni necessario per qualsiasi collegamento; **bloccato** attribuzione di responsabilità, causalità o impatto per prossimità; distanze solo con metodo/CRS/precisione/data e non come impact assessment |

---

## 5. Idrografia e associazione alle stazioni di monitoraggio

### 5.1 Candidati idrografici — stato, accesso e limiti

| Fonte candidata | Identificativi / geometria / scala | Accesso e stato | Limiti e regole d'uso |
|---|---|---|---|
| **WISE WFD 2022 SurfaceWaterBodyLine** (layer 16), **SurfaceWaterBody** poligono (layer 17), **MonitoringSite**; **centrelines WISE opzionali** (non complete) | Corpi idrici WISE con `euSurfaceWaterBodyCode` = `thematicIdIdentifier`; linee/poligoni; geometrie WGS84 non corrette; siti di monitoraggio con codici WISE; centrelines opzionali e non complete | Endpoint EEA ArcGIS restituisce **403** il 2026-12-31; il GeoJSON AcquePulite `wise-wfd-2022-it.geojson` è **assente**; manifest versione `2022-v1.7-2024-07` (SHA `f58f982f...`, URL MapServer/16) | Geometrie non editate/corrette, possibili errori topologici/posizionali; esclusi siti “not for publication” e astrazioni per acqua potabile; i monitoring site WISE **non sono un registro stazioni con date di attività**; centrelines non complete; layer/versione da verificare |
| **EEA WFD Reference Spatial Datasets v1.9** (Technical Report 1 settembre 2025) | Dataset spaziali WFD di riferimento: GPKG/ArcGIS/WMS; copertura WFD2022 completa; 29 delivery 2019–2025; geometrie WGS84 | Record pubblico EEA SDI, licenza **CC BY 4.0**, contatto `sdi@eea.europa.eu`; download non acquisito in questa sessione | Versione da fissare e verificare con SHA; mismatch con `2022-v1.7-2024-07`; non correggere geometrie silenziosamente; esclusioni not-for-publication/abstraction |
| **WISE WFD Database — EEA Datahub / Discodata** | Database descrittivo WISE WFD (1°, 2°, 3° RBMP) distinto da WISE SoE Water Quality ICM | Discodata ha restituito **503** nei probe; non acquisito | Fonte ufficiale candidata per chiarire copertura/campi; non sostituisce lo snapshot senza verifica |
| **EEA ECRINS v1** | 181.071 FEC (feature elements/catchments), ~62 km², scala 1:250.000, dataset 2012; non sono WFD water bodies | EEA Datahub; licenza **CC BY 4.0** | Unità idrografiche/catchment, non corpi idrici WFD né loro ID; scala/versione diversa; non estendere automaticamente la licenza ad altre fonti |
| **Copernicus EU-Hydro River Network 2006–2012 v1.3** | Rete fluviale; **EPSG:3035**; scala 1:30.000; MMU 1 ha; 2006–2012 | Novembre 2020, DOI `10.2909/393359a7-7ebd-4a52-80ac-1a18d5f3db9c`; Copernicus data policy | Validazione dichiarata “Not yet validated”; nessun ID WFD; non sovrapporre automaticamente a WISE; licenza distinta |
| **MASE Geoportale Nazionale — WFS `Aste_fluviali`** | Layer `ID.RETICOLO.FIUMI_PRINCIPALI_SECONDARI`, `ID.RETICOLO.FIUMI_TORRENTI`, `ID.RETICOLO.CORSI_ACQUA` (1:250.000), `ID.RETICOLO.ELEMENTI_IDRICI` (1:10.000); EPSG:4326; GML 3.1.1 | `http://wms.pcn.minambiente.it/ogc`; **HTTP-only**; metadati revisione 2013-01-23 `notConformant`; nessuna acquisizione effettuata (`docs/ws3/acquisition-handoff.md` righe 22–47) | Licenza da verificare (AGID HVD cita CC BY 4.0 per 1:250k, ma serve notice ufficiale); nessun ID WFD; metadati obsoleti/non conformi |
| **ISPRA SGI / RNDT idrografia 1:250k** | Catalogo SGI/RNDT; metadati e servizi WFS/GPKG/MapServer | SGI **403**, WFS/GPKG **503**, `sinacloud` MapServer espone **61.978 polilinee** solo paginate in Esri JSON; contatti record INSPIRE `francesca.piva@isprambiente.it`, `sinaservice@isprambiente.it`; licenza **CC BY 4.0 per i metadati 1:250k** | Fonte nazionale non WFD; accesso parziale/inaccessibile; nessun ID WFD; verificare ambito e licenza del dato, non solo dei metadati |
| **Geoportali regionali** | Reti/idrografia regionale con CRS e identificativi propri | Disponibilità variabile; non verificati come fonte primaria in questa sede | CRS e identificativi locali diversi; crosswalk necessario; non usare come sostituto WFD senza verifica |
| **INSPIRE HY / EF Technical Guidelines 2024** | Linee guida dati idrografia (HY) e elementi funzionali (EF); identificativi, lifecycle, representative point | Documentazione pubblica INSPIRE MIF | Checklist di modellazione, non dataset né licenza; usare per strutturare metadati e lifecycle |

### 5.2 Regole ufficiali WISE e modello di associazione

La **WISE GIS Guidance v7.0.6** stabilisce regole di reporting che vanno lette come tali:

- ogni sito di monitoraggio è associato a **uno e un solo** corpo idrico;
- il representative point del sito è interno al poligono oppure entro **200 m** da una linea;
- `featureOfInterestIdentifier` è tematico e accompagnato dallo **scheme**;
- preferire `euMonitoringSiteCode` a `eionetMonitoringSiteCode`;
- accuratezza geometrica adatta a **1:100.000**;
- lifecycle `wiseEvolutionType` (creation, deletion, aggregation, splitting, change, changeCode, changeBothAggregationAndSplitting, changeExtendedArea/Depth, changeReducedArea/Depth, noChange, reactivation) e stato identificatore (`valid-stable`, `valid-experimental`, `deprecated-superseded`, `deprecated-retired`, `invalid`).

**Il limite di 200 m è una regola di QC del reporting WISE, non una soglia universale per abbinare stazioni EDH.** Non va confuso con le soglie 250 m/1.000 m usate da AcquePulite (non adottate) né usato come tolleranza arbitraria di join.

**Modello EDH di relazione — separare claim diretti e candidati spaziali:**

1. **Join diretto per identificativo prima.** Ogni relazione diretta deve usare `euSurfaceWaterBodyCode` (uguale a `thematicIdIdentifier`) + versione + `scheme`, oppure un identificativo di sito WISE verificato (`euMonitoringSiteCode`/`eionetMonitoringSiteCode`) + versione. Conservare il valore grezzo e la provenienza; non normalizzare il codice in modo distruttivo.
2. **Join spaziale solo come candidato.** Se manca l'identificativo, registrare un'associazione candidata separata, con CRS/trasformazione esplicita, precisione nativa, geometria sorgente e data/versione. Usare un **left join** che conservi i record senza match e registri: `match`, `multiple`, `outside`, `boundary_margin`, `ambiguous_boundary`, `invalid_geometry`.
3. **Nessun join per nome o coordinate.** `surfaceWaterBodyName`/nome fiume pulito e coordinate senza CRS non sono chiavi di join. Il raggruppamento AcquePulite per regione NUTS + nome fiume pulito non va riprodotto.
4. **Punti al confine e geometrie invalide.** Un punto vicino a un confine è ambiguo (incertezza del punto-in-poligono); mostrarlo come ambiguo e non attribuirlo automaticamente. Escludere dalle eligibilità spaziali le geometrie invalide; se si usa il contesto ISTAT, restano invalide le quattro geometrie `072037` Rutigliano, `072040` Sannicandro di Bari, `081019` Santa Ninfa, `087009` Bronte (da mantenere con profilo testuale e geometria nulla).
5. **Nessuna soglia metrica arbitraria.** Non applicare 200 m, 250 m o 1.000 m come criterio di join EDH. La regola WISE 200 m è solo QC di reporting; le soglie 250/1.000 m sono un precedente AcquePulite da non adottare.
6. **Claim separati.** Conservare separatamente l'associazione dichiarata dal registro (es. codice comune/stazione) e il candidato spaziale; il contenimento geometrico non sovrascrive il codice sorgente né crea storia di ubicazione, copertura o esposizione.
7. **Nessuna attribuzione per prossimità.** La vicinanza di una stazione, di un impianto o di un sito a un corpo idrico non è prova di impatto, responsabilità o esposizione.
8. **Monitoring site WISE.** I siti WISE sono siti di reporting associati a corpi idrici; non sono un registro delle stazioni con date di attività operative né una prova di copertura nel tempo.

---

## 6. Regole di rappresentazione del contesto ambientale

Le entità del contesto ambientale non sono intercambiabili. Nel modello EDH vanno distinte almeno:

- **impianto / facility / plant** (infrastruttura di trattamento o impianto industriale);
- **agglomerato / agglomeration** (unità UWWTD di popolazione e carico);
- **installazione / installation** (unità IED/E-PRTR);
- **sito / site** (sito o area interessata, distinto dal procedimento amministrativo);
- **scarico / discharge** (punto/portata autorizzata o dichiarata);
- **permesso / permit** (atto autorizzativo, con riferimento e validità);
- **monitoraggio / monitoring** (stazione, campione, osservazione, metodo);
- **classificazione / classification** (classe WFD/LIMeco/balneazione/ecc. con schema, matrice, periodo);
- **evento / event** (accadimento datato e attribuito a una fonte);
- **procedura / procedure** (es. procedimento amministrativo di bonifica, distinto dal sito).

Regole minime:

1. **UWWTD e registro impianti.** UWWTD 91/271/EEC e il recast 2024/3019 sono regimi distinti: il recast è in vigore dal 1° gennaio 2025, con recepimento 31 luglio 2027 e abrogazione della 91/271 dal 1° agosto 2027, e **non è retroattivo al gennaio 2024**. Il registro ARPAV gennaio 2024 va letto sotto il regime previgente e con D.Lgs. 152/2006 Parte III per le autorizzazioni. Il registro è **amministrativo/tecnico**, non misura di performance o conformità.
2. **Capacità, carico, popolazione servita.** Distinguere capacità di progetto (`uwwCapacity` in p.e.), carico massimo medio settimanale entrante (`uwwLoadEntering`), carico generato, collettamento e popolazione servita. `abitan_equiv` non è automaticamente né capacità di progetto né carico; non usarlo per mappe di copertura o performance.
3. **EQS vs valori parametrici vs LOQ.** Le EQS (2008/105/CE, 2013/39/UE; D.Lgs. 172/2015 e D.M. 260/2010 per le acque) sono distinte dai valori parametrici dell'acqua potabile (DWD 2020/2184, D.Lgs. 18/2023, D.Lgs. 102/2025) e dal **LOQ analitico**. Un limite legale non è un LOQ; un LOQ non è un limite di conformità. Non applicare norme non retroattivamente (PFAS ARPAV 2013–2026 attraversa regimi diversi).
4. **Matrici.** Acqua, sedimento e biota sono matrici distinte con EQS/limiti distinti (es. PFOS: AA-EQS acque interne 0,00065 µg/L, acque altre 0,00013, MAC 36/7,2, biota 9,1 µg/kg). Non sommare né confrontare concentrazioni tra matrici senza conversione/regola approvata.
5. **Eventi storici.** Gli eventi di contaminazione storica vanno conservati in una tabella separata, con fonte attribuita, data e riferimento documentale; non vanno fusi con classificazioni o monitoraggio corrente né usati per attribuire responsabilità.
6. **Nessuna inferenza di prossimità.** Non derivare impatto, esposizione, responsabilità o causalità dalla vicinanza geografica. Se una distanza viene mostrata, riportare metodo, CRS, precisione, data e avvertenza che non è un impact assessment.
7. **Nessun punteggio composito.** Non creare indici o punteggi aggregati di inquinamento/qualità; non combinare stato ecologico e chimico in una classe unica; non usare il `wfd_status` di AcquePulite.
8. **Qualificatori e stati.** Conservare `Unknown`, `ND`, `Not applicable`, vuoto, `<LOQ`, `<L`, `(-)`, `0`, valori testuali e numerici come stati distinti; nessuna coercizione silenziosa a zero o missing.

---

## 7. Blocchi residui e decisioni del owner

| Blocco | Cosa manca | Chi decide | Impatto | Default operativo |
|---|---|---|---|---|
| **Licenza layer / privacy** | Termini layer-specific per MOSAICO WFS, ARPA Piemonte (`MapServer/2`), ARPAT/Toscana, ISS, EFSA MTX 12.0, CAS RN; base giuridica/privacy per indirizzi, coordinate, zone, small-cell | Owner + publisher + legale/privacy umano; nessun parere legale dagli agenti | Preview, download, ridistribuzione, mappe e snippet | Fail-closed: solo metadati puliti con attribuzione; nessun layer/riga non autorizzato |
| **Dizionari dei dati** | Significato di `segno`, normalizzazione, limiti e qualifier (Lombardia); qualifier `< LOQ`/`<10`/`(-)`, unità, matrici e somme (ARPAV PFAS/pesticidi); campi long-format e matrice di campione (FVG); campi MAR/incertezza (Lazio) | Publisher first (ARPA Lombardia, ARPAV, ARPA FVG, ARPA Lazio) + esperti chimici/statistici | Conversioni, concentrazioni, aggregazioni, conformità | Preservare raw; nessuna conversione/aggregazione; categorie distinte |
| **Crosswalk regionali** | Equivalenza semantica etichette regionali → classi WFD; LIMeco vs stato ecologico; acque sotterranee vs stato chimico WFD; provvisorietà e `ND` | Umani con ARPA Veneto/Lazio/Piemonte + EEA + esperti WFD | Scala colori comune, conteggi pooled, overlay interregionali | Pannelli separati per regione/matrice/periodo; etichette originali; nessuna scala unica |
| **Associazioni stazioni–corpi idrici** | Identificativi verificati, date di attività, accuratezza coordinate, storia di ricollocazione, gestione punti al confine; WISE monitoring sites non sono registro attività | EEA/ARPA/regioni + geoinformatico | Mappe stazioni, copertura, join con monitoraggio | Join solo per identificativo; candidati spaziali separati; nessuna soglia arbitraria |
| **Ri-acquisizione idrografia** | Download ufficiale WISE GPKG/ArcGIS/WMS v1.9 o versione concordata, con SHA, copertura e licenza; alternativa regionale/nazionale | Operatore di archivio + owner; permessi di rete | Geometrie per futura visualizzazione/join | Nessuna acquisizione live in questa milestone; nessun uso del GeoJSON mancante; nessuna copia non tracciata |
| **Accesso EEA** | Endpoint `MapServer/2` 403; Discodata 503; verifica byte wrapper vs EEA | Operatore/owner + EEA (`wise@eea.europa.eu`, `sdi@eea.europa.eu`) | Validazione indipendente e versione | Snapshot conservato come provenienza dichiarata, non come validazione EEA |
| **Versione WISE e without-uPBT** | Derivazione, elenco sostanze e versione di `swChemicalStatusValueWithoutUPBT`; mismatch `2022-v1.7-2024-07` vs v1.9; significato confidence Unknown/Low | EEA + owner/revisore scientifico | Uso del campo derivato e coerenza di versione | Trattare without-uPBT come campo separato non verificato; non combinarlo con lo stato chimico; non rietichettare date |
| **Revisione legale/privacy e pubblicazione** | Decisione per distribuzione × azione × campo × derivato; base giuridica, retention, small-cell; approvazione umana | Owner + consulente legale/privacy + revisori umani | Qualsiasi rilascio pubblico | Nessuna pubblicazione; nessuna approvazione da parte degli agenti; 22 record restano `awaiting_human_review` |

**Nessuna approvazione è registrata da questo handoff.** Le decisioni su metodologia, diritti, privacy e pubblicazione restano umane; gli agenti possono solo preparare bozze, test e record proposti.

---

## 8. Sequenza implementativa raccomandata per la futura milestone *River Consolidation*

Quanto segue è una **sequenza raccomandata**, non implementata in questa milestone. Non modificare frontend, AcquePulite, `decisions/methodology.yaml`, dati o altre documentazioni oltre ai due file consentiti. Tutti i 22 record restano invariati e `awaiting_human_review`.

### Fase 0 — Preservazione di snapshot, wrapper, metadati e provenienza

- Fissare il riferimento a `eea-wise-wfd-2022-it-status-recovered` con snapshot ID, file, dimensione 3.556.626 byte, SHA-256 `73b4c6fd...`, `request_method: local_recovery`, `upstream_downloaded_at`, origine AcquePulite commit/path e stato EEA 403.
- Conservare separatamente wrapper metadata e attributi ArcGIS; non riscrivere il file né normalizzare i record.
- Documentare che il wrapper non è export EEA e che la licenza dichiarata non è verificata indipendentemente.
- **Output:** record di provenienza e inventario file/hash; nota di non-validazione EEA.
- **Test:** verifica hash/dimensione; 16 colonne; 6.876 record; nessuna modifica ai byte.

### Fase 1 — Chiarimenti documentali con publisher ed esperti

- Inviare (solo dopo approvazione owner) le richieste di chiarimento a EEA WISE/SDI per derivazione e versione di without-uPBT, significato di confidence Unknown/Low, versione `2022-v1.7-2024-07` vs v1.9, byte di riferimento e copertura; ad ARPA Veneto per LIMeco/qualifier/depuratori; ARPA Lazio per ND/provvisorietà/radioattività; ARPA Lombardia per campi 2016; ARPA FVG per long-format; ARPA Piemonte/Regione Piemonte per licenza e periodo; ISPRA per idrografia SGI/RNDT; ISTAT per contesto territoriale se necessario; e, ove necessario, esperti scientifici/statistici con le modalità della roadmap di consultazione.
- Usare i contatti di `docs/consultation/expert-shortlist.md` e le 21 bozze personalizzate in `docs/consultation/outreach/README.md` e nei singoli file `docs/consultation/outreach/01-eea-wise-wfd.md` … `21-cas-licensing.md` (4 in inglese, 17 in italiano; nessuna email generica; mappatura domanda→bozza `OD-01…OD-22` in `docs/consultation/expert-question-matrix.yaml`; nessun contatto inviato da questo pacchetto).
- **Output:** risposte documentate e record di decisione (vedi `consultation-roadmap.md`).
- **Test:** ogni risposta registrata con data, riferimento/versione, ambito; nessuna promozione automatica ad `approved`.

### Fase 2 — Mappatura canonica WISE e test sui campi

- Definire una mappatura canonica source-faithful dei 16 campi, con:
  - etichette originali preservate;
  - codici 1–5 / `Unknown` / `Not applicable` distinti;
  - stato ecologico e stato chimico separati;
  - `cYear` separato da `swEcologicalAssessmentYear` e `swChemicalAssessmentYear`;
  - `naturalAWBHMWB` distinto (Natural/AWB/HMWB, potenziale per HMWB/AWB);
  - without-uPBT marcato come campo derivato non verificato;
  - nessuna mappatura automatica a classi regionali o a punteggi.
- Aggiungere fixture e test (vedi Sezione 8.9).
- **Output:** specifica di campo, test e fixture; eventuale preview interna source-faithful solo dopo revisione campi/diritti.
- **Test:** conteggi 6.876; 304/2.669/2.015/1.007/215/666; chimico 5.346/897/633; senza uPBT 5.685/558/633; differenza 339; `Unknown` non null/good; nessuna combinazione in `wfd_status`; nessuna rietichettatura 2022.

### Fase 3 — Acquisizione idrografia ufficiale (quando l'operatore lo consente)

- Acquisire, tramite operatore e con permessi espliciti, il dataset WISE WFD Reference Spatial v1.9 (o versione concordata) in GPKG/ArcGIS/WMS, verificando SHA-256, versione, copertura WFD2022, licenza CC BY 4.0 e contatto `sdi@eea.europa.eu`.
- In alternativa/contesto, valutare ECRINS, Copernicus EU-Hydro, MASE WFS, ISPRA SGI/RNDT e geoportali regionali solo con limiti e licenze documentati; non usare nessuna fonte come sostituto dei corpi WFD senza crosswalk.
- **Output:** ricevuta, hash, versione, copertura, licenza, inventario layer (SurfaceWaterBodyLine, SurfaceWaterBody, MonitoringSite, eventuali centrelines).
- **Test:** verifica integrità; nessuna modifica alle geometrie WGS84; esclusione siti not-for-publication/abstraction; registrazione mismatch di versione.

### Fase 4 — Join code-first e ledger delle stazioni

- Implementare il join diretto su `euSurfaceWaterBodyCode` + versione/scheme; conservare il join fallito come eccezione.
- Costruire un ledger di **candidati spaziali** per le stazioni, con CRS/trasformazione, precisione, data, left join, esito (`match`/`multiple`/`outside`/`boundary_margin`/`ambiguous_boundary`/`invalid_geometry`).
- Non usare nome fiume, coordinate-only, 200 m (QC WISE), 250 m o 1.000 m (AcquePulite) come regole di join; non attribuire inquinamento per prossimità.
- **Output:** ledger separato tra claim di registro e candidato spaziale; report di copertura e unmatched.
- **Test:** join solo per identificativo; 200 m ≠ 250/1.000 m; punto al confine ambiguo; 4 geometrie ISTAT invalide escluse dall'eligibilità spaziale; nessuna inferenza di prossimità.

### Fase 5 — Pannelli di comparabilità regionale (solo dopo crosswalk revisionato)

- Costruire pannelli separati per regione, matrice, periodo e stato provvisorio, con etichette originali (`ND`, provvisorio, LIMeco, qualifiche).
- Introdurre scale comuni o conteggi pooled solo dopo un crosswalk revisionato e approvato da un umano, con test positivi/negativi e provenienza.
- **Output:** pannelli separati source-faithful; matrice di confronto con stato `mapping_status`.
- **Test:** LIMeco non equiparato a WFD; `ND` non buono/cattivo; matrice/periodo separati; nessuna scala colori comune senza approvazione; nessun conteggio nazionale pooled.

### Fase 6 — Livelli di contesto ambientale separati

- Aggiungere, in tabelle separate, impianti/agglomerati/installazioni/siti/discarichi/permessi/monitoraggio/classificazione/eventi.
- Applicare le regole della Sezione 6 (UWWTD vs recast, capacità vs carico vs popolazione servita, EQS vs DWD vs LOQ, sedimenti/biota vs acqua, eventi storici, distanze con metodo/CRS/precisione/data).
- **Output:** contratto di entità e test di separazione; nessun punteggio composito.
- **Test:** registro depuratori non performance/conformità; `abitan_equiv` ≠ `uwwCapacity`/carico; EQS ≠ DWD ≠ LOQ; evento storico separato; nessuna causalità per prossimità.

### Fase 7 — Gate di pubblicazione e diritti

- Richiedere decisione umana per distribuzione × azione × campo × derivato; applicare default fail-closed; rimuovere campi/geometrie non autorizzati da mappe, download, ricerca, facet, cache e URL alternativi.
- Verificare licenze layer-specific, privacy, attribution, small-cell, CAS RN, ISS/ARPAT e termini EEA/EFSA; registrare revoca e test di assenza permesso.
- **Output:** matrice diritti/privacy approvata e bundle di pubblicazione con provenance e limiti.
- **Test:** permesso assente → withheld/404; nessun leak da ricerca/facet/export; revoca efficace; pubblicazione solo dopo decisione umana.

### 8.9 Test e fixture obbligatori (da implementare nella futura milestone)

1. **Conteggi 6.876.** Verificare 6.876 record, 16 colonne, 0 duplicati, 0 righe tutte nulle, `cYear=2022`, `countryCode=IT`, 6.876 `euSurfaceWaterBodyCode` distinti; conteggi ecologici 304/2.669/2.015/1.007/215/666; chimici 5.346/897/633; senza uPBT 5.685/558/633.
2. **Differenza uPBT.** 339 corpi passano da fallimento (`3`) con uPBT a buono (`2`) senza uPBT; `Unknown` resta 633 in entrambi i campi; mostrare il campo senza uPBT come derivato separato e non verificato.
3. **Unknown non null e non good.** `Unknown` non deve diventare `null`, `0`, “buono” o “cattivo”; `Not applicable` distinto; `0` non è `Unknown`.
4. **Separazione ecologico/chimico.** Stato ecologico/potenziale e stato chimico restano colonne distinte; nessuna combinazione in un'unica classe o in `wfd_status`; nessun punteggio composito.
5. **Nessun punteggio derivato.** Rifiutare `wfd_status`, screening score o qualsiasi indice combinato; test negativo su tentativo di combinazione ecologico+chimico.
6. **Separazione anni.** `cYear=2022` non è `swEcologicalAssessmentYear` (`2017--2019`, `2014--2019`); nessuna rietichettatura dei periodi come “2022”; `0000` TeW preservato.
7. **200 m vs 250/1.000 m.** La regola WISE dei 200 m è solo QC di reporting e non una soglia di join EDH; 250 m/1.000 m di AcquePulite non sono adottati né confusi con essa; nessuna soglia metrica arbitraria.
8. **Identificativo prima.** Join solo su `euSurfaceWaterBodyCode` + versione + scheme (o codice sito WISE verificato); nessun join per nome fiume, nome pulito, regione NUTS o sole coordinate; nessuna sostituzione del baseline nazionale con adapter regionali.
9. **Nessuna inferenza di prossimità.** Stazione/impianto/sito vicino a un corpo idrico non genera attribuzione di impatto, esposizione, responsabilità o causalità; distanze solo con metodo, CRS, precisione, data e caveat.
10. **Qualifier/ND/vuoti preservati.** `Unknown`, `ND`, `Not applicable`, `< LOQ`, `<10`, `(-)`, righe vuote, `0`, testo e numerico restano distinti; nessuna coercizione a zero/missing; somiglianze e somme non vengono espanse o aggregate senza regola approvata.
11. **Etichette regionali separate.** LIMeco non è stato ecologico WFD; Lazio provvisorio 2021–2023 e `ND` non sono classi WISE; Piemonte 2014–2019, Lombardia 2016, FVG long-format, ARPAV pesticidi/PFAS, acque sotterranee Veneto 2025 restano pannelli separati con etichette originali.
12. **Nessuna sostituzione del baseline.** Gli adapter regionali non sostituiscono il baseline WISE; nessuna copertura “1.214/3.208” o “Toscana 11/831” o “Lombardia 18/551” usata come baseline nazionale; nessun `wfd_status` derivato.
13. **Preview interna source-faithful.** Consentita solo dopo revisione dei campi e dei diritti; mostra dati grezzi/etichette originali e provenance, senza pubblicazione, senza download non autorizzati e senza mappe di performance/conformità.

---

## 9. Riferimenti interni e dossier

- Coda: `decisions/methodology.yaml` (22 record, tutti `awaiting_human_review`; protetta, non modificata).
- Evidenza: `docs/consultation/methodology-evidence.yaml`; ricerca: `docs/consultation/methodology-research.md`.
- Shortlist e matrice: `docs/consultation/expert-shortlist.md`; `docs/consultation/expert-question-matrix.yaml`.
- Dossier canonici del pacchetto di consultazione (percorsi relativi a `docs/consultation/`):
  - `dossiers/01-statistica-ambientale-e-osservazioni-censurate.md` (ID 01)
  - `dossiers/02-monitoraggio-atmosferico.md` (ID 02)
  - `dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` (ID 03)
  - `dossiers/04-chimica-ambientale-pfas-e-pesticidi.md` (ID 04)
  - `dossiers/05-contaminanti-alimentari-ed-efsa.md` (ID 05)
  - `dossiers/06-geografia-identita-e-storia-amministrativa.md` (ID 06)
  - `dossiers/07-siti-contaminati-e-bonifica.md` (ID 07)
  - `dossiers/08-licenze-privacy-e-pubblicazione.md` (ID 08)
- Evidenza locale: `reports/acquepulite-compatibility.md`, `reports/interoperability.md`, `docs/ws3/consultation.md`, `docs/ws3/products.md`, `docs/ws3/architecture.md`, `docs/ws3/acquisition-handoff.md`.
- Fonti primarie: Direttiva 2000/60/CE e direttive EQS; EEA Freshwater; WISE WFD Reporting Guidance 2022 V6.6 pp. 46–48/59; XSD `SWB_2022`; WISE GIS Guidance v7.0.6; EEA WISE WFD Reference Spatial Datasets Technical Report v1.9; EEA Datahub WISE WFD; ISPRA Rapporto 427/26 Tabella 4.2; fonti regionali e D.Lgs. 152/2006 / D.M. 260/2010 richiamate in `methodology-evidence.yaml` (S01–S15, S18–S21, S40, S44–S52).

*Fine del handoff. Nessuna implementazione, nessuna modifica a frontend o AcquePulite, nessuna approvazione; tutti i 22 record restano `awaiting_human_review`.*
