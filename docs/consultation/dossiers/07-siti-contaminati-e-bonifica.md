# Dossier 07 — Siti contaminati e bonifica

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** ISPRA (owner MOSAICO, geologia e servizio geologico), esperti di bonifica e scienza del suolo, geoinformatici, legale/licensing ISPRA, Regione Liguria per il contesto futuro amianto.
> **Domanda primaria:** `soil-mosaico-status-and-coverage` (#4). Per la licenza del layer e la disclosure si veda il dossier 08; per i confini comunali il dossier 06.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate.

## 2. Dataset e distribuzioni interessate

| Dataset ID | Editore / distribuzione | Periodo / riferimento | Conteggi e stato |
|---|---|---|---|
| `ispra-mosaico` | ISPRA; WFS `MOSAICO24:Procedimenti_anno_2024`, GeoJSON richiesto in `EPSG:32632`; licenza sito ISPRA CC BY 4.0 (salvo diverso), ma CSW/WFS senza campo licenza esplicito | documento MOSAICO 2024 (27-11-2024) con riferimento **1 gennaio 2024**; nessun campo release date nel layer | 17.545 feature; 3.905 `Contaminato`; 2.641 `Potenzialmente contaminato`; 1.422 celle con data esatta `1970-01-01`; 17.543/17.545 comuni principali corrispondono a ISTAT 2026 |
| Documento MOSAICO 2024 e Rapporto ISPRA 424/2025 | ISPRA | 2024 / 2025 | 38.695 procedimenti registrati, 17.545 visibili; Rapporto 424/2025: 38.556 procedure (esclusi SIN/Sardegna); registri regionali avviati 1999–2016 |
| Contesto futuro: layer amianto Liguria | Regione Liguria; 184 punti in `EPSG:3003`, layer di notifica | non ancora acquisito | **Non** è contaminazione né esposizione; metadati e licenza da verificare |

## 3. Il problema metodologico

### 3.1 Oggetto: procedimento amministrativo, non sito confermato

MOSAICO registra **procedimenti di bonifica**, non siti contaminati confermati. Le etichette pubbliche sono etichette amministrative:
- `Contaminato`: la procedura riporta superamento delle concentrazioni soglia di rischio (CSR) o attribuzione diretta nel procedimento;
- `Potenzialmente contaminato`: superamento delle concentrazioni soglia di contaminazione (CSC) in attesa di caratterizzazione e analisi di rischio;
- `Non contaminato`: sotto CSC/CSR;
- `In attesa di accertamenti analitici`;
- `Non disponibile`.

A queste si aggiunge lo **stato del procedimento** (in corso / concluso / sostituito), che non è lo stato di contaminazione. Il D.Lgs. 152/2006 Parte IV Titolo V (art. 240 definizioni, art. 242 procedura, art. 244/245 attivazione, art. 251 registri regionali, art. 252 SIN) definisce il quadro: art. 240 (d) potenzialmente contaminato = CSC superato in attesa di caratterizzazione/rischio; (e) contaminato = CSR superato; (f) non contaminato. Le etichette non sono prevalenza né rischio.

### 3.2 Geometria, comuni e data

- **Punto rappresentativo.** Ogni feature è un *representative point*, reale oppure convenzionale (centroide del comune principale), con simbolo distinto nel viewer. **Non è il perimetro del sito** e non va usato come confine o come base per un buffer di rischio.
- **Comune principale e aggiuntivi.** Il comune principale è quello al 1° gennaio 2024, codificato sulla lista ISTAT alla stessa data; sono possibili fino a 2 comuni aggiuntivi. L'ID nazionale (`IT` + regione + provincia + municipio + contatore) incorpora i codici territoriali **al momento dell'inserimento** ed è immutabile: non va decodificato come geografia corrente.
- **Data di attivazione.** `Data_di_attivazione = 1970-01-01` è una data **convenzionale** quando l'attivazione è sconosciuta o non utile; anche le date parziali sono convenzionalizzate. Nel WFS 1.422 celle hanno esattamente 1970-01-01; non vanno lette come data reale (l'incertezza è anche se tutte siano convenzionali nel WFS).
- **Copertura.** Il viewer ISPRA avverte che la copertura non è omogenea, completa o definitiva e che la scala massima è 1:25.000; il Rapporto 424/2025 parla di 38.556 procedure escludendo SIN e Sardegna e usa "sito" e "procedura" come sinonimi; i registri regionali partono tra il 1999 e il 2016. Confrontare regioni o contare "siti contaminati in Italia" non è difendibile.
- **Nessuna data di rilascio.** Il layer non espone un campo release/version: la versione esatta e l'aggiornamento oltre il 1° gennaio 2024 non sono documentati.

