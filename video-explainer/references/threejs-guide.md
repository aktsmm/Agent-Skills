# 3D & Hybrid mode (Three.js stage + 2D HUD)

Use `assets/template_engine_3d.html` (prepared with `scripts/setup_3d.mjs`) when the brief selects **3D motion** or **Hybrid (3D key scenes + 2D detail)**. It shares the exact `window.__XV` contract, `FIT` timing block, captions, SRT/VTT/TXT export, and `narration.py` / `mix.py` pipeline with the 2D engine.

## 1. Choosing Visual Mode & Look Preset

| Mode | When to choose | Template |
|---|---|---|
| **2D diagram (default)** | Dense comparisons, tables, workflows, step-by-step procedures, real demo recordings (Pattern C) | `assets/template_engine.html` |
| **3D motion** | Concept intros, architecture flythroughs, launch/showcase explainers where spatial depth and camera motion carry the story | `assets/template_engine_3d.html` |
| **Hybrid** | Opening hero + architecture overview in 3D, paired with flat 2D scenes for numbers, tables, or zoomed screenshots | `assets/template_engine_3d.html` (omit `draw3d` on 2D scenes) |

### Built-in 3D Look Presets (`const LOOK = ...`) & FX Tiers (`const FX = ...`)

- **Look (`LOOK`)**:
  - **`'dark-neon'`**: Deep space navy (`#060B19`), glowing nodes, emissive rim light, frosted dark caption cards. Best for AI, security, cloud infrastructure, and developer topics.
  - **`'clean-studio'`**: Bright studio background (`#F4F7FB`), matte layered plates and cards, crisp navy typography. Best for business workflows, executive overviews, and architecture decks.
- **FX Tier (`FX`)**:
  - **`'standard'` (default, fast)**: Smooth 3D `TubeGeometry` links, lit 3D nodes, and leader-line HUD callouts with minimal render overhead.
  - **`'rich'` (showcase quality)**: Adds screen bloom glow (`dark-neon`), inline Fresnel holographic rim shaders, pulsing ground rings, floating ambient space dust (`ambientParticles3d`), and radial backdrop vignette. Heavy post-effects are **automatically skipped during `check` and `render.mjs mp4 --draft`** so iteration stays fast.

## 2. Setup in Step 4

Run `setup_3d.mjs` once per work folder. It verifies Three.js `r170` against its pinned SHA-256, writes `<work_dir>/vendor/three.global.js` + `THREE-LICENSE.txt` (works both via `render.mjs` HTTP server and `file://` double-click), and copies `template_engine_3d.html`:

```bash
node "$S/scripts/setup_3d.mjs" "$W" --html "$W/{slug}.html" --preset dark-neon --fx standard   # or --fx rich
python3 "$S/scripts/check_env.py" --lang ja --mode 3d --backend none  # substitute the chosen TTS backend for speech
```

If headless WebGL is unavailable on a GPU-less host, set `XV_GL=swiftshader` (`_browser.mjs` also retries automatically with SwiftShader when WebGL scenes are detected).

## 3. Spatial Direction (decide in Step 2 Storyboard before coding)

Great 3D explainers come from **camera choreography + spatial metaphor**, not spinning random shapes:

1. **Translate structure into 3D space**:
   - Layered architecture -> 2-4 floating plates (`plate3d`) stacked along `Y`
   - Pipeline / event flow -> 3D nodes (`node3d`) connected by curved paths with moving light packets (`flowLink3d`)
   - Hub & spokes -> central core (`octa` / `sphere`) with surrounding satellite nodes and camera orbit
2. **Choreograph the camera to the action** using scene time for silent beats or `L(i)` for speech. Hold still when that aids reading.
   - Wide overview at `0s` -> dolly into the active node at `L(1)` (`camDolly`)
   - Flat top-down view -> tilt into 3D perspective (`camTiltUp`) to reveal hidden layers
   - Slow continuous orbit (`camOrbit`, `speed: 0.10..0.16`) while holding focus on the center
