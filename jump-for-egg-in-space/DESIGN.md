# Design rulebook

Jump for Egg in Space, rebuild. Everyone who makes art, code or menus for this game follows this file.

ART DIRECTION: "COOP CONTROL", A SPACE PROGRAMME RUN BY HENS

**The one idea.** The hens on a farm have secretly been running a space programme out of farm junk, and you are their new egg-thrower. Every object is a farm thing doing a space job: a silo is a rocket, a giant spring nest is the launch pad, tractor tyres are weights, a barn has an observatory dome. At every place in space, a hen got there before you. That gives us eggs + lifting + space, a joke, and a world neither the reference (snowy blue city) nor any AI mock-up has. Every asset must answer: "which farm thing is it, and what space job is it doing?" If it has no answer, it does not go in.

**Why ours looks AI-made (I looked at all the shots).** It is raw shapes in one plastic, six rainbow colours everywhere, the same ink on everything, a mirrored layout and balls as effects. The cure is authored models, one motif, few colours and jokes. More decoration makes it worse.

**SHAPE LANGUAGE**
- Egg profile: everything is heavier at the bottom, soft-bevelled and slightly top-tapered. No perfect boxes, spheres or straight cylinders as finished objects.
- One decorative motif only: the zigzag SHELL CRACK. Use it on the helmet rim, awning edges, wall-cap trim, UI header edge, shock rings and rank-up frame. No stars, dots, bunting or swirls as filler.
- Hand-built: posts lean 1.5-4 degrees, no two posts match in height, and there are visible patches, bolts and rope. No structural part is thinner than 14% of its object's width.
- Roblox feel: chunky proportions, big hands and boots, and raised studs. Our studs are EGG-SHAPED ovals (2:3), and appear only on built decks: lift mat, launch nest rim, path slabs, wall cap, barbell collars. Never on grass, characters, wood grain or UI.

**PALETTE (measured L* in brackets)**

| Role | Colours |
|---|---|
| Lawn | #6CC63C (72) and #58B430 (66), wide soft mown stripes, not a checker |
| Dirt path | #E0B06A (75) |
| Barn wall | #B23A34 (42), dark #8A2A30 (32) |
| Shell cream (caps, trim, panels) | #FFF0D2 (95) |
| Wood | #C98A4B (63), #8F5A33 (43) |
| Skyline, one family | #2A2168 (18), #3B3186 (26), #5048A6 (36); lamps #FFE2A0 on 10% of windows |
| Hills | #2F8F7A (54), far #4A7FB8 (52) |
| Sky | horizon #D6F2EA, middle #4AA3F0, top #1F3FB8 with a faint daytime moon and stars: space is right above the farm |
| Hero only | indigo #2B3A9E, cream shell, scarf #FF4B2E, gloves yolk #FFB81C |
| Accent | teal #18BFAE for anything "space tech" |
| Ink (UI only) | #1B1440 |
| UI actions | go #FF8A1E, buy #35B84A, locked #7A7696 |

Full rainbow colour appears only on pets, trails and rebirth.

**VALUE RULES.** Bands from the ground up: lawn 66-72, wall 32-42, cream cap 95, skyline 18-36, pale horizon 93, deep sky 32. Hub screenshots: median L* 60-72, 25th percentile 40-55, no large area with a channel above 240. The two lawn greens stay 5-7 L* apart. About 40% of the lawn stays empty.

**OUTLINES.** No ink on any 3D object, including hero, bars and pets. Separation comes from value, baked creases, contact shadow and a sky-blue rim light (stronger on hero, held bar, egg and hero pet). Ink outlines belong to text and icons only.

**LIGHT AND MATERIAL**
- One warm sun #FFF1D0 from front-left at 50 degrees. Hemisphere light: sky #BFE3FF, ground #6E7F4A. Shadows lean violet, never grey.
- Use toyMaterial + toyGrade from the proof. Remove the 1.26 saturation patch.
- Finishes: matte (wood, cloth, wall), satin (hero, pets), gloss (eggs, golden pets), special (plasma, black hole).
- No full-screen bloom on phones; use painted glow sprites.

**HERO: "the rookie"**
- Reuse the proven Blender rig, hands, IK, clips and face sheet, but redesign the character. The proof boy with spiky hair and orange tee is well made but generic.
- New silhouette: the top half of a giant eggshell worn as a helmet with a zigzag rim, and a tuft of hair poking through one crack. It also hides the faceted hair. Brass welding goggles pushed up on it.
- Long red scarf (3-link spring), indigo dungarees with one strap down and a teal knee patch, cream tee, huge yolk-coloured work gloves, fat moon-boots, and a wicker egg-basket backpack with one red feather.
- Head about 1/3 of height. Skin tone and hair are free choices on first start (6 x 4, plain palette swaps).
- Strength is visible: 5 arm sizes, up to 1.35x thickness.
- Rebirth changes the helmet: 1 red comb, 2 brass rim, 3 painted flames, 5 crystal shell, 7 gold, 10 galaxy.

**12 WEIGHTS: farm to cosmos, each a different outline**
1. Hay Bales: square, twine, stray straw.
2. Milk Churns: shouldered bottles with lids and handles.
3. Prize Pumpkins: ribbed, stem, rosette.
4. Tractor Tyres: deep-tread discs, red hubs.
5. Cowbells: flared trapezoids, clappers swing.
6. Rocket Boosters: finned cones, scorched ends.
7. Moon Rock: the existing baked bar.
8. Meteor: lopsided, molten cracks, trailing horn-like shards.
9. Storm Jars: lightning in riveted jars.
10. Ringed Planets: tilted spinning rings.
11. Star Cages: baby stars rattling in wicker cages.
12. Black Holes: dark discs with bright bent rims pulling dust in.

