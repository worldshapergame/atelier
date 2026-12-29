// Atelier, part C: light and colour. docs/12-LIGHT.md says how and why.
//
// Every lamp here is white. Colour comes only from splitting that white: by refraction whose strength depends on the
// wavelength, by waves meeting in a thin film, and by caustics that fold each wavelength at its own place. Light is
// followed at Specter's eight wavelengths, 417.5 437 463.5 500.5 | 542.5 586.5 620 660 nm, as shares of daylight, so eight
// ones are white, and only the end of lightEmit makes red, green and blue of it.
//
// What is `mediump` may be worked out with 16 bits, which phones do twice as fast: the light of each wavelength, never a
// place, a way or an angle. The tests hold a picture drawn with real 16 bits against one drawn with 32.
//
// gLight's layout is that of native/light/light.blood, which fills it.

const mediump vec4 LIGHT_RED_LO = vec4(0.01863, 0.04345, -0.00924, -0.29259);
const mediump vec4 LIGHT_RED_HI = vec4(-0.14964, 0.60742, 0.62056, 0.16141);
const mediump vec4 LIGHT_GREEN_LO = vec4(-0.01591, -0.04339, -0.01728, 0.26792);
const mediump vec4 LIGHT_GREEN_HI = vec4(0.66945, 0.19120, -0.03549, -0.01650);
const mediump vec4 LIGHT_BLUE_LO = vec4(0.11377, 0.34914, 0.55272, 0.11049);
const mediump vec4 LIGHT_BLUE_HI = vec4(-0.08432, -0.03156, -0.00955, -0.00069);
const vec4 LIGHT_WAVE_LO = vec4(0.015049546, 0.014378045, 0.013555955, 0.012553815); // 2 pi / wavelength, per nm
const vec4 LIGHT_WAVE_HI = vec4(0.011581908, 0.010713016, 0.010134170, 0.009519978);
const int LIGHT_LAMPS = 5;

// A ring of light round an axis (or a spot, where its edge is at the axis), for eight wavelengths at once. x: the cosines
// of their ways to the axis; at: the ring's; wide: its width, squared; rough: what an uneven surface adds to that. Where neighbouring
// wavelengths lie further apart than the ring is wide it widens to join them: a rainbow, never eight separate lines.
// However it widens, it dims by as much.
void lightRing(vec4 xlo, vec4 xhi, float at, float wide, float rough, float bright, inout mediump vec4 lo, inout mediump vec4 hi) {
    float apart = (xhi.w - xlo.x) * 0.16;
    mediump float w = wide + rough + apart * apart;
    mediump vec4 a = xlo - at, b = xhi - at;
    a = w / (a * a + w);
    b = w / (b * b + w);
    mediump float g = bright * sqrt(wide / w);
    lo += a * a * g;
    hi += b * b * g;
}

// What a film thinner than light's waves lets through at eight wavelengths, for light swinging both ways: Specter's
// `coated` (optics.slang) for one layer, exact. What it does not let through it gives back. c: the cosine to the normal;
// path: twice the film's thickness times its index, in nm; film: its index; under: the index of what it lies on.
void lightFilm(float c, float path, float film, float under, out mediump vec4 lo, out mediump vec4 hi) {
    float s = 1.0 - c * c;
    float f = sqrt(1.0 - s / (film * film)), u = sqrt(max(1.0 - s / (under * under), 1e-4));
    vec2 first = vec2((c - film * f) / (c + film * f), (film * c - f) / (film * c + f));
    vec2 last = vec2((film * f - under * u) / (film * f + under * u), (under * f - film * u) / (under * f + film * u));
    mediump vec2 aa = first * first, bb = last * last;
    mediump vec2 pass = 0.5 * (1.0 - aa) * (1.0 - bb), whole = 1.0 + aa * bb, swing = 2.0 * first * last;
    mediump vec4 klo = cos(path * f * LIGHT_WAVE_LO), khi = cos(path * f * LIGHT_WAVE_HI);
    lo = pass.x / (whole.x + swing.x * klo) + pass.y / (whole.y + swing.y * klo);
    hi = pass.x / (whole.x + swing.x * khi) + pass.y / (whole.y + swing.y * khi);
}

