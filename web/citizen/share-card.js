"use strict";

/* CosaCiCirconda.it — downloadable local share card.
   Draws a 1200×675 canvas preview with the map snapshot (or a neutral
   cartographic fallback), map attribution and geographic plate, the primary
   environmental observation, source and the methodological/uncertainty
   qualification. No external requests. */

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
  const DEFAULT_MAP_ATTRIBUTION = "© OpenStreetMap contributors · Protomaps · Natural Earth (pubblico dominio)";
  const DEFAULT_CAVEAT = "Dati dichiarati dalle fonti; nessuna valutazione di rischio.";
  const BRAND_SYMBOL_SRC = "assets/cosacicirconda-symbol.png";

  function symbolImageUsable(image) {
    if (!image) return false;
    const naturalWidth = Number(image.naturalWidth) || 0;
    const naturalHeight = Number(image.naturalHeight) || 0;
    if (naturalWidth <= 0 || naturalHeight <= 0) return false;
    if (typeof image.complete === "boolean" && !image.complete) return false;
    return true;
  }

  const BRAND_SYMBOL_STATE = (function () {
    if (typeof Image === "undefined") {
      return { image: null, promise: Promise.resolve(false) };
    }
    let image;
    try {
      image = new Image();
    } catch (err) {
      return { image: null, promise: Promise.resolve(false) };
    }
    let resolveReady = null;
    const promise = new Promise(function (resolve) {
      resolveReady = resolve;
    });
    let settled = false;
    function finish(value) {
      if (settled) return;
      settled = true;
      resolveReady(!!value);
    }
    function handleLoad() {
      finish(symbolImageUsable(image));
    }
    function handleError() {
      finish(false);
    }
    try {
      if (typeof image.addEventListener === "function") {
        image.addEventListener("load", handleLoad);
        image.addEventListener("error", handleError);
      }
    } catch (err) {
      // Fall back to onload/onerror handlers below.
    }
    image.onload = handleLoad;
    image.onerror = handleError;
    try {
      image.src = BRAND_SYMBOL_SRC;
    } catch (err) {
      finish(false);
    }
    if (image.complete) {
      handleLoad();
    }
    return { image: image, promise: promise };
  })();

  const BRAND_SYMBOL_IMAGE = BRAND_SYMBOL_STATE.image;
  const BRAND_SYMBOL_READY_PROMISE = BRAND_SYMBOL_STATE.promise;

  const BODY_PROFILES = [
    {
      kickerSize: 11,
      kickerLine: 14,
      titleSize: 30,
      titleLine: 32,
      valueSize: 46,
      valueLine: 48,
      locationSize: 15.5,
      locationLine: 19,
      parameterSize: 13,
      parameterLine: 16,
      sourceSize: 12,
      sourceLine: 15,
      qualificationSize: 11.5,
      qualificationLine: 14,
      gaps: { kicker: 0, title: 6, value: 5, location: 4, parameter: 3, source: 3, qualification: 3 },
    },
    {
      kickerSize: 10.5,
      kickerLine: 13,
      titleSize: 29,
      titleLine: 31,
      valueSize: 45,
      valueLine: 46,
      locationSize: 15,
      locationLine: 18,
      parameterSize: 13,
      parameterLine: 15,
      sourceSize: 12,
      sourceLine: 14,
      qualificationSize: 11.5,
      qualificationLine: 13.5,
      gaps: { kicker: 0, title: 4, value: 4, location: 3, parameter: 2, source: 2, qualification: 2 },
    },
    {
      kickerSize: 10.5,
      kickerLine: 11,
      titleSize: 28,
      titleLine: 28,
      valueSize: 44,
      valueLine: 42,
      locationSize: 15,
      locationLine: 16,
      parameterSize: 13,
      parameterLine: 14,
      sourceSize: 12,
      sourceLine: 13,
      qualificationSize: 11.5,
      qualificationLine: 12.5,
      gaps: { kicker: 0, title: 2, value: 2, location: 1, parameter: 1, source: 1, qualification: 1 },
    },
  ];

  function cleanText(value, fallback) {
    const raw = value === null || value === undefined ? "" : String(value).trim();
    if (!raw) return fallback === undefined ? "" : String(fallback);
    return raw;
  }

  function buildCardModel(input) {
    const src = input && typeof input === "object" ? input : {};
    const caveat = cleanText(src.caveat, DEFAULT_CAVEAT);
    const uncertainty = cleanText(src.uncertainty, "");
    const legacyQualification = uncertainty ? caveat + " " + uncertainty : caveat;
    const value = cleanText(src.value, "") || cleanText(src.metric, "");
    const location = cleanText(src.location, "");
    const model = {
      title: cleanText(src.title, "CosaCiCirconda.it"),
      subtitle: cleanText(src.subtitle, ""),
      kicker: cleanText(src.kicker, ""),
      value: value,
      metric: value,
      location: location,
      dateLine: cleanText(src.dateLine, ""),
      parameter: cleanText(src.parameter, ""),
      selectors: cleanText(src.selectors, ""),
      layerLabel: cleanText(src.layerLabel, "—"),
      period: cleanText(src.period, "—"),
      source: cleanText(src.source, "—"),
      qualification: cleanText(src.qualification, "") || legacyQualification,
      caveat: caveat,
      uncertainty: uncertainty,
      secondaryMeta: cleanText(src.secondaryMeta, ""),
      mapAttribution: cleanText(src.mapAttribution, DEFAULT_MAP_ATTRIBUTION),
      mapLocationLabel: cleanText(src.mapLocationLabel, location),
      internalBadge: cleanText(src.internalBadge, "Dati interni di prova — non pubblicabili"),
      localNote: cleanText(src.localNote, "Anteprima locale — non pubblicabile"),
      mapCanvas: src.mapCanvas || null,
      fallbackCanvas: src.fallbackCanvas || null,
      palette: src.palette && typeof src.palette === "object" ? src.palette : null,
    };
    return model;
  }

  function setFont(ctx, weight, size, family) {
    let fam;
    if (family === "display") fam = "Newsreader, Georgia, serif";
    else if (family === "mono") fam = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    else fam = "Manrope, system-ui, sans-serif";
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

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const radius = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath();
    if (typeof ctx.arcTo === "function") {
      ctx.moveTo(x + radius, y);
      ctx.arcTo(x + w, y, x + w, y + h, radius);
      ctx.arcTo(x + w, y + h, x, y + h, radius);
      ctx.arcTo(x, y + h, x, y, radius);
      ctx.arcTo(x, y, x + w, y, radius);
    } else {
      ctx.moveTo(x, y);
      ctx.lineTo(x + w, y);
      ctx.lineTo(x + w, y + h);
      ctx.lineTo(x, y + h);
    }
    ctx.closePath();
  }

  function drawMapFade(ctx) {
    const fade = ctx.createLinearGradient(0, MAP_H - 70, 0, MAP_H);
    fade.addColorStop(0, "rgba(15, 53, 43, 0)");
    fade.addColorStop(1, "rgba(15, 53, 43, 0.92)");
    ctx.fillStyle = fade;
    ctx.fillRect(0, MAP_H - 70, CARD_W, 70);
  }

  function drawMapAttribution(ctx, text) {
    const raw = cleanText(text, "");
    if (!raw) return;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    setFont(ctx, 600, 11);
    const maxW = 620;
    const lines = wrapLines(ctx, raw, maxW, 2);
    if (!lines.length) {
      ctx.restore();
      return;
    }
    let textW = 0;
    for (let i = 0; i < lines.length; i++) {
      const w = ctx.measureText(lines[i]).width;
      if (w > textW) textW = w;
    }
    const padX = 7;
    const padY = 4;
    const lineH = 13;
    const boxW = Math.min(maxW, Math.ceil(textW)) + padX * 2;
    const boxH = lines.length * lineH + padY * 2;
    const boxX = CARD_W - 20 - boxW;
    const boxY = MAP_H - 14 - boxH;
    ctx.fillStyle = "rgba(8, 30, 24, 0.72)";
    drawRoundedRect(ctx, boxX, boxY, boxW, boxH, 6);
    ctx.fill();
    ctx.fillStyle = "#fffdf8";
    ctx.shadowColor = "rgba(0, 0, 0, 0.6)";
    ctx.shadowBlur = 3;
    ctx.shadowOffsetY = 1;
    for (let j = 0; j < lines.length; j++) {
      ctx.fillText(lines[j], boxX + padX, boxY + padY + lineH / 2 + j * lineH, maxW);
    }
    ctx.restore();
  }

  function drawMapLocationPlate(ctx, label) {
    const raw = cleanText(label, "");
    if (!raw) return;
    ctx.save();
    setFont(ctx, 700, 15);
    const maxTextW = 416;
    const lines = wrapLines(ctx, raw, maxTextW, 1);
    if (!lines.length) {
      ctx.restore();
      return;
    }
    const text = lines[0];
    const textW = Math.min(maxTextW, ctx.measureText(text).width);
    const padX = 12;
    const plateW = Math.ceil(textW) + padX * 2;
    const plateH = 32;
    const plateX = 20;
    const plateY = MAP_H - 14 - plateH;
    ctx.fillStyle = "rgba(8, 30, 24, 0.84)";
    drawRoundedRect(ctx, plateX, plateY, plateW, plateH, 8);
    ctx.fill();
    ctx.strokeStyle = "rgba(255, 253, 248, 0.28)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = "#fffdf8";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillText(text, plateX + padX, plateY + plateH / 2 + 0.5, maxTextW);
    ctx.restore();
  }

  function drawMapOverlays(ctx, model) {
    drawMapLocationPlate(ctx, model.mapLocationLabel);
    drawMapAttribution(ctx, model.mapAttribution);
  }

  function drawMapSnapshot(ctx, model) {
    let drawn = false;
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
        drawn = true;
      } catch (err) {
        drawn = false;
      }
    }
    if (!drawn) drawFallbackMap(ctx, model.palette);
    drawMapFade(ctx);
    drawMapOverlays(ctx, model);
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

  function setCanvasSymbolDrawn(canvas, value) {
    try {
      canvas.__brandSymbolDrawn = !!value;
    } catch (err) {
      // Ignore non-extensible canvas objects.
    }
  }

  function drawBrandSymbol(ctx, x, y, size) {
    const image = BRAND_SYMBOL_IMAGE;
    if (!symbolImageUsable(image)) return false;
    const naturalWidth = Number(image.naturalWidth) || 0;
    const naturalHeight = Number(image.naturalHeight) || 0;
    const scale = Math.min(size / naturalWidth, size / naturalHeight);
    const drawWidth = naturalWidth * scale;
    const drawHeight = naturalHeight * scale;
    const drawX = x + (size - drawWidth) / 2;
    const drawY = y + (size - drawHeight) / 2;
    try {
      ctx.drawImage(image, drawX, drawY, drawWidth, drawHeight);
      return true;
    } catch (err) {
      return false;
    }
  }

  function sourceDisplayText(source) {
    const text = cleanText(source, "");
    if (!text) return "";
    if (/^fonte\b/i.test(text)) return text;
    return "Fonte: " + text;
  }

  function resolveSecondaryMeta(model) {
    if (model.secondaryMeta) return model.secondaryMeta;
    const bits = [];
    if (model.layerLabel && model.layerLabel !== "—") bits.push("Livello: " + model.layerLabel);
    if (model.period && model.period !== "—") bits.push("Periodo: " + model.period);
    if (model.selectors) bits.push(model.selectors);
    if (model.subtitle) bits.push(model.subtitle);
    return bits.join(" · ");
  }

  function buildBodySections(ctx, model, profile, padX, maxW) {
    const out = [];
    function push(kind, text, opts) {
      const raw = cleanText(text, "");
      if (!raw) return;
      setFont(ctx, opts.weight, opts.size, opts.family);
      const width = opts.width || maxW;
      const lines = wrapLines(ctx, raw, width, opts.maxLines);
      if (!lines.length) return;
      out.push({
        kind: kind,
        lines: lines,
        weight: opts.weight,
        size: opts.size,
        family: opts.family,
        lineHeight: opts.lineHeight,
        color: opts.color,
        x: opts.x !== undefined ? opts.x : padX,
        width: width,
        gapBefore: opts.gapBefore || 0,
        barX: opts.barX,
      });
    }
    push("kicker", model.kicker ? model.kicker.toUpperCase() : "", {
      weight: 800,
      size: profile.kickerSize,
      family: "sans",
      lineHeight: profile.kickerLine,
      color: CARD_ACCENT,
      maxLines: 1,
      gapBefore: profile.gaps.kicker,
    });
    push("title", model.title, {
      weight: 650,
      size: profile.titleSize,
      family: "display",
      lineHeight: profile.titleLine,
      color: CARD_INK,
      maxLines: 2,
      gapBefore: profile.gaps.title,
    });
    push("value", model.value, {
      weight: 600,
      size: profile.valueSize,
      family: "display",
      lineHeight: profile.valueLine,
      color: CARD_METRIC,
      maxLines: 2,
      gapBefore: profile.gaps.value,
      x: padX + 18,
      width: maxW - 18,
      barX: padX,
    });
    const locationText = [model.location, model.dateLine]
      .filter(function (part) {
        return !!part;
      })
      .join(" · ");
    push("location", locationText, {
      weight: 700,
      size: profile.locationSize,
      family: "sans",
      lineHeight: profile.locationLine,
      color: CARD_INK,
      maxLines: 1,
      gapBefore: profile.gaps.location,
    });
    push("parameter", model.parameter, {
      weight: 600,
      size: profile.parameterSize,
      family: "sans",
      lineHeight: profile.parameterLine,
      color: CARD_MUTED,
      maxLines: 2,
      gapBefore: profile.gaps.parameter,
    });
    push("source", sourceDisplayText(model.source), {
      weight: 600,
      size: profile.sourceSize,
      family: "sans",
      lineHeight: profile.sourceLine,
      color: CARD_MUTED,
      maxLines: 2,
      gapBefore: profile.gaps.source,
    });
    push("qualification", model.qualification, {
      weight: 600,
      size: profile.qualificationSize,
      family: "sans",
      lineHeight: profile.qualificationLine,
      color: CARD_MUTED,
      maxLines: 3,
      gapBefore: profile.gaps.qualification,
    });
    return out;
  }

  function measureBodySections(sections) {
    let total = 0;
    for (let i = 0; i < sections.length; i++) {
      if (i > 0) total += sections[i].gapBefore;
      total += sections[i].lines.length * sections[i].lineHeight;
    }
    return total;
  }

  function drawShareCard(canvas, model) {
    if (!canvas || !canvas.getContext) return canvas;
    const card = buildCardModel(model);
    canvas.width = CARD_W;
    canvas.height = CARD_H;
    setCanvasSymbolDrawn(canvas, false);
    const ctx = canvas.getContext("2d");
    if (!ctx) return canvas;
    ctx.clearRect(0, 0, CARD_W, CARD_H);

    drawMapSnapshot(ctx, card);

    const bodyY = MAP_H;
    const bodyH = CARD_H - MAP_H;
    const bg = ctx.createLinearGradient(0, bodyY, CARD_W, CARD_H);
    bg.addColorStop(0, CARD_BG_2);
    bg.addColorStop(1, CARD_BG);
    ctx.fillStyle = bg;
    ctx.fillRect(0, bodyY, CARD_W, bodyH);

    const padX = 42;
    const maxW = CARD_W - padX * 2;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";

    const topY = bodyY + 28;
    const symbolDrawn = drawBrandSymbol(ctx, padX, topY - 18, 36);
    setCanvasSymbolDrawn(canvas, symbolDrawn);
    ctx.fillStyle = CARD_INK;
    setFont(ctx, 600, 20, "display");
    ctx.fillText("CosaCiCirconda", padX + 48, topY);
    const brandWidth = ctx.measureText("CosaCiCirconda").width;
    ctx.fillStyle = CARD_ACCENT;
    ctx.fillText(".it", padX + 48 + brandWidth, topY);
    ctx.fillStyle = CARD_MUTED;
    setFont(ctx, 600, 10.5, "mono");
    ctx.textAlign = "right";
    ctx.fillText("Powered by Environmental Data Hub", CARD_W - padX, topY, Math.min(360, maxW * 0.5));
    ctx.textAlign = "left";

    const footerText = card.internalBadge + " · " + card.localNote;
    const footerY = CARD_H - 20;
    const secondaryText = resolveSecondaryMeta(card);
    let secondaryLines = [];
    let secondaryY = footerY;
    let contentBottom = footerY - 14;
    if (secondaryText) {
      setFont(ctx, 800, 12);
      const footerW = ctx.measureText(footerText).width;
      setFont(ctx, 600, 10, "mono");
      const secW = ctx.measureText(secondaryText).width;
      if (footerW + 24 + secW <= maxW) {
        secondaryLines = [secondaryText];
        secondaryY = footerY;
      } else {
        setFont(ctx, 600, 10, "mono");
        secondaryLines = wrapLines(ctx, secondaryText, maxW, 1);
        secondaryY = footerY - 17;
        contentBottom = secondaryY - 12;
      }
    }

    const contentTop = bodyY + 52;
    const available = contentBottom - contentTop;
    let sections = [];
    for (let i = 0; i < BODY_PROFILES.length; i++) {
      sections = buildBodySections(ctx, card, BODY_PROFILES[i], padX, maxW);
      if (measureBodySections(sections) <= available) break;
    }
    const sectionGaps = Math.max(0, sections.length - 1);
    const spare = available - measureBodySections(sections);
    const gapBonus = sectionGaps > 0 && spare > 0 ? Math.min(12, Math.floor(spare / sectionGaps)) : 0;

    let cursor = contentTop;
    for (let i = 0; i < sections.length; i++) {
      const sec = sections[i];
      if (i > 0) cursor += sec.gapBefore + gapBonus;
      const blockH = sec.lines.length * sec.lineHeight;
      if (sec.barX !== undefined) {
        const barH = Math.max(24, Math.min(blockH - 10, 50));
        const barY = cursor + (blockH - barH) / 2;
        ctx.fillStyle = CARD_ACCENT;
        drawRoundedRect(ctx, sec.barX, barY, 5, barH, 2.5);
        ctx.fill();
      }
      ctx.fillStyle = sec.color;
      setFont(ctx, sec.weight, sec.size, sec.family);
      for (let j = 0; j < sec.lines.length; j++) {
        const lineY = cursor + sec.lineHeight * j + sec.lineHeight / 2;
        ctx.fillText(sec.lines[j], sec.x, lineY, sec.width);
      }
      cursor += blockH;
    }

    ctx.fillStyle = CARD_ACCENT;
    setFont(ctx, 800, 12);
    ctx.textAlign = "left";
    ctx.fillText(footerText, padX, footerY, maxW);
    if (secondaryLines.length) {
      ctx.fillStyle = CARD_MUTED;
      setFont(ctx, 600, 10, "mono");
      ctx.textAlign = "right";
      for (let k = 0; k < secondaryLines.length; k++) {
        const lineY = secondaryY + (k - (secondaryLines.length - 1)) * 12;
        ctx.fillText(secondaryLines[k], CARD_W - padX, lineY, maxW);
      }
      ctx.textAlign = "left";
    }
    ctx.restore();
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
    const symbolDrawn = !!(canvas && canvas.__brandSymbolDrawn === true);
    return { canvas: canvas, model: model, dataUrl: dataUrl, symbolDrawn: symbolDrawn };
  }

  function downloadDataUrl(dataUrl, filename) {
    if (!dataUrl) return false;
    try {
      const link = document.createElement("a");
      link.href = dataUrl;
      link.setAttribute("download", filename || "cosacicirconda-anteprima.png");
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
    whenSymbolReady: function () { return BRAND_SYMBOL_READY_PROMISE; },
  };
})();
