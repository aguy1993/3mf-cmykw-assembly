"""Draw a new swatch legend from the local project settings."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
colors = json.loads((Path(sys.argv[1]) / "palette.json").read_text())["filament_colour"]
im = Image.new("RGB", (1536, 474), "#102332")
d = ImageDraw.Draw(im)


def txt(x, y, s, sz, col="#F5F7F9"):
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz)
    except OSError:
        font = ImageFont.load_default(size=sz)
    d.text((x, y), s, fill=col, font=font, anchor="lm")


txt(41, 52, "CMYKW  /  SIX MIXES", 35, "#8BDFD2")
txt(1010, 52, "6 LAYERS    +    1.44 mm    +    1.54 g", 25)
x = 106
d.polygon([(40, 170), (106, 113), (106, 270), (40, 270)], colors[4])
for i, recipe in enumerate(
    (
        "80W  10M  10Y",
        "50W  30M  20Y",
        "10M  90Y",
        "60M  40Y",
        "30M  30Y  40K",
        "90W  10K",
    )
):
    d.rectangle((x, 113, x + 231, 270), fill=colors[5 + i])
    txt(x + 5, 323, recipe, 22)
    txt(x + 5, 379, colors[5 + i], 22, "#abc3cf")
    x += 231
txt(
    40,
    443,
    "SLICER PREVIEW     /     PARTS PER HUNDRED     /     NOT A MEASURED COLOR CHART",
    17,
    "#9BB2BD",
)
im.save(root / "docs/images/swatches.png")
