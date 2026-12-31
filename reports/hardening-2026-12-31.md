# Technical hardening — 2026-12-31

**Branch:** `main` (starting HEAD `f942b82e6c628afa17d12bcec18ca0b284e4e850`).
**Status:** uncommitted working-tree changes; internal technical hardening only.
No `decisions/methodology.yaml` change, no raw/profile storage edits, no
AcquePulite code or file changes, and no permission/configuration changes.
Existing external profiles and reports were read read-only as evidence.

## Baseline

```text
$ PYTHONPATH=src .venv/bin/python -m pytest -q
56 passed in 8.30s
```

## Finding 1 — P1 local import storage budget double-count

### Before-state reproduction

A synthetic local import used a 38-byte JSON source and `cap=38` (exactly the
source size). The old implementation copied the source into staging and then
charged the staged copy again in `check_space`, so it failed and called the
copier before failing:

```text
cap=source_size=38:
RESULT: error -> ValueError operation needs 38 additional bytes; budget available: 0
copy_calls=1
staging left behind: .../storage/staging/fixture-recovered
```

### Changes

- `src/edh/importing.py`:
  - Added `bounded_copy(reader, writer, expected_size, chunk_size=...)`, which
    writes at most `expected_size` bytes and raises on a shorter source or on
    extra bytes beyond the bound.
  - Reviewer follow-up: `import_snapshot` now hashes the source bytes and verifies
    an existing destination snapshot or equivalent duplicate **before** any
    staging, copy or capacity charge. `check_space(root, source_size, cap)` runs
    only on the path that creates staged bytes; expected-SHA, provenance, integrity
    and logging checks are preserved. Staging parent directories are cleaned when
    empty.
  - Second re-review follow-up: reuse hashing uses `guarded_source_digest`: one
    source open, captured fstat identity (`dev`, `ino`, `size`, `mtime_ns`,
    `ctime_ns`, `mode`), exact-size chunked hashing that rejects early EOF and
    extra bytes, plus post-read fd/path stat re-checks. Existing and equivalent
    reused payloads are validated with the same `validate_payload`/JSON/records
    checks as new imports; source identity is re-checked before any reuse log,
    and rejected reuse writes no log.
  - New snapshots still use `bounded_copy`; a staged-byte digest check rejects
    source changes during copy. Over-budget imports fail before staging exists and
    before any copier runs.
- `tests/test_local_import.py`:
  - Added regression proving `cap == source_size` succeeds for a new snapshot.
  - Added test proving over-budget fails before staging or any copier call.
  - Added tests proving `bounded_copy` rejects source growth and truncation
    while preserving the bounded written prefix.
  - Added reviewer regression tests:
    `test_import_reuses_existing_snapshot_with_restrictive_cap_without_copy` and
    `test_import_reuses_equivalent_duplicate_with_restrictive_cap_without_copy`
    (cap=1, one snapshot, no staging leftovers, no bounded-copy call, reuse log
    entries preserved).
  - Second re-review regression tests: guarded source hashing rejects growth and
    truncation; source growth/truncation on both existing-snapshot and
    equivalent-duplicate reuse paths raises with no reuse log; source identity
    mutation after hashing is rejected before logging; an existing snapshot with
    matching bytes/hash but invalid current JSON/records payload is rejected on
    both reuse paths.

### After-state verification

```text
cap_equal_source_size: success, size_bytes=38
over_budget: operation needs 38 additional bytes; budget available: 37; staging_exists=False
bounded_copy_oversize: source file grew beyond expected size: expected 4 bytes
reimport existing snapshot, cap=1: same manifest, 1 snapshot, bounded_copy calls=0,
  staging absent, log status reused
reimport equivalent duplicate (version v2), cap=1: first manifest returned, 1 snapshot,
  bounded_copy calls=0, staging absent, log status equivalent_duplicate_reused
guarded hash growth/truncation: ValueError (grew/truncated); reuse mutation on both
  existing + equivalent paths: ValueError, no new/reuse log
reuse invalid current payload (records non-list): ValueError, no reuse log
```

