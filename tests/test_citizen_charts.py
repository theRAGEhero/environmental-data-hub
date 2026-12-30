"""Behavioral regression tests for the Terra Italia standalone chart module
and citizen content glossary.

The chart tests execute ``web/citizen/charts.js`` through Node with a tiny
DOM shim. They are skipped when Node is not installed. No browser, network or
server is required. Static safety checks and content/discovery metadata checks
are also included.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CHARTS_PATH = REPO_ROOT / "web" / "citizen" / "charts.js"
CONTENT_PATH = REPO_ROOT / "web" / "citizen" / "content.js"

DOM_SHIM = r"""
class FakeNode {
  constructor(tag, ns) {
    this.tagName = String(tag);
    this.namespaceURI = ns || null;
    this.attributes = {};
    this.children = [];
    this._textContent = "";
    this.className = "";
    this.parentNode = null;
  }
  setAttribute(name, value) {
    const key = String(name);
    const val = String(value);
    this.attributes[key] = val;
    if (key === "class") this.className = val;
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name) ? this.attributes[name] : null;
  }
  appendChild(child) {
    if (child === null || child === undefined) return child;
    this.children.push(child);
    if (child && typeof child === "object") child.parentNode = this;
    return child;
  }
  append() {
    for (let i = 0; i < arguments.length; i++) this.appendChild(arguments[i]);
  }
  get textContent() {
    if (!this.children.length) return this._textContent;
    return this.children.map(function (c) { return c && c.textContent !== undefined ? c.textContent : String(c); }).join("");
  }
  set textContent(value) {
    this._textContent = value === null || value === undefined ? "" : String(value);
    this.children = [];
  }
}
globalThis.document = {
  createElement: function (tag) { return new FakeNode(tag); },
  createElementNS: function (ns, tag) { return new FakeNode(tag, ns); },
};
function dump(node) {
  if (node === null || node === undefined) return null;
  if (typeof node !== "object") return String(node);
  return {
    tag: node.tagName,
    ns: node.namespaceURI,
    attrs: Object.assign({}, node.attributes),
    className: node.className,
    ownText: node._textContent,
    text: node.textContent,
    children: node.children.map(dump),
  };
}
"""


def _run_node(tmp_path: Path, body: str, payload: Any = None) -> Any:
    if shutil.which("node") is None:
        pytest.skip("node not installed; chart/content behavioral tests require Node")
    script = (
        DOM_SHIM
        + "\nconst charts = require("
        + json.dumps(str(CHARTS_PATH))
        + ");\nconst content = require("
        + json.dumps(str(CONTENT_PATH))
        + ");\nconst input = "
        + json.dumps(payload, ensure_ascii=True)
        + ";\n"
        + body
    )
    probe = tmp_path / "probe.js"
    probe.write_text(script, encoding="utf-8")
    result = subprocess.run(
        ["node", str(probe)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr + "\n" + result.stdout
    assert result.stdout.strip(), "node probe produced no output"
    return json.loads(result.stdout)


def _walk(node: dict[str, Any]):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def _all_nodes(node: dict[str, Any], *, tag: str | None = None, class_token: str | None = None):
    out = []
    for item in _walk(node):
        if tag is not None and item.get("tag") != tag:
            continue
        if class_token is not None:
            classes = str(item.get("attrs", {}).get("class", item.get("className", ""))).split()
            if class_token not in classes:
                continue
        out.append(item)
    return out


def _assert_no_style_or_handlers(node: dict[str, Any]) -> None:
    for item in _walk(node):
        assert item.get("tag") != "style", "inline <style> element found"
        for name in item.get("attrs", {}):
            assert name != "style", f"inline style attribute on <{item.get('tag')}>"
            assert not str(name).lower().startswith("on"), (
                f"inline handler {name} on <{item.get('tag')}>"
            )


# ---------------------------------------------------------------------------
# Node syntax / static safety
# ---------------------------------------------------------------------------


def test_charts_and_content_js_syntax_with_node():
    if shutil.which("node") is None:
        pytest.skip("node not installed; JS syntax checked manually")
    for path in (CHARTS_PATH, CONTENT_PATH):
        result = subprocess.run(
            ["node", "--check", str(path)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, f"{path.name}: {result.stderr}"


def test_charts_and_content_source_safety():
    charts = CHARTS_PATH.read_text(encoding="utf-8")
    content = CONTENT_PATH.read_text(encoding="utf-8")
    for source, name in ((charts, "charts.js"), (content, "content.js")):
        assert "eval(" not in source, name
        assert "innerHTML" not in source, name
        assert 'style="' not in source, name
        assert not re.search(r'setAttribute\(\s*["\']style["\']', source), name
        assert not re.search(r"https?://", source), f"{name}: external URL found"
    assert "root.TerraCharts = api" in charts
    assert "module.exports = api" in charts
    assert "root.TIContent = api" in content
    assert "module.exports = api" in content
    assert "document.createElement" in charts
    assert "createElementNS" in charts
    for forbidden in ("chart.js", "plotly", "d3.select", "echarts"):
        assert forbidden not in charts.lower(), forbidden


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def test_parse_observation_time_iso_and_epoch(tmp_path):
    result = _run_node(
        tmp_path,
        """
        const cases = {
          date: charts.parseObservationTime("2024-01-15"),
          datetime: charts.parseObservationTime("2024-01-15T12:30:00"),
          epoch: charts.parseObservationTime(1705320000000),
          zulu: charts.parseObservationTime("2024-01-15T12:00:00Z"),
          offset: charts.parseObservationTime("2024-01-15T14:00:00+02:00"),
          empty: charts.parseObservationTime(""),
          bad: charts.parseObservationTime("not-a-date"),
          impossible: charts.parseObservationTime("2024-02-31"),
          nullValue: charts.parseObservationTime(null),
        };
        process.stdout.write(JSON.stringify({
          cases: cases,
          expectedDate: Date.UTC(2024, 0, 15),
          expectedDatetime: Date.UTC(2024, 0, 15, 12, 30, 0),
          expectedZulu: Date.UTC(2024, 0, 15, 12, 0, 0),
        }));
        """,
    )
    cases = result["cases"]
    assert cases["date"] == result["expectedDate"]
    assert cases["datetime"] == result["expectedDatetime"]
    assert cases["epoch"] == 1705320000000
    assert cases["zulu"] == result["expectedZulu"]
    assert cases["offset"] == result["expectedZulu"]
    assert cases["empty"] is None
    assert cases["bad"] is None
    assert cases["impossible"] is None
    assert cases["nullValue"] is None


# ---------------------------------------------------------------------------
# Temporal x-axis defect regression
# ---------------------------------------------------------------------------


def test_x_positions_are_proportional_to_elapsed_days(tmp_path):
    samples = [
        {"t": "2024-01-15T00:00:00", "value": 10, "label": "2024-01-15"},
        {"t": "2024-02-15T00:00:00", "value": 12, "label": "2024-02-15"},
        {"t": "2024-12-15T00:00:00", "value": 9, "label": "2024-12-15"},
    ]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples);
        process.stdout.write(JSON.stringify({
          mode: model.mode,
          plot: model.plot,
          points: model.points,
          ticks: model.ticks,
          segments: model.segments,
          pathDs: model.pathDs,
          description: model.description,
          summary: model.summary,
          yMax: model.yMax,
          yMin: model.yMin,
        }));
        """,
        {"samples": samples},
    )
    points = result["points"]
    assert len(points) == 3
    assert [p["kind"] for p in points] == ["numeric", "numeric", "numeric"]
    plot_width = result["plot"]["plotWidth"]
    left = result["plot"]["left"]
    x_jan, x_feb, x_dec = [p["x"] for p in points]
    assert abs(x_jan - left) < 1e-6
    assert abs((x_feb - x_jan) / plot_width - 31 / 335) < 1e-6
    assert abs((x_dec - x_feb) / plot_width - 304 / 335) < 1e-6
    assert abs((x_dec - x_jan) / plot_width - 1.0) < 1e-6
    # A broken index-based x axis would put February at 50% of the plot width.
    assert abs(x_feb - (left + 0.5 * plot_width)) > 50
    assert x_dec > x_feb + 0.8 * plot_width
    assert result["mode"] == "scatter"
    assert result["segments"] == []
    assert result["pathDs"] == []
    assert 3 <= len(result["ticks"]) <= 6
    min_t = points[0]["t"]
    max_t = points[-1]["t"]
    for tick in result["ticks"]:
        assert min_t <= tick["t"] <= max_t
        expected_ratio = (tick["t"] - min_t) / (max_t - min_t)
        actual_ratio = (tick["x"] - left) / plot_width
        assert abs(actual_ratio - expected_ratio) < 1e-6
        assert tick["label"]
        assert tick["label"] not in {"0", "1", "2"}
    assert result["yMin"] == 0
    assert result["yMax"] >= 12
    assert "3 valori numerici" in result["description"]
    assert result["summary"]["timeSpanDays"] == pytest.approx(335, abs=1e-9)


