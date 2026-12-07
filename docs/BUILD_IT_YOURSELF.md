# Build and understand your own racing line follower

Work through these sessions in order. Keep a notebook with four entries per experiment: your prediction, what you changed, what happened, and what you would try next. The dimensions below are starting assumptions for a flat taped course. Keep assumed, simulated and measured values in separate columns.

## 1. Draw the robot and predict one turn

In SolidWorks, Fusion 360, Zoo.dev, or on graph paper, draw a top view at 1:1. Mark the axle midpoint, forward arrow, 90 mm between wheel centers, 34 mm wheel diameter (matching standard India-available N20 rubber wheels), and an **11-channel sensor row** (~6.5 mm pitch, 65 mm active span) 30–60 mm ahead of the axle. In side view mark the ground, axle height, sensor height (3–5 mm), support point (ball caster), ESP32 DevKit, and 2S LiPo battery. Use simple envelopes for purchased parts. Make sensor offset a named dimension. Sketch 19 mm tape through a 150 mm-radius bend and predict where the stripe crosses the row. [Design assumptions and component sources](HIGH_SPEED_DESIGN.md)

By hand, calculate chassis speed and yaw rate from left and right wheel ground speeds. With counterclockwise heading positive, v = (right + left)/2 and yaw rate = (right − left)/wheel spacing. Use metres and seconds. For a left bend at 0.50 m/s and radius 0.15 m, predict both wheel speeds before checking: 0.35 m/s left, 0.65 m/s right. Draw the same turn to the right. [Modern Robotics, chapter 13](https://modernrobotics.northwestern.edu/nu-gm-book-resource/13-1-wheeled-mobile-robots/)

## 2. Make two wheels move a point

Write your first small simulator in Python. Store x, y and heading. At each 0.01 s step compute v and yaw rate, advance x by v cos(heading) dt and y by v sin(heading) dt, then advance heading by yaw rate times dt. Plot the axle midpoint on equal-scale axes. Begin with wheel speeds supplied by you. The first model assumes pure rolling on level ground.

Three checks: equal 0.5 m/s commands travel 0.5 m in one second; equal and opposite speeds rotate in place; the wheel speeds from session 1 produce a circle of approximately 150 mm radius. Halve the timestep and check that the circular trajectory converges. Save one plot with units and dimensions.

## 3. Give the robot eyes and close the loop

Draw a straight tape centerline and place **11 virtual sensor locations** (at ~6.5 mm pitch, 65 mm span) on the CAD row. Rotate and translate their positions with the robot. Compute each channel from how its small sensing footprint overlaps the tape, and apply the same two-point (white/black) calibration in simulation that you will run on hardware. Sweep the stationary robot sideways first. Plot all 11 readings. Check signal order, centered symmetry, polarity and response off the tape. Extend the track to multiple path shapes: a bend, an S-curve, hairpins, crossings, gaps, and a closed lap. [Reflectance sensor principles](https://www.pololu.com/docs/0J19/all)

Revisit the [Wokwi exercise](WOKWI.md). Predict centered, right-edge and lost-line output before moving the knobs. In your moving simulator, make sensor readings drive the existing PD law, then convert the resulting signed PWM commands to wheel speeds using a declared first approximation. Use the firmware directly in a host harness or compare a Python implementation against the same input/output sequences, including derivative history and recovery. Each new pose must generate the next sensor frame. The simulator alone keeps the true pose and uses it to score error independently. [Controller source](../firmware/LineFollower/Control.h)

Your first milestone is a saved run showing the track, robot path, sensor traces, wheel commands and elapsed time, plus a deliberately failed run that you can explain. Run a repeatable baseline before changing sensor count or gains. Add one uncertainty at a time: motor lag, wheel mismatch, read delay, lighting shifts or grip limits. Record parameters and random seed. A no-slip model can diagnose sensing and saturation; grip or roll conclusions need additional physics and track measurements.

## 4. Use experiments to finish the CAD and electrical design

Sweep 30, 45 and 60 mm sensor offsets at one wheel spacing. Then sweep wheel spacing at the best offset. Compare completion, corner time, maximum lateral error, first line loss and time spent at the motor speed limit. Compare three sensors against a wider row using the same course and motor assumptions. Only then choose prototype dimensions.

Finish the assembly with actual component drawings (laser-cut 2–3 mm acrylic/FR4 or 3D-printed plate), wheel hubs, N20 motor mounts, sensor height adjustment, 2S LiPo battery restraint, cable routing, switch access, ground clearance and a removable electronics plate. Produce the dimensioned drawing, 3.3V-safe ESP32 wiring diagram, pin budget (keeping ADC1 or a CD74HC4067 mux free of Wi-Fi/ADC2 conflicts, plus encoder interrupts), India-sourced BOM and current budget. Compare motor torque at running speed, driver limits (TB6612FNG / DRV8833 / 3A+ driver) and full-charge 2S LiPo pack voltage (8.4 V) using the [component study](HIGH_SPEED_DESIGN.md). Verify fit with a 1:1 print or cardboard mock-up before fabrication.

## 5. Build a slow robot and identify its real behavior

Check 5V/6V/3.3V power rails and polarity with motors disconnected; never feed 5V into ESP32 GPIO or ADC pins. Test all 8–16 line readings across both surfaces at mounted height. Raise the wheels, verify each motor direction and encoder sign, then verify manual stop and lost-line stop. On the floor measure wheel travel per encoder count, left/right speed against PWM (calibrating the motor feedforward map in hardware just as in simulation), battery sag and stopping distance at several low speeds. Update simulator assumptions from measurements. The [wiring guide](HARDWARE.md) documents both the legacy Uno baseline and the ESP32 v2 architecture.

Close an inner PI speed loop on each wheel. Plot target against measured speed during a step. Then let the existing outer PD steering loop request different left/right speeds. Add a simple straight/curve speed planner, tune on development layouts, and freeze the settings. Aim for three consecutive unaided slow laps before increasing speed. Add gaps, crossings, and physical barriers individually. Define whether each requires continuation, a branch choice, stopping or bypass. Use worst-case measured latency and braking distance for the obstacle speed limit.

## 6. Train one model and measure its contribution

Start on your laptop. Learn tensors, datasets, model definition, loss, optimization, evaluation and saving from the [PyTorch beginner sequence](https://docs.pytorch.org/tutorials/beginner/basics/intro.html). Build a small regression model whose input is a short history of normalized sensor channels and wheel speeds and whose output is one speed cap in m/s. Train first on simulated runs. Label entry speeds from repeated sweeps that complete the following section within your declared error tolerance. Retain failures to establish the tested limit. Use future outcomes for labels only. The sample telemetry file serves as a parser example.

Split entire layouts and sessions before making overlapping windows. Learn on the training layouts, select model size on validation layouts, then freeze the model. Compare against your rule-based planner in closed-loop runs on held-out layouts. Include varied grip, delays, battery levels, starting offsets and lighting. After collecting physical data, reserve fresh physical courses for a final test. Run the network in shadow mode first, logging what it would command. Measure inference time and memory on the chosen board. Enable bounded speed commands only after replay, timing and fallback checks pass. Keep wheel regulation, loss recovery and obstacle stop independently active.

## 7. Publish a result someone else can reproduce

Report first-run performance on unseen layouts separately from repeat-lap performance after scouting. For each mode publish completions out of all attempts, median clean lap time, interventions and independently measured cross-track error. A reasonable first campaign is ten attempts per layout and controller, alternating run order. Use overhead video with a scale for physical ground truth. If video shows tire slip or wheel lift limiting corner speed, compare a low center of gravity and tire changes first, then test suction on and off and against the lighter fan-free chassis.

Release editable CAD, drawings, exact BOM and substitutions, wiring, firmware, simulator parameters, printable tracks, calibration procedure, training script and model version, raw evidence and reuse licenses. Ask a second builder to run the same course from the release instructions. Their result is the strongest practical test of the reference design. [Full benchmark design](HIGH_SPEED_DESIGN.md)
