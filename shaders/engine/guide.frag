// Part A: a small grey copy of the picture, to see how things move.
layout(location = 0) out float engG;
void main() {
  vec2 q = gl_FragCoord.xy / engGuide.xy * engIn.xy - engJit.xy;
  vec2 step_ = engIn.xy / engGuide.xy * 0.3;
  float s = 0.0;
  for (int i = 0; i < 4; i++) {
    vec2 o = vec2((i & 1) * 2 - 1, (i & 2) - 1) * step_;
    s += engGrey(texture(engInner, clamp(q + o, vec2(0.5), engIn.xy - 0.5) * engIn.zw).rgb);
  }
  engG = s * 0.25;
}
