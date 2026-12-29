// Part A, last step: from the small calculated picture to the one on the screen.
layout(location = 0) out vec4 engKeep;    // is `gPrev` of the next picture
layout(location = 1) out vec4 engShow;
void main() {
  vec2 q = gl_FragCoord.xy * engOut.zw * engIn.xy - engJit.xy;
  vec3 c = texture(engInner, clamp(q, vec2(0.5), engIn.xy - 0.5) * engIn.zw).rgb;
  engKeep = vec4(c, 1.0);
  float grain = engHash(uvec2(gl_FragCoord.xy) + uvec2(gMeta.x) * uvec2(37u, 17u)) - 0.5;
  engShow = vec4(c + grain / 255.0, 1.0);
}
