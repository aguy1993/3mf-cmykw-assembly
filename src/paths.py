import time

import numpy as np
from PIL import Image, ImageDraw

from env import here


def extract(folder):
    f = here / folder
    tool = 0
    ft = "Custom"
    nx = ny = x = y = z = Z = 0.0
    step = 0.24
    types = {}
    n = 0
    chg = 0
    data = []
    st = time.time()
    with open(f / "plate_1.gcode", "rb") as inp:
        for line in inp:
            if line.startswith(b"; FEATURE: "):
                ft = line[11:].strip().decode()
                types.setdefault(ft, len(types))
            elif line.startswith(b"; Z_HEIGHT: "):
                Z = float(line.split()[-1])
                n += 1
            elif line.startswith(b"; LAYER_HEIGHT: "):
                step = float(line.split()[-1])
            elif line.startswith(b"T") and line[1:2].isdigit():
                tool = int(line[1:].split()[0])
                chg += 1
            elif line.startswith((b"G1 ", b"G2 ", b"G3 ", b"G0 ")):
                ex = 0.0
                nx = x
                ny = y
                for tok in line.split(b";", 1)[0].split()[1:]:
                    if tok[0] == 88:
                        nx = float(tok[1:])
                    elif tok[0] == 89:
                        ny = float(tok[1:])
                    elif tok[0] == 90:
                        z = float(tok[1:])
                    elif tok[0] == 69:
                        ex = float(tok[1:])
                if (
                    n > 0
                    and ex > 0
                    and (nx != x or ny != y)
                    and ft not in ("Custom", "Prime tower")
                    and min(ny, y) > 80
                    and tool < 6
                ):
                    data.append((n, Z, z, step, tool + 1, types[ft], x, y, nx, ny, ex))
                x, y = nx, ny
    D = np.array(data, dtype="f4")
    print(
        len(D),
        types,
        len(np.unique(D[:, 0])),
        chg,
        round(time.time() - st, 2),
        flush=True,
    )
    print(
        "bounds xy",
        D[:, 6:10].min(0),
        D[:, 6:10].max(0),
        "z",
        D[:, 2].min(),
        D[:, 2].max(),
    )
    np.savez(f / "paths.npz", D=D, types=np.array(list(types)))


def display(folder):
    f = here / folder
    q = np.load(f / "paths.npz")
    D = q["D"]
    T = q["types"].tolist()
    print("heights", np.unique(np.round(D[:, 3], 3), return_counts=True))
    for key in [
        "Support",
        "Support interface",
        "Brim",
        "Bridge",
        "Outer wall",
        "Overhang wall",
    ]:
        if key not in T:
            continue
        S = D[D[:, 5] == T.index(key)]
        print(
            key,
            len(S),
            S[:, 2].min(),
            S[:, 2].max(),
            np.round(S[:, 6:8].min(0), 1),
            np.round(S[:, 6:8].max(0), 1),
        )
    W = 1100
    H = 1530
    for view in ["front", "layer1"]:
        im = Image.new("RGB", (W, H if view == "front" else 780), "#202F41")
        draw = ImageDraw.Draw(im)
        if view == "front":
            S = D[
                np.isin(
                    D[:, 5],
                    [
                        T.index(k)
                        for k in [
                            "Outer wall",
                            "Overhang wall",
                            "Support",
                            "Support interface",
                            "Support transition",
                            "Bridge",
                        ]
                        if k in T
                    ],
                )
            ]
            S = S[np.argsort(-(S[:, 7] + S[:, 9]))]
        else:
            S = D[D[:, 0] == 1]
        for l, Z, z, step, tool, idx, x, y, u, v, ex in S.tolist():
            t = T[int(idx)]
            color = {
                "Brim": "#EBB45C",
                "Support": "#65CEBF",
                "Support interface": "#EB78E3",
                "Support transition": "#589FC3",
            }.get(
                t,
                ["#E6E8EA", "#09090B", "#FFE023", "#D62C6F", "#0699D4", "#E254DA"][
                    int(tool) - 1
                ],
            )
            if view == "front":
                draw.line(
                    ((x - 63) * 10, 1500 - z * 10, (u - 63) * 10, 1500 - z * 10),
                    color,
                    2 if step > 0.12 else 1,
                )
            else:
                draw.line(
                    ((x - 63) * 10, (166 - y) * 10, (u - 63) * 10, (166 - v) * 10),
                    color,
                    3,
                )
        im.save(f / (view + ".png"))
        im.resize((im.width // 2, im.height // 2)).save(f / (view + "s.png"))
