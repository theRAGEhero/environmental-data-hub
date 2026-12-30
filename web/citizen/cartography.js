"use strict";

/* Terra Italia — multiscale local cartography.
   Optional Protomaps PMTiles vector basemap served from the same local
   origin, with Natural Earth vectors/relief as fallback. No external
   requests, glyphs, sprites or remote tiles. */

(function () {
  /* ------------------------------------------------------------------ */
  /* Constants + palettes                                                */
  /* ------------------------------------------------------------------ */

  const ITALY_BOUNDS = [[6.5, 35.4], [18.7, 47.1]];
  const EUROPE_BOUNDS = [[-16, 26], [42, 67]];
  // MapLibre image source corner order: top-left, top-right, bottom-right, bottom-left.
  // terrain.jpg is pre-warped to Web Mercator over lon [-15,41], lat [27,66].
  const BASEMAP_TERRAIN_BOUNDS = [[-15, 66], [41, 66], [41, 27], [-15, 27]];
  const TERRAIN_URL = "/data/basemap/terrain.jpg";

  const BASEMAP_ATTRIBUTION_NE = "Natural Earth (pubblico dominio) — naturalearthdata.com";
  const ATTRIBUTION_SHORT_NE = "Natural Earth (pubblico dominio) · Dati locali";
  const PMTILES_SOURCE_ATTRIBUTION = "© OpenStreetMap contributors · Protomaps";
  const ATTRIBUTION_PMTILES = "© OpenStreetMap contributors · Protomaps · Etichette Natural Earth (pubblico dominio) · Dati locali";

  const PMTILES_SOURCE_ID = "basemap-pmtiles";
  const PMTILES_PATH = "/data/basemap/italy.pmtiles";

  const NE_TERRAIN_ID = "basemap-terrain";
  const NE_COUNTRIES_SOURCE = "basemap-countries";
  const NE_RIVERS_SOURCE = "basemap-rivers";
  const NE_LAKES_SOURCE = "basemap-lakes";
  const NE_REGIONS_SOURCE = "basemap-regions";

  const PALETTES = {
    light: {
      atlas: {
        sea: "#d7e7e8",
        land: "#f5f1e6",
        landuse: "#e9ecd9",
        park: "#dce6cf",
        urban: "#ece5d8",
        water: "#b9d6d9",
        waterLine: "#7fabb3",
        boundaryCountry: "rgba(19, 51, 43, 0.34)",
        boundaryRegion: "rgba(19, 51, 43, 0.20)",
        roadCasing: "#d9d2c2",
        roadFill: "#fffdf7",
        roadMajor: "#f7efe0",
        roadMinor: "#fffdf8",
        path: "#d8c8ad",
        rail: "#c4bcae",
        building: "#e8e0d1",
        reliefOpacity: 0.96,
        clusterFill: "#2c6a5a",
        clusterStroke: "#fffdf8",
        clusterText: "#fffdf8",
        accent: "#bf4d33",
        green: "#1c5c49",
        ink: "#13332b",
        muted: "#4d635c",
        missing: "#d8d4c8",
        referral: "#aebcd6",
        none: "#ebe7dc",
        noValueFill: "#faf7f0",
        noValueStroke: "#74847e",
        fallbackStation: "#9aa8a2",
        border: "rgba(26, 62, 53, 0.34)",
        hoverLine: "#15302a",
        selectedLine: "#bf4d33",
        sentinel: "#98a39f",
        missingPoint: "#c6cec9",
        outline: "#ffffff",
        uncertaintyRing: "#c47a2b",
        mosaicoConventionalRing: "#c47a2b",
        mosaicoOutsideRing: "#6f4bb0",
        waterBelowLoq: "#d99a4e",
        waterNotDetermined: "#8a9691",
        waterOtherText: "#8b6bb8",
        waterNoSample: "#d8d4c8",
        waterMissing: "#b7c0bc",
      },
      contrast: {
        sea: "#233a4b",
        land: "#f8f6ef",
        landuse: "#eef2e6",
        park: "#d9e7c8",
        urban: "#f0eadf",
        water: "#86b8cf",
        waterLine: "#3f7e99",
        boundaryCountry: "#0e1c26",
        boundaryRegion: "rgba(14, 28, 38, 0.55)",
        roadCasing: "#c9d1d6",
        roadFill: "#ffffff",
        roadMajor: "#f2f6f8",
        roadMinor: "#ffffff",
        path: "#c0ccd2",
        rail: "#aab6bd",
        building: "#e4e1d7",
        reliefOpacity: 0.82,
        clusterFill: "#123d5a",
        clusterStroke: "#ffffff",
        clusterText: "#ffffff",
        accent: "#c43d1e",
        green: "#0d5d44",
        ink: "#0b1a24",
        muted: "#3b4d59",
        missing: "#d3d8d4",
        referral: "#8da6cf",
        none: "#e7eceb",
        noValueFill: "#ffffff",
        noValueStroke: "#435663",
        fallbackStation: "#5c7a86",
        border: "#0d2735",
        hoverLine: "#071823",
        selectedLine: "#c43d1e",
        sentinel: "#6f858c",
        missingPoint: "#9fb0b7",
        outline: "#ffffff",
        uncertaintyRing: "#c25a00",
        mosaicoConventionalRing: "#c25a00",
        mosaicoOutsideRing: "#5b2ea6",
        waterBelowLoq: "#d97b00",
        waterNotDetermined: "#5d6d78",
        waterOtherText: "#6b46b8",
        waterNoSample: "#c9d2d5",
        waterMissing: "#93a4ab",
      },
    },
    dark: {
      atlas: {
        sea: "#0d2528",
        land: "#1b3834",
        landuse: "#22423c",
        park: "#2a4a3c",
        urban: "#2c3e38",
        water: "#16414a",
        waterLine: "#4f8f9c",
        boundaryCountry: "rgba(232, 243, 236, 0.42)",
        boundaryRegion: "rgba(232, 243, 236, 0.24)",
        roadCasing: "#0f2422",
        roadFill: "#b9c9bf",
        roadMajor: "#93a89e",
        roadMinor: "#7e938a",
        path: "#6e8178",
        rail: "#56665e",
        building: "#2c463f",
        reliefOpacity: 0.62,
        clusterFill: "#8fc7b4",
        clusterStroke: "#0d2528",
        clusterText: "#0d2528",
        accent: "#f08c62",
        green: "#7cc4a8",
        ink: "#eef4ef",
        muted: "#b6c8c0",
        missing: "#3a4d47",
        referral: "#55698a",
        none: "#263b37",
        noValueFill: "#223a35",
        noValueStroke: "#9bb0a7",
        fallbackStation: "#7d9891",
        border: "rgba(232, 243, 236, 0.26)",
        hoverLine: "#f2fbf6",
        selectedLine: "#f08c62",
        sentinel: "#7d8f88",
        missingPoint: "#5e736c",
        outline: "#0d2528",
        uncertaintyRing: "#e5a24a",
        mosaicoConventionalRing: "#e5a24a",
        mosaicoOutsideRing: "#b79bea",
        waterBelowLoq: "#e5a24a",
        waterNotDetermined: "#a7b3bc",
        waterOtherText: "#b79bea",
        waterNoSample: "#465d57",
        waterMissing: "#6d817b",
      },
      contrast: {
        sea: "#06121b",
        land: "#172633",
        landuse: "#1d3340",
        park: "#204038",
        urban: "#243443",
        water: "#0d3a52",
        waterLine: "#3f95bd",
        boundaryCountry: "rgba(232, 244, 255, 0.65)",
        boundaryRegion: "rgba(232, 244, 255, 0.38)",
        roadCasing: "#040c12",
        roadFill: "#d9e7f1",
        roadMajor: "#b5cad9",
        roadMinor: "#96adbe",
        path: "#70879a",
        rail: "#5a6f80",
        building: "#24394a",
        reliefOpacity: 0.56,
        clusterFill: "#69c6e8",
        clusterStroke: "#06121b",
        clusterText: "#06121b",
        accent: "#ff8a5c",
        green: "#58d1a3",
        ink: "#f2f7fb",
        muted: "#aebfcc",
        missing: "#2c3e4b",
        referral: "#4d6a9a",
        none: "#1c2c38",
        noValueFill: "#12222e",
        noValueStroke: "#9fb8c8",
        fallbackStation: "#6f93a4",
        border: "rgba(232, 244, 255, 0.34)",
        hoverLine: "#ffffff",
        selectedLine: "#ff8a5c",
        sentinel: "#7b93a0",
        missingPoint: "#536c7a",
        outline: "#06121b",
        uncertaintyRing: "#ffc266",
        mosaicoConventionalRing: "#ffc266",
        mosaicoOutsideRing: "#c4a0ff",
        waterBelowLoq: "#ffc266",
        waterNotDetermined: "#a9bcc9",
        waterOtherText: "#c4a0ff",
        waterNoSample: "#3b5261",
        waterMissing: "#627b8b",
      },
    },
  };

  function resolvePalette(theme, styleName) {
    const t = theme === "dark" ? "dark" : "light";
    const s = styleName === "contrast" ? "contrast" : "atlas";
    return PALETTES[t][s];
  }

  function getMapPalette(theme, styleName) {
    const p = resolvePalette(theme, styleName);
    const out = {};
    for (const key of Object.keys(p)) out[key] = p[key];
    return out;
  }

  /* ------------------------------------------------------------------ */
  /* PMTiles protocol + vector basemap                                   */
  /* ------------------------------------------------------------------ */

  let pmtilesProtocol = null;

  function registerPmtilesProtocol() {
    if (!window.pmtiles || !window.maplibregl || typeof window.maplibregl.addProtocol !== "function") return false;
    if (pmtilesProtocol) return true;
    try {
      pmtilesProtocol = new window.pmtiles.Protocol();
      window.maplibregl.addProtocol("pmtiles", pmtilesProtocol.tile);
      return true;
    } catch (err) {
      console.warn("Protocollo PMTiles non disponibile", err);
      pmtilesProtocol = null;
      return false;
    }
  }

  function preparePmtiles(basemapSources) {
    const meta = basemapSources && typeof basemapSources === "object" ? basemapSources.pmtiles : null;
    if (!meta || typeof meta !== "object") return null;
    if (meta.available === false) return null;
    if (!registerPmtilesProtocol()) return null;
    const origin = window.location && window.location.origin ? String(window.location.origin) : "";
    const url = origin + PMTILES_PATH;
    const attribution = meta.attribution ? String(meta.attribution) : PMTILES_SOURCE_ATTRIBUTION;
    return {
      url: url,
      sourceUrl: "pmtiles://" + url,
      maxzoom: 13,
      attribution: attribution,
      meta: meta,
    };
  }

  function buildPmtilesSource(config) {
    return {
      type: "vector",
      url: config.sourceUrl,
      maxzoom: config.maxzoom || 13,
      attribution: config.attribution || PMTILES_SOURCE_ATTRIBUTION,
    };
  }

  function buildPmtilesLayers(p) {
    const roadsBase = {
      "line-cap": "round",
      "line-join": "round",
    };
    return [
      {
        id: "basemap-pmtiles-earth",
        type: "fill",
        source: PMTILES_SOURCE_ID,
        "source-layer": "earth",
        paint: { "fill-color": p.land, "fill-opacity": 1 },
      },
      {
        id: "basemap-pmtiles-landuse",
        type: "fill",
        source: PMTILES_SOURCE_ID,
        "source-layer": "landuse",
        paint: {
          "fill-color": ["match", ["get", "kind"], ["park", "wood", "grass", "forest", "garden", "nature_reserve", "scrub"], p.park, ["residential", "commercial", "industrial", "urban", "suburb", "retail"], p.urban, p.landuse],
          "fill-opacity": ["interpolate", ["linear"], ["zoom"], 5, 0.32, 11, 0.72],
        },
      },
      {
        id: "basemap-pmtiles-natural",
        type: "fill",
        source: PMTILES_SOURCE_ID,
        "source-layer": "natural",
        paint: {
          "fill-color": ["match", ["get", "kind"], ["wood", "forest", "grassland", "scrub", "wetland", "heath"], p.park, p.landuse],
          "fill-opacity": ["interpolate", ["linear"], ["zoom"], 5, 0.28, 11, 0.66],
        },
      },
      {
        id: "basemap-pmtiles-water",
        type: "fill",
        source: PMTILES_SOURCE_ID,
        "source-layer": "water",
        paint: { "fill-color": p.water, "fill-opacity": 0.96 },
      },
      {
        id: "basemap-pmtiles-water-line",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "water",
        paint: {
          "line-color": p.waterLine,
          "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.35, 12, 1.15],
          "line-opacity": 0.72,
        },
      },
      {
        id: "basemap-pmtiles-rivers",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "physical_line",
        filter: ["match", ["get", "kind"], ["river", "stream", "canal", "drain"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.waterLine,
          "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.35, 10, 1.0, 13, 2.2],
          "line-opacity": ["interpolate", ["linear"], ["zoom"], 6, 0.32, 10, 0.7],
        },
      },
      {
        id: "basemap-pmtiles-boundaries-country",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "boundaries",
        filter: ["match", ["get", "kind"], ["country"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.boundaryCountry,
          "line-width": ["interpolate", ["linear"], ["zoom"], 3, 0.5, 7, 1.0, 12, 1.6],
        },
      },
      {
        id: "basemap-pmtiles-boundaries-region",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "boundaries",
        filter: ["match", ["get", "kind"], ["region", "state", "province"], true, false],
        minzoom: 5,
        layout: roadsBase,
        paint: {
          "line-color": p.boundaryRegion,
          "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.4, 10, 1.0, 13, 1.4],
        },
      },
      {
        id: "basemap-pmtiles-road-highway-casing",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 5,
        filter: ["match", ["get", "kind"], ["highway"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.roadCasing,
          "line-width": ["interpolate", ["linear"], ["zoom"], 5, 1.4, 10, 4.0, 13, 8.0],
        },
      },
      {
        id: "basemap-pmtiles-road-highway",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 5,
        filter: ["match", ["get", "kind"], ["highway"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.roadFill,
          "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.8, 10, 2.4, 13, 5.0],
        },
      },
      {
        id: "basemap-pmtiles-road-major-casing",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 7,
        filter: ["match", ["get", "kind"], ["major_road"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.roadCasing,
          "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.8, 11, 2.6, 13, 4.8],
        },
      },
      {
        id: "basemap-pmtiles-road-major",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 7,
        filter: ["match", ["get", "kind"], ["major_road"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.roadMajor,
          "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.45, 11, 1.6, 13, 3.2],
        },
      },
      {
        id: "basemap-pmtiles-road-minor",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 9.5,
        filter: ["match", ["get", "kind"], ["minor_road"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.roadMinor,
          "line-width": ["interpolate", ["linear"], ["zoom"], 9.5, 0.35, 12, 1.0, 13, 1.8],
          "line-opacity": 0.9,
        },
      },
      {
        id: "basemap-pmtiles-road-path",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 11,
        filter: ["match", ["get", "kind"], ["path"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.path,
          "line-width": ["interpolate", ["linear"], ["zoom"], 11, 0.4, 13, 1.1],
          "line-dasharray": [2, 2],
          "line-opacity": 0.8,
        },
      },
      {
        id: "basemap-pmtiles-road-rail",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 9,
        filter: ["match", ["get", "kind"], ["rail"], true, false],
        layout: roadsBase,
        paint: {
          "line-color": p.rail,
          "line-width": ["interpolate", ["linear"], ["zoom"], 9, 0.5, 13, 1.4],
          "line-opacity": 0.8,
        },
      },
      {
        id: "basemap-pmtiles-road-bridges",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 11,
        filter: ["all", ["==", ["get", "bridge"], true], ["match", ["get", "kind"], ["highway", "major_road"], true, false]],
        layout: roadsBase,
        paint: {
          "line-color": p.roadCasing,
          "line-width": ["interpolate", ["linear"], ["zoom"], 11, 2.2, 13, 5.2],
          "line-opacity": 0.85,
        },
      },
      {
        id: "basemap-pmtiles-road-tunnels",
        type: "line",
        source: PMTILES_SOURCE_ID,
        "source-layer": "roads",
        minzoom: 11,
        filter: ["all", ["==", ["get", "tunnel"], true], ["match", ["get", "kind"], ["highway", "major_road"], true, false]],
        layout: roadsBase,
        paint: {
          "line-color": p.roadMinor,
          "line-width": ["interpolate", ["linear"], ["zoom"], 11, 1.4, 13, 3.2],
          "line-opacity": 0.55,
          "line-dasharray": [2, 1.5],
        },
      },
      {
        id: "basemap-pmtiles-buildings",
        type: "fill",
        source: PMTILES_SOURCE_ID,
        "source-layer": "buildings",
        minzoom: 13,
        paint: {
          "fill-color": p.building,
          "fill-opacity": 0.85,
        },
      },
    ];
  }

  function buildBackgroundLayer(p) {
    return {
      id: "background",
      type: "background",
      paint: { "background-color": p.sea },
    };
  }

  function buildInitialBasemapLayers(palette, pmtilesConfig) {
    const layers = [buildBackgroundLayer(palette)];
    if (pmtilesConfig) {
      const pmLayers = buildPmtilesLayers(palette);
      for (const layer of pmLayers) layers.push(layer);
    }
    return layers;
  }

  function buildNaturalEarthLayers(p) {
    return [
      {
        id: "basemap-terrain",
        type: "raster",
        source: NE_TERRAIN_ID,
        paint: { "raster-opacity": p.reliefOpacity, "raster-fade-duration": 0 },
      },
      {
        id: "basemap-countries-line",
        type: "line",
        source: NE_COUNTRIES_SOURCE,
        layout: { "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": p.boundaryCountry,
          "line-width": ["interpolate", ["linear"], ["zoom"], 3, 0.35, 6, 0.7, 9, 1.1],
        },
      },
      {
        id: "basemap-rivers-line",
        type: "line",
        source: NE_RIVERS_SOURCE,
        layout: { "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": p.waterLine,
          "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.3, 7, 0.7, 10, 1.5],
          "line-opacity": 0.55,
        },
      },
      {
        id: "basemap-lakes-fill",
        type: "fill",
        source: NE_LAKES_SOURCE,
        paint: { "fill-color": p.water, "fill-opacity": 0.72 },
      },
      {
        id: "basemap-lakes-line",
        type: "line",
        source: NE_LAKES_SOURCE,
        layout: { "line-join": "round" },
        paint: { "line-color": p.waterLine, "line-width": 0.5, "line-opacity": 0.6 },
      },
      {
        id: "basemap-regions-line",
        type: "line",
        source: NE_REGIONS_SOURCE,
        minzoom: 5.2,
        layout: { "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": p.boundaryRegion,
          "line-width": ["interpolate", ["linear"], ["zoom"], 5.2, 0.45, 8, 0.8, 11, 1.15],
        },
      },
    ];
  }

  function addLayerBefore(mapInstance, layerDef, beforeId) {
    if (!mapInstance || !mapInstance.getStyle || mapInstance.getLayer(layerDef.id)) return;
    if (beforeId && mapInstance.getLayer(beforeId)) mapInstance.addLayer(layerDef, beforeId);
    else mapInstance.addLayer(layerDef);
  }

  function addSourceIfMissing(mapInstance, sourceId, sourceDef) {
    if (!mapInstance || mapInstance.getSource(sourceId)) return false;
    try {
      mapInstance.addSource(sourceId, sourceDef);
      return true;
    } catch (err) {
      console.warn("Sorgente basemap non aggiunta", sourceId, err);
      return false;
    }
  }

  function installNaturalEarth(mapInstance, data, opts) {
    if (!mapInstance) return;
    const options = opts || {};
    const p = resolvePalette(options.theme, options.styleName);
    const beforeId = options.beforeId || null;
    const payload = data || {};
    try {
      addSourceIfMissing(mapInstance, NE_TERRAIN_ID, {
        type: "image",
        url: options.terrainUrl || TERRAIN_URL,
        coordinates: BASEMAP_TERRAIN_BOUNDS,
      });
      if (payload.countries && Array.isArray(payload.countries.features)) {
        addSourceIfMissing(mapInstance, NE_COUNTRIES_SOURCE, { type: "geojson", data: payload.countries });
      }
      if (payload.rivers && Array.isArray(payload.rivers.features)) {
        addSourceIfMissing(mapInstance, NE_RIVERS_SOURCE, { type: "geojson", data: payload.rivers });
      }
      if (payload.lakes && Array.isArray(payload.lakes.features)) {
        addSourceIfMissing(mapInstance, NE_LAKES_SOURCE, { type: "geojson", data: payload.lakes });
      }
      if (payload.regions && Array.isArray(payload.regions.features)) {
        addSourceIfMissing(mapInstance, NE_REGIONS_SOURCE, { type: "geojson", data: payload.regions });
      }
      const defs = buildNaturalEarthLayers(p);
      for (const def of defs) {
        const sourceId = def.source;
        if (!mapInstance.getSource(sourceId)) continue;
        addLayerBefore(mapInstance, def, beforeId);
      }
    } catch (err) {
      console.warn("Basemap Natural Earth non aggiunta", err);
    }
  }

  function removePmtiles(mapInstance) {
    if (!mapInstance || !mapInstance.getStyle) return;
    try {
      const style = mapInstance.getStyle();
      const layers = style && Array.isArray(style.layers) ? style.layers : [];
      const ids = [];
      for (const layer of layers) {
        if (layer && typeof layer.id === "string" && layer.id.indexOf("basemap-pmtiles-") === 0) ids.push(layer.id);
      }
      for (const id of ids) {
        if (mapInstance.getLayer(id)) mapInstance.removeLayer(id);
      }
      if (mapInstance.getSource(PMTILES_SOURCE_ID)) mapInstance.removeSource(PMTILES_SOURCE_ID);
    } catch (err) {
      console.warn("Rimozione PMTiles non riuscita", err);
    }
  }

  function hasPmtilesLayers(mapInstance) {
    if (!mapInstance || !mapInstance.getStyle) return false;
    try {
      const style = mapInstance.getStyle();
      const layers = style && Array.isArray(style.layers) ? style.layers : [];
      return layers.some(function (layer) {
        return layer && typeof layer.id === "string" && layer.id.indexOf("basemap-pmtiles-") === 0;
      });
    } catch (err) {
      return false;
    }
  }

  function setPaintFor(mapInstance, layerId, paint) {
    if (!mapInstance || !mapInstance.getLayer(layerId) || !paint) return;
    for (const key of Object.keys(paint)) {
      try {
        mapInstance.setPaintProperty(layerId, key, paint[key]);
      } catch (err) {
        /* property not supported by this layer type */
      }
    }
  }

  function applyBasemapTheme(mapInstance, theme, styleName) {
    if (!mapInstance) return;
    const p = resolvePalette(theme, styleName);
    try {
      if (mapInstance.getLayer("background")) {
        mapInstance.setPaintProperty("background", "background-color", p.sea);
      }
      const pmDefs = buildPmtilesLayers(p);
      for (const def of pmDefs) {
        if (mapInstance.getLayer(def.id)) setPaintFor(mapInstance, def.id, def.paint);
      }
      const neDefs = buildNaturalEarthLayers(p);
      for (const def of neDefs) {
        if (mapInstance.getLayer(def.id)) setPaintFor(mapInstance, def.id, def.paint);
      }
    } catch (err) {
      console.warn("Tema basemap non aggiornato", err);
    }
  }

  /* ------------------------------------------------------------------ */
  /* DOM label overlay                                                   */
  /* ------------------------------------------------------------------ */

  const MAJOR_CITY_NAMES = new Set([
    "Roma", "Milano", "Napoli", "Torino", "Venezia", "Firenze", "Palermo",
    "Genova", "Bologna", "Bari", "Catania", "Verona",
  ]);

  let labelItems = [];
  let labelContainer = null;
  let labelsRaf = 0;
  let labelMap = null;

  function isMajorCityLabel(item) {
    if (!item || item.type !== "city") return false;
    if (MAJOR_CITY_NAMES.has(item.name)) return true;
    return item.size >= 3 || item.rank <= 2 || (item.size >= 2 && item.rank <= 3);
  }

  function labelItemPriority(item) {
    if (!item) return 9;
    if (item.type === "country") return 0;
    if (item.type === "city") return isMajorCityLabel(item) ? 1 : 3;
    if (item.type === "region") return 2;
    if (item.type === "mountain") return 4;
    if (item.type === "lake") return 5;
    if (item.type === "river") return 6;
    return 9;
  }

  function labelTypeCap(item, zoom) {
    if (!item) return 0;
    if (item.type === "country") return zoom < 4.4 ? 9 : (zoom < 6 ? 14 : 22);
    if (isMajorCityLabel(item)) return zoom < 4.2 ? 6 : (zoom < 6 ? 20 : 24);
    if (item.type === "region") return zoom < 5.5 ? 16 : 20;
    if (item.type === "city") return zoom < 4.4 ? 0 : (zoom < 5.8 ? 10 : (zoom < 7 ? 22 : 34));
    if (item.type === "mountain" || item.type === "lake" || item.type === "river") return zoom < 5.8 ? 4 : 8;
    return 8;
  }

  function makeLabelNode(type, size, name) {
    const node = document.createElement("div");
    node.className = "map-label map-label--" + type + " map-label--size" + size;
    node.textContent = name;
    node.setAttribute("aria-hidden", "true");
    return node;
  }

  function clearMapLabels() {
    labelItems = [];
    if (labelContainer) labelContainer.replaceChildren();
  }

  function setupMapLabels(container, labels) {
    if (!container) return;
    labelContainer = container;
    clearMapLabels();
    const seen = new Set();
    for (let i = 0; i < labels.length; i++) {
      const raw = labels[i];
      if (!raw || typeof raw !== "object") continue;
      const name = raw.name !== null && raw.name !== undefined ? String(raw.name).trim() : "";
      const lon = Number(raw.lon);
      const lat = Number(raw.lat);
      if (!name || !Number.isFinite(lon) || !Number.isFinite(lat)) continue;
      const type = String(raw.type || "");
      if (["country", "region", "city", "mountain", "lake", "river"].indexOf(type) === -1) continue;
      const key = type + "|" + name + "|" + lon.toFixed(2) + "|" + lat.toFixed(2);
      if (seen.has(key)) continue;
      seen.add(key);
      const minzoom = Number.isFinite(Number(raw.minzoom)) ? Number(raw.minzoom) : 3.4;
      const maxzoom = Number.isFinite(Number(raw.maxzoom)) ? Number(raw.maxzoom) : 12;
      const rank = Number.isFinite(Number(raw.rank)) ? Number(raw.rank) : 100;
      const size = Number.isFinite(Number(raw.size)) ? Math.max(1, Math.min(3, Math.round(Number(raw.size)))) : 2;
      const node = makeLabelNode(type, size, name);
      container.appendChild(node);
      labelItems.push({
        type: type, name: name, lon: lon, lat: lat, minzoom: minzoom, maxzoom: maxzoom, rank: rank, size: size, el: node,
      });
    }
    labelItems.sort(function (a, b) {
      const d = labelItemPriority(a) - labelItemPriority(b);
      if (d !== 0) return d;
      if (isMajorCityLabel(a) && isMajorCityLabel(b)) {
        const am = MAJOR_CITY_NAMES.has(a.name) ? 0 : 1;
        const bm = MAJOR_CITY_NAMES.has(b.name) ? 0 : 1;
        if (am !== bm) return am - bm;
      }
      if (a.rank !== b.rank) return a.rank - b.rank;
      return a.name.localeCompare(b.name, "it");
    });
    container.hidden = false;
    if (labelMap) scheduleMapLabels(labelMap);
  }

  function hideAllMapLabels() {
    for (const item of labelItems) {
      if (item.el) item.el.classList.remove("is-visible");
    }
  }

  function scheduleMapLabels(mapInstance) {
    if (mapInstance) labelMap = mapInstance;
    if (!labelMap || !labelItems.length) return;
    if (labelsRaf) return;
    labelsRaf = window.requestAnimationFrame(function () {
      labelsRaf = 0;
      updateMapLabels(labelMap, {});
    });
  }

  function updateMapLabels(mapInstance, opts) {
    const options = opts || {};
    if (!mapInstance || !labelContainer || !labelItems.length) return;
    if (options.hide) {
      hideAllMapLabels();
      return;
    }
    const zoom = mapInstance.getZoom();
    const w = mapInstance.getCanvas().clientWidth || window.innerWidth;
    const h = mapInstance.getCanvas().clientHeight || window.innerHeight;
    let cap = 24;
    if (zoom >= 4.2) cap = 40;
    if (zoom >= 4.8) cap = 54;
    if (zoom >= 5.8) cap = 76;
    if (zoom >= 7) cap = 100;
    if (zoom >= 8.5) cap = 126;
    if (zoom >= 10) cap = 148;
    const accepted = [];
    const typeCounts = {};
    const shown = new Set();
    let count = 0;
    for (const item of labelItems) {
      if (count >= cap) break;
      if (zoom < item.minzoom || zoom > item.maxzoom) continue;
      const majorCity = isMajorCityLabel(item);
      const typeKey = majorCity ? "majorCity" : item.type;
      const typeCap = labelTypeCap(item, zoom);
      if ((typeCounts[typeKey] || 0) >= typeCap) continue;
      let pt;
      try {
        pt = mapInstance.project([item.lon, item.lat]);
      } catch (err) {
        continue;
      }
      if (!Number.isFinite(pt.x) || !Number.isFinite(pt.y)) continue;
      if (pt.x < -40 || pt.x > w + 40 || pt.y < -20 || pt.y > h + 20) continue;
      const fontSize = item.type === "country" ? (item.size === 3 ? 18 : 16) :
        item.type === "region" ? 13 :
          item.type === "city" ? (item.size === 3 ? 12.5 : item.size === 1 ? 9.5 : 10.5) :
            item.type === "mountain" ? 10 : 9.5;
      const boxW = item.name.length * fontSize * 0.55 + 10;
      const boxH = fontSize * 1.3 + 5;
      const rect = [pt.x - boxW / 2, pt.y - boxH / 2, pt.x + boxW / 2, pt.y + boxH / 2];
      let labelOverlaps = false;
      for (let j = 0; j < accepted.length; j++) {
        const other = accepted[j].rect;
        if (rect[0] < other[2] + 4 && rect[2] > other[0] - 4 && rect[1] < other[3] + 4 && rect[3] > other[1] - 4) {
          if (majorCity && accepted[j].item.type === "country") {
            const removed = accepted.splice(j, 1)[0];
            typeCounts[removed.typeKey] = Math.max(0, (typeCounts[removed.typeKey] || 1) - 1);
            count--;
            j--;
            continue;
          }
          labelOverlaps = true;
          break;
        }
      }
      if (labelOverlaps) continue;
      accepted.push({ rect: rect, item: item, typeKey: typeKey });
      typeCounts[typeKey] = (typeCounts[typeKey] || 0) + 1;
      item.el.style.left = pt.x.toFixed(1) + "px";
      item.el.style.top = pt.y.toFixed(1) + "px";
      item.el.classList.add("is-visible");
      shown.add(item);
      count++;
    }
    for (const item of labelItems) {
      if (!shown.has(item) && item.el) item.el.classList.remove("is-visible");
    }
  }

  /* ------------------------------------------------------------------ */
  /* Cluster count badges (DOM overlay, pointer-events: none)            */
  /* ------------------------------------------------------------------ */

  let clusterContainer = null;
  const clusterBadgeEls = new Map();
  const countFormatter = new Intl.NumberFormat("it-IT", { maximumFractionDigits: 0 });

  function clearClusterBadges(container) {
    const host = container || clusterContainer;
    if (host) host.replaceChildren();
    clusterBadgeEls.clear();
  }

  function updateClusterBadges(mapInstance, container, layerIds) {
    if (!mapInstance || !container) return;
    clusterContainer = container;
    const next = new Map();
    const ids = Array.isArray(layerIds) ? layerIds : [];
    for (const layerId of ids) {
      if (!layerId || !mapInstance.getLayer(layerId)) continue;
      let features = [];
      try {
        features = mapInstance.queryRenderedFeatures({ layers: [layerId] });
      } catch (err) {
        features = [];
      }
      for (const feature of features) {
        const props = feature && feature.properties ? feature.properties : {};
        const clusterId = props.cluster_id;
        if (clusterId === undefined || clusterId === null) continue;
        const count = Number(props.point_count);
        if (!Number.isFinite(count)) continue;
        const key = String(layerId) + ":" + String(clusterId);
        next.set(key, { feature: feature, count: count, key: key });
      }
    }
    for (const entry of next.entries()) {
      const key = entry[0];
      const info = entry[1];
      const geometry = info.feature && info.feature.geometry;
      const coords = geometry && Array.isArray(geometry.coordinates) ? geometry.coordinates : null;
      if (!coords || coords.length < 2) continue;
      let pt;
      try {
        pt = mapInstance.project([Number(coords[0]), Number(coords[1])]);
      } catch (err) {
        continue;
      }
      if (!Number.isFinite(pt.x) || !Number.isFinite(pt.y)) continue;
      let el = clusterBadgeEls.get(key);
      if (!el) {
        el = document.createElement("div");
        el.className = "cluster-badge";
        el.setAttribute("aria-hidden", "true");
        clusterBadgeEls.set(key, el);
        container.appendChild(el);
      }
      const text = countFormatter.format(info.count);
      if (el.textContent !== text) el.textContent = text;
      el.classList.remove("is-hidden");
      el.style.left = pt.x.toFixed(1) + "px";
      el.style.top = pt.y.toFixed(1) + "px";
    }
    const keep = new Set();
    for (const entry of next.entries()) keep.add(entry[0]);
    for (const entry of Array.from(clusterBadgeEls.entries())) {
      const key = entry[0];
      const el = entry[1];
      if (!keep.has(key)) {
        if (el && el.parentNode) el.parentNode.removeChild(el);
        clusterBadgeEls.delete(key);
      }
    }
  }

  function resetOverlays() {
    labelsRaf = 0;
    clearMapLabels();
    clearClusterBadges();
  }

  window.TerraCartography = {
    ITALY_BOUNDS: ITALY_BOUNDS,
    EUROPE_BOUNDS: EUROPE_BOUNDS,
    BASEMAP_TERRAIN_BOUNDS: BASEMAP_TERRAIN_BOUNDS,
    BASEMAP_ATTRIBUTION_NE: BASEMAP_ATTRIBUTION_NE,
    ATTRIBUTION_SHORT_NE: ATTRIBUTION_SHORT_NE,
    ATTRIBUTION_PMTILES: ATTRIBUTION_PMTILES,
    PMTILES_SOURCE_ATTRIBUTION: PMTILES_SOURCE_ATTRIBUTION,
    PMTILES_SOURCE_ID: PMTILES_SOURCE_ID,
    getMapPalette: getMapPalette,
    getPalette: resolvePalette,
    preparePmtiles: preparePmtiles,
    buildPmtilesSource: buildPmtilesSource,
    buildInitialBasemapLayers: buildInitialBasemapLayers,
    installNaturalEarth: installNaturalEarth,
    applyBasemapTheme: applyBasemapTheme,
    removePmtiles: removePmtiles,
    hasPmtilesLayers: hasPmtilesLayers,
    setupMapLabels: setupMapLabels,
    scheduleMapLabels: scheduleMapLabels,
    updateMapLabels: updateMapLabels,
    clearMapLabels: clearMapLabels,
    updateClusterBadges: updateClusterBadges,
    clearClusterBadges: clearClusterBadges,
    resetOverlays: resetOverlays,
    isMajorCityLabel: isMajorCityLabel,
    labelItemPriority: labelItemPriority,
    labelTypeCap: labelTypeCap,
    MAJOR_CITY_NAMES: MAJOR_CITY_NAMES,
  };
})();
