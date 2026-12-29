# WS3 — Environmental Data Hub architecture review

**Working technical baseline approved.** Deliver the coverage and provenance atlas first, then municipality and GRINS station profiles and source-term discovery. The first public release should explain what is in the archive and what each source supports. Quantitative comparisons, trends that rely on scientific interpretation, and regulatory conclusions require separate review. Composite pollution scores are outside the platform scope.

Resume from [implementation status and handoff](implementation-status.md) on `integration/ws2-evidence`.

- [Independent review of WS1 and WS2](review.md): what replay confirmed, where the audit overreaches, and what's missing.
- [WS2 integration and P0 corrections](integration.md): disposition of the 48 changed files, merge gates and correction contracts.
- [Data architecture and technology decisions](architecture.md): storage, lineage, release boundaries and publication rules.
- [Vertical slices and public interface](products.md): pinned inputs, record grains, endpoints, screen states and acceptance checks.
- [Expert consultation plan](consultation.md): scoped decisions, test cases and blocked features; see also the [methodology queue](../../decisions/methodology.yaml).
- [Implementation backlog](backlog.yaml): dependency graph, scope, owners, acceptance evidence and global role assignments.
- [Agent configuration and migration record](agent-configuration.md): global role definitions, EDH permission narrowings, verification evidence and retired local definitions.
- [Verification receipt](verification.json): executed checks and limits.
- [Municipality Explorer receipt](municipality-explorer-receipt.json): internal
  query/API/browser acceptance, review corrections and acquisition leads.
- [Station Explorer receipt](station-explorer-receipt.json): GRINS sealed build,
  availability/registry acceptance, review corrections and documentation limits.
- [Substance & Parameter Explorer receipt](terms-explorer-receipt.json): source-term
  index, CAS/vocabulary boundaries, acceptance and review corrections.
- [Methodology interface and platform receipt](methodology-platform-receipt.json):
  read-only consultation interface, prepared examples, integrated navigation,
  review corrections and documentary findings.
- [First implementation contracts](implementation-contract.md) and
  [pinned atlas input index](atlas-inputs.json): approved implementation
  boundary and exact metadata inputs, with source blobs kept on the WS2 ref.

Review against WS1 `98d84eddb6f2394a3be406fc0df9aa1a85c7ad1e` and WS2 `f2c824fc23379c754d70a1116d46fa1ddbb1e283`. WS2 paths refer to that commit; obtain them locally with `git show <commit>:<path>`. The WS3 planning branch is based directly on WS1; implementation is reviewed on the dedicated integration branch. Prioritise fixes by the claim they gate: unknown acquisition completeness can coexist with a metadata-only listing; no slice may show an unverified claim as complete, equivalent or approved.
