import time

import igl
import numpy as np
from meshlib import mrmeshnumpy as mn
from meshlib import mrmeshpy as mr
from scipy.spatial import cKDTree

start = time.monotonic()


def log(*x):
    print(round(time.monotonic() - start, 2), *x, flush=True)


def run():
    q = np.load("full.npz")
    V, F, tag = q["V"], q["F"], q["tag"]
    x = mn.meshFromFacesVerts(F, V.astype("f4"))
    g = x.cloneRegion(mr.MeshComponents.getLargestComponent(x))
    del x
    opt = mr.FixMeshDegeneraciesParams()
    opt.criticalTriAspectRatio = 300.0
    opt.maxDeviation = 0.004
    opt.tinyEdgeLength = 0.003
    mr.fixMeshDegeneracies(g, opt)
    g.pack()
    log("topo", g.topology.numValidFaces(), g.topology.findNumHoles(), g.volume())
    for j in range(4):
        n = mr.SelfIntersections.getFaces(g).count()
        log("self touches", n)
        if not n:
            break
        s = mr.SelfIntersections.Settings()
        s.maxExpand = 1
        s.relaxIterations = 3
        if j > 0:
            s.method = mr.SelfIntersections.Settings.Method.CutAndFill
        mr.SelfIntersections.fix(g, s)
        g.pack()
    log(
        "result",
        g.topology.numValidFaces(),
        g.topology.findNumHoles(),
        g.volume(),
        mr.MeshComponents.getNumComponents(g),
    )
    v = mn.getNumpyVerts(g).astype("f8")
    f = mn.getNumpyFaces(g.topology).copy()
    assert g.topology.findNumHoles() == 0 and mr.MeshComponents.getNumComponents(g) == 1
    p = v[f].mean(1)
    tree = igl.AABB()
    tree.init(V, F)
    labs = np.empty(len(f), dtype="i4")
    for ids in np.array_split(np.arange(len(f)), 35):
        d, i, r = tree.squared_distance(V, F, p[ids])
        labs[ids] = tag[i]
    del tree
    C = V[F].mean(1)
    i = np.where(tag != 99)[0]
    sub = labs == 99
    labs[sub] = tag[i[cKDTree(C[i]).query(p[sub], workers=6)[1]]]
    log("transferred", np.bincount(labs).tolist(), int(sub.sum()))
    np.savez("paintbase.npz", V=v, F=f, tag=labs)


if __name__ == "__main__":
    run()
