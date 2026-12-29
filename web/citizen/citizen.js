"use strict";

/* Terra Italia — citizen environmental discovery
   All data and assets are loaded same-origin. No eval, no external requests. */

(function () {
  /* ------------------------------------------------------------------ */
  /* Constants                                                           */
  /* ------------------------------------------------------------------ */

  const DATA_PATHS = {
    meta: "/data/meta.json",
    municipalities: "/data/municipalities.geojson",
    stations: "/data/stations.geojson",
    terms: "/data/terms.json",
    atlas: "/data/atlas.json",
  };

  const ITALY_BOUNDS = [[6.5, 35.4], [18.7, 47.1]];

  const SEA_COLOR = "#d7e7e8";
  const LAND_NEUTRAL = "#f3efe4";
  const MISSING_COLOR = "#d8d4c8";
  const REFERRAL_COLOR = "#aebcd6";
  const NONE_COLOR = "#ebe7dc";
  const NO_VALUE_FILL = "#faf7f0";
  const NO_VALUE_STROKE = "#74847e";
  const FALLBACK_STATION_COLOR = "#9aa8a2";
  const BORDER_COLOR = "rgba(26, 62, 53, 0.34)";
  const ACCENT_CSS = "#bf4d33";

  const TERM_DISCLAIMER = "Termine presente nell'indice della fonte: non indica presenza, misura o superamento";
  const STATION_COUNT_NOTE = "celle giornaliere con valore numerico, non concentrazioni né superamenti";
  const REFERRAL_LABEL = "Rinvio ad aggregazione — valori non attribuiti";
  const NONE_LABEL = "Nessun record diretto";
  const NO_GEO_BANNER = "Nessun dato geografico verificato in questa versione";

  const GEO_KINDS = ["municipality_choropleth", "station_points", "station_variables"];

  const HASH_KEYS = ["layer", "category", "lat", "lng", "zoom", "comune", "station", "substance", "period", "terms_q", "terms_chip"];

  const FALLBACK_SUBSTANCES = [
    { id: "no2", label: "NO₂", name: "Diossido di azoto", kind: "air", grins_variable: "NO2", station_property: "var_no2", available_geographic: "station_variables" },
    { id: "pm10", label: "PM10", name: "Particolato PM10", kind: "air", grins_variable: "PM10", station_property: "var_pm10", available_geographic: "station_variables" },
    { id: "pm25", label: "PM2.5", name: "Particolato PM2.5", kind: "air", grins_variable: "PM25", station_property: "var_pm25", available_geographic: "station_variables" },
    { id: "o3", label: "O₃", name: "Ozono", kind: "air", grins_variable: "O3", station_property: "var_o3", available_geographic: "station_variables" },
    { id: "co", label: "CO", name: "Monossido di carbonio", kind: "air", grins_variable: "CO", station_property: "var_co", available_geographic: "station_variables" },
    { id: "so2", label: "SO₂", name: "Diossido di zolfo", kind: "air", grins_variable: "SO2", station_property: "var_so2", available_geographic: "station_variables" },
    { id: "nh3", label: "NH₃", name: "Ammoniaca", kind: "air", grins_variable: "NH3", station_property: "var_nh3", available_geographic: "station_variables" },
  ];

  const CATEGORY_COPY = {
    suolo: "Consumo di suolo e rifiuti urbani, comune per comune.",
    aria: "Stazioni di monitoraggio e variabili del programma GRINS.",
    acqua: "Come le fonti descrivono sostanze e parametri delle acque.",
    cibo: "Come le fonti descrivono sostanze e parametri del cibo.",
    industrie: "Nessun livello verificato disponibile in questa versione.",
  };

  const TOKEN_LABELS = {
    valid: "valida",
    invalid: "non valida",
    missing: "non disponibile",
    unknown: "non noto",
    ambiguous: "ambiguo",
    outside: "fuori ambito",
    out_of_bounds: "fuori ambito",
    undocumented: "non documentato",
    documented: "documentato",
    not_documented: "non documentato",
    parsed: "da fonte",
    withheld: "ritenuta (withheld)",
    internal_only: "interna (internal_only)",
    eligible: "ammissibile",
    not_eligible: "non ammissibile",
    not_assessed: "non valutata",
    not_validated: "non validata",
    validated: "validata",
    documented_conflict: "conflitto documentato",
    withheld_pending_reviewed_rule: "non pubblicato in attesa di regola revisionata",
    background: "fondo",
    traffic: "traffico",
    industrial: "industriale",
    urban: "urbana",
    suburban: "suburbana",
    rural: "rurale",
    not_applicable: "non applicabile",
    not_a_cas: "non è un CAS",
    valid_syntax: "sintassi valida",
    invalid_syntax: "sintassi non valida",
    missing_check_digit: "cifra di controllo assente",
    not_checked: "non verificata",
  };

  const ROLE_LABELS = {
    reported_parameter: "Parametro riportato",
    reported_parameter_code: "Codice parametro",
    source_cas_claim: "Dichiarazione CAS della fonte",
    header_hint: "Intestazione colonna della fonte",
  };

  const DOMAIN_LABELS = { water: "Acqua", food: "Cibo", air: "Aria" };

  const KEY_LABELS = {
    municipalities: "Comuni",
    stations: "Stazioni",
    terms: "Termini",
    datasets: "Dataset",
    layers: "Livelli",
    sources: "Fonti",
    categories: "Categorie",
    domain_counts: "Conteggi per dominio",
    availability_counts: "Conteggi per disponibilità",
    dataset_count: "Dataset nell'atlante",
    source_cut: "Taglio fonte",
    publication_state: "Stato di pubblicazione",
    visibility: "Visibilità",
    municipality_count: "Comuni",
    station_count: "Stazioni",
    term_count: "Termini",
    feature_count: "Elementi",
    valid_municipalities: "Comuni validi",
    invalid_geometries: "Geometrie non valide",
    total_terms: "Termini totali",
  };

  const CURATED_CHIPS = [
    {
      id: "arsenico",
      label: "Arsenico",
      kind: "chemical",
      test: function (ctx) {
        return /arsen/.test(ctx.rawText) || ctx.rawCompact === "as";
      },
    },
    {
      id: "piombo",
      label: "Piombo",
      kind: "chemical",
      test: function (ctx) {
        return /piombo|plumb|\blead\b/.test(ctx.rawText) || ctx.rawCompact === "pb";
      },
    },
    {
      id: "mercurio",
      label: "Mercurio",
      kind: "chemical",
      test: function (ctx) {
        return /mercur/.test(ctx.rawText) || ctx.rawCompact === "hg";
      },
    },
    {
      id: "pfas",
      label: "PFAS",
      kind: "chemical",
      test: function (ctx) {
        return /pfas|pfos|pfoa|pfna|pfhx|pfda|pfba|pfbs|genx|perfluor|polifluor|polyfluor/.test(ctx.rawText);
      },
    },
    {
      id: "pesticidi",
      label: "Pesticidi",
      kind: "chemical",
      test: function (ctx) {
        return /pesticid|fitofarmac|glifosat|glyphosat|atrazin|clorpirifos|chlorpyrifos|metabolit|insetticid|erbicid|fungicid|diserbant|acaricid|neonicotin|imidacloprid|dimetoat|tebuconazol|boscalid|metalaxil|mancozeb/.test(ctx.full);
      },
    },
    {
      id: "pm25",
      label: "PM2.5",
      kind: "air",
      airId: "pm25",
      test: function (ctx) {
        return ctx.rawCompact.indexOf("pm25") === 0 || /pm ?2[.,]?5|particolato fine|particulate matter ?2[.,]?5/.test(ctx.rawText);
      },
    },
    {
      id: "pm10",
      label: "PM10",
      kind: "air",
      airId: "pm10",
      test: function (ctx) {
        return ctx.rawCompact.indexOf("pm10") === 0 || /(^|[^a-z0-9])pm ?10([^a-z0-9]|$)/.test(ctx.rawText);
      },
    },
    {
      id: "no2",
      label: "NO₂",
      kind: "air",
      airId: "no2",
      test: function (ctx) {
        return ctx.rawCompact === "no2" || /(^|[^a-z0-9])no ?2([^a-z0-9]|$)|biossido di azoto|nitrogen dioxide/.test(ctx.rawText);
      },
    },
  ];
  for (const chip of CURATED_CHIPS) {
    chip.substance = null;
  }

  /* ------------------------------------------------------------------ */
  /* State + DOM                                                         */
  /* ------------------------------------------------------------------ */

  const state = {
    ready: false,
    mapAvailable: false,
    mapLayer: "suolo-consumo",
    layer: "suolo-consumo",
    category: "suolo",
    substance: "no2",
    selectedMunicipality: null,
    selectedStation: null,
    termsQuery: "",
    termsChip: null,
    termsLimit: 40,
    previousGeoLayer: "suolo-consumo",
    lastLayers: {},
    mapTouched: false,
    initialHash: {},
    fallbackLat: 42.2,
    fallbackLng: 12.55,
    fallbackZoom: 4.7,
  };

  let meta = null;
  let municipalitiesGeo = null;
  let stationsGeo = null;
  let atlas = null;

  let map = null;
  let mapReady = false;
  let fallbackCanvas = null;
  let fallbackCtx = null;
  let muniByCode = new Map();
  let stationByCode = new Map();
  let muniSearchIndex = [];
  let termEntries = [];
  let searchSubstances = [];

  let lastFocusBeforeDetail = null;
  let lastFocusBeforeModal = null;
  let activeModal = null;
  let toastTimer = null;
  let loadingHideTimer = null;
  let legendCollapsed = false;
  let legendUserToggled = false;
  let lastHashWritten = "";
  let hoverMuniCode = null;
  let hoverStationCode = null;

  const searchState = { results: [], activeIndex: -1, open: false };

  const dom = {};

  const FINE_POINTER_QUERY = "(hover: hover) and (pointer: fine)";
  const REDUCED_MOTION_QUERY = "(prefers-reduced-motion: reduce)";
  const MOBILE_QUERY = "(max-width: 760px)";
  let mqMobile = null;
  let mqReduced = null;

  /* ------------------------------------------------------------------ */
  /* Small utilities                                                     */
  /* ------------------------------------------------------------------ */

  function $(id) {
    return document.getElementById(id);
  }

  function el(tag, attrs) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const key of Object.keys(attrs)) {
        const value = attrs[key];
        if (value === null || value === undefined || value === false) continue;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = String(value);
        else if (key === "dataset") {
          for (const dk of Object.keys(value)) node.dataset[dk] = String(value[dk]);
        } else if (value === true) node.setAttribute(key, "");
        else node.setAttribute(key, String(value));
      }
    }
    for (let i = 2; i < arguments.length; i++) appendChild(node, arguments[i]);
    return node;
  }

  function appendChild(node, child) {
    if (child === null || child === undefined || child === false || child === true) return;
    if (Array.isArray(child)) {
      for (const c of child) appendChild(node, c);
      return;
    }
    if (child instanceof Node) node.appendChild(child);
    else node.appendChild(document.createTextNode(String(child)));
  }

  function iconEl(name) {
    const tpl = document.getElementById("icon-" + name);
    if (tpl && tpl.content) {
      const frag = tpl.content.cloneNode(true);
      const svg = frag.querySelector("svg");
      if (svg) return svg;
    }
    return document.createTextNode("");
  }

  function isMobile() {
    return mqMobile ? mqMobile.matches : window.innerWidth <= 760;
  }

  function reducedMotion() {
    return mqReduced ? mqReduced.matches : false;
  }

  function motionDuration(ms) {
    return reducedMotion() ? 0 : ms;
  }

  function normText(value) {
    return String(value === null || value === undefined ? "" : value)
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/₂/g, "2")
      .replace(/₃/g, "3")
      .replace(/₅/g, "5")
      .replace(/₁/g, "1")
      .replace(/[’']/g, "'")
      .replace(/\s+/g, " ")
      .trim();
  }

  function compactText(value) {
    return normText(value).replace(/[^a-z0-9]/g, "");
  }

  function normId(value) {
    return String(value === null || value === undefined ? "" : value).toLowerCase().replace(/[^a-z0-9]/g, "");
  }

  function numOrNull(value) {
    if (typeof value === "number" && Number.isFinite(value)) return value;
    return null;
  }

  const numberFormats = new Map();
  function fmtNum(value, maxFractionDigits) {
    const digits = typeof maxFractionDigits === "number" ? maxFractionDigits : 0;
    if (typeof value !== "number" || !Number.isFinite(value)) return null;
    const key = String(digits);
    if (!numberFormats.has(key)) {
      numberFormats.set(key, new Intl.NumberFormat("it-IT", { maximumFractionDigits: digits, minimumFractionDigits: 0 }));
    }
    return numberFormats.get(key).format(value);
  }

  function capitalise(text) {
    const s = String(text || "");
    if (!s) return s;
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  function humanizeToken(value) {
    if (value === null || value === undefined || value === "") return "—";
    const raw = String(value);
    const key = raw.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(TOKEN_LABELS, key)) return TOKEN_LABELS[key];
    return raw.replace(/_/g, " ");
  }

  function prettyKey(key) {
    const k = String(key);
    if (Object.prototype.hasOwnProperty.call(KEY_LABELS, k)) return KEY_LABELS[k];
    const lower = k.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(KEY_LABELS, lower)) return KEY_LABELS[lower];
    const spaced = k.replace(/[_-]+/g, " ").trim();
    return capitalise(spaced);
  }

  function formatMetaValue(value) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "number") return fmtNum(value, 3) || String(value);
    if (typeof value === "boolean") return value ? "sì" : "no";
    if (typeof value === "string") return value;
    if (Array.isArray(value)) return value.map(formatMetaValue).join(", ");
    if (typeof value === "object") {
      return Object.keys(value).map(function (k) {
        const v = value[k];
        if (v !== null && typeof v === "object") return prettyKey(k);
        return prettyKey(k) + ": " + formatMetaValue(v);
      }).join(" · ");
    }
    return String(value);
  }

  function textItems(list) {
    if (list === null || list === undefined) return [];
    const source = Array.isArray(list) ? list : [list];
    const out = [];
    for (const item of source) {
      if (item === null || item === undefined) continue;
      if (typeof item === "string") {
        if (item.trim()) out.push(item);
      } else if (typeof item === "object") {
        const text = item.label || item.text || item.description || item.note || item.citation || item.summary;
        if (typeof text === "string" && text.trim()) out.push(text);
        else out.push(formatMetaValue(item));
      } else {
        out.push(formatMetaValue(item));
      }
    }
    return out;
  }

  function uniqueList(list) {
    const seen = new Set();
    const out = [];
    for (const item of list) {
      if (!item || seen.has(item)) continue;
      seen.add(item);
      out.push(item);
    }
    return out;
  }

  function dedupeMetaTokens(parts) {
    const seen = new Set();
    const out = [];
    for (const part of parts) {
      if (!part) continue;
      for (const raw of String(part).split(" · ")) {
        const token = raw.trim();
        if (!token) continue;
        const key = compactText(token);
        if (!key || seen.has(key)) continue;
        seen.add(key);
        out.push(token);
      }
    }
    return out;
  }

  /* ------------------------------------------------------------------ */
  /* Layer / category helpers                                            */
  /* ------------------------------------------------------------------ */

  function categoryById(id) {
    if (!meta || !Array.isArray(meta.categories)) return null;
    return meta.categories.find(function (c) { return c && c.id === id; }) || null;
  }

  function categoryLabelOf(id) {
    const c = categoryById(id);
    return c && c.label ? c.label : String(id || "");
  }

  function currentLayer() {
    if (!meta || !meta.layers) return null;
    return meta.layers[state.layer] || null;
  }

  function isGeographicLayer(layer) {
    return !!layer && GEO_KINDS.indexOf(layer.kind) !== -1;
  }

  function isChoroplethLayer(layer) {
    return !!layer && layer.kind === "municipality_choropleth";
  }

  function isStationsLayer(layer) {
    return !!layer && (layer.kind === "station_points" || layer.kind === "station_variables");
  }

  function isStationVariablesLayer(layer) {
    return !!layer && layer.kind === "station_variables";
  }

  function isWasteLayer(layer, layerId) {
    if (!layer) return false;
    if (layerId === "suolo-rifiuti" || layer.id === "suolo-rifiuti") return true;
    return layer.property === "waste_total";
  }

  function defaultGeoLayer() {
    if (meta && meta.layers) {
      if (meta.layers["suolo-consumo"] && isGeographicLayer(meta.layers["suolo-consumo"])) return "suolo-consumo";
      for (const id of Object.keys(meta.layers)) {
        if (isGeographicLayer(meta.layers[id])) return id;
      }
    }
    return "suolo-consumo";
  }

  function layerPeriod(layer) {
    if (!layer) return "";
    if (layer.period_label) return String(layer.period_label);
    if (layer.period) return String(layer.period);
    return "";
  }

  function layerUnit(layer) {
    if (!layer) return "";
    if (layer.value_format === "percent") return "%";
    if (layer.value_format === "tonnes") return "t";
    if (layer.unit) return String(layer.unit);
    return "";
  }

  function formatLayerValue(layer, value) {
    const n = numOrNull(value);
    if (n === null) return null;
    const fmt = layer ? layer.value_format : null;
    const num = fmtNum(n, fmt === "percent" ? 2 : 0);
    if (num === null) return null;
    if (fmt === "percent") return num + " %";
    const unit = layerUnit(layer);
    return unit ? num + " " + unit : num;
  }

  function isMapSubstance(s) {
    if (!s) return false;
    if (s.available_geographic === "station_variables") return true;
    return !s.available_geographic && !!s.station_property;
  }

  function getMapSubstances() {
    const list = meta && Array.isArray(meta.substances) ? meta.substances.filter(isMapSubstance) : [];
    return list.length ? list : FALLBACK_SUBSTANCES;
  }

  function prettySubstanceLabel(s) {
    if (!s) return "";
    const map = { no2: "NO₂", pm10: "PM10", pm25: "PM2.5", o3: "O₃", co: "CO", so2: "SO₂", nh3: "NH₃", no: "NO" };
    const key = normId(s.id);
    if (map[key]) return map[key];
    if (s.label) return String(s.label);
    return s.name ? String(s.name) : String(s.id || "");
  }

  function stationPropertyFor(s) {
    if (!s) return "var_no2";
    if (s.station_property) return String(s.station_property);
    return "var_" + normId(s.id);
  }

  function currentSubstance() {
    const list = getMapSubstances();
    const wanted = normId(state.substance);
    return list.find(function (s) { return normId(s.id) === wanted; }) ||
      list.find(function (s) { return normId(stationPropertyFor(s)) === wanted; }) ||
      list[0] || null;
  }

  function ensureSubstance() {
    const list = getMapSubstances();
    const wanted = normId(state.substance);
    const found = list.find(function (s) { return normId(s.id) === wanted; });
    if (found) {
      state.substance = found.id;
      return;
    }
    const layer = meta && meta.layers ? meta.layers["aria-variabili"] : null;
    const def = layer && layer.default_substance ? list.find(function (s) { return normId(s.id) === normId(layer.default_substance); }) : null;
    state.substance = (def || list[0]).id;
  }

  function findMetaSubstanceForChip(chip) {
    if (!chip || !meta || !Array.isArray(meta.substances)) return null;
    const ids = [];
    if (chip.id) ids.push(normId(chip.id));
    if (chip.airId) ids.push(normId(chip.airId));
    return meta.substances.find(function (s) {
      if (!s) return false;
      const sid = normId(s.id);
      const slab = compactText(s.label || "");
      const prop = normId(String(s.station_property || "").replace(/^var_/, ""));
      const grin = normId(s.grins_variable || "");
      return ids.indexOf(sid) !== -1 || ids.indexOf(slab) !== -1 || ids.indexOf(prop) !== -1 || (chip.kind === "air" && grin && ids.indexOf(grin) !== -1);
    }) || null;
  }

  function findMapSubstanceForChip(chip) {
    if (!chip) return null;
    const ids = [];
    if (chip.id) ids.push(normId(chip.id));
    if (chip.airId) ids.push(normId(chip.airId));
    const list = getMapSubstances();
    return list.find(function (s) {
      return ids.indexOf(normId(s.id)) !== -1 ||
        ids.indexOf(compactText(s.label || "")) !== -1 ||
        ids.indexOf(normId(String(s.station_property || "").replace(/^var_/, ""))) !== -1;
    }) || null;
  }

  function chipForSubstance(s) {
    if (!s) return null;
    const sid = normId(s.id);
    const slab = compactText(s.label || "");
    const sname = compactText(s.name || "");
    return CURATED_CHIPS.find(function (chip) {
      const ids = [];
      if (chip.id) ids.push(normId(chip.id));
      if (chip.airId) ids.push(normId(chip.airId));
      return ids.some(function (id) { return id && (id === sid || id === slab || id === sname); });
    }) || null;
  }

  function findMapSubstanceByText(text) {
    const qn = normText(text);
    const qc = compactText(text);
    if (!qc) return null;
    return getMapSubstances().find(function (s) {
      return normId(s.id) === qc ||
        compactText(s.label || "") === qc ||
        compactText(s.name || "") === qc ||
        (s.grins_variable && normId(s.grins_variable) === qc);
    }) || null;
  }

  function chipMatchCountInDomain(chip, domain) {
    let count = 0;
    for (const entry of termEntries) {
      if (termMatchesDomain(entry.term, domain) && chipMatchesEntry(chip, entry)) count++;
    }
    return count;
  }

  function chipMatchesEntry(chip, entry) {
    if (!chip || !entry) return false;
    if (chip.test && chip.test(entry.chipContext)) return true;
    const sub = chip.substance;
    if (!sub) return false;
    const extras = [];
    if (sub.terms_notation) extras.push(String(sub.terms_notation));
    if (Array.isArray(sub.terms_match)) {
      for (const x of sub.terms_match) {
        if (typeof x === "string" && x.trim()) extras.push(x);
      }
    }
    for (const extra of extras) {
      const ec = compactText(extra);
      const en = normText(extra);
      if (!ec) continue;
      if (ec.length <= 3) {
        if (entry.rawCompact === ec) return true;
        if (entry.rawNorm === en) return true;
      } else if (entry.rawCompact.indexOf(ec) === 0 || entry.rawText.indexOf(en) !== -1 || entry.haystack.indexOf(en) !== -1) {
        return true;
      }
    }
    return false;
  }

  /* ------------------------------------------------------------------ */
  /* Boot + data loading                                                 */
  /* ------------------------------------------------------------------ */

  function boot() {
    cacheDom();
    mqMobile = window.matchMedia(MOBILE_QUERY);
    mqReduced = window.matchMedia(REDUCED_MOTION_QUERY);
    bindStaticEvents();
    syncDesktopPanelAria();
    setLegendCollapsed(isMobile());
    loadAll();
  }

  function cacheDom() {
    const ids = [
      "map", "map-tooltip", "loading-overlay", "error-overlay", "error-message", "retry-button",
      "brand-home", "search-wrap", "search-toggle", "search-panel", "search-input", "search-close", "search-results",
      "open-info", "open-share", "category-strip", "explorer-panel", "panel-grab", "category-tabs", "panel-close",
      "layers-view", "layers-title", "layers-subtitle", "layer-options", "substance-block", "substance-chips",
      "layer-callout", "layer-description", "layer-disclaimer", "terms-view", "terms-eyebrow", "terms-title", "terms-subtitle",
      "terms-missing-list", "terms-search", "terms-search-clear", "terms-chips", "terms-chips-hint", "terms-air-chips",
      "terms-count", "terms-reset", "terms-results", "terms-more", "unavailable-view", "unavailable-eyebrow", "unavailable-title",
      "unavailable-sub", "unavailable-requirements", "unavailable-extra", "unavailable-info-btn",
      "legend-card", "legend-category", "legend-period", "legend-title", "legend-toggle", "legend-body", "legend-note",
      "legend-items", "legend-source", "legend-caveat", "legend-caveat-text", "layers-fab", "layers-fab-label",
      "detail-panel", "detail-grab", "detail-eyebrow", "detail-title", "detail-sub", "detail-close", "detail-body",
      "modal-backdrop", "info-modal", "info-status-title", "info-status-text", "info-counts",
      "info-boundary-note", "info-geometry-note", "info-sources-dynamic",
      "info-limitations-dynamic", "info-missing", "info-atlas", "share-modal", "share-card", "share-image",
      "share-card-title", "share-card-subtitle", "share-card-metric", "share-card-layer", "share-card-period", "share-card-source",
      "share-card-caveat", "share-card-disclaimer", "share-url", "share-copy", "share-native", "toast",
    ];
    for (const id of ids) {
      const key = id.replace(/-([a-z0-9])/g, function (_, ch) { return ch.toUpperCase(); });
      dom[key] = document.getElementById(id);
    }
  }

  async function fetchJson(url) {
    const response = await fetch(url, { credentials: "same-origin", cache: "no-store" });
    if (!response.ok) {
      const err = new Error(url + " (" + response.status + ")");
      err.file = url;
      err.status = response.status;
      throw err;
    }
    return response.json();
  }

  async function loadAll() {
    showLoading();
    resetMapState();
    lastHashWritten = "";
    try {
      const results = await Promise.all([
        fetchJson(DATA_PATHS.meta),
        fetchJson(DATA_PATHS.municipalities),
        fetchJson(DATA_PATHS.stations),
        fetchJson(DATA_PATHS.terms),
        fetchJson(DATA_PATHS.atlas),
      ]);
      const metaData = results[0];
      const muniData = results[1];
      const stationData = results[2];
      let termsData = results[3];
      const atlasData = results[4];
      if (!metaData || typeof metaData !== "object" || !metaData.layers || typeof metaData.layers !== "object") {
        throw new Error("Formato di /data/meta.json non riconosciuto.");
      }
      if (!muniData || !Array.isArray(muniData.features)) {
        throw new Error("Formato di /data/municipalities.geojson non riconosciuto.");
      }
      if (!stationData || !Array.isArray(stationData.features)) {
        throw new Error("Formato di /data/stations.geojson non riconosciuto.");
      }
      meta = metaData;
      municipalitiesGeo = muniData;
      stationsGeo = stationData;
      termsData = Array.isArray(termsData) ? termsData : (termsData && Array.isArray(termsData.terms) ? termsData.terms : []);
      atlas = atlasData && typeof atlasData === "object" ? atlasData : null;
      prepareIndexes(termsData);
    } catch (err) {
      const detail = err && err.message ? " (" + err.message + ")" : "";
      showError("Non riusciamo a caricare i dati ambientali" + detail + ". Controlla che il servizio dati locale sia attivo, poi riprova.");
      return;
    }
    try {
      initStateFromHash();
      initMapOrFallback();
    } catch (err) {
      console.warn("Inizializzazione non riuscita", err);
      showError("Si è verificato un errore durante l'inizializzazione della mappa. Riprova.");
    }
  }

  function prepareIndexes(termsData) {
    if (!Array.isArray(meta.categories) || !meta.categories.length) {
      meta.categories = Object.keys(meta.layers).map(function (id) {
        const layer = meta.layers[id] || {};
        return { id: layer.category || "suolo", label: categoryLabelFallback(layer.category || "suolo"), default_layer: id };
      }).filter(function (c, i, arr) { return arr.findIndex(function (x) { return x.id === c.id; }) === i; });
    }
    for (const chip of CURATED_CHIPS) {
      chip.substance = findMetaSubstanceForChip(chip);
    }

    muniByCode = new Map();
    muniSearchIndex = [];
    for (const feature of municipalitiesGeo.features) {
      const props = feature && feature.properties ? feature.properties : {};
      if (props.code === null || props.code === undefined) continue;
      const code = String(props.code);
      muniByCode.set(code, feature);
      muniSearchIndex.push({ code: code, name: props.name ? String(props.name) : "Comune " + code, norm: normText(props.name || "") });
    }
    muniSearchIndex.sort(function (a, b) {
      const d = a.norm.localeCompare(b.norm, "it");
      return d !== 0 ? d : a.code.localeCompare(b.code);
    });

    stationByCode = new Map();
    for (const feature of stationsGeo.features) {
      const props = feature && feature.properties ? feature.properties : {};
      if (props.code === null || props.code === undefined) continue;
      stationByCode.set(String(props.code), feature);
    }

    termEntries = [];
    const termSource = Array.isArray(termsData) ? termsData : [];
    for (let i = 0; i < termSource.length; i++) {
      const term = termSource[i];
      if (!term || typeof term !== "object") continue;
      const rawToken = term.raw_token !== null && term.raw_token !== undefined ? String(term.raw_token) : "";
      const rawText = normText(
        [rawToken, term.documented_vocabulary_label, term.documented_vocabulary_notation, term.raw_qualifier_label, term.raw_context_label]
          .filter(Boolean).join(" ")
      );
      const rawNorm = normText(rawToken);
      const rawCompact = compactText(rawToken);
      const haystack = normText(
        [rawToken, term.documented_vocabulary_label, term.documented_vocabulary_notation, term.raw_qualifier_label, term.raw_context_label, term.matrix, term.raw_matrix_label, term.source_contract, term.dataset_id, term.publisher, term.programme, term.role, term.term_id, term.release]
          .filter(Boolean).join(" ")
      );
      termEntries.push({
        term: term,
        haystack: haystack,
        compactHaystack: haystack.replace(/[^a-z0-9]/g, ""),
        rawNorm: rawNorm,
        rawCompact: rawCompact,
        rawText: rawText,
        chipContext: { rawText: rawText, rawCompact: rawCompact, full: haystack },
      });
    }

    searchSubstances = [];
    const seenSub = new Set();
    const metaSubs = Array.isArray(meta.substances) ? meta.substances : [];
    for (const s of metaSubs) {
      if (!s || s.id === null || s.id === undefined) continue;
      const key = normId(s.id);
      if (seenSub.has(key)) continue;
      seenSub.add(key);
      searchSubstances.push({
        key: key,
        id: s.id,
        label: prettySubstanceLabel(s),
        name: s.name ? String(s.name) : "",
        substance: s,
        chip: chipForSubstance(s),
        mapCapable: isMapSubstance(s) || !!chipForSubstance(s) && chipForSubstance(s).kind === "air",
      });
    }
    for (const chip of CURATED_CHIPS) {
      const already = searchSubstances.some(function (item) {
        if (item.chip === chip) return true;
        const ids = [];
        if (chip.id) ids.push(normId(chip.id));
        if (chip.airId) ids.push(normId(chip.airId));
        return ids.indexOf(normId(item.id)) !== -1 || ids.indexOf(compactText(item.label)) !== -1 || ids.indexOf(item.key) !== -1;
      });
      if (already) continue;
      const sub = findMetaSubstanceForChip(chip);
      searchSubstances.push({
        key: "chip-" + chip.id,
        id: sub ? sub.id : (chip.airId || chip.id),
        label: chip.label,
        name: chip.label,
        substance: sub,
        chip: chip,
        mapCapable: chip.kind === "air",
      });
    }
  }

  function categoryLabelFallback(id) {
    const labels = { suolo: "Suolo", aria: "Aria", acqua: "Acqua", cibo: "Cibo", industrie: "Industrie" };
    return labels[id] || capitalise(String(id || ""));
  }

  /* ------------------------------------------------------------------ */
  /* Hash state                                                          */
  /* ------------------------------------------------------------------ */

  function parseHash() {
    const out = {};
    let raw = "";
    try {
      raw = String(window.location.hash || "").replace(/^#/, "");
    } catch (err) {
      raw = "";
    }
    if (!raw) return out;
    const params = new URLSearchParams(raw);
    for (const key of HASH_KEYS) {
      if (params.has(key)) out[key] = params.get(key);
    }
    return out;
  }

  function initStateFromHash() {
    const h = parseHash();
    state.initialHash = h;
    const cats = Array.isArray(meta.categories) ? meta.categories : [];
    let layerId = h.layer && meta.layers[h.layer] ? h.layer : null;
    const catFromHash = h.category ? cats.find(function (c) { return c.id === h.category; }) : null;
    if (!layerId && catFromHash && catFromHash.default_layer && meta.layers[catFromHash.default_layer]) {
      layerId = catFromHash.default_layer;
    }
    if (!layerId) layerId = defaultGeoLayer();
    let layer = meta.layers[layerId] || null;
    if (!layer) {
      layer = {
        id: layerId, category: "suolo", kind: "municipality_choropleth", available: true,
        label: "Consumo di suolo 2025", property: "land_pct", classes: [], period: "2025",
      };
      meta.layers[layerId] = layer;
    }
    let cat = layer.category ? categoryById(layer.category) : null;
    if (!cat) cat = catFromHash || cats[0] || { id: layer.category || "suolo", label: categoryLabelFallback(layer.category || "suolo"), default_layer: layerId };
    state.category = cat.id;
    state.layer = layerId;

    state.lastLayers = {};
    for (const c of cats) {
      if (c && c.id && c.default_layer && meta.layers[c.default_layer]) state.lastLayers[c.id] = c.default_layer;
    }
    if (isGeographicLayer(layer)) {
      state.mapLayer = layerId;
      state.previousGeoLayer = layerId;
      state.lastLayers[cat.id] = layerId;
    } else {
      state.mapLayer = defaultGeoLayer();
      state.previousGeoLayer = state.mapLayer;
    }

    const mapSubs = getMapSubstances();
    let subId = null;
    if (h.substance) {
      const found = mapSubs.find(function (s) { return normId(s.id) === normId(h.substance) || compactText(s.label || "") === compactText(h.substance); });
      if (found) subId = found.id;
    }
    if (!subId) {
      const defLayer = meta.layers["aria-variabili"];
      const def = defLayer && defLayer.default_substance ? mapSubs.find(function (s) { return normId(s.id) === normId(defLayer.default_substance); }) : null;
      subId = (def || mapSubs[0]).id;
    }
    state.substance = subId;
    state.selectedMunicipality = null;
    state.selectedStation = null;
    state.termsQuery = typeof h.terms_q === "string" ? h.terms_q.slice(0, 200) : "";
    state.termsChip = typeof h.terms_chip === "string" && h.terms_chip ? h.terms_chip : null;
    state.termsLimit = 40;
    state.mapTouched = false;
  }

  function getCameraState() {
    if (state.mapAvailable && map) {
      const c = map.getCenter();
      return { lat: c.lat, lng: c.lng, zoom: map.getZoom() };
    }
    return { lat: state.fallbackLat, lng: state.fallbackLng, zoom: state.fallbackZoom };
  }

  function serializeHash() {
    const params = new URLSearchParams();
    params.set("layer", state.layer);
    params.set("category", state.category);
    const cam = getCameraState();
    params.set("lat", cam.lat.toFixed(5));
    params.set("lng", cam.lng.toFixed(5));
    params.set("zoom", cam.zoom.toFixed(2));
    const layer = currentLayer();
    const period = layer && (layer.period || layer.period_label);
    if (period && period !== "—") params.set("period", String(period));
    if (isStationVariablesLayer(layer) || state.selectedStation && isStationsLayer(layer) && state.category === "aria") {
      const sub = currentSubstance();
      if (sub) params.set("substance", String(sub.id));
    }
    if (state.selectedMunicipality) params.set("comune", String(state.selectedMunicipality));
    if (state.selectedStation) params.set("station", String(state.selectedStation));
    if (layer && layer.kind === "terms_index") {
      if (state.termsQuery) params.set("terms_q", String(state.termsQuery));
      if (state.termsChip) params.set("terms_chip", String(state.termsChip));
    }
    return params.toString();
  }

  function buildShareUrl() {
    const base = String(window.location.href).split("#")[0];
    return base + "#" + serializeHash();
  }

  function syncHash() {
    if (!meta) return;
    const hash = "#" + serializeHash();
    if (hash === lastHashWritten) return;
    lastHashWritten = hash;
    try {
      window.history.replaceState(null, "", hash);
    } catch (err) {
      try { window.location.hash = hash; } catch (err2) { /* ignore */ }
    }
  }

  /* ------------------------------------------------------------------ */
  /* Map: style + expressions                                            */
  /* ------------------------------------------------------------------ */

  function buildClassExpression(prop, classes, missingColor) {
    const branches = [];
    const sorted = (Array.isArray(classes) ? classes : []).slice().sort(function (a, b) {
      const am = a && a.min !== null && a.min !== undefined && Number.isFinite(Number(a.min)) ? Number(a.min) : -Infinity;
      const bm = b && b.min !== null && b.min !== undefined && Number.isFinite(Number(b.min)) ? Number(b.min) : -Infinity;
      return am - bm;
    });
    for (const c of sorted) {
      if (!c || !c.color) continue;
      const conds = [];
      if (c.min !== null && c.min !== undefined && Number.isFinite(Number(c.min))) conds.push([">=", ["get", prop], Number(c.min)]);
      if (c.max !== null && c.max !== undefined && Number.isFinite(Number(c.max))) conds.push(["<=", ["get", prop], Number(c.max)]);
      if (conds.length === 0) continue;
      const cond = conds.length === 1 ? conds[0] : ["all"].concat(conds);
      branches.push(cond, c.color);
    }
    if (!branches.length) return missingColor;
    return ["case", ["==", ["typeof", ["get", prop]], "number"], ["case"].concat(branches, [missingColor]), missingColor];
  }

  function buildWasteExpression(layer, layerId) {
    const prop = layer && layer.property ? layer.property : "waste_total";
    const classesExpr = buildClassExpression(prop, layer ? layer.classes : [], MISSING_COLOR);
    return [
      "case",
      ["==", ["get", "waste_scope"], "direct"],
      classesExpr,
      ["==", ["get", "waste_scope"], "referral"],
      REFERRAL_COLOR,
      NONE_COLOR,
    ];
  }

  function choroplethExpression(layer, layerId) {
    if (!layer) return MISSING_COLOR;
    if (isWasteLayer(layer, layerId)) return buildWasteExpression(layer, layerId);
    return buildClassExpression(layer.property || "land_pct", layer.classes, MISSING_COLOR);
  }

  function stationTypeColorExpression(layer) {
    const classes = layer && Array.isArray(layer.classes) ? layer.classes : [];
    const pairs = [];
    for (const c of classes) {
      if (c && c.value !== null && c.value !== undefined && c.color) {
        pairs.push(String(c.value), c.color);
      }
    }
    if (!pairs.length) return FALLBACK_STATION_COLOR;
    return ["match", ["get", "station_type"]].concat(pairs, [FALLBACK_STATION_COLOR]);
  }

  function variablePaint(layer, substance) {
    const prop = stationPropertyFor(substance);
    const classes = layer && Array.isArray(layer.classes) ? layer.classes : [];
    const hasValue = ["==", ["typeof", ["get", prop]], "number"];
    const color = ["case", hasValue, buildClassExpression(prop, classes, MISSING_COLOR), NO_VALUE_FILL];
    const stroke = ["case", hasValue, "#ffffff", NO_VALUE_STROKE];
    const strokeWidth = ["case", hasValue, 1.1, 1.6];
    return { color: color, stroke: stroke, strokeWidth: strokeWidth };
  }

  function slimFeatureCollection(collection, omitKeys) {
    const omit = new Set(omitKeys || []);
    const features = [];
    for (const feature of (collection && collection.features) || []) {
      if (!feature || !feature.geometry) continue;
      const props = feature.properties || {};
      const clean = {};
      for (const key of Object.keys(props)) {
        if (omit.has(key)) continue;
        const value = props[key];
        if (value === null || typeof value === "string" || typeof value === "number" || typeof value === "boolean") clean[key] = value;
      }
      features.push({ type: "Feature", id: feature.id, geometry: feature.geometry, properties: clean });
    }
    return { type: "FeatureCollection", features: features };
  }

  function buildMapStyle() {
    const first = meta.layers["suolo-consumo"] || meta.layers[defaultGeoLayer()] || {};
    const fillColor = choroplethExpression(first, "suolo-consumo");
    // MapLibre only needs flat, render-relevant properties; nested station
    // variable records stay in the local index and never enter the worker.
    const mapMuniData = slimFeatureCollection(municipalitiesGeo, []);
    const mapStationData = slimFeatureCollection(stationsGeo, ["variables"]);
    return {
      version: 8,
      name: "Terra Italia",
      sources: {
        municipalities: { type: "geojson", data: mapMuniData, promoteId: "code" },
        stations: { type: "geojson", data: mapStationData, promoteId: "code" },
      },
      layers: [
        { id: "background", type: "background", paint: { "background-color": SEA_COLOR } },
        {
          id: "municipalities-fill",
          type: "fill",
          source: "municipalities",
          paint: { "fill-color": fillColor, "fill-opacity": 0.95, "fill-antialias": true },
        },
        {
          id: "municipalities-line",
          type: "line",
          source: "municipalities",
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": BORDER_COLOR,
            "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.25, 6, 0.45, 8, 0.7, 11, 1.1],
          },
        },
        {
          id: "municipalities-hover",
          type: "line",
          source: "municipalities",
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": "#15302a",
            "line-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 1, 0],
            "line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.1, 9, 2.4],
          },
        },
        {
          id: "municipalities-selected",
          type: "line",
          source: "municipalities",
          filter: ["==", ["get", "code"], "__none__"],
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": ACCENT_CSS,
            "line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.6, 9, 3.2],
          },
        },
        {
          id: "stations-circle",
          type: "circle",
          source: "stations",
          layout: { visibility: "none" },
          paint: {
            "circle-color": FALLBACK_STATION_COLOR,
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 2.9, 6, 4.4, 9, 6.6, 12, 9.5],
            "circle-stroke-color": "#ffffff",
            "circle-stroke-width": 1.1,
            "circle-stroke-opacity": 0.95,
            "circle-opacity": 0.96,
          },
        },
        {
          id: "stations-selected-halo",
          type: "circle",
          source: "stations",
          filter: ["==", ["get", "code"], "__none__"],
          layout: { visibility: "none" },
          paint: {
            "circle-color": "rgba(0, 0, 0, 0)",
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 6.4, 6, 8.4, 9, 11.2, 12, 15],
            "circle-stroke-color": "#ffffff",
            "circle-stroke-width": 4.6,
            "circle-stroke-opacity": 0.95,
          },
        },
        {
          id: "stations-selected",
          type: "circle",
          source: "stations",
          filter: ["==", ["get", "code"], "__none__"],
          layout: { visibility: "none" },
          paint: {
            "circle-color": "rgba(0, 0, 0, 0)",
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 5.6, 6, 7.4, 9, 10.2, 12, 14],
            "circle-stroke-color": ACCENT_CSS,
            "circle-stroke-width": 2.4,
          },
        },
        {
          id: "stations-hit",
          type: "circle",
          source: "stations",
          layout: { visibility: "none" },
          paint: {
            "circle-color": "#000000",
            "circle-opacity": 0,
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 12, 10, 18],
          },
        },
      ],
    };
  }

  function webglAvailable() {
    if (typeof window.maplibregl === "undefined") return false;
    try {
      const canvas = document.createElement("canvas");
      return !!(window.WebGLRenderingContext && (canvas.getContext("webgl2") || canvas.getContext("webgl") || canvas.getContext("experimental-webgl")));
    } catch (err) {
      return false;
    }
  }

  function resetMapState() {
    if (map) {
      try { map.remove(); } catch (err) { /* ignore */ }
      map = null;
    }
    mapReady = false;
    state.mapAvailable = false;
    fallbackCanvas = null;
    fallbackCtx = null;
    hoverMuniCode = null;
    hoverStationCode = null;
    if (dom.map) {
      dom.map.classList.remove("map--fallback");
      dom.map.replaceChildren();
    }
  }

  function initMapOrFallback() {
    resetMapState();
    if (!webglAvailable()) {
      initFallbackMap();
      state.ready = true;
      startExperience();
      requestAnimationFrame(function () { requestAnimationFrame(hideLoading); });
      return;
    }
    try {
      map = new window.maplibregl.Map({
        container: dom.map,
        style: buildMapStyle(),
        center: [12.55, 42.2],
        zoom: 4.7,
        minZoom: 3.4,
        maxZoom: 14,
        attributionControl: false,
        renderWorldCopies: false,
        preserveDrawingBuffer: true,
        dragRotate: false,
        pitchWithRotate: false,
        touchPitch: false,
        fadeDuration: 0,
      });
    } catch (err) {
      console.warn("MapLibre non disponibile, uso l'anteprima statica", err);
      map = null;
      initFallbackMap();
      state.ready = true;
      startExperience();
      requestAnimationFrame(function () { requestAnimationFrame(hideLoading); });
      return;
    }
    state.mapAvailable = true;
    let loadGuard = null;
    map.on("load", function () {
      if (mapReady) return;
      mapReady = true;
      state.ready = true;
      window.clearTimeout(loadGuard);
      addMapControls();
      attachMapEvents();
      startExperience();
      map.once("idle", hideLoading);
      window.setTimeout(hideLoading, 2400);
    });
    map.on("error", function (e) {
      const message = e && e.error && e.error.message ? String(e.error.message) : "";
      if (message) console.warn("MapLibre:", message);
      if (map && !mapReady && /worker|content security|csp|script-src|webgl/i.test(message)) {
        window.clearTimeout(loadGuard);
        resetMapState();
        initFallbackMap();
        state.ready = true;
        startExperience();
        window.setTimeout(hideLoading, 60);
      }
    });
    loadGuard = window.setTimeout(function () {
      if (mapReady) return;
      console.warn("MapLibre non ha completato il caricamento: uso l'anteprima statica");
      resetMapState();
      initFallbackMap();
      state.ready = true;
      startExperience();
      window.setTimeout(hideLoading, 60);
    }, 7000);
  }

  function addMapControls() {
    if (!map) return;
    map.addControl(new window.maplibregl.NavigationControl({ showCompass: false, showZoom: true }), "bottom-right");
    map.addControl(new window.maplibregl.ScaleControl({ maxWidth: 96, unit: "metric" }), "bottom-right");
    if (map.touchZoomRotate && map.touchZoomRotate.disableRotation) map.touchZoomRotate.disableRotation();
  }

  /* ------------------------------------------------------------------ */
  /* Map: camera + layers                                                */
  /* ------------------------------------------------------------------ */

  function computeItaliaPadding() {
    if (isMobile()) return { top: 128, bottom: 92, left: 14, right: 14 };
    let left = 368;
    const rect = dom.explorerPanel ? dom.explorerPanel.getBoundingClientRect() : null;
    if (rect && rect.width > 0) left = Math.round(rect.right + 24);
    return { top: 88, bottom: 64, left: left, right: 36 };
  }

  function selectionPadding() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (isMobile()) return { top: 122, bottom: Math.round(h * 0.63), left: 26, right: 26 };
    let left = 368;
    const rect = dom.explorerPanel ? dom.explorerPanel.getBoundingClientRect() : null;
    if (rect && rect.width > 0) left = Math.round(rect.right + 22);
    const right = 16 + 392 + 26;
    if (left + right > w - 120) {
      return { top: 88, bottom: 70, left: Math.max(56, Math.round(w * 0.15)), right: Math.max(56, Math.round(w * 0.15)) };
    }
    return { top: 88, bottom: 70, left: left, right: right };
  }

  function fitItalia(opts) {
    if (!state.mapAvailable || !map || !mapReady) return;
    const options = opts || {};
    const duration = options.duration === undefined ? 0 : motionDuration(options.duration);
    map.fitBounds(ITALY_BOUNDS, { padding: computeItaliaPadding(), duration: duration });
  }

  function geometryBounds(geometry) {
    if (!geometry) return null;
    let minLng = Infinity;
    let minLat = Infinity;
    let maxLng = -Infinity;
    let maxLat = -Infinity;
    const visit = function (coords) {
      if (!Array.isArray(coords)) return;
      if (coords.length >= 2 && typeof coords[0] === "number" && typeof coords[1] === "number") {
        if (Number.isFinite(coords[0]) && Number.isFinite(coords[1])) {
          if (coords[0] < minLng) minLng = coords[0];
          if (coords[0] > maxLng) maxLng = coords[0];
          if (coords[1] < minLat) minLat = coords[1];
          if (coords[1] > maxLat) maxLat = coords[1];
        }
        return;
      }
      for (const c of coords) visit(c);
    };
    if (geometry.type === "Polygon" || geometry.type === "MultiPolygon") visit(geometry.coordinates);
    if (!Number.isFinite(minLng) || !Number.isFinite(minLat)) return null;
    return [minLng, minLat, maxLng, maxLat];
  }

  function fitMunicipality(feature, opts) {
    if (!state.mapAvailable || !map || !mapReady) return;
    const options = opts || {};
    const bounds = geometryBounds(feature && feature.geometry);
    if (!bounds) return;
    const duration = options.instant ? 0 : motionDuration(750);
    const padding = selectionPadding();
    if (bounds[0] === bounds[2] && bounds[1] === bounds[3]) {
      map.easeTo({ center: [bounds[0], bounds[1]], zoom: Math.max(map.getZoom(), 10.5), padding: padding, duration: duration });
      return;
    }
    map.fitBounds([[bounds[0], bounds[1]], [bounds[2], bounds[3]]], { padding: padding, maxZoom: 11.5, duration: duration });
  }

  function centerStation(feature, opts) {
    if (!state.mapAvailable || !map || !mapReady) return;
    const options = opts || {};
    const geom = feature && feature.geometry;
    if (!geom || !Array.isArray(geom.coordinates)) return;
    const lng = Number(geom.coordinates[0]);
    const lat = Number(geom.coordinates[1]);
    if (!Number.isFinite(lng) || !Number.isFinite(lat)) return;
    map.easeTo({
      center: [lng, lat],
      zoom: Math.max(map.getZoom(), 9.6),
      padding: selectionPadding(),
      duration: options.instant ? 0 : motionDuration(650),
    });
  }

  function setLayerVisibility(ids, visibility) {
    for (const id of ids) {
      if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visibility);
    }
  }

  function updateSelectionFilters() {
    if (!state.mapAvailable || !map || !mapReady) return;
    const muni = state.selectedMunicipality ? String(state.selectedMunicipality) : "__none__";
    const station = state.selectedStation ? String(state.selectedStation) : "__none__";
    if (map.getLayer("municipalities-selected")) map.setFilter("municipalities-selected", ["==", ["to-string", ["get", "code"]], muni]);
    if (map.getLayer("stations-selected")) map.setFilter("stations-selected", ["==", ["to-string", ["get", "code"]], station]);
    if (map.getLayer("stations-selected-halo")) map.setFilter("stations-selected-halo", ["==", ["to-string", ["get", "code"]], station]);
  }

  function applyMapLayer(mapLayerId) {
    if (!state.mapAvailable) {
      renderFallbackMap();
      return;
    }
    if (!map || !mapReady) return;
    clearMuniHover();
    hoverStationCode = null;
    const layer = (meta.layers && meta.layers[mapLayerId]) || {};
    const kind = layer.kind || "municipality_choropleth";
    if (kind === "municipality_choropleth") {
      map.setPaintProperty("municipalities-fill", "fill-color", choroplethExpression(layer, mapLayerId));
      map.setPaintProperty("municipalities-fill", "fill-opacity", 0.95);
      setLayerVisibility(["municipalities-fill", "municipalities-line"], "visible");
      setLayerVisibility(["stations-circle", "stations-hit", "stations-selected", "stations-selected-halo"], "none");
    } else {
      map.setPaintProperty("municipalities-fill", "fill-color", LAND_NEUTRAL);
      map.setPaintProperty("municipalities-fill", "fill-opacity", 1);
      setLayerVisibility(["municipalities-fill", "municipalities-line"], "visible");
      setLayerVisibility(["stations-circle", "stations-hit", "stations-selected-halo", "stations-selected"], "visible");
      if (kind === "station_variables") {
        const sub = currentSubstance();
        const paint = variablePaint(layer, sub);
        map.setPaintProperty("stations-circle", "circle-color", paint.color);
        map.setPaintProperty("stations-circle", "circle-stroke-color", paint.stroke);
        map.setPaintProperty("stations-circle", "circle-stroke-width", paint.strokeWidth);
      } else {
        map.setPaintProperty("stations-circle", "circle-color", stationTypeColorExpression(layer));
        map.setPaintProperty("stations-circle", "circle-stroke-color", "#ffffff");
        map.setPaintProperty("stations-circle", "circle-stroke-width", 1.1);
      }
    }
    updateSelectionFilters();
    hideTooltip();
  }

  function clearMuniHover() {
    if (hoverMuniCode && state.mapAvailable && map && mapReady) {
      try { map.setFeatureState({ source: "municipalities", id: hoverMuniCode }, { hover: false }); } catch (err) { /* ignore */ }
    }
    hoverMuniCode = null;
  }

  function nearestStationCode(point, features) {
    let bestCode = null;
    let bestDist = Infinity;
    for (const f of features || []) {
      const props = f && f.properties ? f.properties : {};
      if (props.code === null || props.code === undefined) continue;
      const code = String(props.code);
      const station = stationByCode.get(code);
      const geom = (station && station.geometry) || (f && f.geometry);
      if (!geom || !Array.isArray(geom.coordinates)) continue;
      let proj;
      try {
        proj = map.project([Number(geom.coordinates[0]), Number(geom.coordinates[1])]);
      } catch (err) {
        continue;
      }
      const dx = proj.x - point.x;
      const dy = proj.y - point.y;
      const dist = dx * dx + dy * dy;
      if (dist < bestDist) {
        bestDist = dist;
        bestCode = code;
      }
    }
    return bestCode;
  }

  function attachMapEvents() {
    if (!map) return;
    const canvas = map.getCanvas();
    const finePointer = window.matchMedia(FINE_POINTER_QUERY).matches;

    map.on("mousemove", "municipalities-fill", function (e) {
      if (!isChoroplethLayer(currentLayer())) return;
      const features = e.features || [];
      if (!features.length) return;
      const props = features[0].properties || {};
      if (props.code === null || props.code === undefined) return;
      const code = String(props.code);
      canvas.style.cursor = "pointer";
      if (hoverMuniCode !== code) {
        clearMuniHover();
        hoverMuniCode = code;
        try { map.setFeatureState({ source: "municipalities", id: code }, { hover: true }); } catch (err) { /* ignore */ }
      }
      if (finePointer) showTooltip(e.point, buildMunicipalityTooltip(code));
    });

    map.on("mouseleave", "municipalities-fill", function () {
      clearMuniHover();
      canvas.style.cursor = "";
      hideTooltip();
    });

    map.on("mousemove", "stations-hit", function (e) {
      if (!isStationsLayer(currentLayer())) return;
      const features = e.features || [];
      if (!features.length) return;
      const code = nearestStationCode(e.point, features);
      if (!code) return;
      canvas.style.cursor = "pointer";
      hoverStationCode = code;
      if (finePointer) showTooltip(e.point, buildStationTooltip(code));
    });

    map.on("mouseleave", "stations-hit", function () {
      hoverStationCode = null;
      canvas.style.cursor = "";
      hideTooltip();
    });

    map.on("click", handleMapClick);

    map.on("dragstart", function () {
      state.mapTouched = true;
      hideTooltip();
    });

    map.on("zoomstart", function (e) {
      if (e && e.originalEvent) state.mapTouched = true;
      hideTooltip();
    });

    map.on("moveend", function () {
      if (state.ready) syncHash();
    });
  }

  function handleMapClick(e) {
    if (!state.ready || !map) return;
    const layer = currentLayer();
    if (isChoroplethLayer(layer)) {
      const feats = map.queryRenderedFeatures(e.point, { layers: ["municipalities-fill"] });
      if (feats && feats.length) {
        const props = feats[feats.length - 1].properties || {};
        if (props.code !== null && props.code !== undefined) {
          selectMunicipality(String(props.code), { fit: false });
          return;
        }
      }
      if (state.selectedMunicipality) closeDetail({ restoreFocus: false });
    } else if (isStationsLayer(layer)) {
      const pad = 16;
      const box = [[e.point.x - pad, e.point.y - pad], [e.point.x + pad, e.point.y + pad]];
      const feats = map.queryRenderedFeatures(box, { layers: ["stations-hit"] });
      const code = nearestStationCode(e.point, feats);
      if (code) {
        selectStation(code, { center: false });
        return;
      }
      if (state.selectedStation) closeDetail({ restoreFocus: false });
    }
  }

  /* ------------------------------------------------------------------ */
  /* Tooltip                                                             */
  /* ------------------------------------------------------------------ */

  function tooltipNode(title, lines) {
    const wrap = el("div");
    wrap.append(el("p", { class: "tip-title", text: title }));
    for (const line of lines) {
      if (line) wrap.append(el("p", { class: "tip-line", text: line }));
    }
    return wrap;
  }

  function showTooltip(point, node) {
    if (!dom.mapTooltip || !dom.map) return;
    dom.mapTooltip.replaceChildren(node);
    dom.mapTooltip.hidden = false;
    const width = dom.map.clientWidth || window.innerWidth;
    const x = Math.min(Math.max(point.x, 110), Math.max(110, width - 110));
    dom.mapTooltip.style.left = x + "px";
    dom.mapTooltip.style.top = point.y + "px";
  }

  function hideTooltip() {
    if (dom.mapTooltip) dom.mapTooltip.hidden = true;
  }

  function buildMunicipalityTooltip(code) {
    const feature = muniByCode.get(String(code));
    const props = feature && feature.properties ? feature.properties : {};
    const layer = currentLayer();
    const title = props.name ? String(props.name) : "Comune " + code;
    if (isWasteLayer(layer, state.layer)) {
      const scope = props.waste_scope !== null && props.waste_scope !== undefined ? String(props.waste_scope) : "none";
      if (scope === "direct") {
        const value = formatLayerValue(layer, props.waste_total);
        return tooltipNode(title, [value || (layer && layer.missing_label) || "Dato non disponibile", "Rifiuti urbani · valore diretto"]);
      }
      if (scope === "referral") return tooltipNode(title, [REFERRAL_LABEL]);
      return tooltipNode(title, [NONE_LABEL]);
    }
    const value = formatLayerValue(layer, props[layer && layer.property ? layer.property : "land_pct"]);
    return tooltipNode(title, [value || (layer && layer.missing_label) || "Dato non disponibile", layerPeriod(layer)]);
  }

  function buildStationTooltip(code) {
    const feature = stationByCode.get(String(code));
    const props = feature && feature.properties ? feature.properties : {};
    const layer = currentLayer();
    const title = props.municipality ? String(props.municipality) : "Stazione " + code;
    const codeLine = "Stazione " + (props.code !== null && props.code !== undefined ? String(props.code) : code);
    if (isStationVariablesLayer(layer)) {
      const sub = currentSubstance();
      const info = getStationVariable(feature, sub);
      const finite = numOrNull(info.finite);
      const label = prettySubstanceLabel(sub);
      if (finite !== null) return tooltipNode(title, [codeLine, label + ": " + fmtNum(finite, 0) + " celle con valore numerico"]);
      return tooltipNode(title, [codeLine, label + ": " + ((layer && layer.no_value_label) || "nessun valore numerico") + " (riga di supporto assente)"]);
    }
    const typeLabel = stationTypeLabel(props.station_type);
    return tooltipNode(title, [codeLine, typeLabel ? "Tipo: " + typeLabel : "Stazione di monitoraggio"]);
  }

  /* ------------------------------------------------------------------ */
  /* Fallback static canvas map                                          */
  /* ------------------------------------------------------------------ */

  function initFallbackMap() {
    state.mapAvailable = false;
    mapReady = false;
    dom.map.classList.add("map--fallback");
    dom.map.replaceChildren();
    fallbackCanvas = document.createElement("canvas");
    fallbackCanvas.className = "fallback-canvas";
    fallbackCanvas.setAttribute("role", "img");
    fallbackCanvas.setAttribute("aria-label", "Anteprima statica della mappa dell'Italia: la mappa interattiva richiede WebGL.");
    dom.map.appendChild(fallbackCanvas);
    const note = el("div", { class: "fallback-note", role: "note" });
    note.append(el("strong", { text: "Anteprima statica" }), el("span", { text: " La mappa interattiva richiede WebGL: puoi comunque esplorare livelli, legenda, ricerca e dettagli." }));
    dom.map.appendChild(note);
    fallbackCtx = fallbackCanvas.getContext("2d");
    renderFallbackMap();
  }

  function fallbackLayout() {
    const w = dom.map.clientWidth || window.innerWidth;
    const h = dom.map.clientHeight || window.innerHeight;
    let pad;
    if (isMobile()) {
      pad = { top: 126, bottom: 110, left: 14, right: 14 };
    } else {
      let left = 368;
      const rect = dom.explorerPanel ? dom.explorerPanel.getBoundingClientRect() : null;
      if (rect && rect.width > 0) left = Math.round(rect.right + 22);
      pad = { top: 86, bottom: 70, left: left, right: 40 };
    }
    const minLng = ITALY_BOUNDS[0][0];
    const minLat = ITALY_BOUNDS[0][1];
    const maxLng = ITALY_BOUNDS[1][0];
    const maxLat = ITALY_BOUNDS[1][1];
    const cosLat = Math.cos((((minLat + maxLat) / 2) * Math.PI) / 180);
    const spanX = (maxLng - minLng) * cosLat;
    const spanY = maxLat - minLat;
    const availW = Math.max(80, w - pad.left - pad.right);
    const availH = Math.max(80, h - pad.top - pad.bottom);
    const scale = Math.min(availW / spanX, availH / spanY);
    return {
      w: w, h: h, scale: scale, cosLat: cosLat, minLng: minLng, maxLat: maxLat,
      originX: pad.left + (availW - spanX * scale) / 2,
      originY: pad.top + (availH - spanY * scale) / 2,
    };
  }

  function classColorForValue(value, classes) {
    const n = numOrNull(value);
    if (n === null) return null;
    for (const c of Array.isArray(classes) ? classes : []) {
      if (!c || !c.color) continue;
      const min = c.min === null || c.min === undefined ? null : Number(c.min);
      const max = c.max === null || c.max === undefined ? null : Number(c.max);
      const okMin = min === null || !Number.isFinite(min) || n >= min;
      const okMax = max === null || !Number.isFinite(max) || n <= max;
      if (okMin && okMax) return c.color;
    }
    return null;
  }

  function fallbackMuniColor(props, layer, layerId) {
    const classes = layer && Array.isArray(layer.classes) ? layer.classes : [];
    if (isWasteLayer(layer, layerId)) {
      if (props.waste_scope === "referral") return REFERRAL_COLOR;
      if (props.waste_scope === "direct") return classColorForValue(props.waste_total, classes) || MISSING_COLOR;
      return NONE_COLOR;
    }
    return classColorForValue(props[layer && layer.property ? layer.property : "land_pct"], classes) || MISSING_COLOR;
  }

  function stationTypeColorMap(layer) {
    const out = new Map();
    for (const c of layer && Array.isArray(layer.classes) ? layer.classes : []) {
      if (c && c.value !== null && c.value !== undefined && c.color) out.set(String(c.value), c.color);
    }
    return out;
  }

  function renderFallbackMap() {
    if (!fallbackCanvas || !fallbackCtx) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const layout = fallbackLayout();
    fallbackCanvas.width = Math.round(layout.w * dpr);
    fallbackCanvas.height = Math.round(layout.h * dpr);
    const ctx = fallbackCtx;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, layout.w, layout.h);
    const project = function (lng, lat) {
      return [
        layout.originX + (lng - layout.minLng) * layout.cosLat * layout.scale,
        layout.originY + (layout.maxLat - lat) * layout.scale,
      ];
    };
    const layer = (meta.layers && meta.layers[state.mapLayer]) || {};
    const kind = layer.kind || "municipality_choropleth";
    const trace = function (coords) {
      if (!Array.isArray(coords) || !coords.length) return false;
      const first = coords[0];
      if (Array.isArray(first) && typeof first[0] === "number") {
        for (let i = 0; i < coords.length; i++) {
          const pt = coords[i];
          if (!Array.isArray(pt) || pt.length < 2) continue;
          const xy = project(Number(pt[0]), Number(pt[1]));
          if (i === 0) ctx.moveTo(xy[0], xy[1]);
          else ctx.lineTo(xy[0], xy[1]);
        }
        ctx.closePath();
        return true;
      }
      let any = false;
      for (const sub of coords) {
        if (trace(sub)) any = true;
      }
      return any;
    };

    ctx.lineJoin = "round";
    const isMuni = kind === "municipality_choropleth";
    for (const feature of municipalitiesGeo.features) {
      const geom = feature && feature.geometry;
      if (!geom) continue;
      const coords = geom.type === "Polygon" || geom.type === "MultiPolygon" ? geom.coordinates : null;
      if (!coords) continue;
      const fill = isMuni ? fallbackMuniColor(feature.properties || {}, layer, state.mapLayer) : LAND_NEUTRAL;
      ctx.beginPath();
      trace(coords);
      ctx.fillStyle = fill;
      ctx.fill("evenodd");
      ctx.lineWidth = 0.35;
      ctx.strokeStyle = BORDER_COLOR;
      ctx.stroke();
    }

    if (kind === "station_points" || kind === "station_variables") {
      let colorFor = null;
      if (kind === "station_points") {
        const typeMap = stationTypeColorMap(layer);
        colorFor = function (props) { return typeMap.get(String(props.station_type)) || FALLBACK_STATION_COLOR; };
      } else {
        const sub = currentSubstance();
        const prop = stationPropertyFor(sub);
        const classes = Array.isArray(layer.classes) ? layer.classes : [];
        colorFor = function (props, feature) {
          const info = getStationVariable(feature, sub);
          let finite = numOrNull(info.finite);
          if (finite === null) finite = numOrNull(props[prop]);
          if (finite !== null) return classColorForValue(finite, classes) || MISSING_COLOR;
          return null;
        };
      }
      const radius = isMobile() ? 2.4 : 3;
      for (const feature of stationsGeo.features) {
        const geom = feature && feature.geometry;
        if (!geom || !Array.isArray(geom.coordinates)) continue;
        const xy = project(Number(geom.coordinates[0]), Number(geom.coordinates[1]));
        const color = colorFor(feature.properties || {}, feature);
        ctx.beginPath();
        ctx.arc(xy[0], xy[1], radius, 0, Math.PI * 2);
        if (color) {
          ctx.fillStyle = color;
          ctx.fill();
          ctx.lineWidth = 0.8;
          ctx.strokeStyle = "#ffffff";
          ctx.stroke();
        } else {
          ctx.fillStyle = NO_VALUE_FILL;
          ctx.fill();
          ctx.lineWidth = 1.2;
          ctx.strokeStyle = NO_VALUE_STROKE;
          ctx.stroke();
        }
      }
    }
  }

  /* ------------------------------------------------------------------ */
  /* Layer activation + panel rendering                                  */
  /* ------------------------------------------------------------------ */

  function syncCategoryButtons() {
    const buttons = document.querySelectorAll("[data-category]");
    for (const btn of buttons) {
      const active = btn.dataset.category === state.category;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function syncDesktopPanelAria() {
    if (!dom.explorerPanel) return;
    if (isMobile()) {
      const open = document.body.classList.contains("sheet-open");
      dom.explorerPanel.setAttribute("aria-hidden", open ? "false" : "true");
      dom.explorerPanel.inert = !open;
      if (dom.layersFab) dom.layersFab.setAttribute("aria-expanded", open ? "true" : "false");
    } else {
      dom.explorerPanel.removeAttribute("aria-hidden");
      dom.explorerPanel.inert = false;
    }
  }

  function openExplorerSheet(opts) {
    if (!isMobile()) return;
    const options = opts || {};
    if (state.selectedMunicipality || state.selectedStation || document.body.classList.contains("detail-open")) {
      closeDetail({ restoreFocus: false });
    }
    document.body.classList.add("sheet-open");
    dom.explorerPanel.classList.add("is-open");
    dom.explorerPanel.removeAttribute("aria-hidden");
    dom.explorerPanel.inert = false;
    dom.layersFab.setAttribute("aria-expanded", "true");
    if (options.focus !== false) {
      const activeTab = dom.categoryTabs.querySelector(".cat-pill.is-active");
      if (activeTab) {
        try { activeTab.focus({ preventScroll: true }); } catch (err) { activeTab.focus(); }
      }
    }
  }

  function hideExplorerSheet(opts) {
    if (!isMobile()) return;
    const options = opts || {};
    const wasOpen = document.body.classList.contains("sheet-open");
    document.body.classList.remove("sheet-open");
    dom.explorerPanel.classList.remove("is-open");
    dom.explorerPanel.setAttribute("aria-hidden", "true");
    dom.explorerPanel.inert = true;
    dom.layersFab.setAttribute("aria-expanded", "false");
    if (options.restoreFocus && wasOpen) {
      try { dom.layersFab.focus({ preventScroll: true }); } catch (err) { dom.layersFab.focus(); }
    }
  }

  function closeExplorerSheetFromUi(opts) {
    if (!isMobile() || !document.body.classList.contains("sheet-open")) return;
    const options = opts || {};
    const layer = currentLayer();
    const nonGeo = layer && !isGeographicLayer(layer);
    hideExplorerSheet({ restoreFocus: options.restoreFocus !== false });
    if (nonGeo) {
      let target = state.previousGeoLayer;
      if (!target || !meta.layers[target] || !isGeographicLayer(meta.layers[target])) target = defaultGeoLayer();
      activateLayer(target, { sheet: "none", skipSheetScroll: true });
    }
  }

  function chooseLayerForCategory(cat) {
    if (!cat || !meta || !meta.layers) return null;
    const remembered = state.lastLayers ? state.lastLayers[cat.id] : null;
    if (remembered && meta.layers[remembered] && meta.layers[remembered].category === cat.id) return remembered;
    if (cat.default_layer && meta.layers[cat.default_layer]) return cat.default_layer;
    for (const id of Object.keys(meta.layers)) {
      if (meta.layers[id] && meta.layers[id].category === cat.id) return id;
    }
    return null;
  }

  function onCategoryClick(categoryId, fromPanel) {
    const cat = categoryById(categoryId);
    if (!cat) return;
    const target = chooseLayerForCategory(cat);
    if (!target) return;
    const targetLayer = meta.layers[target];
    const geo = isGeographicLayer(targetLayer);
    if (targetLayer && targetLayer.kind === "terms_index") {
      const current = currentLayer();
      const switchingDomain = !current || current.kind !== "terms_index" || termsDomain(current) !== termsDomain(targetLayer);
      if (switchingDomain) {
        state.termsQuery = "";
        state.termsChip = null;
        state.termsLimit = 40;
        if (dom.termsSearch) dom.termsSearch.value = "";
        if (dom.termsSearchClear) dom.termsSearchClear.hidden = true;
      }
    }
    if (isMobile()) {
      if (fromPanel) {
        activateLayer(target, { sheet: "keep" });
      } else {
        if (geo && document.body.classList.contains("detail-open")) closeDetail({ restoreFocus: false });
        activateLayer(target, { sheet: geo ? "close" : "open" });
      }
    } else {
      activateLayer(target, { sheet: "auto" });
    }
  }

  function activateLayer(layerId, opts) {
    const layer = meta && meta.layers ? meta.layers[layerId] : null;
    if (!layer) return;
    const options = opts || {};
    const previousLayer = currentLayer();
    const previousWasTerms = !!previousLayer && previousLayer.kind === "terms_index";
    const wasTermsClass = dom.explorerPanel.classList.contains("is-terms");
    const cat = (layer.category && categoryById(layer.category)) || categoryById(options.category) || categoryById(state.category) || { id: layer.category || "suolo", label: categoryLabelFallback(layer.category || "suolo") };
    const geo = isGeographicLayer(layer);
    state.category = cat.id;
    state.layer = layerId;

    if (geo) {
      state.mapLayer = layerId;
      state.previousGeoLayer = layerId;
      if (!state.lastLayers) state.lastLayers = {};
      state.lastLayers[cat.id] = layerId;
      if (isStationVariablesLayer(layer)) ensureSubstance();
    } else if (!state.previousGeoLayer || !meta.layers[state.previousGeoLayer] || !isGeographicLayer(meta.layers[state.previousGeoLayer])) {
      state.previousGeoLayer = defaultGeoLayer();
    }

    if (geo) {
      if (isChoroplethLayer(layer) && state.selectedStation) clearSelectionOnly();
      if (isStationsLayer(layer) && state.selectedMunicipality) clearSelectionOnly();
      if (state.selectedMunicipality && !muniByCode.has(String(state.selectedMunicipality))) clearSelectionOnly();
      if (state.selectedStation && !stationByCode.has(String(state.selectedStation))) clearSelectionOnly();
    }

    applyMapLayer(state.mapLayer);
    syncCategoryButtons();
    renderPanel();
    renderLegend();

    const sheetMode = options.sheet || "auto";
    if (isMobile()) {
      if (sheetMode === "open") openExplorerSheet({ focus: !options.fromHash });
      else if (sheetMode === "close") hideExplorerSheet();
      else if (sheetMode === "auto") {
        if (geo) hideExplorerSheet();
        else openExplorerSheet({ focus: !options.fromHash });
      }
    } else {
      syncDesktopPanelAria();
    }

    hideTooltip();
    if (!options.skipHash) syncHash();

    const nowTerms = layer.kind === "terms_index";
    if (nowTerms !== wasTermsClass) {
      if (!options.fromHash && !options.skipFit && state.mapAvailable && mapReady && !state.mapTouched) {
        fitItalia({ duration: 320 });
      }
    }
    void previousWasTerms;
  }

  function renderPanel() {
    const layer = currentLayer();
    if (!layer) return;
    const kind = layer.kind;
    const isTerms = kind === "terms_index";
    const isUnavailable = kind === "unavailable";
    document.body.classList.toggle("terms-mode", isTerms);
    document.body.classList.toggle("unavailable-mode", isUnavailable);
    dom.explorerPanel.classList.toggle("is-terms", isTerms);
    dom.explorerPanel.classList.toggle("is-unavailable", isUnavailable);
    dom.layersView.hidden = isTerms || isUnavailable;
    dom.termsView.hidden = !isTerms;
    dom.unavailableView.hidden = !isUnavailable;
    syncCategoryButtons();
    if (isTerms) renderTermsView(layer);
    else if (isUnavailable) renderUnavailableView(layer);
    else renderLayersView(layer);
    syncPanelCloseButton();
    if (dom.explorerPanel.querySelector(".panel-views")) dom.explorerPanel.querySelector(".panel-views").scrollTop = 0;
  }

  function syncPanelCloseButton() {
    if (!dom.panelClose) return;
    const layer = currentLayer();
    const nonGeo = layer && !isGeographicLayer(layer);
    dom.panelClose.setAttribute("aria-label", nonGeo ? "Chiudi e torna alla mappa" : "Chiudi pannello");
  }

  function renderLayersView(layer) {
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    const catId = cat ? cat.id : state.category;
    dom.layersTitle.textContent = cat ? cat.label : categoryLabelFallback(catId);
    dom.layersSubtitle.textContent = CATEGORY_COPY[catId] || "Scegli un livello per cambiare i colori della mappa.";

    const options = [];
    for (const id of Object.keys(meta.layers)) {
      const l = meta.layers[id];
      if (!l || l.category !== catId || !isGeographicLayer(l)) continue;
      options.push({ id: id, layer: l });
    }
    dom.layerOptions.replaceChildren();
    for (const opt of options) {
      const l = opt.layer;
      const active = opt.id === state.layer;
      const btn = el("button", { type: "button", class: "layer-option" + (active ? " is-active" : ""), "aria-pressed": active ? "true" : "false", dataset: { layer: opt.id } });
      const iconInfo = layerIconInfo(l, opt.id);
      const iconBox = el("span", { class: "layer-option-icon" + (iconInfo.tone ? " layer-option-icon--" + iconInfo.tone : "") });
      iconBox.append(iconEl(iconInfo.name));
      const text = el("span", { class: "layer-option-text" });
      text.append(el("span", { class: "layer-option-title", text: l.label || opt.id }));
      const metaBits = dedupeMetaTokens([layerPeriod(l), l.source_short || l.source || ""]);
      text.append(el("span", { class: "layer-option-meta", text: metaBits.join(" · ") || (l.short_label || "") }));
      const check = el("span", { class: "layer-option-check" });
      check.append(iconEl("check"));
      btn.append(iconBox, text, check);
      btn.addEventListener("click", function () {
        if (opt.id === state.layer) {
          if (isMobile()) hideExplorerSheet();
          return;
        }
        activateLayer(opt.id, { sheet: "close" });
      });
      dom.layerOptions.append(btn);
    }

    const isVars = isStationVariablesLayer(layer);
    dom.substanceBlock.hidden = !isVars;
    if (isVars) {
      const subs = getMapSubstances();
      const activeId = currentSubstance() ? normId(currentSubstance().id) : "";
      dom.substanceChips.replaceChildren();
      for (const s of subs) {
        const active = normId(s.id) === activeId;
        const chip = el("button", { type: "button", class: "chip" + (active ? " is-active" : ""), "aria-pressed": active ? "true" : "false", title: s.name ? String(s.name) : prettySubstanceLabel(s) });
        chip.append(el("span", { text: prettySubstanceLabel(s) }));
        chip.addEventListener("click", function () { setSubstance(s.id, { sheet: "close" }); });
        dom.substanceChips.append(chip);
      }
    }

    const description = layer.description ? String(layer.description) : "";
    let disclaimer = "";
    if (isVars) disclaimer = "Il colore rappresenta " + STATION_COUNT_NOTE + ".";
    else if (layer.kind === "station_points") disclaimer = "I punti mostrano stazioni del registro GRINS, non la copertura del monitoraggio.";
    dom.layerCallout.hidden = !(description || disclaimer);
    dom.layerDescription.textContent = description;
    dom.layerDescription.hidden = !description;
    dom.layerDisclaimer.textContent = disclaimer;
    dom.layerDisclaimer.hidden = !disclaimer;
  }

  function layerIconInfo(layer, layerId) {
    if (!layer) return { name: "map", tone: "" };
    if (layer.kind === "station_points") return { name: "pin", tone: "gold" };
    if (layer.kind === "station_variables") return { name: "bars", tone: "" };
    if (isWasteLayer(layer, layerId)) return { name: "trash", tone: "" };
    return { name: "map", tone: "accent" };
  }

  function renderUnavailableView(layer) {
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    dom.unavailableEyebrow.textContent = cat ? cat.label : "Industrie";
    dom.unavailableTitle.textContent = "Dati non disponibili";
    dom.unavailableSub.textContent = "Per questo tema non è ancora disponibile un livello dati verificato. La mappa resta sul livello precedente e non mostriamo valori inventati.";
    const reqs = getMissingRequirements(layer, state.layer);
    dom.unavailableRequirements.replaceChildren();
    if (reqs.length) {
      for (const req of reqs) dom.unavailableRequirements.append(el("li", { text: req }));
    } else {
      dom.unavailableRequirements.append(el("li", { text: "Requisiti di pubblicazione non ancora soddisfatti." }));
    }
    dom.unavailableExtra.replaceChildren();
    const desc = layer.description ? String(layer.description) : "";
    const caveat = layer.caveat ? String(layer.caveat) : "";
    if (desc) dom.unavailableExtra.append(el("p", { class: "panel-description", text: desc }));
    if (caveat) dom.unavailableExtra.append(el("p", { class: "detail-note", text: caveat }));
    dom.unavailableExtra.hidden = !(desc || caveat);
  }

  /* ------------------------------------------------------------------ */
  /* Legend                                                              */
  /* ------------------------------------------------------------------ */

  function rangeLabel(c) {
    const min = c && c.min !== null && c.min !== undefined ? fmtNum(Number(c.min), 3) : null;
    const max = c && c.max !== null && c.max !== undefined ? fmtNum(Number(c.max), 3) : null;
    if (min !== null && max !== null) return min + "–" + max;
    if (max !== null) return "≤ " + max;
    if (min !== null) return "≥ " + min;
    return "Valore";
  }

  function renderLegend() {
    const layer = currentLayer();
    if (!layer || !isGeographicLayer(layer)) {
      dom.legendCard.hidden = true;
      return;
    }
    dom.legendCard.hidden = false;
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    dom.legendCategory.textContent = cat ? cat.label : "";
    dom.legendPeriod.textContent = layerPeriod(layer);
    dom.legendTitle.textContent = layer.label || "Livello";
    dom.legendSource.textContent = layer.source_short || layer.source || "Fonte non indicata";
    const caveat = layer.caveat ? String(layer.caveat) : "Leggi note e limiti del livello.";
    dom.legendCaveatText.textContent = caveat;
    dom.legendCaveat.title = caveat;

    const items = [];
    const classes = Array.isArray(layer.classes) ? layer.classes : [];
    if (layer.kind === "municipality_choropleth") {
      for (const c of classes) {
        if (!c) continue;
        items.push({ color: c.color || MISSING_COLOR, label: c.label || rangeLabel(c), kind: "box" });
      }
      if (isWasteLayer(layer, state.layer)) {
        items.push({ color: MISSING_COLOR, label: layer.missing_label || "Record diretto senza valore numerico pubblicato", kind: "box" });
        items.push({ color: REFERRAL_COLOR, label: REFERRAL_LABEL, kind: "box" });
        items.push({ color: NONE_COLOR, label: NONE_LABEL, kind: "box" });
      } else {
        items.push({ color: MISSING_COLOR, label: layer.missing_label || "Dato non disponibile", kind: "box" });
      }
      dom.legendNote.hidden = true;
      dom.legendNote.textContent = "";
    } else if (layer.kind === "station_points") {
      for (const c of classes) {
        if (!c) continue;
        items.push({ color: c.color || FALLBACK_STATION_COLOR, label: c.label || humanizeToken(c.value), kind: "dot" });
      }
      items.push({ color: FALLBACK_STATION_COLOR, label: "Tipo non indicato", kind: "dot" });
      dom.legendNote.textContent = "Stazioni del registro GRINS: i punti non indicano copertura del monitoraggio.";
      dom.legendNote.hidden = false;
    } else if (layer.kind === "station_variables") {
      const sorted = classes.slice().sort(function (a, b) {
        const am = a && a.min !== null && a.min !== undefined ? Number(a.min) : -Infinity;
        const bm = b && b.min !== null && b.min !== undefined ? Number(b.min) : -Infinity;
        return am - bm;
      });
      for (const c of sorted) {
        if (!c) continue;
        items.push({ color: c.color || MISSING_COLOR, label: c.label || rangeLabel(c), kind: "dot" });
      }
      items.push({ color: NO_VALUE_FILL, label: layer.no_value_label || "Nessun valore numerico", kind: "dot hollow" });
      dom.legendNote.textContent = "Colore: " + STATION_COUNT_NOTE + ".";
      dom.legendNote.hidden = false;
    }

    dom.legendItems.replaceChildren();
    for (const item of items) {
      const row = el("div", { class: "legend-item", role: "listitem" });
      let cls = "legend-swatch";
      if (item.kind.indexOf("dot") !== -1) cls += " legend-swatch--dot";
      if (item.kind.indexOf("hollow") !== -1) cls += " legend-swatch--hollow";
      const swatch = el("span", { class: cls, "aria-hidden": "true" });
      swatch.style.background = item.color;
      row.append(swatch, el("span", { class: "legend-label", text: item.label }));
      dom.legendItems.append(row);
    }
  }

  function setLegendCollapsed(collapsed) {
    legendCollapsed = !!collapsed;
    dom.legendCard.classList.toggle("is-collapsed", legendCollapsed);
    dom.legendBody.hidden = legendCollapsed;
    dom.legendToggle.setAttribute("aria-expanded", legendCollapsed ? "false" : "true");
    dom.legendToggle.setAttribute("aria-label", legendCollapsed ? "Espandi legenda" : "Comprimi legenda");
  }

  /* ------------------------------------------------------------------ */
  /* Terms explorer                                                      */
  /* ------------------------------------------------------------------ */

  function canonicalDomain(value) {
    const d = String(value || "").toLowerCase().trim();
    if (!d) return "";
    if (d.indexOf("water") === 0 || d.indexOf("acqua") === 0) return "water";
    if (d.indexOf("food") === 0 || d.indexOf("cibo") === 0 || d.indexOf("aliment") === 0) return "food";
    if (d.indexOf("air") === 0 || d.indexOf("aria") === 0) return "air";
    return d;
  }

  function termsDomain(layer) {
    return canonicalDomain(layer && layer.terms_domain);
  }

  function termMatchesDomain(term, domain) {
    if (!domain) return true;
    const d = canonicalDomain(term && term.domain);
    const dom = canonicalDomain(domain);
    if (!d || !dom) return false;
    return d === dom || d.indexOf(dom) === 0 || (d.length > 2 && dom.indexOf(d) === 0);
  }

  function domainLabel(domain) {
    const d = canonicalDomain(domain);
    if (Object.prototype.hasOwnProperty.call(DOMAIN_LABELS, d)) return DOMAIN_LABELS[d];
    return d ? capitalise(d) : "Fonte";
  }

  function roleLabel(role) {
    if (!role) return "—";
    const key = String(role);
    if (Object.prototype.hasOwnProperty.call(ROLE_LABELS, key)) return ROLE_LABELS[key];
    return humanizeToken(key);
  }

  function casLabel(status) {
    if (!status) return "—";
    const raw = String(status);
    const key = raw.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(TOKEN_LABELS, key)) return humanizeToken(key);
    return raw.replace(/_/g, " ");
  }

  function getMissingRequirements(layer, layerId) {
    let reqs = [];
    if (layer && Array.isArray(layer.missing_requirements)) reqs = layer.missing_requirements;
    else if (layer && layer.missing_requirements && typeof layer.missing_requirements === "object") reqs = Object.values(layer.missing_requirements);
    if (!reqs.length && layerId && meta && meta.missing_requirements && typeof meta.missing_requirements === "object") {
      const top = meta.missing_requirements[layerId] ||
        meta.missing_requirements[(layer && layer.category) || ""] ||
        meta.missing_requirements[(layer && layer.terms_domain) || ""];
      if (Array.isArray(top)) reqs = top;
      else if (typeof top === "string") reqs = [top];
      else if (top && typeof top === "object") reqs = Object.values(top);
    }
    return textItems(reqs);
  }

  function renderTermsView(layer) {
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    const catId = cat ? cat.id : state.category;
    const catLabel = cat ? cat.label : categoryLabelFallback(catId);
    dom.termsEyebrow.textContent = "Indice termini · " + catLabel;
    dom.termsTitle.textContent = "Indice " + catLabel;
    dom.termsSubtitle.textContent = CATEGORY_COPY[catId] || "Termini e parametri così come riportati dalle fonti selezionate.";
    const reqs = getMissingRequirements(layer, state.layer);
    dom.termsMissingList.replaceChildren();
    if (reqs.length) {
      for (const req of reqs) dom.termsMissingList.append(el("li", { text: req }));
    } else {
      dom.termsMissingList.append(el("li", { text: "Requisiti di pubblicazione non ancora soddisfatti." }));
    }

    if (dom.termsSearch.value !== state.termsQuery) dom.termsSearch.value = state.termsQuery;
    dom.termsSearchClear.hidden = !state.termsQuery;

    // Domain-aware curated chips: only show chips that actually match terms
    // of the active domain, so Cibo never offers guaranteed-empty water chips.
    const domain = termsDomain(layer);
    const chemicalChips = CURATED_CHIPS.filter(function (c) { return c.kind === "chemical"; });
    const domainChips = chemicalChips.filter(function (c) { return chipMatchCountInDomain(c, domain) > 0; });
    if (state.termsChip && !domainChips.some(function (c) { return c.id === state.termsChip; })) {
      state.termsChip = null;
      state.termsLimit = 40;
    }
    dom.termsChips.replaceChildren();
    for (const chip of domainChips) {
      const active = state.termsChip === chip.id;
      const btn = el("button", { type: "button", class: "chip" + (active ? " is-active" : ""), "aria-pressed": active ? "true" : "false", dataset: { chip: chip.id } });
      btn.append(el("span", { text: chip.label }));
      btn.addEventListener("click", function () { onTermsChipClick(chip.id); });
      dom.termsChips.append(btn);
    }
    dom.termsChipsHint.replaceChildren();
    const hiddenChips = chemicalChips.filter(function (c) { return domainChips.indexOf(c) === -1; });
    if (hiddenChips.length) {
      let hintText;
      if (catId === "cibo") {
        const available = domainChips.map(function (c) { return c.label; }).join(", ");
        hintText = available
          ? "Nell'indice Cibo: " + available + ". Metalli e PFAS delle acque si esplorano nella sezione Acqua."
          : "Nessun filtro curato corrisponde all'indice Cibo: usa la ricerca testuale. Metalli e PFAS delle acque si esplorano nella sezione Acqua.";
      } else {
        hintText = "Mostriamo solo i filtri con termini corrispondenti in questo indice.";
      }
      dom.termsChipsHint.append(el("span", { text: hintText }));
      if (catId === "cibo") {
        const go = el("button", { type: "button", class: "text-btn" });
        go.append(el("span", { text: "Apri Acqua" }));
        go.addEventListener("click", function () { openTerms("acqua", {}); });
        dom.termsChipsHint.append(go);
      }
      dom.termsChipsHint.hidden = false;
    } else {
      dom.termsChipsHint.hidden = true;
    }
    dom.termsAirChips.replaceChildren();
    for (const chip of CURATED_CHIPS) {
      if (chip.kind !== "air") continue;
      const active = state.termsChip === chip.id;
      const btn = el("button", { type: "button", class: "chip chip--air" + (active ? " is-active" : ""), "aria-pressed": active ? "true" : "false", dataset: { chip: chip.id } });
      btn.append(el("span", { text: chip.label }), iconEl("arrowUpRight"));
      btn.addEventListener("click", function () { onTermsChipClick(chip.id); });
      dom.termsAirChips.append(btn);
    }
    renderTermsResults();
  }

  function syncTermsChipButtons() {
    if (!dom.termsChips || !dom.termsAirChips) return;
    const buttons = dom.termsChips.querySelectorAll("[data-chip]");
    for (const btn of buttons) {
      const active = btn.dataset.chip === state.termsChip;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
    const airButtons = dom.termsAirChips.querySelectorAll("[data-chip]");
    for (const btn of airButtons) {
      const active = btn.dataset.chip === state.termsChip;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function onTermsChipClick(chipId) {
    state.termsChip = state.termsChip === chipId ? null : chipId;
    state.termsLimit = 40;
    syncTermsChipButtons();
    renderTermsResults();
    syncHash();
  }

  function resetTermsFilters() {
    state.termsQuery = "";
    state.termsChip = null;
    state.termsLimit = 40;
    dom.termsSearch.value = "";
    dom.termsSearchClear.hidden = true;
    syncTermsChipButtons();
    renderTermsResults();
    syncHash();
  }

  function filteredTermEntries(layer) {
    const domain = termsDomain(layer);
    const q = state.termsQuery.trim();
    const qt = normText(q).split(/\s+/).filter(Boolean);
    const qc = compactText(q);
    const chip = state.termsChip ? CURATED_CHIPS.find(function (c) { return c.id === state.termsChip; }) : null;
    const out = [];
    for (const entry of termEntries) {
      if (!termMatchesDomain(entry.term, domain)) continue;
      if (chip && !chipMatchesEntry(chip, entry)) continue;
      if (qt.length) {
        const okTokens = qt.every(function (tok) { return entry.haystack.indexOf(tok) !== -1; });
        const okCompact = qc.length >= 3 && entry.compactHaystack.indexOf(qc) !== -1;
        if (!okTokens && !okCompact) continue;
      }
      out.push(entry);
    }
    if (qt.length) {
      const qnorm = normText(q);
      const qcomp = compactText(q);
      const score = function (e) {
        if (e.rawNorm === qnorm || (qcomp.length >= 3 && e.rawCompact === qcomp)) return 0;
        if (e.rawNorm.indexOf(qnorm) === 0 || (qcomp.length >= 3 && e.rawCompact.indexOf(qcomp) === 0)) return 1;
        return 2;
      };
      out.sort(function (a, b) {
        const d = score(a) - score(b);
        if (d !== 0) return d;
        return String(a.term.raw_token || "").localeCompare(String(b.term.raw_token || ""), "it");
      });
    } else {
      out.sort(function (a, b) {
        const d = String(a.term.raw_token || "").localeCompare(String(b.term.raw_token || ""), "it");
        return d !== 0 ? d : String(a.term.term_id || "").localeCompare(String(b.term.term_id || ""));
      });
    }
    return out;
  }

  function addMetaRow(dl, label, value) {
    if (value === null || value === undefined || value === "") return;
    dl.append(el("dt", { text: label }), el("dd", { text: String(value) }));
  }

  function buildTermCard(entry) {
    const t = entry.term || {};
    const card = el("article", { class: "term-card" });
    const top = el("div", { class: "term-top" });
    const rawToken = t.raw_token !== null && t.raw_token !== undefined && String(t.raw_token) !== "" ? String(t.raw_token) : "Termine senza etichetta";
    top.append(el("code", { class: "term-token", text: rawToken }));
    if (t.domain) top.append(el("span", { class: "term-badge", text: domainLabel(t.domain) }));
    card.append(top);

    const dl = el("dl", { class: "term-meta" });
    addMetaRow(dl, "Contratto fonte", t.source_contract);
    let matrixText = "";
    if (t.matrix) matrixText = String(t.matrix);
    if (t.raw_matrix_label && normText(t.raw_matrix_label) !== normText(t.matrix)) {
      matrixText = matrixText ? matrixText + " · " + String(t.raw_matrix_label) : String(t.raw_matrix_label);
    }
    addMetaRow(dl, "Matrice", matrixText);
    addMetaRow(dl, "Ruolo", roleLabel(t.role));
    addMetaRow(dl, "Sintassi CAS", casLabel(t.cas_syntax_status));
    const vocabBits = [];
    if (t.documented_vocabulary_notation) vocabBits.push(String(t.documented_vocabulary_notation));
    if (t.documented_vocabulary_label) vocabBits.push(String(t.documented_vocabulary_label));
    addMetaRow(dl, "Vocabolario fonte", vocabBits.join(" — "));
    card.append(dl);

    const provBits = [];
    if (t.dataset_id) provBits.push(String(t.dataset_id));
    if (t.publisher) provBits.push(String(t.publisher));
    if (t.release) provBits.push(String(t.release));
    if (provBits.length) card.append(el("p", { class: "term-prov", text: provBits.join(" · ") }));

    card.append(el("p", { class: "term-note", text: TERM_DISCLAIMER + "." }));

    const extraRows = [
      ["ID termine", t.term_id],
      ["Dataset", t.dataset_id],
      ["Editore", t.publisher],
      ["Programma", t.programme],
      ["Rilascio", t.release],
      ["Etichetta matrice", t.raw_matrix_label],
      ["Qualificatore", t.raw_qualifier_label],
      ["Contesto", t.raw_context_label],
      ["Stato mappatura", t.mapping_status],
      ["Comparabilità misurazioni", t.measurement_comparability],
      ["Relazione approvata", t.approved_relationship],
      ["Licenza", t.license],
      ["Vocabolario URI", t.documented_vocabulary_uri],
    ].filter(function (row) { return row[1] !== null && row[1] !== undefined && row[1] !== ""; });
    if (extraRows.length) {
      const det = el("details", { class: "term-extra" });
      det.append(el("summary", { text: "Altri campi della fonte" }));
      const dl2 = el("dl", { class: "term-meta" });
      for (const row of extraRows) addMetaRow(dl2, row[0], formatMetaValue(row[1]));
      det.append(dl2);
      card.append(det);
    }
    return card;
  }

  function renderTermsResults() {
    const layer = currentLayer();
    if (!layer || layer.kind !== "terms_index") return;
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    const catLabel = cat ? cat.label : "";
    const domain = termsDomain(layer);
    let domainTotal = 0;
    for (const entry of termEntries) {
      if (termMatchesDomain(entry.term, domain)) domainTotal++;
    }
    const filtered = filteredTermEntries(layer);
    const hasFilter = !!(state.termsQuery.trim() || state.termsChip);
    if (hasFilter) {
      dom.termsCount.textContent = fmtNum(filtered.length, 0) + " di " + fmtNum(domainTotal, 0) + " termini";
    } else {
      dom.termsCount.textContent = fmtNum(domainTotal, 0) + (domainTotal === 1 ? " termine" : " termini") + " nell'indice " + catLabel;
    }
    dom.termsReset.hidden = !hasFilter;

    dom.termsResults.replaceChildren();
    const activeChip = state.termsChip ? CURATED_CHIPS.find(function (c) { return c.id === state.termsChip; }) : null;
    if (activeChip && activeChip.kind === "air") {
      const sub = findMapSubstanceForChip(activeChip);
      const label = sub ? prettySubstanceLabel(sub) : activeChip.label;
      const callout = el("div", { class: "air-callout" });
      const title = el("p", { class: "air-callout-title" });
      title.append(iconEl("pin"), el("span", { text: label + " sulla mappa" }));
      callout.append(title);
      callout.append(el("p", { class: "air-callout-text", text: "Per " + label + " i dati geografici disponibili sono le stazioni GRINS: " + STATION_COUNT_NOTE + ". Nell'indice " + catLabel + " non ci sono dati geografici verificati." }));
      const btn = el("button", { type: "button", class: "btn btn-primary btn-small air-callout-btn" });
      btn.append(iconEl("arrow"), el("span", { text: "Apri Aria · " + label }));
      btn.addEventListener("click", function () {
        if (sub) showSubstanceOnMap(sub.id);
        else toast("Sostanza non disponibile sulla mappa");
      });
      callout.append(btn);
      dom.termsResults.append(callout);
    }

    if (!filtered.length) {
      const empty = el("div", { class: "terms-empty" });
      if (activeChip && activeChip.kind === "air") {
        const sub = findMapSubstanceForChip(activeChip);
        empty.append(el("span", { text: "Nessun termine per " + (sub ? prettySubstanceLabel(sub) : activeChip.label) + " nell'indice " + catLabel + ": usa il pulsante qui sopra per vedere i dati sulla mappa." }));
      } else if (state.termsQuery.trim()) {
        empty.append("Nessun termine corrisponde a ");
        empty.append(el("strong", { text: "«" + state.termsQuery.trim() + "»" }));
        empty.append(". Prova con un altro nome, un codice o azzera i filtri.");
      } else {
        empty.append(el("span", { text: "Nessun termine nell'indice " + catLabel + " per questo filtro." }));
      }
      dom.termsResults.append(empty);
      dom.termsMore.hidden = true;
      return;
    }

    const shown = filtered.slice(0, state.termsLimit);
    for (const entry of shown) dom.termsResults.append(buildTermCard(entry));
    const remaining = filtered.length - shown.length;
    dom.termsMore.hidden = remaining <= 0;
    if (remaining > 0) {
      dom.termsMore.textContent = "Mostra altri " + fmtNum(Math.min(40, remaining), 0) + " termini (" + fmtNum(remaining, 0) + " rimanenti)";
    }
  }

  function openTerms(categoryId, opts) {
    const cat = categoryById(categoryId);
    if (!cat) return;
    let layerId = cat.default_layer && meta.layers[cat.default_layer] ? cat.default_layer : null;
    if (!layerId) {
      for (const id of Object.keys(meta.layers)) {
        if (meta.layers[id] && meta.layers[id].category === categoryId && meta.layers[id].kind === "terms_index") { layerId = id; break; }
      }
    }
    if (!layerId) return;
    const options = opts || {};
    state.termsQuery = typeof options.query === "string" ? options.query : "";
    state.termsChip = options.chip || null;
    state.termsLimit = 40;
    dom.termsSearch.value = state.termsQuery;
    dom.termsSearchClear.hidden = !state.termsQuery;
    activateLayer(layerId, { sheet: "open" });
  }

  function chooseTermsCategoryForItem(item) {
    const chip = item.chip || (item.substance ? chipForSubstance(item.substance) : null);
    if (chip) {
      let acqua = 0;
      let cibo = 0;
      for (const entry of termEntries) {
        if (!chipMatchesEntry(chip, entry)) continue;
        const d = canonicalDomain(entry.term.domain);
        if (d === "water") acqua++;
        else if (d === "food") cibo++;
      }
      return cibo > acqua ? "cibo" : "acqua";
    }
    if (currentLayer() && currentLayer().kind === "terms_index") return state.category;
    const q = item.substance ? (item.substance.name || item.substance.terms_notation || item.label) : item.label;
    const qn = normText(q);
    let acqua = 0;
    let cibo = 0;
    if (qn) {
      for (const entry of termEntries) {
        if (entry.rawNorm.indexOf(qn) === -1 && entry.haystack.indexOf(qn) === -1) continue;
        const d = canonicalDomain(entry.term.domain);
        if (d === "water") acqua++;
        else if (d === "food") cibo++;
      }
    }
    return cibo > acqua ? "cibo" : "acqua";
  }

  function openSubstanceInTerms(item) {
    const chip = item.chip || (item.substance ? chipForSubstance(item.substance) : null);
    const catId = chooseTermsCategoryForItem(item);
    if (chip) {
      openTerms(catId, { chip: chip.id });
    } else {
      const q = (item.substance && (item.substance.terms_notation || item.substance.name || item.substance.label)) || item.label || "";
      openTerms(catId, { query: String(q) });
    }
  }

  function openTermEntry(entry) {
    const t = entry.term || {};
    const d = canonicalDomain(t.domain);
    const raw = t.raw_token !== null && t.raw_token !== undefined ? String(t.raw_token) : "";
    if (d === "water") {
      openTerms("acqua", { query: raw });
    } else if (d === "food") {
      openTerms("cibo", { query: raw });
    } else if (d === "air") {
      const sub = findMapSubstanceByText(raw);
      if (sub) showSubstanceOnMap(sub.id);
      else activateLayer("aria-stazioni", { sheet: "close" });
    } else {
      const layer = currentLayer();
      openTerms(layer && layer.kind === "terms_index" ? state.category : "acqua", { query: raw });
    }
  }

  /* ------------------------------------------------------------------ */
  /* Substance selection                                                 */
  /* ------------------------------------------------------------------ */

  function setSubstance(substanceId, opts) {
    const options = opts || {};
    const list = getMapSubstances();
    const found = list.find(function (s) { return normId(s.id) === normId(substanceId); }) ||
      list.find(function (s) { return normId(stationPropertyFor(s)) === normId(substanceId); });
    if (!found) return;
    const changed = normId(state.substance) !== normId(found.id);
    const hadChipFocus = !!(dom.substanceChips && dom.substanceChips.contains(document.activeElement));
    state.substance = found.id;
    const layer = currentLayer();
    if (!layer || layer.kind !== "station_variables") {
      activateLayer("aria-variabili", { sheet: options.sheet || "close" });
      return;
    }
    if (changed) {
      applyMapLayer(state.mapLayer);
      renderPanel();
      renderLegend();
      if (state.selectedStation) renderDetail();
      hideTooltip();
      if (hadChipFocus) {
        const chip = dom.substanceChips ? dom.substanceChips.querySelector(".chip.is-active") : null;
        if (chip) {
          try { chip.focus({ preventScroll: true }); } catch (err) { /* ignore */ }
        }
      }
      if (!options.skipHash) syncHash();
    }
  }

  function showSubstanceOnMap(substanceId) {
    const list = getMapSubstances();
    const found = list.find(function (s) { return normId(s.id) === normId(substanceId); }) ||
      list.find(function (s) { return normId(stationPropertyFor(s)) === normId(substanceId); }) ||
      list.find(function (s) { return compactText(s.label || "") === compactText(substanceId); });
    if (!found) {
      toast("Sostanza non disponibile sulla mappa");
      return;
    }
    state.substance = found.id;
    activateLayer("aria-variabili", { sheet: "close" });
  }

  /* ------------------------------------------------------------------ */
  /* Search                                                              */
  /* ------------------------------------------------------------------ */

  function openSearchMobile() {
    dom.searchWrap.classList.add("is-expanded");
    document.body.classList.add("search-open");
    dom.searchToggle.setAttribute("aria-expanded", "true");
    dom.searchInput.focus();
  }

  function closeSearchResults() {
    if (!dom.searchResults) return;
    dom.searchResults.hidden = true;
    dom.searchResults.replaceChildren();
    searchState.results = [];
    searchState.activeIndex = -1;
    searchState.open = false;
    dom.searchInput.setAttribute("aria-expanded", "false");
    dom.searchInput.removeAttribute("aria-activedescendant");
  }

  function closeSearch(opts) {
    const options = opts || {};
    closeSearchResults();
    if (options.clear) dom.searchInput.value = "";
    if (dom.searchWrap.classList.contains("is-expanded")) {
      dom.searchWrap.classList.remove("is-expanded");
      document.body.classList.remove("search-open");
      dom.searchToggle.setAttribute("aria-expanded", "false");
    }
  }

  function performSearch(rawQuery) {
    const q = String(rawQuery || "").trim();
    if (!q) {
      closeSearchResults();
      return;
    }
    const qn = normText(q);
    const qc = compactText(q);
    const items = [];

    const scoredMuni = [];
    for (const m of muniSearchIndex) {
      let sc = -1;
      if (m.norm.indexOf(qn) === 0) sc = 0;
      else if (m.code.indexOf(q.replace(/\s+/g, "")) === 0) sc = 0;
      else if (m.norm.indexOf(qn) !== -1) sc = 1;
      else if (qc.length >= 4 && compactText(m.norm).indexOf(qc) !== -1) sc = 2;
      if (sc >= 0) scoredMuni.push({ sc: sc, m: m });
    }
    scoredMuni.sort(function (a, b) {
      return a.sc - b.sc || a.m.norm.localeCompare(b.m.norm, "it") || a.m.code.localeCompare(b.m.code);
    });
    for (const hit of scoredMuni.slice(0, 6)) {
      const m = hit.m;
      items.push({
        type: "municipality",
        key: "m-" + m.code,
        title: m.name,
        sub: "Comune · Codice ISTAT " + m.code,
        badge: "pin",
        action: function () { selectMunicipality(m.code, { fit: true }); },
      });
    }

    const subMatches = [];
    for (const item of searchSubstances) {
      const hay = [normText(item.label), normText(item.name), normId(item.id)].filter(Boolean);
      let sc = -1;
      for (const h of hay) {
        const hc = compactText(h);
        if (h === qn || (qc.length >= 3 && hc === qc)) { sc = 0; break; }
        if (h.indexOf(qn) === 0 || (qc.length >= 3 && hc.indexOf(qc) === 0)) { if (sc < 0 || sc > 1) sc = 1; }
        else if (h.indexOf(qn) !== -1 || (qc.length >= 3 && hc.indexOf(qc) !== -1)) { if (sc < 0) sc = 2; }
      }
      if (sc >= 0) subMatches.push({ sc: sc, item: item });
    }
    subMatches.sort(function (a, b) {
      return a.sc - b.sc || normText(a.item.label).localeCompare(normText(b.item.label), "it");
    });
    for (const hit of subMatches.slice(0, 4)) {
      const item = hit.item;
      let action;
      let sub;
      if (item.mapCapable) {
        const subId = item.substance && isMapSubstance(item.substance) ? item.substance.id : (item.chip && item.chip.kind === "air" ? (findMapSubstanceForChip(item.chip) || { id: item.chip.airId || item.id }).id : item.id);
        action = function () { showSubstanceOnMap(subId); };
        sub = "Sostanza · apri Aria sulle stazioni";
      } else {
        action = function () { openSubstanceInTerms(item); };
        sub = "Sostanza · apri l'indice termini";
      }
      items.push({
        type: "substance",
        key: "s-" + item.key,
        title: item.label,
        sub: sub,
        badge: item.mapCapable ? "bars" : "layers",
        action: action,
      });
    }

    const termMatches = [];
    if (qc.length >= 2) {
      for (const entry of termEntries) {
        let sc = -1;
        if (entry.rawNorm === qn || entry.rawCompact === qc) sc = 0;
        else if (entry.rawNorm.indexOf(qn) === 0 || (qc.length >= 3 && entry.rawCompact.indexOf(qc) === 0)) sc = 1;
        else if (entry.rawNorm.indexOf(qn) !== -1 || entry.haystack.indexOf(qn) !== -1 || (qc.length >= 3 && entry.compactHaystack.indexOf(qc) !== -1)) sc = 2;
        if (sc >= 0) termMatches.push({ sc: sc, entry: entry });
      }
    }
    termMatches.sort(function (a, b) {
      return a.sc - b.sc || String(a.entry.term.raw_token || "").localeCompare(String(b.entry.term.raw_token || ""), "it");
    });
    const seenTerms = new Set();
    for (const hit of termMatches) {
      const t = hit.entry.term;
      const dedupe = hit.entry.rawNorm + "|" + String(t.domain || "").toLowerCase();
      if (seenTerms.has(dedupe)) continue;
      seenTerms.add(dedupe);
      items.push({
        type: "term",
        key: "t-" + String(t.term_id || seenTerms.size),
        title: String(t.raw_token || "Termine"),
        sub: "Termine indice " + domainLabel(t.domain) + (t.source_contract ? " · " + String(t.source_contract) : ""),
        badge: "search",
        action: (function (entry) { return function () { openTermEntry(entry); }; })(hit.entry),
      });
      if (seenTerms.size >= 5) break;
    }

    searchState.results = items;
    renderSearchResults();
  }

  function renderSearchResults() {
    const box = dom.searchResults;
    box.replaceChildren();
    const results = searchState.results;
    if (!results.length) {
      const q = dom.searchInput.value.trim();
      if (!q) {
        closeSearchResults();
        return;
      }
      const empty = el("div", { class: "search-empty" });
      empty.append("Nessun risultato per ");
      empty.append(el("strong", { text: "«" + q + "»" }));
      empty.append(". Prova con il nome di un comune, una sostanza o un codice.");
      box.append(empty);
      box.hidden = false;
      searchState.open = true;
      searchState.activeIndex = -1;
      dom.searchInput.setAttribute("aria-expanded", "true");
      dom.searchInput.removeAttribute("aria-activedescendant");
      return;
    }
    results.forEach(function (r, i) {
      const opt = el("button", {
        type: "button",
        class: "search-option search-option--" + r.type,
        role: "option",
        id: "search-opt-" + i,
        "aria-selected": "false",
        tabindex: "-1",
      });
      const badge = el("span", { class: "search-option-badge" });
      badge.append(iconEl(r.badge || "search"));
      const text = el("span", { class: "search-option-text" });
      text.append(el("span", { class: "search-option-title", text: r.title }), el("span", { class: "search-option-sub", text: r.sub }));
      const go = el("span", { class: "search-option-go" });
      go.append(iconEl(r.type === "municipality" ? "arrow" : "arrowUpRight"));
      opt.append(badge, text, go);
      opt.addEventListener("click", function () { chooseSearchResult(i); });
      box.append(opt);
    });
    box.hidden = false;
    searchState.open = true;
    searchState.activeIndex = -1;
    dom.searchInput.setAttribute("aria-expanded", "true");
    dom.searchInput.removeAttribute("aria-activedescendant");
  }

  function setSearchActive(index) {
    const options = dom.searchResults.querySelectorAll(".search-option");
    if (!options.length) return;
    let next = index;
    if (next < 0) next = options.length - 1;
    if (next >= options.length) next = 0;
    searchState.activeIndex = next;
    options.forEach(function (opt, i) {
      const active = i === next;
      opt.classList.toggle("is-active", active);
      opt.setAttribute("aria-selected", active ? "true" : "false");
      if (active) opt.scrollIntoView({ block: "nearest" });
    });
    dom.searchInput.setAttribute("aria-activedescendant", "search-opt-" + next);
  }

  function handleSearchKey(e) {
    if (e.key === "Escape") {
      if (searchState.open) {
        e.preventDefault();
        e.stopPropagation();
        closeSearchResults();
      } else if (dom.searchWrap.classList.contains("is-expanded")) {
        e.preventDefault();
        e.stopPropagation();
        closeSearch();
        dom.searchToggle.focus();
      }
      return;
    }
    if (!searchState.open || !searchState.results.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setSearchActive(searchState.activeIndex + 1);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSearchActive(searchState.activeIndex <= 0 ? searchState.results.length - 1 : searchState.activeIndex - 1);
    } else if (e.key === "Enter") {
      e.preventDefault();
      chooseSearchResult(searchState.activeIndex >= 0 ? searchState.activeIndex : 0);
    }
  }

  function chooseSearchResult(index) {
    const r = searchState.results[index];
    if (!r) return;
    closeSearch({ clear: true });
    r.action();
  }

  /* ------------------------------------------------------------------ */
  /* Selection + detail panel                                            */
  /* ------------------------------------------------------------------ */

  function clearSelectionOnly() {
    state.selectedMunicipality = null;
    state.selectedStation = null;
    if (dom.detailPanel && dom.detailPanel.classList.contains("is-open")) {
      dom.detailPanel.classList.remove("is-open");
      dom.detailPanel.setAttribute("aria-hidden", "true");
      dom.detailPanel.inert = true;
      dom.detailBody.replaceChildren();
      document.body.classList.remove("detail-open");
    }
    updateSelectionFilters();
  }

  function selectMunicipality(code, opts) {
    const options = opts || {};
    const feature = muniByCode.get(String(code));
    if (!feature) return;
    if (!isChoroplethLayer(currentLayer())) {
      const target = meta.layers[state.previousGeoLayer] && isChoroplethLayer(meta.layers[state.previousGeoLayer]) ? state.previousGeoLayer : defaultGeoLayer();
      activateLayer(target, { sheet: "close", skipHash: true });
    }
    if (!lastFocusBeforeDetail || !document.contains(lastFocusBeforeDetail)) {
      lastFocusBeforeDetail = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    }
    state.selectedMunicipality = String(code);
    state.selectedStation = null;
    renderDetail();
    openDetailPanel();
    updateSelectionFilters();
    if (options.fit) fitMunicipality(feature, { instant: !!options.instant });
    if (!options.skipHash) syncHash();
  }

  function selectStation(code, opts) {
    const options = opts || {};
    const feature = stationByCode.get(String(code));
    if (!feature) return;
    if (!isStationsLayer(currentLayer())) {
      const target = meta.layers[state.previousGeoLayer] && isStationsLayer(meta.layers[state.previousGeoLayer]) ? state.previousGeoLayer : "aria-stazioni";
      activateLayer(meta.layers[target] ? target : defaultGeoLayer(), { sheet: "close", skipHash: true });
    }
    if (!lastFocusBeforeDetail || !document.contains(lastFocusBeforeDetail)) {
      lastFocusBeforeDetail = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    }
    state.selectedMunicipality = null;
    state.selectedStation = String(code);
    renderDetail();
    openDetailPanel();
    updateSelectionFilters();
    if (options.center) centerStation(feature, { instant: !!options.instant });
    if (!options.skipHash) syncHash();
  }

  function openDetailPanel() {
    if (isMobile() && document.body.classList.contains("sheet-open")) hideExplorerSheet();
    dom.detailPanel.classList.add("is-open");
    dom.detailPanel.removeAttribute("aria-hidden");
    dom.detailPanel.inert = false;
    document.body.classList.add("detail-open");
    dom.detailBody.scrollTop = 0;
    if (dom.detailTitle) {
      try { dom.detailTitle.focus({ preventScroll: true }); } catch (err) { dom.detailTitle.focus(); }
    }
  }

  function closeDetail(opts) {
    const options = opts || {};
    state.selectedMunicipality = null;
    state.selectedStation = null;
    if (dom.detailPanel) {
      dom.detailPanel.classList.remove("is-open");
      dom.detailPanel.setAttribute("aria-hidden", "true");
      dom.detailPanel.inert = true;
    }
    if (dom.detailBody) dom.detailBody.replaceChildren();
    document.body.classList.remove("detail-open");
    updateSelectionFilters();
    hideTooltip();
    if (options.skipHash !== true) syncHash();
    if (options.restoreFocus && lastFocusBeforeDetail && document.contains(lastFocusBeforeDetail)) {
      try { lastFocusBeforeDetail.focus({ preventScroll: true }); } catch (err) { /* ignore */ }
    }
    lastFocusBeforeDetail = null;
  }

  function renderDetail() {
    dom.detailBody.replaceChildren();
    if (state.selectedMunicipality) {
      const feature = muniByCode.get(String(state.selectedMunicipality));
      if (!feature) { closeDetail({ skipHash: true }); return; }
      renderMunicipalityDetail(feature, dom.detailBody);
    } else if (state.selectedStation) {
      const feature = stationByCode.get(String(state.selectedStation));
      if (!feature) { closeDetail({ skipHash: true }); return; }
      renderStationDetail(feature, dom.detailBody);
    }
  }

  function addDlRow(dl, label, value) {
    dl.append(el("dt", { text: label }), el("dd", { text: value === null || value === undefined || value === "" ? "—" : String(value) }));
  }

  function sourceLine(layer) {
    const parts = [];
    if (layer) {
      const source = layer.source_short || layer.source;
      if (source) parts.push("Fonte: " + String(source));
      const period = layerPeriod(layer);
      if (period) parts.push("Periodo: " + period);
    }
    return el("p", { class: "detail-source", text: parts.length ? parts.join(" · ") : "Fonte non indicata" });
  }

  function renderMunicipalityDetail(feature, body) {
    const p = feature.properties || {};
    const landLayer = meta.layers["suolo-consumo"] || {};
    const wasteLayer = meta.layers["suolo-rifiuti"] || {};
    dom.detailEyebrow.textContent = "Comune · " + categoryLabelOf("suolo");
    dom.detailTitle.textContent = p.name ? String(p.name) : "Comune";
    dom.detailSub.textContent = "Codice ISTAT " + (p.code !== null && p.code !== undefined ? String(p.code) : "non disponibile");

    const land = el("section", { class: "detail-card" });
    land.append(el("p", { class: "detail-card-label", text: landLayer.label || "Consumo di suolo 2025" }));
    const landVal = numOrNull(p.land_pct);
    const landArea = numOrNull(p.land_area_ha);
    if (landVal !== null) {
      land.append(el("p", { class: "detail-metric", text: formatLayerValue(landLayer, landVal) || "—" }));
      land.append(el("p", { class: "detail-metric-sub", text: landArea !== null ? "Superficie consumata: " + fmtNum(landArea, 1) + " ha" : "Superficie consumata: non disponibile" }));
      if (landLayer.missing_note && p.land_row_present === false) land.append(el("p", { class: "detail-note", text: String(landLayer.missing_note) }));
    } else {
      land.append(el("p", { class: "detail-missing-title", text: landLayer.missing_label || "Dato non disponibile" }));
      const subText = landArea !== null ? "Superficie consumata: " + fmtNum(landArea, 1) + " ha" : (landLayer.missing_note || "La fonte non riporta un valore per questo comune.");
      land.append(el("p", { class: "detail-metric-sub", text: String(subText) }));
      if (landArea !== null && landLayer.missing_note) land.append(el("p", { class: "detail-note", text: String(landLayer.missing_note) }));
    }
    land.append(sourceLine(landLayer));
    if (landLayer.caveat) land.append(el("p", { class: "detail-note", text: String(landLayer.caveat) }));
    body.append(land);

    const waste = el("section", { class: "detail-card" });
    const scope = p.waste_scope !== null && p.waste_scope !== undefined ? String(p.waste_scope) : "none";
    const head = el("div", { class: "detail-card-head" });
    head.append(el("p", { class: "detail-card-label", text: wasteLayer.label || "Rifiuti urbani 2024" }));
    if (scope === "direct") head.append(el("span", { class: "tag tag--green", text: "Valore diretto" }));
    else if (scope === "referral") head.append(el("span", { class: "tag tag--accent", text: "Aggregazione" }));
    else head.append(el("span", { class: "tag", text: "Nessun record" }));
    waste.append(head);
    if (scope === "direct") {
      const total = numOrNull(p.waste_total);
      const pop = numOrNull(p.waste_population);
      if (total !== null) {
        waste.append(el("p", { class: "detail-metric", text: formatLayerValue(wasteLayer, total) || (fmtNum(total, 0) + " t") }));
        if (pop !== null) waste.append(el("p", { class: "detail-metric-sub", text: "Popolazione: " + fmtNum(pop, 0) + " abitanti" }));
      } else {
        waste.append(el("p", { class: "detail-missing-title", text: wasteLayer.missing_label || "Record diretto senza valore numerico pubblicato" }));
        if (wasteLayer.missing_note) waste.append(el("p", { class: "detail-metric-sub", text: String(wasteLayer.missing_note) }));
        if (pop !== null) waste.append(el("p", { class: "detail-metric-sub", text: "Popolazione: " + fmtNum(pop, 0) + " abitanti" }));
      }
    } else if (scope === "referral") {
      waste.append(el("p", { class: "detail-missing-title", text: REFERRAL_LABEL }));
      waste.append(el("p", { class: "detail-metric-sub", text: "Il comune è compreso in un'aggregazione della fonte: il valore aggregato non viene attribuito al singolo comune." }));
    } else {
      waste.append(el("p", { class: "detail-missing-title", text: NONE_LABEL }));
      waste.append(el("p", { class: "detail-metric-sub", text: "La fonte 2024 non riporta un valore diretto né un rinvio ad aggregazione per questo comune." }));
    }
    if (p.waste_region) waste.append(el("p", { class: "detail-metric-sub", text: "Regione di riferimento: " + String(p.waste_region) }));
    waste.append(sourceLine(wasteLayer));
    if (wasteLayer.caveat) waste.append(el("p", { class: "detail-note", text: String(wasteLayer.caveat) }));
    body.append(waste);

    const actions = el("div", { class: "detail-actions" });
    const infoBtn = el("button", { type: "button", class: "btn btn-ghost btn-small" });
    infoBtn.append(iconEl("info"), el("span", { text: "Dettagli tecnici e metodo" }));
    infoBtn.addEventListener("click", function () { openModal("info"); });
    actions.append(infoBtn);
    body.append(actions);

    const det = el("details", { class: "detail-acc" });
    det.append(el("summary", { text: "Dettagli tecnici del comune" }));
    const detBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Codice ISTAT", p.code);
    addDlRow(dl, "Nome", p.name);
    addDlRow(dl, "Vintage confini", p.boundary_vintage);
    addDlRow(dl, "Stato geometria", humanizeToken(p.geometry_status));
    addDlRow(dl, "Riga consumo suolo", p.land_row_present === true ? "presente" : p.land_row_present === false ? "assente" : "non indicata");
    addDlRow(dl, "Percentuale consumo suolo", landVal !== null ? fmtNum(landVal, 3) + " %" : "—");
    addDlRow(dl, "Superficie consumata", landArea !== null ? fmtNum(landArea, 1) + " ha" : "—");
    addDlRow(dl, "Ambito rifiuti", scope === "direct" ? "valore diretto (direct)" : scope === "referral" ? "rinvio ad aggregazione (referral)" : scope === "none" ? "nessun record diretto (none)" : scope);
    addDlRow(dl, "Totale rifiuti", numOrNull(p.waste_total) !== null ? fmtNum(p.waste_total, 0) + " t" : "—");
    addDlRow(dl, "Popolazione rifiuti", numOrNull(p.waste_population) !== null ? fmtNum(p.waste_population, 0) : "—");
    addDlRow(dl, "Regione rifiuti", p.waste_region);
    detBody.append(dl);
    const prov = uniqueList(textItems(landLayer.provenance).concat(textItems(wasteLayer.provenance)));
    if (prov.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Provenienza" }));
      const ul = el("ul");
      for (const item of prov) ul.append(el("li", { text: item }));
      blk.append(ul);
      detBody.append(blk);
    }
    const lims = uniqueList(textItems(landLayer.limitations).concat(textItems(wasteLayer.limitations)));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul = el("ul");
      for (const item of lims) ul.append(el("li", { text: item }));
      blk.append(ul);
      detBody.append(blk);
    }
    detBody.append(el("p", { class: "detail-source", text: geometryCountsSentence() }));
    det.append(detBody);
    body.append(det);
  }

  function getStationVariable(feature, substance) {
    const p = (feature && feature.properties) || {};
    const target = normId(substance && substance.id);
    let info = null;
    const vars = p.variables;
    if (vars && typeof vars === "object") {
      for (const key of Object.keys(vars)) {
        const val = vars[key];
        if (!val || typeof val !== "object") continue;
        const k = normId(key);
        const g = substance && substance.grins_variable ? normId(substance.grins_variable) : "";
        const prop = normId(String((substance && substance.station_property) || "").replace(/^var_/, ""));
        if (k === target || (g && k === g) || (prop && k === prop)) {
          info = val;
          break;
        }
      }
    }
    const out = Object.assign({}, info || {});
    if (numOrNull(out.finite) === null) {
      const names = [];
      if (substance && substance.station_property) names.push(String(substance.station_property));
      names.push("var_" + target);
      for (const name of names) {
        const v = numOrNull(p[name]);
        if (v !== null) { out.finite = v; break; }
      }
    }
    return out;
  }

  function stationTypeLabel(type) {
    const layer = meta && meta.layers ? meta.layers["aria-stazioni"] : null;
    const classes = layer && Array.isArray(layer.classes) ? layer.classes : [];
    const found = classes.find(function (c) { return c && c.value !== null && c.value !== undefined && normId(c.value) === normId(type); });
    if (found && found.label) return String(found.label);
    return humanizeToken(type);
  }

  function renderStationDetail(feature, body) {
    const p = feature.properties || {};
    const coords = feature.geometry && Array.isArray(feature.geometry.coordinates) ? feature.geometry.coordinates : null;
    const layer = currentLayer();
    const layerKind = layer ? layer.kind : "";
    const sub = currentSubstance();
    const subLabel = prettySubstanceLabel(sub);

    dom.detailEyebrow.textContent = layerKind === "station_variables" ? "Stazione · variabili AQ" : "Stazione di monitoraggio";
    dom.detailTitle.textContent = p.municipality ? String(p.municipality) : "Stazione " + (p.code !== null && p.code !== undefined ? String(p.code) : "");
    dom.detailSub.textContent = "Codice stazione " + (p.code !== null && p.code !== undefined ? String(p.code) : "non disponibile");

    const tags = el("div", { class: "detail-tags" });
    const typeLabel = stationTypeLabel(p.station_type);
    if (typeLabel && typeLabel !== "—") tags.append(el("span", { class: "tag tag--green", text: "Tipo: " + typeLabel }));
    if (p.station_area) tags.append(el("span", { class: "tag", text: "Zona: " + humanizeToken(p.station_area) }));
    if (p.coordinate_status) tags.append(el("span", { class: "tag", text: "Coordinate: " + humanizeToken(p.coordinate_status) }));
    body.append(tags);

    if (layerKind === "station_variables" && sub) {
      const info = getStationVariable(feature, sub);
      const finite = numOrNull(info.finite);
      const slots = numOrNull(info.grid_slots);
      const missingTokens = numOrNull(info.raw_missing_tokens);
      const card = el("section", { class: "detail-card" });
      card.append(el("p", { class: "detail-card-label", text: (layer.label || "Variabili per stazione") + " · " + subLabel }));
      const hasSupportRow = finite !== null || slots !== null || missingTokens !== null || !!info.source_column;
      if (finite !== null && finite > 0) {
        card.append(el("p", { class: "detail-metric", text: fmtNum(finite, 0) }));
        card.append(el("p", { class: "detail-metric-sub", text: "celle giornaliere con valore numerico" + (slots !== null ? " su " + fmtNum(slots, 0) + " slot" : "") + " · " + STATION_COUNT_NOTE + "." }));
      } else if (hasSupportRow) {
        card.append(el("p", { class: "detail-missing-title", text: (layer.no_value_label || "Nessun valore numerico") }));
        card.append(el("p", { class: "detail-metric-sub", text: "Per " + subLabel + " la stazione ha una riga di supporto nel file, ma zero celle giornaliere con valore numerico. Il colore sulla mappa resta neutro. " + capitalise(STATION_COUNT_NOTE) + "." }));
      } else {
        card.append(el("p", { class: "detail-missing-title", text: (layer.no_value_label || "Nessun valore numerico") }));
        card.append(el("p", { class: "detail-metric-sub", text: "Per " + subLabel + " questa stazione non ha una riga di supporto nel file: nessun conteggio è disponibile e il colore sulla mappa resta neutro. " + capitalise(STATION_COUNT_NOTE) + "." }));
      }
      const grid = el("dl", { class: "var-support-grid" });
      const addSupport = function (label, value) {
        const item = el("div", { class: "var-support-item" });
        item.append(el("dt", { text: label }), el("dd", { text: value }));
        grid.append(item);
      };
      addSupport("Celle con valore", finite !== null ? fmtNum(finite, 0) : "—");
      addSupport("Slot giornalieri", slots !== null ? fmtNum(slots, 0) : "—");
      addSupport("Token mancanti", missingTokens !== null ? fmtNum(missingTokens, 0) : "—");
      const zero = numOrNull(info.finite_zero_values);
      addSupport("Valori pari a zero", zero !== null ? fmtNum(zero, 0) : "—");
      card.append(grid);
      if (info.source_column) card.append(el("p", { class: "detail-source", text: "Colonna fonte: " + String(info.source_column) }));
      const unitBits = [];
      if (info.unit) unitBits.push("Unità dichiarata: " + String(info.unit));
      if (info.units_status) unitBits.push("Stato unità: " + humanizeToken(info.units_status));
      if (info.eligibility_status) unitBits.push("Ammissibilità: " + humanizeToken(info.eligibility_status));
      if (unitBits.length) card.append(el("p", { class: "detail-source", text: unitBits.join(" · ") }));
      card.append(el("p", { class: "detail-note", text: "Livello di evidenza: valore numerico documentato nel file (conteggio di celle). Non è una rilevazione quantificata, una concentrazione o un superamento; i valori ammissibili non sono pubblicati." }));
      body.append(card);
    }

    const reg = el("section", { class: "detail-card" });
    reg.append(el("p", { class: "detail-card-label", text: "Registro della stazione" }));
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Codice stazione", p.code);
    addDlRow(dl, "Comune (registro)", p.municipality);
    addDlRow(dl, "Codice comune", p.municipality_code);
    addDlRow(dl, "Tipo stazione", typeLabel);
    addDlRow(dl, "Zona", humanizeToken(p.station_area));
    if (p.altitude_raw !== null && p.altitude_raw !== undefined && p.altitude_raw !== "") {
      addDlRow(dl, "Altitudine", String(p.altitude_raw) + " m" + (p.altitude_status ? " (" + humanizeToken(p.altitude_status) + ")" : ""));
    } else {
      addDlRow(dl, "Altitudine", "—");
    }
    let coordText = "non disponibili";
    if (coords && coords.length >= 2 && Number.isFinite(Number(coords[0])) && Number.isFinite(Number(coords[1]))) {
      coordText = fmtNum(Number(coords[1]), 4) + "° N, " + fmtNum(Number(coords[0]), 4) + "° E";
    }
    addDlRow(dl, "Coordinate", coordText + (p.coordinate_status ? " · " + humanizeToken(p.coordinate_status) : ""));
    reg.append(dl);
    body.append(reg);

    const substances = getMapSubstances();
    const tableWrap = el("div", { class: "data-table-wrap" });
    const table = el("table", { class: "data-table" });
    table.append(el("caption", { text: "Supporto delle variabili AQ nel file: conteggi di celle, non concentrazioni." }));
    const thead = el("thead");
    const hr = el("tr");
    const headers = ["Sostanza", "Celle con valore", "Slot", "Token mancanti"];
    headers.forEach(function (h, i) {
      hr.append(el("th", { scope: "col", text: h, class: i > 0 ? "num" : null }));
    });
    thead.append(hr);
    table.append(thead);
    const tbody = el("tbody");
    for (const s of substances) {
      const info = getStationVariable(feature, s);
      const isCurrent = layerKind === "station_variables" && sub && normId(s.id) === normId(sub.id);
      const tr = el("tr", { class: isCurrent ? "is-current" : null });
      tr.append(el("td", { text: prettySubstanceLabel(s) }));
      const finite = numOrNull(info.finite);
      const slots = numOrNull(info.grid_slots);
      const miss = numOrNull(info.raw_missing_tokens);
      tr.append(el("td", { class: "num" + (finite === null ? " muted-cell" : ""), text: finite !== null ? fmtNum(finite, 0) : "—" }));
      tr.append(el("td", { class: "num" + (slots === null ? " muted-cell" : ""), text: slots !== null ? fmtNum(slots, 0) : "—" }));
      tr.append(el("td", { class: "num" + (miss === null ? " muted-cell" : ""), text: miss !== null ? fmtNum(miss, 0) : "—" }));
      tbody.append(tr);
    }
    table.append(tbody);
    tableWrap.append(table);
    body.append(tableWrap);
    body.append(el("p", { class: "detail-source", text: "Le celle con valore sono celle giornaliere con valore numerico, non concentrazioni né superamenti. Gli slot indicano le celle giornaliere previste dal file; i token mancanti sono celle con token di assenza nella fonte." }));

    const callout = el("div", { class: "detail-callout" });
    callout.append(el("strong", { text: "Cosa non dicono questi dati" }));
    callout.append(el("p", { text: "Le stazioni non rappresentano la copertura del monitoraggio e non indicano l'aria che respiri in un luogo. I conteggi non sono concentrazioni né superamenti; i valori ammissibili non sono pubblicati e i dati AQ elaborati possono includere imputazioni. L'accuratezza delle coordinate non è documentata." }));
    body.append(callout);

    const actions = el("div", { class: "detail-actions" });
    const infoBtn = el("button", { type: "button", class: "btn btn-ghost btn-small" });
    infoBtn.append(iconEl("info"), el("span", { text: "Dettagli tecnici e metodo" }));
    infoBtn.addEventListener("click", function () { openModal("info"); });
    actions.append(infoBtn);
    body.append(actions);

    const det = el("details", { class: "detail-acc" });
    det.append(el("summary", { text: "Note tecniche e limiti" }));
    const detBody = el("div", { class: "detail-acc-body" });
    const fixed = [
      "Le stazioni provengono dal registro GRINS AQCLIM e non rappresentano la copertura del monitoraggio.",
      "I conteggi mostrano celle giornaliere con valore numerico: non sono concentrazioni né superamenti.",
      "I valori numerici ammissibili non sono pubblicati in questa versione.",
      "I valori AQ elaborati possono includere stime o imputazioni; unità e qualità non sono validate.",
      "L'accuratezza delle coordinate non è documentata.",
    ];
    const ul = el("ul");
    for (const t of fixed) ul.append(el("li", { text: t }));
    detBody.append(ul);
    const subLayers = [meta.layers["aria-stazioni"], meta.layers["aria-variabili"]].filter(Boolean);
    const lims = uniqueList(subLayers.reduce(function (acc, l) { return acc.concat(textItems(l.limitations)); }, []));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul2 = el("ul");
      for (const t of lims) ul2.append(el("li", { text: t }));
      blk.append(ul2);
      detBody.append(blk);
    }
    const prov = uniqueList(subLayers.reduce(function (acc, l) { return acc.concat(textItems(l.provenance)); }, []));
    if (prov.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Provenienza" }));
      const ul3 = el("ul");
      for (const t of prov) ul3.append(el("li", { text: t }));
      blk.append(ul3);
      detBody.append(blk);
    }
    det.append(detBody);
    body.append(det);
  }

  /* ------------------------------------------------------------------ */
  /* Info modal                                                          */
  /* ------------------------------------------------------------------ */

  function getGeometryCounts() {
    const counts = meta && meta.counts && typeof meta.counts === "object" ? meta.counts : {};
    const muniCount = municipalitiesGeo && Array.isArray(municipalitiesGeo.features) ? municipalitiesGeo.features.length : 0;
    const validCount = typeof counts.valid_geometries === "number" ? counts.valid_geometries : muniCount;
    const totalMuni = typeof counts.municipalities === "number" ? counts.municipalities : validCount;
    const invalidCount = typeof counts.invalid_geometries === "number" ? counts.invalid_geometries : Math.max(0, totalMuni - validCount);
    return { muniCount: muniCount, validCount: validCount, invalidCount: invalidCount, totalMuni: totalMuni };
  }

  function geometryCountsSentence() {
    const g = getGeometryCounts();
    return "Il file contiene " + fmtNum(g.validCount, 0) + " comuni con geometria valida; " + fmtNum(g.invalidCount, 0) + " comuni con geometria non valida sono omessi (" + fmtNum(g.totalMuni, 0) + " comuni di partenza).";
  }

  function renderInfoModal() {
    if (!meta) return;
    const vis = humanizeToken(meta.visibility || "internal_only");
    const pub = humanizeToken(meta.publication_state || (atlas && atlas.publication_state) || "withheld");
    dom.infoStatusTitle.textContent = "Anteprima interna — dati non pubblicati";
    dom.infoStatusText.textContent = "Stato di pubblicazione: " + pub + " · Visibilità: " + vis + ". Prototipo interno: i dati non sono un rilascio pubblico.";
    const g = getGeometryCounts();
    if (dom.infoBoundaryNote) dom.infoBoundaryNote.textContent = fmtNum(g.validCount, 0) + " comuni con geometria valida; " + fmtNum(g.invalidCount, 0) + " geometrie non valide omesse";
    if (dom.infoGeometryNote) dom.infoGeometryNote.textContent = geometryCountsSentence();
    renderInfoCounts();
    renderInfoSourcesDynamic();
    renderInfoLimitationsDynamic();
    renderInfoMissing();
    renderInfoAtlas();
  }

  function renderInfoCounts() {
    const cards = [];
    const addCard = function (value, label, sub) { cards.push({ value: value, label: label, sub: sub }); };
    const counts = meta.counts && typeof meta.counts === "object" ? meta.counts : {};
    const muniCount = municipalitiesGeo && Array.isArray(municipalitiesGeo.features) ? municipalitiesGeo.features.length : 0;
    const stationCount = stationsGeo && Array.isArray(stationsGeo.features) ? stationsGeo.features.length : 0;
    const g = getGeometryCounts();
    const validCount = g.validCount;
    const invalidCount = g.invalidCount;
    const totalMuni = g.totalMuni;
    addCard(fmtNum(muniCount, 0), "Comuni in mappa", fmtNum(validCount, 0) + " geometrie valide · " + fmtNum(invalidCount, 0) + " geometrie non valide omesse su " + fmtNum(totalMuni, 0));

    const stationBits = ["Registro GRINS · " + layerPeriod(meta.layers["aria-stazioni"] || { period: "2013-2023" })];
    if (typeof counts.stations_with_any_aq === "number") stationBits.push(fmtNum(counts.stations_with_any_aq, 0) + " con variabili AQ");
    addCard(fmtNum(stationCount, 0), "Stazioni di monitoraggio", stationBits.join(" · "));

    let termsSub = "Dalle fonti selezionate (acqua, cibo, aria)";
    if (counts.terms_by_domain && typeof counts.terms_by_domain === "object") {
      const domBits = Object.keys(counts.terms_by_domain).map(function (k) {
        const v = counts.terms_by_domain[k];
        return domainLabel(k) + ": " + (typeof v === "number" ? fmtNum(v, 0) : formatMetaValue(v));
      });
      if (domBits.length) termsSub = domBits.join(" · ");
    }
    addCard(fmtNum(termEntries.length, 0), "Termini nell'indice", termsSub);
    addCard(fmtNum(Object.keys(meta.layers || {}).length, 0), "Livelli", "4 geografici · 3 indici o sezioni informative");
    if (typeof counts.waste_direct === "number") {
      addCard(fmtNum(counts.waste_direct, 0), "Comuni con rifiuti diretti", "Valori diretti attribuiti al comune · 2024");
    }
    if (typeof counts.waste_referral === "number") {
      addCard(fmtNum(counts.waste_referral, 0), "Rinvii ad aggregazione", "Valori non attribuiti al singolo comune · 2024");
    }
    if (typeof counts.land_rows_matched_to_boundary === "number") {
      addCard(fmtNum(counts.land_rows_matched_to_boundary, 0), "Comuni con valore suolo", "Righe di consumo di suolo agganciate al confine · 2025");
    }
    if (atlas && typeof atlas.dataset_count === "number") {
      addCard(fmtNum(atlas.dataset_count, 0), "Dataset nell'atlante", atlas.source_cut ? "Taglio fonte: " + String(atlas.source_cut) : null);
    }
    dom.infoCounts.replaceChildren();
    for (const c of cards) {
      const card = el("div", { class: "stat-card" });
      card.append(el("p", { class: "stat-value", text: c.value }), el("p", { class: "stat-label", text: c.label }));
      if (c.sub) card.append(el("p", { class: "stat-sub", text: c.sub }));
      dom.infoCounts.append(card);
    }
  }

  function formatSourceItem(item) {
    if (typeof item === "string") return item;
    if (!item || typeof item !== "object") return formatMetaValue(item);
    const label = item.label || item.name || item.title || item.id || "Fonte";
    const bits = [String(label)];
    if (item.period) bits.push(String(item.period));
    if (item.dataset_id) bits.push(String(item.dataset_id));
    return bits.join(" · ");
  }

  function renderInfoSourcesDynamic() {
    const container = dom.infoSourcesDynamic;
    container.replaceChildren();
    const raw = Array.isArray(meta.sources) ? meta.sources : [];
    const items = raw.map(formatSourceItem).filter(Boolean);
    if (!items.length) return;
    const block = el("div", { class: "dyn-block" });
    block.append(el("h4", { text: "Elenco fonti del rilascio" }));
    const ul = el("ul", { class: "clean-list" });
    for (const item of items) ul.append(el("li", { text: item }));
    block.append(ul);
    container.append(block);
  }

  function renderInfoLimitationsDynamic() {
    const container = dom.infoLimitationsDynamic;
    container.replaceChildren();
    const items = uniqueList(textItems(meta.limitations));
    if (items.length) {
      const block = el("div", { class: "dyn-block" });
      block.append(el("h4", { text: "Limitazioni dichiarate nel rilascio" }));
      const ul = el("ul", { class: "clean-list" });
      for (const item of items) ul.append(el("li", { text: item }));
      block.append(ul);
      container.append(block);
    }
    const blocks = [];
    for (const layerId of Object.keys(meta.layers || {})) {
      const layer = meta.layers[layerId];
      if (!layer || !layer.caveat) continue;
      blocks.push({ title: (layer.label || layerId) + " — nota", text: String(layer.caveat) });
    }
    if (blocks.length) {
      const block = el("div", { class: "dyn-block" });
      block.append(el("h4", { text: "Note per livello" }));
      for (const b of blocks) {
        const p = el("p", { class: "acc-note" });
        p.append(el("strong", { text: b.title + ": " }));
        p.append(el("span", { text: b.text }));
        block.append(p);
      }
      container.append(block);
    }
  }

  function renderInfoMissing() {
    const container = dom.infoMissing;
    container.replaceChildren();
    const blocks = [];
    const coveredTopics = new Set();
    if (meta.missing_requirements && typeof meta.missing_requirements === "object") {
      for (const key of Object.keys(meta.missing_requirements)) {
        const reqs = textItems(meta.missing_requirements[key]);
        if (!reqs.length) continue;
        blocks.push({ title: prettyKey(key), reqs: reqs });
        coveredTopics.add(key);
      }
    }
    for (const layerId of Object.keys(meta.layers || {})) {
      const layer = meta.layers[layerId];
      if (!layer || !Array.isArray(layer.missing_requirements) || !layer.missing_requirements.length) continue;
      if (layer.category && coveredTopics.has(layer.category)) continue;
      const reqs = textItems(layer.missing_requirements);
      if (reqs.length) blocks.push({ title: layer.label || layerId, reqs: reqs });
    }
    if (!blocks.length) {
      container.append(el("p", { class: "acc-note", text: "Nessun requisito mancante segnalato nel rilascio." }));
      return;
    }
    for (const b of blocks) {
      const block = el("div", { class: "dyn-block" });
      block.append(el("h4", { text: b.title }));
      const ul = el("ul", { class: "clean-list" });
      for (const req of b.reqs) ul.append(el("li", { text: req }));
      block.append(ul);
      container.append(block);
    }
  }

  function renderInfoAtlas() {
    const container = dom.infoAtlas;
    container.replaceChildren();
    if (!atlas) {
      container.append(el("p", { class: "acc-note", text: "Informazioni dell'atlante non disponibili in questa vista." }));
      return;
    }
    const dl = el("dl", { class: "meta-dl" });
    const rows = [
      ["Dataset nell'atlante", atlas.dataset_count],
      ["Taglio fonte", atlas.source_cut],
      ["Conteggi per dominio", atlas.domain_counts],
      ["Conteggi per disponibilità", atlas.availability_counts],
      ["Stato di pubblicazione", humanizeToken(atlas.publication_state)],
      ["Visibilità", humanizeToken(atlas.visibility)],
    ];
    for (const row of rows) {
      if (row[1] === null || row[1] === undefined || row[1] === "") continue;
      addDlRow(dl, row[0], formatMetaValue(row[1]));
    }
    container.append(dl);
  }

  /* ------------------------------------------------------------------ */
  /* Share modal                                                         */
  /* ------------------------------------------------------------------ */

  function buildShareMetric(layer) {
    if (!layer) return "";
    const muni = state.selectedMunicipality ? muniByCode.get(String(state.selectedMunicipality)) : null;
    const station = state.selectedStation ? stationByCode.get(String(state.selectedStation)) : null;
    if (muni && layer.kind === "municipality_choropleth") {
      const p = muni.properties || {};
      const waste = isWasteLayer(layer, state.layer);
      const label = layer.label || (waste ? "Rifiuti urbani" : "Consumo di suolo");
      if (waste) {
        const scope = p.waste_scope !== null && p.waste_scope !== undefined ? String(p.waste_scope) : "none";
        if (scope === "direct") {
          const total = formatLayerValue(layer, p.waste_total);
          if (!total) return label + ": " + (layer.missing_label || "record diretto senza valore numerico pubblicato");
          const pop = numOrNull(p.waste_population);
          return label + ": " + total + " (record diretto)" + (pop !== null ? " · " + fmtNum(pop, 0) + " abitanti" : "");
        }
        if (scope === "referral") return label + ": rinvio ad aggregazione (valori non attribuiti)";
        return label + ": nessun record diretto";
      }
      const land = formatLayerValue(layer, p.land_pct);
      if (!land) return label + ": " + (layer.missing_label || "dato non disponibile");
      const area = numOrNull(p.land_area_ha);
      return label + ": " + land + (area !== null ? " · " + fmtNum(area, 1) + " ha" : "");
    }
    if (station && (layer.kind === "station_points" || layer.kind === "station_variables")) {
      const p = station.properties || {};
      if (layer.kind === "station_variables") {
        const subst = currentSubstance();
        const subLabel = prettySubstanceLabel(subst);
        const info = getStationVariable(station, subst);
        const finite = numOrNull(info.finite);
        const slots = numOrNull(info.grid_slots);
        if (finite !== null) {
          return subLabel + ": " + fmtNum(finite, 0) + " celle con valore numerico" + (slots !== null ? " / " + fmtNum(slots, 0) : "") + " (non concentrazioni)";
        }
        return subLabel + ": nessun valore numerico (riga di supporto assente)";
      }
      const typeLabel = stationTypeLabel(p.station_type);
      const area = p.station_area ? humanizeToken(p.station_area) : "";
      const bits = ["Stazione GRINS"];
      if (typeLabel && typeLabel !== "—") bits.push("tipo " + typeLabel);
      if (area) bits.push("area " + area);
      return bits.join(" · ");
    }
    return "";
  }

  function renderShareModal() {
    const layer = currentLayer();
    const url = buildShareUrl();
    dom.shareUrl.value = url;
    let title = layer ? (layer.label || "Terra Italia") : "Terra Italia";
    let subtitle = "";
    const muni = state.selectedMunicipality ? muniByCode.get(String(state.selectedMunicipality)) : null;
    const station = state.selectedStation ? stationByCode.get(String(state.selectedStation)) : null;
    if (muni) {
      const mp = muni.properties || {};
      title = mp.name ? String(mp.name) : title;
      subtitle = "Comune · Codice ISTAT " + (mp.code !== null && mp.code !== undefined ? String(mp.code) : "—");
    } else if (station) {
      const sp = station.properties || {};
      title = sp.municipality ? String(sp.municipality) : "Stazione " + (sp.code !== null && sp.code !== undefined ? String(sp.code) : "");
      subtitle = "Stazione di monitoraggio · codice " + (sp.code !== null && sp.code !== undefined ? String(sp.code) : "—");
    } else if (layer) {
      title = layer.label || title;
      subtitle = categoryLabelOf(state.category);
    }
    if (layer && isStationVariablesLayer(layer)) {
      const subst = currentSubstance();
      const extra = "Sostanza: " + prettySubstanceLabel(subst);
      subtitle = subtitle ? subtitle + " · " + extra : extra;
    }
    dom.shareCardTitle.textContent = title;
    dom.shareCardSubtitle.textContent = subtitle;
    const metric = buildShareMetric(layer);
    dom.shareCardMetric.textContent = metric;
    dom.shareCardMetric.hidden = !metric;
    dom.shareCardLayer.textContent = layer ? (layer.label || "—") : "—";
    dom.shareCardPeriod.textContent = layer ? (layerPeriod(layer) || "—") : "—";
    dom.shareCardSource.textContent = layer ? (layer.source_short || layer.source || "—") : "—";
    let caveat = layer && layer.caveat ? String(layer.caveat) : "Dati dichiarati dalle fonti; nessuna valutazione di rischio.";
    if (layer && layer.kind === "terms_index") caveat = NO_GEO_BANNER + ". " + caveat;
    if (layer && layer.kind === "unavailable") caveat = "Dati non disponibili in questa versione. La mappa mostra il livello geografico precedente.";
    dom.shareCardCaveat.textContent = caveat;
    dom.shareCardDisclaimer.textContent = "Dati interni non pubblicati. Nessun punteggio composito né valutazione di rischio.";
    dom.shareImage.hidden = true;
    dom.shareImage.removeAttribute("src");
    dom.shareImage.alt = "";
    if (state.mapAvailable && map && mapReady) {
      try {
        const dataUrl = map.getCanvas().toDataURL("image/png");
        if (dataUrl && dataUrl.length > 64) {
          dom.shareImage.src = dataUrl;
          dom.shareImage.alt = "Anteprima della mappa: " + title;
          dom.shareImage.hidden = false;
        }
      } catch (err) {
        /* snapshot is optional */
      }
    }
    dom.shareCard.classList.toggle("share-card--no-image", dom.shareImage.hidden);
    dom.shareCopy.classList.remove("is-copied");
    const copyLabel = dom.shareCopy.querySelector("span");
    if (copyLabel) copyLabel.textContent = "Copia link";
    dom.shareNative.hidden = !(typeof navigator.share === "function");
  }

  async function copyShareUrl() {
    const url = dom.shareUrl.value || buildShareUrl();
    let ok = false;
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        await navigator.clipboard.writeText(url);
        ok = true;
      }
    } catch (err) {
      ok = false;
    }
    if (!ok) {
      try {
        const ta = document.createElement("textarea");
        ta.value = url;
        ta.setAttribute("readonly", "");
        ta.className = "visually-hidden";
        document.body.appendChild(ta);
        ta.select();
        ta.setSelectionRange(0, url.length);
        ok = document.execCommand("copy");
        ta.remove();
      } catch (err) {
        ok = false;
      }
    }
    if (ok) {
      dom.shareCopy.classList.add("is-copied");
      const copyLabel = dom.shareCopy.querySelector("span");
      if (copyLabel) copyLabel.textContent = "Link copiato";
      showToast("Link copiato negli appunti");
      window.setTimeout(function () {
        if (!dom.shareCopy) return;
        dom.shareCopy.classList.remove("is-copied");
        const lbl = dom.shareCopy.querySelector("span");
        if (lbl) lbl.textContent = "Copia link";
      }, 2400);
    } else {
      dom.shareUrl.focus();
      dom.shareUrl.select();
      showToast("Copia non riuscita: seleziona il link e copialo manualmente");
    }
  }

  async function nativeShare() {
    const url = buildShareUrl();
    const layer = currentLayer();
    const titleText = dom.shareCardTitle.textContent || "Terra Italia";
    const source = layer ? (layer.source_short || layer.source || "") : "";
    const text = "Terra Italia — " + titleText + (source ? " · " + source : "");
    try {
      await navigator.share({ title: titleText + " · Terra Italia", text: text, url: url });
    } catch (err) {
      if (err && err.name === "AbortError") return;
      showToast("Condivisione non disponibile su questo dispositivo");
    }
  }

  /* ------------------------------------------------------------------ */
  /* Modals, toast, sheets                                               */
  /* ------------------------------------------------------------------ */

  function getOpenModal() {
    if (activeModal === "info") return dom.infoModal;
    if (activeModal === "share") return dom.shareModal;
    return null;
  }

  function openModal(name) {
    if (!meta) return;
    const targetModal = name === "info" ? dom.infoModal : name === "share" ? dom.shareModal : null;
    if (!targetModal) return;
    if (activeModal) closeModal({ restoreFocus: false });
    lastFocusBeforeModal = document.activeElement;
    if (name === "info") renderInfoModal();
    else renderShareModal();
    dom.modalBackdrop.hidden = false;
    targetModal.hidden = false;
    activeModal = name;
    document.body.classList.add("modal-open");
    const body = targetModal.querySelector(".modal-body");
    if (body) body.scrollTop = 0;
    const closeBtn = targetModal.querySelector("[data-modal-close]");
    if (closeBtn) {
      try { closeBtn.focus({ preventScroll: true }); } catch (err) { closeBtn.focus(); }
    }
  }

  function closeModal(opts) {
    const options = opts || {};
    if (!activeModal) {
      if (dom.modalBackdrop) dom.modalBackdrop.hidden = true;
      return;
    }
    dom.infoModal.hidden = true;
    dom.shareModal.hidden = true;
    dom.modalBackdrop.hidden = true;
    activeModal = null;
    document.body.classList.remove("modal-open");
    if (options.restoreFocus !== false && lastFocusBeforeModal && document.contains(lastFocusBeforeModal)) {
      try { lastFocusBeforeModal.focus({ preventScroll: true }); } catch (err) { /* ignore */ }
    }
    lastFocusBeforeModal = null;
  }

  function trapFocus(e, container) {
    const selector = 'a[href], button:not([disabled]), input:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';
    const nodes = Array.from(container.querySelectorAll(selector)).filter(function (n) { return !n.hidden && n.getClientRects().length > 0; });
    if (!nodes.length) {
      e.preventDefault();
      return;
    }
    const first = nodes[0];
    const last = nodes[nodes.length - 1];
    const active = document.activeElement;
    if (!container.contains(active)) {
      e.preventDefault();
      (e.shiftKey ? last : first).focus();
      return;
    }
    if (e.shiftKey && active === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && active === last) {
      e.preventDefault();
      first.focus();
    }
  }

  function handleGlobalKeydown(e) {
    const modal = getOpenModal();
    if (modal) {
      if (e.key === "Escape") {
        e.preventDefault();
        closeModal();
        return;
      }
      if (e.key === "Tab") trapFocus(e, modal);
      return;
    }
    if (e.key !== "Escape") return;
    if (dom.searchWrap && dom.searchWrap.contains(document.activeElement) && searchState.open) {
      e.preventDefault();
      closeSearchResults();
      return;
    }
    if (document.body.classList.contains("search-open")) {
      e.preventDefault();
      closeSearch();
      dom.searchToggle.focus();
      return;
    }
    if (isMobile() && document.body.classList.contains("sheet-open")) {
      e.preventDefault();
      closeExplorerSheetFromUi({ restoreFocus: true });
      return;
    }
    if (document.body.classList.contains("detail-open")) {
      e.preventDefault();
      closeDetail({ restoreFocus: true });
      return;
    }
    if (searchState.open) {
      e.preventDefault();
      closeSearchResults();
    }
  }

  function showToast(message) {
    if (!dom.toast) return;
    dom.toast.textContent = String(message || "");
    dom.toast.hidden = false;
    window.clearTimeout(toastTimer);
    requestAnimationFrame(function () {
      if (dom.toast) dom.toast.classList.add("is-visible");
    });
    toastTimer = window.setTimeout(function () {
      if (!dom.toast) return;
      dom.toast.classList.remove("is-visible");
      window.setTimeout(function () { if (dom.toast) dom.toast.hidden = true; }, 260);
    }, 2800);
  }

  function enableSheetDrag(panelEl, handleEl, onDismiss) {
    if (!panelEl || !handleEl) return;
    let active = false;
    let startY = 0;
    let currentY = 0;
    let pointerId = null;
    handleEl.addEventListener("pointerdown", function (e) {
      if (!isMobile() || !panelEl.classList.contains("is-open")) return;
      active = true;
      startY = e.clientY;
      currentY = 0;
      pointerId = e.pointerId;
      panelEl.classList.add("is-dragging");
      try { handleEl.setPointerCapture(pointerId); } catch (err) { /* ignore */ }
    });
    handleEl.addEventListener("pointermove", function (e) {
      if (!active) return;
      currentY = Math.max(0, e.clientY - startY);
      panelEl.style.transform = "translateY(" + currentY + "px)";
    });
    const finish = function (cancelled) {
      if (!active) return;
      active = false;
      panelEl.classList.remove("is-dragging");
      panelEl.style.transform = "";
      if (!cancelled && currentY > 84) onDismiss();
    };
    handleEl.addEventListener("pointerup", function () { finish(false); });
    handleEl.addEventListener("pointercancel", function () { finish(true); });
    handleEl.addEventListener("lostpointercapture", function () { if (active) finish(false); });
  }

  /* ------------------------------------------------------------------ */
  /* Loading / error                                                     */
  /* ------------------------------------------------------------------ */

  function showLoading() {
    if (!dom.loadingOverlay) return;
    dom.loadingOverlay.hidden = false;
    dom.loadingOverlay.classList.remove("is-hiding");
    if (dom.errorOverlay) dom.errorOverlay.hidden = true;
  }

  function hideLoading() {
    if (!dom.loadingOverlay || dom.loadingOverlay.hidden) return;
    dom.loadingOverlay.classList.add("is-hiding");
    window.clearTimeout(loadingHideTimer);
    loadingHideTimer = window.setTimeout(function () {
      if (dom.loadingOverlay) dom.loadingOverlay.hidden = true;
    }, 430);
  }

  function showError(message) {
    if (dom.loadingOverlay) {
      dom.loadingOverlay.hidden = true;
      dom.loadingOverlay.classList.remove("is-hiding");
    }
    if (dom.errorMessage) dom.errorMessage.textContent = message;
    if (dom.errorOverlay) dom.errorOverlay.hidden = false;
  }

  /* ------------------------------------------------------------------ */
  /* Start experience + viewport changes                                 */
  /* ------------------------------------------------------------------ */

  function startExperience() {
    const h = state.initialHash || {};
    const layer = currentLayer();
    const geo = isGeographicLayer(layer);
    activateLayer(state.layer, {
      sheet: isMobile() ? (geo ? "close" : "open") : "auto",
      fromHash: true,
      skipHash: true,
      skipFit: true,
    });
    if (state.mapAvailable && map && mapReady) {
      const hasSelectionHash = (h.comune !== undefined && muniByCode.has(String(h.comune))) || (h.station !== undefined && stationByCode.has(String(h.station)));
      let jumped = false;
      if (!hasSelectionHash && h.lat !== undefined && h.lng !== undefined && h.zoom !== undefined) {
        const lat = Number(h.lat);
        const lng = Number(h.lng);
        const zoom = Number(h.zoom);
        if (Number.isFinite(lat) && Number.isFinite(lng) && Number.isFinite(zoom) && Math.abs(lat) <= 90 && Math.abs(lng) <= 180) {
          map.jumpTo({ center: [lng, lat], zoom: Math.min(14, Math.max(3.4, zoom)) });
          state.mapTouched = true;
          jumped = true;
        }
      }
      if (!jumped) fitItalia({ duration: 0 });
    }
    const muniCode = h.comune !== undefined && muniByCode.has(String(h.comune)) && isChoroplethLayer(currentLayer()) ? String(h.comune) : null;
    const stationCode = !muniCode && h.station !== undefined && stationByCode.has(String(h.station)) && isStationsLayer(currentLayer()) ? String(h.station) : null;
    if (muniCode) selectMunicipality(muniCode, { fit: true, instant: true, skipHash: true });
    else if (stationCode) selectStation(stationCode, { center: true, instant: true, skipHash: true });
    syncHash();
  }

  function handleViewportChange() {
    if (!meta) return;
    if (!isMobile()) {
      hideExplorerSheet();
      document.body.classList.remove("sheet-open");
      dom.searchWrap.classList.remove("is-expanded");
      document.body.classList.remove("search-open");
      dom.searchToggle.setAttribute("aria-expanded", "false");
      if (dom.explorerPanel) {
        dom.explorerPanel.classList.remove("is-open");
        dom.explorerPanel.removeAttribute("aria-hidden");
        dom.explorerPanel.inert = false;
      }
      if (dom.layersFab) dom.layersFab.setAttribute("aria-expanded", "false");
    } else {
      syncDesktopPanelAria();
    }
    if (!legendUserToggled) setLegendCollapsed(isMobile());
    if (!state.mapAvailable) {
      renderFallbackMap();
    } else if (map && mapReady && !state.mapTouched) {
      fitItalia({ duration: 0 });
    }
    if (isMobile()) {
      const layer = currentLayer();
      if (layer && !isGeographicLayer(layer) && !document.body.classList.contains("sheet-open") && !document.body.classList.contains("detail-open")) {
        openExplorerSheet({ focus: false });
      }
    }
  }

  function onWindowResize() {
    if (!meta) return;
    if (!state.mapAvailable) {
      renderFallbackMap();
    } else if (map && mapReady && !state.mapTouched) {
      fitItalia({ duration: 0 });
    }
  }

  function handleBrandHome() {
    closeDetail({ restoreFocus: false });
    if (isMobile() && document.body.classList.contains("sheet-open")) closeExplorerSheetFromUi({ restoreFocus: false });
    if (state.mapAvailable && map && mapReady) {
      state.mapTouched = false;
      fitItalia({ duration: 500 });
    } else {
      renderFallbackMap();
    }
  }

  /* ------------------------------------------------------------------ */
  /* Event binding                                                       */
  /* ------------------------------------------------------------------ */

  function bindStaticEvents() {
    const categoryButtons = document.querySelectorAll("[data-category]");
    for (const btn of categoryButtons) {
      btn.addEventListener("click", function () {
        onCategoryClick(btn.dataset.category, dom.explorerPanel.contains(btn));
      });
    }

    dom.brandHome.addEventListener("click", handleBrandHome);

    const skipLink = document.getElementById("skip-link");
    if (skipLink) {
      skipLink.addEventListener("click", function (e) {
        e.preventDefault();
        if (isMobile() && dom.explorerPanel.classList.contains("is-open")) {
          const activeTab = dom.categoryTabs.querySelector(".cat-pill.is-active");
          if (activeTab) activeTab.focus();
          return;
        }
        dom.explorerPanel.focus({ preventScroll: true });
      });
    }

    dom.searchToggle.addEventListener("click", function () {
      if (dom.searchWrap.classList.contains("is-expanded")) closeSearch();
      else openSearchMobile();
    });

    dom.searchClose.addEventListener("click", function () {
      closeSearch();
      dom.searchToggle.focus();
    });

    dom.searchInput.addEventListener("input", function () {
      performSearch(dom.searchInput.value);
    });
    dom.searchInput.addEventListener("keydown", handleSearchKey);
    dom.searchInput.addEventListener("focus", function () {
      if (dom.searchInput.value.trim()) performSearch(dom.searchInput.value);
    });

    dom.searchResults.addEventListener("mousedown", function (e) { e.preventDefault(); });

    document.addEventListener("pointerdown", function (e) {
      if (!dom.searchWrap) return;
      if (dom.searchWrap.contains(e.target)) return;
      if (searchState.open) closeSearchResults();
      if (dom.searchWrap.classList.contains("is-expanded")) closeSearch();
    });

    dom.openInfo.addEventListener("click", function () { openModal("info"); });
    dom.openShare.addEventListener("click", function () { openModal("share"); });
    dom.modalBackdrop.addEventListener("click", function () { closeModal(); });
    for (const modal of [dom.infoModal, dom.shareModal]) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal) closeModal();
      });
      const closeButtons = modal.querySelectorAll("[data-modal-close]");
      for (const btn of closeButtons) btn.addEventListener("click", function () { closeModal(); });
    }

    dom.panelClose.addEventListener("click", function () {
      closeExplorerSheetFromUi({ restoreFocus: true });
    });
    dom.layersFab.addEventListener("click", function () {
      openExplorerSheet();
    });

    dom.legendToggle.addEventListener("click", function () {
      legendUserToggled = true;
      setLegendCollapsed(!legendCollapsed);
    });
    dom.legendCaveat.addEventListener("click", function () { openModal("info"); });

    dom.detailClose.addEventListener("click", function () { closeDetail({ restoreFocus: true }); });

    dom.termsSearch.addEventListener("input", function () {
      state.termsQuery = dom.termsSearch.value;
      state.termsLimit = 40;
      dom.termsSearchClear.hidden = !state.termsQuery;
      renderTermsResults();
      syncHash();
    });
    dom.termsSearchClear.addEventListener("click", function () {
      dom.termsSearch.value = "";
      state.termsQuery = "";
      state.termsLimit = 40;
      syncHash();
      dom.termsSearchClear.hidden = true;
      renderTermsResults();
      dom.termsSearch.focus();
    });
    dom.termsReset.addEventListener("click", function () {
      resetTermsFilters();
    });
    dom.termsMore.addEventListener("click", function () {
      state.termsLimit += 40;
      renderTermsResults();
    });

    dom.unavailableInfoBtn.addEventListener("click", function () { openModal("info"); });
    dom.retryButton.addEventListener("click", function () { loadAll(); });

    dom.shareCopy.addEventListener("click", function () { copyShareUrl(); });
    dom.shareNative.addEventListener("click", function () { nativeShare(); });
    dom.shareUrl.addEventListener("focus", function () { dom.shareUrl.select(); });

    document.addEventListener("keydown", handleGlobalKeydown);

    if (mqMobile) {
      if (typeof mqMobile.addEventListener === "function") mqMobile.addEventListener("change", handleViewportChange);
      else if (typeof mqMobile.addListener === "function") mqMobile.addListener(handleViewportChange);
    }

    let resizeTimer = null;
    window.addEventListener("resize", function () {
      window.clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(onWindowResize, 140);
    });

    enableSheetDrag(dom.explorerPanel, dom.panelGrab, function () {
      closeExplorerSheetFromUi({ restoreFocus: true });
    });
    enableSheetDrag(dom.detailPanel, dom.detailGrab, function () {
      closeDetail({ restoreFocus: true });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
