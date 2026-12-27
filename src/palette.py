import numpy as np

from env import a, files, settings

samples = ["#E29685", "#DC7E71", "#E7AA1E", "#D05A56", "#7D5643", "#BABEC1"]
n = len(samples) + 5
c = {}
for k, v in a.items():
    if isinstance(v, list):
        if len(v) == 30:
            v = v[:n]
        elif len(v) == 32:
            v = v[: n + 1] + [v[-1]]
        elif len(v) == 60:
            v = v[: 2 * n]
        elif len(v) == 900:
            v = np.array(v).reshape(30, 30)[:n, :n].flatten().tolist()
    c[k] = v


def recipe(i, color):
    for f in files[1:-1]:
        b = settings(f)
        if color in b["filament_colour"]:
            idx = b["filament_colour"].index(color)
            ids = [
                a["filament_colour"][:5].index(b["filament_colour"][int(x) - 1]) + 1
                for x in b["filament_mixed_components"][idx].split(",")
            ]
            for key in ["filament_colour", "default_filament_colour"]:
                c[key][i] = color
            c["filament_mixed_components"][i] = ",".join(map(str, ids))
            c["filament_mixed_sublayer_ratios"][i] = b[
                "filament_mixed_sublayer_ratios"
            ][idx]
            return f.name
    raise ValueError(color)


refs = [recipe(i, s) for i, s in enumerate(samples, 5)]
changes = dict(
    enable_support="1",
    support_type="tree(auto)",
    support_threshold_angle="32",
    support_on_build_plate_only="1",
    support_filament="1",
    support_interface_filament="1",
    support_top_z_distance="0.24",
    support_bottom_z_distance="0.24",
    support_object_xy_distance="0.35",
    support_interface_top_layers="2",
    brim_type="outer_only",
    brim_width="6",
    brim_object_gap="0.1",
    sparse_infill_pattern="gyroid",
    sparse_infill_density="10%",
    wall_loops="3",
    seam_position="back",
    wall_generator="arachne",
    enable_prime_tower="1",
    prime_tower_width="60",
    enable_mixed_color_sublayer="1",
)
assert not set(changes) - a.keys(), set(changes) - a.keys()
c.update(changes)
c["print_settings_id"] = "Parts in Color 0.24 P3C"
c["wipe_tower_x"] = ["174"]
c["wipe_tower_y"] = ["17"]
c["different_settings_to_system"][0] = ";".join(
    sorted(set(c["different_settings_to_system"][0].split(";")) | set(changes))
)
