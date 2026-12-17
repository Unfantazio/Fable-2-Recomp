// Windows GPU check for the optional HDR resolve shader. No game data required.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <filesystem>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

using Microsoft::WRL::ComPtr;

static void check(HRESULT hr) {
  if (FAILED(hr)) {
    std::fprintf(stderr, "HRESULT %08lx\n", hr);
    throw std::runtime_error("D3D operation failed");
  }
}

static std::string read(const char* path) {
  std::ifstream in(path);
  if (!in) throw std::runtime_error(path);
  return {std::istreambuf_iterator<char>(in), {}};
}

static ComPtr<ID3DBlob> compile(const std::string& code, const char* target) {
  ComPtr<ID3DBlob> blob, errors;
  HRESULT hr = D3DCompile(code.data(), code.size(), nullptr, nullptr, nullptr,
                          "main", target, D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, &blob, &errors);
  if (errors) std::fprintf(stderr, "%s\n", (char*)errors->GetBufferPointer());
  check(hr);
  return blob;
}

static void checkVariants(const std::string& source, const char* label) {
  for (int msaa : {0, 1}) {
    auto blob = compile("#define XE_MSAA " + std::to_string(msaa) + "\n" + source, "cs_5_1");
    ComPtr<ID3D11ShaderReflection> reflection;
    check(D3DReflect(blob->GetBufferPointer(), blob->GetBufferSize(),
                     IID_ID3D11ShaderReflection, (void**)reflection.GetAddressOf()));
    D3D11_SHADER_DESC desc{};
    check(reflection->GetDesc(&desc));
    std::printf("%s MSAA=%d instructions=%u\n", label, msaa, desc.InstructionCount);
  }
}

static const char* test = R"(
RWBuffer<uint> dest : register(u0);
[numthreads(256,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
  uint i = id.x;
  dest[i] = asuint(XeTo7e3AndBack(f16tof32(i & 65535u)));
}
)";

