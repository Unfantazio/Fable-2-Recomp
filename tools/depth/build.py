"""Opt-in D3D12 depth experiment for the pinned ReXGlue SDK on Windows."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path("src/graphics/d3d12/render_target_cache.cpp")
SOURCE_SHA256 = "de711a2f3bb8f766e2d1fdf5c98abd7db0f7139a3aaffbdf532ad828656cb63c"


def specialize(source: str) -> str:
    gate = ("GetPath() != Path::kHostRenderTargets || IsDrawResolutionScaled() ||\n"
            "      !REXCVAR_GET(edram_forward_4x_clears)")
    clear = "  // Clear them.\n  for (uint32_t i = 0; i < target_count; ++i) {"
    if source.count(gate) != 1 or source.count(clear) != 1:
        raise ValueError("Unexpected SDK clear path")
    # Keep the existing shader, sample mask, depth, stencil and owner checks.
    guard = """  if (IsDrawResolutionScaled()) {
    // Only the 2x widescreen path has been profiled. A uniform zero is exact
    // in both guest and host depth formats. Clear depth and stencil together.
    if (draw_resolution_scale_x() != 2 || draw_resolution_scale_y() != 2 ||
        !writes_depth || writes_color || normalized_color_mask || target_count != 1 ||
        !targets[0].key.is_depth || targets[0].clear_value != 0 || values[0][2] != 0.0f ||
        targets[0].key.base_tiles != regs.Get<reg::RB_DEPTH_INFO>().depth_base) {
      return false;
    }
    // A scaled zero clear may also cover whole tiles with one untouched
    // column at the end of each row. Let the ownership code preserve that
    // column using the clear rectangle as its transfer cutout.
    const uint32_t tile_width = xenos::kEdramTileWidthSamples / 2;
    const uint32_t tile_height = xenos::kEdramTileHeightSamples / 2;
    const uint32_t pitch = view_pitch_tiles * tile_width;
    const uint32_t width = uint32_t(rect[2]);
    const bool full = width == pitch && width == rb_surface_info.surface_pitch;
    const bool padded = width + tile_width == pitch &&
                        targets[0].key.msaa_samples == xenos::MsaaSamples::k1X &&
                        targets[0].key.GetDepthFormat() == xenos::DepthRenderTargetFormat::kD24FS8;
    if (rect[0] || rect[1] || uint32_t(rect[3]) % tile_height || (!full && !padded)) {
      return false;
    }
    for (uint32_t i = 0; i < 4; ++i) {
      if (edges[i] != float(rect[i])) {
        return false;
      }
    }
    for (uint32_t i = 0; i < 3; ++i) {
      const uint32_t j = (i + 1) % 3;
      if (values[i][0] == values[j][0] && values[i][1] == values[j][1]) {
        return false;
      }
    }
  }

"""
    return source.replace(gate, gate.replace(" IsDrawResolutionScaled() ||", "")).replace(
        clear, guard + clear)


@contextmanager
def overlay(sdk: Path):
    path = sdk / SOURCE
    original = path.read_bytes()
    normalized = original.replace(b"\r\n", b"\n")
    if hashlib.sha256(normalized).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the unmodified D3D12 cache from SDK bc85af4")
    candidate = specialize(normalized.decode()).encode()
    if b"\r\n" in original:
        candidate = candidate.replace(b"\n", b"\r\n")
    try:
        path.write_bytes(candidate)
        yield
    finally:
        if path.read_bytes() == candidate:
            path.write_bytes(original)
        else:
            raise RuntimeError("SDK source changed during the build. Preserved concurrent edit.")


def build(root: Path) -> Path:
    """Use a configured release build. Restore the stock SDK after copying the DLL."""
    sdk = root / "thirdparty/rexglue-sdk"
    tree = root / "out/build/runtime-sdk"
    if not (tree / "CMakeCache.txt").is_file():
        raise FileNotFoundError("Run build.cmd -release fable_2 first")
    target = root / "out/depth/rexgpu-xenos.dll"
    target.parent.mkdir(parents=True, exist_ok=True)
    command = ["cmake", "--build", str(tree), "--target", "rexgpu-xenos", "--config", "Release"]
    compiled = False
    try:
        with overlay(sdk):
            compiled = True
            subprocess.run(command, cwd=root, check=True)
            shutil.copy2(sdk / "out/win-amd64/rexgpu-xenos.dll", target)
    finally:
        if compiled:
            subprocess.run(command, cwd=root, check=True)
    return target


if __name__ == "__main__":
    print(build(ROOT))
