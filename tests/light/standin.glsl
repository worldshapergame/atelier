// Five plain fractals to try the light on, blended one into the next. B's real generator replaces all of this.
// gFractal[0..2]: turning (rows), w: where the eye is; [3]: scale, family a, family b, blend; [4], [5]: shapes.
float standBulb(vec3 p, float foot, vec4 s) {
    vec3 z = p; float dr = 1.0, r = length(z);
    if (r > 1.6) return r - 1.25;
    float power = 6.0 + 2.0 * s.x;
    for (int i = 0; i < 9 && r < 2.0; i++) {
        float a = acos(clamp(z.z / r, -1.0, 1.0)) * power + s.y, b = atan(z.y, z.x) * power, k = pow(r, power - 1.0);
        dr = k * power * dr + 1.0;
        z = k * r * vec3(sin(a) * cos(b), sin(b) * sin(a), cos(a)) + p;
        r = length(z);
        if (0.5 / dr < foot) break;
    }
    return 0.5 * log(max(r, 1e-6)) * r / dr;
}
float standBox(vec3 p, float foot, vec4 s) {
    vec3 z = p * 4.0; vec3 c = z; float dr = 4.0, k = -1.7 - 0.5 * s.x;
    for (int i = 0; i < 14; i++) {
        z = clamp(z, -1.0, 1.0) * 2.0 - z;
        float r = dot(z, z), f = r < 0.25 ? 4.0 : r < 1.0 ? 1.0 / r : 1.0;
        z = z * f * k + c;
        dr = dr * f * abs(k) + 4.0;
        if (1.5 / dr < foot) break;
    }
    return (length(z) - 1.5) / dr;
}
float standFolds(vec3 p, float foot, vec4 s) {
    float size = 1.0, k = 2.0 + 0.35 * s.x;
    float a = 0.35 * s.y, b = 0.3 * s.z;
    mat2 ra = mat2(cos(a), -sin(a), sin(a), cos(a)), rb = mat2(cos(b), -sin(b), sin(b), cos(b));
    for (int i = 0; i < 14; i++) {
        p = abs(p);
        if (p.x < p.y) p.xy = p.yx;
        if (p.x < p.z) p.xz = p.zx;
        if (p.y < p.z) p.yz = p.zy;
        p.xy = ra * p.xy; p.yz = rb * p.yz;
        p = p * k - vec3(1.0, 0.75, 0.45) * (k - 1.0);
        size *= k;
        if (0.6 / size < foot) break;
    }
    return (length(p) - 0.62) / size;
}
float standSpheres(vec3 p, float foot, vec4 s) {
    float size = 1.0; vec3 box = vec3(0.92, 1.0 + 0.1 * s.x, 0.86);
    p = p * 1.2 + vec3(0.0, 0.0, 0.35);
    for (int i = 0; i < 11; i++) {
        p = 2.0 * clamp(p, -box, box) - p;
        float k = max((0.98 + 0.12 * s.y) / dot(p, p), 0.85);
        p *= k; size *= k;
        if (0.5 / size < foot) break;
    }
    return max(0.5 * abs(p.z + 0.12 * s.z) / size, 0.0) / 1.2 - 0.0008;
}
float standWeave(vec3 p, float foot, vec4 s) {
    float d = 1e9, size = 3.0; vec3 q = p * 3.0;
    d = abs(dot(sin(q), cos(q.yzx))) * 0.55 - 0.18;
    d /= 3.0;
    for (int i = 0; i < 6; i++) {
        size *= 2.4;
        if (0.3 / size < foot) break;
        q = q.yzx * 2.4 + s.xyz;
        float e = (abs(dot(sin(q), cos(q.yzx))) * 0.55 - 0.16) / size;
        d = max(d, -e - 0.08 / size) ;
    }
    return max(d, length(p) - 1.5) * 0.7;
}
float standOne(int family, vec3 p, float foot, vec4 s) {
    if (family == 0) return standBulb(p, foot, s);
    if (family == 1) return standBox(p, foot, s);
    if (family == 2) return standFolds(p, foot, s);
    if (family == 3) return standSpheres(p, foot, s);
    return standWeave(p, foot, s);
}
float mapFractal(vec3 p, float foot) {
    float k = gFractal[3].x;
    vec3 q = vec3(dot(gFractal[0].xyz, p), dot(gFractal[1].xyz, p), dot(gFractal[2].xyz, p)) * k
        + vec3(gFractal[0].w, gFractal[1].w, gFractal[2].w);
    int a = int(gFractal[3].y), b = int(gFractal[3].z);
    float w = gFractal[3].w, d = 0.0;
    if (w < 0.999) d += (1.0 - w) * standOne(a, q, foot * k, gFractal[4]);
    if (w > 0.001) d += w * standOne(b, q, foot * k, gFractal[5]);
    return max(d / k, 0.25 * foot);
}
