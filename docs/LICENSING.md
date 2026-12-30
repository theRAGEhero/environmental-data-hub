# Licensing

This document summarises the code, third-party asset and data licensing
position for Environmental Data Hub. It is a planning summary, not legal
advice. **Final licensing decisions rest with the repository owner.** Do not
modify `LICENSE` or change licensing terms without explicit owner
authorisation.

## Current code licence

- The repository's [LICENSE](../LICENSE) is the **MIT License**, Copyright
  (c) 2026 Environmental Data Hub contributors.
- [pyproject.toml](../pyproject.toml) declares `license = "MIT"`.
- The existing committed project code is under MIT. Third-party assets keep
  their own licences, and data are not covered by the code licence.
- No change to `LICENSE` is made by this documentation work.

## Recommendation for project code

**Recommendation: retain MIT for Environmental Data Hub code.**

- MIT is already committed and declared in project metadata, so retaining it
  avoids relicensing ambiguity.
- It is permissive and broadly compatible with the bundled third-party assets
  (BSD-3-Clause, SIL OFL-1.1 and public-domain material) and with the
  permissive Python dependencies.
- It allows reuse, modification and redistribution with copyright/licence
  notice retention, while keeping the experimental civic project easy to
  inspect and contribute to.
- It is a reasonable fit for a project whose scientific claims and data rights
  are deliberately separated from its software licence.

**Alternative: Apache License 2.0.** Apache-2.0 is a permissive alternative to
consider if the owner wants explicit patent-grant and trademark terms. It is
compatible with the current permissive assets and dependencies and with MIT
source, but changing from MIT to Apache-2.0 is an owner decision that would
require updating `LICENSE`, project metadata and notices and reviewing
contributor/notice implications. Apache-2.0 does not change any third-party
asset licence or any dataset licence. No relicensing is performed here.

Recommended owner actions: keep the existing MIT `LICENSE` and
`pyproject.toml` declaration unless the owner decides otherwise; retain
third-party licence files and dependency notices; keep data licensing
documented separately. If the owner later chooses a different code licence,
make it a dedicated, owner-reviewed change rather than mixing it with
data-rights or documentation work.

## Third-party assets and dependencies

| Component | Licence | Evidence / location | Compatibility notes |
|---|---|---|---|
| MapLibre GL JS | BSD-3-Clause | [`web/citizen/vendor/maplibre-gl.LICENSE.txt`](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/vendor/maplibre-gl.LICENSE.txt) on `citizen/immersive-experience`; bundled JS/CSS under `web/citizen/vendor/` | Compatible with MIT code distribution. Retain the copyright, licence and disclaimer notice; do not imply endorsement. |
| PMTiles JS client 4.5.0 | BSD-3-Clause | [`web/citizen/vendor/pmtiles.LICENSE.txt`](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/vendor/pmtiles.LICENSE.txt) on `citizen/immersive-experience`; bundled `web/citizen/vendor/pmtiles.js` | Compatible with MIT code distribution; retain the BSD notice. No external runtime requests. |
| Manrope font | SIL OFL-1.1 | [`web/citizen/fonts/manrope.LICENSE.txt`](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/fonts/manrope.LICENSE.txt) on `citizen/immersive-experience`; bundled woff2 font | Compatible with MIT distribution. Retain the OFL notice; do not sell the font by itself. |
| Newsreader font | SIL OFL-1.1 | [`web/citizen/fonts/newsreader.LICENSE.txt`](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/fonts/newsreader.LICENSE.txt) on `citizen/immersive-experience`; bundled woff2 font | Compatible with MIT distribution. Retain the OFL notice; do not sell the font by itself. |
| Natural Earth | Public domain | Source rasters and GeoJSON are not tracked in Git; derived basemap assets and source are kept outside Git under `<workspace>/ws3-review/`; provenance recorded in citizen docs | Public-domain data impose no licence restriction and are compatible with the project. Preserve provenance/attribution as good practice; do not commit large source assets. |
| Protomaps Basemap v4 PMTiles extract (optional local basemap) | OpenStreetMap data ODbL 1.0 Produced Work; Protomaps basemap code BSD-3-Clause / style CC0 | Pinned external extract `italy.pmtiles` (maxzoom 13, SHA-256 in `docs/citizen/cartography.md`) under `<workspace>/ws3-review/citizen/basemap-source/`; not tracked in Git; attribution `© OpenStreetMap contributors · Protomaps` displayed in the map | Internal/withheld prototype only: not publicly served or redistributed. ODbL attribution is displayed; any future public deployment/redistribution needs human licensing review. Do not name a modified style/API "Protomaps". |
| AcquePulite.it | EUPL-1.2 | Read-only upstream reference inspected at commit `8295e58b9aee05137cae8c88098d1eacfb4bf348`; see [reports/acquepulite-compatibility.md](../reports/acquepulite-compatibility.md) and `catalog/registries/acquepulite-sources.yaml` | No code or verbatim files were copied; the hub has no runtime dependency. If EUPL-1.2 material were ever incorporated, its notice/source obligations would require separate review. No compatibility issue for the current MIT codebase. |
| Python dependencies | Permissive: `duckdb` MIT, `filelock` Unlicense, `pydantic` MIT, `PyYAML` MIT, `requests` Apache-2.0, `pytest` MIT; optional geospatial extras: `pyshp` MIT, `shapely` BSD-3-Clause, `pyproj` MIT | `pyproject.toml` on the implementing branches; optional geo extras declared on `integration/ws2-evidence` | All are permissive and compatible with MIT (and with Apache-2.0 as an alternative). Retain dependency licence/notice information in distributions; review licence texts for shipped binaries if packaging changes. |

