"""Closed-loop multi-path simulator, trainer, and C++ header exporter."""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np

from v2_core import (
    LineController,
    MAX_WHEEL_RAD_S,
    NUM_SENSORS,
    SENSOR_ANGLES_RAD,
    SENSOR_ARC_R_M,
    SensorCalibrator,
    TRACK_WIDTH_M,
    TinyMLP,
    WHEEL_RADIUS_M,
    clamp,
)


def _catmull_rom(ctrl: list[tuple[float, float]], n_per_seg: int = 30) -> np.ndarray:
    pts = np.asarray(ctrl, dtype=float)
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(n_per_seg):
            t = j / n_per_seg
            t2, t3 = t * t, t * t * t
            p = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(p)
    return np.asarray(out, dtype=float)


def build_tracks() -> dict[str, tuple[np.ndarray, tuple[float, float, float]]]:
    """Return named closed tracks (polyline_Nx2, start_pose (x, y, theta))."""
    t1 = _catmull_rom([
        (-0.45, -0.55), (0.00, -0.55), (0.45, -0.55), (0.70, -0.40),
        (0.72, -0.10), (0.45, 0.12), (0.65, 0.38), (0.42, 0.62),
        (0.00, 0.62), (-0.45, 0.55), (-0.68, 0.28), (-0.55, 0.00), (-0.70, -0.28),
    ])
    t2 = _catmull_rom([
        (-0.40, -0.55), (0.00, -0.55), (0.45, -0.55), (0.68, -0.35),
        (0.35, -0.10), (0.65, 0.18), (0.45, 0.55), (0.10, 0.55),
        (0.00, 0.25), (-0.15, 0.55), (-0.55, 0.50), (-0.70, 0.15),
        (-0.45, -0.15), (-0.68, -0.38),
    ])
    t3_oval = _catmull_rom([
        (-0.40, -0.45), (0.00, -0.45), (0.40, -0.45), (0.65, 0.0), (0.40, 0.45),
        (0.00, 0.45), (-0.40, 0.45), (-0.65, 0.0),
    ])
    return {
        "train_oval_chicane": (t1, (0.0, -0.55, 0.0)),
        "train_hairpin_cross": (t2, (0.0, -0.55, 0.0)),
        "val_fast_oval": (t3_oval, (0.0, -0.45, 0.0)),
    }


def min_dist_to_track(px: np.ndarray, py: np.ndarray, track: np.ndarray) -> np.ndarray:
    """Vectorized minimum distance from points (px, py) to closed track segments."""
    ax, ay = track[:, 0], track[:, 1]
    bx, by = np.roll(ax, -1), np.roll(ay, -1)
    abx, aby = bx - ax, by - ay
    ab2 = abx * abx + aby * aby + 1e-12
    # Broadcast (M, 1) against (1, N)
    apx = px[:, None] - ax[None, :]
    apy = py[:, None] - ay[None, :]
    t = np.clip((apx * abx[None, :] + apy * aby[None, :]) / ab2[None, :], 0.0, 1.0)
    dx = apx - t * abx[None, :]
    dy = apy - t * aby[None, :]
    return np.sqrt(np.min(dx * dx + dy * dy, axis=1))


def sample_sensors(
    x: float, y: float, theta: float, track: np.ndarray,
    bg_val: float, line_val: float, rng: np.random.Generator,
) -> list[float]:
    """Compute raw 11-channel readings along the 80 mm curved arc."""
    angles = np.asarray(SENSOR_ANGLES_RAD) + theta
    sx = x + SENSOR_ARC_R_M * np.cos(angles)
    sy = y + SENSOR_ARC_R_M * np.sin(angles)
    dists = min_dist_to_track(sx, sy, track)
    # 19 mm tape half-width = 9.5 mm, 4 mm sensor footprint Gaussian rolloff
    tape_resp = np.exp(-np.maximum(0.0, dists - 0.0065) ** 2 / (2.0 * 0.005 ** 2))
    raw = bg_val + (line_val - bg_val) * tape_resp + rng.normal(0.0, 8.0, size=NUM_SENSORS)
    return [float(clamp(v, 0.0, 1023.0)) for v in raw]


