// Part A: how far each part of the picture moved since the picture before (in parts of the picture). Starts from the last answer and improves it once.
layout(location = 0) out vec2 engV;
void main() {
  vec2 px = 1.0 / engGuide.xy, uv = gl_FragCoord.xy / engGuide.zw, cell = 1.0 / engGuide.zw;
  if (engTime.y > 0.5) { engV = vec2(0.0); return; }
  vec2 v = texture(engFlowPrev, uv).xy * 0.4;
  v += 0.15 * (texture(engFlowPrev, uv + vec2(cell.x, 0)).xy + texture(engFlowPrev, uv - vec2(cell.x, 0)).xy + texture(engFlowPrev, uv + vec2(0, cell.y)).xy + texture(engFlowPrev, uv - vec2(0, cell.y)).xy);
  float xx = 0.0, xy = 0.0, yy = 0.0, xe = 0.0, ye = 0.0;
  for (int j = -4; j <= 4; j++) for (int i = -4; i <= 4; i++) {
    vec2 a = uv + vec2(i, j) * px, b = a - v;
    float w = exp(-0.09 * float(i * i + j * j));
    float l = texture(engGuidePrev, b - vec2(px.x, 0)).r, r = texture(engGuidePrev, b + vec2(px.x, 0)).r;
    float u = texture(engGuidePrev, b - vec2(0, px.y)).r, d = texture(engGuidePrev, b + vec2(0, px.y)).r;
    float gx = 0.5 * (r - l), gy = 0.5 * (d - u), e = texture(engGuideNow, a).r - texture(engGuidePrev, b).r;
    xx += w * gx * gx; xy += w * gx * gy; yy += w * gy * gy; xe += w * gx * e; ye += w * gy * e;
  }
  float soft = 0.002;                                   // where nothing can be seen, believe the neighbours
  xx += soft; yy += soft;
  float det = xx * yy - xy * xy;
  vec2 dv = -vec2(yy * xe - xy * ye, xx * ye - xy * xe) / det;      // in pixels of the grey picture
  float l = length(dv);
  dv *= min(1.0, 1.5 / max(l, 1e-6));
  engV = v + dv * px;
}
