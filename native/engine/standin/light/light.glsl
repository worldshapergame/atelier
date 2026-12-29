// Stand-in for part C: a plain neutral light. Only used as long as shaders/light/light.glsl does not exist.
vec3 lightSky(vec3 d) { return mix(vec3(0.02), vec3(0.75), smoothstep(-0.6, 0.9, d.y)) + 4.0 * pow(max(dot(d, normalize(vec3(-0.5, 0.7, -0.5))), 0.0), 60.0); }
vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot) {
  float c = clamp(-dot(n, rd), 0.0, 1.0);
  float dark = clamp(mapFractal(p + n * foot * 24.0, foot * 8.0) / (foot * 24.0), 0.0, 1.0);
  vec3 film = mix(vec3(0.55), 0.5 + 0.5 * cos(6.28318 * (vec3(0.0, 0.33333, 0.66667) + 0.5 * n.x + 0.35 * n.y + 0.6 * length(p) + 0.7 * c + gLight[0].x)), 0.45);
  return (film * (0.15 + 0.85 * lightSky(n)) * 0.8 + lightSky(reflect(rd, n)) * mix(0.06, 0.9, pow(1.0 - c, 5.0))) * mix(0.15, 1.0, dark);
}
vec3 shadeBackground(vec3 rd) { return 0.12 * lightSky(rd); }
