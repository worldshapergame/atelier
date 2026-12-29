// Part A, dream mode: a slow picture in the manner of the first pictures of machines, in which everybody sees something else.
//
// People see faces and animals where two sides are alike, where two dark places lie next to each other above a third one, and where a form has a lit
// and a dark side but no clear edge. So: soft masses, each a little mirrored around its own leaning axis and never quite even. Hints of sockets,
// a ridge and a shadow bend the masses, nothing is drawn. Two such lands lie over each other and grow through each other; when one cannot be seen,
// it moves on to another place. native/engine/dream.blood moves everything.
//
// For the light every height comes with its slope, calculated and not measured between pixels: that would show the grid of the pixels.
layout(location = 0) out vec4 engColour;
layout(location = 1) out float engFar;

vec2 dreamHash(vec2 p) { uvec2 q = uvec2(ivec2(p) + 32768); q = q * 1664525u + 1013904223u; q.x += q.y * 1664525u; q.y += q.x * 1664525u; q ^= q >> 16; q.x += q.y * 1664525u; q.y += q.x * 1664525u; q ^= q >> 16; return vec2(q >> 8) / 16777216.0; }
// Smooth noise, about -1..1, and its slope
vec3 dreamNoise(vec2 p) {
  vec2 i = floor(p), f = p - i, u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  vec2 a = dreamHash(i) - 0.5, b = dreamHash(i + vec2(1, 0)) - 0.5, c = dreamHash(i + vec2(0, 1)) - 0.5, d = dreamHash(i + vec2(1, 1)) - 0.5;
  float va = dot(a, f), vb = dot(b, f - vec2(1, 0)), vc = dot(c, f - vec2(0, 1)), vd = dot(d, f - vec2(1, 1)), k = va - vb - vc + vd;
  return 2.6 * vec3(va + u.x * (vb - va) + u.y * (vc - va) + u.x * u.y * k, a + u.x * (b - a) + u.y * (c - a) + u.x * u.y * (a - b - c + d) + du * (u.yx * k + vec2(vb, vc) - va));
}
float dreamWave(int i) { return engDream[2 + (i >> 2)][i & 3]; }      // slow waves, 0..1

struct DreamLand { float height, warm, dark; vec2 slope; };

DreamLand dreamLand(vec2 p, vec2 land, float along) {
  p += land + vec2(0.0, 0.05 * along);
  vec3 wx = dreamNoise(p * 0.9 + 3.1), wy = dreamNoise(p * 0.9 + 11.7 + 0.35 * dreamWave(0));
  p += 0.20 * vec2(wx.x, wy.x);
  vec2 cell = floor(p - 0.5), slope = vec2(0.0), dall = vec2(0.0);
  vec3 sum = vec3(0.0);
  float all = 0.0;
  for (int k = 0; k < 4; k++) {
    vec2 c = cell + vec2(k & 1, k >> 1), r = dreamHash(c + 17.0), s = dreamHash(c + 91.0), q0 = p - c - 0.5 - 0.3 * (r - 0.5);
    float in_ = max(1.0 - dot(q0, q0) * 1.38, 0.0), much_ = 0.35 + r.x, w = in_ * in_ * in_ * much_ + 1e-5;
    vec2 dw = -8.28 * in_ * in_ * much_ * q0;
    float lean = (s.x - 0.5) * 0.8 * engTune[7].y + 0.2 * sin(6.28 * (dreamWave(int(4.0 * s.y)) + r.y)), co = cos(lean), si = sin(lean);
    vec2 t = vec2(co * q0.x - si * q0.y, si * q0.x + co * q0.y);
    float even = sqrt(t.x * t.x + 0.0016);                           // the mirror, without an edge
    vec2 odd = 0.05 * (s - 0.4), q = vec2(even, t.y) + odd * t.x + 0.03 * vec2(wx.x, wy.x);      // nobody is quite even
    // soft masses, the same on both sides: large ones, and smaller ones that sit on them
    vec2 at = q * 2.2 + r * 40.0;
    vec3 a = dreamNoise(at), a2 = dreamNoise(at * 2.1 + 5.0 + 0.5 * dreamWave(5)), a3 = dreamNoise(at * 4.6 + 9.0 + a2.x);
    vec2 d1 = 2.2 * a.yz, d2 = 4.62 * a2.yz, d3 = 10.12 * a3.yz + (a3.y + a3.z) * d2;
    float form = a.x + 0.42 * a2.x + 0.12 * a3.x;
    // where two sockets, a ridge and a shadow below could be
    float much = engTune[6].y * smoothstep(0.05, 0.6, s.y) * (0.65 + 0.35 * dreamWave(int(4.0 * r.x) + 4));
    vec2 es = 1.0 / vec2(0.085 + 0.05 * s.x, 0.05 + 0.03 * r.x), e = (q - vec2(0.13 + 0.07 * s.y, -0.06 + 0.05 * a2.x)) * es;
    float eye = 1.12 * exp(-0.8 * dot(e, e) - 0.28 * a3.x);
    vec2 deye = -eye * (1.6 * (e * es - 0.05 * e.y * es.y * d2) + 0.28 * d3);
    vec2 m = (q - vec2(0.0, 0.21 + 0.08 * r.y + 0.5 * q.x * q.x)) * vec2(6.667, 20.0);
    float mouth = exp(-dot(m, m) - 0.6 * a3.x);
    vec2 dmouth = -mouth * (2.0 * vec2(m.x * 6.667 - m.y * 20.0 * q.x, m.y * 20.0) + 0.6 * d3);
    float ridge = exp(-81.0 * q.x * q.x - 25.0 * (q.y - 0.05) * (q.y - 0.05));
    vec2 dridge = -2.0 * ridge * vec2(81.0 * q.x, 25.0 * (q.y - 0.05));
    float height = 0.62 * form + 0.45 - 1.44 * (1.3225 * q.x * q.x + 0.81 * q.y * q.y) + much * (0.40 * ridge - 0.60 * eye - 0.35 * mouth);
    vec2 g = 0.62 * (d1 + 0.42 * d2 + 0.12 * d3) - 2.88 * vec2(1.3225, 0.81) * q + much * (0.40 * dridge - 0.60 * deye - 0.35 * dmouth);
    g.x = g.x * (t.x / even + odd.x) + g.y * odd.y;                  // back through the mirror and the lean
    g = vec2(co * g.x + si * g.y, co * g.y - si * g.x);
    sum += w * vec3(height, r.x + 0.35 * a.x + 0.12 * a2.x, much * (0.95 * eye + 0.50 * mouth) + 0.45 * smoothstep(0.1, -0.7, form));
    slope += w * g + dw * height;
    all += w; dall += dw;
  }
  sum /= all;
  slope = (slope - sum.x * dall) / all;
  return DreamLand(sum.x, sum.y, sum.z, slope + 0.18 * (slope.x * wx.yz + slope.y * wy.yz));
}

