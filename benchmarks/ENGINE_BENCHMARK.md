# CPU-Only 3D & Video Engine Benchmark (`ENGINE_BENCHMARK`)

Measured on **4 vCPU Intel Xeon @ 2.00GHz, 15GB RAM, no GPU (`/dev/dri` absent)** — zero paid APIs, 100% offline.

## 1. Live Measured Benchmarks (Isolated CPU Tests)

| Engine | 3D Resolution | Output | Time / Frame | Throughput | Projected 35s (1,050 frames) | Peak Mem |
|---|---|---|---|---|---|---|
| **WebGL2 GLSL 3D PBR simple probe (`scale=0.5`)** | `540×960` | `1080×1920` (native overlay) | `178.2 ms` | `5.6 fps` | `~3.1 min` (`187s`) | Low |
| **WebGL2 GLSL 3D PBR simple probe (`scale=0.667`)** | `720×1280` | `1080×1920` (native overlay) | `259.8 ms` | `3.8 fps` | `~4.5 min` (`273s`) | Low |
| **WebGL2 GLSL 3D PBR simple probe (`scale=1.0`)** | `1080×1920` | `1080×1920` | `481.9 ms` | `2.1 fps` | `~8.4 min` (`506s`) | Low |
| **WebGL2 `leidenfrost_cinema_3d` (unopt. 80-step SDF, `0.667`)** | `720×1280` | `1080×1920` | `~5550 ms` | `0.18 fps` | `~97 min` | Low |
| **WebGL2 `leidenfrost_cinema_3d` (48-step bounded SDF, `0.667`)** | `720×1280` | `1080×1920` | `~2850 ms` | `0.35 fps` | `~50 min` | Low |
| **WebGL2 `leidenfrost_cinema_3d` (Analytical raytrace, `0.667`)** | `720×1280` | `1080×1920` | `~1042 ms` | `0.96 fps` | `~18.2 min` | Low |
| **WebGL2 `leidenfrost_cinema_3d` (Hoisted analytical, `0.667`)** | `720×1280` | `1080×1920` | `~719 ms` | `1.39 fps` | `~12.6 min` | Low |
| **WebGL2 `leidenfrost_cinema_3d` (Hoisted analytical, `0.50`)** *(Selected)* | `540×960` | `1080×1920` (native overlay) | **`~478 ms`** | **`2.09 fps`** *(incl. fall frames)* | **`~8.4 min` (`502s`)** | Low |
| **Canvas2D/3D (`R0001 v1` baseline)** | `1080×1920` | `1080×1920` | `~109 ms` | `9.17 fps` | `~1.9 min` (`115s`) | Low |
| **Blender 4.0.2 Cycles CPU (`samples=16`, no OIDN)** | `1080×1920` | `1080×1920` PNG | **`37.41 s`** | `0.027 fps` | **`~10.9 hours` (`654.7 min`)** | `177.2 MB` |

> **Engineering Verdict:** Moving from 80-step SDF raymarching (`0.18 fps`) to exact hoisted analytical 3D raytracing (`2.09 fps` at `scale=0.50` steady-state over Shot 0 fall frames; **`11.6×` speedup** and **`78×` faster** than Blender Cycles CPU `0.027 fps`) enables full 35s cinematic True-3D reels (refraction, rectangular softboxes, caustics, soft shadows, volumetric steam, micro-dives, 3D cutaways) locally on CPU-only MUSE machines with crisp native `1080×1920` `CairoLocal` typography. Note: `render_fps` over short 15-frame clips includes browser launch + Frame 0 SwiftShader JIT (`~1.5–1.9s`); steady-state throughput on sky-skipped shots is higher. Blender CLI (`src/visual/engines/blender_cli.py`) stays installed as an optional engine for hero stills or GPU-equipped MUSE workstations.

## 2. Candidate Ecosystem Comparison (Licenses & Commercial Output Rights)

| Tool / Library | License | Commercial Ad Output? | CPU Compatibility | Best Factory Role |
|---|---|---|---|---|
| **WebGL2 GLSL ES 3.00** (`engines/webgl_3d.py`) | First-party MIT / Browser native | YES | Excellent (SwiftShader) | **Primary 3D cinema engine** |
| **Canvas2D** (`engines/canvas2d.py`) | First-party MIT / Browser native | YES | Excellent (`9.2 fps`) | Editorial/motion-graphics reels |
| **Blender 4.0+** (`engines/blender_cli.py`) | GPL-3.0 (outputs 100% owned) | YES | Slow on CPU Cycles; hero stills / GPU EEVEE | Optional photoreal / cutaway |
| **Three.js** + `postprocessing` + `three.quarks` | MIT | YES | Good via SwiftShader | Multi-object exploded views / 3D worlds (next upgrade) |
| **Babylon.js** | Apache-2.0 | YES | Good via SwiftShader | Alternative WebGL scene graph |
| **Godot 4** | MIT | YES | Movie Maker CPU slow for PBR | Future rigid-body miniature worlds |
| **Manim CE** | MIT | YES | Moderate; bloat (`partial_movie_files`) | Optional math-equation reels |
| **Anime.js** | MIT | YES | Instant | Optional Canvas2D easing choreography |
| **FFmpeg 6.1+** | LGPL/GPL CLI | YES | Excellent | Muxing, loudness, `freezedetect`, encoding |
| **OpenCV** | Apache-2.0 | YES | Good (heavy wheel) | Optional; replaced by NumPy+Pillow+FFmpeg |
| **PyBullet / Taichi** | zlib / Apache-2.0 | YES | Good (trajectory precompute) | Future multi-body / fluid data baking |
