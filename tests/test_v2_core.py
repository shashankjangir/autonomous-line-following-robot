"""Unit and closed-loop tests for the v2 11-sensor controller and TinyMLP."""

from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim"))

from multipath_sim import build_tracks, run_episode  # noqa: E402
from v2_core import LineController, NUM_SENSORS, SensorCalibrator, TinyMLP  # noqa: E402


class V2CoreTests(unittest.TestCase):
    def test_calibration_rejects_low_contrast_and_normalizes(self) -> None:
        cal = SensorCalibrator()
        self.assertFalse(cal.set_calibration([500.0] * NUM_SENSORS, [510.0] * NUM_SENSORS))
        self.assertTrue(cal.set_calibration([900.0] * NUM_SENSORS, [150.0] * NUM_SENSORS))
        raw = [900.0] * NUM_SENSORS
        raw[5] = 150.0
        s = cal.normalize(raw, adaptive=False)
        self.assertAlmostEqual(s[5], 1.0, places=4)
        self.assertAlmostEqual(s[0], 0.0, places=4)

        # Out-of-band glare (raw_norm < -0.25) must not drift ambient; in-band must.
        glare = [900.0] * NUM_SENSORS
        glare[0] = 1200.0  # span = -750 => raw_norm = -0.40
        glare[1] = 850.0   # raw_norm = +0.067
        cal.normalize(glare, adaptive=True)
        self.assertEqual(cal.ambient[0], 0.0)
        self.assertNotEqual(cal.ambient[1], 0.0)

    def test_controller_steering_and_lost_stop(self) -> None:
        ctrl = LineController()
        # Line on left (ir0..ir1) -> positive error -> turn left (v_l < v_r)
        s_left = [1.0, 0.8] + [0.0] * (NUM_SENSORS - 2)
        for _ in range(40):
            v_l, v_r, err, state = ctrl.step(s_left, 0.01)
        self.assertEqual(state, "track")
        self.assertGreater(err, 0.5)
        self.assertLess(v_l, v_r)
        self.assertLessEqual(abs(ctrl.integral), ctrl.integral_limit)

        # Lose line for > 800 ms -> lost_stop
        zeros = [0.0] * NUM_SENSORS
        for _ in range(85):
            v_l, v_r, _, state = ctrl.step(zeros, 0.01)
        self.assertEqual(state, "lost_stop")
        self.assertEqual((v_l, v_r), (0.0, 0.0))

    def test_tiny_mlp_fit_and_c_export(self) -> None:
        mlp = TinyMLP(seed=7)
        X = np.random.default_rng(7).normal(0.0, 1.0, (40, 15)).astype(np.float32)
        y = np.full(40, 0.7, dtype=np.float32)
        loss = mlp.fit(X, y, epochs=30, lr=0.05)
        self.assertLess(loss, 0.1)
        with tempfile.TemporaryDirectory() as td:
            hdr = Path(td) / "ModelWeights.h"
            mlp.export_c_header(hdr)
            text = hdr.read_text()
            self.assertIn("mlPredictSpeedScale", text)
            self.assertIn("ML_W1", text)

    def test_closed_loop_multipath_sim_completes(self) -> None:
        tracks = build_tracks()
        tr, pose = tracks["val_fast_oval"]
        res = run_episode(tr, pose, model=None, base_speed=75.0, steps=400, seed=1)
        self.assertTrue(res["completed"])
        self.assertLess(res["mean_cte_mm"], 10.0)


if __name__ == "__main__":
    unittest.main()
