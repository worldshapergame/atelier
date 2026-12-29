layout(location = 0) out vec4 engColour;
void main() { vec2 uv = gl_FragCoord.xy / engIn.xy; engColour = vec4(uv, 0.5 + 0.5 * sin(gRes.w), 1.0); }
