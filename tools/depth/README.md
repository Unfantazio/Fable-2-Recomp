# D3D12 scaled depth clear trial

This opt-in experiment targets the Windows source build with ReXGlue
`bc85af4`. Keep the stock game installation and SDK pin unchanged.
Do not mix this DLL with packaged 1.6.1 or a different runtime revision.

At 2x scale the experiment forwards eligible zero depth and stencil
clears through a 4x view. Full tile rows are supported. A row may also
end one whole tile short of its pitch if the owner is a single-sample
D24FS8 target. The SDK uses the exact clear rectangle to exclude covered
pixels from ownership transfers. The code never widens the clear into
the remaining column. Other scaled cases use the original draw path.

1. Build the matching release with `build.cmd -release fable_2`.
2. From the same developer shell run `python tools/depth/build.py`.
   Run it without concurrent builds or SDK edits. It temporarily modifies
   the D3D12 cache source, copies the experimental GPU plugin to
   `out/depth/rexgpu-xenos.dll`, restores the source and rebuilds the stock
   GPU target. Use the result only after the command succeeds.
3. Use a separate copy of the matching release build for testing. Keep a
   backup of its original plugin. Replace only the test copy's GPU plugin.
4. Compare the same scene at 2x render scale with the same caps and MSAA.
   The existing console command `cvar edram_forward_4x_clears false`
   disables forwarding. Set it to `true` for the candidate. At other
   scales this switch also controls upstream behavior.
5. Close the test instance and restore its original plugin. If a build
   is interrupted, check the SDK diff before building again.

See PROGRESS.md for the sampled workload and remaining visual checks.

## Optional D3D12 texture allocation trial

Use `python tools/depth/build.py --texture-heaps` in step 2 to build the
depth trial plus texture placement. The result goes to
`out/depth-textures/rexgpu-xenos.dll`. The original command still builds
the depth-only comparison plugin. Both use the same SDK and game settings.
Git applies the patch to temporary copies of the pinned SDK sources.

After eight texture creation calls in a frame, eligible single-slice 2D
textures up to 1 MiB can use disjoint regions of 4 MiB default heaps.
The trial allocates at most 16 heaps between cache resets. It retains the
original resource description, mip levels, upload path and state. A texture
keeps its own heap alive until its resource is released. Offsets are never
reused. Ineligible textures and failed allocations use committed resources.
Partially occupied heaps can retain unused VRAM. The 64 MiB limit applies
only to these heaps, not the whole texture cache.

Compare the same transition with `frame_recorder` at level 2, using the
same render target prewarm state on both runs. Inspect `draw_textures_ms`,
`frame_ms` and the following frames. To roll back, restore the original
plugin with the game closed. Keep this experiment out of packaged builds
until long sessions, evictions and other adapters have been tested.

## Optional shared memory trial

Use `python tools/depth/build.py --shared-memory` for the combined depth,
texture and D3D12 shared memory experiment. The plugin is written to
`out/depth-textures-memory/rexgpu-xenos.dll`. Use the separate
`--texture-heaps` build as the control. Keep the same warm cache, save,
resolution, MSAA, frame limits and recorder level in both runs.

The mapping granularity remains 4 MiB. Up to four single-block requests
share a 16 MiB heap using different tile offsets. Only requested tiles
are mapped. Larger requests retain exact-size heaps. A failed batch
allocation retries at 4 MiB. The unused tail can retain up to 12 MiB.
The upload pool for this buffer uses 8 MiB pages instead of 2 MiB.
Larger pages can increase the memory footprint on smaller workloads.
Small texture requests can fill a partially occupied texture heap, but
only a burst can allocate another one. No upload or draw is skipped.

For a reproducible short test, issue the following after loading the
copied save at the same prompt with recorder level 2 enabled.

```text
pad Start 8; wait 78; pad rstick 22000 0 25; pad rstick -22000 0 25; wait 4; framedump
```

Inspect the initial scene transition and the intervals after the first
60 swaps separately. Check `idle_ms` and `fence_wait_ms` alongside texture
time. A long idle interval means that the command thread waited for work.
It does not identify which guest task delayed command production.

## Optional streaming trial

Run `python tools/depth/build.py --streaming` on a configured Windows
checkout. Compare `out/depth-streaming/rexgpu-xenos.dll` with the
`--shared-memory` plugin, keeping the guest executable, queue wait
option, save, prewarm, graphics settings and camera inputs identical.
This is a developer build variant. Restore the original plugin with
the game closed after testing.