Relevant tests: `tests/test_local_import.py` (including
`test_import_cap_equal_to_source_size_succeeds_after_preflight_fix`,
`test_import_over_budget_fails_before_staging_or_copy`,
`test_bounded_copy_rejects_source_exceeding_bound_and_truncation`,
`test_import_reuses_existing_snapshot_with_restrictive_cap_without_copy`,
`test_import_reuses_equivalent_duplicate_with_restrictive_cap_without_copy`).

## Finding 2 — P1 JSON-stat explicit null vs omitted missingness

### Before-state reproduction

Synthetic JSON-stat 1-D grid, size 3, `value={"0":1.0,"1":null}`,
`status={"2":"e"}` (explicit null at cell 1, status-only/omitted value at cell
2):

```text
sparse map: {'record_count': 3, 'grid_cells': 3, 'missing_cells': 1,
             'explicit_null_cells': None, 'omitted_cells': None}
observed_value_cells=1 status_only_cells=1
```

Dense `value=[1.0, null]`, size 2:

```text
dense array: {'record_count': 2, 'grid_cells': 2, 'missing_cells': 0,
              'explicit_null_cells': None, 'omitted_cells': None}
observed_value_cells=1
```

The existing `test_jsonstat_linear_index_decode_and_duplicate_detection` also
expected `missing_cells == 0` despite an explicit null in `value["3"]`.

### Changes

- `src/edh/profile.py` (`profile_jsonstat`):
  - Added top-level `explicit_null_cells`, `omitted_cells`, and
    `missing_cells = explicit_null_cells + omitted_cells`.
  - Preserved `record_count`/rows for present entries, explicit-null entries
    and status-only cells; `observed_value_cells` in
    `documented_field_checks` remains the non-null count.
  - Updated the Eurostat interpretation text to state that omitted and
    explicit-null cells are both missing, not zero.
- `tests/test_json_profile.py`:
  - Updated the old explicit-null expectation.
  - Added sparse-map, dense-array, short-dense-array, explicit-null,
    omitted-cell and status-only regression coverage.
- `docs/sprint-preview-contracts.yaml`: updated Eurostat key note for explicit
  null and omitted cells.

### After-state verification

```text
sparse map with size 4: record_count=3 grid_cells=4
explicit_null_cells=1 omitted_cells=2 missing_cells=3
observed_value_cells=1 status_only_cells=1
```

## Finding 3 — P1 POS preview contract and wide-schema validation

### Before-state reproduction

Contract vs real POS 2025 profile (read-only external profile, 20 columns):

```text
contract grain = municipality x age x sex x marital status (...)
contract source_ids = ['Codice comune', 'Età', 'Sesso', 'Stato civile']
contract has source_columns? False
actual profile columns (20) = [Codice comune, Comune, Età, Celibi, ..., Totale]
Sesso/Stato civile present? False False
actual POS documented_field_checks = {}
```

### Changes

- `docs/sprint-preview-contracts.yaml`:
  - POS contract now declares `source_layout: wide`, the exact 20
    `source_columns`, corrected `source_ids: [Codice comune, Età]`, and a grain
    of municipality x age with wide sex/marital-status columns.
  - Added `normalised_dimensions`, `normalisation_note`,
    `totals_columns: [Totale maschi, Totale femmine, Totale]`,
    `detail_columns`/`marital_status_columns` (14 non-total detail columns),
    `double_counting_warning`, `suppression_columns` (six marital-status
    columns) and `suppression_handling` (statistical-secrecy nulls are
    missing/combined, never zero; preserve null).
- `src/edh/profile.py`:
  - Added POS schema constants and `pos_field_checks` for dataset IDs starting
    `istat-popolazione-residente-comuni-`.
  - Validates the exact ordered 20-column wide schema and raises a clear
    `POS source schema drift` error on missing/unexpected/reordered columns.
  - Reports `source_layout`, `source_columns`, `source_ids`,
    `normalised_dimensions`, detail/marital/totals columns, aggregate `Età=999`
    row count, suppression column list and per-column suppression null counts.
  - Added POS documentation text to generated profile READMEs.
