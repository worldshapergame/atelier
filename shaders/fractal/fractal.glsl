// Part B: the fractal machine. One formula, made of numbers: which fractal it is, how it morphs and where we stand in
// it is all in gFractal, written by native/fractal for each picture. Nothing here knows the name of a fractal.
//
// Each level folds space and makes it larger. The operations of a level, in this order:
//   box fold (each side by itself, so it is also a mirror) - one plane mirror - one special operation - sphere fold -
//   turn, scale and shift.
// Every operation has numbers at which it does nothing. So one fractal slides into another without a cut.
//
// gFractal:
//   [0..2]  from the world to the fractal: rows of the turn and scale, w the shift
//   [3]     x: world size of 1, with the safety factor. y: most levels, the part behind the point is how much of the last one counts. z: the level that is changing now. w: special kinds
//   [4]     the smallest stone: xyz half sides of its box, w its roundness
//   [5]     x: radius of the whole. y: the square of the radius where a place has got away. z: how much it grows like a power. w: pixels of the finest detail
//   [6]     long slow waves through all of space: xyz how strong, w how many
//   [7]     xyz where these waves are, w: radius of the free room around the eye
//   [8 + 8k] level kinds k: 0, 1 before the changing level, 2, 3 after it, 4 the changing level itself
//     +0 plane mirror: xyz direction * sqrt(2), w place * sqrt(2)
//     +1 xyz box fold, low side.  w: how much of the starting place is added
//     +2 xyz box fold, high side. w: free
//     +3 x: square of the sphere's radius, y: least, z: most it makes larger. w: scale
//     +4 numbers of the special operation
//     +5..7 rows of turn * scale, w the shift

#ifdef FRAC_COUNT
int fracLevels = 0;       // how many levels were worked out, for the test bench
#endif

// A wave like a sine, of length 1 and height 1, but without one. Its slope is never above 8.
vec3 fracWave(vec3 u) {
    u -= floor(u) + 0.5;
    return u * (8.0 - 16.0 * abs(u));
}

// The special operations. Each keeps `dr`, how much larger things have become, above the truth.
void fracSpecial(int kind, vec4 a, inout vec3 p, inout float dr) {
    if (kind < 4) {
        if (kind == 1) {                                  // square around the axis a: quadratic sets. a.w: how much of it
            float g = sqrt(dot(a.xyz, a.xyz)), r2 = dot(p, p);
            vec3 q = 2.0 * dot(a.xyz, p) * p - r2 * a.xyz;
            dr *= mix(1.0, 2.0 * g * sqrt(r2), a.w);
            p = mix(p, q, a.w);
        } else if (kind == 2) {                           // both angles twice, the radius squared: bulbs
            float c2 = dot(p.xy, p.xy) + 1e-12, c = sqrt(c2), r = sqrt(c2 + p.z * p.z), k = 1.0 - p.z * p.z / c2;
            vec3 q = a.x * vec3((p.x * p.x - p.y * p.y) * k, 2.0 * p.x * p.y * k, 2.0 * p.z * c);
            dr *= mix(1.0, 2.0 * a.x * r, a.w);
            p = mix(p, q, a.w);
        } else {                                          // endless mirrored rooms, a.xyz half their size, a.w: how much each starts anew
            vec3 u = p + a.xyz, l = 4.0 * a.xyz;
            u -= l * floor(u / l);
            p = a.xyz - abs(u - 2.0 * a.xyz);
        }
    } else {
        if (kind == 4) {                                  // waves
            p += a.xyz * fracWave(p.yzx * a.w);
            dr *= 1.0 + 8.0 * a.w * max(max(abs(a.x), abs(a.y)), abs(a.z));
        } else if (kind == 5) {                           // a fold in a pipe along z
            float k = clamp(a.x / max(dot(p.xy, p.xy), 1e-12), a.y, a.z);
            p.xy *= k;
            dr *= max(k, 1.0);
        } else {                                          // one more plane mirror
            p -= min(dot(p, a.xyz) + a.w, 0.0) * a.xyz;
        }
    }
}

// The smallest stone around the middle of a level. Also inside it the distance has a slope, so every place has a normal.
float fracStone(vec3 p) {
    p = abs(p) - gFractal[4].xyz;
    return length(max(p, 0.0)) + min(max(p.x, max(p.y, p.z)), 0.0) - gFractal[4].w;
}

