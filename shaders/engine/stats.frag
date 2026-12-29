// Part A: how bright and colourful it is around each calculated pixel, and how much that differs. The last step uses it to notice old colours.
layout(location = 0) out vec4 engM;
layout(location = 1) out vec4 engS;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy), most = ivec2(engIn.xy) - 1;
  vec3 a = vec3(0.0), b = vec3(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = texelFetch(engInner, clamp(p + ivec2(x, y), ivec2(0), most), 0).rgb;
    a += c; b += c * c;
  }
  a /= 9.0; b /= 9.0;
  engM = vec4(a, 1.0);
  engS = vec4(sqrt(max(b - a * a, vec3(0.0))) * 2.0, 1.0);
}
