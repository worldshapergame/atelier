// Part A, before the last step: the sliders of the group "Colour" (part E, shaders/settings/colour.glsl) worked out for a table of colours, once for each
// picture. The last step looks its two million points up in it, instead of working each of them out: that was a third of all it did.
// The table is a cube of red, green and blue, cut into slices that lie side by side in one row. 32 steps on a side; 64 when the sliders make edges.
// What depends on the place and not only on the colour (clarity, dark rim, film grain) stays in the last step.
layout(location = 0) out vec4 engTable;
vec4 engFlat[10];
#define engTune engFlat
precision mediump float;
//COLOURS
precision highp float;
#undef engTune
void main() {
  for (int i = 0; i < 6; i++) engFlat[i] = engTune[i];
  engFlat[5].y = engFlat[5].z = 0.0;
  vec2 p = gl_FragCoord.xy - 0.5;
  float side = engTableSide(), slice = floor(p.x / side);
  vec3 c = vec3(p.x - slice * side, p.y, slice) * (engTableMost() / (side - 1.0));
  engTable = vec4(tuneShown(c, c, vec2(0.5)), 1.0);
}