def test_single_timestamp_is_centered(tmp_path):
    samples = [{"t": "2024-06-01T00:00:00", "value": 4.2}]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples);
        process.stdout.write(JSON.stringify({ plot: model.plot, points: model.points, ticks: model.ticks }));
        """,
        {"samples": samples},
    )
    point = result["points"][0]
    center = result["plot"]["left"] + result["plot"]["plotWidth"] / 2
    assert abs(point["x"] - center) < 1e-6
    assert len(result["ticks"]) == 1
    assert abs(result["ticks"][0]["x"] - center) < 1e-6


def test_same_date_observations_are_preserved_without_dedup(tmp_path):
    samples = [
        {"t": "2024-03-10T08:00:00", "value": 0.11, "raw": "0.11", "status": "numeric"},
        {"t": "2024-03-10T08:00:00", "value": 0.14, "raw": "0.14", "status": "numeric"},
        {"t": "2024-03-10T14:00:00", "value": 0.12, "raw": "0.12", "status": "numeric"},
        {"t": "2024-03-12T09:00:00", "value": 0.13, "raw": "0.13", "status": "numeric"},
    ]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples);
        const figure = charts.buildLineChartFigure(input.samples, { unit: "ng/L", title: "Test", caption: "Didascalia" });
        const table = charts.buildChartDataTable(input.samples, { unit: "ng/L", caption: "Tabella test" });
        process.stdout.write(JSON.stringify({
          points: model.points,
          figure: dump(figure),
          table: dump(table),
        }));
        """,
        {"samples": samples},
    )
    points = result["points"]
    assert len(points) == 4
    assert [p["index"] for p in points] == [0, 1, 2, 3]
    assert points[0]["t"] == points[1]["t"]
    assert points[0]["x"] == points[1]["x"]
    assert points[0]["value"] == 0.11 and points[1]["value"] == 0.14
    assert points[2]["t"] > points[0]["t"]
    assert points[2]["x"] > points[0]["x"]
    assert points[3]["x"] > points[2]["x"]

    rows = _all_nodes(result["table"], tag="tr")
    assert len(rows) == 5  # one header row + four observations
    body_rows = _all_nodes(result["table"], tag="tbody")[0]["children"]
    assert len(body_rows) == 4
    raw_cells = [row["children"][1]["text"] for row in body_rows]
    assert raw_cells == ["0.11", "0.14", "0.12", "0.13"]

    dots = [n for n in _walk(result["figure"]) if n.get("tag") == "circle"]
    assert len(dots) == 4


