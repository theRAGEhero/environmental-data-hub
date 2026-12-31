# Dossier 08 — Licenze, privacy e pubblicazione

> **Documento di consultazione — non è una decisione o approvazione scientifica/legale; tutti i 22 record restano `awaiting_human_review`.**
> **Data:** 2026-12-31 · **Destinatari principali:** data protection officer e consulenti legali privacy, uffici legali/licensing dei publisher (ISPRA, ARPA Piemonte, ARPA Veneto, ARPAT, ISS, ARPA Lazio, Regione Puglia, ANPR, ISTAT, ARPA FVG/Lombardia), CAS, EFSA, EEA/Eurostat, esperti di localizzazione.
> **Domande primarie:** `mosaic-and-piemonte-licence-scope` (#8), `ws3-public-release-disclosure` (#21). Per i contenuti e i metadati dei singoli dataset si vedano i dossier 01–07.

## 1. CosaCiCirconda.it / Environmental Data Hub

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. L'obiettivo è rendere le informazioni ambientali ufficiali accessibili, esplorabili geograficamente e scientificamente difendibili: i byte e i valori grezzi delle fonti vengono preservati; valori mancanti, sotto il limite di quantificazione (LOQ) e zero sono stati distinti e non intercambiabili; nulla è pubblicato senza una decisione umana sui diritti e sulla privacy; non sono previsti punteggi compositi né giudizi sintetici di rischio. AcquePulite.it è un riferimento separato, in sola lettura, e non è un'autorità né una fonte di regole approvate. **Questo dossier non fornisce parere legale** e non approva alcuna pubblicazione.

## 2. Termini dei publisher: quadro verificato

| Publisher / artefatto | Termini dichiarati / verificati | Lacuna o rischio | Dossier di contesto |
|---|---|---|---|
| ISPRA — sito e Data Policy | CC BY 4.0 salvo diverso; Data Policy Delibera 31/CA 2023 art. 7; presentazione MOSAICO CC BY 4.0 | Il record CSW/WFS `Procedimenti_anno_2024` non ha campo licenza esplicito; l'applicabilità del notice al layer va confermata | 07 |
| ARPA Piemonte | Note legali www: CC BY 4.0 di default, eccezione mappe/cartografia; indicatore acque CC BY 4.0; sottodominio bandi indica **CC BY-SA 4.0**; `MapServer/2` senza licenza esplicita | Conflitto CC BY 4.0 vs CC BY-SA 4.0; termini del servizio ArcGIS/derivati non dichiarati | 03 |
| ARPA Veneto | Generale CC BY 4.0 "Italia"; registro depuratori **CC BY 3.0 Unported** | CC BY 3.0 distinto da 4.0; possibili database rights; campi/relazione CSV-layer da chiarire | 03 |
| ARPAT Toscana | Artefatto-specifico: note legali per accesso ambientale (D.Lgs. 195/2005) **non** licenza aperta; pagina Open Data IODL 2.0; report 2024 CC BY-NC-SA 4.0 | Nessun default unico; licenza da confermare per singolo artefatto | 02 |
| Comune di Monsummano Terme (CKAN Toscana) | 5 risorse 2025: licenza generica "Creative Commons Attribution" / `cc-by` senza versione; owner comunale (non ARPAT); maggio/giugno "NON validati" | Versione della licenza non indicata; ID pacchetto live vs profilo; ruolo ARPAT da chiarire | 02 |
| ISS | CC BY 4.0 + obbligo di notifica per derivati, copyright/attribuzione, caveat uso commerciale | Condizioni per derivati e uso commerciale da leggere per artefatto | 02, 03, 04, 08 |
| ARPA Lazio | Portale CC BY 4.0 di default; pagine dataset `cc-by4`/`cc-by`; note istituzionali restrittive; pacchetto aria 2024 "Nessuna licenza trovata" vs risorsa CC BY 4.0; radioattività con storia di licenze conflittuali | Coesistenza di termini diversi; privacy critica per indirizzi/zone/coordinate | 02, 03 |
| EEA | CC BY 4.0 / legal notice; WISE dataset CC BY 4.0; snapshot WISE recuperato con wrapper metadata non verificato byte-per-byte | Attribuzione; derivati; nessuna verifica byte con EEA | 03 |
| ISTAT | CC BY 4.0 (confini, dati) | Generalizzazioni non catastali; privacy per dati personali | 06 |
| ANPR / Ministero dell'Interno | Sito CC BY 4.0; "Numeri" CC0; master DB con dati personali **non aperto** | Archivio variazioni e limiti dell'accesso; sentinella `9999-12-31` | 06 |
| Regione Liguria | CKAN CC BY 4.0 | Note legali ufficiali non verificate; contesto amianto futuro | 07 |
| EFSA | Pesticidi Zenodo CC BY 4.0; legal notice con attribuzione e condizioni; **FoodEx2 MTX 12.0 licenza irrisolta** (DCF v5 2021 senza licenza; v6 febbraio 2022 e v7–v10 CC BY 4.0; il catalogo corrente non è retroattivo) | Non pubblicare MTX 12.0 né mapping derivati finché non chiarito | 05 |
| Eurostat / GISCO | Statistiche Eurostat CC BY 4.0; **geodati GISCO non commerciali/EuroGeographics, non CC BY** | Non confondere le due licenze | 06 |
| DPC | CC BY 4.0 | Dati sanitari: base giuridica/privacy separata | — |
| Copernicus Land | Open conditions | Validazione e licenza distinte per prodotto | 03 |
| CAS | Pubblicazione e ricerca pubblica di CAS RN richiedono licenza; Common Chemistry **CC BY-NC 4.0** | Non mostrare/ricercare CAS RN pubblicamente finché non autorizzato legalmente | 04 |

## 3. Quadro legale e privacy

- **Open data e riuso.** Direttiva (UE) 2019/1024; Regolamento (UE) 2023/138 sugli high-value dataset (CC0/CC BY 4.0); CAD art. 52 (open data di default **salvo dati personali**); D.Lgs. 36/2006 **modificato dal D.Lgs. 200/2021** (non 200/2006); AgID, linee guida open data v1.0 (Det. 183/2023) con default CC BY 4.0 e limiti per dati personali. L'accesso ambientale (D.Lgs. 195/2005 / Direttiva 2003/4/EC) è distinto dalla licenza aperta: consente l'accesso in certi limiti, non autorizza la pubblicazione integrale né il riuso.
- **Privacy.** GDPR (2016/679) artt. 5, 6, 9, 10, 89 e considerando 26; Garante 243/2014 e parere 333/2023; D.Lgs. 196/2003 art. 2-ter(3) e 2-septies(8); WP29 WP207 / EDPB 02/2026 ("No Record Isolation / No Linkage / No Inference"); linee guida della Commissione sulla localizzazione. Dati sanitari e di localizzazione non si diffondono per il solo fatto che il dataset è "aperto": indirizzi, zone di fornitura, coordinate esatte, piccole celle, ricerca, facet ed export possono ricostruire record individuali. **Una licenza non autorizza dati personali né deroga alla privacy.** CC BY 4.0 non trasferisce diritti su dati personali, immagini o diritti della personalità; IODL 2.0 richiama i limiti di legge, inclusa la protezione dei dati personali.
- **Casi critici nel progetto:** Puglia (indirizzi e zone di fornitura idrica), Lazio (radioattività: zone di fornitura, coordinate, ASL, dati sanitari), coordinate esatte di stazioni e siti, rifiuti/consumo suolo a piccole celle, radon, GRINS (coordinate stazione e comuni), CAS RN, derivati ISS, FoodEx2 MTX 12.0. Tutti gli archivi interni verificati restano `internal_only/withheld`: 7.896 confini comunali, 744 stazioni GRINS, 2.352 termini; **0 rilasci pubblici approvati**.

**Già chiaro / incerto.** È documentato che termini e licenze sono disomogenei per publisher e artefatto, che una licenza non autorizza dati personali e che tutti gli archivi interni restano `withheld`; restano invece da decidere, per ciascun dataset e azione, i campi/geometrie/derivati pubblicabili, la base giuridica e la retention, le soglie di soppressione, gli effetti di ricerca/facet/export/cache e le licenze irrisolte (MOSAICO, Piemonte, Toscana, ARPAT, ISS, FoodEx2, CAS, note legali Liguria). Queste decisioni richiedono valutazione legale/privacy specifica e non sono assunte dagli agenti.

## 4. Domande per gli esperti

1. **Ufficio legale/URP ISPRA e owner MOSAICO.** *"Does the ISPRA site notice apply to individual WFS layers without a layer-specific licence field?"*
2. **ARPA Piemonte / Regione Piemonte / legale.** *"What reuse terms apply to ARPA Piemonte ArcGIS services without explicit licence metadata?"*
3. **ISPRA / ARPA Piemonte / legale.** Per quali azioni (metadata, preview, download, ridistribuzione, derivati, uso commerciale) è consentito ciascun layer e con quali obblighi di attribuzione? Come si risolve il conflitto CC BY 4.0 vs CC BY-SA 4.0?
4. **DPO / consulente privacy / uffici legali.** *"Which fields, geometries, summaries and downloadable artifacts can be displayed under exact release terms and conditions?"*
5. **DPO / consulente privacy / esperto di localizzazione.** *"For samples, addresses or small cells, what retention and public disclosure constraints apply, including effects of search and combined exports?"*
6. **DPO / uffici legali.** Per ciascun dataset e azione (metadata, mappa, download, derivato, export, ricerca) emettere una decisione firmata con base giuridica, eccezioni, attribuzione e test di soppressione.
7. **Publisher italiani (ARPAT, Comune di Monsummano Terme, ISS, ARPA Lazio, ARPA Veneto, ANPR, Liguria).** Qual è la licenza esatta per ciascun artefatto (ARPAT note legali/IODL 2.0/report; Toscana versione CC BY; ISS notifica derivati e uso commerciale; ARPA Lazio pacchetto vs risorsa; ARPA Veneto CC BY 3.0 vs 4.0; ANPR master DB; note legali Liguria)? Quali campi/coordinate vanno soppressi o aggregati?
8. **Publisher UE/internazionali (EEA, EFSA, CAS, Eurostat/GISCO, Copernicus, DPC).** Quali condizioni si applicano a EEA legal notice, FoodEx2 MTX 12.0, CAS RN, statistiche Eurostat vs geodati GISCO, Copernicus Land e DPC? Le soppressioni privacy impediscono anche la pubblicazione di conteggi aggregati o facet derivati?

## 5. Alternative e opzioni non difendibili

| Alternativa | Condizioni e limiti | Conseguenze per la piattaforma |
|---|---|---|
| **A. Fail-closed: solo metadati puliti con attribuzione e provenienza** (fallback sicuro) | Nessuna preview/download/riga/geometria finché non esiste una decisione firmata per campo/azione/derivato; avviso di licenza e stato "in verifica" | Portale informativo possibile; mappe, download, export e API di righe bloccati |
| **B. Pubblicazione condizionata dopo conferma scritta** | Licenza esatta per artefatto/azione; attribuzione su ogni output; base giuridica privacy; soppressione di coordinate/indirizzi/small cell; test di ricerca/facet/export/cache | Possibile dopo revisione legale/privacy; può restare un sottoinsieme di campi/azioni |
| **C. Aggregati o metadati al posto del dettaglio** | Mostrare solo conteggi/aggregati approvati, senza celle ricostruibili né facet che isolano record; documentare la soppressione | Riduce il rischio privacy mantenendo informazione pubblica; non autorizza il dettaglio |
| **D. Licenza site-wide promossa automaticamente a licenza del layer** | **Non difendibile senza conferma:** il layer WFS/MapServer non ha campo licenza | Badge "CC BY 4.0" non mostrabile come confermato; usare "in attesa di conferma" |
| **E. Badge "pubblico" o "aperto" per dataset con accesso libero** | **Non difendibile:** accesso ≠ licenza ≠ autorizzazione privacy | Rifiutare; badge di stato solo dopo decisione |
| **F. Pubblicare indirizzi, zone di fornitura o coordinate esatte perché il dataset è aperto** | **Non difendibile / solo per illustrare il rischio:** dati personali/localizzazione, possibili dati sanitari; licenza non deroga a GDPR | Sopprimere/aggregare; test di non-riesposizione |
| **G. Esporre campi ristretti tramite ricerca, facet, export, cache o URL alternativi** | **Non difendibile:** bypass della decisione di disclosure | Rimuovere da tutti i canali e testare |
| **H. Pubblicare CAS RN o MTX 12.0/mapping derivati senza licenza** | **Non difendibile finché irrisolto** | Nascondere in ricerca/pubblicazione; attendere autorizzazione |

## 6. Conseguenze per la piattaforma

Bloccati: qualsiasi rilascio pubblico, mappa, download, snippet di ricerca, facet e small-cell non autorizzati; badge di licenza non confermati; ridistribuzione preview/download dei layer MOSAICO/Piemonte; pubblicazione di indirizzi, coordinate esatte, zone di fornitura, dati sanitari; ricerca/esportazione di CAS RN; derivati ISS non notificati; vocabolario FoodEx2 MTX 12.0. Possibili dopo decisione firmata: metadati puliti con citazioni e provenienza; aggregati approvati; mappe con campi autorizzati e attribuzione. Revoca: la release cessa di essere servita e l'evidenza precedente resta conservata.

## 7. Implicazioni implementative e di validazione

- Modello diritti per **dataset × azione (metadata, aggregato, righe, geometria, download, derivato, ricerca/facet/export) × campo × distribuzione**, con default `withheld`. Flag `licence_status` (`site_notice_only`, `confirmed`, `conflict`, `unresolved`, `restricted`), `privacy_basis`, `retention`, `attribution_required`, `derivative_notification_required`, `allowed_actions[]`, `suppression_rule`.
- Regole: fail-closed; nessuna esposizione tramite formati alternativi, cache, URL diretti; soppressione small-cell e coordinate; audit/log di revoca; attribuzione sempre visibile; testo pulito solo con citazione; diritti del layer separati dai termini del sito.
- Test/fixture: permesso assente/scaduto → 404/withheld su JSON, ricerca, mappa, download, cache; piccolo comune/indirizzo/coordinata sensibile → soppressione in ricerca, facet ed export combinato; revoca → release non servita ma evidenza conservata; licenza sito-wide non promossa a licenza layer; badge "CC BY 4.0 (conferma layer in attesa)" distinto da "pubblico"; 7.896/744/2.352 archivi interni con 0 rilasci approvati; ISS notifica derivati; CAS RN nascosto finché non autorizzato.
- Nessuna approvazione automatica; ogni decisione è firmata da un responsabile umano con data, base giuridica, eccezioni e condizioni.

## 8. Esempio visivo

**A. Matrice dataset × azione (schema illustrativo; `✓` = possibile solo dopo decisione firmata, `✗` = withheld di default).**

| Dataset / classe | Metadata | Aggregato | Righe | Geometria | Download |
|---|---|---|---|---|---|
| ISPRA MOSAICO (WFS senza licenza layer) | ✓ con attribuzione e avviso | ✗ finché non chiarito | ✗ | ✗ | ✗ |
| ARPA Piemonte MapServer/2 | ✓ | ✗ | ✗ | ✗ | ✗ |
| ARPA Lazio radioattività (zone/coordinate/ASL) | ✓ pulito | ✓ solo se non ricostruibile | ✗ | ✗ | ✗ |
| Puglia dati idrici (indirizzi/zone) | ✓ pulito | ✓ dopo decisione | ✗ | ✗ | ✗ |
| GRINS registro stazioni (coordinate) | ✓ | ✓ | ✗ | ✗ dopo soppressione | ✗ |
| ISTAT confini comunali (CC BY 4.0) | ✓ | ✓ | ✓ dopo decisione | ✓ dopo decisione | ✓ dopo decisione |
| EFSA pesticidi 2024 (CC BY 4.0) | ✓ | ✓ | ✓ dopo decisione | n/d | ✓ dopo decisione |
| FoodEx2 MTX 12.0 / CAS RN | ✗ (licenza irrisolta) | ✗ | ✗ | n/d | ✗ |

**B. Badge di licenza: corretto vs non sicuro.**

| Badge | Significato | Uso |
|---|---|---|
| `CC BY 4.0 — conferma del layer in attesa` | Licenza del sito nota, applicabilità al layer non confermata | Ammesso: comunica incertezza |
| `Pubblico` / `Aperto` | Pretende autorizzazione completa | **Non sicuro / non difendibile** senza decisione firmata |

**C. Soppressione privacy (schema).**

```text
SORGENTE:  indirizzo / zona di fornitura / coordinate esatte / ASL
              │
              ├─ METADATI pubblici: dataset, periodo, licenza, limiti (nessun record)
              ├─ AGGREGATO: solo se non ricostruibile e approvato (es. conteggio per provincia)
              └─ DETTAGLIO: ✗ withheld — escluso da mappa, ricerca, facet, export, cache, URL
```

## 9. Tipi di affermazione

| Tipo | Esempio | Chi decide |
|---|---|---|
| Fatto di fonte | Licenza CC BY 4.0 sul sito ISPRA; MapServer Piemonte senza licenza; CC BY 3.0 depuratori | Verifica documentale |
| Definizione documentata | CAD art. 52; GDPR artt. 5/6/9; AgID default CC BY 4.0; HVD CC0/CC BY 4.0 | Norma / autorità |
| Scelta tecnica | campi/azioni consentiti, soppressione small-cell, retention | DPO/legale + responsabile umano |
| Giudizio scientifico | idoneità di un aggregato a rappresentare il dato senza ricostruire record | Esperto + DPO |
| Decisione legale | licenza, base giuridica, pubblicazione, revoca | Responsabile umano / legale (non agenti) |

## Fonti principali

- ISPRA note legali: https://www.isprambiente.gov.it/it/note-legali
- ARPA Piemonte note legali: https://www.arpa.piemonte.it/note-legali
- ARPA Veneto note legali: https://www.arpa.veneto.it/note-legali
- ARPAT note legali: https://www.arpat.toscana.it/note-legali/
- ISS open data: https://www.iss.it/opendata
- ARPA Lazio licenze: https://dati.lazio.it/licenze-di-utilizzo
- EEA legal notice: https://www.eea.europa.eu/en/legal-notice
- EFSA legal notice: https://www.efsa.europa.eu/en/legalnotice
- CAS policy: https://www.cas.org/training/documentation/chemical-substances/cas-rn-verified-partner-program
- Eurostat copyright: https://ec.europa.eu/eurostat/help/copyright-notice ; GISCO: https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units
- GDPR: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679
- EDPB 02/2026 (anonimizzazione): https://www.edpb.europa.eu/system/files/2026-09/edpb_guidelines_202602_anonimisation_v1_en_0.pdf
- AgID linee guida open data: https://www.agid.gov.it/sites/agid/files/2024-05/lg-open-data_v.1.0_1.pdf
- Direttiva (UE) 2019/1024 e Regolamento (UE) 2023/138: riferimenti Eur-Lex (URL non forniti nel pacchetto verificato); CAD art. 52 e D.Lgs. 36/2006 come modificato dal D.Lgs. 200/2021: https://www.normattiva.it/
