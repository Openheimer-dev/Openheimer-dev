from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

SOURCE = Path("assets/certificates/official")
DEST = Path("assets/certificates/rendered")
DEST.mkdir(parents=True, exist_ok=True)

FILES = [
    "cisco-cybersecurity",
    "claude-101",
    "claude-code-101",
    "front-end",
    "ms-dados-analise-insights",
    "ms-ia-copilot-valor-comercial",
    "ms-ia-ferramentas-fundicao",
    "ms-ia-fundamentos-lideres",
    "ms-ia-solucoes-eficazes",
    "ms-nuvem-beneficios",
    "ms-nuvem-computacao",
    "ms-nuvem-tipos-servico",
    "web-design",
]

CANVAS = (1200, 840)
INNER = (1168, 808)
NAVY = (20, 38, 61, 255)  # Openheimer brand navy #14263D
OUTER_RADIUS = 34
INNER_RADIUS = 24
BORDER = 16


def certificate_bounds(image: Image.Image, name: str):
    image = image.convert("RGB")
    w, h = image.size
    px = image.load()
    # Detect the printed certificate against near-white preview margins.
    # Colored full-bleed badges remain full-bleed; white certificates are
    # cropped to their visible paper/shadow/text area with safe padding.
    left, top, right, bottom = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if min(r, g, b) < 244 or max(r, g, b) - min(r, g, b) > 18:
                if x < left: left = x
                if y < top: top = y
                if x > right: right = x
                if y > bottom: bottom = y
    if right < left or bottom < top:
        return (0, 0, w, h)
    pad = max(8, round(min(w, h) * 0.012))
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(w, right + pad + 1)
    bottom = min(h, bottom + pad + 1)
    # The Responsive Web Design preview is a portrait page with a landscape
    # certificate in its middle. The detected non-white bounds isolate it.
    return (left, top, right, bottom)


for name in FILES:
    source = SOURCE / f"{name}.webp"
    if not source.exists():
        raise FileNotFoundError(source)

    with Image.open(source) as opened:
        original = ImageOps.exif_transpose(opened).convert("RGB")

        # Claude Academy previews append a separate white verification URL
        # strip beneath the actual badge. Keep the badge image only; the
        # README card itself remains linked to the official verification page.
        if name in {"claude-101", "claude-code-101"}:
            footer_height = round(original.height * 0.075)
            original = original.crop(
                (0, 0, original.width, original.height - footer_height)
            )

        bounds = certificate_bounds(original, name)
        cropped = original.crop(bounds)

        # Stretch only slightly to the common landscape card ratio. This keeps
        # the complete certificate visible and avoids cutting text or seals.
        resized = cropped.resize(INNER, Image.Resampling.LANCZOS)

        card = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
        draw = ImageDraw.Draw(card)
        draw.rounded_rectangle(
            (0, 0, CANVAS[0] - 1, CANVAS[1] - 1),
            radius=OUTER_RADIUS,
            fill=NAVY,
        )

        # The certificate fills almost all of the navy frame.
        inner_mask = Image.new("L", INNER, 0)
        ImageDraw.Draw(inner_mask).rounded_rectangle(
            (0, 0, INNER[0] - 1, INNER[1] - 1),
            radius=INNER_RADIUS,
            fill=255,
        )
        card.paste(resized.convert("RGBA"), (BORDER, BORDER), inner_mask)

        target = DEST / f"{name}.webp"
        card.save(target, "WEBP", lossless=True, method=6)
        print(f"{target}: source={original.size}, crop={bounds}, card={CANVAS}")
