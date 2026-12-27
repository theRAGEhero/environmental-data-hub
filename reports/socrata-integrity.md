# Socrata acquisition integrity review — 27 December 2026

Scope: 12 Socrata datasets acquired by the hub (1 earlier Lombardia surface-water dataset plus 11 FVG/Lombardia datasets added on 2026-12-27). All use `etag_policy: allow_change` because Socrata returns weak/changing ETags between HEAD and GET.

## Transport and snapshot behaviour

- HEAD responses return `Content-Length: 0` while GET returns chunked transfer encoding (no `Content-Length`) and weak `W/...` ETags; the ETag differs between HEAD and GET.
- Acquisition therefore uses a single `$limit=<count>` GET, a bounded operator cap, CSV payload validation, SHA-256 manifest pinning and deterministic profiling; no pagination loop is used.
- Current Socrata record counts were compared with the number of raw rows in each profiled snapshot: **12 of 12 datasets matched** at audit time.
- Record counts and `rowsUpdatedAt` were captured from Socrata metadata during this audit. The manifest records transfer metadata and retrieval time, not a pre/post Socrata `rowsUpdatedAt` comparison.
- None of the current Socrata URLs includes an explicit `$order` parameter. Socrata's default order is not guaranteed across a chunked export; if the source mutates during transfer, rows could be added, removed or repeated consistently with the source state at read time.
- Future acquisitions should prefer stable ordering (e.g., `$order=:id` where supported), capture before/after `rowsUpdatedAt` and counts, and document any source mutation risk. Existing raw snapshots were not changed or re-downloaded during this audit.

## Count audit

| Dataset | Socrata view | Current source count | Profile rows | Exact duplicate rows | All-null rows | Columns | Has `$order` |
|---|---|---:|---:|---:|---:|---:|---|
| `arpa-lombardia-acque-superficiali` | `ixjj-e763` | 226,346 | 226,346 | 4 | 0 | 31 | no |
| `arpa-fvg-aria-no2` | `ke9b-p6z2` | 311,169 | 311,169 | 113,458 | 0 | 16 | no |
| `arpa-fvg-aria-pm10` | `qp5k-6pvm` | 197,266 | 197,266 | 0 | 0 | 12 | no |
| `arpa-fvg-acque-balneazione` | `fpj6-y9vk` | 6,826 | 6,826 | 0 | 0 | 19 | no |
| `arpa-fvg-acque-sotterranee` | `wthn-aebz` | 518,643 | 518,643 | 0 | 0 | 17 | no |
| `arpa-fvg-acque-superficiali-interne` | `q8d6-8b5n` | 959,573 | 959,573 | 0 | 0 | 17 | no |
| `arpa-fvg-acque-marino-costiere-transizione` | `qcsf-bwk5` | 277,147 | 277,147 | 0 | 0 | 17 | no |
| `arpa-fvg-acque-sedimenti` | `f68q-kif9` | 5,577 | 5,577 | 0 | 0 | 18 | no |
| `fvg-impianti-trattamento-rifiuti-2020` | `q58c-v69s` | 389 | 389 | 0 | 0 | 11 | no |
| `arpa-lombardia-acque-sotterranee-qualita-2013` | `48pe-a97y` | 81,605 | 81,605 | 39 | 0 | 17 | no |
| `arpa-lombardia-acque-sotterranee-analitico` | `4fvy-q2d2` | 64,536 | 64,536 | 89 | 0 | 33 | no |
| `arpa-lombardia-catasto-impianti-rifiuti` | `epn7-g3jz` | 3,959 | 3,959 | 0 | 0 | 44 | no |

## Exact duplicate-row findings

- **ARPA FVG NO2:** 311,169 rows, 197,711 distinct exact rows, **113,458 exact duplicate rows after the first**. Duplicate multiplicities range up to **45**; for example, identical station/hour/value rows dated 2023-09-29 appear repeated up to 45 times. The root cause is not established; all rows are preserved in the raw snapshot.
- **ARPA Lombardia groundwater 2013:** 81,605 rows, **39 exact duplicate rows**.
- **ARPA Lombardia groundwater analytical:** 64,536 rows, **89 exact duplicate rows**.
- **ARPA Lombardia surface water 2016:** 226,346 rows, **4 exact duplicate rows**.
- Other Socrata datasets had zero exact duplicate rows at profiling time.

All original records are retained. Duplicates are documented in dataset limitations and the open methodology review `regional-socrata-duplicates-and-long-format`; no automatic raw-data deduplication is performed.

## Remaining limitations

- Current acquisitions do not enforce stable `$order` or capture before/after Socrata `rowsUpdatedAt`; these are recommended for future Socrata acquisition paths.
- The duplicate mechanism (particularly the FVG NO2 repetition up to 45 times) remains unexplained and is queued for documentary/data-provider clarification rather than being "fixed" in raw storage.
