# Executive summary — Pacchetto di consultazione EDH (IT)

**Data:** 2026-12-31. Sintesi per il titolare del pacchetto di ricerca e consultazione EDH. Documento di ricerca/consultazione, **non parere legale** e **non approvazione** scientifica, statistica, geospaziale o di pubblicazione; non autorizza trattamenti, mappature o rilasci.

> **Stato.** Tutti i **22 record** di `decisions/methodology.yaml` restano `awaiting_human_review`; nessuna approvazione scientifica, legale o di pubblicazione; **nessun contatto inviato**; nessun compenso, contratto o endorsement; pubblicazione **sospesa (`withheld`)**; salute deprioritizzata.

## 1. Stato del pacchetto

- 22 record `awaiting_human_review`; `decisions/methodology.yaml` protetto e non modificato. Queue SHA-256 `728873f9ed9ea0aaccca02bb4f435c430cef19446845c1859ded787d2a51ca90`; sprint commit `f942b82e6c628afa17d12bcec18ca0b284e4e850`; AcquePulite read-only `8295e58b9aee05137cae8c88098d1eacfb4bf348`.
- 0 rilasci pubblici approvati; archivi interni `withheld`. Nessun contatto (email/PEC/telefono/riunione) inviato; nessuna disponibilità, adesione, partnership, finanziamento o endorsement; nessun compenso, contratto o rimborso.
- Salute deprioritizzata: Eurostat `hlth_cd_asdr2` e DPC COVID 2020–2025 solo registrati (2 note future), senza espansione sanitaria né join causali.
- 53 fonti (S01–S53), 5 dipendenze supplementari, 8 dossier, 21 bozze, 63 candidati (21 Tier 1 / 33 Tier 2 / 9 Tier 3). Solo documentazione: nessuna modifica a codice, dati, configurazione, frontend o AcquePulite.

## 2. Quali domande hanno già risposte documentali

**Nessuna delle 22 domande è chiusa integralmente dalla documentazione:** 0 `documentary_answer_available`, **22 `documentary_answer_partial`**. Risposte definitive già acquisite (base di lavoro, non approvazione):

