"""Check the opt-in depth build without touching the live SDK or game."""
from pathlib import Path
import runpy
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
tool = runpy.run_path(str(ROOT / "tools/depth/build.py"))
SOURCE = tool["SOURCE"]


@pytest.fixture
def cache(tmp_path):
    source = ROOT / "thirdparty/rexglue-sdk" / SOURCE
    if not source.is_file():
        pytest.skip("SDK submodule unavailable")
    path = tmp_path / "thirdparty/rexglue-sdk" / SOURCE
    path.parent.mkdir(parents=True)
    path.write_bytes(source.read_text(encoding="utf-8").replace("\n", "\r\n").encode())
    return path


@pytest.mark.parametrize("fail", [False, True])
def test_isolated_build_restores_stock_even_on_error(tmp_path, cache, monkeypatch, fail):
    original = cache.read_bytes()
    tree = tmp_path / "out/build/runtime-sdk"
    tree.mkdir(parents=True)
    (tree / "CMakeCache.txt").touch()
    dll = tmp_path / "thirdparty/rexglue-sdk/out/win-amd64/rexgpu-xenos.dll"
    dll.parent.mkdir(parents=True)
    builds = []

    def compile_target(command, *, cwd, check):
        assert check and cwd == tmp_path and "rexgpu-xenos" in command
        data = cache.read_bytes()
        builds.append(data)
        if fail and len(builds) == 1:
            raise subprocess.CalledProcessError(1, command)
        dll.write_bytes(data)

    monkeypatch.setattr(subprocess, "run", compile_target)
    if fail:
        with pytest.raises(subprocess.CalledProcessError):
            tool["build"](tmp_path)
        assert not (tmp_path / "out/depth/rexgpu-xenos.dll").exists()
    else:
        output = tool["build"](tmp_path)
        assert output.read_bytes() == builds[0]
    assert len(builds) == 2 and builds[0] != original
    assert builds[1] == original == cache.read_bytes() == dll.read_bytes()


def test_modified_sdk_is_untouched(tmp_path):
    path = tmp_path / SOURCE
    path.parent.mkdir(parents=True)
    path.write_bytes(b"local changes")
    with pytest.raises(ValueError):
        with tool["overlay"](tmp_path):
            pytest.fail("modified source accepted")
    assert path.read_bytes() == b"local changes"


def test_concurrent_edit_is_preserved(tmp_path, cache):
    with pytest.raises(RuntimeError, match="concurrent edit"):
        with tool["overlay"](tmp_path / "thirdparty/rexglue-sdk"):
            cache.write_bytes(b"work in progress")
    assert cache.read_bytes() == b"work in progress"


@pytest.fixture
def texture_sources(tmp_path, cache):
    sdk = tmp_path / "thirdparty/rexglue-sdk"
    for name in (*tool["TEXTURE_SOURCES"], *tool["MEMORY_SOURCES"], *tool["UPLOAD_SOURCES"]):
        target = sdk / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (ROOT / "thirdparty/rexglue-sdk" / name).read_text(encoding="utf-8")
        target.write_bytes(data.replace("\n", "\r\n").encode())
    return sdk


def test_texture_overlay_is_opt_in_and_restores_all_files(texture_sources):
    sdk = texture_sources
    names = [SOURCE, *tool["TEXTURE_SOURCES"]]
    original = {name: (sdk / name).read_bytes() for name in names}
    with tool["overlay"](sdk):
        for name in names[1:]:
            assert (sdk / name).read_bytes() == original[name]
    with pytest.raises(RuntimeError, match="build failed"):
        with tool["overlay"](sdk, texture_heaps=True):
            for name in names:
                data = (sdk / name).read_bytes()
                assert data != original[name] and b"\r\r\n" not in data
            assert b"CreatePlacedResource" in (sdk / names[1]).read_bytes()
            raise RuntimeError("build failed")
    for name in names:
        assert (sdk / name).read_bytes() == original[name]


