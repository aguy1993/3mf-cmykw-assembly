import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

import numpy as np

from env import here, settings

"""Post-slice acceptance checks for the three P3C outputs."""

from paths import display, extract
from support_check import check


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def slice_check(path, slicer, mode):
    d = here / "slice"
    d.mkdir(exist_ok=True)
    args = [
        slicer,
        "--debug",
        "2",
        "--slice",
        "1",
        "--arrange",
        "0",
        "--orient",
        "0",
        "--outputdir",
        str(d),
        "--export-3mf",
        "sliced.3mf",
        str(path),
    ]
    subprocess.run(
        args,
        cwd=d,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    report = json.loads((d / "result.json").read_text(encoding="utf-8"))
    require(report["return_code"] == 0, "Slicer failure")
    s = report["sliced_plates"][0]
    require(not s["warning_message"], s["warning_message"])
    strip = mode == "strip"
    pet = mode == "petg"
    expected = ["GFA20"] * 5 + ["GFG00"] * pet
    require(
        [x["filament_id"] for x in s["filaments"]] == expected,
        "Unexpected material mapping",
    )
    extract("slice")
    q = np.load(d / "paths.npz")
    D = q["D"]
    T = q["types"].tolist()
    require(len(np.unique(D[:, 0])) == (6 if strip else 615), "Unexpected layer count")
    if pet:
        where = D[D[:, 4] == 6]
        require(
            len(where) > 0 and np.all(where[:, 5] == T.index("Support interface")),
            "PETG in model or missing interface",
        )
    if not strip:
        display("slice")
        check(d)
        require(
            not json.loads((d / "screen.json").read_text())["islands"],
            "Check unsupported start paths",
        )
        require("Sparse infill" in T, "Missing sparse infill")
    else:
        for j in range(6):
            x = 82.5 + j * 15
            toolset = set(
                D[
                    (abs(D[:, 6] - x) < 7.4)
                    & (abs(D[:, 8] - x) < 7.4)
                    & (D[:, 0] == 6),
                    4,
                ]
            )
            require(
                toolset
                == set(
                    map(
                        int,
                        settings(path)["filament_mixed_components"][5 + j].split(","),
                    )
                ),
                "Unconfirmed swatch",
            )
    machine = (
        Path(slicer).parent
        / "resources"
        / "profiles"
        / "BBL"
        / "machine"
        / "Bambu Lab P3C.json"
    )
    cfg = settings(d / "sliced.3mf")
    require(
        cfg["sparse_infill_density"] == "10%"
        and cfg["enable_mixed_color_sublayer"] == "1",
        "Preset changed",
    )
    with (
        zipfile.ZipFile(d / "sliced.3mf") as src,
        zipfile.ZipFile(
            here / "result.tmp", "w", zipfile.ZIP_DEFLATED, compresslevel=3
        ) as dst,
    ):
        for k in src.namelist():
            c = src.read(k)
            if k == "Metadata/slice_info.config":
                if machine.exists():
                    prod = json.loads(machine.read_text(encoding="utf-8-sig"))
                    require(prod["name"] == cfg["printer_model"], "Device mismatch")
                    c = c.replace(
                        b'key="printer_model_id" value=""',
                        f"""key="printer_model_id" value="{prod["model_id"]}" """.strip().encode(),
                    )
                tm = json.loads(src.read("Metadata/plate_1.json"))["first_layer_time"]
                c = re.sub(
                    rb'key="first_layer_time" value="[^"]*"',
                    f'key="first_layer_time" value="{tm:.6f}"'.encode(),
                    c,
                )
            dst.writestr(k, c)
    with zipfile.ZipFile(here / "result.tmp") as z:
        code = z.read("Metadata/plate_1.gcode")
        require(
            z.testzip() is None and code == (d / "plate_1.gcode").read_bytes(),
            "Broken ZIP or G-code mismatch",
        )
        require(
            hashlib.md5(code).hexdigest()
            == z.read("Metadata/plate_1.gcode.md5").decode().strip().lower(),
            "Slicer checksum mismatch",
        )
    (here / "result.tmp").replace(here / "result.3mf")
    print(
        "seconds",
        s["total_predication"],
        "g",
        sum(x["total_used_g"] for x in s["filaments"]),
    )
