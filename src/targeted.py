import json
import xml.etree.ElementTree as ET
import zipfile
from io import BytesIO
from uuid import uuid4

import numpy as np
from PIL import Image

from env import files
from palette import c

header = '<?xml version="1.0" encoding="UTF-8"?>\n'
model = (
    header
    + '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
)
name = "拼色成型 3MF CMYKW · Parts in Color"


def meta(f, k, v):
    return ET.SubElement(f, "metadata", key=k, value=str(v))


def project(target, thumb="flat.png", data="stable.npz", config=c):
    n = len(config["filament_colour"])
    q = np.load(data)
    V, F, col = q["V"], q["F"], q["col"]
    P = V[F].mean(1)
    src = q["tag"]
    enforce = (
        (src == 32) & (np.linalg.norm(P - [41.015, -8.067, 37.6], axis=1) < 1.18)
    ) | ((src == 1) & (np.linalg.norm(P - [-20.735, -1.387, 61.72], axis=1) < 1.40))
    if n == 12:
        col = np.where(col >= 6, col + 1, col)
    print("marked", enforce.sum(), flush=True)
    ctr = (V.max(0) + V.min(0)) * 0.5
    V = (V - ctr).astype("f4")
    z0 = float(-V[:, 2].min())
    uid = uuid4()
    part = uuid4()
    root = (
        model
        + f'''<metadata name="Application">BambuStudio-02.09.02.65</metadata>
<metadata name="Title">{name}</metadata>
<metadata name="Designer">CC</metadata>
<metadata name="Description">海绵宝宝×拉布布 · 原拆件作者 CC。CMYKW 一体打印改造，白、黑、黄、品红、青五色 PLA Palette。P3C 0.4 mm。{"第六卷为 PETG 接触层。" if n == 12 else "全 PLA。"}请核对设备与槽位。</metadata>
<resources><object id="2" p:UUID="{uid}" type="model"><components><component p:path="/3D/Objects/object_1.model" objectid="1" p:UUID="{uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object></resources>
<build p:UUID="{uuid4()}"><item objectid="2" p:UUID="{uuid4()}" transform="1 0 0 0 1 0 0 0 1 118 140 {z0:.10f}" printable="1"/></build></model>'''
    )
    rels = (
        header
        + """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>"""
    )
    if len(F) < 100:
        desc = root.split('<metadata name="Description">')[1].split("</metadata>")[0]
        root = root.replace(desc, "CMYKW · 6 color swatch · 1.44 mm")
    with (
        zipfile.ZipFile(files[0]) as src,
        zipfile.ZipFile(
            target, "w", zipfile.ZIP_DEFLATED, compresslevel=2, allowZip64=True
        ) as z,
    ):
        for f in ("[Content_Types].xml", "_rels/.rels"):
            z.writestr(f, src.read(f))
        z.writestr("3D/3dmodel.model", root.encode())
        z.writestr("3D/_rels/3dmodel.model.rels", rels.encode())
        conf = ET.Element("config")
        ob = ET.SubElement(conf, "object", id="2")
        meta(ob, "name", name)
        meta(ob, "extruder", 3)
        ET.SubElement(ob, "metadata", face_count=str(len(F)))
        p = ET.SubElement(ob, "part", id="1", subtype="normal_part", uuid=str(part))
        meta(p, "name", name)
        meta(p, "matrix", "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1")
        meta(p, "source_object_id", "0")
        meta(p, "source_volume_id", "0")
        meta(p, "extruder", 3)
        ET.SubElement(
            p,
            "mesh_stat",
            face_count=str(len(F)),
            edges_fixed="0",
            degenerate_facets="0",
            facets_removed="0",
            facets_reversed="0",
            backwards_edges="0",
        )
        plate = ET.fromstring(src.read("Metadata/model_settings.config")).find("plate")
        for item in list(plate):
            if item.tag == "model_instance" or item.get("key", "").endswith("_file"):
                plate.remove(item)
                continue
            for k, v in [
                ("plater_name", "海绵布布 CMYKW"),
                ("filament_maps", " ".join(["1"] * n)),
                ("filament_volume_maps", " ".join(["0"] * n)),
            ]:
                if item.get("key") == k:
                    item.set("value", v)
        meta(plate, "thumbnail_file", "Metadata/plate_1.png")
        mi = ET.SubElement(plate, "model_instance")
        meta(mi, "object_id", 2)
        meta(mi, "instance_id", 0)
        meta(mi, "identify_id", 1)
        conf.append(plate)
        ET.SubElement(conf, "assemble")
        ET.indent(conf)
        z.writestr(
            "Metadata/model_settings.config",
            ET.tostring(conf, encoding="utf-8", xml_declaration=True),
        )
        z.writestr(
            "Metadata/project_settings.config",
            json.dumps(config, ensure_ascii=False, indent=2).encode(),
        )
        z.writestr(
            "Metadata/filament_sequence.json",
            b'{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}',
        )
        with zipfile.ZipFile(files[-1]) as zz:
            z.writestr(
                "Metadata/slice_info.config", zz.read("Metadata/slice_info.config")
            )
        for sub, w in [
            ("thumbnail_3mf", 512),
            ("thumbnail_middle", 512),
            ("thumbnail_small", 128),
            ("plate", 512),
        ]:
            png = Image.open(thumb).convert("RGB")
            png.thumbnail((w, w), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (w, w), png.getpixel((0, 0)))
            canvas.paste(png, ((w - png.width) // 2, 0))
            buf = BytesIO()
            canvas.save(buf, format="PNG")
            z.writestr(
                "Auxiliaries/.thumbnails/" + sub + ".png"
                if sub != "plate"
                else "Metadata/plate_1.png",
                buf.getvalue(),
            )
        with z.open("3D/Objects/object_1.model", "w") as fp:
            fp.write(
                (
                    model
                    + f'<resources><object id="1" p:UUID="{part}" type="model"><mesh><vertices>\n'
                ).encode()
            )
            for group in range(0, len(V), 20000):
                fp.write(
                    b"".join(
                        b'<vertex x="%.9g" y="%.9g" z="%.9g"/>\n' % tuple(row)
                        for row in V[group : group + 20000].tolist()
                    )
                )
            fp.write(b"</vertices><triangles>\n")
            lut = [b"", b"4", b"8"] + [
                ("%XC" % (i - 3)).encode("ascii") for i in range(3, 17)
            ]
            for group in range(0, len(F), 20000):
                fp.write(
                    b"".join(
                        b'<triangle v1="%d" v2="%d" v3="%d" paint_color="%s"%s/>\n'
                        % (x, y, g, lut[m], b' paint_supports="4"' if mark else b"")
                        for (x, y, g), m, mark in zip(
                            F[group : group + 20000].tolist(),
                            col[group : group + 20000].tolist(),
                            enforce[group : group + 20000].tolist(),
                        )
                    )
                )
            fp.write(b"</triangles></mesh></object></resources><build/></model>")
    print("made", target, target.stat().st_size, flush=True)
