// Stand-in for part B: one folded shape. Only used as long as shaders/fractal/fractal.glsl does not exist.
float mapFractal(vec3 p, float foot) {
  p.z -= gFractal[2].w;
  p.yz = mat2(cos(gFractal[2].z), sin(gFractal[2].z), -sin(gFractal[2].z), cos(gFractal[2].z)) * p.yz;
  p.xz = mat2(gFractal[2].x, gFractal[2].y, -gFractal[2].y, gFractal[2].x) * p.xz;
  float all = length(p) - 2.0;
  if (all > 1.0) return all;
  float s = gFractal[0].x, k = 1.0, a = gFractal[0].y, b = gFractal[0].z;
  mat2 ra = mat2(cos(a), sin(a), -sin(a), cos(a)), rb = mat2(cos(b), sin(b), -sin(b), cos(b));
  vec3 o = gFractal[1].xyz;
  float core = length(p) - 0.62;          // a ball at every size, so there is always something solid to see
  for (int i = 0; i < 16; i++) {
    p = abs(p);
    if (p.x < p.y) p.xy = p.yx;
    if (p.x < p.z) p.xz = p.zx;
    if (p.y < p.z) p.yz = p.zy;
    p.xy = ra * p.xy; p.yz = rb * p.yz;
    p = p * s - o * (s - 1.0);
    k *= s;
    core = min(core, (length(p) - 0.62) / k);
    if (k * foot > 1.2) break;
  }
  return min(core, (length(p) - 1.2) / k) * 0.9;
}
