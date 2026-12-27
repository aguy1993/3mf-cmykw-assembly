"""Parts in Color. Run in a clean Python 3.12 virtual environment."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = ["extract", "belt", "bridge", "unite", "clean", "makeup", "stabilize"]


def inspect(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        objects = {o.get("id"): o for o in root.findall("./{*}resources/{*}object")}

        def count(k, chain):
            if k in chain:
                raise ValueError("Cyclic reference")
            obj = objects[k]
            parts = obj.findall("./{*}components/{*}component")
            return (
                1
                if not parts
                else sum(
                    1
                    if any(i.endswith("}path") for i in p.attrib)
                    else count(p.get("objectid"), chain | {k})
                    for p in parts
                )
            )

        items = root.findall("./{*}build/{*}item")
        plates = None
        if "Metadata/model_settings.config" in z.namelist():
            plates = len(
                ET.fromstring(z.read("Metadata/model_settings.config")).findall("plate")
            )
        with path.open("rb") as inp:
            sha = hashlib.file_digest(inp, "sha256").hexdigest()
        return dict(
            sha256=sha,
            plates=plates,
            items=len(items),
            instances=sum(count(item.get("objectid"), set()) for item in items),
            external_models=sum(
                x.startswith("3D/Objects/") and x.endswith(".model")
                for x in z.namelist()
            ),
        )


def worker(stage, d, env):
    command = 'import sys,runpy;sys.path[:0]=sys.argv[1].split(__import__("os").pathsep);runpy.run_module(sys.argv[2],run_name="__main__")'
    print(f"[{stage}] {d}", flush=True)
    with (d / (stage + ".log")).open("wb") as log:
        status = subprocess.run(
            [
                sys.executable,
                "-u",
                "-c",
                command,
                os.pathsep.join(
                    [str(ROOT / "src")]
                    + [s for s in env.get("PIC_EXTRA_LIBS", "").split(os.pathsep) if s]
                ),
                stage,
            ],
            env=env,
            cwd=d,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    if status.returncode:
        raise SystemExit(
            (d / (stage + ".log")).read_text(encoding="utf-8", errors="replace")[-1800:]
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task", choices=["inspect", "build", "swatch"])
    ap.add_argument("--input", type=Path)
    ap.add_argument("--templates", type=Path)
    ap.add_argument("--output", type=Path, default=ROOT / "build")
    ap.add_argument("--mode", choices=["petg", "pla"], default="petg")
    ap.add_argument("--slicer", type=Path)
    args = ap.parse_args()
    if args.task != "swatch" and not args.input:
        ap.error("--input required")
    if args.task == "inspect":
        print(json.dumps(inspect(args.input), indent=2))
        return
    if not args.templates:
        ap.error("--templates required")
    if args.slicer and not args.slicer.is_file():
        ap.error("Slicer executable not found")
    mode = "strip" if args.task == "swatch" else args.mode
    d = args.output.resolve()
    d.mkdir(exist_ok=True, parents=True)
    if any(d.iterdir()):
        ap.error("Use a new output directory")
    env = dict(
        os.environ,
        PIC_TEMPLATES=str(args.templates.resolve()),
        PIC_MODE=mode,
        PIC_INPUT=str(args.input.resolve()) if args.input else "",
        PYTHONUTF8="1",
        OPENBLAS_NUM_THREADS="1",
    )
    env.pop("PIC_SLICER", None)
    if args.slicer:
        env["PIC_SLICER"] = str(args.slicer.resolve())
    recipe = json.loads(
        (ROOT / "profiles/haimian/poses.json").read_text(encoding="utf-8")
    )
    if args.task == "build":
        details = inspect(args.input)
        if details["sha256"] != recipe["source_sha256"]:
            ap.error(
                "Model does not match the CC profile. Use inspect and make a new profile."
            )
        (d / "input.json").write_text(json.dumps(details, indent=2))
        for stage in STAGES:
            worker(stage, d, env)
    worker("publish", d, env)
    print("Ready", d / "result.3mf")


if __name__ == "__main__":
    main()