Width grows from 1.0 to 2.0 hero heights. Collar colour and stud band stay consistent, so they read as one set. No planks, rope-wrapped stones or "100" plates: those are the reference's.

**PETS.** 18 different bodies, 78 pets. No place uses a body twice. Each pet has its own 3 colours, not a hue shift, and rarity changes the outline (see milestone 5). Repeats earn stars, and 5 stars turn that pet GOLDEN and 1.35x bigger, so there are 156 goals from one simple rule. The rarest pet of all, at the Edge of the Universe, is "The First Hen".

**WORLD (centre 0,0,0; -z is ahead of the start view).** Your phones check fails today: at 412x915 the current stations at x = +/-10 to 13 mostly fall off-screen. I projected these positions through the new camera: on desktop everything is in view. On phone the lift mat, nest, gate and rocket are fully in; the stalls are half in at the edges, and the next-bar stand and mast sit at or just past the edge.

| Thing | Position | Notes |
|---|---|---|
| Start | (0,0,9) | hero in 3/4 idle pose |
| Lift mat | (-7,0,0), r 3.6 | tyre-rubber mat, chalk churn, cracked mirror behind |
| Next-bar stand | (-12.5,0,-6) | hay cart, turned 20 degrees |
| LAUNCH spring nest | (7,0,-7), r 3.4 | straw nest on tractor springs |
| Record mast | (11,0,-10.5), 14 tall | pole of ladders; your flag slides up at each best |
| Shop | (-12,0,-15), turned +35 degrees | "Feed & Seed" cart, crack-edge awning |
| Trail stand | (13,0,-16.5), turned -40 degrees | old egg-painting bus, not a dome |
| Pen gate | (0,0,-21) | crooked barn-door arch, 7 tall |
| Pen | abs(x)<16, z -41..-21 | pond (-8,-34), hill rock for the best pet (6,-36), coop (11,-29) |
| Pen-slot sign | (5,0,-18.5) | |
| LANDMARK silo-rocket | (8,0,-49), 24 tall | patched silo in scaffolding, 12 portholes: one lights and shows its hen for each place reached |
| Boundary | radius 56 | 5-unit barn wall, cream cap, one mural and one half-open door |
| Skyline | radius 80-120 | 5 models x 14 copies: twin silos, water tower, turning windmill, domed barn, radio dish |

One worn S-shaped dirt path runs start > mat > nest > gate, with branches to the stalls. Dressing sits only against the wall, in 6 clusters of one large, one medium, one small.

**CAMERA.** Walking: landscape distance 24, FOV 55, pitch 0.24 (hero about 18% of height). Portrait distance 26, FOV 60, pitch 0.26 (about 15%). Push in to 30-35% for lift, throw and hatch, so the actions feel big.

**SIGNATURE MOVE.** The launch becomes a JUMP: the hero bounces on the spring nest, and you tap at the top of the bounce to hurl the egg. The hero's height IS the power meter. It makes the title true and nobody else in the research does it.

**FLIGHT: 12 places, one unforgettable thing each, always a hen**
1. Backyard: hen on the weather vane.
2. Treetops: hen with binoculars in a treehouse, startled owl.
3. Cloud Nine: hen hanging washing between clouds.
4. Jet Stream: hen flying a barn-door biplane.
5. Stratosphere: hen scientist under a patchwork balloon.
6. Low Orbit: space station made of silos and a coop.
7. Moon: picket fence, coop and flag.
8. Red Planet: tractor ploughing red furrows.
9. Ring Giant: hens racing on the rings.
10. Nebula: a hen fishing from a space whale.
11. Star Nursery: hens sitting on nests of baby stars.
12. Edge: a doormat, a small door and a nest holding a universe-egg.

One dominant hue per place. Colour goes deep blue > indigo > rust > gold-green > magenta > teal > near-black with a warm door light. Sky chroma stays low over about 70% of the frame. One hero object at 30-45% of screen height plus 2-3 small ones.

**UI: "enamel farm sign", one kit**
- Titles, buttons and numbers: Titan One. Body: Rubik 700. Both OFL, 28 KB together, tested here. I rejected Bowlby One because its outline grows spikes.
- Panels: flat cream header with a zigzag lower edge and one 3D object breaking out of the top. Body flat indigo #2C2358, cards #3E3378. No gradients, dots or cards inside cards.
- Buttons: flat colour, one hard-edged lighter band on top, a hue-shifted darker lip at 12% of height, 3 px ink border, radius 16/16/12/12.
- Text outline: real text stroke at 12% of cap height with paint-order.
- 16 icons rendered from our own models, tilted 5-8 degrees, 6 px ink edge, breaking out of the tile by 10%.
- Layout, unlike the reference: coins and strength top-left, three menu buttons in a row top-right (portrait: a column on the right edge), one goal card, joystick left, ONE wide main button bottom-right (portrait: bottom-centre). It says LIFT, and becomes THROW at the nest. Jump is a 64 px round button.
- At most 2 world labels plus one goal arrow.

