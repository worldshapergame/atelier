// The tone curve and the coding are A's own, from shaders/engine/preamble.glsl.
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
void main() {
    // each frame looks at another place inside the pixel: laid over each other they are what A's smoothing over time gives
    vec2 at = gl_FragCoord.xy - 0.5 * gRes.xy + fract(gMeta.x * vec2(0.7548777, 0.5698403)) - 0.5;
    vec3 rd = normalize(vec3(at.x * gRes.z, -at.y * gRes.z, 1.0));
    float t = 0.0, pixel = gRes.z * 0.5; // the finest detail is half a calculated pixel
    bool hit = false;
    for (int i = 0; i < int(gMeta.y) && t < 40.0; i++) {
        float foot = max(t * pixel, 1e-5), d = mapFractal(rd * t, foot);
        if (d < 0.5 * foot) { hit = true; break; }
        t += d;
    }
    vec3 c;
    if (hit) {
        vec3 p = rd * t;
        float foot = max(t * pixel, 1e-5);
        vec2 e = vec2(1.0, -1.0) * foot;
        vec3 n = e.xyy * mapFractal(p + e.xyy, foot) + e.yyx * mapFractal(p + e.yyx, foot) + e.yxy * mapFractal(p + e.yxy, foot) + e.xxx * mapFractal(p + e.xxx, foot);
        float l = dot(n, n);
        n = l > 1e-20 ? n * inversesqrt(l) : vec3(0.0, 0.0, -1.0);
        if (dot(n, rd) > 0.0) n = normalize(n - 1.02 * dot(n, rd) * rd);
        c = shadeSurface(p, n, rd, foot);
    } else c = shadeBackground(rd);
    c = mix(vec3(0.0), min(c, vec3(1e4)), equal(c, c));
    c = engEncode(engTone(max(c, vec3(0.0))));
    engOut = vec4(c, 1.0);
}
