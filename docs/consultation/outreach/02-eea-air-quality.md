# 02 — Bozza outreach: EEA Air Quality team / Eionet SDI

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `sdi@eea.europa.eu`
- **Cc:** `ServiceDesk@eea.europa.eu`
- **Tier:** 1
- **Contatto/i shortlist:** C02 (EEA Air Quality team / Eionet SDI)
- **Domande coda:** #3 `air-eea-coverage`; #7 `air-national-eea-units-and-sentinels`; #9 `cross-domain-identifiers-and-comparisons`; dipendenza sprint EEA air 2023 (`eea-air-quality-2023-01-codes-and-datacapture`)
- **Dossier di riferimento:** `docs/consultation/dossiers/02-monitoraggio-atmosferico.md`
- **Lingua:** English
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d ; https://sdi.eea.europa.eu/catalogue/datahub/api/records/fe809728-9cec-41c0-a9be-3a8f04600974/formatters/xsl-view?approved=true&language=eng&output=pdf ; https://dd.eionet.europa.eu/vocabulary/aq/pollutant/view (shortlist C02, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 02 (o estratto pertinente) su richiesta; nessun dato grezzo, riga o campione

---

**Subject:** EEA E1a air-quality extracts: `-9999`/negative values, null `DataCapture` and filtered-export coverage

Dear EEA Air Quality team, dear Eionet SDI / Service Desk,

CosaCiCirconda.it / Environmental Data Hub is an independent Italian environmental transparency platform under development. We preserve raw values and flags and keep missing, censored and zero values distinct. Scientific and legal decisions have not been approved and publication is currently withheld. We are reviewing the EEA Air Quality Download Service E1a extracts: the Roma NO2 pilot (312 records in 13 Parquet files vs 14 files in the unfiltered summary) and the Italy January 2024 extract (1,352,057 rows, 12 columns; 88,974 negative values, of which 87,663 `-9999`; mixed `ug.m-3`/`mg.m-3`; validity 1, 2, 3, -1 and -99; all verification=1). We have read *How to use Air Quality Downloads* (May 2026, pp. 7–9 and 14), the eReporting Guide schema 5.02 and the AURA Data Aggregation Guide 0.1. This affects questions #3, #7 and #9 and the EEA air 2023 sprint dependency.

We would be grateful for a written clarification on:

1. What is the exact semantics of `-9999` and other negative values per pollutant and unit, given that EEA guidance documents `-999` as a cancellation sentinel and treats values ≥ −DL differently?
2. Is `DataCapture` expected to be null in E1a extracts, and does null mean 0%, missing or not applicable?
3. What station/sampling-point metadata and denominator define active support for January 2023 and January 2024, given that the station layer has no activity dates?
4. Can you confirm why the Summary/List of URLs (the `numberFiles`/file list) returns more files than the filtered export (14 vs 13 in the pilot), and that this count must not be used as a coverage denominator?
5. Which `Validity`/`Verification` combinations and physical ranges do you recommend for maps and trend visuals, and which choices remain for the platform to document?

The relevant dossier (dossier 02) is available on request. We attach no raw data, rows or samples. This request is voluntary, without compensation or contract, and does not imply partnership, endorsement or scientific validation. Thank you for your time.

Kind regards,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C02 è l'ufficio EEA Air Quality/Eionet SDI e può chiarire `-9999`, `DataCapture`, filtri Summary/download, copertura e flag (Tier 1).
- **Allegato suggerito:** dossier 02, solo su richiesta o dopo approvazione; nessun dato grezzo o campione.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato dal titolare; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** `-9999` non è documentato come concentrazione nelle fonti EEA esaminate; `DataCapture` null non è dichiarato esplicitamente; la risposta non autorizza mappe/trend né pubblicazione; Ragnhildur G. Finnbjörnsdóttir è referente metadati aria senza email personale verificata (instradare via C02).
- **Ufficio vs persona:** usare ufficio SDI/Eionet e service desk; nessun nominativo personale.
