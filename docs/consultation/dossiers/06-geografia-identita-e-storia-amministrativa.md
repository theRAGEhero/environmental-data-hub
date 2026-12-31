# Dossier 06 — Geografia, identità e storia amministrativa

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** ISTAT (geografia/SITUAS), ISPRA (statistici e consumo di suolo), GRINS (custode del registro stazioni e WP0.2), ANPR/Ministero dell'Interno, geoinformatici, specialisti di vocabolari chimici e data steward.
> **Domande primarie:** `cross-domain-identifiers-and-comparisons` (#9), `ws3-municipality-vintage-links` (#15), `ws3-grins-station-territory-context` (#18). Per i rifiuti e i denominatori si veda il dossier 01; per le stazioni/aria il dossier 02; per privacy/licenze il dossier 08.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID / fonte | Editore / distribuzione | Periodo / vintage | Conteggi e stato |
|---|---|---|---|
| `istat-limiti-amministrativi-2026-generalizzati` | ISTAT; confini statistici generalizzati 10 m, ETRS89/UTM32N (`EPSG:32632`), CC BY 4.0 | vintage **2026-01-01** | 7.896 comuni; 7.892 geometrie valide; 4 geometrie invalide |
| Lista codici ISTAT (21 febbraio 2026) | ISTAT; pagina codici e `Elenco-comuni-italiani.xlsx` | aggiornamento 21-02-2026 | **7.894 comuni**; Sardegna recodificata dal 1-1-2026 (es. 092009→118006) |
| `ispra-consumo-suolo-2026-dati-principali` | ISPRA/SNPA; XLSX, `Comuni_2006_2025` | indicatori 2006–2025; file 2026 | `PRO_COM` a 4/5 cifre; 7.896 candidati lessicali con padding su 7.896 confini |
| `ispra-catasto-rifiuti-urbani-comunale-2024` | ISPRA; CSV `aa=2024`, CC BY 4.0 | 2024 | 7.384 candidati diretti su 7.762 con suffisso ISTAT 2026; 378 senza match |
| SITUAS | ISTAT; portale e report JSON (es. `pdata=01/01/2025&pfun=61`) | variazioni 1861–presente; XLSX 1991–2025 solo conteggi aggregati | atti, date di validità, ricostruzione codici/Traslazione; non è un crosswalk record |
| Archivio variazioni ANPR | Ministero dell'Interno/ANPR, concordato con ISTAT | aggiornato 12-12-2026 | 19.741 record: A=7.894, C=11.847; 14.051 `CODISTAT` distinti; `COD_DENOM` 1.058 non vuoti/746 distinti sparsi; nessun campo successore; `9999-12-31` non definito |
| `grins-aqclim-station-registry` + `grins-aqclim-lau-metadata` | GRINS; Zenodo 17605148, CC BY 4.0 | registro statico (data non dichiarata); LAU 2025 | 744 stazioni, 470 comuni distinti; 445/470 match di codice; 742/744 dentro un poligono; 701 concordanti/41 discordanti/2 fuori; `PRO_COM` 5 cifre |
| `eea-air-quality-it-2024-01`, `arpa-fvg-acque-sotterranee`, `efsa-pesticides-it`, `ispra-mosaico` | EEA, ARPA FVG, EFSA, ISPRA | contesto cross-domain | Sistemi di codice, unità, matrici e scope diversi (dettagli nei dossier 02, 03, 04, 05, 07) |

## 3. Il problema metodologico

### 3.1 Codici e confini: il vintage conta

Un **codice comunale non identifica da solo un territorio storico**. Al 21 febbraio 2026 i codici ISTAT sono 7.894, dopo due variazioni: il 31 gennaio 2026 Lirio→Montalto Pavese (7.896→7.895) e il 21 febbraio Castegnero+Nanto→Castegnero Nanto (codice 024129, 7.895→7.894). I confini 2026 rilasciati il 1° gennaio 2026 hanno ancora **7.896** comuni (vintage pre-febbraio). La Sardegna è interamente recodificata dal 1° gennaio 2026 (esempio 092009→118006). I codici storici non sono intercambiabili.

Quattro geometrie ISTAT risultano invalide: **072037 Rutigliano**, **072040 Sannicandro di Bari**, **081019 Santa Ninfa**, **087009 Bronte**. Vanno conservate con geometria nulla ma profilo testuale integro, escluse dall'eleggibilità spaziale e non usate per inferenze.

### 3.2 Fonti storiche e limiti

- **SITUAS** copre le variazioni dal 1861 al presente, con atti, date di validità, ricostruzione codici e report di Traslazione; il report JSON (es. `pdata=01/01/2025&pfun=61`) è interrogabile per data. L'XLSX 1991–2025 contiene però **solo conteggi aggregati**, non un crosswalk record; la storia demografica 1991–2025 contiene conteggi, non valori di popolazione. La stabilità di API/report va confermata con ISTAT.
- **ANPR** offre 19.741 record con date di validità (`DATAISTITUZIONE`, `DATACESSAZIONE`, `CODISTAT` valido nell'intervallo, `STATO` A/C/D, `COD_DENOM`). Non esiste un campo successore/fusione; `9999-12-31` è una sentinella non definita esplicitamente; il CSV ha header `ID_PROVINCIA` vs legenda `IDPROVINCIA`; la Tabella 45 "Comuni subentrati" (`DATASUBENTRO`) è un onboarding ANPR, non un crosswalk di fusione.
- **Eurostat LAU / INSPIRE AU-EF** fissano principi utili: LAU annuale con riferimento al 31 dicembre, vecchi codici non riutilizzati, tabelle di corrispondenza; INSPIRE AU richiede `inspireId`/`nationalCode`, inizio/fine del ciclo di vita, data di riferimento, nessuna sovrapposizione/lacuna; INSPIRE EF distingue representative point/geometria, `operationalActivityPeriod`, validità, mobilità e genealogia. Non sono un crosswalk storico automatico per i comuni italiani.
- **GRINS** dichiara il registro statico ma lo ha corretto per 3 coordinate duplicate e 32 record con area duplicata, **senza data di riferimento, accuratezza o storia di ricollocazione**. `Area comune` è etichettata km² ma i valori sono coerenti con m²; l'altitudine non ha unità; il fuso/giorno non è documentato; `PRO_COM` (5 cifre) e `PRO_COM_T` (temporaneo) sono incoerenti con i codici italiani a 6 cifre; `rural-nearcity` convive con tre classi di area.

### 3.3 Associazione registro vs geometria

Nei dati di profilo del progetto: 445/470 comuni del registro hanno un match di codice; 742/744 stazioni cadono dentro un poligono; 701 concordano con il codice del registro, 41 differiscono, 2 sono fuori. Esempio: **STA.IT0063A** (Piombino) ha nel registro `PRO_COM_T 049012`, coordinate WGS84 10.534167 / 42.939167, quota grezza 37 con unità non documentata. Il contenimento geometrico **non deve sovrascrivere** il codice del registro né creare un legame storico o di esposizione; l'incertezza del punto-in-poligono (Cheung et al. 2004, DOI 10.1023/B:GEIN.0000007725.41038.03) rende ambigua l'attribuzione di punti vicini al confine.

### 3.4 Identificatori cross-domain e comparazioni

I dataset usano sistemi di codice, unità, matrici e scope diversi: EFSA `paramCode.base.param`/SSD2; EEA `Pollutant` numerico; parametri/CAS delle acque regionali; ID procedura MOSAICO; coordinate in Gauss-Boaga, WGS84, gradi/minuti e virgola decimale. Nel profilo dei termini del progetto non esistono identità candidate né relazioni semantiche approvate (0 su 2.352 termini; 637 CAS solo sintatticamente validi; 0 identità). Vocabolari candidati: EFSA PARAM/SSD2, Eionet, WISE SoE ICM, WISE GIS, INSPIRE/ISTAT, CAS/ECHA/PubChem/QUDT. **Nessun join cross-domain, overlay silenzioso, punteggio composito o affermazione di esposizione è ammesso**; eventuali relazioni sono ipotesi con versione, autore e scope, da revisionare.

### 3.5 Documentazione autorevole, già chiaro e incerto

**Documentazione.** ISTAT codici/Novità 2026, confini 2026, SITUAS, lista comuni; ANPR archivio variazioni; Eurostat LAU/Reg. 1059/2003 e INSPIRE AU/EF; GRINS Zenodo 17605148 e articolo Scientific Data; Cheung et al. 2004; WISE GIS Guidance e WISE WFD XSD per gli identificatori; vocabolari EFSA PARAM/SSD2, Eionet, WISE SoE ICM; policy CAS/ECHA/PubChem/QUDT.

**Già chiaro.** Codici 7.894 (21-02-2026) vs confini 7.896 (2026-01-01); Lirio→Montalto Pavese e Castegnero+Nanto→Castegnero Nanto (024129); Sardegna 092009→118006; codici storici non intercambiabili; SITUAS XLSX solo aggregati; ANPR senza campo successore e `9999-12-31` non definito; 4 geometrie invalide; 445/470, 742/744, 701/41/2; 0 identità/relazioni approvate; coordinate in formati diversi.

**Incerto.** Vintage territoriale per ogni prodotto ISPRA e periodo; relazione ufficiale per fusione/scissione; stabilità API SITUAS; `9999-12-31` e header ANPR; data/accuratezza/ricollocazione registro GRINS e LAU; significato di `PRO_COM`/`PRO_COM_T`; `Area comune`/altitudine; punto al confine; gestione dei 378 diretti senza match; vocabolario/edizione per i crosswalk.

## 4. Domande per gli esperti

1. **Specialista vocabolari / data steward EFSA-EEA-ARPA-ISPRA.** *"Which authoritative vocabularies and geographic identifiers should be used for cross-domain joins?"*
2. **Geoinformatico / statistico / chimico.** *"What provenance and uncertainty metadata must accompany any proposed crosswalk?"* Fornire un esempio negativo per stesso nome/stesso CAS ma frazione/residuo diverso e un esempio positivo solo dopo verifica di matrice/unità/periodo/territorio.
3. **ISTAT / ISPRA.** *"Which geographic vintage applies to each ISPRA product and period, and what supported relation should be used for a split or merger?"*
4. **ISTAT / ISPRA.** *"Provide one positive and one blocked link with authority evidence and valid dates."* Per Lirio→Montalto Pavese e Castegnero+Nanto→Castegnero Nanto, quale relazione e atto ufficiale si applicano? Un codice invariato è sufficiente?
5. **GRINS custode registro / ISTAT.** *"Which reference date, coordinate accuracy and relocation history apply to the station registry and LAU file?"* Cosa significano `PRO_COM` a 5 cifre e `PRO_COM_T` temporaneo? Come si trattano `Area comune` (km² vs m²), quota senza unità e `rural-nearcity`?
6. **GRINS / ISTAT / geoinformatico.** *"What evidence justifies displaying a municipality link for a boundary point or an unresolved code/geometry discrepancy?"* Per STA.IT0063A o un caso discordante, fornire data, accuratezza e criterio di link; definire la politica per punti al confine e geometrie invalide.
7. **ISTAT SITUAS / ANPR.** SITUAS può fornire un output macchina con atti e date per fusioni/scissioni? `9999-12-31` in ANPR è una sentinella di fine validità? Esiste una relazione ufficiale successore o va ricostruita da atti?
8. **ISPRA / ISTAT.** Per i prodotti ISPRA 2024/2025 (rifiuti, consumo di suolo): qual è il vintage territoriale dichiarato, e come si mostrano i 378 diretti rifiuti senza match e le 4 geometrie invalide senza backcast?

## 5. Alternative scientificamente legittime e non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Registro territoriale datato e pannelli separati** (fallback sicuro) | `scheme`, `code`, `valid_from/to`, `boundary_vintage`, `indicator_period` separati; ogni fonte col proprio periodo; nessun backcast; geometrie invalide escluse dall'eligibilità ma con profilo testuale | Schede e mappe datate possibili; confronti cross-year e join storici bloccati |
| **B. Link contestuale a codice invariato** | Solo se supportato da autorità/atto/data e con scope esplicito; etichetta "contesto 2026" non "equivalenza storica" | Possibile dopo revisione; nessuna attribuzione di territorio storico |
| **C. Fusione/scissione tramite SITUAS** | Atto ufficiale + data; nessuna allocazione automatica di area/popolazione; mostrare solo relazioni documentate | Possibile dopo revisione; split/trasferimenti restano separati |
| **D. Associazione stazione: claim di registro + candidato geometrico separati** | `registry_municipality` distinto da `geometric_candidate_status=not_computed_pending_review`; punto al confine mostrato come ambiguo | Scheda stazione e contesto grezzo possibili; nessuna mappa di contenimento né esposizione |
| **E. Backcast 2024 su confini 2026 / match lessicale = equivalenza** | **Non difendibile / solo per illustrare il rischio:** 7.896 vs 7.894, fusioni e Sardegna; il match lessicale non prova territorio storico | Rifiutare; test di regressione |
| **F. Allocazione automatica di area/popolazione in fusione o scissione** | **Non difendibile senza atto e criterio espliciti** | Bloccare qualsiasi ripartizione |
| **G. Join cross-domain per nome, CAS o prossimità** | **Non difendibile:** identità ≠ comparabilità; coordinate senza CRS/versione non bastano | Nessun join automatico, overlay, punteggio composito o claim espositivo |
| **H. Geometria invalida usata per eligibilità spaziale o punto al confine attribuito automaticamente** | **Non difendibile:** geometria non valida e incertezza punto-in-poligono | Escludere dall'eligibilità; mostrare come ambiguo |

**Conseguenze per la piattaforma.** Bloccati: join storici, backcast al 2026, overlay territoriali e confronti cross-year, attribuzione a successori, qualsiasi join cross-domain, overlay silenzioso, punteggio composito o affermazione di esposizione, eligibilità spaziale su geometrie invalide. Consentiti: registro territoriale datato, pannelli separati per periodo/vintage, scheda stazione con claim di registro e candidato geometrico separati, contesto grezzo.

## 6. Implicazioni implementative e di validazione

- Campi: `boundary_vintage`, `indicator_period`, `source_scheme`, `code`, `valid_from`, `valid_to`, `geometry_status` (`valid`/`null_invalid_geometry`), `match_status` (`lexical_candidate_unverified`/`approved_relationship`), `registry_municipality`, `geometric_candidate_status`; per GRINS `pro_com_raw` (5 cifre), `pro_com_t_raw`, `coordinate_accuracy` (da acquisire), `relocation_history` (assente); per cross-domain `candidate_identity=null`, `approved_relationship=false`, `crs`.
- Regole: nessun backcast al 2026; nessuna conversione di `IstatComune` a `PRO_COM_T` senza verifica; non usare il match lessicale come equivalenza; non allocare area/popolazione; left spatial join con casi multipli/fuori/margine; nessuna storia di ubicazione attiva; nessuna inferenza di prossimità/esposizione.
- Test/fixture: 7.896 confini vs 7.894 codici (21-02-2026) vs 7.895 dopo Lirio; Sardegna 092009→118006; Agliè 001001/land `1001`/rifiuti `01001001` solo candidati; 4 geometrie invalide con geometria nulla e profilo testuale; fusione Castegnero+Nanto senza backcast; STA.IT0063A registro 049012 separato dal candidato geometrico; 41 discordanti/2 fuori; 445/470; 742/744; 701/41/2; ANPR 19.741 e `9999-12-31` non interpretato come data reale; cross-domain join rifiutato.
- Nessuna approvazione automatica; fail-closed su licenze e privacy (coordinate stazione, confini, dati territoriali).

## 7. Esempi visivi

**A. Stesso dato 2024, due rappresentazioni (schema illustrativo; non è una mappa reale).**

| Approccio | Cosa mostra | Esito |
|---|---|---|
| **Dated panels** (ammesso) | Pannello A: indicatore 2024 con il suo codice/vintage; Pannello B: confini 2026-01-01 (7.896) o lista 21-02-2026 (7.894), etichettati separatamente | Nessuna equivalenza implicita; lettore vede periodo e vintage |
| **Backcast su mappa 2026** (non difendibile) | Un unico colore comunale 2026 che ingloba valori 2024 e Comunità montane/aggregati | **Solo per illustrare il rischio:** nasconde fusioni, Sardegna e 378 mancati match |

```text
PANNELLO A — indicatore 2024          PANNELLO B — confini 2026-01-01
┌──────────────┬──────────────┐       ┌──────────────┬──────────────┐
│ Comune X     │ valore 2024  │       │ 7.896 codici │ 4 geometrie  │
│ (codice src) │ scope diretto│       │ PRO_COM_T    │ invalide     │
└──────────────┴──────────────┘       └──────────────┴──────────────┘
   Nessuna freccia di join automatico; relazione solo se approvata con atto/data
```

**B. Fusione Castegnero + Nanto → Castegnero Nanto (dati reali).**

| Data | Evento | Comuni | Relazione ammessa |
|---|---|---:|---|
| 2026-01-01 | Confini 2026 rilasciati (pre-febbraio) | 7.896 | Vintage separato |
| 2026-01-31 | Lirio → Montalto Pavese | 7.896→7.895 | Solo con atto/data SITUAS; nessuna allocazione automatica |
| 2026-02-21 | Castegnero + Nanto → Castegnero Nanto (024129) | 7.895→7.894 | Relazione documentata; nessun backcast |

**C. Stazione GRINS: claim di registro vs candidato geometrico (dati reali).**

| Claim | Valore | Stato |
|---|---|---|
| Codice nel registro | `PRO_COM_T 049012` (Piombino) | Claim della fonte, preservato |
| Coordinate | 10.534167 / 42.939167 (WGS84) | Preservate; accuratezza/epoca non documentate |
| Candidato geometrico | non calcolato | `not_computed_pending_review` |
| Diagnosi storica | 742/744 dentro un poligono; 41 discordanti; 2 fuori; 4 geometrie invalide | Evidenza da revisionare; nessuna sovrascrittura del codice |

## 8. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 7.896 vs 7.894; 19.741 record ANPR; 445/470; 41/2 | Verifica documentale |
| Definizione documentata | PRO_COM_T 6 cifre; LAU 31 dicembre; INSPIRE AU/EF; `wiseEvolutionType` | ISTAT/INSPIRE |
| Scelta geospaziale/statistica | join, buffer, punto al confine, CRS | Geoinformatico + revisione umana |
| Giudizio scientifico | comparabilità di sostanza/territorio; idoneità di un crosswalk | Esperto di dominio |
| Decisione legale | licenze, pubblicazione di coordinate e confini | Responsabile umano / legale |

## Fonti principali

- ISTAT codici comuni: https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ (confini generalizzati 2026: dataset `istat-limiti-amministrativi-2026-generalizzati`)
- ISTAT SITUAS: https://situas.istat.it/web/ ; report di esempio: https://situas-servizi.istat.it/publish/reportspooljson?pdata=01%2F01%2F2025&pfun=61
- ANPR archivio variazioni: https://www.anagrafenazionale.interno.it/area-tecnica/archivio-storico-dei-comuni/
- GRINS AQCLIM: https://zenodo.org/records/17605148 ; https://doi.org/10.1038/s41597-026-07712-3
- Cheung et al. 2004: https://doi.org/10.1023/B:GEIN.0000007725.41038.03
- Eurostat LAU / GISCO: https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units
- INSPIRE: https://inspire-mif.github.io/
- EFSA SSD2: https://doi.org/10.2903/j.efsa.2013.3424 ; Eionet pollutant: https://dd.eionet.europa.eu/vocabulary/aq/pollutant/view ; WISE SoE ICM: https://dd.eionet.europa.eu/datasets/latest/WISE-SoE_WaterQualityICM
