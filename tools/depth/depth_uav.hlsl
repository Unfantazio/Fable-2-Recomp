// Load a single tiled 2D 20e4 depth level at 2x scale directly into R32_FLOAT.
// Matches ReXGlue GetTiledOffset2D for four-byte blocks and the depth
// expansion in resolve_direct_convert_cs.hlsl. Source is already resolved.
cbuffer Layout : register(b0) {
  uint pitch;
  uint width;
  uint height;
};
Buffer<uint4> source : register(t0);
RWTexture2D<float> destination : register(u0);

float4 Decode(uint4 packed) {
  // k8in32: reverse bytes, dropping the eight stencil bits.
  uint4 bits = ((packed & 255u) << 16u) | (packed & 0xFF00u) | ((packed >> 16u) & 255u);
  uint4 mantissa = bits & 0xFFFFFu;
  uint4 exponent = bits >> 20u;
  uint4 shift = 20u - firstbithigh(mantissa);
  mantissa = exponent ? mantissa : ((mantissa << shift) & 0xFFFFFu);
  exponent = exponent ? exponent : (1u - shift);
  return asfloat(bits ? (((exponent + 112u) << 23u) | (mantissa << 3u)) : 0u);
}

[numthreads(8, 8, 1)]
void main(uint3 id : SV_DispatchThreadID) {
  uint2 pixel = uint2(id.x * 8u, id.y);
  if (pixel.x >= width || pixel.y >= height) return;
  uint x = id.x * 4u, y = id.y >> 1u;
  uint outer = ((x >> 5u) + (y >> 5u) * (pitch >> 5u)) << 9u;
  uint inner = ((x & 7u) + ((y & 14u) << 2u)) << 2u;
  uint offset = outer + ((inner & ~15u) << 1u) + (inner & 15u) + ((y & 1u) << 4u);
  uint address = ((offset & ~511u) << 3u) + ((y & 16u) << 7u) +
                 ((offset & 448u) << 2u) + (((((y & 8u) >> 2u) + (x >> 3u)) & 3u) << 6u) +
                 (offset & 63u);
  // Four uint4 vectors per group of four guest pixels, Y varies first.
  uint index = (address >> 2u) + (id.y & 1u);
  float4 left = Decode(source[index]), right = Decode(source[index + 2u]);
  [unroll] for (uint i = 0; i < 4; ++i) {
    destination[pixel + uint2(i, 0)] = left[i];
    destination[pixel + uint2(i + 4u, 0)] = right[i];
  }
}
