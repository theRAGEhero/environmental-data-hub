"use strict";

/* CosaCiCirconda.it — citizen environmental discovery (v3.1)
   All data and assets are loaded same-origin. No eval, no external requests.
   No aggregation, interpolation, thresholds or health-risk judgements.
   Tokens live in tokens.css/responsive.css; cartography in cartography.js,
   charts in charts.js, plain-language content in content.js and share-card
   rendering in share-card.js. */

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
    basemapTerrain: "/data/basemap/terrain.jpg",
    basemapCountries: "/data/basemap/countries.geojson",
    basemapRegions: "/data/basemap/italy_regions.geojson",
    basemapLakes: "/data/basemap/lakes.geojson",
    basemapRivers: "/data/basemap/rivers.geojson",
    basemapLabels: "/data/basemap/labels.json",
    basemapSources: "/data/basemap/sources.json",
    appConfig: "/app-config.json",
  };

  // Homepage default chosen after documented v3 evaluation: national
  // municipal land-consumption choropleth (see docs/citizen/design-comparison.md).
  // EEA air remains a featured discovery view.
  const HOME_LAYER = "suolo-consumo";
  const HOME_CATEGORY = "suolo";
  const HOME_SELECTORS = {};

  const ITALY_BOUNDS = [[6.5, 35.4], [18.7, 47.1]];
  const EUROPE_BOUNDS = [[-16, 26], [42, 67]];
  // MapLibre image source corner order: top-left, top-right, bottom-right, bottom-left.
  // terrain.jpg is pre-warped to Web Mercator over lon [-15,41], lat [27,66].
  const BASEMAP_TERRAIN_BOUNDS = [[-15, 66], [41, 66], [41, 27], [-15, 27]];
  const BASEMAP_ATTRIBUTION = "Natural Earth (pubblico dominio) — naturalearthdata.com";
  const ATTRIBUTION_SHORT = "Natural Earth (pubblico dominio) · Dati locali";
  const ATTRIBUTION_PMTILES_FALLBACK = "© OpenStreetMap contributors · Protomaps · Etichette Natural Earth (pubblico dominio) · Dati locali";

  let SEA_COLOR = "#d7e7e8";
  let LAND_NEUTRAL = "#f3efe4";
  let MISSING_COLOR = "#d8d4c8";
  let REFERRAL_COLOR = "#aebcd6";
  let NONE_COLOR = "#ebe7dc";
  let NO_VALUE_FILL = "#faf7f0";
  let NO_VALUE_STROKE = "#74847e";
  let FALLBACK_STATION_COLOR = "#9aa8a2";
  let BORDER_COLOR = "rgba(26, 62, 53, 0.34)";
  let ACCENT_CSS = "#bf4d33";
  let SENTINEL_COLOR = "#98a39f";
  let MISSING_POINT_COLOR = "#c6cec9";
  let OUTLINE_COLOR = "#ffffff";
  let UNCERTAINTY_RING_COLOR = "#c47a2b";
  let MOSAICO_CONVENTIONAL_RING = "#c47a2b";
  let MOSAICO_OUTSIDE_RING = "#6f4bb0";
  let WATER_BELOW_LOQ_FALLBACK = "#d99a4e";
  let WATER_NOT_DETERMINED_FALLBACK = "#8a9691";
  let WATER_OTHER_TEXT_FALLBACK = "#8b6bb8";
  let WATER_NO_SAMPLE_FALLBACK = "#d8d4c8";
  let WATER_MISSING_FALLBACK = "#b7c0bc";
  let CLUSTER_FILL = "#2c6a5a";
  let CLUSTER_STROKE = "#fffdf8";
  let HOVER_LINE_COLOR = "#15302a";

  const CLUSTER_NOTE = "I numeri nei cerchi raggruppati indicano il numero di stazioni o record raggruppati in questa vista, non la gravità dell'inquinamento.";
  const COVERAGE_NOTE = "Vista Copertura: conteggi neutri di stazioni/punti; i colori dei valori non sono mostrati.";
  const SCALE_CONTEXT_TEXT = "Valore comunale · il colore descrive l'intero comune, non singoli edifici o particelle.";
  const MOSAICO_CLUSTER_NOTE = "Composizione degli stati amministrativi documentati; non indica gravità, rischio o prevalenza.";
  const COVERAGE_CLUSTER_NOTE = "N elementi raggruppati in questa vista; conteggio neutro, non un valore ambientale o una gravità.";
  const CLUSTER_HIT_FILL = "rgba(0, 0, 0, 0)";
  const CLASS_VIZ_NOTE = "Classi di visualizzazione (quantili), non soglie.";
  const CLASS_VIZ_FIXED_NOTE = "Classi di visualizzazione (intervalli fissi), non soglie.";
  const CLASS_FIXED_NOTE = "Classi fisse per questo parametro o inquinante (confrontabili nel tempo solo a parità di parametro).";
  const LOCAL_LINK_NOTE = "Il link e l'immagine valgono solo su questa istanza locale di prova: non sono un indirizzo pubblico e non vanno diffusi.";
  const LOCAL_SHARE_NOTE = LOCAL_LINK_NOTE + " I dati restano interni e non pubblicabili.";
  const PUBLIC_LINK_NOTE = "Anteprima interna: il link usa l'indirizzo pubblico configurato per la futura piattaforma, ma i dati e l'immagine restano interni di prova e non pubblicabili: non vanno diffusi.";
  const PUBLIC_CARD_NOTE = "Anteprima interna — non pubblicabile";
  const EEA_CROSSWALK_NOTE = "Posizione provvisoria: coordinate dal registro GRINS tramite abbinamento per codice stazione candidato, non verificate da EEA";
  const MOSAICO_UNCERTAINTY_NOTE = "Posizioni convenzionali, fuori dal comune indicato o con comune non verificabile non sono ubicazioni precise verificate: nessuna correzione viene applicata.";

  const TERM_DISCLAIMER = "Termine presente nell'indice della fonte: non indica presenza, misura o superamento";
  const STATION_COUNT_NOTE = "celle giornaliere con valore numerico, non concentrazioni né superamenti";
  const REFERRAL_LABEL = "Rinvio ad aggregazione — valori non attribuiti";
  const NONE_LABEL = "Nessun record diretto";
  const NO_GEO_BANNER = "Questo indice non contiene dati geografici: i dati e le concentrazioni sono nei livelli dedicati";

  const BRAND_NAME = "CosaCiCirconda.it";
  const BRAND_ATTRIBUTION = "Powered by Environmental Data Hub";
  const INTERNAL_BADGE = "Dati interni di prova — non pubblicabili";
  const EEA_TIME_NOTE = "valori orari come riportati dalla fonte; nessuna media; sentinella -9999 esclusa; classe = visualizzazione, non soglia.";
  const SERIES_NO_AGG_NOTE = "Nessuna aggregazione: ogni valore è il dato grezzo del giorno selezionato.";
  const WATER_NO_AGG_NOTE = "Nessuna aggregazione tra campioni, date, matrici o parametri; i valori sotto limite restano categorie distinte e non sono mai mostrati come zero.";
  const MOSAICO_CAVEAT = "procedimento amministrativo, non sito unico né misura di severità; copertura non omogenea; coordinate convenzionali = SI indicate nel dettaglio.";
  const PUGLIA_NOTE = "I conteggi sono numero di analisi, non tasso di conformità; nessuna coordinata geografica; 2024/2025 solo registrazioni di prelievo escluse.";
  const EFSA_PERIOD_NOTE = "I dati EFSA coprono il 2024.";
  const EFSA_VOCAB_NOTE = "Etichette di parametri e alimenti dal vocabolario della fonte (FoodEx2 MTX 12.0 / SSD2); i diritti d'uso del vocabolario non sono ancora chiariti e le etichette non sono verificate sulla release 2024 (uso interno). Le traduzioni italiane label_it sono testo di interfaccia, non un'identità chimica approvata.";
  const EFSA_NO_SCALE_NOTE = "Solo conteggi di record come riportati dalla fonte: nessuna scala di concentrazione continua, nessuna stima di esposizione, rischio o conformità.";
  const EFSA_FOOD_INDEX_NOTE = "Vista per alimento: somma solo i primi 60 parametri inclusi (top-60) e le loro prime 12 categorie alimentari per parametro (top-12); non esaustiva dell'intero dataset.";
  const MOSAICO_CRS_NOTE = "Coordinate riconvertite in WGS84 dalla proiezione della fonte (EPSG:32632); le coordinate convenzionali e le date convenzionali 01/01/1970 sono segnalate nel dettaglio.";
  const WATER_CRS_NOTE = "Dove la fonte pubblica coordinate in una proiezione regionale (ad esempio EPSG:3003), i punti sono riconvertiti in WGS84; l'accuratezza resta quella della fonte.";
  const METHOD_QUEUE_NOTE = "La coda metodologica di 22 domande resta invariata: le questioni aperte su equivalenze, identità chimiche, unità e limiti non vengono risolte da questa interfaccia e richiedono revisione umana.";

  const GEO_KINDS = [
    "municipality_choropleth",
    "station_points",
    "station_variables",
    "air_eea_observations",
    "air_station_series",
    "water_sampling_points",
    "mosaico_points",
  ];
  const DYNAMIC_POINT_KINDS = [
    "air_eea_observations",
    "air_station_series",
    "water_sampling_points",
    "mosaico_points",
  ];
  const DASHBOARD_KINDS = ["non_geo_dashboard"];

  const HASH_KEYS = [
    "layer", "category", "lat", "lng", "zoom", "comune", "station", "point", "substance",
    "period", "terms_q", "terms_chip", "param", "time", "date", "year", "matrix", "status",
    "uncertainty", "view", "opacity", "explore", "food", "theme", "style", "discovery",
  ];

  const THEMATIC_BUILTIN_LAYER_IDS = [
    "municipalities-fill", "municipalities-line", "municipalities-hover", "municipalities-selected",
    "stations-cluster", "stations-circle", "stations-selected-halo", "stations-selected", "stations-hit",
  ];

  const LAYER_DEFAULT_FILES = {
    "aria-eea": { geometry_file: "aria_eea.geojson" },
    "aria-fvg": { geometry_file: "aria_fvg.geojson" },
    "aria-puglia": { geometry_file: "aria_puglia.geojson" },
    "acqua-pfas-veneto": { geometry_file: "acqua_veneto_pfas.geojson", data_file: "acqua_veneto_pfas.json" },
    "acqua-veneto-fiumi": { geometry_file: "acqua_veneto_fiumi.geojson", data_file: "acqua_veneto_fiumi.json" },
    "acqua-veneto-laghi": { geometry_file: "acqua_veneto_laghi.geojson", data_file: "acqua_veneto_laghi.json" },
    "acqua-fvg-sotterranee": { geometry_file: "acqua_fvg_sotterranee.geojson", data_file: "acqua_fvg_sotterranee.json" },
    "acqua-fvg-superficiali": { geometry_file: "acqua_fvg_superficiali.geojson", data_file: "acqua_fvg_superficiali.json" },
    "acqua-lombardia": { geometry_file: "acqua_lombardia.geojson", data_file: "acqua_lombardia.json" },
    "acqua-puglia-potabile": { data_file: "acqua_puglia_potabile.json" },
    "cibo-contaminanti-efsa": { data_file: "cibo_efsa_chimici.json" },
    "cibo-pesticidi-efsa": { data_file: "cibo_efsa_pesticidi.json" },
    "siti-mosaico": { geometry_file: "mosaico.geojson", data_file: "mosaico.json" },
  };

  const LAYER_LABEL_FALLBACKS = {
    "suolo-consumo": "Consumo di suolo",
    "suolo-rifiuti": "Rifiuti urbani",
    "aria-eea": "Qualità dell'aria — osservazioni EEA",
    "aria-fvg": "Qualità dell'aria — serie giornaliere FVG",
    "aria-puglia": "Qualità dell'aria — serie giornaliere Puglia",
    "aria-stazioni": "Stazioni di monitoraggio GRINS",
    "aria-variabili": "Variabili AQ per stazione",
    "acqua-pfas-veneto": "PFAS nelle acque del Veneto",
    "acqua-veneto-fiumi": "Pesticidi nei fiumi del Veneto",
    "acqua-veneto-laghi": "Pesticidi nei laghi del Veneto",
    "acqua-fvg-sotterranee": "Acque sotterranee FVG",
    "acqua-fvg-superficiali": "Acque superficiali FVG",
    "acqua-lombardia": "Acque sotterranee Lombardia",
    "acqua-puglia-potabile": "Acqua potabile in Puglia",
    "acqua-indice": "Indice termini Acqua",
    "cibo-contaminanti-efsa": "Contaminanti chimici negli alimenti (EFSA)",
    "cibo-pesticidi-efsa": "Residui di pesticidi negli alimenti (EFSA)",
    "cibo-indice": "Indice termini Cibo",
    "siti-mosaico": "Siti contaminati — procedimenti MOSAICO",
  };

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
    aria: "Stazioni e osservazioni dell'aria, come riportate dalle fonti.",
    acqua: "Punti di campionamento e parametri delle acque, senza aggregazioni.",
    cibo: "Contaminanti e residui negli alimenti: solo conteggi, senza mappa.",
    siti: "Procedimenti amministrativi di bonifica (MOSAICO), non siti unici.",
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
    withheld: "dato non pubblicato",
    internal_only: "uso interno",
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

  const STATUS_LABELS_PLAIN = {
    VAL: "Valore quantificato dalla fonte",
    LOQ: "Sotto il limite di quantificazione (fonte)",
    CCB: "Esito della fonte (CCB)",
    LOD: "Sotto il limite di rilevabilità (fonte)",
    BIN: "Esito binario della fonte",
    numeric: "Valore numerico",
    below_limit: "Sotto il limite",
    qualitative: "Esito qualitativo",
    missing: "Dato mancante",
  };

  const OUTCOME_LABELS_PLAIN = {
    Conforme: "Conforme (come dichiarato dalla fonte)",
    "Non conforme": "Non conforme (come dichiarato dalla fonte)",
    missing: "Dato mancante",
  };

  const STATUS_LEGEND_FALLBACK = [
    { id: "numeric", label: "valore numerico riportato dalla fonte", color: "#1c5c49" },
    { id: "below_loq", label: "sotto limite di quantificazione (< ...), non zero", color: "#d99a4e" },
    { id: "not_determined", label: "non determinato (-), anello grigio", color: "#8a9691" },
    { id: "other_text", label: "altro esito testuale della fonte, anello viola", color: "#8b6bb8" },
    { id: "no_sample", label: "nessun campione nell'anno selezionato", color: "#d8d4c8" },
    { id: "missing", label: "nessun valore nella riga", color: "#b7c0bc" },
  ];

  const DISCOVERY_FALLBACK = [
    {
      id: "pfas-veneto",
      question: "Dove vengono rilevati i PFAS?",
      coverage: "Solo Veneto",
      period: "2013–2026",
      context: "Campioni di acque superficiali, sotterranee e sorgenti in Veneto; nessuna copertura nazionale e nessuna aggregazione tra matrici.",
      shortContext: "Solo Veneto; campioni e somme riportati dalla fonte; < LOQ e (-) distinti, mai zero; non un censimento della contaminazione.",
      layer: "acqua-pfas-veneto",
      category: "acqua",
      selectors: { param: "somma4", matrix: "SOTTERRANEE", year: "2025" },
    },
    {
      id: "pm10-fvg",
      question: "Com'è cambiata la qualità dell'aria in Friuli-Venezia Giulia?",
      coverage: "Friuli-Venezia Giulia",
      period: "2005–2026",
      context: "Serie giornaliere grezze delle stazioni ARPA FVG selezionate; nessuna media e nessuna copertura nazionale.",
      shortContext: "Solo Friuli-Venezia Giulia; valori giornalieri grezzi, nessuna media; i giorni mancanti non vengono interpolati.",
      layer: "aria-fvg",
      category: "aria",
      selectors: { param: "pm10" },
    },
    {
      id: "mosaico",
      question: "Dove si trovano i siti contaminati?",
      coverage: "Italia (copertura dichiarata non omogenea)",
      period: "procedimenti 2024",
      context: "Procedimenti amministrativi MOSAICO, non siti unici né misure di severità; posizioni convenzionali o fuori dal comune indicato restano segnalate.",
      shortContext: "Procedimenti amministrativi, non siti unici né misure di gravità; alcune posizioni sono convenzionali o incerte.",
      layer: "siti-mosaico",
      category: "siti",
      selectors: { status: "all", uncertainty: "all" },
    },
    {
      id: "consumo-suolo",
      question: "Quanto territorio abbiamo consumato?",
      coverage: "Italia, comune per comune",
      period: "2025",
      context: "Consumo di suolo comunale come riportato dalla fonte; il colore rappresenta classi di visualizzazione, non un giudizio.",
      shortContext: "Italia comune per comune; classi di visualizzazione, non soglie; abbinamento al codice comunale non ancora verificato.",
      layer: "suolo-consumo",
      category: "suolo",
      selectors: {},
    },
    {
      id: "puglia-potabile",
      question: "Cosa sappiamo dell'acqua che beviamo?",
      coverage: "Solo Puglia (2023)",
      period: "2023",
      context: "Conteggi di analisi delle acque potabili pugliesi, senza coordinate geografiche; non sono tassi di conformità e 2024/2025 sono esclusi.",
      shortContext: "Solo Puglia 2023; conteggi di analisi, non tassi di conformità; nessuna geografia dei punti di prelievo.",
      layer: "acqua-puglia-potabile",
      category: "acqua",
      selectors: {},
    },
    {
      id: "eea-aria",
      question: "Che aria c'era in Italia a gennaio 2024?",
      coverage: "Italia, stazioni EEA abbinate",
      period: "gennaio 2024, ora selezionata",
      context: "Osservazioni orarie grezze EEA per una singola ora e un inquinante; posizione delle stazioni provvisoria tramite abbinamento candidato.",
      shortContext: "Italia; valori orari grezzi, nessuna media; posizioni delle stazioni provvisorie (abbinamento candidato).",
      layer: "aria-eea",
      category: "aria",
      selectors: { param: "no2", time: "2024-01-15T12:00:00" },
    },
  ];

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
    mapLayer: HOME_LAYER,
    layer: HOME_LAYER,
    category: HOME_CATEGORY,
    substance: "no2",
    param: null,
    time: null,
    date: null,
    year: null,
    matrix: null,
    status: "all",
    uncertainty: "all",
    opacity: 1,
    vizMode: "thematic",
    explore: "parameter",
    food: null,
    discovery: null,
    theme: "auto",
    style: "atlas",
    selectedMunicipality: null,
    selectedStation: null,
    selectedPointId: null,
    selectedPointLayer: null,
    pointCandidates: [],
    pointCandidatesLayer: null,
    termsQuery: "",
    termsChip: null,
    termsLimit: 40,
    previousGeoLayer: HOME_LAYER,
    lastLayers: {},
    layerState: {},
    mapTouched: false,
    initialHash: {},
    fallbackLat: 42.2,
    fallbackLng: 12.55,
    fallbackZoom: 4.7,
  };

  let meta = null;
  let municipalitiesGeo = null;
  let stationsGeo = null;
  let termsDataLoaded = null;
  let atlas = null;

  let municipalitiesPromise = null;
  let stationsPromise = null;
  let termsPromise = null;
  let atlasPromise = null;

  let map = null;
  let mapReady = false;
  let fallbackCanvas = null;
  let fallbackCtx = null;
  let muniByCode = new Map();
  let stationByCode = new Map();
  let muniSearchIndex = [];
  let termEntries = [];
  let searchSubstances = [];
  let discoveryEntries = [];
  let activeDiscoveryEntry = null;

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
  const DARK_QUERY = "(prefers-color-scheme: dark)";
  const MOBILE_QUERY = "(max-width: 768px)";
  let mqMobile = null;
  let mqReduced = null;
  let mqDark = null;

  const jsonCache = new Map();
  const layerRuntime = new Map();
  const syntheticLayers = new Map();
  const dashboardCache = new Map();
  const efsaFoodIndexCache = new WeakMap();
  let applySeq = 0;
  let stationsMapMode = "thematic";
  let selectorRefreshRaf = 0;
  let basemapSources = null;
  let appConfig = null;
  let configuredPublicBase = "";
  let basemapLoadStarted = false;
  let basemapMode = "natural-earth";
  let pmtilesConfig = null;
  let pmtilesFailed = false;
  let attributionControl = null;
  let clusterBadgesRaf = 0;
  let neBasemapData = null;
  let neInstalled = false;
  let appStatusTimer = null;
  let shareCardRendered = null;
  let shareRenderSeq = 0;
  let shareSymbolReady = null;
  let activeThemePreference = "auto";
  let activeStylePreference = "atlas";
  const THEME_STORAGE_KEY = "terra.theme";
  const STYLE_STORAGE_KEY = "terra.style";

  const SVG_NS = "http:" + "//www.w3.org/2000/svg";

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
    return mqMobile ? mqMobile.matches : window.innerWidth <= 768;
  }

  function isCompactViewport() {
    if (isMobile()) return true;
    return window.innerWidth <= 900 && window.innerHeight <= 520 &&
      window.matchMedia("(orientation: landscape)").matches;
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
      numberFormats.set(key, new Intl.NumberFormat("it-IT", { maximumFractionDigits: digits, minimumFractionDigits: 0, useGrouping: true }));
    }
    return numberFormats.get(key).format(value);
  }

  function capitalise(text) {
    const s = String(text || "");
    if (!s) return s;
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  function prettyUnit(unit) {
    return String(unit === null || unit === undefined ? "" : unit)
      .replace(/\bug\/m3\b/g, "\u00b5g/m\u00b3")
      .replace(/\bmg\/m3\b/g, "mg/m\u00b3")
      .replace(/\bm3\b/g, "m\u00b3")
      .replace(/\bug\//g, "\u00b5g/");
  }

  function formatUnitValue(value, unit, digits) {
    const n = numOrNull(value);
    if (n === null) return null;
    const num = fmtNum(n, typeof digits === "number" ? digits : 3);
    if (num === null) return null;
    const u = prettyUnit(unit);
    return u ? num + " " + u : num;
  }

  function parseDateParts(value) {
    const s = String(value === null || value === undefined ? "" : value);
    const m = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?/.exec(s);
    if (!m) return null;
    return {
      y: Number(m[1]),
      mo: Number(m[2]) - 1,
      d: Number(m[3]),
      hh: m[4] ? Number(m[4]) : 0,
      mm: m[5] ? Number(m[5]) : 0,
      ss: m[6] ? Number(m[6]) : 0,
    };
  }

  function dateFromIso(value) {
    const p = parseDateParts(value);
    if (!p) return null;
    const dt = new Date(p.y, p.mo, p.d, p.hh, p.mm, p.ss);
    return Number.isFinite(dt.getTime()) ? dt : null;
  }

  const dateFormatters = new Map();
  function intlDate(opts, value) {
    const dt = dateFromIso(value);
    if (!dt) return value === null || value === undefined ? "" : String(value);
    const key = JSON.stringify(opts);
    if (!dateFormatters.has(key)) {
      dateFormatters.set(key, new Intl.DateTimeFormat("it-IT", opts));
    }
    return dateFormatters.get(key).format(dt);
  }

  function formatItDate(value) {
    return intlDate({ day: "numeric", month: "short", year: "numeric" }, value);
  }

  function formatItDateShort(value) {
    return intlDate({ day: "numeric", month: "short" }, value);
  }

  function formatItDateTime(value) {
    return intlDate({ day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }, value);
  }

  function formatItDateTimeShort(value) {
    return intlDate({ day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }, value);
  }

  function formatItMonthShort(monthIndex) {
    const dt = new Date(2024, monthIndex, 1);
    return new Intl.DateTimeFormat("it-IT", { month: "short" }).format(dt);
  }

  function pad2(n) {
    return n < 10 ? "0" + n : String(n);
  }

  function isoDateFromParts(y, mo, d) {
    return String(y) + "-" + pad2(mo + 1) + "-" + pad2(d);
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

  function sortedClasses(classes) {
    return (Array.isArray(classes) ? classes : []).filter(function (c) {
      return c && typeof c === "object";
    }).slice().sort(function (a, b) {
      const am = a.min !== null && a.min !== undefined && Number.isFinite(Number(a.min)) ? Number(a.min) : -Infinity;
      const bm = b.min !== null && b.min !== undefined && Number.isFinite(Number(b.min)) ? Number(b.min) : -Infinity;
      return am - bm;
    });
  }

  function classIndexForValue(value, classes) {
    const n = numOrNull(value);
    if (n === null) return -1;
    const sorted = sortedClasses(classes);
    for (let i = 0; i < sorted.length; i++) {
      const c = sorted[i];
      const min = c.min === null || c.min === undefined || c.min === "" ? null : Number(c.min);
      const max = c.max === null || c.max === undefined || c.max === "" ? null : Number(c.max);
      const okMin = min === null || !Number.isFinite(min) || n >= min;
      const okMax = max === null || !Number.isFinite(max) || n <= max;
      if (okMin && okMax) return i;
    }
    return -1;
  }

  function classColorForValue(value, classes) {
    const n = numOrNull(value);
    if (n === null) return null;
    const sorted = sortedClasses(classes);
    const idx = classIndexForValue(n, sorted);
    if (idx >= 0 && sorted[idx] && sorted[idx].color) return sorted[idx].color;
    return null;
  }

  function classForValue(value, classes) {
    const sorted = sortedClasses(classes);
    const idx = classIndexForValue(value, sorted);
    if (idx >= 0) return sorted[idx];
    return null;
  }

  function rangeLabel(c) {
    const min = c && c.min !== null && c.min !== undefined && c.min !== "" ? fmtNum(Number(c.min), 3) : null;
    const max = c && c.max !== null && c.max !== undefined && c.max !== "" ? fmtNum(Number(c.max), 3) : null;
    if (min !== null && max !== null) return min + "–" + max;
    if (max !== null) return "≤ " + max;
    if (min !== null) return "≥ " + min;
    return "Valore";
  }

  function classLegendRawLabel(c) {
    if (!c) return "";
    if (c.label) return String(c.label);
    return rangeLabel(c);
  }

  function simplifyClassLabel(label) {
    const raw = String(label === null || label === undefined ? "" : label);
    if (!raw) return raw;
    return raw.replace(/-?\d+[.,]\d{3,}/g, function (token) {
      const n = Number(token.replace(",", "."));
      if (!Number.isFinite(n)) return token;
      try {
        return new Intl.NumberFormat("it-IT", { maximumFractionDigits: 2, minimumFractionDigits: 0 }).format(n);
      } catch (err) {
        return token;
      }
    });
  }

  function classLegendLabel(c) {
    return simplifyClassLabel(classLegendRawLabel(c));
  }

  function classVizNote(layer) {
    if (layer && (layer.kind === "municipality_choropleth" || layer.kind === "station_variables")) {
      return CLASS_VIZ_FIXED_NOTE;
    }
    return CLASS_VIZ_NOTE;
  }

  function clampOpacity(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return 1;
    return Math.min(1, Math.max(0.35, Math.round(n * 100) / 100));
  }

  function plainItalian(text) {
    return String(text === null || text === undefined ? "" : text)
      .replace(/join\s+lessicale\s+candidato/gi, "abbinamento per codice comunale non ancora verificato")
      .replace(/join\s+lessicale/gi, "abbinamento per codice comunale")
      .replace(/candidato\s+lessicale/gi, "abbinamento per codice non ancora verificato")
      .replace(/incrocio\s+candidato/gi, "abbinamento provvisorio")
      .replace(/abbinamento\s+candidato/gi, "abbinamento provvisorio")
      .replace(/\bvintage\b/gi, "data di riferimento")
      .replace(/classi\s+cromatiche/gi, "classi di colore");
  }

  function plainQualification(layer) {
    if (!layer) return "";
    const raw = layer.caveat_short ? String(layer.caveat_short) : (layer.caveat ? String(layer.caveat) : "");
    return sanitizePrimaryCopy(raw);
  }

  function safeString(value) {
    if (value === null || value === undefined) return "";
    return String(value);
  }

  function boolLabel(value) {
    if (value === true) return "Sì";
    if (value === false) return "No";
    return "—";
  }

  /* ------------------------------------------------------------------ */
  /* Layer / category helpers                                            */
  /* ------------------------------------------------------------------ */

  function categoryById(id) {
    const categories = getCategories();
    return categories.find(function (c) { return c && c.id === id; }) || null;
  }

  function categoryLabelFallback(id) {
    const labels = { suolo: "Suolo", aria: "Aria", acqua: "Acqua", cibo: "Cibo", siti: "Siti contaminati", industrie: "Industrie" };
    return labels[id] || capitalise(String(id || ""));
  }

  function categoryShortLabelFallback(id) {
    if (id === "siti") return "Siti";
    if (id === "industrie") return "Industrie";
    return categoryLabelFallback(id);
  }

  function categoryLabelOf(id) {
    const c = categoryById(id);
    return c && c.label ? c.label : categoryLabelFallback(id);
  }

  function getCategories() {
    if (!meta) return [];
    if (Array.isArray(meta.categories) && meta.categories.length) {
      const out = [];
      const seen = new Set();
      for (const raw of meta.categories) {
        if (!raw) continue;
        const id = raw.id !== undefined && raw.id !== null ? String(raw.id) : "";
        if (!id || seen.has(id)) continue;
        seen.add(id);
        const label = raw.label ? String(raw.label) : categoryLabelFallback(id);
        out.push({
          id: id,
          label: label,
          short_label: raw.short_label ? String(raw.short_label) : categoryShortLabelFallback(id),
          default_layer: raw.default_layer ? String(raw.default_layer) : null,
        });
      }
      if (out.length) return out;
    }
    const order = ["suolo", "aria", "acqua", "cibo", "siti", "industrie"];
    const byCat = new Map();
    for (const layerId of Object.keys(meta.layers || {})) {
      const layer = meta.layers[layerId];
      if (!layer || !layer.category) continue;
      const cid = String(layer.category);
      if (!byCat.has(cid)) byCat.set(cid, layerId);
    }
    const ids = order.filter(function (id) { return byCat.has(id); }).concat(
      Array.from(byCat.keys()).filter(function (id) { return order.indexOf(id) === -1; })
    );
    return ids.map(function (id) {
      return { id: id, label: categoryLabelFallback(id), short_label: categoryShortLabelFallback(id), default_layer: byCat.get(id) || null };
    });
  }

  function guessCategoryForLayer(layerId) {
    const id = String(layerId || "");
    if (id.indexOf("suolo") === 0) return "suolo";
    if (id.indexOf("aria") === 0) return "aria";
    if (id.indexOf("acqua") === 0) return "acqua";
    if (id.indexOf("cibo") === 0) return "cibo";
    if (id.indexOf("siti") === 0 || id.indexOf("mosaico") !== -1) return "siti";
    return "suolo";
  }

  function fallbackLayerLabel(layerId) {
    if (Object.prototype.hasOwnProperty.call(LAYER_LABEL_FALLBACKS, layerId)) return LAYER_LABEL_FALLBACKS[layerId];
    return capitalise(String(layerId || "").replace(/[-_]+/g, " "));
  }

  function getSyntheticLayer(layerId, categoryId) {
    const id = String(layerId || "");
    if (syntheticLayers.has(id)) return syntheticLayers.get(id);
    const cat = categoryId || guessCategoryForLayer(id);
    const layer = {
      id: id,
      category: cat,
      kind: "unavailable",
      available: false,
      missing_from_release: true,
      label: fallbackLayerLabel(id),
      short_label: fallbackLayerLabel(id),
      description: "Questo livello non è presente nel rilascio dati locale. La mappa mostra solo la mappa di base e non vengono inventati valori.",
      period: "",
      period_label: "",
      unit: "",
      source: "",
      source_short: "",
      caveat: "Livello non disponibile nel rilascio dati locale.",
      limitations: ["Il file o i metadati di questo livello non sono presenti nel servizio dati locale."],
      missing_requirements: ["Dati del livello non presenti nel rilascio locale."],
      classes: [],
      provenance: [],
      license: null,
    };
    syntheticLayers.set(id, layer);
    return layer;
  }

  function getLayer(layerId) {
    if (!meta || !meta.layers) return null;
    if (Object.prototype.hasOwnProperty.call(meta.layers, layerId) && meta.layers[layerId]) return meta.layers[layerId];
    return null;
  }

  function getDisplayLayer(layerId) {
    const known = getLayer(layerId);
    if (known) return known;
    if (!layerId) return null;
    return getSyntheticLayer(layerId, guessCategoryForLayer(layerId));
  }

  function currentLayer() {
    return getDisplayLayer(state.layer);
  }

  function isUnavailableLayer(layer) {
    return !!layer && (layer.kind === "unavailable" || layer.missing_from_release === true || layer.available === false);
  }

  function isGeographicLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && GEO_KINDS.indexOf(layer.kind) !== -1;
  }

  function isDashboardLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && DASHBOARD_KINDS.indexOf(layer.kind) !== -1;
  }

  function isDynamicPointLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && DYNAMIC_POINT_KINDS.indexOf(layer.kind) !== -1;
  }

  function isChoroplethLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && layer.kind === "municipality_choropleth";
  }

  function isStationsLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && (layer.kind === "station_points" || layer.kind === "station_variables");
  }

  function isStationVariablesLayer(layer) {
    return !!layer && !isUnavailableLayer(layer) && layer.kind === "station_variables";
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

  function defaultFileFor(layer, layerId, key) {
    if (layer && layer[key]) return String(layer[key]);
    const defs = LAYER_DEFAULT_FILES[layerId] || (layer && layer.id ? LAYER_DEFAULT_FILES[layer.id] : null);
    return defs && defs[key] ? String(defs[key]) : null;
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
    if (layer.unit) return prettyUnit(layer.unit);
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

  function selectorDef(layer, id) {
    if (!layer || !Array.isArray(layer.selectors)) return null;
    return layer.selectors.find(function (s) { return s && s.id === id; }) || null;
  }

  function selectorDefault(layer, id) {
    const sel = selectorDef(layer, id);
    if (!sel || sel.default === null || sel.default === undefined) return null;
    return sel.default;
  }

  function selectorOptionList(sel) {
    if (!sel || !Array.isArray(sel.options)) return [];
    return sel.options.map(function (opt) {
      if (opt && typeof opt === "object") {
        const value = opt.value !== undefined && opt.value !== null ? String(opt.value) : String(opt.id !== undefined ? opt.id : "");
        const label = opt.label !== undefined && opt.label !== null ? String(opt.label) : value;
        return { value: value, label: label };
      }
      return { value: String(opt), label: String(opt) };
    }).filter(function (o) { return o.value !== ""; });
  }

  function pollDefaultPollutant(layer) {
    if (!layer) return null;
    if (layer.default_pollutant) return String(layer.default_pollutant);
    const sel = selectorDef(layer, "pollutant");
    if (sel && sel.default !== undefined && sel.default !== null) return String(sel.default);
    if (Array.isArray(layer.pollutants) && layer.pollutants.length && layer.pollutants[0]) return String(layer.pollutants[0].id);
    return null;
  }

  function waterYearFromLayer(layer) {
    if (!layer) return null;
    if (layer.default_year !== undefined && layer.default_year !== null && layer.default_year !== "") return String(layer.default_year);
    const sel = selectorDef(layer, "year");
    if (sel && sel.default !== undefined && sel.default !== null && sel.default !== "") return String(sel.default);
    if (layer.year !== undefined && layer.year !== null && layer.year !== "") return String(layer.year);
    const periodText = [layer.period, layer.period_label].filter(Boolean).join(" ");
    const m = /\b((?:19|20)\d{2})\b/.exec(periodText);
    if (m) return m[1];
    return null;
  }

  function defaultSelectorsFor(layer) {
    const kind = layer && layer.kind ? layer.kind : "";
    const out = { param: null, time: null, date: null, year: null, matrix: null, status: "all", uncertainty: "all", opacity: 1, vizMode: "thematic", explore: "parameter", food: null };
    if (kind === "air_eea_observations") {
      out.param = pollDefaultPollutant(layer);
      out.time = layer.default_time || selectorDefault(layer, "time") || null;
    } else if (kind === "air_station_series") {
      out.param = pollDefaultPollutant(layer);
      out.date = layer.default_date || selectorDefault(layer, "date") || null;
    } else if (kind === "water_sampling_points") {
      out.param = layer.default_parameter || selectorDefault(layer, "parameter") || (Array.isArray(layer.parameters) && layer.parameters[0] ? String(layer.parameters[0].id || layer.parameters[0].value) : null);
      const yearSel = selectorDef(layer, "year");
      out.year = waterYearFromLayer(layer);
      if (yearSel) {
        const opts = selectorOptionList(yearSel);
        if (out.year && opts.length && !opts.some(function (o) { return o.value === String(out.year); })) {
          out.year = selectorDefault(layer, "year") || opts[opts.length - 1].value;
        }
      }
      const matrixSel = selectorDef(layer, "matrix");
      if (matrixSel) out.matrix = layer.default_matrix || selectorDefault(layer, "matrix") || (selectorOptionList(matrixSel)[0] ? selectorOptionList(matrixSel)[0].value : null);
      else out.matrix = null;
    } else if (kind === "mosaico_points") {
      out.status = selectorDefault(layer, "status") || (layer.default_status !== undefined && layer.default_status !== null ? String(layer.default_status) : "all");
      out.uncertainty = selectorDefault(layer, "uncertainty") || "all";
    } else if (kind === "non_geo_dashboard") {
      out.param = selectorDefault(layer, "parameter") || selectorDefault(layer, "pollutant") || null;
      if (!out.param) {
        const sel = selectorDef(layer, "parameter") || selectorDef(layer, "pollutant");
        const opts = selectorOptionList(sel);
        if (opts.length) out.param = opts[0].value;
      }
    }
    return out;
  }

  function saveLayerState(layerId) {
    if (!layerId) return;
    state.layerState[layerId] = {
      param: state.param,
      time: state.time,
      date: state.date,
      year: state.year,
      matrix: state.matrix,
      status: state.status,
      uncertainty: state.uncertainty,
      opacity: state.opacity,
      vizMode: state.vizMode,
      explore: state.explore,
      food: state.food,
    };
  }

  function applySelectorsForLayer(layer, layerId, fromHash) {
    const h = state.initialHash || {};
    const saved = state.layerState && state.layerState[layerId] ? state.layerState[layerId] : null;
    const defs = defaultSelectorsFor(layer);
    const pick = function (key) {
      if (fromHash && typeof h[key] === "string" && h[key] !== "") return h[key];
      if (saved && saved[key] !== undefined && saved[key] !== null && saved[key] !== "") return saved[key];
      return defs[key];
    };
    state.param = pick("param");
    state.time = pick("time");
    state.date = pick("date");
    state.year = pick("year");
    state.matrix = pick("matrix");
    if (layerId === HOME_LAYER && Object.keys(HOME_SELECTORS).length) {
      if (!(saved && saved.param) && !(fromHash && h.param)) state.param = HOME_SELECTORS.param;
      if (!(saved && saved.time) && !(fromHash && h.time)) state.time = HOME_SELECTORS.time;
    }
    if (layer && layer.kind === "mosaico_points") {
      state.status = pick("status") || "all";
      state.uncertainty = pick("uncertainty") || "all";
    } else {
      state.uncertainty = "all";
      if (fromHash && typeof h.status === "string" && h.status) state.status = h.status;
      else if (saved && saved.status) state.status = saved.status;
      else state.status = defs.status || "all";
    }
    const opacityRaw = fromHash && typeof h.opacity === "string" && h.opacity !== ""
      ? h.opacity
      : (saved && saved.opacity !== undefined && saved.opacity !== null ? saved.opacity : defs.opacity);
    state.opacity = clampOpacity(opacityRaw);
    if (fromHash) {
      state.vizMode = h.view === "coverage" ? "coverage" : "thematic";
    } else {
      state.vizMode = saved && saved.vizMode === "coverage" ? "coverage" : "thematic";
    }
    if (fromHash) {
      if (h.explore === "food") state.explore = "food";
      else if (h.explore === "parameter") state.explore = "parameter";
      else state.explore = saved && saved.explore === "food" ? "food" : "parameter";
      if (h.explore === "food") state.food = typeof h.food === "string" && h.food ? h.food : ((saved && saved.food) || null);
      else state.food = (saved && saved.food) || null;
    } else {
      state.explore = saved && saved.explore === "food" ? "food" : "parameter";
      state.food = (saved && saved.food) || null;
    }
    saveLayerState(layerId);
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
    const labelMap = { no2: "NO₂", pm10: "PM10", pm25: "PM2.5", o3: "O₃", co: "CO", so2: "SO₂", nh3: "NH₃", no: "NO" };
    const key = normId(s.id);
    if (labelMap[key]) return labelMap[key];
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
    mqDark = window.matchMedia(DARK_QUERY);
    initThemeAndStylePreference();
    bindStaticEvents();
    syncLayerSheetAria();
    setLegendCollapsed(isCompactViewport());
    window.requestAnimationFrame(syncDiscoveryOverflow);
    if (document.fonts && document.fonts.ready && typeof document.fonts.ready.then === "function") {
      document.fonts.ready.then(function () {
        syncDiscoveryOverflow();
        if (isMobile()) scrollActiveLayerIntoView();
      });
    }
    loadAll();
  }

  function cacheDom() {
    const ids = [
      "skip-link", "map", "map-labels", "cluster-badges", "map-tooltip", "scale-context", "loading-overlay", "loading-text",
      "error-overlay", "error-message", "retry-button",
      "topbar", "brand-home", "search-wrap", "search-toggle", "search-panel", "search-input", "search-close", "search-results",
      "theme-toggle", "layers-fab", "layers-fab-label", "open-info", "open-share",
      "category-strip", "category-strip-inner", "discovery-strip", "discovery-strip-inner",
      "discovery-context", "discovery-context-title", "discovery-context-meta", "discovery-context-text", "discovery-context-close",
      "app-status",
      "legend-card", "legend-category", "legend-period", "legend-title", "legend-layers", "legend-toggle", "legend-body",
      "legend-context", "legend-unit", "legend-mode", "legend-note", "legend-uncertainty", "legend-items", "legend-status-items",
      "filter-details", "layer-selectors", "legend-method", "legend-method-body", "layer-status", "legend-source", "legend-caveat", "legend-caveat-text",
      "explorer-panel", "panel-grab", "panel-close",
      "layers-view", "layers-title", "layers-subtitle", "layer-options",
      "substance-block", "substance-label", "substance-chips", "layer-callout", "layer-context-note", "layer-description",
      "layer-disclaimer", "open-dashboard-btn", "layer-notes",
      "terms-view", "terms-eyebrow", "terms-title", "terms-subtitle", "terms-missing-details", "terms-missing-list",
      "terms-search", "terms-search-clear", "terms-chips-label", "terms-chips", "terms-chips-hint", "terms-air-label", "terms-air-chips",
      "terms-count", "terms-reset", "terms-results", "terms-more",
      "unavailable-view", "unavailable-eyebrow", "unavailable-title", "unavailable-sub", "unavailable-requirements",
      "unavailable-extra", "unavailable-info-btn",
      "dashboard-panel", "dashboard-grab", "dashboard-eyebrow", "dashboard-title", "dashboard-meta", "dashboard-close",
      "dashboard-badge", "dashboard-caveat", "dashboard-selectors", "dashboard-content",
      "detail-panel", "detail-grab", "detail-eyebrow", "detail-title", "detail-sub", "detail-close", "detail-body",
      "modal-backdrop", "info-modal", "info-title", "info-status-title", "info-status-text", "info-counts",
      "info-boundary-note", "info-geometry-note", "info-basemap-attribution", "info-sources-dynamic", "info-basemap-dynamic",
      "info-limitations-dynamic", "info-vocab-dynamic", "info-technical-status", "info-missing", "info-method-dynamic",
      "info-glossary-intro", "info-substances", "info-glossary-sources", "style-select", "info-atlas",
      "share-modal", "share-card", "share-image", "share-card-title", "share-card-subtitle", "share-card-selectors",
      "share-card-metric", "share-card-layer", "share-card-period", "share-card-source", "share-card-caveat",
      "share-card-disclaimer", "share-url", "share-copy", "share-local-note", "share-download", "share-native", "toast",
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

  function loadCachedJson(url) {
    if (jsonCache.has(url)) return jsonCache.get(url);
    const promise = fetchJson(url).catch(function (err) {
      jsonCache.delete(url);
      throw err;
    });
    jsonCache.set(url, promise);
    return promise;
  }

  function dataUrl(file) {
    const raw = safeString(file).trim();
    if (!raw) return "";
    if (raw.charAt(0) === "/") {
      if (raw.indexOf("/data/") === 0) return raw;
      return "/data/" + raw.replace(/^\/+/, "");
    }
    return "/data/" + raw.replace(/^\.?\//, "");
  }

  /* ------------------------------------------------------------------ */
  /* Theme, style, status helpers                                        */
  /* ------------------------------------------------------------------ */

  function safeStorageGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function safeStorageSet(key, value) {
    try {
      if (value === null || value === undefined) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, String(value));
    } catch (err) {
      /* storage unavailable: preference remains in memory */
    }
  }

  function resolvedTheme() {
    const attr = document.documentElement.getAttribute("data-theme");
    if (attr === "dark" || attr === "light") return attr;
    return mqDark ? (mqDark.matches ? "dark" : "light") : (window.matchMedia(DARK_QUERY).matches ? "dark" : "light");
  }

  function currentStyleName() {
    return document.documentElement.getAttribute("data-style") === "contrast" ? "contrast" : "atlas";
  }

  function applyMapThemeColors() {
    const carto = window.TerraCartography;
    if (!carto || typeof carto.getMapPalette !== "function") return;
    const p = carto.getMapPalette(resolvedTheme(), currentStyleName());
    SEA_COLOR = p.sea;
    LAND_NEUTRAL = p.land;
    MISSING_COLOR = p.missing;
    REFERRAL_COLOR = p.referral;
    NONE_COLOR = p.none;
    NO_VALUE_FILL = p.noValueFill;
    NO_VALUE_STROKE = p.noValueStroke;
    FALLBACK_STATION_COLOR = p.fallbackStation;
    BORDER_COLOR = p.border;
    ACCENT_CSS = p.selectedLine;
    SENTINEL_COLOR = p.sentinel;
    MISSING_POINT_COLOR = p.missingPoint;
    OUTLINE_COLOR = p.outline;
    UNCERTAINTY_RING_COLOR = p.uncertaintyRing;
    MOSAICO_CONVENTIONAL_RING = p.mosaicoConventionalRing;
    MOSAICO_OUTSIDE_RING = p.mosaicoOutsideRing;
    WATER_BELOW_LOQ_FALLBACK = p.waterBelowLoq;
    WATER_NOT_DETERMINED_FALLBACK = p.waterNotDetermined;
    WATER_OTHER_TEXT_FALLBACK = p.waterOtherText;
    WATER_NO_SAMPLE_FALLBACK = p.waterNoSample;
    WATER_MISSING_FALLBACK = p.waterMissing;
    CLUSTER_FILL = p.clusterFill;
    CLUSTER_STROKE = p.clusterStroke;
    HOVER_LINE_COLOR = p.hoverLine;
  }

  function initThemeAndStylePreference() {
    const h = parseHash();
    let theme = h.theme === "dark" || h.theme === "light" ? h.theme : safeStorageGet(THEME_STORAGE_KEY);
    if (theme !== "dark" && theme !== "light") theme = "auto";
    let styleName = h.style === "contrast" || h.style === "atlas" ? h.style : safeStorageGet(STYLE_STORAGE_KEY);
    if (styleName !== "atlas" && styleName !== "contrast") styleName = "atlas";
    state.theme = theme;
    activeThemePreference = theme;
    state.style = styleName;
    activeStylePreference = styleName;
    if (theme === "dark" || theme === "light") document.documentElement.setAttribute("data-theme", theme);
    else document.documentElement.removeAttribute("data-theme");
    document.documentElement.setAttribute("data-style", styleName);
    applyMapThemeColors();
    syncThemeControls();
  }

  function syncThemeControls() {
    const dark = resolvedTheme() === "dark";
    if (dom.themeToggle) {
      dom.themeToggle.classList.toggle("is-dark", dark);
      dom.themeToggle.setAttribute("aria-pressed", dark ? "true" : "false");
      dom.themeToggle.setAttribute("aria-label", dark ? "Passa al tema chiaro" : "Passa al tema scuro");
    }
    if (dom.styleSelect) dom.styleSelect.value = currentStyleName();
  }

  function refreshThematicForTheme() {
    if (!meta) return;
    if (state.mapAvailable && map && mapReady) {
      if (window.TerraCartography && typeof window.TerraCartography.applyBasemapTheme === "function") {
        window.TerraCartography.applyBasemapTheme(map, resolvedTheme(), currentStyleName());
      }
      const layer = currentLayer();
      if (layer && isChoroplethLayer(layer) && municipalitiesGeo) {
        applyChoroplethToMap(layer);
        updateSelectionFilters();
      } else if (layer && isStationsLayer(layer) && stationsGeo) {
        applyStationsToMap(layer);
        updateSelectionFilters();
      } else if (layer && isDynamicPointLayer(layer) && layerRuntime.get(state.layer)) {
        refreshCurrentLayerAfterSelector({ fit: false, skipHash: true });
      }
      scheduleOverlays();
    } else {
      renderFallbackMap();
    }
    renderLegend();
    if (document.body.classList.contains("detail-open")) renderDetail();
    if (activeModal === "share") renderShareModal();
  }

  function setTheme(theme) {
    const next = theme === "dark" || theme === "light" ? theme : "auto";
    state.theme = next;
    activeThemePreference = next;
    if (next === "dark" || next === "light") document.documentElement.setAttribute("data-theme", next);
    else document.documentElement.removeAttribute("data-theme");
    safeStorageSet(THEME_STORAGE_KEY, next === "auto" ? null : next);
    applyMapThemeColors();
    syncThemeControls();
    refreshThematicForTheme();
    syncHash();
  }

  function setStyleName(styleName) {
    const next = styleName === "contrast" ? "contrast" : "atlas";
    state.style = next;
    activeStylePreference = next;
    document.documentElement.setAttribute("data-style", next);
    safeStorageSet(STYLE_STORAGE_KEY, next);
    applyMapThemeColors();
    syncThemeControls();
    refreshThematicForTheme();
    syncHash();
  }

  function toggleTheme() {
    setTheme(resolvedTheme() === "dark" ? "light" : "dark");
  }

  function setAppStatus(text, isError) {
    if (!dom.appStatus) return;
    window.clearTimeout(appStatusTimer);
    if (!text) {
      dom.appStatus.hidden = true;
      dom.appStatus.textContent = "";
      dom.appStatus.classList.remove("is-error");
      return;
    }
    dom.appStatus.hidden = false;
    dom.appStatus.textContent = String(text);
    dom.appStatus.classList.toggle("is-error", !!isError);
    appStatusTimer = window.setTimeout(function () {
      if (dom.appStatus) {
        dom.appStatus.hidden = true;
        dom.appStatus.textContent = "";
        dom.appStatus.classList.remove("is-error");
      }
    }, isError ? 9000 : 4200);
  }

  /* ------------------------------------------------------------------ */
  /* Lazy secondary resources                                            */
  /* ------------------------------------------------------------------ */

  function ensureMunicipalities() {
    if (municipalitiesGeo) return Promise.resolve(municipalitiesGeo);
    if (!municipalitiesPromise) {
      municipalitiesPromise = loadCachedJson(DATA_PATHS.municipalities).then(function (data) {
        if (!data || !Array.isArray(data.features)) throw new Error("Formato di /data/municipalities.geojson non riconosciuto.");
        municipalitiesGeo = data;
        indexMunicipalities();
        setSourceDataIfMap("municipalities", slimFeatureCollection(data, []));
        return data;
      }).catch(function (err) {
        municipalitiesPromise = null;
        throw err;
      });
    }
    return municipalitiesPromise;
  }

  function ensureStations() {
    if (stationsGeo) return Promise.resolve(stationsGeo);
    if (!stationsPromise) {
      stationsPromise = loadCachedJson(DATA_PATHS.stations).then(function (data) {
        if (!data || !Array.isArray(data.features)) throw new Error("Formato di /data/stations.geojson non riconosciuto.");
        stationsGeo = data;
        indexStations();
        setSourceDataIfMap("stations", slimFeatureCollection(data, ["variables"]));
        return data;
      }).catch(function (err) {
        stationsPromise = null;
        throw err;
      });
    }
    return stationsPromise;
  }

  function ensureTerms() {
    if (termsDataLoaded) return Promise.resolve(termsDataLoaded);
    if (!termsPromise) {
      termsPromise = loadCachedJson(DATA_PATHS.terms).then(function (data) {
        const list = Array.isArray(data) ? data : (data && Array.isArray(data.terms) ? data.terms : []);
        termsDataLoaded = list;
        prepareTermEntries(list);
        return list;
      }).catch(function (err) {
        termsPromise = null;
        throw err;
      });
    }
    return termsPromise;
  }

  function ensureAtlas() {
    if (atlas) return Promise.resolve(atlas);
    if (!atlasPromise) {
      atlasPromise = loadCachedJson(DATA_PATHS.atlas).then(function (data) {
        atlas = data && typeof data === "object" ? data : {};
        return atlas;
      }).catch(function (err) {
        atlasPromise = null;
        throw err;
      });
    }
    return atlasPromise;
  }

  function setSourceDataIfMap(sourceId, data) {
    if (!map || !mapReady) return;
    try {
      const source = map.getSource(sourceId);
      if (source && typeof source.setData === "function") source.setData(data);
    } catch (err) {
      console.warn("Aggiornamento sorgente non riuscito", sourceId, err);
    }
  }

  async function loadAll() {
    showLoading();
    applySeq++;
    resetMapState();
    lastHashWritten = "";
    jsonCache.clear();
    layerRuntime.clear();
    dashboardCache.clear();
    syntheticLayers.clear();
    municipalitiesGeo = null;
    stationsGeo = null;
    termsDataLoaded = null;
    atlas = null;
    municipalitiesPromise = null;
    stationsPromise = null;
    termsPromise = null;
    atlasPromise = null;
    muniByCode = new Map();
    stationByCode = new Map();
    muniSearchIndex = [];
    termEntries = [];
    searchSubstances = [];
    discoveryEntries = [];
    activeDiscoveryEntry = null;
    dashboardData = null;
    dashboardLayerId = null;
    basemapSources = null;
    appConfig = null;
    configuredPublicBase = "";
    basemapMode = "natural-earth";
    pmtilesConfig = null;
    pmtilesFailed = false;
    basemapLoadStarted = false;
    shareCardRendered = null;
    shareRenderSeq += 1;
    shareSymbolReady = null;
    if (dom.appStatus) {
      dom.appStatus.hidden = true;
      dom.appStatus.textContent = "";
    }
    if (window.TerraCartography && typeof window.TerraCartography.resetOverlays === "function") {
      window.TerraCartography.resetOverlays();
    }
    try {
      // Only meta + small basemap metadata are needed before the map renders.
      const results = await Promise.all([
        fetchJson(DATA_PATHS.meta),
        loadCachedJson(DATA_PATHS.basemapSources).catch(function () { return null; }),
        fetchJson(DATA_PATHS.appConfig).catch(function () { return null; }),
      ]);
      const metaData = results[0];
      const sourcesData = results[1];
      const configData = results[2];
      if (!metaData || typeof metaData !== "object" || !metaData.layers || typeof metaData.layers !== "object") {
        throw new Error("Formato di /data/meta.json non riconosciuto.");
      }
      meta = metaData;
      if (sourcesData && typeof sourcesData === "object") basemapSources = sourcesData;
      appConfig = configData && typeof configData === "object" ? configData : null;
      configuredPublicBase = normalizePublicBaseUrl(appConfig ? appConfig.public_base_url : null);
      prepareMetaIndexes();
      renderCategories();
      renderDiscovery();
      applyMapThemeColors();
    } catch (err) {
      const detail = err && err.message ? " (" + err.message + ")" : "";
      showError("Non riusciamo a caricare i dati ambientali" + detail + ". Controlla che il servizio dati locale sia attivo, poi riprova.");
      return;
    }
    try {
      initStateFromHash();
      syncThemeControls();
      initMapOrFallback();
    } catch (err) {
      console.warn("Inizializzazione non riuscita", err);
      showError("Si è verificato un errore durante l'inizializzazione della mappa. Riprova.");
    }
  }

  function prepareMetaIndexes() {
    if (!Array.isArray(meta.categories) || !meta.categories.length) {
      meta.categories = getCategories();
    }
    for (const chip of CURATED_CHIPS) {
      chip.substance = findMetaSubstanceForChip(chip);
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

  function indexMunicipalities() {
    muniByCode = new Map();
    muniSearchIndex = [];
    if (!municipalitiesGeo || !Array.isArray(municipalitiesGeo.features)) return;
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
  }

  function indexStations() {
    stationByCode = new Map();
    if (!stationsGeo || !Array.isArray(stationsGeo.features)) return;
    for (const feature of stationsGeo.features) {
      const props = feature && feature.properties ? feature.properties : {};
      if (props.code === null || props.code === undefined) continue;
      stationByCode.set(String(props.code), feature);
    }
  }

  function prepareTermEntries(termsData) {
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
    const cats = getCategories();
    let layerId = h.layer && String(h.layer) ? String(h.layer) : null;
    if (layerId && !getLayer(layerId)) {
      // Missing layer in a partial release: keep the requested id so the UI
      // shows an explicit unavailable message instead of switching silently.
      state.layer = layerId;
      state.category = h.category && categoryById(h.category) ? String(h.category) : guessCategoryForLayer(layerId);
      if (h.category && categoryById(h.category)) getSyntheticLayer(layerId, String(h.category));
    } else {
      const catFromHash = h.category ? cats.find(function (c) { return c.id === h.category; }) : null;
      if (!layerId && catFromHash && catFromHash.default_layer && getLayer(catFromHash.default_layer)) {
        layerId = catFromHash.default_layer;
      }
      if (!layerId && getLayer(HOME_LAYER)) layerId = HOME_LAYER;
      if (!layerId) layerId = defaultGeoLayer();
      const layer = getLayer(layerId);
      if (layer) {
        const cat = layer.category ? categoryById(layer.category) : null;
        const fallbackCat = cat || catFromHash || cats[0] || { id: layer.category || HOME_CATEGORY, label: categoryLabelFallback(layer.category || HOME_CATEGORY), default_layer: layerId };
        state.category = fallbackCat.id;
        state.layer = layerId;
      } else {
        state.layer = layerId;
        state.category = catFromHash ? catFromHash.id : guessCategoryForLayer(layerId);
      }
    }
    const layer = getDisplayLayer(state.layer);
    const catsNow = getCategories();
    let cat = layer && layer.category ? categoryById(layer.category) : null;
    if (!cat) cat = catsNow.find(function (c) { return c.id === state.category; }) || null;
    if (!cat) cat = catsNow[0] || { id: layer ? layer.category || HOME_CATEGORY : HOME_CATEGORY, label: categoryLabelFallback(layer ? layer.category || HOME_CATEGORY : HOME_CATEGORY), default_layer: state.layer };
    state.category = cat.id;

    state.lastLayers = {};
    for (const c of catsNow) {
      if (c && c.id && c.default_layer && getLayer(c.default_layer)) state.lastLayers[c.id] = c.default_layer;
    }
    if (isGeographicLayer(layer)) {
      state.mapLayer = state.layer;
      state.previousGeoLayer = state.layer;
      state.lastLayers[cat.id] = state.layer;
    } else {
      state.mapLayer = getLayer(HOME_LAYER) ? HOME_LAYER : defaultGeoLayer();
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
    state.selectedPointId = null;
    state.selectedPointLayer = null;
    state.pointCandidates = [];
    state.pointCandidatesLayer = null;
    state.uncertainty = typeof h.uncertainty === "string" && h.uncertainty ? h.uncertainty : "all";
    state.opacity = clampOpacity(typeof h.opacity === "string" && h.opacity !== "" ? h.opacity : 1);
    state.vizMode = h.view === "coverage" ? "coverage" : "thematic";
    state.explore = h.explore === "food" ? "food" : "parameter";
    state.food = typeof h.food === "string" && h.food ? h.food : null;
    state.discovery = typeof h.discovery === "string" && h.discovery ? h.discovery : null;
    activeDiscoveryEntry = state.discovery ? discoveryEntries.find(function (entry) { return entry.id === state.discovery && entry.layer === state.layer; }) || null : null;
    if (!activeDiscoveryEntry) state.discovery = null;
    state.termsQuery = typeof h.terms_q === "string" ? h.terms_q.slice(0, 200) : "";
    state.termsChip = typeof h.terms_chip === "string" && h.terms_chip ? h.terms_chip : null;
    state.termsLimit = 40;
    state.mapTouched = false;
    if (h.theme === "dark" || h.theme === "light") {
      state.theme = h.theme;
      activeThemePreference = h.theme;
      document.documentElement.setAttribute("data-theme", h.theme);
    }
    if (h.style === "atlas" || h.style === "contrast") {
      state.style = h.style;
      activeStylePreference = h.style;
      document.documentElement.setAttribute("data-style", h.style);
    }
    applyMapThemeColors();
  }

  function getCameraState() {
    if (state.mapAvailable && map) {
      const c = map.getCenter();
      return { lat: c.lat, lng: c.lng, zoom: map.getZoom() };
    }
    return { lat: state.fallbackLat, lng: state.fallbackLng, zoom: state.fallbackZoom };
  }

  function activePollutant(layer, runtime) {
    const list = layer && Array.isArray(layer.pollutants) ? layer.pollutants : [];
    const wanted = normId(state.param);
    let found = list.find(function (p) { return p && normId(p.id) === wanted; }) || null;
    if (!found && list.length) found = list[0];
    const dataPollutant = runtime && runtime.data && runtime.data.pollutant ? runtime.data.pollutant : null;
    if (found && dataPollutant && (normId(dataPollutant.id) === normId(found.id) || normId(dataPollutant.id) === wanted)) {
      const merged = Object.assign({}, found, dataPollutant);
      if ((!merged.classes || !merged.classes.length) && found.classes) merged.classes = found.classes;
      if (!merged.unit && found.unit) merged.unit = found.unit;
      return merged;
    }
    if (found) return found;
    return dataPollutant || null;
  }

  function activeWaterParameter(layer, runtime) {
    const data = runtime && runtime.data ? runtime.data : null;
    const list = data && Array.isArray(data.parameters) ? data.parameters : [];
    const wanted = String(state.param === null || state.param === undefined ? "" : state.param);
    let found = list.find(function (p) { return p && (String(p.id) === wanted || String(p.code || "") === wanted); }) || null;
    if (found) return found;
    if (list.length) return list[0];
    const metaParams = layer && Array.isArray(layer.parameters) ? layer.parameters : [];
    found = metaParams.find(function (p) { return p && String(p.id || p.value) === wanted; }) || metaParams[0] || null;
    return found;
  }

  function waterStatusFallbackColor(statusId) {
    if (statusId === "below_loq") return WATER_BELOW_LOQ_FALLBACK;
    if (statusId === "not_determined") return WATER_NOT_DETERMINED_FALLBACK;
    if (statusId === "other_text") return WATER_OTHER_TEXT_FALLBACK;
    if (statusId === "no_sample") return WATER_NO_SAMPLE_FALLBACK;
    if (statusId === "missing") return WATER_MISSING_FALLBACK;
    return SENTINEL_COLOR;
  }

  function waterStatusLegend(layer) {
    const list = layer && Array.isArray(layer.status_legend) && layer.status_legend.length ? layer.status_legend : STATUS_LEGEND_FALLBACK;
    return list.map(function (item) {
      if (!item || typeof item !== "object") return null;
      const id = item.id !== undefined && item.id !== null ? String(item.id) : "";
      if (!id) return null;
      const fb = STATUS_LEGEND_FALLBACK.find(function (f) { return f.id === id; });
      return {
        id: id,
        label: item.label ? String(item.label) : (fb ? fb.label : id),
        color: item.color ? String(item.color) : waterStatusFallbackColor(id),
      };
    }).filter(Boolean);
  }

  function waterStatusColor(layer, statusId) {
    const legend = waterStatusLegend(layer);
    const found = legend.find(function (item) { return item.id === statusId; });
    if (found) return found.color;
    const fb = STATUS_LEGEND_FALLBACK.find(function (f) { return f.id === statusId; });
    if (fb && fb.color) return fb.color;
    return waterStatusFallbackColor(statusId);
  }

  function waterStatusLabel(layer, statusId) {
    const legend = waterStatusLegend(layer);
    const found = legend.find(function (item) { return item.id === statusId; });
    if (found) return found.label;
    const fb = STATUS_LEGEND_FALLBACK.find(function (f) { return f.id === statusId; });
    return fb ? fb.label : String(statusId || "");
  }

  function waterStatusShortLabel(statusId) {
    const shortLabels = {
      numeric: "Numerico",
      below_loq: "Sotto limite",
      not_determined: "Non determinato",
      other_text: "Altro esito",
      missing: "Mancante",
      no_sample: "Nessun campione",
    };
    return shortLabels[statusId] || String(statusId || "—");
  }

  function matrixCodeForEntry(entry, matrixSel) {
    if (!matrixSel || !Array.isArray(entry)) return "";
    const code = entry[5] === null || entry[5] === undefined ? "" : String(entry[5]);
    return code ? "Matrice " + code : "";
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
    if (isStationVariablesLayer(layer) || (state.selectedStation && isStationsLayer(layer) && state.category === "aria")) {
      const sub = currentSubstance();
      if (sub) params.set("substance", String(sub.id));
    }
    if (state.selectedMunicipality) params.set("comune", String(state.selectedMunicipality));
    if (state.selectedStation) {
      params.set("station", String(state.selectedStation));
    } else if (state.selectedPointId && state.selectedPointLayer === state.layer && isDynamicPointLayer(layer)) {
      const kind = layer ? layer.kind : "";
      if (kind === "water_sampling_points" || kind === "mosaico_points") params.set("point", String(state.selectedPointId));
      else params.set("station", String(state.selectedPointId));
    }
    if (layer && layer.kind === "terms_index") {
      if (state.termsQuery) params.set("terms_q", String(state.termsQuery));
      if (state.termsChip) params.set("terms_chip", String(state.termsChip));
    }
    if (layer) {
      if (isChoroplethLayer(layer) && state.opacity !== 1) {
        params.set("opacity", String(Math.round(clampOpacity(state.opacity) * 100) / 100));
      }
      if (state.vizMode === "coverage") params.set("view", "coverage");
      if (layer.kind === "air_eea_observations") {
        if (state.param) params.set("param", String(state.param));
        if (state.time) params.set("time", String(state.time));
      } else if (layer.kind === "air_station_series") {
        if (state.param) params.set("param", String(state.param));
        if (state.date) params.set("date", String(state.date));
      } else if (layer.kind === "water_sampling_points") {
        if (state.param) params.set("param", String(state.param));
        if (state.year) params.set("year", String(state.year));
        if (state.matrix) params.set("matrix", String(state.matrix));
      } else if (layer.kind === "mosaico_points") {
        if (state.status) params.set("status", String(state.status));
        params.set("uncertainty", String(state.uncertainty || "all"));
      } else if (layer.kind === "non_geo_dashboard") {
        if (state.param) params.set("param", String(state.param));
        if (state.explore === "food") {
          params.set("explore", "food");
          if (state.food) params.set("food", String(state.food));
        }
      }
    }
    if (activeThemePreference === "light" || activeThemePreference === "dark") params.set("theme", String(activeThemePreference));
    params.set("style", currentStyleName());
    if (activeDiscoveryEntry && state.discovery && activeDiscoveryEntry.layer === state.layer) {
      params.set("discovery", String(state.discovery));
    }
    return params.toString();
  }

  function normalizePublicBaseUrl(raw) {
    if (typeof raw !== "string") return "";
    const value = raw.trim();
    if (!value) return "";
    if (value.indexOf("\\") !== -1) return "";
    if (value.indexOf("?") !== -1 || value.indexOf("#") !== -1) return "";
    if (/[\s\u0000-\u001f\u007f]/.test(value)) return "";
    const schemeEnd = value.indexOf("://");
    if (schemeEnd <= 0) return "";
    const rest = value.slice(schemeEnd + 3);
    const slashIndex = rest.indexOf("/");
    const rawPath = slashIndex === -1 ? "" : rest.slice(slashIndex);
    const rawSegments = rawPath.split("/");
    for (let i = 0; i < rawSegments.length; i++) {
      const seg = rawSegments[i].toLowerCase();
      if (seg === "." || seg === ".." || seg === "%2e" || seg === "%2e%2e") return "";
    }
    let parsed;
    try {
      parsed = new URL(value);
    } catch (err) {
      return "";
    }
    const protocol = String(parsed.protocol || "").toLowerCase();
    if (protocol !== "https:" && protocol !== "http:") return "";
    if (!parsed.hostname) return "";
    if (parsed.username || parsed.password) return "";
    if (parsed.search || parsed.hash) return "";
    const path = parsed.pathname || "/";
    const normalizedPath = path.charAt(path.length - 1) === "/" ? path : path + "/";
    return protocol + "//" + parsed.host + normalizedPath;
  }

  function buildShareUrl() {
    const localBase = String(window.location.origin) + String(window.location.pathname);
    const base = configuredPublicBase || localBase;
    return base + "#" + serializeHash();
  }

  function syncShareLinkNote() {
    if (!dom.shareLocalNote) return;
    dom.shareLocalNote.textContent = configuredPublicBase ? PUBLIC_LINK_NOTE : LOCAL_SHARE_NOTE;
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
    const sorted = sortedClasses(classes);
    for (const c of sorted) {
      if (!c || !c.color) continue;
      const conds = [];
      if (c.min !== null && c.min !== undefined && c.min !== "" && Number.isFinite(Number(c.min))) conds.push([">=", ["get", prop], Number(c.min)]);
      if (c.max !== null && c.max !== undefined && c.max !== "" && Number.isFinite(Number(c.max))) conds.push(["<=", ["get", prop], Number(c.max)]);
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
    const stroke = ["case", hasValue, OUTLINE_COLOR, NO_VALUE_STROKE];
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

  function choroplethFillOpacity() {
    const mult = clampOpacity(state.opacity);
    const stops = [[4, 0.94], [7, 0.88], [9, 0.72], [10, 0.62], [11, 0.56], [12, 0.52], [13, 0.48], [14, 0.45], [15, 0.44]];
    const expr = ["interpolate", ["linear"], ["zoom"]];
    for (const stop of stops) {
      expr.push(stop[0], Math.round(stop[1] * mult * 1000) / 1000);
    }
    return expr;
  }

  function buildStationMapLayers(mode) {
    const coverage = mode === "coverage";
    const markerRadius = coverage
      ? ["interpolate", ["linear"], ["zoom"], 4, 2.4, 8, 3.6, 12, 5.4]
      : ["interpolate", ["linear"], ["zoom"], 4, 2.9, 6, 4.4, 9, 6.6, 12, 9.5];
    return [
      {
        id: "stations-cluster",
        type: "circle",
        source: "stations",
        filter: ["has", "point_count"],
        layout: { visibility: "none" },
        paint: {
          "circle-color": CLUSTER_HIT_FILL,
          "circle-radius": ["step", ["get", "point_count"], 16, 100, 20, 1000, 24, 5000, 28],
          "circle-stroke-opacity": 0,
          "circle-opacity": 0,
        },
      },
      {
        id: "stations-circle",
        type: "circle",
        source: "stations",
        filter: ["!", ["has", "point_count"]],
        layout: { visibility: "none" },
        paint: {
          "circle-color": FALLBACK_STATION_COLOR,
          "circle-radius": markerRadius,
          "circle-stroke-color": OUTLINE_COLOR,
          "circle-stroke-width": 1.1,
          "circle-stroke-opacity": 0.95,
          "circle-opacity": coverage ? 0.9 : 0.96,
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
          "circle-stroke-color": OUTLINE_COLOR,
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
        filter: ["!", ["has", "point_count"]],
        layout: { visibility: "none" },
        paint: {
          "circle-color": "#000000",
          "circle-opacity": 0,
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 12, 10, 16, 14, 20],
        },
      },
    ];
  }

  function buildMapStyle() {
    const first = meta.layers["suolo-consumo"] || meta.layers[defaultGeoLayer()] || {};
    const fillColor = choroplethExpression(first, "suolo-consumo");
    // Only tiny empty placeholders are embedded before the first paint:
    // municipalities.geojson, stations.geojson and term/atlas files are loaded
    // lazily on demand and pushed into these sources when needed.
    const mapMuniData = slimFeatureCollection(municipalitiesGeo || { type: "FeatureCollection", features: [] }, []);
    const mapStationData = slimFeatureCollection(stationsGeo || { type: "FeatureCollection", features: [] }, ["variables"]);
    const carto = window.TerraCartography;
    const palette = carto && typeof carto.getMapPalette === "function" ? carto.getMapPalette(resolvedTheme(), currentStyleName()) : null;
    const sources = {
      municipalities: { type: "geojson", data: mapMuniData, promoteId: "code" },
      stations: {
        type: "geojson",
        data: mapStationData,
        promoteId: "code",
        cluster: false,
      },
    };
    if (carto && typeof carto.buildNaturalEarthSourceDefs === "function") {
      const neSourceDefs = carto.buildNaturalEarthSourceDefs(!pmtilesConfig);
      for (const sourceId of Object.keys(neSourceDefs)) {
        sources[sourceId] = neSourceDefs[sourceId];
      }
    }
    const layers = [];
    if (carto && typeof carto.buildInitialBasemapLayers === "function" && palette) {
      const baseLayers = carto.buildInitialBasemapLayers(palette, pmtilesConfig);
      for (const baseLayer of baseLayers) layers.push(baseLayer);
    } else {
      layers.push({ id: "background", type: "background", paint: { "background-color": SEA_COLOR } });
    }
    if (pmtilesConfig && carto && typeof carto.buildPmtilesSource === "function") {
      sources[carto.PMTILES_SOURCE_ID || "basemap-pmtiles"] = carto.buildPmtilesSource(pmtilesConfig);
    }
    const thematicLayers = [
      {
        id: "municipalities-fill",
        type: "fill",
        source: "municipalities",
        layout: { visibility: "none" },
        paint: {
          "fill-color": fillColor,
          "fill-opacity": choroplethFillOpacity(),
          "fill-antialias": true,
        },
      },
      {
        id: "municipalities-line",
        type: "line",
        source: "municipalities",
        layout: { visibility: "none", "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": BORDER_COLOR,
          "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.4, 6, 0.6, 8, 0.85, 10, 1.15, 12, 1.7, 14, 2.3],
        },
      },
      {
        id: "municipalities-hover",
        type: "line",
        source: "municipalities",
        layout: { visibility: "none", "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": HOVER_LINE_COLOR,
          "line-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 1, 0],
          "line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.1, 9, 2.4],
        },
      },
      {
        id: "municipalities-selected",
        type: "line",
        source: "municipalities",
        filter: ["==", ["get", "code"], "__none__"],
        layout: { visibility: "none", "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": ACCENT_CSS,
          "line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.6, 9, 3.2],
        },
      },
    ];
    for (const stationLayer of buildStationMapLayers("thematic")) thematicLayers.push(stationLayer);
    for (const layer of thematicLayers) layers.push(layer);
    stationsMapMode = "thematic";
    return {
      version: 8,
      name: "CosaCiCirconda.it",
      sources: sources,
      layers: layers,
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
    basemapLoadStarted = false;
    neInstalled = false;
    stationsMapMode = "thematic";
    attributionControl = null;
    if (window.TerraCartography && typeof window.TerraCartography.resetOverlays === "function") {
      window.TerraCartography.resetOverlays();
    }
    if (dom.map) {
      dom.map.classList.remove("map--fallback");
      dom.map.replaceChildren();
    }
    if (dom.mapLabels) {
      dom.mapLabels.replaceChildren();
      dom.mapLabels.hidden = true;
    }
    if (dom.clusterBadges) dom.clusterBadges.replaceChildren();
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
    const carto = window.TerraCartography;
    pmtilesConfig = !pmtilesFailed && carto && typeof carto.preparePmtiles === "function" ? carto.preparePmtiles(basemapSources) : null;
    basemapMode = pmtilesConfig ? "pmtiles" : "natural-earth";
    document.body.dataset.basemap = basemapMode;
    try {
      map = new window.maplibregl.Map({
        container: dom.map,
        style: buildMapStyle(),
        center: [12.55, 42.2],
        zoom: 4.7,
        minZoom: 3.4,
        maxZoom: 14,
        maxBounds: [[-16, 26], [42, 67]],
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
    let firstRenderHandled = false;
    map.on("render", function () {
      if (firstRenderHandled) return;
      firstRenderHandled = true;
      hideLoading();
    });
    map.on("load", function () {
      if (mapReady) return;
      mapReady = true;
      state.ready = true;
      window.clearTimeout(loadGuard);
      addMapControls();
      attachMapEvents();
      loadBasemap(map);
      startExperience();
      map.once("idle", hideLoading);
      window.setTimeout(hideLoading, 2200);
    });
    map.on("error", function (e) {
      const message = e && e.error && e.error.message ? String(e.error.message) : "";
      const sourceId = e && e.sourceId ? String(e.sourceId) : "";
      if (message) console.warn("MapLibre:", message);
      if (pmtilesConfig && !pmtilesFailed && map && (sourceId === "basemap-pmtiles" || /pmtiles|archive|range|byte|tile|404|not found|failed to fetch|bad response|networkerror/i.test(message))) {
        handlePmtilesFailure(message);
        return;
      }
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
    refreshAttribution();
    if (map.touchZoomRotate && map.touchZoomRotate.disableRotation) map.touchZoomRotate.disableRotation();
  }

  function activeAttributionText() {
    const carto = window.TerraCartography;
    if (basemapMode === "pmtiles" && !pmtilesFailed) {
      return carto && carto.ATTRIBUTION_PMTILES ? carto.ATTRIBUTION_PMTILES : ATTRIBUTION_PMTILES_FALLBACK;
    }
    return carto && carto.ATTRIBUTION_SHORT_NE ? carto.ATTRIBUTION_SHORT_NE : ATTRIBUTION_SHORT;
  }

  function attributionAriaLabel() {
    return activeAttributionText() + " — dettagli in Dati e metodo";
  }

  function refreshAttribution() {
    if (!map || !mapReady) return;
    if (attributionControl) {
      try { map.removeControl(attributionControl); } catch (err) { /* ignore */ }
      attributionControl = null;
    }
    try {
      attributionControl = new window.maplibregl.AttributionControl({
        compact: true,
        customAttribution: activeAttributionText(),
      });
      map.addControl(attributionControl, "bottom-right");
      const container = typeof map.getContainer === "function" ? map.getContainer() : null;
      const attrEl = container && typeof container.querySelector === "function" ? container.querySelector(".maplibregl-ctrl-attrib") : null;
      if (attrEl) {
        attrEl.setAttribute("title", attributionAriaLabel());
        attrEl.setAttribute("aria-label", attributionAriaLabel());
      }
    } catch (err) {
      console.warn("Controllo attribuzione non aggiunto", err);
    }
    document.body.dataset.basemap = basemapMode;
  }

  function installNeOnMap(mapInstance) {
    const carto = window.TerraCartography;
    if (!mapInstance || !carto || typeof carto.installNaturalEarth !== "function" || !neBasemapData) return;
    carto.installNaturalEarth(mapInstance, {
      countries: neBasemapData.countries,
      regions: neBasemapData.regions,
      lakes: neBasemapData.lakes,
      rivers: neBasemapData.rivers,
    }, {
      theme: resolvedTheme(),
      styleName: currentStyleName(),
      beforeId: mapInstance.getLayer("municipalities-fill") ? "municipalities-fill" : null,
      includeTerrain: basemapMode === "natural-earth" || pmtilesFailed,
    });
    neInstalled = true;
  }

  function handlePmtilesFailure(reasonDetail) {
    if (pmtilesFailed) return;
    pmtilesFailed = true;
    basemapMode = "natural-earth";
    const carto = window.TerraCartography;
    if (map && carto && typeof carto.removePmtiles === "function") carto.removePmtiles(map);
    if (map && mapReady) {
      if (neBasemapData) installNeOnMap(map);
      refreshAttribution();
      scheduleOverlays();
    }
    const reason = reasonDetail ? " (" + reasonDetail + ")" : "";
    setAppStatus("Mappa di base locale non disponibile" + reason + ": uso la mappa di base Natural Earth.", true);
    if (activeModal === "info") renderInfoBasemapDynamic();
  }

  function loadBasemap(mapInstance) {
    if (!mapInstance || basemapLoadStarted) return;
    basemapLoadStarted = true;
    const tasks = [
      loadCachedJson(DATA_PATHS.basemapCountries).catch(function () { return null; }),
      loadCachedJson(DATA_PATHS.basemapRegions).catch(function () { return null; }),
      loadCachedJson(DATA_PATHS.basemapLakes).catch(function () { return null; }),
      loadCachedJson(DATA_PATHS.basemapRivers).catch(function () { return null; }),
      loadCachedJson(DATA_PATHS.basemapLabels).catch(function () { return null; }),
      loadCachedJson(DATA_PATHS.basemapSources).catch(function () { return null; }),
    ];
    Promise.all(tasks).then(function (results) {
      if (!map || map !== mapInstance || !mapReady) return;
      neBasemapData = {
        countries: results[0],
        regions: results[1],
        lakes: results[2],
        rivers: results[3],
      };
      const labels = results[4];
      const sources = results[5];
      if (sources && typeof sources === "object") basemapSources = sources;
      if ((basemapMode === "natural-earth" || pmtilesFailed) && !neBasemapData.countries && !neBasemapData.regions && !neBasemapData.lakes && !neBasemapData.rivers) {
        setAppStatus("Dati della mappa di base Natural Earth non disponibili: restano visibili i livelli locali.", true);
      }
      // Natural Earth is the continuous base in both PMTiles and fallback modes.
      installNeOnMap(mapInstance);
      if (basemapMode === "pmtiles" && !pmtilesFailed && typeof mapInstance.once === "function") {
        // If the local archive fails after load, fall back as soon as the
        // basemap data above is available.
        mapInstance.once("error", function (e) {
          const msg = e && e.error && e.error.message ? String(e.error.message) : "";
          if (!pmtilesFailed && /pmtiles|archive|range|byte|tile|404|not found|failed to fetch|bad response|networkerror/i.test(msg)) handlePmtilesFailure(msg);
        });
      }
      if (Array.isArray(labels) && dom.mapLabels && window.TerraCartography && typeof window.TerraCartography.setupMapLabels === "function") {
        window.TerraCartography.setupMapLabels(dom.mapLabels, labels);
      }
      refreshAttribution();
      scheduleOverlays();
      if (activeModal === "info") renderInfoBasemapDynamic();
    }).catch(function (err) {
      console.warn("Basemap non disponibile", err);
      setAppStatus("Dati della mappa di base non disponibili: la mappa resta utilizzabile con i livelli locali.", true);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Basemap + DOM label overlay                                         */
  /* ------------------------------------------------------------------ */

  function activeClusterLayerIds() {
    const layer = currentLayer();
    const ids = [];
    if (!layer || !map || !mapReady) return ids;
    if (isStationsLayer(layer)) {
      if (map.getLayer("stations-cluster")) ids.push("stations-cluster");
      return ids;
    }
    if (isDynamicPointLayer(layer)) {
      const runtime = layerRuntime.get(state.layer);
      if (runtime && runtime.layers && runtime.layers.cluster && map.getLayer(runtime.layers.cluster)) {
        ids.push(runtime.layers.cluster);
      }
    }
    return ids;
  }

  function activeClusterComposition() {
    const layer = currentLayer();
    if (!layer || layer.kind !== "mosaico_points") return null;
    if (state.vizMode !== "thematic") return null;
    const runtime = layerRuntime.get(state.layer);
    return runtime && runtime.clusterMeta ? runtime.clusterMeta : null;
  }

  function updateClusterBadgesNow() {
    if (!map || !mapReady || !dom.clusterBadges) return;
    const carto = window.TerraCartography;
    if (!carto || typeof carto.updateClusterBadges !== "function") return;
    carto.updateClusterBadges(map, dom.clusterBadges, activeClusterLayerIds(), { composition: activeClusterComposition() });
  }

  function scheduleClusterBadges() {
    if (!map || !mapReady || !dom.clusterBadges) return;
    if (clusterBadgesRaf) return;
    clusterBadgesRaf = window.requestAnimationFrame(function () {
      clusterBadgesRaf = 0;
      updateClusterBadgesNow();
    });
  }

  function scheduleOverlays() {
    if (!map || !mapReady) return;
    const carto = window.TerraCartography;
    if (carto && typeof carto.scheduleMapLabels === "function") carto.scheduleMapLabels(map);
    scheduleClusterBadges();
  }

  function updateScaleContext() {
    if (!dom.scaleContext) return;
    const layer = currentLayer();
    let show = false;
    if (layer && isChoroplethLayer(layer)) {
      let zoom = getCameraState().zoom;
      if (state.mapAvailable && map && mapReady) {
        try { zoom = map.getZoom(); } catch (err) { zoom = getCameraState().zoom; }
      }
      show = Number.isFinite(Number(zoom)) && Number(zoom) >= 10.5;
    }
    dom.scaleContext.textContent = show ? SCALE_CONTEXT_TEXT : "";
    dom.scaleContext.hidden = !show;
  }

  function scheduleMapLabels() {
    scheduleOverlays();
  }





  /* ------------------------------------------------------------------ */
  /* Map: camera + controls + events                                     */
  /* ------------------------------------------------------------------ */

  function visibleRect(node) {
    if (!node) return null;
    if (node.hidden || node.getAttribute("aria-hidden") === "true") return null;
    let style = null;
    try {
      style = window.getComputedStyle(node);
    } catch (err) {
      style = null;
    }
    if (style && (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0)) return null;
    const rect = node.getBoundingClientRect();
    if (!rect || rect.width <= 0 || rect.height <= 0) return null;
    return rect;
  }

  function isOpenPanel(node) {
    return !!node && node.classList && node.classList.contains("is-open");
  }

  function topOverlayBottom() {
    const h = window.innerHeight;
    let maxBottom = 0;
    const nodes = [dom.topbar, dom.categoryStrip, dom.discoveryStrip, dom.discoveryContext, dom.appStatus];
    for (const node of nodes) {
      const rect = visibleRect(node);
      if (!rect) continue;
      if (rect.top < h * 0.58) maxBottom = Math.max(maxBottom, rect.bottom);
    }
    return Math.round(Math.max(0, maxBottom + 14));
  }

  function bottomSheetHeight(node) {
    if (!node || !isOpenPanel(node)) return 0;
    const rect = visibleRect(node);
    if (!rect) return 0;
    return Math.round(window.innerHeight - rect.top + 16);
  }

  function computeItaliaPadding() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const top = topOverlayBottom();
    if (isMobile()) {
      let bottom = 18;
      const legendRect = visibleRect(dom.legendCard);
      if (legendRect && legendRect.top > h * 0.35) bottom = Math.max(bottom, Math.round(h - legendRect.top + 16));
      bottom = Math.max(bottom, bottomSheetHeight(dom.detailPanel), bottomSheetHeight(dom.dashboardPanel), bottomSheetHeight(dom.explorerPanel));
      return { top: top, bottom: Math.min(bottom, Math.round(h * 0.74)), left: 14, right: 14 };
    }
    let left = 24;
    let right = 36;
    let bottom = 30;
    const legendRect = visibleRect(dom.legendCard);
    if (legendRect) left = Math.max(left, Math.round(legendRect.right + 20));
    if (isOpenPanel(dom.explorerPanel)) {
      const explorerRect = visibleRect(dom.explorerPanel);
      if (explorerRect) left = Math.max(left, Math.round(explorerRect.right + 20));
    }
    if (isOpenPanel(dom.detailPanel)) {
      const detailRect = visibleRect(dom.detailPanel);
      if (detailRect) right = Math.max(right, Math.round(w - detailRect.left + 20));
    }
    if (isOpenPanel(dom.dashboardPanel)) {
      const dashRect = visibleRect(dom.dashboardPanel);
      if (dashRect) right = Math.max(right, Math.round(w - dashRect.left + 20));
    }
    if (left + right > w - 180) {
      left = Math.max(48, Math.round(w * 0.12));
      right = Math.max(48, Math.round(w * 0.12));
    }
    return { top: top, bottom: bottom, left: left, right: right };
  }

  function selectionPadding() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const top = topOverlayBottom();
    if (isMobile()) {
      let bottom = 22;
      const legendRect = visibleRect(dom.legendCard);
      if (legendRect && legendRect.top > h * 0.35) bottom = Math.max(bottom, Math.round(h - legendRect.top + 16));
      bottom = Math.max(bottom, bottomSheetHeight(dom.detailPanel), bottomSheetHeight(dom.dashboardPanel), bottomSheetHeight(dom.explorerPanel));
      return { top: top, bottom: Math.min(bottom, Math.round(h * 0.74)), left: 24, right: 24 };
    }
    let left = 24;
    let right = 24;
    const legendRect = visibleRect(dom.legendCard);
    if (legendRect) left = Math.max(left, Math.round(legendRect.right + 16));
    if (isOpenPanel(dom.explorerPanel)) {
      const explorerRect = visibleRect(dom.explorerPanel);
      if (explorerRect) left = Math.max(left, Math.round(explorerRect.right + 16));
    }
    if (isOpenPanel(dom.detailPanel)) {
      const detailRect = visibleRect(dom.detailPanel);
      if (detailRect) right = Math.max(right, Math.round(w - detailRect.left + 20));
    }
    if (isOpenPanel(dom.dashboardPanel)) {
      const dashRect = visibleRect(dom.dashboardPanel);
      if (dashRect) right = Math.max(right, Math.round(w - dashRect.left + 20));
    }
    if (left + right > w - 160) {
      left = Math.max(44, Math.round(w * 0.1));
      right = Math.max(44, Math.round(w * 0.1));
    }
    return { top: top, bottom: 32, left: left, right: right };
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
    visit(geometry.coordinates);
    if (!Number.isFinite(minLng) || !Number.isFinite(minLat)) return null;
    return [minLng, minLat, maxLng, maxLat];
  }

  function collectionBounds(collection) {
    if (!collection || !Array.isArray(collection.features)) return null;
    let minLng = Infinity;
    let minLat = Infinity;
    let maxLng = -Infinity;
    let maxLat = -Infinity;
    for (const feature of collection.features) {
      const b = geometryBounds(feature && feature.geometry);
      if (!b) continue;
      if (b[0] < minLng) minLng = b[0];
      if (b[1] < minLat) minLat = b[1];
      if (b[2] > maxLng) maxLng = b[2];
      if (b[3] > maxLat) maxLat = b[3];
    }
    if (!Number.isFinite(minLng) || !Number.isFinite(minLat)) return null;
    return [minLng, minLat, maxLng, maxLat];
  }

  function fitBoundsSafe(bounds, opts) {
    if (!state.mapAvailable || !map || !mapReady || !bounds) return;
    const options = opts || {};
    const clampedLng0 = Math.max(-16, Math.min(42, bounds[0]));
    const clampedLat0 = Math.max(26, Math.min(67, bounds[1]));
    const clampedLng1 = Math.max(-16, Math.min(42, bounds[2]));
    const clampedLat1 = Math.max(26, Math.min(67, bounds[3]));
    const duration = options.duration === undefined ? motionDuration(500) : motionDuration(options.duration);
    const padding = options.padding || computeItaliaPadding();
    if (clampedLng0 === clampedLng1 && clampedLat0 === clampedLat1) {
      const target = { center: [clampedLng0, clampedLat0], zoom: Math.max(map.getZoom(), 8.5), padding: padding };
      if (reducedMotion()) map.jumpTo(target);
      else map.easeTo(Object.assign({ duration: duration }, target));
      return;
    }
    map.fitBounds([[clampedLng0, clampedLat0], [clampedLng1, clampedLat1]], {
      padding: padding,
      maxZoom: options.maxZoom || 10.5,
      duration: duration,
    });
  }

  function hasCameraInInitialHash() {
    const h = state.initialHash || {};
    if (h.lat === undefined || h.lng === undefined || h.zoom === undefined) return false;
    const lat = Number(h.lat);
    const lng = Number(h.lng);
    const zoom = Number(h.zoom);
    return Number.isFinite(lat) && Number.isFinite(lng) && Number.isFinite(zoom);
  }

  function shouldAutoFit(options) {
    const opts = options || {};
    if (opts.skipFit) return false;
    if (!state.mapAvailable || !map || !mapReady) return false;
    if (state.mapTouched) return false;
    if (opts.fromHash && hasCameraInInitialHash()) return false;
    return true;
  }

  function fitMunicipality(feature, opts) {
    if (!state.mapAvailable || !map || !mapReady) return;
    const options = opts || {};
    const bounds = geometryBounds(feature && feature.geometry);
    if (!bounds) return;
    const duration = options.instant ? 0 : motionDuration(750);
    const padding = selectionPadding();
    if (bounds[0] === bounds[2] && bounds[1] === bounds[3]) {
      const target = { center: [bounds[0], bounds[1]], zoom: Math.max(map.getZoom(), 10.5), padding: padding };
      if (duration === 0) map.jumpTo(target);
      else map.easeTo(Object.assign({ duration: duration }, target));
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
    const target = {
      center: [lng, lat],
      zoom: Math.max(map.getZoom(), 9.6),
      padding: selectionPadding(),
    };
    const duration = options.instant ? 0 : motionDuration(650);
    if (duration === 0) map.jumpTo(target);
    else map.easeTo(Object.assign({ duration: duration }, target));
  }

  function setLayerVisibility(ids, visibility) {
    if (!map || !mapReady) return;
    for (const id of ids) {
      if (!id) continue;
      if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visibility);
    }
  }

  function allThematicLayerIds() {
    const ids = THEMATIC_BUILTIN_LAYER_IDS.slice();
    for (const runtime of layerRuntime.values()) {
      if (runtime && runtime.layers) {
        for (const key of Object.keys(runtime.layers)) {
          const id = runtime.layers[key];
          if (id && ids.indexOf(id) === -1) ids.push(id);
        }
      }
    }
    return ids;
  }

  function hideAllThematicLayers() {
    if (!map || !mapReady) return;
    setLayerVisibility(allThematicLayerIds(), "none");
  }

  function clearMuniHover() {
    if (hoverMuniCode && state.mapAvailable && map && mapReady) {
      try { map.setFeatureState({ source: "municipalities", id: hoverMuniCode }, { hover: false }); } catch (err) { /* ignore */ }
    }
    hoverMuniCode = null;
  }

  function clearAllHover() {
    clearMuniHover();
    hoverStationCode = null;
    if (map && mapReady) {
      try { map.getCanvas().style.cursor = ""; } catch (err) { /* ignore */ }
    }
    hideTooltip();
  }

  function updateSelectionFilters() {
    if (!state.mapAvailable || !map || !mapReady) return;
    const muni = state.selectedMunicipality ? String(state.selectedMunicipality) : "__none__";
    const station = state.selectedStation ? String(state.selectedStation) : "__none__";
    if (map.getLayer("municipalities-selected")) map.setFilter("municipalities-selected", ["==", ["to-string", ["get", "code"]], muni]);
    if (map.getLayer("stations-selected")) map.setFilter("stations-selected", ["==", ["to-string", ["get", "code"]], station]);
    if (map.getLayer("stations-selected-halo")) map.setFilter("stations-selected-halo", ["==", ["to-string", ["get", "code"]], station]);
    for (const entry of layerRuntime.entries()) {
      const layerId = entry[0];
      const runtime = entry[1];
      if (!runtime || !runtime.layers || !map.getLayer(runtime.layers.halo)) continue;
      const selected = state.selectedPointId && state.selectedPointLayer === layerId ? String(state.selectedPointId) : "__none__";
      map.setFilter(runtime.layers.halo, ["==", ["get", "__fid"], selected]);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Dynamic thematic layers: data loading + computed features          */
  /* ------------------------------------------------------------------ */

  function copyPrimitiveProps(source) {
    const out = {};
    if (!source || typeof source !== "object") return out;
    for (const key of Object.keys(source)) {
      const value = source[key];
      if (value === null || typeof value === "string" || typeof value === "number" || typeof value === "boolean") out[key] = value;
    }
    return out;
  }

  function parseFiniteNumber(value) {
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string" && value.trim() !== "") {
      const n = Number(value);
      if (Number.isFinite(n)) return n;
    }
    return null;
  }

  function buildEeaComputed(layer, layerId, runtime) {
    const geo = runtime.geo;
    const data = runtime.data;
    const times = Array.isArray(data.times) ? data.times : [];
    const series = data.series && typeof data.series === "object" ? data.series : {};
    const pollutantMeta = data.pollutant || activePollutant(layer, runtime) || {};
    const classes = sortedClasses(pollutantMeta.classes || (activePollutant(layer, runtime) || {}).classes || layer.classes || []);
    const ti = state.time !== null && state.time !== undefined ? times.indexOf(String(state.time)) : -1;
    const unit = pollutantMeta.unit || "";
    const features = [];
    for (let i = 0; i < geo.features.length; i++) {
      const feature = geo.features[i];
      if (!feature || !feature.geometry) continue;
      const raw = feature.properties || {};
      const props = copyPrimitiveProps(raw);
      let fid = raw.code !== undefined && raw.code !== null && raw.code !== "" ? String(raw.code) : "";
      if (!fid && raw.source_id !== undefined && raw.source_id !== null) fid = String(raw.source_id);
      if (!fid && feature.id !== undefined && feature.id !== null) fid = String(feature.id);
      if (!fid) fid = "eea-" + i;
      let entry = series[fid] || null;
      if (!entry && raw.code !== undefined && raw.code !== null) entry = series[String(raw.code)] || null;
      let status = "missing";
      let value = null;
      let flag = null;
      if (entry && ti >= 0 && Array.isArray(entry.f)) {
        const f = entry.f[ti];
        if (f === null || f === undefined) {
          status = "missing";
        } else if (Number(f) === -9999) {
          status = "sentinel";
          flag = -9999;
        } else {
          const rawV = Array.isArray(entry.v) ? entry.v[ti] : null;
          const numeric = parseFiniteNumber(rawV);
          if (numeric === null || numeric === -9999) {
            status = "missing";
          } else {
            status = "numeric";
            value = numeric;
            flag = Number(f);
          }
        }
      }
      let color = MISSING_POINT_COLOR;
      let stroke = "#ffffff";
      let strokeWidth = 0.9;
      let radius = 1.7;
      let opacity = 0.72;
      let cls = "missing";
      if (status === "numeric") {
        const idx = classIndexForValue(value, classes);
        cls = idx >= 0 ? "c" + idx : "num";
        color = idx >= 0 && classes[idx].color ? classes[idx].color : FALLBACK_STATION_COLOR;
        radius = 3.5 + Math.max(0, idx) * 0.55;
        stroke = flag === 1 ? "#ffffff" : ACCENT_CSS;
        strokeWidth = flag === 1 ? 1.1 : 1.9;
        opacity = 0.96;
      } else if (status === "sentinel") {
        cls = "sentinel";
        color = SENTINEL_COLOR;
        radius = 2.1;
        opacity = 0.82;
      } else {
        cls = "missing";
        color = MISSING_POINT_COLOR;
        radius = 1.9;
        opacity = 0.74;
      }
      const valueLabel = status === "numeric" ? (formatUnitValue(value, unit, 3) || fmtNum(value, 3)) :
        status === "sentinel" ? "Valore sentinella -9999 (non tracciato)" : "Nessuna riga per l'ora selezionata";
      Object.assign(props, {
        __fid: fid,
        __rawId: fid,
        __status: status,
        __value: status === "numeric" ? value : null,
        __flag: flag,
        __cls: cls,
        __color: color,
        __stroke: stroke,
        __strokeWidth: strokeWidth,
        __radius: radius,
        __opacity: opacity,
        __valueLabel: valueLabel,
        __ring: true,
        __ringColor: UNCERTAINTY_RING_COLOR,
        __ring2: false,
        __ring2Color: "",
        __uncertainty: raw.coordinate_uncertainty ? String(raw.coordinate_uncertainty) : (raw.crosswalk ? String(raw.crosswalk) : "candidate_crosswalk"),
      });
      features.push({ type: "Feature", id: fid, geometry: feature.geometry, properties: props });
    }
    return {
      fc: { type: "FeatureCollection", features: features },
      radiusPaint: ["get", "__radius"],
      classes: classes,
      pollutant: pollutantMeta,
      times: times,
      series: series,
    };
  }

  function buildStationSeriesComputed(layer, layerId, runtime) {
    const geo = runtime.geo;
    const data = runtime.data;
    const dates = Array.isArray(data.dates) ? data.dates : [];
    const series = data.series && typeof data.series === "object" ? data.series : {};
    const pollutantMeta = data.pollutant || activePollutant(layer, runtime) || {};
    const classes = sortedClasses(pollutantMeta.classes || (activePollutant(layer, runtime) || {}).classes || layer.classes || []);
    const unit = pollutantMeta.unit || "";
    const di = state.date ? dates.indexOf(String(state.date)) : -1;
    const features = [];
    for (let i = 0; i < geo.features.length; i++) {
      const feature = geo.features[i];
      if (!feature || !feature.geometry) continue;
      const raw = feature.properties || {};
      const props = copyPrimitiveProps(raw);
      let fid = raw.id !== undefined && raw.id !== null && raw.id !== "" ? String(raw.id) : "";
      if (!fid && feature.id !== undefined && feature.id !== null) fid = String(feature.id);
      if (!fid) fid = "station-series-" + i;
      const stationSeries = series[fid] || (raw.id !== undefined && raw.id !== null ? series[String(raw.id)] : null) || null;
      const entries = stationSeries && Array.isArray(stationSeries.e) ? stationSeries.e : [];
      let entry = null;
      if (di >= 0) {
        for (const candidate of entries) {
          if (candidate && Number(candidate[0]) === di) {
            entry = candidate;
          }
        }
      }
      let status = "missing";
      let value = null;
      if (entry) {
        const numeric = parseFiniteNumber(entry[1]);
        if (numeric !== null) {
          status = "numeric";
          value = numeric;
        }
      }
      let color = MISSING_POINT_COLOR;
      let stroke = "#ffffff";
      let strokeWidth = 0.9;
      let radius = 1.8;
      let opacity = 0.72;
      let cls = "missing";
      if (status === "numeric") {
        const idx = classIndexForValue(value, classes);
        cls = idx >= 0 ? "c" + idx : "num";
        color = idx >= 0 && classes[idx].color ? classes[idx].color : FALLBACK_STATION_COLOR;
        radius = 3.4 + Math.max(0, idx) * 0.5;
        stroke = OUTLINE_COLOR;
        strokeWidth = 1.1;
        opacity = 0.96;
      }
      const valueLabel = status === "numeric" ? (formatUnitValue(value, unit, 3) || fmtNum(value, 3)) : "Nessun dato per questa data";
      Object.assign(props, {
        __fid: fid,
        __rawId: fid,
        __status: status,
        __value: status === "numeric" ? value : null,
        __flagInsufficient: entry ? entry[2] === true : false,
        __flagExceed: entry ? entry[3] === true : false,
        __cls: cls,
        __color: color,
        __stroke: stroke,
        __strokeWidth: strokeWidth,
        __radius: radius,
        __opacity: opacity,
        __valueLabel: valueLabel,
        __date: state.date || "",
        __unit: unit,
      });
      features.push({ type: "Feature", id: fid, geometry: feature.geometry, properties: props });
    }
    return {
      fc: { type: "FeatureCollection", features: features },
      radiusPaint: ["get", "__radius"],
      classes: classes,
      pollutant: pollutantMeta,
      dates: dates,
      series: series,
    };
  }

  function buildWaterComputed(layer, layerId, runtime) {
    const geo = runtime.geo;
    const data = runtime.data;
    const parameter = activeWaterParameter(layer, runtime);
    if (!parameter) throw new Error("Nessun parametro disponibile per il livello");
    const classes = sortedClasses(parameter.classes || []);
    const points = parameter.points && typeof parameter.points === "object" ? parameter.points : {};
    const matrixSel = selectorDef(layer, "matrix");
    const hasMatrix = !!matrixSel;
    const year = state.year !== null && state.year !== undefined && state.year !== "" ? String(state.year) : "";
    const wantedMatrix = state.matrix !== null && state.matrix !== undefined ? String(state.matrix).toUpperCase() : "";
    const latestByPoint = new Map();
    for (const pid of Object.keys(points)) {
      const entries = Array.isArray(points[pid]) ? points[pid] : [];
      let latest = null;
      let latestDate = "";
      for (const entry of entries) {
        if (!Array.isArray(entry)) continue;
        const date = String(entry[0] === null || entry[0] === undefined ? "" : entry[0]);
        if (year && date.slice(0, 4) !== year) continue;
        if (hasMatrix) {
          const matrix = String(entry[5] === null || entry[5] === undefined ? "" : entry[5]).toUpperCase();
          if (matrix !== wantedMatrix) continue;
        }
        if (!latest || date >= latestDate) {
          latest = entry;
          latestDate = date;
        }
      }
      if (latest) latestByPoint.set(String(pid), latest);
    }
    const unit = parameter.unit || "";
    const features = [];
    for (let i = 0; i < geo.features.length; i++) {
      const feature = geo.features[i];
      if (!feature || !feature.geometry) continue;
      const raw = feature.properties || {};
      const props = copyPrimitiveProps(raw);
      let fid = raw.id !== undefined && raw.id !== null && raw.id !== "" ? String(raw.id) : "";
      if (!fid && raw.code !== undefined && raw.code !== null && raw.code !== "") fid = String(raw.code);
      if (!fid && feature.id !== undefined && feature.id !== null) fid = String(feature.id);
      if (!fid) fid = "water-point-" + i;
      const latest = latestByPoint.get(fid) || null;
      let status = "no_sample";
      let value = null;
      let rawValue = "";
      let limitValue = null;
      let date = "";
      let matrixCode = "";
      if (latest) {
        date = String(latest[0] === null || latest[0] === undefined ? "" : latest[0]);
        rawValue = latest[1] === null || latest[1] === undefined ? "" : String(latest[1]);
        status = latest[2] ? String(latest[2]) : "missing";
        const num = parseFiniteNumber(latest[3]);
        limitValue = parseFiniteNumber(latest[4]);
        matrixCode = latest[5] === null || latest[5] === undefined ? "" : String(latest[5]);
        if (status === "numeric") {
          if (num === null) status = "missing";
          else value = num;
        } else if (status !== "below_loq" && status !== "not_determined" && status !== "other_text" && status !== "missing") {
          status = "other_text";
        }
      }
      let color = NO_VALUE_FILL;
      let stroke = waterStatusColor(layer, "no_sample");
      let strokeWidth = 1;
      let radius = 2.2;
      let opacity = 0.76;
      let cls = "no_sample";
      if (status === "numeric") {
        const idx = classIndexForValue(value, classes);
        cls = idx >= 0 ? "c" + idx : "num";
        color = idx >= 0 && classes[idx].color ? classes[idx].color : FALLBACK_STATION_COLOR;
        stroke = OUTLINE_COLOR;
        strokeWidth = 1.1;
        radius = 4.0 + Math.max(0, idx) * 0.3;
        opacity = 0.96;
      } else if (status === "below_loq") {
        cls = "below_loq";
        color = NO_VALUE_FILL;
        stroke = waterStatusColor(layer, "below_loq");
        strokeWidth = 2.0;
        radius = 3.8;
        opacity = 0.98;
      } else if (status === "not_determined") {
        cls = "not_determined";
        color = NO_VALUE_FILL;
        stroke = waterStatusColor(layer, "not_determined");
        strokeWidth = 1.6;
        radius = 3.4;
        opacity = 0.9;
      } else if (status === "other_text") {
        cls = "other_text";
        color = NO_VALUE_FILL;
        stroke = waterStatusColor(layer, "other_text");
        strokeWidth = 1.6;
        radius = 3.2;
        opacity = 0.9;
      } else if (status === "missing") {
        cls = "missing";
        color = NO_VALUE_FILL;
        stroke = waterStatusColor(layer, "missing");
        strokeWidth = 1;
        radius = 2.4;
        opacity = 0.82;
      } else {
        cls = "no_sample";
        color = NO_VALUE_FILL;
        stroke = waterStatusColor(layer, "no_sample");
        strokeWidth = 1;
        radius = 2.2;
        opacity = 0.76;
      }
      let valueLabel = "";
      if (status === "numeric") valueLabel = formatUnitValue(value, unit, 3) || fmtNum(value, 3) || "";
      else if (status === "below_loq") {
        valueLabel = limitValue !== null ? "< " + fmtNum(limitValue, 3) + (unit ? " " + prettyUnit(unit) : "") : (rawValue ? "Sotto limite: " + rawValue : "Sotto limite di quantificazione (non zero)");
      } else if (status === "not_determined") valueLabel = "Non determinato";
      else if (status === "other_text") valueLabel = rawValue ? "Altro esito: " + rawValue : "Altro esito testuale della fonte";
      else if (status === "missing") valueLabel = "Nessun valore nella riga";
      else valueLabel = "Nessun campione nell'anno selezionato";
      Object.assign(props, {
        __fid: fid,
        __rawId: fid,
        __status: status,
        __value: status === "numeric" ? value : null,
        __raw: rawValue,
        __date: date,
        __limit: limitValue,
        __matrix: matrixCode,
        __cls: cls,
        __color: color,
        __stroke: stroke,
        __strokeWidth: strokeWidth,
        __radius: radius,
        __opacity: opacity,
        __valueLabel: valueLabel,
        __unit: unit,
      });
      features.push({ type: "Feature", id: fid, geometry: feature.geometry, properties: props });
    }
    return {
      fc: { type: "FeatureCollection", features: features },
      radiusPaint: ["get", "__radius"],
      classes: classes,
      parameter: parameter,
      latestByPoint: latestByPoint,
    };
  }

  function buildMosaicoComputed(layer, layerId, runtime) {
    const geo = runtime.geo;
    const data = runtime.data;
    const classes = layer.classes && layer.classes.length ? layer.classes : (data.classes && data.classes.length ? data.classes : []);
    const statusFilter = state.status && state.status !== "all" ? String(state.status) : "all";
    const uncertaintyFilter = state.uncertainty && state.uncertainty !== "all" ? String(state.uncertainty) : "all";
    const colorByStatus = new Map();
    const statusIndexByValue = new Map();
    classes.forEach(function (c, index) {
      if (c && c.value !== null && c.value !== undefined) {
        colorByStatus.set(String(c.value), c.color || MISSING_COLOR);
        statusIndexByValue.set(String(c.value), index);
      }
    });
    const features = [];
    const usedFids = new Set();
    for (let i = 0; i < geo.features.length; i++) {
      const feature = geo.features[i];
      if (!feature || !feature.geometry) continue;
      const raw = feature.properties || {};
      const contamination = raw.contamination_status !== null && raw.contamination_status !== undefined ? String(raw.contamination_status) : "";
      if (statusFilter !== "all" && contamination !== statusFilter) continue;
      const conventional = raw.conventional_coordinates === true;
      const match = raw.municipality_match !== null && raw.municipality_match !== undefined ? String(raw.municipality_match) : "";
      const outside = raw.outside_municipality === true || match === "outside";
      const unknown = match === "unknown";
      const coordinateUncertainty = raw.coordinate_uncertainty !== null && raw.coordinate_uncertainty !== undefined ? String(raw.coordinate_uncertainty) : "";
      const uncertain = conventional || outside || unknown || (coordinateUncertainty !== "" && coordinateUncertainty !== "none");
      if (uncertaintyFilter === "conventional" && !conventional) continue;
      if (uncertaintyFilter === "outside" && !outside) continue;
      if (uncertaintyFilter === "uncertain" && !uncertain) continue;
      const props = copyPrimitiveProps(raw);
      let baseId = raw.objectid !== undefined && raw.objectid !== null ? String(raw.objectid) : (raw.procedure_unique_id ? String(raw.procedure_unique_id) : (raw.procedure_id ? String(raw.procedure_id) : String(i)));
      let fid = "m-" + baseId;
      if (usedFids.has(fid)) fid = "m-" + baseId + "-" + String(i);
      usedFids.add(fid);
      props.__fid = fid;
      props.__rawId = raw.objectid !== undefined && raw.objectid !== null ? String(raw.objectid) : fid;
      props.__status = contamination;
      props.__statusIndex = statusIndexByValue.has(contamination) ? statusIndexByValue.get(contamination) : -1;
      props.__color = colorByStatus.get(contamination) || MISSING_COLOR;
      props.__stroke = OUTLINE_COLOR;
      props.__strokeWidth = 1.0;
      props.__opacity = 0.8;
      props.__cls = "mosaico";
      props.__ring = conventional;
      props.__ringColor = MOSAICO_CONVENTIONAL_RING;
      props.__ring2 = outside || unknown;
      props.__ring2Color = MOSAICO_OUTSIDE_RING;
      props.__conventional = conventional;
      props.__outside = outside;
      props.__unknownMunicipality = unknown;
      props.__coordinateUncertainty = coordinateUncertainty;
      props.__municipalityMatch = match;
      features.push({ type: "Feature", id: fid, geometry: feature.geometry, properties: props });
    }
    const clusterComposition = classes.length ? {
      keys: classes.map(function (c, index) { return "__n" + index; }).concat(["__nOther"]),
      colors: classes.map(function (c) { return c && c.color ? c.color : MISSING_COLOR; }).concat([MISSING_COLOR]),
      labels: classes.map(function (c) {
        if (!c) return "";
        return c.label ? String(c.label) : String(c.value || "");
      }).concat(["Stato non classificato o non disponibile"]),
    } : null;
    return {
      fc: { type: "FeatureCollection", features: features },
      radiusPaint: ["interpolate", ["linear"], ["zoom"], 4, 2.1, 7, 3.4, 10, 5.5, 12, 7.5],
      classes: classes,
      clusterComposition: clusterComposition,
      filteredCount: features.length,
      totalCount: geo.features.length,
      uncertaintyFilter: uncertaintyFilter,
    };
  }

  function buildDynamicComputed(layer, layerId, runtime) {
    if (layer.kind === "air_eea_observations") return buildEeaComputed(layer, layerId, runtime);
    if (layer.kind === "air_station_series") return buildStationSeriesComputed(layer, layerId, runtime);
    if (layer.kind === "water_sampling_points") return buildWaterComputed(layer, layerId, runtime);
    if (layer.kind === "mosaico_points") return buildMosaicoComputed(layer, layerId, runtime);
    throw new Error("Tipo di livello non riconosciuto");
  }

  async function ensureDynamicData(layer, layerId) {
    let runtime = layerRuntime.get(layerId);
    if (!runtime) {
      runtime = { layerId: layerId, geo: null, geoPromise: null, data: null, dataFile: null, layers: null, mapMode: null, clusterMeta: null, error: null };
      layerRuntime.set(layerId, runtime);
    }
    runtime.error = null;
    const geometryFile = defaultFileFor(layer, layerId, "geometry_file");
    if (!geometryFile) throw new Error("File geometria non indicato nel livello");
    if (!runtime.geo) {
      if (!runtime.geoPromise) {
        runtime.geoPromise = loadCachedJson(dataUrl(geometryFile)).then(function (geo) {
          if (!geo || !Array.isArray(geo.features)) throw new Error("Formato geometria non riconosciuto");
          runtime.geo = geo;
          return geo;
        }).catch(function (err) {
          runtime.geoPromise = null;
          throw err;
        });
      }
      await runtime.geoPromise;
    }

    if (layer.kind === "air_eea_observations") {
      const list = Array.isArray(layer.pollutants) ? layer.pollutants : [];
      let p = list.find(function (x) { return x && normId(x.id) === normId(state.param); }) || null;
      if (!p) p = list.find(function (x) { return x && normId(x.id) === normId(layer.default_pollutant); }) || list[0] || null;
      if (!p) throw new Error("Nessun inquinante configurato per il livello");
      if (String(state.param) !== String(p.id)) {
        state.param = String(p.id);
        saveLayerState(layerId);
      }
      const file = p.file || ("aria_eea_" + p.id + ".json");
      const url = dataUrl(file);
      if (runtime.dataFile !== url || !runtime.data) {
        runtime.data = await loadCachedJson(url);
        runtime.dataFile = url;
        runtime.pollutantMeta = p;
      }
      if (!runtime.data || !Array.isArray(runtime.data.times) || !runtime.data.series || typeof runtime.data.series !== "object") {
        throw new Error("Formato osservazioni orarie non riconosciuto");
      }
      const times = runtime.data.times;
      if (times.length && (state.time === null || state.time === undefined || times.indexOf(String(state.time)) === -1)) {
        const selectorTime = selectorDefault(layer, "time");
        let chosen = times[0];
        if (layer.default_time && times.indexOf(String(layer.default_time)) !== -1) chosen = String(layer.default_time);
        else if (selectorTime && times.indexOf(String(selectorTime)) !== -1) chosen = String(selectorTime);
        state.time = chosen;
        saveLayerState(layerId);
      }
      return runtime;
    }

    if (layer.kind === "air_station_series") {
      const list = Array.isArray(layer.pollutants) ? layer.pollutants : [];
      let p = list.find(function (x) { return x && normId(x.id) === normId(state.param); }) || null;
      if (!p) p = list.find(function (x) { return x && normId(x.id) === normId(layer.default_pollutant); }) || list[0] || null;
      if (!p) throw new Error("Nessun inquinante configurato per il livello");
      if (String(state.param) !== String(p.id)) {
        state.param = String(p.id);
        saveLayerState(layerId);
      }
      const prefix = layerId.indexOf("puglia") !== -1 ? "aria_puglia_" : "aria_fvg_";
      const file = p.file || (prefix + p.id + ".json");
      const url = dataUrl(file);
      if (runtime.dataFile !== url || !runtime.data) {
        runtime.data = await loadCachedJson(url);
        runtime.dataFile = url;
        runtime.pollutantMeta = p;
      }
      if (!runtime.data || !Array.isArray(runtime.data.dates) || !runtime.data.series || typeof runtime.data.series !== "object") {
        throw new Error("Formato serie giornaliere non riconosciuto");
      }
      if (!state.date) {
        state.date = layer.default_date || selectorDefault(layer, "date") || runtime.data.dates[runtime.data.dates.length - 1] || null;
        saveLayerState(layerId);
      }
      return runtime;
    }

    if (layer.kind === "water_sampling_points") {
      const waterDataFile = defaultFileFor(layer, layerId, "data_file");
      if (!waterDataFile) throw new Error("File dati non indicato nel livello");
      const url = dataUrl(waterDataFile);
      if (runtime.dataFile !== url || !runtime.data) {
        runtime.data = await loadCachedJson(url);
        runtime.dataFile = url;
      }
      if (!runtime.data || !Array.isArray(runtime.data.parameters)) {
        throw new Error("Formato dati di campionamento non riconosciuto");
      }
      const params = runtime.data.parameters;
      let param = params.find(function (p) { return p && (String(p.id) === String(state.param) || (p.code !== undefined && String(p.code) === String(state.param))); }) || null;
      if (!param) {
        const defId = layer.default_parameter || selectorDefault(layer, "parameter");
        param = params.find(function (p) { return p && defId !== null && defId !== undefined && String(p.id) === String(defId); }) || params[0] || null;
      }
      if (!param) throw new Error("Nessun parametro disponibile per il livello");
      const paramId = param.id !== undefined && param.id !== null ? String(param.id) : String(param.code || "");
      if (String(state.param) !== paramId) {
        state.param = paramId;
        saveLayerState(layerId);
      }
      const yearSel = selectorDef(layer, "year");
      const matrixSel = selectorDef(layer, "matrix");
      let year = null;
      if (yearSel) {
        const opts = selectorOptionList(yearSel).map(function (o) { return o.value; });
        year = state.year !== null && state.year !== undefined && state.year !== "" ? String(state.year) : null;
        if (opts.length && (!year || opts.indexOf(year) === -1)) {
          const def = selectorDefault(layer, "year");
          year = def !== null && def !== undefined && opts.indexOf(String(def)) !== -1 ? String(def) : opts[opts.length - 1];
        }
        if (!year) year = waterYearFromLayer(layer);
      } else {
        const fixedYear = waterYearFromLayer(layer);
        year = fixedYear || (layer.id === "acqua-lombardia" ? "2016" : (state.year !== null && state.year !== undefined && state.year !== "" ? String(state.year) : null));
      }
      if (year !== state.year) {
        state.year = year;
        saveLayerState(layerId);
      }
      if (matrixSel) {
        let mopts = Array.isArray(runtime.data.matrices) ? runtime.data.matrices.map(function (m) {
          return m && typeof m === "object" ? String(m.value !== undefined ? m.value : m.id) : String(m);
        }).filter(Boolean) : [];
        if (!mopts.length) mopts = selectorOptionList(matrixSel).map(function (o) { return o.value; });
        let matrix = state.matrix !== null && state.matrix !== undefined ? String(state.matrix) : null;
        if (mopts.length && (!matrix || mopts.indexOf(matrix) === -1)) {
          const def = layer.default_matrix || selectorDefault(layer, "matrix");
          matrix = def !== null && def !== undefined && mopts.indexOf(String(def)) !== -1 ? String(def) : mopts[0];
        }
        if (matrix !== state.matrix) {
          state.matrix = matrix;
          saveLayerState(layerId);
        }
      } else if (state.matrix !== null && state.matrix !== undefined) {
        state.matrix = null;
        saveLayerState(layerId);
      }
      return runtime;
    }

    if (layer.kind === "mosaico_points") {
      const mosaicoDataFile = defaultFileFor(layer, layerId, "data_file");
      if (!mosaicoDataFile) throw new Error("File dati non indicato nel livello");
      const url = dataUrl(mosaicoDataFile);
      if (runtime.dataFile !== url || !runtime.data) {
        runtime.data = await loadCachedJson(url);
        runtime.dataFile = url;
      }
      if (!runtime.data || typeof runtime.data !== "object") throw new Error("Formato dati MOSAICO non riconosciuto");
      const classes = layer.classes && layer.classes.length ? layer.classes : (runtime.data.classes || []);
      const values = classes.map(function (c) { return c && c.value !== null && c.value !== undefined ? String(c.value) : ""; }).filter(Boolean);
      if (state.status === null || state.status === undefined || state.status === "") state.status = "all";
      if (state.status !== "all" && values.length && values.indexOf(String(state.status)) === -1) {
        state.status = "all";
        saveLayerState(layerId);
      }
      if (["all", "conventional", "outside", "uncertain"].indexOf(String(state.uncertainty || "all")) === -1) {
        state.uncertainty = "all";
        saveLayerState(layerId);
      }
      return runtime;
    }

    throw new Error("Tipo di livello non riconosciuto");
  }

  function addOrUpdateDynamicMapLayer(layer, layerId, runtime, computed) {
    if (!map || !mapReady) return;
    const safeId = String(layerId).replace(/[^a-zA-Z0-9_-]/g, "-");
    const sourceId = "theme-src-" + safeId;
    const clusterId = "theme-" + safeId + "-cluster";
    const circleId = "theme-" + safeId + "-circle";
    const ringId = "theme-" + safeId + "-ring";
    const ring2Id = "theme-" + safeId + "-ring2";
    const haloId = "theme-" + safeId + "-halo";
    const hitId = "theme-" + safeId + "-hit";
    const wantedMode = state.vizMode === "coverage" ? "coverage" : "thematic";
    const coverage = wantedMode === "coverage";
    const isMosaico = layer.kind === "mosaico_points";
    const doCluster = coverage || isMosaico;
    const markerRadius = coverage
      ? ["interpolate", ["linear"], ["zoom"], 4, 2.4, 8, 3.6, 12, 5.4]
      : (computed.radiusPaint || ["get", "__radius"]);
    let ringRadius;
    let ring2Radius;
    if (coverage) {
      ringRadius = ["interpolate", ["linear"], ["zoom"], 4, 6.4, 8, 7.6, 12, 9.4];
      ring2Radius = ["interpolate", ["linear"], ["zoom"], 4, 10.4, 8, 11.6, 12, 13.4];
    } else if (isMosaico) {
      ringRadius = ["interpolate", ["linear"], ["zoom"], 4, 6.1, 7, 7.4, 10, 9.5, 12, 11.5];
      ring2Radius = ["interpolate", ["linear"], ["zoom"], 4, 10.1, 7, 11.4, 10, 13.5, 12, 15.5];
    } else {
      ringRadius = ["+", ["get", "__radius"], 2];
      ring2Radius = ["+", ["get", "__radius"], 4];
    }
    runtime.sourceId = sourceId;
    const needsRecreate = !map.getSource(sourceId) || runtime.mapMode !== wantedMode;
    if (needsRecreate) {
      for (const id of [clusterId, circleId, ringId, ring2Id, haloId, hitId]) {
        if (map.getLayer(id)) map.removeLayer(id);
      }
      if (map.getSource(sourceId)) {
        try { map.removeSource(sourceId); } catch (err) { /* ignore */ }
      }
      let sourceDef;
      if (coverage) {
        sourceDef = { type: "geojson", data: computed.fc, promoteId: "__fid", cluster: true, clusterRadius: 40, clusterMaxZoom: 10 };
      } else if (isMosaico) {
        sourceDef = { type: "geojson", data: computed.fc, promoteId: "__fid", cluster: true, clusterRadius: 38, clusterMaxZoom: 10 };
        if (computed.clusterComposition && Array.isArray(computed.clusterComposition.keys)) {
          const clusterProperties = {};
          const keys = computed.clusterComposition.keys;
          for (let i = 0; i < keys.length; i++) {
            if (i === keys.length - 1) {
              clusterProperties[keys[i]] = ["+", ["case", ["<", ["get", "__statusIndex"], 0], 1, 0]];
            } else {
              clusterProperties[keys[i]] = ["+", ["case", ["==", ["get", "__statusIndex"], i], 1, 0]];
            }
          }
          sourceDef.clusterProperties = clusterProperties;
        }
      } else {
        sourceDef = { type: "geojson", data: computed.fc, promoteId: "__fid", cluster: false };
      }
      map.addSource(sourceId, sourceDef);
      if (doCluster) {
        map.addLayer({
          id: clusterId,
          type: "circle",
          source: sourceId,
          filter: ["has", "point_count"],
          paint: {
            "circle-color": CLUSTER_HIT_FILL,
            "circle-radius": ["step", ["get", "point_count"], 16, 100, 20, 1000, 24, 5000, 28],
            "circle-stroke-opacity": 0,
            "circle-opacity": 0,
          },
        });
      }
      map.addLayer({
        id: ring2Id,
        type: "circle",
        source: sourceId,
        filter: ["all", ["!", ["has", "point_count"]], ["==", ["get", "__ring2"], true]],
        paint: {
          "circle-color": "rgba(0, 0, 0, 0)",
          "circle-radius": ring2Radius,
          "circle-stroke-color": ["get", "__ring2Color"],
          "circle-stroke-width": 1.4,
          "circle-stroke-opacity": 0.95,
        },
      });
      map.addLayer({
        id: ringId,
        type: "circle",
        source: sourceId,
        filter: ["all", ["!", ["has", "point_count"]], ["==", ["get", "__ring"], true]],
        paint: {
          "circle-color": "rgba(0, 0, 0, 0)",
          "circle-radius": ringRadius,
          "circle-stroke-color": ["get", "__ringColor"],
          "circle-stroke-width": 1.4,
          "circle-stroke-opacity": 0.95,
        },
      });
      map.addLayer({
        id: circleId,
        type: "circle",
        source: sourceId,
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": coverage ? FALLBACK_STATION_COLOR : ["get", "__color"],
          "circle-radius": markerRadius,
          "circle-stroke-color": coverage ? OUTLINE_COLOR : ["get", "__stroke"],
          "circle-stroke-width": coverage ? 1.1 : ["get", "__strokeWidth"],
          "circle-stroke-opacity": 0.95,
          "circle-opacity": coverage ? 0.9 : ["get", "__opacity"],
        },
      });
      map.addLayer({
        id: haloId,
        type: "circle",
        source: sourceId,
        filter: ["all", ["!", ["has", "point_count"]], ["==", ["get", "__fid"], "__none__"]],
        paint: {
          "circle-color": "rgba(0, 0, 0, 0)",
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 8, 8, 11, 11, 15],
          "circle-stroke-color": ACCENT_CSS,
          "circle-stroke-width": 2.4,
          "circle-stroke-opacity": 0.95,
        },
      });
      map.addLayer({
        id: hitId,
        type: "circle",
        source: sourceId,
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": "#000000",
          "circle-opacity": 0,
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 12, 10, 16, 14, 20],
        },
      });
      runtime.mapMode = wantedMode;
    } else {
      const source = map.getSource(sourceId);
      if (source && typeof source.setData === "function") source.setData(computed.fc);
      runtime.mapMode = wantedMode;
    }
    runtime.layers = { circle: circleId, ring: ringId, ring2: ring2Id, halo: haloId, hit: hitId };
    if (doCluster) runtime.layers.cluster = clusterId;
    runtime.clusterMeta = (!coverage && isMosaico && computed.clusterComposition) ? computed.clusterComposition : null;
    if (map.getLayer(clusterId)) {
      map.setPaintProperty(clusterId, "circle-color", CLUSTER_HIT_FILL);
      map.setPaintProperty(clusterId, "circle-stroke-opacity", 0);
      map.setPaintProperty(clusterId, "circle-opacity", 0);
    }
    if (map.getLayer(circleId)) {
      map.setPaintProperty(circleId, "circle-color", coverage ? FALLBACK_STATION_COLOR : ["get", "__color"]);
      map.setPaintProperty(circleId, "circle-radius", markerRadius);
      map.setPaintProperty(circleId, "circle-stroke-color", coverage ? OUTLINE_COLOR : ["get", "__stroke"]);
      map.setPaintProperty(circleId, "circle-stroke-width", coverage ? 1.1 : ["get", "__strokeWidth"]);
      map.setPaintProperty(circleId, "circle-stroke-opacity", 0.95);
      map.setPaintProperty(circleId, "circle-opacity", coverage ? 0.9 : ["get", "__opacity"]);
    }
    if (map.getLayer(ring2Id)) {
      map.setPaintProperty(ring2Id, "circle-radius", ring2Radius);
      map.setPaintProperty(ring2Id, "circle-stroke-color", ["get", "__ring2Color"]);
    }
    if (map.getLayer(ringId)) {
      map.setPaintProperty(ringId, "circle-radius", ringRadius);
      map.setPaintProperty(ringId, "circle-stroke-color", ["get", "__ringColor"]);
    }
    if (map.getLayer(haloId)) map.setPaintProperty(haloId, "circle-stroke-color", ACCENT_CSS);
  }

  function handleLayerLoadError(layer, layerId, err) {
    const runtime = layerRuntime.get(layerId);
    if (runtime) runtime.error = err && err.message ? String(err.message) : "Errore di caricamento";
    const label = layer && layer.label ? String(layer.label) : String(layerId || "");
    const detail = err && err.message ? " (" + err.message + ")" : "";
    const msg = "Impossibile caricare i dati di «" + label + "»" + detail + ". La mappa mostra solo la mappa di base.";
    setLayerStatus(msg, true);
    setAppStatus(msg, true);
    if (state.mapAvailable && map && mapReady) hideAllThematicLayers();
    if (!state.mapAvailable) renderFallbackMap();
    renderLegend();
    renderLayerNotes(layer);
    showToast("Dati del livello non disponibili");
  }

  async function applyDynamicLayer(layer, layerId, seq, options) {
    const opts = options || {};
    const before = layerRuntime.get(layerId);
    let expectedUrl = null;
    if (layer.kind === "air_eea_observations" || layer.kind === "air_station_series") {
      const list = Array.isArray(layer.pollutants) ? layer.pollutants : [];
      let p = list.find(function (x) { return x && normId(x.id) === normId(state.param); }) || null;
      if (!p) p = list.find(function (x) { return x && normId(x.id) === normId(layer.default_pollutant); }) || list[0] || null;
      if (p) {
        let pollutantFile = "";
        if (p.file) pollutantFile = p.file;
        else if (layer.kind === "air_eea_observations") pollutantFile = "aria_eea_" + p.id + ".json";
        else pollutantFile = (layerId.indexOf("puglia") !== -1 ? "aria_puglia_" : "aria_fvg_") + p.id + ".json";
        expectedUrl = dataUrl(pollutantFile);
      }
    } else if (layer.kind === "water_sampling_points" || layer.kind === "mosaico_points") {
      const expectedDataFile = defaultFileFor(layer, layerId, "data_file");
      if (expectedDataFile) expectedUrl = dataUrl(expectedDataFile);
    }
    const needsFetch = !before || !before.geo || !before.data || (expectedUrl !== null && before.dataFile !== expectedUrl);
    if (!needsFetch) {
      if (before.error) before.error = null;
    } else {
      setLayerStatus("Caricamento dei dati del livello in corso…", false);
    }
    try {
      const runtime = await ensureDynamicData(layer, layerId);
      if (seq !== applySeq || state.layer !== layerId) return;
      const computed = buildDynamicComputed(layer, layerId, runtime);
      runtime.computed = computed.fc;
      runtime.computedByFid = new Map();
      for (const feature of computed.fc.features) {
        if (feature && feature.properties) runtime.computedByFid.set(String(feature.properties.__fid), feature);
      }
      runtime.metadata = computed;
      runtime.error = null;
      setLayerStatus("", false);
      if (state.mapAvailable && map && mapReady) {
        hideAllThematicLayers();
        addOrUpdateDynamicMapLayer(layer, layerId, runtime, computed);
        setLayerVisibility([runtime.layers.cluster, runtime.layers.circle, runtime.layers.ring, runtime.layers.ring2, runtime.layers.halo, runtime.layers.hit], "visible");
        updateSelectionFilters();
        scheduleOverlays();
      } else {
        renderFallbackMap();
      }
      renderLegend();
      renderLayerNotes(layer);
      if (!opts.selectorRefresh) renderLayerSelectors(layer);
      syncSelectorValues(layer);
      if (state.selectedPointId && state.selectedPointLayer === layerId) {
        if (!runtime.computedByFid.has(String(state.selectedPointId))) {
          closeDetail({ restoreFocus: false, skipHash: true });
        } else if (document.body.classList.contains("detail-open")) {
          renderDetail();
        } else if (opts.fromHash) {
          if (!hasCameraInInitialHash()) {
            const selected = runtime.computedByFid.get(String(state.selectedPointId));
            const coords = selected && selected.geometry && Array.isArray(selected.geometry.coordinates) ? selected.geometry.coordinates : null;
            const lng = coords ? Number(coords[0]) : NaN;
            const lat = coords ? Number(coords[1]) : NaN;
            if (Number.isFinite(lng) && Number.isFinite(lat)) {
              map.jumpTo({ center: [lng, lat], zoom: Math.max(map.getZoom(), 11) });
              state.mapTouched = true;
            }
          }
          openDetailPanel();
          renderDetail();
        }
      }
      if (opts.fit && shouldAutoFit({ fromHash: !!opts.fromHash })) {
        if (layerId === HOME_LAYER) {
          fitItalia({ duration: 420 });
        } else {
          const bounds = collectionBounds(runtime.geo);
          if (bounds) fitBoundsSafe(bounds, { duration: 420 });
          else fitItalia({ duration: 320 });
        }
      }
      syncHash();
    } catch (err) {
      if (seq !== applySeq || state.layer !== layerId) return;
      handleLayerLoadError(layer, layerId, err);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Applying the active layer to the map (strict single thematic layer) */
  /* ------------------------------------------------------------------ */

  function applyChoroplethToMap(layer) {
    if (!map || !mapReady) return;
    hideAllThematicLayers();
    map.setPaintProperty("municipalities-fill", "fill-color", choroplethExpression(layer, state.layer));
    map.setPaintProperty("municipalities-fill", "fill-opacity", choroplethFillOpacity());
    setLayerVisibility(["municipalities-fill", "municipalities-line", "municipalities-hover", "municipalities-selected"], "visible");
    updateScaleContext();
  }

  function ensureStationsMapMode(mode) {
    if (!map || !mapReady) return;
    const wanted = mode === "coverage" ? "coverage" : "thematic";
    if (stationsMapMode === wanted && map.getSource("stations") && map.getLayer("stations-circle")) return;
    const layerIds = ["stations-cluster", "stations-circle", "stations-selected-halo", "stations-selected", "stations-hit"];
    for (const id of layerIds) {
      if (map.getLayer(id)) map.removeLayer(id);
    }
    if (map.getSource("stations")) {
      try { map.removeSource("stations"); } catch (err) { /* ignore */ }
    }
    const stationData = slimFeatureCollection(stationsGeo || { type: "FeatureCollection", features: [] }, ["variables"]);
    const sourceDef = wanted === "coverage"
      ? { type: "geojson", data: stationData, promoteId: "code", cluster: true, clusterRadius: 40, clusterMaxZoom: 10 }
      : { type: "geojson", data: stationData, promoteId: "code", cluster: false };
    map.addSource("stations", sourceDef);
    for (const def of buildStationMapLayers(wanted)) map.addLayer(def);
    stationsMapMode = wanted;
  }

  function applyStationsToMap(layer) {
    if (!map || !mapReady) return;
    hideAllThematicLayers();
    const wanted = state.vizMode === "coverage" ? "coverage" : "thematic";
    ensureStationsMapMode(wanted);
    setLayerVisibility(["stations-cluster", "stations-circle", "stations-selected-halo", "stations-selected", "stations-hit"], "visible");
    if (map.getLayer("stations-cluster")) {
      map.setPaintProperty("stations-cluster", "circle-color", CLUSTER_HIT_FILL);
      map.setPaintProperty("stations-cluster", "circle-stroke-opacity", 0);
      map.setPaintProperty("stations-cluster", "circle-opacity", 0);
    }
    if (wanted === "coverage") {
      map.setPaintProperty("stations-circle", "circle-color", FALLBACK_STATION_COLOR);
      map.setPaintProperty("stations-circle", "circle-stroke-color", OUTLINE_COLOR);
      map.setPaintProperty("stations-circle", "circle-stroke-width", 1.1);
      map.setPaintProperty("stations-circle", "circle-opacity", 0.9);
      map.setPaintProperty("stations-circle", "circle-radius", ["interpolate", ["linear"], ["zoom"], 4, 2.4, 8, 3.6, 12, 5.4]);
    } else if (isStationVariablesLayer(layer)) {
      const sub = currentSubstance();
      const paint = variablePaint(layer, sub);
      map.setPaintProperty("stations-circle", "circle-color", paint.color);
      map.setPaintProperty("stations-circle", "circle-stroke-color", paint.stroke);
      map.setPaintProperty("stations-circle", "circle-stroke-width", paint.strokeWidth);
      map.setPaintProperty("stations-circle", "circle-opacity", 0.96);
      map.setPaintProperty("stations-circle", "circle-radius", ["interpolate", ["linear"], ["zoom"], 4, 2.9, 6, 4.4, 9, 6.6, 12, 9.5]);
    } else {
      map.setPaintProperty("stations-circle", "circle-color", stationTypeColorExpression(layer));
      map.setPaintProperty("stations-circle", "circle-stroke-color", OUTLINE_COLOR);
      map.setPaintProperty("stations-circle", "circle-stroke-width", 1.1);
      map.setPaintProperty("stations-circle", "circle-opacity", 0.96);
      map.setPaintProperty("stations-circle", "circle-radius", ["interpolate", ["linear"], ["zoom"], 4, 2.9, 6, 4.4, 9, 6.6, 12, 9.5]);
    }
    updateSelectionFilters();
    updateScaleContext();
  }

  function screenDistanceToGeometry(point, geometry) {
    if (!map || !geometry || !Array.isArray(geometry.coordinates)) return Infinity;
    const lng = Number(geometry.coordinates[0]);
    const lat = Number(geometry.coordinates[1]);
    if (!Number.isFinite(lng) || !Number.isFinite(lat)) return Infinity;
    let proj;
    try {
      proj = map.project([lng, lat]);
    } catch (err) {
      return Infinity;
    }
    const dx = proj.x - point.x;
    const dy = proj.y - point.y;
    return Math.sqrt(dx * dx + dy * dy);
  }

  function nearbyStationCodes(point, maxPx) {
    if (!map || !mapReady) return [];
    const limit = typeof maxPx === "number" ? maxPx : 12;
    const box = [[point.x - limit, point.y - limit], [point.x + limit, point.y + limit]];
    let feats = [];
    try {
      feats = map.queryRenderedFeatures(box, { layers: ["stations-hit"] });
    } catch (err) {
      feats = [];
    }
    const seen = new Set();
    const scored = [];
    for (const f of feats) {
      const props = f && f.properties ? f.properties : {};
      if (props.code === null || props.code === undefined) continue;
      const code = String(props.code);
      if (seen.has(code)) continue;
      seen.add(code);
      const station = stationByCode.get(code);
      const geom = (station && station.geometry) || (f && f.geometry);
      const dist = screenDistanceToGeometry(point, geom);
      if (dist <= limit + 1) scored.push({ code: code, dist: dist });
    }
    scored.sort(function (a, b) { return a.dist - b.dist; });
    return scored.map(function (item) { return item.code; });
  }

  function nearbyDynamicFids(point, runtime, maxPx) {
    if (!map || !mapReady || !runtime || !runtime.layers || !runtime.layers.hit) return [];
    const limit = typeof maxPx === "number" ? maxPx : 12;
    const box = [[point.x - limit, point.y - limit], [point.x + limit, point.y + limit]];
    let feats = [];
    try {
      feats = map.queryRenderedFeatures(box, { layers: [runtime.layers.hit] });
    } catch (err) {
      feats = [];
    }
    const seen = new Set();
    const scored = [];
    for (const f of feats) {
      const props = f && f.properties ? f.properties : {};
      const fid = props.__fid !== undefined && props.__fid !== null ? String(props.__fid) : "";
      if (!fid || seen.has(fid)) continue;
      seen.add(fid);
      const computed = runtime.computedByFid ? runtime.computedByFid.get(fid) : null;
      const geom = (computed && computed.geometry) || (f && f.geometry);
      const dist = screenDistanceToGeometry(point, geom);
      if (dist <= limit + 1) scored.push({ fid: fid, dist: dist });
    }
    scored.sort(function (a, b) { return a.dist - b.dist; });
    return scored.map(function (item) { return item.fid; });
  }

  function activeClusterEntries() {
    const layer = currentLayer();
    const out = [];
    if (!layer) return out;
    if (isStationsLayer(layer)) {
      out.push({ layerId: "stations-cluster", sourceId: "stations" });
    } else if (isDynamicPointLayer(layer)) {
      const runtime = layerRuntime.get(state.layer);
      if (runtime && runtime.layers && runtime.layers.cluster) {
        out.push({ layerId: runtime.layers.cluster, sourceId: runtime.sourceId });
      }
    }
    return out;
  }

  function clusterAtPoint(point) {
    if (!map || !mapReady) return null;
    const entries = activeClusterEntries();
    const box = [[point.x - 12, point.y - 12], [point.x + 12, point.y + 12]];
    for (const entry of entries) {
      if (!entry.layerId || !map.getLayer(entry.layerId)) continue;
      let feats = [];
      try {
        feats = map.queryRenderedFeatures(box, { layers: [entry.layerId] });
      } catch (err) {
        feats = [];
      }
      if (feats && feats.length) {
        let best = null;
        let bestDist = Infinity;
        for (const f of feats) {
          const geom = f && f.geometry;
          const coords = geom && Array.isArray(geom.coordinates) ? geom.coordinates : null;
          if (!coords || coords.length < 2) continue;
          let dist = Infinity;
          try {
            const p = map.project([Number(coords[0]), Number(coords[1])]);
            const dx = p.x - point.x;
            const dy = p.y - point.y;
            dist = dx * dx + dy * dy;
          } catch (err) {
            dist = Infinity;
          }
          if (dist < bestDist) {
            bestDist = dist;
            best = f;
          }
        }
        if (best) return { entry: entry, feature: best };
        return { entry: entry, feature: feats[0] };
      }
    }
    return null;
  }

  function clusterNoun() {
    const layer = currentLayer();
    if (!layer) return "elementi";
    if (layer.kind === "mosaico_points") return "record di procedura";
    if (layer.kind === "water_sampling_points") return "punti di campionamento";
    if (layer.kind === "station_points" || layer.kind === "station_variables") return "stazioni";
    if (layer.kind === "air_eea_observations" || layer.kind === "air_station_series") return "stazioni";
    return "elementi";
  }

  function buildClusterTooltip(feature) {
    const props = feature && feature.properties ? feature.properties : {};
    const count = Number(props.point_count);
    const countText = Number.isFinite(count) ? fmtNum(count, 0) : "—";
    const composition = activeClusterComposition();
    const lines = [];
    if (composition && Array.isArray(composition.keys)) {
      const parts = [];
      const labels = Array.isArray(composition.labels) ? composition.labels : [];
      for (let i = 0; i < composition.keys.length; i++) {
        const value = Number(props[composition.keys[i]]);
        if (!Number.isFinite(value) || value <= 0) continue;
        const label = labels[i] ? String(labels[i]) : String(composition.keys[i]);
        parts.push(label + ": " + (fmtNum(value, 0) || String(value)));
      }
      if (parts.length) lines.push(parts.join(" · "));
      lines.push(MOSAICO_CLUSTER_NOTE);
      lines.push("Il numero indica quanti elementi sono raggruppati in questa vista, non la gravità dell'inquinamento.");
    } else {
      lines.push(COVERAGE_CLUSTER_NOTE);
      lines.push("Il numero indica quanti elementi sono raggruppati in questa vista, non la gravità dell'inquinamento.");
    }
    lines.push("Clicca per ingrandire il raggruppamento.");
    return tooltipNode(countText + " " + clusterNoun() + " in questo raggruppamento", lines);
  }

  function zoomIntoCluster(hit, fallbackLngLat) {
    if (!map || !mapReady || !hit || !hit.feature) return;
    const props = hit.feature.properties || {};
    const clusterId = props.cluster_id;
    const coords = hit.feature.geometry && Array.isArray(hit.feature.geometry.coordinates) ? hit.feature.geometry.coordinates : null;
    let center = coords && coords.length >= 2 ? [Number(coords[0]), Number(coords[1])] : null;
    if (fallbackLngLat && fallbackLngLat.lng !== undefined && fallbackLngLat.lat !== undefined) {
      center = [Number(fallbackLngLat.lng), Number(fallbackLngLat.lat)];
    }
    const source = hit.entry && hit.entry.sourceId ? map.getSource(hit.entry.sourceId) : null;
    const finish = function (zoom) {
      if (!map || !mapReady) return;
      const targetZoom = Math.min(14, Math.max(map.getZoom() + 1.5, Number(zoom) || map.getZoom() + 2));
      const target = { zoom: targetZoom };
      if (center && Number.isFinite(center[0]) && Number.isFinite(center[1])) target.center = center;
      if (reducedMotion()) map.jumpTo(target);
      else map.easeTo(Object.assign({ duration: motionDuration(480) }, target));
    };
    if (source && typeof source.getClusterExpansionZoom === "function" && clusterId !== undefined && clusterId !== null) {
      try {
        const result = source.getClusterExpansionZoom(clusterId);
        if (result && typeof result.then === "function") {
          result.then(finish).catch(function () { finish(map.getZoom() + 2); });
        } else {
          finish(result);
        }
        return;
      } catch (err) {
        finish(map.getZoom() + 2);
        return;
      }
    }
    finish(map.getZoom() + 2);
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

  function stationTypeLabel(type) {
    const layer = meta && meta.layers ? meta.layers["aria-stazioni"] : null;
    const classes = layer && Array.isArray(layer.classes) ? layer.classes : [];
    const found = classes.find(function (c) { return c && c.value !== null && c.value !== undefined && normId(c.value) === normId(type); });
    if (found && found.label) return String(found.label);
    return humanizeToken(type);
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
      if (finite !== null) return tooltipNode(title, [codeLine, label + ": " + fmtNum(finite, 0) + " " + STATION_COUNT_NOTE]);
      return tooltipNode(title, [codeLine, label + ": " + ((layer && layer.no_value_label) || "nessun valore numerico") + " (riga di supporto assente)"]);
    }
    const typeLabel = stationTypeLabel(props.station_type);
    return tooltipNode(title, [codeLine, typeLabel ? "Tipo: " + typeLabel : "Stazione di monitoraggio"]);
  }

  function buildDynamicTooltip(layer, fid, runtime) {
    const feature = runtime && runtime.computedByFid ? runtime.computedByFid.get(String(fid)) : null;
    if (!feature || !feature.properties) return tooltipNode("Dettaglio", []);
    const p = feature.properties;
    if (layer.kind === "air_eea_observations") {
      const title = p.name ? String(p.name) : "Stazione " + String(p.code || fid);
      const bits = [];
      if (p.code) bits.push("Codice " + String(p.code));
      if (p.municipality) bits.push(String(p.municipality));
      const lines = [bits.join(" · "), String(p.__valueLabel || "")];
      if (p.__status === "numeric") lines.push("Ora selezionata: " + formatItDateTime(state.time));
      else lines.push("Ora selezionata: " + formatItDateTime(state.time));
      return tooltipNode(title, lines);
    }
    if (layer.kind === "air_station_series") {
      const title = p.name ? String(p.name) : "Stazione " + String(p.id || fid);
      const place = [p.comune, p.provincia].filter(Boolean).join(" · ");
      const lines = [];
      if (place) lines.push(place);
      lines.push(String(p.__valueLabel || ""));
      if (p.__status === "numeric") lines.push(formatItDate(state.date));
      if (p.__flagInsufficient || p.__flagExceed) lines.push("Flag segnalato dalla fonte");
      return tooltipNode(title, lines);
    }
    if (layer.kind === "water_sampling_points") {
      const param = activeWaterParameter(layer, runtime);
      const title = p.name ? String(p.name) : (p.code ? String(p.code) : String(p.id || fid));
      const place = [p.comune, p.provincia].filter(Boolean).join(" · ");
      const lines = [];
      if (place) lines.push(place);
      lines.push((param && param.label ? String(param.label) : "Parametro") + ": " + String(p.__valueLabel || ""));
      if (state.year) lines.push("Anno " + state.year + (p.__date ? " · ultimo dato " + formatItDate(p.__date) : ""));
      return tooltipNode(title, lines);
    }
    if (layer.kind === "mosaico_points") {
      const title = p.municipality ? String(p.municipality) : "Procedura " + String(p.procedure_id || "");
      const place = [p.province, p.region].filter(Boolean).join(" · ");
      const lines = [];
      if (place) lines.push(place);
      lines.push("Stato: " + (p.contamination_status ? String(p.contamination_status) : "non disponibile"));
      let dateText = "—";
      if (p.activation_date_epoch_1970 === true) dateText = "01/01/1970 (data convenzionale)";
      else if (p.activation_date) dateText = formatItDate(p.activation_date);
      else if (p.activation_date_raw) dateText = String(p.activation_date_raw);
      lines.push("Data procedura: " + dateText);
      if (p.__conventional === true) lines.push("Coordinate convenzionali (posizione incerta)");
      if (p.__outside === true) lines.push("Fuori dal comune indicato (posizione incerta)");
      if (p.__unknownMunicipality === true) lines.push("Comune non verificabile (posizione incerta)");
      if (p.procedure_id) lines.push("Procedura " + String(p.procedure_id));
      return tooltipNode(title, lines);
    }
    return tooltipNode("Dettaglio", []);
  }

  /* ------------------------------------------------------------------ */
  /* Map events                                                          */
  /* ------------------------------------------------------------------ */

  function handleMapPointerMove(e, canvas, finePointer) {
    if (!state.ready || !map) return;
    const layer = currentLayer();
    if (!layer) return;
    if (isChoroplethLayer(layer)) {
      const features = map.queryRenderedFeatures(e.point, { layers: ["municipalities-fill"] });
      if (!features || !features.length) {
        clearMuniHover();
        canvas.style.cursor = "";
        hideTooltip();
        return;
      }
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
      return;
    }
    if (isStationsLayer(layer) || isDynamicPointLayer(layer)) {
      const cluster = clusterAtPoint(e.point);
      if (cluster) {
        canvas.style.cursor = "pointer";
        if (finePointer) showTooltip(e.point, buildClusterTooltip(cluster.feature));
        return;
      }
    }
    if (isStationsLayer(layer)) {
      const codes = nearbyStationCodes(e.point, 12);
      if (!codes.length) {
        hoverStationCode = null;
        canvas.style.cursor = "";
        hideTooltip();
        return;
      }
      const code = codes[0];
      canvas.style.cursor = "pointer";
      hoverStationCode = code;
      if (finePointer) showTooltip(e.point, buildStationTooltip(code));
      return;
    }
    if (isDynamicPointLayer(layer)) {
      const runtime = layerRuntime.get(state.layer);
      if (!runtime || !runtime.layers || !runtime.layers.hit || !map.getLayer(runtime.layers.hit)) {
        canvas.style.cursor = "";
        hideTooltip();
        return;
      }
      const fids = nearbyDynamicFids(e.point, runtime, 12);
      if (!fids.length) {
        canvas.style.cursor = "";
        hideTooltip();
        return;
      }
      canvas.style.cursor = "pointer";
      if (finePointer) showTooltip(e.point, buildDynamicTooltip(layer, fids[0], runtime));
      return;
    }
    canvas.style.cursor = "";
    hideTooltip();
  }

  function handleMapClick(e) {
    if (!state.ready || !map) return;
    const layer = currentLayer();
    if (!layer) return;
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
      return;
    }
    if (isStationsLayer(layer) || isDynamicPointLayer(layer)) {
      const cluster = clusterAtPoint(e.point);
      if (cluster) {
        hideTooltip();
        zoomIntoCluster(cluster, e.lngLat);
        return;
      }
    }
    if (isStationsLayer(layer)) {
      const codes = nearbyStationCodes(e.point, 12);
      if (codes.length) {
        selectStation(codes[0], { center: false, candidates: codes });
        return;
      }
      if (state.selectedStation) closeDetail({ restoreFocus: false });
      return;
    }
    if (isDynamicPointLayer(layer)) {
      const runtime = layerRuntime.get(state.layer);
      if (!runtime || !runtime.layers || !runtime.layers.hit || !map.getLayer(runtime.layers.hit)) return;
      const fids = nearbyDynamicFids(e.point, runtime, 12);
      if (fids.length) {
        selectDynamicPoint(fids[0], { candidates: fids });
        return;
      }
      if (state.selectedPointId) closeDetail({ restoreFocus: false });
    }
  }

  function attachMapEvents() {
    if (!map) return;
    const canvas = map.getCanvas();
    const finePointer = window.matchMedia(FINE_POINTER_QUERY).matches;

    map.on("mousemove", function (e) {
      handleMapPointerMove(e, canvas, finePointer);
    });

    map.on("mouseleave", function () {
      clearAllHover();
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

    map.on("move", scheduleMapLabels);
    map.on("zoom", function () {
      scheduleMapLabels();
      updateScaleContext();
    });
    map.on("resize", scheduleMapLabels);
    map.on("idle", scheduleOverlays);

    map.on("moveend", function () {
      scheduleOverlays();
      updateScaleContext();
      if (state.ready) syncHash();
    });
  }

  /* ------------------------------------------------------------------ */
  /* Fallback static canvas map                                          */
  /* ------------------------------------------------------------------ */

  function initFallbackMap() {
    state.mapAvailable = false;
    mapReady = false;
    dom.map.classList.add("map--fallback");
    dom.map.replaceChildren();
    if (dom.mapLabels) {
      dom.mapLabels.replaceChildren();
      dom.mapLabels.hidden = true;
    }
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
    if (!municipalitiesGeo && !municipalitiesPromise) {
      ensureMunicipalities().then(function () {
        if (!state.mapAvailable) renderFallbackMap();
      }).catch(function () { /* fallback remains without silhouette */ });
    }
  }

  function fallbackLayout() {
    const w = dom.map.clientWidth || window.innerWidth;
    const h = dom.map.clientHeight || window.innerHeight;
    const pad = computeItaliaPadding();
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

  function fallbackTracePath(ctx, coords, project) {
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
      if (fallbackTracePath(ctx, sub, project)) any = true;
    }
    return any;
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
    const layer = getDisplayLayer(state.layer) || {};
    const kind = layer.kind || "unavailable";
    const isMuni = isChoroplethLayer(layer);
    const isStations = isStationsLayer(layer);
    const isDynamic = isDynamicPointLayer(layer);

    ctx.lineJoin = "round";
    const fallbackMuniFeatures = municipalitiesGeo && Array.isArray(municipalitiesGeo.features) ? municipalitiesGeo.features : [];
    if (isMuni) {
      for (const feature of fallbackMuniFeatures) {
        const geom = feature && feature.geometry;
        if (!geom) continue;
        const coords = geom.type === "Polygon" || geom.type === "MultiPolygon" ? geom.coordinates : null;
        if (!coords) continue;
        ctx.beginPath();
        fallbackTracePath(ctx, coords, project);
        ctx.fillStyle = fallbackMuniColor(feature.properties || {}, layer, state.layer);
        ctx.fill("evenodd");
        ctx.lineWidth = 0.35;
        ctx.strokeStyle = BORDER_COLOR;
        ctx.stroke();
      }
    } else {
      // Neutral land silhouette as a basemap-less orientation backdrop; the
      // previous choropleth fill is never left visible on other layers.
      for (const feature of fallbackMuniFeatures) {
        const geom = feature && feature.geometry;
        if (!geom) continue;
        const coords = geom.type === "Polygon" || geom.type === "MultiPolygon" ? geom.coordinates : null;
        if (!coords) continue;
        ctx.beginPath();
        fallbackTracePath(ctx, coords, project);
        ctx.fillStyle = LAND_NEUTRAL;
        ctx.fill("evenodd");
        ctx.lineWidth = 0.25;
        ctx.strokeStyle = BORDER_COLOR;
        ctx.stroke();
      }
    }

    if (isStations) {
      let colorFor = null;
      if (layer.kind === "station_points") {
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
      if (state.vizMode === "coverage") {
        colorFor = function () { return FALLBACK_STATION_COLOR; };
      }
      const radius = isMobile() ? 2.4 : 3;
      const fallbackStationFeatures = stationsGeo && Array.isArray(stationsGeo.features) ? stationsGeo.features : [];
      for (const feature of fallbackStationFeatures) {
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
    } else if (isDynamic) {
      const runtime = layerRuntime.get(state.layer);
      if (runtime && runtime.computed && Array.isArray(runtime.computed.features)) {
        for (const feature of runtime.computed.features) {
          const geom = feature && feature.geometry;
          if (!geom || !Array.isArray(geom.coordinates)) continue;
          const xy = project(Number(geom.coordinates[0]), Number(geom.coordinates[1]));
          const p = feature.properties || {};
          ctx.beginPath();
          ctx.arc(xy[0], xy[1], Math.max(2, Number(p.__radius) || 2.8), 0, Math.PI * 2);
          if (state.vizMode === "coverage") {
            ctx.fillStyle = FALLBACK_STATION_COLOR;
            ctx.fill();
            ctx.lineWidth = 1.1;
            ctx.strokeStyle = OUTLINE_COLOR;
            ctx.stroke();
          } else if (p.__status === "below_loq") {
            ctx.fillStyle = NO_VALUE_FILL;
            ctx.fill();
            ctx.lineWidth = 1.5;
            ctx.strokeStyle = p.__stroke || ACCENT_CSS;
            ctx.stroke();
          } else {
            ctx.fillStyle = p.__color || MISSING_POINT_COLOR;
            ctx.fill();
            ctx.lineWidth = 0.8;
            ctx.strokeStyle = p.__stroke || "#ffffff";
            ctx.stroke();
          }
        }
      }
    }
  }

  /* ------------------------------------------------------------------ */
  /* Panel, categories, discovery, selectors                             */
  /* ------------------------------------------------------------------ */

  function setLayerStatus(text, isError) {
    if (!dom.layerStatus) return;
    if (!text) {
      dom.layerStatus.hidden = true;
      dom.layerStatus.textContent = "";
      dom.layerStatus.classList.remove("is-error");
      return;
    }
    dom.layerStatus.hidden = false;
    dom.layerStatus.textContent = String(text);
    dom.layerStatus.classList.toggle("is-error", !!isError);
  }

  function renderCategories() {
    const host = dom.categoryStripInner;
    if (!host) return;
    host.replaceChildren();
    const cats = getCategories();
    for (const cat of cats) {
      if (!cat || !cat.id) continue;
      const active = cat.id === state.category;
      const btn = el("button", {
        type: "button",
        class: "cat-pill" + (active ? " is-active" : ""),
        "data-category": cat.id,
        "aria-pressed": active ? "true" : "false",
        text: cat.short_label || cat.label,
      });
      btn.addEventListener("click", (function (catId) {
        return function () { onCategoryClick(catId); };
      })(cat.id));
      host.appendChild(btn);
    }
    syncCategoryButtons();
  }

  function syncCategoryButtons() {
    const buttons = document.querySelectorAll("[data-category]");
    for (const btn of buttons) {
      const active = btn.dataset.category === state.category;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function normalizeDiscoverySelectors(rawSelectors) {
    const out = {};
    if (!rawSelectors) return out;
    if (Array.isArray(rawSelectors)) {
      for (const item of rawSelectors) {
        if (!item || typeof item !== "object") continue;
        const key = item.id || item.key || item.name;
        if (key && item.value !== undefined) out[String(key)] = item.value;
      }
    } else if (typeof rawSelectors === "object") {
      for (const key of Object.keys(rawSelectors)) {
        const value = rawSelectors[key];
        if (value !== undefined && value !== null && value !== "") out[String(key)] = value;
      }
    }
    const aliases = { pollutant: "param", parameter: "param", year: "year", matrix: "matrix", time: "time", date: "date", status: "status", uncertainty: "uncertainty" };
    for (const alias of Object.keys(aliases)) {
      if (out[alias] !== undefined && out[aliases[alias]] === undefined) out[aliases[alias]] = out[alias];
    }
    return out;
  }

  function renderDiscoveryContext(entry) {
    activeDiscoveryEntry = entry || null;
    state.discovery = entry ? entry.id : null;
    if (!dom.discoveryContext) return;
    if (!entry) {
      dom.discoveryContext.hidden = true;
      document.body.classList.remove("discovery-context-open");
      if (dom.discoveryContextTitle) dom.discoveryContextTitle.textContent = "";
      if (dom.discoveryContextMeta) dom.discoveryContextMeta.textContent = "";
      if (dom.discoveryContextText) dom.discoveryContextText.textContent = "";
      return;
    }
    dom.discoveryContextTitle.textContent = plainItalian(entry.question);
    const metaParts = [];
    if (entry.coverage) metaParts.push("Copertura: " + plainItalian(entry.coverage));
    if (entry.period) metaParts.push("Periodo: " + plainItalian(entry.period));
    dom.discoveryContextMeta.textContent = metaParts.join(" · ");
    const contextText = isCompactViewport()
      ? (entry.shortContext || entry.context || "")
      : (entry.context || entry.shortContext || "");
    dom.discoveryContextText.textContent = plainItalian(contextText);
    dom.discoveryContextText.hidden = !contextText;
    dom.discoveryContext.hidden = false;
    document.body.classList.add("discovery-context-open");
  }

  function renderDiscovery() {
    const host = dom.discoveryStripInner;
    if (!host) return;
    const content = window.TIContent && window.TIContent.DISCOVERY ? window.TIContent.DISCOVERY : null;
    let rawList = [];
    if (Array.isArray(content)) rawList = content.slice();
    else if (content && typeof content === "object") rawList = Object.keys(content).map(function (key) {
      const value = content[key];
      return value && typeof value === "object" ? Object.assign({ id: key }, value) : null;
    }).filter(Boolean);
    if (!rawList.length) rawList = DISCOVERY_FALLBACK.slice();
    const normalized = [];
    for (let i = 0; i < rawList.length; i++) {
      const raw = rawList[i];
      if (!raw || typeof raw !== "object") continue;
      const question = String(raw.question || raw.label || raw.title || "").trim();
      const layer = String(raw.layer || raw.target_layer || "");
      if (!question || !layer) continue;
      normalized.push({
        id: String(raw.id || raw.key || raw.slug || ("discovery-" + i)),
        question: plainItalian(question),
        coverage: raw.coverage ? plainItalian(String(raw.coverage)) : "",
        period: raw.period ? plainItalian(String(raw.period)) : "",
        context: raw.context ? plainItalian(String(raw.context)) : "",
        shortContext: raw.shortContext ? plainItalian(String(raw.shortContext)) : "",
        layer: layer,
        category: String(raw.category || raw.target_category || ""),
        selectors: normalizeDiscoverySelectors(raw.selectors),
      });
    }
    discoveryEntries = normalized.length ? normalized : DISCOVERY_FALLBACK.slice();
    host.replaceChildren();
    for (const entry of discoveryEntries) {
      const btn = el("button", {
        type: "button",
        class: "discovery-chip",
        "data-discovery": entry.id,
        "data-target-category": entry.category,
        "data-target-layer": entry.layer,
        "aria-pressed": "false",
      });
      btn.append(el("span", { text: entry.question }), el("span", { class: "discovery-chip-state", text: "In vista", hidden: true }));
      host.appendChild(btn);
    }
    let disabledLabel = "Emissioni industriali — non disponibili";
    let disabledTitle = "Dati non disponibili in questa versione";
    if (content && content.emissioni && typeof content.emissioni === "object") {
      if (content.emissioni.label) disabledLabel = String(content.emissioni.label);
      if (content.emissioni.context) disabledTitle = String(content.emissioni.context);
    }
    const disabled = el("button", {
      type: "button",
      class: "discovery-chip discovery-chip--disabled",
      "aria-disabled": "true",
      title: disabledTitle,
      "data-discovery": "emissioni",
    });
    disabled.append(el("span", { text: disabledLabel }));
    host.appendChild(disabled);
    syncDiscoveryStrip();
  }

  function syncDiscoveryStrip() {
    const buttons = document.querySelectorAll("[data-discovery]");
    for (const btn of buttons) {
      if (btn.getAttribute("aria-disabled") === "true") continue;
      const active = !!state.discovery && btn.dataset.discovery === state.discovery;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      const stateSpan = btn.querySelector(".discovery-chip-state");
      if (stateSpan) stateSpan.hidden = !active;
    }
    syncDiscoveryOverflow();
  }

  function syncDiscoveryOverflow() {
    if (!dom.discoveryStrip || !dom.discoveryStripInner) return;
    const inner = dom.discoveryStripInner;
    const scrollable = inner.scrollWidth > inner.clientWidth + 2;
    const atStart = inner.scrollLeft <= 2;
    const atEnd = inner.scrollLeft + inner.clientWidth >= inner.scrollWidth - 2;
    dom.discoveryStrip.classList.toggle("is-scrollable", scrollable);
    dom.discoveryStrip.classList.toggle("at-start", atStart);
    dom.discoveryStrip.classList.toggle("at-end", atEnd);
  }

  function scrollActiveLayerIntoView() {
    if (!dom.explorerPanel || !dom.layerOptions) return;
    const views = dom.explorerPanel.querySelector(".panel-views");
    if (!views || !views.clientHeight) return;
    const activeId = String(state.layer || "");
    const cards = dom.layerOptions.querySelectorAll(".layer-option");
    let active = null;
    for (const card of cards) {
      if (card.dataset.layer === activeId) {
        active = card;
        break;
      }
    }
    if (!active) active = dom.layerOptions.querySelector(".layer-option.is-active");
    if (!active) return;
    const containerRect = views.getBoundingClientRect();
    const cardRect = active.getBoundingClientRect();
    if (!cardRect.height) return;
    const margin = 6;
    if (cardRect.top >= containerRect.top + margin && cardRect.bottom <= containerRect.bottom - margin) return;
    const offset = cardRect.top - containerRect.top;
    const target = Math.max(0, Math.round(views.scrollTop + offset - margin));
    views.scrollTop = target;
  }

  function syncLayerSheetAria() {
    if (!dom.explorerPanel) return;
    const open = isOpenPanel(dom.explorerPanel);
    dom.explorerPanel.setAttribute("aria-hidden", open ? "false" : "true");
    dom.explorerPanel.inert = !open;
    if (dom.layersFab) {
      dom.layersFab.setAttribute("aria-expanded", open ? "true" : "false");
      dom.layersFab.setAttribute("aria-controls", "explorer-panel");
    }
    if (dom.legendLayers) {
      dom.legendLayers.setAttribute("aria-expanded", open ? "true" : "false");
      dom.legendLayers.setAttribute("aria-controls", "explorer-panel");
    }
  }

  function openExplorerSheet(opts) {
    if (!dom.explorerPanel) return;
    const options = opts || {};
    if (isMobile() && document.body.classList.contains("detail-open")) closeDetail({ restoreFocus: false, skipHash: true });
    if (isMobile() && document.body.classList.contains("dashboard-open")) hideDashboard({ silent: true });
    document.body.classList.add("sheet-open");
    dom.explorerPanel.classList.remove("is-collapsed");
    dom.explorerPanel.classList.add("is-open");
    dom.explorerPanel.removeAttribute("aria-hidden");
    dom.explorerPanel.inert = false;
    syncLayerSheetAria();
    if (dom.panelGrab) dom.panelGrab.setAttribute("aria-expanded", "true");
    if (options.focus !== false) {
      const activeTab = dom.categoryStripInner ? dom.categoryStripInner.querySelector(".cat-pill.is-active") : null;
      const target = dom.panelClose || activeTab;
      if (target) {
        try { target.focus({ preventScroll: true }); } catch (err) { target.focus(); }
      }
    }
    scrollActiveLayerIntoView();
    window.requestAnimationFrame(function () { scrollActiveLayerIntoView(); });
  }

  function hideExplorerSheet(opts) {
    if (!dom.explorerPanel) return;
    const options = opts || {};
    const wasOpen = isOpenPanel(dom.explorerPanel);
    document.body.classList.remove("sheet-open");
    dom.explorerPanel.classList.remove("is-open");
    dom.explorerPanel.classList.remove("is-collapsed");
    dom.explorerPanel.setAttribute("aria-hidden", "true");
    dom.explorerPanel.inert = true;
    syncLayerSheetAria();
    if (dom.panelGrab) dom.panelGrab.setAttribute("aria-expanded", "false");
    if (options.restoreFocus && wasOpen) {
      const target = dom.layersFab || dom.legendLayers;
      if (target) {
        try { target.focus({ preventScroll: true }); } catch (err) { target.focus(); }
      }
    }
  }

  function closeExplorerSheetFromUi(opts) {
    if (!isOpenPanel(dom.explorerPanel)) return;
    const options = opts || {};
    hideExplorerSheet({ restoreFocus: options.restoreFocus !== false });
  }

  function toggleLayerSheet() {
    if (isOpenPanel(dom.explorerPanel)) hideExplorerSheet({ restoreFocus: true });
    else openExplorerSheet({ focus: true });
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

  function onCategoryClick(categoryId) {
    const cat = categoryById(categoryId);
    if (!cat) return;
    const target = chooseLayerForCategory(cat);
    if (!target) {
      const fallbackId = "missing-" + categoryId;
      activateLayer(fallbackId, { category: categoryId, sheet: "open" });
      return;
    }
    const targetLayer = getLayer(target);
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
    const targetKind = targetLayer ? targetLayer.kind : "";
    const sheetMode = targetKind === "terms_index" || (targetLayer && isUnavailableLayer(targetLayer)) ? "open" : "close";
    activateLayer(target, { sheet: sheetMode });
  }

  function activateLayer(layerId, opts) {
    const options = opts || {};
    const id = String(layerId || "");
    if (!id || !meta) return;
    let layer = getLayer(id);
    if (!layer && options.category) {
      layer = getSyntheticLayer(id, options.category);
    }
    if (!layer) layer = getDisplayLayer(id);
    if (!layer) return;
    const previousId = state.layer;
    const layerChanged = previousId !== id;
    const cat = (layer.category && categoryById(layer.category)) || categoryById(options.category) || categoryById(state.category) || {
      id: layer.category || options.category || HOME_CATEGORY,
      label: categoryLabelFallback(layer.category || options.category || HOME_CATEGORY),
    };
    state.category = cat.id;
    state.layer = id;
    const geo = isGeographicLayer(layer);
    if (geo) {
      state.mapLayer = id;
      state.previousGeoLayer = id;
      if (!state.lastLayers) state.lastLayers = {};
      state.lastLayers[cat.id] = id;
      if (isStationVariablesLayer(layer)) ensureSubstance();
    } else if (!state.previousGeoLayer || !getLayer(state.previousGeoLayer) || !isGeographicLayer(getLayer(state.previousGeoLayer))) {
      state.previousGeoLayer = getLayer(HOME_LAYER) && isGeographicLayer(getLayer(HOME_LAYER)) ? HOME_LAYER : defaultGeoLayer();
    }

    if (options.resetSelectors) delete state.layerState[id];
    if (!options.preserveSelectors) applySelectorsForLayer(layer, id, !!options.fromHash);
    if (options.selectorOverrides && typeof options.selectorOverrides === "object") {
      for (const key of Object.keys(options.selectorOverrides)) {
        if (["param", "time", "date", "year", "matrix", "status", "uncertainty"].indexOf(key) !== -1) state[key] = options.selectorOverrides[key];
      }
      saveLayerState(id);
    }

    if (layerChanged && !options.keepSelection) {
      state.pointCandidates = [];
      state.pointCandidatesLayer = null;
      if (isUnavailableLayer(layer) || layer.kind === "terms_index" || layer.kind === "non_geo_dashboard" || isDynamicPointLayer(layer)) {
        if (isDynamicPointLayer(layer) && state.selectedPointLayer === id) {
          // same point layer after selector refresh: keep selection
        } else {
          clearSelectionOnly({ close: true });
        }
      } else if (isChoroplethLayer(layer)) {
        if (state.selectedStation || state.selectedPointId) clearSelectionOnly({ close: true });
      } else if (isStationsLayer(layer)) {
        if (state.selectedMunicipality || state.selectedPointId) clearSelectionOnly({ close: true });
      }
    }
    if (layer.kind !== "non_geo_dashboard") {
      hideDashboard({ silent: true });
    }

    if (options.discovery) {
      const entry = discoveryEntries.find(function (item) { return item.id === options.discovery; }) || null;
      if (entry) renderDiscoveryContext(entry);
    } else if (layerChanged && activeDiscoveryEntry) {
      renderDiscoveryContext(null);
    }

    syncCategoryButtons();
    syncDiscoveryStrip();
    renderPanel();
    renderLegend();
    renderLayerSelectors(layer);
    updateScaleContext();
    hideTooltip();
    clearAllHover();
    if (state.mapAvailable && map && mapReady) {
      hideAllThematicLayers();
      scheduleClusterBadges();
    }

    const sheetMode = options.sheet || "auto";
    if (layer.kind === "terms_index" || isUnavailableLayer(layer)) {
      openExplorerSheet({ focus: !options.fromHash });
    } else if (isDashboardLayer(layer)) {
      hideExplorerSheet({ restoreFocus: false });
    } else if (sheetMode === "open") {
      openExplorerSheet({ focus: !options.fromHash });
    } else if (sheetMode === "close" || sheetMode === "auto") {
      hideExplorerSheet({ restoreFocus: false });
    }

    applySeq++;
    const seq = applySeq;
    if (geo) {
      if (isDynamicPointLayer(layer)) {
        applyDynamicLayer(layer, id, seq, {
          fit: options.fit !== false,
          fromHash: !!options.fromHash,
          skipHash: !!options.skipHash,
          selectorRefresh: false,
        });
      } else if (isChoroplethLayer(layer)) {
        setLayerStatus(municipalitiesGeo ? "" : "Caricamento dei dati del livello in corso…", false);
        ensureMunicipalities().then(function () {
          if (seq !== applySeq || state.layer !== id) return;
          setLayerStatus("", false);
          if (state.mapAvailable && map && mapReady) {
            applyChoroplethToMap(layer);
            updateSelectionFilters();
            if (options.fit !== false && shouldAutoFit({ fromHash: !!options.fromHash })) fitItalia({ duration: 320 });
            scheduleOverlays();
          } else {
            renderFallbackMap();
          }
          renderLegend();
          renderLayerNotes(layer);
          renderLayerSelectors(layer);
          syncSelectorValues(layer);
          if (!options.skipHash) syncHash();
        }).catch(function (err) {
          if (seq !== applySeq || state.layer !== id) return;
          handleLayerLoadError(layer, id, err);
        });
      } else if (isStationsLayer(layer)) {
        setLayerStatus(stationsGeo ? "" : "Caricamento dei dati del livello in corso…", false);
        ensureStations().then(function () {
          if (seq !== applySeq || state.layer !== id) return;
          setLayerStatus("", false);
          if (state.mapAvailable && map && mapReady) {
            applyStationsToMap(layer);
            updateSelectionFilters();
            if (options.fit !== false && shouldAutoFit({ fromHash: !!options.fromHash })) fitItalia({ duration: 320 });
            scheduleOverlays();
          } else {
            renderFallbackMap();
          }
          renderLegend();
          renderLayerNotes(layer);
          renderLayerSelectors(layer);
          syncSelectorValues(layer);
          if (!options.skipHash) syncHash();
        }).catch(function (err) {
          if (seq !== applySeq || state.layer !== id) return;
          handleLayerLoadError(layer, id, err);
        });
      }
    } else {
      setLayerStatus("", false);
      if (state.mapAvailable && map && mapReady) {
        hideAllThematicLayers();
        updateSelectionFilters();
      } else {
        renderFallbackMap();
      }
      if (layer.kind === "terms_index") {
        setLayerStatus(termsDataLoaded ? "" : "Caricamento dei dati del livello in corso…", false);
        ensureTerms().then(function () {
          if (seq !== applySeq || state.layer !== id) return;
          setLayerStatus("", false);
          renderPanel();
          renderTermsView(layer);
          if (!options.skipHash) syncHash();
        }).catch(function (err) {
          if (seq !== applySeq || state.layer !== id) return;
          handleLayerLoadError(layer, id, err);
        });
      } else if (isDashboardLayer(layer)) {
        openDashboard(layer);
        renderDashboardLoading(layer);
        if (layerChanged && shouldAutoFit({ fromHash: !!options.fromHash })) fitItalia({ duration: 320 });
        loadDashboardForLayer(layer, id, seq);
      } else {
        if (state.mapAvailable && map && mapReady && layerChanged && shouldAutoFit({ fromHash: !!options.fromHash })) fitItalia({ duration: 320 });
        if (!options.skipHash) syncHash();
      }
    }
  }

  function renderPanel() {
    const layer = getDisplayLayer(state.layer);
    if (!layer) return;
    const kind = layer.kind;
    const isTerms = kind === "terms_index";
    const isUnavailable = isUnavailableLayer(layer);
    document.body.classList.toggle("terms-mode", isTerms);
    document.body.classList.toggle("unavailable-mode", isUnavailable);
    dom.explorerPanel.classList.toggle("is-terms", isTerms);
    dom.explorerPanel.classList.toggle("is-unavailable", isUnavailable);
    dom.layersView.hidden = isTerms || isUnavailable;
    dom.termsView.hidden = !isTerms;
    dom.unavailableView.hidden = !isUnavailable;
    syncCategoryButtons();
    syncDiscoveryStrip();
    if (isTerms) renderTermsView(layer);
    else if (isUnavailable) renderUnavailableView(layer);
    else renderLayersView(layer);
    syncPanelCloseButton();
    const views = dom.explorerPanel.querySelector(".panel-views");
    if (views) {
      if (isTerms || isUnavailable) views.scrollTop = 0;
      else {
        views.scrollTop = 0;
        scrollActiveLayerIntoView();
        window.requestAnimationFrame(function () { scrollActiveLayerIntoView(); });
      }
    }
  }

  function syncPanelCloseButton() {
    if (!dom.panelClose) return;
    const layer = getDisplayLayer(state.layer);
    const nonGeo = layer && (!isGeographicLayer(layer) || isUnavailableLayer(layer));
    dom.panelClose.setAttribute("aria-label", nonGeo ? "Chiudi e torna alla mappa" : "Chiudi pannello");
  }

  function layerIconInfo(layer, layerId) {
    if (!layer) return { name: "map", tone: "" };
    if (isUnavailableLayer(layer)) return { name: "warning", tone: "accent" };
    if (layer.kind === "station_points") return { name: "pin", tone: "gold" };
    if (layer.kind === "station_variables") return { name: "bars", tone: "" };
    if (layer.kind === "air_eea_observations" || layer.kind === "air_station_series") return { name: "bars", tone: "gold" };
    if (layer.kind === "water_sampling_points") return { name: "pin", tone: "" };
    if (layer.kind === "mosaico_points") return { name: "pin", tone: "accent" };
    if (layer.kind === "non_geo_dashboard") return { name: "bars", tone: "gold" };
    if (layer.kind === "terms_index") return { name: "search", tone: "" };
    if (isWasteLayer(layer, layerId)) return { name: "trash", tone: "" };
    return { name: "map", tone: "accent" };
  }

  function renderLayersView(layer) {
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    const catId = cat ? cat.id : state.category;
    dom.layersTitle.textContent = plainItalian(cat ? cat.label : categoryLabelFallback(catId));
    dom.layersSubtitle.textContent = CATEGORY_COPY[catId] || "Scegli un livello per cambiare i colori della mappa.";

    const options = [];
    for (const id of Object.keys(meta.layers || {})) {
      const l = meta.layers[id];
      if (!l || l.category !== catId) continue;
      options.push({ id: id, layer: l });
    }
    const activeIndex = options.findIndex(function (opt) { return opt.id === state.layer; });
    const orderedOptions = activeIndex >= 0
      ? options.filter(function (opt) { return opt.id !== state.layer; }).concat([options[activeIndex]])
      : options;
    dom.layerOptions.replaceChildren();
    if (!orderedOptions.length) {
      dom.layerOptions.append(el("p", { class: "terms-empty", text: "Nessun livello disponibile per questa categoria nel rilascio locale." }));
    }
    for (const opt of orderedOptions) {
      const l = opt.layer;
      const active = opt.id === state.layer;
      const fullLabel = plainItalian(l.label || opt.id);
      const visibleTitle = plainItalian(l.short_label || l.label || opt.id);
      const btn = el("button", {
        type: "button",
        class: "layer-option" + (active ? " is-active" : ""),
        "aria-pressed": active ? "true" : "false",
        "aria-label": fullLabel,
        title: fullLabel,
        dataset: { layer: opt.id },
      });
      const iconInfo = layerIconInfo(l, opt.id);
      const iconBox = el("span", { class: "layer-option-icon" + (iconInfo.tone ? " layer-option-icon--" + iconInfo.tone : "") });
      iconBox.append(iconEl(iconInfo.name));
      const text = el("span", { class: "layer-option-text" });
      text.append(el("span", { class: "layer-option-title", text: visibleTitle }));
      const metaBits = dedupeMetaTokens([plainItalian(layerPeriod(l)), plainItalian(l.source_short || l.source || "")]);
      text.append(el("span", { class: "layer-option-meta", text: metaBits.join(" · ") || plainItalian(l.short_label || "") }));
      const check = el("span", { class: "layer-option-check" });
      check.append(iconEl("check"));
      btn.append(iconBox, text, check);
      btn.addEventListener("click", (function (targetId) {
        return function () {
          if (targetId === state.layer) {
            const activeLayer = getDisplayLayer(targetId);
            if (activeLayer && isDashboardLayer(activeLayer)) {
              openDashboard(activeLayer);
              if (isMobile() && document.body.classList.contains("sheet-open")) hideExplorerSheet();
              loadDashboardForLayer(activeLayer, targetId, ++applySeq);
            } else if (isMobile()) hideExplorerSheet();
            return;
          }
          const target = getLayer(targetId);
          const targetKind = target ? target.kind : "";
          const sheetMode = isMobile() ? (targetKind === "terms_index" ? "keep" : "close") : "auto";
          activateLayer(targetId, { sheet: sheetMode });
        };
      })(opt.id));
      dom.layerOptions.append(btn);
    }

    const isVars = isStationVariablesLayer(layer);
    dom.substanceBlock.hidden = !isVars;
    if (isVars) {
      const subs = getMapSubstances();
      const cur = currentSubstance();
      const activeId = cur ? normId(cur.id) : "";
      dom.substanceChips.replaceChildren();
      for (const s of subs) {
        const active = normId(s.id) === activeId;
        const chip = el("button", { type: "button", class: "chip" + (active ? " is-active" : ""), "aria-pressed": active ? "true" : "false", title: s.name ? String(s.name) : prettySubstanceLabel(s) });
        chip.append(el("span", { text: prettySubstanceLabel(s) }));
        chip.addEventListener("click", function () { setSubstance(s.id, { sheet: "close" }); });
        dom.substanceChips.append(chip);
      }
    }

    renderLayerSelectors(layer);

    const description = layer.description ? sanitizePrimaryCopy(layer.description) : "";
    let disclaimer = "";
    if (isVars) disclaimer = "Il colore rappresenta " + STATION_COUNT_NOTE + ".";
    else if (layer.kind === "station_points") disclaimer = "I punti mostrano stazioni del registro GRINS, non la copertura del monitoraggio.";
    else if (layer.kind === "air_eea_observations") disclaimer = capitalise(EEA_TIME_NOTE);
    else if (layer.kind === "air_station_series") disclaimer = SERIES_NO_AGG_NOTE;
    else if (layer.kind === "water_sampling_points") disclaimer = "Nessuna aggregazione; valori sotto limite come categorie, non zero.";
    else if (layer.kind === "mosaico_points") disclaimer = capitalise(MOSAICO_CAVEAT);
    else if (layer.kind === "non_geo_dashboard") disclaimer = sanitizePrimaryCopy(layer.caveat_short || layer.caveat || EFSA_NO_SCALE_NOTE) || "Dati riportati dalla fonte.";
    let contextNote = "";
    if (layer.id === "aria-fvg") contextNote = "In Aria trovi anche le osservazioni orarie EEA (gennaio 2024) e le serie giornaliere della Puglia (2023): cambia livello per esplorarle.";
    const showDash = layer.kind === "non_geo_dashboard" && !isUnavailableLayer(layer);
    dom.openDashboardBtn.hidden = !showDash;
    dom.layerCallout.hidden = !(description || disclaimer || contextNote || showDash);
    dom.layerContextNote.textContent = plainItalian(contextNote);
    dom.layerContextNote.hidden = !contextNote;
    dom.layerDescription.textContent = plainItalian(description);
    dom.layerDescription.hidden = !description;
    dom.layerDisclaimer.textContent = plainItalian(disclaimer);
    dom.layerDisclaimer.hidden = !disclaimer;
    renderLayerNotes(layer);
  }

  function makeSelectField(labelText, id, options, value, onChange) {
    const field = el("div", { class: "selector-field" });
    field.append(el("label", { class: "selector-label", for: id, text: labelText }));
    const select = el("select", { id: id, class: "selector-select" });
    let matched = false;
    for (const opt of options) {
      const option = el("option", { value: opt.value, text: opt.label });
      if (String(opt.value) === String(value)) {
        option.selected = true;
        matched = true;
      }
      select.append(option);
    }
    if (!matched && value !== null && value !== undefined && value !== "") {
      const extra = el("option", { value: String(value), text: String(value) });
      extra.selected = true;
      select.append(extra);
    }
    select.addEventListener("change", function () { onChange(select.value); });
    field.append(select);
    return field;
  }

  function waterDisplayYear(layer) {
    if (state.year !== null && state.year !== undefined && state.year !== "") return String(state.year);
    const y = waterYearFromLayer(layer);
    if (y) return y;
    if (layer && layer.id === "acqua-lombardia") return "2016";
    return "—";
  }

  function renderLayerSelectors(layer) {
    if (!dom.layerSelectors) return;
    dom.layerSelectors.replaceChildren();
    let count = 0;
    const kind = layer.kind;

    if (kind === "air_eea_observations") {
      const list = (Array.isArray(layer.pollutants) ? layer.pollutants : []).map(function (p) {
        const label = (p.label || p.id) + (p.name ? " — " + p.name : "") + (p.unit ? " (" + prettyUnit(p.unit) + ")" : "");
        return { value: String(p.id), label: label };
      });
      if (list.length) {
        dom.layerSelectors.append(makeSelectField("Inquinante", "selector-param", list, state.param, function (value) {
          handleSelectorChange("param", value);
        }));
        count++;
      }
      const timeField = el("div", { class: "selector-field" });
      timeField.append(el("span", { class: "selector-label", text: "Ora selezionata" }));
      const timeControl = el("div", { id: "time-control", class: "selector-time-row" });
      timeField.append(timeControl);
      dom.layerSelectors.append(timeField);
      renderTimeControl(layer);
      count++;
    } else if (kind === "air_station_series") {
      const list = (Array.isArray(layer.pollutants) ? layer.pollutants : []).map(function (p) {
        const label = (p.label || p.id) + (p.name ? " — " + p.name : "") + (p.unit ? " (" + prettyUnit(p.unit) + ")" : "");
        return { value: String(p.id), label: label };
      });
      if (list.length) {
        dom.layerSelectors.append(makeSelectField("Inquinante", "selector-param", list, state.param, function (value) {
          handleSelectorChange("param", value);
        }));
        count++;
      }
      const dateSel = selectorDef(layer, "date");
      const field = el("div", { class: "selector-field" });
      field.append(el("label", { class: "selector-label", for: "selector-date", text: "Data" }));
      const input = el("input", { id: "selector-date", class: "selector-input", type: "date" });
      if (dateSel && dateSel.min) input.setAttribute("min", String(dateSel.min));
      if (dateSel && dateSel.max) input.setAttribute("max", String(dateSel.max));
      if (state.date) input.value = String(state.date);
      input.addEventListener("change", function () {
        if (!input.value) return;
        handleSelectorChange("date", input.value);
      });
      field.append(input);
      dom.layerSelectors.append(field);
      count++;
    } else if (kind === "water_sampling_points") {
      const runtime = layerRuntime.get(state.layer);
      const data = runtime && runtime.data ? runtime.data : null;
      const paramSel = selectorDef(layer, "parameter");
      let paramOptions = selectorOptionList(paramSel);
      if (!paramOptions.length && data && Array.isArray(data.parameters)) {
        paramOptions = data.parameters.map(function (p) {
          const label = (p.label || p.id) + (p.unit ? " (" + prettyUnit(p.unit) + ")" : "");
          return { value: String(p.id), label: label };
        });
      }
      if (!paramOptions.length && Array.isArray(layer.parameters)) {
        paramOptions = layer.parameters.map(function (p) {
          if (p && typeof p === "object") return { value: String(p.id || p.value), label: String(p.label || p.id || p.value) };
          return { value: String(p), label: String(p) };
        });
      }
      if (paramOptions.length) {
        dom.layerSelectors.append(makeSelectField("Parametro", "selector-param", paramOptions, state.param, function (value) {
          handleSelectorChange("param", value);
        }));
        count++;
      }
      const yearSel = selectorDef(layer, "year");
      if (yearSel) {
        const yearOptions = selectorOptionList(yearSel);
        dom.layerSelectors.append(makeSelectField("Anno", "selector-year", yearOptions, state.year, function (value) {
          handleSelectorChange("year", value);
        }));
        count++;
      } else {
        const fixed = el("div", { class: "selector-fixed" });
        fixed.append(el("span", { text: "Anno" }), el("strong", { text: waterDisplayYear(layer) }));
        dom.layerSelectors.append(fixed);
        count++;
      }
      const matrixSel = selectorDef(layer, "matrix");
      if (matrixSel) {
        let matrixOptions = [];
        if (data && Array.isArray(data.matrices) && data.matrices.length) {
          matrixOptions = data.matrices.map(function (m) {
            if (m && typeof m === "object") {
              const value = m.value !== undefined ? String(m.value) : String(m.id || "");
              return { value: value, label: m.label ? String(m.label) : value };
            }
            return { value: String(m), label: String(m) };
          }).filter(function (o) { return o.value !== ""; });
        }
        if (!matrixOptions.length) matrixOptions = selectorOptionList(matrixSel);
        dom.layerSelectors.append(makeSelectField("Matrice", "selector-matrix", matrixOptions, state.matrix, function (value) {
          handleSelectorChange("matrix", value);
        }));
        count++;
      }
    } else if (kind === "mosaico_points") {
      const statusSel = selectorDef(layer, "status");
      let options = selectorOptionList(statusSel);
      if (!options.length) {
        options = [{ value: "all", label: "Tutti" }];
        const classes = Array.isArray(layer.classes) ? layer.classes : [];
        for (const c of classes) {
          if (c && c.value !== null && c.value !== undefined) options.push({ value: String(c.value), label: c.label ? String(c.label) : String(c.value) });
        }
      }
      const colorByValue = new Map();
      for (const c of Array.isArray(layer.classes) ? layer.classes : []) {
        if (c && c.value !== null && c.value !== undefined && c.color) colorByValue.set(String(c.value), c.color);
      }
      const field = el("div", { class: "selector-field" });
      field.append(el("span", { class: "selector-label", text: "Stato di contaminazione dichiarato dalla fonte" }));
      const row = el("div", { class: "selector-chip-row" });
      const buttons = [];
      for (const opt of options) {
        const active = String(state.status) === String(opt.value);
        const btn = el("button", {
          type: "button",
          class: "selector-chip" + (active ? " is-active" : ""),
          "aria-pressed": active ? "true" : "false",
          dataset: { statusValue: opt.value },
        });
        const color = colorByValue.get(String(opt.value));
        if (color) {
          const sw = el("span", { class: "selector-chip-swatch", "aria-hidden": "true" });
          sw.style.background = color;
          btn.append(sw);
        }
        btn.append(el("span", { text: opt.label }));
        btn.addEventListener("click", (function (value, groupButtons) {
          return function () {
            state.status = value;
            saveLayerState(state.layer);
            for (const b of groupButtons) {
              const on = b.dataset.statusValue === value;
              b.classList.toggle("is-active", on);
              b.setAttribute("aria-pressed", on ? "true" : "false");
            }
            syncHash();
            refreshCurrentLayerAfterSelector({ fit: false });
          };
        })(opt.value, buttons));
        buttons.push(btn);
        row.append(btn);
      }
      field.append(row);
      dom.layerSelectors.append(field);
      count++;

      const uncField = el("div", { class: "selector-field" });
      uncField.append(el("span", { class: "selector-label", text: "Posizione (incertezza geografica)" }));
      const uncRow = el("div", { class: "selector-chip-row", role: "group", "aria-label": "Filtra per posizione" });
      const uncOptions = [
        { value: "all", label: "Tutte le posizioni" },
        { value: "conventional", label: "Solo coordinate convenzionali" },
        { value: "outside", label: "Solo fuori dal comune indicato" },
        { value: "uncertain", label: "Solo posizioni incerte" },
      ];
      const uncButtons = [];
      for (const opt of uncOptions) {
        const active = String(state.uncertainty || "all") === opt.value;
        const ubtn = el("button", {
          type: "button",
          class: "selector-chip" + (active ? " is-active" : ""),
          "aria-pressed": active ? "true" : "false",
          dataset: { uncertaintyValue: opt.value },
        });
        ubtn.append(el("span", { text: opt.label }));
        ubtn.addEventListener("click", (function (value, groupButtons) {
          return function () {
            state.uncertainty = value;
            saveLayerState(state.layer);
            for (const b of groupButtons) {
              const on = b.dataset.uncertaintyValue === value;
              b.classList.toggle("is-active", on);
              b.setAttribute("aria-pressed", on ? "true" : "false");
            }
            syncHash();
            refreshCurrentLayerAfterSelector({ fit: false, skipHash: true });
          };
        })(opt.value, uncButtons));
        uncButtons.push(ubtn);
        uncRow.append(ubtn);
      }
      uncField.append(uncRow);
      dom.layerSelectors.append(uncField);
      count++;
    }

    if (isChoroplethLayer(layer)) {
      const opacityField = el("div", { class: "selector-field" });
      opacityField.append(el("label", { class: "selector-label", for: "selector-opacity", text: "Intensità del colore" }));
      const opacityRow = el("div", { class: "selector-range-row" });
      const opacity = clampOpacity(state.opacity);
      const input = el("input", {
        id: "selector-opacity",
        class: "selector-input",
        type: "range",
        min: "0.35",
        max: "1",
        step: "0.05",
        value: String(opacity),
        "aria-label": "Intensità del colore",
      });
      const output = el("output", {
        id: "selector-opacity-display",
        class: "selector-output",
        for: "selector-opacity",
        text: Math.round(opacity * 100) + "%",
      });
      input.addEventListener("input", function () {
        state.opacity = clampOpacity(Number(input.value));
        output.textContent = Math.round(state.opacity * 100) + "%";
        saveLayerState(state.layer);
        const activeLayer = currentLayer();
        if (activeLayer && isChoroplethLayer(activeLayer)) applyChoroplethToMap(activeLayer);
        syncHash();
        updateScaleContext();
      });
      opacityRow.append(input, output);
      opacityField.append(opacityRow);
      dom.layerSelectors.append(opacityField);
      count++;
    }

    dom.layerSelectors.hidden = count === 0;
    if (dom.filterDetails) dom.filterDetails.hidden = count === 0;
    if (dom.filterDetails && count > 0 && !dom.filterDetails.dataset.userToggled) {
      dom.filterDetails.open = !isMobile();
    }
  }

  function renderTimeControl(layer) {
    const host = document.getElementById("time-control");
    if (!host) return;
    const runtime = layerRuntime.get(state.layer);
    const times = runtime && runtime.data && Array.isArray(runtime.data.times) ? runtime.data.times : [];
    host.replaceChildren();
    if (!times.length) {
      host.append(el("p", { class: "selector-output", text: "Orari non ancora disponibili." }));
      return;
    }
    let idx = state.time ? times.indexOf(String(state.time)) : -1;
    if (idx < 0) {
      idx = 0;
      state.time = times[0];
    }
    const input = el("input", {
      id: "selector-time",
      class: "selector-input",
      type: "range",
      min: "0",
      max: String(times.length - 1),
      step: "1",
      value: String(idx),
      "aria-label": "Ora selezionata",
    });
    const output = el("output", { id: "time-display", class: "selector-output", for: "selector-time", text: formatItDateTime(times[idx]) });
    const meta = el("div", { class: "selector-time-meta" });
    meta.append(el("span", { text: formatItDateTime(times[0]) }), el("span", { text: formatItDateTime(times[times.length - 1]) }));
    input.addEventListener("input", function () {
      const nextIdx = Math.max(0, Math.min(times.length - 1, Number(input.value) || 0));
      state.time = times[nextIdx];
      output.textContent = formatItDateTime(state.time);
      saveLayerState(state.layer);
      syncHash();
      scheduleSelectorRefresh();
    });
    host.append(input, output, meta);
  }

  function syncTimeControlDisplay(layer) {
    const runtime = layerRuntime.get(state.layer);
    const times = runtime && runtime.data && Array.isArray(runtime.data.times) ? runtime.data.times : [];
    const input = document.getElementById("selector-time");
    if (!input || !times.length) {
      renderTimeControl(layer);
      return;
    }
    let idx = state.time ? times.indexOf(String(state.time)) : -1;
    if (idx < 0) idx = 0;
    input.max = String(times.length - 1);
    input.value = String(idx);
    const output = document.getElementById("time-display");
    if (output) output.textContent = formatItDateTime(times[idx]);
    const meta = input.parentNode ? input.parentNode.querySelector(".selector-time-meta") : null;
    if (meta) {
      meta.replaceChildren(el("span", { text: formatItDateTime(times[0]) }), el("span", { text: formatItDateTime(times[times.length - 1]) }));
    }
  }

  function syncSelectorValues(layer) {
    const paramEl = document.getElementById("selector-param");
    if (paramEl && state.param !== null && state.param !== undefined) paramEl.value = String(state.param);
    const dateEl = document.getElementById("selector-date");
    if (dateEl && state.date) dateEl.value = String(state.date);
    const yearEl = document.getElementById("selector-year");
    if (yearEl && state.year !== null && state.year !== undefined) yearEl.value = String(state.year);
    const matrixEl = document.getElementById("selector-matrix");
    if (matrixEl && state.matrix !== null && state.matrix !== undefined) matrixEl.value = String(state.matrix);
    const opacityEl = document.getElementById("selector-opacity");
    if (opacityEl && isChoroplethLayer(layer)) {
      opacityEl.value = String(clampOpacity(state.opacity));
      const opacityOut = document.getElementById("selector-opacity-display");
      if (opacityOut) opacityOut.textContent = Math.round(clampOpacity(state.opacity) * 100) + "%";
    }
    const fixedYearEl = dom.layerSelectors ? dom.layerSelectors.querySelector(".selector-fixed strong") : null;
    if (fixedYearEl && layer.kind === "water_sampling_points") fixedYearEl.textContent = waterDisplayYear(layer);
    if (layer.kind === "air_eea_observations") syncTimeControlDisplay(layer);
  }

  function handleSelectorChange(key, value) {
    state[key] = value;
    saveLayerState(state.layer);
    syncHash();
    refreshCurrentLayerAfterSelector({ fit: false, skipHash: true });
  }

  function scheduleSelectorRefresh() {
    if (selectorRefreshRaf) return;
    selectorRefreshRaf = window.requestAnimationFrame(function () {
      selectorRefreshRaf = 0;
      refreshCurrentLayerAfterSelector({ fit: false, skipHash: true });
    });
  }

  function refreshCurrentLayerAfterSelector(opts) {
    const options = opts || {};
    const layer = getDisplayLayer(state.layer);
    if (!layer) return;
    saveLayerState(state.layer);
    if (!options.skipHash) syncHash();
    if (isDashboardLayer(layer)) {
      updateDashboardForSelection();
      return;
    }
    if (isDynamicPointLayer(layer)) {
      applySeq++;
      const seq = applySeq;
      applyDynamicLayer(layer, state.layer, seq, {
        fit: !!options.fit,
        fromHash: false,
        skipHash: true,
        selectorRefresh: true,
      });
    }
  }

  function renderUnavailableView(layer) {
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    dom.unavailableEyebrow.textContent = cat ? cat.label : categoryLabelFallback(state.category);
    dom.unavailableTitle.textContent = "Dati non disponibili";
    dom.unavailableSub.textContent = layer.missing_from_release ?
      "Questo livello non è presente nel rilascio dati locale. La mappa mostra solo la mappa di base e non mostriamo valori inventati." :
      "Per questo tema non è ancora disponibile un livello dati verificato. La mappa mostra solo la mappa di base e non mostriamo valori inventati.";
    const reqs = getMissingRequirements(layer, state.layer);
    dom.unavailableRequirements.replaceChildren();
    if (reqs.length) {
      for (const req of reqs) dom.unavailableRequirements.append(el("li", { text: req }));
    } else {
      dom.unavailableRequirements.append(el("li", { text: "Requisiti di pubblicazione non ancora soddisfatti." }));
    }
    dom.unavailableExtra.replaceChildren();
    const desc = layer.description ? sanitizePrimaryCopy(layer.description) : "";
    const caveat = layer.caveat ? sanitizePrimaryCopy(layer.caveat_short || layer.caveat) : "";
    if (desc) dom.unavailableExtra.append(el("p", { class: "panel-description", text: desc }));
    if (caveat) dom.unavailableExtra.append(el("p", { class: "detail-note", text: caveat }));
    dom.unavailableExtra.hidden = !(desc || caveat);
  }

  /* ------------------------------------------------------------------ */
  /* Quality / notes                                                     */
  /* ------------------------------------------------------------------ */

  const QUALITY_LABELS = {
    raw_rows: "Righe grezze nel file",
    distinct_rows: "Righe distinte",
    duplicate_rows: "Righe duplicate",
    duplicate_id_rows: "Righe con identificativo duplicato",
    features: "Record di procedura nel file",
    distinct_national_ids: "Identificativi nazionali distinti",
    conventional_coordinates: "Record con coordinate convenzionali",
    epoch_1970_dates: "Record con data convenzionale 01/01/1970",
    points: "Punti",
    period: "Periodo coperto",
    rows: "Righe del parametro selezionato",
    sentinel_values: "Valori sentinella -9999",
    negative_non_sentinel: "Valori negativi non sentinella",
    negative_values: "Valori negativi",
    stations_eea: "Stazioni EEA di partenza",
    stations_matched: "Stazioni abbinate sulla mappa",
    stations_unmatched: "Stazioni non abbinate",
    stations_in_file: "Stazioni presenti nel file del parametro",
    stations_with_map: "Stazioni con punto sulla mappa",
    verification_codes: "Codici di verifica della fonte",
    empty_rows: "Righe vuote escluse dalla serie",
    omitted_no_coordinates: "Punti omessi per coordinate assenti",
    stations_omitted_no_coordinates: "Stazioni omesse per coordinate assenti",
  };

  function qualityFromLayer(layer, runtime) {
    const out = {};
    if (layer && layer.quality && typeof layer.quality === "object") Object.assign(out, layer.quality);
    if (runtime && runtime.data) {
      if (runtime.data.quality && typeof runtime.data.quality === "object") Object.assign(out, runtime.data.quality);
      if (runtime.data.counts && typeof runtime.data.counts === "object") Object.assign(out, runtime.data.counts);
    }
    return out;
  }

  function duplicateDisclosure(layer, runtime) {
    if (!layer || (layer.kind !== "air_station_series" && layer.kind !== "water_sampling_points")) return "";
    const q = qualityFromLayer(layer, runtime);
    const raw = numOrNull(q.raw_rows);
    const distinct = numOrNull(q.distinct_rows);
    if (raw === null && distinct === null) return "";
    const parts = [];
    if (raw !== null) parts.push("righe grezze " + fmtNum(raw, 0));
    if (distinct !== null) parts.push("righe distinte " + fmtNum(distinct, 0));
    return parts.join(", ") + "; duplicati esatti non conteggiati nella mappa";
  }

  function summaryLinesFor(layer, runtime) {
    const lines = [];
    const q = qualityFromLayer(layer, runtime);
    const dup = duplicateDisclosure(layer, runtime);
    if (dup) lines.push(dup + ".");
    if (layer && Array.isArray(layer.status_legend) && layer.status_legend.length) {
      // status counts are only shown where the backend provides them (MOSAICO)
    }
    if (layer && layer.kind === "mosaico_points") {
      const data = runtime && runtime.data ? runtime.data : null;
      const counts = data && data.counts && typeof data.counts === "object" ? data.counts : {};
      const byStatus = counts.by_contamination_status && typeof counts.by_contamination_status === "object" ? counts.by_contamination_status : null;
      if (byStatus) {
        const bits = Object.keys(byStatus).map(function (key) {
          return String(key) + ": " + fmtNum(Number(byStatus[key]), 0) + " record di procedura";
        });
        if (bits.length) lines.push("Record di procedura per stato dichiarato dalla fonte — " + bits.join("; ") + ". Non sono siti unici né misure di prevalenza.");
      }
      const features = numOrNull(q.features);
      const distinct = numOrNull(q.distinct_national_ids);
      const dupIds = numOrNull(q.duplicate_id_rows);
      const conv = numOrNull(q.conventional_coordinates);
      const epoch = numOrNull(q.epoch_1970_dates);
      if (features !== null || distinct !== null) {
        let s = "Record di procedura nel file: " + (features !== null ? fmtNum(features, 0) : "—");
        if (distinct !== null) s += " · identificativi nazionali distinti: " + fmtNum(distinct, 0);
        if (dupIds !== null) s += " · righe con identificativo duplicato: " + fmtNum(dupIds, 0);
        lines.push(s + ".");
      }
      if (conv !== null || epoch !== null) {
        let s = "";
        if (conv !== null) s += "Coordinate convenzionali: " + fmtNum(conv, 0) + " record";
        if (epoch !== null) s += (s ? " · " : "") + "Date convenzionali 01/01/1970: " + fmtNum(epoch, 0) + " record";
        lines.push(s + ".");
      }
      const uinfo = mosaicoUncertaintyInfo(layer, runtime);
      const uncBits = [];
      if (uinfo.conventional !== null) uncBits.push("coordinate convenzionali: " + fmtNum(uinfo.conventional, 0));
      if (uinfo.outside !== null) uncBits.push("fuori dal comune indicato: " + fmtNum(uinfo.outside, 0));
      if (uinfo.geometryUnavailable !== null) uncBits.push("comuni senza geometria: " + fmtNum(uinfo.geometryUnavailable, 0));
      if (uncBits.length) lines.push("Incertezza geografica delle posizioni — " + uncBits.join("; ") + ".");
      lines.push(MOSAICO_UNCERTAINTY_NOTE);
      return lines;
    }
    if (layer && layer.kind === "air_eea_observations") {
      const eeaRaw = numOrNull(q.raw_rows);
      if (eeaRaw !== null) lines.push("Righe grezze nel file: " + fmtNum(eeaRaw, 0) + ".");
    }
    const seen = new Set();
    for (const key of Object.keys(QUALITY_LABELS)) {
      if (seen.has(key)) continue;
      const raw = q[key];
      if (raw === null || raw === undefined || raw === "") continue;
      if (typeof raw === "object" && !Array.isArray(raw)) continue;
      seen.add(key);
      if (key === "raw_rows" || key === "distinct_rows" || key === "duplicate_rows") continue;
      if (key === "features" || key === "distinct_national_ids" || key === "duplicate_id_rows" || key === "conventional_coordinates" || key === "epoch_1970_dates") continue;
      let valueText;
      if (typeof raw === "number") valueText = fmtNum(raw, 3);
      else if (Array.isArray(raw)) valueText = raw.join(", ");
      else valueText = String(raw);
      lines.push(QUALITY_LABELS[key] + ": " + valueText + ".");
    }
    if (q.duplicate_rows !== null && q.duplicate_rows !== undefined) {
      const dupCount = Number(q.duplicate_rows);
      if (Number.isFinite(dupCount) && layer && (layer.kind === "air_station_series" || layer.kind === "water_sampling_points")) {
        lines.push("Righe duplicate: " + fmtNum(dupCount, 0) + ".");
      }
    }
    return lines;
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

  function renderLayerNotes(layer) {
    if (!dom.layerNotes) return;
    dom.layerNotes.replaceChildren();
    const runtime = layerRuntime.get(state.layer);
    const blocks = [];
    if (runtime && runtime.error) blocks.push({ title: "Errore di caricamento", lines: ["I dati di questo livello non sono stati caricati: " + runtime.error + ". La mappa mostra solo la mappa di base."] });
    const caveat = layer.caveat ? sanitizePrimaryCopy(layer.caveat) : "";
    const qualityLines = summaryLinesFor(layer, runtime);
    const limitations = uniqueList(textItems(layer.limitations));
    const reqs = getMissingRequirements(layer, state.layer);
    const prov = uniqueList(textItems(layer.provenance));
    if (layer.kind === "water_sampling_points") {
      const param = activeWaterParameter(layer, runtime);
      if (param && param.note) qualityLines.unshift(String(param.note) + ".");
      limitedNotePush(qualityLines, WATER_NO_AGG_NOTE);
    }
    if (layer.kind === "air_station_series") limitedNotePush(qualityLines, SERIES_NO_AGG_NOTE);
    if (layer.kind === "air_eea_observations") limitedNotePush(qualityLines, capitalise(EEA_TIME_NOTE));
    if (layer.kind === "mosaico_points") limitedNotePush(qualityLines, capitalise(MOSAICO_CAVEAT));
    if (layer.kind === "non_geo_dashboard") {
      if (layer.id === "acqua-puglia-potabile") limitedNotePush(qualityLines, PUGLIA_NOTE);
      else {
        limitedNotePush(qualityLines, EFSA_PERIOD_NOTE);
        limitedNotePush(qualityLines, EFSA_NO_SCALE_NOTE);
        limitedNotePush(qualityLines, EFSA_VOCAB_NOTE);
        limitedNotePush(qualityLines, EFSA_FOOD_INDEX_NOTE);
      }
    }
    if (caveat) blocks.push({ title: "Nota del livello", lines: [caveat] });
    if (qualityLines.length) blocks.push({ title: "Qualità e copertura", lines: qualityLines });
    if (limitations.length) blocks.push({ title: "Limitazioni dichiarate", lines: limitations });
    if (reqs.length) blocks.push({ title: "Requisiti mancanti", lines: reqs });
    if (prov.length) blocks.push({ title: "Provenienza", lines: prov });
    if (!blocks.length) return;
    const details = el("details", { class: "layer-notes-details" });
    details.append(el("summary", { text: "Note e limiti del livello" }));
    const body = el("div", { class: "layer-notes-body" });
    for (const block of blocks) {
      body.append(el("h4", { text: plainItalian(block.title) }));
      const ul = el("ul");
      for (const line of block.lines) ul.append(el("li", { text: plainItalian(line) }));
      body.append(ul);
    }
    details.append(body);
    dom.layerNotes.append(details);
  }

  function limitedNotePush(lines, text) {
    if (text && lines.indexOf(text) === -1) lines.push(text);
  }

  /* ------------------------------------------------------------------ */
  /* Legend                                                              */
  /* ------------------------------------------------------------------ */

  function layerCoverageNote(layer) {
    if (!layer) return "";
    if (layer.id === "aria-fvg") return "Copertura regionale: Friuli-Venezia Giulia (non un quadro nazionale).";
    if (layer.id === "aria-puglia") return "Copertura regionale: Puglia (non un quadro nazionale).";
    if (layer.id === "acqua-pfas-veneto" || layer.id === "acqua-veneto-fiumi" || layer.id === "acqua-veneto-laghi") return "Copertura regionale: Veneto (non un quadro nazionale).";
    if (layer.id === "acqua-fvg-sotterranee" || layer.id === "acqua-fvg-superficiali") return "Copertura regionale: Friuli-Venezia Giulia (non un quadro nazionale).";
    if (layer.id === "acqua-lombardia") return "Copertura regionale: Lombardia, 2016 (non un quadro nazionale).";
    return "";
  }

  function countFromRaw(raw) {
    if (typeof raw === "number" && Number.isFinite(raw)) return raw;
    if (raw && typeof raw === "object") {
      if (typeof raw.count === "number" && Number.isFinite(raw.count)) return raw.count;
      if (typeof raw.total === "number" && Number.isFinite(raw.total)) return raw.total;
    }
    return null;
  }

  function mosaicoUncertaintyInfo(layer, runtime) {
    const data = runtime && runtime.data ? runtime.data : null;
    const dataCounts = data && data.counts && typeof data.counts === "object" ? data.counts : {};
    const layerQuality = layer && layer.quality && typeof layer.quality === "object" ? layer.quality : {};
    const matchCounts = dataCounts.municipality_match && typeof dataCounts.municipality_match === "object" ? dataCounts.municipality_match : {};
    const cuCounts = dataCounts.coordinate_uncertainty && typeof dataCounts.coordinate_uncertainty === "object" ? dataCounts.coordinate_uncertainty : {};
    let conventional = countFromRaw(dataCounts.conventional_coordinates);
    if (conventional === null) conventional = countFromRaw(layerQuality.conventional_coordinates);
    if (conventional === null) conventional = countFromRaw(cuCounts.conventional);
    if (conventional === null) conventional = countFromRaw(cuCounts.conventional_coordinates);
    let outside = countFromRaw(dataCounts.outside_municipality);
    if (outside === null) outside = countFromRaw(matchCounts.outside);
    if (outside === null) outside = countFromRaw(matchCounts.outside_municipality);
    let geomUnavailable = countFromRaw(dataCounts.municipality_geometry_unavailable);
    if (geomUnavailable === null) geomUnavailable = countFromRaw(matchCounts.unknown);
    if (geomUnavailable === null) geomUnavailable = countFromRaw(matchCounts.unavailable);
    return { conventional: conventional, outside: outside, geometryUnavailable: geomUnavailable };
  }

  function isPointVizLayer(layer) {
    if (!layer) return false;
    return ["station_points", "station_variables", "air_eea_observations", "air_station_series", "water_sampling_points", "mosaico_points"].indexOf(layer.kind) !== -1;
  }

  function legendModeSpec(layer) {
    if (!layer) return null;
    if (layer.kind === "station_variables") return { thematicLabel: "Disponibilità", coverageLabel: "Copertura" };
    if (layer.kind === "station_points" || layer.kind === "mosaico_points") return { thematicLabel: "Classificazioni", coverageLabel: "Copertura" };
    if (layer.kind === "air_eea_observations" || layer.kind === "air_station_series" || layer.kind === "water_sampling_points") {
      return { thematicLabel: "Valori", coverageLabel: "Copertura" };
    }
    return null;
  }

  function coverageAreaLabel(layer) {
    if (!layer) return "";
    if (layer.id === "aria-fvg") return "Friuli-Venezia Giulia";
    if (layer.id === "aria-puglia" || layer.id === "acqua-puglia-potabile") return "Puglia";
    if (layer.id === "acqua-pfas-veneto" || layer.id === "acqua-veneto-fiumi" || layer.id === "acqua-veneto-laghi") return "Veneto";
    if (layer.id === "acqua-fvg-sotterranee" || layer.id === "acqua-fvg-superficiali") return "Friuli-Venezia Giulia";
    if (layer.id === "acqua-lombardia") return "Lombardia";
    if (layer.kind === "municipality_choropleth") return "Italia, comune per comune";
    if (layer.kind === "non_geo_dashboard") {
      if (isPugliaDashboard(layer, dashboardLayerId === state.layer ? dashboardData : null)) return "Puglia";
      return "Italia";
    }
    if (layer.kind === "mosaico_points" || layer.kind === "air_eea_observations" || isStationsLayer(layer) || layer.kind === "air_station_series" || layer.kind === "water_sampling_points") return "Italia";
    return "";
  }

  function currentMatrixLabel(layer, runtime) {
    if (state.matrix === null || state.matrix === undefined || state.matrix === "") return "";
    let label = String(state.matrix);
    const data = runtime && runtime.data ? runtime.data : null;
    if (data && Array.isArray(data.matrices)) {
      const found = data.matrices.find(function (m) {
        const value = m && typeof m === "object" ? String(m.value !== undefined ? m.value : m.id) : String(m);
        return value === String(state.matrix);
      });
      if (found && typeof found === "object" && found.label) label = String(found.label);
    }
    const matrixSel = selectorDef(layer, "matrix");
    if (label === String(state.matrix) && matrixSel) {
      const opt = selectorOptionList(matrixSel).find(function (o) { return o.value === String(state.matrix); });
      if (opt) label = opt.label;
    }
    return label;
  }

  function selectedPeriodText(layer, runtime) {
    if (!layer) return "";
    if (layer.kind === "air_eea_observations") {
      if (state.time) return formatItDateTime(state.time) || layerPeriod(layer);
      return layerPeriod(layer);
    }
    if (layer.kind === "air_station_series") {
      if (state.date) return formatItDate(state.date) || layerPeriod(layer);
      return layerPeriod(layer);
    }
    if (layer.kind === "water_sampling_points") {
      const parts = [];
      if (state.year) parts.push(String(state.year));
      else if (layerPeriod(layer)) parts.push(layerPeriod(layer));
      if (state.matrix && selectorDef(layer, "matrix")) {
        const matrixLabel = currentMatrixLabel(layer, runtime);
        if (matrixLabel) parts.push(matrixLabel);
      }
      return parts.join(" · ") || layerPeriod(layer);
    }
    if (layer.kind === "mosaico_points") {
      const parts = [];
      if (layerPeriod(layer)) parts.push(layerPeriod(layer));
      if (state.status && state.status !== "all") {
        const classes = Array.isArray(layer.classes) ? layer.classes : [];
        const found = classes.find(function (c) { return c && String(c.value) === String(state.status); });
        parts.push(found && found.label ? String(found.label) : String(state.status));
      }
      if (state.uncertainty && state.uncertainty !== "all") {
        const filters = {
          conventional: "Solo coordinate convenzionali",
          outside: "Solo fuori dal comune indicato",
          uncertain: "Solo posizioni incerte",
        };
        parts.push(filters[state.uncertainty] || String(state.uncertainty));
      }
      return parts.join(" · ") || layerPeriod(layer);
    }
    return layerPeriod(layer);
  }

  function pollutantContextLabel(layer, runtime) {
    const pollutant = activePollutant(layer, runtime) || {};
    const label = String(pollutant.label || pollutant.name || state.param || "—");
    const name = pollutant.name ? String(pollutant.name) : "";
    if (name && normText(name) !== normText(label)) return label + " (" + name + ")";
    return label;
  }

  function waterParamContextLabel(param) {
    if (!param) return String(state.param || "—");
    const label = String(param.label || param.id || "—");
    const name = param.name ? String(param.name) : "";
    if (name && normText(name) !== normText(label) && normText(label).indexOf(normText(name)) === -1) return label + " (" + name + ")";
    return label;
  }

  function legendContextText(layer, runtime) {
    if (!layer) return "";
    if (isDashboardLayer(layer)) {
      return (coverageAreaLabel(layer) || "Italia") + " · dati senza geografia";
    }
    if (layer.kind === "municipality_choropleth") return "Italia, comune per comune";
    if (layer.kind === "air_eea_observations") {
      const q = qualityFromLayer(layer, runtime);
      let count = numOrNull(q.stations_matched);
      if (count === null && runtime && runtime.computedByFid) count = runtime.computedByFid.size;
      const parts = [pollutantContextLabel(layer, runtime), "Italia"];
      if (count !== null) parts.push(fmtNum(count, 0) + " stazioni sulla mappa");
      return parts.join(" · ");
    }
    if (layer.kind === "air_station_series") {
      const count = runtime && runtime.computedByFid ? runtime.computedByFid.size : null;
      const parts = [pollutantContextLabel(layer, runtime), coverageAreaLabel(layer) || "Italia"];
      if (count !== null) parts.push(fmtNum(count, 0) + " stazioni");
      return parts.join(" · ");
    }
    if (layer.kind === "water_sampling_points") {
      const param = activeWaterParameter(layer, runtime);
      const parts = [];
      if (param) parts.push(waterParamContextLabel(param));
      const area = coverageAreaLabel(layer);
      if (area) parts.push(area);
      if (runtime && runtime.computedByFid) parts.push(fmtNum(runtime.computedByFid.size, 0) + " punti");
      return parts.join(" · ");
    }
    if (layer.kind === "mosaico_points") {
      let count = null;
      if (runtime && runtime.metadata) count = numOrNull(runtime.metadata.filteredCount);
      if (count === null) {
        const q = qualityFromLayer(layer, runtime);
        count = numOrNull(q.features);
        if (count === null) count = numOrNull(q.points);
      }
      const parts = ["Italia"];
      if (count !== null) parts.push(fmtNum(count, 0) + " record di procedura (non siti unici)");
      else parts.push("record di procedura (non siti unici)");
      return parts.join(" · ");
    }
    if (layer.kind === "station_points") {
      const count = stationsGeo && Array.isArray(stationsGeo.features) ? stationsGeo.features.length : numOrNull(meta && meta.counts ? meta.counts.stations : null);
      const parts = ["Italia"];
      if (count !== null) parts.push(fmtNum(count, 0) + " stazioni");
      return parts.join(" · ");
    }
    if (layer.kind === "station_variables") {
      const sub = currentSubstance();
      const parts = [];
      if (sub) parts.push(prettySubstanceLabel(sub));
      parts.push("Italia");
      const count = stationsGeo && Array.isArray(stationsGeo.features) ? stationsGeo.features.length : numOrNull(meta && meta.counts ? meta.counts.stations : null);
      if (count !== null) parts.push(fmtNum(count, 0) + " stazioni");
      return parts.join(" · ");
    }
    return coverageAreaLabel(layer);
  }

  function setVizMode(mode) {
    const layer = currentLayer();
    if (!layer) return;
    state.vizMode = mode === "coverage" ? "coverage" : "thematic";
    saveLayerState(state.layer);
    syncHash();
    if (isStationsLayer(layer)) {
      if (state.mapAvailable && map && mapReady) {
        applyStationsToMap(layer);
        updateSelectionFilters();
        scheduleOverlays();
      } else {
        renderFallbackMap();
      }
      renderLegend();
      updateScaleContext();
    } else if (isDynamicPointLayer(layer)) {
      if (state.mapAvailable && map && mapReady) {
        refreshCurrentLayerAfterSelector({ fit: false, skipHash: true });
      } else {
        renderFallbackMap();
        renderLegend();
      }
      updateScaleContext();
    } else {
      renderLegend();
      updateScaleContext();
    }
  }

  function renderLegendMode(layer) {
    const host = dom.legendMode;
    if (!host) return;
    host.replaceChildren();
    const spec = legendModeSpec(layer);
    if (!spec) {
      host.hidden = true;
      return;
    }
    host.hidden = false;
    const current = state.vizMode === "coverage" ? "coverage" : "thematic";
    const options = [
      { value: "thematic", label: spec.thematicLabel },
      { value: "coverage", label: spec.coverageLabel || "Copertura" },
    ];
    for (const opt of options) {
      const active = current === opt.value;
      const btn = el("button", {
        type: "button",
        class: "legend-mode-btn" + (active ? " is-active" : ""),
        "aria-pressed": active ? "true" : "false",
        dataset: { vizMode: opt.value },
        text: opt.label,
      });
      btn.addEventListener("click", (function (value) {
        return function () { setVizMode(value); };
      })(opt.value));
      host.append(btn);
    }
  }

  function renderLegend() {
    const layer = getDisplayLayer(state.layer);
    if (!layer || isUnavailableLayer(layer) || (!isGeographicLayer(layer) && !isDashboardLayer(layer))) {
      if (dom.legendCard) dom.legendCard.hidden = true;
      return;
    }
    dom.legendCard.hidden = false;
    const cat = (layer.category && categoryById(layer.category)) || categoryById(state.category);
    const runtime = layerRuntime.get(state.layer);
    dom.legendCategory.textContent = cat ? plainItalian(cat.label) : "";
    dom.legendPeriod.textContent = plainItalian(selectedPeriodText(layer, runtime));
    dom.legendTitle.textContent = plainItalian(layer.short_label || layer.label || "Livello");
    dom.legendTitle.title = plainItalian(layer.label || layer.short_label || "");
    dom.legendSource.textContent = plainItalian(layer.source_short || layer.source || "Fonte non indicata");
    const caveatRaw = (layer.caveat_short ? String(layer.caveat_short) : "") || (layer.caveat ? String(layer.caveat) : "Leggi note e limiti del livello.");
    const caveat = plainQualification(layer) || "Leggi note e limiti del livello.";
    dom.legendCaveatText.textContent = "Note e limiti";
    dom.legendCaveat.title = sanitizePrimaryCopy(layer.caveat ? String(layer.caveat) : caveatRaw) || caveat;

    const contextText = legendContextText(layer, runtime);
    if (dom.legendContext) {
      dom.legendContext.textContent = plainItalian(contextText);
      dom.legendContext.hidden = !contextText;
    }
    renderLegendMode(layer);

    const items = [];
    const statusItems = [];
    const classes = Array.isArray(layer.classes) ? layer.classes : [];
    const methodParts = [];
    const addMethod = function (text) {
      if (text && methodParts.indexOf(text) === -1) methodParts.push(text);
    };
    const isCoverage = state.vizMode === "coverage" && isPointVizLayer(layer);
    const qualification = plainQualification(layer);
    let noteText = isCoverage ? (COVERAGE_NOTE + (qualification ? " " + qualification : "")) : qualification;
    let unitText = "";
    let legendMetaText = "";
    let uncertaintyTitle = "";
    const uncertaintyLines = [];
    const uncertaintyCounts = [];

    const appendNeutralCoverageItems = function () {
      items.push({ color: FALLBACK_STATION_COLOR, label: "Punti/stazioni (conteggio neutro)", kind: "dot" });
      items.push({ color: FALLBACK_STATION_COLOR, label: "Raggruppamento: numero di elementi", kind: "dot ring" });
    };
    const pushClassItems = function (classList, fallbackColor) {
      for (const c of classList) {
        if (!c) continue;
        const display = classLegendLabel(c);
        const rawLabel = classLegendRawLabel(c);
        items.push({ color: c.color || fallbackColor, label: display, title: rawLabel, kind: "dot" });
      }
    };
    const addExactClassMethod = function (classList) {
      const pairs = [];
      let simplified = false;
      for (const c of classList) {
        if (!c) continue;
        const rawLabel = classLegendRawLabel(c);
        if (!rawLabel) continue;
        pairs.push(rawLabel);
        if (classLegendLabel(c) !== rawLabel) simplified = true;
      }
      if (simplified && pairs.length) addMethod("Intervalli esatti delle classi: " + pairs.join("; ") + ".");
    };

    if (layer.kind === "municipality_choropleth") {
      pushClassItems(classes, MISSING_COLOR);
      if (isWasteLayer(layer, state.layer)) {
        items.push({ color: MISSING_COLOR, label: layer.missing_label || "Record diretto senza valore numerico pubblicato", kind: "box" });
        items.push({ color: REFERRAL_COLOR, label: REFERRAL_LABEL, kind: "box" });
        items.push({ color: NONE_COLOR, label: NONE_LABEL, kind: "box" });
      } else {
        items.push({ color: MISSING_COLOR, label: layer.missing_label || "Dato non disponibile", kind: "box" });
      }
      unitText = layerUnit(layer);
      noteText = (qualification ? qualification + " " : "") + "Il colore descrive l'intero comune, non singoli edifici o particelle.";
      addExactClassMethod(classes);
      addMethod(classVizNote(layer));
      addMethod(CLASS_FIXED_NOTE);
      if (layer.caveat) addMethod(plainItalian(layer.caveat));
    } else if (layer.kind === "station_points") {
      if (isCoverage) {
        appendNeutralCoverageItems();
      } else {
        for (const c of classes) {
          if (!c) continue;
          items.push({ color: c.color || FALLBACK_STATION_COLOR, label: c.label || humanizeToken(c.value), kind: "dot" });
        }
        items.push({ color: FALLBACK_STATION_COLOR, label: "Tipo non indicato", kind: "dot" });
      }
      addMethod("Stazioni del registro GRINS: i punti indicano localizzazioni di monitoraggio, non copertura del monitoraggio né qualità dell'aria.");
      addMethod(CLUSTER_NOTE);
      addMethod("Stazioni del registro GRINS, non copertura del monitoraggio.");
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (layer.kind === "station_variables") {
      if (isCoverage) {
        appendNeutralCoverageItems();
      } else {
        pushClassItems(sortedClasses(classes), MISSING_COLOR);
        items.push({ color: NO_VALUE_FILL, label: layer.no_value_label || "Nessun valore numerico", kind: "dot hollow" });
      }
      unitText = layerUnit(layer);
      addMethod("Colore: " + STATION_COUNT_NOTE + ".");
      addMethod(classVizNote(layer));
      addMethod(CLASS_FIXED_NOTE);
      addMethod(CLUSTER_NOTE);
      addExactClassMethod(sortedClasses(classes));
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (layer.kind === "air_eea_observations") {
      const pollutant = activePollutant(layer, runtime) || {};
      const pClasses = sortedClasses(pollutant.classes && pollutant.classes.length ? pollutant.classes : (layer.classes || []));
      if (isCoverage) appendNeutralCoverageItems();
      else pushClassItems(pClasses, MISSING_COLOR);
      const statusList = Array.isArray(layer.status_legend) ? layer.status_legend : [];
      const statusMap = {};
      for (const s of statusList) {
        if (s && s.id) statusMap[String(s.id)] = s;
      }
      const eeaStatusFull = {
        validity_one: statusMap.validity_one ? String(statusMap.validity_one.label) : "bordo bianco: codice validità fonte 1",
        other_flag: statusMap.other_flag ? String(statusMap.other_flag.label) : "bordo arancione: altro codice validità fonte",
        sentinel: statusMap.sentinel ? String(statusMap.sentinel.label) : "punto grigio: sentinella -9999 (non tracciata)",
        missing: statusMap.missing ? String(statusMap.missing.label) : "punto piccolo grigio: nessuna riga per l'ora",
      };
      if (!isCoverage) {
        statusItems.push({ color: "#ffffff", label: "bordo bianco: validità 1", title: eeaStatusFull.validity_one, kind: "dot ring", ringColor: "#6d7c76" });
        statusItems.push({ color: "#ffffff", label: "bordo arancione: altra validità", title: eeaStatusFull.other_flag, kind: "dot ring", ringColor: ACCENT_CSS });
        statusItems.push({ color: SENTINEL_COLOR, label: "grigio: sentinella -9999", title: eeaStatusFull.sentinel, kind: "dot" });
        statusItems.push({ color: MISSING_POINT_COLOR, label: "piccolo grigio: nessun dato", title: eeaStatusFull.missing, kind: "dot small" });
      }
      statusItems.push({ color: "transparent", label: "anello ambra: posizione provvisoria", title: EEA_CROSSWALK_NOTE, kind: "dot ring", ringColor: UNCERTAINTY_RING_COLOR, uncertaintyRing: true });
      unitText = pollutant.unit || layer.unit || "";
      addExactClassMethod(pClasses);
      addMethod(capitalise(EEA_TIME_NOTE));
      addMethod(classVizNote(layer));
      addMethod(CLASS_FIXED_NOTE);
      addMethod(CLUSTER_NOTE);
      if (isCoverage) addMethod(COVERAGE_NOTE);
      uncertaintyTitle = "Posizione provvisoria delle stazioni";
      uncertaintyLines.push(EEA_CROSSWALK_NOTE + ".");
      const q = qualityFromLayer(layer, runtime);
      const matched = numOrNull(q.stations_matched);
      const unmatched = numOrNull(q.stations_unmatched);
      if (matched !== null || unmatched !== null) {
        if (matched !== null) uncertaintyCounts.push("Stazioni sulla mappa: " + fmtNum(matched, 0));
        if (unmatched !== null) uncertaintyCounts.push("Stazioni escluse: " + fmtNum(unmatched, 0));
      }
      addMethod("Le coordinate sono usate come fornite dal registro abbinato e non vengono corrette: non sono presentate come posizioni EEA verificate.");
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (layer.kind === "air_station_series") {
      const pollutant = activePollutant(layer, runtime) || {};
      const pClasses = sortedClasses(pollutant.classes && pollutant.classes.length ? pollutant.classes : (layer.classes || []));
      if (isCoverage) appendNeutralCoverageItems();
      else pushClassItems(pClasses, MISSING_COLOR);
      if (!isCoverage) {
        statusItems.push({ color: MISSING_POINT_COLOR, label: "nessun dato per la data", title: "Nessun dato per la data selezionata", kind: "dot small" });
        const flagFields = Array.isArray(pollutant.flag_fields) && pollutant.flag_fields.length > 0;
        if (flagFields) {
          statusItems.push({ color: ACCENT_CSS, label: "punto arancione: flag fonte", title: "Flag booleani della fonte (dati_insuff, pres_superam), non una valutazione", kind: "dot" });
        }
      }
      unitText = pollutant.unit || layer.unit || "";
      const flagFieldsSeries = Array.isArray(pollutant.flag_fields) && pollutant.flag_fields.length > 0;
      const dup = duplicateDisclosure(layer, runtime);
      addExactClassMethod(pClasses);
      addMethod(SERIES_NO_AGG_NOTE + (dup ? " " + capitalise(dup) + "." : ""));
      if (flagFieldsSeries) addMethod("I flag della fonte sono mostrati come badge nel dettaglio.");
      addMethod(classVizNote(layer));
      addMethod(CLASS_FIXED_NOTE);
      addMethod(CLUSTER_NOTE);
      if (isCoverage) addMethod(COVERAGE_NOTE);
      const cov = layerCoverageNote(layer);
      if (cov) addMethod(cov);
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (layer.kind === "water_sampling_points") {
      const param = activeWaterParameter(layer, runtime);
      const pClasses = sortedClasses(param && param.classes ? param.classes : []);
      if (isCoverage) {
        appendNeutralCoverageItems();
      } else {
        pushClassItems(pClasses, MISSING_COLOR);
        const legend = waterStatusLegend(layer);
        const waterStatusShort = {
          below_loq: "sotto limite (< …), non zero",
          not_determined: "non determinato (-)",
          other_text: "altro esito testuale",
          no_sample: "nessun campione nell'anno",
          missing: "nessun valore nella riga",
        };
        for (const s of legend) {
          if (!s || s.id === "numeric") continue;
          const shortLabel = waterStatusShort[s.id] || s.label;
          statusItems.push({ color: "transparent", label: shortLabel, title: s.label, kind: "dot hollow ring", ringColor: s.color });
        }
      }
      unitText = param && param.unit ? param.unit : (layer.unit || "");
      addExactClassMethod(pClasses);
      addMethod(WATER_NO_AGG_NOTE);
      if (param && param.note) addMethod(String(param.note) + ".");
      addMethod(classVizNote(layer));
      addMethod(CLASS_FIXED_NOTE);
      addMethod(CLUSTER_NOTE);
      if (isCoverage) addMethod(COVERAGE_NOTE);
      const cov = layerCoverageNote(layer);
      if (cov) addMethod(cov);
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (layer.kind === "mosaico_points") {
      const mosaicClasses = Array.isArray(layer.classes) ? layer.classes : [];
      if (isCoverage) appendNeutralCoverageItems();
      else {
        for (const c of mosaicClasses) {
          if (!c) continue;
          const display = classLegendLabel(c);
          const rawLabel = classLegendRawLabel(c) || String(c.value || "");
          items.push({ color: c.color || MISSING_COLOR, label: display, title: rawLabel, kind: "dot" });
        }
      }
      statusItems.push({ color: "transparent", label: "anello ambra: coordinate convenzionali", title: "Coordinate convenzionali indicate dalla fonte", kind: "dot ring", ringColor: MOSAICO_CONVENTIONAL_RING, uncertaintyRing: true });
      statusItems.push({ color: "transparent", label: "anello viola: fuori comune o comune non verificato", title: "Fuori dal comune indicato o comune non verificabile", kind: "dot ring", ringColor: MOSAICO_OUTSIDE_RING, uncertaintyRing: true });
      unitText = "Conteggi di procedimenti";
      noteText = isCoverage ? (COVERAGE_NOTE + (qualification ? " " + qualification : "")) : qualification;
      addMethod(capitalise(MOSAICO_CAVEAT));
      addMethod("Classificazioni amministrative della fonte, non misure di severità.");
      addMethod(MOSAICO_CLUSTER_NOTE);
      addMethod(CLUSTER_NOTE);
      if (isCoverage) addMethod(COVERAGE_NOTE);
      uncertaintyTitle = "Incertezza geografica delle posizioni";
      uncertaintyLines.push("Posizioni convenzionali, fuori dal comune o comuni non verificabili restano segnalate; nessuna correzione.");
      const info = mosaicoUncertaintyInfo(layer, runtime);
      if (info.conventional !== null) uncertaintyCounts.push("Coordinate convenzionali: " + fmtNum(info.conventional, 0));
      if (info.outside !== null) uncertaintyCounts.push("Fuori dal comune indicato: " + fmtNum(info.outside, 0));
      if (info.geometryUnavailable !== null) uncertaintyCounts.push("Comuni senza geometria: " + fmtNum(info.geometryUnavailable, 0));
      const filterMap = {
        all: "Tutte le posizioni",
        conventional: "Solo coordinate convenzionali",
        outside: "Solo fuori dal comune indicato",
        uncertain: "Solo posizioni incerte",
      };
      if (state.uncertainty && state.uncertainty !== "all") {
        uncertaintyCounts.push("Filtro attivo: " + (filterMap[state.uncertainty] || String(state.uncertainty)));
      }
      addMethod(MOSAICO_UNCERTAINTY_NOTE);
      if (runtime && runtime.error) addMethod("Dati non caricati: " + runtime.error);
    } else if (isDashboardLayer(layer)) {
      if (layer.dashboard && Array.isArray(layer.dashboard.notes)) {
        for (const note of textItems(layer.dashboard.notes)) addMethod(plainItalian(note));
      }
    }
    if (layer.caveat) addMethod(plainItalian(layer.caveat));
    if (layer.source) addMethod("Fonte: " + layer.source);

    const unitDisplay = unitText
      ? (unitText.indexOf("Conteggi di") === 0 ? unitText : "Unità: " + prettyUnit(unitText))
      : "";
    const legendUnitParts = [];
    if (legendMetaText && contextText.indexOf(legendMetaText) === -1) legendUnitParts.push(legendMetaText);
    if (unitDisplay) legendUnitParts.push(unitDisplay);
    dom.legendUnit.textContent = legendUnitParts.join(" · ");
    dom.legendUnit.hidden = legendUnitParts.length === 0;
    dom.legendNote.textContent = noteText;
    dom.legendNote.hidden = !noteText;
    dom.legendItems.replaceChildren();
    dom.legendStatusItems.replaceChildren();
    const appendLegendRows = function (container, list) {
      for (const item of list) {
        const row = el("div", { class: "legend-item", role: "listitem", title: item.title || item.label });
        let cls = "legend-swatch";
        if (item.kind.indexOf("dot") !== -1) cls += " legend-swatch--dot";
        if (item.kind.indexOf("hollow") !== -1) cls += " legend-swatch--hollow";
        if (item.kind.indexOf("ring") !== -1) cls += " legend-swatch--ring";
        if (item.kind.indexOf("small") !== -1) cls += " legend-swatch--small";
        const swatch = el("span", { class: cls, "aria-hidden": "true" });
        if (item.kind.indexOf("hollow") !== -1) swatch.style.background = "transparent";
        else swatch.style.background = item.color;
        if (item.ringColor) {
          swatch.style.borderColor = item.ringColor;
          if (item.kind.indexOf("hollow") !== -1) swatch.style.background = "transparent";
        }
        row.append(swatch, el("span", { class: "legend-label", text: item.label }));
        container.append(row);
      }
    };
    appendLegendRows(dom.legendItems, items);
    appendLegendRows(dom.legendStatusItems, statusItems);
    dom.legendStatusItems.hidden = statusItems.length === 0;
    if (dom.legendUncertainty) {
      dom.legendUncertainty.replaceChildren();
      if (uncertaintyTitle || uncertaintyLines.length || uncertaintyCounts.length) {
        dom.legendUncertainty.hidden = false;
        if (uncertaintyTitle) dom.legendUncertainty.append(el("strong", { text: uncertaintyTitle }));
        for (const line of uncertaintyLines) dom.legendUncertainty.append(el("p", { text: line }));
        if (uncertaintyCounts.length) {
          const countsBox = el("div", { class: "legend-uncertainty-counts" });
          for (const line of uncertaintyCounts) countsBox.append(el("span", { text: line }));
          dom.legendUncertainty.append(countsBox);
        }
      } else {
        dom.legendUncertainty.hidden = true;
      }
    }
    if (dom.legendMethod && dom.legendMethodBody) {
      dom.legendMethodBody.replaceChildren();
      for (const line of methodParts) dom.legendMethodBody.append(el("p", { text: line }));
      dom.legendMethod.hidden = methodParts.length === 0;
      if (!methodParts.length) dom.legendMethod.open = false;
    }
  }

  function setLegendCollapsed(collapsed) {
    legendCollapsed = !!collapsed;
    dom.legendCard.classList.toggle("is-collapsed", legendCollapsed);
    dom.legendBody.hidden = legendCollapsed;
    document.body.classList.toggle("legend-expanded", !legendCollapsed);
    dom.legendToggle.setAttribute("aria-expanded", legendCollapsed ? "false" : "true");
    dom.legendToggle.setAttribute("aria-label", legendCollapsed ? "Espandi legenda" : "Comprimi legenda");
  }

  /* ------------------------------------------------------------------ */
  /* Selection + detail panel                                            */
  /* ------------------------------------------------------------------ */

  function clearSelectionOnly(opts) {
    const options = opts || {};
    state.selectedMunicipality = null;
    state.selectedStation = null;
    state.selectedPointId = null;
    state.selectedPointLayer = null;
    state.pointCandidates = [];
    state.pointCandidatesLayer = null;
    if (dom.detailPanel && dom.detailPanel.classList.contains("is-open")) {
      dom.detailPanel.classList.remove("is-open");
      dom.detailPanel.setAttribute("aria-hidden", "true");
      dom.detailPanel.inert = true;
      dom.detailBody.replaceChildren();
      document.body.classList.remove("detail-open");
    }
    updateSelectionFilters();
    if (options.close) hideTooltip();
  }

  function selectMunicipality(code, opts) {
    const options = opts || {};
    const codeStr = String(code);
    const feature = muniByCode.get(codeStr);
    if (!feature) {
      ensureMunicipalities().then(function () {
        if (muniByCode.has(codeStr)) selectMunicipality(codeStr, options);
      }).catch(function (err) {
        setAppStatus("Impossibile caricare i comuni: " + (err && err.message ? err.message : "errore") + ".", true);
      });
      return;
    }
    if (!isChoroplethLayer(currentLayer())) {
      const previous = getLayer(state.previousGeoLayer);
      const target = previous && isChoroplethLayer(previous) ? state.previousGeoLayer : (getLayer("suolo-consumo") ? "suolo-consumo" : defaultGeoLayer());
      activateLayer(target, { sheet: "close", skipHash: true, skipFit: true, keepSelection: true });
    }
    if (!lastFocusBeforeDetail || !document.contains(lastFocusBeforeDetail)) {
      lastFocusBeforeDetail = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    }
    state.selectedMunicipality = codeStr;
    state.selectedStation = null;
    state.selectedPointId = null;
    state.selectedPointLayer = null;
    state.pointCandidates = [];
    state.pointCandidatesLayer = null;
    renderDetail();
    openDetailPanel();
    updateSelectionFilters();
    if (options.fit) fitMunicipality(feature, { instant: !!options.instant });
    if (!options.skipHash) syncHash();
  }

  function selectStation(code, opts) {
    const options = opts || {};
    const codeStr = String(code);
    const feature = stationByCode.get(codeStr);
    if (!feature) {
      ensureStations().then(function () {
        if (stationByCode.has(codeStr)) selectStation(codeStr, options);
        else if (options.fromHash) closeDetail({ restoreFocus: false, skipHash: true });
      }).catch(function (err) {
        setAppStatus("Impossibile caricare le stazioni: " + (err && err.message ? err.message : "errore") + ".", true);
      });
      return;
    }
    if (!isStationsLayer(currentLayer())) {
      const previous = getLayer(state.previousGeoLayer);
      let target = previous && isStationsLayer(previous) ? state.previousGeoLayer : "aria-stazioni";
      if (!getLayer(target)) target = getLayer("aria-variabili") ? "aria-variabili" : defaultGeoLayer();
      activateLayer(getLayer(target) ? target : defaultGeoLayer(), { sheet: "close", skipHash: true, skipFit: true, keepSelection: true });
    }
    if (!lastFocusBeforeDetail || !document.contains(lastFocusBeforeDetail)) {
      lastFocusBeforeDetail = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    }
    const candidates = Array.isArray(options.candidates) ? options.candidates.map(String) : [];
    state.selectedMunicipality = null;
    state.selectedStation = codeStr;
    state.selectedPointId = null;
    state.selectedPointLayer = null;
    state.pointCandidates = candidates;
    state.pointCandidatesLayer = candidates.length ? state.layer : null;
    renderDetail();
    openDetailPanel();
    updateSelectionFilters();
    if (options.center) centerStation(feature, { instant: !!options.instant });
    if (!options.skipHash) syncHash();
  }

  function selectDynamicPoint(fid, opts) {
    const options = opts || {};
    const layer = currentLayer();
    if (!layer || !isDynamicPointLayer(layer)) return;
    const runtime = layerRuntime.get(state.layer);
    if (!runtime || !runtime.computedByFid || !runtime.computedByFid.has(String(fid))) return;
    if (!lastFocusBeforeDetail || !document.contains(lastFocusBeforeDetail)) {
      lastFocusBeforeDetail = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    }
    const candidates = Array.isArray(options.candidates) ? options.candidates.map(String) : [];
    state.selectedMunicipality = null;
    state.selectedStation = null;
    state.selectedPointId = String(fid);
    state.selectedPointLayer = state.layer;
    state.pointCandidates = candidates;
    state.pointCandidatesLayer = candidates.length ? state.layer : null;
    renderDetail();
    openDetailPanel();
    updateSelectionFilters();
    if (!options.skipHash) syncHash();
  }

  function openDetailPanel() {
    if (isMobile() && document.body.classList.contains("sheet-open")) hideExplorerSheet();
    if (isMobile() && document.body.classList.contains("dashboard-open")) hideDashboard({ silent: true });
    updateScaleContext();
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
    state.selectedPointId = null;
    state.selectedPointLayer = null;
    state.pointCandidates = [];
    state.pointCandidatesLayer = null;
    if (dom.detailPanel) {
      dom.detailPanel.classList.remove("is-open");
      dom.detailPanel.setAttribute("aria-hidden", "true");
      dom.detailPanel.inert = true;
    }
    if (dom.detailBody) dom.detailBody.replaceChildren();
    document.body.classList.remove("detail-open");
    updateSelectionFilters();
    updateScaleContext();
    hideTooltip();
    if (options.skipHash !== true) syncHash();
    if (options.restoreFocus && lastFocusBeforeDetail && document.contains(lastFocusBeforeDetail)) {
      try { lastFocusBeforeDetail.focus({ preventScroll: true }); } catch (err) { /* ignore */ }
    }
    lastFocusBeforeDetail = null;
  }

  function renderDetail() {
    dom.detailBody.replaceChildren();
    updateScaleContext();
    const layer = getDisplayLayer(state.layer);
    if (!layer) return;
    if (state.selectedMunicipality && isChoroplethLayer(layer)) {
      const feature = muniByCode.get(String(state.selectedMunicipality));
      if (!feature) { closeDetail({ skipHash: true }); return; }
      renderMunicipalityDetail(feature, dom.detailBody);
    } else if (state.selectedStation && isStationsLayer(layer)) {
      const feature = stationByCode.get(String(state.selectedStation));
      if (!feature) { closeDetail({ skipHash: true }); return; }
      renderStationDetail(feature, dom.detailBody);
    } else if (state.selectedPointId && isDynamicPointLayer(layer)) {
      const runtime = layerRuntime.get(state.layer);
      const feature = runtime && runtime.computedByFid ? runtime.computedByFid.get(String(state.selectedPointId)) : null;
      if (!feature) { closeDetail({ skipHash: true }); return; }
      renderDynamicPointDetail(layer, feature, runtime, dom.detailBody);
    }
  }

  /* ------------------------------------------------------------------ */
  /* SVG charts (no external library, no inline style attributes)       */
  /* ------------------------------------------------------------------ */

  function svgEl(tag, attrs, text) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const key of Object.keys(attrs)) {
        const value = attrs[key];
        if (value === null || value === undefined || value === false) continue;
        node.setAttribute(key, String(value));
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function niceCeil(value) {
    if (!(value > 0)) return 1;
    const exponent = Math.floor(Math.log10(value));
    const base = Math.pow(10, exponent);
    const fraction = value / base;
    const steps = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
    for (const step of steps) {
      if (fraction <= step + 1e-9) return step * base;
    }
    return 10 * base;
  }

  function axisDigits(range) {
    if (range < 0.1) return 4;
    if (range < 1) return 3;
    if (range < 10) return 2;
    return 0;
  }

  function buildLineChartFigure(samples, opts) {
    return window.TerraCharts.buildLineChartFigure(samples, opts);
  }

  function buildChartDataTable(samples, opts) {
    return window.TerraCharts.buildChartDataTable(samples, opts);
  }

  function appendChartTableDetails(container, samples, opts) {
    if (!samples || !samples.length) return;
    const details = el("details", { class: "chart-data-details" });
    details.append(el("summary", { text: "Mostra i dati in tabella" }));
    details.append(buildChartDataTable(samples, opts || {}));
    container.append(details);
  }

  function wrapSvgLabel(text, maxChars) {
    const raw = String(text === null || text === undefined ? "" : text).trim();
    if (!raw) return [""];
    const words = raw.split(/\s+/);
    const lines = [];
    let current = "";
    for (const word of words) {
      if (word.length > maxChars) {
        if (current) { lines.push(current); current = ""; }
        let rest = word;
        while (rest.length > maxChars) {
          lines.push(rest.slice(0, maxChars));
          rest = rest.slice(maxChars);
        }
        current = rest;
        continue;
      }
      if (!current) current = word;
      else if ((current + " " + word).length <= maxChars) current += " " + word;
      else { lines.push(current); current = word; }
    }
    if (current) lines.push(current);
    return lines.length ? lines : [raw];
  }

  function buildHorizontalBarFigure(items, opts) {
    const options = opts || {};
    const list = (Array.isArray(items) ? items : []).filter(function (item) {
      return item && item.label !== null && item.label !== undefined && String(item.label) !== "";
    });
    const width = options.width || (isMobile() ? 336 : 600);
    const labelWidth = options.labelWidth || (isMobile() ? 138 : 214);
    const barLeft = labelWidth + 8;
    const barMaxW = Math.max(40, width - barLeft - 52);
    const aria = options.ariaLabel || options.title || "Grafico a barre";
    if (!list.length) {
      const wrap = el("div", { class: "chart-figure" });
      wrap.append(el("div", { class: "dash-empty", text: options.emptyText || "Nessun dato disponibile per questo grafico." }));
      return wrap;
    }
    let maxVal = 0;
    for (const item of list) {
      const v = Number(item.value);
      if (Number.isFinite(v) && v > maxVal) maxVal = v;
    }
    if (!(maxVal > 0)) maxVal = 1;
    const wrapChars = isMobile() ? 22 : (options.labelChars || 34);
    const rows = list.map(function (item) {
      const lines = wrapSvgLabel(item.label, wrapChars);
      return { item: item, lines: lines, height: Math.max(24, lines.length * 12 + 9) };
    });
    let totalHeight = 8;
    for (const row of rows) totalHeight += row.height;
    const svg = svgEl("svg", {
      class: "chart-svg",
      viewBox: "0 0 " + width + " " + totalHeight,
      role: "img",
      "aria-label": aria,
      preserveAspectRatio: "xMidYMid meet",
    });
    svg.append(svgEl("title", null, options.title || aria));
    svg.append(svgEl("desc", null, options.caption || aria));
    let y = 6;
    for (const row of rows) {
      const item = row.item;
      const value = Number(item.value);
      const safeValue = Number.isFinite(value) ? value : 0;
      const labelNode = svgEl("text", { class: "chart-label", x: 0, y: y + 10 });
      for (let li = 0; li < row.lines.length; li++) {
        const tspan = svgEl("tspan", { x: 0, dy: li === 0 ? 0 : 12 }, row.lines[li]);
        labelNode.append(tspan);
      }
      svg.append(labelNode);
      const barY = y + Math.max(2, (row.height - 11) / 2);
      svg.append(svgEl("rect", { class: "chart-bar-track", x: barLeft, y: barY, width: barMaxW, height: 11, rx: 4 }));
      const barW = maxVal > 0 ? (safeValue / maxVal) * barMaxW : 0;
      if (barW > 0.4) {
        const rectAttrs = { class: "chart-bar", x: barLeft, y: barY, width: barW.toFixed(1), height: 11, rx: 4 };
        if (item.color) rectAttrs.fill = item.color;
        const rect = svgEl("rect", rectAttrs);
        rect.append(svgEl("title", null, String(item.label) + ": " + (fmtNum(safeValue, 0) || String(safeValue))));
        svg.append(rect);
      }
      svg.append(svgEl("text", { class: "chart-value", x: width - 4, y: barY + 9, "text-anchor": "end" }, fmtNum(safeValue, 0) || String(safeValue)));
      y += row.height;
    }
    const figure = el("figure", { class: "chart-figure" });
    figure.append(svg);
    if (options.caption) figure.append(el("figcaption", { class: "chart-caption", text: options.caption }));
    return figure;
  }

  function buildVerticalBarFigure(items, opts) {
    const options = opts || {};
    const list = Array.isArray(items) ? items : [];
    const width = options.width || (isMobile() ? 336 : 560);
    const height = options.height || 182;
    const left = isMobile() ? 34 : 42;
    const right = width - 12;
    const top = 16;
    const bottom = height - 28;
    const plotW = right - left;
    const plotH = bottom - top;
    let maxVal = 0;
    for (const item of list) {
      const v = Number(item.value);
      if (Number.isFinite(v) && v > maxVal) maxVal = v;
    }
    const yMax = niceCeil(maxVal > 0 ? maxVal : 1);
    const aria = options.ariaLabel || options.title || "Grafico a barre";
    const svg = svgEl("svg", {
      class: "chart-svg",
      viewBox: "0 0 " + width + " " + height,
      role: "img",
      "aria-label": aria,
      preserveAspectRatio: "xMidYMid meet",
    });
    svg.append(svgEl("title", null, options.title || aria));
    svg.append(svgEl("desc", null, options.caption || aria));
    for (let g = 0; g <= 4; g++) {
      const v = (yMax * g) / 4;
      const y = top + plotH * (1 - g / 4);
      svg.append(svgEl("line", { class: "chart-grid", x1: left, x2: right, y1: y, y2: y }));
      svg.append(svgEl("text", { class: "chart-tick", x: left - 4, y: y + 3, "text-anchor": "end" }, fmtNum(v, v < 10 ? 1 : 0) || String(v)));
    }
    svg.append(svgEl("line", { class: "chart-axis", x1: left, x2: right, y1: bottom, y2: bottom }));
    const n = Math.max(1, list.length);
    const slot = plotW / n;
    const barW = Math.max(6, slot * 0.58);
    for (let i = 0; i < list.length; i++) {
      const item = list[i] || {};
      const value = Number(item.value);
      const safeValue = Number.isFinite(value) ? value : 0;
      const h = yMax > 0 ? (safeValue / yMax) * plotH : 0;
      const x = left + slot * i + (slot - barW) / 2;
      const y = bottom - h;
      if (h > 0.3) {
        const rect = svgEl("rect", { class: "chart-bar", x: x.toFixed(1), y: y.toFixed(1), width: barW.toFixed(1), height: h.toFixed(1), rx: 3 });
        rect.append(svgEl("title", null, String(item.label || i) + ": " + (fmtNum(safeValue, 0) || String(safeValue))));
        svg.append(rect);
      }
      svg.append(svgEl("text", { class: "chart-tick", x: (x + barW / 2).toFixed(1), y: height - 9, "text-anchor": "middle" }, String(item.label || "")));
    }
    const figure = el("figure", { class: "chart-figure" });
    figure.append(svg);
    if (options.caption) figure.append(el("figcaption", { class: "chart-caption", text: options.caption }));
    return figure;
  }

  function buildDataTable(headers, rows, caption) {
    const wrap = el("div", { class: "data-table-wrap" });
    const table = el("table", { class: "data-table" });
    if (caption) table.append(el("caption", { text: caption }));
    const thead = el("thead");
    const hr = el("tr");
    for (const header of headers) hr.append(el("th", { scope: "col", text: header }));
    thead.append(hr);
    table.append(thead);
    const tbody = el("tbody");
    for (const row of rows) {
      const tr = el("tr");
      for (const cell of row) {
        let cellText;
        cellText = "";
        if (cell === null || cell === undefined || cell === "") cellText = "—";
        else if (typeof cell === "number") cellText = fmtNum(cell, 3) || String(cell);
        else cellText = String(cell);
        tr.append(el("td", { text: cellText }));
      }
      tbody.append(tr);
    }
    table.append(tbody);
    wrap.append(table);
    return wrap;
  }

  function appendChartDetails(figure, headers, rows, caption) {
    if (!rows || !rows.length) return;
    const details = el("details", { class: "chart-data-details" });
    details.append(el("summary", { text: "Mostra i dati in tabella" }));
    details.append(buildDataTable(headers, rows, caption || ""));
    figure.append(details);
  }

  function infoToTextList(value) {
    if (value === null || value === undefined) return [];
    if (typeof value === "string") return value.trim() ? [value.trim()] : [];
    if (Array.isArray(value)) {
      const out = [];
      for (const item of value) {
        if (typeof item === "string" && item.trim()) out.push(item.trim());
        else if (item && typeof item === "object") {
          const t = item.text || item.label || item.sentence || item.description || item.note || "";
          if (typeof t === "string" && t.trim()) out.push(t.trim());
        }
      }
      return out;
    }
    if (typeof value === "object") {
      const t = value.text || value.label || value.sentence || value.description || value.note || "";
      if (typeof t === "string" && t.trim()) return [t.trim()];
    }
    return [];
  }

  function appendInfoSection(box, heading, items) {
    if (!items || !items.length) return;
    box.append(el("h4", { text: heading }));
    if (items.length === 1) {
      box.append(el("p", { text: items[0] }));
    } else {
      const ul = el("ul");
      for (const item of items) ul.append(el("li", { text: plainItalian(item) }));
      box.append(ul);
    }
  }

  function appendSubstanceExplanation(body, query) {
    const content = window.TIContent;
    if (!content || typeof content.getSubstanceInfo !== "function") return;
    const key = query === null || query === undefined ? "" : String(query).trim();
    if (!key) return;
    let info = null;
    try {
      info = content.getSubstanceInfo(key);
    } catch (err) {
      info = null;
    }
    if (!info) return;
    let what = [];
    let measurement = [];
    let can = [];
    let cannot = [];
    if (typeof info === "string") {
      what = info.trim() ? [info.trim()] : [];
    } else if (info && typeof info === "object") {
      what = infoToTextList(info.what || info.what_it || info.whatIs || info.what_is || info.description || info.description_it || info.plain || info.plain_it || info.summary || info.definition || info.about || info.text);
      measurement = infoToTextList(info.measurement || info.measurement_it || info.measure);
      can = infoToTextList(info.canConclude || info.can_conclude || info.can || info.possiamo || info.possiamo_concludere || info.conclusion || info.conclusions || info.whatWeCanSay);
      cannot = infoToTextList(info.cannotConclude || info.cannot_conclude || info.cannot || info.nonPossiamo || info.non_possiamo || info.nonPossiamoConcludere || info.caution || info.caveats || info.limits || info.note || info.whatWeCannotSay);
      if (!what.length && !can.length && !cannot.length) {
        const fallbackKeys = ["explanation", "explanation_it", "meaning", "note_it", "riskNote", "limitsNote"];
        for (const fk of fallbackKeys) {
          if (info[fk]) what = infoToTextList(info[fk]);
          if (what.length) break;
        }
      }
      if (!cannot.length && info.health) cannot = infoToTextList(info.health);
    }
    if (!what.length && !measurement.length && !can.length && !cannot.length) return;
    const box = el("section", { class: "detail-card detail-substance" });
    box.append(el("p", { class: "detail-card-label", text: "La sostanza o il parametro" }));
    appendInfoSection(box, "Che cos'è", what);
    appendInfoSection(box, "Cosa misura l'osservazione", measurement);
    if (can.length || cannot.length) {
      box.append(el("h4", { text: "Cosa possiamo e non possiamo concludere" }));
      const ul = el("ul");
      for (const item of can) ul.append(el("li", { text: "Possiamo: " + item }));
      for (const item of cannot) ul.append(el("li", { text: "Non possiamo: " + item }));
      box.append(ul);
    }
    if (box.childNodes.length > 1) body.append(box);
  }

  /* ------------------------------------------------------------------ */
  /* Detail: legacy municipality + GRINS station views                   */
  /* ------------------------------------------------------------------ */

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

  function getGeometryCounts() {
    const counts = meta && meta.counts && typeof meta.counts === "object" ? meta.counts : {};
    const loaded = municipalitiesGeo && Array.isArray(municipalitiesGeo.features) ? municipalitiesGeo.features.length : null;
    const validCount = typeof counts.valid_geometries === "number" ? counts.valid_geometries : (loaded !== null ? loaded : Number(counts.municipalities || 0));
    const totalMuni = typeof counts.municipalities === "number" ? counts.municipalities : validCount;
    const muniCount = loaded !== null ? loaded : validCount;
    const invalidCount = typeof counts.invalid_geometries === "number" ? counts.invalid_geometries : Math.max(0, totalMuni - validCount);
    return { muniCount: muniCount, validCount: validCount, invalidCount: invalidCount, totalMuni: totalMuni };
  }

  function geometryCountsSentence() {
    const g = getGeometryCounts();
    return "Il file contiene " + fmtNum(g.validCount, 0) + " comuni con geometria valida; " + fmtNum(g.invalidCount, 0) + " comuni con geometria non valida sono omessi (" + fmtNum(g.totalMuni, 0) + " comuni di partenza).";
  }

  function renderMunicipalityDetail(feature, body) {
    const p = feature.properties || {};
    const landLayer = meta.layers["suolo-consumo"] || {};
    const wasteLayer = meta.layers["suolo-rifiuti"] || {};
    dom.detailEyebrow.textContent = "Comune · " + categoryLabelOf("suolo");
    dom.detailTitle.textContent = p.name ? String(p.name) : "Comune";
    dom.detailSub.textContent = "Suolo e rifiuti urbani come riportati dalle fonti";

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
    if (landLayer.caveat) land.append(el("p", { class: "detail-note", text: sanitizePrimaryCopy(landLayer.caveat) }));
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
    if (wasteLayer.caveat) waste.append(el("p", { class: "detail-note", text: sanitizePrimaryCopy(wasteLayer.caveat) }));
    body.append(waste);

    const actions = el("div", { class: "detail-actions" });
    const infoBtn = el("button", { type: "button", class: "btn btn-ghost btn-small" });
    infoBtn.append(iconEl("info"), el("span", { text: "Dettagli tecnici e metodo" }));
    infoBtn.addEventListener("click", function () { openModal("info"); });
    actions.append(infoBtn);
    body.append(actions);

    const det = el("details", { class: "detail-acc" });
    det.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const detBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Codice ISTAT", p.code);
    addDlRow(dl, "Nome", p.name);
    addDlRow(dl, "Versione confini", p.boundary_vintage);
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
      for (const item of prov) ul.append(el("li", { text: plainItalian(item) }));
      blk.append(ul);
      detBody.append(blk);
    }
    const lims = uniqueList(textItems(landLayer.limitations).concat(textItems(wasteLayer.limitations)));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul = el("ul");
      for (const item of lims) ul.append(el("li", { text: plainItalian(item) }));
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

  function renderStationDetail(feature, body) {
    appendStationCandidateChooser(body);
    const p = feature.properties || {};
    const coords = feature.geometry && Array.isArray(feature.geometry.coordinates) ? feature.geometry.coordinates : null;
    const layer = currentLayer();
    const layerKind = layer ? layer.kind : "";
    const sub = currentSubstance();
    const subLabel = prettySubstanceLabel(sub);

    dom.detailEyebrow.textContent = layerKind === "station_variables" ? "Stazione · variabili AQ" : "Stazione di monitoraggio";
    dom.detailTitle.textContent = p.municipality ? String(p.municipality) : "Stazione " + (p.code !== null && p.code !== undefined ? String(p.code) : "");
    dom.detailSub.textContent = "Stazione del registro GRINS" + (p.station_type ? " · " + humanizeToken(p.station_type) : "");

    const tags = el("div", { class: "detail-tags" });
    const typeLabel = stationTypeLabel(p.station_type);
    if (typeLabel && typeLabel !== "—") tags.append(el("span", { class: "tag tag--green", text: "Tipo: " + typeLabel }));
    if (p.station_area) tags.append(el("span", { class: "tag", text: "Zona: " + humanizeToken(p.station_area) }));
    if (p.coordinate_status) tags.append(el("span", { class: "tag", text: "Coordinate: " + humanizeToken(p.coordinate_status) }));
    body.append(tags);
    body.append(sourceLine(layer));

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
      if (sub) appendSubstanceExplanation(body, sub.name || subLabel || sub.id);
    }

    const reg = el("details", { class: "detail-acc" });
    reg.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const regBody = el("div", { class: "detail-acc-body" });
    const regLabel = el("p", { class: "detail-card-label", text: "Registro della stazione" });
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
    regBody.append(regLabel, dl);
    reg.append(regBody);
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
      for (const t of lims) ul2.append(el("li", { text: plainItalian(t) }));
      blk.append(ul2);
      detBody.append(blk);
    }
    const prov = uniqueList(subLayers.reduce(function (acc, l) { return acc.concat(textItems(l.provenance)); }, []));
    if (prov.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Provenienza" }));
      const ul3 = el("ul");
      for (const t of prov) ul3.append(el("li", { text: plainItalian(t) }));
      blk.append(ul3);
      detBody.append(blk);
    }
    det.append(detBody);
    body.append(det);
  }

  /* ------------------------------------------------------------------ */
  /* Detail: new observation / sampling / MOSAICO layers                 */
  /* ------------------------------------------------------------------ */

  function appendDetailActions(body) {
    const actions = el("div", { class: "detail-actions" });
    const infoBtn = el("button", { type: "button", class: "btn btn-ghost btn-small" });
    infoBtn.append(iconEl("info"), el("span", { text: "Dettagli tecnici e metodo" }));
    infoBtn.addEventListener("click", function () { openModal("info"); });
    actions.append(infoBtn);
    body.append(actions);
  }

  function appendDetailNotes(body, layer, runtime, extraLines) {
    const det = el("details", { class: "detail-acc" });
    det.append(el("summary", { text: "Note e limiti del livello" }));
    const detBody = el("div", { class: "detail-acc-body" });
    const lines = [];
    if (layer.caveat) lines.push(sanitizePrimaryCopy(layer.caveat));
    if (Array.isArray(extraLines)) {
      for (const line of extraLines) {
        if (line && lines.indexOf(line) === -1) lines.push(line);
      }
    }
    if (layer.kind === "air_eea_observations") limitedNotePush(lines, capitalise(EEA_TIME_NOTE));
    if (layer.kind === "air_station_series") limitedNotePush(lines, SERIES_NO_AGG_NOTE);
    if (layer.kind === "water_sampling_points") limitedNotePush(lines, WATER_NO_AGG_NOTE);
    if (layer.kind === "mosaico_points") limitedNotePush(lines, capitalise(MOSAICO_CAVEAT));
    const qualityLines = summaryLinesFor(layer, runtime);
    for (const line of qualityLines) limitedNotePush(lines, line);
    if (lines.length) {
      const ul = el("ul");
      for (const line of lines) ul.append(el("li", { text: plainItalian(line) }));
      detBody.append(ul);
    }
    const lims = uniqueList(textItems(layer.limitations));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul2 = el("ul");
      for (const line of lims) ul2.append(el("li", { text: plainItalian(line) }));
      blk.append(ul2);
      detBody.append(blk);
    }
    const prov = uniqueList(textItems(layer.provenance));
    if (prov.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Provenienza" }));
      const ul3 = el("ul");
      for (const line of prov) ul3.append(el("li", { text: plainItalian(line) }));
      blk.append(ul3);
      detBody.append(blk);
    }
    detBody.append(sourceLine(layer));
    det.append(detBody);
    body.append(det);
  }

  function dynamicCandidateText(layer, feature, fid) {
    const p = feature && feature.properties ? feature.properties : {};
    let title = "";
    if (layer.kind === "mosaico_points") {
      title = p.municipality ? String(p.municipality) : ("Procedura " + String(p.procedure_id || p.__rawId || fid));
    } else if (layer.kind === "water_sampling_points") {
      title = p.name ? String(p.name) : ("Punto " + String(p.code || p.id || fid));
    } else {
      title = p.name ? String(p.name) : ("Stazione " + String(p.code || p.id || fid));
    }
    const metaBits = [];
    if (layer.kind === "mosaico_points") {
      if (p.contamination_status) metaBits.push(String(p.contamination_status));
      if (p.__conventional) metaBits.push("coord. convenzionali");
      if (p.__outside) metaBits.push("fuori comune");
      if (p.procedure_id) metaBits.push("proc. " + String(p.procedure_id));
    } else {
      if (p.__valueLabel) metaBits.push(String(p.__valueLabel));
      if (p.__date) metaBits.push(formatItDate(p.__date));
      if (p.__status && !p.__valueLabel) metaBits.push(String(p.__status));
    }
    return { title: title, meta: metaBits.join(" · ") };
  }

  function appendDynamicCandidateChooser(body, layer, runtime) {
    const list = Array.isArray(state.pointCandidates) ? state.pointCandidates : [];
    if (state.pointCandidatesLayer !== state.layer || list.length < 2 || !runtime || !runtime.computedByFid) return;
    const box = el("div", { class: "detail-candidates", role: "group", "aria-label": "Record in questo punto" });
    box.append(el("p", { class: "detail-candidates-title", text: fmtNum(list.length, 0) + " record in questo punto" }));
    const listBox = el("div", { class: "detail-candidates-list" });
    for (const rawFid of list) {
      const fid = String(rawFid);
      const feature = runtime.computedByFid.get(fid);
      if (!feature) continue;
      const active = state.selectedPointId && String(state.selectedPointId) === fid;
      const label = dynamicCandidateText(layer, feature, fid);
      const btn = el("button", {
        type: "button",
        class: "detail-candidate-btn" + (active ? " is-active" : ""),
        "aria-pressed": active ? "true" : "false",
      });
      btn.append(el("span", { class: "detail-candidate-name", text: label.title }));
      if (label.meta) btn.append(el("span", { class: "detail-candidate-meta", text: label.meta }));
      btn.addEventListener("click", (function (targetFid) {
        return function () { selectDynamicPoint(targetFid, { candidates: list }); };
      })(fid));
      listBox.append(btn);
    }
    box.append(listBox);
    body.append(box);
  }

  function appendStationCandidateChooser(body) {
    const list = Array.isArray(state.pointCandidates) ? state.pointCandidates : [];
    if (state.pointCandidatesLayer !== state.layer || list.length < 2) return;
    const layer = currentLayer();
    const box = el("div", { class: "detail-candidates", role: "group", "aria-label": "Stazioni in questo punto" });
    box.append(el("p", { class: "detail-candidates-title", text: fmtNum(list.length, 0) + " record in questo punto" }));
    const listBox = el("div", { class: "detail-candidates-list" });
    for (const rawCode of list) {
      const code = String(rawCode);
      const feature = stationByCode.get(code);
      if (!feature) continue;
      const p = feature.properties || {};
      const active = state.selectedStation && String(state.selectedStation) === code;
      const title = p.municipality ? String(p.municipality) : ("Stazione " + (p.code !== undefined && p.code !== null ? String(p.code) : code));
      const metaBits = [];
      if (p.code !== undefined && p.code !== null) metaBits.push("Codice " + String(p.code));
      const typeLabel = layer ? stationTypeLabel(p.station_type) : "";
      if (typeLabel && typeLabel !== "—") metaBits.push(typeLabel);
      const btn = el("button", {
        type: "button",
        class: "detail-candidate-btn" + (active ? " is-active" : ""),
        "aria-pressed": active ? "true" : "false",
      });
      btn.append(el("span", { class: "detail-candidate-name", text: title }));
      btn.append(el("span", { class: "detail-candidate-meta", text: metaBits.join(" · ") }));
      btn.addEventListener("click", (function (targetCode) {
        return function () { selectStation(targetCode, { center: false, candidates: list }); };
      })(code));
      listBox.append(btn);
    }
    box.append(listBox);
    body.append(box);
  }

  function renderDynamicPointDetail(layer, feature, runtime, body) {
    appendDynamicCandidateChooser(body, layer, runtime);
    if (layer.kind === "air_eea_observations") renderEeaDetail(layer, feature, runtime, body);
    else if (layer.kind === "air_station_series") renderStationSeriesDetail(layer, feature, runtime, body);
    else if (layer.kind === "water_sampling_points") renderWaterDetail(layer, feature, runtime, body);
    else if (layer.kind === "mosaico_points") renderMosaicoDetail(layer, feature, runtime, body);
  }

  function renderEeaDetail(layer, feature, runtime, body) {
    const p = feature.properties || {};
    const data = runtime && runtime.data ? runtime.data : {};
    const pollutant = data.pollutant || activePollutant(layer, runtime) || {};
    const times = Array.isArray(data.times) ? data.times : [];
    const series = data.series && typeof data.series === "object" ? data.series : {};
    const code = p.code !== undefined && p.code !== null ? String(p.code) : (p.__rawId || p.__fid || "");
    let entry = series[code] || null;
    if (!entry && p.source_id) entry = series[String(p.source_id)] || null;
    const ti = state.time !== null && state.time !== undefined ? times.indexOf(String(state.time)) : -1;
    const flag = entry && Array.isArray(entry.f) && ti >= 0 ? entry.f[ti] : null;
    const rawV = entry && Array.isArray(entry.v) && ti >= 0 ? entry.v[ti] : null;
    let status = "missing";
    let value = null;
    if (flag !== null && flag !== undefined) {
      if (Number(flag) === -9999) status = "sentinel";
      else {
        const n = parseFiniteNumber(rawV);
        if (n !== null && n !== -9999) {
          status = "numeric";
          value = n;
        }
      }
    }
    const unit = pollutant.unit || "";
    const pollutantLabel = pollutant.name || pollutant.label || String(state.param || "");
    dom.detailEyebrow.textContent = "Stazione · Aria (EEA)";
    const eeaName = p.name ? String(p.name).trim() : "";
    const eeaNameIsTechnical = !eeaName || /^STA\./i.test(eeaName) || isTechnicalIdentifierValue(eeaName, p, code);
    dom.detailTitle.textContent = p.municipality ? String(p.municipality) : (eeaNameIsTechnical ? "Stazione EEA" : eeaName);
    dom.detailSub.textContent = [eeaName && !eeaNameIsTechnical ? eeaName : (eeaName || ""), p.station_type ? humanizeToken(p.station_type) : ""].filter(Boolean).join(" · ") || "Stazione di monitoraggio EEA";

    const tags = el("div", { class: "detail-tags" });
    if (p.station_type) tags.append(el("span", { class: "tag", text: "Tipo: " + humanizeToken(p.station_type) }));
    if (p.station_area) tags.append(el("span", { class: "tag", text: "Zona: " + humanizeToken(p.station_area) }));
    tags.append(el("span", { class: "tag tag--green", text: pollutantLabel }));
    tags.append(el("span", { class: "tag", text: formatItDateTime(state.time) }));
    body.append(tags);

    const card = el("section", { class: "detail-card" });
    card.append(el("p", { class: "detail-card-label", text: "Ora selezionata · " + formatItDateTime(state.time) }));
    if (status === "numeric") {
      card.append(el("p", { class: "detail-metric", text: formatUnitValue(value, unit, 3) || fmtNum(value, 3) || "—" }));
      card.append(el("p", { class: "detail-metric-sub", text: "Valore orario grezzo come riportato dalla fonte · codice validità fonte: " + (flag !== null && flag !== undefined ? fmtNum(Number(flag), 0) : "—") }));
      if (Number(flag) !== 1) card.append(el("p", { class: "detail-note", text: "Il punto ha il bordo arancione: codice di validità della fonte diverso da 1. Non è una valutazione di qualità." }));
    } else if (status === "sentinel") {
      card.append(el("p", { class: "detail-missing-title", text: "Valore sentinella -9999 (non tracciato)" }));
      card.append(el("p", { class: "detail-metric-sub", text: "La riga della fonte riporta il codice sentinella -9999: non è una concentrazione e non viene disegnata né collegata nel grafico." }));
    } else {
      card.append(el("p", { class: "detail-missing-title", text: "Nessuna riga per l'ora selezionata" }));
      card.append(el("p", { class: "detail-metric-sub", text: "La stazione non ha una riga nella fonte per questa ora: nessuna interpolazione." }));
    }
    if (entry && entry.n_rows !== undefined) {
      const verification = (layer.quality && Array.isArray(layer.quality.verification_codes)) ? layer.quality.verification_codes.join(", ") : "1";
      const collided = Number(entry.collision_rows || 0);
      const sourceRows = entry.source_rows !== undefined ? Number(entry.source_rows) : Number(entry.n_rows);
      const collisionText = collided > 0 ? " · righe identiche collassate: " + fmtNum(collided, 0) + " su " + fmtNum(sourceRows, 0) + " righe fonte" : "";
      card.append(el("p", { class: "detail-source", text: "Verifica fonte: " + verification + " · ore distinte nella serie: " + fmtNum(Number(entry.n_rows), 0) + collisionText + (state.param ? " · parametro " + pollutantLabel : "") + "." }));
    }
    card.append(sourceLine(layer));
    body.append(card);
    body.append(el("p", { class: "detail-note", text: capitalise(EEA_TIME_NOTE) }));
    const eeaQuality = layer.quality && typeof layer.quality === "object" ? layer.quality : {};
    const eeaUnmatched = numOrNull(eeaQuality.stations_unmatched);
    const uncCallout = el("div", { class: "detail-callout detail-callout--uncertainty" });
    uncCallout.append(el("strong", { text: "Posizione provvisoria della stazione" }));
    uncCallout.append(el("p", { text: EEA_CROSSWALK_NOTE + (eeaUnmatched !== null ? " (" + fmtNum(eeaUnmatched, 0) + " stazioni escluse)." : ".") + " Le coordinate non vengono corrette: non sono presentate come posizioni EEA verificate." }));
    body.append(uncCallout);

    const validityCounts = entry && entry.validity_counts && typeof entry.validity_counts === "object" ? entry.validity_counts : {};
    let missingHours = 0;
    let invalidHours = 0;
    const samples = [];
    for (let i = 0; i < times.length; i++) {
      const f = entry && Array.isArray(entry.f) ? entry.f[i] : null;
      let sampleValue = null;
      let sampleStatus = "missing";
      let sampleRaw = null;
      let sampleNote = "";
      if (f === null || f === undefined) {
        missingHours++;
        sampleNote = "Nessuna riga per l'ora";
      } else if (Number(f) === -9999) {
        // sentinel: never plotted as a concentration
        sampleStatus = "sentinel";
        sampleRaw = "sentinella -9999";
        sampleNote = "Valore sentinella -9999 (non tracciato)";
      } else {
        const rawHourValue = entry && Array.isArray(entry.v) ? entry.v[i] : null;
        const n = parseFiniteNumber(rawHourValue);
        if (n !== null && n !== -9999) {
          sampleValue = n;
          sampleStatus = "numeric";
        } else {
          sampleStatus = "missing";
        }
        sampleRaw = rawHourValue === null || rawHourValue === undefined ? null : String(rawHourValue);
        sampleNote = "Codice validità fonte: " + fmtNum(Number(f), 0);
        if (Number(f) !== 1) invalidHours++;
      }
      samples.push({
        t: times[i],
        label: times[i],
        value: sampleValue,
        variant: sampleValue !== null && Number(f) !== 1 ? "warn" : "normal",
        raw: sampleRaw,
        status: sampleStatus,
        note: sampleNote,
      });
    }
    const numericHours = samples.filter(function (s) { return s.value !== null; }).length;
    const selectedMissing = entry ? 0 : times.length;
    const chartWrap = el("section", { class: "detail-card detail-card--chart-prominent" });
    chartWrap.append(el("p", { class: "detail-card-label", text: "Serie oraria grezza · tutti i valori del periodo" }));
    const chart = buildLineChartFigure(samples, {
      unit: unit,
      title: "Valori orari grezzi · " + pollutantLabel,
      ariaLabel: "Grafico dei valori orari grezzi di " + pollutantLabel + (unit ? " in " + prettyUnit(unit) : "") + " per la stazione " + (p.name || code),
      caption: "Valori orari come riportati dalla fonte; nessuna media; sentinella -9999 esclusa; nessuna linea attraverso valori mancanti.",
      xTickLabel: function (sample) { return formatItDateTimeShort(sample.label); },
      emptyText: "Nessun valore orario disponibile per questa stazione.",
    });
    chartWrap.append(chart);
    appendChartTableDetails(chartWrap, samples, {
      unit: unit,
      title: "Valori orari grezzi · " + pollutantLabel,
      caption: "Tutte le ore del periodo con valore grezzo, stato e nota; nessuna aggregazione.",
    });
    chartWrap.append(el("p", { class: "detail-note", text: fmtNum(numericHours, 0) + " valori numerici su " + fmtNum(times.length, 0) + " orari; " + fmtNum(invalidHours, 0) + " valori con codice di validità diverso da 1 (punti arancioni); sentinelle e righe assenti non sono tracciate." }));
    body.append(chartWrap);
    appendSubstanceExplanation(body, pollutant.name || pollutant.label || state.param);

    const grid = el("dl", { class: "detail-kv-grid" });
    const addKv = function (label, valueText) {
      const item = el("div", { class: "detail-kv" });
      item.append(el("dt", { text: label }), el("dd", { text: valueText }));
      grid.append(item);
    };
    addKv("Ore distinte nella serie", entry && entry.n_rows !== undefined ? fmtNum(Number(entry.n_rows), 0) : "0");
    if (entry && Number(entry.collision_rows || 0) > 0) {
      addKv("Righe identiche collassate (stessa stazione-ora)", fmtNum(Number(entry.collision_rows), 0));
    }
    addKv("Valori sentinella nel periodo", entry && entry.sentinel_count !== undefined ? fmtNum(Number(entry.sentinel_count), 0) : "0");
    addKv("Ore senza riga", fmtNum(selectedMissing || missingHours, 0));
    addKv("Ore con validità ≠ 1", fmtNum(invalidHours, 0));
    body.append(grid);

    const countsDetails = el("details", { class: "detail-acc" });
    countsDetails.append(el("summary", { text: "Conteggi per codice di validità della fonte" }));
    const countsBody = el("div", { class: "detail-acc-body" });
    const vcRows = Object.keys(validityCounts).sort(function (a, b) {
      return Number(a) - Number(b);
    }).map(function (key) {
      return ["Codice " + key, fmtNum(Number(validityCounts[key]), 0)];
    });
    if (!vcRows.length) vcRows.push(["Nessun conteggio per codice", "—"]);
    countsBody.append(buildDataTable(["Codice validità fonte", "Ore"], vcRows, "Conteggi riportati dalla serie della stazione."));
    countsDetails.append(countsBody);
    body.append(countsDetails);

    const meta = el("details", { class: "detail-acc" });
    meta.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const metaBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Codice stazione", p.code);
    addDlRow(dl, "Identificativo fonte", p.source_id);
    addDlRow(dl, "Nome (registro)", p.name);
    addDlRow(dl, "Tipo stazione", p.station_type);
    addDlRow(dl, "Zona", p.station_area);
    addDlRow(dl, "Codice regione", p.region_code);
    addDlRow(dl, "Codice provincia", p.province_code);
    addDlRow(dl, "Comune", p.municipality);
    addDlRow(dl, "Abbinamento al registro", p.crosswalk ? "candidato codice stazione" : "—");
    addDlRow(dl, "Incertezza coordinate", p.coordinate_uncertainty || (p.crosswalk ? "candidate_crosswalk" : "—"));
    addDlRow(dl, "Altitudine (m)", p.altitude);
    const lims = uniqueList(textItems(layer.limitations));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul = el("ul");
      for (const line of lims) ul.append(el("li", { text: plainItalian(line) }));
      blk.append(ul);
      metaBody.append(blk);
    }
    metaBody.append(dl);
    meta.append(metaBody);
    body.append(meta);

    appendDetailActions(body);
    appendDetailNotes(body, layer, runtime, [capitalise(EEA_TIME_NOTE), "Verifica fonte registrata nel file: " + ((layer.quality && Array.isArray(layer.quality.verification_codes)) ? layer.quality.verification_codes.join(", ") : "1") + "."]);
  }

  function renderStationSeriesDetail(layer, feature, runtime, body) {
    const p = feature.properties || {};
    const data = runtime && runtime.data ? runtime.data : {};
    const pollutant = data.pollutant || activePollutant(layer, runtime) || {};
    const dates = Array.isArray(data.dates) ? data.dates : [];
    const series = data.series && typeof data.series === "object" ? data.series : {};
    const stationId = p.id !== undefined && p.id !== null ? String(p.id) : (p.__rawId || p.__fid || "");
    const entrySet = series[stationId] && Array.isArray(series[stationId].e) ? series[stationId].e : [];
    const di = state.date ? dates.indexOf(String(state.date)) : -1;
    let entry = null;
    if (di >= 0) {
      for (const candidate of entrySet) {
        if (candidate && Number(candidate[0]) === di) {
          entry = candidate;
        }
      }
    }
    const value = entry ? parseFiniteNumber(entry[1]) : null;
    const insuff = entry ? entry[2] === true : false;
    const exceed = entry ? entry[3] === true : false;
    const unit = pollutant.unit || "";
    const pollutantLabel = pollutant.name || pollutant.label || String(state.param || "");
    dom.detailEyebrow.textContent = "Stazione · Aria";
    dom.detailTitle.textContent = p.name ? String(p.name) : "Stazione " + stationId;
    dom.detailSub.textContent = [p.comune, p.provincia, p.network].filter(Boolean).join(" · ");

    const tags = el("div", { class: "detail-tags" });
    tags.append(el("span", { class: "tag tag--green", text: pollutantLabel }));
    tags.append(el("span", { class: "tag", text: formatItDate(state.date) }));
    if (p.area_type) tags.append(el("span", { class: "tag", text: "Zona: " + humanizeToken(p.area_type) }));
    if (p.station_type) tags.append(el("span", { class: "tag", text: "Tipo: " + humanizeToken(p.station_type) }));
    body.append(tags);

    const card = el("section", { class: "detail-card" });
    card.append(el("p", { class: "detail-card-label", text: "Dato del " + formatItDate(state.date) }));
    if (value !== null) {
      card.append(el("p", { class: "detail-metric", text: formatUnitValue(value, unit, 3) || fmtNum(value, 3) || "—" }));
      card.append(el("p", { class: "detail-metric-sub", text: "Valore giornaliero grezzo come riportato dalla fonte, unità " + (prettyUnit(unit) || "non indicata") + "." }));
    } else {
      card.append(el("p", { class: "detail-missing-title", text: "Nessun dato per questa data" }));
      card.append(el("p", { class: "detail-metric-sub", text: "La stazione non ha una riga nella fonte per la data selezionata: nessuna interpolazione." }));
    }
    const flagFields = Array.isArray(pollutant.flag_fields) ? pollutant.flag_fields : [];
    if (entry && flagFields.length) {
      const flagWrap = el("div", { class: "detail-tags" });
      if (insuff) flagWrap.append(el("span", { class: "status-pill status-pill--accent", text: "Dati insufficienti — flag fonte" }));
      if (exceed) flagWrap.append(el("span", { class: "status-pill status-pill--accent", text: "Superamento segnalato dalla fonte — flag fonte" }));
      if (!insuff && !exceed) flagWrap.append(el("span", { class: "status-pill", text: "Nessun flag fonte segnalato per questa data" }));
      card.append(flagWrap);
      card.append(el("p", { class: "detail-note", text: "I flag sono valori booleani riportati dalla fonte (dati_insuff, pres_superam) e non una valutazione." }));
    }
    card.append(sourceLine(layer));
    body.append(card);
    const seriesDup = duplicateDisclosure(layer, runtime);
    body.append(el("p", { class: "detail-note", text: SERIES_NO_AGG_NOTE + (seriesDup ? " " + capitalise(seriesDup) + "." : "") }));

    const year = state.date ? String(state.date).slice(0, 4) : "";
    const chartWrap = el("section", { class: "detail-card detail-card--chart-prominent" });
    chartWrap.append(el("p", { class: "detail-card-label", text: "Serie giornaliera grezza" + (year ? " · " + year : "") }));
    if (/^\d{4}$/.test(year)) {
      const byDate = new Map();
      for (const e of entrySet) {
        if (!e) continue;
        const di2 = Number(e[0]);
        const dateStr = dates[di2];
        if (!dateStr || dateStr.slice(0, 4) !== year) continue;
        byDate.set(String(dateStr), e);
      }
      const samples = [];
      const start = new Date(Number(year), 0, 1);
      const end = new Date(Number(year), 11, 31);
      const cursor = new Date(start.getTime());
      while (cursor.getTime() <= end.getTime()) {
        const key = isoDateFromParts(cursor.getFullYear(), cursor.getMonth(), cursor.getDate());
        const dayEntry = byDate.get(key) || null;
        let dayValue = dayEntry ? parseFiniteNumber(dayEntry[1]) : null;
        const dayWarn = dayEntry ? (dayEntry[2] === true || dayEntry[3] === true) : false;
        if (dayValue === null) dayValue = null;
        const flagBits = [];
        if (dayEntry && dayEntry[2] === true) flagBits.push("dati insufficienti");
        if (dayEntry && dayEntry[3] === true) flagBits.push("superamento segnalato");
        samples.push({
          t: key,
          label: key,
          value: dayValue,
          raw: dayEntry && dayEntry[1] !== null && dayEntry[1] !== undefined ? String(dayEntry[1]) : null,
          status: dayValue !== null ? "numeric" : (dayEntry ? "missing" : "missing"),
          variant: dayValue !== null && dayWarn ? "warn" : "normal",
          note: flagBits.length ? "Flag fonte: " + flagBits.join(", ") : (dayEntry ? "" : "Nessun dato nella fonte"),
        });
        cursor.setDate(cursor.getDate() + 1);
      }
      const numericDays = samples.filter(function (s) { return s.value !== null; }).length;
      const flagDays = samples.filter(function (s) { return s.variant === "warn"; }).length;
      const chart = buildLineChartFigure(samples, {
        unit: unit,
        title: "Serie giornaliera grezza " + year + " · " + pollutantLabel,
        ariaLabel: "Grafico dei valori giornalieri grezzi di " + pollutantLabel + " per la stazione " + (p.name || stationId) + " nel " + year,
        caption: "Valori giornalieri grezzi come riportati dalla fonte; giorni senza dato non collegati (nessuna interpolazione). Punti arancioni: flag fonte.",
        xTickLabel: function (sample) { return formatItDateShort(sample.label); },
        emptyText: "Nessun giorno con valore numerico per l'anno selezionato.",
      });
      chartWrap.append(chart);
      appendChartTableDetails(chartWrap, samples, {
        unit: unit,
        title: "Serie giornaliera grezza " + year + " · " + pollutantLabel,
        caption: "Tutti i giorni dell'anno con valore grezzo, stato e flag fonte.",
      });
      chartWrap.append(el("p", { class: "detail-note", text: fmtNum(numericDays, 0) + " giorni con valore numerico su " + fmtNum(samples.length, 0) + " giorni del " + year + "; " + fmtNum(samples.length - numericDays, 0) + " giorni senza dato (nessuna interpolazione); " + fmtNum(flagDays, 0) + " giorni con flag fonte (punti arancioni)." }));
    } else {
      chartWrap.append(el("div", { class: "dash-empty", text: "Data non valida: seleziona una data per vedere la serie." }));
    }
    body.append(chartWrap);
    appendSubstanceExplanation(body, pollutant.name || pollutant.label || state.param);

    const dup = duplicateDisclosure(layer, runtime);
    if (dup) {
      const q = el("p", { class: "detail-note", text: capitalise(dup) + ". " + SERIES_NO_AGG_NOTE });
      body.append(q);
    }

    const meta = el("details", { class: "detail-acc" });
    meta.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const metaBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Identificativo stazione", p.id);
    addDlRow(dl, "Nome (fonte)", p.name);
    addDlRow(dl, "Rete", p.network);
    addDlRow(dl, "Comune", p.comune);
    addDlRow(dl, "Provincia", p.provincia);
    addDlRow(dl, "Zona", p.area_type);
    addDlRow(dl, "Tipo stazione", p.station_type);
    if (p.has_no2 !== undefined) addDlRow(dl, "Presenza NO₂ nella fonte", boolLabel(p.has_no2));
    if (p.has_pm10 !== undefined) addDlRow(dl, "Presenza PM10 nella fonte", boolLabel(p.has_pm10));
    if (p.lon !== undefined) addDlRow(dl, "Longitudine", p.lon);
    if (p.lat !== undefined) addDlRow(dl, "Latitudine", p.lat);
    if (flagFields.length) addDlRow(dl, "Campi flag fonte", flagFields.join(", "));
    metaBody.append(dl);
    const lims = uniqueList(textItems(layer.limitations));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul = el("ul");
      for (const line of lims) ul.append(el("li", { text: plainItalian(line) }));
      blk.append(ul);
      metaBody.append(blk);
    }
    meta.append(metaBody);
    body.append(meta);

    appendDetailActions(body);
    appendDetailNotes(body, layer, runtime, [SERIES_NO_AGG_NOTE, flagFields.length ? "I flag fonte (dati_insuff, pres_superam) sono riportati come booleani dalla fonte e non sono una valutazione." : ""]);
  }

  function renderWaterDetail(layer, feature, runtime, body) {
    const p = feature.properties || {};
    const data = runtime && runtime.data ? runtime.data : {};
    const param = activeWaterParameter(layer, runtime);
    if (!param) { closeDetail({ skipHash: true }); return; }
    const pointId = p.id !== undefined && p.id !== null && p.id !== "" ? String(p.id) :
      (p.code !== undefined && p.code !== null && p.code !== "" ? String(p.code) : (p.__rawId || p.__fid || ""));
    const latestMap = runtime && runtime.metadata && runtime.metadata.latestByPoint ? runtime.metadata.latestByPoint : null;
    const latest = latestMap ? latestMap.get(pointId) || null : null;
    const matrixSel = selectorDef(layer, "matrix");
    const matrixLabel = state.matrix ? (function () {
      let label = String(state.matrix);
      if (Array.isArray(data.matrices)) {
        const found = data.matrices.find(function (m) {
          const value = m && typeof m === "object" ? String(m.value) : String(m);
          return value === String(state.matrix);
        });
        if (found && typeof found === "object" && found.label) label = String(found.label);
      }
      if (label === String(state.matrix) && matrixSel) {
        const opt = selectorOptionList(matrixSel).find(function (o) { return o.value === String(state.matrix); });
        if (opt) label = opt.label;
      }
      return label;
    })() : "";
    const unit = param.unit || "";
    dom.detailEyebrow.textContent = "Punto di campionamento · Acqua";
    const meaningfulName = meaningfulPointName(p, pointId);
    dom.detailTitle.textContent = meaningfulName || waterHeadline(layer);
    dom.detailSub.textContent = [p.comune, p.provincia].filter(Boolean).join(" · ");

    const tags = el("div", { class: "detail-tags" });
    if (state.selectedPointId) tags.append(el("span", { class: "tag tag--green", text: "Punto selezionato" }));
    if (state.matrix && matrixSel) tags.append(el("span", { class: "tag", text: matrixLabel }));
    else tags.append(el("span", { class: "tag", text: String(param.label || param.id) }));
    body.append(tags);

    const card = el("section", { class: "detail-card" });
    card.append(el("p", { class: "detail-card-label", text: String(param.label || param.id) + " · " + (state.year || "anno non indicato") + (state.matrix && matrixSel ? " · " + matrixLabel : "") }));
    let latestStatus = "no_sample";
    let latestRaw = "";
    let latestDate = "";
    let latestLimit = null;
    if (latest) {
      latestDate = String(latest[0] || "");
      latestRaw = latest[1] === null || latest[1] === undefined ? "" : String(latest[1]);
      latestStatus = latest[2] ? String(latest[2]) : "missing";
      const num = parseFiniteNumber(latest[3]);
      latestLimit = parseFiniteNumber(latest[4]);
      if (latestStatus === "numeric" && num !== null) {
        card.append(el("p", { class: "detail-metric", text: formatUnitValue(num, unit, 3) || fmtNum(num, 3) || "—" }));
        card.append(el("p", { class: "detail-metric-sub", text: "Ultimo dato dell'anno selezionato: " + formatItDate(latestDate) + " · valore numerico come riportato dalla fonte." }));
        if (latestRaw) card.append(el("p", { class: "detail-note", text: "Risultato grezzo della fonte: " + latestRaw }));
      } else if (latestStatus === "below_loq") {
        const title = latestLimit !== null ? "< " + (fmtNum(latestLimit, 3) || String(latestLimit)) + (unit ? " " + prettyUnit(unit) : "") : (latestRaw || "Sotto limite di quantificazione");
        card.append(el("p", { class: "detail-missing-title", text: title }));
        card.append(el("p", { class: "detail-metric-sub", text: "Ultimo dato dell'anno selezionato: " + formatItDate(latestDate) + " · sotto limite di quantificazione (non zero)." }));
        if (latestRaw) card.append(el("p", { class: "detail-note", text: "Risultato grezzo della fonte: " + latestRaw }));
      } else if (latestStatus === "not_determined") {
        card.append(el("p", { class: "detail-missing-title", text: "Non determinato" }));
        card.append(el("p", { class: "detail-metric-sub", text: "Ultimo dato dell'anno selezionato: " + formatItDate(latestDate) + (latestRaw ? " · valore grezzo: " + latestRaw : "") + "." }));
      } else if (latestStatus === "other_text") {
        card.append(el("p", { class: "detail-missing-title", text: latestRaw || "Altro esito testuale della fonte" }));
        card.append(el("p", { class: "detail-metric-sub", text: "Ultimo dato dell'anno selezionato: " + formatItDate(latestDate) + " · esito testuale come riportato dalla fonte." }));
      } else {
        card.append(el("p", { class: "detail-missing-title", text: "Nessun valore nella riga" }));
        card.append(el("p", { class: "detail-metric-sub", text: "Ultimo dato dell'anno selezionato: " + formatItDate(latestDate) + "." }));
      }
    } else {
      card.append(el("p", { class: "detail-missing-title", text: "Nessun campione" }));
      card.append(el("p", { class: "detail-metric-sub", text: "Nessun campione per il parametro, l'anno" + (state.matrix && matrixSel ? " e la matrice" : "") + " selezionati." }));
    }
    if (param.note) card.append(el("p", { class: "detail-note", text: String(param.note) }));
    card.append(sourceLine(layer));
    body.append(card);
    body.append(el("p", { class: "detail-note", text: WATER_NO_AGG_NOTE }));

    const allEntries = param.points && Array.isArray(param.points[pointId]) ? param.points[pointId] : [];
    const filtered = [];
    for (let i = 0; i < allEntries.length; i++) {
      const e = allEntries[i];
      if (!Array.isArray(e)) continue;
      if (matrixSel) {
        const m = String(e[5] === null || e[5] === undefined ? "" : e[5]).toUpperCase();
        if (m !== String(state.matrix || "").toUpperCase()) continue;
      }
      filtered.push({ entry: e, index: i });
    }
    const chartWrap = el("section", { class: "detail-card detail-card--chart-prominent" });
    chartWrap.append(el("p", { class: "detail-card-label", text: "Valori numerici nel tempo" }));
    const sortedAsc = filtered.slice().sort(function (a, b) {
      const da = String(a.entry[0] || "");
      const db = String(b.entry[0] || "");
      if (da !== db) return da.localeCompare(db);
      return a.index - b.index;
    });
    const allSamples = [];
    const chartSamples = [];
    let numericCount = 0;
    let censorCount = 0;
    let censorPlottedCount = 0;
    let censorNoLimit = 0;
    let otherCount = 0;
    for (const rec of sortedAsc) {
      const e = rec.entry;
      const status = e[2] ? String(e[2]) : "missing";
      const dateStr = String(e[0] || "");
      const num = parseFiniteNumber(e[3]);
      const limit = parseFiniteNumber(e[4]);
      const rawText = e[1] === null || e[1] === undefined ? null : String(e[1]);
      if (status === "numeric" && num !== null) {
        numericCount++;
        const numericSample = {
          t: dateStr,
          label: dateStr,
          value: num,
          variant: "normal",
          raw: rawText,
          status: status,
          note: matrixCodeForEntry(e, matrixSel) + (state.matrix && matrixSel ? " · " + matrixLabel : ""),
        };
        allSamples.push(numericSample);
        chartSamples.push(numericSample);
      } else if (status === "below_loq") {
        censorCount++;
        if (limit === null) censorNoLimit++;
        else censorPlottedCount++;
        const censorSample = {
          t: dateStr,
          label: dateStr,
          value: null,
          censorY: limit,
          variant: "censor",
          raw: rawText,
          status: status,
          note: "Sotto limite di quantificazione (non zero)" + (limit === null && rawText ? ": " + rawText : ""),
        };
        allSamples.push(censorSample);
        if (limit !== null) chartSamples.push(censorSample);
        else chartSamples.push({
          t: dateStr,
          label: dateStr,
          value: null,
          variant: "other",
          raw: rawText,
          status: status,
          note: "Sotto limite senza limite numerico: non posizionato sulla scala (non zero)",
        });
      } else {
        otherCount++;
        const otherSample = {
          t: dateStr,
          label: dateStr,
          value: null,
          variant: status === "missing" ? "missing" : "other",
          raw: rawText,
          status: status,
          note: waterStatusLabel(layer, status),
        };
        allSamples.push(otherSample);
        chartSamples.push(otherSample);
      }
    }
    const chart = buildLineChartFigure(chartSamples, {
      unit: unit,
      title: "Valori numerici e limiti nel tempo · " + String(param.label || param.id),
      ariaLabel: "Grafico dei valori numerici e dei limiti nel tempo per " + String(param.label || param.id) + (unit ? " in " + prettyUnit(unit) : ""),
      caption: "Valori numerici grezzi nel tempo; i valori sotto limite con limite numerico sono cerchi vuoti al limite, non zero; quelli senza limite numerico restano nella tabella e non sono posizionati sulla scala; nessuna aggregazione; punti non collegati tra campioni.",
      xTickLabel: function (sample) { return formatItDate(sample.label); },
      connect: false,
      emptyText: "Nessun valore numerico o limite numerico posizionabile per il parametro e la matrice selezionati.",
    });
    chartWrap.append(chart);
    chartWrap.append(el("p", { class: "detail-note", text: fmtNum(numericCount, 0) + " valori numerici; " + fmtNum(censorCount, 0) + " valori sotto limite (" + fmtNum(censorPlottedCount, 0) + " con limite numerico mostrati come cerchi vuoti al limite, mai zero" + (censorNoLimit ? "; " + fmtNum(censorNoLimit, 0) + " senza limite numerico non posizionati sulla scala ma presenti in tabella" : "") + "); " + fmtNum(otherCount, 0) + " altri esiti o dati mancanti. Nota: valori sotto limite mostrati come categorie, non come zero." }));
    body.append(chartWrap);
    appendSubstanceExplanation(body, param.name || param.label || param.id);

    const historyWrap = el("section", { class: "detail-card" });
    historyWrap.append(el("p", { class: "detail-card-label", text: "Storico grezzo · " + String(param.label || param.id) + (state.matrix && matrixSel ? " · " + matrixLabel : "") }));
    if (!filtered.length) {
      historyWrap.append(el("div", { class: "dash-empty", text: "Nessun risultato storico per questo parametro e questa matrice." }));
    } else {
      const captionBits = ["Risultati grezzi come riportati dalla fonte"];
      if (unit) captionBits.push("unità " + prettyUnit(unit));
      if (state.matrix && matrixSel) captionBits.push("matrice " + matrixLabel);
      captionBits.push("nessuna aggregazione");
      const tableWrap = buildChartDataTable(allSamples, {
        unit: unit,
        title: "Storico grezzo · " + String(param.label || param.id),
        caption: captionBits.join(" · ") + ".",
      });
      historyWrap.append(tableWrap);
    }
    body.append(historyWrap);

    const meta = el("details", { class: "detail-acc" });
    meta.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const metaBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    addDlRow(dl, "Identificativo punto", pointId);
    addDlRow(dl, "Nome", p.name);
    addDlRow(dl, "Codice", p.code);
    addDlRow(dl, "Comune", p.comune);
    addDlRow(dl, "Provincia", p.provincia);
    addDlRow(dl, "Corpo idrico", p.water_body);
    addDlRow(dl, "Bacino", p.basin);
    const coords = feature.geometry && Array.isArray(feature.geometry.coordinates) ? feature.geometry.coordinates : null;
    if (coords && coords.length >= 2) addDlRow(dl, "Coordinate", fmtNum(Number(coords[1]), 4) + "° N, " + fmtNum(Number(coords[0]), 4) + "° E");
    metaBody.append(dl);
    const lims = uniqueList(textItems(layer.limitations));
    if (lims.length) {
      const blk = el("div", { class: "detail-sublist" });
      blk.append(el("h4", { text: "Limitazioni dichiarate" }));
      const ul = el("ul");
      for (const line of lims) ul.append(el("li", { text: plainItalian(line) }));
      blk.append(ul);
      metaBody.append(blk);
    }
    meta.append(metaBody);
    body.append(meta);

    appendDetailActions(body);
    appendDetailNotes(body, layer, runtime, [WATER_NO_AGG_NOTE, param.note ? String(param.note) + "." : ""]);
  }

  function mosaicoDateText(p) {
    if (p.activation_date_epoch_1970 === true) return "01/01/1970 (data convenzionale)";
    if (p.activation_date) return formatItDate(p.activation_date) + (p.activation_date_raw ? " · fonte: " + String(p.activation_date_raw) : "");
    if (p.activation_date_raw) return String(p.activation_date_raw);
    return "—";
  }

  function renderMosaicoDetail(layer, feature, runtime, body) {
    const p = feature.properties || {};
    const statusText = p.contamination_status ? String(p.contamination_status) : "non disponibile";
    const conventional = p.conventional_coordinates === true;
    const match = p.municipality_match !== null && p.municipality_match !== undefined ? String(p.municipality_match) : "";
    const outside = p.outside_municipality === true || match === "outside";
    const unknown = match === "unknown";
    dom.detailEyebrow.textContent = "Siti contaminati · Procedura MOSAICO";
    dom.detailTitle.textContent = p.municipality ? String(p.municipality) : "Procedura " + (p.procedure_id !== null && p.procedure_id !== undefined ? String(p.procedure_id) : "");
    dom.detailSub.textContent = [p.province, p.region].filter(Boolean).join(" · ");

    const tags = el("div", { class: "detail-tags" });
    tags.append(el("span", { class: "status-pill status-pill--green", text: statusText }));
    tags.append(el("span", { class: "status-pill" + (conventional ? " status-pill--accent" : ""), text: "Coordinate convenzionali: " + boolLabel(p.conventional_coordinates) }));
    if (outside) tags.append(el("span", { class: "status-pill status-pill--accent", text: "Fuori dal comune indicato" }));
    if (unknown) tags.append(el("span", { class: "status-pill status-pill--accent", text: "Comune non verificabile" }));
    if (p.activation_date_epoch_1970 === true) tags.append(el("span", { class: "status-pill status-pill--accent", text: "Data convenzionale 01/01/1970" }));
    body.append(tags);

    const callout = el("div", { class: "detail-callout" });
    callout.append(el("strong", { text: "Procedimento amministrativo, non sito unico" }));
    callout.append(el("p", { text: capitalise(MOSAICO_CAVEAT) }));
    body.append(callout);

    const card = el("section", { class: "detail-card" });
    card.append(el("p", { class: "detail-card-label", text: "Stato dichiarato dalla fonte" }));
    card.append(el("p", { class: "detail-metric", text: statusText }));
    card.append(el("p", { class: "detail-metric-sub", text: "Classificazione amministrativa della fonte, non misura di severità né prevalenza." }));
    const dlMain = el("dl", { class: "detail-dl" });
    addDlRow(dlMain, "Data di attivazione", mosaicoDateText(p));
    addDlRow(dlMain, "Stato della procedura", p.procedure_status);
    addDlRow(dlMain, "Tipo di procedura", p.procedure_type);
    addDlRow(dlMain, "Autorità competente", p.authority);
    addDlRow(dlMain, "ARPA/APPA", p.arpae);
    addDlRow(dlMain, "Comune", [p.municipality, p.province, p.region].filter(Boolean).join(" · "));
    addDlRow(dlMain, "Sito orfano", boolLabel(p.orphan_site));
    card.append(dlMain);
    const uinfo = mosaicoUncertaintyInfo(layer, runtime);
    const uncCountBits = [];
    if (uinfo.conventional !== null) uncCountBits.push("Coordinate convenzionali: " + fmtNum(uinfo.conventional, 0));
    if (uinfo.outside !== null) uncCountBits.push("Fuori dal comune indicato: " + fmtNum(uinfo.outside, 0));
    if (uinfo.geometryUnavailable !== null) uncCountBits.push("Comuni senza geometria: " + fmtNum(uinfo.geometryUnavailable, 0));
    if (uncCountBits.length) card.append(el("p", { class: "detail-note", text: "Incertezza geografica nel livello — " + uncCountBits.join(" · ") + "." }));
    card.append(sourceLine(layer));
    body.append(card);

    const positionBits = [];
    if (conventional) positionBits.push("Coordinate convenzionali indicate dalla fonte.");
    if (outside) positionBits.push("La posizione ricade fuori dal comune indicato dalla fonte: non è un'ubicazione precisa verificata.");
    if (unknown) positionBits.push("Il comune non è verificabile con la geometria disponibile: posizione incerta.");
    if (p.coordinate_uncertainty && String(p.coordinate_uncertainty) !== "none" && !conventional && !outside && !unknown) {
      positionBits.push("Incertezza coordinate dichiarata: " + String(p.coordinate_uncertainty) + ".");
    }
    if (positionBits.length) {
      const posCard = el("div", { class: "detail-callout detail-callout--uncertainty" });
      posCard.append(el("strong", { text: "Posizione dichiarata" }));
      posCard.append(el("p", { text: positionBits.join(" ") + " " + MOSAICO_UNCERTAINTY_NOTE }));
      body.append(posCard);
    }

    const det = el("details", { class: "detail-acc" });
    det.append(el("summary", { text: "Dati tecnici e identificativi" }));
    const detBody = el("div", { class: "detail-acc-body" });
    const dl = el("dl", { class: "detail-dl" });
    const rows = [
      ["Identificativo procedura (fonte)", "procedure_id"],
      ["Identificativo univoco procedura", "procedure_unique_id"],
      ["Codice regionale", "regional_code"],
      ["Regione", "region"],
      ["Provincia", "province"],
      ["Comune", "municipality"],
      ["Codice comune", "municipality_code"],
      ["Codici comuni secondari", "secondary_municipality_codes"],
      ["Autorità competente", "authority"],
      ["ARPA/APPA", "arpae"],
      ["Data attivazione (stringa fonte)", "activation_date_raw"],
      ["Data attivazione (ISO)", "activation_date"],
      ["Data convenzionale 01/01/1970", "activation_date_epoch_1970"],
      ["Stato della procedura", "procedure_status"],
      ["Tipo di procedura", "procedure_type"],
      ["Stato di contaminazione", "contamination_status"],
      ["Sito orfano", "orphan_site"],
      ["Coordinate convenzionali", "conventional_coordinates"],
      ["Corrispondenza comune", "municipality_match"],
      ["Fuori dal comune indicato", "outside_municipality"],
      ["Incertezza coordinate", "coordinate_uncertainty"],
      ["Tipo soggetto", "subject_type"],
      ["Ruolo", "role"],
      ["Causale", "reason"],
      ["Codice SIN", "sin_code"],
      ["ID oggetto", "objectid"],
    ];
    for (const row of rows) {
      const key = row[1];
      const value = p[key];
      let fieldText = "";
      if (typeof value === "boolean") fieldText = boolLabel(value);
      else if (value === null || value === undefined || value === "") fieldText = "—";
      else fieldText = String(value);
      if (key === "activation_date" && value) fieldText = String(value) + " (" + formatItDate(value) + ")";
      addDlRow(dl, row[0], fieldText);
    }
    addDlRow(dl, "CRS fonte", "EPSG:32632 (riconvertito in WGS84 per la mappa)");
    detBody.append(dl);
    det.append(detBody);
    body.append(det);

    appendDetailActions(body);
    appendDetailNotes(body, layer, runtime, [capitalise(MOSAICO_CAVEAT), MOSAICO_CRS_NOTE, MOSAICO_UNCERTAINTY_NOTE]);
  }

  /* ------------------------------------------------------------------ */
  /* Non-geographic dashboards                                           */
  /* ------------------------------------------------------------------ */

  const DASH_STATUS_COLORS = ["#1c5c49", "#d99a4e", "#8a9691", "#a8b6c4", "#bf4d33", "#7c8f83", "#b98a5e"];

  let dashboardData = null;
  let dashboardLayerId = null;

  function dashboardFindParameter(data, paramId) {
    const list = data && Array.isArray(data.parameters) ? data.parameters : [];
    const wanted = paramId === null || paramId === undefined ? "" : String(paramId);
    return list.find(function (p) {
      if (!p) return false;
      return String(p.id) === wanted || (p.code !== undefined && String(p.code) === wanted);
    }) || null;
  }

  function dashboardParamId(param) {
    if (!param) return "";
    return param.id !== undefined && param.id !== null ? String(param.id) : String(param.code || "");
  }

  function isPugliaDashboard(layer, data) {
    return (layer && layer.id === "acqua-puglia-potabile") || (data && data.parameter_kind === "drinking_water_parameter");
  }

  function isEfsaDashboard(layer, data) {
    if (layer && (layer.id === "cibo-contaminanti-efsa" || layer.id === "cibo-pesticidi-efsa")) return true;
    return !!(data && (data.parameter_kind === "contaminant" || data.parameter_kind === "pesticide"));
  }

  function sanitizePrimaryCopy(text) {
    const raw = plainItalian(text);
    const cleaned = raw
      .replace(/non[_\s-]+release[_\s-]+matched/gi, "non verificato sulla release 2024")
      .replace(/\brelease[_\s-]+matched\b/gi, "verificato sulla release 2024")
      .replace(/\bresVal\b/g, "valore quantificato")
      .replace(/\bresLOQ\b/g, "limite di quantificazione")
      .replace(/\bresType\b/g, "stato del risultato")
      .replace(/\bresUnit\b/g, "unità")
      .replace(/\bdati_insuff\b/gi, "dati insufficienti")
      .replace(/\bpres_superam\b/gi, "possibile superamento")
      .replace(/\bwithheld\b/gi, "non pubblicato")
      .replace(/\binternal_only\b/gi, "uso interno")
      .replace(/\beligible_values\b/gi, "valori ammessi")
      .replace(/\bfinite_parse_values\b/gi, "valori numerici")
      .replace(/\blabel_it\b/g, "traduzione italiana")
      .replace(/\(?\s*FoodEx2(?:\s+MTX\s+[\d.]+)?(?:\s*\/\s*SSD2)?\s*\)?/gi, "")
      .replace(/\(\s*SSD2\s*\)/gi, "")
      .replace(/\b(?:SSD2|FoodEx2|FoodEx)\b/gi, "")
      .replace(/\bMTX\s*[\d.]+\b/gi, "")
      .replace(/\(\s*(?:VAL|LOQ|CCB|LOD|BIN)\s*\)/gi, "")
      .replace(/\s*\/\s*(?=[,.;:]|$)/g, "")
      .replace(/\s{2,}/g, " ")
      .replace(/\s+([,.;:])/g, "$1")
      .trim();
    return cleaned;
  }

  function plainDashboardLabel(text) {
    const raw = String(text === null || text === undefined ? "" : text);
    const cleaned = sanitizePrimaryCopy(raw)
      .replace(/\s*\((?:VAL|LOQ|CCB|LOD|BIN|resVal|resLOQ|SSD2|FoodEx2)\)/gi, "")
      .replace(/\b(?:resVal|resLOQ|SSD2|FoodEx2|FoodEx)\b/gi, "")
      .replace(/\s{2,}/g, " ")
      .trim();
    return cleaned;
  }

  function dashboardStatusLabel(data, code) {
    const labels = data && data.status_labels && typeof data.status_labels === "object" ? data.status_labels : {};
    if (Object.prototype.hasOwnProperty.call(labels, code) && labels[code]) return plainDashboardLabel(labels[code]);
    if (Object.prototype.hasOwnProperty.call(STATUS_LABELS_PLAIN, code)) return STATUS_LABELS_PLAIN[code];
    return String(code);
  }

  function dashboardOutcomeLabel(key) {
    if (Object.prototype.hasOwnProperty.call(OUTCOME_LABELS_PLAIN, key)) return OUTCOME_LABELS_PLAIN[key];
    return plainDashboardLabel(String(key));
  }

  function sumObjectValues(obj) {
    if (!obj || typeof obj !== "object") return null;
    let total = 0;
    let any = false;
    for (const key of Object.keys(obj)) {
      const v = Number(obj[key]);
      if (Number.isFinite(v)) {
        total += v;
        any = true;
      }
    }
    return any ? total : null;
  }

  function dashboardMetricValue(metricId, param, data) {
    const id = String(metricId || "").toLowerCase();
    const statusCounts = param && param.status_counts && typeof param.status_counts === "object" ? param.status_counts : {};
    const outcomeCounts = param && param.outcome_counts && typeof param.outcome_counts === "object" ? param.outcome_counts : {};
    const valueOf = function (key) {
      if (Object.prototype.hasOwnProperty.call(statusCounts, key)) return Number(statusCounts[key]);
      return null;
    };
    if (id === "records" || id === "total" || id === "totals" || id === "analyses" || id === "analisi") {
      if (param && Number.isFinite(Number(param.records))) return Number(param.records);
      const sum = sumObjectValues(statusCounts);
      return sum;
    }
    if (id === "quantified" || id === "val" || id === "numeric" || id === "quantificati") {
      const v = valueOf("VAL");
      return v !== null ? v : valueOf("numeric");
    }
    if (id === "below_loq" || id === "loq" || id === "below_limit" || id === "sotto_loq") {
      const v = valueOf("LOQ");
      return v !== null ? v : valueOf("below_limit");
    }
    if (id === "qualitative" || id === "qualitativo") return valueOf("qualitative");
    if (id === "missing" || id === "mancanti") {
      const v = valueOf("missing");
      if (v !== null) return v;
      return Object.prototype.hasOwnProperty.call(outcomeCounts, "missing") ? Number(outcomeCounts.missing) : null;
    }
    if (id === "conforme" || id === "compliant") {
      return Object.prototype.hasOwnProperty.call(outcomeCounts, "Conforme") ? Number(outcomeCounts.Conforme) : null;
    }
    if (id === "non_conforme" || id === "non_compliant" || id === "nonconforme") {
      return Object.prototype.hasOwnProperty.call(outcomeCounts, "Non conforme") ? Number(outcomeCounts["Non conforme"]) : null;
    }
    if (id.indexOf("status_") === 0) {
      const key = metricId.slice(7);
      if (Object.prototype.hasOwnProperty.call(statusCounts, key)) return Number(statusCounts[key]);
    }
    if (id.indexOf("outcome_") === 0) {
      const key = metricId.slice(8);
      if (Object.prototype.hasOwnProperty.call(outcomeCounts, key)) return Number(outcomeCounts[key]);
    }
    if (Object.prototype.hasOwnProperty.call(statusCounts, metricId)) return Number(statusCounts[metricId]);
    if (Object.prototype.hasOwnProperty.call(outcomeCounts, metricId)) return Number(outcomeCounts[metricId]);
    if (metricId === "VAL" || metricId === "LOQ" || metricId === "CCB" || metricId === "LOD" || metricId === "BIN") return valueOf(metricId);
    const totals = data && data.totals && typeof data.totals === "object" ? data.totals : {};
    if (id === "parameters" || id === "parameters_all") return totals.parameters_all;
    if (id === "food_codes" || id === "food_codes_all") return totals.food_codes_all;
    return null;
  }

  function dashboardUnitsText(param, data) {
    const labels = [];
    if (param && Array.isArray(param.units)) {
      for (const u of param.units) {
        if (!u) continue;
        const text = u.label || u.code || "";
        if (text && labels.indexOf(String(text)) === -1) labels.push(String(text));
      }
    }
    if (!labels.length && data && data.totals && Array.isArray(data.totals.unit_labels)) {
      for (const u of data.totals.unit_labels) {
        const text = u && typeof u === "object" ? String(u.label || u.code || "") : String(u || "");
        if (text && labels.indexOf(text) === -1) labels.push(text);
      }
    }
    if (labels.length) return labels.join(", ");
    return (data && data.unit_note) ? String(data.unit_note) : "";
  }

  function dashboardError(layer, err) {
    const detail = err && err.message ? " (" + err.message + ")" : "";
    dom.dashboardContent.replaceChildren();
    const box = el("div", { class: "dash-error", role: "alert" });
    box.append(el("strong", { text: "Non riusciamo a caricare i dati di questo livello." }));
    box.append(el("p", { text: (layer && layer.label ? String(layer.label) : "") + detail + " Controlla che il servizio dati locale sia attivo e riprova." }));
    dom.dashboardContent.append(box);
  }

  function dashboardPlainCaveat(layer, data) {
    if (layer && layer.caveat_short) {
      const shortCaveat = sanitizePrimaryCopy(layer.caveat_short);
      if (shortCaveat && shortCaveat.length <= 260 && !/release[_\s-]+matched|resVal|resLOQ|resType|resUnit|FoodEx2|SSD2|EPSG|withheld|internal_only|label_it/i.test(shortCaveat)) {
        if (isEfsaDashboard(layer, data)) {
          return shortCaveat + " Diritti d'uso del vocabolario FoodEx2 non chiariti; etichette non verificate sulla release 2024; uso interno, non pubblicabile.";
        }
        return shortCaveat;
      }
    }
    if (isPugliaDashboard(layer, data)) return "Conteggi di numero di analisi, non tasso di conformità; nessuna coordinata geografica.";
    if (isEfsaDashboard(layer, data)) return "Solo conteggi di record come riportati dalla fonte; nessuna scala di concentrazione continua.";
    const caveat = layer && layer.caveat ? String(layer.caveat).trim() : "";
    if (caveat) {
      const sentenceMatch = /^(.{1,190}?[.!?])(?:\s|$)/.exec(caveat);
      const firstSentence = sanitizePrimaryCopy(sentenceMatch ? sentenceMatch[1] : caveat);
      if (firstSentence.length <= 220 && !/release[_\s-]+matched|resVal|resLOQ|resType|resUnit|FoodEx2|SSD2|EPSG|withheld|internal_only|label_it/i.test(firstSentence)) {
        return firstSentence;
      }
    }
    return "Dati riportati dalla fonte, senza stime di rischio o conformità.";
  }

  function openDashboard(layer) {
    if (!dom.dashboardPanel) return;
    if (isMobile() && document.body.classList.contains("sheet-open")) hideExplorerSheet();
    if (document.body.classList.contains("detail-open")) closeDetail({ restoreFocus: false, skipHash: true });
    const cat = layer && layer.category ? categoryById(layer.category) : null;
    dom.dashboardEyebrow.textContent = cat ? cat.label : categoryLabelFallback(layer ? layer.category : "");
    dom.dashboardTitle.textContent = layer && layer.label ? (sanitizePrimaryCopy(layer.label) || "Dati del livello") : "Dati del livello";
    dom.dashboardMeta.textContent = layer ? sanitizePrimaryCopy(dedupeMetaTokens([layerPeriod(layer), layer.source_short || layer.source || ""]).join(" · ")) : "";
    dom.dashboardBadge.textContent = INTERNAL_BADGE;
    dom.dashboardCaveat.textContent = dashboardPlainCaveat(layer, null);
    dom.dashboardPanel.classList.remove("is-collapsed");
    dom.dashboardPanel.classList.add("is-open");
    dom.dashboardPanel.setAttribute("aria-hidden", "false");
    dom.dashboardPanel.inert = false;
    document.body.classList.add("dashboard-open");
    updateScaleContext();
    if (dom.dashboardGrab) dom.dashboardGrab.setAttribute("aria-expanded", "true");
    const body = dom.dashboardPanel.querySelector(".dashboard-body");
    if (body) body.scrollTop = 0;
    if (dom.dashboardTitle) {
      try { dom.dashboardTitle.focus({ preventScroll: true }); } catch (err) { dom.dashboardTitle.focus(); }
    }
  }

  function hideDashboard(opts) {
    if (!dom.dashboardPanel) return;
    const options = opts || {};
    const wasOpen = dom.dashboardPanel.classList.contains("is-open");
    dom.dashboardPanel.classList.remove("is-open");
    dom.dashboardPanel.classList.remove("is-collapsed");
    dom.dashboardPanel.style.transform = "";
    dom.dashboardPanel.setAttribute("aria-hidden", "true");
    dom.dashboardPanel.inert = true;
    document.body.classList.remove("dashboard-open");
    updateScaleContext();
    if (dom.dashboardGrab) dom.dashboardGrab.setAttribute("aria-expanded", "false");
    if (!options.silent && wasOpen && options.restoreFocus) {
      try { dom.layersFab.focus({ preventScroll: true }); } catch (err) { dom.layersFab.focus(); }
    }
  }

  function renderDashboardLoading(layer) {
    if (!dom.dashboardSelectors || !dom.dashboardContent) return;
    dom.dashboardSelectors.replaceChildren();
    dom.dashboardContent.replaceChildren();
    const loading = el("div", { class: "dash-loading", text: "Caricamento dei dati del livello in corso…" });
    dom.dashboardContent.append(loading);
  }

  function loadDashboardForLayer(layer, layerId, seq) {
    if (!dom.dashboardPanel) return;
    const finish = function (data) {
      if (seq !== applySeq || state.layer !== layerId) return;
      dashboardData = data;
      dashboardLayerId = layerId;
      renderDashboardSelectors(layer, data);
      renderDashboardContent(layer, data);
      syncHash();
    };
    if (dashboardCache.has(layerId)) {
      finish(dashboardCache.get(layerId));
      return;
    }
    renderDashboardLoading(layer);
    const dashboardFile = defaultFileFor(layer, layerId, "data_file");
    if (!dashboardFile) {
      dashboardError(layer, new Error("File dati non indicato nel livello"));
      showToast("Dati del livello non disponibili");
      return;
    }
    loadCachedJson(dataUrl(dashboardFile)).then(function (data) {
      if (!data || typeof data !== "object" || !Array.isArray(data.parameters)) {
        throw new Error("Formato dati aggregati non riconosciuto");
      }
      dashboardCache.set(layerId, data);
      finish(data);
    }).catch(function (err) {
      if (seq !== applySeq || state.layer !== layerId) return;
      dashboardError(layer, err);
      showToast("Dati del livello non disponibili");
    });
  }

  function renderDashboardSelectors(layer, data) {
    dom.dashboardSelectors.replaceChildren();
    const efsa = isEfsaDashboard(layer, data);
    const sel = selectorDef(layer, "parameter") || selectorDef(layer, "pollutant");
    let options = selectorOptionList(sel).map(function (o) {
      return { value: o.value, label: plainDashboardLabel(o.label) };
    });
    if (!options.length) {
      options = (Array.isArray(data.parameters) ? data.parameters : []).map(function (p) {
        return { value: dashboardParamId(p), label: plainDashboardLabel(String(p.label || p.label_it || p.code || p.id || "")) };
      }).filter(function (o) { return o.value !== ""; });
    }
    if (efsa) {
      const current = state.explore === "food" ? "food" : "parameter";
      const exploreField = el("div", { class: "selector-field dashboard-explore-field" });
      exploreField.append(el("span", { class: "selector-label", text: "Esplora per" }));
      const row = el("div", { class: "selector-chip-row dashboard-explore-row", role: "group", "aria-label": "Esplora per" });
      const parameterModeLabel = plainDashboardLabel((layer.dashboard && layer.dashboard.parameter_label) || "Parametro");
      const modes = [
        { value: "parameter", label: parameterModeLabel, id: "dashboard-explore-param" },
        { value: "food", label: "Alimento", id: "dashboard-explore-food" },
      ];
      for (const modeOpt of modes) {
        const active = current === modeOpt.value;
        const btn = el("button", {
          type: "button",
          id: modeOpt.id,
          class: "selector-chip" + (active ? " is-active" : ""),
          "aria-pressed": active ? "true" : "false",
          dataset: { explore: modeOpt.value },
        });
        btn.append(el("span", { text: modeOpt.label }));
        btn.addEventListener("click", (function (value) {
          return function () {
            state.explore = value;
            if (value === "food") {
              const index = buildEfsaFoodIndex(data);
              if (!state.food || !index.foods.some(function (item) { return String(item.code) === String(state.food); })) {
                state.food = index.foods.length ? index.foods[0].code : null;
              }
            }
            saveLayerState(state.layer);
            syncHash();
            renderDashboardSelectors(layer, data);
            renderDashboardContent(layer, data);
          };
        })(modeOpt.value));
        row.append(btn);
      }
      exploreField.append(row);
      dom.dashboardSelectors.append(exploreField);
      if (current === "food") {
        const index = buildEfsaFoodIndex(data);
        const foodOptions = index.foods.map(function (food) {
          const base = efsaFoodDisplayName(food);
          const alt = efsaFoodAltLabel(food);
          return { value: String(food.code), label: alt ? base + " · " + alt : base };
        }).filter(function (o) { return o.value !== ""; });
        if (foodOptions.length) {
          if (!state.food || !foodOptions.some(function (o) { return o.value === String(state.food); })) {
            state.food = foodOptions[0].value;
          }
          const foodField = makeSelectField("Alimento", "dashboard-food", foodOptions, state.food, function (value) {
            state.food = value;
            saveLayerState(state.layer);
            syncHash();
            updateDashboardForSelection();
          });
          dom.dashboardSelectors.append(foodField);
        }
        return;
      }
      if (!options.length) return;
      const labelText = plainDashboardLabel((layer.dashboard && layer.dashboard.select_label) || (layer.dashboard && layer.dashboard.parameter_label) || "Scegli il parametro");
      const field = makeSelectField(labelText, "dashboard-param", options, state.param, function (value) {
        state.explore = "parameter";
        state.param = value;
        saveLayerState(state.layer);
        syncHash();
        updateDashboardForSelection();
      });
      dom.dashboardSelectors.append(field);
      return;
    }
    if (!options.length) return;
    const labelText = plainDashboardLabel((layer.dashboard && layer.dashboard.select_label) || (layer.dashboard && layer.dashboard.parameter_label) || "Scegli il parametro");
    const field = makeSelectField(labelText, "dashboard-param", options, state.param, function (value) {
      state.param = value;
      saveLayerState(state.layer);
      syncHash();
      updateDashboardForSelection();
    });
    dom.dashboardSelectors.append(field);
  }

  function updateDashboardForSelection() {
    const layer = getDisplayLayer(state.layer);
    if (!layer || !isDashboardLayer(layer) || dashboardLayerId !== state.layer || !dashboardData) {
      if (isDashboardLayer(layer) && dashboardLayerId === state.layer) {
        // Data still loading; the loading panel remains visible.
      }
      return;
    }
    if (isEfsaDashboard(layer, dashboardData) && state.explore === "food") {
      const index = buildEfsaFoodIndex(dashboardData);
      if (!index.foods.length) {
        state.explore = "parameter";
        saveLayerState(state.layer);
      } else {
        const food = index.foods.find(function (item) { return String(item.code) === String(state.food); }) || index.foods[0];
        if (String(state.food || "") !== String(food.code)) {
          state.food = food.code;
          saveLayerState(state.layer);
        }
        const foodSelect = document.getElementById("dashboard-food");
        if (foodSelect && foodSelect.value !== String(state.food)) foodSelect.value = String(state.food);
        renderDashboardContent(layer, dashboardData);
        syncHash();
        return;
      }
    }
    let param = dashboardFindParameter(dashboardData, state.param);
    if (!param) {
      const defId = selectorDefault(layer, "parameter") || selectorDefault(layer, "pollutant");
      param = dashboardFindParameter(dashboardData, defId) || (dashboardData.parameters[0] || null);
      if (param) {
        state.param = dashboardParamId(param);
        saveLayerState(state.layer);
      }
    }
    if (!param) {
      dom.dashboardContent.replaceChildren(el("div", { class: "dash-empty", text: "Nessun parametro disponibile nei dati aggregati." }));
      return;
    }
    const select = document.getElementById("dashboard-param");
    if (select && select.value !== String(state.param)) select.value = String(state.param);
    renderDashboardContent(layer, dashboardData);
    syncHash();
  }

  function dashboardMetricCards(layer, data, param) {
    const cards = [];
    const defs = layer && layer.dashboard && Array.isArray(layer.dashboard.metrics) ? layer.dashboard.metrics : [];
    const usedIds = new Set();
    for (const def of defs) {
      if (!def) continue;
      const id = def.id !== undefined && def.id !== null ? String(def.id) : "";
      const value = dashboardMetricValue(id, param, data);
      if (value === null || value === undefined || !Number.isFinite(Number(value))) continue;
      cards.push({ value: fmtNum(Number(value), 0) || String(value), label: plainDashboardLabel(def.label || prettyKey(id)) });
      usedIds.add(id.toLowerCase());
    }
    const addStatusOrOutcome = function (key, count, label, prefix) {
      if (usedIds.has(String(key).toLowerCase())) return;
      const n = Number(count);
      if (!Number.isFinite(n)) return;
      cards.push({ value: fmtNum(n, 0) || String(n), label: label, sub: prefix });
      usedIds.add(String(key).toLowerCase());
    };
    if (isPugliaDashboard(layer, data)) {
      const statusCounts = param.status_counts && typeof param.status_counts === "object" ? param.status_counts : {};
      for (const key of Object.keys(statusCounts)) {
        addStatusOrOutcome(key, statusCounts[key], dashboardStatusLabel(data, key), "Analisi · stato della fonte");
      }
      const paramOutcomes = param.outcome_counts && typeof param.outcome_counts === "object" ? param.outcome_counts : null;
      const totalsOutcomes = data && data.totals && data.totals.outcome_counts && typeof data.totals.outcome_counts === "object" ? data.totals.outcome_counts : null;
      const outcomeCounts = paramOutcomes || totalsOutcomes || {};
      const outcomeSub = paramOutcomes ? "Analisi · esito dichiarato dalla fonte" : "Analisi · esito dichiarato dalla fonte (totale del livello)";
      for (const key of Object.keys(outcomeCounts)) {
        addStatusOrOutcome("outcome-" + key, outcomeCounts[key], dashboardOutcomeLabel(key), outcomeSub);
      }
    }
    if (!cards.length) {
      const records = param.records !== undefined && param.records !== null ? Number(param.records) : sumObjectValues(param.status_counts);
      if (records !== null && Number.isFinite(records)) cards.push({ value: fmtNum(records, 0), label: "Risultati riportati" });
    }
    return cards;
  }

  function efsaFoodPlural(layer) {
    const label = normText((layer && layer.dashboard && layer.dashboard.parameter_label) || "");
    if (label.indexOf("contaminant") !== -1 || label.indexOf("contaminante") !== -1) return "contaminanti";
    if (label.indexOf("pesticid") !== -1) return "pesticidi";
    return "parametri";
  }

  function renderEfsaFoodDashboardContent(layer, data, food, index) {
    const plural = efsaFoodPlural(layer);
    const displayName = efsaFoodDisplayName(food);
    const altLabel = efsaFoodAltLabel(food);
    dom.dashboardTitle.textContent = sanitizePrimaryCopy(displayName || data.title || layer.label || "Dati del livello") || "Dati del livello";
    const head = el("section", { class: "dash-param-head" });
    head.append(el("p", { class: "dash-param-name", text: displayName || "Alimento" }));
    if (altLabel) head.append(el("p", { class: "dash-param-alt", text: altLabel + " · etichetta del vocabolario della fonte" }));
    head.append(el("p", { class: "dash-param-meta", text: "Categoria di alimento · conteggi di record tra i " + plural + " inclusi (non esaustivo)" }));
    head.append(el("p", { class: "dash-param-note", text: "Solo conteggi di record: non concentrazioni, prevalenza, esposizione o rischio né conformità." }));
    head.append(el("p", { class: "dash-param-note", text: "Blocco interno: diritti d'uso del vocabolario FoodEx2 non chiariti; etichette non verificate sulla release 2024; vista solo interna, non pubblicabile." }));
    dom.dashboardContent.append(head);

    const statusCounts = food.status_counts && typeof food.status_counts === "object" ? food.status_counts : {};
    const statusOrder = ["VAL", "LOQ", "CCB", "LOD", "BIN"];
    const statusKeys = Object.keys(statusCounts).sort(function (a, b) {
      const ai = statusOrder.indexOf(a);
      const bi = statusOrder.indexOf(b);
      if (ai !== -1 || bi !== -1) return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi);
      return a.localeCompare(b);
    });
    const cards = [{ value: fmtNum(food.records, 0) || "0", label: "Record riportati (conteggio)", sub: "Conteggi di record" }];
    for (const key of statusKeys) {
      const n = Number(statusCounts[key]);
      if (!Number.isFinite(n)) continue;
      cards.push({ value: fmtNum(n, 0) || String(n), label: plainDashboardLabel(dashboardStatusLabel(data, key)) + " (conteggio)", sub: "Conteggi di record · non concentrazioni" });
    }
    const grid = el("div", { class: "dash-metrics" });
    for (const card of cards) {
      const item = el("div", { class: "dash-metric" });
      item.append(el("p", { class: "dash-metric-value", text: card.value }), el("p", { class: "dash-metric-label", text: card.label }));
      if (card.sub) item.append(el("p", { class: "dash-metric-sub", text: card.sub }));
      grid.append(item);
    }
    dom.dashboardContent.append(grid);

    const chartsSection = el("section", { class: "dash-section" });
    if (statusKeys.length) {
      const items = statusKeys.map(function (key, i) {
        return {
          label: dashboardStatusLabel(data, key),
          value: Number(statusCounts[key]),
          color: DASH_STATUS_COLORS[i % DASH_STATUS_COLORS.length],
        };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: "Stato del risultato · conteggi di record" }));
      const totalRecords = items.reduce(function (acc, it) { return acc + (Number.isFinite(it.value) ? it.value : 0); }, 0);
      const summary = items.map(function (it) { return String(it.label) + ": " + (fmtNum(it.value, 0) || "—"); }).join("; ") + ". Totale record: " + fmtNum(totalRecords, 0) + ".";
      const fig = buildHorizontalBarFigure(items, {
        title: "Record per stato del risultato · " + displayName,
        ariaLabel: "Grafico a barre dei record per stato del risultato per l'alimento " + displayName,
        caption: "Conteggi di record come riportati dalla fonte; nessuna concentrazione, prevalenza o conformità. " + summary,
        labelChars: 36,
      });
      appendChartDetails(fig, ["Codice stato", "Etichetta", "Record"], statusKeys.map(function (key) {
        return [key, dashboardStatusLabel(data, key), Number(statusCounts[key])];
      }), "Conteggi per stato del risultato");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
    }
    const topParams = food.parameters.slice().sort(function (a, b) {
      if (b.records !== a.records) return b.records - a.records;
      return String(a.id).localeCompare(String(b.id));
    }).slice(0, 12);
    if (topParams.length) {
      const items = topParams.map(function (param, i) {
        const label = plainDashboardLabel(String(param.label_it || param.label || param.id || "Parametro"));
        return {
          label: label || "Parametro",
          value: Number(param.records || 0),
          color: DASH_STATUS_COLORS[i % DASH_STATUS_COLORS.length],
        };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: "Principali " + plural + " per record in questo alimento (fino a 12)" }));
      const top = topParams[0];
      const topLabel = plainDashboardLabel(String(top.label_it || top.label || top.id || "Parametro"));
      const topScopeNote = plural === "contaminanti"
        ? "tra i 60 contaminanti inclusi nella vista; non esaustivo"
        : (plural === "pesticidi" ? "tra i 60 pesticidi inclusi nella vista; non esaustivo" : "tra i 60 parametri inclusi nella vista; non esaustivo");
      const summary = "Primo " + (plural === "pesticidi" ? "pesticida" : "contaminante") + " per record: " + topLabel + " con " + fmtNum(Number(top.records || 0), 0) + " record. Vista non esaustiva: " + topScopeNote + ".";
      const fig = buildHorizontalBarFigure(items, {
        title: "Principali " + plural + " per record · " + displayName,
        ariaLabel: "Grafico a barre dei principali " + plural + " per record nell'alimento " + displayName,
        caption: "Conteggi di record per parametro; " + topScopeNote + ". " + summary,
        labelChars: 36,
      });
      appendChartDetails(fig, ["Codice parametro", "Etichetta (vocabolario fonte)", "Traduzione italiana (interfaccia)", "Record"], topParams.map(function (param) {
        return [param.id || "", param.label || "", param.label_it || "—", Number(param.records || 0)];
      }), "Principali " + plural + " per record in questo alimento");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
    }
    if (chartsSection.childNodes.length) dom.dashboardContent.append(chartsSection);

    const notes = [];
    if (layer.dashboard && Array.isArray(layer.dashboard.notes)) {
      for (const n of textItems(layer.dashboard.notes)) limitedNotePush(notes, n);
    }
    limitedNotePush(notes, EFSA_PERIOD_NOTE);
    limitedNotePush(notes, EFSA_NO_SCALE_NOTE);
    limitedNotePush(notes, EFSA_VOCAB_NOTE);
    limitedNotePush(notes, EFSA_FOOD_INDEX_NOTE);
    limitedNotePush(notes, "Blocco interno: diritti d'uso del vocabolario FoodEx2 non chiariti; etichette da vocabolario interno non verificate sulla release 2024; vista solo interna, non pubblicabile.");
    limitedNotePush(notes, "Vista per alimento costruita solo dalle categorie alimentari già incluse nei parametri della vista: " + String(index.parametersIncluded) + " parametri inclusi; nessuna categoria aggiunta e nessuna geografia.");
    const details = el("details", { class: "layer-notes-details dash-notes-details" });
    details.append(el("summary", { text: "Note e limiti" }));
    const dbody = el("div", { class: "layer-notes-body" });
    const allLines = [];
    if (layer.caveat) limitedNotePush(allLines, sanitizePrimaryCopy(layer.caveat));
    for (const line of notes) limitedNotePush(allLines, line);
    if (altLabel) limitedNotePush(allLines, "Etichetta del vocabolario per l'alimento: " + altLabel + ".");
    if (food.code) limitedNotePush(allLines, "Codice alimento nella fonte: " + String(food.code) + ".");
    for (const line of summaryLinesFor(layer, { data: data })) limitedNotePush(allLines, plainItalian(line));
    for (const line of textItems(layer.limitations)) limitedNotePush(allLines, plainItalian(line));
    for (const line of allLines) dbody.append(el("p", { text: plainItalian(line) }));
    details.append(dbody);
    dom.dashboardContent.append(details);
  }

  function renderDashboardContent(layer, data) {
    if (!dom.dashboardContent) return;
    dom.dashboardContent.replaceChildren();
    const efsa = isEfsaDashboard(layer, data);
    const param = dashboardFindParameter(data, state.param) || (data.parameters && data.parameters[0]) || null;
    const cat = layer.category ? categoryById(layer.category) : null;
    dom.dashboardEyebrow.textContent = cat ? cat.label : categoryLabelFallback(layer.category || "");
    dom.dashboardTitle.textContent = sanitizePrimaryCopy(data.title || layer.label || "Dati del livello") || "Dati del livello";
    dom.dashboardMeta.textContent = sanitizePrimaryCopy(dedupeMetaTokens([data.period || layerPeriod(layer), layer.source_short || layer.source || ""]).join(" · "));
    dom.dashboardBadge.textContent = INTERNAL_BADGE;
    dom.dashboardCaveat.textContent = dashboardPlainCaveat(layer, data);
    if (efsa && state.explore === "food") {
      const foodIndex = buildEfsaFoodIndex(data);
      const food = foodIndex.foods.find(function (item) { return String(item.code) === String(state.food); }) || foodIndex.foods[0] || null;
      if (food) {
        if (String(state.food || "") !== String(food.code)) {
          state.food = food.code;
          saveLayerState(state.layer);
        }
        renderEfsaFoodDashboardContent(layer, data, food, foodIndex);
        return;
      }
      state.explore = "parameter";
      saveLayerState(state.layer);
    }
    if (!param) {
      dom.dashboardContent.append(el("div", { class: "dash-empty", text: "Nessun parametro disponibile in questi dati aggregati." }));
      return;
    }
    const puglia = isPugliaDashboard(layer, data);
    const stateParamId = dashboardParamId(param);
    if (stateParamId !== String(state.param)) {
      state.param = stateParamId;
      saveLayerState(state.layer);
    }
    const dashboardSelectEl = document.getElementById("dashboard-param");
    if (dashboardSelectEl && dashboardSelectEl.value !== String(state.param)) dashboardSelectEl.value = String(state.param);
    const unitText = dashboardUnitsText(param, data);
    const displayName = plainDashboardLabel(param.label || param.label_it || param.code || param.id || "Parametro") || "Parametro";

    const head = el("section", { class: "dash-param-head" });
    head.append(el("p", { class: "dash-param-name", text: String(displayName) }));
    if (param.label_it && String(param.label_it) !== String(param.label)) {
      const altLabel = plainDashboardLabel(String(param.label_it));
      if (altLabel) head.append(el("p", { class: "dash-param-alt", text: altLabel + " · traduzione italiana di interfaccia, non identità approvata" }));
    }
    const metaBits = [];
    if (unitText) metaBits.push("Unità dichiarate dalla fonte: " + unitText);
    if (param.records !== undefined && param.records !== null) metaBits.push("Record riportati: " + fmtNum(Number(param.records), 0));
    if (metaBits.length) head.append(el("p", { class: "dash-param-meta", text: metaBits.join(" · ") }));
    if (puglia) head.append(el("p", { class: "dash-param-note", text: "Conteggi di analisi, non tasso di conformità." }));
    else if (efsa) head.append(el("p", { class: "dash-param-note", text: "Solo conteggi di record; nessuna scala di concentrazione." }));
    dom.dashboardContent.append(head);

    const cards = dashboardMetricCards(layer, data, param);
    if (cards.length) {
      const grid = el("div", { class: "dash-metrics" });
      for (const card of cards) {
        const item = el("div", { class: "dash-metric" });
        item.append(el("p", { class: "dash-metric-value", text: card.value }), el("p", { class: "dash-metric-label", text: card.label }));
        if (card.sub) item.append(el("p", { class: "dash-metric-sub", text: card.sub }));
        grid.append(item);
      }
      dom.dashboardContent.append(grid);
    }

    const chartsSection = el("section", { class: "dash-section" });
    let chartCount = 0;

    const statusCounts = param.status_counts && typeof param.status_counts === "object" ? param.status_counts : {};
    const statusKeys = Object.keys(statusCounts);
    if (statusKeys.length) {
      const items = statusKeys.map(function (key, i) {
        return {
          label: dashboardStatusLabel(data, key),
          value: Number(statusCounts[key]),
          color: DASH_STATUS_COLORS[i % DASH_STATUS_COLORS.length],
        };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: plainDashboardLabel((layer.dashboard && layer.dashboard.status_label) || "Stato del risultato") }));
      const totalRecords = items.reduce(function (acc, it) { return acc + (Number.isFinite(it.value) ? it.value : 0); }, 0);
      const summary = items.map(function (it) { return String(it.label) + ": " + (fmtNum(it.value, 0) || "—"); }).join("; ") + ". Totale record: " + fmtNum(totalRecords, 0) + ".";
      const caption = "Conteggi di record come riportati dalla fonte; nessuna scala continua di concentrazione. " + summary;
      const fig = buildHorizontalBarFigure(items, {
        title: "Record per stato del risultato",
        ariaLabel: "Grafico a barre dei record per stato del risultato per " + String(displayName),
        caption: caption,
        labelChars: 36,
      });
      appendChartDetails(fig, ["Codice stato", "Etichetta", "Record"], statusKeys.map(function (key) {
        return [key, dashboardStatusLabel(data, key), Number(statusCounts[key])];
      }), "Conteggi per stato del risultato");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
      chartCount++;
    }

    const paramOutcomeCounts = param.outcome_counts && typeof param.outcome_counts === "object" ? param.outcome_counts : null;
    const fallbackOutcomeCounts = puglia && !paramOutcomeCounts && data.totals && data.totals.outcome_counts && typeof data.totals.outcome_counts === "object" ? data.totals.outcome_counts : null;
    const outcomeCounts = paramOutcomeCounts || fallbackOutcomeCounts || {};
    const outcomeKeys = Object.keys(outcomeCounts);
    if (puglia && outcomeKeys.length) {
      const items = outcomeKeys.map(function (key, i) {
        return {
          label: dashboardOutcomeLabel(key),
          value: Number(outcomeCounts[key]),
          color: key === "Non conforme" ? ACCENT_CSS : (key === "Conforme" ? "#1c5c49" : "#8a9691"),
        };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: "Esito dichiarato dalla fonte" + (fallbackOutcomeCounts ? " (totale del livello)" : "") }));
      const summary = items.map(function (it) { return String(it.label) + ": " + (fmtNum(it.value, 0) || "—"); }).join("; ") + ". Numero di analisi, non tasso di conformità.";
      const fig = buildHorizontalBarFigure(items, {
        title: "Analisi per esito dichiarato dalla fonte",
        ariaLabel: "Grafico a barre delle analisi per esito dichiarato dalla fonte per " + String(displayName),
        caption: "Conteggi di analisi per esito dichiarato dalla fonte; non è un tasso di conformità né una prevalenza. " + summary,
        labelChars: 34,
      });
      appendChartDetails(fig, ["Esito (codice fonte)", "Etichetta", "Analisi"], outcomeKeys.map(function (key) {
        return [key, dashboardOutcomeLabel(key), Number(outcomeCounts[key])];
      }), "Conteggi per esito dichiarato dalla fonte");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
      chartCount++;
    }

    const paramMonthly = Array.isArray(param.monthly) && param.monthly.length ? param.monthly : null;
    const totalsMonthly = !paramMonthly && data.totals && Array.isArray(data.totals.monthly) ? data.totals.monthly : null;
    const monthly = paramMonthly || totalsMonthly;
    if (monthly && monthly.length) {
      const items = [];
      for (let i = 0; i < 12; i++) {
        items.push({ label: formatItMonthShort(i), value: Number(monthly[i] || 0) });
      }
      const monthlyScope = totalsMonthly ? " (totale del livello)" : "";
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: plainDashboardLabel((layer.dashboard && layer.dashboard.month_label) || "Mese del campionamento") + monthlyScope }));
      const sumMonthly = items.reduce(function (acc, it) { return acc + it.value; }, 0);
      const peak = items.reduce(function (best, it) { return it.value > best.value ? it : best; }, items[0]);
      const summary = "Record per mese (gennaio–dicembre): " + items.map(function (it) { return it.label + " " + (fmtNum(it.value, 0) || "0"); }).join(", ") + ". Totale: " + fmtNum(sumMonthly, 0) + "; mese con più record: " + peak.label + " (" + fmtNum(peak.value, 0) + ").";
      const fig = buildVerticalBarFigure(items, {
        title: "Record per mese" + monthlyScope,
        ariaLabel: "Grafico a barre dei record per mese dell'anno per " + String(displayName),
        caption: "Conteggi mensili come riportati dalla fonte. " + summary,
      });
      appendChartDetails(fig, ["Mese", "Record"], items.map(function (it) { return [it.label, it.value]; }), "Conteggi mensili");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
      chartCount++;
    }

    const foods = Array.isArray(param.food_categories) ? param.food_categories : [];
    if (foods.length) {
      const items = foods.map(function (food, i) {
        const base = String(food.label || food.code || "");
        const withIt = food.label_it ? base + " (" + String(food.label_it) + ")" : base;
        return {
          label: withIt,
          value: Number(food.records || 0),
          color: DASH_STATUS_COLORS[i % DASH_STATUS_COLORS.length],
        };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: plainDashboardLabel((layer.dashboard && layer.dashboard.category_label) || "Alimento") + " · principali categorie per record" }));
      const top = foods[0];
      const summary = "Prima categoria per record: " + String(top.label || top.code || "—") + (top.label_it ? " (" + String(top.label_it) + ")" : "") + " con " + fmtNum(Number(top.records || 0), 0) + " record. Etichette dal vocabolario della fonte; eventuali traduzioni italiane sono solo di interfaccia.";
      const fig = buildHorizontalBarFigure(items, {
        title: "Record per categoria di alimento",
        ariaLabel: "Grafico a barre delle principali categorie di alimento per numero di record per " + String(displayName),
        caption: "Conteggi di record per categoria di alimento; etichette dal vocabolario della fonte, traduzione italiana solo di interfaccia. " + summary,
        labelChars: 36,
      });
      appendChartDetails(fig, ["Codice alimento", "Etichetta (vocabolario fonte)", "Traduzione italiana (interfaccia)", "Record"], foods.map(function (food) {
        return [food.code || "", food.label || "", food.label_it || "—", Number(food.records || 0)];
      }), "Categorie di alimento (top per record)");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
      chartCount++;
    }

    const comuni = Array.isArray(param.comuni) ? param.comuni : [];
    if (comuni.length) {
      const items = comuni.map(function (c, i) {
        return { label: String(c.name || "—"), value: Number(c.records || 0), color: DASH_STATUS_COLORS[i % DASH_STATUS_COLORS.length] };
      });
      const wrap = el("div", { class: "dash-chart" });
      wrap.append(el("p", { class: "dash-chart-title", text: "Comuni con più analisi · numero di analisi, non tasso di conformità" }));
      const top = comuni[0];
      const summary = "Comune con più record di analisi: " + String(top.name || "—") + " (" + fmtNum(Number(top.records || 0), 0) + "). I conteggi sono numero di analisi, non tassi di conformità; nessuna coordinata geografica è disponibile.";
      const fig = buildHorizontalBarFigure(items, {
        title: "Comuni per numero di analisi",
        ariaLabel: "Grafico a barre dei comuni per numero di analisi per " + String(displayName),
        caption: "Conteggi di analisi per comune; non è un tasso di conformità. " + summary,
        labelChars: 26,
      });
      appendChartDetails(fig, ["Comune", "Analisi", "Esiti dichiarati (conteggi)"], comuni.map(function (c) {
        const outBits = [];
        if (c.outcome_counts && typeof c.outcome_counts === "object") {
          for (const k of Object.keys(c.outcome_counts)) outBits.push(k + ": " + (fmtNum(Number(c.outcome_counts[k]), 0) || "—"));
        }
        return [c.name || "", Number(c.records || 0), outBits.length ? outBits.join("; ") : "—"];
      }), "Comuni con più analisi (top per record)");
      wrap.append(fig);
      wrap.append(el("p", { class: "dash-chart-summary", text: summary }));
      chartsSection.append(wrap);
      chartCount++;
    }

    if (chartCount > 0) dom.dashboardContent.append(chartsSection);

    const notes = [];
    if (layer.dashboard && Array.isArray(layer.dashboard.notes)) {
      for (const n of textItems(layer.dashboard.notes)) limitedNotePush(notes, n);
    }
    if (puglia) {
      limitedNotePush(notes, PUGLIA_NOTE);
      limitedNotePush(notes, "Nomi dei parametri e dei comuni come riportati dalla fonte; nessuna normalizzazione o stima.");
    }
    if (efsa) {
      limitedNotePush(notes, EFSA_PERIOD_NOTE);
      limitedNotePush(notes, EFSA_NO_SCALE_NOTE);
      limitedNotePush(notes, EFSA_VOCAB_NOTE);
      limitedNotePush(notes, EFSA_FOOD_INDEX_NOTE);
      limitedNotePush(notes, "Blocco interno: diritti d'uso del vocabolario FoodEx2 non chiariti; etichette da vocabolario interno non verificate sulla release 2024; vista solo interna, non pubblicabile.");
      if (param.label_it) limitedNotePush(notes, "La traduzione italiana del parametro è testo di interfaccia (label_it), non un'identità chimica approvata.");
    }
    const details = el("details", { class: "layer-notes-details dash-notes-details" });
    details.append(el("summary", { text: "Note e limiti" }));
    const dbody = el("div", { class: "layer-notes-body" });
    const allLines = [];
    if (layer.caveat) limitedNotePush(allLines, String(layer.caveat));
    for (const line of notes) limitedNotePush(allLines, line);
    if (param.source_label && String(param.source_label) !== String(displayName)) limitedNotePush(allLines, "Etichetta della fonte per il parametro: " + String(param.source_label) + ".");
    if (param.code || param.id) limitedNotePush(allLines, "Codice parametro nella fonte: " + String(param.code || param.id) + ".");
    if (param.units && Array.isArray(param.units)) {
      const bits = param.units.map(function (u) { return (u.label || u.code || "") + (u.count !== undefined ? " (" + fmtNum(Number(u.count), 0) + " record)" : ""); }).filter(Boolean);
      if (bits.length) limitedNotePush(allLines, "Unità dichiarate dalla fonte: " + bits.join("; ") + ".");
    }
    if (data.unit_note) limitedNotePush(allLines, String(data.unit_note));
    for (const line of summaryLinesFor(layer, { data: data })) limitedNotePush(allLines, line);
    for (const line of textItems(layer.limitations)) limitedNotePush(allLines, line);
    for (const line of allLines) dbody.append(el("p", { text: line }));
    details.append(dbody);
    dom.dashboardContent.append(details);
  }

  /* ------------------------------------------------------------------ */
  /* Info modal (dynamic from meta, no truncated warnings)               */
  /* ------------------------------------------------------------------ */

  function renderInfoCounts() {
    const cards = [];
    const addCard = function (value, label, sub) { cards.push({ value: value, label: label, sub: sub }); };
    const counts = meta.counts && typeof meta.counts === "object" ? meta.counts : {};
    const g = getGeometryCounts();
    const muniCount = g.muniCount;
    const loadedStations = stationsGeo && Array.isArray(stationsGeo.features) ? stationsGeo.features.length : null;
    const stationCount = loadedStations !== null ? loadedStations : Number(counts.stations || counts.stations_with_any_aq || counts.station_count || 0);
    addCard(fmtNum(muniCount, 0), "Comuni in mappa", fmtNum(g.validCount, 0) + " geometrie valide · " + fmtNum(g.invalidCount, 0) + " geometrie non valide omesse su " + fmtNum(g.totalMuni, 0));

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
    const termCount = termEntries.length || Number(counts.total_terms || counts.terms || counts.term_count || 0);
    addCard(fmtNum(termCount, 0), "Termini nell'indice", termsSub);

    let geoCount = 0;
    let dashCount = 0;
    let termsCount = 0;
    let unavailableCount = 0;
    for (const id of Object.keys(meta.layers || {})) {
      const l = meta.layers[id];
      if (!l) continue;
      if (l.kind === "terms_index") termsCount++;
      else if (l.kind === "non_geo_dashboard") dashCount++;
      else if (isUnavailableLayer(l)) unavailableCount++;
      else if (isGeographicLayer(l)) geoCount++;
      else unavailableCount++;
    }
    addCard(fmtNum(Object.keys(meta.layers || {}).length, 0), "Livelli", fmtNum(geoCount, 0) + " con mappa · " + fmtNum(dashCount, 0) + " schede senza mappa · " + fmtNum(termsCount, 0) + " indici termini" + (unavailableCount ? " · " + fmtNum(unavailableCount, 0) + " non disponibili" : ""));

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
    if (!container) return;
    container.replaceChildren();
    const items = [];
    const raw = Array.isArray(meta.sources) ? meta.sources : [];
    for (const item of raw) {
      const text = formatSourceItem(item);
      if (text && items.indexOf(text) === -1) items.push(text);
    }
    for (const id of Object.keys(meta.layers || {})) {
      const l = meta.layers[id];
      if (!l || isUnavailableLayer(l)) continue;
      const src = l.source_short || l.source;
      if (!src) continue;
      const line = plainItalian(String(l.label || id)) + " — " + plainItalian(String(src)) + (layerPeriod(l) ? " · " + plainItalian(layerPeriod(l)) : "");
      if (items.indexOf(line) === -1) items.push(line);
    }
    if (!items.length) return;
    const block = el("div", { class: "dyn-block" });
    block.append(el("h4", { text: "Elenco fonti del rilascio" }));
    const ul = el("ul", { class: "clean-list" });
    for (const item of items) ul.append(el("li", { text: plainItalian(item) }));
    block.append(ul);
    container.append(block);
  }

  function renderInfoBasemapDynamic() {
    const container = dom.infoBasemapDynamic;
    if (!container) return;
    container.replaceChildren();
    const metaBasemap = meta.basemap && typeof meta.basemap === "object" ? meta.basemap : null;
    const carto = window.TerraCartography;
    const pmtilesActive = basemapMode === "pmtiles" && !pmtilesFailed;
    const block = el("div", { class: "dyn-block" });
    block.append(el("h4", { text: "Mappa di base e attribuzione" }));
    const dl = el("dl", { class: "meta-dl" });
    const activeAttr = pmtilesActive && carto && carto.ATTRIBUTION_PMTILES ? carto.ATTRIBUTION_PMTILES : BASEMAP_ATTRIBUTION;
    addDlRow(dl, "Attribuzione", activeAttr);
    addDlRow(dl, "Mappa di base attiva", pmtilesActive ? "PMTiles locale derivato da OpenStreetMap (Protomaps) + etichette Natural Earth" : "Natural Earth (pubblico dominio), fallback locale");
    if (pmtilesFailed) addDlRow(dl, "Nota", "L'archivio PMTiles locale non è disponibile: è attiva la mappa di base Natural Earth.");
    addDlRow(dl, "Dati locali", "Mappa di base e livelli sono caricati dallo stesso servizio locale; nessuna richiesta esterna a runtime.");
    const bounds = (metaBasemap && metaBasemap.bounds) || (basemapSources && basemapSources.bounds);
    if (bounds) addDlRow(dl, "Ambito", formatMetaValue(bounds));
    if (basemapSources && basemapSources.pmtiles) addDlRow(dl, "Archivio locale", "italy.pmtiles · Protomaps (© OpenStreetMap contributors)");
    if (metaBasemap && metaBasemap.attribution) addDlRow(dl, "Nota attribuzione", String(metaBasemap.attribution));
    const sourcesList = (basemapSources && Array.isArray(basemapSources.sources)) ? basemapSources.sources : (metaBasemap && Array.isArray(metaBasemap.sources) ? metaBasemap.sources : null);
    if (sourcesList && sourcesList.length) {
      const names = sourcesList.map(function (s) {
        if (typeof s === "string") return s;
        if (s && typeof s === "object") return String(s.filename || s.name || s.id || "");
        return "";
      }).filter(Boolean);
      if (names.length) addDlRow(dl, "File della mappa di base", names.join(", "));
    }
    block.append(dl);
    block.append(el("p", { class: "acc-note", text: "Le etichette geografiche sono disegnate come testo sopra la mappa a partire da /data/basemap/labels.json; nessun servizio cartografico esterno viene interrogato." }));
    container.append(block);

    if (!basemapSources) {
      loadCachedJson(DATA_PATHS.basemapSources).then(function (data) {
        if (data && typeof data === "object") {
          basemapSources = data;
          if (activeModal === "info") renderInfoBasemapDynamic();
        }
      }).catch(function () { /* optional */ });
    }
  }

  function renderInfoLimitationsDynamic() {
    const container = dom.infoLimitationsDynamic;
    if (!container) return;
    container.replaceChildren();
    const items = uniqueList(textItems(meta.limitations));
    if (items.length) {
      const block = el("div", { class: "dyn-block" });
      block.append(el("h4", { text: "Limitazioni dichiarate nel rilascio" }));
      const ul = el("ul", { class: "clean-list" });
      for (const item of items) ul.append(el("li", { text: plainItalian(item) }));
      block.append(ul);
      container.append(block);
    }
    const layerBlocks = [];
    for (const layerId of Object.keys(meta.layers || {})) {
      const layer = meta.layers[layerId];
      if (!layer) continue;
      const lines = [];
      if (layer.caveat) lines.push(sanitizePrimaryCopy(layer.caveat));
      for (const line of textItems(layer.limitations)) {
        if (lines.indexOf(line) === -1) lines.push(line);
      }
      const reqs = getMissingRequirements(layer, layerId);
      for (const line of reqs) {
        if (lines.indexOf("Requisito mancante: " + line) === -1) lines.push("Requisito mancante: " + line);
      }
      const runtime = layerRuntime.get(layerId);
      for (const line of summaryLinesFor(layer, runtime)) {
        if (lines.indexOf(line) === -1) lines.push(line);
      }
      if (lines.length) layerBlocks.push({ title: plainItalian(layer.label || layerId), lines: lines });
    }
    if (layerBlocks.length) {
      const block = el("div", { class: "dyn-block" });
      block.append(el("h4", { text: "Note e limiti per livello" }));
      for (const b of layerBlocks) {
        const details = el("details", { class: "layer-notes-details" });
        details.append(el("summary", { text: b.title }));
        const body = el("div", { class: "layer-notes-body" });
        const ul = el("ul");
        for (const line of b.lines) ul.append(el("li", { text: plainItalian(line) }));
        body.append(ul);
        details.append(body);
        block.append(details);
      }
      container.append(block);
    }
  }

  function renderInfoVocabDynamic() {
    const container = dom.infoVocabDynamic;
    if (!container) return;
    container.replaceChildren();
    const lines = [];
    limitedNotePush(lines, EFSA_VOCAB_NOTE);
    limitedNotePush(lines, EFSA_PERIOD_NOTE);
    limitedNotePush(lines, EFSA_NO_SCALE_NOTE);
    limitedNotePush(lines, EFSA_FOOD_INDEX_NOTE);
    limitedNotePush(lines, PUGLIA_NOTE);
    limitedNotePush(lines, MOSAICO_CRS_NOTE);
    limitedNotePush(lines, capitalise(MOSAICO_CAVEAT));
    limitedNotePush(lines, WATER_CRS_NOTE);
    limitedNotePush(lines, WATER_NO_AGG_NOTE);
    limitedNotePush(lines, "Le classi mostrate in mappa e legenda sono classi di visualizzazione (quantili, intervalli fissi o categorie della fonte), non soglie normative o sanitarie; per i parametri numerici restano fisse al variare di data o ora.");
    limitedNotePush(lines, EEA_CROSSWALK_NOTE + ".");
    limitedNotePush(lines, MOSAICO_UNCERTAINTY_NOTE);
    const extraKeys = ["vocabulary", "vocabularies", "processing_notes", "processing", "mapping", "methodology_notes"];
    for (const key of extraKeys) {
      if (meta[key] === undefined || meta[key] === null) continue;
      for (const line of textItems(meta[key])) limitedNotePush(lines, capitalise(key.replace(/_/g, " ")) + ": " + line);
    }
    if (!lines.length) return;
    const block = el("div", { class: "dyn-block" });
    block.append(el("h4", { text: "Vocabolari, elaborazioni e diritti" }));
    const ul = el("ul", { class: "clean-list" });
    for (const line of lines) ul.append(el("li", { text: plainItalian(line) }));
    block.append(ul);
    container.append(block);
  }

  function renderInfoTechnicalStatus() {
    const container = dom.infoTechnicalStatus;
    if (!container) return;
    container.replaceChildren();
    const pubRaw = meta.publication_state || (atlas && atlas.publication_state) || "withheld";
    const visRaw = meta.visibility || "internal_only";
    const details = el("details", { class: "info-raw-status" });
    details.append(el("summary", { text: "Dettagli tecnici del rilascio" }));
    const p = el("p");
    p.append(el("span", { text: "Stato di pubblicazione tecnico: " }));
    p.append(el("code", { class: "raw-token", text: String(pubRaw) }));
    p.append(el("span", { text: " · Visibilità tecnica: " }));
    p.append(el("code", { class: "raw-token", text: String(visRaw) }));
    if (meta.schema_version !== undefined && meta.schema_version !== null) {
      p.append(el("span", { text: " · Versione schema: " + String(meta.schema_version) }));
    }
    details.append(p);
    container.append(details);
  }

  function renderInfoMissing() {
    const container = dom.infoMissing;
    if (!container) return;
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
      for (const req of b.reqs) ul.append(el("li", { text: plainItalian(req) }));
      block.append(ul);
      container.append(block);
    }
  }

  function renderInfoMethodDynamic() {
    const container = dom.infoMethodDynamic;
    if (!container) return;
    container.replaceChildren();
    const lines = [METHOD_QUEUE_NOTE];
    const extraKeys = ["methodology_notes", "processing_notes", "method_notes"];
    for (const key of extraKeys) {
      if (meta[key] === undefined || meta[key] === null) continue;
      for (const line of textItems(meta[key])) limitedNotePush(lines, line);
    }
    if (meta.methodology && typeof meta.methodology === "object") {
      for (const line of textItems(meta.methodology)) limitedNotePush(lines, line);
    }
    const ul = el("ul", { class: "clean-list" });
    for (const line of lines) ul.append(el("li", { text: plainItalian(line) }));
    container.append(ul);
  }

  function renderInfoAtlas() {
    const container = dom.infoAtlas;
    if (!container) return;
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

  function renderInfoSubstances() {
    const content = window.TIContent;
    if (dom.infoGlossaryIntro) {
      let intro = "";
      if (content && content.GLOSSARY_INTRO) intro = infoToTextList(content.GLOSSARY_INTRO).join(" ");
      dom.infoGlossaryIntro.textContent = intro || "Spiegazioni in linguaggio comune per le sostanze e i parametri più frequenti: descrivono cosa misurano le fonti senza valutazioni di rischio individuale.";
    }
    const host = dom.infoSubstances;
    if (host) {
      host.replaceChildren();
      let list = [];
      if (content && content.SUBSTANCES) {
        const raw = content.SUBSTANCES;
        if (Array.isArray(raw)) {
          list = raw.map(function (item, index) {
            if (!item || typeof item !== "object") return { id: String(index), label: String(item || ""), info: content.getSubstanceInfo ? content.getSubstanceInfo(item) : null };
            const id = item.id || item.key || item.slug || String(index);
            const info = item.what || item.description || item.explanation ? item : (content.getSubstanceInfo ? content.getSubstanceInfo(id) || content.getSubstanceInfo(item.label || item.name || "") : null);
            return { id: String(id), label: String(item.label || item.name || item.id || id), info: info };
          });
        } else if (typeof raw === "object") {
          list = Object.keys(raw).map(function (key) {
            const value = raw[key];
            if (value && typeof value === "object") {
              const info = value.what || value.description || value.explanation ? value : (content.getSubstanceInfo ? content.getSubstanceInfo(key) : null);
              return { id: String(value.id || key), label: String(value.label || value.name || key), info: info };
            }
            const info = content.getSubstanceInfo ? content.getSubstanceInfo(key) || content.getSubstanceInfo(String(value || "")) : null;
            return { id: key, label: String(value || key), info: info };
          });
        }
      }
      for (const item of list.slice(0, 14)) {
        if (!item || !item.label) continue;
        const info = item.info;
        let what = [];
        let cannot = [];
        let can = [];
        if (typeof info === "string") {
          what = info.trim() ? [info.trim()] : [];
        } else if (info && typeof info === "object") {
          what = infoToTextList(info.what || info.what_it || info.whatIs || info.description || info.plain || info.summary || info.definition);
          can = infoToTextList(info.canConclude || info.can_conclude || info.can);
          cannot = infoToTextList(info.cannotConclude || info.cannot_conclude || info.cannot || info.nonPossiamo || info.caution || info.caveats || info.limits || info.note);
        }
        const card = el("article", { class: "info-substance-card" });
        card.append(el("h5", { text: item.label }));
        if (what.length) card.append(el("p", { text: what.join(" ") }));
        if (can.length) card.append(el("p", { text: "Possiamo: " + can.slice(0, 3).join("; ") + "." }));
        if (cannot.length) card.append(el("p", { text: "Non possiamo: " + cannot.slice(0, 3).join("; ") + "." }));
        if (!what.length && !can.length && !cannot.length) card.append(el("p", { text: "Voce del glossario della fonte; spiegazione sintetica non disponibile in questa vista." }));
        host.append(card);
      }
    }
    const sourcesHost = dom.infoGlossarySources;
    if (sourcesHost) {
      sourcesHost.replaceChildren();
      const sourceLines = [];
      if (content && content.GLOSSARY_SOURCES) {
        if (Array.isArray(content.GLOSSARY_SOURCES)) {
          for (const item of content.GLOSSARY_SOURCES) {
            if (typeof item === "string" && item.trim()) sourceLines.push(item.trim());
            else if (item && typeof item === "object") {
              const text = item.label || item.name || item.title || item.text || item.citation || formatMetaValue(item);
              if (text) sourceLines.push(String(text));
            }
          }
        } else if (typeof content.GLOSSARY_SOURCES === "string") {
          sourceLines.push(content.GLOSSARY_SOURCES);
        } else if (typeof content.GLOSSARY_SOURCES === "object") {
          for (const key of Object.keys(content.GLOSSARY_SOURCES)) {
            const v = content.GLOSSARY_SOURCES[key];
            sourceLines.push(prettyKey(key) + ": " + (typeof v === "string" ? v : formatMetaValue(v)));
          }
        }
      }
      if (sourceLines.length) {
        const block = el("div", { class: "dyn-block" });
        block.append(el("h4", { text: "Fonti del glossario" }));
        const ul = el("ul", { class: "info-glossary-sources" });
        for (const line of sourceLines) ul.append(el("li", { text: line }));
        block.append(ul);
        sourcesHost.append(block);
      }
      if (content && content.LIMITS) {
        const limitLines = [];
        if (typeof content.LIMITS === "string") {
          limitLines.push(content.LIMITS);
        } else if (Array.isArray(content.LIMITS)) {
          for (const line of infoToTextList(content.LIMITS)) limitLines.push(line);
        } else if (typeof content.LIMITS === "object") {
          const themeLabels = { eea: "Aria EEA", fvg: "Aria FVG", water: "Acqua", mosaico: "MOSAICO", soil: "Suolo", food: "Cibo", potabile: "Acqua potabile Puglia" };
          for (const key of Object.keys(content.LIMITS)) {
            const item = content.LIMITS[key];
            const cannot = infoToTextList(item && item.cannotConclude);
            if (cannot.length) {
              limitLines.push((themeLabels[key] || prettyKey(key)) + ": non possiamo " + cannot.slice(0, 2).join("; ") + ".");
            }
          }
        }
        if (limitLines.length) {
          const block = el("div", { class: "dyn-block" });
          block.append(el("h4", { text: "Limiti delle spiegazioni" }));
          const ul = el("ul", { class: "info-glossary-sources" });
          for (const line of limitLines) ul.append(el("li", { text: line }));
          block.append(ul);
          sourcesHost.append(block);
        }
      }
    }
  }

  function renderInfoModal() {
    if (!meta) return;
    dom.infoStatusTitle.textContent = INTERNAL_BADGE;
    dom.infoStatusText.textContent = "Prototipo interno: i dati non sono ancora pubblicati ufficialmente. Stato tecnico e visibilità sono riportati nelle note.";
    const g = getGeometryCounts();
    if (dom.infoBoundaryNote) dom.infoBoundaryNote.textContent = fmtNum(g.validCount, 0) + " comuni con geometria valida; " + fmtNum(g.invalidCount, 0) + " geometrie non valide omesse";
    if (dom.infoGeometryNote) dom.infoGeometryNote.textContent = geometryCountsSentence();
    if (dom.infoBasemapAttribution) {
      const carto = window.TerraCartography;
      dom.infoBasemapAttribution.textContent = basemapMode === "pmtiles" && !pmtilesFailed && carto && carto.ATTRIBUTION_PMTILES ? carto.ATTRIBUTION_PMTILES : BASEMAP_ATTRIBUTION;
    }
    renderInfoCounts();
    renderInfoSourcesDynamic();
    renderInfoBasemapDynamic();
    renderInfoLimitationsDynamic();
    renderInfoVocabDynamic();
    renderInfoTechnicalStatus();
    renderInfoMissing();
    renderInfoMethodDynamic();
    renderInfoSubstances();
    renderInfoAtlas();
    if (!atlas) {
      ensureAtlas().then(function () {
        if (activeModal !== "info") return;
        renderInfoAtlas();
        renderInfoCounts();
      }).catch(function () {
        if (activeModal !== "info") return;
        renderInfoAtlas();
      });
    }
  }

  /* ------------------------------------------------------------------ */
  /* Share modal                                                         */
  /* ------------------------------------------------------------------ */

  function selectorLabelForList(list, value) {
    if (!Array.isArray(list)) return String(value || "");
    const found = list.find(function (item) {
      if (item && typeof item === "object") {
        const v = item.value !== undefined ? item.value : (item.id !== undefined ? item.id : item.code);
        return String(v) === String(value);
      }
      return String(item) === String(value);
    });
    if (!found) return String(value || "");
    if (typeof found === "object") return String(found.label || found.name || found.value || value);
    return String(found);
  }

  function buildSelectorSummary(layer) {
    if (!layer) return "";
    const parts = [];
    if (layer.kind === "air_eea_observations") {
      const p = activePollutant(layer, layerRuntime.get(state.layer)) || {};
      parts.push("Inquinante: " + String(p.label || p.name || state.param || "—"));
      if (state.time) parts.push("Ora: " + formatItDateTime(state.time));
    } else if (layer.kind === "air_station_series") {
      const p = activePollutant(layer, layerRuntime.get(state.layer)) || {};
      parts.push("Inquinante: " + String(p.label || p.name || state.param || "—"));
      if (state.date) parts.push("Data: " + formatItDate(state.date));
    } else if (layer.kind === "water_sampling_points") {
      const runtime = layerRuntime.get(state.layer);
      const param = activeWaterParameter(layer, runtime);
      const paramLabel = param && param.label ? String(param.label) : String(state.param || "—");
      parts.push("Parametro: " + paramLabel);
      if (state.year) parts.push("Anno: " + String(state.year));
      const matrixSel = selectorDef(layer, "matrix");
      if (state.matrix && matrixSel) {
        let mLab = String(state.matrix);
        if (runtime && runtime.data && Array.isArray(runtime.data.matrices)) {
          const found = runtime.data.matrices.find(function (m) {
            const v = m && typeof m === "object" ? String(m.value) : String(m);
            return v === String(state.matrix);
          });
          if (found && typeof found === "object" && found.label) mLab = String(found.label);
        }
        parts.push("Matrice: " + mLab);
      }
    } else if (layer.kind === "mosaico_points") {
      if (state.status === "all") parts.push("Stato di contaminazione: Tutti");
      else {
        const found = (Array.isArray(layer.classes) ? layer.classes : []).find(function (c) { return c && String(c.value) === String(state.status); });
        parts.push("Stato di contaminazione: " + (found && found.label ? String(found.label) : String(state.status)));
      }
      const uncLabels = {
        all: "Tutte le posizioni",
        conventional: "Solo coordinate convenzionali",
        outside: "Solo fuori dal comune indicato",
        uncertain: "Solo posizioni incerte",
      };
      parts.push("Posizione: " + (uncLabels[state.uncertainty] || "Tutte le posizioni"));
    } else if (layer.kind === "non_geo_dashboard") {
      const data = dashboardLayerId === state.layer ? dashboardData : (dashboardCache.get(state.layer) || null);
      const efsa = isEfsaDashboard(layer, data);
      if (efsa && state.explore === "food") {
        const index = buildEfsaFoodIndex(data);
        const food = index.foods.find(function (item) { return String(item.code) === String(state.food); }) || index.foods[0] || null;
        if (food) {
          parts.push("Alimento: " + efsaFoodDisplayName(food));
          const statusSummary = efsaFoodStatusSummary(food, data);
          if (statusSummary && food.records !== undefined && food.records !== null) {
            parts.push((fmtNum(Number(food.records), 0) || "0") + " record");
            parts.push(statusSummary);
          }
        }
      } else {
        const param = data ? dashboardFindParameter(data, state.param) : null;
        let paramLabel = "";
        if (param) paramLabel = String(param.label || param.label_it || param.name || "");
        if (!paramLabel) {
          const sel = selectorDef(layer, "parameter") || selectorDef(layer, "pollutant");
          paramLabel = selectorLabelForList(selectorOptionList(sel), state.param);
        }
        if (paramLabel) parts.push("Parametro: " + paramLabel);
      }
    } else if (layer.kind === "station_variables") {
      const sub = currentSubstance();
      if (sub) parts.push("Sostanza: " + prettySubstanceLabel(sub));
    } else if (layer.kind === "terms_index") {
      if (state.termsQuery) parts.push("Ricerca: " + state.termsQuery);
      if (state.termsChip) {
        const chip = CURATED_CHIPS.find(function (c) { return c.id === state.termsChip; });
        if (chip) parts.push("Filtro: " + chip.label);
      }
    }
    return parts.join(" · ");
  }

  function buildShareMetric(layer) {
    if (!layer) return "";
    const muni = state.selectedMunicipality ? muniByCode.get(String(state.selectedMunicipality)) : null;
    const station = state.selectedStation ? stationByCode.get(String(state.selectedStation)) : null;
    const runtime = layerRuntime.get(state.layer);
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
    if (layer.kind === "air_eea_observations") {
      const pollutant = activePollutant(layer, runtime) || {};
      const pollutantLabel = String(pollutant.label || pollutant.name || state.param || "");
      if (state.selectedPointId && state.selectedPointLayer === state.layer && runtime && runtime.computedByFid) {
        const f = runtime.computedByFid.get(String(state.selectedPointId));
        if (f && f.properties) {
          const p = f.properties;
          const name = p.municipality ? String(p.municipality) : (p.name ? String(p.name) : "Stazione EEA");
          let line = name + ": " + String(p.__valueLabel || "");
          if (p.__status === "numeric" && p.__flag !== null && p.__flag !== undefined) line += " · validità fonte " + fmtNum(Number(p.__flag), 0);
          line += " · " + formatItDateTime(state.time);
          line += " · posizione provvisoria (abbinamento provvisorio)";
          return line;
        }
      }
      return pollutantLabel + " · " + formatItDateTime(state.time) + (runtime && runtime.computedByFid ? " · " + fmtNum(runtime.computedByFid.size, 0) + " stazioni" : "") + " · posizione stazioni provvisoria (abbinamento provvisorio)";
    }
    if (layer.kind === "air_station_series") {
      const pollutant = activePollutant(layer, runtime) || {};
      const pollutantLabel = String(pollutant.label || pollutant.name || state.param || "");
      if (state.selectedPointId && state.selectedPointLayer === state.layer && runtime && runtime.computedByFid) {
        const f = runtime.computedByFid.get(String(state.selectedPointId));
        if (f && f.properties) {
          const p = f.properties;
          const name = meaningfulPointName(p, state.selectedPointId) || [p.comune, p.province].filter(Boolean).join(" · ") || "Stazione di monitoraggio";
          let line = name + ": " + String(p.__valueLabel || "");
          if (p.__status === "numeric") line += " al " + formatItDate(state.date);
          if (p.__flagInsufficient) line += " · dati insufficienti (flag fonte)";
          if (p.__flagExceed) line += " · superamento segnalato (flag fonte)";
          return line;
        }
      }
      return pollutantLabel + " · " + formatItDate(state.date) + (runtime && runtime.computedByFid ? " · " + fmtNum(runtime.computedByFid.size, 0) + " stazioni" : "");
    }
    if (layer.kind === "water_sampling_points") {
      const param = activeWaterParameter(layer, runtime);
      const paramLabel = param && param.label ? String(param.label) : String(state.param || "");
      if (state.selectedPointId && state.selectedPointLayer === state.layer && runtime && runtime.computedByFid) {
        const f = runtime.computedByFid.get(String(state.selectedPointId));
        if (f && f.properties) {
          const p = f.properties;
          const name = waterLocationText(p, state.selectedPointId);
          let line = name + ": " + paramLabel + " — " + String(p.__valueLabel || "");
          if (p.__date) line += " (" + formatItDate(p.__date) + ")";
          return line;
        }
      }
      const countBits = runtime && runtime.computedByFid ? fmtNum(runtime.computedByFid.size, 0) + " punti" : "";
      return [paramLabel, state.year ? "anno " + state.year : "", countBits].filter(Boolean).join(" · ");
    }
    if (layer.kind === "mosaico_points") {
      if (state.selectedPointId && state.selectedPointLayer === state.layer && runtime && runtime.computedByFid) {
        const f = runtime.computedByFid.get(String(state.selectedPointId));
        if (f && f.properties) {
          const p = f.properties;
          const bits = [];
          if (p.procedure_id) bits.push("Procedura " + String(p.procedure_id));
          bits.push(String(p.contamination_status || "stato non disponibile"));
          if (p.municipality) bits.push(String(p.municipality));
          if (p.conventional_coordinates === true) bits.push("coordinate convenzionali");
          if (p.__outside === true) bits.push("fuori dal comune indicato");
          if (p.__unknownMunicipality === true) bits.push("comune non verificabile");
          return bits.join(" · ");
        }
      }
      if (runtime && runtime.metadata) {
        const count = runtime.metadata.filteredCount;
        const total = runtime.metadata.totalCount;
        return "Record di procedura mostrati: " + fmtNum(count, 0) + (total !== undefined && total !== null && (state.status !== "all" || state.uncertainty !== "all") ? " su " + fmtNum(total, 0) : "") + " · non siti unici né prevalenza · posizioni incerte segnalate";
      }
      return "Record di procedura: non siti unici né prevalenza";
    }
    if (layer.kind === "non_geo_dashboard") {
      const data = dashboardLayerId === state.layer ? dashboardData : (dashboardCache.get(state.layer) || null);
      const efsa = isEfsaDashboard(layer, data);
      if (efsa && state.explore === "food") {
        const index = buildEfsaFoodIndex(data);
        const food = index.foods.find(function (item) { return String(item.code) === String(state.food); }) || index.foods[0] || null;
        if (food) {
          const display = efsaFoodDisplayName(food);
          const statusSummary = efsaFoodStatusSummary(food, data);
          return display + ": " + (fmtNum(food.records, 0) || "0") + " record" + (statusSummary ? " · " + statusSummary : "") + " (conteggi di record)";
        }
      }
      const param = data ? dashboardFindParameter(data, state.param) : null;
      if (param) {
        const name = String(param.label || param.label_it || param.name || "Parametro");
        const records = param.records !== undefined && param.records !== null ? fmtNum(Number(param.records), 0) : null;
        const parts = [];
        if (records) parts.push(fmtNum(Number(param.records), 0) + " record");
        if (param.status_counts && typeof param.status_counts === "object") {
          const val = numOrNull(Number(param.status_counts.VAL));
          const numeric = numOrNull(Number(param.status_counts.numeric));
          const loq = numOrNull(Number(param.status_counts.LOQ));
          const below = numOrNull(Number(param.status_counts.below_limit));
          if (val !== null && Number.isFinite(val)) parts.push(fmtNum(val, 0) + " quantificati (VAL)");
          else if (numeric !== null && Number.isFinite(numeric)) parts.push(fmtNum(numeric, 0) + " numerici");
          if (loq !== null && Number.isFinite(loq)) parts.push(fmtNum(loq, 0) + " sotto LOQ");
          else if (below !== null && Number.isFinite(below)) parts.push(fmtNum(below, 0) + " sotto limite");
        }
        return name + (parts.length ? ": " + parts.join(" · ") + " (conteggi di record)" : "");
      }
      return layer.label || "";
    }
    if (layer.kind === "terms_index") return NO_GEO_BANNER;
    if (isUnavailableLayer(layer)) return "Dati non disponibili in questa versione";
    return "";
  }

  function shareUncertaintyText(layer, runtime) {
    if (!layer) return "";
    if (layer.kind === "air_eea_observations") {
      const q = qualityFromLayer(layer, runtime);
      const unmatched = numOrNull(q.stations_unmatched);
      return EEA_CROSSWALK_NOTE + (unmatched !== null ? " (" + fmtNum(unmatched, 0) + " stazioni escluse)." : ".");
    }
    if (layer.kind === "mosaico_points") {
      const info = mosaicoUncertaintyInfo(layer, runtime);
      const bits = [];
      if (info.conventional !== null) bits.push("coordinate convenzionali: " + fmtNum(info.conventional, 0));
      if (info.outside !== null) bits.push("fuori dal comune indicato: " + fmtNum(info.outside, 0));
      if (info.geometryUnavailable !== null) bits.push("comuni senza geometria: " + fmtNum(info.geometryUnavailable, 0));
      return MOSAICO_UNCERTAINTY_NOTE + (bits.length ? " (" + bits.join("; ") + ")." : "");
    }
    return "";
  }

  function isTechnicalIdentifierValue(value, props, fid) {
    const text = String(value === null || value === undefined ? "" : value).trim();
    if (!text) return true;
    if (/^\d+$/.test(text)) return true;
    const p = props || {};
    for (const key of ["code", "id", "__rawId", "__fid", "procedure_id"]) {
      if (p[key] !== undefined && p[key] !== null && String(p[key]) === text) return true;
    }
    if (fid !== undefined && fid !== null && String(fid) === text) return true;
    return false;
  }

  function meaningfulPointName(props, fid) {
    const p = props || {};
    const raw = p.name !== undefined && p.name !== null ? String(p.name).trim() : "";
    if (raw && !isTechnicalIdentifierValue(raw, p, fid)) return raw;
    return "";
  }

  function waterHeadline(layer) {
    if (!layer) return "Campionamento acque";
    const id = layer.id || "";
    if (id === "acqua-pfas-veneto") {
      const m = normText(state.matrix || "");
      if (m.indexOf("sotterran") !== -1) return "PFAS nelle acque sotterranee";
      if (m.indexOf("superficial") !== -1) return "PFAS nelle acque superficiali";
      if (m.indexOf("sorgent") !== -1 || m.indexOf("risorgiv") !== -1) return "PFAS nelle sorgenti o risorgive";
      return "PFAS nelle acque del Veneto";
    }
    const headlines = {
      "acqua-veneto-fiumi": "Pesticidi nei fiumi del Veneto",
      "acqua-veneto-laghi": "Pesticidi nei laghi del Veneto",
      "acqua-fvg-sotterranee": "Acque sotterranee in Friuli-Venezia Giulia",
      "acqua-fvg-superficiali": "Acque superficiali in Friuli-Venezia Giulia",
      "acqua-lombardia": "Acque sotterranee in Lombardia",
    };
    if (Object.prototype.hasOwnProperty.call(headlines, id)) return headlines[id];
    return sanitizePrimaryCopy(layer.short_label || layer.label || "Campionamento acque") || "Campionamento acque";
  }

  function waterLocationText(props, fid) {
    const p = props || {};
    const comune = p.comune !== undefined && p.comune !== null ? String(p.comune).trim() : "";
    const provincia = p.provincia !== undefined && p.provincia !== null ? String(p.provincia).trim() : "";
    if (comune) return comune + (provincia ? " (" + provincia + ")" : "");
    const name = meaningfulPointName(p, fid);
    return name || "Località non indicata dalla fonte";
  }

  function mosaicoActivationDateLine(props) {
    const p = props || {};
    if (p.activation_date_epoch_1970 === true) return "01/01/1970 (data convenzionale)";
    if (p.activation_date) return formatItDate(p.activation_date);
    if (p.activation_date_raw) return String(p.activation_date_raw);
    return "Data non indicata";
  }

  function mosaicoShareLocation(props) {
    const p = props || {};
    const comune = p.municipality !== undefined && p.municipality !== null ? String(p.municipality).trim() : "";
    const provincia = p.province !== undefined && p.province !== null ? String(p.province).trim() : "";
    if (comune) return comune + (provincia ? " (" + provincia + ")" : "");
    if (provincia) return provincia;
    return "Comune non indicato dalla fonte";
  }

  function buildEfsaFoodIndex(data) {
    if (!data || typeof data !== "object") return { foods: [], parametersIncluded: 0, note: EFSA_FOOD_INDEX_NOTE };
    if (efsaFoodIndexCache.has(data)) return efsaFoodIndexCache.get(data);
    const aggregates = new Map();
    const params = Array.isArray(data.parameters) ? data.parameters : [];
    for (const param of params) {
      if (!param) continue;
      const paramId = dashboardParamId(param);
      const paramLabel = String(param.label || param.code || param.id || "");
      const paramLabelIt = param.label_it ? String(param.label_it) : "";
      const foods = Array.isArray(param.food_categories) ? param.food_categories : [];
      for (const food of foods) {
        if (!food) continue;
        const code = food.code !== undefined && food.code !== null && String(food.code) !== "" ? String(food.code) : String(food.label || "");
        if (!code) continue;
        const label = food.label !== undefined && food.label !== null ? String(food.label) : code;
        const labelIt = food.label_it ? String(food.label_it) : "";
        if (!aggregates.has(code)) {
          aggregates.set(code, {
            code: code,
            label: label,
            label_it: labelIt,
            records: 0,
            status_counts: {},
            parameters: [],
          });
        }
        const agg = aggregates.get(code);
        if (!agg.label_it && labelIt) agg.label_it = labelIt;
        if (!agg.label && label) agg.label = label;
        const recordsRaw = Number(food.records);
        const records = Number.isFinite(recordsRaw) ? recordsRaw : 0;
        agg.records += records;
        const statusCounts = food.status_counts && typeof food.status_counts === "object" ? food.status_counts : {};
        const paramStatus = {};
        for (const key of Object.keys(statusCounts)) {
          const n = Number(statusCounts[key]);
          if (!Number.isFinite(n)) continue;
          agg.status_counts[key] = (agg.status_counts[key] || 0) + n;
          paramStatus[key] = n;
        }
        agg.parameters.push({
          id: paramId,
          label: paramLabel,
          label_it: paramLabelIt,
          records: records,
          status_counts: paramStatus,
        });
      }
    }
    const foods = Array.from(aggregates.values()).sort(function (a, b) {
      if (b.records !== a.records) return b.records - a.records;
      return a.code.localeCompare(b.code);
    });
    for (const food of foods) {
      food.parameters.sort(function (a, b) {
        if (b.records !== a.records) return b.records - a.records;
        return String(a.id).localeCompare(String(b.id));
      });
    }
    const result = {
      foods: foods,
      parametersIncluded: params.length,
      note: EFSA_FOOD_INDEX_NOTE,
    };
    efsaFoodIndexCache.set(data, result);
    return result;
  }

  function efsaFoodDisplayName(food) {
    if (!food) return "";
    return plainDashboardLabel(String(food.label_it || food.label || food.code || "")) || String(food.code || "Alimento");
  }

  function efsaFoodAltLabel(food) {
    if (!food) return "";
    const display = efsaFoodDisplayName(food);
    const sourceLabel = food.label ? plainDashboardLabel(String(food.label)) : "";
    if (sourceLabel && normText(sourceLabel) !== normText(display)) return sourceLabel;
    return "";
  }

  function efsaFoodStatusSummary(food, data) {
    if (!food || !food.status_counts || typeof food.status_counts !== "object") return "";
    return Object.keys(food.status_counts).map(function (key) {
      const n = Number(food.status_counts[key]);
      if (!Number.isFinite(n)) return "";
      return dashboardStatusLabel(data, key) + ": " + (fmtNum(n, 0) || String(n));
    }).filter(Boolean).join(" · ");
  }

  function dashboardPointCountText(layer, runtime) {
    if (!layer) return "";
    if (runtime && runtime.computedByFid) return fmtNum(runtime.computedByFid.size, 0);
    if (layer.kind === "mosaico_points" && runtime && runtime.metadata) return fmtNum(Number(runtime.metadata.filteredCount || 0), 0);
    if (isStationsLayer(layer) && stationsGeo && Array.isArray(stationsGeo.features)) return fmtNum(stationsGeo.features.length, 0);
    return "";
  }

  function buildShareModel(layer, runtime) {
    const period = layer ? (selectedPeriodText(layer, runtime) || layerPeriod(layer) || "—") : "—";
    const layerLabel = layer ? (layer.short_label || layer.label || "—") : "—";
    const category = categoryLabelOf(state.category || (layer && layer.category) || "");
    const model = {
      kicker: category || "CosaCiCirconda.it",
      title: layer ? (sanitizePrimaryCopy(layer.short_label || layer.label || "CosaCiCirconda.it") || "CosaCiCirconda.it") : "CosaCiCirconda.it",
      value: "",
      location: coverageAreaLabel(layer) || "Italia",
      dateLine: period,
      parameter: "",
      source: layer ? (layer.source_short || layer.source || "—") : "—",
      qualification: layer ? plainQualification(layer) : "",
      uncertainty: layer ? sanitizePrimaryCopy(shareUncertaintyText(layer, runtime)) : "",
      secondaryMeta: "",
      layerLabel: sanitizePrimaryCopy(layerLabel) || "—",
      period: period || "—",
      caveat: "",
      mapAttribution: activeAttributionText(),
      mapLocationLabel: coverageAreaLabel(layer) || "Italia",
      internalBadge: INTERNAL_BADGE,
      localNote: configuredPublicBase ? PUBLIC_CARD_NOTE : "Anteprima locale — non pubblicabile",
    };
    if (!layer) {
      model.caveat = model.qualification;
      return model;
    }
    const muni = state.selectedMunicipality ? muniByCode.get(String(state.selectedMunicipality)) : null;
    const station = state.selectedStation ? stationByCode.get(String(state.selectedStation)) : null;
    let pointFeature = null;
    if (state.selectedPointId && state.selectedPointLayer === state.layer && runtime && runtime.computedByFid) {
      pointFeature = runtime.computedByFid.get(String(state.selectedPointId)) || null;
    }
    const finish = function () {
      model.qualification = sanitizePrimaryCopy(model.qualification || "");
      model.caveat = sanitizePrimaryCopy(model.caveat || model.qualification || (layer.caveat ? layer.caveat : "")) || "Dati dichiarati dalle fonti; nessuna valutazione di rischio.";
      model.mapLocationLabel = model.mapLocationLabel || model.location || "Italia";
      return model;
    };

    if (muni && layer.kind === "municipality_choropleth") {
      const p = muni.properties || {};
      const name = p.name ? String(p.name) : "Comune";
      const waste = isWasteLayer(layer, state.layer);
      let valueText = "";
      if (waste) {
        const scope = p.waste_scope !== null && p.waste_scope !== undefined ? String(p.waste_scope) : "none";
        if (scope === "direct") valueText = formatLayerValue(layer, p.waste_total) || (layer.missing_label || "Record diretto senza valore numerico pubblicato");
        else if (scope === "referral") valueText = REFERRAL_LABEL;
        else valueText = NONE_LABEL;
      } else {
        valueText = formatLayerValue(layer, p.land_pct) || layer.missing_label || "Dato non disponibile";
      }
      model.kicker = "Suolo · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "Suolo") || "Suolo");
      model.title = sanitizePrimaryCopy(layer.label || layer.short_label || "Dato comunale") || "Dato comunale";
      model.value = valueText;
      model.location = "Comune di " + name;
      model.dateLine = period;
      const unit = layer.unit ? prettyUnit(String(layer.unit)) : layerUnit(layer);
      model.parameter = unit || "";
      const caveatBase = plainQualification(layer);
      model.qualification = (caveatBase ? caveatBase + " " : "") + "Il valore è comunale, non per singoli edifici o particelle.";
      model.secondaryMeta = dedupeMetaTokens([
        "Codice ISTAT " + (p.code !== null && p.code !== undefined ? String(p.code) : "—"),
        p.boundary_vintage ? "confini " + String(p.boundary_vintage) : "",
        "Livello " + (layer.short_label || layer.label || ""),
      ]).join(" · ");
      model.mapLocationLabel = name;
      return finish();
    }

    if (station && isStationsLayer(layer)) {
      const p = station.properties || {};
      const vars = isStationVariablesLayer(layer);
      const sub = currentSubstance();
      const subLabel = prettySubstanceLabel(sub);
      model.kicker = "Aria · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "Stazioni GRINS") || "Stazioni GRINS");
      if (vars) {
        const info = getStationVariable(station, sub);
        const finite = numOrNull(info.finite);
        model.title = finite !== null ? ("Disponibilità variabili · " + subLabel) : "Disponibilità variabili";
        model.value = finite !== null ? (fmtNum(finite, 0) + " celle giornaliere con valore numerico") : (layer.no_value_label || "Nessun valore numerico");
        model.parameter = subLabel + " · " + STATION_COUNT_NOTE;
        model.secondaryMeta = dedupeMetaTokens([
          p.code !== null && p.code !== undefined ? "Codice stazione " + String(p.code) : "",
          "Livello " + (layer.short_label || layer.label || ""),
        ]).join(" · ");
      } else {
        const typeLabel = stationTypeLabel(p.station_type);
        model.title = "Stazione di monitoraggio";
        model.value = typeLabel && typeLabel !== "—" ? typeLabel : "Stazione GRINS";
        model.parameter = "Tipo stazione · " + (typeLabel && typeLabel !== "—" ? typeLabel : "non indicato");
        model.secondaryMeta = dedupeMetaTokens([
          p.code !== null && p.code !== undefined ? "Codice stazione " + String(p.code) : "",
          p.municipality ? "Comune " + String(p.municipality) : "",
          "Livello " + (layer.short_label || layer.label || ""),
        ]).join(" · ");
      }
      model.location = p.municipality ? String(p.municipality) : "Comune non indicato";
      model.dateLine = period;
      model.qualification = plainQualification(layer);
      model.mapLocationLabel = p.municipality ? String(p.municipality) : (coverageAreaLabel(layer) || "Italia");
      return finish();
    }

    if (pointFeature && pointFeature.properties) {
      const p = pointFeature.properties;
      const fid = String(state.selectedPointId || p.__fid || p.__rawId || "");
      if (layer.kind === "water_sampling_points") {
        const param = activeWaterParameter(layer, runtime);
        const paramLabel = param ? String(param.label || param.id || "") : String(state.param || "");
        const matrixSel = selectorDef(layer, "matrix");
        const matrixText = matrixSel && state.matrix ? currentMatrixLabel(layer, runtime) : "";
        const location = waterLocationText(p, fid);
        model.kicker = "Acqua · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "") || "Acqua") + (matrixText ? " · " + matrixText : "");
        model.title = waterHeadline(layer);
        model.value = p.__valueLabel ? String(p.__valueLabel) : "Nessun valore";
        model.location = location;
        model.dateLine = p.__date ? formatItDate(p.__date) : "";
        model.parameter = paramLabel;
        let qualification = plainQualification(layer);
        if (p.__status === "below_loq" && qualification && !/non zero|non è zero|non sono mai mostrati come zero/i.test(qualification)) {
          qualification += " Sotto limite di quantificazione: categoria distinta, non zero.";
        } else if (p.__status === "not_determined" && qualification && !/non determinato/i.test(qualification)) {
          qualification += " Non determinato: categoria distinta, non zero.";
        }
        model.qualification = qualification;
        const pointCode = p.code !== undefined && p.code !== null ? String(p.code) : "";
        const metaBits = ["ID punto " + fid];
        if (p.__matrix || (matrixSel && state.matrix)) metaBits.push("Matrice " + (p.__matrix ? String(p.__matrix) : String(state.matrix)));
        if (pointCode && pointCode !== fid) metaBits.push("Codice " + pointCode);
        metaBits.push("Livello " + (layer.short_label || layer.label || ""));
        model.secondaryMeta = dedupeMetaTokens(metaBits).join(" · ");
        model.mapLocationLabel = location && location !== "Località non indicata dalla fonte" ? location : (coverageAreaLabel(layer) || location);
        return finish();
      }
      if (layer.kind === "air_eea_observations") {
        const pollutant = activePollutant(layer, runtime) || {};
        const pollutantLabel = String(pollutant.label || pollutant.name || state.param || "");
        const unit = pollutant.unit || "";
        model.kicker = "Aria · EEA";
        model.title = pollutantLabel + " nell'aria";
        model.value = p.__valueLabel ? String(p.__valueLabel) : "Nessun valore per l'ora selezionata";
        model.location = p.municipality ? String(p.municipality) : (p.name ? String(p.name) : "Stazione EEA");
        model.dateLine = formatItDateTime(state.time);
        let parameter = pollutantLabel;
        if (unit) parameter += " · " + prettyUnit(unit);
        if (p.__status === "numeric" && p.__flag !== null && p.__flag !== undefined) parameter += " · codice validità " + fmtNum(Number(p.__flag), 0);
        model.parameter = parameter;
        model.qualification = sanitizePrimaryCopy(capitalise(EEA_TIME_NOTE) + " " + EEA_CROSSWALK_NOTE + ".");
        model.secondaryMeta = dedupeMetaTokens([
          p.code !== null && p.code !== undefined ? "Codice stazione " + String(p.code) : "",
          p.source_id !== null && p.source_id !== undefined ? "ID fonte " + String(p.source_id) : "",
          "Livello " + (layer.short_label || layer.label || ""),
        ]).join(" · ");
        model.mapLocationLabel = model.location;
        return finish();
      }
      if (layer.kind === "air_station_series") {
        const pollutant = activePollutant(layer, runtime) || {};
        const pollutantLabel = String(pollutant.label || pollutant.name || state.param || "");
        const unit = pollutant.unit || "";
        const flagBits = [];
        if (p.__flagInsufficient) flagBits.push("dati insufficienti (flag fonte)");
        if (p.__flagExceed) flagBits.push("superamento segnalato dalla fonte (flag fonte)");
        model.kicker = "Aria · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "ARPA") || "ARPA");
        model.title = pollutantLabel + " nell'aria";
        model.value = String(p.__valueLabel || "Nessun dato per questa data") + (flagBits.length ? " · " + flagBits.join(" · ") : "");
        model.location = [p.name, p.comune].filter(Boolean).join(" · ") || "Stazione di monitoraggio";
        model.dateLine = formatItDate(state.date);
        model.parameter = pollutantLabel + (unit ? " · " + prettyUnit(unit) : "");
        let qualification = plainQualification(layer);
        if (flagBits.length) qualification += " Flag della fonte riportati come booleani, non una valutazione.";
        model.qualification = qualification;
        model.secondaryMeta = dedupeMetaTokens([
          p.id !== null && p.id !== undefined ? "ID stazione " + String(p.id) : "",
          p.code !== null && p.code !== undefined ? "Codice " + String(p.code) : "",
          p.name ? "Nome " + String(p.name) : "",
          "Livello " + (layer.short_label || layer.label || ""),
        ]).join(" · ");
        model.mapLocationLabel = [p.comune, p.province].filter(Boolean).join(" · ") || model.location;
        return finish();
      }
      if (layer.kind === "mosaico_points") {
        const statusText = p.contamination_status ? String(p.contamination_status) : "Stato non disponibile";
        const region = p.region ? String(p.region) : "";
        model.kicker = "Siti contaminati · MOSAICO" + (region ? " · " + region : "");
        model.title = "Stato dichiarato dalla fonte";
        model.value = statusText;
        model.location = mosaicoShareLocation(p);
        model.dateLine = mosaicoActivationDateLine(p);
        model.parameter = "Procedimento amministrativo" + (p.procedure_type ? " · " + String(p.procedure_type) : "");
        const positionBits = [];
        if (p.__conventional === true || p.conventional_coordinates === true) positionBits.push("coordinate convenzionali");
        if (p.__outside === true || p.outside_municipality === true) positionBits.push("fuori dal comune indicato");
        if (p.__unknownMunicipality === true || String(p.municipality_match || "") === "unknown") positionBits.push("comune non verificabile");
        let qualification = plainQualification(layer) || capitalise(MOSAICO_CAVEAT);
        if (positionBits.length) qualification += " Posizione: " + positionBits.join(", ") + " — non ubicazione precisa verificata.";
        model.qualification = qualification;
        model.secondaryMeta = dedupeMetaTokens([
          p.procedure_id !== null && p.procedure_id !== undefined ? "Procedura " + String(p.procedure_id) : "",
          p.procedure_unique_id !== null && p.procedure_unique_id !== undefined ? "ID univoco " + String(p.procedure_unique_id) : "",
          p.regional_code !== null && p.regional_code !== undefined ? "Codice regionale " + String(p.regional_code) : "",
          "Livello " + (layer.short_label || layer.label || ""),
        ]).join(" · ");
        model.mapLocationLabel = p.municipality ? String(p.municipality) : (p.region ? String(p.region) : "Italia");
        return finish();
      }
    }

    if (isDashboardLayer(layer)) {
      const data = dashboardLayerId === state.layer && dashboardData ? dashboardData : (dashboardCache.get(state.layer) || null);
      const efsa = isEfsaDashboard(layer, data);
      if (efsa && state.explore === "food") {
        const index = buildEfsaFoodIndex(data);
        let food = index.foods.find(function (item) { return String(item.code) === String(state.food); }) || index.foods[0] || null;
        if (!food) {
          state.explore = "parameter";
        } else {
          if (String(state.food || "") !== String(food.code)) {
            state.food = food.code;
            saveLayerState(state.layer);
          }
          const display = efsaFoodDisplayName(food);
          const alt = efsaFoodAltLabel(food);
          const statusSummary = efsaFoodStatusSummary(food, data);
          model.kicker = "Cibo · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "") || "Cibo") + " · alimento";
          model.title = display || "Alimento";
          model.value = (fmtNum(food.records, 0) || "0") + " record";
          model.location = "Dati senza geografia";
          model.dateLine = data && data.period ? String(data.period) : period;
          model.parameter = "Categoria di alimento" + (alt ? " · " + alt : "") + (statusSummary ? " · " + statusSummary : "");
          model.qualification = sanitizePrimaryCopy((plainQualification(layer) ? plainQualification(layer) + " " : "") + EFSA_FOOD_INDEX_NOTE + " Solo conteggi di record, non concentrazioni, prevalenza, esposizione o rischio.");
          model.secondaryMeta = dedupeMetaTokens([
            food.code ? "Codice alimento " + String(food.code) : "",
            "Livello " + (layer.short_label || layer.label || ""),
          ]).join(" · ");
          model.mapLocationLabel = "Dati senza geografia";
          return finish();
        }
      }
      const param = data ? dashboardFindParameter(data, state.param) : null;
      const paramLabel = param ? String(param.label || param.label_it || param.code || param.id || "") : (layer.short_label || layer.label || "");
      const cards = data && param ? dashboardMetricCards(layer, data, param) : [];
      let valueText = cards.slice(0, 3).map(function (c) { return c.value + " " + c.label; }).join(" · ");
      if (!valueText && param && param.records !== undefined && param.records !== null) valueText = fmtNum(Number(param.records), 0) + " record";
      if (!valueText) valueText = data && data.period ? String(data.period) : period;
      model.kicker = sanitizePrimaryCopy(category || "Cibo") || "Cibo";
      model.title = sanitizePrimaryCopy(layer.short_label || layer.label || paramLabel || "Dati del livello") || "Dati del livello";
      model.value = valueText;
      model.location = "Dati senza geografia";
      model.dateLine = data && data.period ? String(data.period) : period;
      model.parameter = sanitizePrimaryCopy(paramLabel);
      model.qualification = plainQualification(layer) || dashboardPlainCaveat(layer, data);
      model.secondaryMeta = dedupeMetaTokens([
        param && (param.code || param.id) ? "Codice parametro " + String(param.code || param.id) : "",
        "Livello " + (layer.short_label || layer.label || ""),
      ]).join(" · ");
      model.mapLocationLabel = "Dati senza geografia";
      return finish();
    }

    if (isChoroplethLayer(layer)) {
      model.kicker = "Suolo · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "Suolo") || "Suolo");
      model.title = sanitizePrimaryCopy(layer.short_label || layer.label || "Dato comunale") || "Dato comunale";
      model.value = coverageAreaLabel(layer) || "Italia, comune per comune";
      model.location = coverageAreaLabel(layer) || "Italia";
      model.dateLine = period;
      const unit = layer.unit ? prettyUnit(String(layer.unit)) : layerUnit(layer);
      model.parameter = unit || "";
      model.qualification = sanitizePrimaryCopy((plainQualification(layer) ? plainQualification(layer) + " " : "") + "Il colore descrive l'intero comune, non singoli edifici o particelle.");
      model.secondaryMeta = "Livello " + (layer.short_label || layer.label || "");
      model.mapLocationLabel = coverageAreaLabel(layer) || "Italia";
      return finish();
    }

    if (isPointVizLayer(layer)) {
      const countText = dashboardPointCountText(layer, runtime);
      const noun = clusterNoun();
      let parameter = "";
      let unit = "";
      if (layer.kind === "air_eea_observations" || layer.kind === "air_station_series") {
        const pollutant = activePollutant(layer, runtime) || {};
        parameter = String(pollutant.label || pollutant.name || state.param || "");
        unit = pollutant.unit || "";
      } else if (layer.kind === "water_sampling_points") {
        const param = activeWaterParameter(layer, runtime);
        parameter = param ? String(param.label || param.id || "") : String(state.param || "");
        unit = param && param.unit ? String(param.unit) : (layer.unit || "");
      } else if (layer.kind === "station_variables") {
        parameter = prettySubstanceLabel(currentSubstance()) + " · " + STATION_COUNT_NOTE;
      } else if (layer.kind === "mosaico_points") {
        parameter = "Procedimenti amministrativi · conteggi di record";
      }
      model.kicker = (sanitizePrimaryCopy(category) || "Italia") + " · " + (sanitizePrimaryCopy(layer.short_label || layer.label || "") || "Livello");
      model.title = sanitizePrimaryCopy(layer.short_label || layer.label || "CosaCiCirconda.it") || "CosaCiCirconda.it";
      model.value = countText ? (countText + " " + noun + " sulla mappa") : (parameter || period || coverageAreaLabel(layer) || "Italia");
      model.location = coverageAreaLabel(layer) || "Italia";
      model.dateLine = period;
      model.parameter = parameter + (unit ? " · " + prettyUnit(unit) : "");
      model.qualification = sanitizePrimaryCopy((plainQualification(layer) ? plainQualification(layer) + " " : "") + (state.vizMode === "coverage" ? COVERAGE_NOTE : "")).trim();
      model.secondaryMeta = dedupeMetaTokens([
        countText ? countText + " " + noun : "",
        "Livello " + (layer.short_label || layer.label || ""),
      ]).join(" · ");
      model.mapLocationLabel = coverageAreaLabel(layer) || "Italia";
      return finish();
    }

    if (layer.kind === "terms_index") {
      model.kicker = sanitizePrimaryCopy(category) || "Indice";
      model.title = sanitizePrimaryCopy(layer.short_label || layer.label || "Indice termini") || "Indice termini";
      model.value = NO_GEO_BANNER;
      model.location = coverageAreaLabel(layer) || "Italia";
      model.qualification = sanitizePrimaryCopy(NO_GEO_BANNER + ". " + (layer.caveat ? String(layer.caveat) : ""));
      model.mapLocationLabel = coverageAreaLabel(layer) || "Italia";
      return finish();
    }
    if (isUnavailableLayer(layer)) {
      model.kicker = sanitizePrimaryCopy(category) || "CosaCiCirconda.it";
      model.title = sanitizePrimaryCopy(layer.label || layer.short_label || "Dati non disponibili") || "Dati non disponibili";
      model.value = "Dati non disponibili in questa versione";
      model.location = coverageAreaLabel(layer) || "Italia";
      model.qualification = "Dati non disponibili in questa versione. La mappa mostra la mappa di base.";
      model.mapLocationLabel = coverageAreaLabel(layer) || "Italia";
      return finish();
    }
    return finish();
  }

  function renderShareModal() {
    const renderSeq = ++shareRenderSeq;
    const layer = getDisplayLayer(state.layer);
    const runtime = layerRuntime.get(state.layer);
    const url = buildShareUrl();
    dom.shareUrl.value = url;
    syncShareLinkNote();
    const model = buildShareModel(layer, runtime);
    const titleText = sanitizePrimaryCopy(model.title) || "CosaCiCirconda.it";
    const subtitleText = sanitizePrimaryCopy([model.kicker, model.location, model.dateLine].filter(Boolean).join(" · "));
    const selectorText = sanitizePrimaryCopy(model.parameter || buildSelectorSummary(layer));
    const metricText = sanitizePrimaryCopy(model.value || buildShareMetric(layer));
    dom.shareCardTitle.textContent = titleText;
    dom.shareCardSubtitle.textContent = subtitleText;
    dom.shareCardSelectors.textContent = selectorText;
    dom.shareCardSelectors.hidden = !selectorText;
    dom.shareCardMetric.textContent = metricText;
    dom.shareCardMetric.hidden = !metricText;
    dom.shareCardLayer.textContent = model.layerLabel || "—";
    dom.shareCardPeriod.textContent = model.period || "—";
    dom.shareCardSource.textContent = model.source || "—";
    const qualificationText = sanitizePrimaryCopy(model.qualification || "");
    const uncertaintyText = sanitizePrimaryCopy(model.uncertainty || "");
    const caveatText = sanitizePrimaryCopy([qualificationText, uncertaintyText].filter(Boolean).join(" ")) || model.caveat || "Dati dichiarati dalle fonti; nessuna valutazione di rischio.";
    dom.shareCardCaveat.textContent = caveatText;
    dom.shareCardDisclaimer.textContent = "Dati interni di prova, non pubblicabili. Nessun punteggio composito né valutazione di rischio.";
    shareCardRendered = null;
    if (dom.shareImage) {
      dom.shareImage.hidden = true;
      dom.shareImage.removeAttribute("src");
      dom.shareImage.alt = "";
    }
    const shareLib = window.TerraShareCard;
    const localNoteText = configuredPublicBase ? PUBLIC_CARD_NOTE : "Anteprima locale — non pubblicabile";
    const altPrefix = configuredPublicBase ? "Anteprima interna della scheda: " : "Anteprima locale della scheda: ";
    if (shareLib && typeof shareLib.renderShareCard === "function") {
      try {
        const rendered = shareLib.renderShareCard({
          mapCanvas: state.mapAvailable && map && mapReady ? map.getCanvas() : null,
          fallbackCanvas: fallbackCanvas,
          palette: window.TerraCartography && typeof window.TerraCartography.getMapPalette === "function" ? window.TerraCartography.getMapPalette(resolvedTheme(), currentStyleName()) : null,
          kicker: model.kicker,
          title: titleText,
          value: metricText,
          location: sanitizePrimaryCopy(model.location),
          dateLine: model.dateLine,
          parameter: selectorText,
          source: model.source,
          qualification: qualificationText,
          uncertainty: uncertaintyText,
          secondaryMeta: sanitizePrimaryCopy(model.secondaryMeta),
          layerLabel: model.layerLabel,
          period: model.period,
          caveat: sanitizePrimaryCopy(model.caveat || qualificationText),
          mapAttribution: model.mapAttribution || activeAttributionText(),
          mapLocationLabel: model.mapLocationLabel,
          internalBadge: INTERNAL_BADGE,
          localNote: localNoteText,
        });
        shareCardRendered = rendered;
        if (rendered && rendered.dataUrl && dom.shareImage) {
          dom.shareImage.src = rendered.dataUrl;
          const altBits = [titleText, metricText, model.location, model.dateLine].filter(Boolean);
          dom.shareImage.alt = altPrefix + sanitizePrimaryCopy(altBits.join(" · "));
          dom.shareImage.hidden = false;
        }
      } catch (err) {
        shareCardRendered = null;
      }
    }
    const hasRendered = !!(shareCardRendered && shareCardRendered.dataUrl);
    dom.shareCard.classList.toggle("share-card--rendered", hasRendered);
    dom.shareCard.classList.toggle("share-card--no-image", !dom.shareImage || dom.shareImage.hidden);
    if (dom.shareDownload) dom.shareDownload.disabled = !(shareLib && typeof shareLib.downloadDataUrl === "function");
    dom.shareCopy.classList.remove("is-copied");
    const copyLabel = dom.shareCopy.querySelector("span");
    if (copyLabel) copyLabel.textContent = "Copia link";
    dom.shareNative.hidden = !(typeof navigator.share === "function");
    const symbolDrawn = !!(shareCardRendered && shareCardRendered.symbolDrawn);
    if (
      !symbolDrawn &&
      shareSymbolReady === null &&
      shareLib &&
      typeof shareLib.renderShareCard === "function" &&
      typeof shareLib.whenSymbolReady === "function"
    ) {
      let readyPromise = null;
      try {
        readyPromise = shareLib.whenSymbolReady();
      } catch (err) {
        readyPromise = null;
        shareSymbolReady = false;
      }
      if (readyPromise && typeof readyPromise.then === "function") {
        Promise.resolve(readyPromise).then(function (ready) {
          shareSymbolReady = !!ready;
          if (!ready) return;
          if (activeModal !== "share") return;
          if (renderSeq !== shareRenderSeq) return;
          if (shareCardRendered && shareCardRendered.symbolDrawn) return;
          renderShareModal();
        }).catch(function () {
          shareSymbolReady = false;
        });
      }
    }
  }

  async function downloadShareCardImage() {
    const shareLib = window.TerraShareCard;
    if (!shareLib || typeof shareLib.downloadDataUrl !== "function") {
      showToast("Immagine non disponibile in questa vista");
      return;
    }
    if (typeof shareLib.whenSymbolReady === "function") {
      try {
        const ready = await shareLib.whenSymbolReady();
        shareSymbolReady = !!ready;
      } catch (err) {
        shareSymbolReady = false;
      }
    }
    const cachedHasSymbol = !!(shareCardRendered && shareCardRendered.symbolDrawn);
    if (!shareCardRendered || !shareCardRendered.dataUrl || !cachedHasSymbol) {
      renderShareModal();
    }
    if (shareCardRendered && shareCardRendered.dataUrl) {
      const ok = shareLib.downloadDataUrl(shareCardRendered.dataUrl, "cosacicirconda-anteprima.png");
      showToast(ok ? "Immagine della vista scaricata" : "Download non riuscito: riprova");
    } else {
      showToast("Immagine non disponibile in questa vista");
    }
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
      showToast(configuredPublicBase ? "Link dell'anteprima interna copiato negli appunti (dati non pubblicabili)" : "Link locale copiato negli appunti (valido solo su questa istanza)");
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
    const layer = getDisplayLayer(state.layer);
    const titleText = dom.shareCardTitle.textContent || BRAND_NAME;
    const source = layer ? (layer.source_short || layer.source || "") : "";
    const text = BRAND_NAME + " — " + titleText + (source ? " · " + source : "") + " · " + BRAND_ATTRIBUTION;
    try {
      await navigator.share({ title: titleText + " · " + BRAND_NAME, text: text, url: url });
    } catch (err) {
      if (err && err.name === "AbortError") return;
      showToast("Condivisione non disponibile su questo dispositivo");
    }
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
    let layerId = null;
    for (const id of Object.keys(meta.layers || {})) {
      const l = meta.layers[id];
      if (l && l.category === categoryId && l.kind === "terms_index") { layerId = id; break; }
    }
    if (!layerId && cat.default_layer && meta.layers[cat.default_layer] && meta.layers[cat.default_layer].kind === "terms_index") layerId = cat.default_layer;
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
      else activateLayer(meta.layers["aria-stazioni"] ? "aria-stazioni" : "aria-eea", { sheet: "close" });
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
      activateLayer(meta.layers["aria-variabili"] ? "aria-variabili" : (meta.layers["aria-stazioni"] ? "aria-stazioni" : "aria-eea"), { sheet: options.sheet || "close" });
      return;
    }
    if (changed) {
      if (state.mapAvailable && map && mapReady) {
        applyStationsToMap(layer);
        updateSelectionFilters();
      } else {
        renderFallbackMap();
      }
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
      showToast("Sostanza non disponibile sulla mappa");
      return;
    }
    state.substance = found.id;
    if (meta.layers["aria-variabili"]) activateLayer("aria-variabili", { sheet: "close" });
    else if (meta.layers["aria-stazioni"]) activateLayer("aria-stazioni", { sheet: "close" });
    else activateLayer("aria-eea", { sheet: "close", selectorOverrides: { param: normId(found.id) } });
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
      let muniScore;
      muniScore = -1;
      if (m.norm.indexOf(qn) === 0) muniScore = 0;
      else if (m.code.indexOf(q.replace(/\s+/g, "")) === 0) muniScore = 0;
      else if (m.norm.indexOf(qn) !== -1) muniScore = 1;
      else if (qc.length >= 4 && compactText(m.norm).indexOf(qc) !== -1) muniScore = 2;
      if (muniScore >= 0) scoredMuni.push({ sc: muniScore, m: m });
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
      let subScore = -1;
      for (const h of hay) {
        const hc = compactText(h);
        if (h === qn || (qc.length >= 3 && hc === qc)) { subScore = 0; break; }
        if (h.indexOf(qn) === 0 || (qc.length >= 3 && hc.indexOf(qc) === 0)) { if (subScore < 0 || subScore > 1) subScore = 1; }
        else if (h.indexOf(qn) !== -1 || (qc.length >= 3 && hc.indexOf(qc) !== -1)) { if (subScore < 0) subScore = 2; }
      }
      if (subScore >= 0) subMatches.push({ sc: subScore, item: item });
    }
    subMatches.sort(function (a, b) {
      return a.sc - b.sc || normText(a.item.label).localeCompare(normText(b.item.label), "it");
    });
    for (const hit of subMatches.slice(0, 4)) {
      const item = hit.item;
      let action;
      let sub = "";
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
        let termScore;
        termScore = -1;
        if (entry.rawNorm === qn || entry.rawCompact === qc) termScore = 0;
        else if (entry.rawNorm.indexOf(qn) === 0 || (qc.length >= 3 && entry.rawCompact.indexOf(qc) === 0)) termScore = 1;
        else if (entry.rawNorm.indexOf(qn) !== -1 || entry.haystack.indexOf(qn) !== -1 || (qc.length >= 3 && entry.compactHaystack.indexOf(qc) !== -1)) termScore = 2;
        if (termScore >= 0) termMatches.push({ sc: termScore, entry: entry });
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
    const selector = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';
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
    if (document.body.classList.contains("dashboard-open")) {
      e.preventDefault();
      hideDashboard({ restoreFocus: true });
      return;
    }
    if (isOpenPanel(dom.explorerPanel)) {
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

  function toast(message) {
    showToast(message);
  }

  function enableSheetDrag(panelEl, handleEl, onDismiss, onTap) {
    if (!panelEl || !handleEl) return;
    let active = false;
    let startY = 0;
    let currentY = 0;
    let pointerId = null;
    let moved = false;
    handleEl.addEventListener("pointerdown", function (e) {
      if (!isMobile() || !panelEl.classList.contains("is-open")) return;
      active = true;
      startY = e.clientY;
      currentY = 0;
      moved = false;
      pointerId = e.pointerId;
      panelEl.classList.add("is-dragging");
      try { handleEl.setPointerCapture(pointerId); } catch (err) { /* ignore */ }
    });
    handleEl.addEventListener("pointermove", function (e) {
      if (!active) return;
      currentY = Math.max(0, e.clientY - startY);
      if (currentY > 6) moved = true;
      panelEl.style.transform = "translateY(" + currentY + "px)";
    });
    const finish = function (cancelled) {
      if (!active) return;
      active = false;
      panelEl.classList.remove("is-dragging");
      panelEl.style.transform = "";
      if (!cancelled && moved && currentY > 84) onDismiss();
      else if (!cancelled && !moved && typeof onTap === "function") onTap();
    };
    handleEl.addEventListener("pointerup", function () { finish(false); });
    handleEl.addEventListener("pointercancel", function () { finish(true); });
    handleEl.addEventListener("lostpointercapture", function () { if (active) finish(false); });
    handleEl.addEventListener("keydown", function (e) {
      if (!isMobile() || !panelEl.classList.contains("is-open")) return;
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (typeof onTap === "function") onTap();
      }
    });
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
    const layer = getDisplayLayer(state.layer);
    const geo = isGeographicLayer(layer);
    const isTerms = layer && layer.kind === "terms_index";
    const isUnavailable = isUnavailableLayer(layer);
    const isDashboard = isDashboardLayer(layer);
    const pendingPointRaw = geo && isDynamicPointLayer(layer) ? (h.point !== undefined && h.point !== null && h.point !== "" ? String(h.point) : (h.station !== undefined && h.station !== null && h.station !== "" ? String(h.station) : null)) : null;
    if (pendingPointRaw) {
      state.selectedPointId = pendingPointRaw;
      state.selectedPointLayer = state.layer;
    }
    let sheetMode = "close";
    if (isTerms || isUnavailable) sheetMode = "open";
    else if (isDashboard) sheetMode = "close";
    activateLayer(state.layer, {
      sheet: sheetMode,
      fromHash: true,
      skipHash: true,
      discovery: state.discovery || null,
    });
    if (activeDiscoveryEntry) renderDiscoveryContext(activeDiscoveryEntry);
    else renderDiscoveryContext(null);
    if (state.mapAvailable && map && mapReady) {
      const hasSelectionHash = (h.comune !== undefined && h.comune !== null) || (h.station !== undefined && h.station !== null) || (h.point !== undefined && h.point !== null);
      const hasCameraHash = hasCameraInInitialHash();
      let jumped = false;
      if (hasCameraHash) {
        const lat = Number(h.lat);
        const lng = Number(h.lng);
        const zoom = Number(h.zoom);
        if (Number.isFinite(lat) && Number.isFinite(lng) && Number.isFinite(zoom) && Math.abs(lat) <= 90 && Math.abs(lng) <= 180) {
          map.jumpTo({ center: [lng, lat], zoom: Math.min(14, Math.max(3.4, zoom)) });
          state.mapTouched = true;
          jumped = true;
        }
      }
      if (!jumped && !hasSelectionHash && !isGeographicLayer(layer)) fitItalia({ duration: 0 });
      else if (!jumped && !hasSelectionHash && isChoroplethLayer(layer)) fitItalia({ duration: 0 });
    }
    const muniCode = h.comune !== undefined && h.comune !== null && h.comune !== "" && getLayer("suolo-consumo") ? String(h.comune) : null;
    if (muniCode) {
      ensureMunicipalities().then(function () {
        if (muniByCode.has(muniCode) && isChoroplethLayer(currentLayer())) {
          selectMunicipality(muniCode, { fit: !hasCameraInInitialHash(), instant: true, skipHash: true });
        }
      }).catch(function (err) {
        setAppStatus("Comune del link non caricato: " + (err && err.message ? err.message : "errore") + ".", true);
      });
    }
    const stationCode = !muniCode && h.station !== undefined && h.station !== null && h.station !== "" && isStationsLayer(layer) ? String(h.station) : null;
    if (stationCode) {
      ensureStations().then(function () {
        if (stationByCode.has(stationCode) && isStationsLayer(currentLayer())) {
          selectStation(stationCode, { center: !hasCameraInInitialHash(), instant: true, skipHash: true });
        }
      }).catch(function (err) {
        setAppStatus("Stazione del link non caricata: " + (err && err.message ? err.message : "errore") + ".", true);
      });
    }
    syncHash();
  }

  function handleViewportChange() {
    if (!meta) return;
    if (!isMobile()) {
      dom.searchWrap.classList.remove("is-expanded");
      document.body.classList.remove("search-open");
      dom.searchToggle.setAttribute("aria-expanded", "false");
    }
    syncLayerSheetAria();
    if (!legendUserToggled) setLegendCollapsed(isCompactViewport());
    if (!state.mapAvailable) {
      renderFallbackMap();
    } else if (map && mapReady && !state.mapTouched) {
      const layer = currentLayer();
      if (layer && (isChoroplethLayer(layer) || layer.id === HOME_LAYER || !isGeographicLayer(layer))) fitItalia({ duration: 0 });
    }
    scheduleOverlays();
    if (activeDiscoveryEntry) renderDiscoveryContext(activeDiscoveryEntry);
    window.requestAnimationFrame(syncDiscoveryOverflow);
    if (isMobile()) {
      const layer = currentLayer();
      if (layer && isDashboardLayer(layer) && !document.body.classList.contains("dashboard-open") && !document.body.classList.contains("detail-open")) {
        openDashboard(layer);
      } else if (layer && (layer.kind === "terms_index" || isUnavailableLayer(layer)) && !document.body.classList.contains("sheet-open") && !document.body.classList.contains("detail-open")) {
        openExplorerSheet({ focus: false });
      }
    }
  }

  function onWindowResize() {
    if (!meta) return;
    if (!state.mapAvailable) {
      renderFallbackMap();
    } else if (map && mapReady && !state.mapTouched) {
      const layer = currentLayer();
      if (layer && (isChoroplethLayer(layer) || layer.id === HOME_LAYER)) fitItalia({ duration: 0 });
    }
    scheduleOverlays();
    syncDiscoveryOverflow();
  }

  function handleBrandHome() {
    closeDetail({ restoreFocus: false });
    hideDashboard({ silent: true });
    if (isOpenPanel(dom.explorerPanel)) closeExplorerSheetFromUi({ restoreFocus: false });
    if (state.mapAvailable && map && mapReady) {
      state.mapTouched = false;
      fitItalia({ duration: 500 });
    } else {
      renderFallbackMap();
    }
    syncHash();
  }

  function handleDiscoveryClick(btn) {
    if (!meta) return;
    if (btn.getAttribute("aria-disabled") === "true") {
      showToast("Emissioni industriali: non disponibili in questa versione");
      return;
    }
    const id = btn.dataset.discovery || "";
    const entry = discoveryEntries.find(function (item) { return item.id === id; }) || null;
    if (!entry) return;
    const targetLayer = entry.layer || btn.dataset.targetLayer || "";
    const targetCategory = entry.category || btn.dataset.targetCategory || "";
    if (!targetLayer) return;
    const layer = getLayer(targetLayer);
    const rawOverrides = normalizeDiscoverySelectors(entry.selectors);
    const overrides = {};
    for (const key of Object.keys(rawOverrides)) {
      if (["param", "time", "date", "year", "matrix", "status", "uncertainty"].indexOf(key) !== -1) overrides[key] = String(rawOverrides[key]);
    }
    if (layer) {
      if (targetLayer === "aria-eea") {
        if (!overrides.param) overrides.param = "no2";
        if (!overrides.time) overrides.time = layer.default_time || "2024-01-15T12:00:00";
      }
      if (layer.kind === "air_station_series" && !overrides.date) {
        const dateSel = selectorDef(layer, "date");
        const latestDate = dateSel && dateSel.max ? String(dateSel.max) : (layer.default_date || selectorDefault(layer, "date"));
        if (latestDate) overrides.date = latestDate;
      }
    }
    activateLayer(targetLayer, {
      category: targetCategory,
      resetSelectors: true,
      selectorOverrides: Object.keys(overrides).length ? overrides : null,
      sheet: "auto",
      fit: true,
      discovery: entry.id,
    });
    renderDiscoveryContext(entry);
    if (isCompactViewport()) {
      legendUserToggled = false;
      setLegendCollapsed(true);
    }
    syncDiscoveryStrip();
    syncHash();
  }

  /* ------------------------------------------------------------------ */
  /* Event binding                                                       */
  /* ------------------------------------------------------------------ */

  function bindStaticEvents() {
    dom.brandHome.addEventListener("click", handleBrandHome);

    const skipLink = document.getElementById("skip-link");
    if (skipLink) {
      skipLink.addEventListener("click", function (e) {
        e.preventDefault();
        const firstCat = dom.categoryStripInner ? dom.categoryStripInner.querySelector(".cat-pill.is-active") || dom.categoryStripInner.querySelector(".cat-pill") : null;
        if (firstCat) firstCat.focus();
      });
    }

    if (dom.discoveryStripInner) {
      dom.discoveryStripInner.addEventListener("click", function (e) {
        const btn = e.target && e.target.closest ? e.target.closest("[data-discovery]") : null;
        if (!btn) return;
        handleDiscoveryClick(btn);
      });
      dom.discoveryStripInner.addEventListener("scroll", syncDiscoveryOverflow, { passive: true });
    }
    if (dom.discoveryContextClose) {
      dom.discoveryContextClose.addEventListener("click", function () {
        renderDiscoveryContext(null);
        syncDiscoveryStrip();
        syncHash();
      });
    }
    if (dom.themeToggle) dom.themeToggle.addEventListener("click", toggleTheme);
    if (dom.styleSelect) dom.styleSelect.addEventListener("change", function () { setStyleName(dom.styleSelect.value); });
    if (dom.filterDetails) {
      dom.filterDetails.addEventListener("toggle", function () {
        dom.filterDetails.dataset.userToggled = "true";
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
      const query = dom.searchInput.value;
      performSearch(query);
      if (query.trim() && !municipalitiesGeo) {
        ensureMunicipalities().then(function () {
          if (dom.searchInput && dom.searchInput.value === query) performSearch(query);
        }).catch(function (err) {
          setAppStatus("Impossibile caricare l'elenco dei comuni: " + (err && err.message ? err.message : "errore") + ". La ricerca delle sostanze resta disponibile.", true);
        });
      }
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
      toggleLayerSheet();
    });
    if (dom.legendLayers) {
      dom.legendLayers.addEventListener("click", function () {
        toggleLayerSheet();
      });
    }
    if (dom.openDashboardBtn) {
      dom.openDashboardBtn.addEventListener("click", function () {
        const layer = currentLayer();
        if (!layer || !isDashboardLayer(layer)) return;
        if (isMobile() && document.body.classList.contains("sheet-open")) hideExplorerSheet();
        openDashboard(layer);
        const seq = ++applySeq;
        loadDashboardForLayer(layer, state.layer, seq);
      });
    }
    if (dom.dashboardClose) {
      dom.dashboardClose.addEventListener("click", function () { hideDashboard({ restoreFocus: true }); });
    }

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
    if (dom.shareDownload) {
      dom.shareDownload.addEventListener("click", function () {
        downloadShareCardImage().catch(function () {
          showToast("Immagine non disponibile in questa vista");
        });
      });
    }
    dom.shareUrl.addEventListener("focus", function () { dom.shareUrl.select(); });

    document.addEventListener("keydown", handleGlobalKeydown);

    if (mqMobile) {
      if (typeof mqMobile.addEventListener === "function") mqMobile.addEventListener("change", handleViewportChange);
      else if (typeof mqMobile.addListener === "function") mqMobile.addListener(handleViewportChange);
    }
    if (mqDark) {
      const onDarkChange = function () {
        if (activeThemePreference !== "auto") return;
        applyMapThemeColors();
        syncThemeControls();
        refreshThematicForTheme();
        syncHash();
      };
      if (typeof mqDark.addEventListener === "function") mqDark.addEventListener("change", onDarkChange);
      else if (typeof mqDark.addListener === "function") mqDark.addListener(onDarkChange);
    }

    let resizeTimer = null;
    window.addEventListener("resize", function () {
      window.clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(onWindowResize, 140);
    });

    enableSheetDrag(dom.explorerPanel, dom.panelGrab, function () {
      closeExplorerSheetFromUi({ restoreFocus: true });
    }, function () {
      const collapsed = dom.explorerPanel.classList.toggle("is-collapsed");
      if (dom.panelGrab) dom.panelGrab.setAttribute("aria-expanded", collapsed ? "false" : "true");
    });
    enableSheetDrag(dom.detailPanel, dom.detailGrab, function () {
      closeDetail({ restoreFocus: true });
    }, function () {
      closeDetail({ restoreFocus: true });
    });
    enableSheetDrag(dom.dashboardPanel, dom.dashboardGrab, function () {
      hideDashboard({ restoreFocus: true });
    }, function () {
      const collapsed = dom.dashboardPanel.classList.toggle("is-collapsed");
      if (dom.dashboardGrab) dom.dashboardGrab.setAttribute("aria-expanded", collapsed ? "false" : "true");
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