def run_episode(
    track: np.ndarray,
    start_pose: tuple[float, float, float],
    model: TinyMLP | None = None,
    base_speed: float = 85.0,
    steps: int = 1200,
    seed: int = 0,
    collect: bool = False,
) -> dict:
    rng = np.random.default_rng(seed)
    cal = SensorCalibrator()
    bg_val, line_val = 900.0, 150.0  # White=900, Black=150 (matches inverted IR reflectance)
    cal.set_calibration([bg_val] * NUM_SENSORS, [line_val] * NUM_SENSORS)
    ctrl = LineController(base_speed=base_speed, min_speed=22.0, kp=42.0, kd=1.8)

    x, y, theta = start_pose
    dt = 0.01
    v_l_act, v_r_act = 0.0, 0.0
    cte_list: list[float] = []
    X_data, y_data = [], []
    dist_total = 0.0

    for _ in range(steps):
        raw = sample_sensors(x, y, theta, track, bg_val, line_val, rng)
        strength = cal.normalize(raw, adaptive=True)

        feat = np.asarray(
            strength + [ctrl.prev_err, clamp(ctrl.filtered_d / 10.0, -1.0, 1.0), v_l_act / MAX_WHEEL_RAD_S, v_r_act / MAX_WHEEL_RAD_S],
            dtype=np.float32,
        )
        scale = model.predict(feat[None, :]) if model is not None else 1.0
        v_l_cmd, v_r_cmd, err, state = ctrl.step(strength, dt, speed_scale=scale)

        if collect and state == "track":
            # Safe speed label: fast on straights, slow down cleanly on high error/derivative
            safe_scale = clamp(1.0 - 0.65 * abs(err) - 0.12 * min(abs(ctrl.filtered_d), 3.0), 0.35, 1.0)
            X_data.append(feat)
            y_data.append(safe_scale)

        # First-order motor lag (tau = 0.03 s)
        alpha = dt / 0.03
        v_l_act += alpha * (v_l_cmd - v_l_act)
        v_r_act += alpha * (v_r_cmd - v_r_act)

        v = WHEEL_RADIUS_M * 0.5 * (v_l_act + v_r_act)
        omega = WHEEL_RADIUS_M * (v_r_act - v_l_act) / TRACK_WIDTH_M
        x += v * math.cos(theta) * dt
        y += v * math.sin(theta) * dt
        theta += omega * dt
        dist_total += abs(v) * dt

        cte = float(min_dist_to_track(np.array([x]), np.array([y]), track)[0]) * 1000.0
        cte_list.append(cte)
        if state == "lost_stop" and len(cte_list) > 20:
            break

    return {
        "steps": len(cte_list),
        "distance_m": dist_total,
        "mean_cte_mm": float(np.mean(cte_list)),
        "max_cte_mm": float(np.max(cte_list)),
        "completed": len(cte_list) == steps,
        "X": X_data,
        "y": y_data,
    }


def main() -> None:
    tracks = build_tracks()
    X_all, y_all = [], []
    for i, name in enumerate(["train_oval_chicane", "train_hairpin_cross"]):
        tr, pose = tracks[name]
        res = run_episode(tr, pose, model=None, base_speed=80.0, steps=1500, seed=i, collect=True)
        X_all.extend(res["X"])
        y_all.extend(res["y"])
        print(f"[collect] {name}: steps={res['steps']} dist={res['distance_m']:.2f}m cte={res['mean_cte_mm']:.1f}mm")

    mlp = TinyMLP()
    loss = mlp.fit(np.asarray(X_all), np.asarray(y_all), epochs=150, lr=0.05)
    print(f"[train] samples={len(X_all)} final_mse={loss:.5f}")

    val_tr, val_pose = tracks["val_fast_oval"]
    val_res = run_episode(val_tr, val_pose, model=mlp, base_speed=95.0, steps=1200, seed=99)
    print(
        f"[val] val_fast_oval: completed={val_res['completed']} "
        f"dist={val_res['distance_m']:.2f}m mean_cte={val_res['mean_cte_mm']:.1f}mm "
        f"max_cte={val_res['max_cte_mm']:.1f}mm"
    )

    root = Path(__file__).resolve().parent.parent
    mlp.save(root / "sim" / "model_weights.json")
    mlp.export_c_header(root / "firmware" / "LineFollowerV2" / "ModelWeights.h")
    print("Exported sim/model_weights.json and firmware/LineFollowerV2/ModelWeights.h")


if __name__ == "__main__":
    main()
