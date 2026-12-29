#!/usr/bin/env python3
"""Prepare the pale Europe terrain image used by the local Terra Italia basemap.

Reads the public-domain Natural Earth 1:50m shaded-relief raster
(``NE1_50M_SR_W.tif``, 10800×5400, geographic WGS84, 0.0333°/px), crops it to
the basemap bounds ``[-15, 27, 41, 66]`` (lon/lat), desaturates and blends it
toward a pale neutral tint so that environmental layers keep contrast.

This script is a build-time operator helper (requires Pillow). The generated
``terrain.jpg`` is pinned next to the Natural Earth source files in
``ws3-review/citizen/basemap-source/``; ``edh.citizen_basemap`` copies and
hashes it. It never runs at serving time.

Usage:
    python3 scripts/citizen_terrain.py SOURCE_TIF OUTPUT_JPG
"""
from __future__ import annotations

import sys
from pathlib import Path

BOUNDS = (-15.0, 27.0, 41.0, 66.0)  # west, south, east, north


def build_terrain(source_tif: Path, output_jpg: Path) -> tuple[int, int]:
    from PIL import Image, ImageEnhance  # type: ignore

    Image.MAX_IMAGE_PIXELS = None
    image = Image.open(source_tif).convert("RGB")
    width, height = image.size
    west, south, east, north = BOUNDS
    x0 = int((west + 180.0) / 360.0 * width)
    x1 = int((east + 180.0) / 360.0 * width)
    y0 = int((90.0 - north) / 180.0 * height)
    y1 = int((90.0 - south) / 180.0 * height)
    crop = image.crop((x0, y0, x1, y1))
    pale = ImageEnhance.Color(crop).enhance(0.42)
    pale = ImageEnhance.Contrast(pale).enhance(0.92)
    pale = ImageEnhance.Brightness(pale).enhance(1.08)
    tint = Image.new("RGB", pale.size, (232, 239, 236))
    result = Image.blend(pale, tint, 0.32)
    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    result.save(output_jpg, quality=82, optimize=True, progressive=True)
    return result.size


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    size = build_terrain(Path(argv[1]), Path(argv[2]))
    print(f"wrote {argv[2]} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
