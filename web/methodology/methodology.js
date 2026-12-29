"use strict";

/*
 * Internal Methodology Consultation Queue.
 *
 * Static, same-origin browser view for the internal read-only methodology
 * API. All data comes from /v1/methodology/... as validated JSON envelopes;
 * no external network request, external asset or publisher fetch is used.
 * Every string is rendered with textContent and DOM APIs only.
 */
(function () {
  var SEARCH_LIMIT = 50;
  var STATUS_ORDER = ["awaiting_human_review", "review_pending"];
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

  function isPrimitiveDisplayable(value) {
    return value === null || value === undefined ||
      typeof value === "string" || typeof value === "number" ||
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

  function questionStatusLabel(raw) {
    if (raw === "awaiting_human_review" || raw === "review_pending") {
      return "In attesa di revisione umana";
    }
    if (raw === "unknown") {
      return "Sconosciuto (unknown)";
    }
    return isPresentString(raw) ? "Stato non riconosciuto" : "Stato non disponibile";
  }

  function queueStatusLabel(raw) {
    if (raw === "all_pending") {
      return "Tutte in attesa di revisione umana";
    }
    return isPresentString(raw) ? "Stato coda non riconosciuto" : "Stato coda non disponibile";
  }

  function stageLabel(raw) {
    if (raw === "source") {
      return "Fonte";
    }
    if (raw === "structural") {
      return "Strutturale";
    }
    if (raw === "display") {
      return "Visualizzazione";
    }
    return isPresentString(raw) ? "Fase non riconosciuta" : "Fase non disponibile";
  }

  function proposalStatusLabel(raw) {
    if (raw === "not_approved") {
      return "Non approvata — in attesa di revisione umana";
    }
    return isPresentString(raw) ? "Stato proposta non riconosciuto" : "Stato proposta non disponibile";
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

  function validateConfig(config) {
    if (!isPlainObject(config)) {
      return "Configurazione mancante o non valida: window.EDH_METHODOLOGY_CONFIG non è definita.";
    }
    if (config.mode !== "internal_read_only") {
      return "mode non consentito nella configurazione: atteso internal_read_only.";
    }
    if (!isPresentString(config.product_release)) {
      return "product_release mancante o non valido nella configurazione.";
    }
    if (typeof config.queue_sha256 !== "string" || !/^[0-9a-fA-F]{64}$/.test(config.queue_sha256)) {
      return "queue_sha256 mancante o non valido nella configurazione.";
    }
    if (config.visibility !== "internal_only") {
      return "visibility non consentita nella configurazione: atteso internal_only.";
    }
    if (config.publication_state !== "withheld") {
      return "publication_state non consentito nella configurazione: atteso withheld.";
    }
    if (config.explorer_ports !== undefined && config.explorer_ports !== null &&
        !isPlainObject(config.explorer_ports)) {
      return "explorer_ports non valido nella configurazione.";
    }
    return null;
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
    for (var index = 0; index < value.provenance.length; index += 1) {
      var item = value.provenance[index];
      if (!isPlainObject(item)) {
        return "provenance[" + index + "] non valido.";
      }
      if (Object.prototype.hasOwnProperty.call(item, "source") &&
          !isPrimitiveDisplayable(item.source)) {
        return "provenance[" + index + "].source non valido.";
      }
      if (Object.prototype.hasOwnProperty.call(item, "kind") &&
          !isPrimitiveDisplayable(item.kind)) {
        return "provenance[" + index + "].kind non valido.";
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

  function validateSummaryData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto di riepilogo.";
    }
    var numericFields = [
      "total_questions",
      "dataset_count",
      "missing_original_examples_count",
      "prepared_examples_count",
      "visual_comparison_count",
      "decision_history_count",
      "approved_by_agents"
    ];
    for (var index = 0; index < numericFields.length; index += 1) {
      var field = numericFields[index];
      if (typeof data[field] !== "number" || !isFinite(data[field]) || data[field] < 0) {
        return field + " non valido.";
      }
    }
    if (!isPlainObject(data.status_counts)) {
      return "status_counts non valido.";
    }
    if (!isPlainObject(data.category_counts)) {
      return "category_counts non valido.";
    }
    var stringFields = [
      "decision_history_status",
      "queue_status",
      "visibility",
      "publication_state",
      "product_release",
      "queue_sha256"
    ];
    for (var stringIndex = 0; stringIndex < stringFields.length; stringIndex += 1) {
      var stringField = stringFields[stringIndex];
      if (typeof data[stringField] !== "string") {
        return stringField + " non valido.";
      }
    }
    return null;
  }

  function validateStringArray(value, label) {
    if (!Array.isArray(value)) {
      return label + " non valido: atteso un elenco.";
    }
    return null;
  }

  function validateQuestionRecord(record, prefix) {
    var label = prefix || "domanda";
    if (!isPlainObject(record)) {
      return label + " non valido: atteso un oggetto.";
    }
    if (!isPresentString(record.id)) {
      return label + ".id non valido.";
    }
    if (typeof record.status !== "string") {
      return label + ".status non valido.";
    }
    if (record.category !== null && record.category !== undefined && typeof record.category !== "string") {
      return label + ".category non valido.";
    }
    if (typeof record.problem !== "string") {
      return label + ".problem non valido.";
    }
    if (typeof record.required_expertise !== "string") {
      return label + ".required_expertise non valido.";
    }
    if (typeof record.decision_history_status !== "string") {
      return label + ".decision_history_status non valido.";
    }
    var stringArrays = [
      "disciplines",
      "affected_datasets",
      "proposed_interview_questions",
      "visualisation_consequences"
    ];
    for (var index = 0; index < stringArrays.length; index += 1) {
      var arrayError = validateStringArray(record[stringArrays[index]], label + "." + stringArrays[index]);
      if (arrayError) {
        return arrayError;
      }
    }
    var historyError = validateStringArray(record.decision_history, label + ".decision_history");
    if (historyError) {
      return historyError;
    }
    if (!isPlainObject(record.evidence)) {
      return label + ".evidence non valido.";
    }
    if (!Array.isArray(record.evidence.citations)) {
      return label + ".evidence.citations non valido.";
    }
    if (!Array.isArray(record.evidence.representative_examples)) {
      return label + ".evidence.representative_examples non valido.";
    }
    if (!isPlainObject(record.prepared)) {
      return label + ".prepared non valido.";
    }
    var preparedArrays = ["examples", "representations", "visual_comparisons", "related_links"];
    for (var preparedIndex = 0; preparedIndex < preparedArrays.length; preparedIndex += 1) {
      var preparedError = validateStringArray(record.prepared[preparedArrays[preparedIndex]],
        label + ".prepared." + preparedArrays[preparedIndex]);
      if (preparedError) {
        return preparedError;
      }
    }
    for (var repIndex = 0; repIndex < record.prepared.representations.length; repIndex += 1) {
      if (!isPlainObject(record.prepared.representations[repIndex])) {
        return label + ".prepared.representations[" + repIndex + "] non valido.";
      }
    }
    for (var comparisonIndex = 0; comparisonIndex < record.prepared.visual_comparisons.length; comparisonIndex += 1) {
      var comparison = record.prepared.visual_comparisons[comparisonIndex];
      if (!isPlainObject(comparison)) {
        return label + ".prepared.visual_comparisons[" + comparisonIndex + "] non valido.";
      }
      if (comparison.max_value !== null && comparison.max_value !== undefined &&
          (typeof comparison.max_value !== "number" || !isFinite(comparison.max_value))) {
        return label + ".prepared.visual_comparisons[" + comparisonIndex + "].max_value non valido.";
      }
      if (!Array.isArray(comparison.items)) {
        return label + ".prepared.visual_comparisons[" + comparisonIndex + "].items non valido.";
      }
      for (var itemIndex = 0; itemIndex < comparison.items.length; itemIndex += 1) {
        var visualItem = comparison.items[itemIndex];
        if (!isPlainObject(visualItem)) {
          return label + ".prepared.visual_comparisons[" + comparisonIndex + "].items[" + itemIndex + "] non valido.";
        }
        if (visualItem.value !== null && visualItem.value !== undefined &&
            (typeof visualItem.value !== "number" || !isFinite(visualItem.value))) {
          return label + ".prepared.visual_comparisons[" + comparisonIndex + "].items[" + itemIndex + "].value non valido.";
        }
      }
    }
    if (!isPlainObject(record.unresolved_decision)) {
      return label + ".unresolved_decision non valido.";
    }
    if (typeof record.unresolved_decision.proposal_status !== "string") {
      return label + ".unresolved_decision.proposal_status non valido.";
    }
    if (!Array.isArray(record.unresolved_decision.alternatives)) {
      return label + ".unresolved_decision.alternatives non valido.";
    }
    if (!Array.isArray(record.unresolved_decision.potential_interpretations)) {
      return label + ".unresolved_decision.potential_interpretations non valido.";
    }
    return null;
  }

  function validateQuestionListData(data) {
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
    if (Object.prototype.hasOwnProperty.call(data, "filters") &&
        data.filters !== null && data.filters !== undefined && !isPlainObject(data.filters)) {
      return "filters non valido.";
    }
    for (var index = 0; index < data.items.length; index += 1) {
      var recordError = validateQuestionRecord(data.items[index], "items[" + index + "]");
      if (recordError) {
        return recordError;
      }
    }
    return null;
  }

  function validateQuestionData(data) {
    return validateQuestionRecord(data, "data");
  }

  function buildReleaseUrl(path) {
    return path;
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

  function isValidQuestionId(id) {
    if (typeof id !== "string" || id.trim() === "" || id.length > 200) {
      return false;
    }
    return !/[\/\\?#%\s\u0000-\u001f\u007f]/.test(id);
  }

  function safeAbsoluteHttpUrl(value) {
    if (typeof value !== "string" || value.trim() === "") {
      return null;
    }
    try {
      var url = new URL(value.trim());
      if (url.protocol !== "http:" && url.protocol !== "https:") {
        return null;
      }
      if (!url.hostname || url.username || url.password) {
        return null;
      }
      return url.href;
    } catch (error) {
      return null;
    }
  }

  function syncUrl(state) {
    try {
      if (!window.history || typeof window.history.replaceState !== "function") {
        return;
      }
      var params = {
        q: state.searchQuery || "",
        status: state.searchFilters.status || "",
        category: state.searchFilters.category || "",
        dataset: state.searchFilters.dataset || "",
        id: state.currentQuestionId || ""
      };
      try {
        var url = new URL(window.location.href);
        Object.keys(params).forEach(function (name) {
          if (isPresentString(params[name])) {
            url.searchParams.set(name, params[name]);
          } else {
            url.searchParams.delete(name);
          }
        });
        window.history.replaceState(null, "", url.pathname + url.search + url.hash);
      } catch (innerError) {
        var parts = [];
        Object.keys(params).forEach(function (name) {
          if (isPresentString(params[name])) {
            parts.push(name + "=" + encodeURIComponent(params[name]));
          }
        });
        window.history.replaceState(null, "", parts.length > 0 ? "?" + parts.join("&") : window.location.pathname);
      }
    } catch (error) {
      /* history unavailable: ignore */
    }
  }

  function ensureSelectValue(select, value) {
    if (!isPresentString(value)) {
      select.value = "";
      return;
    }
    var found = false;
    for (var index = 0; index < select.options.length; index += 1) {
      if (select.options[index].value === value) {
        found = true;
        break;
      }
    }
    if (!found) {
      var option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    }
    select.value = value;
  }

  function populateFilterSelect(select, values, allLabel, selectedValue, labelFn) {
    var selected = isPresentString(selectedValue) ? selectedValue : "";
    clearElement(select);
    var allOption = document.createElement("option");
    allOption.value = "";
    allOption.textContent = allLabel;
    select.appendChild(allOption);
    var seen = [];
    (values || []).forEach(function (value) {
      if (!isPresentString(value) || seen.indexOf(value) !== -1) {
        return;
      }
      seen.push(value);
      var option = document.createElement("option");
      option.value = value;
      option.textContent = labelFn ? labelFn(value) + " — " + value : value;
      select.appendChild(option);
    });
    if (selected !== "" && seen.indexOf(selected) === -1) {
      var extra = document.createElement("option");
      extra.value = selected;
      extra.textContent = labelFn ? labelFn(selected) + " — " + selected : selected;
      select.appendChild(extra);
    }
    select.value = selected;
  }

  function populateSummaryFilters(data, state) {
    var statusValues = Object.keys(data.status_counts || {}).sort();
    if (statusValues.length === 0) {
      statusValues = ["awaiting_human_review"];
    }
    var categoryValues = Object.keys(data.category_counts || {}).sort();
    populateFilterSelect(state.filterStatus, statusValues, "Tutti gli stati",
      state.filterStatus.value, questionStatusLabel);
    populateFilterSelect(state.filterCategory, categoryValues, "Tutte le categorie",
      state.filterCategory.value, null);
    populateFilterSelect(state.filterDataset, state.knownDatasets, "Tutti i dataset",
      state.filterDataset.value, null);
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

  function appendCountRow(list, label, rawKey, value) {
    list.appendChild(el("dt", null, label));
    var dd = document.createElement("dd");
    dd.appendChild(el("code", "state-raw", rawKey));
    dd.appendChild(document.createTextNode(": "));
    if (isDisplayable(value)) {
      dd.appendChild(document.createTextNode(displayScalar(value, "Non disponibile")));
    } else {
      dd.appendChild(el("span", "null-value", "Non disponibile"));
    }
    list.appendChild(dd);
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
      var keys = Object.keys(item).sort();
      keys.forEach(function (key) {
        if (isPrimitiveDisplayable(item[key])) {
          appendDef(dl, key, item[key], "Non disponibile.", false);
        } else {
          appendStructuredDef(dl, key, item[key], "Non disponibile.");
        }
      });
      if (keys.length === 0) {
        appendDef(dl, "Provenienza", null, "Nessun dettaglio disponibile.", false);
      }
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

  function renderProvenancePanel(envelope, state) {
    clearElement(state.provenanceContent);
    state.provenanceContent.appendChild(el("h3", null, "Provenienza"));
    renderProvenanceList(state.provenanceContent, envelope.provenance);
    state.provenanceContent.appendChild(el("h3", null, "Limiti dichiarati"));
    renderLimitationsList(state.provenanceContent, envelope.limitations);
    state.provenanceRendered = true;
  }

  function renderSummary(envelope, state) {
    var data = envelope.data;
    clearElement(state.overviewContent);
    state.overviewContent.hidden = false;

    state.overviewContent.appendChild(el("h3", null, "Conteggi della coda metodologica"));
    var countsList = el("dl", "detail-list");
    appendDef(countsList, "Domande totali (total_questions)", data.total_questions, "Non disponibile.", false);
    appendDef(countsList, "Dataset interessati (dataset_count)", data.dataset_count, "Non disponibile.", false);
    appendDef(countsList, "Domande senza esempi originali (missing_original_examples_count)",
      data.missing_original_examples_count, "Non disponibile.", false);
    appendDef(countsList, "Esempi preparati internamente (prepared_examples_count)",
      data.prepared_examples_count, "Non disponibile.", false);
    appendDef(countsList, "Confronti visuali preparati (visual_comparison_count)",
      data.visual_comparison_count, "Non disponibile.", false);
    appendDef(countsList, "Decisioni registrate (decision_history_count)",
      data.decision_history_count, "Non disponibile.", false);
    appendDef(countsList, "Approvazioni da agenti (approved_by_agents)",
      data.approved_by_agents, "Non disponibile.", false);
    appendStatusDef(countsList, "Stato della coda (queue_status)",
      queueStatusLabel(data.queue_status), data.queue_status);
    appendStatusDef(countsList, "Visibilità (visibility)",
      visibilityLabel(data.visibility), data.visibility);
    appendStatusDef(countsList, "Stato di pubblicazione (publication_state)",
      publicationLabel(data.publication_state), data.publication_state);
    appendDef(countsList, "Rilascio prodotto (product_release)", data.product_release, "Non disponibile.", true);
    appendDef(countsList, "Hash della coda (queue_sha256)", data.queue_sha256, "Non disponibile.", true);
    state.overviewContent.appendChild(countsList);

    if (data.decision_history_count === 0 || data.decision_history_status === "no_recorded_decisions") {
      state.overviewContent.appendChild(el("p", "notice",
        "Nessuna decisione registrata (decision_history_status: " + data.decision_history_status + ")."));
    } else {
      var historyStatusList = el("dl", "detail-list");
      appendDef(historyStatusList, "Stato storia decisioni (decision_history_status)",
        data.decision_history_status, "Non disponibile.", true);
      state.overviewContent.appendChild(historyStatusList);
    }

    state.overviewContent.appendChild(el("h4", null, "Conteggi per stato (status_counts)"));
    var statusList = el("dl", "detail-list");
    var statusCounts = isPlainObject(data.status_counts) ? data.status_counts : {};
    var renderedStatuses = [];
    STATUS_ORDER.forEach(function (key) {
      if (!Object.prototype.hasOwnProperty.call(statusCounts, key)) {
        return;
      }
      appendCountRow(statusList, questionStatusLabel(key), key, statusCounts[key]);
      renderedStatuses.push(key);
    });
    Object.keys(statusCounts).sort().forEach(function (key) {
      if (renderedStatuses.indexOf(key) !== -1) {
        return;
      }
      appendCountRow(statusList, questionStatusLabel(key), key, statusCounts[key]);
    });
    if (Object.keys(statusCounts).length === 0) {
      appendDef(statusList, "Conteggi per stato", null, "Nessun conteggio di stato presente.", false);
    }
    state.overviewContent.appendChild(statusList);

    state.overviewContent.appendChild(el("h4", null, "Conteggi per categoria (category_counts)"));
    var categoryList = el("dl", "detail-list");
    var categoryCounts = isPlainObject(data.category_counts) ? data.category_counts : {};
    var categoryKeys = Object.keys(categoryCounts).sort();
    if (categoryKeys.length === 0) {
      appendDef(categoryList, "Conteggi per categoria", null, "Nessun conteggio di categoria presente.", false);
    } else {
      categoryKeys.forEach(function (key) {
        appendCountRow(categoryList, "Categoria: " + key, key, categoryCounts[key]);
      });
    }
    state.overviewContent.appendChild(categoryList);

    state.overviewContent.appendChild(el("p", "notice",
      "Gli esempi preparati internamente e i confronti visuali illustrativi sono preparazione interna riproducibile, non raccomandazioni né approvazioni di esperti; nessuna decisione è approvata da agenti o esperti tramite questa interfaccia."));

    state.overviewContent.appendChild(el("h4", null, "Provenienza"));
    renderProvenanceList(state.overviewContent, envelope.provenance);
    state.overviewContent.appendChild(el("h4", null, "Limiti dichiarati"));
    renderLimitationsList(state.overviewContent, envelope.limitations);
  }

  function loadSummary(requestSerial, state) {
    return fetchJsonEnvelope("/v1/methodology/summary", validateSummaryData).then(function (envelope) {
      if (requestSerial !== state.overviewRequestSerial) {
        return;
      }
      clearError(state.overviewError);
      try {
        state.summaryData = envelope.data;
        renderSummary(envelope, state);
        populateSummaryFilters(envelope.data, state);
        renderProvenancePanel(envelope, state);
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
      showError(state.overviewError, withRetryHint(errorText(error, "Impossibile caricare la panoramica della coda metodologica.")));
    });
  }

  function questionsQueryUrl(query, filters, cursor) {
    var parts = ["q=" + encodeURIComponent(query)];
    ["status", "category", "dataset"].forEach(function (name) {
      var value = filters && isPresentString(filters[name]) ? filters[name] : "";
      if (value !== "") {
        parts.push(name + "=" + encodeURIComponent(value));
      }
    });
    parts.push("limit=" + SEARCH_LIMIT);
    if (isPresentString(cursor)) {
      parts.push("cursor=" + encodeURIComponent(cursor));
    }
    return "/v1/methodology/questions?" + parts.join("&");
  }

  function appendStringList(parent, items, emptyMessage, asCode) {
    if (!Array.isArray(items) || items.length === 0) {
      parent.appendChild(el("p", "null-value", emptyMessage));
      return;
    }
    var list = el("ul", "question-list-plain");
    items.forEach(function (item) {
      var li = document.createElement("li");
      if (typeof item === "string") {
        if (asCode) {
          li.appendChild(el("code", null, item));
        } else {
          li.appendChild(document.createTextNode(item));
        }
      } else if (isPlainObject(item) || Array.isArray(item)) {
        renderStructuredValue(li, item, 0);
      } else {
        li.textContent = displayScalar(item, "Non disponibile");
      }
      list.appendChild(li);
    });
    parent.appendChild(list);
  }

  function appendSafeLink(parent, rawUrl, label) {
    var safeUrl = safeAbsoluteHttpUrl(rawUrl);
    if (!safeUrl) {
      return false;
    }
    var link = document.createElement("a");
    link.href = safeUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.referrerPolicy = "no-referrer";
    link.textContent = isPresentString(label) ? label : rawUrl;
    parent.appendChild(link);
    return true;
  }

  function appendCitationValue(parent, value) {
    if (typeof value === "string") {
      if (!appendSafeLink(parent, value, value)) {
        parent.appendChild(document.createTextNode(value));
      }
      return;
    }
    if (isPlainObject(value)) {
      var keys = Object.keys(value);
      if (keys.length === 0) {
        parent.appendChild(el("span", "null-value", "Voce non disponibile."));
        return;
      }
      var dl = el("dl", "detail-list compact-list");
      keys.forEach(function (key) {
        dl.appendChild(el("dt", null, key));
        var dd = document.createElement("dd");
        var entry = value[key];
        if (typeof entry === "string") {
          if (!appendSafeLink(dd, entry, entry)) {
            dd.appendChild(document.createTextNode(entry));
          }
        } else {
          renderStructuredValue(dd, entry, 0);
        }
        dl.appendChild(dd);
      });
      parent.appendChild(dl);
      return;
    }
    renderStructuredValue(parent, value, 0);
  }

  function appendCitationList(parent, citations) {
    if (!Array.isArray(citations) || citations.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessuna citazione nella coda."));
      return;
    }
    var list = el("ul", "evidence-list");
    citations.forEach(function (citation) {
      var li = document.createElement("li");
      appendCitationValue(li, citation);
      list.appendChild(li);
    });
    parent.appendChild(list);
  }

  function appendExampleList(parent, examples, emptyMessage) {
    if (!Array.isArray(examples) || examples.length === 0) {
      parent.appendChild(el("p", "null-value", emptyMessage));
      return;
    }
    var list = el("ul", "evidence-list");
    examples.forEach(function (example) {
      var li = document.createElement("li");
      if (typeof example === "string") {
        li.appendChild(document.createTextNode(example));
      } else {
        renderStructuredValue(li, example, 0);
      }
      list.appendChild(li);
    });
    parent.appendChild(list);
  }

  function buildVisualItem(item) {
    var li = el("li", "visual-item");
    var label = isPresentString(item.label) ? item.label : "Elemento senza etichetta";
    li.appendChild(el("p", "visual-label", label));
    var maxValue = item.max_value;
    var value = item.value;
    var numericValue = typeof value === "number" && isFinite(value) ? value : null;
    var numericMax = typeof item.max_value === "number" && isFinite(item.max_value) ? item.max_value : null;
    if (numericValue !== null && numericMax !== null && numericMax > 0 &&
        numericValue >= 0 && numericValue <= numericMax) {
      var meter = document.createElement("meter");
      meter.setAttribute("min", "0");
      meter.setAttribute("max", String(numericMax));
      meter.setAttribute("value", String(numericValue));
      meter.setAttribute("aria-label", "Valore illustrativo per " + label);
      li.appendChild(meter);
    }
    var valueLine = el("p");
    valueLine.appendChild(document.createTextNode("Valore numerico: "));
    valueLine.appendChild(document.createTextNode(numericValue !== null ? String(numericValue) : "non disponibile"));
    valueLine.appendChild(document.createTextNode(" · Massimo: "));
    valueLine.appendChild(document.createTextNode(numericMax !== null ? String(numericMax) : "non disponibile"));
    li.appendChild(valueLine);
    var displayLine = el("p");
    displayLine.appendChild(document.createTextNode("Valore visualizzato: "));
    displayLine.appendChild(document.createTextNode(
      isPresentString(item.display) ? item.display : "non disponibile"));
    li.appendChild(displayLine);
    li.appendChild(el("p", "hint",
      "Nota: " + (isPresentString(item.note) ? item.note : "nessuna")));
    return li;
  }

  function buildVisualComparison(comparison, index) {
    var card = el("article", "visual-comparison");
    var title = isPresentString(comparison.title)
      ? comparison.title
      : "Confronto visuale " + (index + 1) + " senza titolo";
    card.appendChild(el("h4", null, title));
    var captionLine = el("p", "visual-caption");
    if (isPresentString(comparison.caption)) {
      captionLine.appendChild(document.createTextNode(comparison.caption + " — "));
    }
    captionLine.appendChild(el("span", "badge badge-warning", "illustrativo, non approvato"));
    card.appendChild(captionLine);
    card.appendChild(el("p", "hint",
      "Unità dichiarata: " + (isPresentString(comparison.unit) ? comparison.unit : "non indicata")));
    var items = Array.isArray(comparison.items) ? comparison.items : [];
    if (items.length === 0) {
      card.appendChild(el("p", "null-value", "Nessun elemento di confronto indicato."));
      return card;
    }
    var list = el("ul", "visual-item-list");
    items.forEach(function (item) {
      if (isPlainObject(item)) {
        var prepared = {
          label: item.label,
          value: item.value,
          max_value: comparison.max_value,
          display: item.display,
          note: item.note
        };
        list.appendChild(buildVisualItem(prepared));
      }
    });
    card.appendChild(list);
    return card;
  }

  function renderQuestionsList(parent, items, emptyMessage) {
    if (!Array.isArray(items) || items.length === 0) {
      parent.appendChild(el("p", "null-value", emptyMessage));
      return;
    }
    var list = el("ul", "question-list-plain");
    items.forEach(function (item) {
      var li = document.createElement("li");
      if (typeof item === "string") {
        li.appendChild(document.createTextNode(item));
      } else {
        renderStructuredValue(li, item, 0);
      }
      list.appendChild(li);
    });
    parent.appendChild(list);
  }

  function buildRepresentationCard(representation, index) {
    var card = el("article", "representation-card");
    var label = isPresentString(representation.label)
      ? representation.label
      : "Rappresentazione " + (index + 1) + " senza etichetta";
    card.appendChild(el("h4", null, label));
    var meta = el("dl", "detail-list");
    appendStatusDef(meta, "Fase (stage)", stageLabel(representation.stage), representation.stage);
    appendDef(meta, "Etichetta (label)", representation.label, "Non disponibile.", false);
    card.appendChild(meta);
    card.appendChild(el("h5", null, "Contenuto (content)"));
    if (typeof representation.content === "string") {
      if (representation.content === "") {
        card.appendChild(el("p", "null-value", "Contenuto vuoto."));
      } else {
        card.appendChild(el("p", "representation-content", representation.content));
      }
    } else if (representation.content === null || representation.content === undefined) {
      card.appendChild(el("p", "null-value", "Contenuto non disponibile."));
    } else {
      var contentBox = el("div");
      renderStructuredValue(contentBox, representation.content, 0);
      card.appendChild(contentBox);
    }
    return card;
  }

  function buildQuestionCard(item, state) {
    var card = el("article", "question-card");
    var headingId = uniqueId("question-id-title");
    card.setAttribute("aria-labelledby", headingId);

    var header = el("div", "question-card-header");
    var titleWrap = el("div");
    titleWrap.appendChild(el("p", "eyebrow", "Domanda metodologica"));
    var heading = el("h3", "question-card-id");
    heading.id = headingId;
    heading.appendChild(el("code", null, item.id));
    titleWrap.appendChild(heading);
    header.appendChild(titleWrap);

    var badges = el("div", "detail-badges");
    appendTranslatedCode(badges, questionStatusLabel(item.status), item.status);
    header.appendChild(badges);
    card.appendChild(header);

    card.appendChild(el("p", "question-problem",
      isPresentString(item.problem) ? item.problem : "Problema non disponibile."));

    var list = el("dl", "detail-list");
    appendDef(list, "Categoria (category)", item.category, "Non specificata.", false);
    var datasetsDd = document.createElement("dd");
    appendStringList(datasetsDd, item.affected_datasets, "Nessun dataset interessato indicato.", true);
    appendDefNode(list, "Dataset interessati (affected_datasets)", datasetsDd);
    card.appendChild(list);

    var button = el("button", "button", "Apri domanda");
    button.type = "button";
    button.setAttribute("aria-label", "Apri la domanda metodologica " + item.id);
    button.addEventListener("click", function () {
      openQuestion(item.id, true, state);
    });
    card.appendChild(button);
    return card;
  }

  function updateSearchChrome(query, filters, total, shown, state) {
    var totalText = typeof total === "number" && isFinite(total) ? String(total) : "non disponibile";
    var queryLabel = query !== "" ? " per «" + query + "»" : "";
    var filterParts = [];
    if (isPresentString(filters.status)) {
      filterParts.push("stato «" + questionStatusLabel(filters.status) + " [" + filters.status + "]»");
    }
    if (isPresentString(filters.category)) {
      filterParts.push("categoria «" + filters.category + "»");
    }
    if (isPresentString(filters.dataset)) {
      filterParts.push("dataset «" + filters.dataset + "»");
    }
    var filterText = filterParts.length > 0 ? " (filtri: " + filterParts.join("; ") + ")" : "";
    if (shown > 0) {
      state.searchResultsWrap.hidden = false;
      state.questionsEmpty.hidden = true;
      state.searchStatus.textContent = "Mostrate " + shown + " di " + totalText +
        " domande metodologiche" + queryLabel + filterText + ".";
    } else {
      state.searchResultsWrap.hidden = true;
      state.questionsEmpty.hidden = false;
      if (query !== "" || filterParts.length > 0) {
        state.questionsEmpty.textContent = "Nessuna domanda metodologica corrisponde alla ricerca e ai filtri selezionati. Modifica il testo o azzera i filtri, quindi riprova.";
      } else {
        state.questionsEmpty.textContent = "Nessuna domanda metodologica disponibile nella coda interna.";
      }
      state.searchStatus.textContent = "Nessun risultato" + queryLabel + filterText + ".";
    }
    if (isPresentString(state.searchCursor)) {
      state.searchMore.hidden = false;
      state.searchMore.disabled = false;
      state.searchMore.textContent = "Carica altre domande";
    } else {
      state.searchMore.hidden = true;
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Carica altre domande";
    }
  }

  function setSearchBusy(busy, state) {
    state.searchSubmit.disabled = busy || !state.ready;
    state.searchSection.setAttribute("aria-busy", busy ? "true" : "false");
  }

  function collectDatasets(items, state) {
    var changed = false;
    items.forEach(function (item) {
      if (!isPlainObject(item) || !Array.isArray(item.affected_datasets)) {
        return;
      }
      item.affected_datasets.forEach(function (dataset) {
        if (isPresentString(dataset) && state.knownDatasets.indexOf(dataset) === -1) {
          state.knownDatasets.push(dataset);
          changed = true;
        }
      });
    });
    if (changed) {
      state.knownDatasets.sort();
      populateFilterSelect(state.filterDataset, state.knownDatasets, "Tutti i dataset",
        state.filterDataset.value, null);
    }
  }

  function runSearch(query, filters, append, state) {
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
      state.searchFilters = {
        status: isPresentString(filters.status) ? filters.status : "",
        category: isPresentString(filters.category) ? filters.category : "",
        dataset: isPresentString(filters.dataset) ? filters.dataset : ""
      };
      state.searchCursor = null;
      state.searchItems = [];
      state.searchTotal = null;
      clearError(state.searchError);
      state.questionsEmpty.hidden = true;
      state.searchResultsWrap.hidden = true;
      state.searchMore.hidden = true;
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Carica altre domande";
      clearElement(state.questionsList);
      state.searchStatus.textContent = "Ricerca in corso…";
    }
    var serial = state.searchRequestSerial;
    var requestQuery = append ? state.searchQuery : query;
    var requestFilters = append ? state.searchFilters : {
      status: isPresentString(filters.status) ? filters.status : "",
      category: isPresentString(filters.category) ? filters.category : "",
      dataset: isPresentString(filters.dataset) ? filters.dataset : ""
    };
    var cursor = append ? state.searchCursor : null;
    setSearchBusy(true, state);

    fetchJsonEnvelope(questionsQueryUrl(requestQuery, requestFilters, cursor), validateQuestionListData)
      .then(function (envelope) {
        if (serial !== state.searchRequestSerial) {
          return;
        }
        try {
          var items = envelope.data.items;
          if (!append) {
            clearElement(state.questionsList);
            state.searchItems = [];
          }
          var fragment = document.createDocumentFragment();
          items.forEach(function (item) {
            state.searchItems.push(item);
            fragment.appendChild(buildQuestionCard(item, state));
          });
          state.questionsList.appendChild(fragment);
          state.searchTotal = envelope.data.total;
          state.searchCursor = isPresentString(envelope.next_cursor) ? envelope.next_cursor : null;
          collectDatasets(items, state);
          clearError(state.searchError);
          if (!state.provenanceRendered) {
            renderProvenancePanel(envelope, state);
          }
          updateSearchChrome(requestQuery, requestFilters, envelope.data.total,
            state.searchItems.length, state);
        } catch (renderError) {
          state.searchStatus.textContent = "Ricerca non interpretabile.";
          showError(state.searchError, "Risposta del servizio API interno non interpretabile durante la ricerca delle domande.");
        }
        setSearchBusy(false, state);
      }, function (error) {
        if (serial !== state.searchRequestSerial) {
          return;
        }
        setSearchBusy(false, state);
        var message = error && error.apiStatus === 404
          ? "Ricerca non disponibile nel rilascio interno (HTTP 404). Verifica la configurazione del rilascio e riprova."
          : errorText(error, "Impossibile eseguire la ricerca delle domande metodologiche.");
        showError(state.searchError, withRetryHint(message));
        if (append) {
          if (isPresentString(state.searchCursor)) {
            state.searchMore.hidden = false;
            state.searchMore.disabled = false;
            state.searchMore.textContent = "Carica altre domande";
          }
        } else {
          state.searchStatus.textContent = "Ricerca non riuscita.";
          state.searchResultsWrap.hidden = true;
          state.questionsEmpty.hidden = true;
        }
      });
  }

  function createDetailSection(parent, title) {
    var section = el("section", "profile-block");
    var headingId = uniqueId("detail-section-title");
    var heading = el("h3", null, title);
    heading.id = headingId;
    section.setAttribute("aria-labelledby", headingId);
    section.appendChild(heading);
    parent.appendChild(section);
    return section;
  }

  function renderDetail(envelope, record, focusHeading, state) {
    clearElement(state.detailBadges);
    clearElement(state.detailContent);

    state.detailTitle.textContent = "Domanda metodologica: " + record.id;
    state.detailBadges.appendChild(el("span", "badge", questionStatusLabel(record.status)));
    if (isPresentString(record.status)) {
      state.detailBadges.appendChild(document.createTextNode(" "));
      state.detailBadges.appendChild(el("code", "state-raw", record.status));
    }
    state.detailBadges.appendChild(el("span", "badge badge-warning",
      "Proposta non approvata — in attesa di revisione umana"));

    var section1 = createDetailSection(state.detailContent, "Identificazione e stato");
    section1.appendChild(el("p", "warning",
      "Proposta non approvata — in attesa di revisione umana"));
    var identityList = el("dl", "detail-list");
    appendDef(identityList, "ID domanda (id)", record.id, "Non disponibile.", true);
    appendStatusDef(identityList, "Stato (status)", questionStatusLabel(record.status), record.status);
    appendDef(identityList, "Categoria (category)", record.category, "Non specificata.", false);
    var disciplinesDd = document.createElement("dd");
    appendStringList(disciplinesDd, record.disciplines, "Nessuna disciplina indicata.", true);
    appendDefNode(identityList, "Discipline (disciplines)", disciplinesDd);
    appendDef(identityList, "Competenze richieste (required_expertise)",
      record.required_expertise, "Non indicate.", false);
    section1.appendChild(identityList);

    var section2 = createDetailSection(state.detailContent, "Problema e domande per esperti");
    section2.appendChild(el("h4", null, "Problema (problem)"));
    section2.appendChild(el("p", null,
      isPresentString(record.problem) ? record.problem : "Problema non disponibile."));
    section2.appendChild(el("h4", null, "Domande proposte per gli esperti (proposed_interview_questions)"));
    appendStringList(section2, record.proposed_interview_questions,
      "Nessuna domanda proposta per gli esperti.", false);
    section2.appendChild(el("h4", null, "Conseguenze per la visualizzazione (visualisation_consequences)"));
    appendStringList(section2, record.visualisation_consequences,
      "Nessuna conseguenza di visualizzazione indicata.", false);

    var section3 = createDetailSection(state.detailContent, "Dataset interessati");
    appendStringList(section3, record.affected_datasets,
      "Nessun dataset interessato indicato.", true);

    var section4 = createDetailSection(state.detailContent, "Evidenza originale dalla coda");
    section4.appendChild(el("h4", null, "Citazioni (evidence.citations)"));
    appendCitationList(section4, record.evidence.citations);
    section4.appendChild(el("h4", null, "Esempi originali rappresentativi (evidence.representative_examples)"));
    appendExampleList(section4, record.evidence.representative_examples,
      "Nessun esempio originale nella coda");

    var section5 = createDetailSection(state.detailContent, "Esempi preparati internamente (non approvati)");
    section5.appendChild(el("p", "notice",
      "Esempi preparati internamente riproducibili: non sono raccomandazioni né approvazioni di esperti."));
    appendExampleList(section5, record.prepared.examples,
      "Nessun esempio preparato internamente (non approvato).");

    var section6 = createDetailSection(state.detailContent, "Rappresentazioni originali e strutturali");
    if (!Array.isArray(record.prepared.representations) || record.prepared.representations.length === 0) {
      section6.appendChild(el("p", "no-data",
        "Rappresentazioni non ancora preparate per questa domanda"));
    } else {
      record.prepared.representations.forEach(function (representation, index) {
        if (isPlainObject(representation)) {
          section6.appendChild(buildRepresentationCard(representation, index));
        }
      });
    }

    var section7 = createDetailSection(state.detailContent, "Confronti visuali illustrativi");
    section7.appendChild(el("p", "notice",
      "Confronti visuali illustrativi preparati internamente e non approvati: non sono grafici di concentrazione tra fonti né prove di comparabilità."));
    if (!Array.isArray(record.prepared.visual_comparisons) || record.prepared.visual_comparisons.length === 0) {
      section7.appendChild(el("p", "no-data",
        "Nessun confronto visuale illustrativo preparato per questa domanda."));
    } else {
      record.prepared.visual_comparisons.forEach(function (comparison, index) {
        if (isPlainObject(comparison)) {
          section7.appendChild(buildVisualComparison(comparison, index));
        }
      });
    }

    var section8 = createDetailSection(state.detailContent, "Interpretazioni e alternative");
    var unresolved = isPlainObject(record.unresolved_decision) ? record.unresolved_decision : {};
    var unresolvedList = el("dl", "detail-list");
    appendStatusDef(unresolvedList, "Stato proposta (proposal_status)",
      proposalStatusLabel(unresolved.proposal_status), unresolved.proposal_status);
    unresolvedList.appendChild(el("dt", null, "Proposta (non approvata)"));
    var proposalDd = document.createElement("dd");
    proposalDd.appendChild(document.createTextNode(
      isPresentString(unresolved.proposal) ? unresolved.proposal : "Nessuna proposta indicata."));
    unresolvedList.appendChild(proposalDd);
    section8.appendChild(unresolvedList);
    section8.appendChild(el("h4", null, "Alternative (alternatives)"));
    appendStringList(section8, unresolved.alternatives, "Nessuna alternativa indicata.", false);
    section8.appendChild(el("h4", null, "Interpretazioni potenziali (potential_interpretations)"));
    appendStringList(section8, unresolved.potential_interpretations,
      "Nessuna interpretazione potenziale indicata.", false);

    var section9 = createDetailSection(state.detailContent, "Collegamenti contestuali");
    section9.appendChild(el("p", "notice",
      "I collegamenti contestuali si aprono solo su azione dell'utente; i servizi interni collegati devono essere in esecuzione e nessun collegamento viene interrogato automaticamente."));
    if (!Array.isArray(record.prepared.related_links) || record.prepared.related_links.length === 0) {
      section9.appendChild(el("p", "null-value", "Nessun collegamento contestuale indicato."));
    } else {
      record.prepared.related_links.forEach(function (link) {
        if (!isPlainObject(link)) {
          return;
        }
        var item = el("div", "related-link-item");
        var label = isPresentString(link.label) ? link.label : "Collegamento contestuale";
        var urlText = isPresentString(link.url) ? link.url : "";
        if (appendSafeLink(item, urlText, label)) {
          item.appendChild(document.createTextNode(" "));
          item.appendChild(el("code", null, urlText));
        } else {
          item.appendChild(el("strong", null, label));
          item.appendChild(document.createTextNode(" — "));
          item.appendChild(el("code", null, urlText !== "" ? urlText : "URL non disponibile"));
          item.appendChild(el("p", "hint",
            "Collegamento non disponibile: è richiesto un URL assoluto HTTP o HTTPS."));
        }
        if (isPresentString(link.note)) {
          item.appendChild(el("p", "hint", "Nota: " + link.note));
        }
        section9.appendChild(item);
      });
    }

    var section10 = createDetailSection(state.detailContent, "Storia delle decisioni");
    var historyStatusList = el("dl", "detail-list");
    appendDef(historyStatusList, "Stato storia decisioni (decision_history_status)",
      record.decision_history_status, "Non disponibile.", true);
    section10.appendChild(historyStatusList);
    if (!Array.isArray(record.decision_history) || record.decision_history.length === 0) {
      section10.appendChild(el("p", "no-data",
        "Nessuna decisione registrata; stato awaiting_human_review"));
    } else {
      renderQuestionsList(section10, record.decision_history, "Nessuna decisione registrata.");
    }
    section10.appendChild(el("p", "notice",
      "Nessuna decisione è approvata da agenti o esperti tramite questa interfaccia; non sono presenti controlli di approvazione o modifica."));

    state.detailStatus.textContent = "Dettaglio caricato per la domanda " + record.id + ".";
    clearError(state.detailError);
    if (focusHeading) {
      try {
        state.detailTitle.focus();
      } catch (error) {
        /* focus is best-effort */
      }
    }
  }

  function loadDetail(id, focusHeading, state) {
    if (!isValidQuestionId(id)) {
      state.detailSection.hidden = false;
      clearElement(state.detailBadges);
      clearElement(state.detailContent);
      state.detailTitle.textContent = "Dettaglio domanda non disponibile";
      state.detailStatus.textContent = "Identificativo domanda non valido.";
      showError(state.detailError,
        "Identificativo domanda non valido: atteso un identificativo testuale non vuoto senza spazi o caratteri di percorso.");
      return;
    }
    state.detailRequestSerial += 1;
    var serial = state.detailRequestSerial;
    state.currentQuestionId = id;
    clearError(state.detailError);
    clearElement(state.detailBadges);
    clearElement(state.detailContent);
    state.detailSection.hidden = false;
    state.detailSection.setAttribute("aria-busy", "true");
    state.detailTitle.textContent = "Caricamento della domanda metodologica " + id + "…";
    state.detailStatus.textContent = "Caricamento della domanda metodologica " + id + "…";

    var url = "/v1/methodology/questions/" + encodeURIComponent(id);
    fetchJsonEnvelope(url, validateQuestionData).then(function (envelope) {
      if (serial !== state.detailRequestSerial) {
        return;
      }
      try {
        if (!state.provenanceRendered) {
          renderProvenancePanel(envelope, state);
        }
        renderDetail(envelope, envelope.data, focusHeading, state);
      } catch (renderError) {
        clearElement(state.detailBadges);
        clearElement(state.detailContent);
        state.detailTitle.textContent = "Dettaglio domanda non disponibile";
        state.detailStatus.textContent = "Dettaglio non interpretabile.";
        showError(state.detailError, "Risposta del servizio API interno non interpretabile durante il dettaglio della domanda.");
      }
      state.detailSection.setAttribute("aria-busy", "false");
    }, function (error) {
      if (serial !== state.detailRequestSerial) {
        return;
      }
      state.detailSection.setAttribute("aria-busy", "false");
      clearElement(state.detailBadges);
      clearElement(state.detailContent);
      state.detailTitle.textContent = "Dettaglio domanda non disponibile";
      state.detailStatus.textContent = "Caricamento del dettaglio non riuscito.";
      var message;
      if (error && error.apiStatus === 404) {
        message = "Domanda metodologica non trovata nella coda interna (HTTP 404). Verifica l'identificativo e riprova.";
      } else {
        message = withRetryHint(errorText(error, "Impossibile caricare il dettaglio della domanda metodologica."));
      }
      showError(state.detailError, message);
    });
  }

  function openQuestion(id, focusHeading, state) {
    if (!state.ready) {
      return;
    }
    if (!isValidQuestionId(id)) {
      loadDetail(id, focusHeading, state);
      return;
    }
    state.currentQuestionId = id;
    syncUrl(state);
    loadDetail(id, focusHeading, state);
  }

  function readFormValues(state) {
    return {
      query: state.searchInput.value.trim(),
      filters: {
        status: state.filterStatus.value,
        category: state.filterCategory.value,
        dataset: state.filterDataset.value
      }
    };
  }

  function init() {
    var servicePanel = document.getElementById("service-panel");
    var serviceMessage = document.getElementById("service-message");
    var serviceRetry = document.getElementById("service-retry");
    var overviewReload = document.getElementById("overview-reload");
    var overviewStatus = document.getElementById("overview-status");
    var overviewError = document.getElementById("overview-error");
    var overviewContent = document.getElementById("overview-content");
    var searchSection = document.getElementById("search-section");
    var searchForm = document.getElementById("search-form");
    var searchInput = document.getElementById("search-input");
    var filterStatus = document.getElementById("filter-status");
    var filterCategory = document.getElementById("filter-category");
    var filterDataset = document.getElementById("filter-dataset");
    var searchSubmit = document.getElementById("search-submit");
    var searchReset = document.getElementById("search-reset");
    var searchStatus = document.getElementById("search-status");
    var searchError = document.getElementById("search-error");
    var searchResultsWrap = document.getElementById("search-results-wrap");
    var questionsList = document.getElementById("questions-list");
    var questionsEmpty = document.getElementById("questions-empty");
    var searchMore = document.getElementById("search-more");
    var detailSection = document.getElementById("detail-section");
    var detailTitle = document.getElementById("detail-title");
    var detailBadges = document.getElementById("detail-badges");
    var detailStatus = document.getElementById("detail-status");
    var detailError = document.getElementById("detail-error");
    var detailContent = document.getElementById("detail-content");
    var provenanceContent = document.getElementById("provenance-content");
    var footerRelease = document.getElementById("footer-release");
    var footerQueue = document.getElementById("footer-queue");

    if (!servicePanel || !serviceMessage || !serviceRetry ||
        !overviewReload || !overviewStatus || !overviewError || !overviewContent ||
        !searchSection || !searchForm || !searchInput || !filterStatus || !filterCategory ||
        !filterDataset || !searchSubmit || !searchReset || !searchStatus || !searchError ||
        !searchResultsWrap || !questionsList || !questionsEmpty || !searchMore ||
        !detailSection || !detailTitle || !detailBadges || !detailStatus || !detailError ||
        !detailContent || !provenanceContent || !footerRelease || !footerQueue) {
      return;
    }

    var state = {
      ready: false,
      release: null,
      queueSha256: null,
      overviewRequestSerial: 0,
      summaryData: null,
      provenanceRendered: false,
      knownDatasets: [],
      searchQuery: "",
      searchFilters: { status: "", category: "", dataset: "" },
      searchCursor: null,
      searchItems: [],
      searchTotal: null,
      searchRequestSerial: 0,
      detailRequestSerial: 0,
      currentQuestionId: null,
      servicePanel: servicePanel,
      serviceMessage: serviceMessage,
      overviewReload: overviewReload,
      overviewStatus: overviewStatus,
      overviewError: overviewError,
      overviewContent: overviewContent,
      searchSection: searchSection,
      searchForm: searchForm,
      searchInput: searchInput,
      filterStatus: filterStatus,
      filterCategory: filterCategory,
      filterDataset: filterDataset,
      searchSubmit: searchSubmit,
      searchReset: searchReset,
      searchStatus: searchStatus,
      searchError: searchError,
      searchResultsWrap: searchResultsWrap,
      questionsList: questionsList,
      questionsEmpty: questionsEmpty,
      searchMore: searchMore,
      detailSection: detailSection,
      detailTitle: detailTitle,
      detailBadges: detailBadges,
      detailStatus: detailStatus,
      detailError: detailError,
      detailContent: detailContent,
      provenanceContent: provenanceContent,
      footerRelease: footerRelease,
      footerQueue: footerQueue
    };

    function setControlsDisabled(disabled) {
      searchInput.disabled = disabled;
      filterStatus.disabled = disabled;
      filterCategory.disabled = disabled;
      filterDataset.disabled = disabled;
      searchSubmit.disabled = disabled;
      searchReset.disabled = disabled;
      overviewReload.disabled = disabled;
    }

    function showServiceError(detail) {
      var message = "Il servizio API interno non è disponibile o la configurazione non è valida: il servizio API interno deve essere avviato e la pagina va aperta tramite il servizio same-origin, non come file locale.";
      if (isPresentString(detail)) {
        message += " Dettaglio: " + detail;
      }
      message += " Avvia il servizio API interno, poi ricarica la pagina o premi «Riprova».";
      serviceMessage.textContent = message;
      servicePanel.hidden = false;
      state.ready = false;
      setControlsDisabled(true);
      overviewStatus.textContent = "Servizio API interno non disponibile.";
      searchStatus.textContent = "Servizio API interno non disponibile.";
      footerRelease.textContent = "Rilascio API: non disponibile.";
      footerQueue.textContent = "Coda metodologica: non disponibile.";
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
      overviewStatus.textContent = "Caricamento della panoramica…";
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
      var values = readFormValues(state);
      state.searchQuery = values.query;
      state.searchFilters = values.filters;
      syncUrl(state);
      runSearch(values.query, values.filters, false, state);
    });

    searchReset.addEventListener("click", function () {
      if (!state.ready) {
        return;
      }
      searchInput.value = "";
      filterStatus.value = "";
      filterCategory.value = "";
      filterDataset.value = "";
      var emptyFilters = { status: "", category: "", dataset: "" };
      state.searchQuery = "";
      state.searchFilters = emptyFilters;
      syncUrl(state);
      runSearch("", emptyFilters, false, state);
      try {
        searchInput.focus();
      } catch (error) {
        /* focus is best-effort */
      }
    });

    searchMore.addEventListener("click", function () {
      if (!state.ready || !isPresentString(state.searchCursor)) {
        return;
      }
      runSearch(state.searchQuery, state.searchFilters, true, state);
    });

    var configError = validateConfig(window.EDH_METHODOLOGY_CONFIG);
    if (configError) {
      showServiceError(configError);
      return;
    }
    if (typeof window.fetch !== "function") {
      showServiceError("Il browser non supporta fetch, necessario per interrogare il servizio API interno.");
      return;
    }

    state.release = window.EDH_METHODOLOGY_CONFIG.product_release;
    state.queueSha256 = window.EDH_METHODOLOGY_CONFIG.queue_sha256;
    state.ready = true;
    setControlsDisabled(false);
    footerRelease.textContent = "Rilascio API: " + state.release + ".";
    footerQueue.textContent = "Coda metodologica (queue_sha256): " + state.queueSha256 + ".";
    overviewStatus.textContent = "Caricamento della panoramica…";
    searchStatus.textContent = "Caricamento delle domande metodologiche dal servizio API interno…";

    state.overviewRequestSerial += 1;
    var initialOverviewSerial = state.overviewRequestSerial;
    loadSummary(initialOverviewSerial, state).then(function () {
      if (state.ready && initialOverviewSerial === state.overviewRequestSerial) {
        overviewReload.disabled = false;
      }
    });

    var initialQuery = getQueryParam("q");
    var initialStatus = getQueryParam("status");
    var initialCategory = getQueryParam("category");
    var initialDataset = getQueryParam("dataset");
    var initialId = getQueryParam("id");
    var initialFilters = {
      status: initialStatus === null ? "" : initialStatus.trim(),
      category: initialCategory === null ? "" : initialCategory.trim(),
      dataset: initialDataset === null ? "" : initialDataset.trim()
    };
    var initialSearch = initialQuery === null ? "" : initialQuery.trim();
    state.searchQuery = initialSearch;
    state.searchFilters = initialFilters;
    searchInput.value = initialSearch;
    ensureSelectValue(filterStatus, initialFilters.status);
    ensureSelectValue(filterCategory, initialFilters.category);
    ensureSelectValue(filterDataset, initialFilters.dataset);
    runSearch(initialSearch, initialFilters, false, state);

    if (initialId !== null && initialId !== "") {
      if (isValidQuestionId(initialId)) {
        state.currentQuestionId = initialId;
        loadDetail(initialId, false, state);
      } else {
        detailSection.hidden = false;
        detailTitle.textContent = "Dettaglio domanda non disponibile";
        detailStatus.textContent = "Collegamento al dettaglio non valido.";
        showError(detailError,
          "Identificativo domanda nel collegamento non valido: atteso un identificativo testuale non vuoto senza spazi o caratteri di percorso.");
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
