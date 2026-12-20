from __future__ import annotations

import base64
import io
import re
from pathlib import Path

from PIL import Image

SVG_PATH = Path("assets/openheimer-banner-transparent.svg")
BEIGE = (232, 216, 189)  # #E8D8BD — same beige as the rounded banner outline


def main() -> None:
    svg = SVG_PATH.read_text(encoding="utf-8")

    # Keep the original white artwork in the luminance mask so the existing
    # transparency and dot geometry remain exactly the same. Recolor only
    # the visible hand illustration.
    image_tags = []
    cursor = 0
    while True:
        start = svg.find("<image ", cursor)
        if start < 0:
            break
        end = svg.find("/>", start)
        if end < 0:
            raise RuntimeError("Found an unterminated SVG image tag.")
        image_tags.append((start, end + 2, svg[start:end + 2]))
        cursor = end + 2

    visible = next(
        (item for item in image_tags if 'clip-path="url(#banner-rounded)"' in item[2]),
        None,
    )
    if visible is None:
        raise RuntimeError("Could not find the visible rounded-banner image.")

    visible_start, visible_end, tag = visible
    match = re.search(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", tag)
    if match is None:
        # Already recolored to PNG — keep the operation idempotent.
        if "data:image/png;base64," in tag:
            print("Banner hand illustration is already recolored.")
            return
        raise RuntimeError("Could not find the source JPEG in the visible banner image.")

    source_bytes = base64.b64decode(match.group(1))
    with Image.open(io.BytesIO(source_bytes)) as opened:
        image = opened.convert("RGB")

    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b = pixels[x, y]
            luminance = max(0, min(255, round(0.2126 * r + 0.7152 * g + 0.0722 * b)))
            if luminance < 18:
                pixels[x, y] = (0, 0, 0)
            else:
                factor = luminance / 255
                pixels[x, y] = tuple(round(channel * factor) for channel in BEIGE)

    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    png_b64 = base64.b64encode(output.getvalue()).decode("ascii")

    updated_tag = tag.replace(match.group(0), "data:image/png;base64," + png_b64)
    updated_svg = svg[:visible_start] + updated_tag + svg[visible_end:]
    SVG_PATH.write_text(updated_svg, encoding="utf-8")
    print(f"Recolored visible hand details to #E8D8BD ({image.width}x{image.height}); mask and border preserved.")


if __name__ == "__main__":
    main()
