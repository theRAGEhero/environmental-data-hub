"use strict";

/*
 * Synthetic public-view prototype for the coverage/provenance atlas.
 *
 * This file intentionally contains ONLY an inline, clearly synthetic fixture.
 * It does not load the internal atlas JSON, shared data files, snapshots,
 * publisher APIs or any other runtime resource. All fixture strings are
 * rendered with textContent; only validated http(s) source URLs become links.
 */
(function () {
  var SYNTHETIC_ENVELOPE = {
    schema_version: 1,
    product_release: "synthetic-ui-0001",
    data: [
      {
        id: "sintetico-acqua-001",
        title: "Esempio sintetico — Rete idrica (nessuna misura reale)",
        publisher: "Editore sintetico Alfa",
        family_id: "famiglia-sintetica-acqua",
        domain: "acqua",
        product_kind: "serie temporale di esempio",
        availability: "available",
        declared_geography: "Comune di Esempio Nord (ambito dichiarato)",
        declared_period: "2020-01/2022-12 (dichiarato)",
        observed_period: "2020-03/2022-11 (estremi osservati di esempio)",
        profiling_status: "profiled",
        publication_state: "approved_metadata",
        source_url: "https://example.org/sintetico/acqua-001"
      },
      {
        id: "sintetico-aria-002",
        title: "Esempio sintetico — Aria, foglio parziale",
        publisher: "Editore sintetico Beta",
        family_id: "famiglia-sintetica-aria",
        domain: "aria",
        product_kind: "foglio di calcolo di esempio",
        availability: "partial",
        declared_geography: "Regione di Esempio Centro (ambito dichiarato)",
        declared_period: "2021 (dichiarato)",
        observed_period: null,
        profiling_status: "partial",
        publication_state: "approved_metadata",
        source_url: "https://example.org/sintetico/aria-002"
      },
      {
        id: "sintetico-suolo-003",
        title: "Esempio sintetico — Suolo, dettaglio ritenuto",
        publisher: "Editore sintetico Gamma",
        family_id: "famiglia-sintetica-suolo",
        domain: "suolo",
        product_kind: "poligoni di esempio",
        availability: "restricted",
        declared_geography: "Provincia di Esempio Sud (ambito dichiarato)",
        declared_period: "2018/2020 (dichiarato)",
        observed_period: "2019-01/2019-12 (estremi osservati di esempio)",
        profiling_status: "not_assessed",
        publication_state: "withheld",
        source_url: "https://example.org/sintetico/suolo-003"
      },
      {
        id: "sintetico-rifiuti-004",
        title: "Esempio sintetico — Rifiuti, scheda incompleta",
        publisher: null,
        family_id: null,
        domain: "rifiuti",
        product_kind: null,
        availability: null,
        declared_geography: null,
        declared_period: null,
        observed_period: null,
        profiling_status: null,
        publication_state: "review_pending",
        source_url: null
      },
      {
        id: "sintetico-aria-005",
        title: "Esempio sintetico — Aria, date discordanti",
        publisher: "Editore sintetico Delta",
        family_id: "famiglia-sintetica-aria",
        domain: "aria",
        product_kind: "serie temporale di esempio",
        availability: "archived",
        declared_geography: "Bacino di Esempio Ovest (ambito dichiarato)",
        declared_period: "2015 (dichiarato)",
        observed_period: "2016-01/2016-12 (estremi osservati discordanti)",
        profiling_status: "profiled",
        publication_state: "restricted",
        source_url: "javascript:alert('non-consentito')"
      },
      {
        id: "sintetico-acqua-006",
        title: "Esempio sintetico — Campionamento non valutato",
        publisher: "Editore sintetico Epsilon",
        family_id: "famiglia-sintetica-acqua",
        domain: null,
        product_kind: "tabella di esempio",
        availability: "unknown",
        declared_geography: "Ambito non dichiarato",
        declared_period: "Periodo non dichiarato",
        observed_period: null,
        profiling_status: "not_assessed",
        publication_state: null,
        source_url: "http://example.org/sintetico/acqua-006"
      }
    ],
    provenance: [
      "Fixture sintetica inline: nessun file di dataset, snapshot o catalogo reale è stato letto.",
      "I collegamenti di esempio usano domini riservati example.org e non vengono richiesti finché non si seleziona il collegamento."
    ],
    limitations: [
      "I dati non contengono misurazioni scientifiche né valori numerici di monitoraggio.",
      "I campi nulli indicano assenza di informazione e non vanno interpretati come zero.",
      "Lo stato di pubblicazione e diritti è un'etichetta sintetica e non una decisione di rilascio.",
      "Il prototipo non carica l'atlante interno né contenuti non revisionati."
    ]
  };

  var AVAILABILITY_LABELS = {
    available: "Disponibile",
    partial: "Parziale (solo alcuni contenuti)",
    archived: "Archiviato nell'archivio di esempio",
    unavailable: "Non disponibile",
    restricted: "Accesso limitato",
    withheld: "Dettagli ritenuti",
    not_assessed: "Non valutata",
    unknown: "Sconosciuta (unknown)"
  };

  var PROFILING_LABELS = {
    profiled: "Profilato",
    partial: "Profilazione parziale",
    not_assessed: "Non valutata",
    withheld: "Dettagli non divulgabili",
    unknown: "Sconosciuta (unknown)"
  };

  var PUBLICATION_LABELS = {
    approved_metadata: "Metadati approvati (solo esempio)",
    review_pending: "Revisione in sospeso",
    withheld: "Dettagli ritenuti",
    restricted: "Uso limitato",
    unknown: "Stato sconosciuto (unknown)"
  };

  var NULL_MESSAGES = {
    id: "ID non disponibile.",
    title: "Titolo non disponibile.",
    publisher: "Editore non specificato.",
    family_id: "Nessuna famiglia dichiarata.",
    domain: "Dominio non dichiarato.",
    product_kind: "Tipo di prodotto non dichiarato.",
    availability: "Disponibilità non valutata.",
    declared_geography: "Ambito territoriale dichiarato non disponibile.",
    declared_period: "Periodo dichiarato non disponibile.",
    observed_period: "Periodo osservato non disponibile: nessuna verifica sugli estremi.",
    profiling_status: "Profilazione non valutata.",
    publication_state: "Stato di pubblicazione e diritti non dichiarato."
  };

  function isPresent(value) {
    return value !== null && value !== undefined && String(value).trim() !== "";
  }

  function stateLabel(raw, labels) {
    if (!isPresent(raw)) {
      return "";
    }
    var key = String(raw);
    if (Object.prototype.hasOwnProperty.call(labels, key)) {
      return labels[key];
    }
    return key;
  }

  function normalize(value) {
    if (!isPresent(value)) {
      return "";
    }
    return String(value)
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function safeHttpUrl(value) {
    if (typeof value !== "string" || value.trim() === "") {
      return null;
    }
    try {
      var url = new URL(value.trim(), window.location.href);
      if (url.protocol !== "http:" && url.protocol !== "https:") {
        return null;
      }
      if (!url.hostname) {
        return null;
      }
      return url.href;
    } catch (error) {
      return null;
    }
  }

  function buildSearchText(record) {
    var parts = [
      record.id,
      record.title,
      record.publisher,
      record.family_id,
      record.domain,
      record.product_kind,
      record.availability,
      record.declared_geography,
      record.declared_period,
      record.observed_period,
      record.profiling_status,
      record.publication_state,
      record.source_url,
      stateLabel(record.availability, AVAILABILITY_LABELS),
      stateLabel(record.profiling_status, PROFILING_LABELS),
      stateLabel(record.publication_state, PUBLICATION_LABELS)
    ];
    return normalize(parts.filter(isPresent).join(" "));
  }

  function appendNullCell(tbodyRow, message) {
    var td = document.createElement("td");
    var span = document.createElement("span");
    span.className = "null-value";
    span.textContent = message;
    td.appendChild(span);
    tbodyRow.appendChild(td);
  }

  function appendTextCell(tbodyRow, value, nullMessage, asCode) {
    if (!isPresent(value)) {
      appendNullCell(tbodyRow, nullMessage);
      return;
    }
    var td = document.createElement("td");
    if (asCode) {
      var code = document.createElement("code");
      code.textContent = String(value);
      td.appendChild(code);
    } else {
      td.textContent = String(value);
    }
    tbodyRow.appendChild(td);
  }

  function appendStateCell(tbodyRow, value, labels, nullMessage) {
    if (!isPresent(value)) {
      appendNullCell(tbodyRow, nullMessage);
      return;
    }
    var td = document.createElement("td");
    var raw = String(value);
    var badge = document.createElement("span");
    badge.className = "state";
    badge.textContent = stateLabel(raw, labels);
    td.appendChild(badge);

    if (Object.prototype.hasOwnProperty.call(labels, raw)) {
      var code = document.createElement("code");
      code.className = "state-raw";
      code.textContent = raw;
      td.appendChild(document.createTextNode(" "));
      td.appendChild(code);
    }
    tbodyRow.appendChild(td);
  }

  function appendSourceCell(tbodyRow, value) {
    var td = document.createElement("td");
    var safeUrl = safeHttpUrl(value);

    if (!safeUrl) {
      var span = document.createElement("span");
      span.className = "null-value";
      if (!isPresent(value)) {
        span.textContent = "Nessun collegamento alla fonte disponibile.";
      } else {
        span.textContent = "Collegamento non disponibile: protocollo non consentito.";
      }
      td.appendChild(span);
      tbodyRow.appendChild(td);
      return;
    }

    var link = document.createElement("a");
    link.href = safeUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.referrerPolicy = "no-referrer";
    link.textContent = "Apri fonte (sito esterno)";
    td.appendChild(link);

    var host = document.createElement("span");
    host.className = "source-host";
    try {
      host.textContent = new URL(safeUrl).host;
    } catch (error) {
      host.textContent = "";
    }
    td.appendChild(host);
    tbodyRow.appendChild(td);
  }

  function appendRecordRow(fragment, record) {
    var tr = document.createElement("tr");
    appendTextCell(tr, record.id, NULL_MESSAGES.id, true);
    appendTextCell(tr, record.title, NULL_MESSAGES.title, false);
    appendTextCell(tr, record.publisher, NULL_MESSAGES.publisher, false);
    appendTextCell(tr, record.family_id, NULL_MESSAGES.family_id, false);
    appendTextCell(tr, record.domain, NULL_MESSAGES.domain, false);
    appendTextCell(tr, record.product_kind, NULL_MESSAGES.product_kind, false);
    appendStateCell(tr, record.availability, AVAILABILITY_LABELS, NULL_MESSAGES.availability);
    appendTextCell(tr, record.declared_geography, NULL_MESSAGES.declared_geography, false);
    appendTextCell(tr, record.declared_period, NULL_MESSAGES.declared_period, false);
    appendTextCell(tr, record.observed_period, NULL_MESSAGES.observed_period, false);
    appendStateCell(tr, record.profiling_status, PROFILING_LABELS, NULL_MESSAGES.profiling_status);
    appendStateCell(tr, record.publication_state, PUBLICATION_LABELS, NULL_MESSAGES.publication_state);
    appendSourceCell(tr, record.source_url);
    fragment.appendChild(tr);
  }

  function fillReleaseList(listElement, entries) {
    if (!listElement) {
      return;
    }
    listElement.replaceChildren();
    var items = Array.isArray(entries) ? entries : [];
    if (items.length === 0) {
      var empty = document.createElement("li");
      empty.textContent = "Nessuna voce disponibile.";
      listElement.appendChild(empty);
      return;
    }
    items.forEach(function (entry) {
      var li = document.createElement("li");
      if (typeof entry === "string") {
        li.textContent = entry;
      } else {
        li.textContent = JSON.stringify(entry);
      }
      listElement.appendChild(li);
    });
  }

  function init() {
    var qInput = document.getElementById("q");
    var domainSelect = document.getElementById("domain");
    var resetButton = document.getElementById("reset-filters");
    var summary = document.getElementById("summary");
    var tbody = document.getElementById("datasets-body");
    var noResults = document.getElementById("no-results");

    if (!qInput || !domainSelect || !resetButton || !summary || !tbody || !noResults) {
      return;
    }

    var records = Array.isArray(SYNTHETIC_ENVELOPE.data) ? SYNTHETIC_ENVELOPE.data : [];
    var searchIndex = records.map(buildSearchText);

    var releaseEl = document.getElementById("product-release");
    var schemaEl = document.getElementById("schema-version");
    if (releaseEl) {
      releaseEl.textContent = isPresent(SYNTHETIC_ENVELOPE.product_release)
        ? String(SYNTHETIC_ENVELOPE.product_release)
        : "Non disponibile";
    }
    if (schemaEl) {
      schemaEl.textContent = isPresent(SYNTHETIC_ENVELOPE.schema_version)
        ? String(SYNTHETIC_ENVELOPE.schema_version)
        : "Non disponibile";
    }
    fillReleaseList(document.getElementById("provenance-list"), SYNTHETIC_ENVELOPE.provenance);
    fillReleaseList(document.getElementById("limitations-list"), SYNTHETIC_ENVELOPE.limitations);

    var domains = [];
    var hasMissingDomain = false;
    records.forEach(function (record) {
      if (isPresent(record.domain)) {
        var rawDomain = String(record.domain);
        if (domains.indexOf(rawDomain) === -1) {
          domains.push(rawDomain);
        }
      } else {
        hasMissingDomain = true;
      }
    });
    domains.sort(function (left, right) {
      return left.localeCompare(right, "it");
    });

    domains.forEach(function (domain) {
      var option = document.createElement("option");
      option.value = domain;
      option.textContent = domain;
      domainSelect.appendChild(option);
    });
    if (hasMissingDomain) {
      var missingOption = document.createElement("option");
      missingOption.value = "__none__";
      missingOption.textContent = "Dominio non dichiarato";
      domainSelect.appendChild(missingOption);
    }

    function render() {
      var tokens = normalize(qInput.value).split(/\s+/).filter(Boolean);
      var selectedDomain = domainSelect.value;
      var filtered = [];

      records.forEach(function (record, index) {
        if (selectedDomain === "__none__") {
          if (isPresent(record.domain)) {
            return;
          }
        } else if (selectedDomain !== "__all__") {
          if (String(record.domain) !== selectedDomain) {
            return;
          }
        }

        if (tokens.length > 0) {
          var haystack = searchIndex[index];
          var matchesAll = tokens.every(function (token) {
            return haystack.indexOf(token) !== -1;
          });
          if (!matchesAll) {
            return;
          }
        }
        filtered.push(record);
      });

      var fragment = document.createDocumentFragment();
      filtered.forEach(function (record) {
        appendRecordRow(fragment, record);
      });
      tbody.replaceChildren(fragment);

      var summaryText = "Risultati: " + filtered.length + " di " + records.length + " dataset sintetici.";
      var activeFilters = [];
      var rawQuery = qInput.value.trim();
      if (rawQuery !== "") {
        activeFilters.push("testo «" + rawQuery + "»");
      }
      if (selectedDomain !== "__all__") {
        var selectedOption = domainSelect.options[domainSelect.selectedIndex];
        var domainText = selectedOption ? selectedOption.textContent : selectedDomain;
        activeFilters.push("dominio " + domainText);
      }
      if (activeFilters.length > 0) {
        summaryText += " Filtri attivi: " + activeFilters.join("; ") + ".";
      } else {
        summaryText += " Nessun filtro attivo.";
      }
      summary.textContent = summaryText;
      noResults.hidden = filtered.length !== 0;
    }

    qInput.addEventListener("input", render);
    domainSelect.addEventListener("change", render);
    resetButton.addEventListener("click", function () {
      qInput.value = "";
      domainSelect.value = "__all__";
      render();
      qInput.focus();
    });

    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
