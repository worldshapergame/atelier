float engShaped(float x) { return x <= 0.0031308 ? 12.92 * x : 1.055 * pow(x, 1.0 / 2.4) - 0.055; }
void main() {
    vec2 at = gl_FragCoord.xy - 0.5 * gRes.xy;
    vec3 rd = normalize(vec3(at.x * gRes.z, -at.y * gRes.z, 1.0));
    float t = 0.0;
    bool hit = false;
    for (int i = 0; i < int(gMeta.y) && t < 40.0; i++) {
        float foot = max(t * gRes.z, 1e-5), d = mapFractal(rd * t, foot);
        if (d < 0.5 * foot) { hit = true; break; }
        t += d;
    }
    vec3 c;
    if (hit) {
        vec3 p = rd * t;
        float foot = t * gRes.z;
        vec2 e = vec2(1.0, -1.0) * 0.7 * foot;
        vec3 n = normalize(e.xyy * mapFractal(p + e.xyy, foot) + e.yyx * mapFractal(p + e.yyx, foot)
            + e.yxy * mapFractal(p + e.yxy, foot) + e.xxx * mapFractal(p + e.xxx, foot));
        c = shadeSurface(p, n, rd, foot);
    } else c = shadeBackground(rd);
    // a filmic curve without a tint (Narkowicz 2015)
    c = clamp((c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0);
    c = vec3(engShaped(c.r), engShaped(c.g), engShaped(c.b));
    if (gMeta.x > 0.5) c = mix(c, textureLod(gPrev, gl_FragCoord.xy / gRes.xy, 0.0).rgb, gFractal[47].w);
    engOut = vec4(c, 1.0);
}
