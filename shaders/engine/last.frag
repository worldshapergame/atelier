// Part A, last step: from the small calculated picture to the one on the screen.
//
// Each small picture is measured at other places inside its pixels. Here they are put together over time: a point of the large picture believes a new
// value the more, the closer it was measured. What was there before is moved along with the shape first, and is only believed as far as it fits
// to what is around it now. So the large picture has more detail than any of the small ones.
layout(location = 0) out vec4 engKeep;    // is `gPrev` of the next picture
layout(location = 1) out vec4 engShow;

//
// This step runs for every point of the shown picture, two million times, so it is the one that has to be cheap. Colours are worked out with half as many digits
// (`mediump`): that is still finer than the 10 bits they are kept in, and the chip of a phone does two of those sums in the time of an exact one. Places
// in the picture stay exact. How much each line costs on a real chip: docs/10-ENGINE.md, "What the last step costs".

// What the sliders of the group "Colour" make of a colour: looked up in the table of colours.frag, between its steps. `about`: the mean around it
mediump vec3 engTuned(mediump vec3 c, mediump vec3 about, vec2 uv) {
  float side = engTableSide();
  mediump float clear = engTune[3].w, rim = engTune[5].y, speckled = engTune[5].z;
  if (clear != 0.0) {
    c = max(c + (c - about) * clear, vec3(0.0));
    c /= max(max(c.r, max(c.g, c.b)), 1.0);                                // lighter than the lightest: as light as it goes, in the same colour
  }
  vec3 at = c * (side - 1.0) + vec3(0.5, 0.5, 0.0);
  float low = min(floor(at.b), side - 2.0);
  vec2 a = (at.rg + vec2(side * low, 0.0)) * vec2(1.0 / 4096.0, 1.0 / 64.0), b = a + vec2(side * (1.0 / 4096.0), 0.0);
  c = mix(texture(engColours, a).rgb, texture(engColours, b).rgb, at.b - low);
  if (rim != 0.0) c *= 1.0 - rim * smoothstep(0.25, 1.0, length(uv - 0.5) * 1.41421);
  if (speckled > 0.0) {
    uint now = uint(gRes.w * 24.0);
    float speck = engHash(uvec2(gl_FragCoord.xy) + now * uvec2(71u, 113u)) + engHash(uvec2(gl_FragCoord.xy * 0.5) + now * uvec2(31u, 57u)) - 1.0;
    c += speckled * 0.30 * speck * (0.35 + 0.65 * sqrt(clamp(engGrey(c), 0.0, 1.0)));
  }
  return c;
}

// The picture before, between its pixels, without getting softer each time (Catmull-Rom with 5 readings instead of 16)
mediump vec3 engOld(vec2 uv) {
  vec2 at = uv * engOut.xy, mid = floor(at - 0.5) + 0.5;
  mediump vec2 f = at - mid;
  mediump vec2 a = f * (f * (1.0 - 0.5 * f) - 0.5), d = f * f * (0.5 * f - 0.5), m = 1.0 - a - d, c = f * (f * (2.0 - 1.5 * f) + 0.5) / m;
  vec2 p0 = (mid - 1.0) * engOut.zw, p1 = (mid + c) * engOut.zw, p2 = (mid + 2.0) * engOut.zw;
  vec2 up = vec2(p1.x, p0.y), left = vec2(p0.x, p1.y), right = vec2(p2.x, p1.y), down = vec2(p1.x, p2.y);
  mediump vec2 x = vec2(a.x, d.x) * m.y, y = vec2(a.y, d.y) * m.x;
  mediump float q = m.x * m.y;
  mediump vec3 v = texture(gPrev, up).rgb * y.x + texture(gPrev, left).rgb * x.x + texture(gPrev, p1).rgb * q + texture(gPrev, right).rgb * x.y + texture(gPrev, down).rgb * y.y;
  return v / (m.x + m.y - q);                                              // (the four corners are left out)
}

