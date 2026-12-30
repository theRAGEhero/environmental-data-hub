"use strict";

/* Terra Italia — downloadable local share card.
   Draws a canvas preview with the map snapshot (when available) or a
   neutral cartographic fallback, the active observation, source and the
   methodological/uncertainty qualification. No external requests. */

(function () {
  const CARD_W = 1200;
  const CARD_H = 675;
  const MAP_H = 300;

  const CARD_BG = "#0f352b";
  const CARD_BG_2 = "#174638";
  const CARD_INK = "#fffdf8";
  const CARD_MUTED = "rgba(255, 253, 248, 0.78)";
  const CARD_ACCENT = "#f2b28d";
  const CARD_METRIC = "#ffe0b8";
  const CARD_LINE = "rgba(255, 255, 255, 0.16)";

  function cleanText(value, fallback) {
    const raw = value === null || value === undefined ? "" : String(value).trim();
    if (!raw) return fallback === undefined ? "" : String(fallback);
    return raw;
  }

  function buildCardModel(input) {
    const src = input && typeof input === "object" ? input : {};
    const model = {
      title: cleanText(src.title, "Terra Italia"),
      subtitle: cleanText(src.subtitle, ""),
      metric: cleanText(src.metric, ""),
      selectors: cleanText(src.selectors, ""),
      layerLabel: cleanText(src.layerLabel, "—"),
      period: cleanText(src.period, "—"),
      source: cleanText(src.source, "—"),
      caveat: cleanText(src.caveat, "Dati dichiarati dalle fonti; nessuna valutazione di rischio."),
      uncertainty: cleanText(src.uncertainty, ""),
      internalBadge: cleanText(src.internalBadge, "Dati interni di prova — non pubblicabili"),
      localNote: cleanText(src.localNote, "Anteprima locale — non pubblicabile"),
      mapCanvas: src.mapCanvas || null,
      fallbackCanvas: src.fallbackCanvas || null,
      palette: src.palette && typeof src.palette === "object" ? src.palette : null,
    };
    return model;
  }

  function setFont(ctx, weight, size, family) {
    const fam = family === "display" ? "Newsreader, Georgia, serif" : "Manrope, system-ui, sans-serif";
    ctx.font = String(weight) + " " + String(size) + "px " + fam;
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    const raw = String(text === null || text === undefined ? "" : text).replace(/\s+/g, " ").trim();
    if (!raw) return [];
    const words = raw.split(" ");
    const lines = [];
    let current = "";
    let i = 0;
    while (i < words.length) {
      const word = words[i];
      const candidate = current ? current + " " + word : word;
      if (ctx.measureText(candidate).width <= maxWidth) {
        current = candidate;
        i++;
        continue;
      }
      if (current) {
        lines.push(current);
        current = "";
        if (lines.length >= maxLines) break;
        continue;
      }
      // Single long word: hard-wrap it.
      let rest = word;
      while (rest.length > 1 && ctx.measureText(rest).width > maxWidth) {
        let cut = rest.length;
        while (cut > 1 && ctx.measureText(rest.slice(0, cut)).width > maxWidth) cut--;
        lines.push(rest.slice(0, cut));
        rest = rest.slice(cut);
        if (lines.length >= maxLines) break;
      }
      current = rest;
      i++;
    }
    if (current && lines.length < maxLines) lines.push(current);
    if (i < words.length && lines.length) {
      let last = lines[lines.length - 1];
      while (last.length > 1 && ctx.measureText(last + "…").width > maxWidth) last = last.slice(0, -1);
      lines[lines.length - 1] = last + "…";
    }
    return lines;
  }

  function drawLines(ctx, lines, x, y, lineHeight, maxWidth) {
    let cy = y;
    for (const line of lines) {
      ctx.fillText(line, x, cy, maxWidth);
      cy += lineHeight;
    }
    return cy;
  }

  function drawMapSnapshot(ctx, model) {
    const canvas = model.mapCanvas || model.fallbackCanvas;
    if (canvas && canvas.width > 0 && canvas.height > 0) {
      try {
        const srcRatio = canvas.width / canvas.height;
        const dstRatio = CARD_W / MAP_H;
        let sx = 0;
        let sy = 0;
        let sw = canvas.width;
        let sh = canvas.height;
        if (srcRatio > dstRatio) {
          sw = Math.round(canvas.height * dstRatio);
          sx = Math.round((canvas.width - sw) / 2);
        } else {
          sh = Math.round(canvas.width / dstRatio);
          sy = Math.round((canvas.height - sh) / 2);
        }
        ctx.drawImage(canvas, sx, sy, sw, sh, 0, 0, CARD_W, MAP_H);
        const fade = ctx.createLinearGradient(0, MAP_H - 70, 0, MAP_H);
        fade.addColorStop(0, "rgba(15, 53, 43, 0)");
        fade.addColorStop(1, "rgba(15, 53, 43, 0.92)");
        ctx.fillStyle = fade;
        ctx.fillRect(0, MAP_H - 70, CARD_W, 70);
        return;
      } catch (err) {
        /* fall through to neutral fallback */
      }
    }
    drawFallbackMap(ctx, model.palette);
  }

  function drawFallbackMap(ctx, palette) {
    const p = palette && typeof palette === "object" ? palette : {};
    const sea = p.sea ? String(p.sea) : "#d7e7e8";
    const water = p.water ? String(p.water) : "#b9d6d9";
    const land = p.land ? String(p.land) : "#f5f1e6";
    const ink = p.muted ? String(p.muted) : "#4d635c";
    const grad = ctx.createLinearGradient(0, 0, CARD_W, MAP_H);
    grad.addColorStop(0, sea);
    grad.addColorStop(1, water);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, CARD_W, MAP_H);
    ctx.strokeStyle = "rgba(255, 255, 255, 0.18)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= CARD_W; x += 80) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, MAP_H);
      ctx.stroke();
    }
    for (let y = 0; y <= MAP_H; y += 60) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(CARD_W, y);
      ctx.stroke();
    }
    ctx.fillStyle = land;
    ctx.beginPath();
    ctx.moveTo(120, 235);
    ctx.bezierCurveTo(240, 120, 380, 150, 470, 95);
    ctx.bezierCurveTo(590, 30, 700, 95, 820, 130);
    ctx.bezierCurveTo(960, 170, 1040, 190, 1080, 240);
    ctx.bezierCurveTo(930, 255, 780, 225, 640, 250);
    ctx.bezierCurveTo(500, 275, 330, 285, 120, 235);
    ctx.closePath();
    ctx.fill();
    ctx.globalAlpha = 0.35;
    ctx.strokeStyle = ink;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = CARD_ACCENT;
    ctx.beginPath();
    ctx.arc(940, 74, 26, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawBrand(ctx, x, y) {
    ctx.save();
    ctx.fillStyle = CARD_BG_2;
    ctx.beginPath();
    ctx.arc(x + 18, y + 18, 18, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = CARD_INK;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x + 18, y + 18, 18, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = CARD_ACCENT;
    ctx.beginPath();
    ctx.arc(x + 24, y + 12, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = CARD_INK;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x + 7, y + 23);
    ctx.bezierCurveTo(x + 13, y + 17, x + 18, y + 17, x + 23, y + 21);
    ctx.bezierCurveTo(x + 27, y + 24, x + 30, y + 22, x + 33, y + 19);
    ctx.stroke();
    ctx.restore();
  }

  function drawShareCard(canvas, model) {
    if (!canvas || !canvas.getContext) return canvas;
    canvas.width = CARD_W;
    canvas.height = CARD_H;
    const ctx = canvas.getContext("2d");
    if (!ctx) return canvas;
    ctx.clearRect(0, 0, CARD_W, CARD_H);

    drawMapSnapshot(ctx, model);

    const bodyY = MAP_H;
    const bodyH = CARD_H - MAP_H;
    const bg = ctx.createLinearGradient(0, bodyY, CARD_W, CARD_H);
    bg.addColorStop(0, CARD_BG_2);
    bg.addColorStop(1, CARD_BG);
    ctx.fillStyle = bg;
    ctx.fillRect(0, bodyY, CARD_W, bodyH);

    const padX = 42;
    const maxW = CARD_W - padX * 2;
    let y = bodyY + 34;

    drawBrand(ctx, padX, y - 20);
    ctx.fillStyle = CARD_INK;
    ctx.textBaseline = "alphabetic";
    setFont(ctx, 600, 20, "display");
    ctx.fillText("Terra Italia", padX + 48, y);
    ctx.fillStyle = CARD_ACCENT;
    setFont(ctx, 800, 11);
    ctx.fillText("ANTEPRIMA LOCALE · DATI INTERNI", padX + 166, y - 3);
    y += 34;

    ctx.fillStyle = CARD_INK;
    setFont(ctx, 650, 34, "display");
    const titleLines = wrapLines(ctx, model.title, maxW, 2);
    y = drawLines(ctx, titleLines, padX, y, 36, maxW);
    if (model.subtitle) {
      ctx.fillStyle = CARD_MUTED;
      setFont(ctx, 650, 15);
      const subLines = wrapLines(ctx, model.subtitle, maxW, 1);
      y = drawLines(ctx, subLines, padX, y + 2, 18, maxW);
    }
    y += 8;

    if (model.metric) {
      ctx.fillStyle = CARD_ACCENT;
      ctx.fillRect(padX, y - 14, 4, 22);
      ctx.fillStyle = CARD_METRIC;
      setFont(ctx, 600, 21, "display");
      const metricLines = wrapLines(ctx, model.metric, maxW - 14, 2);
      y = drawLines(ctx, metricLines, padX + 14, y, 23, maxW - 14);
    }

    if (model.selectors) {
      ctx.fillStyle = CARD_MUTED;
      setFont(ctx, 650, 12.5);
      const selLines = wrapLines(ctx, model.selectors, maxW, 1);
      y = drawLines(ctx, selLines, padX, y + 6, 16, maxW);
      y += 2;
    }

    ctx.strokeStyle = CARD_LINE;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padX, y + 4);
    ctx.lineTo(CARD_W - padX, y + 4);
    ctx.stroke();
    y += 22;

    setFont(ctx, 700, 12.5);
    const metaBits = [
      "Livello: " + model.layerLabel,
      "Periodo: " + model.period,
      "Fonte: " + model.source,
    ];
    ctx.fillStyle = CARD_INK;
    const metaLines = wrapLines(ctx, metaBits.join("  ·  "), maxW, 2);
    y = drawLines(ctx, metaLines, padX, y, 16, maxW);
    y += 5;

    setFont(ctx, 600, 12);
    ctx.fillStyle = CARD_MUTED;
    const caveatText = model.uncertainty ? model.caveat + " " + model.uncertainty : model.caveat;
    const caveatLines = wrapLines(ctx, caveatText, maxW, 3);
    y = drawLines(ctx, caveatLines, padX, y, 15, maxW);

    const footerY = CARD_H - 28;
    ctx.fillStyle = CARD_ACCENT;
    setFont(ctx, 800, 12.5);
    const footer = model.internalBadge + " · " + model.localNote;
    ctx.fillText(footer, padX, footerY, maxW);
    return canvas;
  }

  function renderShareCard(input) {
    const model = buildCardModel(input);
    const canvas = document.createElement("canvas");
    drawShareCard(canvas, model);
    let dataUrl = "";
    try {
      dataUrl = canvas.toDataURL("image/png");
    } catch (err) {
      dataUrl = "";
    }
    return { canvas: canvas, model: model, dataUrl: dataUrl };
  }

  function downloadDataUrl(dataUrl, filename) {
    if (!dataUrl) return false;
    try {
      const link = document.createElement("a");
      link.href = dataUrl;
      link.setAttribute("download", filename || "terra-italia-anteprima.png");
      link.setAttribute("rel", "noopener");
      link.className = "visually-hidden";
      document.body.appendChild(link);
      link.click();
      link.remove();
      return true;
    } catch (err) {
      return false;
    }
  }

  function downloadShareCard(input, filename) {
    const rendered = renderShareCard(input);
    if (!rendered.dataUrl) return false;
    return downloadDataUrl(rendered.dataUrl, filename);
  }

  window.TerraShareCard = {
    CARD_WIDTH: CARD_W,
    CARD_HEIGHT: CARD_H,
    buildCardModel: buildCardModel,
    drawShareCard: drawShareCard,
    renderShareCard: renderShareCard,
    downloadDataUrl: downloadDataUrl,
    downloadShareCard: downloadShareCard,
  };
})();
