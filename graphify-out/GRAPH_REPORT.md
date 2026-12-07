# Graph Report - 4. line following robot  (2026-12-07)

## Corpus Check
- Corpus is ~17,135 words - fits in a single context window. You may not need a graph.

## Summary
- 230 nodes · 358 edges · 12 communities (8 shown, 4 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 29 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Cluster 0
- Cluster 1
- Cluster 2
- Cluster 3
- Cluster 4
- Cluster 5
- Cluster 6
- Cluster 7
- Cluster 8
- Cluster 9
- Cluster 10
- Cluster 11

## God Nodes (most connected - your core abstractions)
1. `Ultrasonic` - 16 edges
2. `run_episode()` - 16 edges
3. `AnalyzerTests` - 16 edges
4. `TinyMLP` - 15 edges
5. `ColorSensor` - 12 edges
6. `SensorCalibrator` - 12 edges
7. `LineController` - 10 edges
8. `main()` - 8 edges
9. `V2CoreTests` - 8 edges
10. `main()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `Webots Track 01: Oval with Twin Chicanes Texture` --shares_data_with--> `Webots R2027a 3D Arena Simulation`  [INFERRED]
  webots/worlds/textures/track_01_oval_chicane.png → README.md
- `Webots Track 02: Deep Hairpin and S-Curves Texture` --shares_data_with--> `Webots R2027a 3D Arena Simulation`  [INFERRED]
  webots/worlds/textures/track_02_hairpin_cross.png → README.md
- `Legacy 6-Sensor AFMotor Line-Follower Sketch` --semantically_similar_to--> `v1 Normalized Centroid and Gated Ambient Control Law`  [INFERRED] [semantically similar]
  reference/original_six_sensor_code.txt → docs/ROADMAP.md
- `main()` --calls--> `clamp()`  [INFERRED]
  webots/controllers/line_follower_v2/line_follower_v2.py → sim/v2_core.py
- `V2CoreTests` --uses--> `SensorCalibrator`  [INFERRED]
  tests/test_v2_core.py → sim/v2_core.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **v1 Arduino Uno Benchmark and Validation Pipeline** — readme_v1_uno_baseline, docs_roadmap_v1_control_math, docs_usage_telemetry_schema, docs_wokwi_wokwi_firmware_demo, docs_validation_software_verification_record, logs_readme_external_ground_truth_schema [EXTRACTED 1.00]
- **v2 ESP32 High-Speed Sim-to-Real Architecture** — readme_v2_esp32_architecture, docs_hardware_v2_esp32_bom, docs_chassis_research_curved_sensor_arc, docs_high_speed_design_tinymlp_speed_cap, readme_multipath_simulator, readme_webots_simulation [EXTRACTED 1.00]

## Communities (12 total, 4 thin omitted)

### Community 0 - "Cluster 0"
Cohesion: 0.09
Nodes (12): build_tracks(), _catmull_rom(), main(), min_dist_to_track(), run_episode(), sample_sensors(), clamp(), LineController (+4 more)

### Community 1 - "Cluster 1"
Cohesion: 0.09
Nodes (25): Host Verification and Evidence Discipline, 7-Stage Simulation-to-Hardware Build Progression, 90mm Track Width and 50-55mm Wheelbase Chassis, Arduino Uno R3 Wiring and Bring-Up, v2 ESP32 India-Sourced BOM and Pin Rules, Cascade Speed-Cap and Wheel PI Architecture, Wokwi Simulation Screenshot (Uno, 3 Pots, Serial Monitor), Simulation-First Engineering Roadmap (+17 more)

### Community 2 - "Cluster 2"
Cohesion: 0.09
Nodes (25): runs-on, steps, strategy, timeout-minutes, runs-on, steps, timeout-minutes, jobs (+17 more)

### Community 4 - "Cluster 4"
Cohesion: 0.21
Nodes (6): analyze_telemetry(), compare_modes(), load_rows(), main(), number(), main()

### Community 5 - "Cluster 5"
Cohesion: 0.15
Nodes (11): ColorSensor, ADDR, CMD_AUTO_INC, CMD_BIT, initialized, ColorType, COLOR_BLACK, COLOR_GREEN (+3 more)

### Community 6 - "Cluster 6"
Cohesion: 0.12
Nodes (9): Ultrasonic, capture, echoPin, lastDistanceCm, lastPingMs, lastValid, pending, started (+1 more)

### Community 7 - "Cluster 7"
Cohesion: 0.20
Nodes (6): build_track_01(), build_track_02(), catmull_rom_closed(), draw_thick_polyline(), main(), world_to_px()

### Community 9 - "Cluster 9"
Cohesion: 0.15
Nodes (4): MotorDriver, in1, in2, pwm

## Knowledge Gaps
- **25 isolated node(s):** `ADDR`, `CMD_BIT`, `CMD_AUTO_INC`, `initialized`, `COLOR_UNKNOWN` (+20 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 91 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ColorSensor` connect `Cluster 5` to `Cluster 9`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `run_episode()` (e.g. with `.step()` and `.normalize()`) actually correct?**
  _`run_episode()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ADDR`, `CMD_BIT`, `CMD_AUTO_INC` to the rest of the system?**
  _25 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Cluster 0` be split into smaller, more focused modules?**
  _Cohesion score 0.09131205673758866 - nodes in this community are weakly interconnected._
- **Why does `Ultrasonic` connect `Cluster 6` to `Cluster 9`?**
  _High betweenness centrality (0.095) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `TinyMLP` (e.g. with `run_episode()` and `V2CoreTests`) actually correct?**
  _`TinyMLP` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `Cluster 1` be split into smaller, more focused modules?**
  _Cohesion score 0.08866995073891626 - nodes in this community are weakly interconnected._