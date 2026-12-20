# Development roadmap

## P0 — Reproducible build and startup

- [x] Verify the upstream checkout and all pinned submodules.
- [x] Compare the installed Windows toolchain with the build requirements.
- [x] Run Python tests and check version constants and manifest names.
- [x] Verify the 1.6.1 Windows archive and launch via desktop shortcut.
- [x] Confirm GOTY detection and user-reported gameplay on Windows 1.6.1.
- [x] Build the Windows release executable and runtime from source.
- [ ] Run native and launcher tests.
- [ ] Compare source build startup with the packaged release.

## Later priorities

- P1 — Crashes, hangs, saves and story progression
- P2 — Frame pacing and sustained 60 FPS
  - Baseline observations and trials are recorded in PROGRESS.md.
  - [ ] Verify sustained 60 displayed FPS on AC after warm-up with camera movement.
  - [x] Reproduce the first heavy frame after the loading video and split its CPU time by SDK zone.
  - [x] Expose the SDK render target prewarm option in compatible D3D12 launchers and verify cache reuse.
  - [x] Separate resource creation, guest memory requests and conversion command recording on the first heavy frame. Compare CPU costs with bounded D3D12 texture heaps.
  - [x] Measure sparse allocations and upload pool requests, test batching and separate the scene transition from a short camera sweep.
  - [x] Trace command production across the five transition stalls and compare the opt-in shorter queue wait at a guest limit of 60.
  - [x] Measure individual texture creations during the camera sweep and compare bounded streaming allocation with the shared memory control.
  - [x] Measure direct queue execution and CPU wake-up time at the first post-load fence. Reject early submission after two slower trials.
  - [x] Align clock readings with GPU list and copy markers across the first four frames without changing frame sync or power policy.
  - [x] Reproduce the long post-load wait and align it with GPU timestamps without rapid NVAPI polling. The 46.65 ms sample overlapped 45.11 ms of direct queue spans.
  - [ ] Validate the optional upload split across more scenes and GPU clocks. Check remaining queue stalls and driver contention before enabling it by default.
  - [x] Compare 2x tiled float depth loads against the SDK with readbacks and alternating GPU timestamps. The local saving did not reduce total hitch count in the release pair.
  - [ ] Correlate guest command production with the new interval 8–9 idle gaps and the persistent second-frame wait. Recheck all first 121 intervals before changing defaults.
  - [x] Compare host frame limiting and VSync gate decisions with guest swaps and DXGI presentation gaps under the same time window.
  - [ ] Repeat the opt-in 60/60 trial across scene transitions. Check scanout intervals, GPU power and the first five fence waits before considering a default change.
  - [ ] Lock the camera pose for image checks and investigate 1925 vs 1847 draws at interval 2. Verify transition timing before enabling the shorter wait by default.
  - [ ] Check late texture fallback after the 64-frame window and reproduce the intermittent 18 ms spike before claiming it is fixed.
  - [ ] Check the memory trial under low VRAM and extended streaming.
  - [ ] Validate placement under memory pressure, eviction, cache resets, different scenes and adapters before considering it for the default build.
  - The direct HDR shader trial is inapplicable at 2x. The SDK requires unscaled rendering for that path.
  - [x] Record queue timestamps for both HDR tiles and copy regions, separating submission gaps.
  - [x] Measure D3D12 depth and color target transfers, clears and shared-memory copies separately in short samples.
  - [x] Trace depth ownership and identify the three ranges replaced by two full-row zero clears in the sampled scene.
  - [x] Measure single-column padding in the opt-in 2x build and check both planes after large clears in the snowy scene.
  - [ ] Test nonzero padding, smaller clears, EDRAM wrap, shadow edges and temporal effects across levels and GPUs. Keep the default runtime unchanged pending verification.
  - [x] Map the six remaining depth ranges in frame 2980 to five timed batches and their source and destination sample counts.
  - [ ] Check intervening writes and stencil usage before trying to combine the 4x to 1x to 4x transfers at tile 630.
  - [ ] Compare power and pacing at 60 FPS over sustained gameplay within the user's thermal budget.
  - [ ] Verify which scaled resolve dispatches dominate and compare any changes with stock images at matched clocks.
  - [ ] Check physical tearing and pacing on the laptop display with and without swap-chain VRR.
  - [ ] Capture displayed frame times for comparison with the guest loop.
- P3 — Internal resolution, UI and aspect ratios
  - Upstream already supports 2560x1440 output. The observed 1120x720 scene scales to 2240x1440 at 2x. MSAA is independent.
  - [ ] Trace the final resolve and check upstream paths for an internal 2560x1440 scene before proposing changes.
  - [ ] Verify scene dimensions, projection, UI, animation, physics, cutscenes and scripts before claiming native 2560x1440 at 60 FPS.
- P4 — Controls, localization and DLC compatibility
- P5 — Graphics options, compatibility and releases
  - [ ] Verify the fork release and launcher update channel before distribution. The current updater still targets himdo releases. Keep all game content and saves outside release archives.
