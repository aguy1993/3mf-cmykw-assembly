import os

import numpy as np

from env import here

"""Write an editable project and optionally ask the local slicer to validate it."""

from PIL import Image, ImageDraw

import targeted
from settings import select


def swatch():
    v = []
    f = []
    col = []

    def quad(a, b, c, d, s):
        f.extend([[a, b, c], [a, c, d]])
        col.extend([s, s])

    x = 0
    for i in range(8):
        z = 1.44 if i else 0.72
        v.extend([[x, -4, 0], [x, 4, 0], [x, 4, z], [x, -4, z]])
        base = i * 4
        if not i:
            quad(0, 3, 2, 1, 5)
        else:
            for j in range(4):
                p = base - 4 + j
                r = base - 4 + (j + 1) % 4
                quad(p, r, r + 4, p + 4, i + 4)
        x += 4 if i == 0 else 15
    quad(base, base + 1, base + 2, base + 3, 11)
    np.savez(
        "stable.npz",
        V=np.array(v),
        F=np.array(f),
        col=np.array(col),
        tag=np.zeros(len(col)),
    )
    img = Image.new("RGB", (940, 460), "#1F3449")
    draw = ImageDraw.Draw(img)
    for i, c in enumerate(select("strip")["filament_colour"][5:]):
        draw.rectangle((50 + i * 145, 170, 194 + i * 145, 290), fill=c)
    draw.polygon([(12, 230), (50, 170), (50, 290), (12, 290)], fill="#0090DA")
    img.save("flat.png")


def main():
    mode = os.environ["PIC_MODE"]
    if mode == "strip":
        swatch()
        targeted.name = "CMYKW · 1.44 mm"
    conf = select(mode)
    slicer = os.environ.get("PIC_SLICER")
    path = here / "editable.3mf"
    targeted.project(path, config=conf)
    if not slicer:
        path.replace(here / "result.3mf")
        return
    from verify import slice_check

    slice_check(path, slicer, mode)


if __name__ == "__main__":
    main()