**CONFLICTS BETWEEN RESEARCHERS, DECIDED**
1. Kenney packs vs Blender-made: Blender-made. The Kenney proof looks clean but is widely recognised, its pets are all cubes (the owner said not just blocky), and some faces look cross. No Kenney or Quaternius models ship. Mixing the two styles is banned.
2. Ink on hero/bars/pets (audit, art) vs none (tech): none.
3. Skyline blue city vs own idea: indigo farm observatory.
4. Square studs everywhere (art) vs egg studs on built things (audit): egg studs on built decks.
5. Checker lawn vs none: mown stripes.
6. Economy: use the pacing tables, not the genre ones. They were checked against the real game's baseline and I re-ran them today: rebirth 1 at 8.1 min, Edge at 62.9 min. The genre set also changes the height formula.
7. Repeats: stars (pacing) vs random finishes, sizes and a merge nest (genre). Stars that end in Golden win: guaranteed, simple, no luck pressure.
8. 36 pets vs 78: all 78, using 18 bodies plus parts. This needs the pet contact-sheet gate.
9. Pen slots: keep 3 to 10 earners for balance, but show extra "visitor" pets so the pen looks full early.
10. Hero clips: Blender IK clips, rewritten to the feel researcher's timings.
11. Meter bar vs diegetic: the bounce, with a slim gauge kept for readability.
12. Effect sprites: the free particle pack is realistic smoke and does not match. Draw our own cartoon sheet.

# Corrections that override anything above or below

0. **KEEP IT SIMPLE. This beats every other rule here.** The latest instruction from the owner: "don't make it complicated", and make it something a child or teen can't put down.
   - The whole game is: tap to LIFT, THROW, HATCH, get stronger, go higher. Anyone must understand it in 5 seconds without reading.
   - ONE big button on screen. ONE goal at a time, shown as a picture and a bar. Never more than one message at once.
   - First egg in the sky within 15 seconds. Something new (bar, pet, place, trail) every 10 to 20 seconds early on. A throw takes about 12 to 15 seconds with the long hatch, less if you tap to hurry. "One more throw" is the feeling to protect.
   - Start with lift and throw only. Shop, pets and trails buttons appear when first useful. The place picker, album and rebirth appear later, and the player never needs them to have fun.
   - CUT for now: steering in flight, album pay, luck feathers, best-place ghosts, sky moods, any extra currency. Pet stars happen by themselves with no menu.
   - Words on screen: short and few. Prefer a picture and a number.
   - The hen joke is seen, never explained. No story text.
   - It must be fun because lifting, throwing and hatching feel great, not because of pressure: still no fake timers, streaks, lost rewards, gambling wheels or paid items.

0b. **THE THROW, as the owner asked for it. This beats every older line about flight, pickups, hatching, rarity or number of pets.**
   - **Sections and levels.** The sky is 12 sections (Backyard, Treetops, Cloud Nine ... Edge of the Universe). Every section has 3 LEVELS: low, middle, high. That makes 36 levels. Each level looks different inside its section (the scenery thickens, the hue deepens, the landmark changes) and has its OWN pets, found nowhere else.
   - **Pets.** 12 per section, 4 per level: 144 sky pets, plus the 6 rebirth pets, 150 in all. The 78 existing pets keep their saved ids; new ones are added at the end with new ids. No section uses a body twice. Every pet has its own three colours and a silhouette change.
   - **Blitz.** The egg launches with a huge effect, then BLITZES through every level you have already beaten: speed lines, stretched egg, sections whipping past with a whoosh and their names flicking by. At your own level it slows down and that level gets its proper look. The whole way up takes 3 to 5 seconds however high you are.
   - **2x buttons.** While the egg flies up, round 2x buttons pop up in the sky for about 1.2 to 1.6 seconds each, then shrink away. Tap one in time and luck doubles. The same happens on the way down. 2 or 3 on the way up, 2 or 3 on the way down, never two at once, always in thumb reach, at least 72 px, never under the main button. Space or Enter also works. Missing one costs nothing and says nothing.
   - **Egg luck titles.** Each 2x tapped moves the egg up one title and visibly changes the egg: BASIC, LUCKY, EXTRA LUCKY, MEGA LUCKY, SUPER LUCKY, ULTRA LUCKY. These six are the egg types. Each has its own shell, colour, glow and trail strength, and lands harder. The title slams on screen when it changes. A throw starts at BASIC. Bought luck and a Perfect bounce raise the odds separately.
   - **Hatch: long and exciting.** The egg lands, the ground shakes. It wobbles, then shakes harder, three cracks with a small screen shake each, light comes out of the cracks. Then black SILHOUETTES of that level's pets switch one after another, fast then slowing down, and stop on the real one. Pop: it bursts into full colour, with its rarity title (COMMON, RARE, EPIC, LEGENDARY, MYTHIC, SECRET) and its name. About 5 to 6 seconds, about 7 for Legendary and better. Tap to hurry it along after the first three hatches. The silhouettes are an honest shuffle of the level's pets: never stop next to a rarer one to tease.
   - Flash rule still holds: no more than 2 bright flashes a second, silhouettes change on a steady backdrop, and with reduced motion there is no screen shake.
   - Luck is only ever earned by playing. It is never sold for real money and there is no wheel. The album shows the true chances.
   - Smaller throws: the picker lets you aim for any level you have reached, so all 150 can be found.
   - The older "cut" list still holds for steering, feathers, coin bags, ghosts and extra currency.
   - **Who is on it:** the levels team owns `src/data.js`, `src/core.js`, `tools/test-core.js`, `tools/sim/`, `src/flight.js`, `src/hatch.js`, `src/skyui.js`, `skyui.css`. Everyone else: do not edit those. The existing `EGG.core` API only gains things.

