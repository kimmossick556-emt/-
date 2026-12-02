// Shared GLSL: noise, the ember colour ramp, and scene-depth helpers for soft / occluded FX.
export const NOISE = /* glsl */`
float h11(float p){ p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float h21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 h22(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float h31(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(h21(i), h21(i + vec2(1, 0)), u.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), u.x), u.y); }
float vnoise3(vec3 p){ vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h31(i), h31(i + vec3(1, 0, 0)), u.x), mix(h31(i + vec3(0, 1, 0)), h31(i + vec3(1, 1, 0)), u.x), u.y),
             mix(mix(h31(i + vec3(0, 0, 1)), h31(i + vec3(1, 0, 1)), u.x), mix(h31(i + vec3(0, 1, 1)), h31(i + vec3(1, 1, 1)), u.x), u.y), u.z); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++){ s += a * vnoise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; } return s / 0.9375; }
float fbm3(vec3 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++){ s += a * vnoise3(p); p = p * 2.02 + vec3(1.7, 9.2, 4.1); a *= 0.5; } return s / 0.9375; }
// cellular distance to the nearest cell edge (cracks)
float crack(vec2 p){ vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++){ vec2 g = vec2(float(x), float(y)); vec2 o = h22(i + g); float d = length(g + o - f);
    if (d < d1){ d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return d2 - d1; }
// one ember palette for everything: soot -> deep red -> orange -> amber -> white-hot (HDR above 1)
vec3 fireRamp(float h){
  h = max(h, 0.0);
  vec3 c = mix(vec3(0.0), vec3(0.30, 0.012, 0.004), smoothstep(0.0, 0.22, h));
  c = mix(c, vec3(1.0, 0.085, 0.012), smoothstep(0.18, 0.48, h));
  c = mix(c, vec3(1.9, 0.52, 0.07), smoothstep(0.42, 0.74, h));
  c = mix(c, vec3(3.2, 1.75, 0.62), smoothstep(0.70, 1.0, h));
  c = mix(c, vec3(5.0, 4.2, 3.0), smoothstep(0.98, 1.5, h));
  return c;
}
`;

// Scene depth from the opaque pass: FX are drawn without a depth buffer and test/fade against this themselves.
export const DEPTH = /* glsl */`
uniform sampler2D uDepth; uniform vec2 uRes; uniform vec2 uNearFar;
float sceneDist(){ float d = texture2D(uDepth, gl_FragCoord.xy / uRes).r;
  return (uNearFar.x * uNearFar.y) / (uNearFar.y - d * (uNearFar.y - uNearFar.x)); }
// 0 when behind opaque geometry, easing to 1 over 'soft' world units in front of it
float softFade(float fragDist, float soft){ return clamp((sceneDist() - fragDist) / soft, 0.0, 1.0); }
float hardVis(float fragDist, float bias){ return step(fragDist - bias, sceneDist()); }
`;
