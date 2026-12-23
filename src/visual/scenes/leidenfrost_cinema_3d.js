// True-3D WebGL2 GLSL ES 3.00 Raymarching + Photorealistic Optical Water + PBR Steel
// Optimized for CPU SwiftShader (zero fbm in mapScene, sky skip, tight bounding early-outs,
// analytic soft shadows, bounded 6-step fbm2 steam, fast analytic refraction).
// Zero UI dashboard boxes, zero CDN, 100% offline + native 1080x1920 CairoLocal overlay.

const VS_SRC = `#version 300 es
in vec2 a_pos;
void main() {
  gl_Position = vec4(a_pos, 0.0, 1.0);
}
`;

const FS_SRC = `#version 300 es
precision highp float;
out vec4 fragColor;

uniform vec2 u_res;
uniform float u_time;
uniform float u_shotTime;
uniform float u_shotDur;
uniform int u_shot;       // 0=split_paradox, 1=chase_track, 2=micro_gap, 3=cutaway_thermal, 4=hero_dance, 5=test_cool, 6=test_hot, 7=loop_crane
uniform vec3 u_ro;
uniform vec3 u_ta;
uniform float u_fov;
uniform float u_roll;
uniform float u_split;
uniform float u_heatGlow;
uniform float u_dropH;
uniform int u_dropCount;
uniform vec4 u_dropPos[5];     // xyz=center, w=rad
uniform vec4 u_dropMeta[5];    // x=squash, y=flatRatio, z=phase, w=id
uniform float u_dropRipple[5];
uniform int u_sphereCount;
uniform vec4 u_spherePos[10];  // xyz=center, w=rad
uniform float u_sphereId[10];
uniform vec4 u_puddle;         // xyz=center, w=effR (<=0 disables)
uniform vec2 u_causticPos;

// ---------- Fast Hash & 2-Octave Noise ----------
float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise2(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm2(vec2 p) {
  float v = 0.62 * noise2(p);
  p = mat2(0.8, 0.6, -0.6, 0.8) * p * 2.05 + vec2(13.1, 7.7);
  v += 0.38 * noise2(p);
  return v;
}

// ---------- Exact Analytical Hit Record ----------
struct Hit {
  float t;
  float tExit;
  vec3 n;
  float id;       // 0=miss, 1=steel, 2=crystal_leidenfrost, 3=boiling_puddle/bubble, 4=splash_drop
  vec3 center;
  vec3 rad;
  float onCap;    // 0=curved, 1=bottom flat cap, 2=z=0 cutaway slice
};

Hit makeMiss() {
  return Hit(1e5, 1e5, vec3(0.0, 1.0, 0.0), 0.0, vec3(0.0), vec3(1.0), 0.0);
}

// Exact analytical disc pan (y=0) + raised beveled forged stainless rim (ZERO marching!)
void hitDiscPan(vec3 ro, vec3 rd, float rInner, float rOuter, float rimH, inout Hit best) {
  // Flat interior cooking plane y = 0.0
  if (abs(rd.y) > 1e-6) {
    float t = -ro.y / rd.y;
    if (t > 0.001 && t < best.t) {
      vec3 p = ro + rd * t;
      if (dot(p.xz, p.xz) <= rInner * rInner) {
        best = Hit(t, t, vec3(0.0, 1.0, 0.0), 1.0, vec3(0.0), vec3(rInner), 0.0);
      }
    }
    // Top annular forged rim lip y = rimH
    float tLip = (rimH - ro.y) / rd.y;
    if (tLip > 0.001 && tLip < best.t) {
      vec3 p = ro + rd * tLip;
      float rr2 = dot(p.xz, p.xz);
      if (rr2 >= rInner * rInner && rr2 <= rOuter * rOuter) {
        best = Hit(tLip, tLip, vec3(0.0, 1.0, 0.0), 1.0, vec3(0.0), vec3(rOuter), 0.0);
      }
    }
  }

  // Inner vertical cylinder wall r = rInner, y in [0.0, rimH]
  float a = dot(rd.xz, rd.xz);
  if (a > 1e-6) {
    float b = dot(ro.xz, rd.xz);
    float cIn = dot(ro.xz, ro.xz) - rInner * rInner;
    float dIn = b * b - a * cIn;
    if (dIn > 0.0) {
      float s = sqrt(dIn);
      float t0 = (-b - s) / a;
      float t1 = (-b + s) / a;
      // Camera inside pan sees far wall t1; outside may hit t0
      float tc = (t0 > 0.001 && (ro.y + rd.y * t0 >= 0.0 && ro.y + rd.y * t0 <= rimH)) ? t0 : t1;
      if (tc > 0.001 && tc < best.t) {
        vec3 p = ro + rd * tc;
        if (p.y >= 0.0 && p.y <= rimH) {
          vec3 nIn = -normalize(vec3(p.x, 0.0, p.z));
          if (dot(nIn, rd) > 0.0) nIn = -nIn;
          best = Hit(tc, tc, nIn, 1.0, vec3(0.0), vec3(rInner), 0.0);
        }
      }
    }
    // Outer forged pan skirt r = rOuter, y in [-0.30, rimH]
    float cOut = dot(ro.xz, ro.xz) - rOuter * rOuter;
    float dOut = b * b - a * cOut;
    if (dOut > 0.0) {
      float s = sqrt(dOut);
      float t0 = (-b - s) / a;
      if (t0 > 0.001 && t0 < best.t) {
        vec3 p = ro + rd * t0;
        if (p.y >= -0.30 && p.y <= rimH) {
          best = Hit(t0, t0, normalize(vec3(p.x, 0.0, p.z)), 1.0, vec3(0.0), vec3(rOuter), 0.0);
        }
      }
    }
  }
}

// Exact analytical AABB slab for Shot 3 thermal cutaway
void hitBoxSlab(vec3 ro, vec3 rd, vec3 bMin, vec3 bMax, float id, inout Hit best) {
  vec3 safeRd = vec3(
    abs(rd.x) < 1e-6 ? 1e-6 : rd.x,
    abs(rd.y) < 1e-6 ? 1e-6 : rd.y,
    abs(rd.z) < 1e-6 ? 1e-6 : rd.z
  );
  vec3 invD = 1.0 / safeRd;
  vec3 t1 = (bMin - ro) * invD;
  vec3 t2 = (bMax - ro) * invD;
  vec3 tMinV = min(t1, t2);
  vec3 tMaxV = max(t1, t2);
  float tNear = max(max(tMinV.x, tMinV.y), tMinV.z);
  float tFar = min(min(tMaxV.x, tMaxV.y), tMaxV.z);
  if (tFar > max(tNear, 0.001) && tNear > 0.001 && tNear < best.t) {
    vec3 n;
    if (tNear == tMinV.x) n = vec3(rd.x > 0.0 ? -1.0 : 1.0, 0.0, 0.0);
    else if (tNear == tMinV.y) n = vec3(0.0, rd.y > 0.0 ? -1.0 : 1.0, 0.0);
    else n = vec3(0.0, 0.0, rd.z > 0.0 ? -1.0 : 1.0);
    best = Hit(tNear, tFar, n, id, (bMin + bMax) * 0.5, (bMax - bMin) * 0.5, 0.0);
  }
}

// Exact analytical oblate Leidenfrost droplet with interval CSG (y>=yMin flat cushion, optional z<=0 cutaway)
void hitDroplet(
  vec3 ro, vec3 rd, vec3 center, float rad, float squash,
  float flatRatio, float phase, float rippleAmp, bool clipZ0,
  float id, inout Hit best
) {
  float sy = max(0.54, 1.0 - squash * 0.28);
  float sxz = 1.0 / sqrt(sy);
  vec3 rVec = vec3(rad * sxz, rad * sy * 0.78, rad * sxz);

  vec3 oc = (ro - center) / rVec;
  vec3 rdS = rd / rVec;
  float a = dot(rdS, rdS);
  float b = dot(oc, rdS);
  float c = dot(oc, oc) - 1.0;
  float disc = b * b - a * c;
  if (disc <= 0.0) return;

  float sq = sqrt(disc);
  float tEnter = (-b - sq) / a;
  float tExit = (-b + sq) / a;
  if (tExit <= 0.001 || tEnter >= best.t) return;

  float yMin = center.y - rVec.y * flatRatio;
  float enterCap = 0.0;

  if (abs(rd.y) > 1e-6) {
    float ty = (yMin - ro.y) / rd.y;
    if (rd.y > 0.0) {
      if (ty > tEnter) { tEnter = ty; enterCap = 1.0; }
    } else {
      if (ty < tExit) { tExit = ty; }
    }
  } else if (ro.y < yMin) {
    return;
  }

  if (clipZ0) {
    if (abs(rd.z) > 1e-6) {
      float tz = -ro.z / rd.z;
      if (rd.z < 0.0) {
        if (tz > tEnter) { tEnter = tz; enterCap = 2.0; }
      } else {
        if (tz < tExit) { tExit = tz; }
      }
    } else if (ro.z > 0.0) {
      return;
    }
  }

  if (tEnter >= tExit || tEnter <= 0.001 || tEnter >= best.t) return;

  vec3 p = ro + rd * tEnter;
  vec3 n;
  if (enterCap > 1.5) {
    n = vec3(0.0, 0.0, 1.0);
  } else if (enterCap > 0.5) {
    n = vec3(0.0, -1.0, 0.0);
  } else {
    n = normalize((p - center) / (rVec * rVec));
    // Soft meniscus curl near flat Leidenfrost bottom cushion
    if (flatRatio < 0.85) {
      float seamT = 1.0 - smoothstep(0.0, rad * 0.14, p.y - yMin);
      if (seamT > 0.0) {
        n = normalize(mix(n, normalize(vec3(n.x, -0.58, n.z)), seamT * 0.48));
      }
    }
    if (rippleAmp > 0.0) {
      vec3 q = p - center;
      float rr = length(q.xz);
      float ang = atan(q.z, q.x);
      float ph1 = rr * 12.0 - u_time * 8.0 + phase;
      float ph2 = q.x * 10.0 + q.z * 8.0 + u_time * 5.0 + phase;
      vec2 grad = (q.xz / max(rr, 0.05)) * cos(ph1) * 0.55 - vec2(sin(ph2), 0.8 * sin(ph2)) * 0.35;
      if (id < 2.5) {
        // Leidenfrost polygonal star-mode capillary oscillation (n=4 lobes)
        float starPhase = 4.0 * ang + u_time * 7.2 + phase;
        float starEnv = smoothstep(0.10, 0.65, rr / max(0.08, rad));
        vec2 tang = vec2(-q.z, q.x) / max(rr, 0.05);
        grad += tang * cos(starPhase) * 0.42 * starEnv;
      }
      n = normalize(n + vec3(grad.x, 0.0, grad.y) * rippleAmp);
    }
  }
  best = Hit(tEnter, tExit, n, id, center, rVec, enterCap);
}

// Exact analytical sphere intersection for bubbles and splash droplets
void hitSphere(vec3 ro, vec3 rd, vec3 center, float rad, float id, inout Hit best) {
  vec3 oc = ro - center;
  float b = dot(oc, rd);
  float c = dot(oc, oc) - rad * rad;
  float disc = b * b - c;
  if (disc <= 0.0) return;
  float t = -b - sqrt(disc);
  if (t > 0.001 && t < best.t) {
    vec3 p = ro + rd * t;
    best = Hit(t, -b + sqrt(disc), (p - center) / rad, id, center, vec3(rad), 0.0);
  }
}

// Analytical boiling wet puddle dome (clipped at y>=0; bubbles hoisted to u_spherePos)
void hitBoilingPuddle(vec3 ro, vec3 rd, vec3 center, float effR, inout Hit best) {
  vec3 rVec = vec3(effR, 0.082, effR);
  vec3 oc = (ro - center) / rVec;
  vec3 rdS = rd / rVec;
  float a = dot(rdS, rdS);
  float b = dot(oc, rdS);
  float c = dot(oc, oc) - 1.0;
  float disc = b * b - a * c;
  if (disc > 0.0) {
    float sq = sqrt(disc);
    float t0 = (-b - sq) / a;
    float t1 = (-b + sq) / a;
    if (t1 > 0.001 && t0 < best.t && t0 > 0.001) {
      vec3 p = ro + rd * t0;
      if (p.y >= 0.0) {
        vec3 n = normalize((p - center) / (rVec * rVec));
        vec2 q = p.xz - center.xz;
        float cx = cos(q.x * 16.0 + u_time * 5.2) * cos(q.y * 15.0 - u_time * 4.4);
        float cz = sin(q.x * 15.0 + u_time * 4.6) * sin(q.y * 16.0 - u_time * 5.0);
        n = normalize(n + vec3(cx, 0.0, cz) * 0.16);
        best = Hit(t0, t1, n, 3.0, center, rVec, 0.0);
      }
    }
  }
}

// ---------- Exact Analytical Scene Tracer (Hoisted Uniform Primitives) ----------
Hit traceScene(vec3 ro, vec3 rd) {
  Hit best = makeMiss();

  if (u_shot == 3) {
    hitBoxSlab(ro, rd, vec3(-2.9, -0.62, -2.2), vec3(2.9, 0.0, 0.0), 1.0, best);
  } else if (u_shot == 2) {
    // Rim-free extended mirror-brushed stainless steel macro deck (eliminates foreground rim wall!)
    if (abs(rd.y) > 1e-6) {
      float t = -ro.y / rd.y;
      if (t > 0.001 && t < best.t) {
        vec3 p = ro + rd * t;
        if (dot(p.xz, p.xz) <= 144.0) {
          best = Hit(t, t, vec3(0.0, 1.0, 0.0), 1.0, vec3(0.0), vec3(12.0), 0.0);
        }
      }
    }
  } else {
    hitDiscPan(ro, rd, 2.74, 2.98, 0.22, best);
  }

  if (u_puddle.w > 0.0) {
    hitBoilingPuddle(ro, rd, u_puddle.xyz, u_puddle.w, best);
  }

  bool clipZ0 = (u_shot == 3);
  for (int i = 0; i < 5; i++) {
    if (i >= u_dropCount) break;
    vec4 dp = u_dropPos[i];
    vec4 dm = u_dropMeta[i];
    hitDroplet(ro, rd, dp.xyz, dp.w, dm.x, dm.y, dm.z, u_dropRipple[i], clipZ0, dm.w, best);
  }
  for (int i = 0; i < 10; i++) {
    if (i >= u_sphereCount) break;
    vec4 sp = u_spherePos[i];
    hitSphere(ro, rd, sp.xyz, sp.w, u_sphereId[i], best);
  }
  return best;
}

// ---------- Analytic Soft Ellipsoid Shadows (Reuses Hoisted Primitives) ----------
float sphereShadowFactor(vec3 p, vec3 c, float r, vec3 lDir) {
  vec3 lOff = p - c + lDir * ((p.y - c.y) / max(0.25, lDir.y));
  float heightScale = 1.0 + max(0.0, c.y - p.y) * 1.15;
  float dist = length(lOff.xz) / max(0.1, r * heightScale);
  float strength = clamp(0.88 - max(0.0, c.y - p.y) * 0.35, 0.28, 0.88);
  return mix(1.0, 1.0 - strength, smoothstep(1.38, 0.22, dist));
}

float analyticShadow(vec3 p, vec3 lDir) {
  if (u_shot == 3) return 1.0;
  float sh = 1.0;
  if (u_puddle.w > 0.0) {
    sh *= sphereShadowFactor(p, vec3(u_puddle.x, 0.06, u_puddle.z), u_puddle.w * 1.04, lDir);
  }
  for (int i = 0; i < 5; i++) {
    if (i >= u_dropCount) break;
    vec4 dp = u_dropPos[i];
    sh *= sphereShadowFactor(p, dp.xyz, dp.w * 1.05, lDir);
  }
  return clamp(sh, 0.12, 1.0);
}

// ---------- Precomputed Constant Rectangular Studio Softboxes ----------
const vec3 K1_F = vec3(0.67783, 0.55822, 0.47847);
const vec3 K1_R = vec3(0.57668, 0.00000, -0.81697);
const vec3 K1_U = vec3(-0.45604, 0.82970, -0.32191);
const vec3 K2_F = vec3(-0.74388, 0.48252, -0.46241);
const vec3 K2_R = vec3(-0.52793, 0.00000, 0.84929);
const vec3 K2_U = vec3(0.40979, 0.87589, 0.25474);
const vec3 K3_F = vec3(0.02014, 0.94646, 0.32220);
const vec3 K3_R = vec3(0.99805, 0.00000, -0.06238);
const vec3 K3_U = vec3(-0.05904, 0.32283, -0.94461);

float rectSoftboxConst(vec3 d, vec3 fwd, vec3 right, vec3 up, float w, float h, float soft) {
  if (dot(d, fwd) <= 0.15) return 0.0;
  float dx = abs(dot(d, right));
  float dy = abs(dot(d, up));
  return smoothstep(w + soft, w, dx) * smoothstep(h + soft, h, dy);
}

vec3 studioEnv(vec3 d) {
  vec3 bg = mix(vec3(0.008, 0.011, 0.018), vec3(0.018, 0.026, 0.042), clamp(d.y * 0.8 + 0.25, 0.0, 1.0));
  float k1 = rectSoftboxConst(d, K1_F, K1_R, K1_U, 0.24, 0.18, 0.055);
  float k2 = rectSoftboxConst(d, K2_F, K2_R, K2_U, 0.28, 0.16, 0.060);
  float k3 = rectSoftboxConst(d, K3_F, K3_R, K3_U, 0.46, 0.05, 0.030);
  float hzDy = d.y + 0.01;
  float hz = exp(-hzDy * hzDy * 38.0);
  bg += vec3(0.08, 0.13, 0.19) * hz * 0.65;
  bg += vec3(3.6, 2.75, 1.95) * k1;
  bg += vec3(1.25, 2.35, 3.25) * k2;
  bg += vec3(3.0, 3.2, 3.4) * k3;
  return bg;
}

// Low-frequency analytic brushed steel streak (zero aliasing concentric rings in refraction!)
float steelBrushFast(vec2 p, vec2 c) {
  vec2 q = p - c;
  float rr = length(q);
  float ang = atan(q.y, q.x);
  return 0.5 + 0.28 * sin(rr * 24.0) + 0.22 * sin(ang * 3.0 + rr * 14.0);
}

vec3 shadeSteel(vec3 p, vec3 n, vec3 rd, float shKey, vec3 lKey, vec3 lRim) {
  bool isSplitPan = (u_shot == 0 || u_shot == 5 || u_shot == 6 || u_shot == 7);
  vec2 center = isSplitPan ? vec2(p.x < 0.0 ? -0.62 : 0.64, 0.04) : vec2(0.0, 0.0);
  vec2 qc = p.xz - center;
  float rr = length(qc);
  float ang = atan(qc.y, qc.x);

  // Silky analytic brushed stainless steel grain (ZERO fbm2/hash21 per pixel!)
  float brush = 0.5 + 0.28 * sin(rr * 24.0 + sin(ang * 2.0) * 1.4) + 0.22 * cos(rr * 44.0 - ang * 3.0);
  float fineRing = 0.5 + 0.5 * sin(rr * 36.0);
  float rough = mix(u_shot == 2 ? 0.10 : 0.18, u_shot == 2 ? 0.22 : 0.34, brush * 0.78 + fineRing * 0.22);
  vec3 tanN = normalize(n + vec3(cos(ang), 0.0, sin(ang)) * (brush - 0.5) * (u_shot == 2 ? 0.025 : 0.045));

  float isHot = (isSplitPan || u_shot == 3) ? smoothstep(-0.03, 0.03, p.x) : 1.0;

  vec3 metalCool = vec3(0.068, 0.092, 0.132);
  vec3 metalHot  = vec3(0.118, 0.122, 0.136);
  vec3 base = mix(metalCool, metalHot, isHot * 0.85) * (0.90 + 0.18 * (brush * 0.75 + fineRing * 0.25));

  // Shot 3 cutaway front face: machined chamfered steel edge + internal thermal gradient + center break
  if (u_shot == 3 && p.z > -0.015 && p.y < -0.004) {
    float depthT = clamp((p.y + 0.62) / 0.62, 0.0, 1.0);
    float slabGrain = 0.92 + 0.08 * sin(p.y * 125.0 + p.x * 3.5);
    vec3 coldSlab = mix(vec3(0.045, 0.075, 0.135), vec3(0.15, 0.20, 0.28), depthT) * slabGrain;
    vec3 hotSlab  = mix(vec3(0.72, 0.21, 0.04), vec3(0.19, 0.12, 0.10), depthT) * slabGrain;
    vec3 slab = mix(coldSlab, hotSlab, isHot);
    // Machined metallic top bevel chamfer
    float chamfer = smoothstep(-0.028, -0.005, p.y);
    slab += vec3(0.74, 0.88, 1.02) * chamfer * 0.58;
    // Recessed center thermal divider seam
    float seam = smoothstep(0.026, 0.0, abs(p.x));
    slab = mix(slab, vec3(0.015, 0.022, 0.036), seam * 0.88);
    slab += vec3(0.55, 0.72, 0.90) * smoothstep(0.009, 0.0, abs(p.x)) * 0.35;
    return slab;
  }

  float divGlow = 0.0;
  if (u_split > 0.01 && p.y < 0.02) {
    float seam = smoothstep(0.028, 0.0, abs(p.x));
    base *= mix(1.0, 0.12, seam * u_split);
    divGlow = smoothstep(0.012, 0.0, abs(p.x)) * u_split * 0.88;
  }

  vec3 reflDir = reflect(rd, tanN);
  vec3 env = studioEnv(reflDir);
  float ndv = max(dot(tanN, -rd), 0.0);
  float om = 1.0 - ndv;
  float om2 = om * om;
  float fres = 0.30 + 0.70 * om2 * om2;
  float diffKey = max(dot(tanN, lKey), 0.0) * shKey;
  float spKey = pow(max(dot(reflDir, lKey), 0.0), mix(96.0, 28.0, rough)) * shKey;
  float spRim = pow(max(dot(reflDir, lRim), 0.0), 52.0);

  vec3 col = base * (0.28 + 1.04 * diffKey) + env * fres * (u_shot == 2 ? 0.34 : 0.42);
  col += vec3(1.42, 1.02, 0.68) * spKey * 1.12;
  col += vec3(0.46, 1.12, 1.56) * spRim * 0.78;
  col += vec3(0.84, 0.92, 1.0) * divGlow;

  // Radiant stove-lab induction burner ring beneath hot steel + cool-blue rim sheen on cooler side
  float hotDist = isSplitPan ? length(p.xz - vec2(0.64, 0.04)) : length(p.xz);
  float ringD = hotDist - (isSplitPan ? 0.56 : 0.68);
  float burnerRing = exp(-ringD * ringD * 22.0) * 0.26 + exp(-hotDist * hotDist * 1.45) * 0.16;
  col += vec3(1.18, 0.34, 0.05) * burnerRing * isHot * u_heatGlow;
  if (isSplitPan) {
    vec2 cd = p.xz - vec2(-0.62, 0.04);
    col += vec3(0.14, 0.36, 0.68) * exp(-dot(cd, cd) * 1.65) * (1.0 - isHot) * 0.10;
  }

  // Crisp luminous caustic focal pool directly under levitating crystal droplet
  if (isHot > 0.3) {
    float cDist = length(p.xz - u_causticPos) * (u_shot == 2 ? 0.65 : 1.0);
    float cdOff = cDist - 0.16;
    float caustic = exp(-cdOff * cdOff * 40.0) * 0.58 + exp(-cDist * cDist * 26.0) * 1.18;
    col += vec3(0.72, 0.95, 1.15) * caustic * (u_shot == 2 ? 0.96 : 0.48);
  }

  return col;
}

// ---------- Bounded 4-Step Volumetric Steam & Pressurized Vapor Micro-Jets ----------
vec4 marchVapor(vec3 ro, vec3 rd, float maxT) {
  vec3 acc = vec3(0.0);
  float alpha = 0.0;

  if (u_shot == 0 || u_shot == 5 || u_shot == 6 || u_shot == 7) {
    vec2 pc = vec2(-0.62, 0.04);
    float radBound = 1.05;
    float denom = max(1e-4, dot(rd.xz, rd.xz));
    float tClose = clamp(dot(pc - ro.xz, rd.xz) / denom, 0.0, min(maxT, 6.0));
    float miss = length(ro.xz + rd.xz * tClose - pc);
    if (miss < radBound) {
      float edgeFade = smoothstep(radBound, radBound * 0.62, miss);
      float t0 = max(0.0, tClose - 0.82);
      float t1 = min(maxT, tClose + 0.82);
      float dt = max(0.01, (t1 - t0) / 4.0);
      for (int i = 0; i < 4; i++) {
        vec3 q = ro + rd * (t0 + (float(i) + 0.5) * dt);
        vec3 pl = q - vec3(pc.x, 0.12, pc.y);
        if (pl.y > -0.05 && pl.y < 1.95) {
          float radL = 0.24 + max(0.0, pl.y) * 0.42;
          float plume = exp(-dot(pl.xz, pl.xz) / max(0.05, radL * radL)) * smoothstep(-0.04, 0.16, pl.y) * smoothstep(1.90, 0.25, pl.y);
          float swirl = fbm2(vec2(pl.x * 3.0 + sin(u_time * 1.1) * 0.35, pl.y * 2.0 - u_time * 2.1));
          float d = plume * smoothstep(0.32, 0.80, swirl) * 0.62;
          float c = d * dt * 1.40;
          acc += (1.0 - alpha) * vec3(0.86, 0.92, 0.98) * c;
          alpha += (1.0 - alpha) * min(0.58, c);
        }
      }
      float dropFade = (u_shot == 5 || u_shot == 6) ? 1.0 : smoothstep(0.08, 0.01, u_dropH);
      acc *= edgeFade * dropFade;
      alpha *= edgeFade * dropFade;
    }
    return vec4(acc, clamp(alpha, 0.0, 0.82));
  }

  if (u_shot == 2) {
    if (abs(rd.y) < 0.45 && ro.y < 0.95) {
      float t0 = 0.55;
      float dt = min(maxT - t0, 3.0) / 4.0;
      if (dt > 0.01) {
        for (int i = 0; i < 4; i++) {
          vec3 q = ro + rd * (t0 + (float(i) + 0.5) * dt);
          float inGap = smoothstep(0.005, 0.072, q.y) * smoothstep(0.24, 0.13, q.y);
          float rXZ = length(q.xz);
          if (inGap > 0.02 && rXZ < 1.90) {
            float flow = fbm2(vec2(rXZ * 4.5 - u_time * 5.2, atan(q.z, q.x) * 3.0));
            float rOff = rXZ - 0.55;
            float streak = exp(-rOff * rOff * 0.95) * inGap * smoothstep(0.24, 0.76, flow);
            float c = streak * dt * 1.45;
            acc += (1.0 - alpha) * vec3(0.56, 1.12, 1.62) * c;
            alpha += (1.0 - alpha) * min(0.54, c);
          }
        }
      }
    }
    return vec4(acc, clamp(alpha, 0.0, 0.80));
  }

  if (u_shot == 3) {
    float tz = -u_ro.z / (abs(rd.z) > 1e-4 ? rd.z : -1e-4);
    if (tz > 0.0 && tz < maxT + 0.6) {
      vec3 q = ro + rd * tz;
      float gy = q.y - 0.09;
      float inGap = exp(-gy * gy * 260.0) * smoothstep(0.18, 0.34, q.x) * smoothstep(1.30, 1.08, q.x);
      float flow = 0.62 + 0.38 * sin(abs(q.x - 0.74) * 22.0 - u_time * 11.0);
      float a = clamp(inGap * flow * 0.82, 0.0, 0.88);
      return vec4(vec3(0.45, 1.15, 1.65) * a, a);
    }
  }

  return vec4(0.0);
}

void main() {
  vec2 st = (gl_FragCoord.xy - 0.5 * u_res) / u_res.x;
  vec3 ww = normalize(u_ta - u_ro);
  vec3 up = vec3(sin(u_roll), cos(u_roll), 0.0);
  vec3 uu = normalize(cross(ww, up));
  vec3 vv = cross(uu, ww);
  vec3 rd = normalize(st.x * uu + st.y * vv + u_fov * ww);

  const vec3 lKey = normalize(vec3(1.8, 2.1, 1.3));
  const vec3 lRim = normalize(vec3(-1.8, 1.3, -1.4));

  // Dual-temperature luxury dark science studio cyclorama backdrop
  vec3 col = mix(vec3(0.007, 0.010, 0.018), vec3(0.017, 0.025, 0.042), clamp(rd.y * 0.9 + 0.3, 0.0, 1.0));
  vec2 bgL = st - vec2(-0.28, 0.06);
  vec2 bgR = st - vec2(0.30, 0.04);
  col += vec3(0.018, 0.036, 0.064) * exp(-dot(bgL, bgL) * 4.2);
  col += vec3(0.046, 0.020, 0.008) * exp(-dot(bgR, bgR) * 4.6) * max(0.35, u_heatGlow);

  // Sky early-out skips traceScene entirely on upper dark background pixels!
  bool skySkip = (u_shot != 2 && u_shot != 3 && u_dropH <= 0.04 && u_ro.y > 0.25 && rd.y > 0.14);
  Hit hit = makeMiss();
  if (!skySkip) {
    hit = traceScene(u_ro, rd);
  }
  float hitT = (hit.id > 0.5) ? hit.t : 7.8;

  if (hit.id > 0.5) {
    vec3 p = u_ro + rd * hit.t;
    vec3 n = hit.n;

    if (hit.id < 1.5) {
      float shKey = analyticShadow(p, lKey);
      col = shadeSteel(p, n, rd, shKey, lKey, lRim);
      // Shot 2 macro deck: hoisted here (outside shadeSteel) so GLSL does not double-inline hitDroplet inside boiling puddle feathering!
      if (u_shot == 2) {
        float ndvM = max(dot(n, -rd), 0.0);
        float omM = 1.0 - ndvM;
        float omM2 = omM * omM;
        float fresM = 0.30 + 0.70 * omM2 * omM2;
        vec3 smoothRefl = reflect(rd, n);
        if (u_dropCount > 0 && smoothRefl.y > 0.008 && dot(p.xz, p.xz) < 12.25) {
          Hit rHit = makeMiss();
          vec4 dp0 = u_dropPos[0];
          vec4 dm0 = u_dropMeta[0];
          vec3 rRo = p + vec3(0.0, 0.002, 0.0);
          hitDroplet(rRo, smoothRefl, dp0.xyz, dp0.w, dm0.x, dm0.y, dm0.z, 0.0, false, dm0.w, rHit);
          if (rHit.id > 0.5) {
            vec3 rp = rRo + smoothRefl * rHit.t;
            vec3 rn = rHit.n;
            vec3 rCol;
            float rAlpha = 1.0;
            if (rHit.onCap > 0.5 && rHit.onCap < 1.5) {
              float rrU = length(rp.xz - rHit.center.xz) / max(0.1, rHit.rad.x);
              rCol = mix(vec3(0.24, 0.62, 0.90), vec3(0.55, 0.98, 1.24), smoothstep(0.10, 0.88, rrU));
              rAlpha = smoothstep(1.02, 0.72, rrU);
            } else {
              float rNdv = clamp(dot(rn, -smoothRefl), 0.0, 1.0);
              float rOm = 1.0 - rNdv;
              float rOm2 = rOm * rOm;
              float rFres = 0.08 + 0.92 * rOm2 * rOm2 * rOm;
              vec3 rRefl = reflect(smoothRefl, rn);
              float rSp1 = pow(max(dot(rRefl, lKey), 0.0), 220.0);
              float rSp2 = pow(max(dot(rRefl, lRim), 0.0), 140.0);
              float rLocY = clamp((rp.y - (rHit.center.y - rHit.rad.y)) / max(0.1, rHit.rad.y * 2.0), 0.0, 1.0);
              vec3 rBody = vec3(0.025, 0.075, 0.13) + vec3(0.36, 0.78, 1.06) * smoothstep(0.45, 0.04, rLocY) * 0.72;
              rCol = mix(rBody, studioEnv(rRefl) * 0.85, rFres) + vec3(2.2, 1.85, 1.45) * rSp1 + vec3(0.95, 1.75, 2.35) * rSp2;
              rAlpha = smoothstep(0.0, 0.18, rNdv);
            }
            col = mix(col, rCol, clamp(fresM * 0.68 * rAlpha, 0.0, 0.74));
          }
        }
        float macroFade = exp(-dot(p.xz, p.xz) * 0.042);
        float fgCalm = smoothstep(3.4, 0.95, p.z);
        col = mix(vec3(0.008, 0.012, 0.022), col, macroFade * mix(0.32, 1.0, fgCalm));
      }

    } else if (u_shot == 3 && hit.onCap > 1.5) {
      // Crisp glassy translucent 3D cross-section water slice in Shot 3 cutaway
      vec3 qNorm = (p - hit.center) / max(hit.rad, vec3(0.05));
      float rEd = clamp(length(qNorm.xy), 0.0, 1.2);
      float rim = smoothstep(0.74, 0.99, rEd);
      if (hit.id < 2.5) {
        // Right levitating crystal droplet cross-section: obsidian-navy glass core + sharp cyan-white meniscus rim
        vec3 core = mix(vec3(0.012, 0.042, 0.082), vec3(0.065, 0.21, 0.34), smoothstep(-0.6, 0.85, qNorm.y));
        float vaporBaseGlow = smoothstep(0.02, -0.58, qNorm.y) * 0.68;
        float specBand = exp(-pow(qNorm.y - 0.38, 2.0) * 32.0) * (1.0 - rEd * 0.6) * 0.24;
        col = core + vec3(0.62, 1.04, 1.36) * (rim * 0.92 + vaporBaseGlow + specBand);
      } else {
        // Left boiling wet dome cross-section with animated rising interior nucleate-boiling vapor bubbles
        float swirl = smoothstep(0.30, 0.80, fbm2(vec2(p.x * 7.0, p.y * 8.0 - u_time * 3.8)));
        vec3 core = mix(vec3(0.30, 0.14, 0.07), vec3(0.09, 0.26, 0.42), clamp((p.y + 0.02) / 0.38, 0.0, 1.0));
        float bubGlow = 0.0;
        for (int bi = 0; bi < 3; bi++) {
          float fi = float(bi);
          float cyc = fract(u_time * (0.95 + fi * 0.22) + fi * 0.37);
          float bx = -0.98 + fi * 0.24 + sin(u_time * 2.6 + fi * 2.0) * 0.04;
          float by = 0.03 + cyc * 0.26;
          float bRad = 0.028 + 0.022 * cyc;
          float dB = length(p.xy - vec2(bx, by));
          bubGlow += smoothstep(bRad * 1.35, bRad * 0.55, dB) * (0.55 + 0.45 * smoothstep(bRad * 0.72, bRad * 1.05, dB));
        }
        col = core + vec3(0.98, 0.66, 0.34) * swirl * smoothstep(0.34, 0.0, p.y) * 0.62
            + vec3(1.15, 0.96, 0.78) * bubGlow * 0.78
            + vec3(0.74, 0.90, 1.05) * rim * 0.66;
      }

    } else if (hit.id < 2.5 || hit.id > 3.5) {
      // Photorealistic Crystal-Clear Dielectric Water Optics (deep obsidian-navy core + luminous caustic pool!)
      float ndv = clamp(dot(n, -rd), 0.0, 1.0);
      float om = 1.0 - ndv;
      float om2 = om * om;
      float fres = 0.05 + 0.95 * om2 * om2 * om;
      vec3 refl = reflect(rd, n);
      vec3 refr = refract(rd, n, 1.0 / 1.333);
      if (dot(refr, refr) < 0.01) refr = refl;

      vec3 insideCol = vec3(0.012, 0.026, 0.048);
      if (hit.onCap > 0.5 && hit.onCap < 1.5) {
        // Flat underside of hovering crystal pill: bright cyan-silver vapor cushion reflection
        float rrU = length(p.xz - hit.center.xz) / max(0.1, hit.rad.x);
        insideCol = mix(vec3(0.24, 0.60, 0.84), vec3(0.58, 0.96, 1.24), smoothstep(0.14, 0.94, rrU));
        col = insideCol + studioEnv(refl) * 0.30;
      } else {
        float localY = clamp((p.y - (hit.center.y - hit.rad.y)) / max(0.1, hit.rad.y * 2.0), 0.0, 1.0);
        if (refr.y < -0.02) {
          float tp = clamp(-p.y / refr.y, 0.0, 1.8);
          vec2 pp = (p + refr * tp * 1.15).xz;
          float streak = steelBrushFast(pp, vec2(0.0));
          insideCol = vec3(0.048, 0.088, 0.145) * (0.62 + 1.08 * streak) + vec3(0.014, 0.048, 0.085);
          // Droplet-relative luminous bottom caustic transmission + warm amber steel under-bounce
          float bBase = smoothstep(0.56, 0.0, localY);
          float bLight = exp(-dot(pp - p.xz, pp - p.xz) * (u_shot == 2 ? 2.2 : 4.2)) * bBase;
          insideCol += vec3(0.52, 0.94, 1.22) * bLight * (u_shot == 2 ? 1.50 : 0.88);
          insideCol += vec3(0.46, 0.22, 0.08) * smoothstep(0.46, 0.0, localY) * u_heatGlow * 0.36;
        } else {
          insideCol += studioEnv(refr) * 0.34;
        }
        float topCaustic = smoothstep(0.35, 0.92, localY) * (1.0 - om2) * 0.24;
        insideCol += vec3(0.78, 0.94, 1.08) * topCaustic;
        // Subtle glowing meniscus transmission rim at bottom curve for Shot 2 readability
        if (u_shot == 2) {
          insideCol += vec3(0.40, 0.82, 1.08) * smoothstep(0.42, 0.06, localY) * (0.42 + 0.58 * om2);
        }
        insideCol *= vec3(0.90, 0.98, 1.04);

        vec3 reflCol = studioEnv(refl);
        float sp1 = pow(max(dot(refl, lKey), 0.0), 380.0);
        float sp2 = pow(max(dot(refl, lRim), 0.0), 240.0);
        col = mix(insideCol, reflCol, fres);
        col += vec3(3.15, 2.65, 2.10) * sp1;
        col += vec3(1.30, 2.25, 3.10) * sp2;
        col += vec3(0.82, 0.98, 1.15) * (om2 * om2) * 0.68;
      }

    } else {
      // Frothy boiling puddle & bubbles on cooler ~120C steel
      float ndv = clamp(dot(n, -rd), 0.0, 1.0);
      float om = 1.0 - ndv;
      float om2 = om * om;
      float fres = 0.08 + 0.92 * om2 * om * sqrt(om);
      vec3 refl = reflect(rd, n);
      float frothTex = smoothstep(0.25, 0.82, fbm2(p.xz * 14.0 + u_time * 3.0));
      vec3 froth = mix(vec3(0.07, 0.18, 0.28), vec3(0.76, 0.88, 0.96), frothTex);
      float sp1 = pow(max(dot(refl, lKey), 0.0), 110.0);
      col = mix(froth, studioEnv(refl), fres * 0.62) + vec3(1.4, 1.15, 0.9) * sp1 * 0.8;
      if (u_shot != 3 && hit.rad.x > 0.16) {
        float puddleEdge = length((p.xz - hit.center.xz) / max(vec2(0.05), hit.rad.xz));
        float edgeFeather = smoothstep(1.0, 0.80, puddleEdge);
        vec3 steelUnder = shadeSteel(p, vec3(0.0, 1.0, 0.0), rd, analyticShadow(p, lKey), lKey, lRim) * 0.85;
        col = mix(steelUnder, col, edgeFeather);
      }
    }

    col = mix(col, vec3(0.010, 0.015, 0.026), 1.0 - exp(-hit.t * hit.t * 0.016));
  }

  // Shot 3 cutaway continuous glowing thermal streamlines (left: fast conduction into dome; right: blocked & deflected sideways along 0.1mm vapor shield!)
  if (u_shot == 3) {
    float tz = -u_ro.z / (abs(rd.z) > 1e-4 ? rd.z : -1e-4);
    if (tz > 0.0 && tz < hitT + 1.5) {
      vec3 qp = u_ro + rd * tz;
      if (qp.x < -0.20 && qp.x > -1.28 && qp.y > -0.58 && qp.y < 0.38) {
        vec2 domeRel = (qp.xy - vec2(-0.74, 0.0)) / vec2(0.52, 0.36);
        bool inLeftDome = (qp.y <= 0.02) || (dot(domeRel, domeRel) < 0.92);
        if (inLeftDome) {
          float sway = sin(qp.y * 10.5 - u_time * 4.8 + qp.x * 5.0) * 0.028;
          float sx = (qp.x + 1.24 + sway) / 0.25;
          float colIdx = floor(sx);
          float lx = fract(sx) - 0.5;
          float ribbon = exp(-lx * lx * 95.0);
          float pulse = 0.42 + 0.58 * pow(0.5 + 0.5 * sin(qp.y * 15.0 - u_time * 12.0 + colIdx * 1.4), 2.0);
          float topFade = smoothstep(0.35, 0.10, qp.y);
          col += vec3(2.15, 0.72, 0.14) * ribbon * pulse * topFade * 0.85;
        }
      }
      if (qp.x > 0.20 && qp.x < 1.28 && qp.y > -0.58 && qp.y < 0.22) {
        float swayR = sin(qp.y * 10.5 - u_time * 4.2 + qp.x * 5.0) * 0.022;
        float sxR = (qp.x - 0.22 + swayR) / 0.25;
        float lxR = fract(sxR) - 0.5;
        float inMetal = smoothstep(0.025, -0.025, qp.y);
        float ribbonR = exp(-lxR * lxR * 95.0) * inMetal;
        float pulseR = 0.40 + 0.60 * pow(0.5 + 0.5 * sin(qp.y * 14.0 - u_time * 10.5 + floor(sxR) * 1.1), 2.0);
        // Compressed thermal pile-up right under metal top boundary
        float barrierGlow = exp(-pow(qp.y + 0.015, 2.0) * 420.0) * smoothstep(0.22, 0.40, qp.x) * smoothstep(1.26, 1.08, qp.x);
        // Luminous cyan insulating vapor flow sweeping horizontally sideways out of 0.1mm cushion
        float gy = qp.y - 0.092;
        float sideStream = exp(-gy * gy * 680.0) * (0.48 + 0.52 * sin(abs(qp.x - 0.74) * 28.0 - u_time * 15.0));
        float sideEdge = smoothstep(0.18, 0.34, qp.x) * smoothstep(1.30, 1.12, qp.x);
        col += vec3(2.05, 0.64, 0.12) * (ribbonR * pulseR * 0.78 + barrierGlow * 0.65)
            + vec3(0.45, 1.42, 2.05) * sideStream * sideEdge * 1.12;
      }
    }
  }

  vec4 vap = (skySkip && u_shot != 0 && u_shot != 5 && u_shot != 6 && u_shot != 7) ? vec4(0.0) : marchVapor(u_ro, rd, hitT);
  col = col * (1.0 - vap.a) + vap.rgb;

  // ACES Filmic Tone Mapping
  col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
  col = clamp(col, 0.0, 1.0);

  vec2 qv = gl_FragCoord.xy / u_res;
  col *= mix(0.28, 1.0, smoothstep(0.0, 0.28, qv.y) * smoothstep(1.0, 0.84, qv.y));
  col = pow(max(col, 0.0), vec3(0.4545));
  fragColor = vec4(col, 1.0);
}
`;

