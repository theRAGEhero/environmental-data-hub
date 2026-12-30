# Terra Italia — citizen environmental discovery (`citizen/immersive-experience`)

> **Experimental, not scientifically validated.** Terra Italia is a research
> prototype and open-source frontend draft; it is not a validated scientific,
> health or regulatory product. Visibility is `internal_only` and publication
> is `withheld`: no public deployment, data release or release authorisation
> exists. The code is open source under the repository's existing licence;
> underlying datasets and third-party assets remain subject to their own
> licences and attribution.

## Purpose and civic mission

Terra Italia is the Environmental Data Hub's citizen-facing discovery prototype
for Italy. Its mission is to let residents, local groups, journalists and
civil-society organisations explore what official environmental monitoring and
administrative sources actually report in their territory, while keeping the
provenance, gaps and uncertainties visible. It is a public-communication and
exploration layer over the archive, not an environmental-health assessment,
ranking or compliance tool.

## What the prototype contains

- A **map-first consumer interface** with Italy framed at national scale over
  a local multiscale basemap: an optional pinned Protomaps OpenStreetMap-derived
  PMTiles vector extract (local HTTP Range, ODbL attribution) with the Natural
  Earth public-domain fallback (1:50m/10m vectors, shaded relief and DOM
  labels). No external tiles, glyphs, runtime network requests or paid mapping
  services are used; the optional archive stays external and internal-only.
- **19 layers** across five themes: **Suolo** (land consumption, municipal
  waste), **Aria** (EEA observations, ARPA FVG, ARPA Puglia, GRINS stations and
  variable availability), **Acqua** (Veneto PFAS and river/lake pesticides,
  FVG groundwater and surface water, Lombardia groundwater, Puglia drinking
  water counts and source-term index), **Cibo** (EFSA/Ministero della Salute
  contaminants and pesticide residue counts, and term index), and **Siti**
  (ISPRA MOSAICO administrative procedure records).
- **Raw source-reported values** with compact legends, collapsible filters,
  timestamp-based historical charts and accessible data tables, plain-language
  substance explanations, coverage/period discovery views, progressive method
  notes, quality caveats, downloadable share cards and shareable URL state.
  Values are shown as reported or as source categories; source qualifiers,
  flags, missing/below-limit categories and provisional/uncertain positions
  remain distinct and visible.
- A **read-only hardened local server** on `127.0.0.1:8870` that serves only
  allowlisted files from the static frontend and the derived data directory,
  sets CSP/security headers, and never reads the raw archive at serving time.
- A **deterministic derived projection** built outside Git from verified sealed
  bundles and SHA-256-checked archive snapshots; the archive is never modified.

## Start here

- [Terra Italia v3 technical overview](docs/citizen/README.md)
- [Data contract](docs/citizen/data-contract.md)
- [Design comparison](docs/citizen/design-comparison.md)
- [Cartography decision](docs/citizen/cartography.md)
- [Substance glossary](docs/citizen/substance-glossary.md)
- [Implementation matrix](docs/citizen/implementation-matrix.md)
- [Geographic validation](docs/citizen/geographic-validation.md)
- [Methodology evidence](docs/citizen/methodology-evidence.md)
- [Acceptance record](docs/citizen/acceptance.json)
- [WS3 architecture and documentation index](docs/ws3/README.md)
- [Methodology review queue](decisions/methodology.yaml)

## Local build and run

From the branch root:

```sh
python3 -m venv .venv
python -m pip install -e '.[test,geo]'
.venv/bin/python scripts/run_citizen.py build
.venv/bin/python scripts/run_citizen.py start
.venv/bin/python scripts/run_citizen.py status
.venv/bin/python scripts/run_citizen.py stop
```

Use `start --rebuild` to force a deterministic rebuild before starting. Open
**http://127.0.0.1:8870/** in a local browser.

The build is executed by `scripts/run_citizen.py` with
`PYTHONPATH=<repo>/src` and `PYTHONDONTWRITEBYTECODE=1`. By default it uses a
geo-capable interpreter at
`WORKSPACE/Inquinamento-ws2/.venv/bin/python`; point `EDH_BUILD_PYTHON` at any
geo-capable Python environment (for example this branch's `.venv/bin/python`
after installing `.[test,geo]`) if that sibling environment is absent. The
server subprocess defaults to the interpreter running the script; override
with `EDH_PYTHON` if needed.

### Required external inputs

The build reads read-only external inputs that are **not in Git** and **not
redistributable** with this repository:

- sealed municipality, GRINS and terms bundles under
  `WORKSPACE/ws3-review/implementation/acceptance/...`;
- the atlas preview JSON under `WORKSPACE/ws3-review/platform/`;
- the raw data archive at `WORKSPACE/environmental-data-storage/`;
- the internal EFSA vocabulary file under
  `WORKSPACE/ws3-review/citizen/vocab/`;
