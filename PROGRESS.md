# Development record

## Attribution audit (2026-12-18)

Compared all nine fork commits through `fc567cd` with himdo/Fable-2-Recomp
at `5162170`. `git diff 5162170 fc567cd -- launcher src thirdparty` is empty.
The fork added measurement tools, tests, documentation, ignore rules and an
optional HDR shader experiment. It did not add resolution modes or change
the default renderer. The earlier description of 2x as native 2560x1440
was incorrect. The roadmap's profile check only verified configuration.

| Quantity | Evidence for the observed widescreen path |
| --- | --- |
| Guest render size | `src/core/hotfunc/render/InitRenderSettings_8238DE58.cpp` and the source build log report 1120x720. |
| Internal scaling | Existing `resolution_scale=2` gives 2240x1440 for the main scene, consistent with the two captured 1.6.1 scissor regions below. |
| MSAA | The captured targets use two samples per pixel. Sample count does not increase the scene width. |
| Output | Both tag `1.6.1` and `5162170` map the 1440p preset to 2560x1440 in `launcher/Fable2.Launcher/GraphicsSettings.cs`. The source build logged a 2560x1440 window. |

`src/core/fable2_fit_window.h` describes the anamorphic buffer and presentation.
This evidence applies to the measured path. Other paths and the final resolve
need separate verification. Sustained displayed 60 FPS remains unverified.

Commit `1dd93eb` emptied the roadmap. Commit `673dc52` restored it but
dropped the explicit investigation of stalls above 100 ms. That item is open again.

## Checkout verification (2026-12-17)

On 2026-12-17, all 23 recursive submodules matched the revisions pinned by
upstream commit `5162170370008b38fc88c6dd71af532548e1476e`. Git reported a clean
working tree after verification.

On Windows, Git initially failed to write two Vulkan Loader test fixtures
because their paths were too long. Enabling `core.longpaths` locally in that
submodule and restoring the two missing files from the index resolved the error.

## Windows release check (2026-12-17)