- `tests/test_sprint_demographics.py`:
  - Synthetic POS fixture test for checks/suppression/aggregate row.
  - Schema-drift tests for renamed/reordered columns.
  - Contract-vs-real-profile test using the external POS profile read-only
    (skips only if the external profile is unavailable; it ran in this
    environment).

### After-state verification

```text
synthetic POS: source_layout=wide source_columns_count=20
totals=['Totale maschi','Totale femmine','Totale'] detail_count=14
eta_999_row_count=1
suppression_null_counts = 1 for each of the six suppression columns
```

Real POS 2025 contract/profile test passed: contract `source_columns` equals
the observed 20 columns, no `Sesso`/`Stato civile` columns exist, and the six
columns with observed nulls (`753,372` nulls each in POS 2025) exactly match
the contract suppression columns.

## Finding 4 — P2 spreadsheet worksheet-level coverage

### Before-state reproduction

Multi-sheet XLSX snapshot (`Data1`, `Data2`):

```text
technical_validation = {'checksum_verified': True,
                        'nonempty_supported_tables': True,
                        'all_files_profiled': True}
member keys present = selected_worksheet, worksheet_count, worksheet_names
member coverage = None; top-level worksheet_coverage = None
```

Multi-table ODS profile (`T1`, `T2`):

```text
profile keys = record_count, all_null_rows, columns, documented_field_checks,
               duplicate_rows_after_first, candidate_single_column_keys
coverage = None; table_count = None
```

### Changes

- `src/edh/profile.py`:
  - `profile_xlsx` adds per-member `profiled_worksheet_count`,
    `unprofiled_worksheet_names`, and `coverage` with `level`, `applicable`,
    `complete`, `total`, `profiled`, `selected`, `unprofiled`, `note`.
  - Reviewer follow-up: XLSX worksheet identity is tracked by declaration index
    and resolved archive path. A broken-relationship fallback profiles the first
    archive worksheet but records `fallback_worksheet_selection=true`,
    `worksheet_mapping_status="unresolved_fallback"`,
    `profiled_worksheet_count=0`, all declared worksheets unprofiled, and
    `coverage.complete=false`, with the fallback path and unresolved mapping
    disclosed. `profiled + len(unprofiled) == total` is maintained.
  - `profile_ods` adds corresponding table metadata (`table_count`,
    `profiled_table_count`, `selected_table`, `table_names`,
    `unprofiled_table_names`, `coverage`) while still selecting only the first
    table.
  - `profile_snapshot` keeps `all_files_profiled` at file/member level and adds
    `technical_validation.file_coverage` and
    `technical_validation.worksheet_coverage` (`applicable`, `complete`,
    `total`, `profiled`, `unprofiled`, `note`). Multi-sheet workbooks have
    `worksheet_coverage.complete=false`; single-sheet/table workbooks true;
    non-workbooks have `applicable=false` and `complete=null`.
  - Added `profile_completeness()`; `write_documentation` now writes
    `profiling_status: partial` whenever applicable worksheet/table coverage is
    incomplete, and exposes machine-readable `file_coverage`,
    `worksheet_coverage`, `file_profiling_complete`,
    `worksheet_coverage_applicable` and `worksheet_coverage_complete` in
    `metadata.yaml`. Generated profile READMEs also note unresolved fallback
    mapping.
  - Second re-review follow-up: `profile_completeness` now fails closed for
    legacy/unknown workbook profiles. If any member is detected as XLSX/ODS via
    format or worksheet/table/selected fields and coverage is missing/unknown,
    it reports `worksheet_coverage_applicable=true`,
    `worksheet_coverage_known=false`, `worksheet_coverage_complete=false`,
    `worksheet_coverage_incomplete=true` and `profiling_status=partial`.
    Non-workbook profiles remain not applicable.
