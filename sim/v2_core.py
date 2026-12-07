"""Shared 11-channel calibration, PD+recovery control, and TinyMLP speed-cap."""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np


NUM_SENSORS = 11
MAX_WHEEL_RAD_S = 104.72  # 1000 RPM GA12-N20 limit
WHEEL_RADIUS_M = 0.017    # 34 mm wheel
TRACK_WIDTH_M = 0.090     # 90 mm wheel-center spacing
SENSOR_ARC_R_M = 0.080    # 80 mm curved wing radius
SENSOR_ANGLES_RAD = [math.radians(30.0 - 6.0 * i) for i in range(NUM_SENSORS)]
SENSOR_WEIGHTS = [1.0 - 2.0 * i / (NUM_SENSORS - 1) for i in range(NUM_SENSORS)]


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


class SensorCalibrator:
    """Two-point per-channel reflectance calibration with bounded ambient compensation."""

    def __init__(self, n: int = NUM_SENSORS, min_span: float = 50.0) -> None:
        self.n = n
        self.min_span = min_span
        self.bg = [0.0] * n
        self.line = [1000.0] * n
        self.ambient = [0.0] * n
        self.valid = False

    def set_calibration(self, bg: list[float], line: list[float]) -> bool:
        if len(bg) != self.n or len(line) != self.n:
            return False
        if any(abs(l - b) < self.min_span for b, l in zip(bg, line)):
            return False
        self.bg = [float(x) for x in bg]
        self.line = [float(x) for x in line]
        self.ambient = [0.0] * self.n
        self.valid = True
        return True

    def normalize(self, raw: list[float], adaptive: bool = True) -> list[float]:
        out = []
        for i, r in enumerate(raw):
            span = self.line[i] - self.bg[i]
            if abs(span) < self.min_span:
                out.append(0.0)
                continue
            amb = self.ambient[i] if adaptive else 0.0
            raw_norm = (r - self.bg[i] - amb) / span
            s = clamp(raw_norm, 0.0, 1.0)
            if adaptive and -0.25 < raw_norm < 0.15:
                lim = 0.15 * abs(span)
                target = clamp(r - self.bg[i], -lim, lim)
                self.ambient[i] += 0.002 * (target - self.ambient[i])
            out.append(s)
        return out

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({"bg": self.bg, "line": self.line}, indent=2))

    def load(self, path: str | Path) -> bool:
        data = json.loads(Path(path).read_text())
        return self.set_calibration(data["bg"], data["line"])


class LineController:
    """11-channel centroid PID controller + dynamic speed + bounded line-loss recovery."""

    def __init__(
        self,
        base_speed: float = 65.0,
        min_speed: float = 22.0,
        kp: float = 42.0,
        ki: float = 4.0,
        kd: float = 1.8,
        integral_limit: float = 0.25,
        lost_timeout_s: float = 0.8,
    ) -> None:
        self.base_speed = base_speed
        self.min_speed = min_speed
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.integral_limit = integral_limit
        self.lost_timeout_s = lost_timeout_s
        self.prev_err = 0.0
        self.integral = 0.0
        self.filtered_d = 0.0
        self.lost_s = 0.0
        self.had_line = False

    def reset(self) -> None:
        self.prev_err = 0.0
        self.integral = 0.0
        self.filtered_d = 0.0
        self.lost_s = 0.0
        self.had_line = False

    def step(
        self,
        strength: list[float],
        dt: float,
        speed_scale: float = 1.0,
    ) -> tuple[float, float, float, str]:
        """Return (v_left_rad_s, v_right_rad_s, err, state)."""
        total = sum(strength)
        seen = max(strength) > 0.35 if strength else False

        if seen and total > 1e-6:
            err = sum(w * s for w, s in zip(SENSOR_WEIGHTS, strength)) / total
            if not self.had_line:
                self.integral = 0.0
                self.filtered_d = 0.0
                self.prev_err = err
            self.integral = clamp(self.integral + err * dt, -self.integral_limit, self.integral_limit)
            rate = (err - self.prev_err) / max(dt, 1e-4)
            self.filtered_d += 0.25 * (rate - self.filtered_d)
            self.prev_err = err
            self.lost_s = 0.0
            self.had_line = True

            corr = self.kp * err + self.ki * self.integral + self.kd * self.filtered_d
            target_base = self.base_speed * clamp(speed_scale, 0.35, 1.0)
            base = max(self.min_speed, target_base - 22.0 * abs(err))
            v_l = clamp(base - corr, -MAX_WHEEL_RAD_S, MAX_WHEEL_RAD_S)
            v_r = clamp(base + corr, -MAX_WHEEL_RAD_S, MAX_WHEEL_RAD_S)
            return v_l, v_r, err, "track"

        if not self.had_line:
            return 0.0, 0.0, self.prev_err, "lost_stop"

        self.lost_s += dt
        if self.lost_s <= self.lost_timeout_s:
            direction = 1.0 if self.prev_err >= 0.0 else -1.0
            return -24.0 * direction, 24.0 * direction, self.prev_err, "search"
        return 0.0, 0.0, self.prev_err, "lost_stop"


