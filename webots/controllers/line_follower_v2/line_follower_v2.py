"""Webots R2027a controller using shared 11-ch calibration, PD+PI, and TinyMLP."""

from __future__ import annotations

import csv
from pathlib import Path
import sys
import numpy as np
from controller import Robot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "sim"))

from v2_core import (  # noqa: E402
    LineController,
    MAX_WHEEL_RAD_S,
    NUM_SENSORS,
    SensorCalibrator,
    TinyMLP,
    clamp,
)


TIME_STEP = 10  # 100 Hz


def main() -> None:
    robot = Robot()
    dt = TIME_STEP / 1000.0

    left_motor = robot.getDevice("left_motor")
    right_motor = robot.getDevice("right_motor")
    left_motor.setPosition(float("inf"))
    right_motor.setPosition(float("inf"))
    left_motor.setVelocity(0.0)
    right_motor.setVelocity(0.0)

    left_enc = robot.getDevice("left_encoder")
    right_enc = robot.getDevice("right_encoder")
    left_enc.enable(TIME_STEP)
    right_enc.enable(TIME_STEP)

    sensors = [robot.getDevice(f"ir{i}") for i in range(NUM_SENSORS)]
    for s in sensors:
        s.enable(TIME_STEP)

    cal = SensorCalibrator(n=NUM_SENSORS, min_span=50.0)
    s_min = [float("inf")] * NUM_SENSORS
    s_max = [float("-inf")] * NUM_SENSORS

    ctrl = LineController(base_speed=85.0, min_speed=22.0, kp=42.0, kd=1.8)
    weights_path = ROOT / "sim" / "model_weights.json"
    model = TinyMLP.load(weights_path) if weights_path.exists() else None

    log_path = ROOT / "logs" / "webots_run.csv"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("w", newline="")
    writer = csv.writer(log_file)
    writer.writerow(["ms", "state", "err", "vL_cmd", "vR_cmd", "vL_meas", "vR_meas", "ml_scale"])

    prev_enc_l, prev_enc_r = 0.0, 0.0
    step_count = 0

    try:
        while robot.step(TIME_STEP) != -1:
            raw = [s.getValue() for s in sensors]
            for i, v in enumerate(raw):
                s_min[i] = min(s_min[i], v)
                s_max[i] = max(s_max[i], v)
            # In Webots IR sensors, bright floor = s_max, dark tape = s_min
            if all((mx - mn) >= 50.0 for mn, mx in zip(s_min, s_max)):
                cal.bg = list(s_max)
                cal.line = list(s_min)
                cal.valid = True

            strength = cal.normalize(raw, adaptive=True) if cal.valid else [0.0] * NUM_SENSORS

            enc_l, enc_r = left_enc.getValue(), right_enc.getValue()
            v_l_meas = (enc_l - prev_enc_l) / dt if step_count > 0 else 0.0
            v_r_meas = (enc_r - prev_enc_r) / dt if step_count > 0 else 0.0
            prev_enc_l, prev_enc_r = enc_l, enc_r

            scale = 1.0
            if model is not None and cal.valid:
                feat = np.asarray(
                    strength + [
                        ctrl.prev_err,
                        clamp(ctrl.filtered_d / 10.0, -1.0, 1.0),
                        clamp(v_l_meas / MAX_WHEEL_RAD_S, -1.0, 1.0),
                        clamp(v_r_meas / MAX_WHEEL_RAD_S, -1.0, 1.0),
                    ],
                    dtype=np.float32,
                )
                scale = model.predict(feat)

            v_l_cmd, v_r_cmd, err, state = ctrl.step(strength, dt, speed_scale=scale)
            left_motor.setVelocity(v_l_cmd)
            right_motor.setVelocity(v_r_cmd)

            step_count += 1
            if step_count % 10 == 0:
                ms = int(round(robot.getTime() * 1000.0))
                writer.writerow([ms, state, f"{err:.4f}", f"{v_l_cmd:.2f}", f"{v_r_cmd:.2f}", f"{v_l_meas:.2f}", f"{v_r_meas:.2f}", f"{scale:.3f}"])
                print(f"t={robot.getTime():.2f}s state={state} err={err:+.3f} scale={scale:.2f} vL={v_l_cmd:+.1f} vR={v_r_cmd:+.1f}")
    finally:
        log_file.close()


if __name__ == "__main__":
    main()
