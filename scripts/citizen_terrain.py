#!/usr/bin/env python3
"""Prepare the pale Europe terrain image used by the local Terra Italia basemap.

Reads the public-domain Natural Earth 1:50m shaded-relief raster
(``NE1_50M_SR_W.tif``, 10800×5400, geographic WGS84, 0.0333°/px), crops it to
the basemap bounds ``[-15, 27, 41, 66]`` (lon/lat), desaturates/blends it
toward a pale neutral tint, and warps it from equirectangular (linear in
latitude) to Web Mercator (EPSG:3857) rows, because MapLibre image sources
stretch the image linearly in the map's Web Mercator projection.

The generated ``terrain.jpg`` (1680×1820, EPSG:3857 over the same lon/lat
bounds) is pinned next to the Natural Earth source files in
``ws3-review/citizen/basemap-source/``; ``edh.citizen_basemap`` copies and
hashes it. It never runs at serving time.

This script is a build-time operator helper requiring Pillow and NumPy.
Usage:
    python3 scripts/citizen_terrain.py SOURCE_TIF OUTPUT_JPG
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

BOUNDS = (-15.0, 27.0, 41.0, 66.0)  # west, south, east, north
OUTPUT_WIDTH = 1680
OUTPUT_HEIGHT = 1820  # Web Mercator aspect for 56° lon × [27°, 66°] lat


def _mercator_y(lat_deg: float) -> float:
    return math.log(
        math.tan(math.pi / 4.0 + math.radians(lat_deg) / 2.0)
    )


def build_terrain(source_tif: Path, output_jpg: Path) -> tuple[int, int]:
    import numpy as np  # type: ignore
    from PIL import Image, ImageEnhance  # type: ignore

    Image.MAX_IMAGE_PIXELS = None
    image = Image.open(source_tif).convert("RGB")
    width, height = image.size
    west, south, east, north = BOUNDS
    # Exact integer pixel edges for the requested geographic bounds.
    x0 = round((west + 180.0) / 360.0 * width)
    x1 = round((east + 180.0) / 360.0 * width)
    y0 = round((90.0 - north) / 180.0 * height)
    y1 = round((90.0 - south) / 180.0 * height)
    crop = image.crop((x0, y0, x1, y1))
    pale = ImageEnhance.Color(crop).enhance(0.42)
    pale = ImageEnhance.Contrast(pale).enhance(0.92)
    pale = ImageEnhance.Brightness(pale).enhance(1.08)
    tint = Image.new("RGB", pale.size, (232, 239, 236))
    graded = Image.blend(pale, tint, 0.32)

    source_array = np.asarray(graded, dtype=np.float32)
    source_height, source_width = source_array.shape[:2]
    latitude_span = north - south
    degrees_per_row = latitude_span / source_height
    m_top = _mercator_y(north)
    m_bottom = _mercator_y(south)
    output = np.empty(
        (OUTPUT_HEIGHT, OUTPUT_WIDTH, 3), dtype=np.float32
    )
    for row in range(OUTPUT_HEIGHT):
        fraction = (row + 0.5) / OUTPUT_HEIGHT
        mercator = m_top - fraction * (m_top - m_bottom)
        latitude = math.degrees(
            2.0 * math.atan(math.exp(mercator)) - math.pi / 2.0
        )
        # Source pixel-center coordinate (row 0 center = north - 0.5 row).
        source_row = (north - latitude) / degrees_per_row - 0.5
        lower = int(math.floor(source_row))
        weight = source_row - lower
        lower = max(0, min(source_height - 1, lower))
        upper = max(0, min(source_height - 1, lower + 1))
        output[row] = (
            source_array[lower] * (1.0 - weight)
            + source_array[upper] * weight
        )
    result = Image.fromarray(
        np.clip(output + 0.5, 0, 255).astype(np.uint8), mode="RGB"
    )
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
