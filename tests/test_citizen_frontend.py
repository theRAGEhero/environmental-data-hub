"""Static acceptance checks for the CosaCiCirconda.it v3.1 citizen frontend.

These tests inspect the shipped files only: no browser, no network and no
server are required. They guard the local-only asset contract, split CSS
tokens/themes/responsive rules, local PMTiles/Natural Earth cartography,
thematic clustering and uncertainty encoding, discovery/content integration,
chart module integration, lazy loading, share-card download, hash state,
accessibility rules, CSP safety and the absence of synthetic contamination
values. Browser interaction checks are performed separately by the
orchestrator.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
import textwrap
from html.parser import HTMLParser
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = REPO_ROOT / "web" / "citizen"
HTML_PATH = WEB_DIR / "index.html"
TOKENS_PATH = WEB_DIR / "tokens.css"
CSS_PATH = WEB_DIR / "citizen.css"
RESPONSIVE_PATH = WEB_DIR / "responsive.css"
JS_PATH = WEB_DIR / "citizen.js"
CARTOGRAPHY_PATH = WEB_DIR / "cartography.js"
SHARE_CARD_PATH = WEB_DIR / "share-card.js"
CHARTS_PATH = WEB_DIR / "charts.js"
CONTENT_PATH = WEB_DIR / "content.js"
ASSETS_DIR = WEB_DIR / "assets"
SYMBOL_PATH = ASSETS_DIR / "cosacicirconda-symbol.png"
FAVICON_32_PATH = ASSETS_DIR / "favicon-32.png"
APPLE_TOUCH_ICON_PATH = ASSETS_DIR / "apple-touch-icon.png"
ICON_192_PATH = ASSETS_DIR / "icon-192.png"
ICON_512_PATH = ASSETS_DIR / "icon-512.png"
ICON_MASKABLE_512_PATH = ASSETS_DIR / "icon-maskable-512.png"
MANIFEST_PATH = WEB_DIR / "manifest.webmanifest"
DOCS_DIR = REPO_ROOT / "docs" / "citizen"
ACCEPTANCE_PATH = DOCS_DIR / "acceptance.json"
SOURCE_LOGO_PATH = DOCS_DIR / "assets" / "cosacicircondalogo-source.png"

ALLOWED_TECHNICAL_URL = "http://127.0.0.1:8868/platform/index.html"
APP_JS_PATHS = [JS_PATH, CARTOGRAPHY_PATH, SHARE_CARD_PATH, CHARTS_PATH, CONTENT_PATH]
ALL_CSS_PATHS = [TOKENS_PATH, CSS_PATH, RESPONSIVE_PATH]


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
def tokens_text() -> str:
    return _read(TOKENS_PATH)


@pytest.fixture(scope="module")
def css_text() -> str:
    return _read(CSS_PATH)


@pytest.fixture(scope="module")
def responsive_text() -> str:
    return _read(RESPONSIVE_PATH)


@pytest.fixture(scope="module")
def all_css_text() -> str:
    return "\n".join(_read(path) for path in ALL_CSS_PATHS)


@pytest.fixture(scope="module")
def js_text() -> str:
    return _read(JS_PATH)


@pytest.fixture(scope="module")
def cartography_text() -> str:
    return _read(CARTOGRAPHY_PATH)


@pytest.fixture(scope="module")
def share_card_text() -> str:
    return _read(SHARE_CARD_PATH)


@pytest.fixture(scope="module")
def charts_text() -> str:
    return _read(CHARTS_PATH)


@pytest.fixture(scope="module")
def content_text() -> str:
    return _read(CONTENT_PATH)


@pytest.fixture(scope="module")
def app_js_text() -> str:
    return "\n".join(_read(path) for path in APP_JS_PATHS)


@pytest.fixture(scope="module")
def shell() -> _ShellParser:
    parser = _ShellParser()
    parser.feed(_read(HTML_PATH))
    parser.close()
    return parser


# ---------------------------------------------------------------------------
# Local assets, script order, CSP and HTML safety
# ---------------------------------------------------------------------------


def test_required_files_exist_and_are_local_assets():
    for relative in (
        "index.html",
        "tokens.css",
        "citizen.css",
        "responsive.css",
        "citizen.js",
        "cartography.js",
        "share-card.js",
        "charts.js",
        "content.js",
        "assets/cosacicirconda-symbol.png",
        "assets/favicon-32.png",
        "assets/apple-touch-icon.png",
        "assets/icon-192.png",
        "assets/icon-512.png",
        "assets/icon-maskable-512.png",
        "manifest.webmanifest",
        "vendor/maplibre-gl.js",
        "vendor/maplibre-gl.css",
        "vendor/maplibre-gl.LICENSE.txt",
        "vendor/pmtiles.js",
        "vendor/pmtiles.LICENSE.txt",
        "fonts/manrope-latin-wght-normal.woff2",
        "fonts/newsreader-latin-wght-normal.woff2",
    ):
        path = WEB_DIR / relative
        assert path.is_file(), relative
        assert path.stat().st_size > 0, relative
    assert not (WEB_DIR / "favicon.svg").exists()
    assert (WEB_DIR / "vendor/maplibre-gl.js").stat().st_size > 100_000
    assert (WEB_DIR / "vendor/pmtiles.js").stat().st_size > 1_000
    assert (WEB_DIR / "fonts/manrope-latin-wght-normal.woff2").read_bytes()[:4] == b"wOF2"
    assert (WEB_DIR / "fonts/newsreader-latin-wght-normal.woff2").read_bytes()[:4] == b"wOF2"


def test_html_references_only_local_assets_and_script_order(shell):
    referenced_links: list[str] = []
    referenced_scripts: list[str] = []
    for tag, attrs in shell.tags:
        if tag == "link":
            href = attrs.get("href")
            assert href, f"link without href: {attrs}"
            referenced_links.append(href)
            assert not re.match(r"^(?:https?:)?//", href), href
            assert (WEB_DIR / href).resolve().is_file(), f"missing local asset: {href}"
        if tag == "script":
            assert "src" in attrs and attrs["src"], "scripts must be external files, not inline"
            src = attrs["src"]
            referenced_scripts.append(src)
            assert not re.match(r"^(?:https?:)?//", src), src
            assert (WEB_DIR / src).resolve().is_file(), f"missing local script: {src}"
        if tag == "img":
            src = attrs.get("src")
            if src is None:
                assert attrs.get("id") == "share-image", f"img without src: {attrs}"
                continue
            assert re.match(r"^assets/[A-Za-z0-9._/-]+\.png$", src), f"img src must be a local assets PNG: {attrs}"
            assert not re.match(r"^(?:https?:)?//", src), src
            assert not src.startswith("data:"), src
            assert (WEB_DIR / src).resolve().is_file(), f"missing local image: {src}"
    for expected in (
        "vendor/maplibre-gl.css",
        "tokens.css",
        "citizen.css",
        "responsive.css",
        "assets/favicon-32.png",
        "assets/apple-touch-icon.png",
        "manifest.webmanifest",
    ):
        assert expected in referenced_links, expected
    assert "favicon.svg" not in referenced_links
    for expected in ("vendor/maplibre-gl.js", "vendor/pmtiles.js", "content.js", "charts.js", "cartography.js", "share-card.js", "citizen.js"):
        assert expected in referenced_scripts, expected
    order = [referenced_scripts.index(name) for name in ("content.js", "charts.js", "cartography.js", "share-card.js", "citizen.js")]
    assert order == sorted(order), referenced_scripts
    assert referenced_scripts.index("vendor/maplibre-gl.js") < referenced_scripts.index("citizen.js")
    assert referenced_scripts.index("vendor/pmtiles.js") < referenced_scripts.index("citizen.js")
    assert shell.script_inline == []


def test_html_has_no_inline_handlers_or_style_attributes(shell):
    for tag, attrs in shell.tags:
        for name in attrs:
            assert not name.startswith("on"), f"inline handler on <{tag}>: {name}"
            assert name != "style", f"inline style on <{tag}>"
        if tag == "style":
            pytest.fail("inline <style> block found; styles belong in the CSS files")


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


def test_html_required_structure_roles_and_single_category_nav(shell, html_text):
    assert re.search(r'<html[^>]+lang="it"', html_text)
    assert re.search(r'<meta[^>]+name="viewport"', html_text)
    assert "CosaCiCirconda.it" in html_text
    required_ids = {
        "skip-link",
        "map",
        "map-labels",
        "cluster-badges",
        "map-tooltip",
        "scale-context",
        "loading-overlay",
        "loading-text",
        "error-overlay",
        "error-message",
        "retry-button",
        "topbar",
        "brand-home",
        "search-wrap",
        "search-toggle",
        "search-panel",
        "search-input",
        "search-close",
        "search-results",
        "theme-toggle",
        "layers-fab",
        "open-info",
        "open-share",
        "category-strip",
        "category-strip-inner",
        "discovery-strip",
        "discovery-strip-inner",
        "discovery-context",
        "discovery-context-title",
        "discovery-context-meta",
        "discovery-context-text",
        "discovery-context-close",
        "app-status",
        "legend-card",
        "legend-category",
        "legend-period",
        "legend-title",
        "legend-layers",
        "legend-toggle",
        "legend-body",
        "legend-context",
        "legend-unit",
        "legend-mode",
        "legend-note",
        "legend-uncertainty",
        "legend-items",
        "legend-status-items",
        "filter-details",
        "layer-selectors",
        "legend-method",
        "legend-method-body",
        "layer-status",
        "legend-source",
        "legend-caveat",
        "legend-caveat-text",
        "explorer-panel",
        "panel-grab",
        "panel-close",
        "layers-view",
        "layers-title",
        "layers-subtitle",
        "layer-options",
        "substance-block",
        "substance-chips",
        "layer-callout",
        "layer-notes",
        "terms-view",
        "terms-search",
        "terms-search-clear",
        "terms-chips",
        "terms-chips-hint",
        "terms-air-chips",
        "terms-results",
        "terms-more",
        "unavailable-view",
        "unavailable-info-btn",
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
        "detail-grab",
        "detail-title",
        "detail-sub",
        "detail-body",
        "detail-close",
        "modal-backdrop",
        "info-modal",
        "info-title",
        "info-status-title",
        "info-status-text",
        "info-counts",
        "info-boundary-note",
        "info-geometry-note",
        "info-basemap-attribution",
        "info-sources-dynamic",
        "info-basemap-dynamic",
        "info-limitations-dynamic",
        "info-vocab-dynamic",
        "info-technical-status",
        "info-missing",
        "info-method-dynamic",
        "info-glossary-intro",
        "info-substances",
        "info-glossary-sources",
        "style-select",
        "info-atlas",
        "share-modal",
        "share-card",
        "share-image",
        "share-card-title",
        "share-card-subtitle",
        "share-card-selectors",
        "share-card-metric",
        "share-card-layer",
        "share-card-period",
        "share-card-source",
        "share-card-caveat",
        "share-card-disclaimer",
        "share-url",
        "share-copy",
        "share-local-note",
        "share-download",
        "share-native",
        "toast",
    }
    missing = required_ids - shell.ids
    assert not missing, f"missing required ids: {sorted(missing)}"
    assert "category-tabs" not in shell.ids, "duplicate category tabs must be removed from the explorer"
    assert "category-tabs" not in html_text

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
    explorer_attrs = next(attrs for tag, attrs in shell.tags if tag == "aside" and attrs.get("id") == "explorer-panel")
    assert explorer_attrs.get("aria-hidden") == "true"
    assert "inert" in explorer_attrs

    # Exactly one environmental category navigation with five pills.
    cat_buttons = [attrs for tag, attrs in shell.tags if tag == "button" and "data-category" in attrs]
    assert [attrs.get("data-category") for attrs in cat_buttons] == ["suolo", "aria", "acqua", "cibo", "siti"]
    cat_strip_index = next(i for i, (tag, attrs) in enumerate(shell.tags) if tag == "nav" and attrs.get("id") == "category-strip")
    assert all(attrs.get("data-category") for attrs in cat_buttons)
    text = shell.text()
    for label in ("Suolo", "Aria", "Acqua", "Cibo", "Siti contaminati"):
        assert label in text, label
    assert "industrie" not in [attrs.get("data-category") for attrs in cat_buttons]

    # Discovery strip: active citizen paths plus one muted disabled chip.
    assert "Emissioni industriali — non disponibili" in html_text
    discovery_buttons = [attrs for tag, attrs in shell.tags if tag == "button" and "data-discovery" in attrs]
    assert len(discovery_buttons) >= 6
    disabled = next(attrs for attrs in discovery_buttons if attrs.get("data-discovery") == "emissioni")
    assert disabled.get("aria-disabled") == "true"
    assert disabled.get("title")
    assert "In vista" in html_text

    assert "Cerca un comune o una sostanza" in html_text
    assert "Dati e metodo" in html_text
    assert "Condividi" in html_text
    assert "Questo indice non contiene dati geografici" in html_text
    assert "Dati non disponibili" in html_text
    assert "Come leggere i livelli di evidenza" in html_text
    assert "Nessun punteggio composito" in html_text
    assert "22 domande" in html_text
    assert "Condividi la vista" in html_text
    assert "Scarica immagine" in html_text
    assert "Il link e l'immagine valgono solo su questa istanza locale" in html_text

    for tag, attrs in shell.tags:
        if tag == "button":
            assert attrs.get("type") == "button", f"button without explicit type: {attrs}"

    for control_id in ("search-toggle", "legend-toggle", "layers-fab", "legend-layers"):
        attrs = next(a for t, a in shell.tags if t == "button" and a.get("id") == control_id)
        assert "aria-expanded" in attrs, control_id
        assert "aria-controls" in attrs, control_id
    assert cat_strip_index >= 0


def test_html_primary_copy_plain_italian_and_no_synthetic_contamination_values(shell, html_text, js_text, cartography_text, share_card_text):
    text = shell.text()
    for jargon in ("withheld", "internal_only", "candidato lessicale", "vintage", "eligible_values", "finite_parse_values", "SSD2", "FoodEx2", "EPSG", "valore nullo"):
        assert jargon not in text, jargon
    assert "Dati interni di prova — non pubblicabili" in text
    assert "Dati interni di prova — non pubblicabili" in html_text
    assert "non concentrazioni né superamenti" in html_text
    assert "non indica presenza, misura o superamento" in html_text
    assert "l'assenza di un record diretto è distinta dallo zero" in html_text
    assert "non valutato in questa versione" in html_text

    combined = html_text + "\n" + js_text + "\n" + cartography_text + "\n" + share_card_text
    for forbidden in ("µg/m³", "ug/m³", "mg/kg", "ng/L", "contaminazione elevata", "inquinamento elevato", "rischio sanitario elevato", "indice di rischio"):
        assert forbidden not in combined, forbidden
    assert not re.search(r"\d+(?:[.,]\d+)?\s*(?:µg|ug|mg|ng)\s*/\s*(?:m³|m3|kg|L)", combined)
    assert "7.892" not in html_text and "7.896" not in html_text
    assert "4 comuni" not in html_text


# ---------------------------------------------------------------------------
# CSS: tokens, themes, directions, components, responsive, accessibility
# ---------------------------------------------------------------------------


def test_css_tokens_local_fonts_themes_and_directions(tokens_text, all_css_text, css_text):
    assert 'font-family: "Manrope"' in tokens_text
    assert 'font-family: "Newsreader"' in tokens_text
    assert 'url("/fonts/manrope-latin-wght-normal.woff2")' in tokens_text
    assert 'url("/fonts/newsreader-latin-wght-normal.woff2")' in tokens_text
    css_urls = re.findall(r"url\(([^)]+)\)", all_css_text)
    assert css_urls, "expected local @font-face sources"
    for raw in css_urls:
        cleaned = raw.strip().strip("\"'")
        assert not re.match(r"^(?:https?:)?//", cleaned), cleaned
        assert not cleaned.startswith("data:"), cleaned
        assert cleaned.startswith("/fonts/"), cleaned
    assert "@import" not in all_css_text
    lowered = all_css_text.lower()
    for external in ("openstreetmap", "mapbox", "googleapis", "gstatic", "unpkg", "jsdelivr", "cloudflare", "arcgis", "cartocdn", "tile."):
        assert external not in lowered, external

    # Design directions + light/dark themes + system preference.
    assert 'html[data-style="atlas"]' in tokens_text
    assert 'html[data-style="contrast"]' in tokens_text
    assert 'data-theme="dark"' in tokens_text
    assert 'data-theme="light"' in tokens_text
    assert "prefers-color-scheme: dark" in tokens_text
    assert "--sea:" in tokens_text and "--land:" in tokens_text and "--ink:" in tokens_text
    assert "#cfe2e4" in tokens_text
    assert "#a8cfd6" in tokens_text
    assert "#0b2225" in tokens_text and "#123f4a" in tokens_text
    assert "data-style" in all_css_text

    assert ":focus-visible" in css_text
    assert "100dvh" in all_css_text
    assert "env(safe-area-inset-bottom" in all_css_text
    assert "backdrop-filter" in css_text
    assert "min-height: 44px" in all_css_text or "height: 44px" in all_css_text
    assert ".maplibregl-ctrl-group" in css_text
    assert ".loading-overlay" in css_text
    assert ".error-overlay" in css_text
    assert ".share-card" in css_text
    assert ".detail-panel" in css_text
    assert ".terms-banner" in css_text
    assert ".category-strip" in css_text
    for selector in (
        ".map-labels",
        ".map-label",
        ".cluster-badge",
        ".discovery-strip",
        ".discovery-chip",
        ".discovery-context",
        ".dashboard-panel",
        ".layer-selectors",
        ".filter-details",
        ".legend-uncertainty",
        ".chart-svg",
        ".internal-badge",
        ".info-substance-card",
        ".share-local-note",
        ".theme-icon-sun",
        ".scale-context",
        ".legend-context",
        ".legend-mode",
        ".legend-method",
        ".cluster-badge-bar",
        ".detail-card--chart-prominent",
        ".share-card--rendered .share-card-body",
        ".map-label--locality",
        "body.dashboard-open .scale-context",
        "body.dashboard-open .legend-card",
    ):
        assert selector in css_text, selector
    assert ".category-tabs" not in css_text, "dead v2 duplicate category tabs CSS should be removed"


def test_css_responsive_mobile_sheets_touch_and_no_truncated_caveats(responsive_text, all_css_text, css_text):
    assert "@media (max-width: 760px)" in responsive_text
    assert "@media (max-width: 430px)" in responsive_text
    assert "@media (max-width: 390px)" in responsive_text
    assert "@media (max-width: 360px)" in responsive_text
    assert "@media (prefers-reduced-motion: reduce)" in responsive_text
    assert "orientation: landscape" in responsive_text
    assert "max-height: 62dvh" in responsive_text
    assert "max-height: 68dvh" in responsive_text
    assert "overscroll-behavior: contain" in responsive_text
    assert "sheet-grab" in responsive_text
    assert "is-collapsed" in css_text
    assert "body.sheet-open" in responsive_text or "body.sheet-open" in css_text
    assert "body.detail-open" in responsive_text or "body.detail-open" in css_text
    assert "body.dashboard-open" in responsive_text or "body.dashboard-open" in css_text
    assert "env(safe-area-inset-bottom" in all_css_text
    assert "min-height: 44px" in responsive_text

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
    assert share_metric and "overflow-wrap: anywhere" in share_metric.group(1)
    dashboard_body = re.search(r"\.dashboard-body\s*\{([^}]*)\}", css_text)
    assert dashboard_body and "overscroll-behavior: contain" in dashboard_body.group(1)
    assert ".chart-table-wrap" in css_text and ".data-table-wrap" in css_text
    assert "pointer-events: none" in css_text
    assert "text-shadow" in css_text
    assert ".map-label--country" in css_text


# ---------------------------------------------------------------------------
# JS safety, single fetch, lazy loading and module responsibilities
# ---------------------------------------------------------------------------


def test_js_is_csp_friendly_and_local_only(app_js_text, js_text):
    for path in APP_JS_PATHS:
        text = _read(path)
        assert "eval(" not in text, path.name
        assert "new Function" not in text, path.name
        assert "Function(" not in text, path.name
        assert "document.write" not in text, path.name
        assert "innerHTML" not in text, path.name
        assert "outerHTML" not in text, path.name
        assert "insertAdjacentHTML" not in text, path.name
        assert not re.search(r"https?://", text), f"{path.name}: JS must not contain external URLs"
        assert "XMLHttpRequest" not in text, path.name
        assert "WebSocket" not in text, path.name
        assert "sendBeacon" not in text, path.name
        assert not re.search(r'setAttribute\(\s*["\']style["\']', text), f"{path.name}: no inline style attributes"
        assert 'style="' not in text, f"{path.name}: no style string attributes"
    lowered = app_js_text.lower()
    for external in ("mapbox", "googleapis", "gstatic", "unpkg", "jsdelivr", "cloudflare", "arcgis", "cartocdn", "analytics", "gtag", "plausible", "matomo", "segment.io"):
        assert external not in lowered, external
    for lib in ("chart.js", "plotly", "echarts", "d3.min", "d3.select"):
        assert lib not in lowered, lib
    assert js_text.count("fetch(") == 1
    for path in (CARTOGRAPHY_PATH, SHARE_CARD_PATH, CHARTS_PATH, CONTENT_PATH):
        assert "fetch(" not in _read(path), path.name
    assert re.search(r'fetch\(\s*url\s*,\s*\{\s*credentials:\s*"same-origin"', js_text)
    assert "DATA_PATHS" in js_text
    assert "function loadCachedJson" in js_text
    assert "jsonCache" in js_text
    assert "function dataUrl" in js_text
    assert 'if (raw.indexOf("/data/") === 0) return raw;' in js_text
    assert 'return "/data/" + raw.replace' in js_text


def test_js_home_layer_and_lazy_loading_contract(js_text):
    assert 'const HOME_LAYER = "suolo-consumo";' in js_text
    assert 'const HOME_CATEGORY = "suolo";' in js_text
    assert "const HOME_SELECTORS = {};" in js_text
    # EEA air remains a first-class discovery view.
    assert '"no2"' in js_text and '"2024-01-15T12:00:00"' in js_text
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
    # Large resources must not be fetched eagerly in loadAll/with fetchJson.
    for eager in (
        "fetchJson(DATA_PATHS.municipalities)",
        "fetchJson(DATA_PATHS.stations)",
        "fetchJson(DATA_PATHS.terms)",
        "fetchJson(DATA_PATHS.atlas)",
    ):
        assert eager not in js_text, eager
    for fn in ("function ensureMunicipalities", "function ensureStations", "function ensureTerms", "function ensureAtlas"):
        assert fn in js_text, fn
    assert "fetchJson(DATA_PATHS.meta)" in js_text
    assert "loadCachedJson(DATA_PATHS.basemapSources)" in js_text
    assert "function loadAll" in js_text
    assert "applySeq" in js_text
    load_all = re.search(r"async function loadAll\(\) \{.*?\n  \}\n", js_text, re.S)
    assert load_all, "loadAll not found"
    body = load_all.group(0)
    assert "fetchJson(DATA_PATHS.meta)" in body
    assert "basemapSources" in body
    assert "Promise.all" in body
    assert "municipalities.geojson" not in body.replace("DATA_PATHS.basemapSources", "")
    assert "municipalitiesGeo" not in body or "= null" in body
    for token in (
        "setSourceDataIfMap",
        "slimFeatureCollection",
        "Caricamento dei dati del livello in corso",
        "function handleLayerLoadError",
        "Impossibile caricare i dati di",
        "function setAppStatus",
        "ensureMunicipalities",
        "ensureStations",
        "ensureTerms",
        "ensureAtlas",
        "state.param",
        "state.time",
        "state.date",
        "state.year",
        "state.matrix",
        "state.status",
    ):
        assert token in js_text, token


def test_js_cartography_pmtiles_fallback_attribution_and_palettes(cartography_text, js_text):
    assert "window.TerraCartography" in cartography_text
    assert "function preparePmtiles" in cartography_text
    assert "function registerPmtilesProtocol" in cartography_text
    assert "new window.pmtiles.Protocol()" in cartography_text
    assert 'addProtocol("pmtiles"' in cartography_text
    assert 'pmtiles://' in cartography_text
    assert '"/data/basemap/italy.pmtiles"' in cartography_text
    assert "window.location.origin" in cartography_text
    assert "basemapSources.pmtiles" in cartography_text or "basemapSources && typeof basemapSources" in cartography_text
    assert "maxzoom: 13" in cartography_text
    assert "© OpenStreetMap contributors" in cartography_text
    assert "Protomaps" in cartography_text
    assert "Natural Earth (pubblico dominio)" in cartography_text
    assert "function installNaturalEarth" in cartography_text
    assert "const BASEMAP_TERRAIN_BOUNDS = [[-15, 66], [41, 66], [41, 27], [-15, 27]];" in cartography_text
    assert "top-left, top-right, bottom-right, bottom-left" in cartography_text
    assert "type: \"image\"" in cartography_text
    assert '"/data/basemap/terrain.jpg"' in cartography_text
    for layer_id in (
        "basemap-ne-land",
        "basemap-pmtiles-earth",
        "basemap-pmtiles-landuse",
        "basemap-pmtiles-water-ocean",
        "basemap-pmtiles-water",
        "basemap-pmtiles-water-rivers",
        "basemap-pmtiles-rivers",
        "basemap-pmtiles-road-highway",
        "basemap-pmtiles-road-major",
        "basemap-pmtiles-road-minor",
        "basemap-pmtiles-road-path",
        "basemap-pmtiles-road-bridges",
        "basemap-pmtiles-road-tunnels",
        "basemap-pmtiles-buildings",
    ):
        assert layer_id in cartography_text, layer_id
    assert "basemap-pmtiles-boundaries" not in cartography_text
    assert '["==", "$type", "Polygon"]' in cartography_text
    assert '["==", "$type", "LineString"]' in cartography_text
    for ne_layer in ("basemap-countries-line", "basemap-regions-line", "basemap-lakes-fill", "basemap-rivers-line", "basemap-terrain"):
        assert ne_layer in cartography_text, ne_layer
    for palette_token in ("light:", "dark:", "atlas:", "contrast:", "sea:", "land:", "water:", "roadFill:", "clusterFill:"):
        assert palette_token in cartography_text, palette_token
    assert "function applyBasemapTheme" in cartography_text
    assert "function removePmtiles" in cartography_text
    assert "glyphs:" not in js_text and "glyphs:" not in cartography_text
    assert "sprite:" not in js_text and "sprite:" not in cartography_text
    assert not re.search(r"\btiles\s*:\s*\[", js_text + cartography_text)
    assert "maplibregl://" not in js_text

    assert "new window.maplibregl.Map" in js_text
    assert "maxBounds: [[-16, 26], [42, 67]]" in js_text
    assert "attributionControl: false" in js_text
    assert "preserveDrawingBuffer: true" in js_text
    assert "6.5, 35.4" in js_text and "18.7, 47.1" in js_text
    assert "TerraCartography.preparePmtiles" in js_text or "carto.preparePmtiles" in js_text
    assert "handlePmtilesFailure" in js_text
    assert "removePmtiles" in js_text
    assert "refreshAttribution" in js_text
    assert "function activeAttributionText" in js_text
    assert "ATTRIBUTION_PMTILES" in cartography_text
    assert "ATTRIBUTION_SHORT_NE" in cartography_text


def test_js_labels_and_cluster_badges(cartography_text, js_text, css_text):
    for token in (
        "function setupMapLabels",
        "function scheduleMapLabels",
        "function updateMapLabels",
        "MAJOR_CITY_NAMES",
        "function isMajorCityLabel",
        "function labelItemPriority",
        "function labelTypeCap",
        "labelOverlaps = true",
        "mapInstance.project([item.lon, item.lat])",
        "zoom < item.minzoom || zoom > item.maxzoom",
        "function updateClusterBadges",
        "queryRenderedFeatures({ layers: [layerId] })",
        "cluster_id",
        "point_count",
        "cluster-badge",
        "pointer-events: none",
    ):
        assert token in cartography_text or token in js_text, token
    for city in ("Roma", "Milano", "Napoli", "Torino", "Venezia", "Firenze", "Palermo"):
        assert f'"{city}"' in cartography_text, city
    assert "if (item.type === \"country\") return 0;" in cartography_text
    assert "return isMajorCityLabel(item) ? 1 : 3;" in cartography_text
    assert "if (item.type === \"region\") return 2;" in cartography_text
    assert "if (item.type === \"mountain\") return 4;" in cartography_text
    assert "if (item.type === \"lake\") return 5;" in cartography_text
    assert "if (item.type === \"river\") return 6;" in cartography_text
    assert "TerraCartography.setupMapLabels" in js_text
    assert "TerraCartography.updateClusterBadges" in js_text or "updateClusterBadges(map, dom.clusterBadges" in js_text
    assert ".map-labels" in css_text and ".cluster-badge" in css_text
    labels_css = re.search(r"\.map-labels,\s*\.cluster-badges\s*\{([^}]*)\}", css_text) or re.search(r"\.map-labels\s*\{([^}]*)\}", css_text)
    assert labels_css and "pointer-events: none" in labels_css.group(1)
    assert "body.dashboard-open .map-labels" in css_text


def test_js_clustering_config_neutral_clusters_and_legends(js_text, css_text):
    assert "cluster: true" in js_text
    assert "clusterRadius: 40" in js_text
    assert "clusterRadius: 38" in js_text
    assert "clusterMaxZoom: 10" in js_text
    assert "cluster: false" in js_text
    assert 'filter: ["has", "point_count"]' in js_text
    assert 'filter: ["!", ["has", "point_count"]]' in js_text
    assert 'const CLUSTER_HIT_FILL = "rgba(0, 0, 0, 0)";' in js_text
    assert '"circle-color": CLUSTER_HIT_FILL' in js_text
    assert '"circle-opacity": 0' in js_text
    assert "const CLUSTER_NOTE" in js_text
    assert "non la gravità dell'inquinamento" in js_text
    assert "I numeri nei cerchi raggruppati indicano il numero di stazioni o record raggruppati in questa vista" in js_text
    assert "function buildClusterTooltip" in js_text
    assert "function zoomIntoCluster" in js_text
    assert "getClusterExpansionZoom" in js_text
    assert ".cluster-badge" in css_text
    assert "cluster-badge" in js_text or "cluster-badge" in _read(CARTOGRAPHY_PATH)
    assert ".cluster-badge-bar" in css_text
    assert "cluster-badge-seg" in _read(CARTOGRAPHY_PATH)
    # Default thematic numeric layers are unclustered and use value-driven
    # computed radii (MapLibre rejects nested zoom interpolation in radius).
    assert ': (computed.radiusPaint || ["get", "__radius"]);' in js_text
    assert "ringRadius = [\"+\", [\"get\", \"__radius\"], 2];" in js_text
    assert "__statusIndex" in js_text
    assert "clusterComposition" in js_text
    assert 'clusterProperties[keys[i]] = ["+", ["case", ["==", ["get", "__statusIndex"], i], 1, 0]]' in js_text
    assert '"__nOther"' in js_text
    assert '["<", ["get", "__statusIndex"], 0]' in js_text
    assert "MOSAICO_CLUSTER_NOTE" in js_text
    assert "COVERAGE_CLUSTER_NOTE" in js_text
    assert "Composizione degli stati amministrativi documentati; non indica gravità, rischio o prevalenza." in js_text
    assert "N elementi raggruppati in questa vista; conteggio neutro, non un valore ambientale o una gravità." in js_text
    assert "Vista Copertura: conteggi neutri di stazioni/punti; i colori dei valori non sono mostrati." in js_text
    # cluster numbers must not use concentration colours
    cluster_layer = re.search(r'id: clusterId,.*?\n\s*\}\);', js_text, re.S)
    assert cluster_layer, "dynamic cluster layer not found"
    assert "__color" not in cluster_layer.group(0)
    assert '"circle-color": coverage ? FALLBACK_STATION_COLOR : ["get", "__color"]' in js_text


def test_js_environmental_encoding_uncertainty_and_filters(js_text):
    for token in (
        "below_loq",
        "not_determined",
        "other_text",
        "no_sample",
        "WATER_BELOW_LOQ_FALLBACK",
        "WATER_NOT_DETERMINED_FALLBACK",
        "WATER_OTHER_TEXT_FALLBACK",
        "WATER_NO_SAMPLE_FALLBACK",
        "NO_VALUE_FILL",
        'flag === 1 ? "#ffffff" : ACCENT_CSS',
        "__ring",
        "__ringColor",
        "__ring2",
        "UNCERTAINTY_RING_COLOR",
        "MOSAICO_CONVENTIONAL_RING",
        "MOSAICO_OUTSIDE_RING",
        "EEA_CROSSWALK_NOTE",
        "EEA_CROSSWALK_NOTE + (eeaUnmatched !== null",
        "Posizione provvisoria: coordinate dal registro GRINS tramite abbinamento per codice stazione candidato, non verificate da EEA",
        "candidate_crosswalk",
        "stations_unmatched",
        "stazioni escluse",
        "municipality_match",
        "outside_municipality",
        "coordinate_uncertainty",
        "conventional_coordinates",
        "mosaicoUncertaintyInfo",
        "MOSAICO_UNCERTAINTY_NOTE",
        "Posizione (incertezza geografica)",
        "Tutte le posizioni",
        "Solo coordinate convenzionali",
        "Solo fuori dal comune indicato",
        "Solo posizioni incerte",
        "Coordinate convenzionali",
        "Fuori dal comune indicato",
        "Comuni senza geometria",
        "Classi di visualizzazione (quantili), non soglie.",
        "CLASS_VIZ_FIXED_NOTE",
        "CLASS_FIXED_NOTE",
        "Unità: ",
        "state.uncertainty",
        'dataset: { uncertaintyValue: opt.value }',
        "uncertainty",
        'params.set("uncertainty"',
        "function buildMosaicoComputed",
        "uncertaintyFilter",
        "filteredCount",
        "totalCount",
        "procedimento amministrativo, non sito unico né misura di severità",
        "non siti unici né prevalenza",
        "by_contamination_status",
        "distinct_national_ids",
        "duplicate_id_rows",
        "epoch_1970_dates",
        "Non sono siti unici né misure di prevalenza",
    ):
        assert token in js_text, token
    assert "radiusPaint: [\"interpolate\", [\"linear\"], [\"zoom\"], 4, 2.1, 7, 3.4, 10, 5.5, 12, 7.5]" in js_text
    assert "function mosaicoUncertaintyInfo" in js_text
    assert "function countFromRaw" in js_text
    # No arbitrary coordinate correction is applied to uncertain positions.
    assert "coordinate_correction" not in js_text.lower()
    assert "shiftCoordinates" not in js_text


def test_js_chart_module_and_content_integration(js_text, charts_text, content_text, css_text):
    assert "root.TerraCharts = api" in charts_text
    assert "buildLineChartFigure: buildLineChartFigure" in charts_text
    assert "buildChartDataTable: buildChartDataTable" in charts_text
    assert "function buildLineChartFigure(samples, opts) {\n    return window.TerraCharts.buildLineChartFigure(samples, opts);\n  }" in js_text
    assert "function buildChartDataTable(samples, opts) {\n    return window.TerraCharts.buildChartDataTable(samples, opts);\n  }" in js_text
    assert "window.TerraCharts.buildChartDataTable" in js_text
    assert "appendChartTableDetails" in js_text
    assert "connect: false" in js_text
    assert "connect: false" in js_text.split("renderWaterDetail")[-1]
    # Real timestamps for chart samples (not array indices).
    assert "t: times[i]" in js_text
    assert "t: key" in js_text
    assert "t: dateStr" in js_text
    assert "censorY:" in js_text
    assert "variant: \"censor\"" in js_text
    assert "showAllMarkers" in js_text or "connect: false" in js_text
    assert ".chart-figure" in css_text and ".chart-table-wrap" in css_text and ".chart-dot--censor" in css_text
    assert "data-table-wrap--tall" not in js_text or "chart-table-wrap" in css_text
    # Old inline numeric-only water table must be gone; charts table and content API are used.
    assert 'const headers = ["Data", "Risultato grezzo", "Stato"];' not in js_text
    assert "buildChartDataTable(samples" in js_text
    assert "window.TIContent" in js_text
    for token in (
        "getSubstanceInfo",
        "SUBSTANCES",
        "DISCOVERY",
        "GLOSSARY_INTRO",
        "GLOSSARY_SOURCES",
        "LIMITS",
        "function appendSubstanceExplanation",
        "Che cos'è",
        "Cosa possiamo e non possiamo concludere",
        "Cosa misura l'osservazione",
        "TIContent",
    ):
        assert token in js_text or token in content_text, token
    assert "getSubstanceInfo: getSubstanceInfo" in content_text
    assert "root.TIContent = api" in content_text
    assert "root.TerraCharts = api" in charts_text


def test_js_hash_state_selection_point_uncertainty_theme_and_share(js_text, html_text):
    keys_match = re.search(r"const HASH_KEYS = \[(.*?)\];", js_text, re.S)
    assert keys_match, "HASH_KEYS array not found"
    keys = re.findall(r'"([a-z_]+)"', keys_match.group(1))
    assert keys == [
        "layer", "category", "lat", "lng", "zoom", "comune", "station", "point", "substance",
        "period", "terms_q", "terms_chip", "param", "time", "date", "year", "matrix", "status",
        "uncertainty", "view", "opacity", "explore", "food", "theme", "style", "discovery",
    ]
    assert "window.location.hash" in js_text
    assert "URLSearchParams" in js_text
    assert "window.history.replaceState" in js_text
    assert "serializeHash" in js_text
    assert "initStateFromHash" in js_text
    assert "buildShareUrl" in js_text
    for param in (
        'params.set("layer"', 'params.set("category"', 'params.set("lat"', 'params.set("lng"',
        'params.set("zoom"', 'params.set("period"', 'params.set("substance"', 'params.set("comune"',
        'params.set("station"', 'params.set("point"', 'params.set("terms_q"', 'params.set("terms_chip"',
        'params.set("param"', 'params.set("time"', 'params.set("date"', 'params.set("year"',
        'params.set("matrix"', 'params.set("status"', 'params.set("uncertainty"', 'params.set("view"',
        'params.set("opacity"', 'params.set("explore"', 'params.set("food"', 'params.set("theme"',
        'params.set("style"', 'params.set("discovery"',
    ):
        assert param in js_text, param
    assert 'kind === "water_sampling_points" || kind === "mosaico_points"' in js_text
    assert "state.selectedPointId" in js_text
    assert "selectedPointLayer === state.layer" in js_text
    assert "h.point" in js_text
    assert "pendingPointRaw" in js_text
    assert "ensureMunicipalities().then" in js_text
    assert "ensureStations().then" in js_text
    assert "navigator.clipboard" in js_text
    assert "writeText" in js_text
    assert 'execCommand("copy")' in js_text
    assert "navigator.share" in js_text
    assert "Copia link" in js_text
    assert 'aria-activedescendant' in js_text
    assert "role: \"option\"" in js_text or "role: \"combobox\"" in js_text
    assert "function buildShareMetric" in js_text
    assert "function buildSelectorSummary" in js_text
    assert "share-card-metric" in html_text
    assert "function renderShareModal" in js_text
    assert "shareUncertaintyText" in js_text
    assert "TerraShareCard" in js_text
    assert "renderShareCard" in js_text
    assert "shareDownload" in js_text
    assert "share-download" in html_text
    assert "share-local-note" in html_text
    assert "LOCAL_LINK_NOTE" in js_text
    assert "Dati interni di prova" in js_text
    assert "Anteprima locale" in _read(SHARE_CARD_PATH)
    assert "non pubblicabile" in _read(SHARE_CARD_PATH)
    assert "toDataURL" in _read(SHARE_CARD_PATH)
    for phrase in ("(record diretto)", "rinvio ad aggregazione (valori non attribuiti)", "nessun record diretto", "Stazione GRINS", "Inquinante:", "Parametro:", "Anno:", "Matrice:", "Stato di contaminazione:", "Posizione:", "Ora:", "Data:", "Record di procedura mostrati:", "posizioni incerte segnalate"):
        assert phrase in js_text, phrase
    assert "localStorage" in js_text
    assert "THEME_STORAGE_KEY" in js_text and "STYLE_STORAGE_KEY" in js_text
    assert "function setTheme" in js_text and "function setStyleName" in js_text
    assert "theme-toggle" in html_text and "style-select" in html_text
    assert "prefers-color-scheme: dark" in _read(TOKENS_PATH)
    assert "matchMedia" in js_text


def test_js_share_card_module_contract(share_card_text):
    assert "window.TerraShareCard" in share_card_text
    for token in (
        "function buildCardModel",
        "function drawShareCard",
        "function renderShareCard",
        "function downloadDataUrl",
        "function downloadShareCard",
        "createElement(\"canvas\")",
        "toDataURL",
        "drawImage",
        "Dati interni di prova — non pubblicabili",
        "Anteprima locale — non pubblicabile",
        "drawFallbackMap",
        "ctx.fillText",
    ):
        assert token in share_card_text, token
    assert "fetch(" not in share_card_text
    assert not re.search(r"https?://", share_card_text)
    assert "style=" not in share_card_text


def test_js_discovery_content_questions_context_and_coverage(js_text, html_text, content_text):
    assert "window.TIContent" in js_text
    assert "TIContent.DISCOVERY" in js_text or "content.DISCOVERY" in js_text
    for token in (
        "function renderDiscovery",
        "function renderDiscoveryContext",
        "function handleDiscoveryClick",
        "normalizeDiscoverySelectors",
        "discovery-context-title",
        "discovery-context-meta",
        "discovery-context-text",
        "discoveryEntries",
        "Copertura: ",
        "Periodo: ",
        "Emissioni industriali — non disponibili",
        "Emissioni industriali: non disponibili in questa versione",
        "resetSelectors: true",
        "selectorOverrides",
        "discovery: entry.id",
        "aria-disabled",
        "data-discovery",
        "data-target-layer",
        "data-target-category",
    ):
        assert token in js_text, token
    assert "DISCOVERY_FALLBACK" in js_text
    for phrase in ("Solo Veneto", "Solo Puglia", "Friuli-Venezia Giulia"):
        assert phrase in js_text, phrase
    content_questions = re.findall(r'question:\s*"([^"]+)"', content_text)
    assert content_questions, "TIContent.DISCOVERY questions not found"
    assert any("PFAS" in q for q in content_questions)
    assert any("PM10" in q for q in content_questions)
    assert any("territorio" in q for q in content_questions)
    assert any("acqua" in q for q in content_questions)
    assert any("gennaio 2024" in q for q in content_questions)
    assert "Emissioni industriali — non disponibili" in content_text
    assert "Solo Veneto" in content_text and "Solo Puglia" in content_text
    # Discovery independent of search: context banner not owned by search panel.
    assert 'id="discovery-context"' in html_text
    assert 'aria-label="Percorsi di scoperta"' in html_text


def test_js_info_modal_glossary_preferences_and_method(js_text, html_text):
    for token in (
        "function renderInfoModal",
        "function renderInfoSubstances",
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
        "info-basemap-dynamic",
        "info-vocab-dynamic",
        "info-technical-status",
        "Dati interni di prova — non pubblicabili",
        "INTERNAL_BADGE",
        "ensureAtlas",
        "style-select",
        "GLOSSARY_INTRO",
        "GLOSSARY_SOURCES",
        "SUBSTANCES",
        "info-substances",
        "info-glossary-intro",
        "info-glossary-sources",
        "ATTRIBUTION_PMTILES",
        "Natural Earth (pubblico dominio), fallback locale",
    ):
        assert token in js_text or token in html_text or token in _read(CARTOGRAPHY_PATH), token
    info_html = html_text.split('id="info-modal"', 1)[1].split("</section>", 1)[0]
    for phrase in ("Sostanze comuni e glossario", "Preferenze di lettura", "Sostanze comuni", "style-select", "info-substances", "info-glossary-intro", "info-glossary-sources"):
        assert phrase in info_html, phrase
    assert "22 domande" in html_text
    assert "Anteprima interna — dati non pubblicati" not in js_text
    assert "Dati interni di prova, non pubblicabili" in js_text


def test_js_details_hierarchy_technical_disclosure_and_limitations(js_text):
    for token in (
        "Dati tecnici e identificativi",
        "detail-metric",
        "formatItDateTime",
        "formatItDate",
        "Etichetta",
        "Verifica fonte:",
        "Ore senza riga",
        "Conteggi per codice di validità della fonte",
        "nessuna linea attraverso valori mancanti",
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
        "Risultati grezzi come riportati dalla fonte",
        "valori sotto limite mostrati come categorie, non come zero",
        "WATER_NO_AGG_NOTE",
        "Nessuna aggregazione tra campioni, date, matrici o parametri",
        "waterDisplayYear",
        '"2016"',
        "param.note",
        "latestByPoint",
        "date >= latestDate",
        "limitValue",
        "selectorDef(layer, \"matrix\")",
        "Risultato grezzo",
        "Non determinato",
        "function renderMosaicoDetail",
        "Procedimento amministrativo, non sito unico",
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
        "subject_type",
        "role",
        "reason",
        "sin_code",
        "01/01/1970",
        "Coordinate convenzionali",
        "EPSG:32632",
        "CRS fonte",
        "function renderEeaDetail",
        "function renderStationSeriesDetail",
        "function renderWaterDetail",
        "function renderMosaicoDetail",
        "function appendDynamicCandidateChooser",
        "record in questo punto",
        "detail-candidates",
        "function nearbyStationCodes",
        "function nearbyDynamicFids",
        "maxPx",
        "12",
        "function renderMunicipalityDetail",
        "function renderStationDetail",
        "function buildDataTable",
        "function buildHorizontalBarFigure",
        "function buildVerticalBarFigure",
        "function appendChartDetails",
        "Mostra i dati in tabella",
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
        "EFSA_VOCAB_NOTE",
        "PUGLIA_NOTE",
        "EFSA_PERIOD_NOTE",
        "function openDashboard",
        "function hideDashboard",
        "function loadDashboardForLayer",
        "function renderDashboardSelectors",
        "function renderDashboardContent",
        "function updateDashboardForSelection",
        "dashboardCache",
    ):
        assert token in js_text, token
    # Excluded Puglia fields must never be read/displayed.
    for forbidden_field in ("indice_qualita", "classe_qualita", "limite_qualita"):
        assert forbidden_field not in js_text, forbidden_field
    # EEA sentinel is handled before numeric assignment.
    sentinel_pos = js_text.find("Number(f) === -9999")
    numeric_pos = js_text.find('status = "numeric"', sentinel_pos)
    assert sentinel_pos != -1 and numeric_pos > sentinel_pos
    assert "-9999" in js_text
    assert "formatUnitValue(value, unit, 3)" in js_text
    # EEA raw hourly values and verification remain explicit; no aggregation.
    assert "EEA_TIME_NOTE" in js_text
    assert "nessuna media; sentinella -9999 esclusa; classe = visualizzazione, non soglia" in js_text
    assert "Verifica fonte:" in js_text
    assert "SERIES_NO_AGG_NOTE" in js_text


def test_js_measured_camera_padding_reduced_motion_and_map_events(js_text):
    assert "function visibleRect" in js_text
    assert "getBoundingClientRect" in js_text
    assert "function computeItaliaPadding" in js_text
    assert "function selectionPadding" in js_text
    assert "function topOverlayBottom" in js_text
    assert "function bottomSheetHeight" in js_text
    for dom_panel in ("dom.topbar", "dom.categoryStrip", "dom.discoveryStrip", "dom.discoveryContext", "dom.legendCard", "dom.detailPanel", "dom.dashboardPanel", "dom.explorerPanel"):
        assert dom_panel in js_text, dom_panel
    assert "computeItaliaPadding()" in js_text
    assert "selectionPadding()" in js_text
    assert "fitItalia" in js_text
    assert "map.fitBounds(ITALY_BOUNDS, { padding: computeItaliaPadding(), duration: duration });" in js_text
    assert "if (reducedMotion()) map.jumpTo(target)" in js_text
    assert "if (duration === 0) map.jumpTo(target)" in js_text
    assert "prefers-reduced-motion: reduce" in _read(RESPONSIVE_PATH)
    assert "motionDuration" in js_text
    assert "function attachMapEvents" in js_text
    assert 'map.on("move", scheduleMapLabels)' in js_text
    assert "map.on(\"moveend\"" in js_text


def test_js_strict_thematic_hiding_clustering_and_clear_on_non_geo(js_text):
    assert "function allThematicLayerIds" in js_text
    assert "function hideAllThematicLayers" in js_text
    assert 'setLayerVisibility(allThematicLayerIds(), "none")' in js_text
    assert "THEMATIC_BUILTIN_LAYER_IDS" in js_text
    for layer_id in (
        "municipalities-fill", "municipalities-line", "municipalities-hover", "municipalities-selected",
        "stations-cluster", "stations-circle", "stations-selected-halo", "stations-selected", "stations-hit",
    ):
        assert layer_id in js_text, layer_id
    choro = re.search(r"function applyChoroplethToMap\(layer\) \{.*?\n  \}", js_text, re.S)
    assert choro and "hideAllThematicLayers();" in choro.group(0)
    assert "stations" not in choro.group(0)
    stations = re.search(r"function applyStationsToMap\(layer\) \{.*?\n  \}", js_text, re.S)
    assert stations and "hideAllThematicLayers();" in stations.group(0)
    assert '"stations-cluster"' in stations.group(0)
    assert "municipalities-fill" not in stations.group(0)
    assert "hideAllThematicLayers();\n        addOrUpdateDynamicMapLayer" in js_text
    assert "runtime.layers = { circle: circleId, ring: ringId, ring2: ring2Id, halo: haloId, hit: hitId };" in js_text
    assert "if (doCluster) runtime.layers.cluster = clusterId;" in js_text
    assert "source.setData(computed.fc)" in js_text
    assert "clearSelectionOnly({ close: true })" in js_text
    assert "function resetMapState" in js_text
    assert "TerraCartography.resetOverlays" in js_text or "resetOverlays" in js_text
    assert "fallback-canvas" in js_text
    assert "WebGL" in js_text
    assert "Riprova" in _read(HTML_PATH) or "riprova" in js_text
    assert "function getSyntheticLayer" in js_text
    assert "missing_from_release: true" in js_text
    assert 'kind: "unavailable"' in js_text
    assert "Questo livello non è presente nel rilascio dati locale" in js_text


def test_js_accessibility_mobile_sheets_terminology_and_search(js_text, html_text):
    for token in (
        "function trapFocus",
        "function handleGlobalKeydown",
        "function enableSheetDrag",
        "function setLegendCollapsed",
        "function openExplorerSheet",
        "function hideExplorerSheet",
        "function syncLayerSheetAria",
        "function openDetailPanel",
        "function closeDetail",
        "inert",
        "aria-hidden",
        "aria-expanded",
        "aria-controls",
        "Escape",
        "Intl.DateTimeFormat",
        'new Intl.NumberFormat("it-IT"',
        "prettyUnit",
        "formatItDate",
        "formatItDateTime",
        "formatItDateTimeShort",
        "function performSearch",
        "function openSearchMobile",
        "function closeSearch",
        "aria-activedescendant",
        "function renderTermsView",
        "function openTerms",
        "function chipMatchCountInDomain",
        "const domainChips = chemicalChips.filter(function (c) { return chipMatchCountInDomain(c, domain) > 0; });",
        "Nell'indice Cibo",
        "Apri Acqua",
        "function waterStatusShortLabel",
        "function waterDisplayYear",
        "function sanitizePrimaryCopy",
        "function dashboardPlainCaveat",
        "TERM_DISCLAIMER",
        "Termine presente nell'indice della fonte: non indica presenza, misura o superamento",
        "celle giornaliere con valore numerico, non concentrazioni né superamenti",
        "Questo indice non contiene dati geografici",
        "Rinvio ad aggregazione — valori non attribuiti",
        "Nessun record diretto",
        "function dedupeMetaTokens",
        "function scrollActiveLayerIntoView",
        "function syncDiscoveryOverflow",
    ):
        assert token in js_text, token
    assert "categoryTabs" not in js_text
    assert "syncDesktopPanelAria" not in js_text
    assert "skip-link" in html_text and 'class="skip-link"' in html_text
    assert "aria-label=\"Percorsi di scoperta\"" in html_text
    assert "role=\"region\"" in html_text
    assert "aria-modal=\"true\"" in html_text


def test_js_curated_terms_and_legacy_dom_ids(js_text, shell):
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
    match = re.search(r"function cacheDom\(\) \{.*?const ids = \[(.*?)\];", js_text, re.S)
    assert match, "cacheDom ids array not found"
    listed_ids = re.findall(r'"([a-z0-9-]+)"', match.group(1))
    assert len(listed_ids) > 100, "cacheDom ids array unexpectedly short"
    missing = [item for item in listed_ids if item not in shell.ids]
    assert not missing, f"JS references missing element ids: {missing}"
    for literal in re.findall(r'getElementById\("([^"]+)"\)', js_text):
        if literal.startswith("icon-"):
            assert literal in shell.ids, literal
    expected_templates = {
        "map", "trash", "pin", "bars", "arrow", "arrowUpRight", "copy", "check",
        "close", "info", "external", "warning", "reset", "layers", "search",
        "download", "sun", "moon",
    }
    for name in expected_templates:
        assert ("icon-" + name) in shell.ids, f"missing icon template: icon-{name}"
    for name in set(re.findall(r'iconEl\("([a-zA-Z0-9]+)"\)', js_text)):
        assert ("icon-" + name) in shell.ids, f"missing icon template: icon-{name}"


# ---------------------------------------------------------------------------
# Misc: PNG assets, CSS braces, node syntax, const scanner
# ---------------------------------------------------------------------------


def _png_ihdr(path: Path) -> tuple[int, int, int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path.name
    assert data[12:16] == b"IHDR", path.name
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    assert data[-8:-4] == b"IEND", path.name
    return width, height, bit_depth, color_type


def test_brand_png_assets_are_local_and_well_formed():
    expected = {
        SYMBOL_PATH: (540, 512, 8, {6}),
        FAVICON_32_PATH: (32, 32, 8, {6}),
        APPLE_TOUCH_ICON_PATH: (180, 180, 8, {6}),
        ICON_192_PATH: (192, 192, 8, {6}),
        ICON_512_PATH: (512, 512, 8, {6}),
        ICON_MASKABLE_512_PATH: (512, 512, 8, {2, 6}),
    }
    for path, (width, height, bit_depth, color_types) in expected.items():
        assert path.is_file(), path.name
        actual_width, actual_height, actual_bit_depth, actual_color_type = _png_ihdr(path)
        assert (actual_width, actual_height) == (width, height), path.name
        assert actual_bit_depth == bit_depth, path.name
        assert actual_color_type in color_types, path.name


def test_owner_source_logo_asset_is_preserved():
    assert SOURCE_LOGO_PATH.is_file()
    digest = hashlib.sha256(SOURCE_LOGO_PATH.read_bytes()).hexdigest()
    assert digest == "1204e5a7d54b742ff4c7253f5954af6bcfa9752941d79a8ed913b5f1320488fc"
    width, height, bit_depth, color_type = _png_ihdr(SOURCE_LOGO_PATH)
    assert (width, height) == (1312, 1199)
    assert bit_depth == 8
    assert color_type == 6
    receipt_path = DOCS_DIR / "visual-identity-receipt.json"
    receipt_text = _read(receipt_path)
    receipt = json.loads(receipt_text)
    source = receipt["asset_provenance"]["source"]
    assert source["file"] == "docs/citizen/assets/cosacicircondalogo-source.png"
    assert source["preserved_source_path"] == "docs/citizen/assets/cosacicircondalogo-source.png"
    assert source["owner_filename"] == "cosacicircondalogo.png"
    assert source["sha256"] == digest
    assert (source["width"], source["height"]) == (1312, 1199)
    assert source["transparent_background"] is True
    assert source["no_genuine_svg"] is True
    assert "/home/" not in receipt_text


def test_referenced_asset_pngs_are_allowlisted(html_text):
    from edh import citizen_api

    manifest = json.loads(_read(MANIFEST_PATH))
    referenced = set(re.findall(r'(?:src|href)="(assets/[^"]+\.png)"', html_text))
    referenced.update(icon["src"] for icon in manifest["icons"])
    referenced.update(re.findall(r'"(assets/[A-Za-z0-9._/-]+\.png)"', _read(SHARE_CARD_PATH)))
    assert "assets/cosacicirconda-symbol.png" in referenced
    assert "assets/favicon-32.png" in referenced
    assert "assets/apple-touch-icon.png" in referenced
    shipped_assets = sorted(f"assets/{path.name}" for path in ASSETS_DIR.glob("*.png"))
    assert shipped_assets == sorted(referenced), (shipped_assets, sorted(referenced))
    assert "/favicon.svg" not in citizen_api.STATIC_ROUTES
    assert citizen_api.CONTENT_TYPES[".png"] == "image/png"
    for relative in shipped_assets:
        assert (WEB_DIR / relative).is_file(), relative
        assert citizen_api.STATIC_ROUTES.get("/" + relative) == relative, relative


def test_css_has_balanced_braces_each_file():
    for path in ALL_CSS_PATHS:
        text = _read(path)
        stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
        stripped = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
        assert stripped.count("{") == stripped.count("}"), f"{path.name}: unbalanced braces"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed; JS syntax checked manually")
def test_js_syntax_with_node_when_available():
    for path in APP_JS_PATHS:
        result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, f"{path.name}: {result.stderr}"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed; share-card readiness behavior not executed")
def test_share_card_symbol_readiness_behavior_with_node(tmp_path):
    script = textwrap.dedent(
        r"""
        "use strict";
        const fs = require("fs");
        const vm = require("vm");

        const source = fs.readFileSync(process.argv[2], "utf8");

        function makeContext() {
          const state = { drawn: [], images: [], canvases: [] };
          function StubImage() {
            this.complete = false;
            this.naturalWidth = 0;
            this.naturalHeight = 0;
            this.onload = null;
            this.onerror = null;
            this._src = "";
            const self = this;
            state.images.push(this);
            Object.defineProperty(this, "src", {
              configurable: true,
              enumerable: true,
              get: function () { return self._src; },
              set: function (value) { self._src = String(value); },
            });
          }
          function makeCtx(canvas) {
            const gradient = { addColorStop: function () {} };
            return {
              canvas: canvas,
              fillStyle: "",
              strokeStyle: "",
              lineWidth: 1,
              globalAlpha: 1,
              shadowColor: "",
              shadowBlur: 0,
              shadowOffsetY: 0,
              font: "",
              textBaseline: "alphabetic",
              textAlign: "left",
              clearRect: function () {},
              fillRect: function () {},
              strokeRect: function () {},
              beginPath: function () {},
              closePath: function () {},
              moveTo: function () {},
              lineTo: function () {},
              bezierCurveTo: function () {},
              arc: function () {},
              arcTo: function () {},
              fill: function () {},
              stroke: function () {},
              save: function () {},
              restore: function () {},
              createLinearGradient: function () { return gradient; },
              measureText: function (text) { return { width: String(text).length * 6 }; },
              fillText: function () {},
              strokeText: function () {},
              drawImage: function (image) { state.drawn.push(image); },
            };
          }
          const document = {
            createElement: function (tag) {
              if (tag === "canvas") {
                const canvas = {
                  width: 0,
                  height: 0,
                  getContext: function () { return makeCtx(canvas); },
                  toDataURL: function () { return "data:image/png;base64,c3R1Yg=="; },
                };
                state.canvases.push(canvas);
                return canvas;
              }
              return {};
            },
            body: { appendChild: function () {} },
          };
          const context = {
            window: {},
            document: document,
            Image: StubImage,
            console: console,
          };
          vm.createContext(context);
          vm.runInContext(source, context, { filename: "share-card.js" });
          return { api: context.window.TerraShareCard, state: state };
        }

        function fail(message) { throw new Error(message); }

        (async function main() {
          // Pending image: render has no symbol and drawImage is not called.
          const pending = makeContext();
          const api = pending.api;
          if (!api || typeof api.whenSymbolReady !== "function") fail("missing whenSymbolReady API");
          if (typeof api.renderShareCard !== "function") fail("missing renderShareCard API");
          if (pending.state.images.length !== 1) fail("expected one Image instance");
          const pendingImage = pending.state.images[0];
          if (pendingImage.src !== "assets/cosacicirconda-symbol.png") fail("unexpected symbol src: " + pendingImage.src);
          const first = api.renderShareCard({ title: "Scheda di prova", value: "42" });
          if (first.symbolDrawn !== false) fail("pending render must report symbolDrawn false");
          if (pending.state.drawn.length !== 0) fail("pending render must not call drawImage");

          let readySettled = false;
          const readyPromise = api.whenSymbolReady().then(function (value) {
            readySettled = true;
            return value;
          });
          await Promise.resolve();
          if (readySettled) fail("whenSymbolReady resolved before image load");

          // Loaded image: readiness resolves true and rerender draws the symbol.
          pendingImage.complete = true;
          pendingImage.naturalWidth = 540;
          pendingImage.naturalHeight = 512;
          if (typeof pendingImage.onload === "function") pendingImage.onload();
          const ready = await readyPromise;
          if (ready !== true) fail("whenSymbolReady must resolve true after load");
          const second = api.renderShareCard({ title: "Scheda di prova", value: "42" });
          if (second.symbolDrawn !== true) fail("loaded render must report symbolDrawn true");
          if (pending.state.drawn.length !== 1) fail("loaded render must call drawImage once");
          if (pending.state.drawn[0] !== pendingImage) fail("drawImage must receive the loaded image");
          if (typeof second.dataUrl !== "string" || !second.dataUrl) fail("render must still produce dataUrl");
          const drawCanvas = pending.state.canvases[pending.state.canvases.length - 1];
          if (api.drawShareCard(drawCanvas, { title: "Scheda di prova" }) !== drawCanvas) {
            fail("drawShareCard must preserve its canvas return value");
          }

          // Error path: readiness resolves false and render still works without drawImage.
          const errored = makeContext();
          const errorApi = errored.api;
          const errorImage = errored.state.images[0];
          const errorReadyPromise = errorApi.whenSymbolReady();
          errorImage.complete = true;
          errorImage.naturalWidth = 0;
          errorImage.naturalHeight = 0;
          if (typeof errorImage.onerror === "function") errorImage.onerror();
          const errorReady = await errorReadyPromise;
          if (errorReady !== false) fail("whenSymbolReady must resolve false on error");
          const errorRender = errorApi.renderShareCard({ title: "Scheda di prova" });
          if (errorRender.symbolDrawn !== false) fail("error render must report symbolDrawn false");
          if (errored.state.drawn.length !== 0) fail("error render must not call drawImage");
          if (typeof errorRender.dataUrl !== "string" || !errorRender.dataUrl) fail("error render must still produce dataUrl");

          console.log("SHARE_CARD_SYMBOL_READY_OK");
        })().catch(function (err) {
          console.error(err && err.stack ? err.stack : String(err));
          process.exit(1);
        });
        """
    )
    script_path = tmp_path / "share_card_readiness_test.js"
    script_path.write_text(script, encoding="utf-8")
    result = subprocess.run(
        ["node", str(script_path), str(SHARE_CARD_PATH)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    assert "SHARE_CARD_SYMBOL_READY_OK" in result.stdout


def _js_const_reassignments(text: str):
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    stripped = re.sub(r"(?m)//.*$", "", stripped)
    stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
    stripped = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
    # Capture both initialised and uninitialised declarations (e.g. `let base;`).
    decl_re = re.compile(r"\b(const|let|var)\s+([A-Za-z_$][\w$]*)\b\s*(?==|;|,|\n)")
    declaration_positions = {}
    for m in decl_re.finditer(stripped):
        declaration_positions.setdefault(m.group(2), []).append((m.start(), m.group(1)))
    multi_re = re.compile(r"\b(const|let|var)\s+([A-Za-z_$][\w$]*)\s*=(?:[^;,\n]*),\s*([A-Za-z_$][\w$]*)\s*=")
    for m in multi_re.finditer(stripped):
        declaration_positions.setdefault(m.group(2), []).append((m.start(), m.group(1)))
        declaration_positions.setdefault(m.group(3), []).append((m.start(), m.group(1)))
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
    return offenders


def test_js_has_no_reassigned_const_bindings():
    for path in APP_JS_PATHS:
        offenders = _js_const_reassignments(_read(path))
        assert not offenders, f"{path.name}: possible const reassignments: {offenders}"


# ---------------------------------------------------------------------------
# Contract details that are easy to regress
# ---------------------------------------------------------------------------


def test_js_share_card_uncertainty_and_no_misleading_public_link(js_text, share_card_text, html_text):
    assert "shareUncertaintyText" in js_text
    assert "EEA_CROSSWALK_NOTE" in js_text and "MOSAICO_UNCERTAINTY_NOTE" in js_text
    assert "posizione provvisoria" in js_text
    assert "posizioni incerte segnalate" in js_text
    assert "non pubblicabile" in share_card_text
    assert "Dati interni di prova — non pubblicabili" in share_card_text
    assert "share-local-note" in html_text
    assert "non sono un indirizzo pubblico" in html_text
    assert "non vanno diffusi" in html_text
    assert "localhost" not in js_text.lower()
    assert "127.0.0.1" not in js_text


def test_js_dom_safety_no_style_attributes_in_generated_dom(js_text, cartography_text, share_card_text):
    for text in (js_text, cartography_text, share_card_text):
        assert not re.search(r'setAttribute\(\s*["\']style["\']', text)
        assert 'style="' not in text
    assert "document.createElementNS" in js_text
    assert 'const SVG_NS = "http:" + "//www.w3.org/2000/svg";' in js_text
    assert 'svgEl("rect", { class: "chart-bar"' in js_text


def test_js_metadata_and_status_legend_fallbacks(js_text):
    for token in (
        "STATUS_LEGEND_FALLBACK",
        "status_legend",
        "below_loq",
        "not_determined",
        "other_text",
        "no_sample",
        "MISSING_POINT_COLOR",
        "SENTINEL_COLOR",
        "NO_VALUE_FILL",
        "NO_VALUE_STROKE",
        "REFERRAL_COLOR",
        "NONE_COLOR",
        "LAND_NEUTRAL",
        "BORDER_COLOR",
        "ACCENT_CSS",
    ):
        assert token in js_text, token
    assert "function classIndexForValue" in js_text
    assert "function classColorForValue" in js_text
    assert "function sortedClasses" in js_text
    assert "function rangeLabel" in js_text
    assert "function classLegendLabel" in js_text
    assert "function prettyUnit" in js_text
    assert "function formatUnitValue" in js_text
    assert "function humanizeToken" in js_text
    assert "function prettyKey" in js_text
    assert "function formatMetaValue" in js_text
    assert "function summarize" not in js_text
    # Station variable zero vs missing remains distinct (no >0 filter).
    assert 'const hasValue = ["==", ["typeof", ["get", prop]], "number"];' in js_text
    assert '[">", ["get", prop], 0]' not in js_text
    assert "Record diretto senza valore numerico pubblicato" in js_text
    assert "Geometria non disponibile" not in js_text


def test_v3_review_followup_fixes(js_text, css_text, responsive_text):
    # Deep links with a selected feature must still restore the camera from
    # the hash; share links must be canonical (no transient query string).
    assert "hasCameraInInitialHash()" in js_text
    assert "const hasCameraHash = hasCameraInInitialHash();" in js_text
    assert "String(window.location.origin) + String(window.location.pathname)" in js_text
    # Mobile breakpoint aligns JS and CSS at 768px; short landscape collapses
    # the legend so it does not overlap top controls.
    assert 'const MOBILE_QUERY = "(max-width: 768px)";' in js_text
    assert "function isCompactViewport()" in js_text
    assert ".legend-card.is-collapsed .legend-body" in responsive_text
    # Overlapping-record chooser and data tables remain readable.
    btn_css = re.search(r"\.detail-candidate-btn\s*\{([^}]*)\}", css_text)
    assert btn_css and "flex-direction: column" in btn_css.group(1)
    list_css = re.search(r"\.detail-candidates-list\s*\{([^}]*)\}", css_text)
    assert list_css and "max-height" in list_css.group(1)
    table_css = re.search(r"\.chart-table-wrap \.data-table\s*\{([^}]*)\}", css_text)
    assert table_css and "min-width" in table_css.group(1)
    # Water charts never fabricate a numeric limit for censored values: only
    # explicit limits are positioned on the scale; no-limit values stay in the
    # table/count and are not plotted at a made-up y value.
    assert "const allSamples = [];" in js_text
    assert "const chartSamples = [];" in js_text
    assert "censorPlottedCount" in js_text
    assert "non posizionati sulla scala" in js_text
    assert "fallbackCensor" not in js_text
    # Touch targets at 360/390 stay 44px.
    small_block = responsive_text[responsive_text.index("@media (max-width: 390px)"):]
    assert "width: 44px" in small_block


# ---------------------------------------------------------------------------
# v3.1 frontend refinements
# ---------------------------------------------------------------------------


def test_v31_cartography_continuous_ne_and_attribution(js_text, cartography_text):
    assert "carto.buildNaturalEarthSourceDefs(!pmtilesConfig)" in js_text
    assert "neSourceDefs[sourceId]" in js_text
    install = re.search(r"function installNeOnMap\(mapInstance\) \{.*?\n  \}", js_text, re.S)
    assert install, "installNeOnMap not found"
    assert 'includeTerrain: basemapMode === "natural-earth" || pmtilesFailed' in install.group(0)
    load_basemap = re.search(r"function loadBasemap\(mapInstance\) \{.*?\n  \}", js_text, re.S)
    assert load_basemap, "loadBasemap not found"
    assert "installNeOnMap(mapInstance);" in load_basemap.group(0)
    assert "if (neBasemapData) installNeOnMap(mapInstance)" not in js_text
    assert 'if (basemapMode === "natural-earth" || pmtilesFailed) installNeOnMap' not in js_text
    failure = re.search(r"function handlePmtilesFailure\(reasonDetail\) \{.*?\n  \}", js_text, re.S)
    assert failure and "removePmtiles" in failure.group(0)
    assert "installNeOnMap(map)" in failure.group(0)
    assert 'attrEl.setAttribute("title", attributionAriaLabel())' in js_text
    assert 'attrEl.setAttribute("aria-label", attributionAriaLabel())' in js_text
    assert "dettagli in Dati e metodo" in js_text
    assert "basemap-ne-land" in cartography_text
    assert "basemap-pmtiles-water-ocean" in cartography_text
    assert "basemap-pmtiles-water-rivers" in cartography_text
    assert "basemap-pmtiles-boundaries" not in cartography_text
    assert '["==", "$type", "Polygon"]' in cartography_text
    assert '["==", "$type", "LineString"]' in cartography_text
    assert 'const stations = { type: "geojson", data: mapStationData, promoteId: "code", cluster: false }' not in js_text  # object is multiline
    stations_source = re.search(r"stations: \{\s*type: \"geojson\",\s*data: mapStationData,\s*promoteId: \"code\",\s*cluster: false,\s*\}", js_text, re.S)
    assert stations_source, "initial stations source must be unclustered"


def test_v31_choropleth_opacity_scale_context_and_boundaries(js_text, css_text, responsive_text):
    assert "15, 0.02" not in js_text
    helper = re.search(r"function choroplethFillOpacity\(\) \{.*?\n  \}", js_text, re.S)
    assert helper, "choroplethFillOpacity helper missing"
    body = helper.group(0)
    assert "clampOpacity(state.opacity)" in body
    assert "[4, 0.94], [7, 0.88], [9, 0.72], [10, 0.62], [11, 0.56], [12, 0.52], [13, 0.48], [14, 0.45], [15, 0.44]" in body
    assert "stop[1] * mult" in body
    assert js_text.count("choroplethFillOpacity()") >= 3  # definition + buildMapStyle + applyChoroplethToMap
    assert "state.opacity" in js_text and "clampOpacity" in js_text
    assert 'params.set("opacity"' in js_text
    assert "opacity: state.opacity" in js_text
    assert 'min: "0.35"' in js_text and 'max: "1"' in js_text and 'step: "0.05"' in js_text
    assert "Intensità del colore" in js_text
    assert "selector-opacity-display" in js_text
    assert "applyChoroplethToMap(activeLayer)" in js_text
    assert "4, 0.4, 6, 0.6, 8, 0.85, 10, 1.15, 12, 1.7, 14, 2.3" in js_text
    assert "function updateScaleContext" in js_text
    assert "SCALE_CONTEXT_TEXT" in js_text
    assert "Valore comunale · il colore descrive l'intero comune, non singoli edifici o particelle." in js_text
    assert "zoom) >= 10.5" in js_text or ">= 10.5" in js_text
    assert ".scale-context" in css_text
    assert "role=\"status\"" in _read(HTML_PATH)
    assert "body.legend-expanded .scale-context" in responsive_text
    assert "position: fixed" in css_text


def test_v31_environmental_modes_coverage_and_composition(js_text):
    assert "vizMode: \"thematic\"" in js_text
    assert 'params.set("view", "coverage")' in js_text
    assert 'h.view === "coverage"' in js_text
    assert "function ensureStationsMapMode(mode)" in js_text
    assert "ensureStationsMapMode(wanted)" in js_text
    assert "function setVizMode(mode)" in js_text
    assert "function renderLegendMode(layer)" in js_text
    assert "function legendModeSpec(layer)" in js_text
    assert 'thematicLabel: "Valori"' in js_text
    assert 'thematicLabel: "Disponibilità"' in js_text
    assert 'thematicLabel: "Classificazioni"' in js_text
    assert "function activeClusterComposition()" in js_text
    assert "activeClusterLayerIds()" in js_text
    assert "composition: activeClusterComposition()" in js_text
    assert "function activeClusterComposition()" in js_text
    assert "map.getLayer(runtime.layers.cluster)" in js_text
    assert "map.getLayer(\"stations-cluster\")" in js_text
    assert "cluster: true, clusterRadius: 40, clusterMaxZoom: 10" in js_text
    assert "cluster: true, clusterRadius: 38, clusterMaxZoom: 10" in js_text
    assert "cluster: false" in js_text
    assert "clusterProperties" in js_text
    assert '"__n" + index' in js_text and '"__nOther"' in js_text
    assert "__statusIndex" in js_text
    assert "const wantedMode = state.vizMode === \"coverage\" ? \"coverage\" : \"thematic\"" in js_text
    assert "runtime.mapMode !== wantedMode" in js_text
    assert "runtime.mapMode = wantedMode" in js_text
    assert "runtime.clusterMeta" in js_text
    assert "coverage ? FALLBACK_STATION_COLOR : [\"get\", \"__color\"]" in js_text
    assert "Vista Copertura: conteggi neutri di stazioni/punti; i colori dei valori non sono mostrati." in js_text
    assert "Composizione degli stati amministrativi documentati; non indica gravità, rischio o prevalenza." in js_text
    assert "Punti/stazioni (conteggio neutro)" in js_text
    assert "Raggruppamento: numero di elementi" in js_text
    assert "clusterMeta" in js_text
    assert "buildMosaicoComputed" in js_text and "statusIndexByValue" in js_text
    assert "clusterComposition" in js_text
    assert "MOSAICO_CONVENTIONAL_RING" in js_text and "MOSAICO_OUTSIDE_RING" in js_text


def test_v31_legend_context_method_plain_italian_and_class_labels(js_text, html_text, css_text):
    for element_id in ("legend-context", "legend-mode", "legend-method", "legend-method-body", "scale-context"):
        assert f'id="{element_id}"' in html_text, element_id
    assert 'class="legend-mode" role="group"' in html_text
    assert "<details id=\"legend-method\"" in html_text
    assert "function selectedPeriodText(layer, runtime)" in js_text
    assert "function legendContextText(layer, runtime)" in js_text
    assert "function plainQualification(layer)" in js_text
    assert "function classLegendLabel(c)" in js_text
    assert "function classLegendRawLabel(c)" in js_text
    assert "function simplifyClassLabel(label)" in js_text
    assert "function renderLegendMode" in js_text
    assert "formatItDateTime(state.time)" in js_text
    assert "formatItDate(state.date)" in js_text
    assert "currentMatrixLabel(layer, runtime)" in js_text
    assert "Categoria di alimento · conteggi di record tra i " in js_text
    assert "Il colore descrive l'intero comune, non singoli edifici o particelle." in js_text
    assert "Vista Copertura: conteggi neutri" in js_text
    assert "legend-method" in js_text and "legendMethodBody" in js_text
    assert "dom.legendMethod.hidden = methodParts.length === 0" in js_text
    assert "function plainItalian(text)" in js_text
    for replacement in (
        "abbinamento per codice comunale non ancora verificato",
        "abbinamento per codice comunale",
        "abbinamento per codice non ancora verificato",
        "abbinamento provvisorio",
        "data di riferimento",
        "classi di colore",
    ):
        assert replacement in js_text, replacement
    assert "/join\\s+lessicale\\s+candidato/gi" in js_text
    assert "const raw = plainItalian(text);" in js_text
    assert "legend-context" in css_text and "legend-mode" in css_text and "legend-method" in css_text
    assert "min-height: 44px" in css_text or "min-height: 44px" in _read(RESPONSIVE_PATH)
    assert "WATER_NO_AGG_NOTE" in js_text and "EEA_TIME_NOTE" in js_text
    assert "CLASS_VIZ_NOTE" in js_text and "CLASS_FIXED_NOTE" in js_text
    assert "Intervalli esatti delle classi:" in js_text


def test_v31_discovery_short_context_mobile(js_text, content_text):
    assert "shortContext" in content_text
    assert 'shortContext: raw.shortContext ? plainItalian(String(raw.shortContext)) : ""' in js_text
    assert "shortContext: \"Solo Veneto;" in js_text
    assert "const contextText = isCompactViewport()" in js_text
    assert "entry.shortContext || entry.context" in js_text
    assert "entry.context || entry.shortContext" in js_text
    assert "function isCompactViewport()" in js_text


def test_v31_share_card_structured_model_and_preview(js_text, css_text):
    assert "function buildShareModel(layer, runtime)" in js_text
    for token in (
        "kicker: model.kicker",
        "title: titleText",
        "value: metricText",
        "location: sanitizePrimaryCopy(model.location)",
        "dateLine: model.dateLine",
        "parameter: selectorText",
        "source: model.source",
        "qualification: qualificationText",
        "uncertainty: uncertaintyText",
        "secondaryMeta: sanitizePrimaryCopy(model.secondaryMeta)",
        "layerLabel: model.layerLabel",
        "period: model.period",
        "mapAttribution: model.mapAttribution || activeAttributionText()",
        "mapLocationLabel: model.mapLocationLabel",
        "internalBadge: INTERNAL_BADGE",
        'localNote: configuredPublicBase ? PUBLIC_CARD_NOTE : "Anteprima locale — non pubblicabile"',
    ):
        assert token in js_text, token
    assert 'dom.shareCard.classList.toggle("share-card--rendered", hasRendered)' in js_text
    assert "share-card--rendered .share-card-body" in css_text
    rendered_css = re.search(r"\.share-card--rendered \.share-card-body\s*\{([^}]*)\}", css_text)
    assert rendered_css and "display: none" in rendered_css.group(1)
    assert "function isTechnicalIdentifierValue" in js_text
    assert "function meaningfulPointName" in js_text
    assert "Località non indicata dalla fonte" in js_text
    assert "Comune non indicato dalla fonte" in js_text
    assert "PFAS nelle acque sotterranee" in js_text
    assert "PFAS nelle acque superficiali" in js_text
    assert "PFAS nelle sorgenti o risorgive" in js_text
    assert "Pesticidi nei fiumi del Veneto" in js_text
    assert "Pesticidi nei laghi del Veneto" in js_text
    assert "Acque sotterranee in Friuli-Venezia Giulia" in js_text
    assert "Acque superficiali in Friuli-Venezia Giulia" in js_text
    assert "Acque sotterranee in Lombardia" in js_text
    assert "Il valore è comunale, non per singoli edifici o particelle." in js_text
    assert "ID punto " in js_text
    assert "Codice stazione " in js_text
    # Technical ids must not lead titles: titles are human headlines or layer labels.
    assert "title: String(p.code" not in js_text
    assert "title = p.code" not in js_text
    assert 'altPrefix = configuredPublicBase ? "Anteprima interna della scheda: " : "Anteprima locale della scheda: "' in js_text
    assert 'dom.shareImage.alt = altPrefix + sanitizePrimaryCopy(altBits.join(" · "))' in js_text
    for dom_field in ("shareCardTitle", "shareCardSubtitle", "shareCardSelectors", "shareCardCaveat", "shareCardMetric"):
        assert dom_field in js_text, dom_field
    assert 'id="share-card-title"' in _read(HTML_PATH) and 'id="share-card-subtitle"' in _read(HTML_PATH)


def test_v31_chart_prominence_order_in_details(js_text, css_text, responsive_text):
    eea = js_text[js_text.index("function renderEeaDetail"):js_text.index("function renderStationSeriesDetail")]
    assert "detail-card--chart-prominent" in eea
    assert "Serie oraria grezza · tutti i valori del periodo" in eea
    assert eea.index("body.append(uncCallout);") < eea.index("detail-card--chart-prominent") < eea.index("appendSubstanceExplanation(body, pollutant.name") < eea.index('const grid = el("dl", { class: "detail-kv-grid" })')
    assert eea.index("body.append(chartWrap);") < eea.index('const grid = el("dl", { class: "detail-kv-grid" })')
    series = js_text[js_text.index("function renderStationSeriesDetail"):js_text.index("function renderWaterDetail")]
    assert "detail-card--chart-prominent" in series
    assert series.index('body.append(el("p", { class: "detail-note", text: SERIES_NO_AGG_NOTE') < series.index("detail-card--chart-prominent") < series.index("body.append(chartWrap);") < series.index("appendSubstanceExplanation(body, pollutant.name")
    water = js_text[js_text.index("function renderWaterDetail"):js_text.index("function mosaicoDateText")]
    assert "detail-card--chart-prominent" in water
    assert water.index("body.append(el(\"p\", { class: \"detail-note\", text: WATER_NO_AGG_NOTE }));") < water.index("detail-card--chart-prominent") < water.index("body.append(chartWrap);") < water.index("appendSubstanceExplanation(body, param.name")
    assert water.index("body.append(chartWrap);") < water.index("const historyWrap")
    assert "connect: false" in water
    assert "censorY:" in water and 'variant: "censor"' in water
    prominent = re.search(r"\.detail-card--chart-prominent\s*\{([^}]*)\}", css_text)
    assert prominent and "border-color: var(--green)" in prominent.group(1)
    assert ".detail-card--chart-prominent .chart-svg" in css_text
    assert "max-height: 260px" in css_text
    assert "max-height: 220px" in responsive_text


def test_v31_food_exploration_and_statistics_view(js_text, css_text, responsive_text):
    assert "function buildEfsaFoodIndex(data)" in js_text
    assert "efsaFoodIndexCache" in js_text and "new WeakMap()" in js_text
    assert "dashboard-explore-param" in js_text and "dashboard-explore-food" in js_text
    assert 'id: "dashboard-explore-param"' in js_text and 'id: "dashboard-explore-food"' in js_text
    assert '"aria-pressed"' in js_text
    assert "dashboard-food" in js_text
    assert "Esplora per" in js_text
    assert "function renderEfsaFoodDashboardContent" in js_text
    assert "Categoria di alimento · conteggi di record tra i " in js_text
    assert "inclusi nella vista; non esaustivo" in js_text
    assert "non concentrazioni, prevalenza, esposizione o rischio né conformità" in js_text
    assert "EFSA_FOOD_INDEX_NOTE" in js_text
    assert "top-60" in js_text and "top-12" in js_text
    assert "non esaustiva" in js_text
    assert "diritti d'uso del vocabolario FoodEx2 non chiariti" in js_text
    assert "vista solo interna, non pubblicabile" in js_text
    assert "Non prevalenza" not in js_text
    food_renderer = js_text[js_text.index("function renderEfsaFoodDashboardContent"):js_text.index("function renderDashboardContent")]
    assert "monthly" not in food_renderer
    assert "dashboardUnitsText" not in food_renderer
    assert "appendChartDetails" in food_renderer
    assert "dashboardStatusLabel" in food_renderer
    assert "food_categories" in js_text
    assert "function buildSelectorSummary" in js_text
    assert "function buildShareMetric" in js_text
    assert "Alimento: " in js_text
    for selector in (
        "body.dashboard-open .map,",
        "body.dashboard-open .map-labels,",
        "body.dashboard-open .cluster-badges,",
        "body.dashboard-open .map-atmosphere,",
        "body.dashboard-open .map-tooltip,",
        "body.dashboard-open .maplibregl-ctrl-bottom-right,",
        "body.dashboard-open .scale-context,",
        "body.dashboard-open .legend-card",
    ):
        assert selector in css_text, selector
    assert "visibility: hidden" in css_text and "pointer-events: none" in css_text
    assert "body.dashboard-open #app" in css_text
    media_desktop = responsive_text[responsive_text.index("@media (min-width: 761px)"):responsive_text.index("@media (max-width: 1160px)")]
    assert "body.dashboard-open .dashboard-panel" in media_desktop
    assert "width: min(980px, calc(100vw - 48px))" in media_desktop
    assert "left: 50%" in media_desktop
    assert "transform: translate(-50%, 12px)" in media_desktop
    assert "transform: translate(-50%, 0)" in media_desktop
    assert "prefers-reduced-motion: reduce" in responsive_text
    assert "transition: none !important" in responsive_text


def test_v31_tokens_cartography_alignment_and_attribution_css(tokens_text, css_text, responsive_text, html_text):
    assert "--sea: #cfe2e4;" in tokens_text
    assert "--land: #f7f2e6;" in tokens_text
    assert "--map-water: #a8cfd6;" in tokens_text
    assert "--sea: #0b2225;" in tokens_text
    assert "--map-water: #123f4a;" in tokens_text
    assert 'name="theme-color" content="#cfe2e4"' in html_text
    assert "html[data-style=\"contrast\"]" in tokens_text
    assert "#233a4b" in tokens_text  # contrast sea token preserved
    assert ".map-label--locality" in css_text
    assert "max-width: 360px" in css_text
    assert "text-overflow: ellipsis" in css_text
    attrib = re.search(r"\.maplibregl-ctrl-attrib-inner\s*\{([^}]*)\}", css_text)
    assert attrib and "max-width: 360px" in attrib.group(1) and "text-overflow: ellipsis" in attrib.group(1)
    assert "max-width: 250px" in responsive_text
    assert "min-height: 44px" in responsive_text
    assert "pointer-events: none" in css_text
    assert "backdrop-filter" in css_text
    assert "env(safe-area-inset-bottom" in tokens_text or "env(safe-area-inset-bottom" in responsive_text


def test_js_class_method_note_matches_layer_provenance(js_text):
    assert "classVizNote(layer)" in js_text
    assert 'layer.kind === "municipality_choropleth" || layer.kind === "station_variables"' in js_text
    assert 'const CLASS_VIZ_FIXED_NOTE = "Classi di visualizzazione (intervalli fissi), non soglie.";' in js_text
    assert 'const CLASS_VIZ_NOTE = "Classi di visualizzazione (quantili), non soglie.";' in js_text
    assert 'addMethod(classVizNote(layer));' in js_text
    assert "Stazioni escluse: \" + fmtNum(unmatched, 0)" in js_text


def test_js_ne_fill_layers_and_simplified_class_labels(cartography_text, js_text):
    import re as _re
    for layer_id in ("basemap-ne-land", "basemap-lakes-fill"):
        pattern = r'id: "' + _re.escape(layer_id) + r'".*?\n    \};'
        m = _re.search(pattern, cartography_text, _re.S)
        assert m, layer_id
        assert 'filter: ["==", "$type", "Polygon"]' in m.group(0), layer_id
    assert "maximumFractionDigits: 2, minimumFractionDigits: 0" in js_text
    assert "function simplifyClassLabel" in js_text


# ---------------------------------------------------------------------------
# CosaCiCirconda.it rebrand, visual identity and configurable public base URL
# ---------------------------------------------------------------------------


def test_rebrand_public_identity_in_shell_metadata_and_share(html_text, shell):
    text = shell.text()
    for required in (
        "CosaCiCirconda.it",
        "cosacicirconda.it",
        "Cosa respiriamo. Cosa beviamo. Cosa mangiamo.",
        "Esplora l'ambiente italiano attraverso i dati.",
        "Powered by Environmental Data Hub",
    ):
        assert required in html_text, required
        assert required in text, required
    assert "<title>CosaCiCirconda.it — Esplora l'ambiente italiano attraverso i dati</title>" in html_text
    for meta in (
        'name="description" content="CosaCiCirconda.it (cosacicirconda.it) — Esplora l\'ambiente italiano attraverso i dati. Cosa respiriamo. Cosa beviamo. Cosa mangiamo."',
        'name="application-name" content="CosaCiCirconda.it"',
        'name="apple-mobile-web-app-title" content="CosaCiCirconda.it"',
        'property="og:site_name" content="CosaCiCirconda.it"',
        'property="og:title" content="CosaCiCirconda.it — Esplora l\'ambiente italiano attraverso i dati"',
        'property="og:description" content="Cosa respiriamo. Cosa beviamo. Cosa mangiamo. Esplora l\'ambiente italiano attraverso i dati."',
        'name="twitter:title" content="CosaCiCirconda.it — Esplora l\'ambiente italiano attraverso i dati"',
        'name="twitter:description" content="Cosa respiriamo. Cosa beviamo. Cosa mangiamo. Esplora l\'ambiente italiano attraverso i dati."',
        'property="og:locale" content="it_IT"',
    ):
        assert meta in html_text, meta
    assert '<link rel="manifest" href="manifest.webmanifest">' in html_text
    assert '<link rel="icon" href="assets/favicon-32.png" type="image/png" sizes="32x32">' in html_text
    assert '<link rel="apple-touch-icon" href="assets/apple-touch-icon.png" sizes="180x180">' in html_text
    assert "favicon.svg" not in html_text
    assert 'aria-label="CosaCiCirconda.it — torna alla vista nazionale"' in html_text
    assert '<span class="brand-word"><span class="brand-word-part">CosaCi</span><span class="brand-word-part">Circonda<span class="brand-word-accent">.it</span></span></span>' in html_text
    assert '<p class="loading-title">CosaCiCirconda.it</p>' in html_text
    assert '<p class="loading-tagline">Cosa respiriamo. Cosa beviamo. Cosa mangiamo.</p>' in html_text
    assert '<h1>CosaCiCirconda.it richiede JavaScript</h1>' in html_text
    assert '<p class="eyebrow">CosaCiCirconda.it · cosacicirconda.it</p>' in html_text
    assert "Con curiosità e trasparenza, CosaCiCirconda.it" in html_text
    assert "Identità e progetto" in html_text
    assert "CosaCiCirconda.it</strong> (cosacicirconda.it) — Esplora l'ambiente italiano attraverso i dati. Cosa respiriamo. Cosa beviamo. Cosa mangiamo. Powered by Environmental Data Hub." in html_text
    assert "Environmental Data Hub</strong> — infrastruttura tecnica" in html_text
    assert "AcquePulite.it</strong> — progetto specialistico esistente dedicato all'acqua" in html_text
    assert "piattaforma ambientale pubblica e multidisciplinare" in html_text
    assert '<p class="share-brand">CosaCiCirconda.it <span>· Dati interni di prova — non pubblicabili</span></p>' in html_text
    assert '<h3 id="share-card-title">CosaCiCirconda.it</h3>' in html_text
    assert "Dati interni di prova — non pubblicabili" in text
    assert "Il link e l'immagine valgono solo su questa istanza locale di prova: non sono un indirizzo pubblico e non vanno diffusi. I dati restano interni e non pubblicabili." in html_text
    symbol_imgs = [
        attrs for tag, attrs in shell.tags
        if tag == "img" and attrs.get("src") == "assets/cosacicirconda-symbol.png"
    ]
    assert len(symbol_imgs) == 3
    for attrs in symbol_imgs:
        assert attrs.get("alt") == ""
        assert attrs.get("aria-hidden") == "true"
    assert 'src="assets/cosacicirconda-symbol.png"' in html_text.split('id="loading-overlay"', 1)[1].split('id="error-overlay"', 1)[0]
    assert 'src="assets/cosacicirconda-symbol.png"' in html_text.split('id="topbar"', 1)[1].split('id="category-strip"', 1)[0]
    assert 'src="assets/cosacicirconda-symbol.png"' in html_text.split('id="share-modal"', 1)[1].split('id="toast"', 1)[0]
    # No old brand, old mark classes or old favicon in the shipped citizen assets (vendor excluded).
    for path in sorted(WEB_DIR.rglob("*")):
        if not path.is_file() or "vendor" in path.parts:
            continue
        if path.suffix.lower() not in {".html", ".css", ".js", ".svg", ".webmanifest"}:
            continue
        content = _read(path)
        assert "Terra Italia" not in content, path.name
        assert "terra-italia" not in content.lower(), path.name
        assert "Cosa ci circonda?" not in content, path.name
        assert "Cosa ci circonda" not in content, path.name
        assert "favicon.svg" not in content, path.name
        for old_class in ("brand-disc", "brand-sun", "brand-wave"):
            assert old_class not in content, (path.name, old_class)


def test_brand_wordmark_css_and_mobile_two_line_lockup(css_text, responsive_text, html_text):
    assert ".brand-word-part" in css_text
    assert ".brand-word-accent" in css_text
    assert "font-size: 19.5px" in css_text
    word_rule = re.search(r"\.brand-word\s*\{([^}]*)\}", css_text)
    assert word_rule and "gap: 0" in word_rule.group(1)
    accent = re.search(r"\.brand-word-accent\s*\{([^}]*)\}", css_text)
    assert accent and "var(--accent-strong)" in accent.group(1)
    assert ".brand-mark img" in css_text
    mark_img = re.search(r"\.brand-mark img\s*\{([^}]*)\}", css_text)
    assert mark_img and "object-fit: contain" in mark_img.group(1)
    for old_class in (".brand-disc", ".brand-sun", ".brand-wave"):
        assert old_class not in css_text
    assert "flex-direction: column" in responsive_text
    assert "@media (min-width: 431px) and (max-width: 560px)" in responsive_text
    block_430 = responsive_text[
        responsive_text.index("@media (max-width: 430px)"):
        responsive_text.index("@media (max-width: 390px)")
    ]
    block_390 = responsive_text[
        responsive_text.index("@media (max-width: 390px)"):
        responsive_text.index("@media (max-width: 360px)")
    ]
    block_360 = responsive_text[
        responsive_text.index("@media (max-width: 360px)"):
        responsive_text.index("@media (max-width: 900px) and (orientation: landscape)")
    ]
    assert ".brand-word" in block_430
    assert "flex-direction: column" in block_430
    assert ".brand-word-part" in block_430
    assert "display: block" in block_430
    assert ".brand-word" in block_390
    assert "display: none" not in block_390
    assert "width: 44px" in block_390
    assert "height: 44px" in block_390
    assert ".brand-word" in block_360
    assert "display: none" not in block_360
    assert "min-height: 44px" in responsive_text
    assert 'class="brand-word-part"' in html_text
    assert 'class="brand-word-accent"' in html_text


def test_share_card_css_scopes_preview_image_and_keeps_symbol_contain(css_text, html_text):
    scoped = re.search(r"\.share-card-media\s*>\s*img\s*\{([^}]*)\}", css_text)
    assert scoped, "scoped .share-card-media > img rule missing"
    assert "width: 100%" in scoped.group(1)
    assert "height: 100%" in scoped.group(1)
    assert "object-fit: cover" in scoped.group(1)
    assert not re.search(r"\.share-card-media\s+img\b", css_text), (
        "unscoped .share-card-media img override must not exist"
    )
    brand_img = re.search(r"\.brand-mark\s+img\s*\{([^}]*)\}", css_text)
    assert brand_img and "object-fit: contain" in brand_img.group(1)
    assert ".brand-mark--share" in css_text
    assert 'id="share-image"' in html_text
    assert 'class="brand-mark brand-mark--share"' in html_text


def test_manifest_is_local_valid_json_and_linked(html_text):
    manifest = _read(MANIFEST_PATH)
    assert not re.search(r"https?://", manifest)
    data = json.loads(manifest)
    assert data["name"] == "CosaCiCirconda.it"
    assert data["short_name"] == "CosaCiCirconda.it"
    assert data["description"] == (
        "Esplora l'ambiente italiano attraverso i dati. "
        "Cosa respiriamo. Cosa beviamo. Cosa mangiamo."
    )
    assert data["lang"] == "it"
    assert data["dir"] == "ltr"
    assert data["start_url"] == "./"
    assert data["scope"] == "./"
    assert data["display"] == "standalone"
    assert data["background_color"] == "#fbf8f2"
    assert data["theme_color"] == "#cfe2e4"
    assert data["icons"] == [
        {
            "src": "assets/icon-192.png",
            "sizes": "192x192",
            "type": "image/png",
            "purpose": "any",
        },
        {
            "src": "assets/icon-512.png",
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "any",
        },
        {
            "src": "assets/icon-maskable-512.png",
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "maskable",
        },
    ]
    for icon in data["icons"]:
        assert (WEB_DIR / icon["src"]).is_file(), icon["src"]
    assert '<link rel="manifest" href="manifest.webmanifest">' in html_text


def test_share_card_and_app_config_frontend_contract(js_text, share_card_text, html_text):
    assert "CosaCiCirconda.it" in share_card_text
    assert 'const BRAND_SYMBOL_SRC = "assets/cosacicirconda-symbol.png";' in share_card_text
    assert "new Image()" in share_card_text
    assert 'ctx.drawImage(' in share_card_text
    assert 'ctx.fillText("CosaCiCirconda",' in share_card_text
    assert 'ctx.fillText(".it",' in share_card_text
    assert 'ctx.fillText("?"' not in share_card_text
    assert "drawBrand(ctx" not in share_card_text
    assert 'title: cleanText(src.title, "CosaCiCirconda.it")' in share_card_text
    assert 'ctx.fillText("Powered by Environmental Data Hub"' in share_card_text
    assert 'CARD_INK' in share_card_text and 'CARD_ACCENT' in share_card_text
    assert "cosacicirconda-anteprima.png" in share_card_text
    assert "cosacicirconda-anteprima.png" in js_text
    assert 'BRAND_NAME = "CosaCiCirconda.it"' in js_text
    assert 'BRAND_ATTRIBUTION = "Powered by Environmental Data Hub"' in js_text
    assert '"CosaCiCirconda.it"' in js_text
    assert 'name: "CosaCiCirconda.it"' in js_text
    assert "/app-config.json" in js_text
    assert "fetchJson(DATA_PATHS.appConfig).catch(function () { return null; })" in js_text
    assert "function normalizePublicBaseUrl(raw)" in js_text
    assert "configuredPublicBase" in js_text
    assert "const base = configuredPublicBase || localBase;" in js_text
    assert "String(window.location.origin) + String(window.location.pathname)" in js_text
    assert "function syncShareLinkNote()" in js_text
    assert "LOCAL_LINK_NOTE" in js_text
    assert "PUBLIC_LINK_NOTE" in js_text
    assert 'PUBLIC_CARD_NOTE = "Anteprima interna — non pubblicabile"' in js_text
    assert 'const localNoteText = configuredPublicBase ? PUBLIC_CARD_NOTE : "Anteprima locale — non pubblicabile"' in js_text
    assert "non sono un indirizzo pubblico" in js_text
    assert "non vanno diffusi" in js_text
    assert "share-local-note" in html_text
    assert "Dati interni di prova — non pubblicabili" in share_card_text
    assert "Anteprima locale — non pubblicabile" in share_card_text
    # No hard-coded local host names or literal URL origins in app JS.
    assert "localhost" not in js_text.lower()
    assert "127.0.0.1" not in js_text
    assert not re.search(r"https?://", js_text)
    assert js_text.count("fetch(") == 1


def test_share_card_symbol_readiness_wiring_in_citizen_js(js_text, share_card_text):
    assert "whenSymbolReady: function ()" in share_card_text
    assert "const BRAND_SYMBOL_READY_PROMISE" in share_card_text
    assert "function symbolImageUsable(image)" in share_card_text
    assert "symbolDrawn: symbolDrawn" in share_card_text
    assert 'if (typeof Image === "undefined")' in share_card_text
    render_fn = js_text[
        js_text.index("function renderShareModal()"):
        js_text.index("async function downloadShareCardImage()")
    ]
    assert "const renderSeq = ++shareRenderSeq;" in render_fn
    assert "shareLib.whenSymbolReady()" in render_fn
    assert 'if (activeModal !== "share") return;' in render_fn
    assert "if (renderSeq !== shareRenderSeq) return;" in render_fn
    assert "if (shareCardRendered && shareCardRendered.symbolDrawn) return;" in render_fn
    assert "renderShareModal();" in render_fn
    download_fn = js_text[
        js_text.index("async function downloadShareCardImage()"):
        js_text.index("async function copyShareUrl()")
    ]
    assert "await shareLib.whenSymbolReady()" in download_fn
    assert "const cachedHasSymbol = !!(shareCardRendered && shareCardRendered.symbolDrawn);" in download_fn
    assert "if (!shareCardRendered || !shareCardRendered.dataUrl || !cachedHasSymbol) {" in download_fn
    assert "renderShareModal();" in download_fn
    assert (
        download_fn.index("await shareLib.whenSymbolReady()")
        < download_fn.index("renderShareModal();")
        < download_fn.index("shareLib.downloadDataUrl(")
    )
    handler_window = js_text[js_text.index("dom.shareDownload.addEventListener("):]
    assert "downloadShareCardImage()" in handler_window[:400]


def test_historical_acceptance_record_keeps_previous_milestone_name():
    assert ACCEPTANCE_PATH.is_file()
    content = _read(ACCEPTANCE_PATH)
    assert '"milestone": "Terra Italia v3 — consumer experience' in content
    assert "Terra Italia v3.1 targeted visual and cartographic refinement" in content
