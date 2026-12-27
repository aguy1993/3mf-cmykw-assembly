import time

import numpy as np
from meshlib import mrmeshnumpy as mn
from meshlib import mrmeshpy as mr

from model import ks, raw


def log(*x):
    print(round(time.monotonic() - start, 1), *x, flush=True)


def offsets(path, dilate, erode, res, adapt):
    vv = []
    ff = []
    n = 0
    for k in ks:
        v, f = raw(k)
        ix, ids = np.unique(f.ravel(), return_inverse=True)
        ff.append(ids.reshape(-1, 3) + n)
        vv.append(v[ix])
        n += len(ix)
    m = mn.meshFromFacesVerts(np.vstack(ff).astype("i4"), np.vstack(vv).astype("f4"))
    log("assembled", m.topology.numValidFaces(), m.topology.findNumHoles())
    mr.fillHoles(m, m.topology.findHoleRepresentiveEdges(), mr.FillHoleParams())
    log("sealed", m.topology.findNumHoles())
    o = mr.DoubleOffsetSettings()
    o.offsetA = dilate
    o.offsetB = -erode
    o.voxelSize = res
    o.adaptivity = adapt
    result = mr.doubleOffsetVdb(m, o)
    log("offset", result.topology.numValidFaces(), result.topology.findNumHoles())
    largest = mr.MeshComponents.getLargestComponent(result)
    g = result.cloneRegion(largest)
    log("connected", g.topology.numValidFaces(), g.topology.findNumHoles())
    V = mn.getNumpyVerts(g)
    F = mn.getNumpyFaces(g.topology)
    log("box", V.min(0), V.max(0))
    np.savez(path, V=V, F=F)


if __name__ == "__main__":
    start = time.monotonic()
    offsets("bridge.npz", 0.38, 0.555, 0.148, 0.025)
