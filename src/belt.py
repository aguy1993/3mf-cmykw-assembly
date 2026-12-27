import numpy as np
import trimesh as tr
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

from model import A, I, Surf, desc, norm, normal, tri, v


def solve():
    k = 68
    S = Surf(k, tri(k)[0][:, 2] > 5)

    def ray(o, d):
        _, t, _ = S.tree.intersect_ray_first(
            S.V, S.F, np.ascontiguousarray(o), np.ascontiguousarray(d)
        )
        return t

    def cross(a, z, show=False):
        rad = np.c_[np.sin(a), -np.cos(a), a * 0]
        o = np.c_[a * 0, a * 0, z]
        y = ray(o, rad)
        out = y + 0.004 + ray(o + rad * (y + 0.004)[:, None], rad)
        if show:
            print(y, out)
        return out

    n = 1440
    angles = np.arange(n) * (2 * np.pi / n)
    deg = angles * 180 / np.pi
    anc = [
        0,
        26,
        30.2,
        34.5,
        60,
        76,
        80.5,
        85,
        115,
        146,
        150.35,
        154.5,
        180,
        205,
        209.4,
        213.6,
        245,
        276,
        280,
        284,
        305,
        326.7,
        330.9,
        335.1,
        360,
    ]
    z0 = [
        8.32,
        8.73,
        8.89,
        9.05,
        10.47,
        11.07,
        11.125,
        11.09,
        10.2,
        9.16,
        9.04,
        8.94,
        8.53,
        9.01,
        9.077,
        9.15,
        10.38,
        11.50,
        11.46,
        11.31,
        10.22,
        8.95,
        8.80,
        8.67,
        8.32,
    ]
    z = CubicSpline(anc, z0, bc_type="periodic")(deg)
    y = cross(angles, z)

    def g(y, s=5):
        return gaussian_filter1d(y, s, mode="wrap")

    lo = cross(angles, z - 1.29)
    hi = cross(angles, z + 1.29)
    print("R", desc(y), "L", desc(lo), "H", desc(hi))
    b = g((hi - lo) / 2.58, 6)
    W = (1 + b * b) ** -0.5
    h = np.max(
        [cross(angles, z + u * W) - b * u * W for u in np.linspace(-1.46, 1.46, 15)], 0
    )
    print("H", desc(h - y))
    r = g(h, 4) + 0.28 - 0.024 * np.exp(-(((deg - 281) / 6) ** 2))
    rad = np.c_[np.sin(angles), -np.cos(angles), angles * 0]

    def points(r):
        return rad * r[:, None] + z[:, None] * I[2]

    def length(x):
        return norm(np.diff(x, axis=0), axis=1).sum()

    print("circumference", length(points(r)))
    for a in anc:
        i = round(a * 4) % n
        print(a, round(z[i], 3), round(r[i], 3), round(b[i], 3), round(h[i] - y[i], 3))
    if not np.isfinite(r).all():
        return
    # overlap at rear
    ix = np.arange(690, 690 + 1620)
    e = ix % n
    from scipy.special import expit

    lift = 0.368 * expit((ix - 2070) * 0.20)
    C = points(r)[e] + rad[e] * lift[:, None]
    L = np.r_[0, norm(np.diff(C, axis=0), axis=1).cumsum()]
    j = np.searchsorted(L, np.ptp(v("88_65")[:, 1]))
    C = C[: j + 1]
    C[-1] = C[-2] + normal(C[-1] - C[-2]) * (159.6579896 - L[j - 1])
    print("L", length(C), "ending", deg[e[j]])
    w = (I[2] + b[:, None] * rad) * W[:, None]
    d = (rad - b[:, None] * I[2]) * W[:, None]
    V = A(
        [
            C + u * w[e[: j + 1]] + q * d[e[: j + 1]]
            for u, q in ((1.5, 0.15), (1.5, -0.15), (-1.5, -0.15), (-1.5, 0.15))
        ]
    ).transpose(1, 0, 2)
    F = []
    for i in range(j):
        for a in range(4):
            p = i * 4 + a
            q = i * 4 + (a + 1) % 4
            F.extend([[p, p + 4, q], [q, p + 4, q + 4]])
    F.extend(
        [
            [0, 1, 2],
            [2, 3, 0],
            [4 * j, 4 * j + 2, 4 * j + 1],
            [4 * j + 2, 4 * j, 4 * j + 3],
        ]
    )
    M = tr.Trimesh(V.reshape(-1, 3), F, process=False)
    M.fix_normals()
    np.savez("band.npz", V=M.vertices, F=M.faces.astype(np.int32))


if __name__ == "__main__":
    solve()