| Tema | Definito dalle fonti (sintesi) |
|---|---|
| **Acqua / WFD** | Stato ecologico/potenziale vs chimico, one-out-all-out, uPBT, HMWB/AWB con potenziale, `Unknown`, sostanze 34–45 dal 2027; codici WISE 1–5/2/3/`Unknown`, `euSurfaceWaterBodyCode`, `naturalAWBHMWB`, assessment year vs `cYear`; **WISE GIS 200 m = QC, non soglia universale di join**. |
| **Aria / EEA** | Summary/List ignorano filtri `datetime`/`aggregationType`; Parquet per sampling point; summary ≠ denominatore. Codici inquinante/unità (`ug.m-3`/`mg.m-3`)/validity/verification; `-999` cancellazione; **`-9999` non documentato**; `DataCapture` = % tempo valido/totale. |
| **Alimenti / EFSA** | SSD2/structural metadata: `resVal`, `resLOQ`, `resLOD`, `resType`, `resValRec` = **% recupero**, `resUnit` G061A = mg/kg, `sampY` vs `repYear`; EN-1544 = versioning, non dizionario; ChemMon 2025/2026 non retroattiva, EN-7082; nessuna sostituzione universale; v10 solo 2024 (937.309 righe, 4.527 `VAL` + 3 `LOQ`). |
| **Rifiuti / ISPRA** | Scope diretto/`Vedi aggregazione`/`Aggregazione`/footer/vuoto; formule `RU` e `RD(%)`; popolazione ISTAT provvisoria 31/12; 2024: 7.762+114+20+1+1; riga 1183 aggregato; riga 3 `"  64,79%"` non parsabile; `IstatComune` 8 cifre ≠ `PRO_COM_T` 6. |
| **MOSAICO / siti** | Procedimento ≠ sito; etichette `Contaminato` (CSR), `Potenzialmente contaminato` (CSC), `Non contaminato`, `In attesa`, `Non disponibile`; stato procedura distinto; `1970-01-01` convenzionale; representative point reale/centroide; comune 1-1-2024 + max 2; ID immutabile; copertura non omogenea; licenza sito CC BY 4.0 salvo diverso. |
| **Territorio / ISTAT-ANPR** | 7.894 comuni (21-02-2026) vs 7.896 confini (1-1-2026); Lirio 31-01, Castegnero+Nanto 024129 21-02, Sardegna 092009→118006; 4 geometrie invalide (072037, 072040, 081019, 087009); codici storici non intercambiabili; SITUAS atti/date ma XLSX 1991–2025 solo conteggi; ANPR 19.741 record, no successore, `9999-12-31` non definita, Tabella 45 onboarding; LAU/INSPIRE principi. |
| **Balneazione / UWWTD** | Balneazione: stagione corrente + 3 precedenti (opzione 3 con notifica Commissione ogni 5 anni), ≥16 campioni (12/8), 4 classi, percentili 90°–95°. UWWTD: 1 p.e. = 60 g BOD5/g, carico max settimanale, `uwwCapacity` vs `uwwLoadEntering` vs carico generato; recast 2024/3019 non retroattivo. |
| **Licenze e privacy** | Termini espliciti: EEA/ISTAT/Puglia CC BY 4.0; Lombardia CC0; FVG IODL 2.0; ANPR misto; ARPAV depuratori **CC BY 3.0**; ARPAT per artefatto; ISS CC BY 4.0 + notifica; EFSA pesticidi CC BY 4.0. Privacy: GDPR, Garante 243/2014, parere 333/2023, D.Lgs. 196/2003, EDPB 02/2026 (No Record Isolation/No Linkage/No Inference), localizzazione/small cell; licenza ≠ dati personali; accesso ambientale ≠ licenza aperta. |

## 3. Quali richiedono chiarimento esterno

