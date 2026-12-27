import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

from cast import render
from clean import log, mn, mr
from model import A, norm


def stroke(ctrl):
    pts = np.array(ctrl)
    return np.vstack(
        [np.linspace(x, y, 1 + int(norm(x - y) * 30)) for x, y in zip(pts, pts[1:])]
    )


# Smile follows top of all nine teeth. End caps and cosmetics from CC's painted example.
lip = A(
    [
        [-25.24, 83.5],
        [-24, 80.7],
        [-22, 77.06],
        [-20, 74.62],
        [-18, 72.75],
        [-16, 71.31],
        [-14, 70.31],
        [-12, 69.5],
        [-10, 68.88],
        [-8, 68.38],
        [-6, 68],
        [-4, 67.75],
        [-2, 67.5],
        [0, 67.44],
        [2, 67.44],
        [4, 67.56],
        [6, 67.88],
        [8, 68.19],
        [10, 68.69],
        [12, 69.25],
        [14, 70.06],
        [16, 71.06],
        [18, 72.31],
        [20, 74],
        [22, 76.25],
        [24, 79.5],
        [25, 81.88],
        [25.9, 85.32],
    ]
)
sx = np.linspace(*lip[[0, -1], 0], 3800)
smile = cKDTree(
    np.vstack(
        [
            np.c_[sx, PchipInterpolator(*lip.T)(sx) + 0.12],
            stroke([[-25.94, 82.97], [-25.24, 83.65], [-24.22, 83.63]]),
            stroke([[24.92, 85.30], [25.95, 85.46], [26.48, 84.78]]),
        ]
    )
)
lashes = cKDTree(
    np.vstack(
        [
            stroke([p, q])
            for p, q in [
                ((-17.5, 88.8), (-20.25, 91.5)),
                ((-16.45, 90.23), (-18.9, 93.38)),
                ((-15.18, 91.34), (-17.15, 94.84)),
                ((16.4, 88.06), (19.27, 90.70)),
                ((15.61, 89.4), (18.19, 92.5)),
                ((14.36, 90.54), (16.55, 94.0)),
            ]
        ]
    )
)
dots = cKDTree(
    A(
        [
            [-3.45, 82.62],
            [-1.65, 82.88],
            [0.18, 82.98],
            [2, 82.87],
            [3.76, 82.55],
            [-2.64, 84.07],
            [-0.82, 84.3],
            [1.08, 84.26],
            [2.94, 84.06],
            [-24.4, 87.1],
            [-23.13, 86.8],
            [-24.04, 85.8],
            [23.81, 88.6],
            [24.94, 89.05],
            [24.73, 87.66],
        ]
    )
)


def paint(pt):
    x, z = pt.T
    d = smile.query(pt, workers=6)[0]
    l = lashes.query(pt, workers=6)[0]
    s = dots.query(pt, workers=6)[0]
    cheek = np.minimum(
        np.hypot((x + 23.42) / 3.65, (z - 86.69) / 3.24),
        np.hypot((x - 23.71) / 3.56, (z - 88.56) / 3.18),
    )
    c = np.where(cheek < 1, 7, 6)
    c[s < 0.48] = 4
    c[(l < 0.438) | (d < 0.455)] = 2
    return c, np.minimum.reduce(
        [abs(cheek - 1) * 3.14, abs(d - 0.455), abs(l - 0.438), abs(s - 0.48)]
    )


def refine(V, F, tag):
    bbox = (V[:, 1] < -10) & (V[:, 2] > 59) & (V[:, 2] < 100) & (abs(V[:, 0]) < 31)
    choose = bbox[F].any(1)
    B = F[~choose]
    bt = tag[~choose]
    F = F[choose]
    tag = tag[choose]
    for j in range(7):
        E = F[:, [[0, 1], [1, 2], [2, 0]]].astype("i8")
        u, v = E.transpose(2, 0, 1)
        P, Q = V[u], V[v]
        D = norm((P - Q)[:, :, [0, 2]], axis=2)
        good = (
            (D > 0.115)
            & (np.maximum(P[:, :, 1], Q[:, :, 1]) < -11.8)
            & (np.minimum(P[:, :, 2], Q[:, :, 2]) > 62)
            & (np.maximum(P[:, :, 2], Q[:, :, 2]) < 98)
            & (np.maximum(abs(P[:, :, 0]), abs(Q[:, :, 0])) < 29.7)
        )
        _, ds = paint(((P[good] + Q[good]) * 0.5)[:, [0, 2]])
        good[good] = ds < (D[good] * 0.67 + 0.10)
        if not np.any(good):
            break
        code = np.minimum(u[good], v[good]) * len(V) + np.maximum(u[good], v[good])
        U, inv = np.unique(code, return_inverse=True)
        M = np.full(F.shape, -1, "i4")
        M[good] = len(V) + inv
        V = np.vstack([V, (V[U // len(V)] + V[U % len(V)]) * 0.5])
        flag = good @ [1, 2, 4]
        fs = [F[flag == 0]]
        ts = [tag[flag == 0]]
        for code in range(1, 8):
            sel = flag == code
            r = {1: 0, 2: 1, 4: 2, 3: 0, 6: 1, 5: 2, 7: 0}[code]
            a, b, c = np.roll(F[sel], -r, 1).T
            m, n, p = np.roll(M[sel], -r, 1).T
            if code == 7:
                sub = [(a, m, p), (m, b, n), (p, n, c), (m, n, p)]
            elif code in (1, 2, 4):
                sub = [(a, m, c), (m, b, c)]
            else:
                shorter = norm(V[a] - V[n], axis=1) < norm(V[m] - V[c], axis=1)
                t = np.where(shorter, n, c)
                s = np.where(shorter, a, m)
                sub = [(m, b, n), (a, m, t), (s, n, c)]
            fs.extend(np.stack(ar, axis=1) for ar in sub)
            ts.extend([tag[sel]] * len(sub))
        F, tag = np.vstack(fs), np.hstack(ts)
        log(j, len(F), len(U))
    return V, np.vstack([B, F]), np.hstack([bt, tag])


def main():
    from palette import c

    Path("palette.json").write_text(json.dumps(c), encoding="utf8")
    q = np.load("paintbase.npz")
    V, F, tag = refine(q["V"], q["F"], q["tag"])
    tags = [
        0,
        3,
        6,
        3,
        7,
        8,
        7,
        8,
        1,
        5,
        1,
        2,
        1,
        5,
        1,
        2,
        3,
        1,
        3,
        1,
        3,
        1,
        3,
        1,
        3,
        1,
        9,
        10,
        2,
        3,
        6,
        3,
        6,
        2,
        11,
        3,
        6,
        3,
        6,
    ]
    col = A(tags, dtype="u1")[tag]
    i = np.where((tag == 2) | ((tag >= 16) & (tag <= 24)))[0]
    P = V[F[i]].mean(1)
    lab, _ = paint(P[:, [0, 2]])
    use = (P[:, 1] < -12) & ((tag[i] == 2) | (lab == 2))
    col[i[use]] = lab[use]
    log(len(V), len(F), np.bincount(col).tolist())
    g = mn.meshFromFacesVerts(F, V.astype("f4"))
    log(
        g.topology.numValidFaces(),
        g.topology.findNumHoles(),
        mr.MeshComponents.getNumComponents(g),
        mr.SelfIntersections.getFaces(g).count(),
        g.volume(),
    )
    np.savez("color.npz", V=V, F=F, tag=tag, col=col)
    render("color", "flat", "col", 7, False)


if __name__ == "__main__":
    main()
