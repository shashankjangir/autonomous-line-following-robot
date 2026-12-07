# Hardware and wiring guide

This covers both my v2 ESP32 high-speed build and the original Arduino Uno R3 baseline (`firmware/LineFollower/`).

## v2 ESP32 bill of materials (India-sourced)

All parts below are available from Indian suppliers (Robu.in, Evelta, Robocraze, MG Super Labs) or locally cut/printed (2-3 mm acrylic, FR4, or 3D-printed plate).

| Component | Part / Specification | Purpose |
|---|---|---|
| Microcontroller | ESP32-WROOM-32 (38-pin DevKit) or ESP32-S3 DevKit | 240 MHz dual-core controller, hardware PWM/PCNT encoders, Wi-Fi/ESP-NOW telemetry, onboard ML inference |
| Reflectance array | 11-channel IR array (2x SmartElex RLS-08 trimmed/used as 11 ch, or custom 11x TCRT5000 / QTR-8A + 3) | 11-channel line tracking at ~6.5 mm pitch (3.3 V-safe for ESP32) |
| Analog multiplexer | CD74HC4067 16-Channel Analog Mux | Reads all 11 sensor channels on one `ADC1` pin (avoids ADC2/Wi-Fi conflict) |
| Motors + encoders | 2x GA12-N20 6 V 1000 RPM micro metal gearmotor with magnetic encoder | High top speed (~1.78 m/s on 34 mm wheels), throttled with closed-loop PI speed control |
| Wheels & chassis | 34 mm N20 rubber wheels, N20 brackets, ball caster, 2-3 mm plate | Lightweight differential-drive body (~90 mm track width) |
| Motor driver | TB6612FNG or DRV8833 (or 3 A+ dual driver e.g. Cytron MDD3A) | Dual H-bridge with 3.3 V logic compatibility; size current rating for reversal/stall current |
| Battery & charger | 2S 7.4 V 850-1000 mAh LiPo (25C-30C+) + IMAX B3 Pro / SkyRC e3 | High-discharge pack and balance charger |
| Power regulation | 6 V buck converter (motors) + 5 V buck converter (ESP32 `VIN`) | Separate motor and logic rails; never feed >3.3 V into ESP32 GPIO or ADC pins |

ESP32 pin-planning rules:
1. Use `ADC1` (`GPIO 32-39` on classic ESP32) for the mux `SIG` output, because `ADC2` stops working when Wi-Fi/ESP-NOW is active.
2. Power the sensor array and encoder pull-ups from 3.3 V (or use level shifters) so no pin sees more than 3.3 V.
3. Put left and right quadrature encoders (`A/B`) on interrupt/PCNT-capable pins and `PWMA`/`PWMB` on LEDC-capable pins.

## v1 baseline bill of materials (Arduino Uno R3)

| Component | Part / Specification | Purpose |
|---|---|---|
| Microcontroller | Arduino Uno R3 (ATmega328P, 5V) | System controller |
| Motor driver | Pololu TB6612FNG Dual H-Bridge Carrier | Motor speed and direction control |
| Motors | 2x Micro Metal Gearmotors (100:1, 6V LP) | Differential drive wheels |
| Reflectance array | Pololu QTR-3A (3 Analog Channels) | Line tracking (Left, Center, Right) |
| Obstacle sensor | HC-SR04 Ultrasonic Distance Sensor | Forward collision warning & avoidance |
| Color sensor | TCS34725 RGB Color Sensor with IR filter (I2C) | Surface marker & color line recognition |
| Pushbutton | Momentary Push Button | Hands-free calibration & Run/Stop trigger |
| Status indicator | Builtin LED (D13) | Blinking for calibration, solid when running |
| Power source | 4x NiMH AA Rechargeable Battery Pack (~4.8V - 6V) | Motor & logic power source |
| 5V regulator | Pololu S7V8F5 or equivalent 5V buck-boost | Clean 5V power supply to Uno |

## v1 signal pinout and wiring

