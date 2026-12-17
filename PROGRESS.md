# Checkout verification

On 2026-12-17, all 23 recursive submodules matched the revisions pinned by
upstream commit `5162170370008b38fc88c6dd71af532548e1476e`. Git reported a clean
working tree after verification.

On Windows, Git initially failed to write two Vulkan Loader test fixtures
because their paths were too long. Enabling `core.longpaths` locally in that
submodule and restoring the two missing files from the index resolved the error.

Build and runtime checks are pending.
