# Telemetry example

`sample_telemetry.csv` is a small legacy CSV for testing the parser. Since its provenance and fixed/adaptive mode are unrecorded, do not cite it as experimental evidence or use it for mode comparisons.

Run from the repository root:

```sh
python scripts/analyze_telemetry.py examples/telemetry/sample_telemetry.csv
```

The output is a normalized telemetry diagnostic with no physical pass/fail. See [measurement guidance](../../logs/README.md) before logging real runs, and [usage](../../docs/USAGE.md) for the current firmware columns.
