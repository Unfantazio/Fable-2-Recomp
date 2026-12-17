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
  - [ ] Repeat the snowy street scene on AC power and capture guest and displayed frame times.
  - [ ] Verify the scaled resolve during gameplay before claiming native 1440p.
- P3 — Native 1440p rendering, UI and aspect ratios
- P4 — Controls, localization and DLC compatibility
- P5 — Graphics options, compatibility and releases
