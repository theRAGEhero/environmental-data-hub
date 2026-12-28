"use strict";

/*
 * Synthetic public-view prototype plus a local, manual loader for an
 * allowlisted internal metadata preview JSON.
 *
 * By default this file contains ONLY an inline, clearly synthetic fixture.
 * No runtime fetch, shared data file, snapshot, publisher API or network
 * resource is loaded. A user-selected local file can replace the synthetic
 * rows only after exact envelope/row allowlist validation. All strings are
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

  var MAX_PREVIEW_BYTES = 5 * 1024 * 1024;

  var PREVIEW_ENVELOPE_KEYS = ["schema_version", "visibility", "source_cut", "data"];
  var PREVIEW_ROW_KEYS = [
    "id",
    "title",
    "publisher",
    "source_documented_attribution",
    "family_id",
    "domain",
    "product_kind",
    "grain",
    "availability",
    "declared_geography",
    "declared_period",
    "observed_period",
    "observed_extrema",
    "profiling_status",
    "publication_state",
    "source_url",
    "licence_claim",
    "rights_evidence",
    "source_completeness",
    "review_ids",
    "snapshots",
    "inventory_scope",
    "limitations"
  ];
  var PREVIEW_EXTREMA_KEYS = ["field", "role", "precision", "min", "max"];
  var PREVIEW_SNAPSHOT_KEYS = ["snapshot_id", "retrieved_at", "version"];
  var PREVIEW_SCOPE_KEYS = [
    "snapshot_count",
    "member_count",
    "worksheet_count",
    "selected_worksheet_count"
  ];
  var PREVIEW_NULLABLE_STRING_FIELDS = [
    "title",
    "publisher",
    "source_documented_attribution",
    "family_id",
    "domain",
    "product_kind",
    "grain",
    "availability",
    "declared_geography",
    "declared_period",
    "observed_period",
    "profiling_status",
    "licence_claim",
    "rights_evidence",
    "source_completeness"
  ];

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

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function hasExactKeys(object, keys) {
    var actual = Object.keys(object);
    if (actual.length !== keys.length) {
      return false;
    }
    for (var index = 0; index < keys.length; index += 1) {
      if (!Object.prototype.hasOwnProperty.call(object, keys[index])) {
        return false;
      }
    }
    return true;
  }

  function isNullableString(value) {
    return value === null || typeof value === "string";
  }

  function isStringArray(value) {
    return Array.isArray(value) && value.every(function (item) {
      return typeof item === "string";
    });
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

  function safeAbsoluteHttpUrl(value) {
    if (typeof value !== "string" || value.trim() === "") {
      return null;
    }
    try {
      var url = new URL(value.trim());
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

  function validatePreviewExtrema(extrema) {
    if (!Array.isArray(extrema)) {
      return "observed_extrema non valido: atteso un elenco.";
    }
    for (var index = 0; index < extrema.length; index += 1) {
      var item = extrema[index];
      if (!isPlainObject(item) || !hasExactKeys(item, PREVIEW_EXTREMA_KEYS)) {
        return "observed_extrema[" + index + "] non valido: attesi field, role, precision, min e max.";
      }
      if (typeof item.field !== "string" || item.field.trim() === "") {
        return "observed_extrema[" + index + "].field non valido.";
      }
      if (!isNullableString(item.role) ||
          !isNullableString(item.precision) ||
          !isNullableString(item.min) ||
          !isNullableString(item.max)) {
        return "observed_extrema[" + index + "] contiene valori non testuali non consentiti.";
      }
    }
    return null;
  }

  function validatePreviewSnapshots(snapshots) {
    if (!Array.isArray(snapshots)) {
      return "snapshots non valido: atteso un elenco.";
    }
    for (var index = 0; index < snapshots.length; index += 1) {
      var snapshot = snapshots[index];
      if (!isPlainObject(snapshot) || !hasExactKeys(snapshot, PREVIEW_SNAPSHOT_KEYS)) {
        return "snapshots[" + index + "] non valido: attesi solo snapshot_id, retrieved_at e version.";
      }
      if (typeof snapshot.snapshot_id !== "string" || snapshot.snapshot_id.trim() === "") {
        return "snapshots[" + index + "].snapshot_id non valido.";
      }
      if (!isNullableString(snapshot.retrieved_at) || !isNullableString(snapshot.version)) {
        return "snapshots[" + index + "] contiene valori non testuali non consentiti.";
      }
    }
    return null;
  }

  function validatePreviewScope(scope) {
    if (!isPlainObject(scope) || !hasExactKeys(scope, PREVIEW_SCOPE_KEYS)) {
      return "inventory_scope non valido: attesi snapshot_count, member_count, worksheet_count e selected_worksheet_count.";
    }
    for (var index = 0; index < PREVIEW_SCOPE_KEYS.length; index += 1) {
      var key = PREVIEW_SCOPE_KEYS[index];
      var count = scope[key];
      if (typeof count !== "number" || !Number.isInteger(count) || count < 0) {
        return "inventory_scope." + key + " non valido: atteso un intero non negativo.";
      }
    }
    return null;
  }

  function validatePreviewRow(row) {
    if (!isPlainObject(row)) {
      return "atteso un oggetto di metadati.";
    }
    if (!hasExactKeys(row, PREVIEW_ROW_KEYS)) {
      return "campi mancanti o non consentiti nella riga di anteprima.";
    }
    if (typeof row.id !== "string" || row.id.trim() === "") {
      return "id non valido.";
    }
    for (var index = 0; index < PREVIEW_NULLABLE_STRING_FIELDS.length; index += 1) {
      var field = PREVIEW_NULLABLE_STRING_FIELDS[index];
      if (!isNullableString(row[field])) {
        return "campo " + field + " non valido: atteso testo o null.";
      }
    }
    if (row.publication_state !== "withheld") {
      return "publication_state non consentito: deve essere withheld.";
    }
    if (row.source_url !== null && safeAbsoluteHttpUrl(row.source_url) === null) {
      return "source_url non valido: atteso un collegamento assoluto HTTP o HTTPS oppure null.";
    }
    var extremaError = validatePreviewExtrema(row.observed_extrema);
    if (extremaError) {
      return extremaError;
    }
    if (!isStringArray(row.review_ids)) {
      return "review_ids non valido: atteso un elenco di stringhe.";
    }
    var snapshotError = validatePreviewSnapshots(row.snapshots);
    if (snapshotError) {
      return snapshotError;
    }
    var scopeError = validatePreviewScope(row.inventory_scope);
    if (scopeError) {
      return scopeError;
    }
    if (!isStringArray(row.limitations)) {
      return "limitations non valido: atteso un elenco di stringhe.";
    }
    return null;
  }

  function validatePreviewEnvelope(value) {
    if (!isPlainObject(value)) {
      return "struttura non valida: atteso un oggetto envelope di anteprima.";
    }
    if (value.visibility === "internal_only") {
      return "visibilità non consentita: l'atlante interno completo non può essere caricato; usare solo un'anteprima con visibility internal_metadata_preview.";
    }
    if (!hasExactKeys(value, PREVIEW_ENVELOPE_KEYS)) {
      return "struttura non valida: l'envelope deve contenere esattamente schema_version, visibility, source_cut e data.";
    }
    if (value.schema_version !== 1) {
      return "versione schema non consentita: atteso schema_version 1.";
    }
    if (value.visibility !== "internal_metadata_preview") {
      return "visibilità non consentita: caricare solo un'anteprima con visibility internal_metadata_preview (non l'atlante interno completo).";
    }
    if (typeof value.source_cut !== "string" || value.source_cut.trim() === "") {
      return "source_cut non valido: atteso un identificativo testuale del taglio sorgente.";
    }
    if (!Array.isArray(value.data)) {
      return "data non valido: atteso un elenco di metadati allowlisted.";
    }
    for (var index = 0; index < value.data.length; index += 1) {
      var rowError = validatePreviewRow(value.data[index]);
      if (rowError) {
        return "riga " + (index + 1) + ": " + rowError;
      }
    }
    return null;
  }

  function joinStringList(list) {
    return Array.isArray(list) ? list.filter(isPresent).join(" ") : "";
  }

  function extremaSearchText(extrema) {
    if (!Array.isArray(extrema)) {
      return "";
    }
    return extrema.map(function (item) {
      if (!isPlainObject(item)) {
        return "";
      }
      return [item.field, item.role, item.precision, item.min, item.max]
        .filter(isPresent)
        .join(" ");
    }).join(" ");
  }

  function snapshotsSearchText(snapshots) {
    if (!Array.isArray(snapshots)) {
      return "";
    }
    return snapshots.map(function (snapshot) {
      if (!isPlainObject(snapshot)) {
        return "";
      }
      return [snapshot.snapshot_id, snapshot.retrieved_at, snapshot.version]
        .filter(isPresent)
        .join(" ");
    }).join(" ");
  }

  function scopeSearchText(scope) {
    if (!isPlainObject(scope)) {
      return "";
    }
    return PREVIEW_SCOPE_KEYS.map(function (key) {
      return isPresent(scope[key]) ? String(scope[key]) : "";
    }).join(" ");
  }

  function buildSearchText(record) {
    var parts = [
      record.id,
      record.title,
      record.publisher,
      record.source_documented_attribution,
      record.family_id,
      record.domain,
      record.product_kind,
      record.grain,
      record.availability,
      record.declared_geography,
      record.declared_period,
      record.observed_period,
      record.profiling_status,
      record.publication_state,
      record.source_url,
      record.licence_claim,
      record.rights_evidence,
      record.source_completeness,
      extremaSearchText(record.observed_extrema),
      joinStringList(record.review_ids),
      snapshotsSearchText(record.snapshots),
      scopeSearchText(record.inventory_scope),
      joinStringList(record.limitations),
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

  function appendObservedCell(tbodyRow, record) {
    var td = document.createElement("td");
    if (isPresent(record.observed_period)) {
      var period = document.createElement("span");
      period.textContent = String(record.observed_period);
      td.appendChild(period);
    } else {
      var empty = document.createElement("span");
      empty.className = "null-value";
      empty.textContent = NULL_MESSAGES.observed_period;
      td.appendChild(empty);
    }

    if (Array.isArray(record.observed_extrema) && record.observed_extrema.length > 0) {
      var list = document.createElement("ul");
      list.className = "extrema-list";
      record.observed_extrema.forEach(function (item) {
        if (!isPlainObject(item)) {
          return;
        }
        var li = document.createElement("li");
        var label = isPresent(item.field) ? String(item.field) : "campo non dichiarato";
        var min = isPresent(item.min) ? String(item.min) : "—";
        var max = isPresent(item.max) ? String(item.max) : "—";
        var meta = [];
        if (isPresent(item.role)) {
          meta.push("ruolo " + String(item.role));
        }
        if (isPresent(item.precision)) {
          meta.push("precisione " + String(item.precision));
        }
        meta.push("parsed/heuristic");
        li.textContent = label + ": " + min + " – " + max + " (" + meta.join(", ") + ")";
        list.appendChild(li);
      });
      if (list.childNodes.length > 0) {
        td.appendChild(list);
      }
    }
    tbodyRow.appendChild(td);
  }

  function appendSafeSourceLink(parent, value, emptyMessage) {
    var safeUrl = safeHttpUrl(value);

    if (!safeUrl) {
      var span = document.createElement("span");
      span.className = "null-value";
      if (!isPresent(value)) {
        span.textContent = emptyMessage;
      } else {
        span.textContent = "Collegamento non disponibile: protocollo non consentito.";
      }
      parent.appendChild(span);
      return;
    }

    var link = document.createElement("a");
    link.href = safeUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.referrerPolicy = "no-referrer";
    link.textContent = "Apri fonte (sito esterno)";
    parent.appendChild(link);

    var host = document.createElement("span");
    host.className = "source-host";
    try {
      host.textContent = new URL(safeUrl).host;
    } catch (error) {
      host.textContent = "";
    }
    parent.appendChild(host);
  }

  function appendSourceCell(tbodyRow, value) {
    var td = document.createElement("td");
    appendSafeSourceLink(td, value, "Nessun collegamento alla fonte disponibile.");
    tbodyRow.appendChild(td);
  }

  function appendDetailsCell(tbodyRow, record, onDetails) {
    var td = document.createElement("td");
    var button = document.createElement("button");
    button.type = "button";
    button.className = "details-button";
    button.textContent = "Dettagli";
    var label = isPresent(record.id) ? String(record.id) : "dataset senza ID";
    button.setAttribute("aria-label", "Mostra dettagli per " + label);
    button.addEventListener("click", function () {
      onDetails(record);
    });
    td.appendChild(button);
    tbodyRow.appendChild(td);
  }

  function appendRecordRow(fragment, record, onDetails) {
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
    appendObservedCell(tr, record);
    appendStateCell(tr, record.profiling_status, PROFILING_LABELS, NULL_MESSAGES.profiling_status);
    appendStateCell(tr, record.publication_state, PUBLICATION_LABELS, NULL_MESSAGES.publication_state);
    appendSourceCell(tr, record.source_url);
    appendDetailsCell(tr, record, onDetails);
    fragment.appendChild(tr);
  }

  function appendDefinition(listElement, term, value, nullMessage, asCode) {
    var dt = document.createElement("dt");
    dt.textContent = term;
    listElement.appendChild(dt);
    var dd = document.createElement("dd");
    if (isPresent(value)) {
      if (asCode) {
        var code = document.createElement("code");
        code.textContent = String(value);
        dd.appendChild(code);
      } else {
        dd.textContent = String(value);
      }
    } else {
      var empty = document.createElement("span");
      empty.className = "null-value";
      empty.textContent = nullMessage;
      dd.appendChild(empty);
    }
    listElement.appendChild(dd);
  }

  function appendDetailSection(contentElement, title) {
    var heading = document.createElement("h3");
    heading.textContent = title;
    contentElement.appendChild(heading);
    var list = document.createElement("dl");
    list.className = "detail-list";
    contentElement.appendChild(list);
    return list;
  }

  function appendDetailList(contentElement, title, items, emptyMessage) {
    var heading = document.createElement("h3");
    heading.textContent = title;
    contentElement.appendChild(heading);
    var values = Array.isArray(items) ? items : [];
    if (values.length === 0) {
      var empty = document.createElement("p");
      empty.className = "null-value";
      empty.textContent = emptyMessage;
      contentElement.appendChild(empty);
      return;
    }
    var list = document.createElement("ul");
    values.forEach(function (item) {
      var li = document.createElement("li");
      li.textContent = isPresent(item) ? String(item) : "Voce non disponibile.";
      list.appendChild(li);
    });
    contentElement.appendChild(list);
  }

  function stateDetailValue(raw, labels) {
    if (!isPresent(raw)) {
      return null;
    }
    var key = String(raw);
    return stateLabel(key, labels) + " [" + key + "]";
  }

  function renderDetailsContent(contentElement, record) {
    contentElement.replaceChildren();

    var identity = appendDetailSection(contentElement, "Identificazione e ambito dichiarato");
    appendDefinition(identity, "ID", record.id, NULL_MESSAGES.id, true);
    appendDefinition(identity, "Titolo", record.title, NULL_MESSAGES.title, false);
    appendDefinition(identity, "Editore", record.publisher, NULL_MESSAGES.publisher, false);
    appendDefinition(identity, "Attribuzione documentata dalla fonte", record.source_documented_attribution, "Attribuzione non documentata.", false);
    appendDefinition(identity, "Famiglia", record.family_id, NULL_MESSAGES.family_id, false);
    appendDefinition(identity, "Dominio", record.domain, NULL_MESSAGES.domain, false);
    appendDefinition(identity, "Tipo di prodotto", record.product_kind, NULL_MESSAGES.product_kind, false);
    appendDefinition(identity, "Grana del record", record.grain, "Grana non dichiarata.", false);
    appendDefinition(identity, "Disponibilità", stateDetailValue(record.availability, AVAILABILITY_LABELS), NULL_MESSAGES.availability, false);
    appendDefinition(identity, "Copertura / ambito territoriale dichiarato", record.declared_geography, NULL_MESSAGES.declared_geography, false);
    appendDefinition(identity, "Periodo dichiarato", record.declared_period, NULL_MESSAGES.declared_period, false);
    appendDefinition(identity, "Periodo osservato", record.observed_period, NULL_MESSAGES.observed_period, false);
    appendDefinition(identity, "Profilazione", stateDetailValue(record.profiling_status, PROFILING_LABELS), NULL_MESSAGES.profiling_status, false);
    appendDefinition(identity, "Stato di pubblicazione", stateDetailValue(record.publication_state, PUBLICATION_LABELS), NULL_MESSAGES.publication_state, false);

    var acquisition = appendDetailSection(contentElement, "Acquisizione e inventario");
    appendDefinition(acquisition, "Completezza della fonte", record.source_completeness, "Completezza della fonte non dichiarata.", false);
    var sourceDt = document.createElement("dt");
    sourceDt.textContent = "URL della fonte";
    acquisition.appendChild(sourceDt);
    var sourceDd = document.createElement("dd");
    appendSafeSourceLink(sourceDd, record.source_url, "Nessun collegamento alla fonte disponibile.");
    acquisition.appendChild(sourceDd);

    var scope = isPlainObject(record.inventory_scope) ? record.inventory_scope : null;
    appendDefinition(acquisition, "Snapshot nell'inventario", scope ? scope.snapshot_count : null, "Ambito di inventario non disponibile.", false);
    appendDefinition(acquisition, "Membri nell'inventario", scope ? scope.member_count : null, "Ambito di inventario non disponibile.", false);
    appendDefinition(acquisition, "Fogli di lavoro nell'inventario", scope ? scope.worksheet_count : null, "Ambito di inventario non disponibile.", false);
    appendDefinition(acquisition, "Fogli selezionati nell'inventario", scope ? scope.selected_worksheet_count : null, "Ambito di inventario non disponibile.", false);

    var rights = appendDetailSection(contentElement, "Diritti e stato di pubblicazione");
    appendDefinition(rights, "Licenza dichiarata (claim)", record.licence_claim, "Nessuna licenza dichiarata.", false);
    appendDefinition(rights, "Evidenza sui diritti (claim)", record.rights_evidence, "Nessuna evidenza sui diritti dichiarata.", false);
    appendDefinition(rights, "Attribuzione documentata dalla fonte", record.source_documented_attribution, "Attribuzione non documentata.", false);
    appendDefinition(rights, "Stato di pubblicazione", stateDetailValue(record.publication_state, PUBLICATION_LABELS), NULL_MESSAGES.publication_state, false);
    var rightsNote = document.createElement("p");
    rightsNote.className = "hint";
    rightsNote.textContent = "Licenza ed evidenza sui diritti sono dichiarazioni della fonte, non approvazioni di pubblicazione.";
    contentElement.appendChild(rightsNote);

    var extremaHeading = document.createElement("h3");
    extremaHeading.textContent = "Estremi temporali osservati (parsed/heuristic)";
    contentElement.appendChild(extremaHeading);
    var extremaText = document.createElement("p");
    extremaText.className = "hint";
    extremaText.textContent = "Valori analizzati automaticamente con ruoli euristici: non affermano copertura continua.";
    contentElement.appendChild(extremaText);
    var extremaList = Array.isArray(record.observed_extrema) ? record.observed_extrema : [];
    if (extremaList.length === 0) {
      var extremaEmpty = document.createElement("p");
      extremaEmpty.className = "null-value";
      extremaEmpty.textContent = "Nessun estremo osservato disponibile.";
      contentElement.appendChild(extremaEmpty);
    } else {
      var extremaUl = document.createElement("ul");
      extremaList.forEach(function (item) {
        if (!isPlainObject(item)) {
          return;
        }
        var li = document.createElement("li");
        var parts = [
          "campo: " + (isPresent(item.field) ? String(item.field) : "non dichiarato"),
          "ruolo: " + (isPresent(item.role) ? String(item.role) : "non dichiarato"),
          "precisione: " + (isPresent(item.precision) ? String(item.precision) : "non dichiarata"),
          "min: " + (isPresent(item.min) ? String(item.min) : "non disponibile"),
          "max: " + (isPresent(item.max) ? String(item.max) : "non disponibile"),
          "origine: parsed/heuristic"
        ];
        li.textContent = parts.join(" · ");
        extremaUl.appendChild(li);
      });
      contentElement.appendChild(extremaUl);
    }

    var snapshots = Array.isArray(record.snapshots) ? record.snapshots : [];
    var snapshotHeading = document.createElement("h3");
    snapshotHeading.textContent = "Snapshot";
    contentElement.appendChild(snapshotHeading);
    if (snapshots.length === 0) {
      var snapshotEmpty = document.createElement("p");
      snapshotEmpty.className = "null-value";
      snapshotEmpty.textContent = "Nessuno snapshot disponibile.";
      contentElement.appendChild(snapshotEmpty);
    } else {
      var snapshotUl = document.createElement("ul");
      snapshots.forEach(function (snapshot) {
        if (!isPlainObject(snapshot)) {
          return;
        }
        var li = document.createElement("li");
        li.textContent = [
          "snapshot_id: " + (isPresent(snapshot.snapshot_id) ? String(snapshot.snapshot_id) : "non disponibile"),
          "retrieved_at: " + (isPresent(snapshot.retrieved_at) ? String(snapshot.retrieved_at) : "non disponibile"),
          "version: " + (isPresent(snapshot.version) ? String(snapshot.version) : "non disponibile")
        ].join(" · ");
        snapshotUl.appendChild(li);
      });
      contentElement.appendChild(snapshotUl);
    }

    appendDetailList(contentElement, "ID di revisione", record.review_ids, "Nessun ID di revisione.");
    appendDetailList(contentElement, "Limiti dichiarati", record.limitations, "Nessun limite dichiarato.");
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

  function collectFacet(records, field) {
    var values = [];
    var hasMissing = false;
    records.forEach(function (record) {
      if (isPresent(record[field])) {
        var rawValue = String(record[field]);
        if (values.indexOf(rawValue) === -1) {
          values.push(rawValue);
        }
      } else {
        hasMissing = true;
      }
    });
    values.sort(function (left, right) {
      return left.localeCompare(right, "it");
    });
    return { values: values, hasMissing: hasMissing };
  }

  function populateSelect(selectElement, facet, allLabel, noneLabel) {
    selectElement.replaceChildren();
    var allOption = document.createElement("option");
    allOption.value = "__all__";
    allOption.textContent = allLabel;
    selectElement.appendChild(allOption);
    facet.values.forEach(function (value) {
      var option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      selectElement.appendChild(option);
    });
    if (facet.hasMissing) {
      var noneOption = document.createElement("option");
      noneOption.value = "__none__";
      noneOption.textContent = noneLabel;
      selectElement.appendChild(noneOption);
    }
    selectElement.value = "__all__";
  }

  function init() {
    var qInput = document.getElementById("q");
    var domainSelect = document.getElementById("domain");
    var publisherSelect = document.getElementById("publisher");
    var familySelect = document.getElementById("family");
    var resetButton = document.getElementById("reset-filters");
    var summary = document.getElementById("summary");
    var tbody = document.getElementById("datasets-body");
    var noResults = document.getElementById("no-results");
    var fileInput = document.getElementById("preview-file");
    var previewError = document.getElementById("preview-error");
    var previewInfo = document.getElementById("preview-info");
    var banner = document.getElementById("source-banner");
    var bannerTitle = document.getElementById("synthetic-title");
    var bannerText = document.getElementById("synthetic-text");
    var resultsTitle = document.getElementById("results-title");
    var tableCaption = document.getElementById("table-caption");
    var detailPanel = document.getElementById("detail-panel");
    var detailTitle = document.getElementById("detail-title");
    var detailContent = document.getElementById("detail-content");
    var closeDetailsButton = document.getElementById("close-details");
    var releaseKindLabel = document.getElementById("release-kind-label");
    var productRelease = document.getElementById("product-release");
    var sourceCut = document.getElementById("source-cut");
    var schemaVersion = document.getElementById("schema-version");
    var provenanceList = document.getElementById("provenance-list");
    var limitationsList = document.getElementById("limitations-list");
    var footerText = document.getElementById("footer-text");

    if (!qInput || !domainSelect || !publisherSelect || !familySelect || !resetButton ||
        !summary || !tbody || !noResults || !fileInput || !previewError || !previewInfo ||
        !banner || !bannerTitle || !bannerText || !resultsTitle || !tableCaption ||
        !detailPanel || !detailTitle || !detailContent || !closeDetailsButton ||
        !releaseKindLabel || !productRelease || !sourceCut || !schemaVersion ||
        !provenanceList || !limitationsList || !footerText) {
      return;
    }

    var state = {
      mode: "synthetic",
      envelope: SYNTHETIC_ENVELOPE,
      records: [],
      searchIndex: []
    };

    function closeDetails() {
      detailPanel.hidden = true;
      detailContent.replaceChildren();
    }

    function showDetails(record) {
      renderDetailsContent(detailContent, record);
      detailTitle.textContent = "Dettagli dataset" + (isPresent(record.id) ? " — " + String(record.id) : "");
      detailPanel.hidden = false;
      detailTitle.focus();
    }

    closeDetailsButton.addEventListener("click", function () {
      closeDetails();
    });

    function setModeChrome(mode, envelope) {
      var isPreview = mode === "preview";
      banner.classList.toggle("preview-banner", isPreview);
      banner.setAttribute("data-mode", mode);
      if (isPreview) {
        bannerTitle.textContent = "Anteprima metadati interni caricata da file locale.";
        bannerText.textContent = "Dati reali interni non pubblicati: lo stato di pubblicazione resta ritenuto (withheld). Il file è stato letto solo nel browser, senza richieste di rete. La fixture sintetica è stata sostituita per questa vista.";
        resultsTitle.textContent = "Metadati interni caricati (non pubblicati)";
        tableCaption.textContent = "Anteprima metadati interni allowlisted: dati non pubblicati, publication_state ritenuto (withheld). Nessuna richiesta di rete.";
        footerText.textContent = "Prototipo statico: anteprima metadati interni letta da un file locale selezionato manualmente. Nessuna raccolta di dati e nessuna richiesta a fonti esterne.";
        releaseKindLabel.textContent = "Tipo di anteprima";
        productRelease.textContent = "Metadati interni (non pubblicati)";
        sourceCut.textContent = String(envelope.source_cut);
        schemaVersion.textContent = "1";
        fillReleaseList(provenanceList, [
          "File locale di anteprima metadati interni allowlisted (visibility internal_metadata_preview).",
          "Taglio sorgente WS2: " + String(envelope.source_cut) + ".",
          "Nessuna richiesta di rete: lettura locale tramite selettore file del browser.",
          "I metadati caricati restano interni e non pubblicati."
        ]);
        fillReleaseList(limitationsList, [
          "Lo stato di pubblicazione è fissato a withheld: nessun contenuto è approvato per il rilascio pubblico.",
          "La completezza della fonte è dichiarata come non verificata e nessun denominatore validato è affermato.",
          "Gli estremi temporali osservati sono valori analizzati automaticamente con ruoli euristici (parsed/heuristic) e non indicano copertura continua.",
          "La geografia dichiarata è contestuale e non un'estensione misurata; nessun limite geografico osservato viene dedotto.",
          "Nessuna richiesta di rete o accesso a fonti esterne viene effettuato dal caricamento."
        ]);
      } else {
        bannerTitle.textContent = "Anteprima con dati sintetici di esempio.";
        bannerText.textContent = "Nessun dato reale, nessuna misura scientifica, nessun collegamento al catalogo interno o a fonti esterne in fase di caricamento. Tutti i record mostrati sono segnaposto inventati per verificare l'interfaccia.";
        resultsTitle.textContent = "Dataset di esempio";
        tableCaption.textContent = "Dataset sintetici di esempio: nessun dato scientifico o reale è contenuto in questa tabella.";
        footerText.textContent = "Prototipo statico con fixture sintetica inline. Nessuna connessione all'atlante interno, nessuna raccolta di dati e nessuna richiesta a fonti esterne.";
        releaseKindLabel.textContent = "Rilascio sintetico";
        productRelease.textContent = isPresent(envelope.product_release)
          ? String(envelope.product_release)
          : "Non disponibile";
        sourceCut.textContent = "Non applicabile (fixture sintetica)";
        schemaVersion.textContent = isPresent(envelope.schema_version)
          ? String(envelope.schema_version)
          : "Non disponibile";
        fillReleaseList(provenanceList, envelope.provenance);
        fillReleaseList(limitationsList, envelope.limitations);
      }
    }

    function applyEnvelope(envelope, mode) {
      state.mode = mode;
      state.envelope = envelope;
      state.records = Array.isArray(envelope.data) ? envelope.data : [];
      state.searchIndex = state.records.map(buildSearchText);

      setModeChrome(mode, envelope);

      populateSelect(
        domainSelect,
        collectFacet(state.records, "domain"),
        "Tutti i domini",
        "Dominio non dichiarato"
      );
      populateSelect(
        publisherSelect,
        collectFacet(state.records, "publisher"),
        "Tutti gli editori",
        "Editore non specificato"
      );
      populateSelect(
        familySelect,
        collectFacet(state.records, "family_id"),
        "Tutte le famiglie",
        "Nessuna famiglia dichiarata"
      );
      qInput.value = "";
      closeDetails();
      render();
    }

    function matchesFacet(record, field, selectedValue) {
      if (selectedValue === "__none__") {
        return !isPresent(record[field]);
      }
      if (selectedValue !== "__all__") {
        return String(record[field]) === selectedValue;
      }
      return true;
    }

    function render() {
      var records = state.records;
      var searchIndex = state.searchIndex;
      var tokens = normalize(qInput.value).split(/\s+/).filter(Boolean);
      var selectedDomain = domainSelect.value;
      var selectedPublisher = publisherSelect.value;
      var selectedFamily = familySelect.value;
      var filtered = [];

      records.forEach(function (record, index) {
        if (!matchesFacet(record, "domain", selectedDomain)) {
          return;
        }
        if (!matchesFacet(record, "publisher", selectedPublisher)) {
          return;
        }
        if (!matchesFacet(record, "family_id", selectedFamily)) {
          return;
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
        appendRecordRow(fragment, record, showDetails);
      });
      tbody.replaceChildren(fragment);

      var isPreview = state.mode === "preview";
      var datasetWord = isPreview ? "dataset dell'anteprima interna" : "dataset sintetici";
      var summaryText = "Risultati: " + filtered.length + " di " + records.length + " " + datasetWord + ".";
      var activeFilters = [];
      var rawQuery = qInput.value.trim();
      if (rawQuery !== "") {
        activeFilters.push("testo «" + rawQuery + "»");
      }
      if (selectedDomain !== "__all__") {
        var selectedDomainOption = domainSelect.options[domainSelect.selectedIndex];
        activeFilters.push("dominio " + (selectedDomainOption ? selectedDomainOption.textContent : selectedDomain));
      }
      if (selectedPublisher !== "__all__") {
        var selectedPublisherOption = publisherSelect.options[publisherSelect.selectedIndex];
        activeFilters.push("editore " + (selectedPublisherOption ? selectedPublisherOption.textContent : selectedPublisher));
      }
      if (selectedFamily !== "__all__") {
        var selectedFamilyOption = familySelect.options[familySelect.selectedIndex];
        activeFilters.push("famiglia " + (selectedFamilyOption ? selectedFamilyOption.textContent : selectedFamily));
      }
      if (activeFilters.length > 0) {
        summaryText += " Filtri attivi: " + activeFilters.join("; ") + ".";
      } else {
        summaryText += " Nessun filtro attivo.";
      }
      summary.textContent = summaryText;

      if (isPreview) {
        noResults.textContent = records.length === 0
          ? "Nessun dataset presente nell'anteprima metadati interna caricata."
          : "Nessun dataset dell'anteprima corrisponde ai filtri selezionati. Modifica il testo di ricerca oppure scegli altri filtri, quindi riprova.";
      } else {
        noResults.textContent = "Nessun dataset corrisponde ai filtri selezionati. Modifica il testo di ricerca oppure scegli un altro dominio, quindi riprova.";
      }
      noResults.hidden = filtered.length !== 0;
    }

    function clearPreviewMessages() {
      previewError.textContent = "";
      previewError.hidden = true;
      previewInfo.textContent = "";
      previewInfo.hidden = true;
    }

    function showPreviewError(message) {
      previewInfo.textContent = "";
      previewInfo.hidden = true;
      previewError.textContent = message;
      previewError.hidden = false;
    }

    function handlePreviewFile(file) {
      clearPreviewMessages();
      if (file.size > MAX_PREVIEW_BYTES) {
        showPreviewError("File rifiutato: dimensione supera il limite di 5 MiB consentito per l'anteprima locale.");
        fileInput.value = "";
        return;
      }
      var reader = new FileReader();
      reader.onerror = function () {
        showPreviewError("File rifiutato: impossibile leggere il file locale selezionato.");
        fileInput.value = "";
      };
      reader.onload = function () {
        var text = typeof reader.result === "string" ? reader.result : "";
        var parsed;
        try {
          parsed = JSON.parse(text);
        } catch (error) {
          showPreviewError("File rifiutato: JSON non valido.");
          fileInput.value = "";
          return;
        }
        var validationError = validatePreviewEnvelope(parsed);
        if (validationError) {
          showPreviewError("File rifiutato: " + validationError);
          fileInput.value = "";
          return;
        }
        applyEnvelope(parsed, "preview");
        previewInfo.textContent = "Anteprima metadati interni caricata: " + state.records.length + " dataset allowlisted. Nessuna richiesta di rete.";
        previewInfo.hidden = false;
        fileInput.value = "";
      };
      reader.readAsText(file);
    }

    fileInput.addEventListener("change", function () {
      var files = fileInput.files;
      if (!files || files.length === 0) {
        return;
      }
      handlePreviewFile(files[0]);
    });

    qInput.addEventListener("input", render);
    domainSelect.addEventListener("change", render);
    publisherSelect.addEventListener("change", render);
    familySelect.addEventListener("change", render);
    resetButton.addEventListener("click", function () {
      qInput.value = "";
      domainSelect.value = "__all__";
      publisherSelect.value = "__all__";
      familySelect.value = "__all__";
      render();
      qInput.focus();
    });

    applyEnvelope(SYNTHETIC_ENVELOPE, "synthetic");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
