# Build guide for a racing line follower

These are the seven stages I follow to go from geometry and kinematics to a tested hardware build. I keep assumed, simulated, and measured values in separate columns so nothing gets mixed up.

## 1. Draw the robot and predict one turn

In SolidWorks, Fusion 360, Zoo.dev, or on graph paper, draw a 1:1 top view. Mark the axle midpoint, forward arrow, 90 mm between wheel centers, 34 mm wheel diameter (matching standard India-available N20 rubber wheels), and an 11-channel sensor row (~6.5 mm pitch, 65 mm active span) 30-60 mm ahead of the axle. In the side view, mark the ground, axle height, sensor height (3-5 mm), ball caster support point, ESP32 DevKit, and 2S LiPo battery. Give the sensor offset a named dimension. Sketch 19 mm tape through a 150 mm-radius bend and check where the stripe crosses the row. See [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md) for the underlying dimensions and parts.

Calculate chassis speed and yaw rate by hand from left and right wheel ground speeds. With counterclockwise heading positive, `v = (right + left) / 2` and `yaw_rate = (right - left) / wheel_spacing` in metres and seconds. For a left bend at 0.50 m/s and 0.15 m radius, you get 0.35 m/s left and 0.65 m/s right; repeat the same check for a right turn. Reference: [Modern Robotics, chapter 13](https://modernrobotics.northwestern.edu/nu-gm-book-resource/13-1-wheeled-mobile-robots/).

## 2. Make two wheels move a point

Write a minimal Python simulator tracking `x`, `y`, and heading. Every 0.01 s, compute `v` and yaw rate, advance `x` by `v * cos(heading) * dt`, `y` by `v * sin(heading) * dt`, and heading by `yaw_rate * dt`. Plot the axle midpoint on equal-scale axes with fixed wheel speeds first, assuming pure rolling on level ground.

Check three cases: equal 0.5 m/s commands travel 0.5 m in 1 second; equal and opposite speeds spin in place; and the wheel speeds from stage 1 trace a ~150 mm radius circle. Halve the timestep to confirm convergence, and save one plot with units.

## 3. Give the robot eyes and close the loop

Model a straight tape centerline and place 11 virtual sensors (~6.5 mm pitch, 65 mm span) on the CAD row, rotating and translating them with the robot. Compute each channel from its footprint overlap with the tape and apply the same white/black two-point calibration you will run on hardware. Sweep the robot sideways while stationary and plot all 11 channels to verify order, symmetry, polarity, and off-tape response, then extend the course to bends, S-curves, hairpins, crossings, gaps, and a closed lap. Reference: [Pololu reflectance sensor principles](https://www.pololu.com/docs/0J19/all).

Revisit the [Wokwi exercise](WOKWI.md) and predict centered, right-edge, and lost-line outputs before turning the knobs. In the moving simulator, feed sensor readings into the PD law ([Control.h](../firmware/LineFollower/Control.h)), then convert signed PWM commands to wheel speeds. Keep true pose inside the simulator only so error scoring stays independent of the controller.

Save a baseline run showing the track, robot path, sensor traces, wheel commands, and elapsed time, plus one deliberate failure you can explain. Add one uncertainty at a time (motor lag, wheel mismatch, read delay, lighting shifts, or grip limits) while logging parameters and random seeds.

## 4. Use experiments to finish the CAD and electrical design

Sweep 30, 45, and 60 mm sensor offsets at one wheel spacing, then sweep wheel spacing at the best offset. Compare completions, corner time, peak lateral error, first line loss, and time spent saturated at the motor limit. Compare three sensors against the 11-channel row on the same course before locking in dimensions.

Finish the CAD with real part envelopes (laser-cut 2-3 mm acrylic/FR4 or 3D-printed plate), wheel hubs, N20 mounts, sensor height adjustment, 2S LiPo restraint, cable routing, switch access, ground clearance, and a removable electronics plate. Draft the 3.3V-safe ESP32 wiring diagram (keeping `ADC1` or a CD74HC4067 mux clear of Wi-Fi/ADC2 conflicts, plus encoder interrupts), India-sourced BOM, and current budget. Compare motor torque at speed, driver limits (TB6612FNG / DRV8833 / 3A+ driver), and full-charge 2S LiPo voltage (8.4 V) using [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md). Check physical fit with a 1:1 paper print or cardboard mock-up before cutting parts.

## 5. Build a slow robot and measure its real behavior

Check the 5V, 6V, and 3.3V rails and polarity with motors disconnected; never feed 5V into ESP32 GPIO or ADC pins. Test all sensor readings on both white and black surfaces at mounted height. Lift the wheels, check each motor direction and encoder sign, and verify manual stop and lost-line stop. On the floor, measure travel per encoder count, left/right speed vs. PWM (for feedforward calibration), battery sag, and stopping distance at low speeds, then feed those numbers back into the simulator. The [wiring guide](HARDWARE.md) covers both the Uno baseline and the ESP32 v2 setup.

Close an inner PI speed loop on each wheel and plot target vs. measured speed on a step input, then let the outer PD steering loop command differential wheel speeds. Add a simple straight/curve speed planner, tune on development layouts, and get three consecutive clean slow laps before raising speed. Introduce gaps, crossings, and barriers one at a time, sizing obstacle speed limits from worst-case latency and braking distance.

## 6. Train one model and measure its contribution

Start on a laptop using the [PyTorch beginner tutorials](https://docs.pytorch.org/tutorials/beginner/basics/intro.html). Build a small regression model taking a short history of normalized sensor channels and wheel speeds and outputting one speed cap in m/s. Train on simulated runs first, labeling entry speeds from parameter sweeps that finish the upcoming section within your error tolerance (keeping failed runs to define the tested limit). Use future outcomes only for labels.

Split entire layouts and sessions before slicing overlapping windows. Train on training layouts, pick model size on validation layouts, and freeze the weights. Compare against the rule-based planner on held-out layouts across varied grip, delays, battery levels, starting offsets, and lighting. Once you collect physical logs, keep fresh physical courses for final testing. Run the model in shadow mode first, measure inference time and RAM on the ESP32, and only enable bounded speed commands after replay and timing checks pass, keeping wheel PI, loss recovery, and obstacle stop active underneath.

## 7. Publish reproducible results

Report first-run performance on unseen layouts separately from repeat-lap runs after scouting. For each mode, publish completions out of total attempts, median clean lap time, interventions, and independently measured cross-track error (for example, ten attempts per layout and controller in alternating order, using overhead video with a scale bar). If video shows tire slip or wheel lift limiting corner speed, test a lower CG and different tires before adding a suction fan.

Include editable CAD, drawings, exact BOM and substitutions, wiring, firmware, simulator parameters, printable tracks, calibration steps, training script, model weights, raw logs, and licenses so another builder can reproduce the same course. See [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md) for the full benchmark spec.
