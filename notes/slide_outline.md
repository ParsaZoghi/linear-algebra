# Slide Outline — Linear Algebra in Game Development (14 slides, ~14 min)

Built from `notes/linear_algebra_synthesis.md`. Pacing: ~1 min per slide; speaker notes are
100–130 words each (~130 wpm). `build_presentation.py` parses this file, so keep the field labels
(`Kicker`, `Visual`, `Formula`, `Refs`, `Bullets`, `Notes`) and the `## Slide N — Title` headings intact.
`Visual` names a figure (`figures/<name>.png`) or a native layout (`native:<name>`).

---

## Slide 1 — Linear Algebra in Game Development
Kicker: MATHEMATICS FOR GAME DEVELOPERS · DISTILLED
Visual: native:title
Formula: Vectors · Dot & Cross · Matrices · Homogeneous Coordinates · Quaternions · Interpolation
Refs: 38 lessons (L01–L38) + homework Q&A sheets
Bullets:
- Vectors, matrices and quaternions behind every frame
Notes:
Today I want to show that linear algebra is not an abstract prerequisite for game development. It is the language a game engine speaks every single frame. Everything in this talk comes from a thirty-eight lesson course called Mathematics for Game Developers, plus the worked homework answers that ship with it. I distilled roughly six hours of video into the parts that are genuinely linear algebra: vectors, dot and cross products, matrices, homogeneous coordinates, rotations, quaternions and interpolation. For each idea I will pair the operation with a concrete game mechanic shown in the course, so you see not only the formula but the moment it lands on screen. The goal is intuition you can reuse. Let's begin with the core mental model.

## Slide 2 — Why Linear Algebra Powers Game Engines
Kicker: CORE MENTAL MODEL
Visual: points_vectors
Formula: B − A = v      A + v = B
Refs: L05, L06, L20, L23, L24
Bullets:
- Points are places; vectors are direction plus magnitude
- Same numbers, different meaning: interpretation is everything
- Point minus point gives the vector from A to B
- Matrices transform whole spaces, not single objects
- The render pipeline is a chain of 4×4 matrices
Notes:
The most useful idea in the whole course is the difference between a point and a vector. A point is a place: the player's position, an enemy's position. A vector is a direction with a magnitude: the player's velocity, or the direction to the nearest power-up. Numerically they are identical, just two or three numbers, and the instructor stresses that only the interpretation differs. That gives us a small algebra. A point plus a vector is a new point, and subtracting two points gives the vector between them, which is how almost every spatial query starts. Matrices take this one level up: instead of moving one point, they transform an entire space. And the rendering pipeline is literally a chain of those matrix transforms.

## Slide 3 — Vectors Drive Movement and Distance
Kicker: PILLAR 1 · VECTORS
Visual: movement
Formula: ‖v‖ = √(x² + y² + z²)      v̂ = v / ‖v‖
Refs: L10, L12, L13, Q 1-8, Q 2-1, Q 2-2
Bullets:
- Distance is the length of B − A, via Pythagoras
- Normalizing keeps direction and makes length exactly one
- Each frame: position += v̂ · speed · Δt
- Element-wise product gives squash-and-stretch and colour tints
- Surface normals let character controllers slide along walls
Notes:
Vectors show up the moment anything moves. To measure how far away an enemy is, subtract the two positions and take the length of the result; that is just Pythagoras extended to three dimensions. Normalizing divides a vector by its own length, so you keep the direction but the length becomes exactly one. Why does that matter? Because movement becomes clean: every frame you add the unit direction times speed times frame time, and the ship moves at the same speed whatever its heading or frame rate. The course also shows element-wise multiplication, the Hadamard product, used for squash-and-stretch effects and colour tinting. And when the physics system hands you a surface normal, that unit vector is what lets a character slide along a wall.