| Classificazione (multi-etichetta) | # | In pratica |
|---|---:|---|
| `documentary_answer_available` / `partial` | **0 / 22** | Nessuna chiusa dalla documentazione; tutte parziali |
| `dataset_publisher_clarification_required` | **20** | Versione/campo/copertura/licenza/privacy: EEA, EFSA, ARPA, ISPRA, ISTAT, GRINS, Toscana, Puglia, ISS, CAS (**tranne #9 e #22**) |
| `scientific_expert_required` | **14** | Qualificatori/censoring, somme PFAS, comparabilità WFD, identità chimica, radioattività |
| `statistical_expert_required` | **12** | Denominatori, censoring, duplicati, incertezza, copertura |
| `geospatial_expert_required` | **6** | CRS, vintage, geometrie, identità stazione–territorio, punti al confine |
| `legal_or_licensing_review_required` | **5** | Licenze, privacy, pubblicazione (#4, #8, #12, #19, #21) |
| `technical_implementation_only` / `insufficient_evidence` | **0** in coda | Solo in dipendenze supplementari / non usati |

20/22 richiedono prima il publisher (#1–#8, #10–#21); #9 e #22 restano parziali e richiedono scienza/statistica/geografia. `unrelated_work_can_continue: true` in tutte le voci: **lo sviluppo non correlato può continuare**. Le domande legali seguono i termini del publisher e non sostituiscono il parere legale umano.

## 4. Quali incertezze restano (principali)

- **WISE:** derivazione/elenco sostanze/versione di `swChemicalStatusValueWithoutUPBT` (assente in `SWB_2022`); mismatch wrapper `2022-v1.7-2024-07` vs v1.9; verifica byte vs EEA; idrografia assente.
- **EEA AQ:** `-9999`; `DataCapture` null; date attività/copertura stazioni; flag per mappe/trend.
- **EFSA:** 3 righe `LOQ` 2024; `resValRec`; sampling frame; due archivi 2020 (103 `resId_A` sovrapposti); licenza FoodEx2 MTX 12.0.
- **ARPA Veneto:** qualificatori `< LOQ`, `<10`, `(-)`, LOQ per composto/matrice/periodo; somme 4/30 PFAS e isomeri; 47.151 righe vuote; LIMeco vs WFD; depuratori (campi/relazione CSV–GeoPortale, licenza CC BY 3.0).
- **Lombardia / FVG:** campi `segno`, `valore_numerico_normalizzato`, `sqama`/`sqacma`, unità/limiti, duplicati; FVG unità/field dictionary/`Matrice`/CAS/somme/chiave e duplicati (NO₂ 113.458, max 45).
- **GRINS / Lazio:** GRINS tempo/`NA`/unità CO/flag imputazione/companion incertezza/registro stazioni e LAU (`Area comune`, `PRO_COM` 5 vs 6); Lazio 54 vs 55 vs 41/14/53, date attività, `MAR` con `<`, numero sotto `Attività specifica`, incertezza vuota, 5 zone vs 117 codici, licenza e privacy.
- **Puglia / Toscana / ARPAT:** Puglia duplicati aria 2023 (meccanismo/chiave/max 11), unità/statistica/`value null`/MIME; balneazione stagione 2024 vs intestazione 2025, finestra/data, GeoJSON v1.0, 999/322/676, 2 ID + 1 geometria non abbinati; Toscana owner/operator, statistica, fuso, giugno parziale, ID pacchetto, licenza esatta; ARPAT licenza per artefatto.
- **ISPRA / Piemonte / trasversali / privacy:** rifiuti token `-`/`inf`/vuoto, denominatore RD(%), data popolazione, vintage, 378 senza match; MOSAICO data rilascio/versione WFS, copertura, 1970-01-01, licenza layer; Piemonte `MapServer/2` licenza assente e conflitto CC BY 4.0 vs CC BY-SA 4.0; vintage/ANPR successore; vocabolari/identità/comparabilità; small cell/indirizzi/zone; CAS RN; MTX 12.0; decisione per dataset × azione × campo × derivato.

## 5. Chi contattare prima e perché

Shortlist selettiva per ruolo/tier: **63 candidati** (21 Tier 1, 33 Tier 2, 9 Tier 3); **nessuno contattato**; ogni contatto pubblico ha un URL ufficiale di verifica; canali/ruoli da confermare (C42/C43/C45/C46 senza email verificata; C52/C55 ruoli da confermare; PEC solo con approvazione).

- **C01 EEA WISE/SDI:** campi/versione/`withoutUPBT`/idrografia WISE.
- **C02 EEA Air Quality/Eionet:** `-9999`, `DataCapture` null, copertura/date stazioni, filtri Summary/download, flag.
- **C03 EFSA Data Collection/IDATA:** SSD2/ChemMon, 3 righe `LOQ`, copertura/sampling frame, archivi 2020, licenza MTX.
- **C38/C39 CNR-IRSA Polesello/Valsecchi:** qualificatori PFAS/pesticidi, somme/isomeri, unità/matrici, limiti analitici, campi Lombardia, identità vs comparabilità.
- **C11 ARPA Veneto DRQA:** qualificatori/LIMeco/acque sotterranee, registro depuratori, licenza CC BY 3.0.
- **C23–C25 GRINS/UniBg Fassò/Fusta Moro:** variabili AQ/CL, unità CO, tempi/`NA`, incertezza, registro stazioni/LAU, statistiche.
- **C07 ISPRA Catasto Rifiuti:** scope/rimandi/aggregati, token, denominatore, popolazione/data, vintage, casi senza match.
- **C08 ISPRA MOSAICO:** stato/copertura/date, ruoli comunali, licenza WFS, formulazioni pubbliche.
- **C19 ARPA Lazio:** registro aria 54/55/53, radioattività (`MAR`, incertezza, zone/codici), licenza, privacy.
- **C20/C21/C22 ARPA Puglia:** duplicati aria 2023/chiave/unità; balneazione 2024/2025, geometria, non abbinati; privacy/pubblicazione.
- **C26 ISTAT SITUAS:** vintage codici/confini, split/merge con atti/date, stabilità report, 4 geometrie invalide.
- **C14 Lombardia, C16/C17 FVG, C30/C31 Piemonte, C29/C28 Monsummano/ARPAT, C33/C34 ISS CeNSIA, C36 CAS:** dizionari/campi, unità, duplicati, licenze e privacy secondo il tema; ogni publisher prima dell'interpretazione.
- **Dopo i publisher — C56 Caso, C57 Finocchiaro, C58 Calzolaio, C59 Brutti, C60 Mantelero:** solo dopo i termini del publisher e come orientamento, **non** parere legale vincolante né autorizzazione, con approvazione del titolare.

## 6. Cosa chiedere (sintesi; domande complete nei dossier)

- **EEA WISE/SDI (C01):** dizionario versionato/fixture; derivazione/versione `withoutUPBT`; verifica wrapper v1.7 vs v1.9; idrografia ufficiale e confidence.
- **EEA Air Quality/Eionet (C02):** `-9999`; `DataCapture` null; filtri Summary/download (14 vs 13); date attività/denominatori stazioni; flag eleggibilità.
- **EFSA Data Collection/IDATA (C03):** ChemMon 2024 e 3 righe `LOQ`; `resValRec`/`resValRecCorr`; sampling frame/`repCountry`; v10 vs 2011–2024 e archivi 2020; licenza MTX 12.0.
- **CNR-IRSA Polesello/Valsecchi (C38/C39):** `< LOQ`/`<10`/`(-)`/vuoti e LOQ; somme 4/30 PFAS/isomeri; unità/matrici e censoring; campi Lombardia; identità vs comparabilità.
- **ARPA Veneto DRQA (C11):** dizionario/LOQ per colonna×matrice×periodo; LIMeco vs WFD e `ND`; acque sotterranee; campi depuratori e licenza CC BY 3.0.
- **GRINS/UniBg Fassò/Fusta Moro (C23–C25):** dizionario AQ/CL, statistiche/tempi/`NA`/flag; unità CO; companion incertezza; registro stazioni/LAU e `PRO_COM`.
- **ISPRA Catasto Rifiuti (C07) e MOSAICO (C08):** scope/token/rimandi/denominatore/popolazione/vintage/378 unmatched; MOSAICO rilascio/versione/copertura/1970/licenza WFS/formulazioni.
- **ARPA Lazio (C19) e ARPA Puglia (C20/C21/C22):** 54/55/53 e date; `MAR`/`Attività specifica`/incertezza/zone; licenza/privacy; Puglia duplicati/chiave/unità/`value null`; balneazione 2024/25/geometria/non abbinati.
- **ISTAT SITUAS (C26):** vintage per prodotto/periodo; split/merge con atti/date; stabilità report; 7.896 vs 7.894/geometrie invalide; crosswalk ufficiale.
- **Altri / legale:** Lombardia/FVG dizionari/duplicati/chiave stabile; Piemonte licenza; Monsummano/ARPAT owner/licenza; ISS 30-PFAS/LOQ; CAS licenza/alternative; follow-up legale (C56/C57 ecc.) su notice/layer, database rights, privacy/small cell, DPIA, allowlist.

## 7. Quali email sono pronte

**21 bozze personalizzate** in [`outreach/README.md`](outreach/README.md) (`01`–`21`), ordinate per priorità: **4 in inglese** (EEA WISE, EEA Air Quality, EFSA, CAS) e **17 in italiano**. Ogni bozza ha metadati per il titolare, corpo email e note separate: il titolare deve **rivedere e approvare ogni invio, rimuovere metadati e note, sostituire `[Nome e cognome del titolare]`** e inviare personalmente; PEC solo se approvate. **Nessuna email è stata inviata.** Gli ID `OD-01…OD-22` in `expert-question-matrix.yaml` sono una mappatura domanda→file `outreach/*.md` (nessun corpo email generico) e non sono stati inviati. Il pacchetto comprende anche 8 dossier, shortlist, matrice domande, handoff idrico e roadmap.

## 8. Cosa può procedere subito e cosa deve attendere

**Subito (senza approvare interpretazioni):** metadata atlas/provenienza, inventario e schede fonte; profilazione deterministica e conteggi raw/distinct/missingness (righe vuote, token non numerici); viste text-first di disponibilità/`withheld`; pannelli separati per fonte/periodo/matrice con etichette originali; indice lessicale dei termini sorgente; build strutturali e test di regressione su fixture/dati sigillati; regole fail-closed/whitelist; manutenzione documentale (inclusa la correzione EN-1544 → SSD2 structural metadata); sviluppo indipendente su comuni/stazioni/atlante e indice termini nei gate esistenti.

**Attendere revisione/chiarimento:** riepiloghi numerici alimentari, censoring e trend multi-anno EFSA; mappe/trend di copertura EEA e plot con `-9999`/flag non eleggibili; `DataCapture` null; scala comune, conteggi pooled o confronti WISE/regionali senza crosswalk; conversioni/confronti Lombardia, pivot/aggregazioni FVG e PFAS/pesticidi; pesi/deduplicazione Puglia/FVG; serie giornaliere GRINS; mappe di prevalenza/rischio MOSAICO; performance/conformità depuratori; conformità radioattività Lazio; claim di rete regolamentata Toscana; overlay balneazione Puglia; backcast/merge/allocazione aree storiche; join cross-domain, punteggi compositi o inferenze di esposizione; pubblicazione di campi/geometrie/derivati non autorizzati, privacy, CAS RN o MTX 12.0. **I punteggi compositi di inquinamento restano esclusi in modo permanente.**

## 9. River consolidation: cosa fare ora

Handoff completo in [`water-consolidation-handoff.md`](water-consolidation-handoff.md). Priorità idriche: **#5, #6, #10, #12, #20** più #9 e #22; restano `awaiting_human_review` le dipendenze `eea-wise-wfd-2022-it-status-recovered` e `wise-source-code-interpretation-and-acquepulite-transformation`.

- **Fase 0 — Preservare snapshot/wrapper.** Snapshot WISE `bd6222831dba3a8767141784b8e68a08a07c57ddc531f76201f3d28bd23594a0`, file `wise-wfd-2022-it-status.json`, 3.556.626 byte, SHA-256 `73b4c6fd3980c6c5c214f7ae15eb473cdd38bcaf08c6d5551ae1526c953e8887`, `local_recovery`, `upstream_downloaded_at: 2026-08-20T23:44:22.786Z`, origine AcquePulite commit/path, EEA 403. Conservare separati wrapper metadata e attributi ArcGIS; non riscrivere né normalizzare. **Artefatto a provenienza dichiarata**, non export ufficiale EEA.
- **Fase 1 — Chiarimenti.** EEA per campi/codici WISE, `swChemicalStatusValueWithoutUPBT`, confidence, mismatch v1.7/v1.9, byte e idrografia; ARPA Veneto/Lazio/Lombardia/FVG/Piemonte, ISPRA, ISTAT; solo dopo approvazione del titolare.
- **Fase 2 — Mappatura canonica e test.** Etichette originali; 1–5/`Unknown`/`Not applicable`; ecologico, chimico e **without-uPBT** separati (derivato non verificato); `cYear=2022` distinto dagli assessment years (`2017--2019`, `2014--2019`); AWB/HMWB con potenziale; nessuna mappatura regionale/punteggio. Conteggi: ecologico 304/2.669/2.015/1.007/215/666; chimico 5.346/897/633; senza uPBT 5.685/558/633; 339 corpi differiscono; `Unknown` non diventa null/good.
- **Fase 3 — Idrografia ufficiale quando l'operatore lo consente.** WISE WFD Reference Spatial v1.9 (o concordata) GPKG/ArcGIS/SDI, verificando versione/hash/copertura WFD2022/licenza CC BY 4.0 (`sdi@eea.europa.eu`); alternative solo con limiti/licenze documentati; nessuna modifica silenziosa alle geometrie WGS84; escludere not-for-publication e abstraction per acqua potabile.
- **Fase 4 — Join code-first e ledger stazioni.** Solo su `euSurfaceWaterBodyCode` + versione + scheme (o codice sito WISE verificato); mai per nome fiume, coordinate o soglie; **200 m = QC WISE**, non soglia EDH; **non adottare 250 m/1.000 m**, raggruppamento NUTS + nome pulito, `wfd_status` combinato o sostituzione del baseline WISE di AcquePulite. Candidati spaziali in ledger separato (`match`/`multiple`/`outside`/`boundary_margin`/`ambiguous_boundary`/`invalid_geometry`); nessuna inferenza di prossimità.
- **Fase 5 — Pannelli regionali separati** per regione/matrice/periodo/provvisorietà; scala comune o conteggi pooled solo dopo crosswalk revisionato e approvato da un umano.
- **Fase 6 — Contesto ambientale separato.** Impianto, agglomerato, installazione, sito, scarico, permesso, monitoraggio, classificazione, evento, procedura; UWWTD vs recast, capacità vs carico vs popolazione, EQS vs DWD vs LOQ, matrici, eventi storici; nessuna inferenza per prossimità.
- **Fase 7 — Gate diritti/pubblicazione.** Decisione umana per distribuzione × azione × campo × derivato, default fail-closed; rimozione da mappe, download, ricerca, facet, cache e URL alternativi.
- **13 test obbligatori (Sezione 8.9):** conteggi 6.876; differenza 339/`Unknown` 633; `Unknown` ≠ null/good/0; ecologico/chimico separati; rifiuto `wfd_status`/punteggi; `cYear` vs assessment years; 200 m QC ≠ 250/1.000 m; join per identificativo senza sostituzione baseline; nessuna inferenza di prossimità; qualificatori/`ND`/vuoti preservati; etichette regionali separate; nessun baseline “1.214/3.208”; preview interna source-faithful solo dopo revisione campi/diritti.
- **Blocchi:** EEA 403/503; idrografia assente (`wise-wfd-2022-it.geojson`); dizionari regionali; licenze/privacy. **Nessuna modifica a frontend o AcquePulite in questa milestone.**

## 10. Prossimi passi per il titolare (checklist)

- [ ] Leggere questo summary e [`README.md`](README.md); validare il pacchetto.
- [ ] Approvare un sottoinsieme delle 21 bozze (o tutte), canale (email/PEC) e firmatario; rimuovere metadati/note e segnaposto; inviare personalmente.
- [ ] Registrare invii e risposte (data, autore, ente, riferimento/versione, scope; fuori Git se dati non pubblici) come evidenza, non approvazione.
- [ ] Decidere la route legale/privacy (consulente umano/DPO; giuristi shortlist solo dopo i termini dei publisher).
- [ ] Approvare le fasi River Consolidation e l'eventuale acquisizione WISE ufficiale; mantenere i 22 record invariati finché un revisore umano non registra una decisione; nessun push senza decisione del titolare.

## 11. Collegamenti al pacchetto (percorsi relativi)

- **Indice e sintesi:** [`README.md`](README.md), [`executive-summary-it.md`](executive-summary-it.md)
- **Ricerca ed evidenza:** [`methodology-research.md`](methodology-research.md), [`methodology-evidence.yaml`](methodology-evidence.yaml)
- **Shortlist e matrice:** [`expert-shortlist.md`](expert-shortlist.md), [`expert-question-matrix.yaml`](expert-question-matrix.yaml)
- **Roadmap e handoff idrico:** [`consultation-roadmap.md`](consultation-roadmap.md), [`water-consolidation-handoff.md`](water-consolidation-handoff.md)
- **Dossier:** [`dossiers/README.md`](dossiers/README.md), [`01`](dossiers/01-statistica-ambientale-e-osservazioni-censurate.md), [`02`](dossiers/02-monitoraggio-atmosferico.md), [`03`](dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md), [`04`](dossiers/04-chimica-ambientale-pfas-e-pesticidi.md), [`05`](dossiers/05-contaminanti-alimentari-ed-efsa.md), [`06`](dossiers/06-geografia-identita-e-storia-amministrativa.md), [`07`](dossiers/07-siti-contaminati-e-bonifica.md), [`08`](dossiers/08-licenze-privacy-e-pubblicazione.md)
- **Bozze outreach:** [`outreach/README.md`](outreach/README.md), [`01 EEA WISE`](outreach/01-eea-wise-wfd.md), [`02 EEA AQ`](outreach/02-eea-air-quality.md), [`03 EFSA`](outreach/03-efsa-data-collection.md), [`04 CNR-IRSA`](outreach/04-cnr-irsa-polesello-valsecchi.md), [`05 ARPAV acque`](outreach/05-arpa-veneto-acque.md), [`06 ARPAV depuratori`](outreach/06-arpa-veneto-depuratori.md), [`07 Lombardia`](outreach/07-arpa-lombardia.md), [`08 FVG`](outreach/08-arpa-fvg.md), [`09 Lazio`](outreach/09-arpa-lazio.md), [`10 Puglia aria`](outreach/10-arpa-puglia-sistemi.md), [`11 Puglia balneazione`](outreach/11-arpa-puglia-balneazione.md), [`12 ISPRA rifiuti`](outreach/12-ispra-catasto-rifiuti.md), [`13 ISPRA MOSAICO`](outreach/13-ispra-mosaico.md), [`14 ISTAT`](outreach/14-istat-situas.md), [`15 GRINS`](outreach/15-grins-fasso-fustamoro.md), [`16 Piemonte`](outreach/16-arpa-piemonte-regione-piemonte-licenza.md), [`17 Monsummano`](outreach/17-comune-monsummano-terme.md), [`18 ISS CeNSIA`](outreach/18-iss-censia-pfas.md), [`19 R. Caso`](outreach/19-roberto-caso-licensing.md), [`20 G. Finocchiaro`](outreach/20-giusella-finocchiaro-privacy.md), [`21 CAS`](outreach/21-cas-licensing.md)
- **Fonte di verità (protetta, invariata):** [`decisions/methodology.yaml`](../../decisions/methodology.yaml)

## 12. Limiti, ricerca e avvertenze

- **Solo ricerca/consultazione, non parere legale.** Nessuna approvazione scientifica, statistica, geospaziale, legale o di pubblicazione; nessuna risoluzione inventata; nessuna modifica alla coda; tutti i 22 record restano `awaiting_human_review`.
- **Limiti:** rate limit web; endpoint non raggiungibili/non verificati (EEA MapServer/2 403, Discodata 503, ISPRA SGI/WFS/GPKG, MASE HTTP-only, alcuni PDF/URL); pagine lette anche da contenuto ufficiale indicizzato; numeri di pagina solo dove disponibili; nessuna citazione/email/contatto inventato; conteggi/snapshot da profili/report locali read-only, non validazione publisher record-per-record.
- **Risposte, privacy e diritti:** ogni risposta è evidenza, non approvazione automatica né autorizzazione alla pubblicazione; decisioni umane per dataset × azione × campo × derivato con default fail-closed. Una licenza aperta non autorizza dati personali né deroga al GDPR; indirizzi, zone di fornitura, coordinate, small cell, dati sanitari e CAS RN restano critici; salute deprioritizzata e fuori scope senza decisione umana esplicita.
