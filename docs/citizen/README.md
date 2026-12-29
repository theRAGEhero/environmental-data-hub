# Terra Italia — citizen-facing environmental discovery prototype

Internal, read-only citizen frontend prototype for the Environmental Data Hub.
The map is the homepage: Italy is framed at national scale on load with a
verified municipal environmental layer already drawn. The existing technical
platform, explorers, APIs, sealed bundles, archive and methodology review queue
are preserved and unchanged.

**Visibility:** `internal_only`. **Publication:** `withheld`. This is not a
public release and no content is authorised for publication.

## Run locally

The prototype lives in the separate worktree `Inquinamento-citizen/` on branch
`citizen/immersive-experience`. Derived citizen files are built outside Git
under `ws3-review/citizen/data/` from the existing verified sealed bundles.

From `/home/aygun/Documents/Environmental-Data-Hub`:

```bash
# Build derived citizen data if missing and start the read-only server
./start-citizen.sh

# Force a deterministic rebuild from the sealed bundles, then start
./start-citizen.sh --rebuild

# Check status
./Inquinamento-citizen/.venv/bin/python ws3-review/citizen/run_citizen.py status

# Stop
./stop-citizen.sh
```

Open **http://127.0.0.1:8870/**. The existing technical platform remains
available separately at `http://127.0.0.1:8868/platform/index.html` (optional
user-click link in the "Dati e metodo" panel).

Direct commands:

```bash
# Build deterministic projection (requires optional geo deps: use ws2 venv)
PYTHONPATH=Inquinamento-citizen/src \
  Inquinamento-ws2/.venv/bin/python -m edh.citizen_build \
  --municipality-bundle ws3-review/implementation/acceptance/milestone2/municipality-batched.q8mn0i/bundle/versions/ced8a9e0a02a435306acc2d22e503f7d92fc69143693484f373b0965800986cd \
  --grins-bundle ws3-review/implementation/acceptance/milestone4/grins-bundle/versions/82f1d211d2f63d99c5d44439a0713c348ac22de09c45072d656b24c5e1f6afad \
  --terms-bundle ws3-review/implementation/acceptance/milestone5/terms-bundle/versions/ea60ecbdb9bb17f81894ef66ddf19ce90d5b34e2d79edd63fd3660b3a45eeb62 \
  --atlas-preview ws3-review/platform/atlas-preview.json \
  --output ws3-review/citizen/data

# Serve static frontend + derived data read-only on 127.0.0.1:8870
PYTHONPATH=Inquinamento-citizen/src \
  Inquinamento-citizen/.venv/bin/python -m edh.citizen_api \
  --data ws3-review/citizen/data --host 127.0.0.1 --port 8870
```

`edh.citizen_api` serves only the exact allowlisted files under `web/citizen/`
and `--data`, with GET/HEAD only, security headers/CSP and no archive access.
`edh.citizen_build` verifies the sealed bundles via the existing `MunicipalityQuery`,
`GrinsQuery` and `TermsQuery` facades before reading Parquet with SELECT-only
DuckDB queries, and never writes to the bundles or archive.

## Implemented layers

| Category | Layer | Kind | Verified source and scope |
|---|---|---|---|
| Suolo | Consumo di suolo 2025 | Municipality choropleth (`land_pct`, `land_area_ha`) | ISPRA/SNPA, dati principali consumo di suolo 2026, values 2025; 7,892 valid municipal geometries (ISTAT 2026-01-01); 4 invalid geometries omitted and listed; lexical code join is an unapproved candidate and vintages stay separate. |
| Suolo | Rifiuti urbani 2024 | Municipality choropleth (`waste_total`, direct records only) | ISPRA Catasto rifiuti urbani 2024; 7,762 direct records total, of which 7,384 match 2026 boundaries via lexical candidate; 378 unmatched direct records are not shown/attributed; 114 referrals withheld (no numerics); 20 aggregate rows not attributed; absolute tonnes, not per-capita. |
| Aria | Stazioni di monitoraggio GRINS | 744 station registry points (`station_type`) | GRINS AQCLIM Zenodo 17605148; registry coordinates WGS84 with undocumented accuracy/epoch; points are registry locations, not monitoring coverage or pollution. |
| Aria | Disponibilità variabili GRINS | 744 station points by finite numeric cell count for 8 AQ mean variables (NO₂, PM10, PM2.5, O₃, CO, SO₂, NH₃, NO) | 2013–2023 row grid 2,988,648 station-day rows / 4,017 days; `AQ_mean_*` source-processed daily statistics may include imputation; counts are not concentrations; `eligible_values` withheld pending reviewed rule; zero finite values distinct from missing support row. |
| Acqua | Indice Acqua | Non-geographic source-term index (1,441 terms: FVG groundwater 1,339, ARPAV river-pesticide headers 102) | No verified geographic water-quality data; source labels/CAS claims only, no identity/comparability; curated lexical filters. |
| Cibo | Indice Cibo | Non-geographic source-term index (904 EFSA pesticide terms) | No documented geographic attribution for food sampling; EFSA SSD2 official catalogue not acquired/matched; no prevalence or exposure estimate. |
| Industrie | Industrie ed emissioni | Explicitly unavailable panel | No verified industrial/emission/contaminated-site dataset acquired or mapped; no proximity/risk inference. |
| — | Dati e metodo | Information modal | Sources, counts, evidence levels, limitations, missing requirements, internal-only/withheld banner. |