class TinyMLP:
    """15 -> 16 (tanh) -> 1 (sigmoid) speed-cap predictor exportable to ESP32 C++."""

    def __init__(self, in_dim: int = 15, hidden: int = 16, seed: int = 42) -> None:
        rng = np.random.default_rng(seed)
        self.w1 = rng.normal(0.0, 0.25, (in_dim, hidden)).astype(np.float32)
        self.b1 = np.zeros(hidden, dtype=np.float32)
        self.w2 = rng.normal(0.0, 0.25, (hidden, 1)).astype(np.float32)
        self.b2 = np.zeros(1, dtype=np.float32)

    @staticmethod
    def _sigmoid(x: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-np.clip(x, -15.0, 15.0)))

    def predict(self, x: np.ndarray) -> float:
        h = np.tanh(x @ self.w1 + self.b1)
        y = float(self._sigmoid(h @ self.w2 + self.b2).reshape(-1)[0])
        return 0.35 + 0.65 * y  # speed scale in [0.35, 1.0]

    def fit(self, X: np.ndarray, y: np.ndarray, epochs: int = 120, lr: float = 0.03) -> float:
        # Target y is speed scale in [0.35, 1.0]; map to sigmoid target [0, 1]
        t = np.clip((y - 0.35) / 0.65, 0.0, 1.0).reshape(-1, 1).astype(np.float32)
        X32 = X.astype(np.float32)
        n = len(X32)
        loss = 0.0
        for _ in range(epochs):
            h = np.tanh(X32 @ self.w1 + self.b1)
            out = self._sigmoid(h @ self.w2 + self.b2)
            diff = out - t
            loss = float(np.mean(diff ** 2))
            d_out = (2.0 / n) * diff * out * (1.0 - out)
            d_w2 = h.T @ d_out
            d_b2 = np.sum(d_out, axis=0)
            d_h = (d_out @ self.w2.T) * (1.0 - h ** 2)
            d_w1 = X32.T @ d_h
            d_b1 = np.sum(d_h, axis=0)
            self.w2 -= lr * d_w2
            self.b2 -= lr * d_b2
            self.w1 -= lr * d_w1
            self.b1 -= lr * d_b1
        return loss

    def save(self, path: str | Path) -> None:
        payload = {
            "w1": self.w1.tolist(),
            "b1": self.b1.tolist(),
            "w2": self.w2.tolist(),
            "b2": self.b2.tolist(),
        }
        Path(path).write_text(json.dumps(payload))

    @classmethod
    def load(cls, path: str | Path) -> "TinyMLP":
        data = json.loads(Path(path).read_text())
        m = cls(len(data["w1"]), len(data["b1"]))
        m.w1 = np.asarray(data["w1"], dtype=np.float32)
        m.b1 = np.asarray(data["b1"], dtype=np.float32)
        m.w2 = np.asarray(data["w2"], dtype=np.float32)
        m.b2 = np.asarray(data["b2"], dtype=np.float32)
        return m

    def export_c_header(self, path: str | Path) -> None:
        def fmt_2d(arr: np.ndarray) -> str:
            rows = [", ".join(f"{v:.6f}f" for v in row) for row in arr]
            return "{\n  " + ",\n  ".join("{" + r + "}" for r in rows) + "\n}"

        def fmt_1d(arr: np.ndarray) -> str:
            return "{" + ", ".join(f"{v:.6f}f" for v in arr.ravel()) + "}"

        in_d, hid_d = self.w1.shape
        code = f"""#pragma once
// Auto-generated by sim/v2_core.py from multi-path simulation training.
#include <math.h>

constexpr int ML_IN_DIM = {in_d};
constexpr int ML_HIDDEN_DIM = {hid_d};

static const float ML_W1[ML_IN_DIM][ML_HIDDEN_DIM] = {fmt_2d(self.w1)};
static const float ML_B1[ML_HIDDEN_DIM] = {fmt_1d(self.b1)};
static const float ML_W2[ML_HIDDEN_DIM] = {fmt_1d(self.w2)};
static const float ML_B2 = {float(self.b2[0]):.6f}f;

inline float mlPredictSpeedScale(const float x[ML_IN_DIM]) {{
  float h[ML_HIDDEN_DIM];
  for (int j = 0; j < ML_HIDDEN_DIM; ++j) {{
    float acc = ML_B1[j];
    for (int i = 0; i < ML_IN_DIM; ++i) {{
      acc += x[i] * ML_W1[i][j];
    }}
    h[j] = tanhf(acc);
  }}
  float out = ML_B2;
  for (int j = 0; j < ML_HIDDEN_DIM; ++j) {{
    out += h[j] * ML_W2[j];
  }}
  if (out < -15.0f) out = -15.0f;
  if (out > 15.0f) out = 15.0f;
  const float sig = 1.0f / (1.0f + expf(-out));
  return 0.35f + 0.65f * sig;
}}
"""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(code)