def test_texture_overlay_refuses_local_header_edit(texture_sources):
    sdk = texture_sources
    header = sdk / "include/rex/graphics/d3d12/texture_cache.h"
    header.write_bytes(b"local edit")
    with pytest.raises(ValueError):
        with tool["overlay"](sdk, texture_heaps=True):
            pytest.fail("modified header accepted")
    assert header.read_bytes() == b"local edit"


def test_memory_overlay_isolated_and_reversible(texture_sources):
    sdk = texture_sources
    textures = sdk / "src/graphics/d3d12/texture_cache.cpp"
    memory = sdk / "src/graphics/d3d12/shared_memory.cpp"
    names = [SOURCE, *tool["TEXTURE_SOURCES"], *tool["MEMORY_SOURCES"]]
    original = {name: (sdk / name).read_bytes() for name in names}
    with tool["overlay"](sdk, texture_heaps=True):
        assert b"const bool burst" not in textures.read_bytes()
        for name in tool["MEMORY_SOURCES"]:
            assert (sdk / name).read_bytes() == original[name]
    with tool["overlay"](sdk, shared_memory=True):
        assert b"burst && texture_heap_count_ < kMaxHeaps" in textures.read_bytes()
        assert b"rex::align(size_t(8) << 20" in memory.read_bytes()
        for name in names:
            data = (sdk / name).read_bytes()
            assert data != original[name] and b"\r\r\n" not in data
    for name in names:
        assert (sdk / name).read_bytes() == original[name]

    header = sdk / "include/rex/graphics/d3d12/shared_memory.h"
    header.write_bytes(b"edited")
    with pytest.raises(ValueError):
        with tool["overlay"](sdk, shared_memory=True):
            pytest.fail("modified memory header accepted")
    assert header.read_bytes() == b"edited"
    for name in tool["TEXTURE_SOURCES"]:
        assert (sdk / name).read_bytes() == original[name]


def test_direct_depth_overlay_and_restore(texture_sources):
    sdk = texture_sources
    with pytest.raises(ValueError, match="streaming"), tool["overlay"](sdk, direct_depth=True):
        pytest.fail("accepted missing dependency")
    if not shutil.which("fxc"):
        pytest.skip("Windows SDK FXC unavailable")
    originals = {sdk / n: (sdk / n).read_bytes() for n in tool["TEXTURE_SOURCES"]}
    path = sdk / "src/graphics/d3d12/texture_cache.cpp"
    with tool["overlay"](sdk, streaming=True):
        assert b"d3d12_load_depth_directly" not in path.read_bytes()
    with tool["overlay"](sdk, streaming=True, direct_depth=True):
        source = path.read_text()
        assert "REXCVAR_DEFINE_BOOL(d3d12_load_depth_directly, false," in source
        assert "const BYTE depth_uav[]" in source
        assert '#include "depth_uav.h"' not in source
    assert all(path.read_bytes() == original for path, original in originals.items())


def test_direct_depth_addressing(tmp_path):
    """Compare the HLSL group address to the SDK for all three measured layouts."""
    compiler = shutil.which("clang++") or shutil.which("g++")
    util = ROOT / "thirdparty/rexglue-sdk/src/graphics/pipeline/texture/util.cpp"
    if not compiler or not util.exists():
        pytest.skip("C++ compiler or SDK unavailable")
    shader = (ROOT / "tools/depth/depth_uav.hlsl").read_text()
    body = shader[shader.index("  uint x ="):shader.index("  float4 left =")]
    sdk = util.read_text(encoding="utf-8")
    start = sdk.index("int32_t GetTiledOffset2D(")
    reference = sdk[start:sdk.index("\n}", start) + 2]
    source = """
#include <cassert>
#include <cstdint>
using uint = uint32_t;
namespace xenos { constexpr uint kTextureTileWidthHeight = 32; }
namespace rex { uint align(uint a, uint b) { return (a + b - 1) & ~(b - 1); } }
""" + reference + """
struct Thread { uint x, y; };
uint address_of(Thread id, uint pitch) {
""" + body + """
  return index;
}
void check(uint w, uint h, uint pitch) {
  for (uint y = 0; y < 2 * h; ++y) {
    for (uint x = 0; x < w; x += 4) {
      uint i = address_of({x / 4, y}, pitch);
      uint base = GetTiledOffset2D(x, y / 2, pitch, 2);
      assert(i == base / 4 + y % 2);
      assert(i + 2 < pitch * rex::align(h, 32));
    }
  }
}
int main() {
  check(1024, 1024, 1024);
  check(1120, 720, 1120);
  check(1280, 720, 1280);
  check(36, 35, 64);
}
"""
    exe = tmp_path / "addresses.exe"
    subprocess.run([compiler, "-std=c++17", "-x", "c++", "-", "-o", str(exe)],
                   cwd=tmp_path, input=source, text=True, check=True)
    subprocess.run([exe], cwd=tmp_path, check=True)


