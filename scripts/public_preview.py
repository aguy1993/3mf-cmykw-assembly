"""Rasterize a redacted engineering preview directly from the local mesh.
No input image or unmasked intermediate picture is read or written.
"""

import json
import sys
from pathlib import Path

import igl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
folder = root / "docs/images"
folder.mkdir(exist_ok=True)
build = Path(sys.argv[1])
data = np.load(build / "stable.npz")
V, F, C, G = [data[x] for x in ("V", "F", "col", "tag")]
palette = json.loads((build / "palette.json").read_text())["filament_colour"]
colors = np.array([[0, 0, 0]] + [list(bytes.fromhex(x[1:])) for x in palette], float)
colors[2] = [26, 30, 43]


def font(size):
    for path in ("C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def text(draw, xy, value, size, fill):
    draw.text(xy, value, font=font(size), fill=fill, anchor="lm")


def render(explode):
    v = V
    f = F
    if explode:
        # Move coherent subassemblies. Face regions stay inside the same privacy mask.
        offsets = np.zeros((39, 3))
        offsets[1:25, 2] = 18
        offsets[25:27, 2] = 5
        offsets[27:29, 2] = -7
        offsets[29:31] = [-14, 0, 5]
        offsets[31:35] = [14, 0, 5]
        offsets[35:39, 2] = -14
        offsets[[36, 38], 2] = -20
        pairs = np.stack([F.ravel(), np.repeat(G, 3)], 1)
        keys = pairs[:, 0].astype("i8") * 40 + pairs[:, 1]
        distinct, inv = np.unique(keys, return_inverse=True)
        v = np.ascontiguousarray(V[distinct // 40] + offsets[distinct % 40])
        f = inv.reshape(-1, 3).astype("i4")
    tree = igl.AABB()
    tree.init(v, f)
    W, H = 736, 850
    Y, X = np.mgrid[:H, :W]
    scale = 4.23 if explode else 5.18
    X = (X - W * 0.5) / scale + 5
    Z = (H * 0.5 - Y) / scale + 73
    face_z = Z - (18 if explode else 0)
    mask = (abs(X) < 30.2) & (face_z > 61) & (face_z < 104.6)
    dirs = np.zeros((X.size, 3))
    dirs[:, 1] = 1
    origins = np.c_[X.ravel(), np.full(X.size, -90.0), Z.ravel()]
    ids, dist, _ = tree.intersect_ray_first(v, f, origins, dirs)
    seen = (ids >= 0) & ~mask.ravel()
    faceids = ids[seen]
    a, b, c = v[f[faceids]].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.clip(0.69 + 0.39 * (n @ [-0.46, -0.58, 0.66]), 0.27, 1.14)
    fill = colors[C[faceids]]
    if explode:
        fill = fill * 0.28 + np.array([184, 209, 220]) * 0.72
    result = np.broadcast_to(np.array([21.0, 43.0, 60.0]), (H, W, 3)).copy()
    result += Y[:, :, None] * np.array([0.016, 0.020, 0.022])
    result.reshape(-1, 3)[seen] = fill * light[:, None]
    # Tiles depend only on the cell coordinates. No facial pixel enters the bitmap.
    xx = np.floor((X + 30.2) / 5.1).astype(int)
    yy = np.floor((face_z - 61) / 5.1).astype(int)
    mosaic = (
        np.array(
            [
                [221, 151, 124],
                [234, 185, 149],
                [213, 142, 121],
                [238, 179, 138],
                [235, 165, 125],
            ]
        )
        if not explode
        else np.array(
            [
                [119, 147, 163],
                [145, 175, 188],
                [183, 202, 216],
                [136, 167, 182],
                [156, 188, 201],
            ]
        )
    )
    result[mask] = mosaic[((xx * 7 + yy * 19 + xx * yy * 9) % len(mosaic))[mask]]
    return Image.fromarray(np.uint8(np.clip(result, 0, 255)))


def plate():
    im = Image.new("RGB", (1536, 1048), "#102332")
    dr = ImageDraw.Draw(im)
    text(dr, (36, 58), "3MF  /  CMYKW", 35, "#83EDDB")
    text(dr, (980, 58), "PARTS IN COLOR", 37, "#ffffff")
    for j in range(2):
        p = render(j == 0)
        x = 24 + j * 752
        im.paste(p, (x, 111))
        text(
            dr,
            (x + 20, 1003),
            ("01    EXPLODED GROUPS", "02    ONE-PIECE PRINT")[j],
            23,
            "#ecf2ff",
        )
    text(dr, (1121, 1003), "FACE MASKED", 18, "#93CFC4")
    im.save(folder / "assembly.png")


def cross():
    q = np.load(build / "slice/paths.npz")
    D = q["D"]
    T = q["types"].tolist()
    im = Image.new("RGB", (1536, 886), "#102332")
    dr = ImageDraw.Draw(im)
    text(dr, (40, 49), "10%  GYROID", 32, "#91CEFE")
    text(dr, (795, 49), "PETG  INTERFACE", 32, "#ff93dc")
    for j, (layer, cx, cy, sc) in enumerate(
        [(365, 111.5, 140, 8.85), (157, 151, 128.8, 37)]
    ):
        m = D[D[:, 0] == layer]
        p = Image.new("RGB", (724, 658), "#182f43")
        r = ImageDraw.Draw(p)
        for row in m.tolist():
            l, z0, z, h, k, typ, x, y, u, v, e = row
            ty = T[int(typ)]
            color = (
                "#6bc2ff"
                if ty == "Sparse infill"
                else "#e9b94b"
                if j == 0
                else "#fff0b4"
            )
            if ty.startswith("Support"):
                color = "#f77ad3" if k == 6 else "#4fc9ae"
            r.line(
                (
                    362 + (x - cx) * sc,
                    329 - (y - cy) * sc,
                    362 + (u - cx) * sc,
                    329 - (v - cy) * sc,
                ),
                fill=color,
                width=max(1, round(0.39 * sc)),
            )
        im.paste(p, (32 + 749 * j, 101))
    text(dr, (36, 815), "LAYER 365    /    HEAD SECTION", 21, "#FFFFFF")
    text(dr, (790, 815), "LAYER 157    /    PLA SUPPORT + PETG CONTACT", 21, "#FFFFFF")
    im.save(folder / "paths.png")


if __name__ == "__main__":
    cross()
    plate()