void main() {
  vec2 uv = gl_FragCoord.xy * engOut.zw;
  vec2 s = uv * engIn.xy - engJit.xy;                                      // where this point lies between the measured ones
  vec2 i = floor(s) + 0.5;                                                 // the nearest one
  vec2 most = engIn.xy - 0.5, at = min(s, most);                           // (beyond the right and the lower edge lies the rest of an older, larger picture)
  vec2 round_ = at * engIn.zw;
  mediump vec3 mean = texture(engMean, round_).rgb, c;
  if (engTime.w < 0.0) {                                                   // for tests: the plain mean of all pictures, the best picture there can be
    c = mix(texelFetch(gPrev, ivec2(gl_FragCoord.xy), 0).rgb, texelFetch(engInner, ivec2(clamp(i, vec2(0.5), most)), 0).rgb, 1.0 / (gMeta.x + 1.0));
  } else {
    float many = engOut.x / engIn.x, wideness = max(0.79, 0.21 * many), late = 0.75 * engBefore.w;
    mediump vec2 far = (i - s) * many;                                     // to the nearest one, in shown pixels
    // a point listens to what was measured within 0.8 pixels; if the measured points lie very far apart, a little further, or a grid would show
    mediump float near = clamp(1.0 - dot(far, far) * (0.1666667 / (wideness * wideness)), 0.0, 1.0);
    near *= near * near;                                                   // (as good as a bell curve)
    // Where pictures come slowly, the old one is of another moment: the new one counts more. Then, and where the measured points lie very far apart,
    // it is spread softly between them, or they would show as a grid of dots.
    mediump float spread = max(late, (1.0 - near) * smoothstep(3.0, 6.0, many)), much = max(0.25 * near * engTime.w, late * 0.7);
    vec2 from = uv - texture(engFlowNow, uv).xy;
    bool anew = engTime.y > 0.5 || any(greaterThan(abs(from - 0.5), vec2(0.5)));
    // (one reading a part of the way from the nearest point to this place is the same as both of them, mixed)
    vec2 here = min(anew ? s : mix(i, s, spread), most) * engIn.zw;
    c = texture(engInner, here).rgb;
    if (!anew) {
      mediump vec3 wide = texture(engSigma, round_).rgb + 0.004;
      c = mix(clamp(engOld(from), mean - wide, mean + wide), c, much);
    }
  }
  engKeep = vec4(c, 1.0);
  // around a finger red and blue part. Only in what is shown, never in what is remembered, or they would run away from each other
  if (engTouch[4].w != 0.0) {
    vec2 side = engIn.xy * gRes.z, edge = min(uv, 1.0 - uv), d = clamp(engSplit((uv - 0.5) * side) / side, -edge, edge);      // never from outside the picture
    mediump float much = smoothstep(0.2, 1.2, length(d * engOut.xy));
    vec2 a = uv + d, b = uv - d, wasA = a - texture(engFlowNow, a).xy, wasB = b - texture(engFlowNow, b).xy;
    bvec2 anew = bvec2(engTime.y > 0.5 || any(greaterThan(abs(wasA - 0.5), vec2(0.5))), engTime.y > 0.5 || any(greaterThan(abs(wasB - 0.5), vec2(0.5))));
    vec2 ia = clamp(a * engIn.xy - engJit.xy, vec2(0.5), engIn.xy - 0.5) * engIn.zw, ib = clamp(b * engIn.xy - engJit.xy, vec2(0.5), engIn.xy - 0.5) * engIn.zw;
    c.r = mix(c.r, mix(texture(gPrev, wasA).r, texture(engInner, ia).r, anew.x ? 1.0 : engBefore.w), much);
    c.b = mix(c.b, mix(texture(gPrev, wasB).b, texture(engInner, ib).b, anew.y ? 1.0 : engBefore.w), much);
  }
  // half a step of the screen up or down, another one for each point, so that a soft slope of light shows no steps
  mediump float grain = fract(dot(gl_FragCoord.xy, vec2(0.7548777, 0.5698403)) + mod(gMeta.x * 0.618034, 8.0)) - 0.5;
  if (engTune[5].w != 0.0) c = engTuned(c, mean, uv);
  engShow = vec4(c + grain * (1.0 / 255.0), 1.0);
}
