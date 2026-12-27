import time

import manifold3d as md
import numpy as np
from meshlib import mrmeshnumpy as mn
from meshlib import mrmeshpy as mr

from model import ks, raw, solid

begin = time.monotonic()


def log(*x):
    print(round(time.monotonic() - begin, 1), *x, flush=True)


def part(k):
    V, F = raw(k)
    if k == "51":
        x = mn.meshFromFacesVerts(F, V.astype("f4"))
        mr.fillHoles(x, x.topology.findHoleRepresentiveEdges(), mr.FillHoleParams())
        V = mn.getNumpyVerts(x)
        F = mn.getNumpyFaces(x.topology)
    S = solid(V, F)
    if k == "93":
        S = max(S.decompose(), key=lambda i: i.volume())
    return S.as_original(ks.index(k) + 1)


def main():
    b = np.load("bridge.npz")
    S = solid(b["V"], b["F"]).as_original(99)
    log("core", S.volume(), S.genus(), S.num_tri())
    bodies = [part(k) for k in ks]
    log("source", len(bodies), sum(p.num_tri() for p in bodies))
    u = md.Manifold.batch_boolean([S, *bodies], md.OpType.Add)
    log("union", u.volume(), u.num_tri(), u.genus(), u.status())
    subs = u.decompose()
    log(
        "subshells",
        len(subs),
        sorted([(q.num_tri(), round(q.volume(), 4)) for q in subs], reverse=True)[:10],
    )
    top = max(subs, key=lambda q: q.volume())
    log("final", top.volume(), top.num_tri(), top.genus())
    out = top.to_mesh64()
    V = out.vert_properties[:, :3]
    F = np.array(out.tri_verts, dtype="i4")
    tag = np.repeat(
        out.run_original_id, np.diff(np.array(out.run_index, dtype=np.int64)) // 3
    )
    log(
        "faces",
        len(tag),
        list(zip(*[arr.tolist() for arr in np.unique(tag, return_counts=True)])),
    )
    log("box", V.min(0), V.max(0))
    np.savez("full.npz", V=V, F=F, tag=tag)


if __name__ == "__main__":
    main()
