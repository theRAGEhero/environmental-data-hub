# 01 — Bozza outreach: EEA WISE Freshwater / EEA SDI

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `wise@eea.europa.eu`
- **Cc:** `sdi@eea.europa.eu`
- **Tier:** 1
- **Contatto/i shortlist:** C01 (EEA WISE Freshwater / EEA SDI)
- **Domande coda:** #5 `water-regional-classification-comparability`; #9 `cross-domain-identifiers-and-comparisons`; #22 `ws3-source-term-identity-evidence`; dipendenza WISE recuperata (`eea-wise-wfd-2022-it-status-recovered`, `wise-source-code-interpretation-and-acquepulite-transformation`)
- **Dossier di riferimento:** `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md` (cross-ref `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`)
- **Lingua:** English
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://water.europa.eu/freshwater/resources/metadata/wfd-dashboards/surface-waters-chemical-status ; https://sdi.eea.europa.eu/catalogue/srv/api/records/effd82dc-31cb-4bb6-8d8b-572322c124a2 (shortlist C01, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 03 (o estratto pertinente) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Subject:** WISE WFD 2022: `swChemicalStatusValueWithoutUPBT`, wrapper version `2022-v1.7-2024-07` and hydrography/monitoring-site metadata

Dear EEA WISE Freshwater team, dear EEA SDI team,

CosaCiCirconda.it / Environmental Data Hub is an independent Italian environmental transparency platform under development. We preserve official source bytes and keep missing values, below-LOQ results and zeros distinct. Scientific and legal decisions have not been approved and publication is currently withheld. We are reviewing the WISE WFD 2022 Italy snapshot (6,876 river water-body records; wrapper marked `2022-v1.7-2024-07`) against the WISE WFD Reporting Guidance 2022 (FINAL Draft V6.6), the `SWB_2022.xsd` schema, the WISE GIS Guidance v7.0.6 and the WISE WFD Reference Spatial Datasets Technical Report v1.9 (September 2025). This affects questions #5, #9 and #22 and the recovered WISE dependency.

The snapshot reports `swChemicalStatusValueWithoutUPBT` values 2=5,685, 3=558 and Unknown=633 (339 water bodies differ when uPBT is included), yet this field is not defined in `SWB_2022.xsd`. We would be grateful for a written clarification on:

1. What is the exact derivation, substance list and version of `swChemicalStatusValueWithoutUPBT`?
2. Does the wrapper version `2022-v1.7-2024-07` correspond to an official EEA release or to the v1.9 reference spatial datasets, and how can we verify the bytes and version?
3. How do the confidence labels `Unknown` and `Low` map to the 0–3 codes in the Reporting Guidance?
4. How can we obtain the official WISE WFD 2022 `SurfaceWaterBodyLine` and monitoring-site release and version?
5. What metadata and denominator do you recommend for active station/sampling-point coverage, given that the station layer has no activity dates?

The relevant dossier (dossier 03, cross-ref 04) is available on request. We attach no raw data, rows or geometries. This request is voluntary, without compensation or contract, and does not imply partnership, endorsement or scientific validation. Thank you for your time.

Kind regards,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C01 è il produttore/gestore europeo WISE e può chiarire i campi/codici WISE WFD 2022, la derivazione `without-uPBT`, il mismatch di versione con AcquePulite e la dipendenza WISE recuperata (Tier 1).
- **Allegato suggerito:** dossier 03 (con eventuale estratto del dossier 04 sulle regole di identità/termini), solo su richiesta o dopo approvazione; nessun dato grezzo, riga o geometria.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito, solo se approvato dal titolare; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** il wrapper AcquePulite non è verificato byte-per-byte con EEA (endpoint ArcGIS EEA 403 nel progetto); `swChemicalStatusValueWithoutUPBT` non è nello XSD; non presentare la risposta come approvazione o endorsement; eventuale risposta = evidenza documentale da valutare umanamente.
- **Ufficio vs persona:** usare l'ufficio; Fernanda Néry e Jorgen Olsen sono autori/updater EEA senza email personale verificata, da instradare via C01.
