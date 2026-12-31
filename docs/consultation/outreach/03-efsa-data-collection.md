# 03 — Bozza outreach: EFSA Data Collection / IDATA

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `data.collection@efsa.europa.eu`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C03 (EFSA Data Collection / IDATA); indirizzo a "EFSA Data Collection team / Fabrizio Abbinante, Head of IDATA" (C04, alternativa nominativa Tier 2)
- **Domande coda:** #1 `food-pesticides-qualifiers`; #2 `food-pesticides-coverage`; #22 `ws3-source-term-identity-evidence`
- **Dossier di riferimento:** `docs/consultation/dossiers/05-contaminanti-alimentari-ed-efsa.md`
- **Lingua:** English
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: C03 https://zenodo.org/records/20035740 ; https://www.efsa.europa.eu/en/call/annual-call-continuous-collection-chemical-contaminants-occurrence-data-food-and-feed-2026 ; C04 https://www.efsa.europa.eu/en/people/operationalmanagement (shortlist C03/C04, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 05 (o estratto pertinente) su richiesta; nessun dato grezzo, riga o campione

---

**Subject:** EFSA Italy 2024 pesticide file (Zenodo 20035740 v10): ChemMon rules, three LOQ rows, coverage and FoodEx2 MTX 12.0 licence

Dear EFSA Data Collection team and Fabrizio Abbinante (Head of Integrated Data Unit, IDATA),

CosaCiCirconda.it / Environmental Data Hub is an independent Italian environmental transparency platform under development. We preserve raw qualifiers and keep quantified, below-LOQ and missing results distinct. Scientific and legal decisions have not been approved and publication is currently withheld. We are reviewing the Italy 2024 pesticide occurrence file from EFSA Knowledge Junction (Zenodo record 20035740 v10, CC BY 4.0; `MOPER_ALL_DATA_SSD2_2024_IT.ZIP`; 937,309 rows, 215 columns). This relates to questions #1, #2 and #22 and dossier 05.

In the file, `resVal` is populated in 4,530 rows (4,527 `VAL` + 3 `LOQ`), `resValRec` in 156,350 rows, `resLOD` is empty, `resUnit` is G061A, `sampY=2024` throughout, `repYear` is empty and `repCountry=N_A`. The Zenodo landing page lists 2011–2024 collections, while v10 contains only 2024; the history shows v7 (2023) as multi-year 2011–2021. The contaminant dataset (Zenodo 24262120 v7) has two 2020 archives (`OCC_CHEMMON2021_IT_2020` and `OCC_CHEMMON2022_IT_2020`, with 103 overlapping `resId_A`).

We would be grateful for a written clarification on:

1. Which ChemMon guidance version applies to the 2024 Italian submission (2025 EN-9245 vs 2026 EN-9911)? In particular, is `resVal` allowed or required to be empty when `resType=LOQ`?
2. What do the three `resType=LOQ` rows represent: a measured value below LOQ, a limit, or a format issue? Is `resValRec` only a recovery percentage, and how should `resValRecCorr` be interpreted given that `resLOD` is empty?
3. What sampling-frame/design metadata exist, and what does `repCountry=N_A` mean? Can the 2024 file support any coverage claim beyond sampling year 2024?
4. What is the relation between the v10 2024 file and the 2011–2024 collection/older versions, and are the two 2020 contaminant archives an amendment, a replacement or a duplicate?
5. What licence applies to FoodEx2 MTX 12.0 (DCF record v5, Zenodo 4495166) and to derived mappings, given that later versions v6/v7–v10 are CC BY 4.0 and the current catalogue is not retroactive?

The relevant dossier (dossier 05) is available on request. We attach no raw rows or samples and do not request legal advice. This request is voluntary, without compensation or contract, and does not imply partnership, endorsement or scientific validation. Thank you for your time.

Kind regards,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C03 è l'ufficio EFSA Data Collection/IDATA e può chiarire le regole SSD2/ChemMon, le 3 righe `LOQ`, `resValRec`, la copertura 2024 vs landing 2011–2024 e la licenza MTX 12.0 (Tier 1).
- **Allegato suggerito:** dossier 05, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato dal titolare; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** C04 (Fabrizio Abbinante) è un'alternativa nominativa Tier 2; l'invio all'ufficio C03 resta preferibile per una richiesta formale. Non attribuire disponibilità o adesione a C04. La regola ChemMon 2026 non va applicata retroattivamente al 2024; `resValRec` è recupero %, non concentrazione/detection; la licenza MTX 12.0 è irrisolta.
- **Ufficio vs persona:** indirizzo all'ufficio con menzione del head IDATA; eventuale follow-up nominativo solo se scoped e approvato.