function smooth01(x) {
  const c = Math.max(0, Math.min(1, x));
  return c * c * (3 - 2 * c);
}
function lerp(a, b, t) { return a + (b - a) * t; }
function lerp3(a, b, t) { return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; }
function add3(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }

let GL_STATE = null;

function compileShader(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    const info = gl.getShaderInfoLog(s);
    gl.deleteShader(s);
    throw new Error(`GLSL compile error: ${info}`);
  }
  return s;
}

export async function init(gl) {
  const vs = compileShader(gl, gl.VERTEX_SHADER, VS_SRC);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, FS_SRC);
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    throw new Error(`GLSL link error: ${gl.getProgramInfoLog(prog)}`);
  }
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, "a_pos");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  const names = [
    "u_res", "u_time", "u_shotTime", "u_shotDur", "u_shot",
    "u_ro", "u_ta", "u_fov", "u_roll", "u_split", "u_heatGlow", "u_dropH",
    "u_dropCount", "u_dropPos", "u_dropMeta", "u_dropRipple",
    "u_sphereCount", "u_spherePos", "u_sphereId",
    "u_puddle", "u_causticPos"
  ];
  const u = {};
  for (const n of names) u[n] = gl.getUniformLocation(prog, n);
  GL_STATE = {
    prog,
    u,
    dropPos: new Float32Array(5 * 4),
    dropMeta: new Float32Array(5 * 4),
    dropRipple: new Float32Array(5),
    spherePos: new Float32Array(10 * 4),
    sphereId: new Float32Array(10),
  };
}

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
function fract(x) { return x - Math.floor(x); }
function hash21(x, y) {
  let px = fract(x * 123.34);
  let py = fract(y * 456.21);
  const d = px * (px + 45.32) + py * (py + 45.32);
  return fract((px + d) * (py + d));
}