1. **No WebAssembly, eval or workers.** The Playables rules let YouTube turn down games that use them. Ship quantised GLB (KHR_mesh_quantization) with NO meshopt or Draco compression. `three-addons.min.js` must not contain the Meshopt decoder.
2. Hero, pets, weights and buildings are all modelled in Blender with `art/blender/toy.py`. No downloaded models ship. Sounds marked CC0 may ship with their credit.
3. No donut bar. The Moon bar is a cracked eggshell-and-moon-rock bar called "Crater Egg". Flight 2x buttons are tapped (see 0b).
4. Never write "for kids" anywhere. No timers, streaks, wheels or paid items.
5. The value numbers are guides, not pass marks. It must still feel bright, warm and exciting: saturated hero objects on a calm stage. If a shot is correct but dull, it has failed.
6. The camera view of the hub looks towards -z.

# Technical contract

**Where things live**

| Path | Job | Owner |
|---|---|---|
| `art/blender/toy.py` | modelling and baking kit (shared, change only by adding) | all artists |
| `art/blender/<set>.py` | builds one asset set | that artist |
| `art/build/<set>/` | raw output, git-ignored | that artist |
| `assets/<set>.glb`, `assets/<set>.webp` | what ships | that artist |
| `src/data.js` | tables: places, pets, bars, trails, upgrades, goals | rules |
| `src/core.js` | rules, economy, save v3, migration. No DOM, no three.js. Runs in node | rules |
| `src/assets.js` | loads GLB and WebP, cloning, progress | stage |
| `src/stage.js` | renderer, light, sky, lawn, camera, quality steps | stage |
| `src/world.js` | places the hub, collision, station positions | stage |
| `src/hero.js`, `src/pets.js`, `src/bars.js` | actors | characters |
| `src/fx.js`, `src/sound.js` | effects and sound | effects |
| `src/flight.js` | the 12 places in the sky | flight |
| `src/ui.js`, `ui.css`, `next.html` | interface | interface |
| `src/main.js` | game loop, input, sequence of a throw, YouTube SDK | integration |

`next.html` is the new game while it is being built. `index.html` and `game.js` are the old game and stay untouched until the swap.

**Scripts** are plain classic scripts (no modules, no build step for game code). Each file is one IIFE that adds one object to the global `EGG`, for example `EGG.stage`. Files load in the order: three, three-addons, toy-material, data, core, assets, stage, world, hero, pets, bars, fx, sound, flight, ui, main. Nothing may run at load time except defining things; `EGG.main.boot()` starts it all.

**Models**
- Faces +Z in the game, stands on y = 0, 1 unit = 1 game unit. The hero is 5.2 units tall without the helmet tuft (export scaled, or set scale in one constant in `assets.js`).
- One material per atlas, `toyMaterial({ map })`. Atlas is 1024 WebP. File size under 512 KB each.
- Named nodes: every separate prop is one top-level node with a clear name (`nest`, `silo`, `wall_plain`). Moving parts are child nodes with their pivot in the right place, named `<prop>__<part>` (`windmill__blades`).
- Hero sockets are bones: `bar`, `back`, `headTop`. Pet bones: `root, body, head, earL, earR, tail1, tail2, limbL, limbR`.
- Clip names, lower case: idle, run, jump, fall, land, lift, pump, mega, bounce, throw, watch, knockback, leanin, flinch, cheer, carry, carryrun, flex, wipe.
- Look at your own renders from at least 3 angles, plus a solid black silhouette, before calling anything finished. A plain ball, box, cone or tube is never a finished shape.

**Tools**
- Blender: `$PY art/blender/<set>.py 1024 16` with `PY=/tmp/claude-0/s/693399703448/scratchpad/research/tech/venv/bin/python`. 16 samples for drafts, 64 for final.
- gltfpack, sharp, esbuild: `/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules`.
- Screenshots: Playwright with chromium flags `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`. The machine has 4 cores shared by everyone: use `nice -n 10`, never run more than one bake or two browsers of your own at once, keep single commands under about 2 minutes (run longer ones in the background).

**Budgets**: hub at most 100 draw calls and 150,000 triangles including shadows; 8 atlases; hero 14k triangles, pet 2.5k (5k close up), bar 4k, stall 3k, landmark 6k; 3 MB before play can start; 8 MB in total.

# Milestones

## 0. Pipeline, budgets and fixed screenshots 
 Work in the repo folder jump-for-egg-in-space/.
