// Part A: a ray for each pixel. After this text come the shape (part B) and the light (part C).
float mapFractal(vec3 p, float foot);
vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot);
vec3 shadeBackground(vec3 rd);

vec3 engRay(vec2 px) {
  vec2 q = (px - 0.5 * gRes.xy) * gRes.z;
  return normalize(vec3(q.x, -q.y, 1.0));
}

#ifdef ENG_CONE
// A thick ray for 8 x 8 pixels: goes as far as the way is free for all of them.
layout(location = 0) out float engFree;
void main() {
  vec3 rd = engRay(gl_FragCoord.xy * engCone.w);
  float t = 0.0;
  for (int i = 0; i < 40; i++) {
    float r = max(t * engCone.z, 1e-5);
    float d = mapFractal(rd * t, r);
    if (d < r * 1.25) break;
    t += (d - r) * 0.985;
    if (t > ENG_FAR) { t = 1000.0; break; }
  }
  engFree = t;
}
#else
layout(location = 0) out vec4 engColour;
vec3 engNormal(vec3 p, float h, float foot) {
  const vec2 e = vec2(1.0, -1.0);
  vec3 n = e.xyy * mapFractal(p + e.xyy * h, foot) + e.yyx * mapFractal(p + e.yyx * h, foot) + e.yxy * mapFractal(p + e.yxy * h, foot) + e.xxx * mapFractal(p + e.xxx * h, foot);
  float l = dot(n, n);
  return l > 1e-20 ? n * inversesqrt(l) : vec3(0.0, 0.0, -1.0);
}
void main() {
  vec3 rd = engRay(gl_FragCoord.xy + engJit.xy);
  float t = texelFetch(engConeMap, ivec2(gl_FragCoord.xy / engCone.w), 0).r;
  float pixel = gRes.z * engTime.z;
  float foot = max(t * pixel, 1e-5);
  int most = int(gMeta.y);
  for (int i = 0; i < most && t < ENG_FAR; i++) {
    foot = max(t * pixel, 1e-5);
    float d = mapFractal(rd * t, foot);
    if (d < 0.5 * foot) break;
    t += d;
  }
  vec3 c;
  if (t < ENG_FAR) {
    vec3 p = rd * t;
    vec3 n = engNormal(p, foot, foot);
    c = shadeSurface(p, dot(n, rd) > 0.0 ? normalize(n - 1.02 * dot(n, rd) * rd) : n, rd, foot);
  } else c = shadeBackground(rd);
  c = mix(vec3(0.0), min(c, vec3(1e4)), equal(c, c));               // a number that is none becomes black, not a hole that spreads
  engColour = vec4(engEncode(engTone(max(c, vec3(0.0)))), 1.0);
}
#endif
