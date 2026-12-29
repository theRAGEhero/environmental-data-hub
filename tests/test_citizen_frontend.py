"""Static acceptance checks for the Terra Italia v2 citizen frontend.

These tests inspect the shipped files only: no browser, no network and no
server are required. They guard the local-only asset contract, basemap and
label overlay contract, strict single-layer visibility, lazy loading and
selectors, the new layer kinds, non-geographic dashboards, citizen wording,
mobile bottom-sheet CSS and the safety of the client script.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = REPO_ROOT / "web" / "citizen"
HTML_PATH = WEB_DIR / "index.html"
CSS_PATH = WEB_DIR / "citizen.css"
JS_PATH = WEB_DIR / "citizen.js"
FAVICON_PATH = WEB_DIR / "favicon.svg"

ALLOWED_TECHNICAL_URL = "http://127.0.0.1:8868/platform/index.html"


class _ShellParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.ids: set[str] = set()
        self.text_chunks: list[str] = []
        self.script_inline: list[str] = []
        self._in_script = False
        self._script_has_src = False
        self._script_buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = {name.lower(): value for name, value in attrs}
        self.tags.append((tag.lower(), attributes))
        if "id" in attributes and attributes["id"]:
            self.ids.add(attributes["id"])
        if tag.lower() == "script":
            self._in_script = True
            self._script_has_src = "src" in attributes and bool(attributes["src"])
            self._script_buffer = []

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self._in_script:
            if not self._script_has_src:
                self.script_inline.append("".join(self._script_buffer).strip())
            self._in_script = False
            self._script_buffer = []

    def handle_data(self, data):
        if self._in_script:
            self._script_buffer.append(data)
        else:
            self.text_chunks.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.text_chunks).split())


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def html_text() -> str:
    return _read(HTML_PATH)


@pytest.fixture(scope="module")
def css_text() -> str:
    return _read(CSS_PATH)


@pytest.fixture(scope="module")
def js_text() -> str:
    return _read(JS_PATH)


@pytest.fixture(scope="module")
def shell() -> _ShellParser:
    parser = _ShellParser()
    parser.feed(_read(HTML_PATH))
    parser.close()
    return parser


# ---------------------------------------------------------------------------
# Local assets, CSP and HTML safety
# ---------------------------------------------------------------------------


def test_required_files_exist_and_are_local_assets():
    for relative in (
        "index.html",
        "citizen.css",
        "citizen.js",
        "favicon.svg",
        "vendor/maplibre-gl.js",
        "vendor/maplibre-gl.css",
        "fonts/manrope-latin-wght-normal.woff2",
        "fonts/newsreader-latin-wght-normal.woff2",
    ):
        path = WEB_DIR / relative
        assert path.is_file(), relative
        assert path.stat().st_size > 0, relative
    assert (WEB_DIR / "vendor/maplibre-gl.js").stat().st_size > 100_000
    assert (WEB_DIR / "fonts/manrope-latin-wght-normal.woff2").read_bytes()[:4] == b"wOF2"
    assert (WEB_DIR / "fonts/newsreader-latin-wght-normal.woff2").read_bytes()[:4] == b"wOF2"


def test_html_references_only_local_assets(shell):
    referenced = []
    for tag, attrs in shell.tags:
        if tag == "link":
            href = attrs.get("href")
            assert href, f"link without href: {attrs}"
            referenced.append(href)
            assert not re.match(r"^(?:https?:)?//", href), href
            target = (WEB_DIR / href).resolve()
            assert target.is_file(), f"missing local asset: {href}"
        if tag == "script":
            assert "src" in attrs and attrs["src"], "scripts must be external files, not inline"
            src = attrs["src"]
            referenced.append(src)
            assert not re.match(r"^(?:https?:)?//", src), src
            assert (WEB_DIR / src).resolve().is_file(), f"missing local script: {src}"
        if tag == "img":
            assert "src" not in attrs, "shell images are rendered by script from same-origin data"
    assert "vendor/maplibre-gl.css" in referenced
    assert "vendor/maplibre-gl.js" in referenced
    assert "citizen.css" in referenced
    assert "citizen.js" in referenced
    assert "favicon.svg" in referenced
    assert shell.script_inline == []


def test_html_has_no_inline_handlers_or_style_attributes(shell):
    for tag, attrs in shell.tags:
        for name in attrs:
            assert not name.startswith("on"), f"inline handler on <{tag}>: {name}"
            assert name != "style", f"inline style on <{tag}>"
        if tag == "style":
            pytest.fail("inline <style> block found; styles belong in citizen.css")


def test_html_external_urls_limited_to_local_technical_platform(shell, html_text):
    urls = set(re.findall(r"https?://[^\s\"'<>]+", html_text))
    assert urls == {ALLOWED_TECHNICAL_URL}, urls
    links = [attrs for tag, attrs in shell.tags if tag == "a" and attrs.get("href") == ALLOWED_TECHNICAL_URL]
    assert len(links) == 1
    link = links[0]
    assert link.get("target") == "_blank"
    rel_tokens = (link.get("rel") or "").split()
    assert "noopener" in rel_tokens
    assert "noreferrer" in rel_tokens


def test_html_shell_contains_required_structure(shell, html_text):
    assert re.search(r'<html[^>]+lang="it"', html_text)
    assert re.search(r'<meta[^>]+name="viewport"', html_text)
    assert "Terra Italia" in html_text
    assert "maplibre" not in html_text.lower() or "vendor/maplibre-gl.js" in html_text

    required_ids = {
        "map",
        "map-labels",
        "map-tooltip",
        "loading-overlay",
        "error-overlay",
        "retry-button",
        "search-input",
        "search-results",
        "open-info",
        "open-share",
        "category-strip",
        "category-strip-inner",
        "discovery-strip",
        "discovery-strip-inner",
        "explorer-panel",
        "category-tabs",
        "layer-options",
        "layer-selectors",
        "layer-status",
        "layer-notes",
        "open-dashboard-btn",
        "legend-card",
        "legend-title",
        "legend-body",
        "legend-unit",
        "legend-items",
        "legend-status-items",
        "legend-caveat",
        "layers-fab",
        "dashboard-panel",
        "dashboard-grab",
        "dashboard-title",
        "dashboard-meta",
        "dashboard-badge",
        "dashboard-caveat",
        "dashboard-selectors",
        "dashboard-content",
        "dashboard-close",
        "detail-panel",
        "detail-title",
        "detail-body",
        "info-modal",
        "info-sources-dynamic",
        "info-basemap-dynamic",
        "info-vocab-dynamic",
        "info-limitations-dynamic",
        "info-technical-status",
        "info-method-dynamic",
        "info-missing",
        "share-modal",
        "share-url",
        "share-card-selectors",
        "share-copy",
        "share-card-metric",
        "terms-view",
        "terms-search",
        "terms-results",
        "terms-chips-hint",
        "terms-air-chips",
        "unavailable-view",
        "toast",
    }
    missing = required_ids - shell.ids
    assert not missing, f"missing required ids: {sorted(missing)}"

    roles = {(attrs.get("id"), attrs.get("role")) for tag, attrs in shell.tags if tag in ("div", "section", "aside")}
    assert ("map", "region") in roles
    assert ("detail-panel", "dialog") in roles
    assert ("info-modal", "dialog") in roles
    assert ("share-modal", "dialog") in roles
    assert ("dashboard-panel", "dialog") in roles

    for modal_id in ("info-modal", "share-modal"):
        modal_attrs = next(attrs for tag, attrs in shell.tags if tag == "section" and attrs.get("id") == modal_id)
        assert modal_attrs.get("aria-modal") == "true"
        assert modal_attrs.get("aria-labelledby")
    detail_attrs = next(attrs for tag, attrs in shell.tags if tag == "aside" and attrs.get("id") == "detail-panel")
    assert detail_attrs.get("aria-hidden") == "true"
    assert "inert" in detail_attrs
    dashboard_attrs = next(attrs for tag, attrs in shell.tags if tag == "section" and attrs.get("id") == "dashboard-panel")
    assert dashboard_attrs.get("aria-modal") == "false"
    assert dashboard_attrs.get("aria-labelledby")
    assert dashboard_attrs.get("aria-hidden") == "true"
    assert "inert" in dashboard_attrs


def test_html_category_labels_discovery_and_initial_controls(shell, html_text):
    labels = ["Suolo", "Aria", "Acqua", "Cibo", "Siti contaminati"]
    categories = [attrs.get("data-category") for tag, attrs in shell.tags if tag == "button" and "data-category" in attrs]
    assert categories.count("suolo") >= 2
    for category in ("suolo", "aria", "acqua", "cibo", "siti"):
        assert category in categories
    assert "industrie" not in categories
    text = shell.text()
    for label in labels:
        assert label in text, label

    # Discovery strip: active citizen paths plus one muted disabled chip.
    for phrase in (
        "Dove vengono rilevati i PFAS?",
        "Com'è cambiata la qualità dell'aria?",
        "Dove si trovano i siti contaminati?",
        "Quanto territorio abbiamo consumato?",
        "Cosa sappiamo dell'acqua che beviamo?",
        "Emissioni industriali — non disponibili",
    ):
        assert phrase in html_text, phrase
    discovery_buttons = [attrs for tag, attrs in shell.tags if tag == "button" and "data-discovery" in attrs]
    assert len(discovery_buttons) == 6
    targets = {(attrs.get("data-target-category"), attrs.get("data-target-layer")) for attrs in discovery_buttons if attrs.get("data-target-layer")}
    assert ("acqua", "acqua-pfas-veneto") in targets
    assert ("aria", "aria-fvg") in targets
    assert ("siti", "siti-mosaico") in targets
    assert ("suolo", "suolo-consumo") in targets
    assert ("acqua", "acqua-puglia-potabile") in targets
    disabled = next(attrs for attrs in discovery_buttons if attrs.get("data-discovery") == "emissioni")
    assert disabled.get("aria-disabled") == "true"
    assert disabled.get("title")
    assert "In vista" in html_text
    for attrs in discovery_buttons:
        if attrs.get("data-discovery") != "emissioni":
            assert attrs.get("aria-pressed") == "false"

    assert "Cerca un comune o una sostanza" in html_text
    assert "Dati e metodo" in html_text
    assert "Condividi" in html_text
    assert "Questo indice non contiene dati geografici" in html_text
    assert "Dati non disponibili" in html_text
    assert "Rinvio ad aggregazione" in html_text or "Rinvio ad aggregazione" in _read(JS_PATH)
    assert "Come leggere i livelli di evidenza" in html_text
    assert "Nessun punteggio composito" in html_text
    assert "22 domande" in html_text

    # All buttons are explicit type="button" so none accidentally submit.
    for tag, attrs in shell.tags:
        if tag == "button":
            assert attrs.get("type") == "button", f"button without explicit type: {attrs}"

    # Main navigation controls use aria-expanded/aria-controls hooks.
    for control_id in ("search-toggle", "legend-toggle", "layers-fab"):
        attrs = next(a for t, a in shell.tags if t == "button" and a.get("id") == control_id)
        assert "aria-expanded" in attrs, control_id
        assert "aria-controls" in attrs, control_id


def test_html_contains_no_synthetic_contamination_values(shell, html_text, js_text):
    combined = html_text + "\n" + js_text
    for forbidden in ("µg/m³", "ug/m³", "mg/kg", "ng/L", "contaminazione elevata", "inquinamento elevato", "rischio sanitario elevato", "indice di rischio"):
        assert forbidden not in combined, forbidden
    assert not re.search(r"\d+(?:[.,]\d+)?\s*(?:µg|ug|mg|ng)\s*/\s*(?:m³|m3|kg|L)", combined)
    assert "non concentrazioni né superamenti" in html_text
    assert "non indica presenza, misura o superamento" in html_text


def test_html_primary_copy_is_plain_italian(shell, html_text):
    text = shell.text()
    for jargon in ("withheld", "internal_only", "candidato lessicale", "vintage", "eligible_values", "finite_parse_values", "SSD2", "FoodEx2", "EPSG", "valore nullo"):
        assert jargon not in text, jargon
    assert "Dati interni di prova — non pubblicabili" in text
    assert "Dati interni di prova — non pubblicabili" in html_text


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------


def test_css_is_local_fonts_mobile_and_accessible(css_text):
    assert 'font-family: "Manrope"' in css_text
    assert 'font-family: "Newsreader"' in css_text
    assert 'url("/fonts/manrope-latin-wght-normal.woff2")' in css_text
    assert 'url("/fonts/newsreader-latin-wght-normal.woff2")' in css_text
    for font in ("/fonts/manrope-latin-wght-normal.woff2", "/fonts/newsreader-latin-wght-normal.woff2"):
        local = WEB_DIR / font.lstrip("/")
        assert local.is_file(), font

    css_urls = re.findall(r"url\(([^)]+)\)", css_text)
    assert css_urls, "expected the two local @font-face sources"
    for raw in css_urls:
        cleaned = raw.strip().strip("\"'")
        assert not re.match(r"^(?:https?:)?//", cleaned), cleaned
        assert not cleaned.startswith("data:"), cleaned
    assert "@import" not in css_text
    lowered = css_text.lower()
    for external in ("openstreetmap", "mapbox", "googleapis", "gstatic", "unpkg", "jsdelivr", "cloudflare", "arcgis", "cartocdn", "tile."):
        assert external not in lowered, external

    assert "@media (max-width: 760px)" in css_text
    assert "@media (prefers-reduced-motion: reduce)" in css_text
    assert ":focus-visible" in css_text
    assert "100dvh" in css_text
    assert "#d7e7e8" in css_text
    assert "backdrop-filter" in css_text
    assert "env(safe-area-inset-bottom" in css_text
    assert "min-height: 44px" in css_text or "height: 44px" in css_text
    assert ".maplibregl-ctrl-group" in css_text
    assert ".loading-overlay" in css_text
    assert ".error-overlay" in css_text
    assert ".share-card" in css_text
    assert ".detail-panel" in css_text
    assert ".terms-banner" in css_text
    assert ".category-strip" in css_text
    for selector in (".map-labels", ".map-label", ".discovery-strip", ".discovery-chip", ".dashboard-panel", ".layer-selectors", ".chart-svg", ".internal-badge"):
        assert selector in css_text, selector


def test_css_v2_mobile_sheets_labels_and_no_truncated_caveats(css_text):
    assert "pointer-events: none" in css_text
    assert "text-shadow" in css_text
    assert ".map-label--country" in css_text
    assert ".discovery-strip-inner" in css_text and "overflow-x: auto" in css_text
    assert "max-height: 62dvh" in css_text
    assert "max-height: 68dvh" in css_text
    assert "max-height: 72vh" in css_text
    assert "820px" in css_text
    assert "overscroll-behavior: contain" in css_text
    assert "is-collapsed" in css_text
    assert "dashboard-open" in css_text
    assert "sheet-grab" in css_text
    assert ".chart-svg" in css_text

    caveat_span = re.search(r"\.caveat-chip span\s*\{([^}]*)\}", css_text)
    assert caveat_span, ".caveat-chip span rule missing"
    assert "white-space: normal" in caveat_span.group(1)
    assert "overflow-wrap: anywhere" in caveat_span.group(1)
    assert "-webkit-line-clamp" not in caveat_span.group(1)
    assert "text-overflow: ellipsis" not in caveat_span.group(1)

    panel_desc = re.search(r"\.panel-description\s*\{([^}]*)\}", css_text)
    assert panel_desc, ".panel-description rule missing"
    assert "-webkit-line-clamp" not in panel_desc.group(1)
    assert "white-space: normal" in panel_desc.group(1)

    legend_source = re.search(r"\.legend-source strong\s*\{([^}]*)\}", css_text)
    assert legend_source, ".legend-source strong rule missing"
    assert "text-overflow: ellipsis" not in legend_source.group(1)
    assert "overflow-wrap: anywhere" in legend_source.group(1)


def test_css_info_modal_overflow_and_share_metric(css_text):
    modal_body = re.search(r"\.modal-body\s*\{([^}]*)\}", css_text)
    assert modal_body, ".modal-body rule missing"
    assert "overflow-x: hidden" in modal_body.group(1)
    assert "overflow-y: auto" in modal_body.group(1)
    assert "overflow-wrap: anywhere" in css_text
    stat_card = re.search(r"\.stat-card\s*\{([^}]*)\}", css_text)
    assert stat_card and "min-width: 0" in stat_card.group(1)
    meta_dl = re.search(r"\.meta-dl\s*\{([^}]*)\}", css_text)
    assert meta_dl and "minmax(0, 1fr)" in meta_dl.group(1)
    meta_dd = re.search(r"\.meta-dl dd\s*\{([^}]*)\}", css_text)
    assert meta_dd and "overflow-wrap: anywhere" in meta_dd.group(1) and "min-width: 0" in meta_dd.group(1)
    share_metric = re.search(r"\.share-metric\s*\{([^}]*)\}", css_text)
    assert share_metric, ".share-metric rule missing"
    assert "overflow-wrap: anywhere" in share_metric.group(1)
    assert ".chips-hint" in css_text
    assert ".dashboard-body" in css_text
    dashboard_body = re.search(r"\.dashboard-body\s*\{([^}]*)\}", css_text)
    assert dashboard_body and "overscroll-behavior: contain" in dashboard_body.group(1)


# ---------------------------------------------------------------------------
# JS safety and API contract
# ---------------------------------------------------------------------------


def test_js_is_csp_friendly_and_local_only(js_text):
    assert "eval(" not in js_text
    assert "new Function" not in js_text
    assert "Function(" not in js_text
    assert "document.write" not in js_text
    assert "innerHTML" not in js_text
    assert "outerHTML" not in js_text
    assert "insertAdjacentHTML" not in js_text
    assert not re.search(r"https?://", js_text), "JS must not contain external URLs"
    assert "XMLHttpRequest" not in js_text
    assert "WebSocket" not in js_text
    assert "sendBeacon" not in js_text
    for external in ("openstreetmap", "mapbox", "googleapis", "gstatic", "unpkg", "jsdelivr", "cloudflare", "arcgis", "cartocdn", "analytics", "gtag", "plausible", "matomo", "segment.io"):
        assert external not in js_text.lower(), external
    assert not re.search(r'setAttribute\(\s*["\']style["\']', js_text), "no inline style attributes in generated SVG/DOM"
    for lib in ("chart.js", "plotly", "echarts", "d3.min", "d3.select"):
        assert lib not in js_text.lower(), lib


def test_js_loads_same_origin_data_contract(js_text):
    for path in (
        "/data/meta.json",
        "/data/municipalities.geojson",
        "/data/stations.geojson",
        "/data/terms.json",
        "/data/atlas.json",
        "/data/basemap/terrain.jpg",
        "/data/basemap/countries.geojson",
        "/data/basemap/italy_regions.geojson",
        "/data/basemap/lakes.geojson",
        "/data/basemap/rivers.geojson",
        "/data/basemap/labels.json",
        "/data/basemap/sources.json",
    ):
        assert path in js_text, path
    assert re.search(r'fetch\(\s*url\s*,\s*\{\s*credentials:\s*"same-origin"', js_text)
    assert js_text.count("fetch(") == 1
    assert "DATA_PATHS" in js_text
    assert "function loadCachedJson" in js_text
    assert "jsonCache" in js_text
    assert "function dataUrl" in js_text
    assert 'if (raw.indexOf("/data/") === 0) return raw;' in js_text
    assert 'return "/data/" + raw.replace' in js_text
    for field in ("geometry_file", "data_file", "defaultFileFor", "p.file", "aria_eea_", "aria_fvg_", "aria_puglia_"):
        assert field in js_text, field
    for filename in (
        "aria_eea.geojson",
        "aria_fvg.geojson",
        "aria_puglia.geojson",
        "mosaico.geojson",
        "mosaico.json",
        "acqua_veneto_pfas.geojson",
        "acqua_veneto_pfas.json",
        "acqua_fvg_superficiali.json",
        "acqua_lombardia.json",
        "acqua_puglia_potabile.json",
        "cibo_efsa_chimici.json",
        "cibo_efsa_pesticidi.json",
    ):
        assert filename in js_text, filename
    assert "async function ensureDynamicData" in js_text
    assert "async function applyDynamicLayer" in js_text
    assert "source.setData(computed.fc)" in js_text
    assert "Caricamento dei dati del livello in corso" in js_text
    assert "function handleLayerLoadError" in js_text
    assert "Impossibile caricare i dati di" in js_text


def test_js_hash_state_and_share_contract(js_text):
    keys_match = re.search(r"const HASH_KEYS = \[(.*?)\];", js_text, re.S)
    assert keys_match, "HASH_KEYS array not found"
    keys = re.findall(r'"([a-z_]+)"', keys_match.group(1))
    assert keys == [
        "layer", "category", "lat", "lng", "zoom", "comune", "station", "substance",
        "period", "terms_q", "terms_chip", "param", "time", "date", "year", "matrix", "status",
    ]
    assert "window.location.hash" in js_text
    assert "URLSearchParams" in js_text
    assert "window.history.replaceState" in js_text
    assert "serializeHash" in js_text
    assert "initStateFromHash" in js_text
    assert "buildShareUrl" in js_text
    for param in ('params.set("layer"', 'params.set("category"', 'params.set("lat"', 'params.set("lng"', 'params.set("zoom"', 'params.set("period"', 'params.set("substance"', 'params.set("comune"', 'params.set("station"', 'params.set("terms_q"', 'params.set("terms_chip"', 'params.set("param"', 'params.set("time"', 'params.set("date"', 'params.set("year"', 'params.set("matrix"', 'params.set("status"'):
        assert param in js_text, param
    assert "navigator.clipboard" in js_text
    assert "writeText" in js_text
    assert "execCommand(\"copy\")" in js_text
    assert "navigator.share" in js_text
    assert "toDataURL" in js_text
    assert "Copia link" in js_text
    assert 'aria-activedescendant' in js_text
    assert "role: \"option\"" in js_text or "role: \"combobox\"" in js_text


def test_js_disclaimer_and_evidence_wording(js_text, html_text):
    assert "Termine presente nell'indice della fonte: non indica presenza, misura o superamento" in js_text
    assert "celle giornaliere con valore numerico, non concentrazioni né superamenti" in js_text
    assert "Questo indice non contiene dati geografici" in js_text
    assert "Rinvio ad aggregazione — valori non attribuiti" in js_text
    assert "Nessun record diretto" in js_text
    assert "Dati non disponibili" in js_text
    assert "non concentrazioni né superamenti" in html_text

    # Evidence levels must be stated explicitly and separately.
    for token in (
        "Termine in catalogo o indice",
        "Colonna o variabile in programma o artefatto",
        "Valore numerico documentato nel file",
        "Rilevazione quantificata",
        "Superamento di soglia",
    ):
        assert token in html_text, token
    assert "non valutato in questa versione" in html_text
    assert "Nessun punteggio composito" in html_text

    # Counts are rendered from meta.counts, never hardcoded in static HTML.
    assert "7.892" not in html_text and "7.896" not in html_text
    assert "4 comuni" not in html_text
    assert "info-boundary-note" in html_text and "info-geometry-note" in html_text
    assert "l'assenza di un record diretto è distinta dallo zero" in html_text
    assert "nessun record diretto è distinto da zero" not in html_text

    # New methodological caveats must be explicit in the client strings.
    for phrase in (
        "nessuna media; sentinella -9999 esclusa; classe = visualizzazione, non soglia",
        "duplicati esatti non conteggiati nella mappa",
        "righe grezze ",
        "righe distinte ",
        "procedimento amministrativo, non sito unico né misura di severità",
        "coordinate convenzionali",
        "numero di analisi, non tasso di conformità",
        "Nessuna aggregazione tra campioni, date, matrici o parametri",
    ):
        assert phrase in js_text, phrase
    assert "valori sotto limite" in js_text.lower()


# ---------------------------------------------------------------------------
# Basemap, labels, local-only MapLibre style
# ---------------------------------------------------------------------------


def test_js_basemap_style_terrain_vectors_attribution_maxbounds(js_text):
    assert "new window.maplibregl.Map" in js_text
    assert "maxBounds: [[-16, 26], [42, 67]]" in js_text
    assert "AttributionControl" in js_text
    assert 'BASEMAP_ATTRIBUTION = "Natural Earth (pubblico dominio) — naturalearthdata.com"' in js_text
    assert 'ATTRIBUTION_SHORT = "Natural Earth (pubblico dominio) · Dati locali"' in js_text
    assert "customAttribution: ATTRIBUTION_SHORT" in js_text
    assert "const BASEMAP_TERRAIN_BOUNDS = [[-15, 66], [41, 66], [41, 27], [-15, 27]];" in js_text
    assert "top-left, top-right, bottom-right, bottom-left" in js_text
    assert 'type: "image"' in js_text
    assert "coordinates: BASEMAP_TERRAIN_BOUNDS" in js_text
    assert 'url: DATA_PATHS.basemapTerrain' in js_text
    assert '"raster-opacity"' in js_text
    assert "basemap-terrain" in js_text
    assert "basemap-countries" in js_text
    assert "basemap-regions" in js_text and "minzoom: 5.2" in js_text
    assert "basemap-lakes" in js_text
    assert "basemap-rivers" in js_text
    assert "function loadBasemap" in js_text
    assert "function addBasemapLayer" in js_text
    assert 'map.getLayer("municipalities-fill") ? "municipalities-fill" : undefined' in js_text
    # No external style assets (glyph PBF, sprite or remote tiles).
    assert "glyphs:" not in js_text
    assert "sprite:" not in js_text
    assert "tiles:" not in js_text
    assert "maplibregl://" not in js_text
    assert "http://" not in js_text
    assert "#d7e7e8" in js_text
    assert "6.5, 35.4" in js_text and "18.7, 47.1" in js_text


def test_js_labels_overlay_priority_collision_and_pointer_events(js_text, css_text):
    assert "function setupMapLabels" in js_text
    assert "function scheduleMapLabels" in js_text
    assert "function updateMapLabels" in js_text
    assert "mapLabelItems" in js_text
    assert "map-label--" in js_text
    assert "function isMajorCityLabel" in js_text
    assert "MAJOR_CITY_NAMES" in js_text
    for city in ("Roma", "Milano", "Napoli", "Torino", "Venezia", "Firenze", "Palermo"):
        assert f'"{city}"' in js_text, city
    assert "function labelItemPriority" in js_text
    assert 'if (item.type === "country") return 0;' in js_text
    assert "return isMajorCityLabel(item) ? 1 : 3;" in js_text
    assert 'if (item.type === "region") return 2;' in js_text
    assert "if (item.type === \"mountain\") return 4;" in js_text
    assert "if (item.type === \"lake\") return 5;" in js_text
    assert "if (item.type === \"river\") return 6;" in js_text
    assert "function labelTypeCap" in js_text
    assert "labelItemPriority(a) - labelItemPriority(b)" in js_text
    assert 'accepted[j].item.type === "country"' in js_text
    assert "labelOverlaps = true" in js_text
    assert "map.project([item.lon, item.lat])" in js_text
    assert "zoom < item.minzoom || zoom > item.maxzoom" in js_text
    labels_css = re.search(r"\.map-labels\s*\{([^}]*)\}", css_text)
    assert labels_css and "pointer-events: none" in labels_css.group(1)
    assert "updateMapLabels" in js_text
    assert "scheduleMapLabels" in js_text
    assert "map.on(\"move\", scheduleMapLabels)" in js_text
    assert "body.dashboard-open .map-labels" in css_text


# ---------------------------------------------------------------------------
# Strict thematic layer switching and lazy dynamic layers
# ---------------------------------------------------------------------------


def test_js_strict_thematic_layer_hiding_and_clear_on_non_geo(js_text):
    assert "function allThematicLayerIds" in js_text
    assert "function hideAllThematicLayers" in js_text
    assert 'setLayerVisibility(allThematicLayerIds(), "none")' in js_text
    assert "THEMATIC_BUILTIN_LAYER_IDS" in js_text
    for layer_id in ("municipalities-fill", "municipalities-line", "municipalities-hover", "municipalities-selected", "stations-circle", "stations-hit"):
        assert layer_id in js_text, layer_id
    # Choropleth and stations functions only turn on their own layer family.
    choro = re.search(r"function applyChoroplethToMap\(layer\) \{.*?\n  \}", js_text, re.S)
    assert choro
    assert "hideAllThematicLayers();" in choro.group(0)
    assert 'setLayerVisibility(["municipalities-fill", "municipalities-line", "municipalities-hover", "municipalities-selected"], "visible")' in choro.group(0)
    assert "stations" not in choro.group(0)
    stations = re.search(r"function applyStationsToMap\(layer\) \{.*?\n  \}", js_text, re.S)
    assert stations
    assert "hideAllThematicLayers();" in stations.group(0)
    assert 'setLayerVisibility(["stations-circle", "stations-selected-halo", "stations-selected", "stations-hit"], "visible")' in stations.group(0)
    assert "municipalities-fill" not in stations.group(0)
    # Dynamic layers are added lazily and only their own ids are shown.
    assert "hideAllThematicLayers();\n        addOrUpdateDynamicMapLayer" in js_text
    assert 'setLayerVisibility([runtime.layers.circle, runtime.layers.halo, runtime.layers.hit], "visible")' in js_text
    assert "runtime.layers = { circle: circleId, halo: haloId, hit: hitId }" in js_text
    assert "promoteId: \"__fid\"" in js_text
    assert 'source.setData(computed.fc)' in js_text
    # Non-geographic / terms / unavailable hide everything and clear selections.
    assert 'if (isUnavailableLayer(layer) || layer.kind === "terms_index" || layer.kind === "non_geo_dashboard" || isDynamicPointLayer(layer))' in js_text
    assert "clearSelectionOnly({ close: true })" in js_text
    assert "hideAllThematicLayers();\n        updateSelectionFilters();" in js_text
    assert "clearAllHover();" in js_text
    assert "hideTooltip();" in js_text


def test_js_layer_kinds_selectors_state_defaults(js_text):
    for kind in (
        "municipality_choropleth",
        "station_points",
        "station_variables",
        "air_eea_observations",
        "air_station_series",
        "water_sampling_points",
        "mosaico_points",
        "non_geo_dashboard",
        "terms_index",
        "unavailable",
    ):
        assert kind in js_text, kind
    for state_key in ("state.param", "state.time", "state.date", "state.year", "state.matrix", "state.status"):
        assert state_key in js_text, state_key
    for field in (
        "default_pollutant", "default_time", "default_date", "default_parameter", "default_year", "default_matrix",
        "default_layer", "default_substance", "selectorDef", "selectorDefault", "selectorOptionList",
        "applySelectorsForLayer", "saveLayerState", "defaultSelectorsFor", "state.layerState",
    ):
        assert field in js_text, field
    assert "function renderLayerSelectors" in js_text
    assert "function renderTimeControl" in js_text
    assert 'id: "selector-time"' in js_text
    assert 'type: "range"' in js_text
    assert 'type: "date"' in js_text
    assert 'id: "selector-date"' in js_text
    assert '"selector-year"' in js_text
    assert '"selector-matrix"' in js_text
    assert '"selector-param"' in js_text
    assert 'selectorDef(layer, "pollutant")' in js_text
    assert 'selectorDef(layer, "parameter")' in js_text
    assert 'selectorDef(layer, "year")' in js_text
    assert 'selectorDef(layer, "matrix")' in js_text
    assert 'selectorDef(layer, "status")' in js_text
    assert "handleSelectorChange" in js_text
    assert "refreshCurrentLayerAfterSelector" in js_text
    assert "waterDisplayYear" in js_text
    assert "function formatItDateTime" in js_text
    assert "Intl.DateTimeFormat" in js_text
    assert 'new Intl.NumberFormat("it-IT"' in js_text
    assert "formatItDateTimeShort" in js_text
    assert "prettyUnit" in js_text


def test_js_map_initial_choropleth_and_feature_state_paint_not_filters(js_text):
    assert "municipalities-fill" in js_text
    assert "municipalities-line" in js_text
    assert "stations-circle" in js_text
    assert "stations-hit" in js_text
    assert "promoteId" in js_text
    assert '"suolo-consumo"' in js_text
    assert '"suolo-rifiuti"' in js_text
    assert '"aria-stazioni"' in js_text
    assert '"aria-variabili"' in js_text
    assert "land_pct" in js_text
    assert "waste_total" in js_text
    assert "waste_scope" in js_text
    assert "station_type" in js_text
    assert "default_substance" in js_text
    assert "available_geographic" in js_text
    assert "terms_domain" in js_text
    assert "missing_requirements" in js_text
    assert "WebGL" in js_text
    assert "fallback-canvas" in js_text
    assert "Riprova" in js_text or "riprova" in js_text
    assert "addEventListener(\"error\"" not in js_text

    # MapLibre rejects feature-state inside layer filters.
    assert 'filter: ["boolean", ["feature-state"' not in js_text
    assert '["boolean", ["feature-state", "hover"], false]' in js_text
    assert '"line-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 1, 0]' in js_text
    hover_block = re.search(r'id: "municipalities-hover".*?\n        \},', js_text, re.S)
    assert hover_block, "municipalities-hover layer not found"
    block = hover_block.group(0)
    assert "filter:" not in block
    assert '"line-opacity"' in block and '"line-width"' in block
    assert block.count('["feature-state", "hover"]') == 1
    assert '"line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.1, 9, 2.4]' in block
    for filter_match in re.finditer(r"filter:\s*(\[[^\n]+)", js_text):
        assert "feature-state" not in filter_match.group(1), filter_match.group(1)


# ---------------------------------------------------------------------------
# Air layers
# ---------------------------------------------------------------------------


def test_js_air_eea_observations_sentinel_and_hourly_detail(js_text):
    for token in (
        "air_eea_observations",
        "function buildEeaComputed",
        "function ensureDynamicData",
        "times.indexOf(String(state.time))",
        "entry.f",
        "entry.v",
        "validity_counts",
        "sentinel_count",
        "n_rows",
        "Number(f) === -9999",
        "numeric === -9999",
        "status = \"sentinel\"",
        "status === \"sentinel\"",
        "SENTINEL_COLOR",
        "MISSING_POINT_COLOR",
        "flag === 1 ? \"#ffffff\" : ACCENT_CSS",
        "function renderEeaDetail",
        "Verifica fonte:",
        "Ore senza riga",
        "Conteggi per codice di validità della fonte",
        "function buildLineChartFigure",
        "nessuna linea attraverso valori mancanti",
    ):
        assert token in js_text, token
    # Sentinel must be handled before a value can be assigned to a concentration.
    sentinel_pos = js_text.find("Number(f) === -9999")
    numeric_pos = js_text.find('status = "numeric"', sentinel_pos)
    assert sentinel_pos != -1 and numeric_pos > sentinel_pos
    assert "-9999" in js_text
    assert "formatUnitValue(value, unit, 3)" in js_text


def test_js_air_fvg_puglia_daily_series_flags_duplicates_and_no_restricted_fields(js_text):
    for token in (
        "air_station_series",
        "function buildStationSeriesComputed",
        "function renderStationSeriesDetail",
        "flag_fields",
        "dati_insuff",
        "pres_superam",
        "flag fonte",
        "Dati insufficienti — flag fonte",
        "Superamento segnalato dalla fonte — flag fonte",
        "__flagInsufficient",
        "__flagExceed",
        "Number(candidate[0]) === di",
        "dates.indexOf(String(state.date))",
        "function duplicateDisclosure",
        "duplicati esatti non conteggiati nella mappa",
        "giorni con valore numerico",
        "function formatItDateShort",
    ):
        assert token in js_text, token
    # Puglia fields excluded from the UI are never read/displayed.
    for forbidden_field in ("indice_qualita", "classe_qualita", "limite_qualita"):
        assert forbidden_field not in js_text, forbidden_field


# ---------------------------------------------------------------------------
# Water map layers
# ---------------------------------------------------------------------------


def test_js_water_sampling_points_status_and_raw_history(js_text):
    for token in (
        "water_sampling_points",
        "function buildWaterComputed",
        "function renderWaterDetail",
        "status_legend",
        "latestByPoint",
        "date >= latestDate",
        "below_loq",
        "not_determined",
        "other_text",
        "no_sample",
        "limitValue",
        "selectorDef(layer, \"matrix\")",
        "state.matrix",
        "state.year",
        "state.param",
        "data.parameters",
        "parameter.points",
        "matrixCode",
        "Risultato grezzo",
        "data-table-wrap--tall",
        "valori sotto limite mostrati come categorie, non come zero",
        "WATER_NO_AGG_NOTE",
        "Nessuna aggregazione tra campioni, date, matrici o parametri",
        "renderWaterDetail",
        "param.note",
        "waterDisplayYear",
        '"2016"',
    ):
        assert token in js_text, token
    # Censored values render as "< limit", never zero.
    assert '"< " + (fmtNum(latestLimit, 3)' in js_text or '"< " + fmtNum(latestLimit, 3)' in js_text
    assert 'color = NO_VALUE_FILL;' in js_text
    assert 'stroke = waterStatusColor(layer, "below_loq");' in js_text
    assert 'let status = "no_sample";' in js_text
    assert 'cls = "no_sample";' in js_text
    assert "status === \"missing\"" in js_text


# ---------------------------------------------------------------------------
# MOSAICO
# ---------------------------------------------------------------------------


def test_js_mosaico_fields_caveat_and_record_counts(js_text):
    for token in (
        "mosaico_points",
        "function buildMosaicoComputed",
        "function renderMosaicoDetail",
        "contamination_status",
        "procedure_id",
        "procedure_unique_id",
        "regional_code",
        "municipality",
        "authority",
        "arpae",
        "activation_date_raw",
        "activation_date",
        "activation_date_epoch_1970",
        "procedure_status",
        "procedure_type",
        "orphan_site",
        "conventional_coordinates",
        "subject_type",
        "role",
        "reason",
        "sin_code",
        "01/01/1970",
        "Coordinate convenzionali",
        "MOSAICO_CAVEAT",
        "procedimento amministrativo, non sito unico né misura di severità; copertura non omogenea; coordinate convenzionali = SI indicate nel dettaglio",
        "record di procedura",
        "by_contamination_status",
        "distinct_national_ids",
        "duplicate_id_rows",
        "conventional_coordinates",
        "epoch_1970_dates",
        "statusValue",
        "selector-chip",
        "Non sono siti unici né misure di prevalenza",
    ):
        assert token in js_text, token
    assert "function buildMosaicoComputed" in js_text
    assert '"circle-opacity": ["get", "__opacity"]' in js_text
    assert "radiusPaint: [\"interpolate\", [\"linear\"], [\"zoom\"], 4, 2.1, 7, 3.4, 10, 5.5, 12, 7.5]" in js_text


# ---------------------------------------------------------------------------
# Dashboards
# ---------------------------------------------------------------------------


def test_js_non_geo_dashboards_and_svg_charts(js_text):
    for token in (
        "non_geo_dashboard",
        "function openDashboard",
        "function hideDashboard",
        "function loadDashboardForLayer",
        "function renderDashboardSelectors",
        "function renderDashboardContent",
        "function updateDashboardForSelection",
        "dashboardCache",
        'defaultFileFor(layer, layerId, "data_file")',
        "loadCachedJson(dataUrl(dashboardFile))",
        '"dashboard-param"',
        "dashboardContent",
        "function buildHorizontalBarFigure",
        "function buildVerticalBarFigure",
        "function buildLineChartFigure",
        "function buildDataTable",
        "function appendChartDetails",
        "Mostra i dati in tabella",
        "role: \"img\"",
        '"aria-label": aria',
        "function svgEl",
        "createElementNS(SVG_NS, tag)",
        'const SVG_NS = "http:" + "//www.w3.org/2000/svg";',
        "function buildDataTable",
        "outcome_counts",
        "status_counts",
        "food_categories",
        "monthly",
        "comuni",
        "dashboardMetricCards",
        "parameter_kind",
        "label_it",
        "traduzione italiana di interfaccia",
        "FoodEx2 MTX 12.0 / SSD2",
        "diritti d'uso del vocabolario non sono ancora chiariti",
        "non un'identità chimica approvata",
        "I dati EFSA coprono il 2024.",
        "Solo conteggi di record",
        "nessuna scala di concentrazione continua",
        "numero di analisi, non tasso di conformità",
        "nessuna coordinata geografica",
        "2024/2025 solo registrazioni di prelievo escluse",
        "Record di procedura per stato dichiarato dalla fonte",
        "EFSA_VOCAB_NOTE",
        "PUGLIA_NOTE",
        "EFSA_PERIOD_NOTE",
    ):
        assert token in js_text, token
    # SVG charts use attributes/classes only; no generated inline style attrs.
    assert not re.search(r'setAttribute\(\s*["\']style["\']', js_text)
    assert 'style="' not in js_text
    assert "svgEl(\"rect\", { class: \"chart-bar\"" in js_text


# ---------------------------------------------------------------------------
# Citizen communication, info modal, share card, discovery
# ---------------------------------------------------------------------------


def test_js_info_modal_dynamic_from_meta(js_text):
    for token in (
        "function renderInfoModal",
        "function renderInfoSourcesDynamic",
        "function renderInfoLimitationsDynamic",
        "function renderInfoBasemapDynamic",
        "function renderInfoVocabDynamic",
        "function renderInfoTechnicalStatus",
        "function renderInfoMissing",
        "function renderInfoMethodDynamic",
        "Natural Earth (pubblico dominio)",
        "meta.missing_requirements",
        "meta.limitations",
        "layer.limitations",
        "basemapSources",
        "withheld",
        "internal_only",
        "22 domande",
        "Vocabolari, elaborazioni e diritti",
    ):
        assert token in js_text, token
    assert "info-basemap-dynamic" in js_text
    assert "info-vocab-dynamic" in js_text
    assert "info-technical-status" in js_text
    assert "Dati interni di prova — non pubblicabili" in js_text
    assert "Anteprima interna — dati non pubblicati" not in js_text
    assert "INTERNAL_BADGE" in js_text


def test_js_share_card_metric_and_selector_summary(js_text, shell):
    assert "share-card-metric" in shell.ids
    assert "share-card-selectors" in shell.ids
    assert "function buildShareMetric" in js_text
    assert "function buildSelectorSummary" in js_text
    assert "dom.shareCardMetric.textContent = metric" in js_text
    assert "dom.shareCardMetric.hidden = !metric" in js_text
    assert "dom.shareCardSelectors.textContent = selectorSummary" in js_text
    assert "dom.shareCardSelectors.hidden = !selectorSummary" in js_text
    for phrase in (
        "(record diretto)",
        "rinvio ad aggregazione (valori non attribuiti)",
        "nessun record diretto",
        "Stazione GRINS",
        "celle con valore numerico",
        "(non concentrazioni)",
        "nessun valore numerico",
        "Inquinante:",
        "Parametro:",
        "Anno:",
        "Matrice:",
        "Stato di contaminazione:",
        "Ora:",
        "Data:",
        "Record di procedura mostrati:",
        "non siti unici né prevalenza",
    ):
        assert phrase in js_text, phrase
    metric_func = re.search(r"function buildShareMetric\(layer\) \{.*?\n  \}\n\n  function renderShareModal", js_text, re.S)
    assert metric_func, "buildShareMetric not found"
    body = metric_func.group(0)
    assert "land_pct" in body and "waste_total" in body and "waste_scope" in body
    assert "station_variables" in body and "station_points" in body
    assert "currentSubstance" in body and "getStationVariable" in body
    assert "air_eea_observations" in body and "water_sampling_points" in body
    assert "mosaico_points" in body and "non_geo_dashboard" in body
    assert "Dati interni non pubblicati" not in js_text
    assert "Dati interni di prova, non pubblicabili" in js_text
    assert "Dati interni di prova — non pubblicabili" in _read(HTML_PATH)


def test_js_discovery_paths_and_plain_copy(js_text, html_text, shell):
    assert "function handleDiscoveryClick" in js_text
    assert "btn.dataset.targetLayer" in js_text
    assert "btn.dataset.targetCategory" in js_text
    assert "data-target-layer" in html_text
    assert "aria-disabled" in js_text
    assert "resetSelectors: true" in js_text
    assert 'overrides.param = "no2"' in js_text
    assert "selectorDef(layer, \"date\")" in js_text
    assert "dateSel.max" in js_text
    assert "Emissioni industriali: non disponibili in questa versione" in js_text
    assert "gennaio 2024" in js_text and "Puglia (2023)" in js_text
    assert "INTERNAL_BADGE = \"Dati interni di prova — non pubblicabili\"" in js_text
    # Technical vocabulary is kept in progressive disclosure, not primary HTML copy.
    for token in ("withheld", "internal_only", "candidato lessicale", "vintage", "eligible_values", "finite_parse_values", "SSD2", "FoodEx2", "EPSG", "valore nullo"):
        assert token not in html_text.replace("http://127.0.0.1:8868/platform/index.html", ""), token
    assert "FoodEx2 MTX 12.0 / SSD2" in js_text
    assert "EPSG:32632" in js_text
    assert "EPSG:3003" in js_text
    assert "withheld" in js_text and "internal_only" in js_text


# ---------------------------------------------------------------------------
# Existing terms, search, station and DOM contracts
# ---------------------------------------------------------------------------


def test_js_curated_terms_exploration(js_text):
    for label in ("Arsenico", "Piombo", "Mercurio", "PFAS", "Pesticidi", "PM2.5", "PM10", "NO₂"):
        assert label in js_text, label
    for field in (
        "raw_token",
        "source_contract",
        "matrix",
        "role",
        "cas_syntax_status",
        "documented_vocabulary_notation",
        "documented_vocabulary_label",
        "term_id",
        "publisher",
    ):
        assert field in js_text, field
    assert "air-callout" in js_text
    assert "aria-variabili" in js_text


def test_js_dom_ids_and_icon_templates_exist_in_html(js_text, shell):
    match = re.search(r"function cacheDom\(\) \{.*?const ids = \[(.*?)\];", js_text, re.S)
    assert match, "cacheDom ids array not found"
    listed_ids = re.findall(r'"([a-z0-9-]+)"', match.group(1))
    assert len(listed_ids) > 100, "cacheDom ids array unexpectedly short"
    missing = [item for item in listed_ids if item not in shell.ids]
    assert not missing, f"JS references missing element ids: {missing}"

    for literal in re.findall(r'getElementById\("([^"]+)"\)', js_text):
        if literal.startswith("icon-"):
            assert literal in shell.ids, literal


def test_js_template_icons_exist_in_html(js_text, shell):
    expected_templates = {
        "map", "trash", "pin", "bars", "arrow", "arrowUpRight", "copy", "check",
        "close", "info", "external", "warning", "reset", "layers", "search",
    }
    for name in expected_templates:
        assert ("icon-" + name) in shell.ids, f"missing icon template: icon-{name}"
    for name in set(re.findall(r'iconEl\("([a-zA-Z0-9]+)"\)', js_text)):
        assert ("icon-" + name) in shell.ids, f"missing icon template: icon-{name}"
    for name in set(re.findall(r'iconEl\(r\.badge \|\| "([a-zA-Z0-9]+)"\)', js_text)):
        assert ("icon-" + name) in shell.ids, f"missing icon template: icon-{name}"
    for badge in ("pin", "bars", "layers", "search"):
        assert f'"{badge}"' in js_text and "badge" in js_text, badge
        assert ("icon-" + badge) in shell.ids, f"missing search badge icon: icon-{badge}"


def test_js_layer_option_meta_dedupes_period_and_source(js_text, css_text):
    assert "function dedupeMetaTokens" in js_text
    assert "dedupeMetaTokens([layerPeriod(l), l.source_short || l.source || \"\"])" in js_text
    assert 'textContent = metaBits.join(" · ")' not in js_text
    assert 'text: metaBits.join(" · ")' in js_text
    title_block = re.search(r"\.layer-option-title\s*\{([^}]*)\}", css_text)
    meta_block = re.search(r"\.layer-option-meta\s*\{([^}]*)\}", css_text)
    assert title_block and "display: block" in title_block.group(1)
    assert meta_block and "display: block" in meta_block.group(1)
    search_title_block = re.search(r"\.search-option-title\s*\{([^}]*)\}", css_text)
    search_sub_block = re.search(r"\.search-option-sub\s*\{([^}]*)\}", css_text)
    assert search_title_block and "display: block" in search_title_block.group(1)
    assert search_sub_block and "display: block" in search_sub_block.group(1)


def test_js_terms_chips_are_domain_aware(js_text, shell):
    assert "terms-chips-hint" in shell.ids
    assert "function chipMatchCountInDomain" in js_text
    assert "const domainChips = chemicalChips.filter(function (c) { return chipMatchCountInDomain(c, domain) > 0; });" in js_text
    assert "dom.termsChips.replaceChildren();\n    for (const chip of domainChips)" in js_text
    assert "Nell'indice Cibo" in js_text
    assert "Apri Acqua" in js_text
    assert 'openTerms("acqua", {})' in js_text
    assert "switchingDomain" in js_text


def test_js_station_zero_vs_missing_and_missing_value_labels(js_text):
    assert 'const hasValue = ["==", ["typeof", ["get", prop]], "number"];' in js_text
    assert '[">", ["get", prop], 0]' not in js_text
    assert "if (Number(c.min) === 0 && Number(c.max) === 0) continue;" not in js_text
    assert "if (finite !== null) return classColorForValue(finite, classes) || MISSING_COLOR;" in js_text
    assert "if (finite !== null) return tooltipNode" in js_text
    assert "Geometria non disponibile" not in js_text
    assert "Record diretto senza valore numerico pubblicato" in js_text


def test_js_terms_filters_in_hash_state(js_text):
    assert 'params.set("terms_q", String(state.termsQuery))' in js_text
    assert 'params.set("terms_chip", String(state.termsChip))' in js_text
    assert 'typeof h.terms_q === "string"' in js_text
    assert 'typeof h.terms_chip === "string"' in js_text


def test_js_lazy_absent_layer_degrades_to_unavailable(js_text):
    assert "function getSyntheticLayer" in js_text
    assert "missing_from_release: true" in js_text
    assert 'kind: "unavailable"' in js_text
    assert "function isUnavailableLayer" in js_text
    assert "function getDisplayLayer" in js_text
    assert "Questo livello non è presente nel rilascio dati locale" in js_text
    assert "missing_from_release ?" in js_text


# ---------------------------------------------------------------------------
# Misc: favicon, CSS braces, node syntax, const scanner
# ---------------------------------------------------------------------------


def test_favicon_is_local_svg():
    svg = _read(FAVICON_PATH)
    assert svg.lstrip().startswith("<svg")
    assert "viewBox" in svg
    external = [u for u in re.findall(r"https?://[^\s\"'<>]+", svg) if u != "http://www.w3.org/2000/svg"]
    assert external == []
    assert not re.search(r"<script|<image|href=", svg, re.I)


def test_css_has_balanced_braces(css_text):
    stripped = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
    stripped = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
    assert stripped.count("{") == stripped.count("}"), "citizen.css: unbalanced braces"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed; JS syntax checked manually")
def test_js_syntax_with_node_when_available():
    result = subprocess.run(["node", "--check", str(JS_PATH)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_js_has_no_reassigned_const_bindings(js_text):
    # Regression guard for the loadAll() `termsData` bug: a `const` binding
    # reassigned at runtime throws "Assignment to constant variable".
    # Remove comments and strings so identifier scanning is not confused by prose.
    stripped = re.sub(r"/\*.*?\*/", "", js_text, flags=re.S)
    stripped = re.sub(r"(?m)//.*$", "", stripped)
    stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
    stripped = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
    decl_re = re.compile(r"\b(const|let|var)\s+(?:[^=;]*\b)?([A-Za-z_$][\w$]*)\b\s*=")
    declaration_positions = {}
    for m in decl_re.finditer(stripped):
        declaration_positions.setdefault(m.group(2), []).append((m.start(), m.group(1)))
    for m in re.finditer(r"\b(const|let|var)\s+[\[{]([^\]}]+)[\]}]\s*=", stripped):
        for name in re.findall(r"[A-Za-z_$][\w$]*", m.group(2)):
            declaration_positions.setdefault(name, []).append((m.start(), m.group(1)))
    offenders = []
    for name, decls in declaration_positions.items():
        for m in re.finditer(r"(?<![.\w$])" + re.escape(name) + r"\s*=(?![=>])", stripped):
            before = stripped[: m.start()]
            if re.search(r"\b(const|let|var)\s+[^;=]*$", before[-80:]):
                continue
            if re.search(r"[(,]\s*$", before):
                continue
            earlier = [d for d in decls if d[0] < m.start()]
            if not earlier:
                continue
            kind = earlier[-1][1]
            if kind == "const":
                line_no = stripped.count("\n", 0, m.start()) + 1
                line_start = stripped.rfind("\n", 0, m.start()) + 1
                line_end = stripped.find("\n", m.start())
                offenders.append((line_no, name, stripped[line_start:line_end].strip()[:120]))
    assert not offenders, f"possible const reassignments: {offenders}"


# ---------------------------------------------------------------------------
# Follow-up visual review guards
# ---------------------------------------------------------------------------


def test_css_followup_legend_panel_discovery_attribution_and_history(css_text):
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in css_text
    assert ".legend-status-items" in css_text
    assert "display: flex;\n  flex-wrap: wrap;" in css_text
    assert "max-height: min(calc(100dvh - var(--top-offset) - 32px), 310px)" in css_text
    assert "max-height: 55dvh" in css_text
    assert "calc(100dvh - var(--top-offset) - 334px)" in css_text
    assert "body.legend-expanded:not(.detail-open):not(.sheet-open):not(.dashboard-open) .maplibregl-ctrl-bottom-right" in css_text

    legend_titles = re.findall(r"\.legend-title\s*\{([^}]*)\}", css_text)
    assert any("white-space: normal" in block and "text-overflow: clip" in block for block in legend_titles)

    discovery_chips = re.findall(r"\.discovery-chip\s*\{([^}]*)\}", css_text)
    assert any("font-size: 10px" in block and "padding: 0 9px" in block for block in discovery_chips)
    assert ".discovery-strip.is-scrollable:not(.at-end) .discovery-strip-inner" in css_text
    assert "mask-image: linear-gradient" in css_text
    assert ".category-tabs {\n    overflow-x: auto;" in css_text

    assert "font-size: 10px !important" in css_text
    assert ".maplibregl-ctrl-attrib.maplibregl-compact" in css_text
    assert "text-overflow: ellipsis" in css_text

    assert ".data-table-wrap--history" in css_text
    assert "overflow-x: hidden" in css_text
    assert ".data-table--history" in css_text
    assert "table-layout: fixed" in css_text
    assert ".data-table--history th,\n.data-table--history td" in css_text

    metric_labels = re.findall(r"\.dash-metric-label\s*\{([^}]*)\}", css_text)
    assert any("white-space: normal" in block and "overflow-wrap: anywhere" in block for block in metric_labels)

    # Mobile sheets keep map visibility and >=44px touch targets.
    assert "max-height: 62dvh" in css_text
    assert "max-height: 68dvh" in css_text
    assert "min-height: 44px" in css_text


def test_js_followup_legend_scroll_discovery_attribution_water_and_dashboard(js_text):
    for token in (
        "legendStatusItems",
        "legend-status-items",
        "const appendLegendRows = function",
        'layer.short_label || layer.label || "Livello"',
        "function scrollActiveLayerIntoView",
        "views.scrollTop + offset - margin",
        "card.dataset.layer === activeId",
        "function syncDiscoveryOverflow",
        "is-scrollable",
        "at-end",
        "function categoryShortLabelFallback",
        "short_label: raw.short_label",
        "fromPanel ? cat.label : (cat.short_label || cat.label)",
        'ATTRIBUTION_SHORT = "Natural Earth (pubblico dominio) · Dati locali"',
        "customAttribution: ATTRIBUTION_SHORT",
        "function dashboardPlainCaveat",
        "layer.caveat_short",
        "dashboardPlainCaveat(layer, data)",
        "dashboardPlainCaveat(layer, null)",
        'class: "layer-notes-details dash-notes-details"',
        'text: "Note e limiti"',
        "function waterStatusShortLabel",
        "data-table-wrap--history",
        "data-table--history",
        'const headers = ["Data", "Risultato grezzo", "Stato"];',
        '("Punto " + (p.code ? String(p.code) : pointId))',
        "window.requestAnimationFrame(syncDiscoveryOverflow)",
        'addEventListener("scroll", syncDiscoveryOverflow',
    ):
        assert token in js_text, token

    assert "scrollActiveLayerIntoView();" in js_text
    assert js_text.count("scrollActiveLayerIntoView") >= 4
    assert "headNotes" not in js_text
    assert "notes.slice(0, 3)" not in js_text
    assert 'matrixSel ? ["Matrice", "Unità"]' not in js_text
    assert "body.classList.toggle(\"legend-expanded\", !legendCollapsed)" in js_text
    chart_pos = js_text.find("body.append(chartWrap);")
    history_pos = js_text.find("body.append(historyWrap);")
    assert chart_pos != -1 and history_pos != -1 and chart_pos < history_pos


def test_js_followup_active_layer_last_minimal_scroll_and_short_titles(js_text, css_text):
    for token in (
        "const activeIndex = options.findIndex(function (opt) { return opt.id === state.layer; });",
        "const orderedOptions = activeIndex >= 0",
        "options.filter(function (opt) { return opt.id !== state.layer; }).concat([options[activeIndex]])",
        'const visibleTitle = l.short_label || l.label || opt.id;',
        '"aria-label": fullLabel',
        "title: fullLabel",
        "text: visibleTitle",
        'const margin = 6;',
        "if (cardRect.top >= containerRect.top + margin && cardRect.bottom <= containerRect.bottom - margin) return;",
        "views.scrollTop + offset - margin",
        "window.requestAnimationFrame(function () { scrollActiveLayerIntoView(); });",
    ):
        assert token in js_text, token
    layer_titles = re.findall(r"\.layer-option-title\s*\{([^}]*)\}", css_text)
    assert any("white-space: nowrap" in block and "text-overflow: ellipsis" in block for block in layer_titles)
    assert any("display: block" in block for block in layer_titles)


def test_js_followup_primary_copy_sanitization(js_text):
    for token in (
        "function sanitizePrimaryCopy",
        'replace(/non[_\\s-]+release[_\\s-]+matched/gi, "non verificato sulla release 2024")',
        'replace(/\\brelease[_\\s-]+matched\\b/gi, "verificato sulla release 2024")',
        'replace(/\\bresVal\\b/g, "valore quantificato")',
        'replace(/\\bresLOQ\\b/g, "limite di quantificazione")',
        'replace(/\\blabel_it\\b/g, "traduzione italiana")',
        "const shortCaveat = sanitizePrimaryCopy(layer.caveat_short);",
        "dashboardPlainCaveat(layer, data)",
        "dashboardPlainCaveat(layer, null)",
        "sanitizePrimaryCopy(buildShareMetric(layer))",
        "sanitizePrimaryCopy(buildSelectorSummary(layer))",
        "sanitizePrimaryCopy(layer.description)",
        "sanitizePrimaryCopy(layer.caveat_short || layer.caveat || EFSA_NO_SCALE_NOTE)",
        "sanitizePrimaryCopy(data.title || layer.label || \"Dati del livello\")",
        "plainDashboardLabel((layer.dashboard && layer.dashboard.select_label)",
        "plainDashboardLabel(def.label || prettyKey(id))",
        'if (layer.caveat) limitedNotePush(allLines, String(layer.caveat));',
    ):
        assert token in js_text, token
    assert "dom.dashboardCaveat.textContent = layer.caveat" not in js_text
    assert "dom.dashboardCaveat.textContent = layer && layer.caveat" not in js_text
    assert "non verificato sulla release 2024" in js_text
