# Cosa ci circonda? — brand architecture

Internal working note for the public identity prepared on branch
`citizen/immersive-experience`. The domain is not live and publication remains
`withheld`; this document prepares naming and configuration only.

## Public identity strings

- **Display name:** Cosa ci circonda?
- **Domain:** cosacicirconda.it (bare domain; no URL is activated or served)
- **Primary tagline:** Cosa respiriamo. Cosa beviamo. Cosa mangiamo.
- **Supporting description:** Esplora l'ambiente italiano attraverso i dati.
- **Technical attribution:** Powered by Environmental Data Hub
- **Tone:** curiosity, transparency, scientific accuracy and independent
  access. No alarmist wording and no implication that an observation is
  pollution or a health risk.

## Brand architecture

- **Environmental Data Hub** — technical infrastructure: data acquisition,
  processing, provenance and scientific methodology. Repository, package
  (`edh`), worktree, branch (`citizen/immersive-experience`), backend module/API
  and internal identifier names remain unchanged. Internal identifiers such as
  `TerraCharts`, `TerraCartography` and `TerraShareCard` are not renamed.
- **CosaCiCirconda.it / Cosa ci circonda? (cosacicirconda.it)** — the public
  multidisciplinary environmental platform and citizen-facing exploration layer
  over the Environmental Data Hub. It shows what sources declare with period,
  limits and provenance, without turning observations into judgements or risk
  scores.
- **AcquePulite.it** — a separate, existing specialist water project. It is
  unchanged (read-only upstream reference during Phase 1) and is a potential
  future Environmental Data Hub-powered project; this branch does not modify,
  rename or deploy it.

## Visual identity

- **Wordmark:** typographic header lockup `Cosa ci` / `circonda` with an
  intentional accent-coloured `?` (`.brand-word-part`, `.brand-word-accent`),
  retaining the existing circular sun/wave brand mark. Desktop uses a single
  line at 19.5px Newsreader; at <=430px it becomes a compact two-line lockup
  (font 12.5px, mark 28px) and remains visible at 390px and 360px without
  hiding `.brand-word` (11.5px/26px at <=390px, 11px/24px at <=360px). A compact
  two-line transition is also kept at 431–560px so the longer wordmark does not
  collide with the 46px tablet controls. Brand button touch target stays
  >=44px. Local Manrope/Newsreader fonts only.
- **Favicon:** preliminary typographic question-mark favicon,
  `web/citizen/favicon.svg`: green-deep (`#14483a`) rounded square, cream
  (`#fbf8f2`) question-mark stroke and accent (`#f2b28d`) dot; deterministic
  SVG shapes, no script/image/href or external URL.
- **Manifest:** `web/citizen/manifest.webmanifest` (Italian, `name`/
  `short_name` "Cosa ci circonda?", `lang: it`, `dir: ltr`, `start_url: ./`,
  `scope: ./`, `display: standalone`, theme `#cfe2e4`, background `#fbf8f2`,
  local `favicon.svg` icon). Served locally with
  `application/manifest+json; charset=utf-8`.
- **Share card:** canvas brand `Cosa ci circonda` in `CARD_INK` plus `?` in
  `CARD_ACCENT`, "Powered by Environmental Data Hub" at top right, internal and
  local-preview badges in the footer, default filename
  `cosacicirconda-anteprima.png`. The HTML fallback preview and info modal
  ("Identità e progetto") carry the same identity and distinctions.
- **Loading overlay:** transient "Cosa ci circonda?" title with the tagline as a
  subtle line; no permanent tagline bar and the map-first layout is unchanged.

## Publication, domain and historical records

- `cosacicirconda.it` is a prepared future domain. No DNS, certificate,
  deployment, public serving or data release is configured or authorised by this
  repository state. Visibility is `internal_only`; publication state is
  `withheld`.
- Existing scientific, licensing and 22-question methodology gates remain
  unchanged and are not approved by agents.
- Historical records (`docs/citizen/acceptance.json`,
  `docs/citizen/methodology-evidence.md`, milestone docs such as
  `data-contract.md`, `design-comparison.md`, `geographic-validation.md`,
  `cartography.md`, `implementation-matrix.md`, `docs/ws3/*`) keep the previous
  name "Terra Italia" and are not rewritten.

## Configurable future public base URL

- **Server configuration:** `EDH_CITIZEN_PUBLIC_BASE_URL` environment variable,
  optional `--public-base-url` CLI argument, or
  `create_server(..., public_base_url=None)` in `src/edh/citizen_api.py`. When
  the parameter is `None`, the environment variable is read; when unset,
  `public_base_url` is `null` and localhost behavior is unchanged.
- **Validation/normalization:** explicit values must use `http` or `https`;
  `https` is required unless the host is `localhost`, `127.0.0.1` or `::1`;
  credentials, query, fragment, control characters, whitespace, backslashes and
  dot path segments are rejected; a host is required and the path is normalized
  with a trailing slash. Invalid values raise `ValueError` (server `main`
  returns exit code 2). No default public URL is set.
- **Endpoint:** same-origin `GET`/`HEAD /app-config.json`, `no-store` plus the
  existing security headers, `application/json; charset=utf-8`, deterministic
  sorted JSON with `schema_version: 1`, `brand` (`display_name`, `domain`,
  `tagline`, `description`, `attribution`), `public_base_url` (null or
  normalized), `visibility: "internal_only"` and `publication_state:
  "withheld"`. It reads no archive or external path and exposes no secrets.
- **Frontend:** `citizen.js` fetches `/app-config.json` through the existing
  single `fetchJson` helper with a graceful null fallback. `buildShareUrl()`
  uses the configured base only when explicitly supplied; otherwise it keeps
  the exact local fallback
  `String(window.location.origin) + String(window.location.pathname)`. When
  unset, the share modal keeps its exact local-preview warning ("non sono un
  indirizzo pubblico", "non vanno diffusi"); when configured, it shows a
  truthful internal-preview note and does not make withheld data public.
