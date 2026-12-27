import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base), str(base / "src")]
from extract import check_pose, profile
from pipeline import inspect
from registration import fit_landmarks, opposed_normals


class Checks(unittest.TestCase):
    def test_repeated_components(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "demo.3mf"
            with zipfile.ZipFile(file, "w") as z:
                z.writestr(
                    "3D/3dmodel.model",
                    '<model xmlns="urn:test"><resources><object id="1"><mesh/></object><object id="2"><components><component objectid="1"/><component objectid="1"/></components></object></resources><build><item objectid="2"/><item objectid="1"/></build></model>',
                )
            self.assertEqual(inspect(file)["instances"], 3)

    def test_profile(self):
        parts = profile["original_mesh_poses"]
        self.assertEqual(len(parts), 39)
        self.assertEqual(
            set(r["id"] for r in parts) - set(profile["parts_in_print"]), {"54"}
        )
        self.assertEqual(
            [r["id"] for r in parts if r["id"] != "54"], profile["parts_in_print"]
        )
        self.assertEqual(len(profile["parts_in_print"]), 38)
        for row in parts:
            check_pose(row)

    def test_nonrigid(self):
        for scale in (1.02, -1, 0):
            with self.assertRaises(ValueError):
                check_pose(
                    {"id": "x", "R": np.diag([1.0, scale, 1.0]), "t": [0.0, 0.0, 0.0]}
                )

    def test_alignment(self):
        p = np.array([[0, 1, 0], [2, 1, 2], [0, 2, 0], [1, 2, 1]], float)
        q = p[:, [2, 0, 1]] + [1, 2, 3]
        r, t, rms = fit_landmarks(p, q)
        self.assertLess(rms, 1e-8)
        self.assertAlmostEqual(np.linalg.det(r), 1)
        self.assertLess(opposed_normals([0, 0, 1], [-1, 0, 0], r), 1.0e-5)

    def test_underconstrained(self):
        with self.assertRaises(ValueError):
            fit_landmarks(np.eye(3) * 0, np.eye(3))

    def test_mirrored(self):
        p = np.vstack([np.eye(3), np.zeros(3)])
        r, t, e = fit_landmarks(p, p * [-1, 1, 1])
        self.assertGreater(e, 0.1)
        self.assertAlmostEqual(np.linalg.det(r), 1)


if __name__ == "__main__":
    unittest.main()
