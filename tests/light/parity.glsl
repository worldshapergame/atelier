// Asks the shader for the light of 128 x 8 places. Each has six rows: what it was asked, and what it answered.
float mapFractal(vec3 p, float foot) { return 1.0; }
vec3 lightSurface(vec3 q, vec3 fine, vec3 broad, vec3 rd, float open, float lit, float rough);
vec3 any(float n) { return fract(n * vec3(0.7548777, 0.5698403, 0.4301597) + vec3(0.31, 0.62, 0.17)); }
void main() {
    int row = int(gl_FragCoord.y);
    float n = floor(gl_FragCoord.x) + 128.0 * float(row / 6);
    vec3 a = any(n), b = any(n * 1.37 + 5.0), c = any(n * 2.11 + 11.0);
    vec3 rd = normalize(vec3((a.xy - 0.5) * vec2(0.55, 1.2), 1.0)), q = rd * (0.9 + a.z);
    vec3 broad = normalize(vec3(b.xy * 2.0 - 1.0, 0.0) - rd), fine = normalize(broad + 0.6 * (vec3(b.z, c.xy) - 0.5));
    vec3 told = vec3(0.3 + 0.7 * c.x, c.y, 0.3 * c.z * c.z);
    row %= 6;
    if (row == 0) engOut = vec4(q, told.x);
    else if (row == 1) engOut = vec4(fine, told.y);
    else if (row == 2) engOut = vec4(broad, told.z);
    else if (row == 3) engOut = vec4(rd, 0.0);
    else if (row == 4) engOut = vec4(lightSurface(q, fine, broad, rd, told.x, told.y, told.z), 1.0);
    else engOut = vec4(shadeBackground(rd), 1.0);
}