def test_missing_dates_force_scatter_no_synthetic_points_or_line(tmp_path):
    samples = [
        {"t": "2024-01-01", "value": 5, "label": "2024-01-01"},
        {"t": "2024-01-02", "value": 6, "label": "2024-01-02"},
        {"t": "2024-01-10", "value": 7, "label": "2024-01-10"},
    ]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples);
        const figure = charts.buildLineChartFigure(input.samples, { title: "Serie", caption: "Senza linea" });
        process.stdout.write(JSON.stringify({
          mode: model.mode,
          points: model.points,
          plot: model.plot,
          ticks: model.ticks,
          segments: model.segments,
          summary: model.summary,
          figure: dump(figure),
        }));
        """,
        {"samples": samples},
    )
    points = result["points"]
    assert [p["index"] for p in points] == [0, 1, 2]  # source order preserved
    assert len(points) == 3
    times = {p["t"] for p in points}
    assert len(times) == 3
    # No synthetic point is created for missing dates between 2 and 10 January.
    day_ms = 86400000
    t_jan1 = min(times)
    assert times == {t_jan1, t_jan1 + day_ms, t_jan1 + 9 * day_ms}
    plot_width = result["plot"]["plotWidth"]
    left = result["plot"]["left"]
    assert abs((points[1]["x"] - points[0]["x"]) / plot_width - 1 / 9) < 1e-6
    assert abs((points[2]["x"] - points[0]["x"]) / plot_width - 1.0) < 1e-6
    assert result["mode"] == "scatter"
    assert result["segments"] == []
    assert 3 <= len(result["ticks"]) <= 6
    line_paths = [
        n for n in _walk(result["figure"])
        if n.get("tag") == "path" and "chart-line" in str(n.get("attrs", {}).get("class", "")).split()
    ]
    assert line_paths == []
    dots = [n for n in _walk(result["figure"]) if n.get("tag") == "circle"]
    assert len(dots) == 3


def test_regular_hourly_series_with_missing_hour_has_broken_line(tmp_path):
    samples = []
    for hour in range(24):
        if hour == 6:
            continue
        iso = f"2024-01-01T{hour:02d}:00:00"
        samples.append({"t": iso, "value": 20 + hour, "label": iso, "variant": "normal", "raw": str(20 + hour)})
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples);
        const figure = charts.buildLineChartFigure(input.samples, {
          title: "Serie oraria",
          caption: "Nessuna interpolazione",
          unit: "ug/m3",
        });
        process.stdout.write(JSON.stringify({
          mode: model.mode,
          points: model.points,
          segments: model.segments,
          pathDs: model.pathDs,
          summary: model.summary,
          description: model.description,
          ticks: model.ticks,
          figure: dump(figure),
        }));
        """,
        {"samples": samples},
    )
    assert result["mode"] == "line"
    points = result["points"]
    assert len(points) == 23
    times = [p["t"] for p in points]
    assert len(set(times)) == 23
    day_ms = 86400000
    missing = min(times) + 6 * 3600000
    assert missing not in times
    # Two segments: 00..05 and 07..23; the missing 06:00 is not interpolated.
    assert len(result["segments"]) == 2
    assert [len(seg) for seg in result["segments"]] == [6, 17]
    assert sum(len(seg) for seg in result["segments"]) == 23
    assert len(result["pathDs"]) == 2
    assert result["summary"]["missingPeriods"] >= 1
    assert result["summary"]["timeSpanMs"] == 23 * 3600000
    assert result["summary"]["counts"]["numeric"] == 23
    assert "23 valori numerici" in result["description"]
    line_paths = _all_nodes(result["figure"], tag="path", class_token="chart-line")
    assert len(line_paths) == 2
    dots = [n for n in _walk(result["figure"]) if n.get("tag") == "circle"]
    assert len(dots) == 23
    for dot in dots:
        attrs = dot["attrs"]
        assert attrs.get("tabindex") == "0"
        assert attrs.get("role") == "img"
        assert attrs.get("aria-label")
        assert attrs.get("data-kind") == "numeric"
        assert attrs.get("data-t")
        assert "data-value" in attrs
        title_nodes = [c for c in dot["children"] if c.get("tag") == "title"]
        assert len(title_nodes) == 1
        assert title_nodes[0]["ownText"] == attrs["aria-label"]
    assert 3 <= len(result["ticks"]) <= 6
    _assert_no_style_or_handlers(result["figure"])


