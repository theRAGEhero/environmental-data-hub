# Roadmap di consultazione EDH — dall'evidenza documentale alle decisioni umane

**Data:** 2026-12-31
**Stato:** roadmap operativa per il owner. **Nessun contatto è stato inviato**; nessuna disponibilità, adesione o endorsement è implicita; nessun compenso, contratto o rimborso è stato promesso o concordato. Tutti i **22 record** di `decisions/methodology.yaml` restano `awaiting_human_review`.
**Ambito:** trasformare la ricerca documentale (`docs/consultation/methodology-evidence.yaml`, `docs/consultation/methodology-research.md`) e la shortlist (`docs/consultation/expert-shortlist.md`, `docs/consultation/expert-question-matrix.yaml`) in un piano di chiarimenti, consultazioni e decisioni tracciabili, secondo la regola *publisher clarification first*.
**Confine:** questo documento non autorizza contatti, non approva interpretazioni scientifiche/statistiche/geospaziali/legali e non autorizza pubblicazione o trattamento di dati. Le decisioni su privacy, licenze, pubblicazione e metodo restano umane. Gli agenti possono preparare bozze e test, non inviare email/PEC, non contattare nessuno e non registrare approvazioni.

---

## 1. Scopo e regole

1. **Nessun contatto inviato.** La shortlist è composta da **candidati** verificati su fonti pubbliche al 2026-12-31; nessuno è stato contattato. Non esistono disponibilità, adesione o endorsement. Niente compensi, contratti o rimborsi sono stati promessi o concordati.
2. **Approvazione del owner per ogni outreach.** Ogni contatto (email, PEC, telefono, riunione, questionario) deve essere rivisto e approvato dal owner del progetto prima dell'invio. Gli agenti non inviano email/PEC, non telefonano, non fissano riunioni e non contattano nessuno.
3. **Publisher clarification first.** Dove versione, scope, campo, copertura o licenza possono essere documentati dal produttore/dataset steward, chiedere prima al produttore; l'interpretazione scientifica, statistica o legale viene dopo. Le domande di inquadramento legale sono successive ai termini del publisher e non sostituiscono il parere legale del progetto.
4. **Niente dati grezzi non autorizzati.** Le richieste devono indicare dataset, release/versione, campo/domanda e il dossier pertinente; non inviare righe, campioni, geometrie, indirizzi o altri dati non autorizzati. Indicare sempre autorità, riferimento/versione, ambito, definizioni/esclusioni, casi positivi/negativi, condizioni d'uso.
5. **Le risposte sono evidenza, non approvazione.** Una risposta di publisher, ente o esperto va documentata come evidenza; non promuove automaticamente una regola, non autorizza ridistribuzione e non approva pubblicazione. La decisione va registrata da un umano responsabile nel formato della Sezione 4.
6. **Decisioni umane.** Privacy, diritti, licenze, pubblicazione, metodologia e interpretazioni scientifiche sono decise da umani competenti. I giuristi della shortlist possono fornire orientamento, non un parere legale vincolante; gli agenti non forniscono parere legale. Garante Privacy, AgID ed EDPB sono solo riferimenti istituzionali senza contatto verificato.
7. **Salute deprioritizzata.** Le dipendenze sanitarie (`eurostat-hlth_cd_asdr2`, `dpc-covid-2020-2025`) sono solo registrate: nessuna espansione della ricerca sanitaria, nessun join causale, nessuna interpretazione di esposizione, salvo futura decisione umana e disegno esplicito.
8. **Coda invariata.** I 22 record di `decisions/methodology.yaml` restano `awaiting_human_review`; nessun agente può modificare la coda o promuovere stati. Le proposte e i fallback sicuri restano tali finché un umano non registra una decisione.
9. **Tracciabilità.** Domande, classificazioni e percorsi dossier sono allineati a `docs/consultation/methodology-evidence.yaml` e `docs/consultation/expert-question-matrix.yaml`. I contatti sotto riportati sono quelli pubblici verificati nella shortlist; nessuna email è stata dedotta o inventata.

---

## 2. Classificazione attuale dell'evidenza

La classificazione è multi-etichetta (una domanda può avere più classificazioni); i conteggi non sommano a 22. Fonte: `docs/consultation/methodology-evidence.yaml`.

