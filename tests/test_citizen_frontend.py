"""Static acceptance checks for the Terra Italia citizen frontend.

These tests inspect the shipped files only: no browser, no network and no
server are required. They guard the local-only asset contract, the initial
map/legend/search/share shell, citizen-facing wording and the safety of the
client script.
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
        "map-tooltip",
        "loading-overlay",
        "error-overlay",
        "retry-button",
        "search-input",
        "search-results",
        "open-info",
        "open-share",
        "category-strip",
        "explorer-panel",
        "category-tabs",
        "layer-options",
        "legend-card",
        "legend-title",
        "legend-body",
        "legend-items",
        "legend-caveat",
        "layers-fab",
        "detail-panel",
        "detail-title",
        "detail-body",
        "info-modal",
        "share-modal",
        "share-url",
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

    for modal_id in ("info-modal", "share-modal"):
        modal_attrs = next(attrs for tag, attrs in shell.tags if tag == "section" and attrs.get("id") == modal_id)
        assert modal_attrs.get("aria-modal") == "true"
        assert modal_attrs.get("aria-labelledby")
    detail_attrs = next(attrs for tag, attrs in shell.tags if tag == "aside" and attrs.get("id") == "detail-panel")
    assert detail_attrs.get("aria-hidden") == "true"


def test_html_category_labels_and_initial_controls(shell, html_text):
    labels = ["Suolo", "Aria", "Acqua", "Cibo", "Industrie"]
    button_texts = [" ".join((attrs.get("data-category") or "").split()) for tag, attrs in shell.tags if tag == "button" and "data-category" in attrs]
    categories = [attrs.get("data-category") for tag, attrs in shell.tags if tag == "button" and "data-category" in attrs]
    assert categories.count("suolo") >= 2
    for category in ("suolo", "aria", "acqua", "cibo", "industrie"):
        assert category in categories
    text = shell.text()
    for label in labels:
        assert label in text
    assert "Cerca un comune o una sostanza" in html_text
    assert "Dati e metodo" in html_text
    assert "Condividi" in html_text
    assert "Nessun dato geografico verificato in questa versione" in html_text
    assert "Dati non disponibili" in html_text
    assert "Rinvio ad aggregazione" in html_text or "Rinvio ad aggregazione" in _read(JS_PATH)
    assert "Come leggere i livelli di evidenza" in html_text
    assert "Nessun punteggio composito" in html_text
    assert button_texts is not None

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


def test_js_loads_same_origin_data_contract(js_text):
    for path in (
        "/data/meta.json",
        "/data/municipalities.geojson",
        "/data/stations.geojson",
        "/data/terms.json",
        "/data/atlas.json",
    ):
        assert path in js_text, path
    assert re.search(r'fetch\(\s*url\s*,\s*\{\s*credentials:\s*"same-origin"', js_text)
    assert "DATA_PATHS" in js_text


def test_js_hash_state_and_share_contract(js_text):
    expected_keys = '["layer", "category", "lat", "lng", "zoom", "comune", "station", "substance", "period", "terms_q", "terms_chip"]'
    assert expected_keys in js_text
    assert "window.location.hash" in js_text
    assert "URLSearchParams" in js_text
    assert "window.history.replaceState" in js_text
    assert "serializeHash" in js_text
    assert "initStateFromHash" in js_text
    assert "buildShareUrl" in js_text
    for param in ('params.set("layer"', 'params.set("category"', 'params.set("lat"', 'params.set("lng"', 'params.set("zoom"', 'params.set("period"', 'params.set("substance"', 'params.set("comune"', 'params.set("station"', 'params.set("terms_q"', 'params.set("terms_chip"'):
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
    assert "Nessun dato geografico verificato in questa versione" in js_text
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


def test_js_map_layers_and_initial_choropleth(js_text):
    assert "new window.maplibregl.Map" in js_text
    assert "municipalities-fill" in js_text
    assert "municipalities-line" in js_text
    assert "stations-circle" in js_text
    assert "stations-hit" in js_text
    assert "promoteId" in js_text
    assert "#d7e7e8" in js_text
    assert "6.5, 35.4" in js_text and "18.7, 47.1" in js_text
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
    assert "addEventListener(\"error\"" not in js_text  # no global external error beacons


def test_js_feature_state_is_only_used_in_paint_not_filters(js_text):
    # MapLibre rejects feature-state inside layer filters ("feature-state data
    # expressions are not supported with filters"); the hover outline must be
    # expressed through paint properties instead.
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
    # No other filter in the style may contain feature-state.
    for filter_match in re.finditer(r"filter:\s*(\[[^\n]+)", js_text):
        assert "feature-state" not in filter_match.group(1), filter_match.group(1)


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
    assert len(listed_ids) > 60, "cacheDom ids array unexpectedly short"
    missing = [item for item in listed_ids if item not in shell.ids]
    assert not missing, f"JS references missing element ids: {missing}"

    for literal in re.findall(r'getElementById\("([^"]+)"\)', js_text):
        if literal.startswith("icon-"):
            assert literal in shell.ids, literal


def test_js_template_icons_exist_in_html(js_text, shell):
    # Icons are cloned from inert <template> elements; every dynamic icon name
    # used by the script (literal calls, layer icons and search badges) must exist.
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
    # Title and meta are spans inside a flex item; they must stack as blocks
    # so period and title never run together in the rendered option card.
    title_block = re.search(r"\.layer-option-title\s*\{([^}]*)\}", css_text)
    meta_block = re.search(r"\.layer-option-meta\s*\{([^}]*)\}", css_text)
    assert title_block and "display: block" in title_block.group(1)
    assert meta_block and "display: block" in meta_block.group(1)
    search_title_block = re.search(r"\.search-option-title\s*\{([^}]*)\}", css_text)
    search_sub_block = re.search(r"\.search-option-sub\s*\{([^}]*)\}", css_text)
    assert search_title_block and "display: block" in search_title_block.group(1)
    assert search_sub_block and "display: block" in search_sub_block.group(1)


def test_js_share_card_metric(js_text, shell):
    assert "share-card-metric" in shell.ids
    assert "function buildShareMetric" in js_text
    assert "dom.shareCardMetric.textContent = metric" in js_text
    assert "dom.shareCardMetric.hidden = !metric" in js_text
    for phrase in (
        "(record diretto)",
        "rinvio ad aggregazione (valori non attribuiti)",
        "nessun record diretto",
        "Stazione GRINS",
        "celle con valore numerico",
        "(non concentrazioni)",
        "nessun valore numerico",
    ):
        assert phrase in js_text, phrase
    metric_func = re.search(r"function buildShareMetric\(layer\) \{.*?\n  \}\n\n  function renderShareModal", js_text, re.S)
    assert metric_func, "buildShareMetric not found"
    body = metric_func.group(0)
    assert "land_pct" in body and "waste_total" in body and "waste_scope" in body
    assert "station_variables" in body and "station_points" in body
    assert "currentSubstance" in body and "getStationVariable" in body


def test_js_terms_chips_are_domain_aware(js_text, shell):
    assert "terms-chips-hint" in shell.ids
    assert "function chipMatchCountInDomain" in js_text
    assert "const domainChips = chemicalChips.filter(function (c) { return chipMatchCountInDomain(c, domain) > 0; });" in js_text
    assert "dom.termsChips.replaceChildren();\n    for (const chip of domainChips)" in js_text
    assert "Nell'indice Cibo" in js_text
    assert "Apri Acqua" in js_text
    assert 'openTerms("acqua", {})' in js_text
    assert "switchingDomain" in js_text


def test_css_info_modal_overflow_and_share_metric_and_caveat(css_text):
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
    caveat_span = re.search(r"\.caveat-chip span\s*\{([^}]*)\}", css_text)
    assert caveat_span, ".caveat-chip span rule missing"
    assert "-webkit-line-clamp: 2" in caveat_span.group(1)
    assert "text-overflow: ellipsis" not in caveat_span.group(1)
    assert "white-space: normal" in caveat_span.group(1)
    assert ".chips-hint" in css_text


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


def test_js_station_zero_vs_missing_and_missing_value_labels(js_text):
    # 0 finite cells is a numeric value class; only null/missing is hollow.
    assert 'const hasValue = ["==", ["typeof", ["get", prop]], "number"];' in js_text
    assert '[">", ["get", prop], 0]' not in js_text
    assert "if (Number(c.min) === 0 && Number(c.max) === 0) continue;" not in js_text
    assert "if (finite !== null) return classColorForValue(finite, classes) || MISSING_COLOR;" in js_text
    assert "if (finite !== null) return tooltipNode" in js_text
    # Missing labels come from meta; no stale geometry/record labels in code.
    assert "Geometria non disponibile" not in js_text
    assert "Record diretto senza valore numerico pubblicato" in js_text


def test_js_terms_filters_in_hash_state(js_text):
    assert 'params.set("terms_q", String(state.termsQuery))' in js_text
    assert 'params.set("terms_chip", String(state.termsChip))' in js_text
    assert 'typeof h.terms_q === "string"' in js_text
    assert 'typeof h.terms_chip === "string"' in js_text
