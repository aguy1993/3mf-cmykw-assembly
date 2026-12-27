import json
from pathlib import Path

import igl
import numpy as np
from PIL import Image

from model import A, info, ks


def render(path, img, field="tag", pix=9, face=False):
    q = np.load(path + ".npz")
    V = q["V"]
    F = q["F"]
    tag = q[field]
    if field == "tag":
        colors = A(
            [[43, 52, 60]] + [list(bytes.fromhex(info[k]["color"][1:])) for k in ks]
        )
    else:
        colors = A(
            [[43, 52, 60]]
            + [
                list(bytes.fromhex(x[1:]))
                for x in json.loads(Path("palette.json").read_text(encoding="utf8"))[
                    "filament_colour"
                ]
            ]
        )
    if face:
        X, Z = np.meshgrid(np.arange(-30, 30, 1 / pix), np.arange(104, 60, -1 / pix))
    else:
        X, Z = np.meshgrid(np.arange(-55, 65, 1 / pix), np.arange(152, -4, -1 / pix))
    p = np.c_[X.ravel(), np.zeros(X.size) - 85, Z.ravel()]
    D = np.zeros_like(p)
    D[:, 1] = 1
    S = igl.AABB()
    S.init(V, F)
    ids, d, b = S.intersect_ray_first(V, F, p, D)
    print("hits", np.sum(ids >= 0), len(ids), flush=True)
    cls = tag[ids]
    cls[ids < 0] = 0
    rgb = colors[cls]
    Image.fromarray(rgb.reshape(*X.shape, 3).astype("uint8")).save(img + ".png")
    if face:
        b = cls.reshape(X.shape)
        np.savez("facemap.npz", Z=Z, X=X, lab=b, t=d.reshape(X.shape))
        for x in range(-26, 28, 2):
            i = round((x + 30) * pix)
            n = (b[:, i] >= 16) & (b[:, i] <= 24)
            if n.any():
                print(x, round(Z[n, i].max(), 2), round(Z[n, i].min(), 2))


if __name__ == "__main__":
    render("paintbase", "inspect", "tag", 16, True)
