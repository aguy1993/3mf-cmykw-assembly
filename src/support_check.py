import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull


def check(fp):
    q = np.load(fp / "paths.npz")
    D = q["D"]
    ty = q["types"].tolist()
    L = D[:, 0].astype("i4")
    cuts = np.r_[0, np.where(np.diff(L) > 0)[0] + 1, len(L)]
    B = np.zeros((415, 550), bool)
    support1 = support2 = B
    prev = B
    islands = []
    stat = []
    com = np.zeros(3)
    tot = 0.0
    for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
        m = D[a:b]
        flags = np.isin(
            m[:, 5], [i for i, k in enumerate(ty) if k.startswith("Support")]
        )
        obj = m[~flags]
        mass = obj[:, -1]
        mid = (obj[:, 6:8] + obj[:, 8:10]) * 0.5
        tot += mass.sum()
        com += np.r_[np.sum(mass[:, None] * mid, axis=0), np.sum(mass * obj[:, 2])]
        A = []
        for sub in [obj, m[flags]]:
            px = Image.new("1", (550, 415))
            draw = ImageDraw.Draw(px)
            e = np.rint((sub[:, 6:10] - [63, 98, 63, 98]) * 5).astype("i4")
            for xy in e.tolist():
                draw.line(xy, fill=1, width=2)
            A.append(np.array(px))
        cur, supp = A
        bins, count = ndi.label(cur, np.ones((3, 3)))
        if j == 0:
            print("first", count, "area_mm2", np.bincount(bins.ravel())[1:] / 25)
            foot = ConvexHull(np.argwhere(cur)[:, ::-1] / 5 + [63, 98])
        else:
            reach = ndi.maximum_filter(prev | support2 | support1, size=5)
            covered = np.unique(bins[reach])
            cl = np.setdiff1d(np.arange(1, count + 1), covered)
            if len(cl):
                area = np.bincount(bins.ravel())
                for v in cl:
                    if area[v] > 4:
                        islands.append(
                            [
                                j + 1,
                                area[v] / 25,
                                *np.round(
                                    np.argwhere(bins == v).mean(0)[::-1] / 5 + [63, 98],
                                    2,
                                ).tolist(),
                            ]
                        )
        stat.append([j + 1, count, int(cur.sum())])
        prev = cur
        support2 = support1
        support1 = supp
    print(
        "center",
        com / tot,
        "hull margin",
        -np.max(foot.equations[:, :2] @ (com[:2] / tot) + foot.equations[:, 2]),
    )
    print(
        "no prior contact candidate",
        len(islands),
        sorted(islands, key=lambda i: -i[1])[:20],
    )
    print("smallest", sorted(stat, key=lambda i: i[2])[:3])
    (fp / "screen.json").write_text(
        json.dumps(
            dict(center=(com / tot).tolist(), islands=islands, layer_count=len(stat)),
            indent=2,
        )
    )
