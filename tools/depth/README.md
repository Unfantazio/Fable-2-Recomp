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
