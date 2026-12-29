"use strict";

/*
 * Internal Substance and Parameter Explorer.
 *
 * Static, same-origin browser view for the internal read-only terms API.
 * All data comes from /v1/releases/{release}/terms/... as validated JSON
 * envelopes; no external network request, external asset or publisher fetch
 * is used. Every string is rendered with textContent and DOM APIs only.
 */
(function () {
  var SEARCH_LIMIT = 20;
  var ROLE_VALUES = [
    "reported_parameter",
    "reported_parameter_code",
    "source_cas_claim",
    "header_hint"
  ];
  var CAS_STATUS_ORDER = [
    "valid_syntax",
    "invalid_check_digit",
    "invalid_format",
    "not_applicable"
  ];
  var PROVENANCE_FIELDS = [
    "dataset_id",
    "publisher",
    "snapshot_id",
    "reference_period",
    "role",
    "source_input",
    "license",
    "domain",
    "matrix",
    "programme",
    "namespace",
    "source_member"
  ];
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

  function appendRawLabelDef(list, term, value, fallback) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    if (typeof value === "string") {
      if (value === "") {
        dd.appendChild(el("span", "null-value", fallback + " (stringa vuota)"));
      } else {
        dd.appendChild(el("code", "raw-lexeme", value));
      }
    } else {
      dd.appendChild(el("span", "null-value", fallback));
    }
    list.appendChild(dd);
    return dd;
  }

  function appendNoteDef(list, term, value, fallback) {
    list.appendChild(el("dt", null, term));
    var dd = document.createElement("dd");
    if (typeof value === "string") {
      if (value === "") {
        dd.appendChild(el("span", "null-value", fallback + " (stringa vuota)"));
      } else {
        dd.appendChild(document.createTextNode(value));
      }
    } else {
      dd.appendChild(el("span", "null-value", fallback));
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

  function roleLabel(raw) {
    if (raw === "reported_parameter") {
      return "Parametro riportato";
    }
    if (raw === "reported_parameter_code") {
      return "Codice parametro";
    }
    if (raw === "source_cas_claim") {
      return "Dichiarazione CAS della fonte";
    }
    if (raw === "header_hint") {
      return "Intestazione colonna della fonte";
    }
    if (isPresentString(raw)) {
      return "Ruolo non riconosciuto";
    }
    return "Ruolo non disponibile";
  }

  function casSyntaxInfo(raw) {
    if (raw === "valid_syntax") {
      return {
        label: "Sintassi CAS valida — solo controllo sintattico, non validazione di registro",
        raw: "valid_syntax"
      };
    }
    if (raw === "invalid_check_digit") {
      return { label: "Cifra di controllo CAS non valida", raw: "invalid_check_digit" };
    }
    if (raw === "invalid_format") {
      return { label: "Formato CAS non valido", raw: "invalid_format" };
    }
    if (raw === "not_applicable") {
      return { label: "Non applicabile", raw: "not_applicable" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato sintassi CAS non riconosciuto", raw: raw };
    }
    return { label: "Stato sintassi CAS non disponibile", raw: null };
  }

  function mappingStatusInfo(raw) {
    if (raw === "source_claim_only_unmapped") {
      return { label: "Solo dichiarazione della fonte — non mappato", raw: "source_claim_only_unmapped" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato di mappatura non riconosciuto", raw: raw };
    }
    return { label: "Stato di mappatura non disponibile", raw: null };
  }

  function comparabilityInfo(raw) {
    if (raw === "not_assessed") {
      return { label: "Non valutata", raw: "not_assessed" };
    }
    if (isPresentString(raw)) {
      return { label: "Stato comparabilità non riconosciuto", raw: raw };
    }
    return { label: "Stato comparabilità non disponibile", raw: null };
  }

  function documentedVocabularyStatusInfo(raw) {
    if (raw === "documented_source_vocabulary_label") {
      return {
        label: "Etichetta di vocabolario della fonte (non identità approvata)",
        raw: "documented_source_vocabulary_label"
      };
    }
    if (raw === "documented_vocabulary_label_unavailable") {
      return {
        label: "Etichetta di vocabolario non disponibile per questo codice nella fonte documentata.",
        raw: "documented_vocabulary_label_unavailable"
      };
    }
    if (raw === "no_authoritative_dictionary_acquired") {
      return {
        label: "Nessun dizionario autorevole acquisito per questa fonte (nessuna etichetta assegnata).",
        raw: "no_authoritative_dictionary_acquired"
      };
    }
    if (isPresentString(raw)) {
      return { label: "Stato vocabolario documentato non riconosciuto", raw: raw };
    }
    return { label: "Stato vocabolario documentato non disponibile", raw: null };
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

  function validateConfig(config) {
    if (!isPlainObject(config)) {
      return "Configurazione mancante o non valida: window.EDH_TERMS_CONFIG non è definita.";
    }
    if (!isPresentString(config.product_release)) {
      return "product_release mancante o non valido nella configurazione.";
    }
    if (config.visibility !== "internal_only") {
      return "visibility non consentita nella configurazione: atteso internal_only.";
    }
    if (config.publication_state !== "withheld") {
      return "publication_state non consentito nella configurazione: atteso withheld.";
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
      for (var fieldIndex = 0; fieldIndex < PROVENANCE_FIELDS.length; fieldIndex += 1) {
        var field = PROVENANCE_FIELDS[fieldIndex];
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

  function validateSummaryData(data) {
    if (!isPlainObject(data)) {
      return "data non valido: atteso un oggetto di riepilogo.";
    }
    if (typeof data.total_terms !== "number" || !isFinite(data.total_terms) || data.total_terms < 0) {
      return "total_terms non valido.";
    }
    if (!Array.isArray(data.source_contracts)) {
      return "source_contracts non valido.";
    }
    var contractFields = [
      "dataset_id",
      "publisher",
      "snapshot_id",
      "source_input",
      "source_member",
      "domain",
      "matrix",
      "release",
      "programme",
      "namespace",
      "license"
    ];
    for (var contractIndex = 0; contractIndex < data.source_contracts.length; contractIndex += 1) {
      var contract = data.source_contracts[contractIndex];
      if (!isPlainObject(contract)) {
        return "source_contracts[" + contractIndex + "] non valido.";
      }
      if (!isPresentString(contract.source_contract)) {
        return "source_contracts[" + contractIndex + "].source_contract non valido.";
      }
      for (var fieldIndex = 0; fieldIndex < contractFields.length; fieldIndex += 1) {
        var field = contractFields[fieldIndex];
        if (Object.prototype.hasOwnProperty.call(contract, field) && !isPrimitiveDisplayable(contract[field])) {
          return "source_contracts[" + contractIndex + "]." + field + " non valido.";
        }
      }
    }
    var facets = ["domains", "matrices", "roles"];
    for (var facetIndex = 0; facetIndex < facets.length; facetIndex += 1) {
      var facetName = facets[facetIndex];
      if (!Array.isArray(data[facetName]) || !data[facetName].every(function (entry) {
        return typeof entry === "string";
      })) {
        return facetName + " non valido.";
      }
    }
    if (!isPlainObject(data.cas_syntax_counts)) {
      return "cas_syntax_counts non valido.";
    }
    if (!isPlainObject(data.mapping_summary)) {
      return "mapping_summary non valido.";
    }
    if (!isPlainObject(data.methodology)) {
      return "methodology non valido.";
    }
    if (Object.prototype.hasOwnProperty.call(data, "documented_vocabularies") &&
        data.documented_vocabularies !== null && data.documented_vocabularies !== undefined &&
        !isPlainObject(data.documented_vocabularies) && !Array.isArray(data.documented_vocabularies)) {
      return "documented_vocabularies non valido.";
    }
    if (Object.prototype.hasOwnProperty.call(data, "skipped") &&
        data.skipped !== null && data.skipped !== undefined && !isPlainObject(data.skipped)) {
      return "skipped non valido.";
    }
    return null;
  }

  function validateTermListData(data) {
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
    var requiredStrings = [
      "term_id",
      "source_contract",
      "dataset_id",
      "publisher",
      "snapshot_id",
      "source_input",
      "source_field",
      "role",
      "raw_token",
      "domain",
      "matrix",
      "release",
      "programme",
      "namespace",
      "license",
      "exact_key",
      "search_key",
      "cas_syntax_status",
      "mapping_status",
      "measurement_comparability"
    ];
    var optionalStringFields = [
      "source_member",
      "raw_unit_label",
      "raw_matrix_label",
      "raw_qualifier_label",
      "raw_context_label",
      "raw_related_label",
      "cas_syntax_note",
      "documented_vocabulary_notation",
      "documented_vocabulary_label",
      "documented_vocabulary_uri",
      "documented_vocabulary_status",
      "documented_vocabulary_note"
    ];
    for (var index = 0; index < data.items.length; index += 1) {
      var item = data.items[index];
      if (!isPlainObject(item)) {
        return "items[" + index + "] non valido.";
      }
      for (var requiredIndex = 0; requiredIndex < requiredStrings.length; requiredIndex += 1) {
        var requiredField = requiredStrings[requiredIndex];
        if (!isPresentString(item[requiredField])) {
          return "items[" + index + "]." + requiredField + " non valido.";
        }
      }
      if (Object.prototype.hasOwnProperty.call(item, "source_field_index") &&
          item.source_field_index !== null && item.source_field_index !== undefined &&
          (typeof item.source_field_index !== "number" || !isFinite(item.source_field_index))) {
        return "items[" + index + "].source_field_index non valido.";
      }
      for (var optionalIndex = 0; optionalIndex < optionalStringFields.length; optionalIndex += 1) {
        var optionalField = optionalStringFields[optionalIndex];
        if (Object.prototype.hasOwnProperty.call(item, optionalField) &&
            item[optionalField] !== null && item[optionalField] !== undefined &&
            typeof item[optionalField] !== "string") {
          return "items[" + index + "]." + optionalField + " non valido.";
        }
      }
      if (item.candidate_identity !== null && item.candidate_identity !== undefined &&
          !isPrimitiveDisplayable(item.candidate_identity)) {
        return "items[" + index + "].candidate_identity non valido.";
      }
      if (typeof item.approved_relationship !== "boolean") {
        return "items[" + index + "].approved_relationship non valido.";
      }
      if (!Array.isArray(item.same_text)) {
        return "items[" + index + "].same_text non valido.";
      }
      for (var sameIndex = 0; sameIndex < item.same_text.length; sameIndex += 1) {
        var other = item.same_text[sameIndex];
        if (!isPlainObject(other)) {
          return "items[" + index + "].same_text[" + sameIndex + "] non valido.";
        }
        var sameFields = ["source_contract", "source_field", "role", "raw_token"];
        for (var sameFieldIndex = 0; sameFieldIndex < sameFields.length; sameFieldIndex += 1) {
          var sameField = sameFields[sameFieldIndex];
          if (!isPresentString(other[sameField])) {
            return "items[" + index + "].same_text[" + sameIndex + "]." + sameField + " non valido.";
          }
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

  function buildSearchParams(query, filters) {
    var parts = [];
    if (query !== "") {
      parts.push("q=" + encodeURIComponent(query));
    } else {
      parts.push("q=");
    }
    var names = ["source", "domain", "matrix", "role"];
    names.forEach(function (name) {
      var value = filters && isPresentString(filters[name]) ? filters[name] : "";
      if (value !== "") {
        parts.push(name + "=" + encodeURIComponent(value));
      }
    });
    return parts.join("&");
  }

  function updateUrlSearch(query, filters) {
    try {
      if (window.history && typeof window.history.replaceState === "function") {
        try {
          var url = new URL(window.location.href);
          if (query !== "") {
            url.searchParams.set("q", query);
          } else {
            url.searchParams.delete("q");
          }
          ["source", "domain", "matrix", "role"].forEach(function (name) {
            var value = filters && isPresentString(filters[name]) ? filters[name] : "";
            if (value !== "") {
              url.searchParams.set(name, value);
            } else {
              url.searchParams.delete(name);
            }
          });
          window.history.replaceState(null, "", url.pathname + url.search + url.hash);
        } catch (innerError) {
          var queryString = buildSearchParams(query, filters);
          window.history.replaceState(null, "", "?" + queryString);
        }
      }
    } catch (error) {
      /* history is unavailable or blocked: continue without changing the URL */
    }
  }

  function readInitialParams() {
    var q = getQueryParam("q");
    return {
      query: q === null ? "" : q.trim(),
      filters: {
        source: (getQueryParam("source") || "").trim(),
        domain: (getQueryParam("domain") || "").trim(),
        matrix: (getQueryParam("matrix") || "").trim(),
        role: (getQueryParam("role") || "").trim()
      }
    };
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

  function populateFilters(data, state) {
    var contracts = [];
    if (Array.isArray(data.source_contracts)) {
      data.source_contracts.forEach(function (contract) {
        if (isPlainObject(contract) && isPresentString(contract.source_contract)) {
          contracts.push(contract.source_contract);
        }
      });
    }
    var roleValues = Array.isArray(data.roles) && data.roles.length > 0
      ? data.roles.filter(isPresentString)
      : ROLE_VALUES;
    if (roleValues.length === 0) {
      roleValues = ROLE_VALUES;
    }
    populateFilterSelect(state.filterSource, contracts, "Tutte le fonti",
      state.filterSource.value, null);
    populateFilterSelect(state.filterDomain, Array.isArray(data.domains) ? data.domains : [],
      "Tutti i domini", state.filterDomain.value, null);
    populateFilterSelect(state.filterMatrix, Array.isArray(data.matrices) ? data.matrices : [],
      "Tutte le matrici", state.filterMatrix.value, null);
    populateFilterSelect(state.filterRole, roleValues, "Tutti i ruoli",
      state.filterRole.value, roleLabel);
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
      appendDef(dl, "Dataset ID (dataset_id)", item.dataset_id, "Non disponibile.", true);
      appendDef(dl, "Editore (publisher)", item.publisher, "Non disponibile.", false);
      appendDef(dl, "Snapshot ID (snapshot_id)", item.snapshot_id, "Non disponibile.", true);
      appendDef(dl, "Periodo di riferimento (reference_period)", item.reference_period, "Non disponibile.", false);
      appendDef(dl, "Ruolo (role)", item.role, "Non disponibile.", false);
      appendDef(dl, "Input sorgente (source_input)", item.source_input, "Non disponibile.", true);
      appendDef(dl, "Licenza (license)", item.license, "Non disponibile.", false);
      appendDef(dl, "Dominio (domain)", item.domain, "Non disponibile.", false);
      appendDef(dl, "Matrice (matrix)", item.matrix, "Non disponibile.", false);
      appendDef(dl, "Programma (programme)", item.programme, "Non disponibile.", false);
      appendDef(dl, "Namespace (namespace)", item.namespace, "Non disponibile.", true);
      appendDef(dl, "Membro sorgente (source_member)", item.source_member, "Non disponibile.", true);
      Object.keys(item).sort().forEach(function (key) {
        if (PROVENANCE_FIELDS.indexOf(key) !== -1) {
          return;
        }
        if (!isPrimitiveDisplayable(item[key])) {
          return;
        }
        appendDef(dl, key, item[key], "Non disponibile.", false);
      });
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

  function renderMethodologyBlock(parent, methodology) {
    parent.appendChild(el("h3", null, "Revisione metodologica"));
    if (!isPlainObject(methodology)) {
      parent.appendChild(el("p", "null-value", "Stato della revisione metodologica non disponibile."));
      return;
    }
    var methodologyRaw = typeof methodology.status === "string" ? methodology.status : "";
    var statusLine = el("p", "methodology-status");
    statusLine.appendChild(document.createTextNode("Stato della revisione: "));
    statusLine.appendChild(el("span", "badge", reviewStatusLabel(methodologyRaw)));
    if (methodologyRaw !== "") {
      statusLine.appendChild(document.createTextNode(" "));
      statusLine.appendChild(el("code", "state-raw", methodologyRaw));
    }
    parent.appendChild(statusLine);

    var reviews = Array.isArray(methodology.reviews) ? methodology.reviews.filter(isPlainObject) : [];
    if (reviews.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessuna revisione metodologica elencata."));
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
        parent.appendChild(card);
      });
    }
    parent.appendChild(el("p", "notice",
      "Le decisioni scientifiche e metodologiche non sono approvate da questa interfaccia; lo stato di pubblicazione resta ritenuto (withheld)."));
  }

  function appendTableCell(row, value, fallback, asCode) {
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

  function renderSourceContractsTable(parent, contracts) {
    parent.appendChild(el("h3", null, "Contratti fonte (source_contracts)"));
    if (!Array.isArray(contracts) || contracts.length === 0) {
      parent.appendChild(el("p", "no-data", "Nessun contratto fonte disponibile nel riepilogo."));
      return;
    }
    var wrap = el("div", "table-wrap");
    wrap.setAttribute("role", "region");
    wrap.setAttribute("aria-label", "Tabella dei contratti fonte, scorrevole orizzontalmente");
    wrap.setAttribute("tabindex", "0");
    var table = el("table", "source-contracts-table");
    table.appendChild(el("caption", null, "Contratti fonte indicizzati e metadati dichiarati (source_contracts)."));
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    var columns = [
      "Contratto fonte",
      "Dataset ID",
      "Editore",
      "Dominio",
      "Matrice",
      "Rilascio",
      "Programma",
      "Namespace",
      "Licenza",
      "Snapshot",
      "Input fonte",
      "Membro fonte"
    ];
    columns.forEach(function (label) {
      var th = el("th", null, label);
      th.setAttribute("scope", "col");
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);
    var tbody = document.createElement("tbody");
    contracts.forEach(function (contract) {
      if (!isPlainObject(contract)) {
        return;
      }
      var row = document.createElement("tr");
      appendTableCell(row, contract.source_contract, "Non disponibile", true);
      appendTableCell(row, contract.dataset_id, "Non disponibile", true);
      appendTableCell(row, contract.publisher, "Non disponibile", false);
      appendTableCell(row, contract.domain, "Non disponibile", false);
      appendTableCell(row, contract.matrix, "Non disponibile", false);
      appendTableCell(row, contract.release, "Non disponibile", false);
      appendTableCell(row, contract.programme, "Non disponibile", false);
      appendTableCell(row, contract.namespace, "Non disponibile", true);
      appendTableCell(row, contract.license, "Non disponibile", false);
      appendTableCell(row, contract.snapshot_id, "Non disponibile", true);
      appendTableCell(row, contract.source_input, "Non disponibile", true);
      appendTableCell(row, contract.source_member, "Non disponibile", true);
      tbody.appendChild(row);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    parent.appendChild(wrap);
  }

  function appendFacetBlock(parent, title, values, labelFn) {
    parent.appendChild(el("h4", null, title));
    if (!Array.isArray(values)) {
      parent.appendChild(el("p", "null-value", "Valori di faceta non disponibili."));
      return;
    }
    var cleaned = [];
    values.forEach(function (value) {
      if (isPresentString(value) && cleaned.indexOf(value) === -1) {
        cleaned.push(value);
      }
    });
    if (cleaned.length === 0) {
      parent.appendChild(el("p", "null-value", "Nessun valore di faceta disponibile."));
      return;
    }
    parent.appendChild(el("p", "hint", "Valori di faceta disponibili: " + cleaned.length + "."));
    var list = el("ul", "facet-list");
    cleaned.forEach(function (value) {
      var li = document.createElement("li");
      if (labelFn) {
        appendTranslatedCode(li, labelFn(value), value);
      } else {
        li.appendChild(el("code", null, value));
      }
      list.appendChild(li);
    });
    parent.appendChild(list);
  }

  function renderCasSummary(parent, counts) {
    parent.appendChild(el("h3", null, "Riepilogo sintassi CAS (cas_syntax_counts)"));
    var list = el("dl", "detail-list");
    if (!isPlainObject(counts)) {
      appendDef(list, "Conteggi sintassi CAS", null, "Conteggi sintassi CAS non disponibili.", false);
    } else {
      var rendered = [];
      CAS_STATUS_ORDER.forEach(function (key) {
        if (!Object.prototype.hasOwnProperty.call(counts, key)) {
          return;
        }
        var info = casSyntaxInfo(key);
        appendCountRow(list, info.label, key, counts[key], true);
        rendered.push(key);
      });
      Object.keys(counts).sort().forEach(function (key) {
        if (rendered.indexOf(key) !== -1) {
          return;
        }
        var info = casSyntaxInfo(key);
        appendCountRow(list, info.label, key, counts[key], true);
      });
      if (Object.keys(counts).length === 0) {
        appendDef(list, "Conteggi sintassi CAS", null, "Nessun conteggio di sintassi CAS presente.", false);
      }
    }
    parent.appendChild(list);
  }

  function renderMappingSummary(parent, mapping) {
    parent.appendChild(el("h3", null, "Riepilogo mappatura (mapping_summary)"));
    var list = el("dl", "detail-list");
    if (!isPlainObject(mapping)) {
      appendDef(list, "Mappatura", null, "Riepilogo mappatura non disponibile.", false);
    } else {
      appendStatusDef(list, "Stato mappatura (mapping_status)",
        mappingStatusInfo(mapping.mapping_status).label, mapping.mapping_status);
      appendDef(list, "Relazioni semantiche approvate (approved_relationships)",
        mapping.approved_relationships, "Non disponibile.", false);
      appendDef(list, "Identità chimiche candidate (candidate_identities)",
        mapping.candidate_identities, "Non disponibile.", false);
      appendStatusDef(list, "Comparabilità delle misurazioni (measurement_comparability)",
        comparabilityInfo(mapping.measurement_comparability).label, mapping.measurement_comparability);
    }
    parent.appendChild(list);
    parent.appendChild(el("p", "notice",
      "Nessuna identità chimica candidata e nessuna relazione semantica approvata sono assegnate da questa interfaccia; la comparabilità delle misurazioni non è valutata."));
  }

  function renderSummary(envelope, state) {
    var data = envelope.data;
    clearElement(state.overviewContent);
    state.overviewContent.hidden = false;

    state.overviewContent.appendChild(el("h3", null, "Conteggi dell'indice"));
    var totalList = el("dl", "detail-list");
    appendDef(totalList, "Termini indicizzati dalla fonte (total_terms)", data.total_terms, "Non disponibile.", false);
    state.overviewContent.appendChild(totalList);

    renderSourceContractsTable(state.overviewContent, data.source_contracts);

    state.overviewContent.appendChild(el("h3", null, "Facete di ricerca (domains, matrices, roles)"));
    appendFacetBlock(state.overviewContent, "Domini (domains)", data.domains, null);
    appendFacetBlock(state.overviewContent, "Matrici (matrices)", data.matrices, null);
    appendFacetBlock(state.overviewContent, "Ruoli (roles)", data.roles, roleLabel);

    renderCasSummary(state.overviewContent, data.cas_syntax_counts);
    renderMappingSummary(state.overviewContent, data.mapping_summary);
    if (Object.prototype.hasOwnProperty.call(data, "documented_vocabularies")) {
      state.overviewContent.appendChild(el("h3", null, "Vocabolari documentati nella fonte (documented_vocabularies)"));
      var vocabulariesList = el("dl", "detail-list");
      appendStructuredDef(vocabulariesList, "Metadati dei vocabolari documentati",
        data.documented_vocabularies, "Nessun metadato disponibile.");
      state.overviewContent.appendChild(vocabulariesList);
    }
    renderMethodologyBlock(state.overviewContent, data.methodology);

    state.overviewContent.appendChild(el("h3", null, "Voci saltate o non indicizzate (skipped)"));
    var skippedList = el("dl", "detail-list");
    appendStructuredDef(skippedList, "Riepilogo skipped", data.skipped, "Nessuna informazione disponibile.");
    state.overviewContent.appendChild(skippedList);

    state.overviewContent.appendChild(el("h4", null, "Provenienza"));
    renderProvenanceList(state.overviewContent, envelope.provenance);
    state.overviewContent.appendChild(el("h4", null, "Limiti dichiarati"));
    renderLimitationsList(state.overviewContent, envelope.limitations);
  }

  function loadSummary(requestSerial, state) {
    var url = buildReleaseUrl(state.release, "/terms/summary");
    return fetchJsonEnvelope(url, validateSummaryData).then(function (envelope) {
      if (requestSerial !== state.overviewRequestSerial) {
        return;
      }
      clearError(state.overviewError);
      try {
        state.summaryData = envelope.data;
        renderSummary(envelope, state);
        populateFilters(envelope.data, state);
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
      showError(state.overviewError, withRetryHint(errorText(error, "Impossibile caricare la panoramica dell'indice dei termini.")));
    });
  }

  function termsQueryUrl(query, filters, cursor, state) {
    var parts = ["q=" + encodeURIComponent(query)];
    ["source", "domain", "matrix", "role"].forEach(function (name) {
      var value = filters && isPresentString(filters[name]) ? filters[name] : "";
      if (value !== "") {
        parts.push(name + "=" + encodeURIComponent(value));
      }
    });
    parts.push("limit=" + SEARCH_LIMIT);
    if (isPresentString(cursor)) {
      parts.push("cursor=" + encodeURIComponent(cursor));
    }
    return buildReleaseUrl(state.release, "/terms?" + parts.join("&"));
  }

  function buildSameTextBlock(item) {
    var block = el("div", "same-text-block");
    var same = Array.isArray(item.same_text) ? item.same_text.filter(isPlainObject) : [];
    if (same.length === 0) {
      block.appendChild(el("p", "hint", "Nessun altro testo uguale indicizzato"));
      return block;
    }
    var phrase = el("p", "notice");
    phrase.appendChild(document.createTextNode("Stesso testo presente anche in: "));
    same.forEach(function (other, index) {
      if (index > 0) {
        phrase.appendChild(document.createTextNode("; "));
      }
      phrase.appendChild(document.createTextNode(
        displayScalar(other.source_contract, "fonte non disponibile") + " · "));
      phrase.appendChild(el("code", "raw-lexeme",
        displayScalar(other.source_field, "campo non disponibile")));
      phrase.appendChild(document.createTextNode(" · "));
      phrase.appendChild(el("span", "badge", roleLabel(other.role)));
      phrase.appendChild(document.createTextNode(" "));
      phrase.appendChild(el("code", "state-raw", displayScalar(other.role, "non disponibile")));
      phrase.appendChild(document.createTextNode(" · "));
      phrase.appendChild(el("code", "raw-lexeme", displayScalar(other.raw_token, "termine non disponibile")));
    });
    phrase.appendChild(document.createTextNode(
      " (solo affinità testuale, nessuna equivalenza di identità o comparabilità)"));
    block.appendChild(phrase);
    return block;
  }

  function buildVocabularyBlock(item) {
    var block = el("section", "term-vocabulary");
    block.appendChild(el("h4", null, "Vocabolario documentato della fonte"));
    var fields = [
      "documented_vocabulary_notation",
      "documented_vocabulary_label",
      "documented_vocabulary_uri",
      "documented_vocabulary_status",
      "documented_vocabulary_note"
    ];
    var hasAnyField = false;
    fields.forEach(function (field) {
      if (Object.prototype.hasOwnProperty.call(item, field)) {
        hasAnyField = true;
      }
    });
    var statusRaw = typeof item.documented_vocabulary_status === "string"
      ? item.documented_vocabulary_status
      : "";
    var labelPresent = isPresentString(item.documented_vocabulary_label);
    var hasAnyValue = isPresentString(statusRaw) || labelPresent ||
      isPresentString(item.documented_vocabulary_notation) ||
      isPresentString(item.documented_vocabulary_uri) ||
      isPresentString(item.documented_vocabulary_note);
    if (!hasAnyField || !hasAnyValue) {
      block.appendChild(el("p", "hint", "Informazione di vocabolario non presente nella risposta."));
      return block;
    }

    var list = el("dl", "detail-list");

    if (statusRaw !== "") {
      appendStatusDef(list, "Stato vocabolario documentato (documented_vocabulary_status)",
        documentedVocabularyStatusInfo(statusRaw).label, statusRaw);
    }

    if (labelPresent) {
      appendRawLabelDef(list, "Notazione del vocabolario (documented_vocabulary_notation)",
        item.documented_vocabulary_notation, "non fornita nella fonte");
      appendRawLabelDef(list, "Etichetta di vocabolario (documented_vocabulary_label)",
        item.documented_vocabulary_label, "non fornita nella fonte");
      appendRawLabelDef(list, "URI del vocabolario (documented_vocabulary_uri)",
        item.documented_vocabulary_uri, "non fornito nella fonte");
      if (Object.prototype.hasOwnProperty.call(item, "documented_vocabulary_note")) {
        appendNoteDef(list, "Nota vocabolario della fonte (documented_vocabulary_note)",
          item.documented_vocabulary_note, "Nessuna nota aggiuntiva.");
      }
      block.appendChild(list);
      block.appendChild(el("p", "hint",
        "Etichetta di vocabolario della fonte: non è un'identità approvata; la mappatura di rilascio/edizione non è verificata e la comparabilità delle misurazioni non è valutata."));
      if (isPresentString(item.documented_vocabulary_uri)) {
        block.appendChild(el("p", "hint",
          "L'URI del vocabolario è mostrato solo come testo: nessuna richiesta esterna o apertura automatica di collegamenti viene effettuata."));
      }
      return block;
    }

    if (statusRaw === "documented_vocabulary_label_unavailable" ||
        statusRaw === "no_authoritative_dictionary_acquired") {
      if (isPresentString(item.documented_vocabulary_notation)) {
        appendRawLabelDef(list, "Notazione del vocabolario (documented_vocabulary_notation)",
          item.documented_vocabulary_notation, "non fornita nella fonte");
      }
      if (isPresentString(item.documented_vocabulary_uri)) {
        appendRawLabelDef(list, "URI del vocabolario (documented_vocabulary_uri)",
          item.documented_vocabulary_uri, "non fornito nella fonte");
      }
      if (Object.prototype.hasOwnProperty.call(item, "documented_vocabulary_note")) {
        appendNoteDef(list, "Nota vocabolario della fonte (documented_vocabulary_note)",
          item.documented_vocabulary_note, "Nessuna nota aggiuntiva.");
      }
      block.appendChild(list);
      return block;
    }

    if (isPresentString(item.documented_vocabulary_notation)) {
      appendRawLabelDef(list, "Notazione del vocabolario (documented_vocabulary_notation)",
        item.documented_vocabulary_notation, "non fornita nella fonte");
    }
    if (isPresentString(item.documented_vocabulary_uri)) {
      appendRawLabelDef(list, "URI del vocabolario (documented_vocabulary_uri)",
        item.documented_vocabulary_uri, "non fornito nella fonte");
    }
    if (Object.prototype.hasOwnProperty.call(item, "documented_vocabulary_note")) {
      appendNoteDef(list, "Nota vocabolario della fonte (documented_vocabulary_note)",
        item.documented_vocabulary_note, "Nessuna nota aggiuntiva.");
    }
    block.appendChild(list);
    block.appendChild(el("p", "hint", "Etichetta di vocabolario non presente nella risposta."));
    return block;
  }

  function buildTermCard(item) {
    var card = el("article", "term-card");
    var headingId = uniqueId("term-token-title");
    card.setAttribute("aria-labelledby", headingId);

    var header = el("div", "term-card-header");
    var tokenWrap = el("div");
    tokenWrap.appendChild(el("p", "eyebrow", "Termine originale della fonte"));
    var heading = el("h3", "term-token-heading");
    heading.id = headingId;
    heading.appendChild(el("code", "raw-token", item.raw_token));
    tokenWrap.appendChild(heading);
    header.appendChild(tokenWrap);

    var badges = el("div", "term-badges");
    appendTranslatedCode(badges, roleLabel(item.role), item.role);
    header.appendChild(badges);
    card.appendChild(header);

    var list = el("dl", "detail-list");
    appendStatusDef(list, "Ruolo (role)", roleLabel(item.role), item.role);
    appendDef(list, "Contratto fonte (source_contract)", item.source_contract, "Non disponibile.", true);
    appendDef(list, "Dataset ID (dataset_id)", item.dataset_id, "Non disponibile.", true);
    appendDef(list, "Editore (publisher)", item.publisher, "Non disponibile.", false);
    appendDef(list, "Snapshot (snapshot_id)", item.snapshot_id, "Non disponibile.", true);
    appendDef(list, "Input fonte (source_input)", item.source_input, "Non disponibile.", true);
    appendDef(list, "Membro fonte (source_member)", item.source_member, "Non disponibile.", true);
    appendRawLabelDef(list, "Campo fonte (source_field)", item.source_field, "Non disponibile.");
    appendDef(list, "Indice campo (source_field_index)", item.source_field_index,
      "Non disponibile (non fornito).", false);

    appendRawLabelDef(list, "Unità riportata dalla fonte (raw_unit_label)",
      item.raw_unit_label, "non fornita nella fonte");
    appendRawLabelDef(list, "Matrice riportata dalla fonte (raw_matrix_label)",
      item.raw_matrix_label, "non fornita");
    appendRawLabelDef(list, "Qualificatore analitico della fonte (raw_qualifier_label)",
      item.raw_qualifier_label, "nessuno");
    appendRawLabelDef(list, "Contesto riportato dalla fonte (raw_context_label)",
      item.raw_context_label, "non fornito nella fonte");
    appendRawLabelDef(list, "Parametro associato nella fonte (raw_related_label)",
      item.raw_related_label, "nessun parametro associato riportato nella fonte");

    appendDef(list, "Dominio (domain)", item.domain, "Non disponibile.", false);
    appendDef(list, "Matrice (matrix)", item.matrix, "Non disponibile.", false);
    appendDef(list, "Rilascio (release)", item.release, "Non disponibile.", false);
    appendDef(list, "Programma (programme)", item.programme, "Non disponibile.", false);
    appendDef(list, "Namespace (namespace)", item.namespace, "Non disponibile.", true);
    appendDef(list, "Licenza (license)", item.license, "Non disponibile.", false);

    var casInfo = casSyntaxInfo(item.cas_syntax_status);
    appendStatusDef(list, "Sintassi CAS (cas_syntax_status)", casInfo.label, item.cas_syntax_status);
    appendDef(list, "Nota sintassi CAS (cas_syntax_note)", item.cas_syntax_note,
      "Nessuna nota aggiuntiva.", false);

    appendStatusDef(list, "Mappatura (mapping_status)",
      mappingStatusInfo(item.mapping_status).label, item.mapping_status);

    var candidateDd = document.createElement("dd");
    candidateDd.appendChild(el("span", "badge", "Nessuna"));
    if (item.candidate_identity === null || item.candidate_identity === undefined) {
      candidateDd.appendChild(document.createTextNode(" "));
      candidateDd.appendChild(el("code", "state-raw", "candidate_identity: null"));
    } else {
      candidateDd.appendChild(document.createTextNode(" Valore presente ma non approvato: "));
      candidateDd.appendChild(el("code", null, displayScalar(item.candidate_identity, "Non disponibile")));
    }
    appendDefNode(list, "Identità chimica candidata (candidate_identity)", candidateDd);

    var approvedDd = document.createElement("dd");
    approvedDd.appendChild(el("span", "badge",
      item.approved_relationship === true ? "Sì" : "No"));
    approvedDd.appendChild(document.createTextNode(" "));
    approvedDd.appendChild(el("code", "state-raw",
      "approved_relationship: " + String(item.approved_relationship === true)));
    appendDefNode(list, "Relazione semantica approvata (approved_relationship)", approvedDd);

    appendStatusDef(list, "Comparabilità delle misurazioni (measurement_comparability)",
      comparabilityInfo(item.measurement_comparability).label, item.measurement_comparability);
    card.appendChild(list);

    card.appendChild(buildVocabularyBlock(item));
    card.appendChild(buildSameTextBlock(item));

    var details = document.createElement("details");
    details.appendChild(el("summary", null, "Identificativi interni del termine"));
    var metaList = el("dl", "detail-list");
    appendDef(metaList, "ID termine (term_id)", item.term_id, "Non disponibile.", true);
    appendRawLabelDef(metaList, "Chiave esatta (exact_key)", item.exact_key, "Non disponibile.");
    appendRawLabelDef(metaList, "Chiave di ricerca (search_key)", item.search_key, "Non disponibile.");
    details.appendChild(metaList);
    card.appendChild(details);

    return card;
  }

  function buildFilterSummary(filters) {
    var parts = [];
    if (isPresentString(filters.source)) {
      parts.push("fonte «" + filters.source + "»");
    }
    if (isPresentString(filters.domain)) {
      parts.push("dominio «" + filters.domain + "»");
    }
    if (isPresentString(filters.matrix)) {
      parts.push("matrice «" + filters.matrix + "»");
    }
    if (isPresentString(filters.role)) {
      parts.push("ruolo «" + roleLabel(filters.role) + " [" + filters.role + "]»");
    }
    return parts;
  }

  function updateSearchResultsChrome(query, filters, total, shown, state) {
    var totalText = typeof total === "number" && isFinite(total) ? String(total) : "non disponibile";
    var queryLabel = query !== "" ? " per «" + query + "»" : "";
    var filterParts = buildFilterSummary(filters || {});
    var filterText = filterParts.length > 0 ? " (filtri: " + filterParts.join("; ") + ")" : "";
    if (shown > 0) {
      state.searchResultsWrap.hidden = false;
      state.searchEmpty.hidden = true;
      state.searchStatus.textContent = "Mostrati " + shown + " di " + totalText + " termini" +
        queryLabel + filterText + ".";
    } else {
      state.searchResultsWrap.hidden = true;
      state.searchEmpty.hidden = false;
      if (query !== "" || filterParts.length > 0) {
        state.searchEmpty.textContent = "Nessun termine corrisponde alla ricerca e ai filtri selezionati. Modifica il testo o azzera i filtri, quindi riprova.";
      } else {
        state.searchEmpty.textContent = "Nessun termine indicizzato disponibile nel rilascio interno.";
      }
      state.searchStatus.textContent = "Nessun risultato" + queryLabel + filterText + ".";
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
        source: isPresentString(filters.source) ? filters.source : "",
        domain: isPresentString(filters.domain) ? filters.domain : "",
        matrix: isPresentString(filters.matrix) ? filters.matrix : "",
        role: isPresentString(filters.role) ? filters.role : ""
      };
      state.searchCursor = null;
      state.searchItems = [];
      state.searchTotal = null;
      clearError(state.searchError);
      state.searchEmpty.hidden = true;
      state.searchResultsWrap.hidden = true;
      state.searchMore.hidden = true;
      state.searchMore.disabled = true;
      state.searchMore.textContent = "Carica altri risultati";
      clearElement(state.resultsList);
      state.searchStatus.textContent = "Ricerca in corso…";
    }
    var serial = state.searchRequestSerial;
    var requestQuery = append ? state.searchQuery : query;
    var requestFilters = append ? state.searchFilters : {
      source: isPresentString(filters.source) ? filters.source : "",
      domain: isPresentString(filters.domain) ? filters.domain : "",
      matrix: isPresentString(filters.matrix) ? filters.matrix : "",
      role: isPresentString(filters.role) ? filters.role : ""
    };
    var cursor = append ? state.searchCursor : null;
    setSearchBusy(true, state);

    fetchJsonEnvelope(termsQueryUrl(requestQuery, requestFilters, cursor, state), validateTermListData)
      .then(function (envelope) {
        if (serial !== state.searchRequestSerial) {
          return;
        }
        try {
          var items = envelope.data.items;
          if (!append) {
            clearElement(state.resultsList);
            state.searchItems = [];
          }
          var fragment = document.createDocumentFragment();
          items.forEach(function (item) {
            state.searchItems.push(item);
            fragment.appendChild(buildTermCard(item));
          });
          state.resultsList.appendChild(fragment);
          state.searchTotal = envelope.data.total;
          state.searchCursor = isPresentString(envelope.next_cursor) ? envelope.next_cursor : null;
          clearError(state.searchError);
          if (!state.provenanceRendered) {
            renderProvenancePanel(envelope, state);
          }
          updateSearchResultsChrome(requestQuery, requestFilters, envelope.data.total,
            state.searchItems.length, state);
        } catch (renderError) {
          state.searchStatus.textContent = "Ricerca non interpretabile.";
          showError(state.searchError, "Risposta del servizio API interno non interpretabile durante la ricerca dei termini.");
        }
        setSearchBusy(false, state);
      }, function (error) {
        if (serial !== state.searchRequestSerial) {
          return;
        }
        setSearchBusy(false, state);
        var message = error && error.apiStatus === 404
          ? "Ricerca non disponibile nel rilascio interno (HTTP 404). Verifica la configurazione del rilascio e riprova."
          : errorText(error, "Impossibile eseguire la ricerca dei termini.");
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

  function readFormValues(state) {
    return {
      query: state.searchInput.value.trim(),
      filters: {
        source: state.filterSource.value,
        domain: state.filterDomain.value,
        matrix: state.filterMatrix.value,
        role: state.filterRole.value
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
    var filterSource = document.getElementById("filter-source");
    var filterDomain = document.getElementById("filter-domain");
    var filterMatrix = document.getElementById("filter-matrix");
    var filterRole = document.getElementById("filter-role");
    var searchSubmit = document.getElementById("search-submit");
    var searchReset = document.getElementById("search-reset");
    var searchStatus = document.getElementById("search-status");
    var searchError = document.getElementById("search-error");
    var searchResultsWrap = document.getElementById("search-results-wrap");
    var resultsList = document.getElementById("results-list");
    var searchEmpty = document.getElementById("search-empty");
    var searchMore = document.getElementById("search-more");
    var provenanceContent = document.getElementById("provenance-content");
    var footerRelease = document.getElementById("footer-release");

    if (!servicePanel || !serviceMessage || !serviceRetry ||
        !overviewReload || !overviewStatus || !overviewError || !overviewContent ||
        !searchSection || !searchForm || !searchInput || !filterSource ||
        !filterDomain || !filterMatrix || !filterRole || !searchSubmit || !searchReset ||
        !searchStatus || !searchError || !searchResultsWrap || !resultsList ||
        !searchEmpty || !searchMore || !provenanceContent || !footerRelease) {
      return;
    }

    var state = {
      ready: false,
      release: null,
      overviewRequestSerial: 0,
      summaryData: null,
      provenanceRendered: false,
      searchQuery: "",
      searchFilters: { source: "", domain: "", matrix: "", role: "" },
      filters: { source: "", domain: "", matrix: "", role: "" },
      searchCursor: null,
      searchItems: [],
      searchTotal: null,
      searchRequestSerial: 0,
      servicePanel: servicePanel,
      serviceMessage: serviceMessage,
      overviewReload: overviewReload,
      overviewStatus: overviewStatus,
      overviewError: overviewError,
      overviewContent: overviewContent,
      searchSection: searchSection,
      searchForm: searchForm,
      searchInput: searchInput,
      filterSource: filterSource,
      filterDomain: filterDomain,
      filterMatrix: filterMatrix,
      filterRole: filterRole,
      searchSubmit: searchSubmit,
      searchReset: searchReset,
      searchStatus: searchStatus,
      searchError: searchError,
      searchResultsWrap: searchResultsWrap,
      resultsList: resultsList,
      searchEmpty: searchEmpty,
      searchMore: searchMore,
      provenanceContent: provenanceContent,
      footerRelease: footerRelease
    };

    function setControlsDisabled(disabled) {
      searchInput.disabled = disabled;
      filterSource.disabled = disabled;
      filterDomain.disabled = disabled;
      filterMatrix.disabled = disabled;
      filterRole.disabled = disabled;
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
      overviewStatus.textContent = "Caricamento della panoramica termini…";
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
      state.filters = values.filters;
      updateUrlSearch(values.query, values.filters);
      runSearch(values.query, values.filters, false, state);
    });

    searchReset.addEventListener("click", function () {
      if (!state.ready) {
        return;
      }
      searchInput.value = "";
      filterSource.value = "";
      filterDomain.value = "";
      filterMatrix.value = "";
      filterRole.value = "";
      var emptyFilters = { source: "", domain: "", matrix: "", role: "" };
      state.filters = emptyFilters;
      updateUrlSearch("", emptyFilters);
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

    var configError = validateConfig(window.EDH_TERMS_CONFIG);
    if (configError) {
      showServiceError(configError);
      return;
    }
    if (typeof window.fetch !== "function") {
      showServiceError("Il browser non supporta fetch, necessario per interrogare il servizio API interno.");
      return;
    }

    state.release = window.EDH_TERMS_CONFIG.product_release;
    state.ready = true;
    setControlsDisabled(false);
    footerRelease.textContent = "Rilascio API: " + state.release + ".";
    overviewStatus.textContent = "Caricamento della panoramica termini…";
    searchStatus.textContent = "Caricamento dei termini dal servizio API interno…";

    state.overviewRequestSerial += 1;
    var initialOverviewSerial = state.overviewRequestSerial;
    loadSummary(initialOverviewSerial, state).then(function () {
      if (state.ready && initialOverviewSerial === state.overviewRequestSerial) {
        overviewReload.disabled = false;
      }
    });

    var initial = readInitialParams();
    state.filters = initial.filters;
    searchInput.value = initial.query;
    ensureSelectValue(filterSource, initial.filters.source);
    ensureSelectValue(filterDomain, initial.filters.domain);
    ensureSelectValue(filterMatrix, initial.filters.matrix);
    ensureSelectValue(filterRole, initial.filters.role);
    runSearch(initial.query, initial.filters, false, state);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
