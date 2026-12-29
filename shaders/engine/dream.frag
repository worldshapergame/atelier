// Part A, dream mode: a slow picture in the manner of the first pictures of machines, in which everybody sees something else.
//
// People see faces and animals where two sides are alike, where two dark spots lie next to each other above something, and where a shape has a lit and a
// dark side but no clear edge. So: soft places, each a little mirrored around its own leaning axis, filled with the same soft noise on both sides,
// some with a pair of dark spots; all of it melted together, painted with a broad brush and lit from above. Two such lands lie over each other and
// take turns; when one cannot be seen, it moves on to another place. native/engine/dream.blood moves everything.
layout(location = 0) out vec4 engColour;
layout(location = 1) out float engFar;

vec2 dreamHash(vec2 p) { uvec2 q = uvec2(ivec2(p) + 32768); q = q * 1664525u + 1013904223u; q.x += q.y * 1664525u; q.y += q.x * 1664525u; q ^= q >> 16; q.x += q.y * 1664525u; q.y += q.x * 1664525u; q ^= q >> 16; return vec2(q >> 8) / 16777216.0; }
// smooth noise, about -1..1
float dreamNoise(vec2 p) {
  vec2 i = floor(p), f = p - i, u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  vec2 a = dreamHash(i) - 0.5, b = dreamHash(i + vec2(1, 0)) - 0.5, c = dreamHash(i + vec2(0, 1)) - 0.5, d = dreamHash(i + vec2(1, 1)) - 0.5;
  return 2.6 * mix(mix(dot(a, f), dot(b, f - vec2(1, 0)), u.x), mix(dot(c, f - vec2(0, 1)), dot(d, f - vec2(1, 1)), u.x), u.y);
}
float dreamWave(int i) { return engDream[2 + (i >> 2)][i & 3]; }      // slow waves, 0..1

// Height, warmth and depth of one land at p
vec4 dreamLand(vec2 p, vec2 land, float along) {
  p += land + vec2(0.0, 0.05 * along);
  vec2 warp = vec2(dreamNoise(p * 0.8 + 3.1), dreamNoise(p * 0.8 + 11.7 + 0.35 * dreamWave(0)));
  p += 0.35 * warp;
  vec2 cell = floor(p - 0.5);
  float all = 0.0, h = 0.0, warm = 0.0, spots = 0.0;
  for (int k = 0; k < 4; k++) {
    vec2 c = cell + vec2(k & 1, k >> 1), r = dreamHash(c + 17.0), s = dreamHash(c + 91.0);
    vec2 q = p - c - 0.5 - 0.3 * (r - 0.5);
    float w = max(1.0 - dot(q, q) * 0.85, 0.0); w = w * w * w * (0.4 + r.x);
    if (w <= 0.0) continue;
    float lean = (s.x - 0.5) * 1.1 + 0.25 * sin(6.28 * (dreamWave(int(4.0 * s.y)) + r.y));
    q = mat2(cos(lean), sin(lean), -sin(lean), cos(lean)) * q;
    float side = q.x;
    q.x = sqrt(q.x * q.x + 0.0012);                                  // the mirror, without an edge
    q.x += 0.05 * side * (r.y - 0.3);                                // nobody is quite even
    vec2 at = vec2(q.x, q.y) * 3.1 + r * 40.0;
    float a = dreamNoise(at) + 0.55 * dreamNoise(at * 2.1 + 5.0 + 0.4 * dreamWave(5)) + 0.28 * dreamNoise(at * 4.3 + 9.0);
    // a brow, two dark spots, something below
    float size = 0.09 + 0.07 * s.x;
    vec2 e = (q - vec2(0.17 + 0.07 * s.y, -0.08)) / vec2(size, size * (0.55 + 0.35 * dreamWave(int(4.0 * r.x) + 4)));
    float eye = exp(-dot(e, e) * 1.3), ring = exp(-pow(length(e) - 1.35, 2.0) * 5.0), glint = exp(-dot(e - vec2(-0.25, -0.3), e - vec2(-0.25, -0.3)) * 22.0);
    vec2 m = (q - vec2(0.0, 0.24 + 0.05 * r.y)) / vec2(0.15, 0.045 + 0.03 * r.x);
    float mouth = exp(-dot(m, m) * 1.2), nose = exp(-pow(q.x * 11.0, 2.0) - pow((q.y - 0.06) * 6.5, 2.0));
    float much = smoothstep(0.25, 0.75, s.y);                         // some places have a face, some almost, some none
    h += w * (0.55 * a + 0.5 * (1.0 - dot(q, q) * 1.6) + much * (0.35 * ring - 0.75 * eye - 0.4 * mouth + 0.35 * nose));
    spots += w * much * (eye - 1.4 * glint + 0.35 * mouth);
    warm += w * (r.x + 0.35 * a);
    all += w;
  }
  all = max(all, 0.02);
  return vec4(h / all, warm / all, spots / all, warp.x);
}

// An even wheel of quiet colours: over a turn every colour comes as often as every other
vec3 dreamPaint(float x) { return 0.5 + 0.5 * cos(6.28318 * (x + vec3(0.0, 0.33, 0.67))); }

void main() {
  vec2 px = gl_FragCoord.xy + engJit.xy;
  vec2 p = (px - 0.5 * engIn.xy) / min(engIn.x, engIn.y) * 1.55;
  p += 0.03 * vec2(engDream[5].x, engDream[5].y);
  // the brush: short strokes that follow the forms, as uneven ground for the colours
  float grain = dreamNoise(p * vec2(9.0, 23.0) + 2.0 * dreamNoise(p * 3.0));
  vec2 q = p + 0.012 * grain;
  vec4 a = dreamLand(q, engDream[0].xy, engDream[0].z), b = dreamLand(q * 1.15 + 0.3, engDream[1].xy, engDream[1].z);
  // one form gives way to the other where it is low, so they grow through each other instead of fading
  float half_ = engDream[0].w, m = smoothstep(-0.35, 0.35, (half_ - 0.5) * 2.6 + 0.8 * (a.x - b.x));
  vec4 l = mix(b, a, m);
  vec2 slope = vec2(dFdxFine(l.x), dFdyFine(l.x)) * min(engIn.x, engIn.y) / 1.55;
  float light = 0.5 + 0.5 * dot(normalize(vec3(-slope * 0.22, 1.0)), normalize(vec3(-0.45, -0.75, 0.6)));
  float turn = 0.05 * gRes.w / 12.0 + 0.45 * l.y + 0.12 * l.w + 0.10 * grain;
  vec3 paint = mix(vec3(0.55), dreamPaint(turn), 0.42), shade = mix(vec3(0.40), dreamPaint(turn + 0.45), 0.35);
  float tone = clamp(0.30 + 0.32 * l.x + 0.10 * grain, 0.0, 1.0);
  vec3 c = mix(shade * 0.30, paint, tone) * (0.35 + 1.15 * light * light);
  c *= 1.0 - 0.85 * clamp(l.z, 0.0, 1.0);
  c += vec3(0.9) * max(-l.z, 0.0) * 0.6;
  vec2 rim = gl_FragCoord.xy / engIn.xy - 0.5;
  c *= 1.0 - 0.55 * dot(rim, rim);
  engColour = vec4(engEncode(engTone(max(c, vec3(0.0)))), 1.0);
  engFar = 1000.0;
}