| Etichetta | Domande | Significato operativo |
|---|---:|---|
| `documentary_answer_available` | **0** | Nessuna domanda è chiusa dalle sole fonti documentali |
| `documentary_answer_partial` | **22** | Tutte le domande hanno risposta documentale parziale, non definitiva |
| `dataset_publisher_clarification_required` | **20** | Serve chiarimento del produttore/dataset steward (tranne #9 e #22) |
| `scientific_expert_required` | **14** | Serve interpretazione scientifica specializzata |
| `statistical_expert_required` | **12** | Servono metodo statistico, denominatori, censoring o incertezza |
| `geospatial_expert_required` | **6** | Servono CRS, vintage, geometrie, identità e precisione spaziale |
| `legal_or_licensing_review_required` | **5** | Servono decisioni umane su licenze, privacy o pubblicazione |
| `technical_implementation_only` | **0** nella coda a 22 | Presente solo in dipendenze supplementari (non è una domanda della coda) |
| `insufficient_evidence` | **0** nella coda a 22 | — |

**Lettura:** tutte le 22 domande sono parzialmente documentate; 20 richiedono prima un chiarimento del publisher; 14 richiedono anche scienza; 12 statistica; 6 geospaziale; 5 legale/licensing. **Tutto il lavoro di sviluppo non correlato può continuare** (`unrelated_work_can_continue: true` in tutte le voci). Le 22 domande restano `awaiting_human_review` finché un umano non decide.

### 2.1 Cosa può procedere subito (senza approvare interpretazioni)

- **Metadata atlas, inventario, provenienza, schede fonte** e link ai publisher con citazioni e stato licenza/privacy.
- **Profilazione tecnica deterministica** e conservazione dei byte/valori grezzi: conteggi raw/distinct, missingness, duplicati, righe vuote, token non numerici; nessuna interpretazione fisica.
- **Visualizzazioni text-first** di disponibilità tecnica e stato `withheld`; pannelli separati per fonte/periodo/matrice con etichette originali.
- **Indice lessicale dei termini sorgente** (senza identità canonica, senza grafico di concentrazione condiviso, senza espansione di somme/isomeri).
- **Ricerca e ispezione sorgente**; test di regressione su fixture e dati sigillati; regole di rifiuto/whitelist fail-closed.
- **Manutenzione documentale**: correzione dell'attribuzione EN-1544 → SSD2 structural metadata, registro fonti e dipendenze, boilerplate di provenance.
- **Lavori indipendenti**: profili comunali/stazioni/atlante e indice termini possono procedere nei limiti delle rispettive decisioni già previste, senza attendere la maggior parte delle domande idriche.

### 2.2 Cosa deve attendere revisione o chiarimento

- **Alimenti/EFSA:** riepiloghi numerici, confronti cross-release, stime/prevalenze, sostituzioni di non-detect, trend multi-anno.
- **Aria/EEA:** dichiarazioni di copertura completa, mappe/trend con `-9999` o flag non eleggibili, join stazione EEA ↔ GRINS, uso di `DataCapture` null.
- **Suolo/MOSAICO:** mappe di contaminazione/prevalenza/rischio, collasso degli stati, uso del representative point come sito.
- **Acqua:** conversioni/confronti di concentrazione Lombardia; scala comune di classi WFD regionali; sommatorie/pivot FVG e PFAS/pesticidi; aggregazioni Puglia/FVG con duplicati; copertura/performance impianti ARPAV; conclusioni di conformità radioattività Lazio; claim di rete Toscana; overlay classi balneazione Puglia; confronti WISE con etichette regionali senza crosswalk.
- **Territorio/rifiuti:** join storici comunali e backcast al 2026; allocazione automatica di aggregati ai comuni; vintage non confermati.
- **GRINS:** serie giornaliere numeriche, trend, mappe di esposizione, incertezza non acquisita.
- **Trasversale:** pubblicazione di campi/geometrie/derivati non autorizzati; identità chimiche canoniche e CAS pubblici; qualsiasi join cross-domain, punteggio composito o inferenza di esposizione/causalità.
- **Escluso in modo permanente finché non cambia una decisione umana esplicita:** punteggi compositi, join cross-domain automatici, inferenze causali/esposizione per prossimità, uso di `-9999` come concentrazione, backcast al 2026, deduplicazione silenziosa, pubblicazione senza decisione di diritti/privacy.

### 2.3 Mappa sintetica delle 22 domande e dei dossier

I percorsi dossier sono quelli canonici del pacchetto (`docs/consultation/dossiers/...`); verificare materializzazione e versione corrente dei file dossier prima di qualsiasi invio e usare il percorso come riferimento di pacchetto. Le domande idriche prioritarie sono **#5, #6, #10, #12, #20**, più le cross-domain **#9, #22**.

| # | ID domanda | Dossier | Classificazioni (vocabolario controllato) |
|---:|---|---|---|
| 1 | `food-pesticides-qualifiers` | `dossiers/05-contaminanti-alimentari-ed-efsa.md` | partial; publisher; scientific; statistical |
| 2 | `food-pesticides-coverage` | `dossiers/05-contaminanti-alimentari-ed-efsa.md` | partial; publisher; statistical |
| 3 | `air-eea-coverage` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; statistical |
| 4 | `soil-mosaico-status-and-coverage` | `dossiers/07-siti-contaminati-e-bonifica.md` | partial; publisher; scientific; geospatial; legal |
| **5** | **`water-regional-classification-comparability`** | `dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` | partial; publisher; scientific |
| **6** | **`water-lombardia-qualifiers-units-and-limits`** | `dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` | partial; publisher; scientific; statistical |
| 7 | `air-national-eea-units-and-sentinels` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; scientific; statistical |
| 8 | `mosaic-and-piemonte-licence-scope` | `dossiers/08-licenze-privacy-e-pubblicazione.md` | legal; partial; publisher |
| **9** | **`cross-domain-identifiers-and-comparisons`** | `dossiers/06-geografia-identita-e-storia-amministrativa.md` | scientific; geospatial; statistical; partial |
| **10** | **`water-pesticides-and-pfas-qualifiers`** | `dossiers/04-chimica-ambientale-pfas-e-pesticidi.md` | partial; publisher; scientific; statistical |
| 11 | `lazio-air-network-and-drinking-water-scope` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; scientific; statistical; geospatial |
| **12** | **`wastewater-register-scope-and-licence`** | `dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` | partial; publisher; legal; scientific |
| 13 | `regional-socrata-duplicates-and-long-format` | `dossiers/04-chimica-ambientale-pfas-e-pesticidi.md` | partial; publisher; statistical; scientific |
| 14 | `puglia-air-duplicate-rows` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; statistical |
| 15 | `ws3-municipality-vintage-links` | `dossiers/06-geografia-identita-e-storia-amministrativa.md` | partial; geospatial; publisher |
| 16 | `ws3-municipal-waste-reporting-scope` | `dossiers/01-statistica-ambientale-e-osservazioni-censurate.md` | partial; publisher; statistical |
| 17 | `ws3-grins-variable-support` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; scientific; statistical |
| 18 | `ws3-grins-station-territory-context` | `dossiers/06-geografia-identita-e-storia-amministrativa.md` | partial; geospatial; publisher |
| 19 | `ws3-toscana-sensor-publication-scope` | `dossiers/02-monitoraggio-atmosferico.md` | partial; publisher; scientific; legal |
| **20** | **`ws3-puglia-bathing-assessment-period`** | `dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` | partial; publisher; scientific; geospatial |
| 21 | `ws3-public-release-disclosure` | `dossiers/08-licenze-privacy-e-pubblicazione.md` | legal; partial; publisher |
| **22** | **`ws3-source-term-identity-evidence`** | `dossiers/04-chimica-ambientale-pfas-e-pesticidi.md` | partial; scientific |

**Dipendenze idriche prioritarie.** Oltre alle domande #5, #6, #10, #12, #20, #9, #22, restano attive le dipendenze sprint WISE `eea-wise-wfd-2022-it-status-recovered` e `wise-source-code-interpretation-and-acquepulite-transformation` (entrambe `awaiting_human_review`). Il quadro tecnico e i test sono in `docs/consultation/water-consolidation-handoff.md`.

---

## 3. Sequenza pratica, dipendenze e ordine suggerito

La sequenza è indicativa e asincrona. Il owner decide quali contatti approvare e in quale ordine; nessuna email/PEC parte senza approvazione. Le fasi 1–3 possono sovrapporsi parzialmente, ma le domande scientifiche/legali non devono precedere il chiarimento del publisher dove questo è possibile.

### Fase 0 — Owner: preparazione e decisione di scope (0–1 settimana)

**Obiettivo:** decidere cosa inviare, a chi e con quale canale, prima di qualsiasi contatto.

- Rivedere `docs/consultation/expert-shortlist.md`, `docs/consultation/expert-question-matrix.yaml`, `docs/consultation/methodology-evidence.yaml`, `docs/consultation/methodology-research.md`, `docs/consultation/water-consolidation-handoff.md` e questa roadmap.
- Rivedere le **21 bozze personalizzate** in `docs/consultation/outreach/README.md` e nei singoli file `docs/consultation/outreach/01-eea-wise-wfd.md` … `21-cas-licensing.md` (4 in inglese: 01, 02, 03, 21; 17 in italiano: 04–20; nessuna email generica; nessuna bozza inviata), insieme alla mappatura domanda→bozza `OD-01…OD-22` in `expert-question-matrix.yaml`, e decidere quali approvare, modificare o scartare.
- Scegliere lo scope: avviare tutte le richieste Phase 1 in parallelo oppure un sottoinsieme prioritario (idrico: #5, #6, #10, #12, #20, #9, #22 e dipendenza WISE).
- Confermare il canale: email ordinaria o PEC (ove pubblicata), ufficio prima dei nominativi; verificare i ruoli da confermare (C52 Bettinetti, C55 Restani) prima di qualsiasi contatto.
- Confermare il percorso di consulenza legale/privacy del progetto: i giuristi della shortlist non sono titolari dei dati né forniscono parere legale vincolante; le decisioni privacy/pubblicazione restano umane.
- Verificare ciascuna bozza prima dell'invio: destinatario, Cc, ruolo, canale, oggetto, testo, citazioni, path canonico del dossier e dati citati; rimuovere `Metadati per il titolare` e `Note per il titolare`, sostituire `[Nome e cognome del titolare]` con il firmatario approvato e approvare ogni singolo invio. Nessuna email generica o duplicata.
- **Nessuna email o PEC viene inviata dagli agenti.** Il owner (o un umano incaricato) invia e registra data, destinatario, oggetto e versione del testo.

**Output:** lista di contatti/bozze approvati con data e canale; nota di routing legale/privacy; eventuale sottoinsieme prioritario.
**Gate:** senza approvazione scritta del owner, Phase 1 non parte.

### Fase 1 — Chiarimenti scritti ai publisher (paralleli, basso sforzo; email mirate, non riunioni)

**Obiettivo:** ottenere risposte documentali verificabili da produttori/dataset steward su versione, campo, copertura, licenza. Le richieste sono mirate, una per ente/tema o combinate solo se dello stesso ente e chiaramente correlate; non sono riunioni. Inviare solo dopo approvazione owner; includere dataset/release, campo o domanda, dossier; non inviare dati grezzi.
**Bozze.** Tutte le bozze sono in `docs/consultation/outreach/`: **21 bozze personalizzate** (4 in inglese: 01, 02, 03, 21; 17 in italiano: 04–20), nessuna email generica e nessun invio. La mappatura domanda→bozza `OD-01…OD-22` è in `expert-question-matrix.yaml`.

| Ente / contatto (ID shortlist) | Email / PEC pubbliche | Domande | Bozze personalizzate | Cosa chiedere (in sintesi) |
|---|---|---|---|---|
| **EEA WISE Freshwater / EEA SDI** (C01) | `wise@eea.europa.eu`; `sdi@eea.europa.eu` | #5, #9, #22 | `01-eea-wise-wfd.md` | Campi/codici WISE WFD 2022; derivazione, elenco sostanze e versione di `swChemicalStatusValueWithoutUPBT`; significato confidence Unknown/Low; mismatch versione `2022-v1.7-2024-07` vs v1.9; byte/versione di riferimento; copertura; hydrography/GeoPackage e monitoring sites |
| **EEA Air Quality / Eionet SDI** (C02) | `sdi@eea.europa.eu`; `ServiceDesk@eea.europa.eu` | #3, #7, #9 | `02-eea-air-quality.md` | Filtri esatti Summary/List of URLs vs download; copertura e date attività stazioni; semantica di `-9999` e negativi; codici inquinante, unità, validity/verification; `DataCapture` null; dipendenza EEA air 2023 |
| **EFSA Data Collection / IDATA** (C03) | `data.collection@efsa.europa.eu` | #1, #2, #9, #22 | `03-efsa-data-collection.md` | SSD2/ChemMon: 3 righe `resType=LOQ` del file 2024, significato di `resVal`/`resValRec`/`resLOQ`, versione applicabile; sampling frame e copertura 2024 vs landing 2011–2024; `repCountry=N_A`; emendamento 2020; licenza FoodEx2 MTX 12.0 |
| **ISPRA Catasto Nazionale Rifiuti** (C07) | `catasto-rifiuti@isprambiente.it` | #15, #16, #21 | `12-ispra-catasto-rifiuti.md` | Scope direct/referral/aggregate/footer; token mancanti; denominatore percentuale; data popolazione/arrotondamento; vintage territoriale; esempi e casi senza match |
| **ISPRA MOSAICO** (C08) + **ARPA Piemonte** (C30) + **Regione Piemonte** (C31) | `mosaico@isprambiente.it`; `webgis@arpa.piemonte.it`; `info-geoportale@regione.piemonte.it`; `tutela.acque@regione.piemonte.it` | #4, #5, #8, #21 | `13-ispra-mosaico.md`; `16-arpa-piemonte-regione-piemonte-licenza.md` | MOSAICO: stato/copertura/date 1970-01-01, ruoli comunali, applicabilità del notice ISPRA al layer WFS. Piemonte: licenza `MapServer/2` e conflitto CC BY 4.0 vs CC BY-SA 4.0; ambito/periodo del layer (2014–2019) |
| **ARPA Veneto DRQA** (C11) + **URP** (C13) | `orac@arpa.veneto.it`; `drqa@arpa.veneto.it`; `urp@arpa.veneto.it` | #5, #10, #12, #22 | `05-arpa-veneto-acque.md`; `06-arpa-veneto-depuratori.md` | LIMeco vs stato ecologico WFD; etichette regionali, ND/provvisorietà; qualifier pesticidi/PFAS (`< LOQ`, `<10`, `(-)`), unità, matrici, somme/isomeri; registro depuratori: campi, `abitan_equiv`, stato, relazione CSV–GeoPortale e licenza CC BY 3.0 |
| **ARPA Lombardia URP** (C14) | `urp@arpalombardia.it`; PEC `arpa@pec.regione.lombardia.it` | #6, #13 | `07-arpa-lombardia.md` | Campi `segno`, `valore_numerico_normalizzato`, `sqama`, `sqacma`, limiti, valori testuali; dizionario e unità; 4 duplicati; duplicati Socrata 2013/analitico e serie storiche; instradamento ai referenti acque/aria |
| **ARPA FVG** (C16) + **Antonella Zanello** (C17) | `urp@arpa.fvg.it`; `antonella.zanello@arpa.fvg.it`; PEC `arpa@certregione.fvg.it` | #13 | `08-arpa-fvg.md` | Duplicati Socrata (NO2 max 45), chiave unica e causa; formato lungo acque/sedimenti: campi, unità, matrice di campione distinta da `Matrice`, CAS vuoto, somme, preprocessing/aggregazione |
| **ARPA Puglia** (C20/C21) + **Regione Puglia** (C22) | `sistemi.informativi@arpa.puglia.it`; `crm@arpa.puglia.it`; `acquaesalute@regione.puglia.it`; `opendata@regione.puglia.it` | #13, #14, #20, #21 | `10-arpa-puglia-sistemi.md`; `11-arpa-puglia-balneazione.md` | Aria 2023: duplicati, chiave stabile, unità/statistica temporale, MIME; balneazione: stagione 2024 vs intestazione 2025, finestra di valutazione, geometria v1.0, 2 ID/1 geometria non abbinati, duplicati; privacy/pubblicazione acque e balneazione |
| **ARPA Lazio** (C19) | `giada.marchegiani@arpalazio.gov.it`; `giorgio.evangelisti@arpalazio.gov.it` | #5, #11, #21 | `09-arpa-lazio.md` | Classificazioni 2021–2023 provvisorie, ND, matrici; registro aria 54 stazioni vs 55/53 e date attività; radioattività: MAR, `<`, incertezza, zone/codici, contesto; licenza e privacy di indirizzi/coordinate/zone |
| **GRINS** (C23) | `info@grins.it` | #17, #18, #21 | `15-grins-fasso-fustamoro.md` (bozza a C24/C25; C23 via ufficio) | Release AQCLIM, unità/statistica giornaliera/token `NA`/flag imputazione, companion incertezza; registro stazioni: data riferimento, accuratezza coordinate, ricollocazione; LAU `PRO_COM`/`PRO_COM_T`; condizioni di disclosure |
| **ISTAT SITUAS** (C26) | `geoportal.note@istat.it` | #9, #15, #16, #18 | `14-istat-situas.md` | Vintage geografico per prodotto/periodo; relazioni supportate per split/merge; codici storici e SITUAS; differenza confini 2026-01-01 vs lista 21 febbraio 2026; casi positivi/bloccati |
| **ANPR / Ministero dell'Interno** (C27) | `segreteriaservizidemografici@interno.it`; `assistenza.anpr.enti@sogei.it` | #15 | — (nessuna bozza dedicata nelle 21; follow-up dopo C26/C07 e solo con approvazione owner) | Archivio variazioni comunali, `COD_DENOM`, date di validità, sentinella `9999-12-31`, assenza campo successore; solo dopo ISTAT/ISPRA e senza richieste massive o dati personali |
| **Comune di Monsummano Terme** (C29) + **ARPAT Toscana** (C28) | `info@comune.monsummano-terme.pt.it`; PEC `comune.monsummano@postacert.toscana.it`; `arpat.protocollo@postacert.toscana.it`; `web@arpat.toscana.it` | #19 | `17-comune-monsummano-terme.md` (Comune C29; ARPAT C28 senza bozza dedicata) | Proprietà/operatore delle 5 risorse 2025, statistiche, fuso orario, periodo previsto, giugno parziale, licenza esatta e ID pacchetto; ruolo ARPAT e distinzione serie validate |
| **ISS CeNSIA** (C33) + **Luca Lucentini** (C34) | `censia@iss.it`; `luca.lucentini@iss.it` | #5, #10, #21 | `18-iss-censia-pfas.md` | D.Lgs 102/2025, Sum PFAS/Sum 4 PFAS/TFA, Allegato III 30-PFAS e LOQ; distinzione da EQS e DWD; condizioni di notifica ISS per derivati; disclosure e privacy |
| **CAS — Chemical Abstracts Service** (C36) | `help@cas.org` | #22 | `21-cas-licensing.md` | Licenza per visualizzazione/ricerca pubblica di CAS RN; Common Chemistry CC BY-NC 4.0; condizioni d'uso (non è autorità di identità chimica) |

**Nota di canale.** Per gli enti con URP/PEC usare il canale indicato dal owner; le PEC non vanno usate senza approvazione umana. Per i nominativi (C17, C19, C34, C36) usare tono d'ufficio e richiedere eventualmente instradamento all'ufficio competente. Per EEA e ISTAT non esistono email personali verificate per i referenti citati nei documenti: instradare via ufficio C01/C02/C26.

**Output:** risposte scritte archiviate fuori Git (se contengono dati non pubblici) o in forma di verbale/sintesi approvata; ogni risposta registrata con data, autore, ente, riferimento/versione, scope.
**Cosa sblocca:** chiarisce versioni/campi/coperture/licenze alla base di #1–#8, #10–#22 (in particolare le 20 domande `dataset_publisher_clarification_required`); non sblocca da sola le interpretazioni scientifiche né la pubblicazione.

### Fase 2 — Consultazioni scientifiche Tier 1 (dopo/insieme alla Fase 1; 30–60 minuti o scritto, con dossier)

**Obiettivo:** chiarire interpretazione scientifica/statistica dopo (o in parallelo, quando indipendente dal publisher) i chiarimenti documentali. Ogni consultazione è mirata a domande circoscritte, con dossier e riferimenti; non è un endorsement. Registrare consenso a registrazione/trascrizione; confermare le conclusioni con il partecipante. I giuristi solo dopo i termini del publisher (Fase 1) e come inquadramento, non come parere legale vincolante.

| Contatto (ID shortlist) | Email pubbliche | Domande | Bozze personalizzate | Ruolo nella consultazione |
|---|---|---|---|---|
| **Stefano Polesello** (C38) — CNR-IRSA Brugherio | `polesello@irsa.cnr.it` | #1, #5, #6, #9, #10, #22 | `04-cnr-irsa-polesello-valsecchi.md` | Chimica analitica, PFAS/pesticidi, EQS, LC-MS/MS; qualifier `< LOQ`, `<10`, `(-)`, unità, somme, identità vs comparabilità; campi Lombardia segno/normalizzazione/limiti |
| **Sara M. Valsecchi** (C39) — CNR-IRSA Brugherio | `valsecchi@irsa.cnr.it` | #6, #10, #22 | `04-cnr-irsa-polesello-valsecchi.md` | Specialista PFAS: analisi, occorrenza, EQS, qualifier, unità, matrici, censoring, comparabilità |
| **Alessandro Fassò** (C24) — Università di Bergamo / GRINS | `alessandro.fasso@unibg.it` | #1, #3, #6, #10, #13, #17, #18 | `15-grins-fasso-fustamoro.md` | Statistica spaziale/ambientale, GRINS, denominatori, dati censurati, duplicati, incertezza |
| **Alessandro Fusta Moro** (C25) — Università di Bergamo / GRINS | `alessandro.fustamoro@unibg.it` | #17, #18 | `15-grins-fasso-fustamoro.md` | Data manager GRINS AQCLIM: metadati, struttura, variabili, documentazione release |
| **ARPA Lazio / ARPA Veneto / EEA** (uffici C19, C11/C13, C01/C02) | già in Fase 1 | #5, #10, #11, #21 | bozze già in Fase 1: `09-arpa-lazio.md`, `05-arpa-veneto-acque.md`, `06-arpa-veneto-depuratori.md`, `01-eea-wise-wfd.md`, `02-eea-air-quality.md` | Eventuali follow-up tecnici dopo le risposte dei publisher; non duplicare richieste già inviate |
| **Giuristi (solo dopo i termini del publisher)** — **Roberto Caso** (C56), **Giusella Finocchiaro** (C57), **Simone Calzolaio** (C58), **Nicola Brutti** (C59), **Alessandro Mantelero** (C60) | `roberto.caso@unitn.it`; `giusella.finocchiaro@unibo.it`; `simone.calzolaio@unimc.it`; `nicola.brutti@unipd.it`; `alessandro.mantelero@polito.it` | #8, #9, #11, #12, #19, #21, #22 secondo competenza | `19-roberto-caso-licensing.md` (C56); `20-giusella-finocchiaro-privacy.md` (C57); per C58/C59/C60 nessuna bozza dedicata nelle 21 (—), solo dopo i termini del publisher e approvazione owner | Orientamento su licenze/database rights, privacy/GDPR, informazione ambientale, re-identificazione e small-cell. **Non** sono titolari dei dataset, **non** forniscono parere legale vincolante, **non** autorizzano pubblicazione/riuso. Attivare solo dopo i chiarimenti dei publisher e con approvazione owner |

**Output:** note di consultazione (con consenso) e proposte di regola; registrazione nel workflow della Sezione 4.
**Cosa sblocca:** interpretazione scientifica/statistica di qualifier, censoring, unità, somme, incertezza e comparabilità (#1, #6, #9, #10, #17, #22, ecc.); non autorizza pubblicazione né sostituisce le decisioni umane.

### Fase 3 — Follow-up specialistico (attivato dalle risposte Fase 1 e dalle incertezze residue; 3–4 settimane)

**Obiettivo:** risolvere domande circoscritte rimaste dopo publisher/EEA/regioni. Contattare solo se il owner approva e solo dopo che il primo riscontro del publisher ha ridotto l'ambiguità; per i contatti senza email verificata, verificare prima il canale ufficiale (ufficio/ateneo) e non inventare indirizzi.

| Contatto (ID shortlist) | Email pubblica / canale | Domande | Ambito |
|---|---|---|---|
| **Sebastian Birk** (C40) — University of Duisburg-Essen | `sebastian.birk@uni-due.de` | #5, #9 | Comparabilità ecologica WFD, intercalibration, stato/potenziale, ND/provvisorio |
| **Gianluca Botter** (C41) — Università di Padova | `gianluca.botter@unipd.it` | #5, #9 (e contesto #18) | Idrologia, idrografia, topologia di rete fluviale, relazioni stazioni–corpi idrici |
| **Raffaella Balestrini** (C44) — CNR-IRSA Brugherio | `balestrini@irsa.cnr.it` | #5, #6 | Idrochimica, nutrienti, condizioni di riferimento WFD, indicatori LIMeco/nutrienti |
| **Marco Petitta** (C42) — Sapienza Università di Roma | **canale non disponibile nel pacchetto verificato**; verificare ufficio/ateneo prima di qualsiasi contatto | #5, #10 | Acque sotterranee, idrogeochimica, trasporto contaminanti |
| **Angela Boggero** (C43) — CNR-IRSA Verbania Pallanza | **canale non disponibile nel pacchetto verificato**; verificare ufficio CNR-IRSA | #5 | Laghi, limnologia, classificazione WFD lacustre, contesto ISS |
| **Maria Cristina Collivignarelli** (C45) — Università di Pavia | **canale non disponibile nel pacchetto verificato**; verificare ufficio/ateneo | #12 | Trattamento acque reflue, contaminanti emergenti, fanghi, campi registro depuratori |
| **Maria Antonia Brovelli** (C46) — Politecnico di Milano | **canale non disponibile nel pacchetto verificato**; verificare ufficio/ateneo | #9, #18 | GIScience, idrografia, CRS, precisione, limiti di overlay |
| **Giovanni Lonati** (C47) — Politecnico di Milano | `giovanni.lonati@polimi.it` | #3, #7, #19 | Aria: copertura, flag, sentinelle, PM10 Pianura Padana, sensori municipali |
| **Luca Ferrero** (C48) — Università di Milano-Bicocca | `luca.ferrero@unimib.it` | #7, #19 | Chimica dell'atmosfera, aerosol, PM, sensori low-cost, validazione |
| **Manuela Antonelli** (C49) — Politecnico di Milano | `manuela.antonelli@polimi.it` | #6, #10 | Trattamento acque, PFAS, microinquinanti, statistica di dati censurati |
| **Andrea Speltini** (C50) — Università di Pavia | `andrea.speltini@unipv.it` | #1, #10, #22 | Validazione metodi analitici, PFAS, contaminanti emergenti, qualifier, identità |
| **Francesco Bochicchio** (C35) — ISS | `francesco.bochicchio@iss.it` (o segreteria `prora.segreteria@iss.it`) | #11 | Radioprotezione, radon, acqua potabile, incertezza/qualità misure radiologiche |

**Cosa sblocca:** comparabilità WFD (#5), acque sotterranee e laghi, idrologia e stazioni, aria/sensori, PFAS/pesticidi e metodi analitici, radioattività (#11). Restano comunque necessarie decisioni umane e test; nessuna risposta è un'approvazione automatica.

### Fase 4 — Collaborazione futura / Tier 3 (senza scadenza; solo dopo decisione owner)

Contatti candidati per approfondimenti o collaborazioni successive, non primo contatto per le domande correnti. Email pubblicate nella shortlist (`docs/consultation/expert-shortlist.md`, C51–C55, C61–C63); **C52 Bettinetti** e **C55 Restani** richiedono conferma del ruolo attuale prima di qualsiasi contatto. Non presentare come consulenti né come endorser.

- **Antonio Di Guardo** (C51) — `antonio.diguardo@uninsubria.it` — destino ambientale, contaminanti organici, PFAS LC-HRMS, campionamento passivo.
- **Roberta Bettinetti** (C52) — `roberta.bettinetti@uninsubria.it` — ecologia lacustre, ecotossicologia, PFAS/contaminanti; **ruolo da confermare**.
- **Sara Villa** (C53) — `sara.villa@unimib.it` — ecotossicologia, PFAS, pesticidi.
- **Andrea Binelli** (C54) — `andrea.binelli@unimi.it` — ecotossicologia, bioindicatori, inquinanti persistenti.
- **Patrizia Restani** (C55) — `patrizia.restani@unimi.it` — contaminanti/residui alimentari; **ruolo attuale da confermare** (Professore a contratto A.A. 2026/27).
- **Monica Palmirani** (C61) — `monica.palmirani@unibo.it` — open government data, PSI, informatica giuridica, GDPR.
- **Oreste Pollicino** (C62) — `oreste.pollicino@unibocconi.it` — privacy, diritti digitali, data governance.
- **Massimo Monteduro** (C63) — `massimo.monteduro@unisalento.it` — diritto ambientale e informazione ambientale.

**Salute/epidemiologia:** nessuna espansione. Eurostat `hlth_cd_asdr2` e DPC COVID 2020–2025 restano solo registrati (`future_health_dependencies` in `methodology-evidence.yaml`); eventuale rivalutazione solo con decisione umana e disegno esplicito.

### 3.5 Tabella delle dipendenze e dei lavori paralleli

| Fase | Domande sbloccate / chiarite | Funzionalità bloccate | Lavori che possono procedere in parallelo |
|---|---|---|---|
| **Fase 0** | Definisce quali domande e contatti sono approvati; non sblocca contenuti | Tutti gli outreach non approvati | Metadata atlas, provenance, profiling strutturale, test, indice lessicale, schede separate, municipal/station/terms (nei rispettivi limiti), review documentale |
| **Fase 1 — Publisher** | Chiarisce 20 domande con `dataset_publisher_clarification_required`; in particolare #1–#8 e #10–#21 (le domande #9 e #22 non hanno `dataset_publisher_clarification_required`), oltre alle dipendenze WISE/EEA/EFSA/regionali | Claim di copertura completa; uso di campi/codici/sentinel senza versione; deduplicazione; aggregazioni; licenze layer; privacy disclosure; campi regionali; versioni WISE | Profilazione raw, contatori, QA strutturale, schede fonte, test fixture, pannelli separati source-faithful, catalogo/metadati, lavoro indipendente su comuni/stazioni/termini |
| **Fase 2 — Tier 1 scientifico** | #1, #5, #6, #9, #10, #11, #13, #17, #18, #22 (interpretazione, censoring, unità, statistiche, PFAS/pesticidi, GRINS) | Riepiloghi numerici, sostituzioni di non-detect, somme/pivot, confronti cross-release/cross-source, stime/prevalenze, incertezza GRINS | Metadata atlas, test di regressione, fixture, pannelli descrittivi separati; preparazione di bozze di regola e dossier |
| **Fase 3 — Follow-up specialistico** | #3, #5, #6, #7, #9, #10, #11, #12, #18, #19, #22 e temi specialistici (idrografia, laghi, acque sotterranee, aria, rifiuti, radioattività) | Overlay idrografia/stazioni, interpretazione WFD regionale, performance depuratori, radioattività, trend aria, sensori | Lavori indipendenti e metadata; test; raccolta di esempi positivi/negativi; nessuna pubblicazione |
| **Fase 4 — Tier 3** | Approfondimenti futuri, nessuna domanda corrente sbloccata direttamente | Nessuna funzionalità corrente dipende da questa fase | Tutto ciò che non richiede i loro contributi |
| **Decisioni umane + diritti/privacy** | Sblocca pubblicazione, preview, download, mappe e derivati dopo approvazione per dataset × azione × campo | Qualsiasi rilascio pubblico senza decisione | Metadati puliti con citazioni e provenienza (se consentiti); test di soppressione; audit |

### 3.6 RACI-like (ruoli decisionali)

| Attività | Owner umano | Revisore/esperto umano | Agenti (builder/researcher/reviewer) | Publisher/ente |
|---|---|---|---|---|
| Approvare contatti, scope, invio email/PEC | **A/R** | C | C (solo bozze/preparazione) | — |
| Fornire chiarimenti su dataset/campi/licenze | I | C | — | **R** |
| Registrare decisione metodologica (`approved`/`rejected`/`needs_evidence`/`withdrawn`) | **A/R** | **R** (competenza) | C (bozza, test, record proposto) | C (evidenza) |
| Approvare pubblicazione/privacy/legal | **A/R** (con consulente umano) | **R** (legale/privacy umano) | C (test, fail-closed) | C (termini) |
| Implementare modifiche e test | I | C | **R** (dopo decisione) | — |
| Mantenere `decisions/methodology.yaml` e i 22 stati | **A/R** | C | C (solo lettura; nessuna modifica) | — |

**Legenda:** A = accountable (decide); R = responsible (esegue/valuta); C = consulted (fornisce input); I = informed.

---

## 4. Workflow consultazione → implementazione

### 4.1 Record di decisione riproducibile (template YAML-like)

Per ogni decisione metodologica va creato un record separato dai dati sorgente e dal catalogo (ad esempio in `decisions/records/` o nella posizione che il owner approverà; **non** modificare qui `decisions/methodology.yaml`). Il record va compilato da un umano responsabile; gli agenti possono solo prepararne una bozza. La compilazione del template non equivale ad approvazione.

```yaml
decision_record:
  record_id: ""                      # es. DEC-YYYY-NNN
  question_id: ""                   # uno dei 22 ID di decisions/methodology.yaml
  queue_status_before: awaiting_human_review
  affected_datasets: []             # dataset ID + release/edizione
  affected_snapshots: []            # snapshot ID, file, SHA-256, versione
  evidence_sources:
    - type: documentary             # documentary | institutional_response | expert_opinion
      reference: ""                 # URL/DOI/file/verbatim locator
      version_or_date: ""
      scope: ""
      locator: ""                   # sezione/pagina/campo, se verificato
  expert_or_institutional_response:
    contact_id: ""                  # es. C01, C38...
    respondent_name: ""
    role: ""
    organisation: ""
    response_date: ""
    response_format: ""             # verbatim_with_consent | summary_confirmed | summary_only
    consent_to_record: null         # true | false | null (non registrare senza consenso)
    response_text_or_summary: ""
    endorsement_implied: false
  scope_of_applicability:
    datasets: []
    releases_or_snapshots: []
    fields: []
    matrices: []
    territories: []
    period: ""
    exclusions: []
  confirmed_interpretation: ""      # ciò che è effettivamente confermato, con limiti
  remaining_uncertainties: []
  approved_methodological_rule: null # null finché non approvata; altrimenti testo/regola versionata
  rule_version: ""                  # es. RULE-WATER-2026-001 v1
  required_implementation_changes: []
  required_regression_tests_fixtures: []
  publication_implications: ""      # cosa cambia per preview/mappa/download/pubblicazione
  rights_and_privacy_status: separate_human_review
  legal_advice_status: not_provided_by_agents
  review_status: proposed           # proposed | needs_evidence | approved | rejected | withdrawn
  reviewed_by: ""                   # nome e ruolo del responsabile umano
  review_date: ""
  supersedes: null
  supersession_review_triggers:
    - schema_or_source_change
    - scope_change
    - method_change
    - rights_change
  notes: ""
```

### 4.2 Istruzioni operative

1. **Chi registra la decisione.** Solo il owner o un revisore umano responsabile registra `review_status` e `reviewed_by`/`review_date`. Gli agenti possono preparare bozze, test e fixture, ma **non promuovono nulla ad `approved`** e non modificano la coda.
2. **Stati ammessi.** `proposed`, `needs_evidence`, `approved`, `rejected`, `withdrawn`. Nessuna promozione automatica da `proposed` a `approved`; il default è `needs_evidence` finché la decisione umana non è esplicita.
3. **Evidenza documentale vs opinione.** Distinguere sempre `documentary` (fonti primarie, guidance, XSD, atti) da `institutional_response` (chiarimento del publisher) e `expert_opinion` (parere di un esperto). Un parere esperto non è una fonte normativa; una risposta del publisher non è un'approvazione scientifica.
4. **Registrazione di interviste.** Registrare/trascrivere solo con consenso esplicito; se non c'è consenso, usare una sintesi. Confermare con il partecipante le conclusioni prima di considerarle evidenza. Il consenso a una consulenza non è un endorsement né un'obbligo di pubblicazione.
5. **Consulenza informale.** Una risposta informale non è un endorsement e non autorizza uso del nome; non citare come “approvato da” senza consenso scritto.
6. **Trigger di riesame/supersession.** Rivedere il record se cambia schema/sorgente, scope, metodo o diritti; registrare `supersedes` e la nuova versione. Non applicare retroattivamente regole nuove (es. ChemMon 2026, D.Lgs 102/2025, Direttiva 2024/2881).
7. **Dati originali preservati.** Il record di decisione non modifica né sostituisce dati grezzi, qualificatori, unità o byte; resta separato dai dati e dal catalogo. Le regole approvate referenziano fixture e test.
8. **Separazione diritti/scienza.** Il chiarimento del publisher non autorizza ridistribuzione; l'approvazione legale/privacy è separata dall'approvazione scientifica e non autorizza interpretazioni. Entrambe restano decisioni umane.
9. **Tracciabilità dei test.** Ogni implementazione deve citare `rule_version`, fixture e test di regressione; senza test e decisione il comportamento resta fail-closed/withheld.

### 4.3 Triage delle risposte

| Esito | Criteri | Azione | Stato proposto | Fallback / escalation |
|---|---|---|---|---|
| **Definitiva** | Risposta scritta con autorità, riferimento/versione, scope, definizioni/esclusioni, casi positivi/negativi, condizioni d'uso | Registrare come evidenza; il revisore umano valuta; preparare proposta di regola e test; non approvare automaticamente | `proposed` → eventuale `approved` umano | Se manca anche un solo requisito essenziale, trattare come parziale |
| **Parziale** | Risposta su alcuni punti, manca versione/scope/esempi o vi sono contraddizioni | Registrare la parte confermata; elencare le incertezze residue; decidere se inviare follow-up mirato (solo con approvazione owner); mantenere safe fallback | `needs_evidence` | Non colmare i vuoti con assunzioni; mantenere il fallback sicuro del dossier (`methodology-evidence.yaml`) |
| **Nessuna risposta** | Silenzio oltre la finestra concordata (es. 2–3 settimane), o risposta generica senza risposta alle domande | Registrare data, canale, tentativi; al massimo un sollecito approvato dal owner; poi documentare il mancato riscontro, usare il safe fallback e segnalare al owner | `needs_evidence` | Nessun dato inventato; nessuna nuova acquisizione/retry di endpoint senza nuova evidenza; il owner decide se sostituire la fonte o chiudere la domanda come non risolta |
| **Richiesta di parere legale / compenso / dati non autorizzati** | L'ente chiede di fornire dati grezzi o parere legale, o propone compensi/contratti | **Stop.** Non rispondere autonomamente; inoltrare al owner; documentare | `needs_evidence` | Escalation owner; nessun impegno economico o contrattuale; nessun invio di dati non autorizzati |
| **Conflitto tra risposte** | Due fonti/enti danno risposte incompatibili su versione, campo o licenza | Registrare entrambe le risposte come claim separati; non scegliere automaticamente; segnalare al owner | `needs_evidence` | Escalation owner/revisore; mantenere withheld finché non risolto |
| **Rischio privacy o diritti** | Risposta che rivela dati personali, richiede trattamento di dati sensibili o autorizzazione alla pubblicazione | Non pubblicare; non diffondere; segnalare immediatamente al owner e al referente privacy/legale | `needs_evidence` | Fail-closed; nessuna pubblicazione; eventuale cancellazione sicura dei dati non necessari |

**Regola sui solleciti.** Un sollecito è possibile solo se approvato dal owner e dopo una finestra ragionevole; non inviare più di un sollecito senza nuova evidenza. Per gli endpoint tecnici valgono le regole di acquisizione: non ritentare senza nuova evidenza (`docs/ws3/acquisition-handoff.md`).

---

## 5. Calendario suggerito (settimane relative)

Le finestre sono indicative e asincrone; non ci sono scadenze esterne né impegni di risposta assunti da terzi. Il owner può comprimere o estendere in base alle risposte.

| Fase | Finestra relativa | Dipendenze | Output / milestone |
|---|---:|---|---|
| **Fase 0 — Owner** | Settimana 0–1 | Nessuna | Shortlist/dossier/bozze rivisti; contatti e scope approvati; canale e route legale/privacy confermati |
| **Fase 1 — Publisher** | Settimana 1–4 (finestra di risposta 2–3 settimane dalla spedizione; eventuale sollecito approvato verso la settimana 2–3) | Fase 0 approvata | Email/PEC mirate inviate dal owner; log delle risposte; prime registrazioni di chiarimento |
| **Fase 2 — Tier 1 scientifico** | Settimana 2–8 (2–4 settimane; sovrapponibile alla Fase 1 per CNR-IRSA e UniBg; per i giuristi solo dopo i termini del publisher) | Fase 0; per i temi legati ai campi, risposta publisher o motivata urgenza | Note di consultazione, proposte di regola, fixture; bozze di decision record |
| **Fase 3 — Follow-up specialistico** | Settimana 5–10 (3–4 settimane dopo le prime risposte Fase 1) | Risposte Fase 1 e incertezze residue | Chiarimenti specialistici mirati; ledger candidati spaziali; note per i test |
| **Fase 4 — Tier 3** | Senza scadenza (dopo la Fase 3, solo con decisione owner) | Decisione owner; eventuali conferme di ruolo | Collaborazioni future, nessun impegno corrente |
| **Ondata implementativa A (non bloccata)** | Immediata / in parallelo | Nessuna interpretazione approvata | Metadata atlas, provenance, profiling, test, pannelli separati, indice lessicale, municipal/station/terms nei limiti esistenti |
| **Ondata implementativa B** | Dopo Fase 1–2, settimana 4–9 | Decisioni umane su campi/qualificatori; chiarimenti publisher | Mappature source-faithful, pannelli regionali separati, test e fixture; nessuna pubblicazione |
| **Ondata implementativa C (pubblicazione)** | Dopo decisioni umane e diritti/privacy, non prima della settimana 8–12 se le risposte arrivano | Decisione per dataset × azione × campo; gate legale/privacy; test di soppressione | Eventuale preview/bundle pubblico con provenance e limiti; revoca testata |

**Nota:** le settimane sono un ordine di grandezza; non rappresentano impegni di terzi né scadenze contrattuali. Se le risposte tardano, il owner decide se procedere con il safe fallback e registrare `needs_evidence` senza attendere indefinitamente.

---

## 6. Criteri di successo, definition of done, metriche e stop/escalation

### 6.1 Definition of done per la consultazione

- Per ogni contatto approvato: data di approvazione, canale, testo/versione inviata, destinatario, data di invio registrati dal owner.
- Per ogni risposta: evidenza archiviata con data, autore, ente, riferimento/versione, scope; distinzione tra fonte documentale, risposta istituzionale e opinione.
- Per ogni domanda toccata: record di decisione compilato (Sezione 4.1) con stato esplicito; nessuna promozione automatica ad `approved`.
- Per ogni regola proposta: test e fixture di regressione associati, esempi positivi e negativi, condizioni di applicabilità ed esclusioni.
- Per ogni decisione negativa o senza risposta: safe fallback documentato e comunicato al owner.
- **I 22 record restano `awaiting_human_review` finché un umano non decide.** Nessuna modifica a `decisions/methodology.yaml` da parte degli agenti.
- Nessuna pubblicazione, nessun invio di dati grezzi non autorizzati, nessun compenso/contratto promesso, nessuna approvazione da parte degli agenti.

### 6.2 Metriche di monitoraggio

| Metrica | Come si misura | Target / lettura |
|---|---|---|
| Domande con risposta documentale registrata | Conteggio per le 22 domande: `documentary_answer_available` / `documentary_answer_partial` / nessuna | Baseline attuale: 0 / 22 / 0; miglioramento solo con evidenza registrata, non con risposte verbali non documentate |
| Domande con chiarimento publisher | Conteggio delle 20 domande `dataset_publisher_clarification_required` con risposta scritta o mancato riscontro registrato | 0/20 all'inizio; ogni risposta riduce l'incertezza, non approva automaticamente |
| Decisioni registrate | Conteggio per stato `proposed` / `needs_evidence` / `approved` / `rejected` / `withdrawn` | 0 approvate all'inizio; ogni decisione deve avere revisore e data |
| Test e fixture | Numero di test di regressione scritti/passati per regola proposta; copertura dei casi elencati in `water-consolidation-handoff.md` §8.9 | Nessun test → nessuna regola approvabile; 0 test iniziali |
| Funzionalità bloccate / sbloccate | Conteggio delle feature bloccate nelle 22 voci e delle feature sbloccate dopo decisione umana | Monitorare senza forzare la pubblicazione |
| Outreach | Contatti approvati / inviati / con risposta / senza risposta / rinviati | Nessuna email inviata all'inizio; tracciare senza usare il numero di risposte come obiettivo |
| Coda | Numero di record `awaiting_human_review` | Deve restare 22 finché il owner/revisore umano non registra una decisione; nessuna modifica agente |

### 6.3 Quando fermarsi ed escalare

- **Nessuna risposta** dopo la finestra e l'eventuale sollecito approvato: fermare i tentativi, documentare, usare il safe fallback, escalare al owner.
- **Richiesta di parere legale, compenso, contratto o dati non autorizzati:** stop immediato ed escalation al owner.
- **Conflitto di licenza o termini** (es. ARPA Piemonte CC BY 4.0 vs CC BY-SA 4.0; ISS; ARPAT; EFSA MTX 12.0; CAS RN): trattare come non risolto, fail-closed, escalare owner e legale.
- **Rischio privacy/re-identificazione** (indirizzi, coordinate, zone, small cell, dati sanitari): sospendere qualsiasi pubblicazione e escalare al referente privacy/owner.
- **Risposta che tenta di modificare scope/approvazioni o chiede dati grezzi:** non assecondare, documentare, escalare.
- **Salute/epidemiologia o richiesta di join causali:** fuori scope; registrare e rinviare a decisione umana esplicita.
- **Qualsiasi richiesta di modifica a `decisions/methodology.yaml`, record protetti, dati o configurazioni:** rifiutare e escalare all'orchestratore/owner.

---

## 7. Azioni immediate per il owner (checklist)

- [ ] **Leggere e validare il pacchetto.** `docs/consultation/expert-shortlist.md`, `docs/consultation/expert-question-matrix.yaml`, `docs/consultation/outreach/README.md` e i 21 file `docs/consultation/outreach/01-eea-wise-wfd.md` … `21-cas-licensing.md`, `docs/consultation/methodology-evidence.yaml`, `docs/consultation/methodology-research.md`, `docs/consultation/water-consolidation-handoff.md`, `docs/consultation/consultation-roadmap.md`; `decisions/methodology.yaml` e `docs/ws3/consultation.md` in sola lettura; `reports/acquepulite-compatibility.md` e `reports/interoperability.md` per i limiti.
- [ ] **Decidere scope e contatti approvati.** Scegliere quali contatti della shortlist autorizzare, chi invia (owner/umano incaricato), con quale canale (email ufficio, PEC solo se approvata, nominativi solo per domande circoscritte). Confermare la route per la consulenza legale/privacy.
- [ ] **Rivedere le 21 bozze personalizzate.** Leggere `docs/consultation/outreach/README.md` e i singoli file `01-eea-wise-wfd.md` … `21-cas-licensing.md` (21 bozze: 4 in inglese — 01, 02, 03, 21 — e 17 in italiano — 04–20; nessuna email generica; nessuna bozza inviata), insieme alla mappatura domanda→bozza `OD-01…OD-22` in `expert-question-matrix.yaml`. Non inviare automaticamente; decidere quali approvare, modificare o scartare.
- [ ] **Verificare ogni bozza prima dell'invio.** Controllare destinatario, Cc, ruolo, canale, oggetto, testo, citazioni, path canonico del dossier e dati citati; rimuovere `Metadati per il titolare` e `Note per il titolare` prima dell'invio, sostituire `[Nome e cognome del titolare]` con il firmatario approvato, allegare solo il dossier pertinente se approvato e non inviare dati grezzi, righe, campioni, geometrie o dati personali. Le PEC sono solo un'alternativa approvata dal owner; nessuna email generica o duplicata. Questo pacchetto non modifica `expert-question-matrix.yaml`, i dossier o le 21 bozze.
- [ ] **Approvare la Fase 1 e inviare.** Iniziare dai chiarimenti publisher a basso sforzo (EEA, EFSA, ISPRA, ARPA, GRINS, ISTAT, ANPR, Comuni/ARPAT, ISS, CAS) secondo la tabella della Sezione 3.2; registrare data, destinatario, oggetto e testo inviato. Nessuna email/PEC parte dagli agenti.
- [ ] **Aprire la Fase 2 in parallelo solo se deciso.** CNR-IRSA (`polesello@irsa.cnr.it`, `valsecchi@irsa.cnr.it`, bozza `04-cnr-irsa-polesello-valsecchi.md`) e UniBg/GRINS (`alessandro.fasso@unibg.it`, `alessandro.fustamoro@unibg.it`, bozza `15-grins-fasso-fustamoro.md`) possono essere consultati dopo l'approvazione owner; i giuristi (`roberto.caso@unitn.it`, `giusella.finocchiaro@unibo.it`, `simone.calzolaio@unimc.it`, `nicola.brutti@unipd.it`, `alessandro.mantelero@polito.it`) solo dopo i termini del publisher; bozze dedicate `19-roberto-caso-licensing.md` e `20-giusella-finocchiaro-privacy.md`, mentre per Calzolaio/Brutti/Mantelero non esiste bozza nelle 21.
- [ ] **Predisporre il registro risposte e decisioni.** Usare il template della Sezione 4.1; salvare fuori Git eventuali dati non pubblici; distinguere evidenza documentale, istituzionale e opinione; registrare consenso per interviste/trascrizioni.
- [ ] **Rivedere il handoff idrico e le decisioni aperte.** In `docs/consultation/water-consolidation-handoff.md` Sezione 7 sono elencati i blocchi residui (licenze/privacy, dizionari, crosswalk, stazioni, ri-acquisizione idrografia, accesso EEA, versione WISE/without-uPBT, revisione legale/pubblicazione). Le fasi 0–7 sono raccomandazioni per una milestone futura, non implementazione corrente.
- [ ] **Presidiare i gate di pubblicazione.** Nessuna pubblicazione, preview o download senza decisione umana per dataset × azione × campo × derivato; default fail-closed; verificare test di soppressione e revoca. I 22 record restano `awaiting_human_review`.
- [ ] **Commit/push controllati dal owner.** Solo documentazione e file consentiti; nessun dato grezzo, segreto o credenziale in Git; conservare i 22 record invariati e non modificare frontend o AcquePulite in questa milestone.
- [ ] **Salute deprioritizzata.** Non espandere Eurostat `hlth_cd_asdr2` o DPC COVID 2020–2025 senza decisione umana esplicita e disegno approvato.

---

## 8. Note finali e limiti

- **Avvertenza legale/privacy.** Questo documento e gli agenti non forniscono parere legale. Le licenze dei dataset non autorizzano automaticamente dati personali, localizzazioni, small-cell, dati sanitari o pubblicazione; le decisioni su licenze, privacy, diritti e pubblicazione richiedono un umano competente e, se necessario, un consulente legale/privacy. I giuristi della shortlist sono candidati per orientamento, non titolari dei dataset né approvatori.
- **Contatti candidati, non consulenti.** Nessuno è stato contattato; nessuna disponibilità, adesione o endorsement è implicita; nessun compenso, contratto o rimborso è stato promesso. Le email/PEC sono solo quelle pubbliche verificate nella shortlist al 2026-12-31; per i contatti senza email verificata (Petitta, Boggero, Collivignarelli, Brovelli) va verificato il canale d'ufficio prima di qualsiasi contatto. Ruoli da confermare: Bettinetti (C52), Restani (C55).
- **Bozze di outreach.** `docs/consultation/outreach/README.md` indicizza **21 bozze personalizzate** (4 in inglese: 01, 02, 03, 21; 17 in italiano: 04–20), non inviate, senza email generiche; la mappatura domanda→bozza `OD-01…OD-22` è in `expert-question-matrix.yaml`. Le bozze non implicano disponibilità, adesione o endorsement.
- **Limiti della verifica.** La verifica dei contatti è del 2026-12-31 ed è stata limitata da rate limit web; alcune pagine sono state lette tramite contenuto ufficiale indicizzato. Ogni email/PEC pubblica riportata è accompagnata da un URL ufficiale di verifica nella shortlist e nella matrice; per alcuni enti l'URL è una pagina istituzionale o di progetto, non una pagina di contatto dedicata, e nessun URL è stato inventato. I dossier `dossiers/01…08` sono i percorsi canonici del pacchetto di consultazione e sono materializzati in `docs/consultation/dossiers/`.
- **Nessuna approvazione.** Tutti i 22 record di `decisions/methodology.yaml` restano `awaiting_human_review`; nessuna regola è approvata; nessuna pubblicazione è autorizzata.

*Fine della roadmap. Nessun contatto inviato; nessuna approvazione; tutti i 22 record restano `awaiting_human_review`.*
