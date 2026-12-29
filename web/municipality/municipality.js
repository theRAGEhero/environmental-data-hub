"use strict";

/*
 * Internal Municipality Explorer.
 *
 * Static, same-origin browser view for the internal read-only municipality
 * API. All data comes from /v1/releases/{release}/... as validated JSON
 * envelopes; no external network request, external asset or publisher fetch
 * is used. Every string is rendered with textContent and DOM APIs only.
 */
(function () {
  var SVG_NS = "http://www.w3.org/2000/svg";
  var SEARCH_LIMIT = 20;
  var AGGREGATES_LIMIT = 50;
  var LEXICAL_WARNING = "Associazione per codice non approvata: corrispondenza lessicale con zeri iniziali aggiunti; relazione geografica non verificata.";
  var nextDomId = 0;

  function uniqueId(prefix) {
    nextDomId += 1;
    return prefix + "-" + nextDomId;
  }

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function isPresentString(value) {
    return typeof value === "string" && value.trim() !== "";
  }

  function isDisplayable(value) {
    return (typeof value === "string" && value.trim() !== "") ||
      (typeof value === "number" && isFinite(value)) ||
      typeof value === "boolean";
  }

  function displayScalar(value, fallback) {
    var fallbackText = fallback === undefined ? "Non disponibile" : fallback;
    if (typeof value === "string") {
      return value.trim() === "" ? fallbackText : value;
    }
    if (typeof value === "number" && isFinite(value)) {
      return String(value);
    }
    if (typeof value === "boolean") {
      return value ? "Sì" : "No";
    }
    return fallbackText;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function clearElement(node) {
    if (!node) {
      return;
    }
    if (typeof node.replaceChildren === "function") {
      node.replaceChildren();
      return;
    }
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function appendRawValue(parent, raw, absentLabel) {
    if (typeof raw === "string") {
      if (raw === "") {
        parent.appendChild(el("span", "null-value", "«» (stringa vuota)"));
      } else {
        parent.appendChild(el("code", "raw-lexeme", raw));
      }
      return;
    }
    if (typeof raw === "number" && isFinite(raw)) {
      parent.appendChild(el("code", "raw-lexeme", String(raw)));
      return;
    }
    parent.appendChild(el("span", "null-value", absentLabel || "Non presente (nessun lessema)"));
  }

  function appendDef(list, term, value, fallback, asCode) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    if (isDisplayable(value)) {
      var text = displayScalar(value, fallback);
      if (asCode) {
        dd.appendChild(el("code", null, text));
      } else {
        dd.appendChild(document.createTextNode(text));
      }
    } else {
      dd.appendChild(el("span", "null-value", fallback || "Non disponibile."));
    }
    list.appendChild(dd);
    return dd;
  }

  function appendDefNode(list, term, node) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    dd.appendChild(node);
    list.appendChild(dd);
    return dd;
  }

  function appendTranslatedCode(container, label, raw) {
    container.appendChild(el("span", "badge", label));
    if (isPresentString(raw)) {
      container.appendChild(document.createTextNode(" "));
      container.appendChild(el("code", "state-raw", raw));
    }
  }

  function geometryStatusInfo(raw) {
    if (raw === "valid") {
      return { label: "Valida", raw: "valid" };
    }
    if (raw === "invalid_geometry") {
      return { label: "Geometria non valida", raw: "invalid_geometry" };
    }
    if (raw === "null_geometry") {
      return { label: "Geometria assente", raw: "null_geometry" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato geometria non riconosciuto", raw: raw };
    }
    return { label: "Stato geometria non disponibile", raw: null };
  }

  function valueStateInfo(raw) {
    if (raw === "present") {
      return { label: "Presente", raw: "present" };
    }
    if (raw === "unparseable") {
      return { label: "Non interpretabile / segnaposto", raw: "unparseable" };
    }
    if (raw === "missing") {
      return { label: "Mancante", raw: "missing" };
    }
    if (raw === "empty") {
      return { label: "Vuota", raw: "empty" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato non riconosciuto", raw: raw };
    }
    return { label: "Stato non disponibile", raw: null };
  }

  function relationshipStatusInfo(raw) {
    if (raw === "lexical_candidate_unverified") {
      return { label: "Candidato lessicale non verificato", raw: raw };
    }
    if (raw === "no_source_row") {
      return { label: "Nessuna riga nella fonte", raw: raw };
    }
    if (isPresentString(raw)) {
      return { label: "Stato relazione non riconosciuto", raw: raw };
    }
    return { label: "Stato relazione non disponibile", raw: null };
  }

  function visibilityLabel(raw) {
    if (raw === "internal_only") {
      return "Solo interno";
    }
    return isPresentString(raw) ? "Visibilità non riconosciuta" : "Non disponibile";
  }

  function publicationLabel(raw) {
    if (raw === "withheld") {
      return "Ritenuto (non pubblicato)";
    }
    return isPresentString(raw) ? "Stato non riconosciuto" : "Non disponibile";
  }

  function reviewStatusLabel(raw) {
    if (raw === "review_pending" || raw === "awaiting_human_review") {
      return "In attesa di revisione umana";
    }
    if (raw === "unknown") {
      return "Sconosciuto (unknown)";
    }
    return isPresentString(raw) ? "Stato non riconosciuto" : "Stato non disponibile";
  }

  function methodologyStatusLabel(raw) {
    return reviewStatusLabel(raw);
  }

  function isReportedZero(raw) {
    if (typeof raw !== "string") {
      return false;
    }
    return /^[+-]?0+(?:[.,]0+)?$/.test(raw.trim());
  }

  function nonBlankToken(value) {
    if (typeof value === "string" && value.trim() !== "") {
      return value;
    }
    if (typeof value === "number" && isFinite(value)) {
      return value;
    }
    return null;
  }

  function anyToken(value) {
    if (typeof value === "string") {
      return value;
    }
    if (typeof value === "number" && isFinite(value)) {
      return value;
    }
    return null;
  }

  function tokenIsZero(token) {
    if (typeof token === "number") {
      return token === 0;
    }
    return isReportedZero(String(token));
  }

  function appendDisplayToken(parent, token) {
    if (typeof token === "string") {
      if (token === "") {
        parent.appendChild(el("span", "null-value", "«» (stringa vuota)"));
      } else {
        parent.appendChild(el("code", "raw-lexeme", token));
      }
    } else if (typeof token === "number" && isFinite(token)) {
      parent.appendChild(el("code", "raw-lexeme", String(token)));
    } else {
      parent.appendChild(el("span", "null-value", "Non disponibile"));
    }
  }

  function flagText(value) {
    if (typeof value === "boolean") {
      return value ? "Sì (true)" : "No (false)";
    }
    return value;
  }

  function errorText(error, fallback) {
    if (error && typeof error.message === "string" && error.message.trim() !== "") {
      return error.message;
    }
    return fallback || "Si è verificato un errore durante la richiesta.";
  }

  function withRetryHint(message) {
    var text = typeof message === "string" ? message : "Si è verificato un errore.";
    if (text.indexOf("riprova") === -1 && text.indexOf("Riprova") === -1) {
      return text + " Verifica che il servizio API interno sia avviato e riprova.";
    }
    return text;
  }

  function showError(element, message) {
    if (!element) {
      return;
    }
    element.textContent = message;
    element.hidden = false;
  }

  function clearError(element) {
    if (!element) {
      return;
    }
    element.textContent = "";
    element.hidden = true;
  }

  function validateConfig(config) {
    if (!isPlainObject(config)) {
      return "Configurazione mancante o non valida: window.EDH_MUNICIPALITY_CONFIG non è definita.";
    }
    if (!isPresentString(config.product_release)) {
      return "product_release mancante o non valido nella configurazione.";
    }
    if (!isPresentString(config.boundary_vintage) || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(config.boundary_vintage)) {
      return "boundary_vintage mancante o non valido nella configurazione.";
    }
    if (config.visibility !== "internal_only") {
      return "visibility non consentita nella configurazione: atteso internal_only.";
    }
    if (config.publication_state !== "withheld") {
      return "publication_state non consentito nella configurazione: atteso withheld.";
    }
    return null;
  }

  function isPrimitiveDisplayable(value) {
    return value === null || value === undefined ||
      typeof value === "string" || typeof value === "number" ||
      typeof value === "boolean";
  }

  function validateEnvelope(value) {
    if (!isPlainObject(value)) {
      return "atteso un oggetto JSON.";
    }
    if (value.schema_version !== 1) {
      return "schema_version non supportata (attesa 1).";
    }
    if (!isPresentString(value.product_release)) {
      return "product_release mancante o non valido.";
    }
    if (!Object.prototype.hasOwnProperty.call(value, "data")) {
      return "campo data mancante.";
    }
    if (!Array.isArray(value.provenance)) {
      return "provenance mancante o non valido.";
    }
    var provenanceFields = ["dataset_id", "publisher", "snapshot_id", "reference_period", "role", "source_input"];
    for (var index = 0; index < value.provenance.length; index += 1) {
      var item = value.provenance[index];
      if (!isPlainObject(item)) {
        return "provenance[" + index + "] non valido.";
      }
      for (var fieldIndex = 0; fieldIndex < provenanceFields.length; fieldIndex += 1) {
        var field = provenanceFields[fieldIndex];
        if (Object.prototype.hasOwnProperty.call(item, field) && !isPrimitiveDisplayable(item[field])) {
          return "provenance[" + index + "]." + field + " non valido.";
        }
      }
    }
    if (!Array.isArray(value.limitations) || !value.limitations.every(function (entry) {
      return typeof entry === "string";
    })) {
      return "limitations mancante o non valido.";
    }
    if (Object.prototype.hasOwnProperty.call(value, "next_cursor") &&
        value.next_cursor !== null && value.next_cursor !== undefined) {
      if (typeof value.next_cursor !== "string" || value.next_cursor === "") {
        return "next_cursor non valido.";
      }
    }
    return null;
  }

  function validateMunicipalityListData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto.";
    }
    if (!Array.isArray(data.items)) {
      return "items non valido: atteso un elenco.";
    }
    if (typeof data.total !== "number" || !isFinite(data.total) || data.total < 0) {
      return "total non valido.";
    }
    if (typeof data.limit !== "number" || !isFinite(data.limit) || data.limit <= 0) {
      return "limit non valido.";
    }
    if (typeof data.query !== "string") {
      return "query non valido.";
    }
    for (var index = 0; index < data.items.length; index += 1) {
      var item = data.items[index];
      if (!isPlainObject(item)) {
        return "items[" + index + "] non valido.";
      }
      if (!isPresentString(item.code)) {
        return "items[" + index + "].code non valido.";
      }
      if (!isPresentString(item.name)) {
        return "items[" + index + "].name non valido.";
      }
      if (typeof item.boundary_vintage !== "string") {
        return "items[" + index + "].boundary_vintage non valido.";
      }
      if (typeof item.geometry_status !== "string") {
        return "items[" + index + "].geometry_status non valido.";
      }
    }
    return null;
  }

  function validateProfileData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto profilo.";
    }
    if (!isPlainObject(data.identity)) {
      return "identity non valido.";
    }
    if (!isPresentString(data.identity.code)) {
      return "identity.code non valido.";
    }
    if (!isPresentString(data.identity.name)) {
      return "identity.name non valido.";
    }
    if (!isPresentString(data.identity.boundary_vintage)) {
      return "identity.boundary_vintage non valido.";
    }
    if (!isPlainObject(data.geometry)) {
      return "geometry non valido.";
    }
    if (typeof data.geometry.status !== "string") {
      return "geometry.status non valido.";
    }
    if (!isPlainObject(data.land)) {
      return "land non valido.";
    }
    if (!isPlainObject(data.waste)) {
      return "waste non valido.";
    }
    if (!isPlainObject(data.methodology)) {
      return "methodology non valido.";
    }
    return null;
  }

  function isValidBounds(bounds) {
    if (!isPlainObject(bounds)) {
      return false;
    }
    var keys = ["min_x", "min_y", "max_x", "max_y"];
    for (var index = 0; index < keys.length; index += 1) {
      var value = bounds[keys[index]];
      if (typeof value !== "number" || !isFinite(value)) {
        return false;
      }
    }
    return bounds.max_x > bounds.min_x && bounds.max_y > bounds.min_y;
  }

  function isValidRing(ring) {
    if (!Array.isArray(ring) || ring.length < 3) {
      return false;
    }
    for (var index = 0; index < ring.length; index += 1) {
      var point = ring[index];
      if (!Array.isArray(point) || point.length < 2) {
        return false;
      }
      if (typeof point[0] !== "number" || !isFinite(point[0]) ||
          typeof point[1] !== "number" || !isFinite(point[1])) {
        return false;
      }
    }
    return true;
  }

  function validateGeometryData(data) {
    if (!isPlainObject(data)) {
      return "data geometrico non valido.";
    }
    if (typeof data.available !== "boolean") {
      return "available non valido.";
    }
    if (typeof data.status !== "string") {
      return "status non valido.";
    }
    if (data.available) {
      if (!isValidBounds(data.bounds)) {
        return "bounds non validi.";
      }
      if (!Array.isArray(data.rings) || data.rings.length === 0) {
        return "rings non validi.";
      }
      for (var index = 0; index < data.rings.length; index += 1) {
        if (!isValidRing(data.rings[index])) {
          return "rings[" + index + "] non valido.";
        }
      }
    }
    return null;
  }

  function validateSummaryData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto di riepilogo.";
    }
    return null;
  }

  function validateAggregatesData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto.";
    }
    if (!Array.isArray(data.items)) {
      return "items non valido: atteso un elenco.";
    }
    if (typeof data.total !== "number" || !isFinite(data.total) || data.total < 0) {
      return "total non valido.";
    }
    if (typeof data.limit !== "number" || !isFinite(data.limit) || data.limit <= 0) {
      return "limit non valido.";
    }
    for (var index = 0; index < data.items.length; index += 1) {
      if (!isPlainObject(data.items[index])) {
        return "items[" + index + "] non valido.";
      }
    }
    return null;
  }

  function buildReleaseUrl(release, suffix) {
    return "/v1/releases/" + encodeURIComponent(release) + suffix;
  }

  function fetchJsonEnvelope(url, validateData) {
    return fetch(url, {
      method: "GET",
      credentials: "same-origin",
      headers: { "Accept": "application/json" },
      cache: "no-store"
    }).then(function (response) {
      return response.text().then(function (text) {
        var payload = null;
        if (text !== "") {
          try {
            payload = JSON.parse(text);
          } catch (parseError) {
            payload = null;
          }
        }
        if (!response.ok) {
          var message = "Richiesta al servizio API interno non riuscita (HTTP " + response.status + ").";
          if (isPlainObject(payload) && isPlainObject(payload.error)) {
            var codeText = typeof payload.error.code === "string" ? payload.error.code : "";
            var messageText = typeof payload.error.message === "string" ? payload.error.message : "";
            if (codeText !== "" || messageText !== "") {
              message = "Errore del servizio API interno" +
                (codeText !== "" ? " [" + codeText + "]" : "") +
                (messageText !== "" ? ": " + messageText : ".") +
                " (HTTP " + response.status + ").";
            }
          }
          var apiError = new Error(message);
          apiError.apiStatus = response.status;
          throw apiError;
        }
        var envelopeError = validateEnvelope(payload);
        if (envelopeError) {
          var invalid = new Error("Risposta del servizio API interno non valida: " + envelopeError);
          invalid.invalidEnvelope = true;
          throw invalid;
        }
        if (validateData) {
          var dataError = validateData(payload.data);
          if (dataError) {
            var invalidData = new Error("Risposta del servizio API interno non valida: " + dataError);
            invalidData.invalidEnvelope = true;
            throw invalidData;
          }
        }
        return payload;
      });
    }).catch(function (error) {
      if (error && (error.apiStatus || error.invalidEnvelope || error.network)) {
        throw error;
      }
      var generic = new Error("Impossibile completare la richiesta al servizio API interno. Verifica che il servizio API interno sia avviato e riprova.");
      generic.network = true;
      throw generic;
    });
  }

  function getQueryParam(name) {
    try {
      if (typeof URLSearchParams === "function") {
        var params = new URLSearchParams(window.location.search);
        return params.get(name);
      }
    } catch (error) {
      /* fall through to manual parsing */
    }
    var search = typeof window.location.search === "string" ? window.location.search : "";
    if (search.charAt(0) === "?") {
      search = search.slice(1);
    }
    if (search === "") {
      return null;
    }
    var parts = search.split("&");
    for (var index = 0; index < parts.length; index += 1) {
      var pair = parts[index].split("=");
      try {
        var key = decodeURIComponent(pair[0].replace(/\+/g, " "));
        if (key === name) {
          return decodeURIComponent((pair[1] || "").replace(/\+/g, " "));
        }
      } catch (decodeError) {
        /* ignore malformed parameter */
      }
    }
    return null;
  }

  function updateUrlCode(code) {
    try {
      if (window.history && typeof window.history.replaceState === "function") {
        try {
          var url = new URL(window.location.href);
          url.searchParams.set("code", code);
          window.history.replaceState(null, "", url.pathname + url.search + url.hash);
        } catch (innerError) {
          window.history.replaceState(null, "", "?code=" + encodeURIComponent(code));
        }
      }
    } catch (error) {
      /* history is unavailable or blocked: continue without changing the URL */
    }
  }

  function formatCrs(value) {
    if (typeof value === "number" && isFinite(value)) {
      return "EPSG:" + String(value);
    }
    if (isPresentString(value)) {
      var trimmed = value.trim();
      if (trimmed.indexOf("EPSG:") === 0) {
        return trimmed;
      }
      if (/^[0-9]+$/.test(trimmed)) {
        return "EPSG:" + trimmed;
      }
      return value;
    }
    return null;
  }

  function formatRounding(value) {
    if (typeof value === "number" && isFinite(value)) {
      return String(value).replace(".", ",") + " m";
    }
    return "0,1 m";
  }

  function roundSvgNumber(value) {
    var rounded = Math.round(value * 100) / 100;
    if (rounded === 0) {
      return "0";
    }
    return String(rounded);
  }

  function buildGeometryPath(rings, bounds) {
    var totalPoints = 0;
    var minX = bounds.min_x;
    var maxX = bounds.max_x;
    var minY = bounds.min_y;
    var maxY = bounds.max_y;
    for (var rIndex = 0; rIndex < rings.length; rIndex += 1) {
      var ring = rings[rIndex];
      totalPoints += ring.length;
      if (totalPoints > 500000) {
        return { ok: false, reason: "La geometria contiene troppi punti per l'anteprima interna." };
      }
      for (var pIndex = 0; pIndex < ring.length; pIndex += 1) {
        var point = ring[pIndex];
        if (point[0] < minX) { minX = point[0]; }
        if (point[0] > maxX) { maxX = point[0]; }
        if (point[1] < minY) { minY = point[1]; }
        if (point[1] > maxY) { maxY = point[1]; }
      }
    }
    if (!(maxX > minX) || !(maxY > minY)) {
      return { ok: false, reason: "I limiti della geometria sono degeneri: anteprima non disponibile." };
    }
    var width = 640;
    var height = 420;
    var padding = 24;
    var innerWidth = width - padding * 2;
    var innerHeight = height - padding * 2;
    var scale = Math.min(innerWidth / (maxX - minX), innerHeight / (maxY - minY));
    if (!isFinite(scale) || scale <= 0) {
      return { ok: false, reason: "Impossibile calcolare l'anteprima geometrica interna." };
    }
    var offsetX = padding + (innerWidth - (maxX - minX) * scale) / 2;
    var offsetY = padding + (innerHeight - (maxY - minY) * scale) / 2;
    var pathParts = [];
    for (var ringIndex = 0; ringIndex < rings.length; ringIndex += 1) {
      var currentRing = rings[ringIndex];
      var ringParts = [];
      for (var pointIndex = 0; pointIndex < currentRing.length; pointIndex += 1) {
        var currentPoint = currentRing[pointIndex];
        var svgX = offsetX + (currentPoint[0] - minX) * scale;
        var svgY = offsetY + (maxY - currentPoint[1]) * scale;
        ringParts.push((pointIndex === 0 ? "M " : "L ") + roundSvgNumber(svgX) + " " + roundSvgNumber(svgY));
      }
      pathParts.push(ringParts.join(" ") + " Z");
    }
    return { ok: true, d: pathParts.join(" "), width: width, height: height };
  }

  function formatBoundsText(bounds) {
    return "min_x: " + String(bounds.min_x) + ", min_y: " + String(bounds.min_y) +
      ", max_x: " + String(bounds.max_x) + ", max_y: " + String(bounds.max_y);
  }

  function geometryUnavailableReason(profileGeometry, geometryData) {
    var parts = [];
    if (isPlainObject(geometryData)) {
      if (isPresentString(geometryData.reason)) {
        parts.push(geometryData.reason);
      }
      if (isPresentString(geometryData.preview_unavailable_reason) && parts.indexOf(geometryData.preview_unavailable_reason) === -1) {
        parts.push(geometryData.preview_unavailable_reason);
      }
    }
    if (isPlainObject(profileGeometry)) {
      if (isPresentString(profileGeometry.preview_unavailable_reason) && parts.indexOf(profileGeometry.preview_unavailable_reason) === -1) {
        parts.push(profileGeometry.preview_unavailable_reason);
      }
      if (isPresentString(profileGeometry.reason) && parts.indexOf(profileGeometry.reason) === -1) {
        parts.push(profileGeometry.reason);
      }
    }
    if (parts.length > 0) {
      return parts.join(" ");
    }
    if (isPlainObject(profileGeometry) && isPresentString(profileGeometry.status)) {
      return geometryStatusInfo(profileGeometry.status).label + " (stato: " + profileGeometry.status + ").";
    }
    return "Geometria non disponibile per l'anteprima interna.";
  }

  function renderGeometryUnavailable(container, profileGeometry, extraReason) {
    clearElement(container);
    var box = el("div", "unavailable-box");
    box.appendChild(el("p", "unavailable-title", "Anteprima del confine non disponibile"));
    var reason = isPresentString(extraReason) ? extraReason : geometryUnavailableReason(profileGeometry, null);
    box.appendChild(el("p", null, "Motivo: " + reason));
    box.appendChild(el("p", null, "Il profilo testuale resta disponibile"));
    container.appendChild(box);
  }

  function renderGeometryPreview(container, geometryData, profileGeometry, identity) {
    clearElement(container);
    var validation = validateGeometryData(geometryData);
    if (validation) {
      renderGeometryUnavailable(container, profileGeometry, "Dati geometrici non validi dal servizio API interno: " + validation);
      return;
    }
    if (!geometryData.available) {
      renderGeometryUnavailable(container, profileGeometry, geometryUnavailableReason(profileGeometry, geometryData));
      return;
    }
    var pathResult = buildGeometryPath(geometryData.rings, geometryData.bounds);
    if (!pathResult.ok) {
      renderGeometryUnavailable(container, profileGeometry, pathResult.reason);
      return;
    }

    var preview = el("div", "geo-preview");
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 " + pathResult.width + " " + pathResult.height);
    svg.setAttribute("role", "img");
    var titleId = uniqueId("geo-title");
    var descId = uniqueId("geo-desc");
    svg.setAttribute("aria-labelledby", titleId + " " + descId);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    svg.setAttribute("focusable", "false");

    var name = identity && isPresentString(identity.name) ? identity.name : "comune";
    var code = identity && isPresentString(identity.code) ? identity.code : (isPresentString(geometryData.code) ? geometryData.code : "");
    var titleNode = document.createElementNS(SVG_NS, "title");
    titleNode.setAttribute("id", titleId);
    titleNode.textContent = "Anteprima geometrica interna del confine di " + name + (code ? " (" + code + ")" : "");
    svg.appendChild(titleNode);

    var roundingText = formatRounding(geometryData.preview_coordinate_rounding_metres);
    var descNode = document.createElementNS(SVG_NS, "desc");
    descNode.setAttribute("id", descId);
    descNode.textContent = "Anteprima geometrica interna in coordinate native EPSG:32632, senza basemap, arrotondata a " +
      roundingText + ". Contiene " + geometryData.rings.length + " anelli. Il profilo testuale alternativo riporta stato, tipo, CRS e limiti.";
    svg.appendChild(descNode);

    var pathNode = document.createElementNS(SVG_NS, "path");
    pathNode.setAttribute("d", pathResult.d);
    pathNode.setAttribute("fill-rule", "evenodd");
    pathNode.setAttribute("clip-rule", "evenodd");
    pathNode.setAttribute("class", "geo-shape");
    svg.appendChild(pathNode);
    preview.appendChild(svg);

    preview.appendChild(el("p", "geo-note",
      "Anteprima geometrica interna in coordinate native EPSG:32632, senza basemap, arrotondata a " +
      roundingText + ". Non è una mappa di riferimento né un confine pubblicato."));

    var statusRaw = isPresentString(geometryData.status) ? geometryData.status : (profileGeometry && isPresentString(profileGeometry.status) ? profileGeometry.status : "");
    var statusInfo = geometryStatusInfo(statusRaw);
    var typeText = displayScalar(geometryData.type,
      profileGeometry ? displayScalar(profileGeometry.type, "Non disponibile") : "Non disponibile");
    var crsText = formatCrs(geometryData.crs_epsg) ||
      (profileGeometry ? formatCrs(profileGeometry.crs_epsg) : null) || "Non disponibile";
    var coordinateNote = displayScalar(geometryData.coordinate_note,
      profileGeometry ? displayScalar(profileGeometry.coordinate_note, "Nessuna nota aggiuntiva.") : "Nessuna nota aggiuntiva.");
    var snapshotText = displayScalar(geometryData.snapshot_id,
      profileGeometry ? displayScalar(profileGeometry.snapshot_id, "Non disponibile") : "Non disponibile");

    var altList = el("dl", "detail-list");
    var statusDd = document.createElement("dd");
    appendTranslatedCode(statusDd, statusInfo.label, statusInfo.raw);
    appendDefNode(altList, "Stato geometria", statusDd);
    appendDef(altList, "Tipo geometria", typeText, "Non disponibile.", false);
    appendDef(altList, "CRS", crsText, "Non disponibile.", false);
    appendDef(altList, "Limiti (bounds in coordinate native)", formatBoundsText(geometryData.bounds), "Non disponibile.", false);
    appendDef(altList, "Arrotondamento anteprima", roundingText, "0,1 m", false);
    appendDef(altList, "Nota coordinate", coordinateNote, "Nessuna nota aggiuntiva.", false);
    appendDef(altList, "Snapshot geometria", snapshotText, "Non disponibile.", true);
    appendDef(altList, "Anelli disegnati", geometryData.rings.length, "Non disponibile.", false);
    preview.appendChild(altList);

    container.appendChild(preview);
  }

  function startGeometryPreview(container, profileData, code, profileSerial, state) {
    var profileGeometry = isPlainObject(profileData.geometry) ? profileData.geometry : null;
    if (!profileGeometry || profileGeometry.available_for_preview !== true) {
      renderGeometryUnavailable(container, profileGeometry, null);
      return;
    }
    container.appendChild(el("p", "hint", "Caricamento dell'anteprima geometrica interna…"));
    state.geometryRequestSerial += 1;
    var geoSerial = state.geometryRequestSerial;
    var url = buildReleaseUrl(state.release,
      "/municipalities/" + encodeURIComponent(state.vintage) + "/" + encodeURIComponent(code) + "/geometry");
    fetchJsonEnvelope(url, validateGeometryData).then(function (envelope) {
      if (geoSerial !== state.geometryRequestSerial || profileSerial !== state.profileRequestSerial) {
        return;
      }
      renderGeometryPreview(container, envelope.data, profileGeometry, profileData.identity);
    }, function (error) {
      if (geoSerial !== state.geometryRequestSerial || profileSerial !== state.profileRequestSerial) {
        return;
      }
      var reason = "Impossibile caricare i dati geometrici dal servizio API interno";
      if (error && typeof error.message === "string" && error.message.trim() !== "") {
        reason += ": " + error.message;
      }
      reason += ".";
      renderGeometryUnavailable(container, profileGeometry, reason);
    });
  }

  function renderRelationship(parent, relationship) {
    var box = el("div", "relationship-box");
    if (!isPlainObject(relationship)) {
      box.appendChild(el("p", "null-value", "Relazione con la fonte non disponibile."));
      parent.appendChild(box);
      return;
    }
    var statusRaw = typeof relationship.status === "string" ? relationship.status : "";
    var info = relationshipStatusInfo(statusRaw);
    if (statusRaw === "lexical_candidate_unverified") {
      box.appendChild(el("p", "warning", LEXICAL_WARNING));
    } else if (statusRaw === "no_source_row") {
      box.appendChild(el("p", "notice", "Nessuna riga della fonte associata a questo comune (no_source_row)."));
    }
    var list = el("dl", "detail-list");
    var statusDd = document.createElement("dd");
    appendTranslatedCode(statusDd, info.label, info.raw);
    appendDefNode(list, "Stato relazione", statusDd);
    var approvedDd = document.createElement("dd");
    approvedDd.appendChild(document.createTextNode(relationship.approved === true ? "Sì" : "No"));
    approvedDd.appendChild(document.createTextNode(" "));
    approvedDd.appendChild(el("code", "state-raw", "approved: " + String(relationship.approved === true)));
    appendDefNode(list, "Relazione approvata", approvedDd);
    appendDef(list, "Base della relazione (basis)", relationship.basis, "Non disponibile.", false);
    appendDef(list, "Codice fonte (source_code_raw)", relationship.source_code_raw, "Non disponibile.", true);
    appendDef(list, "Codice destinazione (target_code)", relationship.target_code, "Non disponibile.", true);
    appendDef(list, "Nota", relationship.note, "Nessuna nota.", false);
    box.appendChild(list);
    parent.appendChild(box);
  }

  function deriveLandPeriod(facts) {
    var years = [];
    if (Array.isArray(facts)) {
      facts.forEach(function (fact) {
        if (isPlainObject(fact) && typeof fact.header_label === "string") {
          var matches = fact.header_label.match(/\b(?:19|20)[0-9]{2}\b/g);
          if (matches) {
            matches.forEach(function (year) {
              if (years.indexOf(year) === -1) {
                years.push(year);
              }
            });
          }
        }
      });
    }
    if (years.length > 0) {
      return years.join(", ");
    }
    return "non ricavabile dalle intestazioni della fonte";
  }

  function buildFactCard(fact) {
    var card = el("article", "fact-card");
    var headerLabel = isPresentString(fact.header_label) ? fact.header_label : "Indicatore senza intestazione";
    card.appendChild(el("h4", null, headerLabel));

    var meta = el("p", "hint");
    meta.appendChild(document.createTextNode("Chiave indicatore: "));
    meta.appendChild(el("code", null, displayScalar(fact.key, "non disponibile")));
    meta.appendChild(document.createTextNode(" · Localizzatore intestazione: "));
    if (isDisplayable(fact.header_locator)) {
      meta.appendChild(el("code", null, displayScalar(fact.header_locator, "non disponibile")));
    } else {
      meta.appendChild(document.createTextNode("non disponibile"));
    }
    card.appendChild(meta);

    var list = el("dl", "detail-list");
    var valueStateRaw = typeof fact.value_state === "string" ? fact.value_state : "";
    var stateInfo = valueStateInfo(valueStateRaw);
    var stateDd = document.createElement("dd");
    appendTranslatedCode(stateDd, stateInfo.label, stateInfo.raw);
    appendDefNode(list, "Stato del valore", stateDd);

    list.appendChild(el("dt", null, "Lessema grezzo (raw_lexeme)"));
    var rawDd = document.createElement("dd");
    appendRawValue(rawDd, fact.raw_lexeme, "Non presente (nessun lessema).");
    list.appendChild(rawDd);


    list.appendChild(el("dt", null, "Testo fonte (source_text)"));
    var sourceTextDd = document.createElement("dd");
    if (typeof fact.source_text === "string") {
      if (fact.source_text === "") {
        sourceTextDd.appendChild(el("span", "null-value", "«» (stringa vuota)"));
      } else {
        sourceTextDd.appendChild(document.createTextNode(fact.source_text));
      }
    } else {
      sourceTextDd.appendChild(el("span", "null-value", "Non presente."));
    }
    list.appendChild(sourceTextDd);

    list.appendChild(el("dt", null, "Risultato in cache della formula (cached_lexeme)"));
    var cachedLexemeDd = document.createElement("dd");
    appendRawValue(cachedLexemeDd, fact.cached_lexeme, "Non presente (nessun valore in cache).");
    list.appendChild(cachedLexemeDd);

    var valueDd = document.createElement("dd");
    if (valueStateRaw === "present") {
      var valueOrigin = typeof fact.value_origin === "string" ? fact.value_origin : "";
      var resolvedValue = null;
      if (valueOrigin === "raw_lexeme") {
        resolvedValue = { token: nonBlankToken(fact.raw_lexeme), mode: "source_raw" };
      } else if (valueOrigin === "source_text") {
        resolvedValue = { token: nonBlankToken(fact.source_text), mode: "source_text" };
      } else if (valueOrigin === "cached_lexeme") {
        resolvedValue = { token: anyToken(fact.cached_lexeme), mode: "cached" };
      } else {
        var fallbackRaw = nonBlankToken(fact.raw_lexeme);
        var fallbackSource = nonBlankToken(fact.source_text);
        var fallbackCached = anyToken(fact.cached_lexeme);
        if (fallbackRaw !== null) {
          resolvedValue = { token: fallbackRaw, mode: "source_raw" };
        } else if (fallbackSource !== null) {
          resolvedValue = { token: fallbackSource, mode: "source_text" };
        } else if (fallbackCached !== null) {
          resolvedValue = { token: fallbackCached, mode: "cached" };
        }
      }
      if (resolvedValue !== null && resolvedValue.token !== null) {
        if (resolvedValue.mode === "source_raw") {
          valueDd.appendChild(document.createTextNode("Valore riportato dalla fonte: "));
          appendDisplayToken(valueDd, resolvedValue.token);
          if (tokenIsZero(resolvedValue.token)) {
            valueDd.appendChild(document.createTextNode(" — "));
            valueDd.appendChild(el("span", "zero-note", "zero riportato dalla fonte"));
          }
          valueDd.appendChild(document.createTextNode("."));
        } else if (resolvedValue.mode === "source_text") {
          valueDd.appendChild(document.createTextNode("Testo fonte riportato (source_text): "));
          appendDisplayToken(valueDd, resolvedValue.token);
          if (tokenIsZero(resolvedValue.token)) {
            valueDd.appendChild(document.createTextNode(" — "));
            valueDd.appendChild(el("span", "zero-note", "zero riportato dalla fonte"));
          }
          valueDd.appendChild(document.createTextNode("."));
        } else {
          valueDd.appendChild(document.createTextNode("Risultato in cache di formula (cached_lexeme, non valutato): "));
          appendDisplayToken(valueDd, resolvedValue.token);
          if (tokenIsZero(resolvedValue.token)) {
            valueDd.appendChild(document.createTextNode(" — zero in cache, non valutato."));
          } else {
            valueDd.appendChild(document.createTextNode("."));
          }
        }
      } else {
        valueDd.appendChild(document.createTextNode("Valore segnalato come presente, ma nessun lessema disponibile nella risposta; nessun valore viene inventato."));
      }
    } else if (valueStateRaw === "unparseable") {
      var unparseableReason = typeof fact.missing_reason === "string" ? fact.missing_reason : "";
      if (unparseableReason === "dash_token") {
        valueDd.appendChild(document.createTextNode(
          "La cella contiene un trattino: token segnaposto di assenza (motivo: dash_token), non è un valore e non è zero."));
      } else if (unparseableReason === "placeholder_token") {
        valueDd.appendChild(document.createTextNode(
          "La cella contiene un segnaposto (motivo: placeholder_token), non è un valore e non è zero."));
      } else {
        valueDd.appendChild(document.createTextNode(
          "La cella contiene un token non interpretabile" +
          (unparseableReason !== "" ? " (motivo: " + unparseableReason + ")" : "") +
          ", non è un valore e non è zero."));
      }
      var exactToken = nonBlankToken(fact.raw_lexeme);
      if (exactToken === null) {
        exactToken = nonBlankToken(fact.source_text);
      }
      if (exactToken === null) {
        exactToken = anyToken(fact.cached_lexeme);
      }
      if (exactToken !== null) {
        valueDd.appendChild(document.createTextNode(" Token esatto: "));
        appendDisplayToken(valueDd, exactToken);
        valueDd.appendChild(document.createTextNode("."));
      }
      valueDd.appendChild(document.createTextNode(
        " Il token non viene mostrato come valore riportato e non viene trattato come zero."));
    } else if (valueStateRaw === "missing") {
      var missingText = "Valore mancante nella fonte";
      if (isPresentString(fact.missing_reason)) {
        missingText += " (motivo: " + fact.missing_reason + ")";
      }
      valueDd.appendChild(document.createTextNode(missingText + ". Nessun valore viene inventato né interpretato come zero."));
    } else if (valueStateRaw === "empty") {
      var emptyText = "Cella vuota nella fonte";
      if (isPresentString(fact.missing_reason)) {
        emptyText += " (motivo: " + fact.missing_reason + ")";
      }
      valueDd.appendChild(document.createTextNode(emptyText + ". Nessun valore viene inventato né interpretato come zero."));
    } else {
      valueDd.appendChild(document.createTextNode("Stato del valore non riconosciuto" +
        (valueStateRaw ? " (" + valueStateRaw + ")" : "") + "; nessun valore viene inventato."));
    }
    appendDefNode(list, "Valore", valueDd);

    appendDef(list, "Motivo mancanza (missing_reason)", fact.missing_reason,
      valueStateRaw === "present" ? "Non applicabile (valore presente)." : "Motivo non disponibile.", false);
    appendDef(list, "Localizzatore cella (locator)", fact.locator, "Non disponibile.", true);
    appendDef(list, "Riga fonte (source_row)", fact.source_row, "Non disponibile.", false);
    appendDef(list, "Snapshot", fact.snapshot_id, "Non disponibile.", true);
    appendDef(list, "Cella fisica presente", flagText(fact.cell_present), "Non disponibile.", false);
    appendDef(list, "Formula presente", flagText(fact.formula_present), "Non disponibile.", false);
    appendDef(list, "Valore in cache presente (cached_lexeme_present)", flagText(fact.cached_lexeme_present), "Non disponibile.", false);
    if (Object.prototype.hasOwnProperty.call(fact, "value_origin")) {
      appendDef(list, "Origine del valore (value_origin)", fact.value_origin, "Non disponibile.", true);
    }
    if (Object.prototype.hasOwnProperty.call(fact, "raw_lexeme_present")) {
      appendDef(list, "Lessema grezzo presente (raw_lexeme_present)", flagText(fact.raw_lexeme_present), "Non disponibile.", false);
    }
    if (Object.prototype.hasOwnProperty.call(fact, "source_type")) {
      appendDef(list, "Tipo sorgente cella (source_type)", fact.source_type, "Non disponibile.", true);
    }
    card.appendChild(list);
    return card;
  }

  function renderLandSection(parent, land) {
    var section = el("section", "profile-block");
    var headingId = uniqueId("land-title");
    var heading = el("h3", null, "Consumo di suolo — ISPRA/SNPA");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    if (!isPlainObject(land)) {
      section.appendChild(el("p", "no-data", "Dati di consumo di suolo non disponibili per questo comune."));
      parent.appendChild(section);
      return;
    }

    var facts = Array.isArray(land.facts) ? land.facts.filter(isPlainObject) : [];
    var period = deriveLandPeriod(facts);
    section.appendChild(el("p", "hint", "Periodo di riferimento della fonte (dalle intestazioni): " + period + "."));

    if (land.available === false) {
      section.appendChild(el("p", "no-data", "Dati di consumo di suolo non disponibili per questo comune."));
    }

    renderRelationship(section, land.relationship);

    if (land.available === true) {
      if (facts.length === 0) {
        section.appendChild(el("p", "no-data", "Nessun fatto di consumo di suolo disponibile per questo comune."));
      } else {
        facts.forEach(function (fact) {
          section.appendChild(buildFactCard(fact));
        });
      }
    }

    section.appendChild(el("p", "notice",
      "I valori sono riportati dalla fonte senza conversioni di unità, senza annualizzazione e senza confronti tra anni diversi. Una cella mancante, vuota o con un token segnaposto o non interpretabile non è uno zero."));
    parent.appendChild(section);
  }

  function populateNumericCell(box, cell) {
    if (!isPlainObject(cell)) {
      box.appendChild(el("p", "null-value", "Cella numerica non disponibile nella risposta."));
      return;
    }
    var raw = cell.raw;
    var status = typeof cell.status === "string" ? cell.status : "";
    var reason = isPresentString(cell.reason) ? cell.reason : null;
    var value = cell.value;
    var valueString = typeof value === "string"
      ? value
      : (typeof value === "number" && isFinite(value) ? String(value) : null);

    var stateLine = el("p", "numeric-state");
    var stateLabel = status === "value"
      ? "Valore"
      : (status === "absent"
        ? "Assente"
        : (status === "unparseable"
          ? "Non interpretabile"
          : (status ? "Stato non riconosciuto" : "Stato non disponibile")));
    stateLine.appendChild(el("span", "badge", stateLabel));
    if (status) {
      stateLine.appendChild(document.createTextNode(" "));
      stateLine.appendChild(el("code", "state-raw", status));
    }
    box.appendChild(stateLine);

    var rawLine = el("p", "numeric-raw");
    rawLine.appendChild(el("strong", null, "Lessema grezzo: "));
    appendRawValue(rawLine, raw, "Non presente (cella assente)");
    box.appendChild(rawLine);

    if (status === "value") {
      if (valueString === null) {
        box.appendChild(el("p", "null-value", "Stato «value» ma valore non disponibile come testo; nessun valore viene inventato."));
      } else {
        var valueLine = el("p", "numeric-value");
        valueLine.appendChild(el("strong", null, "Valore: "));
        valueLine.appendChild(el("span", "value-figure", valueString));
        if (isReportedZero(valueString)) {
          valueLine.appendChild(document.createTextNode(" — "));
          valueLine.appendChild(el("span", "zero-note", "zero riportato dalla fonte"));
        }
        box.appendChild(valueLine);
      }
    } else if (status === "absent") {
      var absentText;
      if (reason === "cell_absent") {
        absentText = "Cella assente nella riga di origine (motivo: cell_absent).";
      } else if (reason === "blank_cell") {
        absentText = "Cella vuota nella fonte (motivo: blank_cell).";
      } else {
        absentText = "Cella assente o vuota nella fonte" + (reason ? " (motivo: " + reason + ")." : ".");
      }
      box.appendChild(el("p", "missing-value", absentText + " Nessun valore viene inventato."));
    } else if (status === "unparseable") {
      var unparseableText = "Valore non interpretabile con la grammatica numerica fissata (motivo: " +
        (reason || "non disponibile") + "). Non viene trattato come zero.";
      box.appendChild(el("p", "unparseable-value", unparseableText));
    } else {
      box.appendChild(el("p", "null-value", "Stato della cella numerica non riconosciuto; nessun valore viene inventato."));
    }
  }

  function buildNumericCell(label, cell) {
    var box = el("div", "numeric-cell");
    box.appendChild(el("p", "numeric-label", label));
    populateNumericCell(box, cell);
    return box;
  }

  function buildNumericTableCell(cell) {
    var box = el("div", "numeric-cell compact");
    populateNumericCell(box, cell);
    return box;
  }

  function buildDirectRecordCard(record) {
    var card = el("article", "record-card");
    var ordinal = displayScalar(record.row_ordinal, "non disponibile");
    var comune = displayScalar(record.comune_label_raw, "etichetta comune non disponibile");
    card.appendChild(el("h5", null, "Record diretto — riga " + ordinal + ": " + comune));

    var list = el("dl", "detail-list");
    appendDef(list, "Comune (etichetta fonte)", record.comune_label_raw, "Non disponibile.", false);
    appendDef(list, "Dati riferiti a (scope_label_raw)", record.scope_label_raw, "Non disponibile.", false);
    appendDef(list, "Codice ISTAT grezzo (IstatComune)", record.istat_comune_raw, "Non disponibile.", true);
    appendDef(list, "Codice ISTAT senza spazi esterni (istat_comune_trimmed)", record.istat_comune_trimmed, "Non disponibile.", true);
    card.appendChild(list);

    var numbers = isPlainObject(record.numbers) ? record.numbers : {};
    var grid = el("div", "numeric-grid");
    grid.appendChild(buildNumericCell("Popolazione", numbers.popolazione));
    grid.appendChild(buildNumericCell("Totale RU (t)", numbers.totale_ru_t));
    grid.appendChild(buildNumericCell("Percentuale RD (%)", numbers.percentuale_rd));
    card.appendChild(grid);

    var details = document.createElement("details");
    details.appendChild(el("summary", null, "Metadati della riga di origine"));
    var metaList = el("dl", "detail-list");
    appendDef(metaList, "Riga fonte (row_ordinal)", record.row_ordinal, "Non disponibile.", false);
    appendDef(metaList, "Regione (regione_raw)", record.regione_raw, "Non disponibile.", false);
    appendDef(metaList, "Provincia (provincia_raw)", record.provincia_raw, "Non disponibile.", false);
    appendDef(metaList, "Etichetta fonte (source_label)", record.source_label, "Non disponibile.", false);
    appendDef(metaList, "Snapshot", record.snapshot_id, "Non disponibile.", true);
    appendDef(metaList, "Anno di riferimento fonte (source_vintage)", record.source_vintage, "Non disponibile.", false);
    details.appendChild(metaList);
    card.appendChild(details);
    return card;
  }

  function buildReferralRecordCard(record) {
    var card = el("article", "record-card referral-card");
    var ordinal = displayScalar(record.row_ordinal, "non disponibile");
    var comune = displayScalar(record.comune_label_raw, "etichetta comune non disponibile");
    card.appendChild(el("h5", null, "Riferimento — riga " + ordinal + ": " + comune));

    var list = el("dl", "detail-list");
    appendDef(list, "Comune (etichetta fonte)", record.comune_label_raw, "Non disponibile.", false);
    appendDef(list, "Dati riferiti a (scope_label_raw)", record.scope_label_raw, "Non disponibile.", false);
    appendDef(list, "Codice ISTAT grezzo (IstatComune)", record.istat_comune_raw, "Non disponibile.", true);
    card.appendChild(list);

    var targetLine = el("p", "warning");
    targetLine.appendChild(el("strong", null, "Segnalato in un aggregato: "));
    targetLine.appendChild(document.createTextNode(displayScalar(record.scope_target_raw, "valore non disponibile")));
    card.appendChild(targetLine);

    card.appendChild(el("p", "notice", "Valori dell'aggregato non attribuiti a questo comune"));

    var withheldLine = el("p", "hint");
    withheldLine.appendChild(document.createTextNode("Valori numerici non mostrati per i record di riferimento (values_withheld: " +
      String(record.values_withheld === true) + ")."));
    if (isPresentString(record.withheld_reason)) {
      withheldLine.appendChild(document.createTextNode(" Motivo: " + record.withheld_reason));
    }
    card.appendChild(withheldLine);

    var details = document.createElement("details");
    details.appendChild(el("summary", null, "Metadati della riga di origine"));
    var metaList = el("dl", "detail-list");
    appendDef(metaList, "Riga fonte (row_ordinal)", record.row_ordinal, "Non disponibile.", false);
    appendDef(metaList, "Codice ISTAT senza spazi esterni (istat_comune_trimmed)", record.istat_comune_trimmed, "Non disponibile.", true);
    appendDef(metaList, "Regione (regione_raw)", record.regione_raw, "Non disponibile.", false);
    appendDef(metaList, "Provincia (provincia_raw)", record.provincia_raw, "Non disponibile.", false);
    appendDef(metaList, "Ambito (scope_label_raw)", record.scope_label_raw, "Non disponibile.", false);
    appendDef(metaList, "Destinazione ambito (scope_target_raw)", record.scope_target_raw, "Non disponibile.", false);
    appendDef(metaList, "Snapshot", record.snapshot_id, "Non disponibile.", true);
    appendDef(metaList, "Anno di riferimento fonte (source_vintage)", record.source_vintage, "Non disponibile.", false);
    appendDef(metaList, "Valori ritenuti (values_withheld)", flagText(record.values_withheld), "Non disponibile.", false);
    appendDef(metaList, "Motivo ritenzione (withheld_reason)", record.withheld_reason, "Non disponibile.", false);
    details.appendChild(metaList);
    card.appendChild(details);
    return card;
  }

  function renderWasteSection(parent, waste) {
    var section = el("section", "profile-block");
    var headingId = uniqueId("waste-title");
    var heading = el("h3", null, "Rifiuti urbani — ISPRA (anno di riferimento 2024)");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    if (!isPlainObject(waste)) {
      section.appendChild(el("p", "no-data", "Dati sui rifiuti urbani non disponibili per questo comune."));
      parent.appendChild(section);
      return;
    }

    section.appendChild(el("p", "hint",
      "Anno di riferimento dichiarato dalla fonte: " + displayScalar(waste.source_vintage, "non disponibile") + "."));

    renderRelationship(section, waste.relationship);

    var direct = isPlainObject(waste.direct) ? waste.direct : null;
    var referrals = isPlainObject(waste.referrals) ? waste.referrals : null;
    var directRecords = direct && Array.isArray(direct.records)
      ? direct.records.filter(isPlainObject)
      : [];
    var referralRecords = referrals && Array.isArray(referrals.records)
      ? referrals.records.filter(isPlainObject)
      : [];

    if (directRecords.length === 0 && referralRecords.length === 0) {
      section.appendChild(el("p", "no-data",
        "Nessun record diretto o di riferimento per questo comune nella fonte 2024"));
    } else {
      var directBlock = el("div", "record-block");
      directBlock.appendChild(el("h4", null, "Record diretti"));
      if (directRecords.length === 0) {
        directBlock.appendChild(el("p", "no-data", "Nessun record diretto per questo comune nella fonte 2024."));
      } else {
        directRecords.forEach(function (record) {
          directBlock.appendChild(buildDirectRecordCard(record));
        });
      }
      section.appendChild(directBlock);

      var referralBlock = el("div", "record-block");
      referralBlock.appendChild(el("h4", null, "Record di riferimento (segnalazioni in aggregati)"));
      if (referralRecords.length === 0) {
        referralBlock.appendChild(el("p", "no-data", "Nessun record di riferimento per questo comune nella fonte 2024."));
      } else {
        referralBlock.appendChild(el("p", "warning",
          "I record di riferimento segnalano il comune in un aggregato: i valori numerici dell'aggregato non vengono mostrati né attribuiti."));
        referralRecords.forEach(function (record) {
          referralBlock.appendChild(buildReferralRecordCard(record));
        });
      }
      section.appendChild(referralBlock);
    }

    var attributed = waste.aggregate_values_attributed;
    var attributionText;
    if (attributed === false) {
      attributionText = "Valori degli aggregati attribuiti a questo comune: No";
    } else if (attributed === true) {
      attributionText = "Valori degli aggregati attribuiti a questo comune: Sì (valore inatteso; l'interfaccia non attribuisce valori aggregati)";
    } else {
      attributionText = "Valori degli aggregati attribuiti a questo comune: Non dichiarato";
    }
    attributionText += " (aggregate_values_attributed: " +
      (attributed === true || attributed === false ? String(attributed) : "non disponibile") + ").";
    section.appendChild(el("p", "notice", attributionText));
    parent.appendChild(section);
  }

  function renderQuestions(container, questions) {
    if (Array.isArray(questions)) {
      var strings = questions.filter(isPresentString);
      if (strings.length === 0) {
        container.appendChild(el("p", "null-value",
          questions.length === 0 ? "Nessuna domanda elencata." : "Domande presenti ma non in formato testuale."));
        return;
      }
      var list = document.createElement("ul");
      strings.forEach(function (question) {
        list.appendChild(el("li", null, question));
      });
      container.appendChild(list);
      return;
    }
    if (isPresentString(questions)) {
      container.appendChild(el("p", null, questions));
      return;
    }
    container.appendChild(el("p", "null-value", "Nessuna domanda elencata."));
  }

  function renderProvenanceSection(parent, envelope, methodology) {
    var section = el("section", "profile-block");
    var headingId = uniqueId("provenance-title");
    var heading = el("h3", null, "Provenienza, limiti e revisione");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    section.appendChild(el("h4", null, "Provenienza"));
    if (!Array.isArray(envelope.provenance) || envelope.provenance.length === 0) {
      section.appendChild(el("p", "null-value", "Nessuna voce di provenienza disponibile."));
    } else {
      var provenanceList = el("ul", "provenance-list");
      envelope.provenance.forEach(function (item, index) {
        if (!isPlainObject(item)) {
          return;
        }
        var li = document.createElement("li");
        var card = el("article", "provenance-card");
        card.appendChild(el("h5", null, "Voce di provenienza " + (index + 1)));
        var list = el("dl", "detail-list");
        appendDef(list, "dataset_id", item.dataset_id, "Non disponibile.", true);
        appendDef(list, "publisher", item.publisher, "Non disponibile.", false);
        appendDef(list, "snapshot_id", item.snapshot_id, "Non disponibile.", true);
        appendDef(list, "reference_period", item.reference_period, "Non disponibile.", false);
        appendDef(list, "role", item.role, "Non disponibile.", false);
        appendDef(list, "source_input", item.source_input, "Non disponibile.", false);
        card.appendChild(list);
        li.appendChild(card);
        provenanceList.appendChild(li);
      });
      if (provenanceList.childNodes.length === 0) {
        section.appendChild(el("p", "null-value", "Nessuna voce di provenienza disponibile."));
      } else {
        section.appendChild(provenanceList);
      }
    }

    section.appendChild(el("h4", null, "Limiti dichiarati"));
    if (!Array.isArray(envelope.limitations) || envelope.limitations.length === 0) {
      section.appendChild(el("p", "null-value", "Nessun limite dichiarato."));
    } else {
      var limitationsList = document.createElement("ul");
      envelope.limitations.forEach(function (limitation) {
        limitationsList.appendChild(el("li", null, typeof limitation === "string" ? limitation : "Voce non disponibile."));
      });
      section.appendChild(limitationsList);
    }

    section.appendChild(el("h4", null, "Revisione metodologica"));
    if (!isPlainObject(methodology)) {
      section.appendChild(el("p", "null-value", "Stato della revisione metodologica non disponibile."));
    } else {
      var methodologyRaw = typeof methodology.status === "string" ? methodology.status : "";
      var statusLine = el("p", "methodology-status");
      statusLine.appendChild(document.createTextNode("Stato della revisione: "));
      statusLine.appendChild(el("span", "badge", methodologyStatusLabel(methodologyRaw)));
      if (methodologyRaw !== "") {
        statusLine.appendChild(document.createTextNode(" "));
        statusLine.appendChild(el("code", "state-raw", methodologyRaw));
      }
      section.appendChild(statusLine);

      var reviews = Array.isArray(methodology.reviews) ? methodology.reviews.filter(isPlainObject) : [];
      if (reviews.length === 0) {
        section.appendChild(el("p", "null-value", "Nessuna revisione metodologica elencata."));
      } else {
        reviews.forEach(function (review) {
          var card = el("article", "review-card");
          card.appendChild(el("h5", null, "Revisione " + displayScalar(review.id, "senza ID")));
          var list = el("dl", "detail-list");
          appendDef(list, "ID revisione", review.id, "Non disponibile.", true);
          var reviewStatusRaw = typeof review.status === "string" ? review.status : "";
          var reviewStatusDd = document.createElement("dd");
          if (reviewStatusRaw !== "") {
            appendTranslatedCode(reviewStatusDd, reviewStatusLabel(reviewStatusRaw), reviewStatusRaw);
          } else {
            reviewStatusDd.appendChild(el("span", "null-value", "Non disponibile."));
          }
          appendDefNode(list, "Stato revisione", reviewStatusDd);
          appendDef(list, "Categoria", review.category, "Non disponibile.", false);
          appendDef(list, "Problema", review.problem, "Non disponibile.", false);
          card.appendChild(list);
          card.appendChild(el("p", "sub-label", "Domande per gli esperti:"));
          renderQuestions(card, review.questions_for_experts);
          section.appendChild(card);
        });
      }
    }

    section.appendChild(el("p", "notice",
      "Le decisioni scientifiche e metodologiche non sono approvate da questa interfaccia. Lo stato di pubblicazione resta ritenuto (withheld)."));
    parent.appendChild(section);
  }

  function renderProfile(envelope, data, profileSerial, focusHeading, state) {
    var identity = data.identity;
    var geometry = isPlainObject(data.geometry) ? data.geometry : {};

    clearElement(state.profileContent);
    clearElement(state.profileBadges);

    state.profileTitle.textContent = identity.name + " — codice ISTAT " + identity.code;
    state.profileBadges.appendChild(el("span", "badge badge-vintage",
      "Vintage confini: " + displayScalar(identity.boundary_vintage, "non disponibile")));
    state.profileBadges.appendChild(el("span", "badge badge-internal", "Dati interni — non pubblicati"));

    var identitySection = el("section", "profile-block");
    var identityHeadingId = uniqueId("identity-title");
    var identityHeading = el("h3", null, "Identità e territorio");
    identityHeading.id = identityHeadingId;
    identitySection.setAttribute("aria-labelledby", identityHeadingId);
    identitySection.appendChild(identityHeading);

    var identityList = el("dl", "detail-list");
    appendDef(identityList, "Codice ISTAT", identity.code, "Non disponibile.", true);
    appendDef(identityList, "Nome", identity.name, "Non disponibile.", false);
    appendDef(identityList, "Vintage confini (boundary_vintage)", identity.boundary_vintage, "Non disponibile.", true);
    appendDef(identityList, "Snapshot", identity.snapshot_id, "Non disponibile.", true);
    var visibilityDd = document.createElement("dd");
    appendTranslatedCode(visibilityDd, visibilityLabel(identity.visibility), identity.visibility);
    appendDefNode(identityList, "Visibilità", visibilityDd);
    var publicationDd = document.createElement("dd");
    appendTranslatedCode(publicationDd, publicationLabel(identity.publication_state), identity.publication_state);
    appendDefNode(identityList, "Stato di pubblicazione", publicationDd);
    var geometryStatusDd = document.createElement("dd");
    var geometryStatus = geometryStatusInfo(typeof geometry.status === "string" ? geometry.status : "");
    appendTranslatedCode(geometryStatusDd, geometryStatus.label, geometryStatus.raw);
    appendDefNode(identityList, "Stato geometria", geometryStatusDd);
    appendDef(identityList, "Tipo geometria", geometry.type, "Non disponibile.", false);
    var reasonFallback = geometry.status === "valid" ? "Nessuna eccezione segnalata." : "Motivo non disponibile.";
    appendDef(identityList, "Motivo dell'eccezione geometrica", geometry.reason, reasonFallback, false);
    identitySection.appendChild(identityList);
    state.profileContent.appendChild(identitySection);

    var previewSection = el("section", "profile-block");
    var previewHeadingId = uniqueId("preview-title");
    var previewHeading = el("h3", null, "Anteprima del confine");
    previewHeading.id = previewHeadingId;
    previewSection.setAttribute("aria-labelledby", previewHeadingId);
    previewSection.appendChild(previewHeading);
    var previewBody = el("div", "geometry-preview-body");
    previewSection.appendChild(previewBody);
    state.profileContent.appendChild(previewSection);
    startGeometryPreview(previewBody, data, identity.code, profileSerial, state);

    renderLandSection(state.profileContent, data.land);
    renderWasteSection(state.profileContent, data.waste);
    renderProvenanceSection(state.profileContent, envelope, data.methodology);

    state.profileStatus.textContent = "Profilo caricato per " + identity.name + " (" + identity.code + ").";
    clearError(state.profileError);
    if (focusHeading) {
      try {
        state.profileTitle.focus();
      } catch (error) {
        /* focus is best-effort */
      }
    }
  }

  function appendResultTextCell(row, value, fallback, asCode) {
    var cell = document.createElement("td");
    if (isDisplayable(value)) {
      var text = displayScalar(value, fallback);
      if (asCode) {
        cell.appendChild(el("code", null, text));
      } else {
        cell.appendChild(document.createTextNode(text));
      }
    } else {
      cell.appendChild(el("span", "null-value", fallback));
    }
    row.appendChild(cell);
    return cell;
  }

  function buildResultRow(item, state) {
    var row = document.createElement("tr");
    appendResultTextCell(row, item.code, "Codice non disponibile", true);
    appendResultTextCell(row, item.name, "Nome non disponibile", false);

    var statusCell = document.createElement("td");
    var statusInfo = geometryStatusInfo(item.geometry_status);
    appendTranslatedCode(statusCell, statusInfo.label, statusInfo.raw);
    if (isPresentString(item.geometry_reason)) {
      statusCell.appendChild(document.createTextNode(" "));
      statusCell.appendChild(el("span", "hint", "Motivo: " + item.geometry_reason));
    }
    row.appendChild(statusCell);

    var actionCell = document.createElement("td");
    var button = el("button", "select-button", "Seleziona");
    button.type = "button";
    button.setAttribute("aria-label",
      "Seleziona il comune " + item.code + (isPresentString(item.name) ? " — " + item.name : ""));
    button.addEventListener("click", function () {
      selectMunicipality(item.code, true, state);
    });
    actionCell.appendChild(button);
    row.appendChild(actionCell);
    return row;
  }

  function appendCountRow(list, label, rawKey, value, present) {
    list.appendChild(el("dt", null, label));
    var dd = document.createElement("dd");
    dd.appendChild(el("code", "state-raw", rawKey));
    dd.appendChild(document.createTextNode(": "));
    if (!present) {
      dd.appendChild(el("span", "null-value", "Non disponibile (assente nel riepilogo)"));
    } else if (isDisplayable(value)) {
      dd.appendChild(document.createTextNode(displayScalar(value, "Non disponibile")));
    } else if (isPlainObject(value) || Array.isArray(value)) {
      renderStructuredValue(dd, value, 0);
    } else {
      dd.appendChild(el("span", "null-value", "Non disponibile"));
    }
    list.appendChild(dd);
  }

  function renderStructuredValue(parent, value, depth) {
    if (typeof value === "string") {
      if (value === "") {
        parent.appendChild(el("span", "null-value", "«» (stringa vuota)"));
      } else {
        parent.appendChild(document.createTextNode(value));
      }
      return;
    }
    if (typeof value === "number" && isFinite(value)) {
      parent.appendChild(document.createTextNode(String(value)));
      return;
    }
    if (typeof value === "boolean") {
      parent.appendChild(document.createTextNode(value ? "Sì (true)" : "No (false)"));
      return;
    }
    if (value === null || value === undefined) {
      parent.appendChild(el("span", "null-value", "Non disponibile"));
      return;
    }
    if (depth >= 3) {
      parent.appendChild(el("span", "null-value", "Struttura troppo annidata da mostrare"));
      return;
    }
    if (Array.isArray(value)) {
      if (value.length === 0) {
        parent.appendChild(el("span", "null-value", "Elenco vuoto"));
        return;
      }
      var itemList = document.createElement("ul");
      value.forEach(function (item) {
        var li = document.createElement("li");
        renderStructuredValue(li, item, depth + 1);
        itemList.appendChild(li);
      });
      parent.appendChild(itemList);
      return;
    }
    if (isPlainObject(value)) {
      var keys = Object.keys(value);
      if (keys.length === 0) {
        parent.appendChild(el("span", "null-value", "Nessuna voce"));
        return;
      }
      var nestedList = el("dl", "detail-list compact-list");
      keys.forEach(function (key) {
        nestedList.appendChild(el("dt", null, key));
        var dd = document.createElement("dd");
        renderStructuredValue(dd, value[key], depth + 1);
        nestedList.appendChild(dd);
      });
      parent.appendChild(nestedList);
      return;
    }
    parent.appendChild(el("span", "null-value", "Valore non disponibile"));
  }

  function renderSummary(data, state) {
    clearElement(state.summaryContent);
    state.summaryContent.hidden = false;
    state.summaryContent.appendChild(el("h3", null, "Riepilogo di ambiti, conteggi e periodi"));

    state.summaryContent.appendChild(el("h4", null, "Conteggi di confini e geometrie"));
    var boundaryList = el("dl", "detail-list");
    appendDef(boundaryList, "Numero di confini (boundary_count)", data.boundary_count, "Non disponibile.", false);
    state.summaryContent.appendChild(boundaryList);

    var geometryCounts = isPlainObject(data.geometry_status_counts) ? data.geometry_status_counts : null;
    var geometryList = el("dl", "detail-list");
    if (!geometryCounts) {
      appendDef(geometryList, "Conteggi di stato geometria", null, "Conteggi di stato geometria non disponibili.", false);
    } else {
      var knownGeometry = ["valid", "invalid_geometry", "null_geometry"];
      knownGeometry.forEach(function (key) {
        appendCountRow(geometryList, "Geometria: " + geometryStatusInfo(key).label, key,
          geometryCounts[key], Object.prototype.hasOwnProperty.call(geometryCounts, key));
      });
      Object.keys(geometryCounts).sort().forEach(function (key) {
        if (knownGeometry.indexOf(key) !== -1) {
          return;
        }
        appendCountRow(geometryList, "Stato geometria: " + key, key, geometryCounts[key], true);
      });
    }
    state.summaryContent.appendChild(geometryList);

    state.summaryContent.appendChild(el("h4", null, "Riepilogo rifiuti urbani"));
    var wasteSummary = isPlainObject(data.waste) ? data.waste : null;
    if (!wasteSummary) {
      state.summaryContent.appendChild(el("p", "null-value", "Riepilogo rifiuti urbani non disponibile."));
    } else {
      var wasteList = el("dl", "detail-list");
      appendDef(wasteList, "Anno di riferimento fonte (source_vintage)", wasteSummary.source_vintage, "Non disponibile.", false);
      appendDef(wasteList, "Record non vuoti (nonempty_record_count)", wasteSummary.nonempty_record_count, "Non disponibile.", false);
      appendDef(wasteList, "Record fisicamente vuoti (physical_blank_record_count)", wasteSummary.physical_blank_record_count, "Non disponibile.", false);
      appendDef(wasteList, "Record di riferimento con valori numerici ritenuti (referral_numeric_withheld_count)", wasteSummary.referral_numeric_withheld_count, "Non disponibile.", false);
      state.summaryContent.appendChild(wasteList);

      state.summaryContent.appendChild(el("h5", null, "Conteggi per ambito (scope_counts)"));
      var scopeList = el("dl", "detail-list");
      var scopeCounts = isPlainObject(wasteSummary.scope_counts) ? wasteSummary.scope_counts : null;
      var scopeDefs = [
        { key: "direct", label: "Diretti (Comune)" },
        { key: "referral", label: "Riferimenti (Vedi aggregazione)" },
        { key: "aggregate", label: "Aggregati (Aggregazione)" },
        { key: "footer", label: "Piè di pagina (Note:)" },
        { key: "unknown", label: "Non classificati (unknown)" }
      ];
      if (!scopeCounts) {
        appendDef(scopeList, "Conteggi per ambito", null, "Conteggi per ambito non disponibili.", false);
      } else {
        scopeDefs.forEach(function (definition) {
          appendCountRow(scopeList, definition.label, definition.key, scopeCounts[definition.key],
            Object.prototype.hasOwnProperty.call(scopeCounts, definition.key));
        });
        Object.keys(scopeCounts).sort().forEach(function (key) {
          if (key === "direct" || key === "referral" || key === "aggregate" || key === "footer" || key === "unknown") {
            return;
          }
          appendCountRow(scopeList, "Altro ambito", key, scopeCounts[key], true);
        });
      }
      state.summaryContent.appendChild(scopeList);

      state.summaryContent.appendChild(el("h5", null, "Conteggi dei candidati (candidate_counts)"));
      var candidateList = el("dl", "detail-list");
      var candidateCounts = isPlainObject(wasteSummary.candidate_counts) ? wasteSummary.candidate_counts : null;
      if (!candidateCounts) {
        appendDef(candidateList, "Conteggi candidati", null, "Conteggi dei candidati non disponibili.", false);
      } else {
        var candidateKeys = Object.keys(candidateCounts).sort();
        if (candidateKeys.length === 0) {
          appendDef(candidateList, "Conteggi candidati", null, "Nessun conteggio di candidati presente.", false);
        } else {
          candidateKeys.forEach(function (key) {
            appendCountRow(candidateList, "Candidato: " + key, key, candidateCounts[key], true);
          });
        }
      }
      state.summaryContent.appendChild(candidateList);
      state.summaryContent.appendChild(el("p", "hint",
        "I conteggi dei candidati sono corrispondenze lessicali di audit e non costituiscono associazioni geografiche o temporali approvate."));
    }

    state.summaryContent.appendChild(el("h4", null, "Riepilogo consumo di suolo"));
    var landSummary = data.land;
    if (isPlainObject(landSummary)) {
      var landList = el("dl", "detail-list");
      var landKeys = Object.keys(landSummary).sort();
      if (landKeys.length === 0) {
        appendDef(landList, "Riepilogo suolo", null, "Nessuna voce di riepilogo disponibile.", false);
      } else {
        landKeys.forEach(function (key) {
          landList.appendChild(el("dt", null, key));
          var dd = document.createElement("dd");
          renderStructuredValue(dd, landSummary[key], 0);
          landList.appendChild(dd);
        });
      }
      state.summaryContent.appendChild(landList);
    } else if (landSummary === null || landSummary === undefined) {
      state.summaryContent.appendChild(el("p", "null-value", "Riepilogo consumo di suolo non disponibile."));
    } else {
      var landParagraph = el("p");
      renderStructuredValue(landParagraph, landSummary, 0);
      state.summaryContent.appendChild(landParagraph);
    }

    var missingList = el("dl", "detail-list");
    var missingDd = document.createElement("dd");
    var missing = data.land_missing_cells;
    if (typeof missing === "number" && isFinite(missing)) {
      missingDd.appendChild(document.createTextNode(String(missing)));
    } else if (Array.isArray(missing)) {
      missingDd.appendChild(document.createTextNode(String(missing.length) + " voci"));
    } else if (missing === null || missing === undefined) {
      missingDd.appendChild(el("span", "null-value", "Non disponibile"));
    } else {
      renderStructuredValue(missingDd, missing, 0);
    }
    appendDefNode(missingList, "Celle mancanti di consumo di suolo (land_missing_cells)", missingDd);
    state.summaryContent.appendChild(missingList);

    state.summaryContent.appendChild(el("h4", null, "Periodi di riferimento"));
    var referencePeriods = isPlainObject(data.reference_periods) ? data.reference_periods : null;
    if (!referencePeriods) {
      state.summaryContent.appendChild(el("p", "null-value", "Periodi di riferimento non disponibili."));
    } else {
      var periodList = el("dl", "detail-list");
      appendDef(periodList, "Vintage confini (boundary_vintage)", referencePeriods.boundary_vintage, "Non disponibile.", false);
      periodList.appendChild(el("dt", null, "Intestazioni consumo di suolo (land_headers)"));
      var landHeadersDd = document.createElement("dd");
      if (referencePeriods.land_headers === null || referencePeriods.land_headers === undefined) {
        landHeadersDd.appendChild(el("span", "null-value", "Non disponibile"));
      } else {
        renderStructuredValue(landHeadersDd, referencePeriods.land_headers, 0);
      }
      periodList.appendChild(landHeadersDd);
      appendDef(periodList, "Anno di riferimento rifiuti (waste_source_vintage)", referencePeriods.waste_source_vintage, "Non disponibile.", false);
      state.summaryContent.appendChild(periodList);
    }
  }

  function buildAggregateRow(item) {
    var row = document.createElement("tr");
    appendResultTextCell(row, item.row_ordinal, "Non disponibile", false);
    appendResultTextCell(row, item.source_vintage, "Non disponibile", false);

    var scopeCell = document.createElement("td");
    scopeCell.appendChild(document.createTextNode(displayScalar(item.scope_label_raw, "Non disponibile")));
    if (isPresentString(item.scope)) {
      scopeCell.appendChild(document.createTextNode(" "));
      scopeCell.appendChild(el("code", "state-raw", item.scope));
    }
    row.appendChild(scopeCell);

    appendResultTextCell(row, item.scope_target_raw, "Non disponibile", false);
    appendResultTextCell(row, item.regione_raw, "Non disponibile", false);
    appendResultTextCell(row, item.provincia_raw, "Non disponibile", false);
    appendResultTextCell(row, item.comune_label_raw, "Non disponibile", false);
    appendResultTextCell(row, item.istat_comune_raw, "Non disponibile", true);

    var attributionCell = document.createElement("td");
    attributionCell.textContent = displayScalar(item.municipality_attribution, "Nessuna attribuzione comunale");
    row.appendChild(attributionCell);

    var numbers = isPlainObject(item.numbers) ? item.numbers : {};
    var numberKeys = ["popolazione", "totale_ru_t", "percentuale_rd"];
    numberKeys.forEach(function (key) {
      var cell = document.createElement("td");
      cell.appendChild(buildNumericTableCell(numbers[key]));
      row.appendChild(cell);
    });
    return row;
  }

  function renderAggregatesPage(envelope, append, state) {
    var data = envelope.data;
    if (!append) {
      clearElement(state.aggregatesBody);
      state.aggregatesRendered = 0;
    }
    var items = data.items;
    if (items.length > 0) {
      var fragment = document.createDocumentFragment();
      items.forEach(function (item) {
        fragment.appendChild(buildAggregateRow(item));
      });
      state.aggregatesBody.appendChild(fragment);
      state.aggregatesRendered += items.length;
    }
    if (state.aggregatesRendered > 0) {
      state.aggregatesContent.hidden = false;
      state.aggregatesEmpty.hidden = true;
    } else {
      state.aggregatesContent.hidden = true;
      state.aggregatesEmpty.hidden = false;
      state.aggregatesEmpty.textContent = "Nessun record di aggregato rifiuti disponibile nel rilascio.";
    }
    var totalText = typeof data.total === "number" && isFinite(data.total) ? String(data.total) : "non disponibile";
    state.aggregatesStatus.textContent = "Mostrati " + state.aggregatesRendered + " aggregati su " + totalText +
      ". I valori degli aggregati non sono attribuiti ai comuni.";
    state.aggregatesCaption.textContent = "Aggregati rifiuti — valori di ambito non attribuiti ai comuni (fonte ISPRA).";

    var cursor = isPresentString(envelope.next_cursor) ? envelope.next_cursor : null;
    state.aggregatesCursor = cursor;
    if (cursor) {
      state.aggregatesMore.hidden = false;
      state.aggregatesMore.disabled = false;
      state.aggregatesMore.textContent = "Carica altri aggregati";
    } else {
      state.aggregatesMore.hidden = true;
      state.aggregatesMore.disabled = true;
      state.aggregatesMore.textContent = "Carica altri aggregati";
    }
  }

  function loadAggregatesPage(cursor, append, requestSerial, state) {
    var url = buildReleaseUrl(state.release,
      "/waste/aggregates?limit=" + AGGREGATES_LIMIT +
      (isPresentString(cursor) ? "&cursor=" + encodeURIComponent(cursor) : ""));
    return fetchJsonEnvelope(url, validateAggregatesData).then(function (envelope) {
      if (requestSerial !== undefined && requestSerial !== state.aggregatesRequestSerial) {
        return;
      }
      clearError(state.aggregatesError);
      try {
        renderAggregatesPage(envelope, append, state);
      } catch (renderError) {
        showError(state.aggregatesError, "Risposta del servizio API interno non interpretabile durante il caricamento degli aggregati.");
        if (append) {
          state.aggregatesMore.disabled = false;
          state.aggregatesMore.textContent = "Carica altri aggregati";
        }
      }
    }, function (error) {
      if (requestSerial !== undefined && requestSerial !== state.aggregatesRequestSerial) {
        return;
      }
      showError(state.aggregatesError, withRetryHint(errorText(error, "Impossibile caricare gli aggregati rifiuti.")));
      if (append) {
        state.aggregatesMore.disabled = false;
        state.aggregatesMore.textContent = "Carica altri aggregati";
        if (isPresentString(state.aggregatesCursor)) {
          state.aggregatesMore.hidden = false;
        }
      } else {
        state.aggregatesStatus.textContent = "Caricamento degli aggregati rifiuti non riuscito.";
      }
    });
  }

  function loadWasteSummary(requestSerial, state) {
    var url = buildReleaseUrl(state.release, "/waste/summary");
    return fetchJsonEnvelope(url, validateSummaryData).then(function (envelope) {
      if (requestSerial !== undefined && requestSerial !== state.aggregatesRequestSerial) {
        return;
      }
      clearError(state.summaryError);
      try {
        state.summaryData = envelope.data;
        renderSummary(envelope.data, state);
      } catch (renderError) {
        showError(state.summaryError, "Risposta del servizio API interno non interpretabile durante il riepilogo di ambiti e conteggi.");
      }
    }, function (error) {
      if (requestSerial !== undefined && requestSerial !== state.aggregatesRequestSerial) {
        return;
      }
      showError(state.summaryError, withRetryHint(errorText(error, "Impossibile caricare il riepilogo di ambiti e conteggi.")));
    });
  }

  function searchUrl(query, cursor, state) {
    var url = buildReleaseUrl(state.release,
      "/municipalities?q=" + encodeURIComponent(query) + "&limit=" + SEARCH_LIMIT);
    if (isPresentString(cursor)) {
      url += "&cursor=" + encodeURIComponent(cursor);
    }
    return url;
  }

  function updateSearchResultsChrome(query, total, shown, state) {
    var totalText = typeof total === "number" && isFinite(total) ? String(total) : "non disponibile";
    var queryLabel = query !== "" ? " per «" + query + "»" : " (elenco iniziale)";
    if (shown > 0) {
      state.searchResultsWrap.hidden = false;
      state.searchEmpty.hidden = true;
      state.searchCaption.textContent = "Risultati della ricerca comuni" + queryLabel + ": " +
        shown + " mostrati di " + totalText + " totali.";
      state.searchStatus.textContent = "Mostrati " + shown + " di " + totalText + " comuni" + queryLabel + ".";
    } else {
      state.searchResultsWrap.hidden = true;
      state.searchEmpty.hidden = false;
      var exactCode = /^[0-9]{6}$/.test(query);
      if (exactCode) {
        state.searchEmpty.textContent = "Nessun comune trovato per il codice ISTAT «" + query +
          "». Verifica che siano presenti tutte e 6 le cifre, compresi gli eventuali zeri iniziali.";
      } else if (query !== "") {
        state.searchEmpty.textContent = "Nessun comune trovato per «" + query +
          "». Prova con un altro nome o con il codice ISTAT di 6 cifre.";
      } else {
        state.searchEmpty.textContent = "Nessun comune disponibile nel rilascio interno.";
      }
      state.searchStatus.textContent = "Nessun risultato" + (query !== "" ? " per «" + query + "»" : "") + ".";
    }
    if (isPresentString(state.searchCursor)) {
      state.searchMore.hidden = false;
      state.searchMore.disabled = false;
      state.searchMore.textContent = "Carica altri risultati";
    } else {
      state.searchMore.hidden = true;
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Carica altri risultati";
    }
  }

  function setSearchBusy(busy, state) {
    state.searchSubmit.disabled = busy || !state.ready;
    state.searchSection.setAttribute("aria-busy", busy ? "true" : "false");
  }

  function runSearch(query, append, state) {
    if (!state.ready) {
      return;
    }
    if (append && !isPresentString(state.searchCursor)) {
      return;
    }
    if (append) {
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Caricamento…";
    } else {
      state.searchRequestSerial += 1;
      state.searchQuery = query;
      state.searchCursor = null;
      state.searchItems = [];
      state.searchTotal = null;
      clearError(state.searchError);
      state.searchEmpty.hidden = true;
      state.searchResultsWrap.hidden = true;
      state.searchMore.hidden = true;
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Carica altri risultati";
      clearElement(state.searchResultsBody);
      state.searchStatus.textContent = "Ricerca in corso…";
    }
    var serial = state.searchRequestSerial;
    var requestQuery = append ? state.searchQuery : query;
    var cursor = append ? state.searchCursor : null;
    setSearchBusy(true, state);

    fetchJsonEnvelope(searchUrl(requestQuery, cursor, state), validateMunicipalityListData).then(function (envelope) {
      if (serial !== state.searchRequestSerial) {
        return;
      }
      try {
        var items = envelope.data.items;
        if (!append) {
          clearElement(state.searchResultsBody);
          state.searchItems = [];
        }
        var fragment = document.createDocumentFragment();
        items.forEach(function (item) {
          state.searchItems.push(item);
          fragment.appendChild(buildResultRow(item, state));
        });
        state.searchResultsBody.appendChild(fragment);
        state.searchTotal = envelope.data.total;
        state.searchCursor = isPresentString(envelope.next_cursor) ? envelope.next_cursor : null;
        clearError(state.searchError);
        updateSearchResultsChrome(requestQuery, envelope.data.total, state.searchItems.length, state);
      } catch (renderError) {
        showError(state.searchError, "Risposta del servizio API interno non interpretabile durante la ricerca.");
      }
      setSearchBusy(false, state);
    }, function (error) {
      if (serial !== state.searchRequestSerial) {
        return;
      }
      setSearchBusy(false, state);
      var message = error && error.apiStatus === 404
        ? "Ricerca non disponibile nel rilascio interno (HTTP 404). Verifica la configurazione del rilascio e riprova."
        : errorText(error, "Impossibile eseguire la ricerca dei comuni.");
      showError(state.searchError, withRetryHint(message));
      if (append) {
        if (isPresentString(state.searchCursor)) {
          state.searchMore.hidden = false;
          state.searchMore.disabled = false;
          state.searchMore.textContent = "Carica altri risultati";
        }
      } else {
        state.searchStatus.textContent = "Ricerca non riuscita.";
        state.searchResultsWrap.hidden = true;
        state.searchEmpty.hidden = true;
      }
    });
  }

  function loadProfile(code, focusHeading, state) {
    state.profileRequestSerial += 1;
    var serial = state.profileRequestSerial;
    state.geometryRequestSerial += 1;
    state.currentCode = code;

    clearError(state.profileError);
    clearElement(state.profileBadges);
    clearElement(state.profileContent);
    state.profileSection.hidden = false;
    state.profileSection.setAttribute("aria-busy", "true");
    state.profileTitle.textContent = "Caricamento del profilo del comune " + code + "…";
    state.profileStatus.textContent = "Caricamento del profilo del comune " + code + "…";

    var url = buildReleaseUrl(state.release,
      "/municipalities/" + encodeURIComponent(state.vintage) + "/" + encodeURIComponent(code));
    fetchJsonEnvelope(url, validateProfileData).then(function (envelope) {
      if (serial !== state.profileRequestSerial) {
        return;
      }
      try {
        renderProfile(envelope, envelope.data, serial, focusHeading, state);
      } catch (renderError) {
        clearElement(state.profileBadges);
        clearElement(state.profileContent);
        state.profileTitle.textContent = "Profilo comune non disponibile";
        state.profileStatus.textContent = "Profilo non disponibile.";
        showError(state.profileError, "Risposta del servizio API interno non interpretabile durante il profilo del comune.");
      }
      state.profileSection.setAttribute("aria-busy", "false");
    }, function (error) {
      if (serial !== state.profileRequestSerial) {
        return;
      }
      state.profileSection.setAttribute("aria-busy", "false");
      clearElement(state.profileBadges);
      clearElement(state.profileContent);
      state.profileTitle.textContent = "Profilo comune non disponibile";
      state.profileStatus.textContent = "Caricamento del profilo non riuscito.";
      var message;
      if (error && error.apiStatus === 404) {
        message = "Comune non trovato o non disponibile nel rilascio interno (HTTP 404). Verifica il codice ISTAT di 6 cifre e riprova.";
      } else {
        message = withRetryHint(errorText(error, "Impossibile caricare il profilo del comune."));
      }
      showError(state.profileError, message);
    });
  }

  function selectMunicipality(code, updateUrl, state) {
    if (!state.ready) {
      return;
    }
    if (typeof code !== "string" || !/^[0-9]{6}$/.test(code)) {
      state.profileSection.hidden = false;
      clearElement(state.profileBadges);
      clearElement(state.profileContent);
      state.profileTitle.textContent = "Profilo comune non disponibile";
      state.profileStatus.textContent = "Codice ISTAT non valido.";
      showError(state.profileError,
        "Codice ISTAT non valido: atteso un codice di 6 cifre, compresi gli eventuali zeri iniziali.");
      return;
    }
    if (updateUrl) {
      updateUrlCode(code);
    }
    loadProfile(code, true, state);
  }

  function init() {
    var servicePanel = document.getElementById("service-panel");
    var serviceMessage = document.getElementById("service-message");
    var serviceRetry = document.getElementById("service-retry");
    var searchSection = document.getElementById("search-section");
    var searchForm = document.getElementById("search-form");
    var searchInput = document.getElementById("search-input");
    var searchSubmit = document.getElementById("search-submit");
    var searchStatus = document.getElementById("search-status");
    var searchError = document.getElementById("search-error");
    var searchResultsWrap = document.getElementById("search-results-wrap");
    var searchCaption = document.getElementById("search-caption");
    var searchResultsBody = document.getElementById("search-results-body");
    var searchEmpty = document.getElementById("search-empty");
    var searchMore = document.getElementById("search-more");
    var profileSection = document.getElementById("profile-section");
    var profileTitle = document.getElementById("profile-title");
    var profileBadges = document.getElementById("profile-badges");
    var profileStatus = document.getElementById("profile-status");
    var profileError = document.getElementById("profile-error");
    var profileContent = document.getElementById("profile-content");
    var aggregatesSection = document.getElementById("aggregates-section");
    var aggregatesLoad = document.getElementById("aggregates-load");
    var aggregatesStatus = document.getElementById("aggregates-status");
    var summaryError = document.getElementById("summary-error");
    var summaryContent = document.getElementById("summary-content");
    var aggregatesError = document.getElementById("aggregates-error");
    var aggregatesContent = document.getElementById("aggregates-content");
    var aggregatesCaption = document.getElementById("aggregates-caption");
    var aggregatesBody = document.getElementById("aggregates-body");
    var aggregatesMore = document.getElementById("aggregates-more");
    var aggregatesEmpty = document.getElementById("aggregates-empty");
    var footerRelease = document.getElementById("footer-release");

    if (!servicePanel || !serviceMessage || !serviceRetry ||
        !searchSection || !searchForm || !searchInput || !searchSubmit ||
        !searchStatus || !searchError || !searchResultsWrap || !searchCaption ||
        !searchResultsBody || !searchEmpty || !searchMore ||
        !profileSection || !profileTitle || !profileBadges || !profileStatus ||
        !profileError || !profileContent || !aggregatesSection || !aggregatesLoad ||
        !aggregatesStatus || !summaryError || !summaryContent || !aggregatesError ||
        !aggregatesContent || !aggregatesCaption || !aggregatesBody || !aggregatesMore ||
        !aggregatesEmpty || !footerRelease) {
      return;
    }

    var state = {
      ready: false,
      release: null,
      vintage: null,
      searchQuery: "",
      searchCursor: null,
      searchItems: [],
      searchTotal: null,
      searchRequestSerial: 0,
      profileRequestSerial: 0,
      geometryRequestSerial: 0,
      aggregatesRequestSerial: 0,
      aggregatesCursor: null,
      aggregatesRendered: 0,
      summaryData: null,
      currentCode: null,
      servicePanel: servicePanel,
      serviceMessage: serviceMessage,
      searchSection: searchSection,
      searchForm: searchForm,
      searchInput: searchInput,
      searchSubmit: searchSubmit,
      searchStatus: searchStatus,
      searchError: searchError,
      searchResultsWrap: searchResultsWrap,
      searchCaption: searchCaption,
      searchResultsBody: searchResultsBody,
      searchEmpty: searchEmpty,
      searchMore: searchMore,
      profileSection: profileSection,
      profileTitle: profileTitle,
      profileBadges: profileBadges,
      profileStatus: profileStatus,
      profileError: profileError,
      profileContent: profileContent,
      aggregatesSection: aggregatesSection,
      aggregatesLoad: aggregatesLoad,
      aggregatesStatus: aggregatesStatus,
      summaryError: summaryError,
      summaryContent: summaryContent,
      aggregatesError: aggregatesError,
      aggregatesContent: aggregatesContent,
      aggregatesCaption: aggregatesCaption,
      aggregatesBody: aggregatesBody,
      aggregatesMore: aggregatesMore,
      aggregatesEmpty: aggregatesEmpty,
      footerRelease: footerRelease
    };

    function showServiceError(detail) {
      var message = "Il servizio API interno non è disponibile o la configurazione non è valida: il servizio API interno deve essere avviato e la pagina va aperta tramite il servizio same-origin, non come file locale.";
      if (isPresentString(detail)) {
        message += " Dettaglio: " + detail;
      }
      message += " Avvia il servizio API interno, poi ricarica la pagina o premi «Riprova».";
      serviceMessage.textContent = message;
      servicePanel.hidden = false;
      state.ready = false;
      searchInput.disabled = true;
      searchSubmit.disabled = true;
      aggregatesLoad.disabled = true;
      searchStatus.textContent = "Servizio API interno non disponibile.";
      footerRelease.textContent = "Rilascio API: non disponibile.";
    }

    serviceRetry.addEventListener("click", function () {
      try {
        window.location.reload();
      } catch (error) {
        /* reload unavailable: keep the message visible */
      }
    });

    searchForm.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!state.ready) {
        return;
      }
      var query = searchInput.value.trim();
      runSearch(query, false, state);
    });

    searchMore.addEventListener("click", function () {
      if (!state.ready || !isPresentString(state.searchCursor)) {
        return;
      }
      runSearch(state.searchQuery, true, state);
    });

    aggregatesLoad.addEventListener("click", function () {
      if (!state.ready) {
        return;
      }
      state.aggregatesRequestSerial += 1;
      var serial = state.aggregatesRequestSerial;
      aggregatesLoad.disabled = true;
      aggregatesSection.setAttribute("aria-busy", "true");
      aggregatesStatus.textContent = "Caricamento di ambiti e aggregati rifiuti…";
      clearError(summaryError);
      clearError(aggregatesError);
      state.aggregatesCursor = null;
      aggregatesMore.hidden = true;
      aggregatesMore.disabled = true;
      var summaryPromise = loadWasteSummary(serial, state);
      var aggregatesPromise = loadAggregatesPage(null, false, serial, state);
      Promise.all([summaryPromise, aggregatesPromise]).then(function () {
        if (serial !== state.aggregatesRequestSerial) {
          return;
        }
        aggregatesLoad.disabled = false;
        aggregatesSection.setAttribute("aria-busy", "false");
      }, function () {
        if (serial !== state.aggregatesRequestSerial) {
          return;
        }
        aggregatesLoad.disabled = false;
        aggregatesSection.setAttribute("aria-busy", "false");
      });
    });

    aggregatesMore.addEventListener("click", function () {
      if (!state.ready || !isPresentString(state.aggregatesCursor)) {
        return;
      }
      var serial = state.aggregatesRequestSerial;
      aggregatesMore.disabled = true;
      aggregatesMore.textContent = "Caricamento…";
      loadAggregatesPage(state.aggregatesCursor, true, serial, state);
    });

    var configError = validateConfig(window.EDH_MUNICIPALITY_CONFIG);
    if (configError) {
      showServiceError(configError);
      return;
    }
    if (typeof window.fetch !== "function") {
      showServiceError("Il browser non supporta fetch, necessario per interrogare il servizio API interno.");
      return;
    }

    state.release = window.EDH_MUNICIPALITY_CONFIG.product_release;
    state.vintage = window.EDH_MUNICIPALITY_CONFIG.boundary_vintage;
    state.ready = true;
    searchInput.disabled = false;
    searchSubmit.disabled = false;
    aggregatesLoad.disabled = false;
    footerRelease.textContent = "Rilascio API: " + state.release + ".";
    searchStatus.textContent = "Caricamento dei comuni dal servizio API interno…";

    var codeParam = getQueryParam("code");
    if (codeParam !== null && codeParam !== "") {
      if (/^[0-9]{6}$/.test(codeParam)) {
        searchInput.value = codeParam;
        runSearch(codeParam, false, state);
        loadProfile(codeParam, false, state);
      } else {
        profileSection.hidden = false;
        profileTitle.textContent = "Profilo comune non disponibile";
        profileStatus.textContent = "Collegamento al profilo non valido.";
        showError(profileError,
          "Codice ISTAT nel collegamento non valido: atteso un codice di 6 cifre, compresi gli eventuali zeri iniziali.");
        runSearch("", false, state);
      }
    } else {
      runSearch("", false, state);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
