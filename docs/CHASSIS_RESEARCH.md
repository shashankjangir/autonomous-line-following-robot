# High-speed line-follower chassis research

Notes from 7 December 2026 for my v2 ESP32 + 11-sensor racing chassis design in Zoo.dev.

## 1. Curved vs. straight sensor array

Arranging the 11 IR sensors along a forward-swept arc (~75-80 mm radius, roughly centered on the drive axle) keeps the outer sensors at a consistent radial distance and incident angle during sharp yaw turns. That avoids blind spots on 90° turns and hairpins without making the front wing too wide.

Outer sensors on a curved arc also enter and leave the tape gradually at speed, which gives cleaner centroid readings to the PD/learned steering loop. Extending the wing ~75-85 mm ahead of the rear drive axle gives enough look-ahead at >1.5 m/s for the controller to slow down and steer before the drive wheels reach the bend.

## 2. Weight distribution, CG, and yaw inertia

- Low vertical CG: mount the heaviest part (2S LiPo battery) directly on the bottom plate, a few millimeters off the floor, to resist rollover in high-G turns.
- Rear-biased longitudinal CG: place the battery over or slightly ahead of the rear drive axle (`X = 0` to `+35 mm`) to increase normal force ($N$) and tire traction ($\mu N$) under hard acceleration.
- Minimal yaw inertia ($I_z$): pack the heavy electronics (LiPo, ESP32, motor driver, buck converters) near the drive axle and cut truss openings into the forward neck so the front overhang stays light.

## 3. Wheelbase, track width, and frame stiffness

- Track width: ~90 mm between 34 mm drive wheel centers balances roll stability against a tight turning footprint.
- Short wheelbase: placing the low-friction front ball caster or PTFE skid pad ~50-55 mm ahead of the axle lets the robot pivot quickly through S-curves and hairpins.
- Rigid, lightweight plate: use 2.5-3 mm PETG/PLA+ (3-4 perimeters if 3D printed) or 2 mm FR4/carbon fiber with triangular cutouts to prevent frame flex from adding steering phase lag.

## Sources

- Robocraze line-follower chassis layout, low CG, and curved sensor geometry (`robocraze.com`)
- Zbotic high-speed line-follower carbon/FR4 frame, forward cantilever boom, and CG placement (`zbotic.in`)
- Project design notes: [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md), [BUILD_IT_YOURSELF.md](BUILD_IT_YOURSELF.md)
