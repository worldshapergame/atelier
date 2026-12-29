#version 460
precision highp float;
precision highp int;
// A stand-in for A's preamble and main, by the conventions in docs/DESIGN.md. Only for the light's own tests.
layout(location = 0) out vec4 engOut;
layout(set = 0, binding = 0) uniform Globals {
    vec4 gRes;
    vec4 gMeta;
    vec4 gSense[24];
    vec4 gFractal[48];
    vec4 gLight[40];
};
layout(set = 0, binding = 1) uniform sampler2D gPrev;
float mapFractal(vec3 p, float foot);
vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot);
vec3 shadeBackground(vec3 rd);
