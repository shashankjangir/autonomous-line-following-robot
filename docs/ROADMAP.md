# Engineering roadmap

Updated 15 October 2026. This is my implementation and validation plan. The >98% accuracy and >=30% deviation reduction numbers are acceptance targets, not measured results yet.

## 0. Simulation-first workflow

Repo setup and host tests are in place, and the [Wokwi firmware demo](WOKWI.md) covers calibration, steering, and line-loss recovery checks. Before moving to physical Phases 1-5 below, the software milestones are:

1. Initial Wokwi check (done): [Uno firmware in Wokwi](https://wokwi.com/projects/477942843163696129) using potentiometers for analog sensor inputs and serial telemetry for motor commands.
2. Closed-loop multi-path track simulator in Python (`sim/`): differential-drive kinematics, 8-16 reflectance channels, virtual encoders, and two-point sensor and motor calibration with recorded geometry, timesteps, and seeds.
3. Sim-to-real speed-cap policy: train and validate `TinyMLP` across varied simulated tracks (curves, hairpins, S-bends, crossings, gaps, lighting offsets, and noise), keeping failed runs and scoring ground truth from simulated pose.
4. Hardware upgrade to the India-sourced ESP32 v2 platform ([HARDWARE.md](HARDWARE.md), [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md)): ESP32 DevKit, 8-16 channel IR array (SmartElex RLS-08 + CD74HC4067 mux), 1000 RPM GA12-N20 encoder motors, 34 mm wheels, and 2S LiPo with dual buck regulators. Recalibrate sensors and encoder speed maps on hardware, then run shadow-mode checks before active control.

Manual knob sweeps only verify firmware logic; autonomous tracking needs closed-loop simulation and physical runs.

## 1. Scope and specification (v1 baseline)

The v1 baseline is a differential-drive Arduino Uno robot with calibrated QTR-3A analog inputs, TB6612FNG motor outputs, PD steering, dynamic PWM, bounded recovery, and adaptive ambient compensation. The original six-channel sketch stays in `reference/original_six_sensor_code.txt`. Ultrasonic and color features are compiled out by default in the benchmark build so they do not alter speed or stop behavior between fixed and adaptive runs.

| Requirement | Implementation / acceptance evidence | Current status |
|---|---|---|
| Three-channel calibration | Each channel measures background/line for 2 s; absolute contrast >=100 ADC counts; motors inhibited until valid | Implemented; physical calibration pending |
| 100 Hz control | Phase-based 10,000 us scheduler; no ultrasonic pulseIn; record dt_us, max_dt_us and missed_ticks | Build/tests passed; actual timing unverified |
| PD and dynamic PWM | Normalized centroid, filtered derivative, bounded signed motor commands | Implemented; gains require track tuning |
| >98% path accuracy | Measured distance within a predeclared physical tolerance / all measured travel | Pending physical trials |
| >=30% deviation reduction | Matched fixed/adaptive external cross-track MAE, same course/lighting/tolerance | Pending physical trials |
| Honest results | Telemetry proxies cannot establish distance or physical MAE; retain failed runs | Analyzer and regression tests implemented |

## 2. Control mathematics

For each channel, `span = line - background` and `s = clamp((raw - background - ambient)/span, 0, 1)`. Both polarities work, with `|span| >= 100`. Fixed mode skips `ambient`.

A line is acquired when at least one channel exceeds 0.5. While acquired, `e = (s_right - s_left)/(s_left + s_center + s_right)`, where positive `e` turns right. This is a normalized sensor-space proxy rather than millimeters, and three sensors cannot disambiguate symmetric patterns or crossings.

At nominal 10 ms ticks:

- `rate = (e - previous_e) / elapsed_seconds`
- `filtered_rate += 0.25 * (rate - filtered_rate)`
- `correction = 115 * e + 2.0 * filtered_rate`
- `base_PWM = 140 - 65 * |e|`
- `left/right = clamp(base_PWM +/- correction, -255, 255)`

These are starting gains, not final tuned values. Reverse PWM is allowed on sharp turns. On line loss, the controller searches toward the last error side for up to 800 ms, then latches a stop; starting without a line stops immediately, and reacquisition resets derivative history.

Ambient adaptation runs per channel when its unclamped normalized value sits strictly between -0.25 and 0.15, regardless of whether the other channels see background. It sets `target = clamp(raw - background, -0.15*|span|, +0.15*|span|)` and updates `ambient += 0.002*(target - ambient)` (about a 5-second time constant at 100 Hz while the gate is open). That handles gradual baseline drift without claiming immunity to direct sunlight, glare, or saturation.

## 3. Measurement definitions

### Physical path accuracy

Measure position using calibrated overhead video or another independent reference, logging cumulative travel `d` in meters and signed cross-track displacement in millimeters. Fix `tolerance_mm` before testing and keep it identical across modes.

`D_total = sum(delta_d)` and `D_right = sum(delta_d * I(|cross_track_mm| <= tolerance_mm))`, with `Accuracy = 100 * D_right / D_total`. The target is strictly `>98%`. The analyzer integrates each interval using the earlier sample's error, so sample densely around corners. Report lap completion, elapsed time, and interventions alongside accuracy so an early stop cannot look like a full-course pass.

Because v1 has no wheel encoders, PWM is not wheel speed and onboard logs cannot measure distance. `seen` and normalized error are diagnostics only, and logs are decimated to 10 Hz even though the control loop targets 100 Hz.

### Physical deviation reduction

Compute time-weighted external `MAE = sum(|cross_track_mm| * delta_t) / sum(delta_t)` across the full run, including recovery and stopped periods. `Reduction = 100 * (MAE_fixed - MAE_adaptive) / MAE_fixed` (undefined if `MAE_fixed` is zero). The target is `>=30%`.

Telemetry-only MAE is reported in normalized units over acquired intervals alongside acquisition coverage. Loss periods hold stale error and are not counted as zero-error tracking.

Run at least ten matched pairs per lighting condition in alternating mode order, reporting mean, spread, and all failures. Only record lux when measured with a meter.

## 4. Physical roadmap and gates

### Phase 1: Hardware and track (pending physical work)

- Follow [HARDWARE.md](HARDWARE.md), checking common ground and supply voltages with motors disconnected.
- Mount QTR-3A ~3 mm above the floor and 25-35 mm ahead of the axle.
- Build an 8-12 m closed track with 19 mm matte black tape on white matte material: two >=1.5 m straights, >=30 cm-radius bends, two ~15 cm-radius quarter turns, and an S-curve. Measure the centerline length.
- Save photos of wiring, sensor height, layout, and measured voltages.

### Phase 2: Firmware, calibration, and bench checks

- Compile the baseline profile with the command in `README.md` and upload to the Uno port.
- Calibrate all three sensors over a wide white sample, then a wide black sample at operating height.
- With wheels raised, check forward direction, left/right steering, button stop, and the 800 ms line-loss timeout.
- D3 open at reset selects adaptive mode; D3 grounded selects fixed mode. D2 cycles background calibration, line calibration, run, and stop. Serial `a`/`f` also switch modes and stop the motors.

### Phase 3: Baseline tracking and timing

- Start at low PWM and tune one gain at a time, logging each change (lower `Kp` for sustained oscillation; lower speed before raising `Kd` for overshoot).
- Complete at least three full laps before starting comparison trials, recording completions and interventions.
- Check `max_dt_us` and `missed_ticks` under load (or use a logic analyzer for strict timing verification).

### Phase 4: Paired illumination trials and analysis

- Hold gains, track, battery window, tolerance, sensor height, and calibration steps fixed across both modes.
- Test room lighting, a repeatable shadow/spotlight setup, and a repeatable glare gradient with an identical warm-up protocol.
- Measure untethered runs with overhead video so a USB cable does not drag on the chassis (note that opening serial on Uno also resets the board).
- Save raw video and logs per run (see [logs/README.md](../logs/README.md)).

```powershell
# Bench capture; replace COM5 with the actual port. Requires pyserial.
python scripts/capture_serial.py --port COM5 --seconds 120 logs/bench_fixed_01.csv
# Diagnostic proxy only (no physical pass/fail)
python scripts/analyze_telemetry.py logs/bench_fixed_01.csv
# External measurement schema: ms,distance_m,cross_track_mm,adaptive
# 5 mm below is an example; choose and document your tolerance before testing.
python scripts/analyze_telemetry.py logs/fixed_ground_truth.csv logs/adaptive_ground_truth.csv --ground-truth --tolerance-mm 5
```

Gate: repeatable distance accuracy `>98%` with full-course completion and physical MAE reduction `>=30%`.

### Phase 5: Report and summary

- Archive firmware/profile, gains, raw evidence, calibration records, timing data, all completed and failed runs, and computed metrics.
- Document how tolerance was chosen, lighting conditions, variation across runs, and remaining limits.
- Keep summary claims strictly tied to what has been measured (right now: three-channel calibrated reflectance sensing, PD steering, dynamic PWM, and bounded adaptive background compensation).

## 5. Technical notes

When explaining the controller, stick to the equations above and be explicit about what is simulated vs. measured on hardware. Dynamic PWM slows the robot into curves to help cornering, and ambient adaptation is a slow bounded drift filter, not universal optical-noise immunity.
