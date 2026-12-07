# Autonomous Line-Following Robot

This repo holds my differential-drive line-following robot project: Arduino Uno firmware (v1 baseline), an ESP32 high-speed upgrade (v2), a Webots 3D arena, and a Python simulator for training and telemetry analysis. The v2 build uses an 11-channel curved reflectance array through a CD74HC4067 mux, 1000 RPM GA12-N20 encoder motors, anti-windup PID steering, dynamic speed control, and a TinyMLP speed-cap model trained across multiple simulated tracks.

**[Run the firmware demo in Wokwi](https://wokwi.com/projects/477942843163696129)**

[![Wokwi firmware demo with Arduino Uno, three potentiometers and serial output](docs/images/wokwi-demo.png)](https://wokwi.com/projects/477942843163696129)

Firmware builds and host tests pass. The Wokwi demo tests calibration, steering, and line-loss recovery with three adjustable sensor inputs (see the [demo instructions](docs/WOKWI.md)). Moving-robot track simulation is the next step; >98% tracking accuracy and >=30% deviation reduction are still experimental targets.

## What's included

- v2 ESP32 + 11-sensor upgrade (`firmware/LineFollowerV2/`): 11-channel curved IR array via CD74HC4067 mux (`ADC1`), NVS-persisted two-point calibration, dual quadrature encoders with an inner wheel-speed PI loop, outer anti-windup PID steering, `TinyMLP` speed-cap (`ModelWeights.h`), and 20 kHz `LEDC` PWM.
- Multi-path simulator and trainer (`sim/`): closed-loop Python simulator modeling the 90 mm track width, 34 mm wheels, 1000 RPM limit, and 80 mm curved 11-sensor arc. It trains `TinyMLP` across multiple tracks and exports `ModelWeights.h`.
- Webots R2027a 3D simulation (`webots/`): arena with 11 curved IR sensors, 1000 RPM wheel motors and encoders, generated 19 mm tape tracks, and the shared `v2_core` controller.
- v1 Uno baseline (`firmware/LineFollower/`): three analog reflectance channels with two-point calibration, PD steering, dynamic PWM, bounded line-loss recovery, and nominal 100 Hz scheduling.
- Telemetry and tests (`scripts/`, `tests/`): Python regression suite, C++ controller and scheduler checks, and telemetry analyzer.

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

`build/` holds generated output and local toolchains and is excluded from Git.

## Quick start without hardware

Install Python 3.10+ and a C++11-capable g++ compiler, then run:

```sh
python scripts/check.py
```

This runs the Python regression suite, compiles and runs the C++ controller and timing tests, and analyzes the sample telemetry. Use `python3` if your system does not alias `python`. Test binaries go into `build/host/`.

To run only the telemetry analyzer:

```sh
python scripts/analyze_telemetry.py examples/telemetry/sample_telemetry.csv
```

The sample file is only for testing the parser, and host tests verify software logic rather than track motion.

## Compiling the Uno firmware

Install [Arduino CLI](https://arduino.github.io/arduino-cli/latest/installation/) and make sure `arduino-cli` is on `PATH`, then run:

```sh
arduino-cli core update-index
arduino-cli core install arduino:avr@1.8.8
arduino-cli compile --fqbn arduino:avr:uno --warnings all firmware/LineFollower
```

The firmware uses only the Arduino core and `Wire` library. For the optional ultrasonic and color profile:

```sh
arduino-cli compile --fqbn arduino:avr:uno --warnings all --build-property "compiler.cpp.extra_flags=-DENABLE_ULTRASONIC=1 -DENABLE_COLOR=1" firmware/LineFollower
```

You can also open `firmware/LineFollower/LineFollower.ino` in the Arduino IDE and select Arduino Uno to upload once the hardware is wired.

## Documentation

- [Wokwi demo](docs/WOKWI.md): project link, calibration steps, and steering checks.
- [Roadmap and specification](docs/ROADMAP.md): simulation-first next steps and hardware acceptance gates.
- [Hardware and wiring](docs/HARDWARE.md): Uno, QTR-3A, TB6612FNG, and ESP32 v2 wiring.
- [Operation and telemetry](docs/USAGE.md): calibration, serial commands, and output schema.
- [Validation record](docs/VALIDATION.md): checks run so far and what still needs hardware testing.
- [Trial evidence guidance](logs/README.md): metadata and external measurement format.
- [Development guide](CONTRIBUTING.md): local checks and commit conventions.

For serial capture, install the optional dependency:

```sh
python -m pip install -r requirements.txt
```

Analysis and host tests only use Python's standard library.

## Validation and limits

GitHub Actions is set up to run host tests and build both Uno profiles on pushes and pull requests.

Simulation results must be kept separate from physical hardware measurements. Motor behavior, real lighting response, electrical noise, and actual loop timing on the physical robot still need on-track testing.