- `src/edh/cli.py`: `catalogue_rows` uses `profile_completeness()`; any partial,
  incomplete or unknown snapshot prevents an unqualified `profiled` dataset
  status even when another snapshot is complete. `report()["datasets_profiled"]`
  now counts only `profiling_status == "profiled"`, and mixed datasets are
  included in `datasets_partially_profiled`.
  - Final verification follow-up: added explicit
    `unprofiled_snapshot_count` for acquired snapshots whose `profile.json` is
    missing. Dataset `profiling_status` is finalized after scanning all
    snapshots: any partial snapshot => `partial`; unprofiled snapshots mixed with
    a complete profile => `partial`; snapshots with no profiles => `not_profiled`;
    only all snapshots completely profiled => `profiled`.
- `tests/test_pilot.py`:
  - Multi-sheet XLSX direct profile and direct snapshot tests.
  - Multi-table ODS profile and snapshot tests.
  - ZIP snapshot containing a multi-sheet XLSX test.
  - Non-workbook CSV snapshot test proving worksheet coverage is not
    applicable.
  - Reviewer regression tests for `metadata.yaml` partial status/coverage
    fields, `catalogue_rows` partial status, and broken-relationship
    single-declared-sheet fallback fail-closed coverage.
  - Second re-review regression tests for legacy XLSX/ODS/no-format workbook
    members without coverage fields, and mixed complete+partial snapshot
    datasets in both snapshot orders (catalogue status partial, one profiled +
    one partial count, report `datasets_partially_profiled=1`,
    `datasets_profiled=0`).
  - Final verification regression tests for complete-profile + manifest-only
    snapshot datasets in both snapshot orders (status partial,
    `unprofiled_snapshot_count=1`, report counts) and manifest-only-only
    dataset (`not_profiled`).

### After-state verification

```text
xlsx: worksheet_count=2 profiled_worksheet_count=1 selected=Data1
      unprofiled=['Data2'] coverage.complete=False total=2 profiled=1
ods:  table_count=2 profiled_table_count=1 selected=T1
      unprofiled=['T2'] coverage.complete=False total=2 profiled=1
multi-sheet metadata.yaml: profiling_status=partial,
      file_coverage.complete=True, worksheet_coverage.complete=False,
      worksheet_coverage.unprofiled=['Data2']
broken single-sheet relationship fallback: selected=first_worksheet,
      profiled_worksheet_count=0, unprofiled=['Sheet1'], total=1,
      coverage.complete=False, mapping_status=unresolved_fallback
legacy two-sheet XLSX profile without coverage: profiling_status=partial,
      worksheet_coverage_applicable=True,
      worksheet_coverage_known=False,
      worksheet_coverage_complete=False,
      worksheet_coverage_incomplete=True
mixed complete+partial snapshots: profiling_status=partial,
      profiled_snapshot_count=1, partial_profile_count=1,
      report datasets_profiled=0, datasets_partially_profiled=1
complete profile + manifest-only snapshot: profiling_status=partial,
      profiled_snapshot_count=1, partial_profile_count=0,
      unprofiled_snapshot_count=1,
      report datasets_profiled=0, datasets_partially_profiled=1
manifest-only snapshot only: profiling_status=not_profiled,
      profiled_snapshot_count=0, partial_profile_count=0,
      unprofiled_snapshot_count=1
```

## Finding 5 — P2 historical geography vintage compatibility

### Before-state reproduction

```text
edh.geography import -> ModuleNotFoundError No module named 'edh.geography'
Dataset has boundary_vintage? False
boundary dataset boundary_vintage=<missing>
POS 2025 contract identifier_vintage=<missing>
POS 2025 contract required_boundary_vintage=<missing>
ISPRA waste 2023 contract identifier_vintage=<missing>
ISPRA waste 2023 contract required_boundary_vintage=<missing>
```

Read-only comparison of the external POS 2025 raw CSV and the 2026-01-01
generalized municipal DBF confirmed the concrete mismatch despite both having
7,896 records: intersection **7,519** codes, **377** codes differing on each
side; POS 2025 uses old Sardinian province prefixes (`090`, `091`, `092`,
`095`, `111`) while the 2026-01-01 boundary uses `112`–`119`. The sprint
demographics report also records the 21 February 2026 code list with **7,894**
municipalities versus **7,896** records in the 1 January 2026 generalized
boundaries, and no 2025/2023 boundary vintage catalogued.