// How far it is from pw to the fractal, at least. foot: the size of a pixel there.
float mapFractal(vec3 pw, float foot) {
    vec4 h = vec4(pw, 1.0);
    vec3 p = vec3(dot(gFractal[0], h), dot(gFractal[1], h), dot(gFractal[2], h));
    vec4 g3 = gFractal[3], g5 = gFractal[5], g6 = gFractal[6];
    p += g6.xyz * fracWave(p.yzx * g6.w + gFractal[7].xyz);
    int most = int(ceil(g3.y)), now = int(g3.z), kinds = int(g3.w);
    float enough = g5.w * g3.x / foot;                    // with this much magnification, what is left is smaller than a pixel
    vec3 p0 = p, was = p;
    float dr = 1.0, r2 = dot(p, p), drWas = 1.0, dr0 = 1.0, bend = 0.0, bendWas = 0.0;
    bool thrown = false, room = false;                    // a room threw it far out for a moment. The next one brings it back, so nothing can be said there
    for (int i = 0; i < most; i++) {
#ifdef FRAC_COUNT
        fracLevels++;
#endif
        int k = i == now ? 4 : (i < now ? 0 : 2) + (i & 1), o = 8 + 8 * k;
        was = p;
        thrown = room && r2 > 9.0;
        drWas = dr;
        bendWas = bend;
        vec4 lo = gFractal[o + 1], ball = gFractal[o + 3], m = gFractal[o];
        p = 2.0 * clamp(p, lo.xyz, gFractal[o + 2].xyz) - p;
        p -= min(dot(p, m.xyz) + m.w, 0.0) * m.xyz;
        int kind = (kinds >> (3 * k)) & 7;
        if (kind != 0) fracSpecial(kind, gFractal[o + 4], p, dr);
        float q2 = max(dot(p, p), 1e-12), s = clamp(ball.x / q2, ball.y, ball.z);
        if (s > ball.y && s < ball.z) bend += 0.2 * dr * inversesqrt(q2);       // turned inside out: what is far gets nearer than `dr` tells. 1/d = s/D + 1/r is always true. A fifth of it is nearly always enough
        vec4 q = vec4(p * s, 1.0);
        p = vec3(dot(gFractal[o + 5], q), dot(gFractal[o + 6], q), dot(gFractal[o + 7], q)) + lo.w * p0;
        dr = dr * s * ball.w + lo.w * dr0;
        if (kind == 3) {                                  // each room is a world of its own: what comes after starts here
            float w = gFractal[o + 4].w;
            p0 = mix(p0, p, w);
            dr0 = mix(dr0, dr, w);
        }
        r2 = dot(p, p);
        room = kind == 3;
        if (r2 > g5.y || dr > enough && !(room && r2 > 9.0)) break;
    }
    float d, curl = 1.0 - g5.z;
    if (r2 > g5.y) {                                      // got away: far from everything
        float r = sqrt(r2);
        d = mix(r - g5.x, 0.25 * r * log(r2), g5.z);
        d = max(d / (dr + bend * max(d, 0.0) * curl), 0.6 * foot / g3.x);                 // the border itself is nothing one could hit
    }
    else {
        d = fracStone(p);
        d /= dr + bend * max(d, 0.0) * curl;
        float e = fracStone(was);
        e /= drWas + bendWas * max(e, 0.0) * curl;
        // The last level comes in by degrees, as it grows from smaller than a pixel to a pixel. So no edge shows where neighbours stop at different levels.
        if (dr > enough) d = thrown ? d : mix(e, d, clamp(log2(enough / drWas) / log2(dr / drWas), 0.0, 1.0));
        else d = mix(e, d, g3.y - float(most - 1)) - g5.z * 20.0 / dr;      // no level left. A power that never gets away: this is inside
    }
    d *= g3.x;
    d = max(d, gFractal[7].w - length(pw));
    // Below half a pixel it is a hit. From there on it goes down ever slower to a quarter: no ray stalls, and the slope of the surface stays readable.
    float h2 = 0.5 * foot;
    return d >= h2 ? d : 0.25 * foot + 0.0625 * foot * foot / (0.75 * foot - d);
}
