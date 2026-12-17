# Development roadmap

## P0 — Reproducible build and startup

- [x] Verify the upstream checkout and all pinned submodules.
- [x] Compare the installed Windows toolchain with the build requirements.
- [x] Run Python tests and check version constants and manifest names.
- [x] Verify the 1.6.1 Windows archive and launch via desktop shortcut.
- [x] Confirm GOTY detection and user-reported gameplay on Windows 1.6.1.
- [ ] Install missing build tools, build from source and run native and launcher tests.
- [ ] Compare source build startup with the packaged release.

## Later priorities

- P1 — Crashes, hangs, saves and story progression
- P2 — Frame pacing and sustained 60 FPS
  - [x] Record battery throttling and validate the 1440p/60 profile.
  - [x] Measure guest timing and GPU limits on AC in snowy Bowerstone.
  - [x] Replay with warm caches and record thermal slowdown and long frames.
  - [x] Compare scissor extent estimation and submission timing under thermal load.
  - [x] Count D3D12 draws by target and test the index cache threshold.
  - [x] Validate the experimental HDR conversion with synthetic GPU inputs.
  - [ ] Build and compare the HDR candidate in gameplay.
  - [ ] Obtain GPU timestamp measurements for both HDR tiles and resolve operations.
  - [ ] Capture displayed frame times for comparison with the guest loop.
  - [x] Identify the 2240x1440 main scene at 2x with 2560x1440 output.
  - [ ] Trace the final resolve and assess full-width rendering.
- P3 — Native 1440p rendering, UI and aspect ratios
- P4 — Controls, localization and DLC compatibility
- P5 — Graphics options, compatibility and releases
