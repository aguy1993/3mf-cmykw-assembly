from copy import deepcopy

import numpy as np

from palette import c as palette_config
from env import a, h


def compact(width):
    cfg = deepcopy(palette_config)
    mod = dict(
        prime_tower_width=str(width),
        sparse_infill_speed=["120"],
        internal_solid_infill_speed=["100"],
        support_on_build_plate_only="0",
        support_threshold_angle="35",
        support_interface_spacing="0.3",
        tree_support_branch_diameter="2.5",
        tree_support_branch_distance="4",
    )
    for k in (
        "prime_tower_enable_framework",
        "prime_tower_extra_rib_length",
        "prime_tower_flat_ironing",
        "prime_tower_line_ironing",
        "prime_tower_infill_gap",
    ):
        mod[k] = h[k]
    cfg.update(mod)
    cfg["different_settings_to_system"][0] = ";".join(
        sorted(
            (set(cfg["different_settings_to_system"][0].split(";")) | set(mod)) - {""}
        )
    )
    cfg["wipe_tower_x"] = ["167"]
    cfg["wipe_tower_y"] = ["28"]
    for i in range(len(cfg["filament_colour"])):
        cfg["filament_prime_volume"][i] = "5"
        cfg["different_settings_to_system"][i + 1] = "filament_prime_volume"
    return cfg


def petconf(w=30):
    c = compact(w)
    for k, v in c.items():
        if not isinstance(v, list):
            continue
        t = h.get(k)
        if len(v) == 11:
            val = t[5 * (len(t) // 24)] if t else v[0]
            v.insert(5, val)
        elif len(v) == 13:
            v.insert(6, t[6] if t else "")
        elif len(v) == 5:
            v.append(h[k][5] if len(h[k]) == 7 else "Standard")
        elif len(v) == 22:
            v[10:10] = h[k][10:12]
        elif len(v) == 121:
            # dedicated physical PETG, keep the known PLA pair matrix
            m = np.array(v, dtype=object).reshape(11, 11)
            f = np.full((12, 12), "900", dtype=object)
            f[5, 5] = "0"
            s = [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11]
            f[np.ix_(s, s)] = m
            c[k] = f.ravel().tolist()
    c["extruder_nozzle_count"] = ["6"]
    c["filament_self_index"] = [str(i + 1) for i in range(12)]
    c["filament_nozzle_map"] = [str(i + 1) for i in range(6)] + ["1"] * 6
    c["default_filament_colour"][5] = c["filament_colour"][5]
    assert c["filament_type"][5] == "PETG" and c["filament_ids"][5] == "GFG00"
    assert (
        c["nozzle_temperature"][5] == "255"
        and c["filament_extruder_variant"][5] == "Direct Drive Standard"
    )
    assert (
        c["filament_mixed_components"][6:]
        == palette_config["filament_mixed_components"][5:]
    )
    mod = {
        k: h[k]
        for k in [
            "support_base_pattern",
            "support_top_z_distance",
            "support_interface_speed",
            "support_interface_filament",
            "support_interface_pattern",
            "support_interface_spacing",
            "support_interface_top_layers",
            "support_interface_bottom_layers",
            "independent_support_layer_height",
            "support_bottom_z_distance",
        ]
    }
    mod.update(
        support_base_pattern=a["support_base_pattern"],
        support_threshold_angle="30",
        tree_support_branch_distance=h["tree_support_branch_distance"],
        tree_support_branch_diameter=h["tree_support_branch_diameter"],
    )
    c.update(mod)
    c["support_filament"] = "1"
    c["different_settings_to_system"][0] = ";".join(
        sorted((set(c["different_settings_to_system"][0].split(";")) | set(mod)) - {""})
    )
    c["print_settings_id"] = "Parts in Color 0.24 P3C PETG"
    return c


def select(mode):
    if mode == "petg":
        return petconf()
    if mode == "pla":
        return compact(35)
    if mode != "strip":
        raise ValueError(mode)
    conf = compact(45)
    params = dict(
        enable_support="0",
        brim_type="no_brim",
        wall_loops="2",
        top_shell_layers="2",
        bottom_shell_layers="2",
        top_shell_thickness="0.48",
        bottom_shell_thickness="0",
        top_color_penetration_layers="2",
        bottom_color_penetration_layers="2",
    )
    conf.update(params)
    conf["different_settings_to_system"][0] = ";".join(
        sorted(
            (set(conf["different_settings_to_system"][0].split(";")) | set(params))
            - {""}
        )
    )
    conf["print_settings_id"] = "CMYKW 0.24 short swatches"

    return conf
