# D3D12 scaled depth clear trial

This opt-in experiment targets the Windows source build with ReXGlue
`bc85af4`. Keep the stock game installation and SDK pin unchanged.
Do not mix this DLL with packaged 1.6.1 or a different runtime revision.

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
