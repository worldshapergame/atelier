#version 460
// Part A: what every shader of the app can read. The order and the places are the contract in docs/DESIGN.md.
precision highp float;
precision highp int;

// `Globals` lies here twice: as it is for this picture, and as it was for the picture before. `engWhen` chooses; it is 0 all the time, except where
// part A asks the shape where it was a moment ago, to know how it moves. The names of the contract are the ones below.
struct EngAll { vec4 res, meta, sense[24], fractal[48], light[40]; };
layout(set = 0, binding = 0) uniform Globals { EngAll engAll[2]; };
int engWhen = 0;
#define gRes (engAll[engWhen].res)          // xy = size of the calculated picture, z = angle of one of its pixels, w = time in seconds
#define gMeta (engAll[engWhen].meta)        // x = number of the picture, y = most steps of a ray, z = scale (0..1), w = mode (0 dream, 1 fractal)
// What the phone feels, 24 x vec4 from native/senses, calm and between -1 and 1. The list with all numbers: docs/DESIGN.md, the exact scales: docs/13-SENSES.md
//   0 gyroscope   1 accelerometer   2 gravity   3 movement   4 magnetic field   5 turn (quaternion)   6 compass   7 height   8 air pressure   9 light
//   10 near   11 steps   12 battery   13 time   14 device   15 sound   16 system   17 (microphone: nothing)   18 clock without wraps   19 power
//   20 uptime   21 room   22 everything else   23 connection
#define gSense engAll[engWhen].sense
#define gFractal engAll[engWhen].fractal
#define gLight engAll[engWhen].light
layout(set = 0, binding = 1) uniform sampler2D gPrev;   // the picture before, as it was shown

// Only for part A
layout(set = 0, binding = 2) uniform Eng {
  vec4 engIn;        // xy = size of the calculated picture, zw = 1 / size of the memory it lies in
  vec4 engOut;       // xy = size of the shown picture, zw = 1 / that
  vec4 engJit;       // xy = where in its pixel this picture is measured, zw = the same for the picture before
  vec4 engTime;      // x = seconds since the picture before, y = 1 for the first picture, z = finest detail in calculated pixels, w = how sharp
  vec4 engCone;      // xy = 1 / size of the memory of the thick rays, z = how far a thick ray reaches to the side at distance 1, w = pixels of a thick ray
  vec4 engField;     // xy = size of the field of points, zw = size of the field of movement
  vec4 engBefore;    // xy = size of the calculated picture before, in parts of the memory it lies in; z = how much nearer the shape may have come since then, w = 0: many pictures make up what is seen, 1: they come so slowly that each stands for itself
  vec4 engDream[8];  // the last number is not for the dream: how much deeper the tones are, because the picture is bright everywhere
};
layout(set = 0, binding = 3) uniform sampler2D engConeMap;
layout(set = 0, binding = 4) uniform sampler2D engInner;
layout(set = 0, binding = 5) uniform sampler2D engMean;
layout(set = 0, binding = 6) uniform sampler2D engSigma;
layout(set = 0, binding = 7) uniform sampler2D engDepth;
layout(set = 0, binding = 8) uniform sampler2D engPoints;
layout(set = 0, binding = 9) uniform sampler2D engFlowNow;
layout(set = 0, binding = 10) uniform sampler2D engFlowPrev;
layout(set = 0, binding = 11) uniform sampler2D engDepthPrev;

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
// How bright it is around the phone, as the eye would like it: in the sun strong light and deep shadow, in a dark room less light, but never milky. 0 in a lit room.
// A phone that gets too hot does the same as a dark room: a darker picture takes less power on a screen whose pixels shine by themselves.
// By the mean of red, green and blue, so no colour gains on the others.
vec3 engMood(vec3 c) {
  float day = clamp(gSense[9].w, 0.0, 1.0) * (clamp(gSense[9].x, 0.0, 1.0) - 0.42) - 0.3 * clamp(gSense[16].w, 0.0, 1.0) * smoothstep(0.85, 1.0, gSense[16].y);
  day = max(day, -0.36);          // dark and hot at once is not twice as dark: the colours must still glow
  float deep = engDream[7].w;
  return c * exp2((day < 0.0 ? 1.4 : 0.9) * day - 1.3 * deep) * pow(max(c.r + c.g + c.b, 0.003) / 0.6, 0.55 * (max(day, -0.25 * day) + deep));
}
vec3 engShown(vec3 c) { return engTone(engMood(max(c, vec3(0.0)))); }
vec3 engEncode(vec3 c) { return mix(1.055 * pow(max(c, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThan(c, vec3(0.0031308))); }
float engGrey(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float engHash(uvec2 p) { uint h = p.x * 0x9E3779B1u ^ p.y * 0x85EBCA77u; h = (h ^ (h >> 15)) * 0x2C1B3C6Du; h = (h ^ (h >> 12)) * 0x297A2D39u; return float(h >> 8) / 16777216.0; }