## Slide 4 — Dot Product: "How Aligned Are We?"
Kicker: PILLAR 2 · DOT PRODUCT
Visual: vision_cone
Formula: a · b = ‖a‖‖b‖ cos θ      cos 30° ≈ 0.866
Refs: L14, L19, Q 2-3
Bullets:
- a · b = ‖a‖‖b‖ cos θ: one alignment score
- Unit vectors: 1 aligned, 0 perpendicular, −1 opposite
- Vision cone: player seen when ê · p̂ ≥ cos(FOV/2)
- Lock-on and turret targeting pick the highest score
- Projection measures force along slopes and impact strength
Notes:
If I had to pick one operation that appears everywhere, it is the dot product. Multiply matching components, add them up, and you get one number equal to the two lengths times the cosine of the angle between them. With unit vectors it becomes a pure alignment score: one means same direction, zero means perpendicular, minus one means opposite. The course's flagship example is an enemy turret with a sixty-degree field of view. Take its view direction, take the normalized direction to the player, dot them, and compare against the cosine of thirty degrees, about zero point eight six six. No trigonometry at runtime, just a comparison. The homework extends this to lock-on and tower-defense targeting, and projection handles slopes and collision impact.

## Slide 5 — Cross Product: Normals, Area and Handedness
Kicker: PILLAR 3 · CROSS PRODUCT
Visual: cross_product
Formula: n = (B − A) × (C − A)      area = ½‖n‖
Refs: L15, Q 2-4
Bullets:
- a × b is perpendicular to both input vectors
- Order matters: b × a = −(a × b)
- Its length equals the parallelogram's area
- Triangle edges crossed give the face normal for lighting
- Unity and Unreal are left-handed; three.js is right-handed
Notes:
Where the dot product returns a number, the cross product returns a new vector that is perpendicular to both inputs. The two inputs don't need to be perpendicular themselves, but the order matters: swap them and the result flips. Its length is the area of the parallelogram the two vectors span, so half of it is the area of a triangle. The killer application is mesh lighting. Take two edges of a triangle, cross them, and you have the face normal the shader needs. The course adds a neat trick: average the un-normalized face cross products before normalizing, and larger faces get more weight in the vertex normal. One warning: which way the result points depends on handedness. Unity and Unreal are left-handed, three.js is right-handed.

## Slide 6 — Matrices: Columns Are the New Axes
Kicker: PILLAR 4 · MATRICES AS TRANSFORMATIONS
Visual: basis_transforms
Formula: R(θ) = [ cos θ  −sin θ ;  sin θ  cos θ ]
Refs: L21, L22, L23, L25, Q 4-3
Bullets:
- A matrix is a linear transformation of an entire space
- Each column shows where a basis vector lands
- Rotate, scale, mirror or shear by choosing new axes
- Matrix times vector is a stack of dot products
- Games mostly use square 3×3 and 4×4 matrices
Notes:
Matrices look like opaque grids of numbers, but the course gives one key that unlocks them: read the columns as basis vectors. The identity matrix is just the ordinary x and y axes. Replace the first column with zero-one and the second with minus-one-zero, and you have rotated space by ninety degrees, so the point two-one lands at minus-one-two. Stretch the columns and you scale; flip one and you mirror; tilt one and you shear. Build the columns from cosine and sine and you derive the standard rotation matrix yourself. Rotating a sprite is really rotating its space; the sprite follows. Mechanically, multiplying a matrix by a vector is just a stack of dot products, which is why matrix multiplication is almost all of real game math.

## Slide 7 — Composition and the TRS Order
Kicker: PILLAR 5 · TRANSFORMATION PIPELINE
Visual: trs_order
Formula: M = T · R · S      p′ = T(R(S·p))
Refs: L23, L24, Q 4-3, Q 4-4
Bullets:
- AB means apply B first, then A: right to left
- Every object stores position, rotation and scale
- Scale, then rotate, then translate: M = T · R · S
- The wrong order puts the object somewhere else
- Unity's Matrix4x4.TRS encodes this exact order
Notes:
Because matrices compose by multiplication, one matrix can bake several transformations together, but the order is read right to left: AB means apply B first, then A. Game engines exploit this for every object, each of which stores a position, a rotation and a scale. The course's boss example scales the boss to twice the size, rotates it to face the right way, and finally translates it into the level. That is T times R times S. The homework makes the danger concrete. A two-point model scaled by two, rotated ninety degrees and moved two units right should end at two-zero and two-two. Translate before rotating and it ends up at zero-two and zero-four instead. Unity even names its helper TRS to reflect this order.

