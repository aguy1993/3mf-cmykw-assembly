import hashlib
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

from env import profile

"""Read the known CC split model. Refuse to reuse a pose map on an unknown mesh."""


def check_pose(row):
    R = np.asarray(row["R"], dtype=float)
    t = np.asarray(row["t"], dtype=float)
    if (
        R.shape != (3, 3)
        or t.shape != (3,)
        or not np.isfinite(t).all()
        or not np.allclose(R.T @ R, np.eye(3), atol=1e-6)
        or not np.isclose(np.linalg.det(R), 1.0, atol=1e-6)
    ):
        raise ValueError(f"Not a rigid pose: {row['id']}")


def parts(src):
    with zipfile.ZipFile(src) as z:
        m = ET.fromstring(z.read("3D/3dmodel.model"))
        items = m.findall(".//{*}item")
        objs = {o.get("id"): o for o in m.findall(".//{*}object")}
        for i in items:
            ob = objs[i.get("objectid")]
            for c in ob.findall(".//{*}component"):
                path = next(
                    v for k, v in c.attrib.items() if k.endswith("}path")
                ).lstrip("/")
                num = path.split("object_")[-1].split(".")[0]
                ident = c.get("objectid")
                key = f"{num}_{ident}" if num in ("87", "88") else num
                yield key, path, ident


def main(src):
    with src.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    if sha != profile["source_sha256"]:
        raise ValueError(
            "Source SHA-256 mismatch. Run inspect and prepare a separate profile."
        )
    parts_by_key = {x["id"]: x for x in profile["original_mesh_poses"]}
    instances = list(parts(src))
    if len(instances) != 39 or set(k for k, *_ in instances) != set(parts_by_key):
        raise ValueError("Instance mapping changed")
    with zipfile.ZipFile(src) as z:
        for k, path, ident in instances:
            row = parts_by_key[k]
            check_pose(row)
            xml = (
                z.read(path)
                .split(f'<object id="{ident}"'.encode())[1]
                .split(b"</object>")[0]
            )
            v, t = xml.split(b"<triangles>")
            v = v.split(b"<vertices>")[1].split(b"</vertices>")[0]
            V = np.fromstring(
                v.replace(b"vertex", b"").translate(None, b'<vrtx/yz=">').decode(),
                sep=" ",
                dtype=float,
            ).reshape(-1, 3)
            t = t.split(b"</triangles>")[0]
            t = re.sub(
                rb"<triangle v1=.([0-9]+). v2=.([0-9]+). v3=.([0-9]+).*?/>",
                rb"\1 \2 \3",
                t,
            )
            F = np.fromstring(t.decode(), sep=" ", dtype=np.int32).reshape(-1, 3)
            if (
                len(F) != row["faces"]
                or len(V) != row["vertices"]
                or F.max() >= len(V)
                or F.min() < 0
            ):
                raise ValueError(k)
            np.savez(k + ".npz", V=V, F=F)
            print(k, len(V), len(F), flush=True)


if __name__ == "__main__":
    main(Path(os.environ["PIC_INPUT"]))