// An even wheel of quiet colours: over a turn every colour comes as often as every other
vec3 dreamPaint(float x) { vec3 c = 0.5 + 0.5 * cos(6.28318 * (x + vec3(0.0, 0.33333, 0.66667))); return c * 0.5 / (dot(c, vec3(0.29, 0.44, 0.27)) + 0.05); }

void main() {
  vec2 place = (gl_FragCoord.xy + engJit.xy - 0.5 * engIn.xy) * gRes.z;
  vec2 p = engBend(place, 0) / gRes.z / min(engIn.x, engIn.y) * 1.45 * engTune[6].x + 0.03 * engDream[5].xy;
  // the brush: strokes that run along slow streams; the forms are a little torn by them, the colours more
  vec3 sx = dreamNoise(p * 1.3 + 31.0), sy = dreamNoise(p * 1.3 + 57.0), brush = dreamNoise(vec2(dot(p, vec2(4.8, 3.6)), dot(p, vec2(-12.6, 16.8))) + 5.0 * vec2(sx.x, sy.x));
  vec2 dbrush = brush.y * (vec2(4.8, 3.6) + 6.5 * sx.yz) + brush.z * (vec2(-12.6, 16.8) + 6.5 * sy.yz), q = p + 0.007 * engTune[6].z * brush.x;
  DreamLand a = dreamLand(q, engDream[0].xy, engDream[0].z), b = dreamLand(q * 1.15 + 0.3, engDream[1].xy, engDream[1].z);
  b.slope *= 1.15;
  // one form gives way to the other where it is low, so they grow through each other instead of fading
  float x = clamp((engDream[0].w - 0.5) * 3.0 + 0.7 * (a.height - b.height) + 0.5, 0.0, 1.0), m = x * x * (3.0 - 2.0 * x);
  float height = mix(b.height, a.height, m), warmth = mix(b.warm, a.warm, m), dark = mix(b.dark, a.dark, m);
  vec2 slope = mix(b.slope, a.slope, m) + (a.height - b.height) * 6.0 * x * (1.0 - x) * 0.7 * (a.slope - b.slope);
  slope += engTune[6].z * (0.007 * (slope.x + slope.y) * dbrush + 0.05 * dbrush);     // the paint itself is a little thick
  vec3 n = normalize(vec3(-slope * 0.21 * engTune[6].w, 1.0));
  float light = max(dot(n, vec3(-0.4384, -0.6138, 0.6576)), 0.0), back = max(dot(n, vec3(0.8199, 0.5125, 0.2562)), 0.0), body = smoothstep(-0.7, 0.9, height);
  float turn = 0.42 * engDream[5].z + 1.25 * warmth + 0.30 * sx.x + 0.07 * brush.x + 0.12 * height;
  // light and shadow have different colours, so the picture as a whole stays grey while each place is rich
  vec3 warm = mix(vec3(0.62), dreamPaint(turn), min(0.42 * engTune[7].x, 1.0)), cold = mix(vec3(0.42), dreamPaint(turn + 0.42), min(0.50 * engTune[7].x, 1.0)), deep = mix(vec3(0.3), dreamPaint(turn + 0.3), min(0.45 * engTune[7].x, 1.0));
  vec3 c = deep * (0.05 + 0.06 * body) + (0.15 + 0.85 * body) * (warm * (1.25 * light * light * light + 0.03) + cold * 0.34 * back * back) * (0.88 + 0.22 * brush.x);
  c *= 1.0 - 0.85 * clamp(dark, 0.0, 1.0);
  vec2 rim = gl_FragCoord.xy / engIn.xy - 0.5;
  c *= 1.0 - 0.7 * dot(rim, rim);
  engColour = vec4(engEncode(engShown(engTouched(c, place))), 1.0);
  engFar = 1000.0;
}