### Changes

- New `src/edh/geography.py`:
  - `normalize_vintage` / `validate_vintage`: deterministic `YYYY`, `YYYY-MM`
    and `YYYY-MM-DD` validation; accepts `date` objects; rejects malformed,
    empty and missing values.
  - `validate_vintage_compatibility` (and `require_*` aliases): requires both
    identifier and boundary vintages and an exact normalized match; on mismatch
    raises a clear error stating that a reviewed crosswalk is required.
  - Reviewer follow-up: added fail-closed municipal entry point
    `validate_municipal_join_vintages` (requires both vintages; `None`/empty
    raises), and contract helper `validate_municipal_preview_contract` (requires
    coherent contract `identifier_vintage`/`required_boundary_vintage`; rejects
    missing fields and rejects declared boundary-dataset vintage mismatches).
  - Second re-review follow-up: `validate_municipal_preview_contract` now
    separates contract metadata coherence from join readiness. It returns
    `contract_metadata_valid: true` with `join_ready: false` and
    `compatible: false` (plus reason) when no verified boundary dataset is
    identified/available or precision is marked unresolved. It returns
    `join_ready: true`/`compatible: true` only for coherent metadata, resolved
    precision, an available identified boundary dataset, and actual
    `boundary_vintage` matching required (and any declared) vintage. Optional
    boundary fields present as null/empty/non-string are rejected instead of
    being treated as absent; declared mismatches still raise.
  - Final verification follow-up: a contract declaring
    `boundary_dataset_id`/`required_boundary_dataset_id` whose boundary dataset
    is not supplied or lacks that ID now returns the explicit non-ready result
    (`contract_metadata_valid=true`, `join_ready=false`, `compatible=false`, and
    reason naming the unavailable dataset) instead of raising. Malformed/missing
    `boundary_vintage` on an available dataset and actual/declared vintage
    mismatches still raise reviewed-crosswalk errors.
  - Reviewer concern: documented and returned explicit precision semantics —
    normalized tokens compare exactly; `YYYY`, `YYYY-MM` and `YYYY-MM-DD` are
    distinct; year-only tokens are never expanded to guessed dates.
- `src/edh/catalog.py`: optional normalized `Dataset.boundary_vintage` field.
- `catalog/datasets/national.yaml`: populated
  `istat-limiti-amministrativi-2026-generalizzati` with
  `boundary_vintage: '2026-01-01'` and added a limitation recording absent
  2025/2023 boundary vintages and crosswalk/human-review requirements.
- `docs/sprint-preview-contracts.yaml`:
  - Added explicit `identifier_vintage` and `required_boundary_vintage` plus
    `vintage_policy`/`vintage_notes` for POS 2025 (`2025-01-01` /
    `2025-01-01`) and ISPRA waste 2023 (`2023` / `2023`).
  - Added top-level `geography_vintage_policy` and concrete mismatch notes
    (POS 2025 vs 2026-01-01; 7,894 code-list municipalities vs 7,896 boundary
    records; changing annual universes; no 2025/2023 boundary vintage;
    unresolved merger/recoding crosswalks requiring human review).
  - Documented enforcement boundary (no municipal join/preview producer on
    main; future code must call the validator and require `join_ready=true`
    with actual boundary validation; contract-only metadata coherence is not
    clearance), exact-token precision rules, and ISPRA 2023 year-only boundary
    precision remains unresolved until a verified candidate exists (no expansion
    to `2023-01-01`). Documented that declared-but-unavailable boundary
    datasets return explicit non-ready results while malformed/mismatched
    declared data raise.
- New `tests/test_geography.py`: matching passes, mismatches fail with
  reviewed-crosswalk error, malformed tokens fail, missing vintage entry-point
  failures, POS 2025 + 2026 boundary rejection at the entry point, contract
  helper missing/mismatch coverage, precision-distinctness tests (year-only vs
  ISO-dated candidates both rejected unless exact), boundary catalogue metadata,
  contract fixture coherence and policy-note assertions.
  - Second re-review tests: current POS/ISPRA contracts return
    `contract_metadata_valid=true`, `join_ready=false`, `compatible=false`;
    verified matching fixture boundary dataset returns `join_ready=true`;
    present null/empty/non-string optional boundary fields are rejected;
    unresolved precision keeps `join_ready=false` even with a matching boundary.

