# Linear Algebra in Game Development — Synthesis from "Mathematics for Game Developers"

Source: 38 local lesson videos (`source/video`), transcribed with faster-whisper `base.en`
(`transcripts/NN_*.txt`), plus homework answer sheets (`source/code/*Answers.pdf`).
References use the form **[Lnn]** = lesson/video number and **[Q x-y]** = Q&A answer sheet section.
Processed map-reduce style in four batches (L01–10, L11–20, L21–28, L29–38); only linear-algebra
content is kept.

---

## Batch 1 — L01–L10: Points, vectors, addition, distance

### Points vs. vectors (same numbers, different meaning)
- A **point / position / position vector** is a location; a **vector** is direction + magnitude.
  Numerically identical — only the meaning (and notation, arrow on top) differs. [L05]
- Game mapping: player/enemy positions = points; velocity, "direction to nearest power-up" = vectors. [L05]
- "Point", "position" and "position vector" are used interchangeably by libraries and forums. [L03]
- Representing points underpins tracking players, spaceships, power-ups, camera movement,
  trajectories, object interactions, collision detection. [L02]

### Algebra of points and vectors
- point + vector = point; vector + vector = vector; **point − point = vector** ("the change needed to
  get from A to B"); adding two points is not meaningful except special cases (midpoint). [L06, Q 1-4]
- Midpoint: (P1 + P2) / 2, identical formula in 1D, 2D, 3D. [L06]
- Vector addition is **associative and commutative** → several direction vectors can be collapsed into
  one (e.g. afternoon + evening temperature change = one total change); this lets engines simplify and
  optimise chains of offsets. Subtraction is neither. [L06, L07]
- In 2D/3D, add/subtract **element-wise**: (1,2)+(3,4)=(4,6); (4,6)−(1,5)=(3,1). Tip-to-tail drawing
  confirms order doesn't matter. [L09]
- Concepts are dimension-independent: "the math shifts, the concepts stay the same." [L06, L08]

### Length and distance
- 1D distance = |P2 − P1|. [L04]
- 2D/3D length = Pythagoras: ‖v‖ = √(x² + y² + z²); e.g. ‖(1,1)‖ = √2 ≈ 1.41. [L10]
- **Distance between two points = length of (P2 − P1)**: subtract first, then measure. [L10, Q 1-8]
  Q&A example: dist((4,−5),(−4,5)) = √164 ≈ 12.81; ‖(3,4,12)‖ = 13. [Q 1-8]

---

## Batch 2 — L11–L20: Normalization, scaling, dot & cross products, angles

### Normalized (unit) vectors [L12, Q 2-1]
- v̂ = v / ‖v‖ — same direction, length exactly 1 (clips/extends the vector onto the unit circle).
  Example: (2,1) → (0.894, 0.447); (0.5,0.25) normalizes to the same direction (floating-point aside). [L12]
- Purpose: keeps calculations "within a specific range"; built into GLSL `normalize`, Unity, three.js. [L12]
- Game uses called out: **movement** (normalized direction × speed × dt), **shaders/lighting**
  (per-vertex normals, tangents, bitangents, normal maps, eye direction), **AI/pathfinding flow
  fields**, **collision response** (physics returns the surface normal; character controller slides
  along walls). [L12]

### Vector scaling & Hadamard product [L13, Q 2-2]
- Scalar × vector scales magnitude, preserves direction (negative scalar flips it).
  displacement = direction × speed × frameTime (ship moving this frame). [L13, Q 2-2]
- Uniform model scaling = multiply every vertex by a scalar; colours as RGB vectors: ×0.5 darkens,
  ×0 → black. [L13]
- Lerp preview: a + (b − a)·t, t ∈ [0,1]. [L13]
- **Hadamard (element-wise) product** a∘b = (aₓbₓ, a_yb_y, a_zb_z): **non-uniform scaling**
  (squash-and-stretch bouncing box in a vertex shader; swaying grass limited to one axis) and
  **colour tinting / channel masking** (white ∘ (1,0,0) = red). Unity names it `Scale`, three.js
  `multiply` vs `multiplyScalar`. [L13, Q 2-2]

### Dot product [L14, Q 2-3]
- a·b = aₓbₓ + a_yb_y (+ a_zb_z) = ‖a‖‖b‖cos θ → a scalar measuring **alignment**.
  Unit vectors: 1 = same direction, 0 = **orthogonal**, −1 = opposite. (1,0)·(0.707,0.707) = 0.707.
- Geometric meaning: **scalar projection** of b onto unit a ((1,0)·(2,1) = 2). Interpretation
  needs normalized directions — why games keep directions normalized.
- v·v = ‖v‖² (Q 2-3).
- Game mechanics:
  - **Enemy/turret field-of-view (vision cone)**: ê = view dir, p̂ = normalize(player − enemy);
    60° FOV → visible if ê·p̂ ≥ cos 30° = 0.866. [L14]
  - **Force along a slope**: project gravity onto slope direction — does a car climb or slide? [L14]
  - **Impact strength**: project velocity onto ground normal (0,1): grazing ≈ 0, head-on = −1 →
    ship explodes. [L14]
  - **Lock-on targeting** & **tower-defense target choice**: dot aim dir with each normalized
    enemy dir, filter by threshold, pick the max (least rotation needed). [Q 2-3]
- Not associative (result is scalar), commutative. [Q 2-3]

### Cross product [L15, Q 2-4]
- a × b = (a_y b_z − a_z b_y, a_z bₓ − aₓ b_z, aₓ b_y − a_y bₓ); (1,0,0)×(0,1,0) = (0,0,1).
- Result ⟂ both a and b (they need not be ⟂ to each other); **order matters** (b×a = −(a×b));
  parallel vectors → zero vector.
- ‖a × b‖ = **area of the parallelogram**; triangle area = ½‖AB × AC‖. [L15, Q 2-4]
- **Handedness**: three.js is right-handed (Z toward viewer); Unity/Unreal left-handed (Z away) —
  hand mnemonic. [L15]
- Game uses: **generating surface normals** from triangle edges for lighting; **area-weighted vertex
  normals** — cross unnormalized edges, average, then normalize so big faces dominate. Plane normal
  from 3 points: (P2−P1)×(P3−P1). [L15, Q 2-4]
- Built into three.js `crossVectors`, Unity `Cross`, Godot `Vector3.cross`, GLSL `cross`. [L15]

### Angles ↔ vectors [L16–L19, Q 3-3]
- Author's view: "what trigonometry gives game development is mostly covered by linear algebra." [L16]
- Radians: 2π = 360°; deg→rad ×π/180. GLSL & three.js APIs expect radians; Unity mixed. [L17]
- Unit circle: point at angle θ = (cos θ, sin θ); sin(θ) = cos(θ − π/2). Trig via LUTs/Taylor
  series on hardware. [L18]
- **Polar ↔ Cartesian**: (r, θ) = (‖v‖, atan2(y, x)); back: (r cos θ, r sin θ). [L19]
- Angle from dot product: v̂·x̂ = cos θ → acos — but acos only covers half the circle
  (cos(π/4) = cos(−π/4)) → use **atan2(y, x)**. [L19, Q 3-3]
- **Top-down character controller**: store heading as an angle; turning left/right = add/subtract
  from θ — far simpler than adjusting a Cartesian vector. [L19, Q 3-3]

### Bridge to matrices [L20]
- "Player, enemy and object positions are often described using matrices… the entire graphics
  pipeline is built around matrix transformations, as objects are transformed through various
  coordinate spaces." Goal: glance at a matrix and visualize what it does.
- Position vectors vs direction vectors ("southwest at 100 km/h" = direction, no position).

---

## Batch 3 — L21–L28: Matrices, transforms, homogeneous coordinates, rotations, quaternions

### Matrix basics & math [L21, L22, Q 4-1, Q 4-2]
- Matrices = "groups of vectors"; rows × columns. Games use **square** matrices almost exclusively:
  **4×4 for 3D** (3×3 sub-block extracted to save memory/time). Vectors are 1×n / n×1 matrices. [L21]
- Add/subtract/scale element-wise (same dimensions). [L22]
- **Matrix multiply = a grid of dot products**: Cᵢⱼ = rowᵢ(A) · colⱼ(B); N×M · M×P → N×P.
  "Matrix–matrix or matrix–vector multiplication is pretty much everything in game development"
  (≈99% of real-world use). Identity matrix = multiply-by-one. [L22]
- Non-square matrices: "can't remember using them in 20 years of game development." [L22]

### Visualizing matrices: columns are basis vectors [L23, Q 4-3]
- A matrix = **linear transformation between two spaces**; transforming a character/sprite is
  really transforming its *space* — the object rotates "as a by-product". [L23]
- Read columns as new x/y axes (basis vectors):
  - [[0,−1],[1,0]] (cols (0,1),(−1,0)) → **90° rotation**: (2,1) ↦ (−1,2).
  - cols (0.707,0.707),(−0.707,0.707) → **45° rotation**, built from cos/sin by hand: (2,1) ↦ (0.707, 2.121).
  - cols (−1,0),(0,1) → **mirror** across y-axis: (1,1) ↦ (−1,1).
  - cols (2,0),(0,3) → **non-uniform scale**: (1,1) ↦ (2,3).
  - cols (1,0),(1,1) → **shear**: (1,1) ↦ (2,1). Shear later explains 4D homogeneous coords. [L23]
- **Composition**: AB = apply B first, then A ("right to left"); one matrix can bake rotate+scale. [L23]
  TRS = C → applied S, then R, then T. [Q 4-3]

### Transforms in engines & homogeneous coordinates [L24, Q 4-4]
- Every scene object stores **position, rotation, scale** (consistent across engines); applied
  **scale → rotate → translate**, i.e. M = T·R·S (Unity's `Matrix4x4.TRS`, three.js `Matrix4.compose`).
  Boss example: scale ×2, rotate to face down y, then translate to its spot. [L24]
- **Translation is not linear**: a 2×2 can't translate a 2D point. Trick: lift points onto the z = 1
  plane and **shear along the extra dimension** → 3×3 with (tₓ, t_y, 1) in the last column ⇒ P + T.
  In 3D: 4×4 with **w**. "A clever trick or gross hack" = **homogeneous coordinates**. [L24]
- **w = 1 for points** (translated), **w = 0 for directions** (shear × 0 → only rotate/scale). [L24, Q 4-4]
- Equivalent affine form: p′ = (RS)·p + t. **Affine transform** = linear transform + translation. [L24, Q 4-4]
- **Graphics pipeline is all 4×4**: local/object space —world matrix→ world space —camera (view)
  matrix→ camera space —projection matrix→ clip coordinates. [L24]
- Why engines store P/R/S separately: fewer scalars than 16; easy to edit in game code; prevents
  invalid TRS (unwanted shear/reflection) — build the matrix only when needed (Unity `Transform`). [L24, Q 4-4]
- Q&A wrong-order demo: model (0,0),(1,0); T=(2,0), R=90°, S=2.
  Correct S→R→T: (2,0),(2,2). Wrong S→T→R: (0,2),(0,4). [Q 4-4]

### Rotation matrices, Euler angles, gimbal lock [L25, Q 4-5]
- 2D rotation from basis vectors: x′ = (cos θ, sin θ), y′ = (cos(θ+π/2), sin(θ+π/2)) = (−sin θ, cos θ)
  ⇒ R = [[cos, −sin],[sin, cos]]. 3D Rz is the same 2D block with z locked; Ry derived similarly
  (right-handed, positive = counter-clockwise by right-hand curl rule). Conventions vary — check your engine. [L25]
- Matrices: + compose by multiplication, intuitive, fit into TRS; − **can't interpolate/blend**,
  hard to extract individual rotations, 9 values. [L25, Q 4-5]
- **Euler angles**: 3 scalars about x, y, z applied in a fixed **order** — three.js default XYZ,
  Unity ZXY → same angles give different orientations. + compact, intuitive (FPS camera pan/tilt,
  UIs for designers); − order-dependent, poor blending, **gimbal lock**. [L25]
- **Gimbal lock**: two gimbal rings align → one degree of freedom lost (Blender Suzanne demo; NASA
  had to handle it). Spaceship pitching 90° can no longer roll. Converting Euler → matrix afterwards
  does **not** fix it. [L25, Q 4-5]

### Complex numbers as 2D rotation [L26, Q 4-6]
- Multiply by i = rotate 90°: i(3+i) = −1+3i; i² = −1 = 180°. Multiplying by cos θ + i sin θ rotates
  by θ: (0.707+0.707i)(3+i) = 1.414+2.828i (45°). Stepping stone to quaternions. [L26]

### Quaternions [L27, Q 4-7]
- q = a + bi + cj + dk, stored as (x, y, z, w) with real part in **w**. Axis-angle →
  **q = (sin(θ/2)·n̂, cos(θ/2))**; unit quaternion (normalize over 4 components). [L27, Q 4-7]
- Composition q₁q₂ = apply q₂ then q₁; product: w = w₁w₂ − v₁·v₂, v = w₁v₂ + w₂v₁ + v₁×v₂
  (dot **and** cross product inside). Identity (0,0,0,1); inverse of unit q = negate vector part. [L27]
- Rotate a vector: promote to (x,y,z,0), **sandwich product q v q⁻¹**; the half angle exists because
  the sandwich applies the rotation twice while cancelling the w-rotation. [L27, Q 4-7]
- **Interpolation**: lerping unit vectors shortens them; renormalizing fixes length but angular
  velocity isn't constant — you must move along the sphere → **slerp(q₁,q₂,t) = (q₂q₁⁻¹)ᵗ q₁**. [L27]
- Advantages: no gimbal lock, compact (4 numbers), composable, smooth blending. [Q 4-7]
- **When to use which** (author's practice):
  Euler → designer-facing UIs, FPS camera (2 axes), readable code;
  Matrices → required by the graphics system; **look-at camera** by setting basis vectors directly;
  Quaternions → full-freedom **spaceship controller**, **blending skeletal animations** (slerp). [L27]
- Rotors / exterior (Grassmann) algebra: same math, rotations in planes; cross product is really a
  bivector. [L27]
- Reading a quaternion: (1,0,0,0)=180° about x, (0,0,0,1)=identity; mixed values ≈ weighted blend. [L27]
- Lerped normals are fine for small differences — triangle normals interpolated and renormalized in
  the fragment shader. [Q 4-7]

### L28 (Logic/bit-flags intro) — no linear-algebra content.

---

## Batch 4 — L29–L38: (logic skipped) Interpolation through a linear-algebra lens

### L29–L31 (logical/bitwise operators, bit flags) — no linear-algebra content (scanned; no vector/matrix terms).

### Lerp as a vector operation [L32, L33, L34]
- **lerp(a, b, t) = a + t·(b − a)** — "view it through linear algebra": a is a position vector,
  (b − a) a direction vector, t slides along it. Works identically for 1D, 2D, 3D
  (e.g. a=(10,20), b=(20,10), t=0.25 → (12.5,17.5)). Named `Lerp` (Unity, three.js, HLSL/Cg) or `mix` (GLSL). [L33]
- Inverse lerp t = (p − a)/(b − a) (clamped) and **remap** = invLerp then lerp: explosion damage
  falls from 500 HP to 0 between 10 m and 15 m; healing spell falls off with distance; LOD by camera
  distance. [L33]
- Shaping functions (t², smoothstep 3t² − 2t³, elastic) reshape t; **t outside [0,1] = extrapolation
  along the line through a and b** (elastic overshoot). Gun recoil = parabola shaping a rotation. [L34]
- Safe to lerp: positions, size, RGB colour (a point in RGB "space"), alpha, volume, health. [L34, L35]

### Where lerp fails: vectors and rotations [L35, L37, Q 4-7]
- Lerp assumes a **linear relationship** (Cartesian space is linear → positions are safe). [L35]
- **Unit vectors**: lerp shortens them; at 180° apart lerp gives a **zero vector** at t = 0.5
  ((−1,0)→(1,0)) — "can really break your math and cause runtime bugs." [L35, L37]
- **nlerp** = normalize(lerp) — cheap (hardware rsqrt), good for small angles; how **normals are
  interpolated across a mesh**; but non-constant angular velocity (bunches up at the ends). [L37]
- **slerp** — travel along the sphere surface: shortest path, constant angular velocity, costlier.
  Unity & Godot provide `Vector3.Slerp`; three.js Vector3 does not (Quaternion slerp exists). [L37]
- **Euler angles & rotation matrices can't be lerped** — even renormalizing basis vectors gives a
  broken rotation; use quaternions. [L35, L25, L27]

### Change of space before interpolating [L36, L38]
- RGB lerp yellow (1,1,0) → blue (0,0,1) at t=0.6 = (0.4,0.4,0.6): dark purple — RGB is a 3D cube
  (R,G,B as x,y,z axes) that doesn't match perception. [L36]
- Same idea as Cartesian vs polar: interpolating (1,0)→(−1,0) in polar space arcs around the circle. [L36]
- Fix = **transform → lerp → transform back**: sRGB→linear (pow 2.2), HSL/HSV (three.js `Color.lerpHSL`),
  **OKLab = "a couple of matrix multiplications and a power function."** [L36]
- **Log-lerp** for scale/zoom: exp(lerp(log a, log b, t)) — perceptually smooth 20× box growth. [L38]

---

## Reduce — cross-cutting themes for the deck

1. **Points vs vectors** is the core mental model: positions are points, motion/orientation are
   vectors; point − point = vector; w = 1 vs w = 0 is the same distinction inside 4×4 matrices. [L05, L06, L24]
2. **Dot product = "how aligned?"** → vision cones, lock-on, turret targeting, slopes, impact force,
   lighting with normals; it is also the atom of matrix multiplication and of quaternion products. [L14, L22, L27, Q 2-3]
3. **Cross product = "what's perpendicular / how big?"** → face & vertex normals, triangle area,
   handedness conventions. [L15, Q 2-4]
4. **Matrices = transformed basis vectors** → rotate/scale/mirror/shear by reading columns;
   composition right-to-left; TRS order; homogeneous 4×4 for translation; pipeline local → world →
   camera → clip. [L23, L24]
5. **Rotations are the hard part**: matrices (can't blend), Euler (order, gimbal lock), quaternions
   (slerp, no gimbal lock) — use each where it fits. [L25, L27]
6. **Interpolation is linear algebra**: lerp = a + t(b − a); vectors need nlerp/slerp; switching
   spaces (polar, linear RGB, OKLab via matrices, log) fixes perceptual problems. [L33–L38]
7. **Practical habits**: keep directions normalized; know your engine's handedness, Euler order, and
   radians vs degrees; store P/R/S separately and build matrices late; rely on library functions
   (normalize, dot, cross, slerp, TRS) and focus on *what they give you*. [L12, L15, L17, L24, L25]

### Q&A-sourced worked examples available for slides
- Lock-on & tower-defense targeting via max dot product [Q 2-3]
- Triangle area ½‖AB × AC‖; plane normal from 3 points [Q 2-4]
- Movement = v̂ · speed · Δt; Hadamard colour tint [Q 2-2]
- TRS correct vs wrong order with numeric points [Q 4-4]
- Spaceship pitching 90° → gimbal lock prevents roll [Q 4-5]
- Half-angle reason for quaternions (sandwich applies twice) [Q 4-7]
- Polar heading for smooth turning; atan2 vs acos [Q 3-3]
