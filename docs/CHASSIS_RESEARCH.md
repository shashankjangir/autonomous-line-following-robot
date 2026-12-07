# High-Speed Line-Follower Chassis Research

Captured 7 December 2026 to guide the v2 ESP32 + 11-sensor racing body design in Zoo.dev.

## 1. Curved vs. Straight Sensor Array
- **Concave / forward-swept arc:** Arranging the 11 IR sensors along a curved arc (radius matched roughly to the robot's rotation center / drive axle, ~75–80 mm) keeps outer sensors at a more consistent radial distance and incident angle during sharp yaw rotations, eliminating blind spots on 90° turns and hairpins without making the front wing excessively wide.
- **Smooth analog transitions:** Outer sensors on a curved arc enter and leave the tape gradually during fast turns, feeding cleaner centroid signals into the PD/learned steering loop.
- **Look-ahead distance:** Extending the curved sensor wing ~75–85 mm ahead of the rear drive axle provides preview time at >1.5 m/s so the controller can brake and steer before the drive wheels reach the bend.

## 2. Weight Distribution, Center of Gravity & Yaw Inertia
- **Low vertical CG:** Mount the heaviest component (2S LiPo battery) directly on the bottom plate, millimeters above the floor, to resist rollover during high-G lateral turns.
- **Rear-biased longitudinal CG:** Place the battery directly over or slightly ahead of the rear drive axle (`X = 0` to `+35 mm`) to maximize normal force ($N$) and static tire traction ($\mu N$) during hard acceleration.
- **Minimal yaw moment of inertia ($I_z$):** Cluster heavy electronics (LiPo, ESP32, motor driver, buck converters) tightly near the drive axle and skeletonize the forward neck/boom with truss cutouts so minimal mass sits on the front overhang ("no dumbbell effect").

## 3. Wheelbase, Track Width & Frame Stiffness
- **Track width:** ~90 mm between 34 mm drive wheel centers balances lateral roll stability with a compact turning footprint.
- **Short wheelbase:** Keeping the front low-friction ball caster or PTFE skid pad ~50–55 mm ahead of the axle allows rapid pivoting through S-curves and hairpins.
- **Rigid, lightweight plate:** 2.5–3 mm thick plate (PETG/PLA+ with 3–4 perimeters for 3D printing, or 2 mm FR4/carbon fiber if CNC-cut) with triangular/truss cutouts to eliminate frame flex that otherwise adds phase lag to steering.

## Sources
- Robocraze — Line-follower chassis layout, low CG, and curved sensor geometry overview (`robocraze.com`)
- Zbotic — High-speed line-follower carbon/FR4 frame, forward cantilever boom, and CG placement (`zbotic.in`)
- Repository design notes: [HIGH_SPEED_DESIGN.md](HIGH_SPEED_DESIGN.md), [BUILD_IT_YOURSELF.md](BUILD_IT_YOURSELF.md)