def test_upload_overlap_guards(texture_sources, tmp_path):
    """Run the actual draw-boundary decision with controlled clock and fence values."""
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        pytest.skip("C++ compiler unavailable")
    sdk = texture_sources
    files = [sdk / name for name in (*tool["UPLOAD_SOURCES"], *tool["TEXTURE_SOURCES"])]
    originals = [p.read_bytes() for p in files]
    cp = sdk / "src/graphics/d3d12/command_processor.cpp"
    with tool["overlay"](sdk, shared_memory=True):
        assert "d3d12_overlap_texture_uploads" not in cp.read_text()
    with tool["overlay"](sdk, streaming=True):
        source = cp.read_text()
        assert "REXCVAR_DEFINE_BOOL(d3d12_overlap_texture_uploads, false," in source
        begin = source.index("  if (upload_overlap_available_ &&")
        block = source[begin:source.index("  if (!BeginSubmission(true))", begin)]
    assert [p.read_bytes() for p in files] == originals
    test = """
#include <cassert>
#include <chrono>
struct Trial {
  bool upload_overlap_available_ = true, submission_open_ = true, frame_open_ = true;
  bool list_has_copy_ = true, scratch_buffer_used_ = false, pipelines_ready = true;
  struct { bool valid = false; } active_occlusion_query_;
  unsigned list_texture_start_ = 10, created = 42, submission_current_ = 8, done = 7;
  int attempts = 0;
  std::chrono::microseconds now{8334}, list_started_{0};
  unsigned textures_created_this_frame() { return created; }
  unsigned GetCompletedValue() { return done; }
  bool CanEndSubmissionImmediately() { return pipelines_ready; }
  void EndSubmission(bool swap) { assert(!swap); ++attempts; }
  void draw() {
    auto* texture_cache_ = this;
    auto* submission_fence_ = this;
""" + block.replace("std::chrono::steady_clock::now()", "now") + """
  }
};
int main() {
  Trial t;
  t.draw(); t.draw();
  assert(t.attempts == 1);
#define BLOCK(change) { Trial v; v.change; v.draw(); assert(v.attempts == 0); }
  BLOCK(upload_overlap_available_ = false)
  BLOCK(submission_open_ = false)
  BLOCK(frame_open_ = false)
  BLOCK(list_has_copy_ = false)
  BLOCK(scratch_buffer_used_ = true)
  BLOCK(active_occlusion_query_.valid = true)
  BLOCK(pipelines_ready = false)
  BLOCK(created = 41)
  BLOCK(done = 6)
  BLOCK(done = ~0u)
  BLOCK(now = std::chrono::microseconds(8333))
}
"""
    exe = tmp_path / "overlap.exe"
    subprocess.run([compiler, "-std=c++17", "-x", "c++", "-", "-o", str(exe)],
                   cwd=tmp_path, input=test, text=True, check=True)
    subprocess.run([exe], cwd=tmp_path, check=True)


