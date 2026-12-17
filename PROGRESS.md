# Checkout verification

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
Game startup, saves and performance remain untested.

At upstream 5162170 with Python 3.12.16 and tests/requirements.txt, pytest
reported 748 passed, 3 skipped and 15 expected failures. Version constants
and manifest names passed validation. Set PYTHONUTF8=1 for the manifest
check on Windows when Git returns a UTF-8 path containing Cyrillic.

Native build and native tests remain pending. CMake, Ninja, LLVM 22+,
Visual Studio Build Tools and Windows SDK were not detected in the usual
locations or on PATH. The launcher tests require the .NET 8 SDK.
