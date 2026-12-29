// Part A, last step: from the small calculated picture to the one on the screen.
//
// Each small picture is measured at other places inside its pixels. Here they are put together over time: a point of the large picture believes a new
// value the more, the closer it was measured. What was there before is moved along with the shape first, and is only believed as far as it fits
// to what is around it now. So the large picture has more detail than any of the small ones.
layout(location = 0) out vec4 engKeep;    // is `gPrev` of the next picture
layout(location = 1) out vec4 engShow;

// The picture before, between its pixels, without getting softer each time (Catmull-Rom with 5 readings instead of 16)
vec3 engOld(vec2 uv) {
  vec2 at = uv * engOut.xy, mid = floor(at - 0.5) + 0.5, f = at - mid;
  vec2 a = f * (-0.5 + f * (1.0 - 0.5 * f)), b = 1.0 + f * f * (-2.5 + 1.5 * f), c = f * (0.5 + f * (2.0 - 1.5 * f)), d = f * f * (-0.5 + 0.5 * f), m = b + c;
  vec2 p0 = (mid - 1.0) * engOut.zw, p1 = (mid + c / m) * engOut.zw, p2 = (mid + 2.0) * engOut.zw;
  float s = m.x * a.y, l = a.x * m.y, q = m.x * m.y, r = d.x * m.y, u = m.x * d.y;
  vec3 v = texture(gPrev, vec2(p1.x, p0.y)).rgb * s + texture(gPrev, vec2(p0.x, p1.y)).rgb * l + texture(gPrev, p1).rgb * q + texture(gPrev, vec2(p2.x, p1.y)).rgb * r + texture(gPrev, vec2(p1.x, p2.y)).rgb * u;
  return max(v / (s + l + q + r + u), vec3(0.0));
}

void main() {
  vec2 uv = gl_FragCoord.xy * engOut.zw;
  vec2 s = uv * engIn.xy - engJit.xy;                                      // where this point lies between the measured ones
  ivec2 i = ivec2(clamp(floor(s), vec2(0.0), engIn.xy - 1.0));
  vec2 far = (vec2(i) + 0.5 - s) * engOut.xy / engIn.xy;                   // to the nearest one, in shown pixels
  vec2 at = clamp(s, vec2(0.5), engIn.xy - 0.5) * engIn.zw;
  vec3 now = texelFetch(engInner, i, 0).rgb, c;
  if (engTime.w < 0.0) {                                                   // for tests: the plain mean of all pictures, the best picture there can be
    c = mix(texelFetch(gPrev, ivec2(gl_FragCoord.xy), 0).rgb, now, 1.0 / (gMeta.x + 1.0));
  } else {
    vec2 from = uv - texture(engFlowNow, uv).xy;
    vec3 soft = texture(engInner, at).rgb;
    if (engTime.y > 0.5 || any(greaterThan(abs(from - 0.5), vec2(0.5)))) c = soft;
    else {
      vec3 mean = texture(engMean, at).rgb, wide = texture(engSigma, at).rgb * 0.5 * 2.0 + 0.004;
      vec3 old = clamp(engOld(from), mean - wide, mean + wide);
      // a point listens to what was measured within 0.8 pixels; if the measured points lie very far apart, a little further, or a grid would show
      float wideness = max(0.79, 0.21 * engOut.x / engIn.x), near = exp(-0.5 * dot(far, far) / (wideness * wideness));
      // Where pictures come slowly, the old one is of another moment: the new one counts more. Then, and where the measured points lie very far apart,
      // it is spread softly between them, or they would show as a grid of dots.
      float late = 0.75 * engBefore.w;
      vec3 fresh = mix(now, soft, max(late, (1.0 - near) * smoothstep(3.0, 6.0, engOut.x / engIn.x)));
      c = mix(old, fresh, max(0.25 * near * engTime.w, late * 0.7));
    }
  }
  engKeep = vec4(c, 1.0);
  float grain = engHash(uvec2(gl_FragCoord.xy) + uvec2(gMeta.x) * uvec2(37u, 17u)) - 0.5;
  // around a finger red and blue part. Only in what is shown, never in what is remembered, or they would run away from each other
  if (engTouch[4].w != 0.0) {
    vec2 side = engIn.xy * gRes.z, edge = min(uv, 1.0 - uv), d = clamp(engSplit((uv - 0.5) * side) / side, -edge, edge);      // never from outside the picture
    float much = smoothstep(0.2, 1.2, length(d * engOut.xy));
    vec2 a = uv + d, b = uv - d, wasA = a - texture(engFlowNow, a).xy, wasB = b - texture(engFlowNow, b).xy;
    bvec2 anew = bvec2(engTime.y > 0.5 || any(greaterThan(abs(wasA - 0.5), vec2(0.5))), engTime.y > 0.5 || any(greaterThan(abs(wasB - 0.5), vec2(0.5))));
    vec2 ia = clamp(a * engIn.xy - engJit.xy, vec2(0.5), engIn.xy - 0.5) * engIn.zw, ib = clamp(b * engIn.xy - engJit.xy, vec2(0.5), engIn.xy - 0.5) * engIn.zw;
    c.r = mix(c.r, mix(texture(gPrev, wasA).r, texture(engInner, ia).r, anew.x ? 1.0 : engBefore.w), much);
    c.b = mix(c.b, mix(texture(gPrev, wasB).b, texture(engInner, ib).b, anew.y ? 1.0 : engBefore.w), much);
  }
  engShow = vec4(tuneShown(c, texture(engMean, at).rgb, uv) + grain / 255.0, 1.0);
}