Installed the upstream [Windows 1.6.1 release](https://github.com/himdo/Fable-2-Recomp/releases/tag/1.6.1)
outside the checkout. The ZIP matched the GitHub SHA-256 digest
`b7d573bbfae5ca6d547f694b37573d2fc50424cf9432bffe6ef7dae202ca6ebc`.
The desktop shortcut opened a responsive launcher with the install directory
as its working directory. No GOTY ISO or extracted default.xex was found.
Game startup, saves and performance were untested at this stage.

At upstream 5162170 with Python 3.12.16 and tests/requirements.txt, pytest
reported 748 passed, 3 skipped and 15 expected failures. Version constants
and manifest names passed validation. Set PYTHONUTF8=1 for the manifest
check on Windows when Git returns a UTF-8 path containing Cyrillic.

Native build and native tests were pending at this stage. CMake, Ninja, LLVM 22+,
Visual Studio Build Tools and Windows SDK were not detected in the usual
locations or on PATH. The launcher tests require the .NET 8 SDK.

## Windows 1.6.1 performance check (2026-12-17)

The user reached gameplay on GOTY USA/Europe. Their overlay showed 15 FPS,
99% GPU utilization, 210 MHz and 28 W. The saved profile requested 3840x2160,
3x rendering and unlimited guest and host rates on a 2560x1440 display.
Backed up both local profiles and verified matching 2560x1440 output,
2x render scale and 60/60 guest and host limits. Kept VSync, GPU frame
sync and texture filtering unchanged.

The release started on the RTX 3070 Ti Laptop GPU. On battery, NVIDIA reported
a 30 W limit under load, active software power and thermal limits and samples
as low as 210 MHz at 100% utilization. An early D3D12 warning reported an
unscaled 1280x720 swap source. Verify the gameplay resolve separately.

With FABLE2_FPS_METER=1, pre-game frames 900 through 1900 spanned 30.29 s.
Estimated guest loop rate was 33.05 FPS, 1% low 13.71 FPS, mean 30.26 ms,
worst 185.19 ms and 119 intervals over 50 ms. This includes startup content,
cannot be compared to the gameplay screenshot and does not measure display
presents. The release flushes the log every frame, which can add overhead.
Reproduce with Python from the checkout using the saved per-frame log:

    python tools/summarize_fps_161.py path/to/fps_meter.log 900 1900

The tool accepts inclusive frame numbers for 1.6.1 only. Current source
uses a different windowed format. Pytest passed 753 tests with 3 skips
and 15 expected failures. No game binary changes or native build.

## AC gameplay sample (2026-12-17)

Release 1.6.1 ran in a separate local folder with copied saves. The user
entered snowy Bowerstone. The profile hashes matched the main install.
The NVIDIA overlay showed 58 FPS and a 30 FPS 1% low at one point.
The table estimates guest loop timing from the per-frame log.

| Frames | Seconds | FPS | 1% low | Mean ms | Worst ms | Over 50 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6323–8312 | 35.91 | 55.42 | 35.91 | 18.05 | 49.75 | 0 |
| 8744–10277 | 31.88 | 48.12 | 7.40 | 20.78 | 666.67 | 5 |
| 9518–10277 (after stalls) | 15.76 | 48.22 | 33.35 | 20.74 | 36.90 | 0 |

Mean GPU clocks fell from 1409 to 1298 MHz. NVIDIA reported software
thermal slowdown in 31 of 32 warmed samples, peaking at 87.12 C.
GPU use fell to 10% and 9% near frames 9485 and 9517. No matching game
error identified the cause. The five stalls need separate investigation.
Actual display intervals and gameplay resolve dimensions remain unverified.

Backed up the installed local D3D12 caches and copied the expanded test
caches after checking binary hashes and exact cache prefixes. Verified
both copies by SHA-256. No cache files are tracked. Test a repeat traversal
before attributing any improvement to cache reuse. Five analyzer tests passed.

## Warm cache replay on AC (2026-12-17)

Release 1.6.1 loaded 153 shaders and built 290 cached pipelines in 37 ms
(pipeline creation only). Used console boot continue and pad input on a
save copy. Runtime scale was 2x. Frames 6940–10356 in snowy Bowerstone
included movement and camera turns. In 61.71 s the guest loop averaged
55.37 FPS, 39.78 FPS 1% low, 18.06 ms mean and one frame over 50 ms
(51.02 ms). Thermal slowdown was active in 31/62 samples. The route
differed from the earlier run, so cache causality remains unproven.

With guest limit 60, short host 60/0/60 samples averaged 50.69/47.94/45.44
FPS. GPU clocks fell to 1050 MHz. No clear win. Restored host 60 and
closed the test instance. No changes to the installed profile.

## D3D12 warmed comparison (2026-12-17)

Release 1.6.1 on AC, copied slot, warm cache, 2x and 60/60. After moving
and turning the camera, alternated live console settings without restarting.
A is stock, S enables execute_unclipped_draw_vs_on_cpu_with_scissor,
B disables d3d12_submit_on_primary_buffer_end. Each changes one flag.

| Mode | Guest frames | Mean MHz | FPS | 1% low | Worst ms |
| --- | --- | ---: | ---: | ---: | ---: |
| A | 4298–4864 | 1437 | 56.62 | 35.55 | 50.25 |
| S | 4918–5461 | 1397 | 54.54 | 44.40 | 25.58 |
| B | 5499–5860 | 1457 | 36.26 | 31.69 | 33.22 |
| A | 5903–6432 | 1239 | 52.99 | 40.07 | 27.17 |
| B | 6474–6889 | 1338 | 41.78 | 36.43 | 28.41 |
| S | 6936–7450 | 1172 | 51.96 | 44.60 | 22.94 |
| A | 7501–7993 | 1094 | 49.32 | 39.43 | 27.10 |

The second S endpoint was unreadable live. Used a 9.91 s subrange from
the completed log. Across all 75.56 s including switches, two intervals
exceeded 50 ms, worst 51.02 ms. Thermal slowdown was active in all ten
samples of each of the last five windows. S had better lows but no clear
mean gain at comparable clocks. B regressed. Restored stock values and
verified matching profile hashes. Five analyzer tests passed.

## D3D12 frame capture and index cache trial (2026-12-17)

Captured snowy Bowerstone with RenderDoc 1.47. The local capture contains
game content and must stay outside Git. Replay counters were unavailable
(the UI stalled and the native helper crashed). Converted to XML with
renderdoccmd convert -f input.rdc -o frame.xml -c xml and ran
`python tools/profile_d3d12_draws.py frame.xml`. Two independent counts
agreed after tracking interleaved command lists separately.

Of 3,842 recorded draws, 3,441 used the same float HDR and depth targets
with 2x MSAA. The two viewport groups had 1,823 and 1,618 draws, with
scissor extents of 2240x1152 and 2240x288. This matches the 1120x720
guest scene at 2x, narrower than the 2560x1440 output. Draw count does
not measure GPU duration. There were 70 dispatches and 214 barrier calls.

In a separate uninstrumented-by-RenderDoc run with the guest meter on,
alternated primitive_processor_cache_min_indices between 0 and 4096.
Of 2,896 indexed draws in the capture, 2,754 were below this threshold.
Five consecutive test windows returned 54.28, 53.15, 54.55, 53.26 and
52.40 FPS as mean clocks dropped from 1395 to 1193 MHz. Frames 5207–8081
including transitions averaged 53.53 FPS over 53.71 s, 1% low 40.06,
worst 48.78 ms, zero over 50 ms. No consistent win. Restored 0 and
closed the test game. Six targeted tests passed.

## Experimental HDR conversion

The candidate matched all 65,536 binary16 inputs on AMD and NVIDIA.
On the RTX 3070 Ti Laptop GPU the synthetic 2240x1440 two-sample
dispatch took about 0.082 ms versus 0.177 ms for the SDK shader.
The 1.6.1 game booted, but its runtime lacks resolve_direct_hdr_depth.
These synthetic timings cover one dispatch. They do not establish an
in-game speedup or equivalent image quality across a full frame.

## Windows source build and HDR trial (2026-12-18)

Built the release executable and baseline runtime from `fc567cd`. Rebuilt
`rexgpu-xenos` with the optional HDR conversion overlay and restored the
SDK sources. Both replacement shader blobs were present only in the
candidate DLL. **Correction from the GPU trace below:** the SDK bypassed
both direct conversion shaders at 2x. The table compares two binaries
running the same scaled resolve path.
The Python suite passed on rerun (754 passed, 3 skipped, 15 expected
failures) after a transient scenario test failure.

On AC, loaded the same copied slot with the same executable, requested
movement and camera turns, then waited 42 seconds before sampling. The
console reported scale 2, MSAA enabled, direct HDR depth enabled and
direct-to-texture mode 2 in both builds. Excluded a run that switched
from battery to AC. No changes were made to the installed game.

Each row summarizes nine complete five-second windows after warm-up.
Rate is the mean of the logged main-loop rates. Worst and hitch counts
cover the same windows. GPU means use 49 samples around each interval.
The meter in `src/diagnostics/fps_meter.h` does not track displayed frames.

| Runtime | Rate/s | Worst ms | Over 50 ms | GPU MHz | GPU W | Thermal slowdown samples |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock, Dec 17 | 60.00 | 37.7 | 0 | 1463 | 111.88 | 22/49 |
| Stock, Dec 18 | 59.84 | 36.5 | 0 | 1219 | 97.38 | 49/49 |
| HDR, Dec 18 | 59.14 | 37.5 | 0 | 1111 | 93.01 | 49/49 |

The HDR run averaged 0.70 fewer iterations per second than the same-day
baseline at a lower GPU clock. Thermal limits and the 60 cap prevent
attributing that difference to the shader. No gameplay gain demonstrated.
All runs exceeded the 16.67 ms budget at least once. These short samples
cannot rule out intermittent stalls. Image parity and gameplay regressions
remain untested. Restored the stock test DLL and verified its hash.

## D3D12 queue and presentation audit (2026-12-18)

Compared with upstream `5162170` and its SDK `bc85af4`. No fork changes
to the default launcher, renderer or SDK pin. In the SDK's
`src/graphics/d3d12/render_target_cache.cpp`, the direct HDR/depth path
requires `!draw_resolution_scaled`. At scale 2, the enabled cvar does not
override this check. The local timestamp probes recorded no direct
conversion calls. The earlier synthetic speedup cannot help this path.

Instrumented a local release build using D3D12 timestamp queries on the
direct queue. Read results after submission fence completion. Sampled one
frame in ten, reserving every 60th frame for separate shader grouping.
Grouped draws by RT0 format and scaled scissor extent. Formats 3 and 12
cover the two guest 7e3 variants. Group boundaries can include state
changes, barriers and target transfers. A gap between command lists may
include other queue work or waiting for the CPU. These measurements do
not isolate individual shader execution times.

The initial coarse trace included a submission gap in the color copy
interval. Subsequent runs separated copy completion, submission boundaries
and direct conversion. All used a copied save, AC power, warm-up, scripted
movement and camera turns, 60/60 limits and the same 2x render profile.
The installed release and this source build use different SDK revisions.

### Stock presentation with detailed probes

The last 2,200 guest frame numbers, excluding the final sample and shader
breakdowns, yielded 182 sampled frames. Median measured queue span was
15.54 ms. The rows below are independent percentiles in milliseconds.

| Queue interval | Median | p95 |
| --- | ---: | ---: |
| HDR draws, 2240x1152 | 2.337 | 2.490 |
| HDR draws, 2240x288 | 1.012 | 1.663 |
| HDR draws, 2240x1440 | 0.705 | 0.872 |
| Other HDR draw regions | 0.736 | 1.061 |
| Color copies with HDR RT0 | 0.563 | 0.585 |
| Depth copies with HDR RT0 | 0.254 | 0.259 |
| All other draw regions combined | 6.854 | 7.505 |
| All other copies combined | 1.225 | 1.277 |
| Copy end to next marker | 1.336 | 1.385 |
| Submission boundaries | 0.118 | 0.260 |
| Submission setup | 0.001 | 0.003 |
| Guest swap | 0.245 | 0.250 |

The larger tile was the most expensive HDR group. The non-HDR draw
aggregate contains several passes. Separate depth work, target transfers
and clears from those draws before changing them. The guest swap excludes
the UI queue work and scanout.

### Frame delivery

The stock D3D12 presenter in both SDK revisions permits tearing when
supported even with the software vsync gate enabled. Tested the existing
`d3d12_allow_variable_refresh_rate_and_tearing` switch and two local
presenter experiments. DXGI frame statistics were available without
elevating the process. PresentMon could not start its ETW session.

Guest rates average nine five-second windows. DXGI rates use the change in
PresentCount across 45 seconds ending 2.5 seconds before the last sample.
The p99 column measures intervals between CPU timestamps just after
Present returned. It cannot establish physical scanout times, unique game
frames, input latency or absence of visible tearing.

| Presenter | Guest/s | DXGI/s | p99 ms | Mean GPU MHz |
| --- | ---: | ---: | ---: | ---: |
| Stock, coarse probes | 59.77 | 55.87 | 32.57 | 1253 |
| Sync interval 1 | 58.37 | 55.65 | 33.11 | 1102 |
| Sync interval 1, early host gate, no duplicate vsync gate | 58.74 | 55.49 | 33.11 | 1116 |
| Stock, detailed probes | 57.44 | 57.14 | 32.25 | 1075 |
| Stock, detailed probes, tearing and VRR disabled | 57.61 | 56.62 | 32.82 | 1074 |

The last pair both reported thermal slowdown in all 49 samples at
approximately 86.6 C. Worst guest intervals were 36.8 and 39.5 ms.
Neither warm window contained a guest interval over 50 ms. Startup and
loading did have stalls. None of the trials established a speedup or
sustained 60 displayed FPS. Reverted both custom presenter experiments.

With the existing option set to false, Present flags changed from 516
to 4 (RESTART only), removing ALLOW_TEARING. Also verified that a copy
of release 1.6.1 with matching executable and DLL hashes read the option,
vsync, scale and host cap. Applied only this reversible configuration
change locally for the tearing request. It also disables swap-chain VRR.
Physical tearing, visual parity and longer gameplay still need verification.

## Depth transfers and launcher controls (2026-12-18)

Upstream `5162170` already has frame caps, VSync and SDK transfer controls.
Added timestamp boundaries around D3D12 target transfers, clears and
CopyBufferRegion in a local diagnostic build. Kept 2x, 60/60, VSync and
the no-tearing option for both depth trials. Stopped at the first observed
75 C threshold to limit heating. Samples reached 75.6 C. These are brief
post-load samples, before the scripted camera sweep. Clocks and sampling
boundaries differ from the earlier warm 6.85 ms aggregate.

| Median ms per sampled frame | Stock depth test | Always write depth |
| --- | ---: | ---: |
| Depth target transfers | 2.402 | 2.370 |
| Color target transfers | 0.158 | 0.156 |
| Depth clear | 0.023 | 0.022 |
| Color clear | 0.009 | 0.010 |
| Shared-memory buffer copies | 0.026 | 0.033 |
| Remaining non-HDR draw intervals | 1.577 | 1.563 |

Selected 21 and 17 coarse samples containing both HDR tiles and swap.
The transfer region includes barriers and setup. Its depth p95 was
2.593 vs 5.596 ms. With so few samples the p95 is sensitive to outliers.
No reliable benefit from disabling `depth_transfer_not_equal_test`.
Kept the original runtime. The optional 55 cap also reached the stop
threshold. No sustained cooling or stall reduction was demonstrated.

New launcher features include paired 60/55 cap buttons, D3D12 tearing
control, and widescreen scene estimates independent of output resolution.
Tested both buttons in the Windows UI. Saved 60/60 and verified the values,
VSync, scale and tearing flag in a matching release 1.6.1 copy via console.
That release does not expose the disable_msaa cvar. The installed launcher
detected GOTY and saved the same profile. Launcher configuration tests
and 21 targeted Python tests passed. Vulkan and Linux UI remain untested.

## Scaled depth clear experiment (2026-12-18)

Compared fork `9bea2ea` with upstream `5162170`. Both pin SDK `bc85af4`.
The original D3D12 TryForwardClearThrough4xView already handles unscaled
clears. It rejects scaled draws. The optional build in `tools/depth`
extends the existing checks to a narrow 2x case. It requires a depth-only
zero clear that replaces all stencil bits with zero, exact nondegenerate
rectangle corners, matching depth base, and whole rows from the origin
through the full pitch. The fallback handles partial rows and color writes.

At 1120x720 guest size, 2x scale, 2x scene MSAA and 2560x1440 output,
two 4x clear views covered 560x720 and 280x176 guest pixels. The first
mapped to 1,260 tiles starting at tile 1,008 and wrapped at 2,048, producing
two ownership ranges. The second mapped to 154 tiles from tile 630.
Forwarding both replaced three transfer ranges with two direct clears.
The 480-pixel clear in a 520-pixel pitch stayed on the original path.

| Short run | Sampled frames | Depth ranges | Transfer batches | Transfer ms | Clear ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stock decisions | 20 | 13 | 11 | 2.428 | 0.022 |
| Candidate 1 | 32 | 10 | 9 | 1.709 | 0.040 |
| Candidate 2 | 16 | 10 | 9 | 1.737 | 0.041 |
| Candidate 3 | 21 | 10 | 9 | 1.681 | 0.039 |

Medians use queue timestamps and ownership records for sampled frames
with both HDR tiles and a swap. The baseline also classified eligible
draws for tracing but retained the stock GPU operations. Matching frame
numbers and both HDR draw counts left 8, 8 and 13 pairs respectively.
Median combined transfer and clear cost fell by 0.679, 0.695 and 0.707 ms
in those subsets. Clocks differed across runs. These are stage timings.

In a separate photo-mode check, toggling `edram_forward_4x_clears` off,
on and off produced five 2560x1440 captures. No obvious missing geometry
or shadows appeared in the previews. Mean absolute RGB differences across
switches were 1.44 and 1.21 levels out of 255, compared with 1.76 and
1.36 within each mode. Snow and other moving content prevent an exact
comparison. No captures or game files are included.

The separate uninstrumented build loaded the copied save. Ten targeted
tests passed, including SDK restoration and edit protection. A 75 C stop
threshold ended the timing runs before sustained gameplay, with telemetry
up to 75.69 C. Loading stalls remain. Power savings, frame delivery,
shadow and stencil correctness across scenes, and long-run stability are
open. The installed 1.6.1 runtime uses a different SDK and was left intact.

## One-column depth clear trial (2026-12-18)

Upstream `5162170` and fork `c26f85d` pin ReXGlue `bc85af4`. The fork's
previous trial supported full rows only. The new opt-in build also forwards
zero clears that leave one whole tile column untouched on a single-sample
D24FS8 owner. The 4x views measured 480x512 (pitch 520), 120x128 and
120x88 (pitch 160). The SDK retains the original rectangle. Scene MSAA
remained 2x, with 1120x720 scaled 2x to 2240x1440 and 2560x1440 output.

One instrumented run alternated paths every 20 frames. The stock path
classified draws but kept upstream GPU operations. Sampling every tenth
frame with both HDR tiles and a swap gave these medians on a 3070 Ti Laptop.
The last column is the median of per-frame sums of GPU timestamps.

| Path | Samples | Depth ranges | Transfer batches | Transfer + clear ms |
| --- | ---: | ---: | ---: | ---: |
| Stock decisions | 6 | 13 | 11 | 2.380 |
| Full rows | 8 | 10 | 9 | 1.782 |
| Full rows and one-column padding | 6 | 6 | 5 | 0.974 |

Scene content and clocks varied. With matched HDR draw counts (586, 570),
frame 2950 took 2.358 ms on stock and frames 2980 and 2990 took 0.915 and
0.909 ms on the candidate. Frame 2980 still transferred tiles 48–63 and
five ranges involving targets based at 0, 630 and 1008.

Separate GPU readbacks after 22 large clears (7 stock, 8 full-row, 7 new)
found zero depth and stencil in the 1920x2048 active area. The 160x2048
strip was also zero, so preservation of nonzero padding remains unverified.
Five photo-mode captures showed no obvious missing shadows. Mean absolute
RGB changes across toggles were 1.74 and 1.61 out of 255 versus 1.86 and
1.45 within modes. Moving snow limits this comparison.

Eleven tests passed. The uninstrumented build loaded the copied save with
60/60 caps, VSync enabled and the DXGI tearing option disabled
(`vsync = true`, `d3d12_allow_variable_refresh_rate_and_tearing = false`).
The last five-second window measured 49.5 main-loop iterations/s with a
138.6 ms stall. The 75 C guard stopped that run at 75.28 C (peak 112.67 W).
Sustained frame delivery, tearing, reduced power and visual equivalence
across scenes and hardware remain unverified. Stock plugins were restored.

## First scene hitch and remaining depth work (2026-12-18)

Compared fork `3679a72` against upstream `5162170` with SDK `bc85af4`.
The SDK already records guest swap intervals and supports optional internal
pipeline and render target preloading. Added a host `framedump` command
and exposed `rt_pipeline_prewarm` in the launcher for matching Windows
D3D12 plugins. Both features remain opt-in. The installed 1.6.1 GPU plugin
lacks that setting and was left unchanged.

The earlier GPU trace at frame 2980 contained six depth ranges in five
batches. Tile ends below are exclusive. Sample counts refer to the view.

| Tile range | Source to destination base and samples | Batch GPU ms |
| --- | --- | ---: |
| 48–64 | 0 1x to 48 1x | 0.017 |
| 630–1008 and 1008–1260 | 0 4x and 1008 2x to 630 4x | 0.220 |
| 630–1260 | 630 4x to 630 1x | 0.280 |
| 630–1260 | 630 1x to 630 4x | 0.228 |
| 1008–1260 | 630 4x to 1008 2x with host depth | 0.104 |

The first range precedes a combined color and depth clear. The two
opposite transfers cover different sample layouts. No proof of redundant
writes was found. All six were retained. This sample measures steady
scene work separately from the transition below.

On AC with the same copied save, the first 1599-draw frame after video
reproduced a long interval. The original GPU plugin took 128.050 ms at
recorder level 1, including 113.137 ms in draw handling and 1.166 ms in
fence waits. An earlier 185.320 ms loading interval included 183.90 ms
of command-thread idle time. The previous 138.6 ms main-loop reading
had no zone trace, so attribution is limited to these reproductions.

Level 2 measurements with the one-column depth trial, in milliseconds
of CPU wall time between guest swaps, with 321 cached graphics pipelines
reported on the initial runs. The first three runs below also recorded
main-loop boundaries. The last used the release build and launcher config
writer. The SDK reported 41 internal pipelines and 38 targets restored on
each warm launch.

| Prewarm | First frame | Render targets | Textures | Idle |
| --- | ---: | ---: | ---: | ---: |
| Off | 144.323 | 33.850 | 65.801 | 20.178 |
| First recording | 112.593 | 29.206 | 61.991 | 0.000 |
| Warm | 106.005 | 0.409 | 64.434 | 20.751 |
| Warm repeat | 88.489 | 0.420 | 63.628 | 0.000 |

Render target setup consistently shrank. Total times varied with idle
time and recorder overhead. The following 67 intervals on the last run
had median 16.728 ms, p95 34.956 ms and maximum 39.670 ms. The texture
zone includes requests, allocation and loading. Its breakdown is open.
Scene size stayed 1120x720 at 2x scale (2240x1440), 2x scene MSAA, output
2560x1440, 60/60 caps, VSync enabled and DXGI tearing disallowed.

Windows runtime and launcher builds passed with warnings. 194 targeted
Python tests and the launcher configuration suite passed. Verified plugin
detection on both DLLs and read back the final settings in game. The two
longer runs stopped at the 75 C threshold (highest sample 75.56 C, one
159.77 W reading). The final run ended at 72.88 C, peak 110.31 W. Short
samples do not establish thermal savings, physical display pacing, visual
equivalence across scenes or sustained 60 FPS. Test files were restored.

## Texture creation during the first scene (2026-12-18)

Compared fork `6ac5479` with upstream `5162170` and SDK `bc85af4`.
The SDK already batches shared memory ranges and skips unchanged uploads.
Its D3D12 texture cache calls CreateCommittedResource for each new texture.
The optional `tools/depth/build.py --texture-heaps` build adds bounded,
non-overlapping placements for small texture bursts over the depth trial.
Default builds and the SDK pin are unchanged.

Five AC runs used the copied save, 60/60 caps, VSync on, DXGI tearing
disallowed, 1120x720 at 2x scale (2240x1440), 2x scene MSAA, 2560x1440
output and a warm render target cache. All used SDK recorder level 2.
Numbers are CPU milliseconds in the first 1599-draw guest swap interval.

| D3D12 path | Additional timers | Texture zone | Render targets | Frame |
| --- | --- | ---: | ---: | ---: |
| Upstream operations | Yes | 70.674 | 12.806 | 106.679 |
| Depth trial | Yes | 64.016 | 0.458 | 88.447 |
| Depth plus placement | Yes | 34.662 | 0.405 | 58.409 |
| Depth trial | No | 60.903 | 0.441 | 84.363 |
| Depth plus placement | No | 34.332 | 0.381 | 54.823 |

The upstream run restored 38 render targets and issued 1544 texture
requests. Both instrumented depth runs restored 44 targets and issued
1538 requests. Use the depth pairs to isolate the placement change.
Local timers in CreateTexture measured 149 calls in both, falling from
42.907 to 13.317 ms. The candidate placed 131 textures and opened five
heaps in that frame. Batched shared memory requests took 19.078 and
19.521 ms, including 0.834 and 0.918 ms copying about 29.6 MiB.
Committing prepared loads took 0.481 and 0.452 ms, including 0.354 and
0.325 ms recording conversion work. Nested times overlap. These timings
exclude the GPU execution cost of conversion.

In the two runs without extra timers the next 53 intervals had medians
of 16.793 and 16.723 ms and p95 of 36.465 and 37.880 ms respectively.
The transition improved in both pairs. Sustained pacing remains open.
Four photo previews showed no obvious missing textures. Camera motion
and snow preclude pixel equivalence. The temperature guard stayed at
75 C. Highest sampled temperature and power across runs were 73.50 C
and 116.46 W. No thermal savings established.

Thirteen targeted tests passed. Release builds succeeded with SDK
warnings. Verified restoration of the test executable, DLLs and settings,
and a clean SDK checkout. The installed 1.6.1 game was untouched. Check
VRAM retention, long sessions, other hardware and visual parity before
enabling this path by default.

## Shared memory and the first camera sweep (2026-12-18)

Compared fork `89b8ed3` and upstream `5162170` with SDK `bc85af4`.
Upstream already groups adjacent sparse blocks and recycles upload pages
after fence completion. The previous trial changed texture allocation.
The optional `--shared-memory` build packs four independent 4 MiB blocks
per heap, uses 8 MiB shared upload pages and allows small follow-up texture
loads to use remaining space in a texture heap. See `tools/depth/README.md`
for the test sequence, fallback and additional memory costs.

Five AC runs used a copied save, warm render target cache, 60/60 caps,
VSync on, DXGI tearing disallowed and recorder level 2. Scene rendering
remained 1120x720 at 2x scale (2240x1440), 2x scene MSAA, 2560x1440
output. All first heavy frames had 1599 draws. Times below are CPU
milliseconds per guest swap interval. Each row represents one run.

| D3D12 path | Frame | Texture zone | Memory requests | Sparse mapping | Upload pool |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream plugin | 104.582 | 78.384 | — | — | — |
| Previous texture trial | 62.867 | 37.177 | 20.728 | 9.665 | 6.204 |
| Add sparse batching alone | 59.184 | 35.577 | 19.459 | 5.358 | 9.382 |
| Combined trial | 51.449 | 28.775 | 13.690 | 5.512 | 3.797 |
| Combined without local timers | 47.640 | 27.177 | — | — | — |

The three instrumented runs issued 1538 texture requests each and copied
about 29.6 MiB. Sparse mapping and upload pool timings are nested within
memory requests. They cover texture work only. The first and third runs
of this subset used 15 mappings each, with 15 versus 4 heap creations.
The change from 20.728 to 13.690 ms is a single comparison. The effect of
page size alone was not isolated. A 27.385 ms interval in the batching-only
trial included 17.671 ms creating two textures. This spike did not repeat
in the combined runs, so its elimination remains unproven.

In the final run, 121 of 130 intervals after the first heavy frame took
at most 18.18 ms. Intervals 3–7 took 35.630–37.884 ms and included
29.9–32.5 ms of command thread idle time. After excluding the first 60
intervals, the remaining 70 averaged 60.00 swaps/s over 1.167 s, p95
17.096 ms and maximum 17.338 ms. Upstream averaged 59.98 over 66 such
intervals. Sustained pacing and physical display tearing remain open.

Fifteen tests passed, including mapping offsets, allocation failure,
fallback and source restoration. Release builds succeeded with SDK
warnings. A final preview showed no obvious missing textures. Exact
visual parity and long-term memory use remain unverified. The instrumented
combined run stopped at 75.00 C after its dump. The final run peaked at
73.94 C and 112.76 W. No cooling benefit established. The test executable,
plugins and settings were restored and the installed 1.6.1 was untouched.

## Guest queue stalls during the loading transition (2026-12-20)

Compared fork `879249c` with himdo `5162170` and SDK `bc85af4`.
Upstream already checks the queue again on timeout. A local sampling
build found the world thread inside the blocking wait at 0x8235DB30
in 157/157 samples from seven long gaps between render loop calls.
The render thread was in the queue polling path in 137/157 samples.
These are guest CPU samples, separate from the command processor trace.
The video end log has a 300 ms grace period, so it cannot date this
transition precisely.

New opt-in **Advanced Options → Patches → Shorter transition wait (60 FPS)**
(`[patches] shorten_transition_wait` in `fable2_config.toml`, default false).
The launcher checks the executable for the option. The world thread
marks only the wait under the call at 0x822C20A8 at guest limit 60.
For empty queue 1 with the observed 33.33 ms timeout, the render hook
takes the existing final check after 2.08 ms. It leaves the lock, clock,
pending commands, other queues and rendering settings alone. The wait
can occur outside this scene. Disable the option to restore stock polling.

Two warm AC runs used the same Release executable, copied save, camera
inputs and combined D3D12 memory trial. Guest and host caps were 60,
VSync on, tearing disallowed, prewarm on, recorder level 2. The previous
upstream plugin run provides context only. Scene settings were unchanged
(1120x720 at 2x gives 2240x1440, 2x MSAA, 2560x1440 output).
Interval 0 is the first 1599-draw frame. Intervals 3–7 each had 1987
draws. Rates and percentiles below cover all recorded guest swaps after
interval 0. They do not measure displayed frames.

| Path | Interval 0 ms | 3–7 ms | 3–7 idle ms | Samples | Swaps/s | p95 ms | Max ms | >25 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier upstream plugin | 104.582 | 30.322–39.375 | 17.750–32.212 | 126 | 56.90 | 27.400 | 39.375 | 8 |
| Option off | 54.837 | 36.655–38.742 | 29.501–32.435 | 126 | 56.86 | 21.447 | 38.742 | 6 |
| Option on | 63.295 | 15.499–19.499 | 0.000 | 127 | 59.49 | 17.260 | 25.954 | 1 |

A separate instrumented pair also showed the five stalls shrinking
(36.399–39.125 to 11.773–19.679 ms). In the Release pair the first
frame got slower, including 30.471 vs 41.946 ms in texture preparation.
Interval 25 with the option on spent 18.031 of 25.954 ms there.
After the first 60 intervals, both windows lasted about 1.1 s and
averaged 60.00 vs 59.99 swaps/s. Peak GPU readings were 70.44 vs
72.09 C and 104.52 vs 105.97 W. No cooling benefit established.

Matching draw counts in intervals 3–7 do not establish parity. Interval
2 differed (1925 vs 1847 draws) in the Release pair. Check that adjacent
frame and game timing before changing defaults. No sustained display,
tearing, script, physics, cutscene or cross-adapter validation yet.

Release and launcher built with warnings. Launcher config checks and
79 selected Python tests passed. A local isolated check exercised the
hook conditions with synthetic register values and limits. Both game
logs had the same two missing update device messages. Test settings,
plugin and executable were restored. Installed 1.6.1 was unchanged.

## Texture allocations after a loading burst (2026-12-20)

Compared fork `b6d10ca` with himdo `5162170` and SDK `bc85af4`.
Upstream uses committed textures. The fork's combined memory trial
already used spare space but could only open a heap after eight
creations in the same frame. The separate `--streaming` trial extends
allocation for small textures for 64 frames after a large load. See
`tools/depth/README.md`. This does not change rendering or the defaults.

Four short AC runs used a copied save, warm cache, the same automated
camera inputs, 60/60 caps, VSync on, DXGI tearing disallowed and recorder
level 2. The reference used the stock GPU plugin and the fork executable
with the transition option off. Both instrumented runs and the clean
streaming run had the transition option on. Scene rendering remained
1120x720 at 2x scale (2240x1440), 2x MSAA and 2560x1440 output.

The earlier 18.031 ms spike was intermittent. Local creation timers in
the control found a 7.299 ms committed 512x512 BC5 allocation in an
8.462 ms texture zone at interval 63, with no free heap space. That
whole interval was 16.149 ms. This identifies a stall mechanism, but
cannot retrospectively attribute the previous spike to it.

Intervals are relative to the first 1599-draw frame. In the profiled
pair the large load at interval 11 restarted the window. Counts below
cover intervals 12–75. Times are aggregate CPU milliseconds.

| Profiled path | Creations | Committed | Creation ms | Texture zone ms | Peak texture zone ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared memory | 58 | 47 | 25.260 | 92.84 | 8.462 |
| Streaming | 63 | 7 | 6.871 | 74.25 | 1.872 |

Workloads varied. In intervals 76–120 the texture total increased from
69.35 to 76.78 ms. The trial reached 16 heaps vs 13 in the control.
Interval 1 of the instrumented trial took 53.506 ms including 46.969 ms
waiting on a fence. This preceded the first additional heap at interval
34. Peak temperatures in the instrumented pair were 74.72 and 73.56 C.

Without the local creation timers, intervals 1–120 after the initial
heavy frame gave the following results. Each row is one run. The two
fork variants share other changes relative to the stock plugin.

| Path | Initial ms | Swaps/s | p95 ms | >25 ms | Texture peak 10–120 ms | Peak C | Peak W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock plugin | 113.905 | 56.23 | 25.854 | 8 | 6.925 | 72.56 | 104.57 |
| Prior combined run with shorter wait | 63.295 | 59.47 | 17.260 | 1 | 18.031 | 72.09 | 105.97 |
| Streaming with shorter wait | 50.911 | 58.91 | 19.159 | 1 | 4.600 | 74.50 | 113.81 |

The clean streaming run had a 25.882 ms interval including 19.849 ms
of fence wait. The last 67 intervals averaged 60.00 guest swaps/s
over about 1.12 seconds. Neither an overall pacing gain over the prior
trial nor lower heat was demonstrated. Display timing remains unmeasured.

Two 2560x1440 captures per run followed the timing dump. In the first
stock and instrumented streaming captures with matching framing, mean
absolute RGB difference on an 8-pixel grid was 1.62/255 over 57,600
points. Two stock frames differed by 4.85/255 as snow and characters
moved. No obvious missing textures or shadows were visible in the
previews. The clean streaming camera ended at a different angle despite
identical inputs. Its image and timing are not a matched comparison.
Interval 2 still had 1847 vs 1925 draws. Exact parity is open.

Release builds succeeded with SDK warnings and 16 targeted tests passed.
All four logs shared two missing update device errors. Keep the trial
opt-in pending longer tests, cache pressure and reproducible camera
alignment. The installed game was untouched. Test files were restored.

## Frame-start fence waits (2026-12-20)

Compared fork `87cb713` with himdo `5162170` and ReXGlue `bc85af4`.
Upstream seeds `gpu_sync_at_frame_start` from `gpu_frame_sync` (on).
D3D12 checks the previous submission at frame start to avoid flicker.
All tests kept this check, VSync, 60/60 caps, tearing disallowed, warm
prewarm cache, 2x scene scale (1120x720 to 2240x1440), 2x MSAA and
2560x1440 output. The fork runs used the streaming trial, shorter guest
wait and copied save with the same camera inputs.

The local probe bracketed each D3D12 command list with GPU timestamps,
read back only completed submissions and aligned the direct queue clock
to QPC. CPU timers covered the event wait. A wait covering multiple
submissions was counted once. Interval 0 had 1599 draws, interval 1
had 1590. The fence in interval 1 retires work from interval 0.

The control had 17.485 ms of frame-start wait. About 17.402 ms
overlapped timestamp spans on the GPU queue. The CPU returned about
0.053 ms after the final GPU timestamp. These spans can include GPU
stalls. They do not measure shader work alone. In particular, the
earlier 46.969 ms observation had no such timestamps and did not recur.

Tried submitting partial lists between draws after 32 new textures
per list, at most three times per frame. This kept the original fence
and excluded active queries, busy scratch buffers and pipeline creation.
The profiled trial used seven lists instead of four. Its 34.222 ms
wait overlapped 32.701 ms of queue spans with a 0.055 ms return lag.
The next three waits were 35.814, 38.913 and 33.965 ms. Nearby GPU
clock samples included 390 MHz in this run and 420 MHz in the earlier
46.969 ms run. Sampling was too coarse to assign a clock to a specific
frame or establish causality. No driver or power settings were changed.

CPU times in milliseconds per swap interval, one run per row. The
first two rows are earlier reference captures. The stock plugin used
the fork host with its shorter transition wait disabled. Rates cover
intervals 1–120 and exclude the heavy initial frame.

| Path | Interval 0 | Interval 1 | Fence in 1 | Sum 0–1 | Swaps/s | >25 ms | Peak C | Peak W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock plugin | 113.905 | 25.854 | 17.215 | 139.759 | 56.23 | 8 | 72.56 | 104.57 |
| Streaming | 50.911 | 25.882 | 19.849 | 76.793 | 58.91 | 1 | 74.50 | 113.81 |
| Streaming with timestamps | 57.948 | 23.629 | 17.486 | 81.577 | 58.66 | 2 | 71.59 | 111.02 |
| Early submission with timestamps | 53.961 | 41.076 | 34.223 | 95.037 | 56.92 | 4 | 74.59 | 113.50 |
| Early submission without timestamps | 57.884 | 37.762 | 30.465 | 95.646 | 57.99 | 3 | 73.91 | 113.55 |

The final run polled GPU telemetry more frequently after Start.
Different clocks, initial temperatures and camera poses limit comparison.
Neither trial improved the combined transition time. Rejected the
change and restored the SDK, plugin, host and test configuration.
The 16 existing targeted tests passed after rollback. Previews showed
no obvious missing textures, but the views differed. No quest, display
tearing, sustained FPS or full visual validation. Keep frame sync on.

## GPU clocks and presentation across the first scene (2026-12-20)

Compared fork `28a9197` with himdo `5162170` and ReXGlue `bc85af4`.
Upstream already provides guest frame recording, frame-start GPU sync
and a host VSync gate. Local diagnostic builds added D3D12 timestamps
at list boundaries and before copies. Direct queue clock calibration
aligned them with CPU performance counter samples around clock queries
and after DXGI Present calls. No power policy or rendering change shipped.

Three short AC runs used the fork executable with a copied save, identical
camera commands, 60/60 caps, VSync and frame sync on, DXGI tearing
disallowed, prewarm enabled and recorder level 2. The reference used
the upstream GPU path with the shorter transition wait off. Both fork
runs used streaming and the shorter wait. The scene remained 1120x720
at 2x scale (2240x1440), 2x MSAA, 2560x1440 output.

Time zero is the first GPU list of the 1599-draw frame. The first two
clock columns use NVML. The cutoff is the first sample outside the last
390–420 MHz band before the scene. The fence is in the following guest
interval. Rates and p95 cover guest intervals 1–120, excluding interval 0.

| Run | Low band ended (s) | MHz at start | Interval 0 ms | Fence ms | Swaps/s | p95 ms | >25 ms | Peak C | Peak W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Upstream GPU path | -1.138 | 675 | 87.066 | 18.595 | 55.07 | 32.381 | 10 | 73.97 | 111.72 |
| Fork, extra NVAPI polling | -1.664 | 780 | 53.853 | 16.910 | 57.76 | 17.373 | 2 | 72.25 | 109.46 |
| Fork, NVML only | -2.952 | 720 | 50.042 | 17.475 | 59.99 | 17.209 | 0 | 73.66 | 111.04 |

The low band preceded scene rendering in all three traces. NVML samples
were about 4.5–5.5 ms apart, but reported clocks often changed only
every 250 ms. The second run also read the current graphics clock via
[NVIDIA NVAPI](https://github.com/NVIDIA/nvapi/blob/main/nvapi.h).
Its last low band ended 1.867 s before the scene. NVAPI reported a rise
from 780 to 945 MHz at +137 ms and to 1515 MHz at +352 ms. These are
observation times. A clock ramp may still affect the first frames.
The 46.969 ms fence did not recur, so its cause remains unconfirmed.

In the last run, GPU list durations summed to 24.15, 12.79, 14.49 and
15.50 ms in frames 0–3. The longest region in frame 0 spanned 11.086 ms
in list 3 between copy markers (11.856 ms in the reference). Markers
include intervening draws and stalls. This is not a copy-only cost.

The dual-poll run had two later spikes of 66.592 and 43.422 ms.
Texture preparation took 58.269 and 34.621 ms. Sensor calls overlapped
those gaps for much of their duration and took 56.5 and 37.8 ms, with
graphics readings above 1600 MHz nearby. No sample resolved the clock
inside the blocked calls. The longest poll took 2.92 ms in the repeat
without NVAPI. Shared driver contention or probe overhead is possible.
Do not infer that polling alone caused the spikes from a single pair.

In the first two seconds from the first GPU list, all three runs had
113 successful DXGI statistics samples, with tearing disallowed. Using
the change in LastPresentCount over the elapsed CPU time between first
and last samples gave 56.46, 56.59 and 56.90 host presents/s. Maximum
gaps between the samples were 33.72, 31.25 and 32.76 ms. The last run
logged 35 and 36 suppressed presents in two VSync gate reports. Host
presents can repeat guest content. The windows differ, and these counts
cannot certify physical scanout or absence of tearing. Check host pacing
before attributing uneven output to low clocks.

Builds succeeded with SDK warnings. Previews had different camera poses
and no obvious missing textures. All three logs contained the same two
missing update device errors. SDK sources, the test runtime, plugin,
host and settings were restored. The installed game was untouched.

## 60/60 presentation and repeated images (2026-12-20)

Compared himdo 5162170, SDK bc85af4, with fork 284f1ff plus the optional
pacing patches. The original SDK already has guest pacing, a VSync gate
and a host cap. To isolate presentation, the control used the original
presenter and limiter with the same fork host, shortened transition wait,
streaming plugin changes and warm cache. All runs used AC power, D3D12,
60/60, VSync on, tearing disallowed and the same graphics settings.
The existing 1120x720 scene at 2x scale gives 2240x1440 internally,
with 2x MSAA and 2560x1440 output.

Local probes tagged each guest publication, read its ID from the acquired
mailbox slot and logged gate decisions, Present results and DXGI counters.
Frame 0 was the first 1599-draw frame after loading. The same scripted
stick sweep was used for each run. Count successful calls by gate entry
time from publication 20 up to but excluding 121 (about 1.68 seconds).
Intervals below use the timestamps after Present returned.

| Pacing | Guest/s | Present/s | Unique IDs / 101 | Repeats | p95 / max ms | Gaps >25 ms | Peak °C / W |
|---|---:|---:|---:|---:|---:|---:|---:|
| Upstream | 60.01 | 55.26 | 84 | 9 | 27.27 / 31.71 | 17 | 70.44 / 113.00 |
| Option off | 60.02 | 55.86 | 76 | 18 | 27.06 / 33.56 | 16 | 73.78 / 117.32 |
| Option on | 60.01 | 60.01 | 101 | 0 | 17.17 / 17.88 | 0 | 71.62 / 122.16 |

In the upstream window, 11 missed IDs were rejected twice by the host
limiter, four by both gates and two were never acquired. Repaints could
consume slots before fresh images arrived. The new option wakes a pending
UI paint, favors a changed submission and bounds time credit at 60 Hz.
The VSync gate remains in place. The first wake trial alone exceeded the
guest target. The SDK resets the software schedule on vblank pacing.
While Windows reported a 165 Hz mode, the automatic limiter also saw
estimated rates of 58.86 to 62.99 Hz that passed its exact-match test.
The new check rejects these matches on incompatible higher refresh modes.
The trials do not isolate the effect of this check from run variation.

The transition is still uneven. In intervals 1 through 120, the enabled
probe had five guest intervals above 25 ms versus one with the option off.
The release pair built with --host-pacing --streaming, without probes,
ran at 59.99 guest FPS over intervals 20 through 120 (17.93 ms maximum).
It averaged 57.49 over intervals 1 through 120. Frames 0 and 1 took
64.46 and 53.22 ms, including 46.06 ms waiting for a fence in frame 1.
Peak readings were 71.34 °C and 109.18 W. Test cutoff was 75 °C. Starting
temperatures differed. No thermal improvement or sustained rate is claimed.

Release builds passed with warnings, as did launcher configuration tests
and 17 focused Python tests including compiled limiter checks. Both DLLs
contained the option key. The game console confirmed the enabled setting.
Preview images showed no obvious missing geometry or textures. Poses
differed. Scanout, tearing, image parity, long sessions, game logic and
other displays remain unverified. Keep the option disabled by default.
SDK and isolated test files were restored. No installed files changed.

## Texture uploads during the first scene (2026-12-20)

Compared himdo 5162170 (SDK bc85af4) with fork 87c6449. The original
D3D12 backend already submits at primary buffer boundaries and waits
for the previous guest submission at frame start. Kept the wait.
The earlier experiment that split repeatedly after texture creation
remains rejected. This trial permits **one** extra submission per frame
after a copy request, 32 new textures, 8.334 ms of recording and a
completed prior guest submission. See tools/depth/README.md for guards.

Local probes used GPU timestamps at list boundaries, copies and every
96 draws, calibrated to QPC. Results were read after fence completion.
In the fork control the 46.66 ms wait overlapped 45.11 ms of GPU list
spans. The CPU returned 0.10 ms after the final timestamp. The third
list took 33.19 ms to record and 32.63 ms on the queue. The gap between
GPU timestamps ending list two and starting list three was 27.79 ms.
Other work may occupy this gap. It does not prove the GPU was idle.

The instrumented prototype split the 457 draws of list three into
74 and 383. The corresponding gap fell to 5.47 ms and the first part
ran for 18.07 ms while the CPU prepared more commands. The last list
also ran faster (12.48 to 4.52 ms). Clock variation can affect these
times. The release build exposes the option only on compatible plugins,
defaults it off and requires frame sync.

Short AC runs with the same copied save, warm cache, scripted camera
turn, frame recorder level 2, 60/60 caps, VSync on and swap-chain
tearing disallowed. Scene 1120x720 at 2x gives 2240x1440 internally,
2x MSAA, 2560x1440 output. The upstream GPU control used the same fork
executable with shorter guest waits disabled and stock presentation.
Fork runs used streaming, shorter waits and fresh-frame pacing.
Frame 0 had 1599 draws and frame 1 had 1590. Frame 2 had 1925 in
the upstream run versus 1847 on the fork. Fence time is inside frame 1.
Rates and counts cover guest intervals 1–120. Times in ms.

| Path | Frame 0 | Fence | Sum 0–5 | Swaps/s | >25 ms | Peak °C / W |
|---|---:|---:|---:|---:|---:|---:|
| Upstream GPU, probes | 112.94 | 17.56 | 268.27 | 56.26 | 8 | 72.16 / 123.31 |
| Fork, probes | 58.67 | 46.65 | 254.80 | 56.78 | 4 | 71.69 / 116.30 |
| Prototype, probes | 60.91 | 17.70 | 155.03 | 59.25 | 1 | 72.59 / 110.13 |
| Release on | 60.95 | 32.10 | 193.25 | 58.67 | 3 | 73.56 / 111.92 |
| Release off | 58.73 | 44.86 | 202.22 | 58.24 | 2 | 73.31 / 113.08 |

The last two rows use identical binaries without GPU probes. The console
confirmed the switch both ways. With overlap, the first two intervals
fell from 110.95 to 100.44 ms but the first four rose from 169.15 to
171.88 ms. Interval 3 grew from 16.95 to 32.88 ms. The six-interval
saving was 8.97 ms and the first 121 intervals saved 12.58 ms in this
pair. The camera window (intervals 20–120) averaged 59.99 on versus
60.00 off. One pair cannot establish a consistent reduction in hitches
or heat. The test cutoff was 75 °C. Leave the option off by default.

Builds passed with warnings. Launcher configuration tests and 18 focused
tests passed, including the split guards and restoration of SDK files.
Screenshots showed no obvious missing geometry or textures. Camera poses
varied. Scanout, tearing, image parity, long sessions, game logic and
other hardware remain unverified. Only the isolated copy was run.

## Direct scaled depth loads (2026-12-20)

Compared himdo 5162170 with fork 7fdfaa0. Both pin ReXGlue bc85af4.
In the previous release test, 22.53 ms of the 32.88 ms fourth interval
were fence waits. The guest command thread waits for the preceding frame.
GPU traces showed multiple costly passes. There was no single 32 ms copy.

The existing 2x route resolves to scaled guest memory, untile-loads
depth into a scratch buffer and copies that into a sampling texture.
In the first six gameplay frames the trace recorded 21 resolves and
17 scaled texture reloads per frame. Three were single-level tiled
float depth loads, two at 1024x1024 and one at 1120x720 before scaling.
The new opt-in shader writes these loads directly to R32_FLOAT, saving
three buffer-to-texture copies (46,456,832 bytes per frame). It leaves
the resolve, guest memory, sample selection and half-pixel fix in place.

A local dual-path validation copied the direct and original outputs
from the same input into separate readback ranges. Compared after fence
completion, all 34,334,720 32-bit elements matched across nine captures.
Seven contained nonzero data. Tested 1024x1024, 1120x720 and an empty
1280x720 input at 2x. No validation readback is in the release build.

In a separate GPU timestamp run, alternate frames of the same plugin
used the SDK loader or new shader on UAV-capable textures. During the
camera window (guest intervals 20–120), median time for the three loads
was 0.452 ms (50 SDK samples) and 0.251 ms (51 direct samples). The p95
was 0.456 and 0.264 ms. Median summed command-list spans were 7.59 and
7.62 ms. The local saving did not establish a whole-frame speedup.

Short AC tests used a copied save, warm cache, the same camera inputs,
recorder level 2, both caps at 60, GPU frame sync and VSync on, tearing
disallowed. Existing 1120x720 at 2x gives 2240x1440 internal, 2x MSAA,
2560x1440 output. Both release runs used identical binaries with upload
overlap and fresh-frame pacing enabled. The older upstream GPU control
had probes, different presentation and 1925 draws in interval 2 instead
of 1847. Use the release pair for comparison. Count all 121 guest
intervals starting with the 1599-draw frame, including the first hitch.

| Path | Fence in 2nd (ms) | 4th (ms) | First six (ms) | Total (ms) | >25 ms | >33.33 ms | Peak °C / W |
|---|---:|---:|---:|---:|---:|---:|---:|
| Prior upstream GPU control | 17.56 | 34.61 | 268.27 | 2245.99 | 9 | 5 | 72.16 / 123.31 |
| Direct depth off | 31.01 | 38.73 | 209.12 | 2125.46 | 4 | 4 | 73.84 / 110.83 |
| Direct depth on | 31.10 | 17.20 | 185.95 | 2132.73 | 5 | 3 | 73.53 / 110.24 |

The fourth frame's fence fell from 26.41 to 5.18 ms in this pair.
The second frame's wait remained around 31 ms. The first frame still
took 61.01 ms, including 33.49 ms preparing textures on the CPU.
In the enabled run, intervals 8 and 9 took 29.69 and 33.20 ms including
23.33 and 19.91 ms idle waiting for guest work. The camera window
averaged 60.02 guest swaps/s off and 60.00 on. The 75 °C cutoff was
not reached. One pair with variable clocks cannot attribute the fourth
frame change or the idle gaps to the shader. No overall hitch, scanout
or heat reduction established. Leave this option off by default.

Release and launcher builds passed with warnings. Launcher configuration
tests and 20 targeted tests passed, including FXC, overlay restoration
and address comparisons against the pinned SDK. Both game logs showed
the same two missing update-device errors. No obvious missing textures
in the previews. Other hardware, full scene parity, game logic and
sustained physical display timing remain untested. The installed game
was unchanged.
