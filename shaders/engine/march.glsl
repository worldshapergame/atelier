// Part A: a ray for each pixel. After this text come the shape (part B) and the light (part C).
float mapFractal(vec3 p, float foot);
vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot);
vec3 shadeBackground(vec3 rd);

vec3 engRay(vec2 px) {
  vec2 q = engBend((px - 0.5 * gRes.xy) * gRes.z, 0);
  return normalize(vec3(q.x, -q.y, 1.0));
}

#ifdef ENG_CONE
// A thick ray for 8 x 8 pixels: goes as far as the way is free for all of them.
layout(location = 0) out float engFree;
void main() {
  vec3 rd = engRay(gl_FragCoord.xy * engCone.w);
  float t = 0.0, side = engCone.z;
  // bent rays go farther apart, or closer together: never more than this (the steepest place of each of the bends in engBend, added)
  for (int f = 0; f < 2; f++) side += engCone.z * (0.21 * engTouch[2 * f].z + 1.45 * abs(engTouch[2 * f].w) + 2.6 * length(engTouch[2 * f + 1].xy) + 0.46 * dot(engTouch[2 * f + 1].zw, engTouch[2 * f + 1].zw));
  for (int i = 0; i < 40; i++) {
    float r = max(t * side, 1e-5);
    float d = mapFractal(rd * t, r);
    if (d < r * 1.25) break;
    t += (d - r) * 0.985;
    if (t > ENG_FAR) { t = 1000.0; break; }
  }
  engFree = t;
}
#elif defined(ENG_POINTS)
// How the shape moved: for one point in 2 x 2 pixels, how far the shape of the picture before was away from it, and in which direction.
// Measured on the shape itself, so it is exact, however fine and noisy the picture is.
layout(location = 0) out vec4 engPoint;
void main() {
  ivec2 p = min(ivec2(gl_FragCoord.xy) * 2 + ivec2(int(gMeta.x) & 1, (int(gMeta.x) >> 1) & 1), ivec2(engIn.xy) - 1);
  float t = texelFetch(engDepth, p, 0).r;
  if (t >= ENG_FAR || engTime.y > 0.5) { engPoint = vec4(0.0); return; }
  vec3 at = engRay(vec2(p) + 0.5 + engJit.xy) * t;
  // The large forms are asked (6 pixels), very near by: the edges of the fine ones would only confuse the direction. Measured: 0.03 pixels wrong of 0.40
  float pixel = max(t * gRes.z, 1e-5), foot = 6.0 * pixel, h = 0.1 * pixel;
  float now = mapFractal(at, foot);
  engWhen = 1;
  const vec2 e = vec2(1.0, -1.0);
  float a = mapFractal(at + e.xyy * h, foot), b = mapFractal(at + e.yyx * h, foot), c = mapFractal(at + e.yxy * h, foot), d = mapFractal(at + e.xxx * h, foot);
  float was = mapFractal(at, foot);
  engWhen = 0;
  vec3 g = (e.xyy * a + e.yyx * b + e.yxy * c + e.xxx * d) / (4.0 * h);
  float r = (was - now) / pixel;
  engPoint = abs(r) < 8.0 && dot(g, g) < 16.0 ? vec4(g, r) : vec4(0.0);
}
#elif defined(ENG_LIGHT)
// The light on what the rays have found. A step of its own: the light keeps many numbers at hand at the same time, and as long as it was one shader with the
// rays, a phone chip had room for only a third as many rays at once.
layout(location = 0) out vec4 engColour;
vec3 engNormal(vec3 p, float h, float foot) {
  const vec2 e = vec2(1.0, -1.0);
  vec3 n = e.xyy * mapFractal(p + e.xyy * h, foot) + e.yyx * mapFractal(p + e.yyx * h, foot) + e.yxy * mapFractal(p + e.yxy * h, foot) + e.xxx * mapFractal(p + e.xxx * h, foot);
  float l = dot(n, n);
  return l > 1e-20 ? n * inversesqrt(l) : vec3(0.0, 0.0, -1.0);
}
void main() {
  vec3 rd = engRay(gl_FragCoord.xy + engJit.xy), c;
  float t = texelFetch(engDepth, ivec2(gl_FragCoord.xy), 0).r;
  if (t < ENG_FAR) {
    vec3 p = rd * t;
    float foot = max(t * gRes.z * engTime.z, 1e-5);
    vec3 n = engNormal(p, foot, foot);
    c = shadeSurface(p, dot(n, rd) > 0.0 ? normalize(n - 1.02 * dot(n, rd) * rd) : n, rd, foot);
  } else c = shadeBackground(rd);
  c = mix(vec3(0.0), min(c, vec3(1e4)), equal(c, c));               // a number that is none becomes black, not a hole that spreads
  engColour = vec4(engEncode(engShown(engTouched(c, (gl_FragCoord.xy + engJit.xy - 0.5 * gRes.xy) * gRes.z))), 1.0);
}
#else
layout(location = 0) out float engFar;
void main() {
  vec3 rd = engRay(gl_FragCoord.xy + engJit.xy);
  float sure = texelFetch(engConeMap, ivec2(gl_FragCoord.xy / engCone.w), 0).r, t = sure;
  float pixel = gRes.z * engTime.z;
  float foot = max(t * pixel, 1e-5);
  // Most of the way is known from the picture before: the shape cannot be much nearer than it was around here. One pixel in 16 does not believe that
  // and goes the whole way, each time another one, so that nothing new stays unseen; its neighbours see it in the next picture.
  // But each of them looks at the place where the wall was. A distance is sometimes too long, and a long jump goes through a thin wall; from close by it is
  // always found. So a wall that one pixel has found spreads over its neighbours, and a hole closes within a few pictures.
  ivec2 px = ivec2(gl_FragCoord.xy);
  int turn = (px.x & 3) + ((px.y & 3) << 2);
  float wall = 0.0;
  if (engTime.y < 0.5) {
    // (never beyond the right and the lower edge: there lies the rest of an older, larger picture, or nothing)
    vec2 was = gl_FragCoord.xy;
    if (engTouch[4].w + engTouch[9].w != 0.0) {         // a finger bends the rays: this ray was at another place of the picture before
      vec2 q = (was - 0.5 * gRes.xy) * gRes.z;
      was = clamp(engUnbend(engBend(q, 0), q) / gRes.z + 0.5 * gRes.xy, vec2(0.5), gRes.xy - 0.5);
    }
    vec2 at = min(was / gRes.xy * engBefore.xy, engBefore.xy - 1.51 * engIn.zw);
    vec4 a = textureGatherOffset(engDepthPrev, at, ivec2(-1, -1)), b = textureGatherOffset(engDepthPrev, at, ivec2(1, -1));
    vec4 c = textureGatherOffset(engDepthPrev, at, ivec2(-1, 1)), d = textureGatherOffset(engDepthPrev, at, ivec2(1, 1));
    a = min(min(a, b), min(c, d));
    wall = min(min(min(a.x, a.y), min(a.z, a.w)), ENG_FAR) * engBefore.z;
    t = turn != (int(gMeta.x) * 7 & 15) ? wall : min(sure, wall);     // (the thick ray may have gone through it too)
  }
  int most = int(gMeta.y);
  float d = 0.0, before = 0.0, went = 0.0, more = 1.35;
  for (int i = 0; i < most && t < ENG_FAR; i++) {
    foot = max(t * pixel, 1e-5);
    d = mapFractal(rd * t, foot);
    if (went > 0.0 && d + before < went) { t += before - went; went = 0.0; more = 1.0; continue; }        // a gap between the free balls: back into the last one
    // Near enough? A ray that goes along an edge comes nearer in ever smaller steps, and a chip works in groups of rays that all wait for the slowest one.
    // So after a few steps it need not come quite so near. Measured: a third less work for the rays, and no difference one could see.
    if (d < (0.5 + 0.15 * max(float(i) - 5.0, 0.0)) * foot) {
      if (i == 0 && t > sure) { t = sure; continue; }                                                   // it came nearer than thought: the whole way
      break;
    }
    before = d;
    went = d * more;                                                                                    // a little too far, as long as the next free ball touches this one
    if (t < wall && t + went > wall) went = max(wall - t, 0.25 * foot);                                 // never past the place of the wall without a look
    t += went;
  }
  engFar = t;
}
#endif