// Caustics: how densely light arrives at eight wavelengths, through a sheet of clear matter with gentle waves. The sheet
// bends light by its slope, more at shorter wavelengths, so a bundle of rays is squeezed by the determinant of
// (1 - depth * curvature): where that is nought, light folds over itself into a bright line, for each wavelength at a
// place of its own. Exact for the sheet; `bend` lets the fractal's own surface move the bundle, and `more` parts the
// wavelengths further; `deep` is how far behind the sheet the light is looked at. Folding moves light and makes none: gLight[36]
// to [39] hold what brings each wavelength's mean back to one (shorter ones fold more often).
void lightCaustic(vec3 q, vec3 bend, float deep, float more, out mediump vec4 lo, out mediump vec4 hi) {
    vec3 at = q * gLight[18].w + bend;
    float x = dot(at, gLight[18].xyz), y = dot(at, gLight[19].xyz);
    vec4 far = sin(x * gLight[21].wzyx - y * gLight[20].wzyx + gLight[31]);
    vec4 g = gLight[23] * cos(x * gLight[20] + y * gLight[21] + gLight[22] + gLight[19].w * far);
    float xx = dot(g, gLight[24]), xy = dot(g, gLight[25]), yy = dot(g, gLight[26]);
    mediump float trace = xx + yy, both = xx * yy - xy * xy;
    mediump vec4 a = deep + deep * more * (gLight[6] - 1.0), b = deep + deep * more * (gLight[7] - 1.0);
    a = 1.0 - a * (trace - a * both);
    b = 1.0 - b * (trace - b * both);
    mediump float apart = (b.w - a.x) * 0.16, soft = gLight[28].x + apart * apart;
    lo = inversesqrt(a * a + soft);
    hi = inversesqrt(b * b + soft);
}

// Eight wavelengths to red, green and blue: with the balance, pale colours made fuller and full ones left alone, and those a
// screen cannot show drawn in to the most intense it can, at the same brightness.
mediump vec3 lightEmit(mediump vec4 lo, mediump vec4 hi, vec3 balance) {
    mediump vec3 c = vec3(dot(lo, LIGHT_RED_LO) + dot(hi, LIGHT_RED_HI), dot(lo, LIGHT_GREEN_LO) + dot(hi, LIGHT_GREEN_HI),
        dot(lo, LIGHT_BLUE_LO) + dot(hi, LIGHT_BLUE_HI)) * balance;
    mediump float y = max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 0.0), least = min(c.r, min(c.g, c.b)), most = max(c.r, max(c.g, c.b));
    c = y + (c - y) * (1.0 + gLight[32].w * clamp(least / max(most, 1e-5), 0.0, 1.0));
    least = min(c.r, min(c.g, c.b));
    if (least < 0.0) c = y + (c - y) * (y / max(y - least, 1e-5));
    return c * gLight[29].w;
}

// Where in the light a place is. Nearness counts for less than its measure, so patterns keep their size on the screen
// when the fractal is near or far.
vec3 lightPlace(vec3 p, float t) { return p * inversesqrt(t); }

