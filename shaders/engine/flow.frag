// Part A: how far each part of the picture moved since the picture before (xy, in parts of the picture), and the same without what a finger did (zw).
// Each point near here says: the old shape was so far away in this direction. One small shift in space that fits all of them is the movement.
#ifndef ENG_AROUND
#define ENG_AROUND 3
#define ENG_FALL 0.2
#endif
layout(location = 0) out vec4 engV;
void main() {
  vec2 uv = gl_FragCoord.xy / engField.zw;
  vec2 side = engIn.xy * gRes.z;                       // how much the picture covers at distance 1
  vec2 q0 = (uv - 0.5) * side, bent = engBend(q0, 0);
  vec2 hand = engTouch[4].w + engTouch[9].w != 0.0 ? (q0 - engUnbend(bent, q0)) / side : vec2(0.0);      // what the finger alone moved
  if (engTime.y > 0.5) { engV = vec4(0.0); return; }
  if (gMeta.w < 0.5) { engV = vec4(hand, 0.0, 0.0); return; }
  ivec2 mid = ivec2(uv * engField.xy), most = ivec2(engField.xy) - 1;
  float xx = 0.0, yy = 0.0, zz = 0.0, xy = 0.0, xz = 0.0, yz = 0.0, all = 0.0;
  vec3 b = vec3(0.0);
  for (int j = -ENG_AROUND; j <= ENG_AROUND; j++) for (int i = -ENG_AROUND; i <= ENG_AROUND; i++) {
    ivec2 at = clamp(mid + ivec2(i, j), ivec2(0), most);
    vec4 q = texelFetch(engPoints, at, 0);
    if (q == vec4(0.0)) continue;
    float t = texelFetch(engDepth, min(at * 2, ivec2(engIn.xy) - 1), 0).r;
    float w = exp(-ENG_FALL * float(i * i + j * j));
    vec3 g = q.xyz;
    float r = q.w * t * gRes.z;                        // in the measure of the world again
    // the shift is counted in parts of the distance, so that near and far points agree about the picture
    g *= t;
    w /= t * t;
    xx += w * g.x * g.x; yy += w * g.y * g.y; zz += w * g.z * g.z; xy += w * g.x * g.y; xz += w * g.x * g.z; yz += w * g.y * g.z;
    b -= w * g * r;
    all += w * t * t;
  }
  if (all < 0.5) { engV = vec4(hand, 0.0, 0.0); return; }         // sky
  // Where the points do not say enough, the movement of the picture before counts.
  vec2 old = texture(engFlowPrev, uv).zw;
  float soft = 0.01 * (xx + yy + zz) + 1e-6;
  b += soft * vec3(-old.x * side.x, old.y * side.y, 0.0);
  xx += soft; yy += soft; zz += soft;
  vec3 c0 = vec3(yy * zz - yz * yz, xz * yz - xy * zz, xy * yz - xz * yy);
  float det = xx * c0.x + xy * c0.y + xz * c0.z;
  vec3 s = vec3(dot(c0, b), dot(vec3(c0.y, xx * zz - xz * xz, xy * xz - xx * yz), b), dot(vec3(c0.z, xy * xz - xx * yz, xx * yy - xy * xy), b)) / det;
  // from a shift in space to a shift in the picture: where was the point that is here now
  vec2 q = bent * vec2(1.0, -1.0);
  vec2 was = (q + s.xy) / max(1.0 + s.z, 0.1);
  vec2 v = (q - was * engTune[1].z) / side * vec2(1.0, -1.0);
  float l = length(v);
  v *= min(1.0, 0.03 / max(l, 1e-9));
  engV = vec4(engTouch[4].w + engTouch[9].w != 0.0 ? (q0 - engUnbend(bent - v * side, q0)) / side : v, v);
}
