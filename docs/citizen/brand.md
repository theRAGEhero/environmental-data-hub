# CosaCiCirconda.it (cosacicirconda.it) — brand architecture

Internal working note for the public identity prepared on branch
`citizen/immersive-experience`. The domain is not live and publication remains
`withheld`; this document prepares naming, visual identity and configuration
only.

## Public identity strings

- **Display name:** CosaCiCirconda.it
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
  `TerraCharts`, `TerraCartography`, `TerraShareCard` and `TIContent` are not
  renamed.
- **CosaCiCirconda.it (cosacicirconda.it)** — the public multidisciplinary
  environmental platform and citizen-facing exploration layer over the
  Environmental Data Hub. It shows what sources declare with period, limits and
  provenance, without turning observations into judgements or risk scores.
- **AcquePulite.it** — a separate, existing specialist water project. It is
  unchanged (read-only upstream reference during Phase 1) and is a potential
  future Environmental Data Hub-powered project; this branch does not modify,
  rename or deploy it.

## Visual identity

### Supplied symbol and provenance

- **Owner-provided source:** owner filename `cosacicircondalogo.png`, preserved
  byte-exactly in the repository as
  `docs/citizen/assets/cosacicircondalogo-source.png` (preserved copy; the
  original external owner path is not recorded).
- **Source facts:** PNG, 1312×1199, RGBA with transparent background (alpha
  bounding box `33,35,1210,1150`), SHA-256
  `1204e5a7d54b742ff4c7253f5954af6bcfa9752941d79a8ed913b5f1320488fc`.
- **No genuine SVG supplied:** the owner supplied a raster PNG, not a vector
  source. The web derivatives are transparent PNG reductions prepared from that
  PNG; no auto-traced, reconstructed or "fake" SVG is created, and the symbol
  artwork is not redesigned or recoloured. The earlier preliminary
  typographic `web/citizen/favicon.svg` has been removed.

### Web asset derivatives

| File (under `web/citizen/assets/`) | Dimensions | Format | Background | Use |
|---|---|---|---|---|
| `cosacicirconda-symbol.png` | 540×512 | PNG RGBA | transparent | trimmed symbol for header, loading overlay, share-modal fallback and canvas share card |
| `favicon-32.png` | 32×32 | PNG RGBA | transparent | browser favicon |
| `apple-touch-icon.png` | 180×180 | PNG RGBA | transparent | `apple-touch-icon` |
| `icon-192.png` | 192×192 | PNG RGBA | transparent | PWA manifest icon (`purpose: any`) |
| `icon-512.png` | 512×512 | PNG RGBA | transparent | PWA manifest icon (`purpose: any`) |
| `icon-maskable-512.png` | 512×512 | PNG RGB | full-bleed `#fbf8f2` brand paper; symbol centred inside the PWA safe zone | PWA manifest maskable icon (`purpose: maskable`) |

These six PNG files are the only binary brand assets shipped in the frontend.
The read-only server exposes them through exact allowlisted routes under
`/assets/...` with `image/png`; the old `/favicon.svg` route is removed and no
directory listing is added.

### Live HTML wordmark and brand mark

- **Wordmark:** live HTML text only, never baked into images:
  `<span class="brand-word"><span class="brand-word-part">CosaCi</span><span class="brand-word-part">Circonda<span class="brand-word-accent">.it</span></span></span>`.
  Desktop renders a single line `CosaCiCirconda.it` (`.brand-word` uses `gap: 0`
  so the two spans touch; `.brand-word-accent` colours the `.it` accent) at
  19.5px Newsreader. At <=430px it becomes a compact two-line lockup
  (`CosaCi` / `Circonda.it`) and the two-line transition is kept at 431–560px so
  the longer wordmark does not collide with tablet controls. It remains visible
  without overflow at 360px and 390px, and the brand button touch target stays
  >=44px. Local Manrope/Newsreader fonts only.
- **Brand mark:** the supplied symbol is rendered as
  `<img src="assets/cosacicirconda-symbol.png" alt="" aria-hidden="true">`
  (decorative, adjacent live text names the brand) in the header, loading
  overlay and share-modal fallback. `.brand-mark`, `.brand-mark--large` and
  `.brand-mark--share` size the image with `object-fit: contain`, without a
  circular clip or background, and use a subtle CSS drop-shadow to keep the
  unmodified transparent artwork legible on light and dark themes. The 16:9
  share preview image is scoped as `.share-card-media > img` (`object-fit:
  cover`) so it does not override the nested fallback `.brand-mark img`
  (`object-fit: contain`). The obsolete circular sun/wave brand mark SVG and
  its `.brand-disc`, `.brand-sun` and `.brand-wave` rules are removed.