### 3.3 Licenza e diritti

La nota legale del sito ISPRA dichiara CC BY 4.0 salvo diverso; la Data Policy ISPRA (Delibera 31/CA 2023 art. 7) e la presentazione MOSAICO fanno riferimento a CC BY 4.0; il metadata Piemonte ha `useConstraints` CC BY 4.0. Tuttavia il record CSW/WFS **non contiene un campo licenza esplicito**: l'applicabilità della licenza site-wide al singolo layer va confermata dall'ufficio legale/owner (dettaglio nel dossier 08). In assenza di conferma, preview, download e ridistribuzione del layer restano bloccati; sono possibili metadati con attribuzione e avviso.

### 3.4 Contesto Liguria (futuro)

Un layer di notifica della Regione Liguria con **184 punti** in `EPSG:3003` riguarda l'amianto: è un livello di notifica/segnalazione, **non** una misura di contaminazione o esposizione. Non è stato acquisito né verificato; metadati, licenza e semantica vanno controllati prima di qualsiasi uso, e in ogni caso non va presentato come mappa di rischio.

### 3.5 Formulazioni pubbliche: sì, no, da chiarire

| Concetto | Formulazione ammessa | Formulazione da evitare |
|---|---|---|
| Oggetto | "Procedimento di bonifica registrato in MOSAICO" | "Sito contaminato confermato" |
| Etichetta `Contaminato` | "Procedimento con superamento CSR o attribuzione diretta nel procedimento" | "Sito contaminato" / "pericoloso" |
| Etichetta `Potenzialmente contaminato` | "Superamento CSC in attesa di caratterizzazione/analisi di rischio" | "Sicuramente contaminato" |
| `Non contaminato` | "Sotto CSC/CSR secondo il procedimento" | "Area pulita/sicura" |
| Altri stati | "In attesa di accertamenti analitici" / "Non disponibile" | "Non contaminato" |
| Data 1970-01-01 | "Data convenzionale/sconosciuta" | "Attivato il 1° gennaio 1970" |
| Punto | "Punto rappresentativo reale o convenzionale (centroide); non è il perimetro" | "Confine/contenimento del sito" |
| Comune | "Comune principale al 1° gennaio 2024 + eventuali comuni aggiuntivi" | "Il procedimento riguarda tutto il comune" |
| Conteggi | "Procedimenti nel layer, copertura non omogenea" | "Prevalenza/classifica regionale/rischio" |
| ID | "Identificativo persistente assegnato all'inserimento" | "Codice del territorio attuale" |
| Prossimità | "Nessuna inferenza di esposizione o rischio da vicinanza" | "Zona a rischio" / "esposti" |

### 3.6 Documentazione autorevole, già chiaro e incerto

**Documentazione.** Documento MOSAICO 2024 e definizioni; WFS `Procedimenti_anno_2024` e snapshot; Rapporto ISPRA 424/2025; D.Lgs. 152/2006 Parte IV Titolo V (art. 240, 242, 244, 245, 251, 252); nota legale e Data Policy ISPRA.

**Già chiaro.** Oggetto = procedimento, non sito; significato amministrativo di `Contaminato` (CSR/attribuzione diretta), `Potenzialmente contaminato` (CSC in attesa di caratterizzazione/rischio), `Non contaminato`, `In attesa`, `Non disponibile`; stato procedura distinto; 1970-01-01 convenzionale; punto rappresentativo reale o centroide; comune principale 1-1-2024 + fino a 2 aggiuntivi; ID immutabile; copertura non omogenea (38.695 registrati, 17.545 visibili, 38.556 nel Rapporto 424/2025); scala max 1:25.000; licenza layer non esplicita.

**Incerto.** Data di rilascio/versione del WFS; copertura regionale; quante 1.422 celle 1970-01-01 siano convenzionali nel WFS; stato procedura vs stato contaminazione; applicabilità della licenza site-wide al layer; aggiornamenti oltre il 1-1-2024; metadati/licenza del contesto Liguria.

## 4. Domande per gli esperti

