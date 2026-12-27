import numpy as np

from clean import log, mn, mr
from model import A, norm


def stable():
    q = np.load("color.npz")
    V = q["V"]
    F = q["F"]
    ctr = (V.max(0) + V.min(0)) * 0.5
    vf = (V - ctr).astype("f4")
    v = vf.copy()
    ops = [np.zeros(3), ctr, np.array([118.0, 140.0, ctr[2]])]
    delta = np.zeros(len(v))
    for j in range(12):
        ix = []
        for op in ops:
            g = mn.meshFromFacesVerts(F, (v + op).astype("f4"))
            f = mr.SelfIntersections.getFaces(g)
            ix.append([int(i) for i in f])
            assert g.topology.findNumHoles() == 0
        log("center / local / plate", *[len(m) for m in ix])
        if all(len(m) == 0 for m in ix):
            break
        X = np.unique(F[np.unique(sum(ix, []))])
        loc = F[np.isin(F, X).any(1)]
        # one-ring relaxation limited to submicron steps, avoid displacement on unaffected regions
        changes = []
        for i in X:
            nbrs = np.unique(loc[(loc == i).any(1)])
            dv = v[nbrs].astype("f8").mean(0) - v[i]
            changes.append(
                dv * min(0.025 * (j + 1), 0.00035 * (j + 1) / max(1e-9, norm(dv)))
            )
        v[X] += A(changes)
        delta = norm(v - vf, axis=1)
        log("moved", delta.max(), (delta > 0).sum())
    else:
        raise RuntimeError("residual")
    if delta.max() >= 0.01:
        raise ValueError("Local mesh change exceeds 0.01 mm")
    np.savez("stable.npz", V=v.astype("f8") + ctr, F=F, col=q["col"], tag=q["tag"])


if __name__ == "__main__":
    stable()
