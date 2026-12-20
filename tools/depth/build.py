"""Opt-in D3D12 experiments for the pinned ReXGlue SDK on Windows."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACING_SOURCES = {
    Path("src/graphics/frame_limiter.cpp"):
        "9c590d91491618135052b51bdda532cdebaab8117d4999859cbb5653bc42756b",
    Path("src/ui/presenter.cpp"):
        "fb40e3766ee3e4122165efb50b473a913f4a1c7220abc749f3e685d62de99fa1",
    Path("src/ui/d3d12/d3d12_presenter.cpp"):
        "0c268616ff5df49a81d8264ffea49c06ff49beea5af06908997828dd4b426694",
    Path("include/rex/ui/d3d12/d3d12_presenter.h"):
        "adc7cc3255bdfef0b07adbb1d6d329deb4a189ed83b58da80eff2519c0fef85a",
}
SOURCE = Path("src/graphics/d3d12/render_target_cache.cpp")
SOURCE_SHA256 = "de711a2f3bb8f766e2d1fdf5c98abd7db0f7139a3aaffbdf532ad828656cb63c"
TEXTURE_SOURCES = {
    Path("src/graphics/d3d12/texture_cache.cpp"):
        "53fad8b50e1f66e201aaa07d37f7ab0b94ec14d05ef64839b4274dff0cb48737",
    Path("include/rex/graphics/d3d12/texture_cache.h"):
        "91953de6a70d33b01ea24d509cf6223cede0dd48af38a09876d249d4ff456440",
}
UPLOAD_SOURCES = {
    Path("include/rex/graphics/d3d12/command_processor.h"):
        "341f9c339907d5143a579142576ff101aacf7e35b2036960b6fffd1478af88c8",
    Path("src/graphics/d3d12/command_processor.cpp"):
        "e1d21637f8438e977346f5701c6facd4416576d24fcad05e40b482e9ca19fec0",
}
MEMORY_SOURCES = {
    Path("src/graphics/d3d12/shared_memory.cpp"):
        "59cdbfc8bf161788fc1fa6217a2a9e39648090a90db3c7e915f7b65fd4f281c6",
    Path("include/rex/graphics/d3d12/shared_memory.h"):
        "9a99d939c8b5f29c362c483d2c379ff80a4dd4ce1b9f46545f56807d1c70be44",
}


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


def checked_source(path: Path, expected: str) -> bytes:
    original = path.read_bytes()
    if hashlib.sha256(original.replace(b"\r\n", b"\n")).hexdigest() != expected:
        raise ValueError(f"Expected unmodified {path.name} from SDK bc85af4")
    return original


@contextmanager
def temporary_source(path: Path, original: bytes, candidate: bytes):
    # git apply may honor a global core.autocrlf even outside a checkout.
    candidate = candidate.replace(b"\r\n", b"\n")
    if b"\r\n" in original:
        candidate = candidate.replace(b"\n", b"\r\n")
    if path.read_bytes() != original:
        raise RuntimeError("SDK source changed before build. Preserved concurrent edit.")
    try:
        path.write_bytes(candidate)
        yield
    finally:
        if path.read_bytes() == candidate:
            path.write_bytes(original)
        else:
            raise RuntimeError("SDK source changed during the build. Preserved concurrent edit.")


@contextmanager
def overlay(sdk: Path, texture_heaps: bool = False, shared_memory: bool = False,
            streaming: bool = False, direct_depth: bool = False):
    if direct_depth and not streaming:
        raise ValueError("Use --direct-depth with --streaming")
    shared_memory = shared_memory or streaming
    with ExitStack() as edits:
        if texture_heaps or shared_memory:
            sources = dict(TEXTURE_SOURCES)
            patches = ["texture-heaps.patch"]
            if shared_memory:
                sources.update(MEMORY_SOURCES)
                patches.append("shared-memory.patch")
            if streaming:
                sources.update(UPLOAD_SOURCES)
                patches.extend(["streaming.patch", "upload-overlap.patch"])
                if direct_depth:
                    patches.append("direct-depth.patch")
            edits.enter_context(patched_sources(sdk, sources, patches))
        original = checked_source(sdk / SOURCE, SOURCE_SHA256)
        candidate = specialize(original.decode().replace("\r\n", "\n")).encode()
        edits.enter_context(temporary_source(sdk / SOURCE, original, candidate))
        yield


@contextmanager
def patched_sources(sdk: Path, sources, patches):
    # Patch disposable LF copies. Never run git apply on a user's checkout.
    with ExitStack() as edits, tempfile.TemporaryDirectory() as tmp:
        originals = {}
        for name, digest in sources.items():
            originals[name] = checked_source(sdk / name, digest)
            copy = Path(tmp) / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(originals[name].replace(b"\r\n", b"\n"))
        for patch_name in patches:
            patch = Path(__file__).with_name(patch_name).read_bytes()
            subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--no-index", "-"],
                           cwd=tmp, input=patch.replace(b"\r\n", b"\n"), check=True)
        if "direct-depth.patch" in patches:
            shader = Path(__file__).with_name("depth_uav.hlsl")
            output = Path(tmp) / "depth_uav.h"
            subprocess.run(["fxc", "/nologo", "/T", "cs_5_1", "/E", "main", "/O3",
                            "/Vn", "depth_uav", "/Fh", str(output), str(shader)], check=True)
            source = Path(tmp) / "src/graphics/d3d12/texture_cache.cpp"
            marker = b'#include "depth_uav.h"'
            data = source.read_bytes()
            if data.count(marker) != 1:
                raise ValueError("Expected one depth shader include")
            source.write_bytes(data.replace(marker, output.read_bytes()))
        for name, original in originals.items():
            candidate = (Path(tmp) / name).read_bytes()
            edits.enter_context(temporary_source(sdk / name, original, candidate))
        yield


def pacing_overlay(sdk: Path):
    return patched_sources(sdk, PACING_SOURCES, ["fresh-frames.patch", "refresh-mode.patch"])


def build(root: Path, texture_heaps: bool = False, shared_memory: bool = False,
          streaming: bool = False, host_pacing: bool = False, direct_depth: bool = False) -> Path:
    """Use a configured release build. Restore the stock SDK after copying the DLL."""
    sdk = root / "thirdparty/rexglue-sdk"
    tree = root / "out/build/runtime-sdk"
    if not (tree / "CMakeCache.txt").is_file():
        raise FileNotFoundError("Run build.cmd -release fable_2 first")
    variant = "depth-textures" if texture_heaps else "depth"
    if shared_memory:
        variant = "depth-textures-memory"
    if streaming:
        variant = "depth-streaming"
    targets = ["rexgpu-xenos"]
    if host_pacing:
        if texture_heaps or shared_memory:
            raise ValueError("Use --host-pacing alone or with --streaming")
        variant = "host-pacing-streaming" if streaming else "host-pacing"
        targets.append("rexruntime.dll")
    if direct_depth:
        if not streaming:
            raise ValueError("Use --direct-depth with --streaming")
        variant += "-direct-depth"
    target = root / "out" / variant / "rexgpu-xenos.dll"
    target.parent.mkdir(parents=True, exist_ok=True)
    command = ["cmake", "--build", str(tree), "--target", *targets, "--config", "Release"]
    compiled = False
    try:
        with ExitStack() as edits:
            if host_pacing:
                edits.enter_context(pacing_overlay(sdk))
            if not host_pacing or streaming:
                edits.enter_context(overlay(sdk, texture_heaps, shared_memory, streaming, direct_depth))
            compiled = True
            subprocess.run(command, cwd=root, check=True)
            for name in targets:
                dll = Path(name).with_suffix(".dll")
                shutil.copy2(sdk / "out/win-amd64" / dll, target.parent / dll)
    finally:
        if compiled:
            subprocess.run(command, cwd=root, check=True)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texture-heaps", action="store_true",
                        help="Also test bounded D3D12 heaps for small texture bursts")
    parser.add_argument("--shared-memory", action="store_true",
                        help="Include texture heaps and batch sparse D3D12 memory allocations")
    parser.add_argument("--streaming", action="store_true",
                        help="Include shared memory and extend small texture allocation after bursts")
    parser.add_argument("--host-pacing", action="store_true",
                        help="Build the runtime and GPU plugin with optional D3D12 60/60 pacing")
    parser.add_argument("--direct-depth", action="store_true",
                        help="Add optional direct 2x depth loads to --streaming (requires FXC)")
    args = parser.parse_args()
    print(build(ROOT, args.texture_heaps, args.shared_memory, args.streaming, args.host_pacing,
                args.direct_depth))
