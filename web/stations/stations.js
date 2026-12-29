"use strict";

/*
 * Internal GRINS Monitoring Station Explorer.
 *
 * Static, same-origin browser view for the internal read-only stations API.
 * All data comes from /v1/releases/{release}/stations/... as validated JSON
 * envelopes; no external network request, external asset or publisher fetch
 * is used. Every string is rendered with textContent and DOM APIs only.
 */
(function () {
  var SVG_NS = "http://www.w3.org/2000/svg";
  var SEARCH_LIMIT = 20;
  var VARIABLES_LIMIT = 100;
  var WITHDRAWN_ELIGIBLE = "Ritenduti — in attesa di regola approvata";
  var GRID_WARNING = "Griglia completa non prova copertura osservativa né disponibilità di misurazioni";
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

  function appendRawDef(list, term, value, absentLabel) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    appendRawValue(dd, value, absentLabel || "Non presente.");
    list.appendChild(dd);
    return dd;
  }

  function appendStructuredDef(list, term, value, fallback) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    if (value === null || value === undefined) {
      dd.appendChild(el("span", "null-value", fallback || "Non disponibile"));
    } else if (isPlainObject(value) || Array.isArray(value)) {
      renderStructuredValue(dd, value, 0);
    } else {
      dd.appendChild(document.createTextNode(displayScalar(value, fallback || "Non disponibile")));
    }
    list.appendChild(dd);
    return dd;
  }

  function appendTranslatedCode(container, label, raw, extraClass) {
    container.appendChild(el("span", "badge" + (extraClass ? " " + extraClass : ""), label));
    if (isPresentString(raw)) {
      container.appendChild(document.createTextNode(" "));
      container.appendChild(el("code", "state-raw", raw));
    }
  }

  function appendStatusDef(list, term, label, raw) {
    var dd = document.createElement("dd");
    appendTranslatedCode(dd, label, raw);
    appendDefNode(list, term, dd);
    return dd;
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

  function coordinateStatusInfo(raw) {
    if (raw === "valid") {
      return { label: "Valida", raw: "valid" };
    }
    if (raw === "outside_expected_bbox") {
      return { label: "Fuori riquadro Italia atteso", raw: "outside_expected_bbox" };
    }
    if (raw === "ambiguous_duplicate_coordinate_pair") {
      return { label: "Coppia di coordinate duplicata ambigua", raw: "ambiguous_duplicate_coordinate_pair" };
    }
    if (raw === "invalid_coordinate") {
      return { label: "Coordinate non valide", raw: "invalid_coordinate" };
    }
    if (raw === "missing_coordinate") {
      return { label: "Coordinate mancanti", raw: "missing_coordinate" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato coordinate non riconosciuto", raw: raw };
    }
    return { label: "Stato coordinate non disponibile", raw: null };
  }

  function altitudeStatusInfo(raw) {
    if (raw === "parsed") {
      return { label: "Interpretata", raw: "parsed" };
    }
    if (raw === "unparseable") {
      return { label: "Non interpretabile", raw: "unparseable" };
    }
    if (raw === "missing") {
      return { label: "Mancante", raw: "missing" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato quota non riconosciuto", raw: raw };
    }
    return { label: "Stato quota non disponibile", raw: null };
  }

  function gridStatusInfo(raw) {
    if (raw === "complete_calendar_grid" || raw === "complete") {
      return { label: "Completa", raw: raw };
    }
    if (raw === "partial_calendar_grid" || raw === "partial") {
      return { label: "Parziale", raw: raw };
    }
    if (isPresentString(raw)) {
      return { label: "Stato griglia non riconosciuto", raw: raw };
    }
    return { label: "Stato griglia non disponibile", raw: null };
  }

  function geometricCandidateStatusLabel(raw) {
    if (raw === "not_computed_pending_review") {
      return "Non calcolato — in attesa di revisione";
    }
    return isPresentString(raw) ? "Stato candidato non riconosciuto" : "Stato candidato non disponibile";
  }

  function familyLabel(raw) {
    if (raw === "air_processed_summary") {
      return "Aria (AQ)";
    }
    if (raw === "climate_covariate") {
      return "Clima (CL)";
    }
    return isPresentString(raw) ? raw : "Non disponibile";
  }

  function variableKindLabel(raw) {
    if (raw === "air_processed_daily_statistic") {
      return "Statistica giornaliera elaborata dell'aria (AQ)";
    }
    if (raw === "climate_reanalysis_covariate") {
      return "Covariata di rianalisi climatica (CL)";
    }
    return isPresentString(raw) ? raw : "Non disponibile";
  }

  function eligibilityStatusInfo(raw) {
    if (raw === "withheld_pending_reviewed_rule") {
      return { label: WITHDRAWN_ELIGIBLE, raw: "withheld_pending_reviewed_rule" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato di eleggibilità non riconosciuto", raw: raw };
    }
    return { label: "Stato di eleggibilità non disponibile", raw: null };
  }

  function validateConfig(config) {
    if (!isPlainObject(config)) {
      return "Configurazione mancante o non valida: window.EDH_STATIONS_CONFIG non è definita.";
    }
    if (!isPresentString(config.product_release)) {
      return "product_release mancante o non valido nella configurazione.";
    }
    if (!isPresentString(config.grins_release)) {
      return "grins_release mancante o non valido nella configurazione.";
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

  function validateStationListData(data) {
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
    var optionalFields = [
      "registry_municipality_name",
      "registry_municipality_code",
      "station_type_raw",
      "station_area_raw"
    ];
    for (var index = 0; index < data.items.length; index += 1) {
      var item = data.items[index];
      if (!isPlainObject(item)) {
        return "items[" + index + "] non valido.";
      }
      if (!isPresentString(item.station_code)) {
        return "items[" + index + "].station_code non valido.";
      }
      if (typeof item.coordinate_status !== "string") {
        return "items[" + index + "].coordinate_status non valido.";
      }
      if (item.has_valid_registry_coordinate !== undefined &&
          item.has_valid_registry_coordinate !== null &&
          typeof item.has_valid_registry_coordinate !== "boolean") {
        return "items[" + index + "].has_valid_registry_coordinate non valido.";
      }
      for (var fieldIndex = 0; fieldIndex < optionalFields.length; fieldIndex += 1) {
        var field = optionalFields[fieldIndex];
        if (Object.prototype.hasOwnProperty.call(item, field) && !isPrimitiveDisplayable(item[field])) {
          return "items[" + index + "]." + field + " non valido.";
        }
      }
    }
    return null;
  }

  function validateSummaryData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto di riepilogo.";
    }
    if (typeof data.station_count !== "number" || !isFinite(data.station_count) || data.station_count < 0) {
      return "station_count non valido.";
    }
    if (!isPlainObject(data.coordinate_status_counts)) {
      return "coordinate_status_counts non valido.";
    }
    if (!isPlainObject(data.calendar_grid)) {
      return "calendar_grid non valido.";
    }
    if (!isPlainObject(data.variables)) {
      return "variables non valido.";
    }
    if (!isPlainObject(data.reference_period)) {
      return "reference_period non valido.";
    }
    if (data.station_type_counts !== undefined && data.station_type_counts !== null &&
        !isPlainObject(data.station_type_counts)) {
      return "station_type_counts non valido.";
    }
    if (data.station_area_counts !== undefined && data.station_area_counts !== null &&
        !isPlainObject(data.station_area_counts)) {
      return "station_area_counts non valido.";
    }
    return null;
  }

  function validateProfileData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto profilo.";
    }
    var sections = [
      "identity",
      "registry",
      "coordinates",
      "registry_municipality",
      "geometric_candidate",
      "calendar_grid",
      "variable_support_summary",
      "methodology"
    ];
    for (var index = 0; index < sections.length; index += 1) {
      if (!isPlainObject(data[sections[index]])) {
        return sections[index] + " non valido.";
      }
    }
    if (!isPresentString(data.identity.station_code)) {
      return "identity.station_code non valido.";
    }
    if (!isPresentString(data.identity.grins_release)) {
      return "identity.grins_release non valido.";
    }
    if (typeof data.coordinates.coordinate_status !== "string") {
      return "coordinates.coordinate_status non valido.";
    }
    if (typeof data.geometric_candidate.status !== "string") {
      return "geometric_candidate.status non valido.";
    }
    if (typeof data.calendar_grid.grid_status !== "string") {
      return "calendar_grid.grid_status non valido.";
    }
    if (typeof data.methodology.status !== "string") {
      return "methodology.status non valido.";
    }
    return null;
  }

  function validateVariablesData(data) {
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
    if (data.family !== null && data.family !== undefined && typeof data.family !== "string") {
      return "family non valido.";
    }
    if (Object.prototype.hasOwnProperty.call(data, "next_cursor") &&
        data.next_cursor !== null && data.next_cursor !== undefined &&
        (typeof data.next_cursor !== "string" || data.next_cursor === "")) {
      return "next_cursor non valido.";
    }
    for (var index = 0; index < data.items.length; index += 1) {
      var item = data.items[index];
      if (!isPlainObject(item)) {
        return "items[" + index + "] non valido.";
      }
      var requiredStrings = [
        "station_code",
        "source_column",
        "variable_family",
        "variable_kind",
        "pollutant_or_parameter"
      ];
      for (var fieldIndex = 0; fieldIndex < requiredStrings.length; fieldIndex += 1) {
        var field = requiredStrings[fieldIndex];
        if (field === "pollutant_or_parameter") {
          if (typeof item[field] !== "string") {
            return "items[" + index + "]." + field + " non valido.";
          }
        } else if (!isPresentString(item[field])) {
          return "items[" + index + "]." + field + " non valido.";
        }
      }
      var optionalFields = [
        "statistic",
        "documented_units",
        "units_status",
        "units_note",
        "variable_note",
        "eligibility_status",
        "eligible_values"
      ];
      for (var optionalIndex = 0; optionalIndex < optionalFields.length; optionalIndex += 1) {
        var optionalField = optionalFields[optionalIndex];
        if (Object.prototype.hasOwnProperty.call(item, optionalField) &&
            !isPrimitiveDisplayable(item[optionalField])) {
          return "items[" + index + "]." + optionalField + " non valido.";
        }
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

  function isValidStationCode(code) {
    if (typeof code !== "string" || code.trim() === "" || code.length > 128) {
      return false;
    }
    return !/[\/\\?#%\s\u0000-\u001f\u007f]/.test(code);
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

  function renderProvenanceList(parent, provenance) {
    if (!Array.isArray(provenance) || provenance.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessuna voce di provenienza disponibile."));
      return;
    }
    var list = el("ul", "provenance-list");
    provenance.forEach(function (item, index) {
      if (!isPlainObject(item)) {
        return;
      }
      var li = document.createElement("li");
      var card = el("article", "provenance-card");
      card.appendChild(el("h5", null, "Voce di provenienza " + (index + 1)));
      var dl = el("dl", "detail-list");
      appendDef(dl, "dataset_id", item.dataset_id, "Non disponibile.", true);
      appendDef(dl, "publisher", item.publisher, "Non disponibile.", false);
      appendDef(dl, "snapshot_id", item.snapshot_id, "Non disponibile.", true);
      appendDef(dl, "reference_period", item.reference_period, "Non disponibile.", false);
      appendDef(dl, "role", item.role, "Non disponibile.", false);
      appendDef(dl, "source_input", item.source_input, "Non disponibile.", false);
      card.appendChild(dl);
      li.appendChild(card);
      list.appendChild(li);
    });
    if (list.childNodes.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessuna voce di provenienza disponibile."));
    } else {
      parent.appendChild(list);
    }
  }

  function renderLimitationsList(parent, limitations) {
    if (!Array.isArray(limitations) || limitations.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessun limite dichiarato."));
      return;
    }
    var list = document.createElement("ul");
    limitations.forEach(function (limitation) {
      list.appendChild(el("li", null, typeof limitation === "string" ? limitation : "Voce non disponibile."));
    });
    parent.appendChild(list);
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
    var headingId = uniqueId("station-provenance-title");
    var heading = el("h3", null, "Provenienza, limiti e revisione");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    section.appendChild(el("h4", null, "Provenienza"));
    renderProvenanceList(section, envelope.provenance);
    section.appendChild(el("h4", null, "Limiti dichiarati"));
    renderLimitationsList(section, envelope.limitations);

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
      "Nessuna validazione scientifica, di esposizione, sanitaria o regolamentare è implicata da questa interfaccia. Lo stato di pubblicazione resta ritenuto (withheld)."));
    parent.appendChild(section);
  }

  function renderRawCountsBlock(parent, title, counts, emptyLabel) {
    parent.appendChild(el("h4", null, title));
    var list = el("dl", "detail-list");
    if (!isPlainObject(counts)) {
      appendDef(list, "Conteggi", null, emptyLabel || "Conteggi non disponibili.", false);
    } else {
      var keys = Object.keys(counts).sort();
      if (keys.length === 0) {
        appendDef(list, "Conteggi", null, "Nessun conteggio presente.", false);
      } else {
        keys.forEach(function (key) {
          appendCountRow(list, "Valore grezzo: " + key, key, counts[key], true);
        });
      }
    }
    parent.appendChild(list);
  }

  function renderStatusCountsBlock(list, counts, infoFn, prefix, knownOrder) {
    if (!isPlainObject(counts)) {
      appendDef(list, prefix + " — conteggi", null, "Conteggi non disponibili.", false);
      return;
    }
    var rendered = [];
    var knownRendered = 0;
    knownOrder.forEach(function (key) {
      if (!Object.prototype.hasOwnProperty.call(counts, key)) {
        return;
      }
      var info = infoFn(key);
      appendCountRow(list, prefix + ": " + info.label, key, counts[key], true);
      rendered.push(key);
      knownRendered += 1;
    });
    Object.keys(counts).sort().forEach(function (key) {
      if (rendered.indexOf(key) !== -1) {
        return;
      }
      var info = infoFn(key);
      appendCountRow(list, prefix + ": " + info.label, key, counts[key], true);
    });
    if (knownRendered === 0 && Object.keys(counts).length === 0) {
      appendDef(list, prefix + " — conteggi", null, "Nessun conteggio presente.", false);
    }
  }

  function renderSummary(envelope, state) {
    var data = envelope.data;
    clearElement(state.overviewContent);
    state.overviewContent.hidden = false;

    state.overviewContent.appendChild(el("h3", null, "Conteggi dell'archivio"));
    var stationList = el("dl", "detail-list");
    appendDef(stationList, "Numero di stazioni (station_count)", data.station_count, "Non disponibile.", false);
    state.overviewContent.appendChild(stationList);

    state.overviewContent.appendChild(el("h4", null, "Stato delle coordinate (coordinate_status_counts)"));
    var coordinateList = el("dl", "detail-list");
    var knownCoordinate = [
      "valid",
      "outside_expected_bbox",
      "ambiguous_duplicate_coordinate_pair",
      "invalid_coordinate",
      "missing_coordinate"
    ];
    renderStatusCountsBlock(coordinateList, data.coordinate_status_counts, coordinateStatusInfo,
      "Coordinate", knownCoordinate);
    state.overviewContent.appendChild(coordinateList);

    renderRawCountsBlock(state.overviewContent, "Tipi di stazione (station_type_counts)", data.station_type_counts);
    renderRawCountsBlock(state.overviewContent, "Aree di stazione (station_area_counts)", data.station_area_counts);

    state.overviewContent.appendChild(el("h4", null, "Griglia calendario (calendar_grid)"));
    state.overviewContent.appendChild(el("p", "warning", GRID_WARNING));
    var calendar = isPlainObject(data.calendar_grid) ? data.calendar_grid : null;
    if (!calendar) {
      state.overviewContent.appendChild(el("p", "null-value", "Riepilogo della griglia calendario non disponibile."));
    } else {
      var calendarList = el("dl", "detail-list");
      appendDef(calendarList, "Slot calendario (calendar_slots)", calendar.calendar_slots, "Non disponibile.", false);
      appendDef(calendarList, "Righe totali (total_rows)", calendar.total_rows, "Non disponibile.", false);
      appendDef(calendarList, "Chiavi uniche stazione-giorno (unique_station_day_keys)", calendar.unique_station_day_keys, "Non disponibile.", false);
      appendDef(calendarList, "Date distinte (distinct_dates)", calendar.distinct_dates, "Non disponibile.", false);
      appendDef(calendarList, "Righe orfane (orphan_rows)", calendar.orphan_rows, "Non disponibile.", false);
      appendDef(calendarList, "Chiavi giorno duplicate (duplicate_day_keys)", calendar.duplicate_day_keys, "Non disponibile.", false);
      appendDef(calendarList, "Data minima (min_date)", calendar.min_date, "Non disponibile.", false);
      appendDef(calendarList, "Data massima (max_date)", calendar.max_date, "Non disponibile.", false);
      state.overviewContent.appendChild(calendarList);

      state.overviewContent.appendChild(el("h5", null, "Stati della griglia (grid_status_counts)"));
      var gridList = el("dl", "detail-list");
      var knownGrid = ["complete_calendar_grid", "partial_calendar_grid"];
      renderStatusCountsBlock(gridList, calendar.grid_status_counts, gridStatusInfo,
        "Griglia", knownGrid);
      state.overviewContent.appendChild(gridList);
    }

    state.overviewContent.appendChild(el("h4", null, "Variabili (variables)"));
    var variables = isPlainObject(data.variables) ? data.variables : null;
    if (!variables) {
      state.overviewContent.appendChild(el("p", "null-value", "Riepilogo delle variabili non disponibile."));
    } else {
      var variablesList = el("dl", "detail-list");
      appendDef(variablesList, "Colonne totali (column_count)", variables.column_count, "Non disponibile.", false);
      appendDef(variablesList, "Colonne AQ (aq_column_count)", variables.aq_column_count, "Non disponibile.", false);
      appendDef(variablesList, "Colonne CL (cl_column_count)", variables.cl_column_count, "Non disponibile.", false);
      state.overviewContent.appendChild(variablesList);

      state.overviewContent.appendChild(el("h5", null, "Conteggi per famiglia (family_counts)"));
      var familyList = el("dl", "detail-list");
      var familyCounts = isPlainObject(variables.family_counts) ? variables.family_counts : null;
      if (!familyCounts) {
        appendDef(familyList, "Famiglie", null, "Conteggi per famiglia non disponibili.", false);
      } else {
        var familyKeys = Object.keys(familyCounts).sort();
        if (familyKeys.length === 0) {
          appendDef(familyList, "Famiglie", null, "Nessun conteggio per famiglia presente.", false);
        } else {
          familyKeys.forEach(function (key) {
            appendCountRow(familyList, "Famiglia variabili: " + familyLabel(key), key, familyCounts[key], true);
          });
        }
      }
      state.overviewContent.appendChild(familyList);

      state.overviewContent.appendChild(el("h5", null, "Totali delle variabili (totals)"));
      var totalsList = el("dl", "detail-list");
      if (isPlainObject(variables.totals)) {
        var totalKeys = Object.keys(variables.totals).sort();
        if (totalKeys.length === 0) {
          appendDef(totalsList, "Totali", null, "Nessun totale presente.", false);
        } else {
          totalKeys.forEach(function (key) {
            totalsList.appendChild(el("dt", null, key));
            var totalDd = document.createElement("dd");
            renderStructuredValue(totalDd, variables.totals[key], 0);
            totalsList.appendChild(totalDd);
          });
        }
      } else {
        appendStructuredDef(totalsList, "Totali", variables.totals, "Totali non disponibili.");
      }
      state.overviewContent.appendChild(totalsList);
    }

    state.overviewContent.appendChild(el("h4", null, "Periodo di riferimento (reference_period)"));
    var referenceList = el("dl", "detail-list");
    var reference = isPlainObject(data.reference_period) ? data.reference_period : null;
    if (!reference) {
      appendDef(referenceList, "Periodo di riferimento", null, "Periodo di riferimento non disponibile.", false);
    } else {
      appendDef(referenceList, "Inizio calendario (calendar_start)", reference.calendar_start, "Non disponibile.", false);
      appendDef(referenceList, "Fine calendario (calendar_end)", reference.calendar_end, "Non disponibile.", false);
      appendDef(referenceList, "Rilascio GRINS (grins_release)", reference.grins_release, "Non disponibile.", true);
    }
    state.overviewContent.appendChild(referenceList);

    state.overviewContent.appendChild(el("h4", null, "Provenienza della panoramica"));
    renderProvenanceList(state.overviewContent, envelope.provenance);
    state.overviewContent.appendChild(el("h4", null, "Limiti dichiarati"));
    renderLimitationsList(state.overviewContent, envelope.limitations);
  }

  function loadSummary(requestSerial, state) {
    var url = buildReleaseUrl(state.release, "/stations/summary");
    return fetchJsonEnvelope(url, validateSummaryData).then(function (envelope) {
      if (requestSerial !== state.overviewRequestSerial) {
        return;
      }
      clearError(state.overviewError);
      try {
        renderSummary(envelope, state);
        state.overviewStatus.textContent = "Panoramica caricata dal servizio API interno.";
      } catch (renderError) {
        state.overviewStatus.textContent = "Panoramica non disponibile.";
        showError(state.overviewError, "Risposta del servizio API interno non interpretabile durante la panoramica.");
      }
    }, function (error) {
      if (requestSerial !== state.overviewRequestSerial) {
        return;
      }
      state.overviewStatus.textContent = "Caricamento della panoramica non riuscito.";
      showError(state.overviewError, withRetryHint(errorText(error, "Impossibile caricare la panoramica delle stazioni.")));
    });
  }

  function searchUrl(query, cursor, state) {
    var url = buildReleaseUrl(state.release,
      "/stations?q=" + encodeURIComponent(query) + "&limit=" + SEARCH_LIMIT);
    if (isPresentString(cursor)) {
      url += "&cursor=" + encodeURIComponent(cursor);
    }
    return url;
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

  function buildSearchRow(item, state) {
    var row = document.createElement("tr");
    appendResultTextCell(row, item.station_code, "Codice non disponibile", true);

    var municipalityCell = document.createElement("td");
    municipalityCell.appendChild(document.createTextNode(
      displayScalar(item.registry_municipality_name, "Comune di registro non disponibile")));
    if (isDisplayable(item.registry_municipality_code)) {
      municipalityCell.appendChild(el("p", "hint",
        "Codice ISTAT: " + displayScalar(item.registry_municipality_code, "non disponibile")));
    }
    row.appendChild(municipalityCell);

    appendResultTextCell(row, item.station_type_raw, "Non disponibile", false);
    appendResultTextCell(row, item.station_area_raw, "Non disponibile", false);

    var statusCell = document.createElement("td");
    var statusInfo = coordinateStatusInfo(item.coordinate_status);
    appendTranslatedCode(statusCell, statusInfo.label, statusInfo.raw);
    if (typeof item.has_valid_registry_coordinate === "boolean") {
      statusCell.appendChild(el("p", "hint",
        "Coordinata di registro valida: " + (item.has_valid_registry_coordinate ? "Sì (true)" : "No (false)")));
    }
    row.appendChild(statusCell);

    var actionCell = document.createElement("td");
    var button = el("button", "select-button", "Seleziona");
    button.type = "button";
    button.setAttribute("aria-label", "Seleziona la stazione " + item.station_code);
    button.addEventListener("click", function () {
      selectStation(item.station_code, true, state);
    });
    actionCell.appendChild(button);
    row.appendChild(actionCell);
    return row;
  }

  function updateSearchResultsChrome(query, total, shown, state) {
    var totalText = typeof total === "number" && isFinite(total) ? String(total) : "non disponibile";
    var queryLabel = query !== "" ? " per «" + query + "»" : " (elenco iniziale)";
    if (shown > 0) {
      state.searchResultsWrap.hidden = false;
      state.searchEmpty.hidden = true;
      state.searchCaption.textContent = "Risultati della ricerca stazioni" + queryLabel + ": " +
        shown + " mostrati di " + totalText + " totali.";
      state.searchStatus.textContent = "Mostrate " + shown + " di " + totalText + " stazioni" + queryLabel + ".";
    } else {
      state.searchResultsWrap.hidden = true;
      state.searchEmpty.hidden = false;
      if (query !== "") {
        state.searchEmpty.textContent = "Nessuna stazione trovata per «" + query +
          "». Prova con un altro codice stazione o con un nome comune o codice ISTAT.";
      } else {
        state.searchEmpty.textContent = "Nessuna stazione disponibile nel rilascio interno.";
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

    fetchJsonEnvelope(searchUrl(requestQuery, cursor, state), validateStationListData).then(function (envelope) {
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
          fragment.appendChild(buildSearchRow(item, state));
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
        : errorText(error, "Impossibile eseguire la ricerca delle stazioni.");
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

  function renderCoordinatePlot(container, stationCode, coordinates) {
    if (coordinates.coordinate_status !== "valid") {
      return false;
    }
    var lon = coordinates.longitude;
    var lat = coordinates.latitude;
    if (typeof lon !== "number" || !isFinite(lon) || typeof lat !== "number" || !isFinite(lat)) {
      return false;
    }
    if (lon < -180 || lon > 180 || lat < -90 || lat > 90) {
      return false;
    }
    var width = 320;
    var height = 180;
    var padding = 12;
    var x = padding + ((lon + 180) / 360) * (width - padding * 2);
    var y = padding + ((90 - lat) / 180) * (height - padding * 2);

    var plot = el("div", "station-plot");
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("role", "img");
    var titleId = uniqueId("station-plot-title");
    var descId = uniqueId("station-plot-desc");
    svg.setAttribute("aria-labelledby", titleId + " " + descId);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    svg.setAttribute("focusable", "false");

    var titleNode = document.createElementNS(SVG_NS, "title");
    titleNode.setAttribute("id", titleId);
    titleNode.textContent = "Posizione geografica indicativa della stazione " + stationCode;
    svg.appendChild(titleNode);

    var descNode = document.createElementNS(SVG_NS, "desc");
    descNode.setAttribute("id", descId);
    descNode.textContent = "Punto singolo in coordinate geografiche WGS 84 EPSG:4326: longitudine " +
      String(lon) + ", latitudine " + String(lat) +
      ". Nota: anteprima indicativa in coordinate geografiche, nessuna mappa di sfondo, nessuna verifica di appartenenza territoriale.";
    svg.appendChild(descNode);

    var frame = document.createElementNS(SVG_NS, "rect");
    frame.setAttribute("x", String(padding));
    frame.setAttribute("y", String(padding));
    frame.setAttribute("width", String(width - padding * 2));
    frame.setAttribute("height", String(height - padding * 2));
    frame.setAttribute("class", "plot-frame");
    svg.appendChild(frame);

    var point = document.createElementNS(SVG_NS, "circle");
    point.setAttribute("cx", String(Math.round(x * 100) / 100));
    point.setAttribute("cy", String(Math.round(y * 100) / 100));
    point.setAttribute("r", "5");
    point.setAttribute("class", "plot-point");
    svg.appendChild(point);

    plot.appendChild(svg);
    plot.appendChild(el("p", "geo-note",
      "Nota: anteprima indicativa in coordinate geografiche, nessuna mappa di sfondo, nessuna verifica di appartenenza territoriale."));
    container.appendChild(plot);
    return true;
  }

  function renderIdentitySection(parent, data, state) {
    var identity = isPlainObject(data.identity) ? data.identity : {};
    var registry = isPlainObject(data.registry) ? data.registry : {};

    var section = el("section", "profile-block");
    var headingId = uniqueId("station-identity-title");
    var heading = el("h3", null, "Identità e registro");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    section.appendChild(el("h4", null, "Identità"));
    var identityList = el("dl", "detail-list");
    appendDef(identityList, "Codice stazione", identity.station_code, "Non disponibile.", true);
    appendDef(identityList, "Rilascio GRINS (grins_release)", identity.grins_release, "Non disponibile.", true);
    appendStatusDef(identityList, "Visibilità", visibilityLabel(identity.visibility), identity.visibility);
    appendStatusDef(identityList, "Stato di pubblicazione", publicationLabel(identity.publication_state), identity.publication_state);
    appendDef(identityList, "Snapshot del registro (registry_snapshot_id)", identity.registry_snapshot_id, "Non disponibile.", true);
    section.appendChild(identityList);

    section.appendChild(el("h4", null, "Campi grezzi del registro (nessuna normalizzazione)"));
    var registryList = el("dl", "detail-list");
    appendDef(registryList, "Tipo stazione grezzo (station_type_raw)", registry.station_type_raw, "Non disponibile.", true);
    appendDef(registryList, "Area stazione grezza (station_area_raw)", registry.station_area_raw, "Non disponibile.", true);
    appendDef(registryList, "Riga fonte (source_row)", registry.source_row, "Non disponibile.", false);
    appendDef(registryList, "Codice ripartizione (cod_rip)", registry.cod_rip, "Non disponibile.", true);
    appendDef(registryList, "Codice regione (cod_reg)", registry.cod_reg, "Non disponibile.", true);
    appendDef(registryList, "Codice provincia (cod_prov)", registry.cod_prov, "Non disponibile.", true);
    appendDef(registryList, "Codice comune (cod_cm)", registry.cod_cm, "Non disponibile.", true);
    appendDef(registryList, "Codice unità territoriale (cod_uts)", registry.cod_uts, "Non disponibile.", true);
    appendDef(registryList, "PRO_COM grezzo (pro_com_raw)", registry.pro_com_raw, "Non disponibile.", true);
    appendDef(registryList, "PRO_COM_T grezzo (pro_com_t_raw)", registry.pro_com_t_raw, "Non disponibile.", true);
    appendDef(registryList, "COMUNE grezzo (comune_raw)", registry.comune_raw, "Non disponibile.", false);
    appendDef(registryList, "Area comune grezza (area_comune_raw)", registry.area_comune_raw, "Non disponibile.", true);
    section.appendChild(registryList);

    section.appendChild(el("p", "warning",
      "Incoerenza documentale della fonte: i campi Area comune, Area stazione, tipo e gli altri token grezzi sono mostrati esattamente come riportati; non vengono convertiti, normalizzati né interpretati come unità di misura o superfici."));

    section.appendChild(el("p", "notice",
      "Definizioni delle famiglie: AQ indica sintesi giornaliere elaborate dell'aria (air_processed_summary); CL indica covariate climatiche di rianalisi (climate_covariate, ERA5). Le due famiglie restano separate; nessun confronto o unione è implicato."));

    parent.appendChild(section);
  }

  function renderCoordinatesSection(parent, data, stationCode) {
    var coordinates = isPlainObject(data.coordinates) ? data.coordinates : {};

    var section = el("section", "profile-block");
    var headingId = uniqueId("station-coordinates-title");
    var heading = el("h3", null, "Coordinate e posizione");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    var list = el("dl", "detail-list");
    appendStatusDef(list, "Stato coordinate", coordinateStatusInfo(coordinates.coordinate_status).label, coordinates.coordinate_status);
    appendDef(list, "Motivo dell'eccezione (coordinate_reason)", coordinates.coordinate_reason,
      coordinates.coordinate_status === "valid" ? "Nessun motivo di eccezione." : "Motivo non disponibile.", false);

    appendRawDef(list, "Longitudine grezza (longitude_raw)", coordinates.longitude_raw, "Non presente (longitudine grezza assente).");
    appendRawDef(list, "Latitudine grezza (latitude_raw)", coordinates.latitude_raw, "Non presente (latitudine grezza assente).");
    appendRawDef(list, "Quota grezza (altitude_raw)", coordinates.altitude_raw, "Non presente (quota grezza assente).");

    appendDef(list, "Longitudine interpretata (longitude)", coordinates.longitude,
      "Non disponibile (coordinata non interpretata).", false);
    appendDef(list, "Latitudine interpretata (latitude)", coordinates.latitude,
      "Non disponibile (coordinata non interpretata).", false);
    appendDef(list, "Quota interpretata (altitude)", coordinates.altitude,
      "Non disponibile (quota non interpretata).", false);

    appendStatusDef(list, "Stato quota (altitude_status)", altitudeStatusInfo(coordinates.altitude_status).label, coordinates.altitude_status);
    appendDef(list, "Unità quota (altitude_unit)", coordinates.altitude_unit, "Non documentata nella fonte.", false);
    appendDef(list, "Stato unità quota (altitude_unit_status)", coordinates.altitude_unit_status, "Non documentato nella fonte.", true);

    appendDef(list, "Ordine coordinate nella fonte (source_order)", coordinates.source_order, "Non disponibile.", true);
    appendDef(list, "CRS (crs)", coordinates.crs, "Non disponibile.", true);
    appendDef(list, "Accuratezza coordinate documentata (documented_coordinate_accuracy)",
      coordinates.documented_coordinate_accuracy, "Non documentata nella fonte (nessuna accuratezza dichiarata).", false);
    appendDef(list, "Epoca di riferimento documentata (documented_reference_epoch)",
      coordinates.documented_reference_epoch, "Non documentata nella fonte (nessuna epoca dichiarata).", false);
    appendDef(list, "Nota coordinate (note)", coordinates.note, "Nessuna nota.", false);
    section.appendChild(list);

    section.appendChild(el("p", "hint",
      "Ordine delle coordinate: Longitude quindi Latitude. CRS secondo documentazione GRINS: WGS 84 (EPSG:4326). Nessuna accuratezza o epoca di riferimento è documentata nella fonte."));
    section.appendChild(el("p", "notice",
      "Le coordinate sono mostrate come dichiarate nel registro; nessuna verifica di appartenenza territoriale, contenimento o vicinanza è implicata."));

    if (coordinates.coordinate_status === "valid") {
      if (!renderCoordinatePlot(section, stationCode, coordinates)) {
        section.appendChild(el("p", "hint",
          "Anteprima grafica del punto non mostrata: coordinate numeriche non disponibili o fuori intervallo."));
      }
    } else {
      section.appendChild(el("p", "hint",
        "Anteprima grafica del punto non mostrata: coordinate non valide o non verificate."));
    }

    parent.appendChild(section);
  }

  function renderRegistryMunicipalitySection(parent, data) {
    var registryMunicipality = isPlainObject(data.registry_municipality) ? data.registry_municipality : {};
    var geometricCandidate = isPlainObject(data.geometric_candidate) ? data.geometric_candidate : {};

    var section = el("section", "profile-block");
    var headingId = uniqueId("station-municipality-title");
    var heading = el("h3", null, "Comune nel registro e candidato geometrico");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    section.appendChild(el("h4", null, "Comune nel registro (associazione dalla fonte)"));
    var registryList = el("dl", "detail-list");
    var associationType = typeof registryMunicipality.association_type === "string"
      ? registryMunicipality.association_type
      : "";
    if (associationType === "source_registry_association") {
      appendStatusDef(registryList, "Tipo associazione (association_type)",
        "Associazione dal registro della fonte", associationType);
    } else {
      appendDef(registryList, "Tipo associazione (association_type)",
        registryMunicipality.association_type, "Non disponibile.", true);
    }
    appendDef(registryList, "Codice comune PRO_COM_T (code)", registryMunicipality.code, "Non disponibile.", true);
    appendDef(registryList, "Codice grezzo 5 cifre / PRO_COM raw (code_raw5)", registryMunicipality.code_raw5, "Non disponibile.", true);
    appendDef(registryList, "Comune — COMUNE (name)", registryMunicipality.name, "Non disponibile.", false);
    appendDef(registryList, "Vintage confini (boundary_vintage)", registryMunicipality.boundary_vintage,
      "Non documentato nella fonte.", false);
    appendDef(registryList, "Nota (note)", registryMunicipality.note, "Nessuna nota.", false);
    section.appendChild(registryList);

    section.appendChild(el("h4", null, "Candidato geometrico"));
    var candidateList = el("dl", "detail-list");
    appendStatusDef(candidateList, "Stato candidato geometrico",
      geometricCandidateStatusLabel(geometricCandidate.status), geometricCandidate.status);
    appendStructuredDef(candidateList, "Candidato geometrico (candidate)", geometricCandidate.candidate,
      "Nessun candidato geometrico (null).");
    appendDef(candidateList, "Nota candidato (note)", geometricCandidate.note, "Nessuna nota.", false);
    section.appendChild(candidateList);

    section.appendChild(el("p", "warning",
      "L'associazione di registro e il candidato geometrico sono separati: non vengono uniti e non implicano appartenenza territoriale, contenimento o vicinanza."));

    parent.appendChild(section);
  }

  function renderCalendarSection(parent, data) {
    var calendar = isPlainObject(data.calendar_grid) ? data.calendar_grid : {};

    var section = el("section", "profile-block");
    var headingId = uniqueId("station-calendar-title");
    var heading = el("h3", null, "Griglia calendario");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    section.appendChild(el("p", "warning", GRID_WARNING));

    var list = el("dl", "detail-list");
    appendDef(list, "Inizio calendario (calendar_start)", calendar.calendar_start, "Non disponibile.", false);
    appendDef(list, "Fine calendario (calendar_end)", calendar.calendar_end, "Non disponibile.", false);
    appendDef(list, "Slot calendario (calendar_slots)", calendar.calendar_slots, "Non disponibile.", false);
    appendDef(list, "Righe griglia presenti (grid_rows_present)", calendar.grid_rows_present, "Non disponibile.", false);
    appendDef(list, "Date distinte (distinct_dates)", calendar.distinct_dates, "Non disponibile.", false);
    appendDef(list, "Data minima (min_date)", calendar.min_date, "Non disponibile.", false);
    appendDef(list, "Data massima (max_date)", calendar.max_date, "Non disponibile.", false);
    appendStructuredDef(list, "Date mancanti nel calendario (missing_calendar_dates)", calendar.missing_calendar_dates,
      "Non disponibile.");
    appendDef(list, "Chiavi giorno duplicate (duplicate_day_keys)", calendar.duplicate_day_keys, "Non disponibile.", false);
    appendStatusDef(list, "Stato griglia (grid_status)", gridStatusInfo(calendar.grid_status).label, calendar.grid_status);
    appendDef(list, "Nota griglia (note)", calendar.note, "Nessuna nota.", false);
    section.appendChild(list);

    section.appendChild(el("p", "notice",
      "La griglia descrive solo la struttura del calendario. Nessuna serie giornaliera, curva o valore di misurazione viene mostrato in questa interfaccia."));

    parent.appendChild(section);
  }

  function renderFamilySummary(parent, familyKey, family) {
    var card = el("article", "family-card");
    card.appendChild(el("h5", null, familyLabel(familyKey) + " — " + familyKey));
    if (!isPlainObject(family)) {
      card.appendChild(el("p", "null-value", "Riepilogo della famiglia non disponibile."));
      parent.appendChild(card);
      return;
    }
    var list = el("dl", "detail-list");
    appendDef(list, "Numero variabili (variable_count)", family.variable_count, "Non disponibile.", false);
    appendDef(list, "Slot griglia (grid_slots)", family.grid_slots, "Non disponibile.", false);
    appendDef(list, "Token NA mancanti (raw_missing_tokens)", family.raw_missing_tokens, "Non disponibile.", false);
    appendDef(list, "Celle vuote (raw_blank_tokens)", family.raw_blank_tokens, "Non disponibile.", false);
    appendDef(list, "Token non finiti (non_finite_tokens)", family.non_finite_tokens, "Non disponibile.", false);
    appendDef(list, "Token non numerici (non_numeric_tokens)", family.non_numeric_tokens, "Non disponibile.", false);
    appendDef(list, "Valori finiti interpretati (finite_parse_values)", family.finite_parse_values, "Non disponibile.", false);
    appendDef(list, "Di cui zero (finite_zero_values)", family.finite_zero_values, "Non disponibile.", false);

    var eligibleDd = document.createElement("dd");
    eligibleDd.appendChild(el("span", "badge", WITHDRAWN_ELIGIBLE));
    if (family.eligible_values === null || family.eligible_values === undefined) {
      eligibleDd.appendChild(document.createTextNode(" (eligible_values: null)"));
    } else {
      eligibleDd.appendChild(document.createTextNode(" (eligible_values non mostrato)"));
    }
    appendDefNode(list, "Valori eleggibili (eligible_values)", eligibleDd);

    if (Object.prototype.hasOwnProperty.call(family, "eligibility_status")) {
      appendStatusDef(list, "Stato eleggibilità (eligibility_status)",
        eligibilityStatusInfo(family.eligibility_status).label, family.eligibility_status);
    }
    if (Object.prototype.hasOwnProperty.call(family, "note")) {
      appendDef(list, "Nota famiglia (note)", family.note, "Nessuna nota.", false);
    }
    card.appendChild(list);
    parent.appendChild(card);
  }

  function renderVariablesSummary(parent, support) {
    parent.appendChild(el("h4", null, "Riepilogo di supporto per famiglia"));
    if (!isPlainObject(support)) {
      parent.appendChild(el("p", "null-value", "Riepilogo di supporto delle variabili non disponibile."));
      return;
    }
    var list = el("dl", "detail-list");
    appendDef(list, "Numero totale di variabili (variable_count)", support.variable_count, "Non disponibile.", false);
    appendStatusDef(list, "Stato di eleggibilità (eligibility_status)",
      eligibilityStatusInfo(support.eligibility_status).label, support.eligibility_status);
    appendDef(list, "Nota (note)", support.note, "Nessuna nota.", false);
    parent.appendChild(list);

    var families = isPlainObject(support.families) ? support.families : {};
    var knownFamilies = ["air_processed_summary", "climate_covariate"];
    knownFamilies.forEach(function (key) {
      renderFamilySummary(parent, key, families[key]);
    });
    Object.keys(families).sort().forEach(function (key) {
      if (knownFamilies.indexOf(key) !== -1) {
        return;
      }
      renderFamilySummary(parent, key, families[key]);
    });

    parent.appendChild(el("p", "notice",
      "I valori finiti derivati dal parsing non sono prova di osservazione: AQ sono sintesi giornaliere elaborate dell'aria (anche imputate) e CL sono covariate di rianalisi ERA5. Token NA mancanti, celle vuote, token non finiti, token non numerici e zeri restano distinti; i valori eleggibili sono ritenuti in attesa di regola approvata."));
  }

  function renderUnitsCell(cell, item) {
    var status = typeof item.units_status === "string" ? item.units_status : "";
    var units = item.documented_units;
    if (status === "documented_conflict") {
      appendTranslatedCode(cell, "Unità in conflitto — non assegnata", status, "badge-warning");
      if (isPresentString(item.units_note)) {
        cell.appendChild(el("p", "hint", "Nota unità: " + item.units_note));
      }
      if (isPresentString(units)) {
        var rawLine = el("p", "hint", "Valore documentato grezzo (conflittuale, non assegnato): ");
        rawLine.appendChild(el("code", null, units));
        cell.appendChild(rawLine);
      }
      return;
    }
    if (!isPresentString(units)) {
      cell.appendChild(el("span", "badge", "Non documentata"));
      if (status !== "") {
        cell.appendChild(document.createTextNode(" "));
        cell.appendChild(el("code", "state-raw", status));
      }
      if (isPresentString(item.units_note)) {
        cell.appendChild(el("p", "hint", "Nota unità: " + item.units_note));
      }
      return;
    }
    cell.appendChild(document.createTextNode(units));
    if (status !== "") {
      cell.appendChild(document.createTextNode(" "));
      cell.appendChild(el("code", "state-raw", status));
    }
    if (isPresentString(item.units_note)) {
      cell.appendChild(el("p", "hint", "Nota unità: " + item.units_note));
    }
  }

  function appendCountCell(row, value, extraLabel, extraValue) {
    var cell = document.createElement("td");
    if (typeof value === "number" && isFinite(value)) {
      cell.appendChild(document.createTextNode(String(value)));
    } else if (isDisplayable(value)) {
      cell.appendChild(document.createTextNode(displayScalar(value, "Non disponibile")));
    } else {
      cell.appendChild(el("span", "null-value", "Non disponibile"));
    }
    if (extraLabel && typeof extraValue === "number" && isFinite(extraValue)) {
      cell.appendChild(el("p", "hint", extraLabel + ": " + String(extraValue)));
    }
    row.appendChild(cell);
    return cell;
  }

  function buildVariableRow(item) {
    var row = document.createElement("tr");

    var sourceCell = document.createElement("td");
    sourceCell.appendChild(el("code", "raw-lexeme", displayScalar(item.source_column, "Non disponibile")));
    sourceCell.appendChild(el("p", "hint",
      "Ordinale colonna: " + displayScalar(item.column_ordinal, "non disponibile")));
    row.appendChild(sourceCell);

    var familyCell = document.createElement("td");
    appendTranslatedCode(familyCell, familyLabel(item.variable_family), item.variable_family);
    familyCell.appendChild(el("p", "hint",
      "Tipo: " + variableKindLabel(item.variable_kind) + " (" + displayScalar(item.variable_kind, "non disponibile") + ")"));
    row.appendChild(familyCell);

    appendResultTextCell(row, item.pollutant_or_parameter, "Non disponibile", false);
    appendResultTextCell(row, item.statistic, "Non disponibile", false);

    var unitsCell = document.createElement("td");
    renderUnitsCell(unitsCell, item);
    row.appendChild(unitsCell);

    appendCountCell(row, item.grid_slots);
    appendCountCell(row, item.raw_missing_tokens);
    appendCountCell(row, item.raw_blank_tokens);
    appendCountCell(row, item.non_finite_tokens);
    appendCountCell(row, item.non_numeric_tokens);
    appendCountCell(row, item.finite_parse_values, "di cui non zero", item.finite_nonzero_values);
    appendCountCell(row, item.finite_zero_values);

    var eligibleCell = document.createElement("td");
    eligibleCell.appendChild(el("span", "badge", WITHDRAWN_ELIGIBLE));
    if (isPresentString(item.eligibility_status)) {
      eligibleCell.appendChild(document.createTextNode(" "));
      eligibleCell.appendChild(el("code", "state-raw", item.eligibility_status));
    }
    if (item.eligible_values === null || item.eligible_values === undefined) {
      eligibleCell.appendChild(el("p", "hint", "eligible_values: null — nessun valore numerico mostrato"));
    } else {
      eligibleCell.appendChild(el("p", "hint", "eligible_values non mostrato: valore numerico ritenuto"));
    }
    row.appendChild(eligibleCell);

    var noteCell = document.createElement("td");
    if (isPresentString(item.variable_note)) {
      noteCell.appendChild(el("p", null, item.variable_note));
    } else {
      noteCell.appendChild(el("span", "null-value", "Nessuna nota."));
    }
    row.appendChild(noteCell);

    return row;
  }

  function updateVariablesChrome(stationCode, state) {
    if (!state.variablesStatus || !state.variablesTableWrap) {
      return;
    }
    var totalText = typeof state.variablesTotal === "number" && isFinite(state.variablesTotal)
      ? String(state.variablesTotal)
      : "non disponibile";
    var family = state.variablesFamily || "";
    var familyText = family === "" ? "Tutte" : familyLabel(family);
    if (state.variablesItems.length > 0) {
      state.variablesTableWrap.hidden = false;
      state.variablesEmpty.hidden = true;
      state.variablesCaption.textContent = "Variabili della stazione " + stationCode +
        " — famiglia: " + familyText + " (" + (family === "" ? "tutte" : family) + "): " +
        state.variablesItems.length + " mostrate di " + totalText + " totali.";
      state.variablesStatus.textContent = "Mostrate " + state.variablesItems.length + " di " + totalText +
        " variabili per la famiglia " + familyText + ".";
    } else {
      state.variablesTableWrap.hidden = true;
      state.variablesEmpty.hidden = false;
      state.variablesEmpty.textContent = "Nessuna variabile disponibile per la famiglia selezionata.";
      state.variablesStatus.textContent = "Nessuna variabile disponibile per la famiglia " + familyText + ".";
    }
    if (isPresentString(state.variablesCursor)) {
      state.variablesMore.hidden = false;
      state.variablesMore.disabled = false;
      state.variablesMore.textContent = "Carica altre variabili";
    } else {
      state.variablesMore.hidden = true;
      state.variablesMore.disabled = true;
      state.variablesMore.textContent = "Carica altre variabili";
    }
  }

  function loadVariables(stationCode, family, append, profileSerial, state) {
    if (profileSerial !== state.profileRequestSerial || state.currentCode !== stationCode) {
      return;
    }
    if (!state.variablesStatus || !state.variablesError || !state.variablesTableWrap ||
        !state.variablesBody || !state.variablesCaption || !state.variablesEmpty || !state.variablesMore) {
      return;
    }
    if (append && !isPresentString(state.variablesCursor)) {
      return;
    }
    if (append) {
      state.variablesMore.disabled = true;
      state.variablesMore.textContent = "Caricamento…";
    } else {
      state.variablesRequestSerial += 1;
      state.variablesFamily = family;
      state.variablesCursor = null;
      state.variablesItems = [];
      state.variablesTotal = null;
      clearError(state.variablesError);
      state.variablesTableWrap.hidden = true;
      state.variablesEmpty.hidden = true;
      state.variablesMore.hidden = true;
      state.variablesMore.disabled = true;
      state.variablesMore.textContent = "Carica altre variabili";
      clearElement(state.variablesBody);
      state.variablesStatus.textContent = "Caricamento delle variabili…";
    }
    var serial = state.variablesRequestSerial;
    var requestFamily = append ? state.variablesFamily : family;
    var cursor = append ? state.variablesCursor : null;
    var variablesQuery = "?limit=" + VARIABLES_LIMIT +
      (isPresentString(requestFamily)
        ? "&family=" + encodeURIComponent(requestFamily)
        : "") +
      (isPresentString(cursor) ? "&cursor=" + encodeURIComponent(cursor) : "");
    var url = buildReleaseUrl(state.release,
      "/stations/" + encodeURIComponent(stationCode) + "/variables" + variablesQuery);

    fetchJsonEnvelope(url, validateVariablesData).then(function (envelope) {
      if (serial !== state.variablesRequestSerial ||
          profileSerial !== state.profileRequestSerial ||
          state.currentCode !== stationCode) {
        return;
      }
      try {
        var items = envelope.data.items;
        if (!append) {
          clearElement(state.variablesBody);
          state.variablesItems = [];
        }
        var fragment = document.createDocumentFragment();
        items.forEach(function (item) {
          state.variablesItems.push(item);
          fragment.appendChild(buildVariableRow(item));
        });
        state.variablesBody.appendChild(fragment);
        state.variablesTotal = envelope.data.total;
        var nextCursor = null;
        if (isPresentString(envelope.next_cursor)) {
          nextCursor = envelope.next_cursor;
        } else if (isPresentString(envelope.data.next_cursor)) {
          nextCursor = envelope.data.next_cursor;
        }
        state.variablesCursor = nextCursor;
        clearError(state.variablesError);
        updateVariablesChrome(stationCode, state);
      } catch (renderError) {
        showError(state.variablesError, "Risposta del servizio API interno non interpretabile durante l'elenco delle variabili.");
      }
    }, function (error) {
      if (serial !== state.variablesRequestSerial ||
          profileSerial !== state.profileRequestSerial ||
          state.currentCode !== stationCode) {
        return;
      }
      showError(state.variablesError, withRetryHint(errorText(error, "Impossibile caricare le variabili della stazione.")));
      if (append) {
        if (isPresentString(state.variablesCursor)) {
          state.variablesMore.hidden = false;
          state.variablesMore.disabled = false;
          state.variablesMore.textContent = "Carica altre variabili";
        }
      } else {
        state.variablesStatus.textContent = "Caricamento delle variabili non riuscito.";
        state.variablesTableWrap.hidden = true;
        state.variablesEmpty.hidden = true;
      }
    });
  }

  function renderVariablesSection(parent, data, stationCode, profileSerial, state) {
    var section = el("section", "profile-block");
    var headingId = uniqueId("station-variables-title");
    var heading = el("h3", null, "Disponibilità delle variabili");
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);

    renderVariablesSummary(section, data.variable_support_summary);

    section.appendChild(el("h4", null, "Elenco variabili"));

    var fieldset = el("fieldset", "filter-fieldset");
    fieldset.appendChild(el("legend", null, "Filtra per famiglia di variabili"));
    var options = el("div", "filter-options");
    var filterDefs = [
      { value: "", label: "Tutte" },
      { value: "air_processed_summary", label: "Aria (AQ)" },
      { value: "climate_covariate", label: "Clima (CL)" }
    ];
    var filterName = uniqueId("variables-family");
    var filters = [];
    filterDefs.forEach(function (definition, index) {
      var label = el("label", "filter-option");
      var input = document.createElement("input");
      input.type = "radio";
      input.name = filterName;
      input.value = definition.value;
      if (index === 0) {
        input.checked = true;
      }
      input.addEventListener("change", function () {
        if (!input.checked || !state.ready) {
          return;
        }
        if (profileSerial !== state.profileRequestSerial || state.currentCode !== stationCode) {
          return;
        }
        loadVariables(stationCode, input.value, false, profileSerial, state);
      });
      label.appendChild(input);
      label.appendChild(document.createTextNode(definition.label));
      options.appendChild(label);
      filters.push(input);
    });
    fieldset.appendChild(options);
    section.appendChild(fieldset);

    var variablesStatus = el("p", "status");
    variablesStatus.setAttribute("role", "status");
    variablesStatus.setAttribute("aria-live", "polite");
    variablesStatus.setAttribute("aria-atomic", "true");
    variablesStatus.textContent = "Caricamento delle variabili…";
    section.appendChild(variablesStatus);

    var variablesError = el("p", "error");
    variablesError.setAttribute("role", "alert");
    variablesError.hidden = true;
    section.appendChild(variablesError);

    var tableWrap = el("div", "table-wrap");
    tableWrap.setAttribute("role", "region");
    tableWrap.setAttribute("aria-label", "Elenco variabili della stazione, tabella scorrevole orizzontalmente");
    tableWrap.setAttribute("tabindex", "0");
    tableWrap.hidden = true;
    var table = el("table", "variables-table");
    var caption = el("caption", null, "Variabili della stazione.");
    table.appendChild(caption);
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    var columns = [
      "Colonna fonte",
      "Famiglia / tipo",
      "Parametro",
      "Statistica",
      "Unità documentata / stato",
      "Grid slots",
      "Token NA mancanti",
      "Celle vuote",
      "Non finite",
      "Non numeriche",
      "Valori finiti",
      "Di cui zero",
      "Valori eleggibili",
      "Note"
    ];
    columns.forEach(function (columnLabel) {
      var th = el("th", null, columnLabel);
      th.setAttribute("scope", "col");
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);
    var tbody = document.createElement("tbody");
    table.appendChild(tbody);
    tableWrap.appendChild(table);
    section.appendChild(tableWrap);

    var empty = el("p", "no-results", "Nessuna variabile disponibile per la famiglia selezionata.");
    empty.hidden = true;
    section.appendChild(empty);

    var pagination = el("div", "pagination");
    var moreButton = el("button", "button", "Carica altre variabili");
    moreButton.type = "button";
    moreButton.hidden = true;
    moreButton.addEventListener("click", function () {
      if (!state.ready || !isPresentString(state.variablesCursor)) {
        return;
      }
      if (profileSerial !== state.profileRequestSerial || state.currentCode !== stationCode) {
        return;
      }
      loadVariables(stationCode, state.variablesFamily, true, profileSerial, state);
    });
    pagination.appendChild(moreButton);
    section.appendChild(pagination);

    state.variablesStatus = variablesStatus;
    state.variablesError = variablesError;
    state.variablesTableWrap = tableWrap;
    state.variablesCaption = caption;
    state.variablesBody = tbody;
    state.variablesEmpty = empty;
    state.variablesMore = moreButton;
    state.variablesFilters = filters;

    parent.appendChild(section);
    loadVariables(stationCode, "", false, profileSerial, state);
  }

  function renderProfile(envelope, data, profileSerial, focusHeading, state) {
    var identity = isPlainObject(data.identity) ? data.identity : {};
    var stationCode = displayScalar(identity.station_code, "Non disponibile");
    var grinsRelease = displayScalar(identity.grins_release, state.grinsRelease || "Non disponibile");

    clearElement(state.profileBadges);
    clearElement(state.profileContent);

    state.profileTitle.textContent = stationCode;
    state.profileBadges.appendChild(el("span", "badge badge-release", "GRINS: " + grinsRelease));
    state.profileBadges.appendChild(el("span", "badge badge-internal", "Dati interni — non pubblicati (withheld)"));

    renderIdentitySection(state.profileContent, data, state);
    renderCoordinatesSection(state.profileContent, data, stationCode);
    renderRegistryMunicipalitySection(state.profileContent, data);
    renderCalendarSection(state.profileContent, data);
    renderVariablesSection(state.profileContent, data, stationCode, profileSerial, state);
    renderProvenanceSection(state.profileContent, envelope, data.methodology);

    state.profileStatus.textContent = "Profilo caricato per la stazione " + stationCode + ".";
    clearError(state.profileError);
    if (focusHeading) {
      try {
        state.profileTitle.focus();
      } catch (error) {
        /* focus is best-effort */
      }
    }
  }

  function loadProfile(code, focusHeading, state) {
    if (!isValidStationCode(code)) {
      state.profileSection.hidden = false;
      clearElement(state.profileBadges);
      clearElement(state.profileContent);
      state.profileTitle.textContent = "Profilo stazione non disponibile";
      state.profileStatus.textContent = "Codice stazione non valido.";
      showError(state.profileError,
        "Codice stazione non valido: atteso un codice testuale non vuoto senza spazi o caratteri di percorso.");
      return;
    }
    state.profileRequestSerial += 1;
    var serial = state.profileRequestSerial;
    state.variablesRequestSerial += 1;
    state.currentCode = code;

    clearError(state.profileError);
    clearElement(state.profileBadges);
    clearElement(state.profileContent);
    state.profileSection.hidden = false;
    state.profileSection.setAttribute("aria-busy", "true");
    state.profileTitle.textContent = "Caricamento del profilo della stazione " + code + "…";
    state.profileStatus.textContent = "Caricamento del profilo della stazione " + code + "…";

    var url = buildReleaseUrl(state.release, "/stations/" + encodeURIComponent(code));
    fetchJsonEnvelope(url, validateProfileData).then(function (envelope) {
      if (serial !== state.profileRequestSerial) {
        return;
      }
      try {
        renderProfile(envelope, envelope.data, serial, focusHeading, state);
      } catch (renderError) {
        clearElement(state.profileBadges);
        clearElement(state.profileContent);
        state.profileTitle.textContent = "Profilo stazione non disponibile";
        state.profileStatus.textContent = "Profilo non disponibile.";
        showError(state.profileError, "Risposta del servizio API interno non interpretabile durante il profilo della stazione.");
      }
      state.profileSection.setAttribute("aria-busy", "false");
    }, function (error) {
      if (serial !== state.profileRequestSerial) {
        return;
      }
      state.profileSection.setAttribute("aria-busy", "false");
      clearElement(state.profileBadges);
      clearElement(state.profileContent);
      state.profileTitle.textContent = "Profilo stazione non disponibile";
      state.profileStatus.textContent = "Caricamento del profilo non riuscito.";
      var message;
      if (error && error.apiStatus === 404) {
        message = "Stazione non trovata o non disponibile nel rilascio interno (HTTP 404). Verifica il codice stazione e riprova.";
      } else {
        message = withRetryHint(errorText(error, "Impossibile caricare il profilo della stazione."));
      }
      showError(state.profileError, message);
    });
  }

  function selectStation(code, updateUrl, state) {
    if (!state.ready) {
      return;
    }
    if (!isValidStationCode(code)) {
      loadProfile(code, true, state);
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
    var overviewSection = document.getElementById("overview-section");
    var overviewReload = document.getElementById("overview-reload");
    var overviewStatus = document.getElementById("overview-status");
    var overviewError = document.getElementById("overview-error");
    var overviewContent = document.getElementById("overview-content");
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
    var footerRelease = document.getElementById("footer-release");
    var footerGrins = document.getElementById("footer-grins");

    if (!servicePanel || !serviceMessage || !serviceRetry ||
        !overviewSection || !overviewReload || !overviewStatus || !overviewError || !overviewContent ||
        !searchSection || !searchForm || !searchInput || !searchSubmit ||
        !searchStatus || !searchError || !searchResultsWrap || !searchCaption ||
        !searchResultsBody || !searchEmpty || !searchMore ||
        !profileSection || !profileTitle || !profileBadges || !profileStatus ||
        !profileError || !profileContent || !footerRelease || !footerGrins) {
      return;
    }

    var state = {
      ready: false,
      release: null,
      grinsRelease: null,
      overviewRequestSerial: 0,
      searchQuery: "",
      searchCursor: null,
      searchItems: [],
      searchTotal: null,
      searchRequestSerial: 0,
      profileRequestSerial: 0,
      variablesRequestSerial: 0,
      currentCode: null,
      variablesCursor: null,
      variablesFamily: "",
      variablesItems: [],
      variablesTotal: null,
      variablesStatus: null,
      variablesError: null,
      variablesTableWrap: null,
      variablesCaption: null,
      variablesBody: null,
      variablesEmpty: null,
      variablesMore: null,
      variablesFilters: [],
      servicePanel: servicePanel,
      serviceMessage: serviceMessage,
      overviewSection: overviewSection,
      overviewReload: overviewReload,
      overviewStatus: overviewStatus,
      overviewError: overviewError,
      overviewContent: overviewContent,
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
      footerRelease: footerRelease,
      footerGrins: footerGrins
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
      overviewReload.disabled = true;
      overviewStatus.textContent = "Servizio API interno non disponibile.";
      searchStatus.textContent = "Servizio API interno non disponibile.";
      footerRelease.textContent = "Rilascio API: non disponibile.";
      footerGrins.textContent = "Rilascio GRINS: non disponibile.";
    }

    serviceRetry.addEventListener("click", function () {
      try {
        window.location.reload();
      } catch (error) {
        /* reload unavailable: keep the message visible */
      }
    });

    overviewReload.addEventListener("click", function () {
      if (!state.ready) {
        return;
      }
      state.overviewRequestSerial += 1;
      var serial = state.overviewRequestSerial;
      overviewReload.disabled = true;
      overviewStatus.textContent = "Caricamento della panoramica stazioni…";
      clearError(overviewError);
      loadSummary(serial, state).then(function () {
        if (serial === state.overviewRequestSerial && state.ready) {
          overviewReload.disabled = false;
        }
      });
    });

    searchForm.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!state.ready) {
        return;
      }
      runSearch(searchInput.value.trim(), false, state);
    });

    searchMore.addEventListener("click", function () {
      if (!state.ready || !isPresentString(state.searchCursor)) {
        return;
      }
      runSearch(state.searchQuery, true, state);
    });

    var configError = validateConfig(window.EDH_STATIONS_CONFIG);
    if (configError) {
      showServiceError(configError);
      return;
    }
    if (typeof window.fetch !== "function") {
      showServiceError("Il browser non supporta fetch, necessario per interrogare il servizio API interno.");
      return;
    }

    state.release = window.EDH_STATIONS_CONFIG.product_release;
    state.grinsRelease = window.EDH_STATIONS_CONFIG.grins_release;
    state.ready = true;
    searchInput.disabled = false;
    searchSubmit.disabled = false;
    overviewReload.disabled = false;
    footerRelease.textContent = "Rilascio API: " + state.release + ".";
    footerGrins.textContent = "Rilascio GRINS: " + state.grinsRelease + ".";
    overviewStatus.textContent = "Caricamento della panoramica stazioni…";
    searchStatus.textContent = "Caricamento delle stazioni dal servizio API interno…";

    state.overviewRequestSerial += 1;
    var initialOverviewSerial = state.overviewRequestSerial;
    loadSummary(initialOverviewSerial, state).then(function () {
      if (state.ready && initialOverviewSerial === state.overviewRequestSerial) {
        overviewReload.disabled = false;
      }
    });

    var codeParam = getQueryParam("code");
    if (codeParam !== null && codeParam !== "") {
      if (isValidStationCode(codeParam)) {
        searchInput.value = codeParam;
        runSearch(codeParam, false, state);
        loadProfile(codeParam, false, state);
      } else {
        profileSection.hidden = false;
        profileTitle.textContent = "Profilo stazione non disponibile";
        profileStatus.textContent = "Collegamento al profilo non valido.";
        showError(profileError,
          "Codice stazione nel collegamento non valido: atteso un codice testuale non vuoto senza spazi o caratteri di percorso.");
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