1. **ISPRA MOSAICO / esperto bonifica.** *"How should Italian remediation-procedure statuses be presented without implying confirmed contamination?"*
2. **ISPRA MOSAICO / geoinformatico.** *"What territorial coverage assessment is needed before comparing regions?"*
3. **ISPRA MOSAICO / legale.** Qual è la data di rilascio/versione esatta del WFS `Procedimenti_anno_2024` e la copertura regionale? `1970-01-01` è convenzionale anche nel WFS? La licenza del sito ISPRA si applica al layer WFS?
4. **ISPRA MOSAICO / esperto bonifica.** Come si relazionano stato del procedimento (in corso/concluso/sostituito) e stato di contaminazione? Quali sono i ruoli del comune principale e dei fino a 2 comuni aggiuntivi, e come vanno mostrati senza attribuire il procedimento all'intero territorio?
5. **ISPRA MOSAICO / geoinformatico.** Come trattare le 1.422 celle `1970-01-01` e le date parziali convenzionalizzate in filtri, ordinamenti e cronologie? Esiste un modo per distinguere data reale e convenzionale nel layer?
6. **ISPRA MOSAICO / geoinformatico.** Come distinguere il representative point reale da quello convenzionale (centroide) e come impedire che venga letto come perimetro o rischio? Quali simboli e testi pubblici sono ammessi?
7. **ISPRA / Regione Liguria (contesto futuro).** Per il layer amianto con 184 punti in EPSG:3003: quali metadati, licenza, CRS, significato della notifica e limiti impediscono di interpretarlo come contaminazione o esposizione?

## 5. Alternative scientificamente legittime e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Scheda procedura con etichette originali e caveat** (fallback sicuro) | Mostrare etichetta amministrativa, stato procedura, data di riferimento, punto rappresentativo (reale/convenzionale), comune principale 1-1-2024, copertura non omogenea; nessuna mappa di prevalenza/rischio | Schede procedurali e distribuzione di conteggi con caveat possibili; mappe di contaminazione/rischio bloccate |
| **B. Conteggi per regione come conteggi amministrativi, con copertura esplicita** | Solo dopo chiarimento su copertura regionale, assenza di omissioni e denominatore; etichetta "procedimenti registrati nel layer al 1-1-2024", non "prevalenza" | Tabella comparativa possibile solo se il publisher fornisce copertura; altrimenti pannelli separati |
| **C. Punti su mappa (se diritti chiari)** | Solo con licenza confermata; simbolo distinto per punto convenzionale; avviso "punto rappresentativo, non perimetro"; nessun overlay di rischio o prossimità | Mappa di localizzazione possibile dopo conferma diritti; nessuna lettura di contaminazione |
| **D. “Prevalenza nazionale di siti contaminati” o mappa di rischio** | **Non difendibile / solo per illustrare il rischio:** procedimento ≠ sito; copertura non omogenea; 38.695 vs 17.545 vs 38.556 | Rifiutare; test di regressione |
| **E. Collasso in binario contaminato/non contaminato** | **Non difendibile:** perde `Potenzialmente`, `In attesa`, `Non disponibile`, stato procedura | Preservare tutte le etichette |
| **F. `1970-01-01` come data reale di attivazione** | **Non difendibile:** data convenzionale | Mostrare "sconosciuta/convenzionale"; escludere dalla cronologia |
| **G. Representative point come perimetro/buffer di rischio o comune aggiuntivo come attribuzione** | **Non difendibile:** punto reale o centroide; il procedimento non è di tutto il territorio | Nessuna geometria di sito né attribuzione territoriale |
| **H. Contesto Liguria come mappa amianto/rischio** | **Non difendibile:** layer di notifica, non contaminazione/esposizione; non verificato | Solo metadati/metadata futuri dopo verifica |

## 6. Conseguenze per la piattaforma

Bloccati: mappe di contaminazione, prevalenza o rischio; overlay siti/rischio; conteggi "siti contaminati" senza caveat; uso del representative point come perimetro; uso del comune aggiuntivo come attribuzione. Possibili: scheda procedura con etichette italiane e caveat; metadati e distribuzione di conteggi etichettata come procedimenti registrati nel layer, con copertura non omogenea e data di riferimento 1-1-2024. In assenza di licenza esplicita per il layer: preview/download/ridistribuzione negati; metadati con provenienza e avviso consentiti.

## 7. Implicazioni implementative e di validazione

