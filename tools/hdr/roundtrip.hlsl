// Input comes from a binary16 render target. Preserve the 7e3 round trip
// (including ties to even), without rebuilding the small-value exponent.
float XeTo7e3AndBack(float f) {
  f = min(max(f, 0.0f), 31.875f);
  // Below 2^-2 the 7e3 subnormal spacing is 2^-9.
  float small = round(f * 512.0f) * (1.0f / 512.0f);
  // Normal values keep the leading seven mantissa bits. Rounding can
  // carry into the next exponent, just as in the original conversion.
  uint bits = asuint(f);
  uint rounded = (bits + 0x7fffu + ((bits >> 16u) & 1u)) & 0xffff0000u;
  return f < 0.25f ? small : asfloat(rounded);
}