function pushDrop(st, idx, x, y, z, rad, squash, flatRatio, phase, id, ripple) {
  const o = idx * 4;
  st.dropPos[o] = x; st.dropPos[o + 1] = y; st.dropPos[o + 2] = z; st.dropPos[o + 3] = rad;
  st.dropMeta[o] = squash; st.dropMeta[o + 1] = flatRatio; st.dropMeta[o + 2] = phase; st.dropMeta[o + 3] = id;
  st.dropRipple[idx] = ripple;
}

function pushSphere(st, idx, x, y, z, rad, id) {
  const o = idx * 4;
  st.spherePos[o] = x; st.spherePos[o + 1] = y; st.spherePos[o + 2] = z; st.spherePos[o + 3] = rad;
  st.sphereId[idx] = id;
}

function buildScenePrimitives(st, t, dir) {
  let dc = 0;
  let sc = 0;
  let px = 0, py = 0, pz = 0, pr = 0;
  let cx = 0, cz = 0;

  const addBubbles = (bx, bz, baseR, tLocal) => {
    const shrink = clamp(1.0 - tLocal * 0.075, 0.56, 1.0);
    const effR = baseR * shrink;
    px = bx; py = 0.0; pz = bz; pr = effR;
    for (let i = 0; i < 4; i++) {
      const cyc = fract(t * (1.15 + i * 0.23) + i * 0.31);
      const ba = i * 1.57 + Math.sin(i * 2.1 + t * 0.4) * 0.45;
      const br = effR * (0.16 + 0.46 * hash21(i, Math.floor(t * 1.1 + i)));
      const bRad = (0.046 + 0.062 * Math.sin(cyc * Math.PI)) * shrink;
      pushSphere(st, sc++, bx + Math.cos(ba) * br, cyc * 0.14 * (1.0 - cyc) * 2.2, bz + Math.sin(ba) * br, bRad, 3.0);
    }
  };

  if (dir.shot === 3) {
    pushDrop(st, dc++, -0.74, 0.0, -0.34, 0.54, 0.24, 0.0, 0.3, 3.0, 0.032);
    const hoverGap = 0.16 + 0.014 * Math.sin(t * 5.0);
    const rRad = 0.52;
    const rSy = Math.max(0.54, 1.0 - 0.04 * 0.28);
    const rY = rRad * rSy * 0.78;
    pushDrop(st, dc++, 0.74, hoverGap + rY * 0.56, -0.34, rRad, 0.04, 0.56, 2.1, 2.0, 0.038);
    cx = 0.74; cz = -0.34;
  } else if (dir.shot === 0 || dir.shot === 5 || dir.shot === 6 || dir.shot === 7) {
    const fall = dir.dropH;
    const isPreImpact = (dir.shot === 0 || dir.shot === 7) && fall > 0.04;
    const tImpactL = (dir.shot === 0) ? clamp(dir.shotTime - 0.22, 0.0, 6.0) : 2.0;
    if (isPreImpact) {
      pushDrop(st, dc++, -0.62, 0.24 + fall, 0.04, 0.25, -0.18, 0.96, 0.0, 3.0, 0.04);
    } else {
      addBubbles(-0.62, 0.04, 0.42, tImpactL);
      for (let i = 0; i < 5; i++) {
        const cyc = fract(t * (1.28 + i * 0.21) + i * 0.27);
        const ang = i * 1.256 + t * 0.55;
        pushSphere(
          st, sc++,
          -0.62 + Math.cos(ang) * (0.12 + cyc * 0.40),
          0.06 + cyc * (1.0 - cyc) * 1.24,
          0.04 + Math.sin(ang) * (0.12 + cyc * 0.36),
          0.036 * (1.0 - cyc * 0.42),
          4.0
        );
      }
    }
    const loopBlend = (dir.shot === 7) ? (dir.loopEnd || 0.0) : 0.0;
    const tDrift = (dir.shot === 0 && dir.shotTime < 0.34) ? 0.0 : t;
    const squashRaw = (dir.shot === 0)
      ? ((dir.shotTime < 0.34) ? 0.0 : Math.exp(-Math.max(0.0, dir.shotTime - 0.34) * 3.8) * Math.cos((dir.shotTime - 0.34) * 14.0) * 0.65)
      : (0.07 * Math.sin(t * 5.6) * (1.0 - loopBlend));
    const hRad = 0.35;
    const hY = hRad * Math.max(0.54, 1.0 - squashRaw * 0.28) * 0.78;
    const gapOsc = 0.028 * Math.sin(tDrift * 4.8) * (1.0 - loopBlend);
    const gap = 0.11 + gapOsc + fall;
    const skateBoost = (dir.shot === 6) ? Math.sin(clamp(dir.shotTime / Math.max(0.01, dir.shotDur), 0.0, 1.0) * Math.PI) : 0.0;
    const ampX = 0.10 + 0.14 * skateBoost;
    const ampZ = 0.08 + 0.10 * skateBoost;
    cx = 0.64 + Math.sin(tDrift * 1.15) * ampX * (1.0 - loopBlend);
    cz = 0.04 + Math.cos(tDrift * 0.90) * ampZ * (1.0 - loopBlend);
    pushDrop(st, dc++, cx, gap + hY * 0.56, cz, hRad, squashRaw, 0.56, 1.4, 2.0, 0.052);
  } else if (dir.shot === 1) {
    const hSq = 0.09 * Math.sin(t * 6.8);
    const hRad = 0.42;
    const hY = hRad * Math.max(0.54, 1.0 - hSq * 0.28) * 0.78;
    const hGap = 0.09 + 0.026 * Math.sin(t * 4.8);
    cx = Math.sin(t * 1.25) * 0.45;
    cz = Math.cos(t * 0.85) * 0.30;
    pushDrop(st, dc++, cx, hGap + hY * 0.56, cz, hRad, hSq, 0.56, 0.7, 2.0, 0.058);
    for (let i = 0; i < 2; i++) {
      const fi = i + 1;
      const tRad = 0.15 + 0.02 * fi;
      const tSq = 0.06 * Math.sin(t * 7.5 + fi);
      const tY = tRad * Math.max(0.54, 1.0 - tSq * 0.28) * 0.78;
      const tGap = 0.055 + 0.015 * Math.sin(t * 5.5 + fi);
      pushDrop(
        st, dc++,
        Math.sin(t * 1.25 - fi * 0.95) * 0.42 + (fi === 1 ? -0.96 : 0.98),
        tGap + tY * 0.56,
        Math.cos(t * 0.85 - fi * 1.05) * 0.32 - fi * 0.50,
        tRad, tSq, 0.56, fi * 2.1, 2.0, 0.044
      );
    }
  } else if (dir.shot === 2) {
    const gap = 0.22 + 0.022 * Math.sin(t * 4.4);
    const rad = 0.96;
    const sq = 0.08 + 0.04 * Math.sin(t * 5.2);
    const rY = rad * Math.max(0.54, 1.0 - sq * 0.28) * 0.78;
    pushDrop(st, dc++, 0.0, gap + rY * 0.56, 0.0, rad, sq, 0.56, 1.1, 2.0, 0.036);
    cx = 0.0; cz = 0.0;
  } else if (dir.shot === 4) {
    for (let i = 0; i < 4; i++) {
      const a = t * 0.72 + i * 2.0944;
      const rr = (i === 0) ? 0.0 : 0.86 + 0.07 * Math.sin(t * 1.1 + i);
      const rad = (i === 0) ? 0.32 : (0.18 + 0.025 * (i % 2));
      const sq = 0.08 * Math.sin(t * 6.2 + i);
      const rY = rad * Math.max(0.54, 1.0 - sq * 0.28) * 0.78;
      const gap = 0.085 + 0.022 * Math.sin(t * 5.0 + i * 1.7);
      pushDrop(st, dc++, Math.cos(a) * rr, gap + rY * 0.56, Math.sin(a) * rr * 0.76, rad, sq, 0.56, i * 1.9, 2.0, 0.052);
    }
    cx = 0.0; cz = 0.0;
  }
  return { dc, sc, px, py, pz, pr, cx, cz };
}