- **Metadata and shell strings:** display name `CosaCiCirconda.it` is used in
  the accessible brand-button label, loading overlay, info modal ("Identità e
  progetto" + lede + eyebrow), share modal brand text/title, `<noscript>`,
  `<title>`, `application-name`, `apple-mobile-web-app-title`, `og:site_name`,
  `og:title`, `og:description`, `twitter:title` and `twitter:description`.
  The tagline, supporting description and attribution remain exactly as listed
  above.

### Favicon and PWA manifest

- `web/citizen/index.html` links the local PNG favicon (`assets/favicon-32.png`,
  32×32, `image/png`), `apple-touch-icon` (`assets/apple-touch-icon.png`,
  180×180) and optional 192×192 PNG icon; the manifest link is unchanged.
- `web/citizen/manifest.webmanifest` keeps Italian (`lang: it`, `dir: ltr`),
  `start_url: ./`, `scope: ./`, `display: standalone`, background `#fbf8f2` and
  theme `#cfe2e4`. `name` and `short_name` are `CosaCiCirconda.it`; the
  description preserves the tagline
  `Esplora l'ambiente italiano attraverso i dati. Cosa respiriamo. Cosa beviamo. Cosa mangiamo.`.
  Icons are local `assets/icon-192.png` (192×192, `image/png`, `any`),
  `assets/icon-512.png` (512×512, `image/png`, `any`) and
  `assets/icon-maskable-512.png` (512×512, `image/png`, `maskable`). No
  external URLs are used. The manifest is served locally with
  `application/manifest+json; charset=utf-8`.

### Share card

- **Canvas share card (`web/citizen/share-card.js`):** preloads the local
  `assets/cosacicirconda-symbol.png` at module load with `new Image()` guarded
  for non-browser/test environments, and draws it in the top-left brand lockup
  with `ctx.drawImage` (approximately 36px, aspect-preserving) instead of the
  former drawn circle/sun/wave shapes. The module exposes `whenSymbolReady()`
  (resolving `true` on load or `false` on error/unavailable, never hanging) and
  `renderShareCard()` reports `symbolDrawn`. In the share modal, the preview
  rerenders automatically when the symbol finishes loading while the modal is
  still open (guarded against closed modals and stale renders), and the
  download action awaits symbol readiness and rerenders before downloading so a
  symbol-less cached preview is not reused. The wordmark is canvas text:
  `CosaCiCirconda` in `CARD_INK` followed by `.it` in `CARD_ACCENT`. "Powered
  by Environmental Data Hub" remains top-right; internal/local-preview badges
  and footer, map snapshot or drawn fallback, geographic plate/attribution,
  uncertainty qualification, default title `CosaCiCirconda.it` and filename
  `cosacicirconda-anteprima.png` are preserved. The same-origin local image
  does not taint the canvas, no external request is made, and export still
  succeeds without the symbol if the image is unavailable or errors.
- **HTML share-modal fallback:** the preview fallback shows the symbol `<img>`
  with live text `CosaCiCirconda.it` in the share-brand line (with the internal
  badge) and the `share-card-title` heading; the info modal
  ("Identità e progetto") carries the same identity and distinctions.

### Loading overlay

- Transient `CosaCiCirconda.it` title with the supplied symbol above it and the
  tagline as a subtle line; no permanent tagline bar and the map-first layout
  is unchanged.

### Limitations

- Only raster PNG derivatives exist because no genuine vector SVG was supplied;
  creating an auto-traced or synthetic SVG was deliberately avoided.
- The transparent `apple-touch-icon.png` is an accepted, documented limitation
  per the owner request for transparent derivatives plus a maskable variant;
  platforms such as iOS may composite transparency on their own background.
  The maskable PWA icon uses a full-bleed `#fbf8f2` paper background and a
  safe-zone-centred symbol.
- On dark themes the symbol relies on its own artwork colours plus a subtle CSS
  drop-shadow; the artwork itself is unmodified.
- Canvas share-card export draws the symbol once the preloaded local image has
  finished loading; the open preview rerenders when readiness resolves and the
  download action awaits readiness/rerenders before downloading. If the image
  is unavailable or errors (readiness resolves `false`), the card is still
  exported with the brand wordmark and the remaining layout without the symbol.

## Publication, domain and historical records

- `cosacicirconda.it` is a prepared future domain. No DNS, certificate,
  deployment, public serving or data release is configured or authorised by this
  repository state. Visibility is `internal_only`; publication state is
  `withheld`.
- Existing scientific, licensing and 22-question methodology gates remain
  unchanged and are not approved by agents.
- The current visual identity pass is recorded in
  `docs/citizen/visual-identity-receipt.json`. Historical records are preserved
  and not rewritten: `docs/citizen/rebranding-receipt.json` retains the previous
  identity "Cosa ci circonda?", while `docs/citizen/acceptance.json`,
  `docs/citizen/methodology-evidence.md`, milestone docs such as
  `data-contract.md`, `design-comparison.md`, `geographic-validation.md`,
  `cartography.md`, `implementation-matrix.md` and `docs/ws3/*` keep their
  historical "Terra Italia" records.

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
