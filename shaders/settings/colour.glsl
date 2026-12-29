// Part E, the sliders of the group "Colour": what the owner does to the finished picture. Only to what is shown: the picture that is remembered for the next one,
// and the points by which the light keeps its colours even, stay as they are. The numbers come from `Tuned.look` in native/settings/tuner.blood.

/// `c`: the colour of this point. `about`: the mean around it. `uv`: where it is, 0 to 1. All as shown, 0 to 1.
vec3 tuneShown(vec3 c, vec3 about, vec2 uv) {
  vec4 tone = engTune[2], turn = engTune[3], lamp = engTune[4], more = engTune[5];
  if (more.w == 0.0) return c;
  c = max(c + (c - about) * turn.w, vec3(0.0)) * lamp.rgb;                                    // clarity: -1 is the mean itself. Then the colour of the light on it
  c = max(turn.x * c + turn.y * c.gbr + turn.z * c.brg, vec3(0.0));                           // every colour round the wheel, around grey
  float grey = engGrey(c);
  vec3 away = (c - grey) * tone.w;
  float low = min(away.r, min(away.g, away.b)), high = max(away.r, max(away.g, away.b));      // as strong as the screen can show it, but never into another colour
  c = grey + away * min(1.0, min(grey / max(-low, 1e-4), (1.0 - min(grey, 0.98)) / max(high, 1e-4)));
  // light and dark by the strongest of the three, so that no colour changes
  float peak = max(c.r, max(c.g, c.b)), p = min(peak, 1.0);
  p = tone.x > 1.0 ? p * tone.x / (1.0 + (tone.x - 1.0) * p) : p * tone.x;
  p += tone.y * (p * p * (3.0 - 2.0 * p) - p);
  float deep = 1.0 - p;
  p *= 1.0 + tone.z * deep * deep * deep;
  if (more.x > 0.0) {                                                                         // steps, soft at their edges
    float many = mix(14.0, 3.5, more.x), at = p * many, f = fract(at), w = mix(0.45, 0.08, more.x);
    p = mix(p, (at - f + smoothstep(0.5 - w, 0.5 + w, f)) / many, smoothstep(0.0, 0.25, more.x));
  }
  c *= p / max(peak, 1e-4);
  if (lamp.w > 0.0) {                                                                         // the lightest turns over first, then more and more: at 1 it is a negative that keeps its colours
    float l = 0.5 * (max(c.r, max(c.g, c.b)) + min(c.r, min(c.g, c.b))), least = min(lamp.w, 1.0 - lamp.w), to = (1.0 - abs(l - 1.0 + lamp.w) - least) / (1.0 - least);
    c = to + (c - l) * min((1.05 - abs(2.0 * to - 1.0)) / (1.05 - abs(2.0 * l - 1.0)), 2.5);
  }
  c *= 1.0 - more.y * smoothstep(0.25, 1.0, length(uv - 0.5) * 1.41421);
  if (more.z > 0.0) {
    uint now = uint(gRes.w * 24.0);
    float speck = engHash(uvec2(gl_FragCoord.xy) + now * uvec2(71u, 113u)) + engHash(uvec2(gl_FragCoord.xy * 0.5) + now * uvec2(31u, 57u)) - 1.0;
    c += more.z * 0.30 * speck * (0.35 + 0.65 * sqrt(clamp(engGrey(c), 0.0, 1.0)));
  }
  return c;
}