3. **Keep text and product icons in the 2D HUD layer**:
   - Never render paragraphs or small CJK text as 3D meshes; perspective distortion blurs strokes.
   - Project 3D coordinates to `1920x1080` screen space via `const p = st.project(x, y, z)` inside `draw(ctx, t, st)`, then draw crisp 2D `chip()`, `rbox()`, `text()`, and official icons `oi()` clamped inside the safe area (`x: 220..1700, y: 120..820`).

## 4. Strict Determinism & Memory Rules

`render.mjs mp4` seeks directly to arbitrary timestamps `t`. Breaking determinism causes flicker or broken motion:

- **Pure function of `t`**: never use `THREE.Clock`, `performance.now()`, `requestAnimationFrame` deltas, `Math.random()`, or state accumulated from previous frames.
- **Seeded randomness**: use `const rnd = rng(42);` inside `draw3d` or `setup3d` so particle/star positions are identical every frame.
- **In spoken scenes anchor to narration**: drive entrances and camera keyframes from `L(0)`, `L(1)`, `IN(t, L(i), dur)` so `narration.py fit` keeps camera moves locked to the voice.
- **GPU memory**: built-in helpers (`stageFloor`, `plate3d`, `node3d`, `flowLink3d`) share unit geometries and register transient materials via `st.own(...)`, which the engine disposes after every frame. If you allocate custom `BufferGeometry` or `Material` inside `draw3d(st, t)`, wrap it in `st.own(...)`, or allocate it once inside `setup3d(st)` and only update `position` / `rotation` / `scale` in `draw3d(st, t)`.

## 5. Built-in 3D Helpers Quick Reference

| Helper | Usage |
|---|---|
| `camOrbit(st.camera, t, { radius, height, angle0, speed, target, fov })` | Smooth orbital camera around `target` |
| `camDolly(st.camera, t, [[atSec, [px,py,pz], [tx,ty,tz], fov?], ...], moveDur)` | Smooth eased camera transitions anchored to `0`, `L(1)`, etc. |
| `camTiltUp(st.camera, t, startSec, dur, { from, to, target })` | Reveal layers by tilting from top-down into 3D perspective |
| `stageFloor(st, { y, size, divisions })` | Look-matched perspective grid floor |
| `plate3d(st, { x, y, z, w, h, d, color, rise, opacity })` | Floating translucent tier plate with wireframe edge |
| `node3d(st, { pos:[x,y,z], size, color, shape:'box'\|'octa'\|'sphere'\|'cylinder', glow, scale, t })` | Lit 3D node (adds Fresnel rim & ground pulse ring when `FX === 'rich'`) |
| `flowLink3d(st, { from, to, arc, radius, color, progress, packets, speed, t })` | Curved 3D `TubeGeometry` pipe with glowing data packets + halo |
| `ambientParticles3d(st, t, { count, spread, seed, force })` | Deterministic floating dust particles (automatic in `FX === 'rich'`; disable per scene with `particles: false`) |
| `st.project(x, y, z)` | Returns `{ x, y, z, visible }` in `1920x1080` 2D coordinates for crisp HUD labels |
| `callout3d(ctx, st, [x,y,z], [bx,by], label, { sub, color, progress })` | Projects `[x,y,z]` and draws target ring + animated 2-segment leader line + safe-area-clamped HUD card |

## 6. Fast 15 fps Draft Preview -> 24 fps Final Cut

- **Check WebGL & safe area first**: `node "$S/scripts/render.mjs" check "$W/{slug}.html"` verifies both 2D text safe-area bounds and that every 3D scene renders non-blank WebGL pixels.
- **15 fps draft preview** (960x540 @ 15 fps, ~3-4x faster than full render) to inspect camera pacing and motion:
  ```bash
  node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --draft --out "$W/{slug}_draft.mp4"
  ```
- **Final production render**: defaults to **24 fps** (`1920x1080`, smooth cinematic motion with 20% fewer frames than 30 fps; pass `--fps 30` only when explicitly requested).
- **Delivery & recovery**: when copying deliverables to `./output/`, include `$W/vendor/` (`three.global.js` and `THREE-LICENSE.txt`) next to the editable HTML so `./output/{slug}.html` opens standalone. If a work folder is lost later, re-run `node "$S/scripts/setup_3d.mjs" "$W"` to recreate `vendor/`.
