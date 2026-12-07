# Operation and telemetry

Run all shell commands from the repository root. The hardware steps below are for bench bring-up; see the [project overview](../README.md) for checks that run without hardware.

Follow [ROADMAP.md](ROADMAP.md) for the simulation-first sequence and measurement procedure. Physical assembly, tuning, and the >98% / >=30% targets still need on-track verification.

## Build and hardware

The v1 setup uses an Arduino Uno R3, QTR-3A analog array, and TB6612FNG differential drive (see [HARDWARE.md](HARDWARE.md)). `reference/original_six_sensor_code.txt` is kept as the original six-channel reference.

```powershell
arduino-cli compile --fqbn arduino:avr:uno --warnings all firmware/LineFollower
```

You can also open `firmware/LineFollower/LineFollower.ino` in the Arduino IDE and pick Uno and your board port. No external firmware libraries are needed. Local CLI/core files live under ignored `build/`.

The default benchmark profile turns off HC-SR04 and TCS34725 so baseline comparisons stay clean. To test them, set `ENABLE_ULTRASONIC` and/or `ENABLE_COLOR` to `1` (or pass compiler flags). The echo driver uses Uno D12 pin-change interrupts, and the TCS34725 driver uses a bounded `Wire` timeout with oscillator startup only in `setup()`. Missing or stale ultrasonic readings pause the motors when enabled. Red markers latch a stop and green markers scale PWM by 80%, though those color thresholds still need physical marker calibration.

## Calibration and operation

Wire D2 through a momentary button to GND. At reset, leaving D3 open picks adaptive mode, while a D3-to-GND jumper picks fixed mode for untethered A/B runs (never wire D3 to battery power). Calibration stays in RAM and clears on reset.

1. Hold all three sensors over a wide white area at operating height. Press D2; sampling takes 2 seconds while the LED blinks.
2. Hold all three over a wide black area. Press D2 and wait for sampling to finish. Every channel needs >=100 ADC counts of contrast to run.
3. Set the robot on the track and press D2 to start. Press again to stop, or reset to recalibrate.

Over 115200-baud serial, the commands are `b` (background), `l` (line), `r` (run), `s` (stop), `a` (adaptive), and `f` (fixed). Changing modes stops the motors and resets ambient offsets. Always test wheel direction and stopping with the wheels off the ground before floor runs.

If you switch to digital comparator sensors, set `ANALOG_SENSORS=false`. Optical ambient adaptation is unavailable in digital mode, so calibration checks for stable opposite levels instead.

## Control and telemetry

`Control.h` handles normalized centroid position, filtered PD feedback, curve slowdown, gated bounded ambient compensation, and an 800 ms latched loss timeout. `Timing.h` handles phase-based 10 ms scheduling, skipped-period counts, and echo edge capture. Sending zero PWM coasts the motors rather than actively braking.

Telemetry snapshots queue every 100 ms and drain only into free UART buffer space. Control runs nominally at 100 Hz and telemetry at 10 Hz, with these columns:

```text
ms,raw_L,raw_C,raw_R,error,seen,pwm_L,pwm_R,dist_cm,color,adaptive,dt_us,max_dt_us,missed_ticks,state,dropped_logs
```

Color enum: `0` = unknown/disabled, `1` = black, `2` = white, `3` = red, `4` = green. Distance `-1` means unavailable. State is `track`, `obstacle`, `red_stop`, or `lost_stop`. `seen` is a sensor flag, not a ground-truth accuracy metric. `max_dt_us` and `missed_ticks` accumulate from run start, and `dropped_logs` counts telemetry backlog or format drops.

```powershell
python scripts/analyze_telemetry.py examples/telemetry/sample_telemetry.csv
python -m unittest discover -s tests -p 'test_*.py' -v
g++ -std=c++11 -Wall -Wextra -pedantic tests/control_test.cpp -o tests/control_test.exe
.\tests\control_test.exe
```

The sample CSV is a parser test file without physical measurement provenance. The analyzer computes time-weighted telemetry proxies without guessing distance or physical pass/fail. For externally measured distance and displacement, pass `--ground-truth --tolerance-mm` using the schema in the roadmap. Serial capture uses `scripts/capture_serial.py` (requires `pyserial`), and overhead camera tracking is a separate physical step.

## Verification status

See [VALIDATION.md](VALIDATION.md) for what has been verified in software and what hardware gates remain. Compilation and host tests do not prove sensor reliability, real loop timing, tracking accuracy, or lighting robustness.