| Arduino Uno Pin | Peripheral | Device Pin / Function | Notes |
|---|---|---|---|
| A0 | QTR-3A Sensor | Left Sensor Analog Out | Read reflectance level (0-1023) |
| A1 | QTR-3A Sensor | Center Sensor Analog Out | Read reflectance level (0-1023) |
| A2 | QTR-3A Sensor | Right Sensor Analog Out | Read reflectance level (0-1023) |
| A4 | TCS34725 | SDA (I2C Data) | Hardware I2C line |
| A5 | TCS34725 | SCL (I2C Clock) | Hardware I2C line |
| D2 | Pushbutton | Button Pin (Active LOW) | Connected to GND; internal pull-up enabled |
| D3 | Mode jumper | GND=fixed, open=adaptive at reset | Internal pull-up; for untethered A/B trials |
| D4 | TB6612FNG | STBY (Standby) | HIGH to enable driver, LOW for sleep |
| D5 | TB6612FNG | PWMA | Left motor PWM speed control (Timer0) |
| D6 | TB6612FNG | PWMB | Right motor PWM speed control (Timer0) |
| D7 | TB6612FNG | AIN1 | Left motor direction input 1 |
| D8 | TB6612FNG | AIN2 | Left motor direction input 2 |
| D9 | TB6612FNG | BIN1 | Right motor direction input 1 |
| D10 | TB6612FNG | BIN2 | Right motor direction input 2 |
| D11 | HC-SR04 | TRIG | Ultrasonic pulse trigger output |
| D12 | HC-SR04 | ECHO | Ultrasonic pulse echo input |
| D13 | Onboard LED | Builtin LED Indicator | Blinks during sampling, solid while running |
| 5V | Sensors & Logic | VCC (QTR-3A, HC-SR04, TB6612 VCC) | Color breakout VIN only if explicitly 5V-compatible |
| GND | System Ground | GND (All modules + Battery ground) | Mandatory common ground |

## Motor connections (TB6612FNG)

- Left motor: connect leads to `AO1` and `AO2`.
- Right motor: connect leads to `BO1` and `BO2`.
- If either motor spins backward, swap its leads on `AO1`/`AO2` (or `BO1`/`BO2`), or flip `LEFT_SIGN` / `RIGHT_SIGN` in [firmware/LineFollower/LineFollower.ino](../firmware/LineFollower/LineFollower.ino).

## Power distribution and wiring safety

1. Motor power (`VM`):
   - Wire battery `+` (4.8V-6V) through a power switch and a 1A-2A fuse straight to `VM` on the TB6612FNG.
   - Put a 100µF-470µF electrolytic capacitor between `VM` and `GND` right at the driver terminals to absorb inductive spikes.
2. Logic power (Uno & sensors):
   - Feed battery power through the 5V regulator (e.g. S7V8F5) into the Uno's USB-B socket with a verified lead.
   - The Uno `5V` pin powers TB6612 `VCC`, QTR-3A `VCC`, and HC-SR04 `VCC`. Only use a TCS34725 breakout that explicitly supports 5V input and 5V I2C levels; the bare chip is 3.3V only.
3. Things to avoid:
   - Never wire motor `VM` to the Arduino `5V` or `3.3V` pin.
   - Unplug the regulator USB lead before connecting your PC's USB cable, and never use a Y-cable joining both supplies (switching off a supply does not block back-feed).
4. Common ground:
   - Tie battery negative, Uno `GND`, TB6612 `GND`, and all sensor grounds to one shared ground bus.

## Bring-up order

1. Continuity and power check (motors disconnected): check with a multimeter that logic pins are at 5V, `VM` is near 5V, and all grounds read 0V between them.
2. Firmware upload: connect the Uno over USB, open `firmware/LineFollower/LineFollower.ino`, and upload at 115200 baud. The default profile keeps the color sensor disabled until you turn it on.
3. Sensor check: wave a hand in front of the HC-SR04 to verify `dist_cm`, test colored paper under the TCS34725 for RED/GREEN/WHITE, and check QTR-3A readings on white vs. black tape.
4. Bench motor test (wheels off the ground): switch on motor power, press D2 to calibrate background (2 s), then line (2 s), then start. Confirm both wheels spin forward when centered and steer differentially when the line moves left or right.
5. Track trial: set the robot on the course and run autonomously.
