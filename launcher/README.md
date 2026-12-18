# Fable 2 Launcher

A .NET 8 Avalonia settings launcher for **both** platforms: the Windows
launcher and the Linux port were combined into this one UI. It reads and
writes the same files as the game (`fable2_config.toml`, `fable_2.toml`),
extracts game discs, manages language packs, checks for updates and starts
the game.

## Frame pacing

In **Effective quality → Frame pacing**, choose **60 FPS** and select
**Save settings** or **Play**. Both the guest and host limits are set
to 60 and VSync is enabled. **55 FPS** is an optional lower cap. These
buttons preserve the existing output resolution, render scale, filtering
and anti-aliasing. A cap cannot guarantee frame rate or temperature.

On Windows D3D12 the buttons also enable **Prevent screen tearing**.
This sets `d3d12_allow_variable_refresh_rate_and_tearing = false` and
disables swap-chain VRR. To keep VRR, uncheck that box before saving.
Vulkan leaves the D3D12 preference alone. Restart the game after changes.
The displayed scene size estimates the widescreen main pass at the chosen
scale. Other passes and the display can have different dimensions.

## Reducing first-use pauses on D3D12

On Windows, **Preload D3D12 render targets** appears when the selected
D3D12 plugin contains the SDK's `rt_pipeline_prewarm` setting. It is
opt-in and independent of the FPS presets. Save the setting, play through
the scene once and restart. The SDK records target and pipeline descriptors
in its local shader cache. Later launches can create those resources at
startup. This can increase launch time and VRAM use. Disable the option
and restart to return to on-demand creation. Vulkan saves preserve it.
Texture uploads and other loading stalls can still occur.

## Build

| Command | What |
| --- | --- |
| `build.cmd launcher` | Windows: self-contained `Fable2Launcher.exe` in `out\tests\launcher-build` |
| `build.cmd launcher-dev` | Windows: framework-dependent build (needs the .NET 8 runtime) |
| `./build.sh launcher` | Linux: self-contained `Fable2Launcher` in `out/tests/launcher-build` |
| `./build.sh launcher-dev` | Linux: framework-dependent build |

Both publish into the same output folder and produce a double-clickable
executable. Move it next to the game build (`fable_2.exe` / `fable_2`) and it
manages that folder: like before, the game location defaults to the
executable's own directory.

The project cross-builds: `net8.0-windows10.0.19041.0` with
`EnableWindowsTargeting`, so the Linux build compiles the same sources.
`ConnectedGamepads` uses `Windows.Gaming.Input` only under `WINDOWS_GAMING`
(a win-* RID, or a build on Windows), which keeps the Linux build free of the
WinRT runtime.

## Layout

- `Program.cs`, `App.axaml(.cs)`, `MainWindow.axaml(.cs)`, `MsgBox.cs` — the
  Avalonia UI. `MsgBox` replaces WPF's `MessageBox.Show`.
- `PrepareStep.cs` — the one argument that skips the UI: RecompLauncher runs
  `Fable2Launcher.exe --prepare --game=<copy> --out=<folder>` as a windowless
  setup step, and `Program.Main` runs that and exits before Avalonia starts
  (`recomplauncher.json`, issue #244). It copies the game's files out of the
  player's disc image with `DiscExtraction`, the same code the **Extract from
  ISO** button uses.

  To try it and still get the window, add `--then-launch`:

  ```
  out\tests\launcher-build\Fable2Launcher.exe --prepare --game "<your copy>" --out "<folder>" --then-launch
  ```

  The step prints its progress to the console and then opens the launcher, so
  both the step and the folder it prepared can be looked at. RecompLauncher
  never sends that argument, so its runs stay windowless.
- The platform-neutral logic (config files, release upgrade, update checker,
  disc extraction, game compatibility, launch plan, localization) lives in
  this same directory and is consumed directly by
  `tests/Fable2.Launcher.ConfigTests` — keep it free of Avalonia and WPF
  references.
- `Texts/Localization.cs` reads `locales.txt` (copied next to the exe);
  every launcher string is a `Launcher_*` key there.
- `assets` and the app icon live in the repo root (`../../assets`).

## History

The Windows UI was WPF until the Linux port proved the Avalonia shell; the
two were combined into this single project (see
`docs/feature/linux-launcher/`). The WPF `MainWindow.xaml`/`App.xaml` are
gone; the Avalonia `MainWindow.axaml` keeps the same control names and
handler names, and its theme keeps the WPF palette and the dropdown contrast
styles the tests assert.