- Campi: `procedimento_id` (immutabile, non decodificare), `etichetta_raw` (`Contaminato`/`Potenzialmente contaminato`/`Non contaminato`/`In attesa di accertamenti analitici`/`Non disponibile`), `stato_procedura`, `data_attivazione_raw`, `data_attivazione_convenzionale` (flag per 1970-01-01 e date parziali), `representative_point_type` (`reale`/`convenzionale`), `comune_principale_2024`, `comuni_aggiuntivi[]`, `reference_date` (2024-01-01), `release_version` (assente), `coverage_warning`, `geometry_epsg` (32632), `licence_status` (`site_notice_only`/`layer_confirmed`).
- Regole: preservare etichette italiane e stato procedura; nessun collasso binario; nessuna mappa di prevalenza/rischio; 1970-01-01 come sentinella convenzionale/sconosciuta; punto rappresentativo non perimetro; nessuna allocazione al territorio comunale; diritti per layer separati, fail-closed.
- Test/fixture: 17.545 feature, 3.905 Contaminato, 2.641 Potenzialmente, 1.422 celle 1970-01-01; EPSG:32632; punto convenzionale non diventa perimetro; 1970 escluso dalla cronologia e marcato "sconosciuto/convenzionale"; licenza layer assente → preview/download negati; 17.543/17.545 comuni principali su ISTAT 2026; nessuna conversione a prevalenza.
- Nessuna approvazione automatica; fail-closed su licenza layer e su eventuali dati di localizzazione/contesto.

## 8. Esempio visivo

**A. “Prevalenza nazionale” (non difendibile) vs distribuzione fedele alla fonte (dati reali).**

| Vista | Cosa mostra | Stato |
|---|---|---|
| “Siti contaminati in Italia” | 3.905 / 17.545 = 22% (calcolo sui soli record pubblici) | **Non difendibile / solo per illustrare il rischio:** procedimento ≠ sito, copertura non omogenea, 38.695 registrati e 38.556 secondo Rapporto 424/2025 |
| Distribuzione procedimenti nel layer al 1-1-2024 | 3.905 `Contaminato` · 2.641 `Potenzialmente contaminato` · altri stati · `1970-01-01` 1.422 celle (convenzionali) | Ammessa con caveat: "procedimenti registrati, non siti confermati; copertura non omogenea" |

```text
NON DIFENDIBILE:  "Prevalenza nazionale contaminazione" = 22%
                   ████████░░░░░░░░░░░░░░░░░░░░  (3.905 su 17.545 pubblici)

FEDELE ALLA FONTE: procedimenti nel layer (etichette originali, non sommare a sito)
Contaminato              ████████████████████████████████ 3.905
Potenzialmente contamin. ██████████████████████       2.641
Altri / non disponibile  ████████████████████████████████████ (resto)
1970-01-01 (convenz.)    ████████████                 1.422  ← esclusi dalla cronologia
```

**B. Data 1970-01-01: non è una data di attivazione (dati reali).**

| Trattamento | Cosa succede | Esito |
|---|---|---|
| Cronologia ingenua | 1.422 procedure risultano attivate il 1° gennaio 1970 | **Errore / non difendibile** |
| Trattamento corretto | 1.422 celle marcate "data convenzionale/sconosciuta", escluse da trend e filtri cronologici; mostrate come conteggio separato | Ammesso |

**C. Schema di mappa (non è una mappa reale).**

```text
┌──────────────────────────────────────────────┐
│ Procedimento (punto rappresentativo)       │
│  ● reale     ○ convenzionale (centroide)    │
│  etichetta: Contaminato / Potenzialmente / …│
│  comune principale 1-1-2024 + max 2 agg.    │
│  NO perimetro, NO buffer di rischio, NO     │
│  attribuzione all'intero comune            │
└──────────────────────────────────────────────┘
```

## 9. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | 17.545 feature; 3.905/2.641; 1.422 celle 1970; 38.695/38.556 | Verifica documentale |
| Definizione documentata | Contaminato = CSR; Potenzialmente = CSC; 1970 convenzionale; punto rappresentativo | D.Lgs. 152/2006 / MOSAICO |
| Scelta geospaziale | simbolo, filtro cronologico, scala, overlay | Geoinformatico + revisione umana |
| Giudizio scientifico | significato di prevalenza/rischio; idoneità a confronti regionali | Esperto di dominio |
| Decisione legale | licenza layer WFS, pubblicazione di punti e nomi | Responsabile umano / legale |

## Fonti principali

- MOSAICO documento dataset 2024: https://mosaicositicontaminati.isprambiente.it/docs/MOSAICO-Dataset2024-per-visualizzatore-pubblico1.0.pdf
- MOSAICO definizioni: https://mosaicositicontaminati.isprambiente.it/docs/MOSAICO-Definizioni1.0.pdf
- ISPRA Rapporto 424/2025: https://www.isprambiente.gov.it/files2025/pubblicazioni/rapporti/rapporto_424_2025.pdf
- ISPRA note legali: https://www.isprambiente.gov.it/it/note-legali
- D.Lgs. 152/2006: https://www.normattiva.it/
- Dati.gov.it dataset MOSAICO: https://www.dati.gov.it/node/view-dataset/dataset?id=6cb01abf-ffd6-42c5-b8d2-493071bc9e90