Substance discovery uses the 2,352-term source index (four source contracts:
EFSA pesticides 904, EEA air quality 7, FVG groundwater 1,339, ARPAV river
pesticides 102) plus GRINS variable availability. It explicitly separates
catalogue/source-term presence, variable/column availability, numeric file
cells, quantified parse and threshold exceedance; no threshold exceedance is
assessed. Terms are `source_claim_only_unmapped`, candidate identities 0,
approved relationships 0, comparability `not_assessed`; CAS check digit is
syntax-only.

## Missing data and interpretation requirements

- **Acqua / drinking water / rivers / lakes / groundwater:** no verified
  georeferenced water-quality dataset, matrix/period/unit/qualifier metadata or
  approved spatial/water-body crosswalk; only lexical terms exist.
- **Cibo:** no geographically attributed food-sampling data; EFSA SSD2 official
  catalogue not acquired/release-matched; no exposure/risk estimate.
- **Industrie / emissioni / siti contaminati:** no verified facility/emission/
  remediation dataset; no licence/coverage/review for MOSAICO statuses; no
  proximity risk inference.
- **PFAS:** only FVG groundwater lexical labels (PFOA/PFOS etc.), no approved
  identity/sum or georeferenced measurements.
- **Suolo:** lexical joins between ISTAT boundaries, ISPRA land and waste are
  methodological candidates pending human review; vintages remain separate.
- **Aria:** GRINS coordinate accuracy/epoch, unit conflicts (CO), imputation
  uncertainty, missing-token semantics and the eligibility rule remain
  unresolved; eligible values stay withheld.
- **Sostanze:** chemical identity, measurement comparability and cross-source
  relationships are unapproved; terms are searchable source claims only.

## Interaction and sharing

- Immediate national map with `suolo-consumo`; category pills Suolo/Aria/Acqua/
  Cibo/Industrie; direct zoom/pan, hover tooltip, municipality/station detail.
- Optional search for municipalities and substances; terms drawer for Acqua/
  Cibo with curated substance chips; air chips jump to GRINS variable coverage.
- Progressive detail panels: desktop right slide-over; mobile bottom sheet.
- URL hash view state: layer, category, lat/lng/zoom, period, municipality,
  station, substance; restored on load and used by the Share card modal with
  accurate source/period/metric/caveat and copy-link (no external requests).
- No synthetic contamination values are included or mixed with real data.

## Verification and screenshots

- Primary Python suite: **360 passed, 11 skipped** (optional geo absent from
  reused primary venv); full suite with existing geo environment: **371 passed,
  0 skipped**.
- Real deterministic build from the sealed bundles: 7,892 mapped municipalities,
  744 stations, 2,352 terms, 127 atlas datasets; bundle manifests/hashes
  verified; bundles/archive unchanged.
- Browser CDP/MapLibre checks at 1440×900 and 390×844: no console errors, no
  runtime exceptions, **zero external requests**, no horizontal overflow;
  verified initial map, search, layers/substances, station/municipality details,
  Acqua/Cibo terms, share card/hash state, info modal and mobile bottom sheets.
- Independent MiMo review (4 confirmed defects, 3 concerns, 0 API/security
  findings) corrections applied: missing-value vs geometry/record labels, zero
  vs missing station-variable rendering, dynamic counts from `meta.counts`,
  corrected Italian wording, and terms query/chip in hash state.
- Acceptance summary: `docs/citizen/acceptance.json`.
- Desktop/mobile screenshots and CDP diagnostics are outside Git under:
  `/home/aygun/Documents/Environmental-Data-Hub/ws3-review/citizen/screenshots/`

The existing sealed bundles, archive and pre-existing platform files were not
modified. No main merge, push or external publication was performed.