def test_streaming_window_and_heap_limits(texture_sources):
    """Compile the real frame countdown and heap admission checks."""
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        pytest.skip("C++ compiler unavailable")
    path = texture_sources / "src/graphics/d3d12/texture_cache.cpp"
    original = path.read_bytes()
    with tool["overlay"](texture_sources, shared_memory=True):
        assert b"streaming_frames_" not in path.read_bytes()
    with tool["overlay"](texture_sources, streaming=True):
        source = path.read_text()
    assert path.read_bytes() == original
    clear = source.split("void D3D12TextureCache::ClearCache() {")[1].split(
        "// Clear texture descriptor cache.")[0]
    assert "streaming_frames_ = 0;" in clear and "textures_created_this_frame_ = 0;" in clear
    begin = source.split("void D3D12TextureCache::BeginFrame() {")[1].split(
        "TextureCache::BeginFrame();")[0]
    start = source.index("constexpr uint64_t kHeapBytes =")
    end = source.index("D3D12_HEAP_DESC heap =", start)
    test = """
using uint64_t = unsigned long long;
using uint32_t = unsigned;
constexpr int D3D12_RESOURCE_DIMENSION_TEXTURE2D = 3;
constexpr uint64_t D3D12_DEFAULT_RESOURCE_PLACEMENT_ALIGNMENT = 65536;
struct Device {
  uint64_t SizeInBytes, Alignment = 65536;
  constexpr Device GetResourceAllocationInfo(int, int, void*) { return *this; }
};
constexpr unsigned advance(unsigned textures_created_this_frame_, unsigned streaming_frames_) {
""" + begin + """
  return streaming_frames_;
}
constexpr bool opens(unsigned streaming_frames_, unsigned texture_heap_count_,
                     unsigned kib, unsigned textures_created_this_frame_ = 0,
                     bool scaled = false, unsigned layers = 1, unsigned left = 0) {
  bool texture_heap_ = texture_heap_count_ != 0;
  unsigned texture_heap_offset_ = (4 << 20) - left;
  Device gpu{kib * 1024ull};
  auto* device = &gpu;
  struct { bool scaled_resolve; } key{scaled};
  struct { unsigned Dimension, DepthOrArraySize; } desc{3, layers};
""" + source[start:end] + """
        return true;
      }
    }
  }
  return false;
}
static_assert(advance(31, 0) == 0 && advance(32, 0) == 64);
static_assert(advance(1, 1) == 0 && advance(0, 0) == 0 && advance(40, 4) == 64);
static_assert(opens(1, 14, 384) && !opens(0, 14, 384));
static_assert(!opens(1, 14, 448) && !opens(1, 15, 64));
static_assert(opens(0, 15, 448, 8) && !opens(64, 16, 64, 8));
static_assert(!opens(1, 2, 64, 0, true) && !opens(1, 2, 64, 0, false, 2));
static_assert(!opens(1, 2, 64, 0, false, 1, 65536));
static_assert(!opens(1, 2, 0) && !opens(1, 2, 63));
"""
    subprocess.run([compiler, "-std=c++20", "-x", "c++", "-fsyntax-only", "-"],
                   input=test, text=True, check=True)