A frame with at least 32 texture creations starts a 64-frame window
on the following frame. During that window, an eligible allocation of
up to 384 KiB can open a fresh 4 MiB heap even outside a burst. This
covers small mip chains such as the sampled 512x512 BC5 texture.
The sixteenth heap remains reserved for bursts. Existing free space
can still serve larger eligible textures. The same 64 MiB ceiling,
disjoint offsets, committed fallback and cache reset apply. The pool
can reach its ceiling sooner and leave later loads on the fallback.

Use the camera sequence above. Compare texture CPU time and whole swap
intervals both inside and after the window. Take screenshots after the
frame dump so readback does not affect the timed sample. Compare with
the stock plugin as well as the shared memory control. A moving scene
will differ between captures even at identical settings.

## Load textures while drawing (experimental)

This switch is off by default. It requires the fork launcher, a D3D12
plugin built with `--streaming` and GPU frame sync. Enable the switch
in Graphics, then check `cvar d3d12_overlap_texture_uploads` and
`cvar gpu_sync_at_frame_start` in the console. Both should read true.
Uncheck the switch to restore normal submission timing.

During a large texture load the GPU can run out of work while the CPU
records a long command list. At a draw boundary the plugin can submit
the recorded part once per frame. The list must include a copy request,
at least 32 new textures and at least 8.334 ms of recording time. The
previous guest submission must be complete. An open occlusion query,
busy scratch buffer or pending pipeline creation prevents the split.
Frame-start synchronization stays in place. The extra command list
can add overhead, so compare both settings on the same save.

Measure the first six guest intervals starting with the first heavy scene
frame. Compare their sum alongside the second interval's fence wait.
Record the camera sweep separately. A short wait can also mean the CPU
spent more time preparing the first frame.

## Skip extra depth copies at 2× (experimental)

Use the Windows developer shell with FXC on PATH. Run
`python tools/depth/build.py --streaming --host-pacing --direct-depth`.
Use both DLLs in `out/host-pacing-streaming-direct-depth` with the matching
fork build. The build compiles the HLSL in a temporary directory.

Select D3D12 and 2× internal scale, enable the option and restart the game.
Verify `cvar d3d12_load_depth_directly`. The setting defaults to false.
Uncheck it and restart to restore the normal load path.

The shader reads the existing scaled resolve buffer and expands tiled
20e4 depth directly into a single R32_FLOAT texture. This avoids a
scratch buffer copy. The resolve itself, half-pixel correction, sample
selection and frame-start synchronization stay unchanged. Unsupported
layouts and textures without unordered access use the SDK loader.
Measure whole frames separately from texture loads.

## Capturing a slow transition

Use the matching source build's host console. Enter `cvar frame_recorder 1`
before the transition, or use level 2 for more expensive per-draw CPU
timings. After the hitch enter `framedump`. Wait for the background write
to finish and check `console/frames.csv` before closing the game or dumping
again. Copy the file elsewhere before another dump overwrites it. Enter
`cvar frame_recorder 0` to stop recording.

Each row covers one guest swap interval. At level 2 the draw subzones
are excluded from `draw_ms`. Compare frames with the same draw count and
recorder level. `present_ms` can overlap the command thread. These CPU
timings do not measure display intervals or individual GPU transfers.

## Optional 60/60 presentation experiment

After the matching release build, run
`python tools/depth/build.py --host-pacing --streaming` in the same developer
shell. Copy both `rexruntime.dll` and `rexgpu-xenos.dll` from
`out/host-pacing-streaming` into an isolated copy of that build. Keep the
original pair for rollback. The streaming switch includes the GPU trials
above. Omit it for pacing alone in `out/host-pacing`.

Use the fork launcher with D3D12, VSync, Prevent tearing and both limits
set to 60. Enable **Prefer new frames (experimental)**. The launcher
looks for the option in both DLLs. Verify `cvar d3d12_prefer_fresh_frames`
in the game console. Leave explicit vblank pacing off. Uncheck the option
to restore upstream pacing. Restore both DLLs to undo the GPU trials too.

The runtime wakes a pending UI paint when a guest image arrives and tracks
the acquired submission. A repaint of the same image must wait two frame
periods after the last image change. A 60 Hz deadline with half a period
of jitter allowance bounds the average rate. The VSync gate still applies.
When Windows reports a higher refresh rate incompatible with 60 Hz,
the automatic guest limiter uses its existing software timer even if
the measured vblank rate briefly appears compatible. Explicit vblank
requests and unknown display modes retain the SDK fallback.