## Slide 8 — Homogeneous Coordinates: From Local to Clip Space
Kicker: PILLAR 6 · COORDINATE SPACES
Visual: native:pipeline
Formula: M · (x, y, z, 1) = (R·S)·p + t
Refs: L24, Q 4-4
Bullets:
- A 3×3 linear matrix cannot translate a 3D point
- Add a w dimension: translation becomes a shear
- w = 1 moves points; w = 0 protects directions
- One 4×4 affine matrix holds scale, rotation and translation
- Pipeline: local → world → camera → clip space
Notes:
There is a catch with translation: it isn't linear, so no three-by-three matrix can move a 3D point. The course's elegant explanation is to lift every point into one extra dimension, sitting on the plane w equals one, and then shear along that new axis. The shear slides every point by the same offset, which is exactly a translation. That is homogeneous coordinates, and it's why engines quietly turn 3D vectors into four-component vectors. Points get w equals one and are translated; directions get w equals zero, so the shear is multiplied away and they are only rotated and scaled. The payoff is the rendering pipeline: a model in local space is multiplied by the world matrix, then the camera matrix, then the projection matrix into clip space.

## Slide 9 — Rotations: Euler Angles and Gimbal Lock
Kicker: PILLAR 7 · ROTATIONS
Visual: gimbal
Formula: Euler (x, y, z) → Rx, Ry, Rz: order matters
Refs: L25, Q 4-5
Bullets:
- Rotation matrices compose cleanly but cannot be blended
- Euler angles: three angles applied in a fixed order
- three.js defaults to XYZ; Unity uses ZXY
- Gimbal lock: two rings align, one axis disappears
- A ship pitched 90° can no longer roll
Notes:
Rotation is where game math gets hard, and the course compares the representations honestly. Rotation matrices come straight from the basis-vector idea, compose by multiplication and slot into TRS, but you can't blend between two of them. Euler angles store just three angles, which designers love, and they're perfect for a first-person camera that only pans and tilts. But they are applied in an order, and engines disagree: three.js defaults to XYZ, Unity uses ZXY, so the same three numbers produce different orientations. Worse is gimbal lock. In the Blender demo, rotating one ring ninety degrees lines it up with another, and both now spin the model the same way. A spaceship that pitches straight up loses its roll axis. Converting to a matrix afterwards doesn't help.

## Slide 10 — Quaternions: Rotation Without Gimbal Lock
Kicker: PILLAR 8 · QUATERNIONS
Visual: native:quaternion
Formula: q = ( sin(θ/2)·n̂ , cos(θ/2) )
Refs: L26, L27, Q 4-6, Q 4-7
Bullets:
- Built from axis n̂ and angle θ; stored (x, y, z, w)
- Compose by multiplying; inverse negates the vector part
- Rotate with the sandwich product: hence the half angle
- The product uses both dot and cross products inside
- Slerp blends skeletal animations and spaceship orientation
Notes:
Quaternions fix those problems. The course builds up to them through complex numbers, where multiplying by i rotates a point ninety degrees in the plane. A quaternion extends that to three imaginary parts plus a real part, stored as x, y, z, w. You build one from an axis and an angle, using sine and cosine of half the angle. To rotate a vector you sandwich it: q times v times q-inverse. The sandwich applies the rotation twice while cancelling the unwanted fourth-dimensional part, which is why the angle is halved. Notice the quaternion product is built from our old friends, a dot product and a cross product. The results: no gimbal lock, only four numbers, easy composition, and smooth slerp blending for skeletal animation and free-flying spaceships.

## Slide 11 — Interpolation Is Linear Algebra Too
Kicker: PILLAR 9 · LERP, NLERP, SLERP
Visual: interpolation
Formula: lerp(a, b, t) = a + t·(b − a)
Refs: L33, L35, L36, L37, L38, Q 4-7
Bullets:
- Lerp is a position plus t times a direction
- Lerped unit vectors shrink; opposite vectors hit zero
- nlerp renormalizes: cheap, used for mesh normals
- slerp follows the sphere at constant angular speed
- Change space first: OKLab colours, log-scale zoom
Notes:
The course's interpolation chapter is linear algebra in disguise. Lerp is a position plus t times a direction vector, and it works for positions in any dimension. Apply it to unit vectors, though, and the in-between results shrink toward the centre; if the vectors point in opposite directions, the halfway point is the zero vector, which can crash your maths. Normalizing afterwards, nlerp, is cheap and is how shaders interpolate normals across a triangle, but the angular speed isn't constant. Slerp walks along the sphere itself at constant speed. The same thinking applies to colour: lerping yellow to blue in RGB goes through a muddy purple, while converting to OKLab, which is just a couple of matrix multiplies, gives a clean gradient.