def test_sparse_heap_mapping(texture_sources):
    """Compile the patched allocation and offset logic with a failing mock device."""
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        pytest.skip("C++ compiler unavailable")
    with tool["overlay"](texture_sources, shared_memory=True):
        source = (texture_sources / "src/graphics/d3d12/shared_memory.cpp").read_text()
    start = source.index("constexpr uint32_t kBatchBlocks")
    end = source.index("direct_queue->UpdateTileMappings", start)
    test = """
using UINT = unsigned;
using uint32_t = unsigned;
using uint64_t = unsigned long long;
constexpr int D3D12_HEAP_TYPE_DEFAULT = 1, D3D12_HEAP_FLAG_ALLOW_ONLY_BUFFERS = 2;
constexpr int D3D12_TILED_RESOURCE_TILE_SIZE_IN_BYTES = 65536, FALSE = 0;
enum D3D12_TILE_RANGE_FLAGS { D3D12_TILE_RANGE_FLAG_NONE };
struct D3D12_HEAP_DESC { uint64_t SizeInBytes; struct { int Type; } Properties; int Flags; };
struct D3D12_TILED_RESOURCE_COORDINATE { UINT X, Y, Z, Subresource; };
struct D3D12_TILE_REGION_SIZE { UINT NumTiles; int UseBox; };
struct ID3D12Heap { uint64_t size; };
#define IID_PPV_ARGS(x) x
#define SUCCEEDED(x) (x)
#define FAILED(x) (!(x))
#define REXGPU_ERROR(x) ((void)0)
struct Cache {
    ID3D12Heap heaps[8]{};
    ID3D12Heap *tile_batch_ = nullptr, *mapped = nullptr;
    UINT tile_batch_used_ = 0, calls = 0, offset = 0, failures = 0;
    constexpr int GetHeapFlagCreateNotZeroed() { return 0; }
    constexpr void push_back(ID3D12Heap*) {}
    constexpr bool CreateHeap(D3D12_HEAP_DESC* desc, ID3D12Heap** result) {
        if (failures) { --failures; return false; }
        *result = &heaps[calls++];
        (*result)->size = desc->SizeInBytes;
        return true;
    }
    constexpr bool map(UINT length_allocations) {
        auto *device = this;
        auto &provider = *this, &buffer_tiled_heaps_ = *this;
        UINT length_bytes = length_allocations << 22, offset_bytes = 0;
    """ + source[start:end] + """
        mapped = heap;
        offset = heap_range_start_offset;
        return uint64_t(offset + region_size.NumTiles) * 65536 <= heap->size;
    }
};
constexpr bool check() {
    Cache c;
    if (!c.map(1) || c.offset || c.mapped->size != (16u << 20)) return false;
    auto *first = c.mapped;
    if (!c.map(2) || c.offset || c.mapped == first || c.mapped->size != (8u << 20)) return false;
    for (UINT i = 1; i < 4; ++i)
        if (!c.map(1) || c.offset != i * 64 || c.mapped != first) return false;
    c.failures = 1;
    if (!c.map(1) || c.offset || c.mapped->size != (4u << 20)) return false;
    c.failures = 2;
    if (c.map(1)) return false;
    return c.map(1) && !c.offset && c.mapped != first && c.calls == 4;
}
static_assert(check());
"""
    subprocess.run([compiler, "-std=c++20", "-x", "c++", "-fsyntax-only", "-"],
                   input=test, text=True, check=True)


def test_tile_coverage(cache):
    """Compile the actual injected geometry check against boundary cases."""
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        pytest.skip("C++ compiler unavailable")
    source = tool["specialize"](cache.read_text(encoding="utf-8"))
    start = source.index("const uint32_t tile_width", source.index("// A scaled zero clear"))
    end = source.index("for (uint32_t i = 0;", start)
    test = """
using uint32_t = unsigned;
namespace xenos {
constexpr unsigned kEdramTileWidthSamples = 80, kEdramTileHeightSamples = 16;
enum class MsaaSamples { k1X, k2X };
enum class DepthRenderTargetFormat { kD24FS8, kD24S8 };
}
using namespace xenos;
constexpr bool accepts(int w, unsigned pitch_pixels, int h = 512, int x = 0,
                       MsaaSamples samples = MsaaSamples::k1X,
                       DepthRenderTargetFormat format = DepthRenderTargetFormat::kD24FS8) {
    const int rect[] = {x, 0, w, h};
    const unsigned view_pitch_tiles = (pitch_pixels + 39) / 40;
    struct { unsigned surface_pitch; } rb_surface_info{pitch_pixels};
    struct Key {
        MsaaSamples msaa_samples;
        DepthRenderTargetFormat depth;
        constexpr auto GetDepthFormat() const { return depth; }
    };
    struct { Key key; } targets[] = {{{samples, format}}};
    """ + source[start:end] + """
    return true;
}
static_assert(accepts(480, 480));
static_assert(accepts(480, 520));
static_assert(accepts(120, 160));
static_assert(!accepts(480, 560));
static_assert(!accepts(479, 520));
static_assert(!accepts(480, 520, 511));
static_assert(!accepts(480, 520, 512, 1));
static_assert(!accepts(480, 520, 512, 0, MsaaSamples::k2X));
static_assert(!accepts(480, 520, 512, 0, MsaaSamples::k1X, DepthRenderTargetFormat::kD24S8));
"""
    subprocess.run([compiler, "-std=c++17", "-x", "c++", "-fsyntax-only", "-"],
                   input=test, text=True, check=True)


