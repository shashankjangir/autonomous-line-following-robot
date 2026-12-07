# Development guide

Use Python 3.10+ and a C++11-capable g++ compiler for host development. You only need Arduino CLI with `arduino:avr@1.8.8` when compiling the Uno firmware. See [README.md](README.md) for setup.

Before committing a change:

1. Run `python scripts/check.py` from the repository root.
2. Compile both firmware profiles if you touched the sketch or headers.
3. Update the docs if commands, wiring, telemetry fields, or behavior changed.
4. Keep example, simulated, and physically measured data clearly labeled so controller tests are never mixed up with real track runs.

Keep compiled binaries, downloaded toolchains, local config, credentials, and raw logs out of commits. Curated examples belong in `examples/`, and local captures belong in `logs/` (gitignored). Leave `reference/` as an archive of the original six-sensor sketch.

When logging an issue, include the firmware profile, steps to reproduce, expected vs. actual behavior, and any relevant logs. Add tests for the behavior and failure cases you changed.
