# Validation log (15 October 2026)

I reorganized the repo by moving documentation under `docs/`, archiving the original sketch in `reference/`, and placing the parser sample under `examples/telemetry/`, along with portable host checks and GitHub Actions workflows. The [Wokwi firmware demo](WOKWI.md) covers calibration, steering, and line-loss recovery; moving-robot track simulation is the next step.

All 12 Python tests (now 16 with v2) and the C++ checks passed both in the workspace and in a clean publishable copy. I also verified local Markdown links, file sizes, basic credential/path patterns, and `.gitignore` rules.

## Software checks

| Check | Result |
|---|---|
| Uno baseline firmware, Arduino AVR core 1.8.8 | Compiles: 12,308 bytes flash; 680 bytes global RAM |
| Uno with ultrasonic and color enabled | Compiles: 15,086 bytes flash; 808 bytes global RAM |
| C++ controller, sensor normalization/adaptation, scheduler and echo tests | Passed |
| Python analyzer regression suite | 12 tests passed |
| Legacy sample analysis | Parsed as diagnostic proxy; no physical target pass issued |
| Serial capture command-line help | Passed; actual serial capture not exercised |
| Board discovery | Serial ports found, but none identified as an Arduino Uno |

Clean builds emitted unused-parameter warnings from the Arduino core's `new.cpp`, not from my code. Global RAM numbers exclude dynamic stack usage.

## Key software fixes made

- Replaced the 15 ms `pulseIn` wait with interrupt-based echo capture on Uno D12; stale or unknown range pauses the optional obstacle profile.
- Added phase-based 10 ms scheduling, cycle timing diagnostics, skipped period tracking, and non-blocking queued UART output.
- Added fixed/adaptive boot selection on D3; optional color and obstacle logic default off so baseline comparisons stay clean.
- Bounded `Wire` transactions and sequenced color channel reads; color thresholds remain provisional until tested on physical markers.
- Separated diagnostic-only telemetry metrics from external physical measurements.
- Enforced strict >98% and >=30% thresholds, rejected malformed/mixed/gapped runs, handled zero baselines, and added a serial capture script.
- Preserved `reference/original_six_sensor_code.txt` and the existing sample CSV.

Implementation references: [Arduino Wire timeout API](https://github.com/arduino/ArduinoCore-avr/blob/master/libraries/Wire/src/Wire.h) and [Adafruit TCS34725 startup sequence](https://github.com/adafruit/Adafruit_TCS34725/blob/master/Adafruit_TCS34725.cpp).

## Remaining hardware gates

1. Assemble and verify hardware and measure the track (Phase 1).
2. Find the Uno serial port, upload, calibrate, and verify motor direction and stopping (Phase 2).
3. Measure actual loop timing and tune full-course tracking (Phase 3).
4. Collect paired fixed/adaptive videos and logs across lighting conditions, keeping failed runs (Phase 4).
5. Write the final numerical report from physical measurements only (Phase 5).

Physical motor operation, board upload, real 100 Hz timing, >98% path accuracy, and 30% deviation reduction still need hardware verification.