def test_long_regular_series_auto_line_while_irregular_stays_scatter(tmp_path):
    result = _run_node(
        tmp_path,
        """
        const hourMs = 3600000;
        const dayMs = 86400000;
        const hourlyBase = Date.UTC(2024, 0, 1, 0, 0, 0);
        const hourlySamples = [];
        const missingHour = hourlyBase + 123 * hourMs;
        for (let i = 0; i < 744; i++) {
          if (i === 123) continue;
          const t = hourlyBase + i * hourMs;
          hourlySamples.push({ t: t, value: 10 + (i % 7), raw: String(10 + (i % 7)) });
        }
        const hourly = charts.buildLineChartModel(hourlySamples);
        const hourlyExpected = charts.buildLineChartModel(hourlySamples, { expectedIntervalMs: hourMs });

        const dailyBase = Date.UTC(2000, 0, 1, 0, 0, 0);
        const dailySamples = [];
        for (let i = 0; i < 2000; i++) {
          dailySamples.push({ t: dailyBase + i * dayMs, value: 15 + (i % 5) });
        }
        const daily = charts.buildLineChartModel(dailySamples);

        const irregularSamples = [
          { t: "2013-01-15", value: 1 },
          { t: "2013-07-02", value: 2 },
          { t: "2014-11-20", value: 3 },
          { t: "2016-03-08", value: 4 },
          { t: "2021-09-01", value: 5 },
        ];
        const irregular = charts.buildLineChartModel(irregularSamples);

        process.stdout.write(JSON.stringify({
          missingHour: missingHour,
          hourly: {
            mode: hourly.mode,
            pointCount: hourly.points.length,
            missingPoint: hourly.points.some(function (p) { return p.t === missingHour; }),
            segmentLengths: hourly.segments.map(function (s) { return s.length; }),
            pathCount: hourly.pathDs.length,
            spanOverMedian: hourly.summary.spanOverMedian,
            medianIntervalMs: hourly.medianIntervalMs,
            missingPeriods: hourly.missingPeriods,
            expectedSegmentLengths: hourlyExpected.segments.map(function (s) { return s.length; }),
            expectedIntervalMs: hourlyExpected.expectedIntervalMs,
            expectedMode: hourlyExpected.mode,
          },
          daily: {
            mode: daily.mode,
            pointCount: daily.points.length,
            segmentLengths: daily.segments.map(function (s) { return s.length; }),
            spanOverMedian: daily.summary.spanOverMedian,
            medianIntervalMs: daily.medianIntervalMs,
          },
          irregular: {
            mode: irregular.mode,
            segments: irregular.segments,
            pathDs: irregular.pathDs,
            withinShare: irregular.summary.withinShare,
          },
        }));
        """,
    )
    hourly = result["hourly"]
    assert hourly["mode"] == "line"
    assert hourly["pointCount"] == 743
    assert hourly["missingPoint"] is False
    assert hourly["segmentLengths"] == [123, 620]
    assert hourly["pathCount"] == 2
    assert hourly["spanOverMedian"] == pytest.approx(743, abs=1e-9)
    assert hourly["medianIntervalMs"] == 3600000
    assert hourly["missingPeriods"] >= 1
    assert hourly["expectedMode"] == "line"
    assert hourly["expectedSegmentLengths"] == [123, 620]
    assert hourly["expectedIntervalMs"] == 3600000

    daily = result["daily"]
    assert daily["mode"] == "line"
    assert daily["pointCount"] == 2000
    assert daily["segmentLengths"] == [2000]
    assert daily["spanOverMedian"] == pytest.approx(1999, abs=1e-9)
    assert daily["medianIntervalMs"] == 86400000

    irregular = result["irregular"]
    assert irregular["mode"] == "scatter"
    assert irregular["segments"] == []
    assert irregular["pathDs"] == []
    assert irregular["withinShare"] < 0.75


