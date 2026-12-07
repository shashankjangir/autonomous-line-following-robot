# Trial evidence

[sample_telemetry.csv](../examples/telemetry/sample_telemetry.csv) is a legacy example with no recorded provenance or mode, meant only for testing the parser.

Save one run per file and keep the unedited originals, including stops and failures, using names like `2026-10-15_room_pair01_fixed.csv` and a matching adaptive file.

For each pair, note the track layout/length, sensor height, battery voltage, firmware profile, gains, start/finish times, lighting setup and measured lux (or mark unknown), mode, completion/lap count, pre-chosen tolerance, video filename, and any interventions. Keep the camera scale and centerline calibration alongside the video.

External measurement CSVs use the header `ms,distance_m,cross_track_mm,adaptive`, where `distance_m` is cumulative measured travel (nondecreasing), `cross_track_mm` is signed lateral offset from centerline, and `adaptive` is `0` or `1`. Measure these from calibrated overhead video or external instrumentation rather than PWM, including stopped and lost-line intervals. Keep one tolerance across all trials and sample densely enough around corners for left-endpoint integration.

Long gaps, resets, malformed rows, and mixed modes are treated as errors rather than silently dropped. Check endpoint failures and full-lap completion separately from numeric accuracy.

Raw logs in this folder are gitignored. Move curated, documented datasets into `examples/` or a dedicated results folder before committing.
