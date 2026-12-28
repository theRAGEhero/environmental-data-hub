# First implementation contracts

The approved technical baseline is `56cef75` and the work order is
[`backlog.yaml`](backlog.yaml). Architecture approval permits implementation
and reviewed integration into the dedicated branch. It grants no scientific
or publication approval.

## Structural components and geometry

`edh.components.inventory(path, *, max_members=10000, max_expanded_bytes=...)`
returns a list of typed, immutable component entries in original order.
Entries carry `member` (exact archive name, `None` for direct content),
`occurrence` (one-based occurrence of the same name), `sheet` (raw name or
`None`), `sheet_ordinal` (one-based or `None`), `role`, and `status`. Use
`inventory_only`, `unsupported`, `unreadable` where appropriate: listing
does not imply extraction. A ZIP workbook emits both a member and its sheets.
XLSX uses workbook declaration/relationships and visibility; ODS uses
spreadsheet table order. Retain blank/hidden/index sheets as listed. Treat
formatted-but-empty, notes, formulas and their caches as structural cell
evidence only; preserve locators and distinguish no cache from a numeric zero.
Require explicit member/expanded limits before reading nested entries, no
extract-to-path operation, and no disk writes. Unknown fields remain null.
Physical enumeration is independent of historical WS1 profile sidecars. Keep
the old profiler and CLI behaviour until their migration is tested.

`edh.profile.profile_geojson` returns deterministic native bounds
(per axis, excluding non-finite or invalid positions), per-feature geometry
type and null counts, and property null counts over the **entire** feature
population. Bounds include nested GeometryCollections. Coverage exports
keep each member's bounds and CRS separate. These checks do not resolve a
CRS or create a geographic assertion from coordinates. SHP/SHX/DBF validators
report explicit file shape/length, index offset, record/deletion and CRS
evidence; do not silently repair or count a DBF and SHP as two objects.
Geometry topology and interpretation of `.prj`/`.cpg` require their own
toolchain and run manifest; header byte checks alone do not claim validity.

## Frozen internal atlas

Input evidence is supplied separately from output and selected by a sealed
manifest. For the first version, seal only the verified metadata artifacts
required by the atlas, using a per-file SHA-256, byte length, safe basename and
versioned manifest. Check bytes before parsing, and fail closed on missing,
duplicate, malformed or changed input. The first prototype uses the existing
23-file WS2 replay and exact source revisions. It does not copy data or read
operator logs. Profiles and publisher assertions remain labelled as of the
pin. Full raw/sidecar sealing, bound adapter environments and durable release
promotion remain separately tracked within `SEAL`.

The atlas JSON is internal and has `schema_version`, `source_cut`, `summary`,
and a stable, ID-sorted `datasets` list. Discovery entries need neither a
release nor a snapshot. Every dataset may carry family ID, original publisher
label, domain, kind and grain, source landing URL, access status, catalogue
geographic/temporal declarations, and limited release-scoped audit
geography claims with explicit basis. Keep parsed temporal extrema by
snapshot/member, field, role and precision. No observed geographic bounds
are inferred from declared place labels. Put source selection/version,
retrieval date, verification scope, provenance reference, separately
accounted profile/inventory scope and known limitations/review IDs on the
record. `rights_evidence` remains a claim; disclosure state is fail-closed.
Unmatched or inconsistent refs cause build failure; missing optional evidence
becomes `null` or an explicit absence state. Order facts deterministically.
Unscoped relationship rows are excluded; their historical statistics remain
separate evidence. A public release cannot load this internal JSON directly.
Repository `verification.json` provides the frozen baseline; use WS2 paths
and file-scoped pins defined in the integration record, not today's queue
count or source availability.

## Synthetic public view

UI may use synthetic content only until the publication gate. Input is a
selected release envelope `{schema_version: 1, product_release: <id>, data:
[...], provenance: [...], limitations: [...]}`. Initial dataset cards consume
the explicit flat subset `id`, `title`, `publisher`, `family_id`, `domain`,
`product_kind`, `availability`, `declared_geography`, `declared_period`,
`observed_period`, `profiling_status`, `publication_state`, and `source_url`;
nullable fields display an explanation rather than invented values. No shared
data files or runtime publisher requests. Start with an Italian-first text
table/filter over inline synthetic fixtures, plain-text rendering of source
fields, a source link restricted to HTTP(S), and explicit
unknown/partial/restricted modes. A JSON projection for approved public
content is a later handoff from `PUBLISH`.

## Decision and approval boundaries

The review queue is independent of typed catalogue metadata. At review time
22 requests are pending; no software derives approval from prose, a hash,
absence of a rejection, a processing status or a licence label. Production
serving, exact profile/geometry disclosure and numeric scientific
interpretations require separate named decisions.