## Data licensing is separate

**The code licence does not cover datasets or data outputs.** Each dataset
retains its publisher's licence, attribution and terms. The catalogue records
publisher licences in `catalog/datasets/`, `catalog/registries/` and, on the
WS2 branch,
[`reports/atlas/licences.csv`](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/atlas/licences.csv).
Raw data are not in Git; they live in the external archive and remain subject
to publisher terms. Public availability of a source does not authorise
redistribution of the data or public deployment of the citizen platform.

**No data redistribution or public deployment is authorised.** The Terra
Italia v2 citizen prototype remains `internal_only` with publication
`withheld`. Dataset reuse, redistribution, derivative public displays and
deployment require owner/human rights review and compliance with each
publisher's attribution, version and notice conditions.

### Unresolved dataset rights

| Dataset / component | Current status | Constraint / required action |
|---|---|---|
| ISPRA MOSAICO | Site-wide CC BY notice only; layer-specific licence unresolved | Do not treat as cleared for public release; keep internal/withheld until the layer-specific licence and attribution are confirmed and recorded |
| OpenStreetMap / Protomaps local basemap archive | ODbL Produced Work + Protomaps BSD-3/CC0 style; archive external and internal-only | Display OSM/Protomaps attribution; do not redistribute the archive or publicly deploy until reviewed; retain PMTiles client BSD notice |
| EFSA FoodEx2 MTX 12.0 vocabulary | No declared licence; used as an internal lookup/non-release-matched vocabulary | Internal use only; do not publish or redistribute the vocabulary or derived label mappings until rights are clarified |
| Toscana datasets | Generic `cc-by` label with version not pinned | Verify the exact licence version, attribution and release notice before any redistribution |
| ISS lake archives | Additional attribution/notification notice applies | Record and comply with the additional notice; confirm attribution requirements before redistribution |
| ARPAV wastewater | CC BY 3.0 | Retain attribution and verify exact release terms/version before reuse or redistribution |
| ARPA Piemonte layer | Endpoint discovered but not acquired; layer terms unresolved | Do not acquire or redistribute until terms are confirmed by the operator/owner and recorded |

Other catalogue entries include documented access routes or verified
endpoints whose licences must still be confirmed against the exact release and
distribution before public redistribution. Unresolved rights are human
decisions; agents may gather evidence and propose catalogue updates but must
not approve rights or publication decisions.

## Owner decisions before any public release

1. Confirm the code licence decision (recommendation: retain MIT; Apache-2.0
   is the alternative if explicit patent/trademark terms are desired). Keep
   `LICENSE` unchanged until then.
2. Keep the bundled vendor/font licence files and dependency notices intact;
   add a third-party notices file only as an owner-reviewed change if needed.
3. Complete dataset-by-dataset rights review before any redistribution,
   public display or deployment; do not commit raw or restricted data; record
   exact publisher licence/attribution per release.
4. Keep all unresolved rights and all 22 pending methodology decisions
   explicitly pending; no approval is implied by documentation, prototypes,
   catalogues or generated exports.
5. See [README.md](../README.md), [REVIEWER_NAVIGATION.md](REVIEWER_NAVIGATION.md)
   and [REPOSITORY_ORGANIZATION.md](REPOSITORY_ORGANIZATION.md) for project
   status, publication gates and repository policy.
