# Autonomous Line-Following Robot

Arduino Uno (v1 baseline) and ESP32 (v2 high-speed upgrade) firmware, Webots 3D simulation, and multi-path training/analysis tools for a differential-drive line follower. The v2 setup uses an 11-channel curved reflectance array (via CD74HC4067 mux), 1000 RPM GA12-N20 encoder motors, anti-windup PID steering, dynamic speed control, and a TinyMLP speed-cap model trained across multiple simulated tracks.

**[Run the firmware demo in Wokwi](https://wokwi.com/projects/477942843163696129)**

[![Wokwi firmware demo with Arduino Uno, three potentiometers and serial output](docs/images/wokwi-demo.png)](https://wokwi.com/projects/477942843163696129)

Firmware builds and host tests pass. The Wokwi demo exercises calibration, steering and line-loss recovery using three adjustable sensor inputs. See the [demo instructions](docs/WOKWI.md). A moving-robot track simulation is the next milestone; the >98% tracking accuracy and >=30% deviation-reduction figures remain experimental targets.

## Features

- **v2 ESP32 + 11-sensor upgrade (`firmware/LineFollowerV2/`):** 11-channel curved IR array via CD74HC4067 mux (`ADC1`), NVS-persisted two-point calibration, dual quadrature encoders with inner wheel-speed PI loop, outer anti-windup PID steering, `TinyMLP` speed-cap (`ModelWeights.h`), and 20 kHz `LEDC` PWM.
- **Multi-path simulator & trainer (`sim/`):** Closed-loop Python simulator modeling the 90 mm track width, 34 mm wheels, 1000 RPM limit, and 80 mm curved 11-sensor arc; trains `TinyMLP` across multiple tracks and exports `ModelWeights.h`.
- **Webots R2027a 3D simulation (`webots/`):** Ready-to-run arena with 11 curved IR sensors, 1000 RPM wheel motors/encoders, generated 19 mm tape tracks, and shared `v2_core` controller.
- **v1 Uno baseline (`firmware/LineFollower/`):** Three analog reflectance channels with two-point calibration, PD steering, dynamic PWM, bounded line-loss recovery, and nominal 100 Hz scheduling.
- **Telemetry & tests (`scripts/`, `tests/`):** Python regression suite, C++ controller/scheduler checks, and telemetry analyzer.

## Repository layout

```text
.github/workflows/       Automated host tests and Uno builds
firmware/LineFollower/   v1 Arduino Uno sketch and controller/driver headers
firmware/LineFollowerV2/ v2 ESP32 sketch and exported TinyMLP ModelWeights.h
sim/                    Closed-loop 11-sensor multi-path simulator & TinyMLP trainer
webots/                 Webots R2027a world, track textures, and Python controller
scripts/                Test runner, telemetry analysis and serial capture
tests/                  C++ and Python regression tests
docs/                   Hardware, chassis research, roadmap and validation notes
examples/telemetry/     Small documented parser example
reference/              Original six-sensor sketch, archived as text
logs/                   Local trial captures (data files ignored)
graphify-out/           Knowledge graph map, HTML viewer, and GRAPH_REPORT.md
```

`build/` contains generated output and local toolchains and is excluded from Git.

## Quick start — no hardware required

Install **Python 3.10+** and a **C++11-capable g++ compiler**. After cloning, open a terminal in the repository folder:

```sh
python scripts/check.py
```

This runs the Python regression suite, compiles/runs the C++ controller and timing tests, and analyzes the example telemetry. On systems where Python is named `python3`, substitute that command. Test output goes into ignored `build/host/`.

To explore only the telemetry analyzer:

```sh
python scripts/analyze_telemetry.py examples/telemetry/sample_telemetry.csv
```

The example is not a measured performance result. Host tests verify software behavior, not robot motion on a track.

## Compile the Uno firmware

Install [Arduino CLI](https://arduino.github.io/arduino-cli/latest/installation/) and ensure `arduino-cli` is on PATH, then run:

```sh
arduino-cli core update-index
arduino-cli core install arduino:avr@1.8.8
arduino-cli compile --fqbn arduino:avr:uno --warnings all firmware/LineFollower
```

The firmware uses the Arduino core and Wire library; no external firmware libraries are required. For the optional ultrasonic/color profile:

```sh
arduino-cli compile --fqbn arduino:avr:uno --warnings all --build-property "compiler.cpp.extra_flags=-DENABLE_ULTRASONIC=1 -DENABLE_COLOR=1" firmware/LineFollower
```

You can also open `firmware/LineFollower/LineFollower.ino` in Arduino IDE and select Arduino Uno. Physical upload is a later step once hardware is available.

## Documentation

- [Wokwi demo](docs/WOKWI.md) — project link, calibration steps and steering checks.
- [Roadmap and specification](docs/ROADMAP.md) — simulation-first next steps and later hardware acceptance gates.
- [Hardware and wiring](docs/HARDWARE.md) — selected Uno, QTR-3A and TB6612FNG configuration.
- [Operation and telemetry](docs/USAGE.md) — calibration, commands and output schema.
- [Validation record](docs/VALIDATION.md) — checks performed and what remains unverified.
- [Trial evidence guidance](logs/README.md) — metadata and external measurement format.
- [Development guide](CONTRIBUTING.md) — checks and contribution conventions.

For future serial capture only, install the optional dependency:

```sh
python -m pip install -r requirements.txt
```

Analysis and host tests use Python's standard library and do not require this package.

## Validation and limitations

GitHub Actions is configured to run host tests and build both Uno profiles on pushes and pull requests. The workflow's first hosted run will occur after publication; no passing CI badge is claimed yet.

The planned simulation will test a model of the robot. Any resulting metrics must be labeled **simulation results** and kept separate from hardware measurements. Motor characteristics, real lighting response, electrical behavior and actual loop timing remain unverified.