int main(int argc, char** argv) try {
  auto original = read("thirdparty/rexglue-sdk/src/graphics/shaders/resolve_direct_convert_cs.hlsl");
  auto start = original.find("float XeTo7e3AndBack(");
  auto end = original.find("float4 XeHdrSample(", start);
  if (end == std::string::npos) throw std::runtime_error("SDK shader changed");
  auto replacement = read("tools/hdr/roundtrip.hlsl");
  auto optimized = original;
  optimized.replace(start, end - start, replacement + "\n");
  checkVariants(original, "SDK");
  checkVariants(optimized, "candidate");

  ComPtr<IDXGIFactory1> factory;
  check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)));
  ComPtr<IDXGIAdapter1> adapter;
  DXGI_ADAPTER_DESC1 desc{};
  for (UINT i = 0;; ++i) {
    ComPtr<IDXGIAdapter1> next;
    HRESULT hr = factory->EnumAdapters1(i, &next);
    if (hr == DXGI_ERROR_NOT_FOUND) break;
    check(hr);
    DXGI_ADAPTER_DESC1 candidate{};
    check(next->GetDesc1(&candidate));
    if (!(candidate.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) &&
        (!adapter || candidate.DedicatedVideoMemory > desc.DedicatedVideoMemory)) {
      adapter = next;
      desc = candidate;
    }
  }
  if (!adapter) throw std::runtime_error("No hardware adapter");
  std::printf("GPU: %ls\n", desc.Description);
  ComPtr<ID3D11Device> device;
  ComPtr<ID3D11DeviceContext> ctx;
  check(D3D11CreateDevice(adapter.Get(), D3D_DRIVER_TYPE_UNKNOWN, nullptr, 0, nullptr,
                          0, D3D11_SDK_VERSION, &device, nullptr, &ctx));
  ComPtr<ID3D11ComputeShader> shaders[2];
  for (int i : {0, 1}) {
    auto blob = compile((i ? replacement : original.substr(start, end - start)) + "\n" + test, "cs_5_0");
    check(device->CreateComputeShader(blob->GetBufferPointer(), blob->GetBufferSize(),
                                      nullptr, &shaders[i]));
  }
  constexpr UINT count = 65536 * 48;
  D3D11_BUFFER_DESC buf{};
  buf.ByteWidth = count * sizeof(UINT);
  buf.BindFlags = D3D11_BIND_UNORDERED_ACCESS;
  ComPtr<ID3D11Buffer> output, staging;
  check(device->CreateBuffer(&buf, nullptr, &output));
  buf.BindFlags = 0;
  buf.Usage = D3D11_USAGE_STAGING;
  buf.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
  check(device->CreateBuffer(&buf, nullptr, &staging));
  D3D11_UNORDERED_ACCESS_VIEW_DESC view{};
  view.Format = DXGI_FORMAT_R32_UINT;
  view.ViewDimension = D3D11_UAV_DIMENSION_BUFFER;
  view.Buffer.NumElements = count;
  ComPtr<ID3D11UnorderedAccessView> uav;
  check(device->CreateUnorderedAccessView(output.Get(), &view, &uav));
  ctx->CSSetUnorderedAccessViews(0, 1, uav.GetAddressOf(), nullptr);
  std::vector<UINT> reference;
  for (int i : {0, 1}) {
    ctx->CSSetShader(shaders[i].Get(), nullptr, 0);
    ctx->Dispatch(count / 256, 1, 1);
    ctx->CopyResource(staging.Get(), output.Get());
    D3D11_MAPPED_SUBRESOURCE map{};
    check(ctx->Map(staging.Get(), 0, D3D11_MAP_READ, 0, &map));
    const auto* values = static_cast<const UINT*>(map.pData);
    if (!i) reference.assign(values, values + 65536);
    else for (UINT j = 0; j < 65536; ++j) {
      if (values[j] != reference[j]) {
        std::fprintf(stderr, "Half %04x: %08x vs %08x\n", j, reference[j], values[j]);
        ctx->Unmap(staging.Get(), 0);
        return 2;
      }
    }
    ctx->Unmap(staging.Get(), 0);
  }
  if (reference[0x3c00] != 0x3f800000 || reference[0] != 0)
    throw std::runtime_error("Invalid readback");
  std::puts("65536 matching half inputs");
  // Benchmark the full 2-sample kernel on a synthetic HDR surface.
  constexpr UINT w = 2240, h = 1440;
  D3D11_TEXTURE2D_DESC td{};
  td.Width = w;
  td.Height = h;
  td.MipLevels = td.ArraySize = 1;
  td.Format = DXGI_FORMAT_R16G16B16A16_FLOAT;
  td.SampleDesc.Count = 2;
  td.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
  ComPtr<ID3D11Texture2D> src, dst;
  check(device->CreateTexture2D(&td, nullptr, &src));
  td.SampleDesc.Count = 1;
  td.BindFlags = D3D11_BIND_UNORDERED_ACCESS;
  check(device->CreateTexture2D(&td, nullptr, &dst));
  ComPtr<ID3D11RenderTargetView> rtv;
  ComPtr<ID3D11ShaderResourceView> srv;
  check(device->CreateRenderTargetView(src.Get(), nullptr, &rtv));
  check(device->CreateShaderResourceView(src.Get(), nullptr, &srv));
  check(device->CreateUnorderedAccessView(dst.Get(), nullptr, uav.ReleaseAndGetAddressOf()));
  float color[] = {0.005f, 0.173f, 2.81f, 1.0f};
  ctx->ClearRenderTargetView(rtv.Get(), color);
  UINT constants[] = {0, 0, w, h, 0, 1, 0, 0};
  D3D11_SUBRESOURCE_DATA init{constants, 0, 0};
  buf = {};
  buf.ByteWidth = sizeof(constants);
  buf.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
  ComPtr<ID3D11Buffer> params;
  check(device->CreateBuffer(&buf, &init, &params));
  ctx->CSSetConstantBuffers(0, 1, params.GetAddressOf());
  ctx->CSSetShaderResources(0, 1, srv.GetAddressOf());
  ctx->CSSetUnorderedAccessViews(0, 1, uav.GetAddressOf(), nullptr);
  for (int i : {0, 1}) {
    auto blob = compile("#define XE_MSAA 1\n" + (i ? optimized : original), "cs_5_0");
    check(device->CreateComputeShader(blob->GetBufferPointer(), blob->GetBufferSize(),
                                      nullptr, shaders[i].ReleaseAndGetAddressOf()));
  }
  ComPtr<ID3D11Query> disjoint, begin, endTime;
  D3D11_QUERY_DESC q{D3D11_QUERY_TIMESTAMP_DISJOINT, 0};
  check(device->CreateQuery(&q, &disjoint));
  q.Query = D3D11_QUERY_TIMESTAMP;
  check(device->CreateQuery(&q, &begin));
  check(device->CreateQuery(&q, &endTime));
  auto fetch = [&](ID3D11Query* query, auto& data) {
    for (int i = 0; i < 2000; ++i) {
      HRESULT hr = ctx->GetData(query, &data, sizeof(data), 0);
      check(hr);
      if (hr == S_OK) return;
      Sleep(1);
    }
    throw std::runtime_error("GPU query timed out");
  };
  std::vector<double> timings[2];
  constexpr int repeats = 16;
  for (int run = 0; run < 48; ++run) {
    int index = (run ^ (run >> 1)) & 1;
    ctx->CSSetShader(shaders[index].Get(), nullptr, 0);
    ctx->Begin(disjoint.Get());
    ctx->End(begin.Get());
    for (int i = 0; i < repeats; ++i) ctx->Dispatch(w / 8, h / 8, 1);
    ctx->End(endTime.Get());
    ctx->End(disjoint.Get());
    D3D11_QUERY_DATA_TIMESTAMP_DISJOINT freq{};
    UINT64 a, b;
    fetch(disjoint.Get(), freq);
    fetch(begin.Get(), a);
    fetch(endTime.Get(), b);
    if (run >= 8 && !freq.Disjoint && b > a && freq.Frequency)
      timings[index].push_back((b - a) * 1000.0 / freq.Frequency / repeats);
  }
  for (int i : {0, 1}) {
    auto& t = timings[i];
    if (t.size() < 10) throw std::runtime_error("Insufficient valid samples");
    std::sort(t.begin(), t.end());
    std::printf("%s median %.4f ms (%zu batches)\n", i ? "candidate" : "SDK",
                (t[(t.size()-1)/2] + t[t.size()/2]) / 2, t.size());
  }
  if (argc == 2 && std::string(argv[1]) == "--export") {
    std::filesystem::create_directories("out/hdr");
    for (int i : {0, 1}) {
      auto blob = compile("#define XE_MSAA " + std::to_string(i) + "\n" + optimized, "cs_5_1");
      std::string name = i ? "resolve_direct_convert_hdr_msaa_cs" : "resolve_direct_convert_hdr_cs";
      std::ofstream header("out/hdr/" + name + ".h");
      header.exceptions(std::ios::badbit | std::ios::failbit);
      header << "const BYTE " << name << "[] = {";
      auto bytes = static_cast<const unsigned char*>(blob->GetBufferPointer());
      for (size_t j = 0; j < blob->GetBufferSize(); ++j) {
        if (j % 16 == 0) header << "\n  ";
        header << unsigned(bytes[j]) << ',';
      }
      header << "\n};\n";
      header.close();
    }
  }
  return 0;
} catch (const std::exception& e) {
  std::fprintf(stderr, "%s\n", e.what());
  return 1;
}
