#version 460
// Part A: what every shader of the app can read. The order and the places are the contract in docs/DESIGN.md.
precision highp float;
precision highp int;

layout(set = 0, binding = 0) uniform Globals {
  vec4 gRes;         // xy = size of the calculated picture, z = angle of one of its pixels, w = time in seconds
  vec4 gMeta;        // x = number of the picture, y = most steps of a ray, z = scale (0..1), w = mode (0 dream, 1 fractal)
  vec4 gSense[24];
  vec4 gFractal[48];
  vec4 gLight[40];
};
layout(set = 0, binding = 1) uniform sampler2D gPrev;   // the picture before, as it was shown

// Only for part A
layout(set = 0, binding = 2) uniform Eng {
  vec4 engIn;        // xy = size of the calculated picture, zw = 1 / size of the memory it lies in
  vec4 engOut;       // xy = size of the shown picture, zw = 1 / that
  vec4 engJit;       // xy = where in its pixel this picture is measured, zw = the same for the picture before
  vec4 engTime;      // x = seconds since the picture before, y = 1 for the first picture, z = finest detail in calculated pixels, w = how sharp
  vec4 engCone;      // xy = 1 / size of the memory of the thick rays, z = how far a thick ray reaches to the side at distance 1, w = pixels of a thick ray
  vec4 engGuide;     // xy = size of the small grey picture, zw = size of the field of movement
  vec4 engDream[8];
};
layout(set = 0, binding = 3) uniform sampler2D engConeMap;
layout(set = 0, binding = 4) uniform sampler2D engInner;
layout(set = 0, binding = 5) uniform sampler2D engMean;
layout(set = 0, binding = 6) uniform sampler2D engSigma;
layout(set = 0, binding = 7) uniform sampler2D engGuideNow;
layout(set = 0, binding = 8) uniform sampler2D engGuidePrev;
layout(set = 0, binding = 9) uniform sampler2D engFlowNow;
layout(set = 0, binding = 10) uniform sampler2D engFlowPrev;

const float ENG_FAR = 40.0;

// Bright light becomes white softly and evenly in red, green and blue. Below 0.76 nothing changes, so no colour gets a tint. (Khronos "PBR neutral")
vec3 engTone(vec3 c) {
  float low = min(c.r, min(c.g, c.b));
  c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
  float peak = max(c.r, max(c.g, c.b));
  if (peak < 0.76) return c;
  float to = 1.0 - 0.0576 / (peak - 0.52);
  c *= to / peak;
  return mix(c, vec3(to), 1.0 - 1.0 / (0.15 * (peak - to) + 1.0));
}
vec3 engEncode(vec3 c) { return mix(1.055 * pow(max(c, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThan(c, vec3(0.0031308))); }
float engGrey(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float engHash(uvec2 p) { uint h = p.x * 0x9E3779B1u ^ p.y * 0x85EBCA77u; h = (h ^ (h >> 15)) * 0x2C1B3C6Du; h = (h ^ (h >> 12)) * 0x297A2D39u; return float(h >> 8) / 16777216.0; }