function sub3(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function dot3(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function cross3(a, b) {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}
function norm3(a) {
  const l = Math.hypot(a[0], a[1], a[2]) || 1.0;
  return [a[0] / l, a[1] / l, a[2] / l];
}

function project3DToStage(pt, dir) {
  const ww = norm3(sub3(dir.ta, dir.ro));
  const up = [Math.sin(dir.roll || 0), Math.cos(dir.roll || 0), 0.0];
  const uu = norm3(cross3(ww, up));
  const vv = cross3(uu, ww);
  const rel = sub3(pt, dir.ro);
  const z = Math.max(0.05, dot3(rel, ww));
  const stX = dir.fov * dot3(rel, uu) / z;
  const stY = dir.fov * dot3(rel, vv) / z;
  return { x: 540 + stX * 1080, y: 960 - stY * 1080, z };
}

export function computeShotSchedule(dur, timing) {
  const safeDur = Math.max(1.0, Number(dur) || 35.0);
  const beats = (timing && Array.isArray(timing.beats)) ? timing.beats : [];
  if (beats.length >= 5) {
    const b0Start = 0.0;
    const b1Start = clamp(Number(beats[1].start_s) - 0.06, 1.0, safeDur * 0.45);
    const b2Start = clamp(Number(beats[2].start_s) - 0.07, b1Start + 1.0, safeDur * 0.65);
    const b3Start = clamp(Number(beats[3].start_s) - 0.07, b2Start + 1.0, safeDur * 0.82);
    const b4Start = clamp(Number(beats[4].start_s) - 0.07, b3Start + 1.0, safeDur * 0.92);
    const s1 = b0Start + (b1Start - b0Start) * 0.46;
    const b4Span = Math.max(0.6, safeDur - b4Start);
    const s6 = b4Start + b4Span * 0.26;
    const s7 = b4Start + b4Span * 0.56;
    return [0.0, s1, b1Start, b2Start, b3Start, b4Start, s6, s7, safeDur + 0.05];
  }
  const fallback = [0.0, 0.125, 0.270, 0.476, 0.653, 0.813, 0.862, 0.918, 1.01];
  return fallback.map(f => f * safeDur);
}

function evaluateDirector(t, dur, variant, timing = null) {
  const breath = [
    Math.sin(t * 1.4) * 0.024,
    Math.cos(t * 1.9) * 0.016,
    Math.sin(t * 1.1) * 0.020,
  ];

  // Opening A: 6s Low-angle 3D chase tracking crystal floating pearl
  if (variant === "opening_a_3d_track") {
    const u = smooth01(t / Math.max(0.01, dur));
    const sx = Math.sin(t * 1.25) * 0.45;
    const sz = Math.cos(t * 0.85) * 0.30;
    const ro = add3([sx + lerp(-1.25, 1.35, u), lerp(1.12, 0.56, u), sz + lerp(2.75, 2.25, u)], breath);
    return { shot: 1, shotTime: t, shotDur: dur, ro, ta: [sx, 0.28, sz], fov: lerp(1.48, 1.62, u), roll: lerp(-0.03, 0.03, u), split: 0.0, heatGlow: 0.9, dropH: 0.0, loopEnd: 0.0 };
  }

  // Opening B: 6s Grazing macro plunge revealing sculpted floating droplet over luminous micro-gap!
  if (variant === "opening_b_micro_dive") {
    const u = smooth01(t / Math.max(0.01, dur));
    const ro = add3(lerp3([0.45, 0.72, 3.65], [-0.18, 0.24, 2.95], u), [breath[0] * 0.25, breath[1] * 0.12, 0]);
    const ta = lerp3([0.0, 0.42, 0.0], [0.0, 0.32, 0.0], u);
    return { shot: 2, shotTime: t, shotDur: dur, ro, ta, fov: lerp(1.50, 1.68, u), roll: Math.sin(u * Math.PI) * 0.018, split: 0.0, heatGlow: 1.0, dropH: 0.0, loopEnd: 0.0 };
  }

  // Opening C: 6s Slow-mo twin droplet paradox
  if (variant === "opening_c_slomo_paradox") {
    const u = smooth01(t / Math.max(0.01, dur));
    const fall = Math.max(0, 1.0 - t / 0.44);
    const ang = lerp(-0.28, 0.26, u);
    const rad = lerp(4.05, 3.25, u);
    const ro = add3([Math.sin(ang) * rad, lerp(1.75, 1.12, u), Math.cos(ang) * rad], breath);
    return { shot: 0, shotTime: t, shotDur: dur, ro, ta: [0.0, 0.22, 0.04], fov: lerp(1.42, 1.54, u), roll: lerp(0.015, -0.015, u), split: 1.0, heatGlow: 0.9, dropH: fall * fall * 1.05, loopEnd: 0.0 };
  }

  const safeDur = Math.max(1.0, Number(dur) || 35.0);
  const bounds = computeShotSchedule(safeDur, timing);
  let shot = 7;
  for (let i = 0; i < 8; i++) {
    if (t >= bounds[i] && t < bounds[i + 1]) { shot = i; break; }
  }
  const s0 = bounds[shot];
  const s1 = Math.min(safeDur, bounds[shot + 1]);
  const st = Math.max(0, t - s0);
  const sd = Math.max(0.01, s1 - s0);
  const u = smooth01(st / sd);

  const f0Ro = [-0.45, 1.62, 3.92];
  const f0Ta = [0.0, 0.22, 0.04];

  if (shot === 0) {
    const fall = Math.max(0, 1.0 - st / 0.34);
    const bScale = smooth01(st / 0.35);
    const ro = add3(lerp3(f0Ro, [0.42, 1.15, 3.30], u), [breath[0] * bScale, breath[1] * bScale, breath[2] * bScale]);
    return { shot: 0, shotTime: st, shotDur: sd, bounds, ro, ta: f0Ta, fov: lerp(1.42, 1.52, u), roll: lerp(0.01, -0.015, u), split: 1.0, heatGlow: 0.9, dropH: (st < 0.34) ? fall * fall * 0.42 : 0.0, loopEnd: 0.0 };
  }
  if (shot === 1) {
    const sx = Math.sin(t * 1.25) * 0.45;
    const sz = Math.cos(t * 0.85) * 0.30;
    return { shot: 1, shotTime: st, shotDur: sd, bounds, ro: add3([sx + lerp(-1.15, 1.20, u), lerp(1.02, 0.56, u), sz + lerp(2.55, 2.15, u)], breath), ta: [sx, 0.28, sz], fov: lerp(1.48, 1.62, u), roll: lerp(-0.025, 0.025, u), split: 0.0, heatGlow: 0.95, dropH: 0.0, loopEnd: 0.0 };
  }
  if (shot === 2) {
    let roBase, ta, fov;
    if (u <= 0.44) {
      const u2a = smooth01(u / 0.44);
      roBase = lerp3([0.62, 0.96, 3.85], [0.14, 0.34, 3.38], u2a);
      ta = lerp3([0.0, 0.50, 0.0], [0.0, 0.38, 0.0], u2a);
      fov = lerp(1.38, 1.48, u2a);
    } else {
      const u2b = smooth01((u - 0.44) / 0.56);
      roBase = lerp3([0.14, 0.34, 3.38], [-0.36, 0.22, 3.16], u2b);
      ta = lerp3([0.0, 0.38, 0.0], [0.04, 0.35, 0.0], u2b);
      fov = lerp(1.48, 1.54, u2b);
    }
    const ro = add3(roBase, [breath[0] * 0.25, breath[1] * 0.12, 0]);
    return { shot: 2, shotTime: st, shotDur: sd, bounds, ro, ta, fov, roll: Math.sin(u * Math.PI) * 0.015, split: 0.0, heatGlow: 1.0, dropH: 0.0, loopEnd: 0.0 };
  }
  if (shot === 3) {
    const ro = add3(lerp3([-0.45, 0.78, 4.25], [0.42, 0.34, 3.52], u), [breath[0] * 0.30, breath[1] * 0.18, 0]);
    return { shot: 3, shotTime: st, shotDur: sd, bounds, ro, ta: [0.0, 0.06, -0.22], fov: lerp(1.42, 1.58, u), roll: lerp(0.018, -0.018, u), split: 1.0, heatGlow: 0.92, dropH: 0.0, loopEnd: 0.0 };
  }
  if (shot === 4) {
    const ang = lerp(-0.62, 0.62, u);
    const rad = lerp(3.85, 3.45, u);
    return { shot: 4, shotTime: st, shotDur: sd, bounds, ro: add3([Math.sin(ang) * rad, lerp(2.08, 1.24, u), Math.cos(ang) * rad], breath), ta: [0.0, 0.22, 0.0], fov: 1.48, roll: lerp(0.018, -0.018, u), split: 0.0, heatGlow: 0.95, dropH: 0.0, loopEnd: 0.0 };
  }
  if (shot === 5) {
    return {
      shot: 5, shotTime: st, shotDur: sd, bounds,
      ro: add3(lerp3([-1.32, 1.08, 2.28], [-0.95, 0.94, 2.22], u), breath),
      ta: lerp3([-0.62, 0.16, 0.04], [-0.56, 0.18, 0.04], u),
      fov: lerp(1.48, 1.56, u), roll: -0.012, split: 1.0, heatGlow: 0.9, dropH: 0.0, loopEnd: 0.0
    };
  }
  if (shot === 6) {
    return {
      shot: 6, shotTime: st, shotDur: sd, bounds,
      ro: add3(lerp3([-0.95, 0.94, 2.22], [1.12, 0.92, 2.24], u), breath),
      ta: lerp3([-0.56, 0.18, 0.04], [0.64, 0.22, 0.04], u),
      fov: lerp(1.56, 1.54, u), roll: lerp(-0.012, 0.014, u), split: 1.0, heatGlow: 0.9, dropH: 0.0, loopEnd: 0.0
    };
  }
  const endLoop = smooth01((st - (sd - 0.45)) / 0.45);
  const bScale7 = 1.0 - smooth01((u - 0.65) / 0.35);
  return {
    shot: 7, shotTime: st, shotDur: sd, bounds,
    ro: add3(lerp3([1.12, 0.92, 2.24], f0Ro, u), [breath[0] * bScale7, breath[1] * bScale7, breath[2] * bScale7]),
    ta: lerp3([0.64, 0.22, 0.04], f0Ta, u),
    fov: lerp(1.54, 1.42, u), roll: lerp(0.014, 0.01, u), split: 1.0, heatGlow: 0.9, dropH: endLoop * 0.42, loopEnd: endLoop
  };
}

export function render3D(gl, t, dur, state) {
  const { prog, u } = GL_STATE;
  const dir = evaluateDirector(t, dur, state.variant || "full_v2", state.timing);
  const prim = buildScenePrimitives(GL_STATE, t, dir);
  gl.viewport(0, 0, state.glWidth, state.glHeight);
  gl.useProgram(prog);
  gl.uniform2f(u.u_res, state.glWidth, state.glHeight);
  gl.uniform1f(u.u_time, t);
  gl.uniform1f(u.u_shotTime, dir.shotTime);
  gl.uniform1f(u.u_shotDur, dir.shotDur);
  gl.uniform1i(u.u_shot, dir.shot);
  gl.uniform3f(u.u_ro, dir.ro[0], dir.ro[1], dir.ro[2]);
  gl.uniform3f(u.u_ta, dir.ta[0], dir.ta[1], dir.ta[2]);
  gl.uniform1f(u.u_fov, dir.fov);
  gl.uniform1f(u.u_roll, dir.roll);
  gl.uniform1f(u.u_split, dir.split);
  gl.uniform1f(u.u_heatGlow, dir.heatGlow);
  gl.uniform1f(u.u_dropH, dir.dropH);
  gl.uniform1i(u.u_dropCount, prim.dc);
  gl.uniform4fv(u.u_dropPos, GL_STATE.dropPos);
  gl.uniform4fv(u.u_dropMeta, GL_STATE.dropMeta);
  gl.uniform1fv(u.u_dropRipple, GL_STATE.dropRipple);
  gl.uniform1i(u.u_sphereCount, prim.sc);
  gl.uniform4fv(u.u_spherePos, GL_STATE.spherePos);
  gl.uniform1fv(u.u_sphereId, GL_STATE.sphereId);
  gl.uniform4f(u.u_puddle, prim.px, prim.py, prim.pz, prim.pr);
  gl.uniform2f(u.u_causticPos, prim.cx, prim.cz);
  state._lastDir = dir;
  state._shotBounds = dir.bounds || computeShotSchedule(dur, state.timing);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}

// ---------- Native 1080x1920 Minimal Hairline Callouts & Arabic Karaoke ----------
function drawHairlineLabel(ctx, text, subtext, x, y, alignRight, accent, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
  const dir = alignRight ? 1 : -1;

  ctx.shadowColor = "rgba(0,0,0,0.88)";
  ctx.shadowBlur = 10;
  ctx.strokeStyle = accent;
  ctx.lineWidth = 3.2;
  ctx.beginPath();
  ctx.moveTo(x, y + 40);
  ctx.lineTo(x + dir * 26, y + 10);
  ctx.lineTo(x + dir * 235, y + 10);
  ctx.stroke();

  ctx.fillStyle = accent;
  ctx.beginPath();
  ctx.arc(x, y + 40, 6.5, 0, Math.PI * 2);
  ctx.fill();

  const tx = clamp(x + dir * 130, 155, 925);
  ctx.direction = "rtl";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = '800 44px "CairoLocal", sans-serif';
  ctx.lineJoin = "round";
  ctx.strokeStyle = "rgba(0,0,0,0.90)";
  ctx.lineWidth = 8;
  ctx.strokeText(text, tx, y - 26);
  ctx.shadowColor = "rgba(0,0,0,0.95)";
  ctx.shadowBlur = 16;
  ctx.fillStyle = "#FFFFFF";
  ctx.fillText(text, tx, y - 26);

  if (subtext) {
    ctx.font = '700 33px "CairoLocal", sans-serif';
    ctx.strokeStyle = "rgba(0,0,0,0.90)";
    ctx.lineWidth = 7;
    ctx.strokeText(subtext, tx, y + 42);
    ctx.shadowColor = "rgba(0,0,0,0.98)";
    ctx.shadowBlur = 12;
    ctx.fillStyle = accent;
    ctx.fillText(subtext, tx, y + 42);
  }
  ctx.restore();
}

function drawTopHeadline(ctx, title, accent, y, alpha, subtitle = "", subAlpha = null) {
  const showMain = alpha > 0.01;
  const effSubA = (subAlpha === null) ? alpha : subAlpha;
  const showSub = Boolean(subtitle) && effSubA > 0.01;
  if (!showMain && !showSub) return;
  ctx.save();
  ctx.direction = "rtl";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  if (showMain) {
    ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
    const fontSize = title.length > 28 ? 46 : 54;
    ctx.font = `800 ${fontSize}px "CairoLocal", sans-serif`;
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(0,0,0,0.85)";
    ctx.lineWidth = 7;
    ctx.strokeText(title, 540, y);
    ctx.shadowColor = "rgba(0,0,0,0.95)";
    ctx.shadowBlur = 24;
    ctx.fillStyle = "#FFFFFF";
    ctx.fillText(title, 540, y);

    ctx.shadowBlur = 0;
    ctx.fillStyle = accent;
    ctx.fillRect(492, y + 44, 96, 5);
  }

  if (showSub) {
    ctx.globalAlpha = Math.max(0, Math.min(1, effSubA));
    ctx.font = '700 34px "CairoLocal", sans-serif';
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(0,0,0,0.90)";
    ctx.lineWidth = 7;
    ctx.strokeText(subtitle, 540, y + 78);
    ctx.shadowColor = "rgba(0,0,0,0.95)";
    ctx.shadowBlur = 14;
    ctx.fillStyle = accent;
    ctx.fillText(subtitle, 540, y + 78);
  }
  ctx.restore();
}

function drawGapCaliper(ctx, x, yTop, yBot, label, sublabel, accent, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
  ctx.shadowColor = "rgba(0,0,0,0.92)";
  ctx.shadowBlur = 12;
  ctx.strokeStyle = accent;
  ctx.lineWidth = 3.2;
  const ym = (yTop + yBot) * 0.5;
  ctx.direction = "rtl";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = '800 38px "CairoLocal", sans-serif';
  const mainW = ctx.measureText(label).width;
  ctx.font = '700 30px "CairoLocal", sans-serif';
  const subW = ctx.measureText(sublabel).width;
  const maxW = Math.max(mainW, subW);
  const labelX = Math.min(1080 - maxW * 0.5 - 42, Math.max(x + maxW * 0.5 + 18, x + 115));
  const armEnd = Math.min(1038, labelX + maxW * 0.5 + 10);

  // Vertical gap bracket + short horizontal arm to safe right margin
  ctx.beginPath();
  ctx.moveTo(x - 14, yTop); ctx.lineTo(x + 14, yTop);
  ctx.moveTo(x, yTop); ctx.lineTo(x, yBot);
  ctx.moveTo(x - 14, yBot); ctx.lineTo(x + 14, yBot);
  ctx.moveTo(x, ym); ctx.lineTo(armEnd, ym);
  ctx.stroke();

  ctx.font = '800 38px "CairoLocal", sans-serif';
  ctx.lineJoin = "round";
  ctx.strokeStyle = "rgba(0,0,0,0.90)";
  ctx.lineWidth = 8;
  ctx.strokeText(label, labelX, ym - 28);
  ctx.fillStyle = "#FFFFFF";
  ctx.fillText(label, labelX, ym - 28);

  ctx.font = '700 30px "CairoLocal", sans-serif';
  ctx.strokeStyle = "rgba(0,0,0,0.90)";
  ctx.lineWidth = 7;
  ctx.strokeText(sublabel, labelX, ym + 30);
  ctx.fillStyle = accent;
  ctx.fillText(sublabel, labelX, ym + 30);
  ctx.restore();
}

function drawProjectedGapCaliper(ctx, t, dir, label, sublabel, accent, alpha) {
  if (alpha <= 0.01) return;
  const gap = 0.22 + 0.022 * Math.sin(t * 4.4);
  const pTop = project3DToStage([0.82, gap, 0.0], dir);
  const pBot = project3DToStage([0.82, 0.0, 0.0], dir);
  const calX = clamp(pTop.x + 12, 700, 775);
  const yMid = (pTop.y + pBot.y) * 0.5;
  const halfH = Math.max(24, Math.abs(pBot.y - pTop.y) * 0.5);
  drawGapCaliper(ctx, calX, yMid - halfH, yMid + halfH, label, sublabel, accent, alpha);
}

function drawKaraokeCue(ctx, t, cues) {
  if (!cues || !cues.length) return;
  const active = cues.find(c => {
    const s = c.start ?? c.start_s ?? 0;
    const e = c.end ?? c.end_s ?? 0;
    return t >= s && t < e;
  });
  if (!active || !active.words || !active.words.length) return;

  const rawWords = active.words;
  const wordTexts = rawWords.map(w => (typeof w === "string" ? w : String(w.text || "")));
  if (!wordTexts.length || wordTexts.every(w => !w)) return;

  let activeIdx = -1;
  if (typeof rawWords[0] === "object" && rawWords[0] !== null && rawWords[0].start !== undefined) {
    for (let i = 0; i < rawWords.length; i++) {
      const ws = Number(rawWords[i].start ?? 0);
      const we = Number(rawWords[i].end ?? ws);
      if (t >= ws && t < we) {
        activeIdx = i;
        break;
      }
      if (t >= ws) activeIdx = i;
    }
  }
  if (activeIdx < 0) activeIdx = active.active_index ?? 0;
  activeIdx = Math.max(0, Math.min(wordTexts.length - 1, activeIdx));

  ctx.save();
  ctx.direction = "rtl";
  ctx.font = '800 52px "CairoLocal", sans-serif';
  ctx.textBaseline = "middle";

  const spaceW = 20;
  const widths = wordTexts.map(w => ctx.measureText(w).width);
  const totalW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, wordTexts.length - 1);
  const cy = 1480;

  const padX = 44;
  const pillW = Math.min(920, totalW + padX * 2);
  const pillH = 96;
  ctx.fillStyle = "rgba(4, 7, 14, 0.85)";
  ctx.strokeStyle = "rgba(255, 255, 255, 0.16)";
  ctx.lineWidth = 2.0;
  ctx.beginPath();
  ctx.roundRect(540 - pillW / 2, cy - pillH / 2, pillW, pillH, 24);
  ctx.fill();
  ctx.stroke();

  let rx = 540 + totalW / 2;
  ctx.textAlign = "right";
  for (let i = 0; i < wordTexts.length; i++) {
    const isAct = (i === activeIdx);
    const ww = widths[i];
    if (isAct) {
      ctx.fillStyle = "rgba(255, 209, 102, 0.24)";
      ctx.beginPath();
      ctx.roundRect(rx - ww - 10, cy - 34, ww + 20, 68, 12);
      ctx.fill();
    }
    ctx.fillStyle = isAct ? "#FFD166" : "#F8FAFC";
    ctx.shadowColor = "rgba(0,0,0,0.72)";
    ctx.shadowBlur = 8;
    ctx.fillText(wordTexts[i], rx, cy + 2);
    rx -= (ww + spaceW);
  }
  ctx.restore();
}

export function drawOverlay(ctx, t, dur, state) {
  const dir = state._lastDir || evaluateDirector(t, dur, state.variant || "full_v2", state.timing);
  const variant = state.variant || "full_v2";
  const st = dir.shotTime;
  const sd = dir.shotDur;
  const safeFade = (a, b, ramp = 0.24) => {
    if (b <= a) return 0;
    return smooth01((st - a) / ramp) * (1 - smooth01((st - (b - ramp)) / ramp));
  };

  ctx.save();
  ctx.fillStyle = "rgba(255,255,255,0.10)";
  ctx.fillRect(0, 0, 1080, 5);
  ctx.fillStyle = "#FFD166";
  ctx.fillRect(0, 0, 1080 * Math.max(0, Math.min(1, t / Math.max(0.01, dur))), 5);
  ctx.restore();

  if (variant === "opening_a_3d_track") {
    drawTopHeadline(ctx, "قطرة لا تلمس المعدن", "#67E8F9", 285, safeFade(0.0, sd - 0.12, 0.12));
  } else if (variant === "opening_b_micro_dive") {
    drawTopHeadline(ctx, "وسادة بخار مجهرية", "#67E8F9", 215, safeFade(0.0, sd - 0.12, 0.12));
    drawProjectedGapCaliper(ctx, t, dir, "نحو عشر ملم", "فجوة بخار عازلة", "#67E8F9", safeFade(0.9, sd - 0.15));
  } else if (variant === "opening_c_slomo_paradox") {
    drawTopHeadline(ctx, "الأبرد تبخّر… والأسخن تحفظ", "#FFD166", 265, 1 - smooth01((st - (sd - 0.24)) / 0.18));
    drawHairlineLabel(ctx, "نحو 120°", "غليان مباشر", 300, 620, false, "#60A5FA", safeFade(0.45, sd - 0.18));
    drawHairlineLabel(ctx, "فوق 200°", "ارتداد وطفو", 780, 620, true, "#FFAD5A", safeFade(0.45, sd - 0.18));
  } else {
    if (dir.shot === 0) {
      drawTopHeadline(ctx, "الأبرد تبخّر… والأسخن تحفظ", "#FFD166", 268, 1 - smooth01((st - (sd - 0.30)) / 0.22));
      drawHairlineLabel(ctx, "نحو 120°", "غليان سريع", 300, 620, false, "#60A5FA", safeFade(0.45, sd - 0.22));
      drawHairlineLabel(ctx, "فوق 200°", "تطفو لؤلؤة", 780, 620, true, "#FFAD5A", safeFade(0.45, sd - 0.22));
    } else if (dir.shot === 1) {
      drawTopHeadline(ctx, "ترتدّ وتطفو كلؤلؤة!", "#67E8F9", 285, safeFade(0.18, sd - 0.22));
    } else if (dir.shot === 2) {
      const splitT = sd * 0.38;
      drawTopHeadline(ctx, "لا تلمس سطح المعدن!", "#67E8F9", 215, safeFade(0.06, splitT, 0.14));
      drawTopHeadline(ctx, "تحت القطرة مباشرةً", "#67E8F9", 215, safeFade(splitT, sd - 0.18, 0.16));
      drawProjectedGapCaliper(ctx, t, dir, "نحو عشر ملم", "وسادة بخار", "#67E8F9", safeFade(splitT + 0.08, sd - 0.18, 0.16));
    } else if (dir.shot === 3) {
      drawTopHeadline(ctx, "توصيل البخار أبطأ بأكثر من عشرين ضعفاً", "#FFAD5A", 272, safeFade(0.20, sd - 0.22));
      drawHairlineLabel(ctx, "تلامس مباشر", "توصيل سريع", 315, 505, false, "#FFAD5A", safeFade(0.50, sd - 0.22));
      drawHairlineLabel(ctx, "درع بخار", "عزل حراري", 765, 505, true, "#67E8F9", safeFade(0.50, sd - 0.22));
    } else if (dir.shot === 4) {
      drawTopHeadline(
        ctx,
        "تأثير لايدنفروست",
        "#FFD166",
        290,
        safeFade(0.22, sd - 0.22),
        "يتغيّر حسب الحجم وخشونة السطح",
        safeFade(sd * 0.35, sd - 0.22)
      );
    } else if (dir.shot === 5) {
      drawHairlineLabel(ctx, "نحو 120°", "تغلي وتلتصق", 450, 560, false, "#60A5FA", safeFade(0.06, sd - 0.14, 0.14));
    } else if (dir.shot === 6) {
      drawHairlineLabel(ctx, "فوق 200°", "تنزلق بسلاسة", 630, 560, true, "#4ADE80", safeFade(0.06, sd - 0.14, 0.14));
    } else if (dir.shot === 7) {
      drawTopHeadline(ctx, "للستانلس غير المطلي فقط", "#FFD166", 285, safeFade(0.18, sd - 0.65));
      const loopHeadA = smooth01((st - (sd - 0.45)) / 0.35);
      drawTopHeadline(ctx, "الأبرد تبخّر… والأسخن تحفظ", "#FFD166", 268, loopHeadA);
    }
  }

  drawKaraokeCue(ctx, t, state.cues);
}

export default { init, render3D, drawOverlay, computeShotSchedule };
