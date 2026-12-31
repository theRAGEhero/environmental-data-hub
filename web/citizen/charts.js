/* CosaCiCirconda.it — standalone chart model/renderer (classic script, CSP-friendly).
   No external libraries, no dynamic code execution, no HTML injection, no inline style attributes.
   The model is pure and deterministic; DOM renderers use createElement/NS only. */
(function (root) {
  "use strict";

  const SVG_NS = "http:" + "//www.w3.org/2000/svg";
  const HOUR_MS = 3600000;
  const DAY_MS = 86400000;
  const MONTH_SHORT_IT = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];

  /* ------------------------------------------------------------------ */
  /* Formatting helpers                                                  */
  /* ------------------------------------------------------------------ */

  const numberFormats = new Map();
  const dateFormatters = new Map();

  function toFiniteNumber(value) {
    if (typeof value === "number") return Number.isFinite(value) ? value : null;
    if (typeof value === "string") {
      const trimmed = value.trim();
      if (!trimmed) return null;
      const n = Number(trimmed);
      return Number.isFinite(n) ? n : null;
    }
    return null;
  }

  function fmtNum(value, maxFractionDigits) {
    const n = toFiniteNumber(value);
    if (n === null) return null;
    const digits = typeof maxFractionDigits === "number" && Number.isFinite(maxFractionDigits)
      ? Math.max(0, Math.min(10, Math.floor(maxFractionDigits)))
      : 3;
    const key = String(digits);
    if (typeof Intl !== "undefined" && Intl.NumberFormat) {
      if (!numberFormats.has(key)) {
        try {
          numberFormats.set(key, new Intl.NumberFormat("it-IT", {
            maximumFractionDigits: digits,
            minimumFractionDigits: 0,
          }));
        } catch (err) {
          numberFormats.set(key, null);
        }
      }
      const formatter = numberFormats.get(key);
      if (formatter) {
        try {
          return formatter.format(n);
        } catch (err) {
          /* fall through to deterministic fallback */
        }
      }
    }
    const rounded = n.toFixed(digits);
    let text = rounded;
    if (digits > 0) {
      text = text.replace(/\.?0+$/, "");
      if (text === "-0") text = "0";
    }
    const parts = text.split(".");
    const intPart = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return parts.length > 1 ? intPart + "," + parts[1] : intPart;
  }

  function prettyUnit(unit) {
    return String(unit === null || unit === undefined ? "" : unit)
      .replace(/\bug\/m3\b/g, "\u00b5g/m\u00b3")
      .replace(/\bmg\/m3\b/g, "mg/m\u00b3")
      .replace(/\bm3\b/g, "m\u00b3")
      .replace(/\bug\//g, "\u00b5g/");
  }

  function formatUnitValue(value, unit, digits) {
    const n = toFiniteNumber(value);
    if (n === null) return null;
    const num = fmtNum(n, typeof digits === "number" ? digits : 3);
    if (num === null) return null;
    const u = prettyUnit(unit);
    return u ? num + " " + u : num;
  }

  function pad2(n) {
    return n < 10 ? "0" + n : String(n);
  }

  function intlDateFormatter(options) {
    if (typeof Intl === "undefined" || !Intl.DateTimeFormat) return null;
    const key = JSON.stringify(options);
    if (!dateFormatters.has(key)) {
      try {
        const opts = Object.assign({ timeZone: "UTC" }, options);
        dateFormatters.set(key, new Intl.DateTimeFormat("it-IT", opts));
      } catch (err) {
        dateFormatters.set(key, null);
      }
    }
    return dateFormatters.get(key);
  }

  function monthShortName(monthIndex) {
    const idx = ((monthIndex % 12) + 12) % 12;
    const formatter = intlDateFormatter({ month: "short" });
    if (formatter) {
      try {
        const label = formatter.format(new Date(Date.UTC(2024, idx, 15)));
        if (label) return String(label).replace(/\.$/, "");
      } catch (err) {
        /* use manual fallback */
      }
    }
    return MONTH_SHORT_IT[idx];
  }

  function parseObservationTime(value) {
    if (typeof value === "number") return Number.isFinite(value) ? value : null;
    if (value instanceof Date) {
      const t = value.getTime();
      return Number.isFinite(t) ? t : null;
    }
    if (typeof value !== "string") return null;
    const text = value.trim();
    if (!text) return null;
    const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?)?(Z|z|[+-]\d{2}:?\d{2})?$/.exec(text);
    if (!match) return null;
    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    const hour = match[4] ? Number(match[4]) : 0;
    const minute = match[5] ? Number(match[5]) : 0;
    const second = match[6] ? Number(match[6]) : 0;
    const millis = match[7] ? Math.min(999, Math.round(Number("0." + match[7]) * 1000)) : 0;
    if (month < 1 || month > 12 || day < 1 || day > 31) return null;
    if (hour > 23 || minute > 59 || second > 59) return null;
    const base = Date.UTC(year, month - 1, day, hour, minute, second, millis);
    if (!Number.isFinite(base)) return null;
    const check = new Date(base);
    if (
      check.getUTCFullYear() !== year ||
      check.getUTCMonth() !== month - 1 ||
      check.getUTCDate() !== day ||
      check.getUTCHours() !== hour ||
      check.getUTCMinutes() !== minute ||
      check.getUTCSeconds() !== second
    ) return null;
    const zone = match[8];
    if (!zone || zone === "Z" || zone === "z") return base;
    const off = /^([+-])(\d{2}):?(\d{2})$/.exec(zone);
    if (!off) return null;
    const offHours = Number(off[2]);
    const offMinutes = Number(off[3]);
    if (offHours > 23 || offMinutes > 59) return null;
    const offsetMs = (offHours * 60 + offMinutes) * 60000 * (off[1] === "+" ? 1 : -1);
    return base - offsetMs;
  }

  function isoDate(ms) {
    const d = new Date(ms);
    return d.getUTCFullYear() + "-" + pad2(d.getUTCMonth() + 1) + "-" + pad2(d.getUTCDate());
  }

  function isoDateTime(ms) {
    const d = new Date(ms);
    return isoDate(ms) + "T" + pad2(d.getUTCHours()) + ":" + pad2(d.getUTCMinutes()) + ":" + pad2(d.getUTCSeconds());
  }

  function formatObservationDate(ms) {
    const t = parseObservationTime(ms);
    if (t === null) return "";
    const d = new Date(t);
    let datePart = "";
    const formatter = intlDateFormatter({ day: "numeric", month: "short", year: "numeric" });
    if (formatter) {
      try {
        datePart = formatter.format(d);
      } catch (err) {
        datePart = "";
      }
    }
    if (!datePart) {
      datePart = d.getUTCDate() + " " + monthShortName(d.getUTCMonth()) + " " + d.getUTCFullYear();
    }
    const hh = d.getUTCHours();
    const mm = d.getUTCMinutes();
    const ss = d.getUTCSeconds();
    const milli = d.getUTCMilliseconds();
    if (hh || mm || ss || milli) {
      let timePart = pad2(hh) + ":" + pad2(mm);
      if (ss || milli) timePart += ":" + pad2(ss);
      datePart += ", " + timePart;
    }
    return datePart;
  }

  function formatTickLabel(ms, spanMs, unitInfo, includeYear) {
    const d = new Date(ms);
    const unit = unitInfo && unitInfo.unit ? unitInfo.unit : "day";
    if (unit === "hour") {
      const options = { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" };
      if (includeYear) options.year = "numeric";
      const formatter = intlDateFormatter(options);
      if (formatter) {
        try {
          return formatter.format(d);
        } catch (err) {
          /* fallback */
        }
      }
      return d.getUTCDate() + " " + monthShortName(d.getUTCMonth()) +
        (includeYear ? " " + d.getUTCFullYear() : "") +
        " " + pad2(d.getUTCHours()) + ":" + pad2(d.getUTCMinutes());
    }
    if (unit === "month") {
      const formatter = intlDateFormatter({ month: "short", year: "numeric" });
      if (formatter) {
        try {
          return formatter.format(d);
        } catch (err) {
          /* fallback */
        }
      }
      return monthShortName(d.getUTCMonth()) + " " + d.getUTCFullYear();
    }
    if (unit === "year") {
      const formatter = intlDateFormatter({ year: "numeric" });
      if (formatter) {
        try {
          return formatter.format(d);
        } catch (err) {
          /* fallback */
        }
      }
      return String(d.getUTCFullYear());
    }
    const options = { day: "numeric", month: "short" };
    if (includeYear) options.year = "numeric";
    const formatter = intlDateFormatter(options);
    if (formatter) {
      try {
        return formatter.format(d);
      } catch (err) {
        /* fallback */
      }
    }
    return d.getUTCDate() + " " + monthShortName(d.getUTCMonth()) +
      (includeYear ? " " + d.getUTCFullYear() : "");
  }

  /* ------------------------------------------------------------------ */
  /* Sample classification + pure model                                  */
  /* ------------------------------------------------------------------ */

  function observationTimeFromSample(sample) {
    const keys = ["t", "time", "date", "timestamp", "label"];
    for (let i = 0; i < keys.length; i++) {
      const key = keys[i];
      const value = sample[key];
      if (value === null || value === undefined || value === "") continue;
      const parsed = parseObservationTime(value);
      if (parsed !== null) return parsed;
    }
    return null;
  }

  function classifySample(sample, index) {
    const s = sample && typeof sample === "object" ? sample : {};
    const t = observationTimeFromSample(s);
    const raw = s.raw !== undefined && s.raw !== null ? String(s.raw) : null;
    const label = s.label !== undefined && s.label !== null ? String(s.label) : "";
    const status = s.status !== undefined && s.status !== null ? String(s.status) : null;
    const note = s.note !== undefined && s.note !== null ? String(s.note) : "";
    const variant = s.variant !== undefined && s.variant !== null ? String(s.variant) : "";
    const value = toFiniteNumber(s.value);
    const censorY = toFiniteNumber(s.censorY !== undefined ? s.censorY : s.censor_y);
    let kind = "skipped";
    let pointValue = null;
    let pointCensor = null;
    if (variant === "censor" || status === "below_loq" || status === "below_limit") {
      if (censorY !== null) {
        kind = "censor";
        pointCensor = censorY;
      } else if (value !== null) {
        // A future feed may place the limit in `value` for a censored row:
        // treat it as a limit marker, never as a numeric concentration.
        kind = "censor";
        pointCensor = value;
      }
    } else if (value !== null) {
      kind = variant === "warn" ? "warn" : "numeric";
      pointValue = value;
    } else if (censorY !== null) {
      kind = "censor";
      pointCensor = censorY;
    }
    return {
      index: index,
      t: t,
      kind: kind,
      value: pointValue,
      censorY: pointCensor,
      raw: raw,
      label: label,
      status: status,
      note: note,
      variant: variant,
      selected: variant === "selected",
    };
  }

  function median(values) {
    if (!values.length) return null;
    const sorted = values.slice().sort(function (a, b) { return a - b; });
    const mid = Math.floor(sorted.length / 2);
    if (sorted.length % 2 === 1) return sorted[mid];
    return (sorted[mid - 1] + sorted[mid]) / 2;
  }

  function niceCeil(value) {
    if (!(value > 0)) return 1;
    const exponent = Math.floor(Math.log10(value));
    const base = Math.pow(10, exponent);
    const fraction = value / base;
    const steps = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
    for (let i = 0; i < steps.length; i++) {
      if (fraction <= steps[i] + 1e-9) return steps[i] * base;
    }
    return 10 * base;
  }

  function makeXPosition(t, minT, maxT, left, plotWidth) {
    if (t === null || t === undefined || !Number.isFinite(t)) return null;
    if (minT === null || maxT === null) return null;
    if (maxT === minT) return left + plotWidth / 2;
    return left + ((t - minT) / (maxT - minT)) * plotWidth;
  }

  function makeYPosition(value, yMin, yMax, top, plotHeight) {
    if (value === null || value === undefined || !Number.isFinite(value)) return null;
    return top + plotHeight * (1 - (value - yMin) / (yMax - yMin));
  }

  function tickCandidates(spanMs) {
    if (spanMs <= 2 * DAY_MS) {
      return [
        { unit: "hour", step: 1 },
        { unit: "hour", step: 2 },
        { unit: "hour", step: 3 },
        { unit: "hour", step: 6 },
        { unit: "hour", step: 12 },
        { unit: "day", step: 1 },
      ];
    }
    if (spanMs <= 14 * DAY_MS) {
      return [
        { unit: "hour", step: 12 },
        { unit: "day", step: 1 },
        { unit: "day", step: 2 },
        { unit: "day", step: 3 },
        { unit: "day", step: 7 },
      ];
    }
    if (spanMs <= 120 * DAY_MS) {
      return [
        { unit: "day", step: 1 },
        { unit: "day", step: 2 },
        { unit: "day", step: 7 },
        { unit: "day", step: 14 },
        { unit: "month", step: 1 },
        { unit: "month", step: 2 },
      ];
    }
    if (spanMs <= 500 * DAY_MS) {
      return [
        { unit: "day", step: 7 },
        { unit: "day", step: 14 },
        { unit: "month", step: 1 },
        { unit: "month", step: 2 },
        { unit: "month", step: 3 },
        { unit: "month", step: 6 },
      ];
    }
    if (spanMs <= 5 * 365 * DAY_MS) {
      return [
        { unit: "month", step: 1 },
        { unit: "month", step: 3 },
        { unit: "month", step: 6 },
        { unit: "year", step: 1 },
        { unit: "year", step: 2 },
      ];
    }
    return [
      { unit: "month", step: 6 },
      { unit: "year", step: 1 },
      { unit: "year", step: 2 },
      { unit: "year", step: 5 },
      { unit: "year", step: 10 },
    ];
  }

  function generateAlignedTicks(candidate, minT, maxT) {
    const out = [];
    if (candidate.unit === "hour") {
      const stepMs = candidate.step * HOUR_MS;
      let t = Math.ceil(minT / stepMs) * stepMs;
      for (let i = 0; i < 400 && t <= maxT; i++) {
        out.push(t);
        t += stepMs;
      }
    } else if (candidate.unit === "day") {
      const stepMs = candidate.step * DAY_MS;
      let t = Math.ceil(minT / stepMs) * stepMs;
      for (let i = 0; i < 400 && t <= maxT; i++) {
        out.push(t);
        t += stepMs;
      }
    } else if (candidate.unit === "month") {
      const start = new Date(minT);
      const startIndex = start.getUTCFullYear() * 12 + start.getUTCMonth();
      let idx = Math.ceil(startIndex / candidate.step) * candidate.step;
      for (let i = 0; i < 400; i++) {
        const year = Math.floor(idx / 12);
        const month = ((idx % 12) + 12) % 12;
        const t = Date.UTC(year, month, 1);
        if (t > maxT) break;
        if (t >= minT) out.push(t);
        idx += candidate.step;
      }
    } else if (candidate.unit === "year") {
      const startYear = new Date(minT).getUTCFullYear();
      let year = Math.ceil(startYear / candidate.step) * candidate.step;
      for (let i = 0; i < 400; i++) {
        const t = Date.UTC(year, 0, 1);
        if (t > maxT) break;
        if (t >= minT) out.push(t);
        year += candidate.step;
      }
    }
    return out;
  }

  function buildTicks(minT, maxT, left, plotWidth, options) {
    if (minT === null || maxT === null) return [];
    if (minT === maxT) {
      const label = formatTickLabel(minT, 0, { unit: "day" }, true);
      const sampleLike = {
        t: minT,
        time: isoDateTime(minT),
        date: isoDate(minT),
        label: isoDate(minT),
        defaultLabel: label,
      };
      let finalLabel = label;
      if (typeof options.xTickLabel === "function") {
        try {
          const custom = options.xTickLabel(sampleLike, 0);
          if (custom !== null && custom !== undefined && String(custom).trim() !== "") finalLabel = String(custom);
        } catch (err) {
          /* keep fallback */
        }
      }
      return [{ t: minT, x: left + plotWidth / 2, label: finalLabel }];
    }
    const span = maxT - minT;
    const candidates = tickCandidates(span);
    let chosen = null;
    let chosenTicks = null;
    let best = null;
    for (let i = 0; i < candidates.length; i++) {
      const candidate = candidates[i];
      const generated = generateAlignedTicks(candidate, minT, maxT);
      if (generated.length >= 3 && generated.length <= 6) {
        chosen = candidate;
        chosenTicks = generated;
        break;
      }
      if (!best || Math.abs(generated.length - 4) < Math.abs(best.ticks.length - 4)) {
        best = { candidate: candidate, ticks: generated };
      }
    }
    if (!chosen) {
      if (best && best.ticks.length > 6) {
        const thin = [];
        const target = 5;
        for (let i = 0; i < target; i++) {
          const idx = Math.round((i * (best.ticks.length - 1)) / (target - 1));
          const t = best.ticks[idx];
          if (thin.indexOf(t) === -1) thin.push(t);
        }
        chosen = best.candidate;
        chosenTicks = thin.length >= 3 ? thin : best.ticks.slice(0, 5);
      } else if (best && best.ticks.length >= 3) {
        chosen = best.candidate;
        chosenTicks = best.ticks;
      } else {
        chosen = { unit: span <= 2 * DAY_MS ? "hour" : (span <= 500 * DAY_MS ? "day" : "year"), step: 1 };
        chosenTicks = [minT, minT + span / 2, maxT];
      }
    }
    if (chosenTicks.length > 6) chosenTicks = chosenTicks.slice(0, 6);
    if (chosenTicks.length < 3) {
      chosenTicks = [minT, minT + span / 2, maxT];
    }
    const startYear = new Date(minT).getUTCFullYear();
    const endYear = new Date(maxT).getUTCFullYear();
    const includeYear = span > 90 * DAY_MS || startYear !== endYear;
    return chosenTicks.map(function (t, index) {
      const fallbackLabel = formatTickLabel(t, span, chosen, includeYear);
      const sampleLike = {
        t: t,
        time: isoDateTime(t),
        date: isoDate(t),
        label: isoDate(t),
        defaultLabel: fallbackLabel,
      };
      let label = fallbackLabel;
      if (typeof options.xTickLabel === "function") {
        try {
          const custom = options.xTickLabel(sampleLike, index);
          if (custom !== null && custom !== undefined && String(custom).trim() !== "") label = String(custom);
        } catch (err) {
          /* keep fallback */
        }
      }
      return {
        t: t,
        x: makeXPosition(t, minT, maxT, left, plotWidth),
        label: label,
      };
    });
  }

  function positiveOption(value, fallback) {
    const n = toFiniteNumber(value);
    return n !== null && n > 0 ? n : fallback;
  }

  function buildLineChartModel(samples, opts) {
    const options = opts || {};
    const list = Array.isArray(samples) ? samples : [];
    const width = positiveOption(options.width, 540);
    const height = positiveOption(options.height, 222);
    const left = toFiniteNumber(options.left) !== null ? Number(options.left) : 46;
    const rightPadding = toFiniteNumber(options.right) !== null ? Math.max(0, Number(options.right)) : 12;
    const top = toFiniteNumber(options.top) !== null ? Number(options.top) : 18;
    const bottomPadding = toFiniteNumber(options.bottom) !== null ? Math.max(0, Number(options.bottom)) : 30;
    const right = width - rightPadding;
    const bottom = height - bottomPadding;
    const plotWidth = Math.max(10, right - left);
    const plotHeight = Math.max(10, bottom - top);
    const plot = {
      left: left,
      right: right,
      top: top,
      bottom: bottom,
      plotWidth: plotWidth,
      plotHeight: plotHeight,
    };

    const internal = [];
    for (let i = 0; i < list.length; i++) {
      internal.push(classifySample(list[i], i));
    }

    let minT = null;
    let maxT = null;
    for (let i = 0; i < internal.length; i++) {
      const t = internal[i].t;
      if (t === null || !Number.isFinite(t)) continue;
      if (minT === null || t < minT) minT = t;
      if (maxT === null || t > maxT) maxT = t;
    }

    let numericCount = 0;
    let warnCount = 0;
    let censorCount = 0;
    let skippedCount = 0;
    const numericValued = [];
    let minYValue = null;
    let maxYValue = null;
    for (let i = 0; i < internal.length; i++) {
      const p = internal[i];
      if (p.kind === "numeric") {
        numericCount++;
        if (p.t !== null) numericValued.push(p);
      } else if (p.kind === "warn") {
        warnCount++;
        if (p.t !== null) numericValued.push(p);
      } else if (p.kind === "censor") {
        censorCount++;
      } else {
        skippedCount++;
      }
      let yValue = null;
      if (p.kind === "numeric" || p.kind === "warn") yValue = p.value;
      else if (p.kind === "censor") yValue = p.censorY;
      if (yValue !== null && Number.isFinite(yValue)) {
        if (minYValue === null || yValue < minYValue) minYValue = yValue;
        if (maxYValue === null || yValue > maxYValue) maxYValue = yValue;
      }
    }

    const numericTimes = [];
    const seenTimes = new Set();
    for (let i = 0; i < numericValued.length; i++) {
      const t = numericValued[i].t;
      if (t > 0 && !seenTimes.has(t)) {
        seenTimes.add(t);
        numericTimes.push(t);
      }
    }
    numericTimes.sort(function (a, b) { return a - b; });
    const intervals = [];
    for (let i = 1; i < numericTimes.length; i++) {
      const dt = numericTimes[i] - numericTimes[i - 1];
      if (dt > 0) intervals.push(dt);
    }
    const medianInterval = median(intervals);
    const overrideInterval = positiveOption(options.expectedIntervalMs, null);
    const effectiveExpected = overrideInterval !== null ? overrideInterval : medianInterval;
    let withinShare = null;
    let maxInterval = null;
    let spanOverMedian = null;
    let regular = false;
    if (intervals.length && medianInterval !== null && medianInterval > 0) {
      let within = 0;
      for (let i = 0; i < intervals.length; i++) {
        if (intervals[i] >= 0.5 * medianInterval && intervals[i] <= 1.5 * medianInterval) within++;
      }
      withinShare = within / intervals.length;
      maxInterval = Math.max.apply(null, intervals);
      const numericSpan = numericTimes[numericTimes.length - 1] - numericTimes[0];
      spanOverMedian = numericSpan / medianInterval;
      // Long but regular series (hourly monthly reports, multi-year daily
      // series) must remain eligible for line mode; only irregular spacing
      // disqualifies them.
      regular = withinShare >= 0.75 - 1e-9 &&
        maxInterval <= 6 * medianInterval + 1e-9;
    }

    let mode;
    if (options.connect === true) mode = "line";
    else if (options.connect === false) mode = "scatter";
    else mode = (numericValued.length >= 4 && regular) ? "line" : "scatter";

    let yMin;
    let yMax;
    if (minYValue === null || maxYValue === null) {
      yMin = 0;
      yMax = 1;
    } else if (minYValue >= 0) {
      yMin = 0;
      yMax = niceCeil(maxYValue > 0 ? maxYValue : 1);
    } else if (maxYValue > 0) {
      yMin = -niceCeil(-minYValue);
      yMax = niceCeil(maxYValue);
    } else {
      yMin = -niceCeil(-minYValue);
      yMax = 0;
    }
    if (!(yMax > yMin)) yMax = yMin + 1;

    const points = [];
    for (let i = 0; i < internal.length; i++) {
      const p = internal[i];
      const x = makeXPosition(p.t, minT, maxT, left, plotWidth);
      let y = null;
      if (p.kind === "numeric" || p.kind === "warn") {
        y = makeYPosition(p.value, yMin, yMax, top, plotHeight);
      } else if (p.kind === "censor") {
        y = makeYPosition(p.censorY, yMin, yMax, top, plotHeight);
      }
      points.push({
        index: p.index,
        t: p.t,
        x: x,
        y: y,
        kind: p.kind,
        raw: p.raw,
        value: p.value,
        censorY: p.censorY,
        label: p.label,
        status: p.status,
        variant: p.variant,
        note: p.note,
        selected: p.selected,
      });
    }

    let gapLimit = null;
    if (effectiveExpected !== null && effectiveExpected > 0) {
      gapLimit = 1.5 * effectiveExpected;
      if (medianInterval !== null && medianInterval > 0) {
        gapLimit = Math.max(gapLimit, 1.8 * medianInterval);
      }
    }

    const segments = [];
    const pathDs = [];
    if (mode === "line") {
      const ordered = points.filter(function (p) { return p.t !== null; }).slice().sort(function (a, b) {
        if (a.t !== b.t) return a.t - b.t;
        return a.index - b.index;
      });
      let current = [];
      let prevT = null;
      const flush = function () {
        if (current.length >= 2) segments.push(current);
        current = [];
      };
      for (let i = 0; i < ordered.length; i++) {
        const p = ordered[i];
        if (p.kind !== "numeric" && p.kind !== "warn") {
          flush();
          prevT = null;
          continue;
        }
        if (current.length > 0 && prevT !== null) {
          const dt = p.t - prevT;
          if (dt <= 0 || (gapLimit !== null && dt > gapLimit + 1e-6)) flush();
        }
        current.push([p.x, p.y]);
        prevT = p.t;
      }
      flush();
      for (let i = 0; i < segments.length; i++) {
        const seg = segments[i];
        const parts = [];
        for (let j = 0; j < seg.length; j++) {
          parts.push((j === 0 ? "M " : "L ") + seg[j][0].toFixed(1) + " " + seg[j][1].toFixed(1));
        }
        pathDs.push(parts.join(" "));
      }
    }

    const observationPoints = points.filter(function (p) {
      return p.t !== null && p.kind !== "skipped";
    }).slice().sort(function (a, b) {
      if (a.t !== b.t) return a.t - b.t;
      return a.index - b.index;
    });
    let missingPeriods = 0;
    let estimatedMissingIntervals = 0;
    const intervalForMissing = effectiveExpected;
    let missingThreshold = null;
    if (intervalForMissing !== null && intervalForMissing > 0) {
      missingThreshold = 1.5 * intervalForMissing;
      if (medianInterval !== null && medianInterval > 0) {
        missingThreshold = Math.max(missingThreshold, 1.8 * medianInterval);
      }
    }
    if (missingThreshold !== null) {
      for (let i = 1; i < observationPoints.length; i++) {
        const dt = observationPoints[i].t - observationPoints[i - 1].t;
        if (dt > missingThreshold + 1e-6) {
          missingPeriods++;
          if (intervalForMissing && intervalForMissing > 0) {
            estimatedMissingIntervals += Math.max(1, Math.round(dt / intervalForMissing) - 1);
          }
        }
      }
    }
    let explicitMissing = 0;
    for (let i = 0; i < points.length; i++) {
      if (points[i].t !== null && points[i].kind === "skipped") explicitMissing++;
    }

    const ticks = buildTicks(minT, maxT, left, plotWidth, options);
    const timeSpanMs = minT !== null && maxT !== null ? maxT - minT : null;
    const timeSpanDays = timeSpanMs !== null ? timeSpanMs / DAY_MS : null;
    const counts = {
      numeric: numericCount,
      warn: warnCount,
      censor: censorCount,
      skipped: skippedCount,
      total: points.length,
    };
    const modeText = mode === "line"
      ? "Grafico a linee con interruzioni nei dati mancanti"
      : "Grafico a dispersione (punti non collegati)";
    let spanText = "nessun intervallo temporale";
    if (minT !== null && maxT !== null) {
      if (minT === maxT) spanText = "un solo istante: " + formatObservationDate(minT);
      else spanText = "dal " + formatObservationDate(minT) + " al " + formatObservationDate(maxT);
    }
    const description = modeText + ": " +
      numericCount + " valori numerici, " +
      warnCount + " valori con flag della fonte, " +
      censorCount + " valori sotto limite, " +
      skippedCount + " voci senza valore; " +
      spanText +
      (missingPeriods ? "; " + missingPeriods + " interruzioni o periodi mancanti" : "") + ".";
    const summary = {
      counts: counts,
      numeric: numericCount,
      censor: censorCount,
      warn: warnCount,
      skipped: skippedCount,
      missingPeriods: missingPeriods,
      explicitMissing: explicitMissing,
      estimatedMissingIntervals: estimatedMissingIntervals,
      startT: minT,
      endT: maxT,
      timeSpanMs: timeSpanMs,
      timeSpanDays: timeSpanDays,
      expectedIntervalMs: effectiveExpected,
      medianIntervalMs: medianInterval,
      regular: regular,
      withinShare: withinShare,
      maxIntervalMs: maxInterval,
      spanOverMedian: spanOverMedian,
      description: description,
    };
    const model = {
      mode: mode,
      width: width,
      height: height,
      plot: plot,
      xScale: {
        minT: minT,
        maxT: maxT,
        left: left,
        right: right,
        plotWidth: plotWidth,
        spanMs: timeSpanMs === null ? 0 : timeSpanMs,
      },
      yScale: {
        min: yMin,
        max: yMax,
        yMin: yMin,
        yMax: yMax,
        top: top,
        bottom: bottom,
        plotHeight: plotHeight,
        range: yMax - yMin,
      },
      yMin: yMin,
      yMax: yMax,
      points: points,
      segments: segments,
      pathDs: pathDs,
      ticks: ticks,
      counts: counts,
      summary: summary,
      description: description,
      expectedIntervalMs: effectiveExpected,
      medianIntervalMs: medianInterval,
      missingPeriods: missingPeriods,
    };
    model.xFor = function (t) {
      const parsed = parseObservationTime(t);
      return makeXPosition(parsed, minT, maxT, left, plotWidth);
    };
    model.yFor = function (value) {
      const n = toFiniteNumber(value);
      return n === null ? null : makeYPosition(n, yMin, yMax, top, plotHeight);
    };
    return model;
  }

  /* ------------------------------------------------------------------ */
  /* DOM helpers + renderers                                             */
  /* ------------------------------------------------------------------ */

  function getDocument() {
    if (typeof document === "undefined" || !document || typeof document.createElement !== "function") {
      throw new Error("Documento non disponibile per il rendering del grafico.");
    }
    return document;
  }

  function applyAttributes(node, attrs) {
    if (!attrs) return;
    const keys = Object.keys(attrs);
    for (let i = 0; i < keys.length; i++) {
      const key = keys[i];
      const value = attrs[key];
      if (value === null || value === undefined || value === false) continue;
      if (key === "text") {
        node.textContent = String(value);
      } else {
        node.setAttribute(key, String(value));
      }
    }
  }

  function makeEl(doc, tag, attrs, text) {
    const node = doc.createElement(tag);
    applyAttributes(node, attrs);
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeSvgEl(doc, tag, attrs, text) {
    const node = doc.createElementNS(SVG_NS, tag);
    applyAttributes(node, attrs);
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function coordString(value) {
    return typeof value === "number" && Number.isFinite(value) ? value.toFixed(1) : "";
  }

  function digitsForStep(step) {
    if (!(step > 0)) return 2;
    if (step >= 10) return 0;
    if (step >= 1) {
      return Math.abs(step - Math.round(step)) < 1e-9 ? 0 : 1;
    }
    if (step >= 0.1) return 2;
    if (step >= 0.01) return 3;
    return 4;
  }

  function pointTooltip(point, unit) {
    const dateText = point.t !== null ? formatObservationDate(point.t) : (point.label || "Data non indicata");
    if (point.kind === "censor") {
      let rawText = point.raw !== null && point.raw !== "" ? point.raw : "";
      if (!rawText && point.censorY !== null) {
        rawText = "< " + (fmtNum(point.censorY, 3) || String(point.censorY));
      }
      if (!rawText) rawText = "sotto limite di quantificazione";
      return dateText + ": " + rawText + (unit ? " " + unit : "") +
        " (sotto limite di quantificazione, non zero)";
    }
    const formatted = formatUnitValue(point.value, unit, 3) || fmtNum(point.value, 3) || String(point.value);
    if (point.kind === "warn") return dateText + ": " + formatted + " (flag della fonte)";
    if (point.selected || point.variant === "selected") return dateText + ": " + formatted + " (selezionato)";
    return dateText + ": " + formatted;
  }

  function buildLineChartFigure(samples, opts) {
    const options = opts || {};
    const doc = getDocument();
    const model = buildLineChartModel(samples, options);
    const unit = options.unit ? prettyUnit(options.unit) : "";
    const figure = makeEl(doc, "figure", { class: "chart-figure", "data-chart-mode": model.mode });
    const plottable = model.counts.numeric + model.counts.warn + model.counts.censor;
    if (!model.points.length || plottable === 0) {
      figure.appendChild(makeEl(doc, "div", {
        class: "dash-empty",
      }, options.emptyText || "Nessun valore numerico disponibile per il grafico."));
      if (options.caption) {
        figure.appendChild(makeEl(doc, "figcaption", { class: "chart-caption" }, String(options.caption)));
      }
      return figure;
    }
    const rawAria = options.ariaLabel || options.title || "Grafico della serie";
    let aria = rawAria;
    if (model.mode === "scatter") {
      aria = aria.replace(/Grafico a linee/gi, "Grafico a dispersione");
    } else {
      aria = aria.replace(/Grafico a dispersione(?:\s*\(punti non collegati\))?/gi, "Grafico a linee");
    }
    const svg = makeSvgEl(doc, "svg", {
      class: "chart-svg",
      viewBox: "0 0 " + model.width + " " + model.height,
      role: "img",
      "aria-label": aria,
      preserveAspectRatio: "xMidYMid meet",
    });
    svg.appendChild(makeSvgEl(doc, "title", null, options.title || aria));
    svg.appendChild(makeSvgEl(doc, "desc", null, options.caption || model.description || aria));
    const plot = model.plot;
    if (unit) {
      svg.appendChild(makeSvgEl(doc, "text", {
        class: "chart-tick",
        x: coordString(plot.left),
        y: "11",
      }, "Unità: " + unit));
    }

    const range = model.yScale.max - model.yScale.min;
    const step = range / 4;
    const digits = digitsForStep(step);
    for (let g = 0; g <= 4; g++) {
      const value = model.yScale.min + step * g;
      const y = model.yScale.top + model.plot.plotHeight * (1 - g / 4);
      svg.appendChild(makeSvgEl(doc, "line", {
        class: "chart-grid",
        x1: coordString(plot.left),
        x2: coordString(plot.right),
        y1: coordString(y),
        y2: coordString(y),
      }));
      svg.appendChild(makeSvgEl(doc, "text", {
        class: "chart-tick",
        x: coordString(plot.left - 4),
        y: coordString(y + 3),
        "text-anchor": "end",
      }, fmtNum(value, digits) || String(value)));
    }
    svg.appendChild(makeSvgEl(doc, "line", {
      class: "chart-axis",
      x1: coordString(plot.left),
      x2: coordString(plot.left),
      y1: coordString(plot.top),
      y2: coordString(plot.bottom),
    }));
    svg.appendChild(makeSvgEl(doc, "line", {
      class: "chart-axis",
      x1: coordString(plot.left),
      x2: coordString(plot.right),
      y1: coordString(plot.bottom),
      y2: coordString(plot.bottom),
    }));

    for (let i = 0; i < model.ticks.length; i++) {
      const tick = model.ticks[i];
      svg.appendChild(makeSvgEl(doc, "text", {
        class: "chart-tick",
        x: coordString(tick.x),
        y: coordString(model.height - 9),
        "text-anchor": "middle",
      }, tick.label));
    }

    if (model.mode === "line") {
      for (let i = 0; i < model.pathDs.length; i++) {
        svg.appendChild(makeSvgEl(doc, "path", {
          class: "chart-line",
          d: model.pathDs[i],
        }));
      }
    }

    for (let i = 0; i < model.points.length; i++) {
      const point = model.points[i];
      if (!point || point.x === null || point.y === null) continue;
      if (point.kind !== "numeric" && point.kind !== "warn" && point.kind !== "censor") continue;
      let cls = "chart-dot";
      let radius = "2.6";
      if (point.kind === "censor") {
        cls = "chart-dot chart-dot--censor";
        radius = "3.8";
      } else if (point.kind === "warn") {
        cls = "chart-dot chart-dot--warn";
        radius = "3.2";
      } else if (point.selected || point.variant === "selected") {
        cls = "chart-dot chart-dot--selected";
        radius = "4";
      }
      const rawAttr = point.raw !== null
        ? point.raw
        : (point.kind === "censor" ? "" : (point.value !== null ? String(point.value) : ""));
      const tooltip = pointTooltip(point, unit);
      const attrs = {
        class: cls,
        cx: coordString(point.x),
        cy: coordString(point.y),
        r: radius,
        "data-kind": point.kind,
        "data-t": point.t !== null ? String(point.t) : "",
        "data-value": point.kind === "censor" ? "" : (point.value !== null ? String(point.value) : ""),
        "data-raw": rawAttr,
        tabindex: "0",
        role: "img",
        "aria-label": tooltip,
      };
      if (point.kind === "censor" && point.censorY !== null) {
        attrs["data-censor-y"] = String(point.censorY);
      }
      const dot = makeSvgEl(doc, "circle", attrs);
      dot.appendChild(makeSvgEl(doc, "title", null, tooltip));
      svg.appendChild(dot);
    }

    figure.appendChild(svg);
    figure.appendChild(makeEl(doc, "figcaption", {
      class: "chart-caption",
    }, options.caption || model.description || "Grafico della serie."));
    return figure;
  }

  function statusCodeFor(point) {
    const status = point.status ? String(point.status).toLowerCase() : "";
    if (point.kind === "censor" || status === "below_loq" || status === "below_limit" || status === "censor") {
      return "below_loq";
    }
    if (status === "not_determined" || status === "nd") return "not_determined";
    if (status === "other_text") return "other_text";
    if (point.kind === "warn") return "warn";
    if (point.kind === "numeric") return "numeric";
    if (status === "other") return "other";
    if (status && status !== "numeric" && status !== "missing") return status;
    return "missing";
  }

  function statusLabelFor(code) {
    const labels = {
      numeric: "Valore numerico",
      warn: "Valore numerico con flag della fonte",
      below_loq: "Sotto limite di quantificazione (non zero)",
      not_determined: "Non determinato",
      other_text: "Altro esito testuale della fonte",
      other: "Altro esito senza valore numerico",
      missing: "Dato mancante",
    };
    return labels[code] || "Altro esito della fonte";
  }

  function valueNoteFor(point, unit) {
    let base;
    if (point.kind === "numeric" || point.kind === "warn") {
      base = formatUnitValue(point.value, unit, 3) || fmtNum(point.value, 3) || "—";
      if (point.kind === "warn") base += " · flag della fonte";
      if (point.selected || point.variant === "selected") base += " · selezionato";
    } else if (point.kind === "censor") {
      base = "Sotto limite (non zero)";
      if (point.censorY !== null) {
        base += " · limite " + (fmtNum(point.censorY, 3) || String(point.censorY)) + (unit ? " " + unit : "");
      }
    } else {
      const code = statusCodeFor(point);
      if (code === "below_loq") base = "Sotto limite (limite non numerico, non zero)";
      else if (code === "not_determined") base = "Non determinato: nessun valore numerico";
      else base = "Nessun valore numerico";
    }
    if (point.note) base += " · " + point.note;
    return base;
  }

  function dateTextForSample(sample, point) {
    if (point.t !== null) return formatObservationDate(point.t);
    if (point.label) return point.label;
    if (sample && typeof sample === "object") {
      const fallback = sample.date || sample.time || sample.label;
      if (fallback !== null && fallback !== undefined && String(fallback).trim() !== "") return String(fallback);
    }
    return "—";
  }

  function buildChartDataTable(samples, opts) {
    const options = opts || {};
    const doc = getDocument();
    const list = Array.isArray(samples) ? samples : [];
    const unit = options.unit ? prettyUnit(options.unit) : "";
    const wrap = makeEl(doc, "div", { class: "chart-table-wrap" });
    const table = makeEl(doc, "table", { class: "data-table" });
    const defaultCaption = "Risultati come riportati dalla fonte" +
      (unit ? " · unità: " + unit : "") +
      "; i valori sotto limite non sono zero.";
    table.appendChild(makeEl(doc, "caption", null, options.caption || options.title || defaultCaption));
    const thead = makeEl(doc, "thead");
    const headerRow = makeEl(doc, "tr");
    const headers = ["Data e ora", "Risultato grezzo", "Stato / qualificatore", "Valore numerico / nota"];
    for (let i = 0; i < headers.length; i++) {
      headerRow.appendChild(makeEl(doc, "th", { scope: "col" }, headers[i]));
    }
    thead.appendChild(headerRow);
    table.appendChild(thead);
    const tbody = makeEl(doc, "tbody");
    for (let i = 0; i < list.length; i++) {
      const sample = list[i];
      const point = classifySample(sample, i);
      const row = makeEl(doc, "tr");
      const dateCell = makeEl(doc, "td", null, dateTextForSample(sample, point));
      if (point.t !== null) dateCell.setAttribute("title", isoDateTime(point.t));
      row.appendChild(dateCell);
      const rawText = point.raw !== null && point.raw !== "" ? point.raw : "—";
      const rawCell = makeEl(doc, "td", { class: "raw-cell" }, rawText);
      rawCell.setAttribute("title", rawText);
      row.appendChild(rawCell);
      const code = statusCodeFor(point);
      row.appendChild(makeEl(doc, "td", {
        class: "status-cell",
        "data-status": code,
      }, statusLabelFor(code)));
      row.appendChild(makeEl(doc, "td", { class: "value-cell" }, valueNoteFor(point, unit)));
      tbody.appendChild(row);
    }
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  const api = {
    parseObservationTime: parseObservationTime,
    buildLineChartModel: buildLineChartModel,
    buildLineChartFigure: buildLineChartFigure,
    buildChartDataTable: buildChartDataTable,
    fmtNum: fmtNum,
    formatUnitValue: formatUnitValue,
    prettyUnit: prettyUnit,
  };

  root.TerraCharts = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
