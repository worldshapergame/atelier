// Part E: what a mirror shows is lit like the thing in front of it, so its two sides meet without a line. The light of part C, whose own functions are
// called `litSurface` and `litBackground` here, is asked on the side in front of the mirrors.
void tuneFront(inout vec3 p, inout vec3 n, inout vec3 rd) {
  vec4 mirror = engTune[0];
  if (dot(rd.xz, mirror.xy) < 0.0) {
    p.xz -= 2.0 * dot(p.xz, mirror.xy) * mirror.xy;
    n.xz -= 2.0 * dot(n.xz, mirror.xy) * mirror.xy;
    rd.xz -= 2.0 * dot(rd.xz, mirror.xy) * mirror.xy;
  }
  if (dot(rd.yz, mirror.zw) < 0.0) {
    p.yz -= 2.0 * dot(p.yz, mirror.zw) * mirror.zw;
    n.yz -= 2.0 * dot(n.yz, mirror.zw) * mirror.zw;
    rd.yz -= 2.0 * dot(rd.yz, mirror.zw) * mirror.zw;
  }
}

vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot) { tuneFront(p, n, rd); return litSurface(p, n, rd, foot); }
vec3 shadeBackground(vec3 rd) { vec3 p = rd, n = rd; tuneFront(p, n, rd); return litBackground(rd); }
