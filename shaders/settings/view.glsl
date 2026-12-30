// Part E: two mirrors and the swirl. They bend space itself before the shape is asked (part B, whose own function is called `mapWhole` here), so the light,
// the shadows and the measured movement all see the same bent shape. The numbers come from `Tuned.look` in native/settings/tuner.blood.
float mapFractal(vec3 p, float foot) {
  int k = engWhen * 8;                                  // as it is now, or as it was in the picture before
  vec4 mirror = engTune[k], swirl = engTune[k + 1];
  p.xz -= 2.0 * min(dot(p.xz, mirror.xy), 0.0) * mirror.xy;       // each goes through the eye, so no ray can hit its edge
  p.yz -= 2.0 * min(dot(p.yz, mirror.zw), 0.0) * mirror.zw;
  float slow = 1.0;
  if (swirl.x != 0.0) {
    float turn = swirl.x * log(length(p) + 0.2), co = cos(turn), si = sin(turn);
    p.xy = vec2(co * p.x - si * p.y, si * p.x + co * p.y);
    slow = swirl.y;                                     // it shears space, by no more than this
  }
  return mapWhole(p, foot) * slow;                      // asked in one place only: each more makes the shaders larger, and the first start slower
}