def test_pacing_policy_and_restore(tmp_path):
    sdk = tmp_path / "sdk"
    original = {}
    for name in tool["PACING_SOURCES"]:
        source = ROOT / "thirdparty/rexglue-sdk" / name
        if not source.exists():
            pytest.skip("SDK submodule unavailable")
        (sdk / name).parent.mkdir(parents=True, exist_ok=True)
        original[name] = source.read_bytes()
        (sdk / name).write_bytes(original[name])
    with tool["pacing_overlay"](sdk):
        header = (sdk / "include/rex/ui/d3d12/d3d12_presenter.h").read_text()
        policy = header[header.index("struct FreshFrameLimiter {"):header.index("  FreshFrameLimiter fresh_")]
        mode = (sdk / "src/graphics/frame_limiter.cpp").read_text()
        predicate = mode.split("if (exact_only && frames_per_second == 60 && ", 1)[1].split(
            "rex::cvar::GetFlagByName", 1)[0].strip().removesuffix("&&")
    assert all((sdk / n).read_bytes() == data for n, data in original.items())
    (sdk / name).write_bytes(b"other revision")
    with pytest.raises(ValueError), tool["pacing_overlay"](sdk):
        pytest.fail("accepted unexpected SDK")
    assert (sdk / name).read_bytes() == b"other revision"
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        pytest.skip("No C++ compiler")
    test = """
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdint>
""" + policy + """
constexpr bool reject(unsigned hz) { return """ + predicate + """; }
static_assert(reject(144) && reject(165) && reject(75));
static_assert(!reject(0) && !reject(59) && !reject(60) && !reject(119));
static_assert(!reject(120) && !reject(180) && !reject(240));
int main() {
  using namespace std::chrono_literals;
  FreshFrameLimiter limiter;
  auto t = FreshFrameLimiter::Clock::time_point{};
  const auto period = limiter.kPeriod;
  for (int id = 1; id <= 120; ++id) {
    auto arrival = t + (id % 2 ? 2ms : 0ms);
    assert(limiter.Allows(id, arrival));
    limiter.NotePresent(id, arrival);
    assert(!limiter.Allows(id, arrival + 12ms));
    assert(!limiter.Allows(id + 1, arrival + 5ms));
    t += period;
  }
  assert(limiter.Allows(120, t + period));
  limiter.NotePresent(120, t + period);
  assert(limiter.Allows(120, t + 2 * period));
  limiter = {};
  int accepted = 0;
  for (int i = 0; i < 1000; ++i) {
    if (limiter.Allows(i + 1, t + i * 1ms)) {
      limiter.NotePresent(i + 1, t + i * 1ms);
      ++accepted;
    }
  }
  assert(accepted >= 60 && accepted <= 61);
  limiter.NotePresent(1100, t + 2s);
  assert(!limiter.Allows(1101, t + 2s + 1ms));
}
"""
    exe = tmp_path / "pacing.exe"
    subprocess.run([compiler, "-std=c++17", "-x", "c++", "-", "-o", str(exe)],
                   cwd=tmp_path, input=test, text=True, check=True)
    subprocess.run([exe], cwd=tmp_path, check=True)
