# 10 — Bozza outreach: ARPA Puglia UOS Sistemi Informativi / Direzione Scientifica Centro Regionale Aria

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `sistemi.informativi@arpa.puglia.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C20 (ARPA Puglia UOS Sistemi Informativi / Direzione Scientifica Centro Regionale Aria; tel. 080 5460355); C21/C22 per balneazione
- **Domande coda:** #14 `puglia-air-duplicate-rows`; #13 `regional-socrata-duplicates-and-long-format`; dipendenza sprint acque potabili Puglia (`arpa-puglia-acque-potabili-2023`, `-2024`, `-2025`)
- **Dossier di riferimento:** `docs/consultation/dossiers/02-monitoraggio-atmosferico.md`; `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** guida API https://dati.puglia.it/ckan/dataset/0d7d9f2a-2621-491d-a1b7-8019590f94d1/resource/ec0dec7c-3164-4d04-862d-002a1cdc806d/download/linea-guida-interoperabilita-arpap-api-qualitaaria-ita.pdf ; pagine di trasparenza ARPA Puglia https://arpapuglia.portaleamministrazionetrasparente.it/pagina65_telefono-e-posta-elettronica.html (shortlist C20, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 02 e 04 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Oggetto:** Chiarimento su duplicati degli export aria 2023 e dati acque potabili 2023–2025 (ARPA Puglia)

Gentile UOS Sistemi Informativi / Direzione Scientifica Centro Regionale Aria,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come ufficio ARPA Puglia competente per gli export aria e i sistemi informativi per un chiarimento documentale, senza richiesta di parere legale né di endorsement.

Esaminiamo i 12 export mensili aria 2023 (`arpa-puglia-qualita-aria-2023-01`…`-12`; pacchetto CKAN CC BY 4.0, validazione giornaliera non definitiva/revisabile, versione N/A): 258.055 righe e 131.035 duplicati esatti; gennaio 2023 ha 21.917 righe, 10.788 distinte, 11.129 duplicate e molteplicità massima 11 (Taranto CISI CO). L'endpoint restituisce un body CSV con Content-Type `application/json` e senza `Content-Length`; la guida API (Rev 09/10/2023) elenca campi come `data`, `station`, `pollutant`, `value` (anche null), `limit`, `unit`, `exceedances`, `index`, `class` ed `eionet_concept_uri`, ma non chiave univoca, regole duplicati o flag di validità. Esaminiamo anche i tre file acque potabili dello stesso package (`dati-controlli-qualita-acque-destinate-al-consumo-umano`, CC BY 4.0): `arpa-puglia-acque-potabili-2023` (115.843 righe/9 colonne, 5.226 duplicati; parametro/unità/risultato/conformità), `-2024` (1.939 righe/5 colonne, 70 duplicati, record di controllo/conformità con date fuori dall'anno di riferimento) e `-2025` (1.953 righe/9 colonne, 0 duplicati, chiave `N. Accettazione`, record di controllo/accettazione).

Vorremmo un chiarimento scritto su:

1. I duplicati degli export aria 2023 sono record genuini, revisioni o artefatti API? Qual è la chiave stabile di osservazione e quali campi di validità/revisione esistono?
2. Quali unità e statistica temporale si applicano a `value null` e alle righe? Come vanno letti `limit`, `exceedances`, `index` e `class`?
3. Per le acque potabili 2023–2025: quali sono scope, chiave e campi per ciascun anno? Come vanno interpretate le date fuori dall'anno di riferimento nel 2024 e la chiave `N. Accettazione` del 2025?
4. Cosa significano le etichette/campi di controllo `RRQA` vs `ADI` e come si relazionano a conformità e risultati analitici?
5. Perché l'endpoint CSV restituisce body `application/json` senza `Content-Length`? Esiste un formato/Content-Type stabile e un export documentato?

I dossier 02 e 04 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche, licenze e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C20 è l'ufficio competente per gli export aria 2023, i duplicati e il formato API, e per l'instradamento; la dipendenza acque potabili Puglia è collegata allo stesso package (Tier 1, #14/#13).
- **Allegato suggerito:** dossier 02 e 04, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta. Per la balneazione usare C21/C22, non questo thread.
- **Caveat:** nessun nominativo personale verificato per l'ufficio; la guida API non documenta chiave univoca, flag o Content-Type; i duplicati non hanno causa stabilita e non vanno deduplicati automaticamente; i file acque potabili possono contenere dati di campionamento/localizzazione: non inviare né richiedere dati personali o indirizzi; la licenza CC BY 4.0 non autorizza automaticamente dati personali.
- **Ufficio vs persona:** usare l'ufficio C20; tel. 080 5460355 solo come riferimento di ufficio, non per contatti non approvati.