- the local Natural Earth basemap source and optional pinned
  `italy.pmtiles` (+ `italy.pmtiles.json` sidecar) under
  `WORKSPACE/ws3-review/citizen/basemap-source/` (the PMTiles archive is
  optional; Natural Earth remains the fallback).

Derived data, build logs, server logs and PID files are written outside Git
under `WORKSPACE/ws3-review/citizen/`. The runner derives `REPO` from its own
location and supports these environment overrides (documented in its module
docstring): `EDH_WORKSPACE`, `EDH_CITIZEN_RUNTIME`, `EDH_BUILD_PYTHON`,
`EDH_STORAGE`, `EDH_MUNICIPALITY_BUNDLE`, `EDH_GRINS_BUNDLE`,
`EDH_TERMS_BUNDLE`, `EDH_ATLAS_PREVIEW`, `EDH_CITIZEN_VOCAB`,
`EDH_BASEMAP_SOURCE` and `EDH_PYTHON`.

## Deterministic build and verification

`edh.citizen_build` verifies sealed bundles through the existing query facades
and checks every consumed raw snapshot's SHA-256 against its `manifest.json`
before reading. ZIP members are extracted only to temporary directories, and
the archive is never modified; rebuilds from the same pinned inputs are
deterministic. In a full local workspace, the external helper
`ws3-review/citizen/verify_citizen.py` checks snapshot hashes, sentinel
leakage and API routes; these verification artifacts stay outside Git.

## Tests

Primary suite without optional geo libraries:

```sh
PYTHONPATH=src .venv/bin/python -m pytest -q
```

Last verified (v3): **511 passed, 22 skipped** (optional geo libraries absent).
A geo-enabled environment (shapely/pyproj) recorded **531 passed, 2 skipped**,
as documented in [`docs/citizen/acceptance.json`](docs/citizen/acceptance.json).

## Scientific integrity limits

- No aggregation across time, matrices, parameters or sources; no
  interpolation, thresholding, composite scores, or health-risk, exposure or
  compliance inference. Displayed classes are visualisation classes, not
  regulatory thresholds.
- Missing values, `-9999` sentinels, below-quantification/`<…` results,
  not-determined `(-)` and textual codes remain distinct from zero and from each
  other.
- EEA hourly observations are displayed one pollutant at a time with source
  validity/verification flags and no averaging; GRINS numeric daily series
  remain withheld.
- Regional air and water values are source-reported raw observations; exact
  duplicates are disclosed and excluded only from display series with counts
  in quality notes. No source data are fabricated.
- MOSAICO points are administrative procedure records, not unique contaminated
  sites or severity measures; 1,995 conventional-coordinate records and 1,262
  records outside the indicated primary municipality are flagged, filterable
  and disclosed without changing source coordinates; no prevalence or risk map
  is produced. EEA station positions remain a provisional candidate crosswalk
  clearly marked in the interface.
- EFSA dashboards show counts only: no concentration scale, production
  geography, exposure/risk/compliance claim or multi-year trend. Puglia 2023
  drinking-water counts are analysis records, not compliance rates.
- **22 methodology questions** remain pending in
  `decisions/methodology.yaml`; consultation evidence is recorded in
  `docs/citizen/methodology-evidence.md`. Agents may propose but must not
  approve these decisions.

## Licensing and publication blockers

- The whole prototype is **internal-only / withheld**; no public deployment,
  data release or redistribution is authorised or ready.
- The **MOSAICO** layer's specific licence is unresolved (it relies on the
  ISPRA site notice only).
- The **FoodEx2 MTX 12.0** vocabulary has no declared licence and is used for
  internal lookup only; rights must be clarified before any release.
- Sealed bundles, archive snapshots and derived data are not in Git and are not
  redistributed here.
- Code is covered by the repository's existing MIT `LICENSE` (final ownership
  decision pending); third-party MapLibre (BSD-3-Clause), PMTiles client
  (BSD-3-Clause) and font (OFL-1.1) licence files are kept in
  `web/citizen/`. The optional local Protomaps basemap PMTiles archive is
  OpenStreetMap-derived (ODbL, attribution `© OpenStreetMap contributors ·
  Protomaps`), stays external under `ws3-review/citizen/basemap-source/`, is
  not redistributed and is served only by the internal read-only server. No
  public redistribution of the prototype, data or basemap archive is permitted.
- **Excluded from Git:** generated derived data, desktop/mobile screenshots and
  diagnostics, basemap source/terrain derivatives and the optional local
  `italy.pmtiles` archive, sealed bundles, raw archive snapshots, vocabulary,
  logs, private configuration and local environments.

## Main branch

- [Main repository README](https://github.com/theRAGEhero/environmental-data-hub/blob/main/README.md)
- [Reviewer navigation](https://github.com/theRAGEhero/environmental-data-hub/blob/main/docs/REVIEWER_NAVIGATION.md)
