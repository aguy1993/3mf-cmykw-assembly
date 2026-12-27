from functools import lru_cache

import igl
import manifold3d as md
import numpy as np
import trimesh as tr

from env import here, profile

A = np.array
norm = np.linalg.norm
rec = profile["original_mesh_poses"]
info = {r["id"]: r for r in rec}
ks = profile["parts_in_print"]
I = np.eye(3)


def normal(v):
    return v / norm(v)


def load(k):
    with np.load(here / (str(k) + ".npz")) as z:
        return z["V"], z["F"]


def v(k):
    return load(k)[0]


def tri(k):
    V, F = load(k)
    return [V[F].mean(1)]


def desc(v):
    return np.percentile(v, [0, 50, 100])


class Surf:
    def __init__(self, k, mask):
        self.V, faces = load(k)
        self.F = faces[mask].copy()
        self.tree = igl.AABB()
        self.tree.init(self.V, self.F)


work = here


@lru_cache(None)
def raw(k):
    d = np.load(work / (k + ".npz"))
    V, F = d["V"], d["F"]
    if k in ("16", "78", "76", "77"):
        mask = V[:, 2] < V[:, 2].min() + 0.01
        H = F[~mask[F].any(axis=1)]
        ed = H[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
        i = tr.grouping.group_rows(np.sort(ed, axis=1), require_count=1)
        B = ed[i]
        p = V[np.unique(B)].mean(0)
        V = np.vstack([V, p])
        F = np.vstack([H, np.c_[B[:, ::-1], np.full(len(B), len(V) - 1)]]).astype(
            np.int32
        )
    if k == "88_65":
        d = np.load(work / "band.npz")
        V, F = d["V"], d["F"]
        k = "68"
    r = info[k]
    return np.ascontiguousarray(V @ A(r["R"]) + A(r["t"])), F


def solid(V, F):
    return md.Manifold(
        md.Mesh64(
            np.ascontiguousarray(V, dtype="f8"), np.ascontiguousarray(F, dtype="u8")
        )
    )