def test_below_quantification_is_distinct_never_zero_and_never_connected(tmp_path):
    samples = [
        {"t": "2024-05-01", "value": 0.05, "raw": "0.05", "status": "numeric", "variant": "normal"},
        {"t": "2024-05-02", "value": 0.06, "raw": "0.06", "status": "numeric", "variant": "normal"},
        {"t": "2024-05-03", "value": None, "censorY": 0.01, "variant": "censor", "raw": "< 0.01", "status": "below_loq"},
        {"t": "2024-05-04", "value": 0.04, "raw": "0.04", "status": "numeric", "variant": "normal"},
        {"t": "2024-05-05", "value": 0.03, "raw": "0.03", "status": "numeric", "variant": "normal"},
        {"t": "2024-05-06", "value": None, "variant": "other", "raw": "(-)", "status": "not_determined"},
    ]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples, { connect: true });
        const figure = charts.buildLineChartFigure(input.samples, {
          connect: true,
          unit: "ng/L",
          title: "Sotto limite",
          caption: "Valori sotto limite non collegati",
        });
        const table = charts.buildChartDataTable(input.samples, {
          unit: "ng/L",
          caption: "Tabella sotto limite",
        });
        process.stdout.write(JSON.stringify({
          mode: model.mode,
          counts: model.counts,
          points: model.points,
          segments: model.segments,
          pathDs: model.pathDs,
          yBottom: model.yFor(0),
          yCensor: model.yFor(0.01),
          figure: dump(figure),
          table: dump(table),
        }));
        """,
        {"samples": samples},
    )
    assert result["mode"] == "line"
    assert result["counts"]["numeric"] == 4
    assert result["counts"]["censor"] == 1
    assert result["counts"]["skipped"] == 1
    assert result["counts"]["warn"] == 0
    points = result["points"]
    censor = next(p for p in points if p["kind"] == "censor")
    assert censor["value"] is None
    assert censor["censorY"] == 0.01
    assert censor["raw"] == "< 0.01"
    assert censor["y"] == pytest.approx(result["yCensor"], abs=1e-9)
    assert censor["y"] != pytest.approx(result["yBottom"], abs=1e-6)
    # Censored point breaks the line and is never part of a segment.
    assert len(result["segments"]) == 2
    assert sum(len(seg) for seg in result["segments"]) == 4
    for seg in result["segments"]:
        for coord in seg:
            assert not (coord[0] == pytest.approx(censor["x"]) and coord[1] == pytest.approx(censor["y"]))

    censor_dots = [
        n for n in _walk(result["figure"])
        if n.get("tag") == "circle" and "chart-dot--censor" in str(n.get("attrs", {}).get("class", "")).split()
    ]
    assert len(censor_dots) == 1
    attrs = censor_dots[0]["attrs"]
    assert attrs["data-kind"] == "censor"
    assert attrs["data-raw"] == "< 0.01"
    assert attrs["data-value"] == ""
    assert "< 0.01" in attrs["aria-label"]
    assert "non zero" in attrs["aria-label"]
    title_nodes = [c for c in censor_dots[0]["children"] if c.get("tag") == "title"]
    assert "< 0.01" in title_nodes[0]["ownText"]

    table_nodes = result["table"]
    tbody = _all_nodes(table_nodes, tag="tbody")[0]
    rows = tbody["children"]
    assert len(rows) == 6
    raw_cells = [row["children"][1]["text"] for row in rows]
    assert "< 0.01" in raw_cells
    assert "(-)" in raw_cells
    censor_row = rows[2]
    assert censor_row["children"][1]["text"] == "< 0.01"
    assert censor_row["children"][2]["attrs"]["data-status"] == "below_loq"
    assert "Sotto limite" in censor_row["children"][2]["text"]
    assert "non zero" in censor_row["children"][3]["text"]
    assert "non zero" in censor_row["children"][2]["text"]
    # Never render a censored value as numeric zero in the value/note cell.
    assert not re.fullmatch(r"\s*0(?:[.,]0+)?(?:\s+\S+)?\s*", censor_row["children"][3]["text"])
    not_det_row = rows[5]
    assert not_det_row["children"][1]["text"] == "(-)"
    assert not_det_row["children"][2]["attrs"]["data-status"] == "not_determined"
    assert "Non determinato" in not_det_row["children"][2]["text"]
    assert not_det_row["children"][2]["text"] != censor_row["children"][2]["text"]
    _assert_no_style_or_handlers(result["figure"])
    _assert_no_style_or_handlers(result["table"])


def test_y_scale_handles_negative_and_all_equal_values(tmp_path):
    result = _run_node(
        tmp_path,
        """
        const negative = charts.buildLineChartModel([
          { t: "2024-01-01", value: -5 },
          { t: "2024-01-02", value: 3 },
        ], { connect: true });
        const allEqual = charts.buildLineChartModel([
          { t: "2024-01-01", value: 7 },
          { t: "2024-01-02", value: 7 },
          { t: "2024-01-03", value: 7 },
          { t: "2024-01-04", value: 7 },
        ]);
        const allEqualNegative = charts.buildLineChartModel([
          { t: "2024-01-01", value: -2 },
          { t: "2024-01-02", value: -2 },
        ], { connect: true });
        process.stdout.write(JSON.stringify({
          negative: {
            yMin: negative.yMin,
            yMax: negative.yMax,
            points: negative.points,
            top: negative.plot.top,
            bottom: negative.plot.bottom,
          },
          allEqual: { yMin: allEqual.yMin, yMax: allEqual.yMax, points: allEqual.points },
          allEqualNegative: {
            yMin: allEqualNegative.yMin,
            yMax: allEqualNegative.yMax,
            points: allEqualNegative.points,
          },
        }));
        """,
    )
    neg = result["negative"]
    assert neg["yMin"] < 0
    assert neg["yMax"] >= 3
    assert neg["points"][0]["y"] > neg["points"][1]["y"]
    assert neg["top"] <= neg["points"][1]["y"] <= neg["bottom"]
    assert neg["top"] <= neg["points"][0]["y"] <= neg["bottom"]
    eq = result["allEqual"]
    assert eq["yMax"] > eq["yMin"]
    assert all(p["y"] == eq["points"][0]["y"] for p in eq["points"])
    assert all(p["y"] is not None for p in eq["points"])
    eqn = result["allEqualNegative"]
    assert eqn["yMin"] < eqn["yMax"]
    assert all(p["y"] is not None for p in eqn["points"])


def test_figure_and_table_accessibility_and_no_inline_style(tmp_path):
    samples = [
        {"t": "2024-01-01T12:00:00", "value": 1.5, "raw": "1.5", "status": "numeric"},
        {"t": "2024-01-02T12:00:00", "value": 2.0, "variant": "warn", "raw": "2.0", "status": "numeric"},
        {"t": "2024-01-03T12:00:00", "value": None, "raw": "(-)", "status": "missing"},
        {"t": "2024-01-04T12:00:00", "value": 2.5, "raw": "2.5", "variant": "selected", "status": "numeric"},
    ]
    result = _run_node(
        tmp_path,
        """
        const figure = charts.buildLineChartFigure(input.samples, {
          title: "Titolo accessibile",
          ariaLabel: "Etichetta grafico",
          caption: "Didascalia del grafico",
          unit: "mg/kg",
          connect: true,
        });
        const table = charts.buildChartDataTable(input.samples, {
          caption: "Tabella accessibile",
          unit: "mg/kg",
        });
        process.stdout.write(JSON.stringify({ figure: dump(figure), table: dump(table) }));
        """,
        {"samples": samples},
    )
    figure = result["figure"]
    assert figure["tag"] == "figure"
    assert "chart-figure" in figure["attrs"]["class"].split()
    svg = _all_nodes(figure, tag="svg")[0]
    assert "chart-svg" in svg["attrs"]["class"].split()
    assert svg["attrs"]["role"] == "img"
    assert svg["attrs"]["aria-label"] == "Etichetta grafico"
    assert svg["attrs"]["viewBox"].startswith("0 0 ")
    assert any(c["tag"] == "title" and c["ownText"] == "Titolo accessibile" for c in svg["children"])
    assert any(c["tag"] == "desc" and c["ownText"] == "Didascalia del grafico" for c in svg["children"])
    caption = _all_nodes(figure, tag="figcaption")[0]
    assert "chart-caption" in caption["attrs"]["class"].split()
    assert caption["ownText"] == "Didascalia del grafico"
    unit_labels = [n for n in _walk(svg) if n.get("tag") == "text" and "mg/kg" in n.get("ownText", "")]
    assert unit_labels
    warn_dots = [
        n for n in _walk(svg)
        if n.get("tag") == "circle" and "chart-dot--warn" in n.get("attrs", {}).get("class", "").split()
    ]
    assert len(warn_dots) == 1
    assert warn_dots[0]["attrs"]["data-kind"] == "warn"
    assert "flag della fonte" in warn_dots[0]["attrs"]["aria-label"]
    selected = [
        n for n in _walk(svg)
        if n.get("tag") == "circle" and "chart-dot--selected" in n.get("attrs", {}).get("class", "").split()
    ]
    assert len(selected) == 1
    assert selected[0]["attrs"]["data-kind"] == "numeric"
    assert selected[0]["attrs"]["tabindex"] == "0"

    table = result["table"]
    assert table["tag"] == "div"
    assert "chart-table-wrap" in table["attrs"]["class"].split()
    table_node = _all_nodes(table, tag="table")[0]
    assert "data-table" in table_node["attrs"]["class"].split()
    table_caption = _all_nodes(table_node, tag="caption")[0]
    assert table_caption["ownText"] == "Tabella accessibile"
    headers = _all_nodes(table_node, tag="th")
    assert len(headers) == 4
    assert all(h["attrs"].get("scope") == "col" for h in headers)
    tbody = _all_nodes(table_node, tag="tbody")[0]
    assert len(tbody["children"]) == len(samples)
    # Warn numeric: distinct status/qualifier, still a reported numeric value.
    assert tbody["children"][1]["children"][2]["attrs"]["data-status"] == "warn"
    assert "flag della fonte" in tbody["children"][1]["children"][2]["text"]
    assert "2" in tbody["children"][1]["children"][3]["text"]
    # Missing value: preserved as missing, never zero.
    assert tbody["children"][2]["children"][2]["attrs"]["data-status"] == "missing"
    assert "Nessun valore numerico" in tbody["children"][2]["children"][3]["text"]
    _assert_no_style_or_handlers(figure)
    _assert_no_style_or_handlers(table)


# ---------------------------------------------------------------------------
# content.js glossary, lookup and discovery metadata
# ---------------------------------------------------------------------------


def test_content_substances_glossary_lookup_and_limits(tmp_path):
    result = _run_node(
        tmp_path,
        """
        const s = content.SUBSTANCES;
        const lookups = {};
        for (const q of [
          "PM2.5", "pm2,5", "NO₂", "NO2", "Somma di 4 PFAS", "PFOA",
          "Arsenico", "arsenico", "Pesticidi", "Glifosate", "gas", "sconosciuto",
        ]) {
          const hit = content.getSubstanceInfo(q);
          lookups[q] = hit ? hit.id : null;
        }
        process.stdout.write(JSON.stringify({
          keys: Object.keys(s),
          entries: s,
          lookups: lookups,
          discovery: content.DISCOVERY,
          discoveryDisabled: content.DISCOVERY.disabled ? content.DISCOVERY.disabled.id : null,
          limits: content.LIMITS,
          intro: content.GLOSSARY_INTRO,
          sources: content.GLOSSARY_SOURCES,
        }));
        """,
    )
    required = {"pm25", "pm10", "no2", "pfas", "arsenico", "piombo", "mercurio", "pesticidi"}
    assert required.issubset(set(result["keys"]))
    for key in required:
        entry = result["entries"][key]
        assert entry["id"] == key
        assert entry["label"]
        assert isinstance(entry["aliases"], list) and entry["aliases"]
        for field in ("what", "where", "measurement", "source"):
            assert isinstance(entry[field], str) and entry[field].strip()
        for field in ("canConclude", "cannotConclude"):
            assert isinstance(entry[field], list) and entry[field]
        cannot = " ".join(entry["cannotConclude"]).lower()
        assert "esposizione" in cannot
        assert "salute" in cannot
        # No numeric unit claims or thresholds in glossary wording.
        combined = " ".join(
            [entry["what"], entry["where"], entry["measurement"], " ".join(entry["canConclude"]), " ".join(entry["cannotConclude"])]
        )
        assert not re.search(r"\d+(?:[.,]\d+)?\s*(?:µg|ug|mg|ng)\s*/\s*(?:m³|m3|kg|L)", combined)

    assert result["lookups"] == {
        "PM2.5": "pm25",
        "pm2,5": "pm25",
        "NO₂": "no2",
        "NO2": "no2",
        "Somma di 4 PFAS": "pfas",
        "PFOA": "pfas",
        "Arsenico": "arsenico",
        "arsenico": "arsenico",
        "Pesticidi": "pesticidi",
        "Glifosate": "pesticidi",
        "gas": None,
        "sconosciuto": None,
    }

    discovery = result["discovery"]
    assert discovery["pfas"]["question"] == "Dove sono stati effettuati i campionamenti dei PFAS?"
    assert discovery["pfas"]["coverage"] == "Solo Veneto · 1.373 punti di campionamento"
    assert discovery["pfas"]["period"] == "2013–2026"
    assert discovery["pm10"]["question"] == "Come sono cambiate le concentrazioni di PM10?"
    assert discovery["pm10"]["coverage"] == "Friuli-Venezia Giulia · stazioni ARPA FVG"
    assert discovery["pm10"]["period"] == "2005–2026"
    assert "nessuna media tra stazioni" in discovery["pm10"]["context"]
    assert discovery["siti"]["coverage"] == "Italia · 17.545 record di procedura (non siti unici)"
    assert discovery["siti"]["period"] == "2024"
    assert discovery["suolo"]["coverage"] == "Italia · comuni ISTAT 2026-01-01"
    assert discovery["suolo"]["period"] == "2025"
    assert discovery["potabile"]["coverage"] == "Solo Puglia · 229 comuni · 2023"
    assert discovery["potabile"]["period"] == "2023"
    assert "non tasso di conformità" in discovery["potabile"]["context"]
    assert discovery["eea"]["coverage"] == "Italia · 632 stazioni (posizione provvisoria)"
    assert discovery["eea"]["period"] == "gennaio 2024"
    assert discovery["eea"]["selectors"]["param"] == "no2"
    assert discovery["eea"]["selectors"]["time"] == "2024-01-15T12:00:00"
    assert discovery["eea"]["target"]["layer"] == "aria-eea"
    assert discovery["emissioni"]["disabled"] is True
    assert discovery["emissioni"]["label"] == "Emissioni industriali — non disponibili"
    assert result["discoveryDisabled"] == "emissioni"
    for key in ("pfas", "pm10", "siti", "suolo", "potabile", "eea"):
        entry = discovery[key]
        assert entry["category"] and entry["layer"]
        assert isinstance(entry["selectors"], dict)
        assert isinstance(entry["question"], str) and entry["question"]
        assert isinstance(entry["coverage"], str) and entry["coverage"]
        assert isinstance(entry["period"], str) and entry["period"]
        assert isinstance(entry["context"], str) and entry["context"]

    limits = result["limits"]
    for key in ("eea", "fvg", "water", "mosaico", "soil", "food", "potabile"):
        block = limits[key]
        assert isinstance(block["canConclude"], list) and block["canConclude"]
        assert isinstance(block["cannotConclude"], list) and block["cannotConclude"]
        joined = " ".join(block["cannotConclude"]).lower()
        assert "salute" in joined or "esposizione" in joined or "rischio" in joined

    assert "non sono una valutazione sanitaria" in result["intro"].lower()
    assert "decisioni metodologiche" in result["intro"]
    assert result["sources"]
    for source in result["sources"]:
        assert source["organization"]
        assert source["publication"]
        assert isinstance(source["year"], int)
        assert source["citation"]
        assert "http" not in json.dumps(source)


def test_content_discovery_text_has_no_external_urls():
    text = CONTENT_PATH.read_text(encoding="utf-8")
    assert not re.search(r"https?://", text)
    assert "Emissioni industriali — non disponibili" in text
    assert "17.545 record di procedura (non siti unici)" in text
    assert "2013–2026" in text


def test_figure_aria_mode_matches_scatter_and_censor_limit_fallback(tmp_path):
    # Irregular 10-point series auto-selects scatter; a caller aria-label that
    # claims "a linee" must be corrected to the actual modality.
    irregular = [
        {"t": "2024-01-01", "value": 1.0, "raw": "1.0", "status": "numeric"},
        {"t": "2024-01-03", "value": 1.2, "raw": "1.2", "status": "numeric"},
        {"t": "2024-01-04", "value": 1.4, "raw": "1.4", "status": "numeric"},
        {"t": "2024-02-20", "value": 0.5, "raw": "< 0.5", "variant": "censor", "status": "below_loq"},
        {"t": "2024-06-10", "value": 2.0, "raw": "2.0", "status": "numeric"},
        {"t": "2024-06-11", "value": 2.1, "raw": "2.1", "status": "numeric"},
        {"t": "2024-12-30", "value": 2.4, "raw": "2.4", "status": "numeric"},
        {"t": "2025-03-01", "value": 2.8, "raw": "2.8", "status": "numeric"},
        {"t": "2025-09-15", "value": 3.1, "raw": "3.1", "status": "numeric"},
        {"t": "2026-01-01", "value": 3.4, "raw": "3.4", "status": "numeric"},
    ]
    result = _run_node(
        tmp_path,
        """
        const model = charts.buildLineChartModel(input.samples, { connect: false });
        const figure = charts.buildLineChartFigure(input.samples, {
          ariaLabel: "Grafico a linee dei valori grezzi",
          title: "Valori grezzi",
          caption: "Punti non collegati",
          connect: false,
        });
        const figureDump = dump(figure);
        const nodes = [];
        (function walk(n) {
          if (!n) return;
          nodes.push(n);
          (n.children || []).forEach(walk);
        })(figureDump);
        process.stdout.write(JSON.stringify({
          mode: model.mode,
          points: model.points.map(p => ({ kind: p.kind, value: p.value, censorY: p.censorY })),
          figureMode: figureDump.attrs["data-chart-mode"],
          svgAria: nodes.find(n => n.tag === "svg").attrs["aria-label"],
          censorDots: nodes.filter(n => n.tag === "circle" && String(n.attrs.class || "").includes("chart-dot--censor")).length,
        }));
        """,
        {"samples": irregular},
    )
    assert result["mode"] == "scatter"
    assert result["figureMode"] == "scatter"
    assert "a linee" not in result["svgAria"].lower()
    assert "dispersione" in result["svgAria"].lower()
    censor = [p for p in result["points"] if p["kind"] == "censor"]
    assert len(censor) == 1
    assert censor[0]["value"] is None and censor[0]["censorY"] == 0.5
    assert result["censorDots"] == 1