**Honest enforcement status:** validator and contract enforcement are implemented
and tested, but `main` has no municipal join/preview producer at this baseline.
There is no pre-existing join gate or joined output. Future join/preview paths
must explicitly call the validators and require `join_ready=true` (actual
boundary dataset validation), not contract-only metadata clearance.

### After-state verification

```text
boundary_vintage=2026-01-01
matching=compatible True (2025-01-01 / 2025-01-01)
mismatch error=identifier vintage '2025-01-01' is incompatible with boundary
vintage '2026-01-01'; exact normalized token match is required ...
cross-vintage municipal joins require a reviewed crosswalk
malformed error=invalid vintage '2025-13'; expected YYYY, YYYY-MM or YYYY-MM-DD
missing vintage entry point: identifier_vintage is required ... (raises)
POS 2025 identifier + 2026-01-01 boundary at entry point: rejected
year-only vs dated precision candidates (2023/2023-01-01, 2023/2023-01,
  2023-01/2023-01-01): rejected; exact 2023/2023 and dated/dated pass only
current POS/ISPRA contracts without verified boundary dataset:
  contract_metadata_valid=True join_ready=False compatible=False
declared boundary dataset "missing-boundary" with {} / None mapping:
  contract_metadata_valid=True join_ready=False compatible=False, reason names missing-boundary
verified matching fixture boundary dataset: join_ready=True compatible=True
unresolved precision with matching boundary dataset: join_ready=False compatible=False
present null/empty/non-string optional boundary field: raises
available boundary dataset with missing boundary_vintage: raises
declared 2026-01-01 boundary dataset against POS 2025 contract: rejected
```

## Reviewer follow-up dispositions

| Reviewer item | Disposition |
|---|---|
| CONFIRMED — import reuse regression | Fixed: existing and equivalent snapshot reuse now verify and return before staging/copy/capacity charge; regression tests added for restrictive `cap=1`, one snapshot, no staging/copy. |
| CONFIRMED — workbook coverage inconsistency | Fixed: `metadata.yaml` now marks multi-sheet/incomplete coverage as `partial` and exposes `file_coverage`/`worksheet_coverage` plus boolean completeness fields; `cli.catalogue_rows` uses the same completeness logic; XLSX broken-relationship fallback is fail-closed with no contradictory complete=true/unprofiled state; regression tests added. |
| CONFIRMED — geography validator opt-in | Fixed: fail-closed `validate_municipal_join_vintages` entry point and `validate_municipal_preview_contract` helper added/tested, including missing vintage and POS 2025 vs 2026 boundary rejection. Claim narrowed honestly: no municipal join/preview producer exists on main; future code must call the validator; no joined output exists. |
| CONCERN — partial vs full vintage precision | Addressed: precision semantics documented in module/contracts; exact normalized token comparison only; year-only `2023` never expanded to `2023-01-01`; ISPRA boundary precision marked unresolved until a verified candidate exists; year-only vs ISO-dated candidates tested as incompatible unless exact. |

## Second re-review dispositions

| Re-review item | Disposition |
|---|---|
| CONFIRMED — source mutation on import reuse path | Fixed: reuse hashing now uses `guarded_source_digest` (single open, fstat identity capture, exact chunked read rejecting truncation/growth, fd/path identity re-check); existing and equivalent reused payloads receive current `validate_payload` + JSON/records validation; source identity is re-checked before reuse logging; rejected mutation/payload cases log nothing. Regression tests cover growth/truncation on both reuse paths, identity re-check, and invalid existing payload. |
| CONFIRMED — workbook completeness fail-open for legacy/mixed snapshots | Fixed: `profile_completeness` treats missing/unknown workbook coverage as applicable+incomplete (legacy XLSX/ODS detected via format or worksheet/table/selected fields), marks status partial; non-workbook remains not applicable. `catalogue_rows` now keeps dataset status `partial` if any snapshot is partial/incomplete/unknown, and report counts use qualified status. Tests cover legacy two-sheet profiles and mixed complete+partial snapshots in both orders. |
| CONFIRMED — municipal contract validator false clearance | Fixed: contract metadata coherence is separated from join readiness; current POS/ISPRA contracts return `contract_metadata_valid=true`, `join_ready=false`, `compatible=false`. `join_ready=true` requires resolved precision, identified available boundary dataset, and exact actual/required boundary vintage match. Optional boundary fields present null/empty/non-string are rejected; declared mismatches still raise. Docs and report wording now require `join_ready=true`/actual boundary validation; no join gate or joined output exists on main. |