// The light of a place on the surface, when all about it is known. fine: its normal; broad: that of the form it is part
// of, without its detail; open: how free it is to its surroundings, 0 to 1; lit: how freely the first lamp shines on it;
// rough: how much its normal varies inside the pixel. Colours follow the broad form and brightness the fine one: were both
// to follow the detail, a thousand small colours would lie side by side, and that is grey.
vec3 lightSurface(vec3 q, vec3 fine, vec3 broad, vec3 rd, float open, float lit, float rough) {
    vec3 n = normalize(mix(broad, fine, gLight[3].z)), m = normalize(mix(broad, fine, gLight[3].w));
    float c = clamp(-dot(rd, n), 0.03, 1.0);

    // the film: thicker below, as soap runs down, in the hollows, and in slow swells
    vec4 swell = sin(q.x * vec4(2.3, -1.2, 3.6, 0.7) + q.y * vec4(1.6, 2.9, -1.0, -2.4) + q.z * vec4(-0.9, 1.9, 1.4, 3.2)
        + gLight[31]);
    float film = gLight[0].x + gLight[0].y * (swell.x + swell.y * swell.z) + gLight[0].z * dot(n, gLight[2].xyz)
        + gLight[0].w * (1.0 - open);
    mediump vec4 passLo, passHi;
    lightFilm(c, film, gLight[3].x, gLight[3].y, passLo, passHi);

    // the ways: back from the face, and for each wavelength into the matter and back from its far side
    vec3 back = rd - 2.0 * dot(rd, m) * m;
    float s = 1.0 - c * c;
    vec4 inLo = c * gLight[4] - sqrt(1.0 - s * gLight[4] * gLight[4]);
    vec4 inHi = c * gLight[5] - sqrt(1.0 - s * gLight[5] * gLight[5]);
    vec3 facet = gLight[30].xyz;
    float rf = dot(rd, facet) * 2.0 * gLight[30].w, nf = dot(n, facet) * 2.0 * gLight[30].w;
    mediump vec4 deepLo = vec4(0.0), deepHi = vec4(0.0);
    float shine = 0.0, unevenN = rough * 0.12, unevenM = rough * gLight[3].w * gLight[3].w;
    for (int k = 0; k < LIGHT_LAMPS; k++) {
        vec4 lamp = gLight[8 + k], look = gLight[13 + k];
        float f = dot(facet, lamp.xyz), r = dot(rd, lamp.xyz) - rf * f, a = dot(n, lamp.xyz) - nf * f;
        lightRing(gLight[4] * r + inLo * a, gLight[5] * r + inHi * a, lamp.w, look.x, unevenN, look.z,
            deepLo, deepHi);
        float d = dot(back, lamp.xyz) - lamp.w, w = look.x + unevenM;
        d = w / (d * d + w);
        shine += look.y * d * d * sqrt(look.x / w);
    }
    shine = (shine + gLight[27].w * 0.04 * (0.6 + 0.4 * back.y)) * open;

    // what lights the matter from outside: the first lamp, gathered into caustics, and a little from all round
    mediump vec4 fallLo, fallHi;
    lightCaustic(q, n * gLight[27].w, 1.0, 1.0, fallLo, fallHi);
    fallLo *= gLight[36];
    fallHi *= gLight[37];
    mediump float key = max(dot(fine, gLight[27].xyz) * 0.75 + 0.25, 0.0) * lit * gLight[2].w;
    mediump float round = gLight[28].z * open * (0.7 + 0.3 * fine.y);
    fallLo = fallLo * key + round;
    fallHi = fallHi * key + round;

    // the matter gives light back in the colours of a crystal's layers: narrow, and turning with the angle
    float layers = gLight[1].x + gLight[1].y * (swell.w + swell.z * swell.x) + gLight[1].z * c + gLight[1].w * open;
    mediump vec4 bodyLo = gLight[32].x + gLight[32].y / (1.0 + gLight[32].z * (1.0 - cos(layers * LIGHT_WAVE_LO)));
    mediump vec4 bodyHi = gLight[32].x + gLight[32].y / (1.0 + gLight[32].z * (1.0 - cos(layers * LIGHT_WAVE_HI)));

    mediump float inside = open * 0.6 + 0.4, mirrored = shine;
    mediump vec4 lo = passLo * passLo * bodyLo * fallLo + passLo * deepLo * (inside * (0.25 + bodyLo)) + (1.0 - passLo) * mirrored;
    mediump vec4 hi = passHi * passHi * bodyHi * fallHi + passHi * deepHi * (inside * (0.25 + bodyHi)) + (1.0 - passHi) * mirrored;
    return lightEmit(lo, hi, gLight[29].rgb);
}

// Where there is no surface: a dim mist in which the lamps draw their rainbows. It is neutral by itself, so it takes no
// part in the balance: what holds back a colour of the surfaces would only tint it.
vec3 shadeBackground(vec3 rd) {
    mediump vec4 lo = vec4(gLight[33].z * (0.7 + 0.3 * rd.y)), hi = lo;
    for (int k = 0; k < 2; k++) {
        float x = dot(rd, gLight[8 + k].xyz);
        // each wavelength's ring has its own size
        lightRing(x + gLight[34].x * gLight[6], x + gLight[34].x * gLight[7], gLight[34].y - 0.2 * float(k), gLight[33].x, 0.0, gLight[33].y,
            lo, hi);
    }
    mediump vec4 a, b;
    lightCaustic(rd * 1.2, vec3(0.0), gLight[28].y, gLight[34].w, a, b);
    // only the bright lines: between them, where longer wavelengths are a little ahead, the mist would be brown
    a = max(a - gLight[28].w, 0.0) * gLight[38];
    b = max(b - gLight[28].w, 0.0) * gLight[39];
    return lightEmit(lo * (0.3 + a), hi * (0.3 + b), vec3(1.0));
}

vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot) {
    float t = max(length(p), 1e-4);
    // Two looks at the fractal around this place, with thick and therefore cheap rays: how open it is here and which way the
    // broad form faces (that takes four places, the corners of a tetrahedron), and how freely the first lamp shines on it.
    // Four pixels that lie in a square share what they find: each takes one corner, and one distance towards the lamp.
    float near = gLight[35].x * t, far = gLight[35].y * t, reach = 0.7 * near;
    vec2 even = 1.0 - 2.0 * vec2(ivec2(gl_FragCoord.xy) & 1);
    vec3 nx = dFdxFine(n), ny = dFdyFine(n), mean = n + 0.5 * even.x * nx;
    mean = normalize(mean + 0.5 * even.y * dFdyFine(mean));
    vec3 corner = vec3(even, even.x * even.y);
    // (seen from a little towards the eye: from along the normal, neighbours on rough ground would look from anywhere)
    vec3 from = normalize(mean * 0.35 - rd);
    vec4 found = vec4(mapFractal(p + from * near + corner * reach, 0.7 * near), 1.0, t, 0.0);
    if (gLight[35].z > 0.0) {
        float away = far * (1.1 + 0.5 * even.x + 0.25 * even.y);
        found.y = smoothstep(0.02, 0.7, mapFractal(p + normalize(gLight[27].xyz + from * 0.6) * away, 0.4 * away) / away);
    }
    found.w = found.x + 0.37 * found.y + 0.73 * t;
    vec4 besides = found + even.x * dFdxFine(found), below = found + even.y * dFdyFine(found), across = besides + even.y * dFdyFine(besides);
    // At an edge of the fractal a neighbour may be somewhere else, or may never have looked and hold any number at all. The
    // sum in w gives that away; then this pixel looks everywhere by itself.
    vec3 when = vec3(besides.z, below.z, across.z);
    vec3 wrong = abs(vec3(besides.x, below.x, across.x) + 0.37 * vec3(besides.y, below.y, across.y) + 0.73 * when - vec3(besides.w, below.w, across.w));
    vec4 d;
    float lit;
    if (all(lessThan(wrong, vec3(1e-4 * t))) && all(lessThan(abs(when - t), vec3(0.5 * near)))) {
        d = vec4(found.x, besides.x, below.x, across.x);
        lit = 0.25 * (found.y + besides.y + below.y + across.y);
    } else {
        vec3 m = p + normalize(n * 0.35 - rd) * near;
        d = vec4(mapFractal(m + corner * reach, 0.7 * near), mapFractal(m + corner * vec3(-reach, reach, -reach), 0.7 * near),
            mapFractal(m + corner * vec3(reach, -reach, -reach), 0.7 * near), mapFractal(m + corner * vec3(-reach, -reach, reach), 0.7 * near));
        lit = gLight[35].z > 0.0
            ? smoothstep(0.02, 0.7, mapFractal(p + normalize(gLight[27].xyz + normalize(n * 0.35 - rd) * 0.6) * far, 0.4 * far) / far) : 1.0;
    }
    lit = mix(1.0, lit, gLight[35].z);
    float open = clamp((d.x + d.y + d.z + d.w) * 0.25 / near, 0.0, 1.0);
    vec3 broad = normalize(corner * vec3(d.x - d.y + d.z - d.w, d.x + d.y - d.z - d.w, d.x - d.y - d.z + d.w) - rd * near * 0.1);
    // (what is seen of rough ground seen flat are the sides that face the eye)
    broad = normalize(broad - rd * max(dot(broad, rd) + 0.25, 0.0));
    // a normal that turns inside the pixel spreads what it mirrors (Tokuyoshi and Kaplanyan 2019), so detail does not sparkle
    float turn = 0.25 * (dot(nx, nx) + dot(ny, ny)) * gLight[35].w;
    turn = turn < 1.0 ? turn : 1.0; // (whatever a neighbour that never looked holds)
    float rough = min(turn, 0.3);
    // and where it turns so fast that a pixel holds many ways, stands on edge in a form that does not (the side of a groove,
    // of which a pixel shows little), or is far from the way of the form, it is one of many: their mean is the broad form's
    float side = 1.0 - smoothstep(0.0, 0.35, -dot(n, rd)), off = 1.0 - dot(n, broad);
    vec3 fine = normalize(mix(n, broad, min(max(max(turn * 2.0, side), off), 0.85)));
    vec3 c = lightSurface(lightPlace(p, t), fine, broad, rd, open, lit, rough);
    // far away it goes over into the mist
    float haze = 1.0 - exp(-gLight[34].z * max(t - gLight[33].w, 0.0));
    return haze > 0.004 ? mix(c, shadeBackground(rd), haze) : c;
}
