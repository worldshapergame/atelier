layout(location = 0) out vec4 engColour;
layout(location = 1) out float engFar;
void main() { engFar = 1000.0; vec2 uv = gl_FragCoord.xy / engIn.xy; engColour = vec4(uv, 0.5 + 0.5 * sin(gRes.w), 1.0); }