## Final verification dispositions

| Final verification item | Disposition |
|---|---|
| CONFIRMED — manifest-only snapshot can appear fully profiled | Fixed: added `unprofiled_snapshot_count`; `catalogue_rows` counts snapshots without `profile.json` and finalizes status after all snapshots (partial if any partial/any unprofiled mixed with complete; not_profiled if no profiles; profiled only when all snapshots are fully profiled). Report counts follow qualified status. Regression tests cover complete + manifest-only in both orders and manifest-only-only. |
| LOW — declared but unavailable boundary dataset raised | Fixed: coherent contract with declared `boundary_dataset_id`/`required_boundary_dataset_id` not supplied/available now returns explicit `contract_metadata_valid=true`, `join_ready=false`, `compatible=false` with reason naming the unavailable dataset; available dataset missing `boundary_vintage` and vintage mismatches still raise. Docs and tests updated. |

## Final verification commands and results

```text
$ PYTHONPATH=src .venv/bin/python -m pytest -q
157 passed in 11.89s

$ git diff --check
(no output; exit 0)
```

`git status --short` shows only the intended worktree changes; `src/edh/geography.py`,
`tests/test_geography.py` and `reports/hardening-2026-12-31.md` are new files.
No commit was made.

## Files changed

- `src/edh/importing.py`
- `src/edh/profile.py`
- `src/edh/catalog.py`
- `src/edh/cli.py`
- `src/edh/geography.py` (new)
- `docs/sprint-preview-contracts.yaml`
- `catalog/datasets/national.yaml`
- `tests/test_local_import.py`
- `tests/test_json_profile.py`
- `tests/test_sprint_demographics.py`
- `tests/test_pilot.py`
- `tests/test_geography.py` (new)
- `reports/hardening-2026-12-31.md` (new)

## Unresolved limitations and follow-ups

- Existing external `profile.json` files were not rewritten (storage is
  read-only for this workstream). New POS `documented_field_checks` and new
  spreadsheet coverage fields/notes appear on future profiler runs; the
  contract-vs-real-profile test compares the contract against the existing
  read-only POS profile columns/null counts. Legacy workbook profiles without
  `worksheet_coverage` now fail closed as applicable+incomplete and partial;
  non-workbook profiles remain not applicable. Acquired snapshots with no
  `profile.json` are counted as `unprofiled_snapshot_count` and prevent an
  unqualified profiled dataset status.
- Spreadsheet profiling still materializes only the first non-index XLSX
  worksheet and first ODS table. Coverage metadata now explicitly discloses
  incomplete worksheet/table coverage and broken declared-relationship
  fallbacks; it does not add full-workbook profiling or expand
  `all_files_profiled` beyond file/member semantics.
- No 2025 or 2023 municipal boundary vintage is catalogued, and no merger or
  recoding crosswalk is implemented. The validator and contract helper fail
  closed on missing/malformed/mismatched metadata and return explicit
  non-ready results for unresolved or declared-but-unavailable boundary
  datasets, but main has no municipal join/preview producer or existing join
  gate, so no actual joined output exists. Future join/preview paths must call
  the validators and require `join_ready=true` with actual boundary validation;
  ISPRA 2023 boundary precision remains unresolved until a verified boundary
  candidate exists (methodology decisions were not touched).
- No publication clearance or scientific interpretation is implied by these
  technical checks.