- Copy the proven tools out of the scratch space before it is cleared: research/tech/blender/{toy,build}.py, web/{pack,bundle,face}.mjs and toy-material.js, artdirection/m.py, pacing/sim/*, into jump-for-egg-in-space/art/ and tools/. Commit the sources, not the Blender venv or node_modules.
- Add vendor/three-addons.min.js and toy-material.js, plus Titan One and Rubik 700 with their licences.
- New files: data.js (tables), assets.js (loads GLB + WebP with relative paths, shows progress), assets/ (output). game.js keeps the logic.
- Asset contract for everyone: +Z faces forward, stands on y=0, 1 unit = 1 game unit, one material per atlas. Sockets on the hero: bar, back, head. Pet bones: root, body, head, earL, earR, tail1, tail2, limbL, limbR.
- tools/shots.js: seeded saves and frozen time, producing the same named set each time at 1600x900 and 412x915: start, lift-lock, mega-slam, aim, launch, place-01..12, land, hatch-still, reveal, shop, trails, album, pen, weights-lineup, pets-colour, pets-black. It prints draw calls, triangles, file sizes and m.py values.
- Run the pages under a Playables-like content policy, as the tech proof did.
- Teams after milestone 1: A hero and clips, B pets, C world, weights and flight props, D game rules and saves, E interface, F effects, camera and integration.

HARD BUDGETS: at most 100 draw calls and 150,000 triangles in the hub including shadows; 8 or fewer 1024 atlases; hero 14k triangles, pet 2.5k in the pen and 5k at reveal, weight 4k, stall 3k, landmark 6k; each file under 512 KiB except three.min.js; 3 MB before gameReady, 8 MB total. One 1024 shadow map over a 20-unit box following the hero; blob shadows for the rest. 
ACCEPT: One command makes the full named screenshot set of the CURRENT game plus a numbers table. Nothing in the game looks different yet. No request leaves the local server except the YouTube SDK script tag, which is already there.

## 1. One perfect picture (go/no-go gate) 
 Before mass production, finish ONE view to final quality: the start screen on desktop and phone. This proves the direction and stops another full round in the wrong style.
- SUBTRACT first: outlines, saturation patch, balls, mushrooms, crystals, flowers, bunting, stars, studded checker, candy towers (see the remove list).
- Light, sky, grade, lawn stripes, S-shaped path, and camera values from the direction.
- Redesigned hero in idle pose with eggshell helmet, dungarees, gloves, scarf and basket.
- Moon Rock bar from the proof, one drake pet, the lift mat, the spring nest, barn wall, silo-rocket landmark and 3 of the 5 skyline models.
- New HUD: coins, strength, one main button, three icons.
Stations not yet modelled are simply absent, not placeholder boxes.
A fresh reviewer who has not seen the plan compares it with the old start shot and the owner's references. Show this picture to the owner as soon as it passes, but keep building unless they object. 
ACCEPT: start.png at both sizes:
(a) In a blurred grey copy the hero or main button is found first.
(b) Median L* 60-72, 25th percentile 40-55, lawn greens at most 7 L* apart.
(c) No object within 15 units of the hero can be described as a plain ball, box, cone or tube.
(d) The reviewer, unprompted, uses a word like farm, barn or silo AND space or rocket.
(e) On phone the hero, lift mat, nest, gate and rocket are all visible.
(f) Nothing overlaps the HUD.
If (c) or (d) fails, redo the hero and landmark; do not go on.

## 2. Hero that can act 
 Write clips in Blender with the existing solver at 30 fps, matching these times (ms):
- LIFT 820: dip 0-90, drive to 150, catch 205, lock 300-420 with tremble, slam 530, recover 820. The bar starts on the ground and ends fully overhead.
- PUMP 200 (fast taps under 450 ms apart): stay overhead, bend to shoulders by 80, lock by 180. One slam 350 ms after tapping stops. Speed follows the tap gap, 130-300 ms.
- MEGA 1500: strain 0-420, drive 490, catch 560, slow stand to 900, hold and grin to 1080, slam 1190, double-biceps flex to 1500.
- BOUNCE loop, THROW (crouch 250, whip 90, release 60, follow 330), WATCH (hand over eyes), KNOCKBACK, LEAN-IN, FLINCH, CHEER 700, CARRY pet overhead, IDLE 2600, RUN 420 at speed 16 driven by distance, JUMP, LAND, and fidgets FLEX and WIPE every 6-10 s.
Hips move first; torso, shoulders, elbows and head follow 15/25/40/55 ms later.
Faces: strain on lift, focus on aim, wow in flight, cheer on hatch, blink every 2-5 s.
In code: scarf spring, head looks at the nearest pet or goal, arm-size stages, helmet variants, bar-end flex up to 0.35 units. Fix the proof's visible trouser seam. Longer forearm stretch for the widest bars so they clear the helmet. Strength is counted on the tap, never at the end of the animation. 
ACCEPT: Film strip of 12 frames per clip: in LIFT the bar is on the grass in one frame and fully overhead with straight arms in another; knees are clearly bent at dip and slam. At 6 taps a second the pose changes every frame and never sticks half way. Feet do not visibly slide between run contact frames. The face is visible in every key frame, including aim. A black silhouette at 96 px is recognisable as our hero by helmet and scarf.

## 3. The farm and its stations 
 Model and bake with toy.py into 2 world atlases, using the coordinates in the direction. Draft bakes at 16 samples, final at 64.
Models: Feed & Seed cart, egg-painting bus, lift mat set, hay-cart bar stand, spring nest, record mast with flag, crooked barn gate, 3 fence pieces, coop, pond, champion rock, slot sign, silo-rocket with 12 porthole states, 3 wall sections (plain, mural, door), 2 trees shaped like leaning eggs, 1 bush, 6 dressing props (churn, tyre, crate of eggs, wheelbarrow, hay, oil drum), 5 skyline models, 1 hen (reused everywhere with small hats).
- Merge or instance anything static that shares an atlas. Contact shade is painted into the ground texture.
- Living details, at most 6: windmill turns, hen pecks, bus sign flickers slowly, laundry flaps, nest springs creak, dish rotates.
- World signs are painted on the models. At most 2 floating labels, hidden near the HUD and beyond 18 units.
- One chalk-arrow trail on the ground leads to the current goal.
- Update all collision, seat and pad constants. The pen rectangle stays as it is. 
ACCEPT: Start, pen and four walk-around shots: every station can be named from its shape with all text hidden. No two repeated props side by side at the same angle and size. About 40% of the lawn is empty. The skyline is one colour family and always darker than the sky behind it. At most 2 floating labels, none under the HUD. Hub at or under 100 draw calls and 150,000 triangles.

## 4. Twelve weights 
 Build the 12 bars listed in the direction. One shared collar and grip in our style, then a unique outline per tier with at least three levels of detail (large form, medium parts, small bolts/straps/chips). Up to 4,000 triangles each, two atlases for all twelve.
Moving parts in code: clappers swing, rings spin, stars rattle, lightning flickers slowly, black-hole dust spirals.
Small landing differences by family: straw, milk splash, pumpkin seeds, tyre bounce, bell ring, rocket cough, moon dust, embers, spark arcs, ring chime, star giggle, inward pull.
Buying: the bar drops from the sky onto the lift mat, bounces once, and the hero hoists it.
Keep the 12 strength values (1, 3, 8, 20, 50, 130, 350, 900, 2400, 6500, 18000, 50000) and the save index; only names and looks change. Rename Foam, Plastic, Iron and so on to the new names everywhere. 
ACCEPT: weights-lineup.png in colour and in solid black: a reviewer can tell all 12 apart in black at 96 px, and can order most of them from weakest to strongest. Width grows visibly from tier 1 to 12. Held overhead, no bar cuts through the helmet, hands or ground. None resembles the reference's log, rope-and-crystal or numbered-plate bars.

## 5. 78 pets from 18 bodies 
 BODIES: Pup, Cat, Hopper, Chub, Duck/Hen, Owl, Raptor, Drake (from proof), Serpent, Jelly, Fish, Bot, Stalker (three legs, eye stalk), Puff (cloud), Golem, Star, Longtail (upright otter/squirrel), Stag.
COLOUR: bake the pet atlas as three colour-zone weights multiplied by shade in R, G and B, and mix three chosen colours per pet in the shader. Eyes and mouths come from one face sheet with at least 8 styles. So no hue-shift clones. Each pet becomes one skinned mesh with the shared 9 bones: one draw call.
RARITY: Common plain; Rare a marking or worn item; Epic a new body part; Legendary two new parts and moving feature; Mythic 1.5x and a special material; Secret 2x, unique prop and entrance.

ROSTER in saved ID order (6 per place, Common to Secret). Names marked * change; IDs do not.
1 Backyard: Pebble Pup (Pup), Lawn Bunny (Hopper, grass tail), Puddle Duck (Duck, wellies), Golden Hamster (Chub, cheeks), Hose Hydra (Serpent, three heads), Lucky Clover Cat (Cat, clover tail)
2 Treetops: Leafy Sprout (Puff, sprout), Branch Owl (Owl, twig brows), Canopy Cat (Cat, leaf mane), Sunny Parrot (Raptor, long tail), Treetop Stag* (Stag, branch antlers), Secret Squirrel (Longtail, trench coat)
3 Cloud Nine: Fluff Puff (Puff), Drizzle Kitty (Cat, umbrella), Rainbow Bun (Hopper, arched ears), Storm Hawk (Raptor, bolt crest), Thunder Golem* (Golem, cloud arms), Rainbow Pegasus (Stag, wings)
4 Jet Stream: Jet Pup (Pup, goggles), Gale Fish (Fish, sail fin), Turbo Bun (Hopper, rocket pack), Thunder Drake (Drake, bolt horns), Cyclone Serpent* (Serpent, spinning rings), Jet Captain (Bot, propeller and cap)
5 Stratosphere: Ozone Owl (Owl, bubble helmet), Aurora Fox (Pup, brush tail, tall ears), Frost Jelly (Jelly, icicles), Sky Serpent (Serpent, fins), Northlight Stag* (Stag, ribbon antlers), Frozen Sphinx (Cat, headdress and wings)
6 Low Orbit: Satellite Bot (Bot, solar wings), Orbit Otter (Longtail, ring float), Comet Kit (Cat, flame tail), Solar Drake (Drake, sun frill), Meteor Wolf (Pup, rock ruff), Astro Hen* (Hen, space suit)
7 Moon: Crater Cat (Cat, cratered), Moon Bun (Hopper, moon-boots), Lunar Bot (Bot, dish head), Eclipse Dragon (Drake, dark halo), Lunar Phoenix (Raptor, crescent wings), Moon King (Stalker, crown and cape)
8 Red Planet: Dust Devil (Puff, whirl base), Rover Pup (Bot, dog ears), Red Alien (Stalker), Mars Phoenix (Raptor, flame tail), Lava Titan (Golem, molten cracks), Martian Emperor (Jelly, crown and robe)
9 Ring Giant: Ring Fish (Fish, ringed), Gas Blob (Chub, inflated, stripes), Storm Alien (Stalker, cloud hat), Ringmaster Drake (Drake, top hat), Saturn Serpent (Serpent, rings), Ring Sovereign (Star, crown ring)
10 Nebula: Nebula Jelly (Jelly), Cosmic Cat (Cat, star map fur), Void Alien (Stalker, hood), Starlight Phoenix (Raptor, long star tail), Cosmic Whale* (Fish, whale tail, island on back), Nebula Unicorn* (Stag, horn, cloud mane)
11 Star Nursery: Baby Star (Star, bonnet), Pulsar Pup (Pup, glowing collar), Quasar Bot (Bot, beam eyes), Supernova Dragon (Drake, burst wings), Nova Titan (Golem, star core), Big Bang Bunny (Hopper, fuse ears)
12 Edge: Infinity Blob (Chub, looped tail), Galaxy Bun (Hopper, galaxy ears), Universe Alien (Stalker, planet hat), Omega Star (Star, second star inside), Void Emperor (Serpent, crown, sees through), The First Hen* (Hen, huge, gold comb, wears the first egg)
Rebirth: Phoenix Chick (Hen, small flame), Reborn Bunny (Hopper, halo), Flame Fox (Pup, fire tail), Cosmic Cub (Chub, bear ears), Eternal Drake (Drake, four wings), Infinity Phoenix (Raptor, looped tail)

MOTION: squash hop 360 ms, sprung ears and tails, blink, look at the player, and a walk style per body (waddle, slither, hover, bounce, stomp, prance). Reactions to mega lifts and egg landings. The best pet stands on the champion rock at 2-3x.
Make a 78-cell icon atlas from the same models.
ORDER: finish 18 bodies first, then places 1-6, 7-12, rebirth. If a body fails the check, fix it before adding parts. 
ACCEPT: pets-black.png, all 78 in black at 64 px: no two in the same place are confusable, and the 18 bodies are clearly different animals. pets-colour.png: no more than one is a plain cube or ball with a face. Mythic and Secret are obviously grander than Common in the same row. Old IDs load as the matching pet. The pen with 10 earners and 4 visitors stays inside the draw-call budget.

## 6. Actions, effects and camera 
 EFFECTS: one instanced quad system with one hand-drawn 1024 sheet: puff (8 frames), impact star, shell shard, spark streak, feather, straw, coin, soft glow. One torn-edge shock ring shader using the crack motif. Limits: 1 primary, 2 secondary, 1 lingering layer per event; 300 quads on phone, 700 on desktop; 24 large pieces at most; nothing in front of a face.
SLAM: 0-50 ms star flash behind the hero, 0-260 ring on the ground, 30-420 wedge slashes, 40-700 dust, 40-900 turf slabs tilt up and settle, then a cooling scorch mark. Freeze: normal 45, new bar 90, mega 100, launch 80 (Perfect 130), landing 130 ms.
JUMP LAUNCH: at the nest the hero bounces, about 1.25 s per bounce like the current meter, rising up to 5 units. Tap near the top: Perfect at 0.90+, Great at 0.70+. A slim gauge shows the same value and the top band is marked in the world by a hanging ring. Egg held to the side so face and egg both show. Spring creak rises with each bounce.
FLIGHT CAMERA: hold on the hero 280 ms while the egg leaves the frame, whip up by 520, then chase from below with the egg low in frame. 20-degree swing at each new place. Side-view hang of 500 ms at the top. The landing shadow grows. Climb 3.2 s at most, fall 0.9 s.
HATCH (first find or Legendary and up): settle 300, crack 700, crack 1150, silence to 1450, rarity colour only from 1450, burst at 1650 into 6-8 real shell pieces, white pet silhouette fills with colour by 2050, name and rarity after. Dim the scene to 45% instead of adding white glow. Pet at 45-50% of screen height with a small plate below; no flat drawing card. Then the hero carries it overhead for up to 3 s and it leaps into the pen.
REPEATS: 900 ms hatch, plate closes itself after 1.2 s, tap skips from the landing on, about 7 s in total. Never show a near miss.
SHAKE: rotation only, smooth noise, strength squared, plus one downward kick. MEGA LIFT text appears 250 ms after the slam, above the head.
SAFETY: keep the two-flashes-a-second lock for every full-screen brightness change, add a 'gentle effects' switch and keep reduced motion.
SOUND: layer the measured CC0 slam_low, slam_rock and slam_bell under the existing code sounds; hen clucks from the creature pack. 
ACCEPT: Shots at slam +0, +60, +200 and +600 ms each look different and lead the eye to the ground, with the hero's face clear in all four. In aim.png the face and the whole egg are visible and the hero is off the ground. Hatch-still shows no rarity colour. In reveal.png the pet fills 45-50% of the height, the background is darker than the pet, and no other object exceeds 10% of the screen. The hero is never bleached. No spheres or cubes used as particles anywhere.

## 7. Rules: pace, place picker, stars, goals 
 In priority order. Items 1-4 are required; 5-7 follow.
1. ECONOMY from pacing/sim/round.js. Heights: 0, 100, 1.5K, 12K, 100K, 800K, 6.5M, 50M, 400M, 3.2B, 25B, 200B m; height = strength x rocket arm (1.3 per level). Pet income 2 x 3.3^place x [1, 2, 4, 8, 16, 40]. Rarity weights [55, 25, 12, 5, 2, 0.6]. New-pet bonus 15 s of income.
   Barbells 50, 400, 3.5K, 30K, 250K, 2M, 18M, 150M, 1.3B, 11B, 90B. Trails 0, 120, 900, 7.5K, 60K, 450K, 3.5M, 27M, 210M, 1.6B, 13B, 100B with multipliers 1, 1.2, 1.45, 1.75, 2.1, 2.5, 3, 3.6, 4.3, 5.2, 6.3, 7.5. Rocket arm, magnet, luck, slots and auto lift (6 levels, 0.5 a second each) exactly as in that file.
   Rebirth 1 opens at Low Orbit in this run, then one place further each time. Strength x1, 1.5, 2, 3, 4, 5.5, 7, 9, 12; coins x1, 1.5, 2, 2.5, 3, 4, 5, 6.5, 8.
   Away pay: 25% speed, at most 10 minutes of income, shown as a coin pile the pets saved.
2. SAVE v3. Convert best height by position between places, not by metres, so nobody loses a place. Cap strength so the predicted throw does not exceed the converted best. Cap coins at 3x the next barbell price. Clamp levels. Turn duplicate pets into stars. Replace the log-of-metres sky mapping with place-based height (about 42 units per place) so scenery and ladder match again.
3. PLACE PICKER on the nest: arrows and a small sky map; tap any place already reached, with silhouettes of missing pets. Thrown there, the egg stays inside that place's range. Default is the highest.
4. STARS: each repeat adds 1 star, +20% income, 5 stars turns the pet Golden. After 4 repeats in a place the next egg there is always a new pet, shown as 4 filling paw prints. Re-run the simulator with one copy per pet plus stars, because the current sim also keeps duplicates as earners.
5. GOAL CARD: one goal at a time, the 20-step starter list from pacing, then the nearest of next place, missing pet or next bar. No expiry. Buttons appear only when first useful.
6. FLIGHT CATCH: drag to steer; 6-8 drifting feathers (+5% luck each, at most x1.5 for that throw) and coin bags (2 s of income). No height bonus, so the picker stays exact.
7. ALBUM PAY: 3/6 on a page gives 3 minutes of income, 6/6 lights that hen's porthole gold and gives +5% coins for good.
After each rebirth: 'All saved! Good time for a break', pets asleep, equal-size Keep playing button. No timers, streaks, wheels, paid items or fake players. 
ACCEPT: Simulator, 100 runs: first rebirth 7-10 min, Edge 55-75 min, at most 2 things affordable at once, under 6 purchases a minute, longest gap with nothing new under 60 s in the first 15 min. The real-game bot agrees within 20%. Five old saves (new, mid, maxed, version 1, broken) load without losing pets, trails or best place. Screenshots show the first egg in the sky by 0:15, the picker with silhouettes, and exactly one goal on screen.

## 8. Interface kit 
 Rebuild index.html styles from scratch as the enamel-sign kit in the direction. No reuse of .chunk, dots, shine sweeps or gradient rows.
- 16 icons rendered from our models: egg, bar, pet face, coin, strength glove, rebirth helmet, luck feather, magnet, rocket arm, pen, auto lift (hen on a treadmill), trail, lock, tick, close, map.
- SHOP: one list. Each row has the real item picture at left (next barbell model, not a symbol), name, one line of effect, one price button. The picture is the only bright thing in the row.
- TRAILS: 2-column grid on phone, 4 on desktop. The egg fills about 80% of the card on one flat matching colour. Not a side-scrolling carousel with dual price buttons: that is the reference's layout.
- ALBUM: 12 pages, one per place, each headed by that place's hen; 6 large pet pictures, black silhouettes for missing ones, stars below, odds shown.
- REBIRTH: the helmet you get next, what you keep, what resets, in pictures.
- HATCH PLATE and MESSAGES: one message at a time, order body > number > counter > banner. Numbers in a pump streak grow instead of stacking.
- Three action colours only: go orange, buy green, locked grey-violet. Tap targets 48 px or more. Works in portrait, landscape and square, with touch, mouse and keys. 
ACCEPT: Shop, trails, album and rebirth at both sizes look like one set and share one header, button and card. No dots, gradient cards or nested cards. Every icon is recognisable at 40 px without its label. No text is clipped, overlapping or under 13 px. In the hub exactly one button is clearly dominant. Side by side with the reference, the arrangement is visibly different.

## 9. Flight journey 
 Rebuild the sky by place, using the 12 hen scenes in the direction. Per place: one hero object passing 8-14 units from the egg, 2-3 small props, one dominant hue, own fog and light colour, own two-note musical sting.
- Reuse the hen, coop, silo, fence, tractor and star models. New models: biplane, balloon basket, whale, universe door, washing line, 3 cloud shapes, 4 planets, ring track. Two atlases, loaded after the hub is playable.
- Clouds: matte, blue-lilac underside, no visible facets. One soft rainbow in the whole climb, half hidden.
- Bring over the banded planets and spiral galaxy from the current space scenes (the audit's best-rated art), thinner rings and one hero planet instead of five equals.
- Speed streaks: tapered, near the screen edges only. The ribbon trail is the boldest shape on screen.
- Height ladder becomes a slim sky map with 12 small icons, names only for current and next place.
- Best-height ring only slows the egg when it is really passed.
- Hide places outside the current and neighbouring ones. 
ACCEPT: place-01 to place-12 as a contact sheet: every frame has a different main colour and a different hen joke, nameable without the text. No model appears twice in one frame at the same angle. Space frames have at most one large planet, and about 70% of the sky is dark and quiet. The egg and ribbon are found first in a blurred copy. At most 100 draw calls in every place.

## 10. Bring together, phone safety and honest review 
 - Remove all replaced code and update README.md (files, controls, licences, 'for everyone' wording, no claim that all art is code-made).
- Load order: hero, first two bars, hub and starter pets first; the rest after gameReady. Warm up textures and shaders behind the loading picture.
- Quality steps on slow devices: resolution, then shadow map, then visitor pets. Never remove the hero, pets or landmark.
- Test pause, resume, mute, save failure, lost graphics context, missing asset file, portrait, landscape and square.
- A fresh reviewer scores the complete screenshot set against every rule in the direction and lists the three weakest pictures; fix those and re-shoot. Do this twice.
- Send the owner a before/after sheet and a playable build, naming anything not verified (real phones, sound by ear).
NEXT, only if everything above has passed, in this order: ghost of your own best throw; 8 cartoon rival throwers; sky moods such as feather storm; 12 hidden hens; second world. 
ACCEPT: All earlier checks still pass on the final build. Totals: 8 MB or less, 3 MB or less before play, no console errors in a 15-minute bot run including one rebirth. No remaining calls to the outline helper, rainbow colour cycles or dot patterns. The reviewer's blind answer to 'which of these two was made by a studio?' picks the new shots over the old in every pair, and they cannot name another game it copies.
