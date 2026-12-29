# Art pipeline: Blender (headless) -> baked atlas -> GLB -> three.js r159 classic script

Proven end to end here. Look at `shots/q.png`, `shots/line.png`, `shots/crowd.png`, `shots/cmp.png` (current game next to the proof), `shots/tone.png`.

## Run it
    cd /tmp/claude-0/s/693399703448/scratchpad/research/tech
    venv/bin/python blender/build.py 1024 16     # draft, about 110 s   (use 64 for final, about 175 s, 4 cores)
    web/run.sh line hero back top phone:430:900  # gltfpack + WebP + www/ + screenshots into shots/
    (cd web && node bundle.mjs three dist)       # only when three or the addon list changes
    (cd web && node face.mjs ../out)             # only when the expressions change

New machine: `uv venv --python 3.13 venv && uv pip install --python venv/bin/python <bpy wheel> pillow`; in web/: `npm i esbuild gltfpack sharp`; `web/three` is a link to the unpacked npm three@0.159.

## Files
| file | job |
|---|---|
| `blender/toy.py` | reusable kit: `loft`, `ball`, `star`, `cut` (boolean), `bevel`, `fuse` (melt shapes into one skin), `Part`, `cull`, `pack`, `bake`, `compose`, `finish`, `export` |
| `blender/build.py` | the three assets, paint functions, rig, two-bone IK with cartoon stretch, 4 clips |
| `web/bundle.mjs` | builds `three-addons.min.js` (window.THREEX: GLTFLoader, MeshoptDecoder, cloneSkinned) against the global THREE |
| `web/pack.mjs` | gltfpack flags + WebP atlas |
| `web/toy-material.js` | `toyMaterial()`, `toyGrade()`, `blobShadows()` - copy into the game |
| `web/proof.js` | example loader and scenes |
| `www/` | ready-to-serve result |

## Add an asset
1. Make shapes with `loft/ball/star/cut/bevel/fuse`. Face -Y, stand on z = 0.
2. `Part(shape, bone, paint, fold=..., mirror=True, texel=1.2)`. `paint(P, N)` gets the 3D rest position and normal of every texel and returns colours, so stripes, bellies, logos and eyes are plain maths and stay sharp. `mirror=True` shares texels left/right.
3. `cull`, `pack`, `bake`, `compose`, then `finish(name, parts, rig or None)` and `export`.
Assets baked in one run share one atlas and one material. Shift them apart before `bake` so they do not shade each other (see `shift`).

## In the game
    <script src="vendor/three.min.js"></script><script src="vendor/three-addons.min.js"></script><script src="toy-material.js"></script><script src="game.js"></script>
    toyGrade(); renderer.toneMapping = THREE.CustomToneMapping;            // before the first render; remove the old colorspace_fragment patch
    const L = new THREEX.GLTFLoader(); L.setMeshoptDecoder(THREEX.MeshoptDecoder);
    const atlas = await new THREE.TextureLoader().loadAsync('atlas.webp'); atlas.flipY = false; atlas.colorSpace = THREE.SRGBColorSpace;
    const mat = toyMaterial({ map: atlas });                               // one material for everything on this atlas
    const hero = THREEX.cloneSkinned(gltf.scene);                          // never .clone() a skinned mesh
    mixer.clipAction(THREE.AnimationClip.findByName(gltf.animations, 'lift'))
    boneNamed('bar').add(barbell);                                         // hands are already solved onto it
    faceTexture.repeat.set(1/4, 1/2); faceTexture.offset.set((n % 4) / 4, (n >> 2) / 2);
Faces: 0 neutral, 1 blink, 2 strain, 3 cheer, 4 focus, 5 wow, 6 happy, 7 dizzy.

## Traps already hit
- bpy wheel has no Draco or meshopt library: export plain GLB, compress with gltfpack.
- gltfpack without a texture in the file: need `-kv` (keep UVs), `-vtf` (float UVs) and `-km -kn` (names), or UVs collapse / bones and `face` cannot be found.
- three removes dots from bone names: `foreArm.L` is `foreArmL`.
- r159 has only None/Linear/Reinhard/Cineon/ACES/Custom tone mapping. No AgX, no Neutral.
- `bpy.ops.mesh.primitive_*` leaves the location on the object: apply it, or painting and joining go wrong.
- Rest-pose shade on arms looks dirty once raised: `ao=.3-.6, lit=.4` on limbs.
- Overlapping pieces of one garment need lower `ao` near the seam (trousers).
- GLB files need http (they do not load from file://). For double-click testing, inline them as base64.
- Do not add ink outlines to these meshes: it doubles draw calls and hides the baked form.

## Known weak spots of the proof
Hair tips and wing tips are slightly faceted; the seam between pelvis and legs still shows; finger grip is a fixed pose; pet has no bones (bob, squash and wing flap should be done in the vertex shader so instancing keeps working); no test on a real phone.