## Slide 12 — Practical Workflow: Right Representation for the Job
Kicker: PRACTICAL WORKFLOW
Visual: native:workflow
Formula: Let the library do the arithmetic: normalize · dot · cross · TRS · slerp
Refs: L12, L15, L24, L25, L27, L37
Bullets:
- Designer UI, FPS camera | Euler angles | Readable; only two axes
- Rendering, look-at camera | 4×4 matrices | GPU needs them; set basis vectors
- Free flight, animation blending | Quaternions | No gimbal lock; slerp
- Object transforms | Separate P, R, S | Build the TRS matrix late
- Blending directions | nlerp or slerp | Keep vectors unit length
Notes:
So how do you actually work with all this? The course's practical advice is that you will use every representation, each where it fits. Euler angles for anything humans edit, like inspector fields, and for a first-person camera that only needs two axes. Matrices whenever you talk to the graphics system, and for a look-at camera, where you simply set the basis vectors. Quaternions for full freedom of rotation, like a spaceship, and for blending skeletal animations with slerp. Engines also store position, rotation and scale separately and only build the four-by-four matrix when needed; it's smaller, easier to edit, and it can't accidentally contain shear. And finally, don't hand-roll the maths. Every engine ships normalize, dot, cross and slerp; your job is knowing what each gives you.

## Slide 13 — Common Pitfalls in Engine Math
Kicker: COMMON PITFALLS
Visual: native:pitfalls
Formula: Most "math bugs" are convention bugs: check your engine's docs
Refs: L14, L15, L17, L19, L24, L25, L35
Bullets:
- Forgetting to normalize before dot-product checks | Thresholds like 0.866 assume unit vectors
- Mixing handedness or Euler order between tools | Unity ZXY vs three.js XYZ: check the docs
- Passing degrees where the API expects radians | Convert: radians = degrees × π / 180
- Multiplying transforms in the wrong order | Compose as M = T · R · S
- Lerping Euler angles or rotation matrices directly | Convert to quaternions, then slerp
Notes:
Here are the bugs the course warns about most. First, unnormalized vectors: a dot-product threshold like zero point eight six six only means something for unit vectors. Second, conventions. Unity and three.js disagree on handedness and on Euler order, so data moving between tools can rotate the wrong way. Third, units: GLSL and three.js expect radians, Unity mixes degrees and radians, and designers type degrees. Fourth, transform order: T times R times S is not interchangeable. Fifth, interpolating rotations naively; Euler angles and matrices simply do not lerp, so convert to quaternions. A bonus one from the trigonometry lessons: to get an angle from a direction, use atan2 of y and x, because arc-cosine only covers half the circle.

## Slide 14 — Summary and Key Takeaways
Kicker: KEY TAKEAWAYS
Visual: native:summary
Formula: Know what each operation gives you; the engine does the arithmetic.
Refs: Synthesis of L01–L38 and Q&A sections 1–6
Bullets:
- Points versus vectors is the foundational mental model
- Dot measures alignment; cross gives perpendiculars and area
- Matrices are basis vectors, composed as T · R · S
- Homogeneous w carries objects from local to clip space
- Quaternions and slerp make rotations robust and smooth
Notes:
To wrap up. Everything rests on one distinction: points are places, vectors are directions with magnitude. The dot product answers how aligned two things are, which powers vision cones, targeting and lighting. The cross product gives perpendiculars and areas, which gives us normals. Matrices are just basis vectors, and composing them in scale, rotate, translate order positions every object in the world. The homogeneous w coordinate lets one four-by-four matrix carry a model from local space all the way to clip space. And quaternions with slerp make rotations robust against gimbal lock and smooth to blend. As the course puts it, you rarely compute these by hand; what matters is knowing what each operation gives you. Thank you, and I'm happy to take questions.
