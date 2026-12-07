# Wokwi firmware demo

**[Open the project in Wokwi](https://wokwi.com/projects/477942843163696129)**

![Arduino Uno and three simulated reflectance inputs in Wokwi](images/wokwi-demo.png)

This browser demo runs the Arduino Uno firmware with three potentiometers standing in for the left, center, and right reflectance sensors. Motor commands print in the serial telemetry. Note that the hosted Wokwi project is maintained separately from this repo, so local edits do not sync there automatically.

## Running the demo

1. Start the simulation and open the Serial Monitor.
2. Set all three potentiometers to 0. Send `b` and wait for the two-second background calibration to finish.
3. Set all three to 1023. Send `l` and wait for line calibration to finish.
4. Send `f` for fixed mode. Set left/center/right to `0,1023,0`, then send `r`.
5. You should see error `0.000`, seen `1`, motor commands `140,140`, and state `track`.

Send `s` before changing inputs for each steering test, then `r` after setting them:

| Test | Left | Center | Right | Expected settled left/right commands |
|---|---:|---:|---:|---|
| Centered | 0 | 1023 | 0 | 140, 140 |
| Line on left | 1023 | 0 | 0 | Approximately -40, 190 |
| Line on right | 0 | 0 | 1023 | Approximately 190, -40 |

To test recovery, start centered and drop the center input to 0 while running. With all three inputs at zero, the controller searches briefly and latches `lost_stop` after about 800 ms. Both motor commands drop to zero, and restoring the center input will not restart movement until you send `r`.

## What I tested

On 15 October 2026, I ran calibration, centered tracking, left/right steering, and line-loss stopping in Wokwi. Centered telemetry showed zero error, equal PWM commands of 140, roughly 10 ms control intervals, and zero missed ticks or dropped logs.

Since this only tests firmware responses to manual potentiometer inputs rather than a moving robot on a track, it does not prove path-tracking accuracy or physical performance.
