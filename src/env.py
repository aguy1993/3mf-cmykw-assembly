"""Local build environment. No cloud services or printer connection."""

import json
import os
import zipfile
from pathlib import Path

here = Path.cwd()
repo = Path(__file__).resolve().parents[1]
profile = json.loads((repo / "profiles/haimian/poses.json").read_text(encoding="utf-8"))


def settings(f):
    with zipfile.ZipFile(f) as archive:
        return json.loads(archive.read("Metadata/project_settings.config"))


def templates(root):
    primary = root / "B-PLA-Palette-Mix30-P3C-V5.2.3mf"
    hummingbird = root / "蜂鸟_挖空减塔加强支撑2.3mf"
    samples = [
        root / name
        for name in (
            "CMY_CMYKW_demo.3mf",
            "CWK__CMYKW_demo.3mf",
            "MYK_CMYKW_demo.3mf",
            "MYW_CMYKW_demo.3mf",
        )
    ]
    paths = [primary, *samples, hummingbird]
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError(", ".join(missing))
    return paths


if "PIC_TEMPLATES" in os.environ:
    files = templates(Path(os.environ["PIC_TEMPLATES"]))
    a = settings(files[0])
    h = settings(files[-1])
    if (
        a["printer_model"] != "Bambu Lab P3C"
        or a["nozzle_diameter"] != ["0.4"]
        or len(a["filament_colour"]) != 30
    ):
        raise ValueError("Expected P3C Mix30 v5.2 with 0.4 mm nozzle")
    if (
        h["filament_ids"][5] != "GFG00"
        or h["support_interface_filament"] != "6"
        or len(h["filament_colour"]) != 24
    ):
        raise ValueError(
            "Expected the 24-color hummingbird project with PETG in slot 6"
        )
