# Design rulebook

Jump for Egg in Space. Everyone who makes art, code or menus for this game follows this file. The older "hens on a farm" plan is dead; ignore it wherever you meet it.

## 1. The one instruction

The owner sent 11 screenshots of a hit Roblox egg-throwing game and said:

> "I really want you to make this as similar as possible. Not one-to-one, but as similar as you physically can. Apart from the Roblox character. It should be a more regular character, but still as close as you can possibly get it."

Also from the owner: don't make it complicated; bright, colourful, heavy, exciting actions; something children and teens can't put down; and it must not look like an AI made it.

So the test for every screen is: **put it next to the screenshot. Would the owner say "yes, that's the game I meant"?** Same kind of place, same brightness, same camera, same flow, same sort of screens in the same sort of positions, same energy, same level of finish.

**Look at the screenshots before you start and again before you finish** (`$REF` = `/root/.claude/uploads/98c88e8f-5202-5d5c-8b57-b7b5b2a8936d/`):

| File | Shows |
|---|---|
| `e36c782f`, `21862aab` | the park: lawn, trail stall, pen gate, slot board, next weight in its dashed ring, yellow buy pad, wall, city, whole HUD |
| `21b4138b`, `344b88ea`, `5e9280ca` | weights up close with name and "+N per lift" over them |
| `3d9daeb1` | the throw meter |
| `492ae61b` | the flight: section name, 3 level segments, height line, egg card, 2x luck button |
| `689d152c`, `6d862b8d`, `a1ec3d98`, `bea147f4` | the trail shop cards |

(all end in `-image.png`)

A second batch, taken on a phone held sideways (all end in `-image.jpg`):

| File | Shows |
|---|---|
| `9d79f713`, `ed3bafca` | the park HUD on a phone: button stack at the left with the numbers right under it, THROW! and AUTO in the middle, two pet tiles below, Pets and jump at the right; the next weight, huge, over its ring |
| `805f832c` | the My Pets panel |
| `b51ffd0e` | the throw meter with black film bars, "hold to cancel", the triple throw switch and the one-use luck clover |
| `c2898c6a`, `595c97c0` | a giant with a hammer smacks three eggs upwards: purple sky, speed lines, 2x button |
| `aa61510c` | the dragon's name slams on screen with its chance |
| `8fb113e2` | the dragon carries the three eggs to the right while the luck number climbs |

### What we match, and what stays ours

- **Match:** the game loop, the kind of place, layout of the park, camera, brightness and saturation, materials (glossy studded toy plastic, carved wood, glass towers), where things sit on screen, sizes of buttons and text, thick dark outlines on text and icons, how a card or panel is built, pace, drama.
- **Must be our own:** every model, texture, icon and picture is made by us. Their name, logo, pet designs, section names, bar names, trail names, prices, multipliers and wording are not used. No text is copied from the screenshots except everyday words (Shop, Pets, Throw, Auto, Common, Rare). Never repeat the player names seen in them. No Roblox logo or Roblox top bar.
- YouTube turns down copies that are "substantially identical", so where two choices look equally good, take the one that isn't theirs.
- No Christmas dressing (theirs is seasonal). String lights and flags are fine all year.

## 2. Simple

- The game is: **LIFT, THROW, HATCH, get stronger, go higher.** Understood in 5 seconds without reading.
- First egg in the sky within 15 seconds. Something new every 10 to 20 seconds early on.
- One goal at a time, one message at a time. White arrows on the grass point to the next thing to buy.
- Start with only LIFT and THROW! on screen. Each other button pops in when it is first useful.
- Few words. A picture and a number.
- Fun, not pressure: no countdown offers, streaks, spin wheels, lost rewards or anything paid. Never write "for kids".

## 3. The park (hub)

One unit = one game unit. The hero is 5.2 tall. The camera looks towards -z, from behind and above the hero, as in `e36c782f`.

**Ground:** big two-tone checker lawn, bright lime #5BEA0A / #2CD70C (measure the screenshots), each square covered in small raised rounded studs that catch the light. It has to look moulded and solid: baked normal and highlight, soft variation, crisp near, calm far. No path, no mown stripes. A soft skirt of thicker grass tufts at the wall is allowed.

**Layout** (positions are a start; the picture decides):

| Thing | Where | Notes |
|---|---|---|
| Start | (0, 0, 10) facing -z | |
| Pen | gate at (0, 0, -8); pen x -19..19, z -36..-8 | wooden rail fence with carved posts; arch gate with hanging board: "YOUR PEN" and "$9/s" live |
| Trail Shop stall | (-11, 0, -4), turned a little to the middle | carved wood, thick striped awning with scalloped edge, three paint pots dripping coloured trails; glowing cyan ring on the grass in front: walk in to open |
| Upgrades stall | (-19, 0, 6), turned to the middle | same family, different awning colour and goods; glowing green ring |
| Slot board | (6.5, 0, -7) | wooden board, paw, "7 > 8", green price plate, live numbers |
| Next weight | ring centre (13, 0, -3), r 3.6 dashed white ring | the next weight floats and turns slowly over it, with its name and "+N per lift" above |
| Buy pad | (9, 0, 4), r 1.7 | yellow studded round pad with dark rim; price floats over it; step on it to buy |
| Rebirth portal | (27, 0, -22) | big glowing arch, closed until useful |
| Colossal pets | behind the pen's left side, around (-30, 0, -34) | 3 of our own pets, 12 to 18 units tall, in crystal, gold and flame. They are the dream |
| Record sign | above the gate, far | your best height |
| Wall | square arena, 46 out from the centre, 9 high | warm brown studded brick, pale checkered cap with teeth, swags of leaves and coloured lights |
| City | just behind the wall, all round, 40 to 110 high | huge blue glass towers, white lattice tower, stone and red-brick blocks with roof gardens, some lit warm windows. They fill the top half of the picture |
| Trees | few, by the wall | rounded leaf clumps, studded detail |

**Light and colour:** noon sun, saturated deep-blue sky with white clouds, clean soft shadows, bright colours everywhere. Measure the screenshots (`tools/m.py`) and land close to their brightness, saturation and contrast. Never grey, never brown-tinted, never washed out.

**Material family:** glossy moulded toy plastic and carved wood with studs, bevels and thick edges. Buildings and stalls are chunky and built from believable parts. Everything is modelled in Blender with baked soft shading. No raw primitives, no black outline around 3D objects (their weights do have a thin dark edge when highlighted; a soft dark rim is allowed on the weight you can buy).

## 4. The character

A **regular, modern person**, not a Roblox figure, not a costume: an athletic teenager with real proportions for a stylised game (head about a quarter of the height, neck, shoulders, waist, knees, proper hands and shoes), like the lead of a polished mobile game. Messy modern hair, plain friendly good-looking face, plain T-shirt with one egg print, joggers or cargo trousers, chunky trainers, wrist tape. No helmet, goggles, scarf, basket or dungarees. Skin and hair colours can be changed. Arms and shoulders grow in 5 steps as strength grows, and it is obvious.

**The owner on the first draft: "The character looks really cursed. It's got really ugly fingers, a strange face, weird arms and thin arms."** So:
- **Arms:** strong from the very first level. Round shoulders, full upper arms with a clear biceps, thick forearms that taper into the wrist. Upper arm at least half as thick as the head is wide, forearm not much less. No sticks, no cup sleeves, no gap or step where arm meets sleeve. Step 5 is hugely muscular.
- **Hands:** chunky, simple and closed. A mitten-like block with four short, fat, rounded fingers held together and a thumb, never separate thin sausages, never longer than the face is tall. At rest a loose fist. Fists on the bar, flat palms round the egg.
- **Face:** simple and cute rather than realistic. Smooth round head shape, big friendly eyes set low and wide, short brows, a tiny soft nose with no hard shadow, small warm smile, soft cheeks, same skin colour as the arms and neck. If a realistic feature looks odd, leave it out.
- **Body:** wide shoulders and chest, narrower hips, strong legs, big trainers: a sporty, confident stance.
- Judge it at game size from behind, at the throw meter from the front, and close up. If anyone could call any of the three "cursed", it isn't done.

Reuse the rig, bone names and clip list we already have (below), so all animation code keeps working.

## 5. Lifting

**It is a BICEP CURL.** The owner: "it's not squats, it's bicep curls." No squat, no overhead press, no bar on the ground between lifts, anywhere in the game.

LIFT works anywhere: tap the LIFT button, or tap the world. The hero stands tall, feet apart, palms up under the bar, elbows close to the sides. The bar hangs at the thighs, and each lift curls it in a big arc up to the shoulders:

- **Normal curl, about 700 ms:** 0-90 small dip of the shoulders and a breath in; 90-330 the forearms swing the bar up, slow for the first bit, then fast, body leaning back a little against the weight, face straining; 330-430 squeeze at the top: biceps bulge big, bar trembles, **this is the hit moment** (number "+90" flies up, thump, small shake, sweat drops, ring of air); 430-700 it drops back, the arms catch it at the thighs, knees give a touch, bar and plates bounce, dust puffs off the grass.
- Tapping fast keeps a steady rhythm and speeds it up a little; pose and rhythm never break.
- **MEGA curl, every tenth in a row, about 1.4 s:** big wind-up swing, slow grinding curl with shaking arms and red face, explodes to the top, biceps swell cartoon-big for a moment, shockwave, crack ring in the grass, double-biceps flex and a grin.
- Bigger weights bend the bar more, lean him further back and shake more. The biceps swell on every curl, and grow for good in 5 steps.
- AUTO toggles curling by itself (free, bought once with cash).

**12 weights**, each bigger and wilder than the last, detailed and glossy like the ones in the screenshots, heads about as tall as the hero's body from number 4 on:
Timber, Boulder, Iron, Monster Tyre, Gold, Crystal, Magma, Thunder, Moon, Planet, Star, Black Hole. (Shown as "Timber Bar", "Boulder Bar" and so on.) The save index is the order.

When you buy one: camera close-up of the new weight, name slams in, "+N per lift", then it drops into your hands.

## 6. The throw

1. **THROW!** works anywhere. The hero lifts out a big egg and holds it in front with both hands. The camera swings to the front, low, city and colossal pets behind (`3d9daeb1`).
2. **Meter:** tall upright bar at the side, red at the bottom through orange, yellow and green to a small rainbow strip at the top; a white marker slides up and down. "TAP TO THROW!" Higher is better, rainbow is PERFECT.
3. The hero crouches, **jumps** and hurls the egg at the top of the jump (our own signature, and the name of the game). Shock ring, dust, camera kick.
4. **Blitz:** the egg tears up through every level you have already beaten in a blur of speed lines, their names flicking past, then slows into your own level. 3 to 5 seconds in all, however high.
5. **Flight screen** (`492ae61b`): top centre the section name with its little landmark icon and **three segments I, II, III** that fill; a height line with the live height; top right a dark card with the egg's picture, its title, the section and the luck ("2x LUCK"); wide view of rich scenery close by.
6. **2x buttons:** a round button with a clover gift and "2x" pops up in the sky for 1.2 to 1.6 seconds, then shrinks away. Tap in time and luck doubles. 2 or 3 on the way up and 2 or 3 on the way down, never two at once, at least 72 px, in thumb reach. Space or Enter works too. Missing one costs nothing.
7. **Egg titles, 10 egg types.** The title simply follows the total luck of the throw (2x buttons, dragon, clover), and each step changes the egg's shell, glow and trail and slams its title on screen: BASIC, LUCKY (x2), EXTRA LUCKY (x4), MEGA LUCKY (x8), SUPER LUCKY (x16), ULTRA LUCKY (x32), EPIC LUCK (x64), LEGENDARY LUCK (x128), MYTHIC LUCK (x256), COSMIC LUCK (x512). When luck jumps several steps at once, only the last title slams.
8. **Dragons** (see below) may turn up at the top.
9. The eggs fall back, the ground rushes up, impact.

Black film bars slide in at the top and bottom for the whole throw. "HOLD TO CANCEL" sits bottom left while the meter runs.

### Triple throw

Bought with cash in the Upgrades shop: Double Throw, then Triple Throw. You throw 2 or 3 eggs side by side, each with its own trail, and each hatches its own pet. An ON/OFF switch sits at the bottom of the throw screen. Kept through rebirth. Priced so that a normal player gets Double before the first rebirth and Triple soon after.

### Dragons

The owner: "the dragon is a multiplier thing that increases the rarity of their eggs. There's a green dragon, an ice dragon. Maybe add a red one, or a purple one, or a void one, or different types, that carry the eggs, fly to the right and then drop it when it's about to go down."

At the top of many throws:
1. The sky darkens to violet with speed lines. A colossal **stone giant** (our golem body, storm clouds round its shoulders, a tree-trunk mallet) winds up and SMACKS the eggs higher. Our own design: no hard hat, no Roblox figure.
2. The sky opens bright. The dragon's name slams on: **"FROST DRAGON, 1 in 5"**, in its colour.
3. The dragon sweeps in from the left, grabs the eggs in its claws, and flies to the **right** across a big painted cloud sky, wings beating, body rolling, while the luck number under its name climbs fast to its full value. The eggs turn into that dragon's eggs: scales and little horns in its colour.
4. At the right it throws its head back, lets go, and the eggs drop. The fall begins.
About 4 seconds in all, shorter when hurried.

**16 dragons.** The first six are made with the base body in `assets/dragons.*`; the other ten, with two more bodies (a long wingless serpent dragon and a stout, short-necked wyvern), come in `assets/dragons_b.*`. Code reads the list from `EGG.data.DRAGONS` and never assumes how many there are.

| Dragon | Look | Chance | Luck |
|---|---|---|---|
| Jungle | green, leaf wings, thorn spikes | 1 in 3 | x1.5 |
| Frost | ice blue, crystal horns, frosty breath | 1 in 5 | x2 |
| Ocean | serpent, teal and coral, fins, foam trail | 1 in 10 | x2.5 |
| Fire | red and gold, burning mane and tail tip | 1 in 12 | x3 |
| Sand | wyvern, desert gold, cobra hood, sandstorm trail | 1 in 20 | x3.5 |
| Stone | wyvern, mossy rock plates, glowing runes | 1 in 25 | x4 |
| Amethyst | purple, gem plates, curled horns | 1 in 30 | x5 |
| Storm | serpent, dark cloud body, lightning whiskers | 1 in 35 | x5.5 |
| Candy | wyvern, pink and mint, wafer wings, sprinkles | 1 in 50 | x6 |
| Royal | white and crimson, crown, gold armour, long moustache | 1 in 75 | x8 |
| Void | black and violet, stars inside, torn smoke wings, glowing eyes | 1 in 100 | x10 |
| Robot | wyvern, steel plates, jet wings, neon eyes | 1 in 150 | x12 |
| Bone | skeleton, green ghost fire between the ribs | 1 in 200 | x15 |
| Shadow | serpent, ink and red, melting edges | 1 in 300 | x20 |
| Rainbow | pearl white, flowing rainbow mane, feather wings | 1 in 400 | x25 |
| Galaxy | huge serpent made of night sky, planets round its horns | 1 in 1,000 | x50 |

**Every dragon also comes in 4 finishes:** normal, Golden (1 in 10, luck x2), Crystal (1 in 50, luck x3), Cosmic (1 in 250, luck x5). That is 64 different dragons. The slam reads "GOLDEN FROST DRAGON, 1 in 50".

One roll per throw, at most one dragon, and the chances shown are the real ones. The third throw of a new game always meets the Jungle Dragon, so everyone sees it early. Dragon luck multiplies with the 2x buttons. The rules may retune the luck values for pace, not the idea.

### Lucky Clover

A one-use x10 luck. Card at the right of the meter screen: clover, "10x LUCK", "TAP TO USE 1", "4 LEFT". Earned from goals, first time in a new section and finished index pages. Never sold.

**12 sections, 3 levels each, 36 levels.** Ground, then clouds, then space, and on up:

| # | Section | Level looks (low, middle, high) |
|---|---|---|
| 1 | Big City | street and shopfronts, glass windows, rooftops and cranes |
| 2 | Clouds | fluffy, cloud castles, thunderheads |
| 3 | Sky's Edge | jet stream and balloons, aurora, curve of the Earth |
| 4 | Low Orbit | satellites, space station, solar farm |
| 5 | The Moon | approach, craters and base, dark side crystals |
| 6 | Red Planet | canyons, dust storm, volcano |
| 7 | Asteroid Belt | tumbling rocks, mining, ice comets |
| 8 | Ring Giant | bands, rings close up, moons |
| 9 | Nebula | pink clouds, space whales, glowing pillars |
| 10 | Star Nursery | baby stars, binary suns, supernova |
| 11 | Black Hole | bending light, disc, the edge |
| 12 | Edge of the Universe | broken tiles of space, golden doors, white light |

**Pets:** 12 per section, 4 per level, found only there: 144, plus 6 rebirth pets, 150 in all. The 78 existing pets keep their saved ids: the old Backyard and Treetops pets make up Big City, Cloud Nine and Jet Stream make up Clouds, the rest go to the section they fit. New pets are added at the end with new ids.

## 7. The hatch

Long and exciting, 5 to 6 seconds, about 7 for Legendary and up; a tap hurries it after the first three.
Impact and crater, then the egg wobbles, rests, shakes harder; three cracks, each with a small screen shake and shell chips; light through the cracks; the top lifts; **black silhouettes of that level's pets switch one after another, fast and then slower, with a tick and a tiny shake each, and stop on the real one**; colour floods in, burst, rarity slams on: COMMON, RARE, EPIC, LEGENDARY, MYTHIC, SECRET, then name, NEW!, and $ per second. Then the pet trots off to the pen.

The silhouettes are an honest shuffle of that level's pets; never stop next to a rarer one to tease. Luck is earned by playing only. The index shows the true chances.

**Finishes** happen by themselves and multiply income. Ten looks for every pet, so 150 pets make 1,500 looks:

| Finish | Chance | Income | Look |
|---|---|---|---|
| Normal | | x1 | |
| Gold | 1 in 12 | x2 | real polished gold |
| Frozen | 1 in 20 | x2.5 | ice shell, frost on top, cold mist |
| Candy | 1 in 30 | x3 | glossy swirls and sprinkles |
| Lava | 1 in 50 | x4 | dark crust, glowing cracks |
| Neon | 1 in 80 | x5 | dark body, bright moving edge lines |
| Crystal | 1 in 150 | x7 | faceted, see-through, sparkling |
| Shadow | 1 in 300 | x10 | ink black, coloured eyes, smoke edge |
| Rainbow | 1 in 700 | x15 | colours flowing over the body |
| Galaxy | 1 in 2,000 | x30 | moving stars and nebula inside |

**Sizes, from really small to massive.** Every hatched pet rolls a size, and you can see it at once next to the hero (5.2 units tall):

| Size | Chance | Height | Income |
|---|---|---|---|
| TEENY | 1 in 60 | 0.6, fits in a hand, zooms about squeaking | x4 |
| Tiny | 1 in 12 | 1.1 | x1.5 |
| Small | 1 in 5 | 1.8 | x1 |
| Normal | the rest | 2.6 | x1 |
| Big | 1 in 6 | 4 | x1.5 |
| HUGE | 1 in 30 | 6.5, taller than you | x3 |
| GIANT | 1 in 150 | 11, looks over the fence | x6 |
| TITANIC | 1 in 1,000 | 20, towers over the whole park, the ground shakes when it walks | x15 |

Inside a size, height varies by up to 12% either way, so no two look the same, and different kinds of pet have their own natural size too: a whale or golem is bigger than a hamster. Small ones are rare treasures as well, not a bad result. Big ones move slowly and heavily with a deep sound; small ones fast and high. The pen makes room: the biggest stand at the back or outside behind the fence, the smallest in front, and none hides the gate or blocks the way. The hatch shows it off: a TEENY pet pops out of a huge egg, a TITANIC one bursts it and grows until the camera has to pull back. The label says the size and the weight ("TITANIC Pebble Pup, 640 t"). Luck improves finish and size chances too. The rules may retune chances and income for pace. The index counts pets, and shows small coloured gems for the finishes found; finishes are never needed to finish a page.

The label over a pet in the pen: rarity, "Gold Pebble Pup", "$5/s".

With a double or triple throw the eggs land side by side, and all of them shake, crack and flick through silhouettes together, stopping one after the other, left to right. The whole show stays under 8 seconds.

**Your pets.** The pen fills itself with your best pets, so nobody has to open a menu. The best pet follows you about, with its name and "1 in 4,000" over it. The **My Pets** panel is there for those who like it: a list with picture, chance tag, name, "+$231/s" and a blue button to put the pet in the pen or take it out, and a padlock that protects it; along the bottom **EQUIP BEST**, **+1 SLOT** with its price, and **SELL** for the spares. At most 100 pets in the bag; when it is full the weakest unlocked spares are sold by themselves.

## 8. Money and upgrades

Money is cash, written "$4.16K", green with a dark edge. Pets in the pen earn it each second; it pops off them.

- Next weight: buy pad in the park.
- **Trail Shop:** 20 trails: Cloud, Ocean, Cherry, Lava, Frost, Storm, Gold, Rainbow, Galaxy, Neon, Candy, Secret, and then Slime, Sakura, Pixel, Toxic, Comet, Phantom, Dragonfire, Cosmic (added after the first 12, at any price step; the save index is the order of adding, the shop sorts by price). Each multiplies strength per lift.
- **Upgrades:** Throw Power, Pet Cash, Luck, Auto Lift, Double Throw, Triple Throw.
- **Pen slots:** slot board.
- **Rebirth:** portal. Stronger lifts and more cash for ever, plus a new pet.
- **Index:** all pets by section and level, silhouettes for the missing ones, chances, and a tap on a level you have reached aims your throws there.

## 9. Screens

Positions as in the screenshots, drawn by us, better finished than most:

- **Left middle:** three square buttons stacked: Shop (upgrades), Index, Rebirth. Bright gradient tile, thick dark edge, big hand-drawn icon breaking out of the frame, white outlined label along the bottom, red badge when something is ready.
- **Right middle:** round Pets button with a paw. My Pets opens as a panel on the right, park still visible on the left (`805f832c`).
- **Bottom left:** arm icon and strength, cash roll and "$4.16K", pets and "+$9/s". Icons and coloured outlined numbers straight on the world, no boxes.
- **Bottom centre:** wide orange **THROW!** with a big egg overlapping its left end; LIFT beside it in blue with a barbell overlapping; small square red/green AUTO.
- **Below THROW!:** tiles of your two best pets.
- **Bottom right:** round see-through jump button. Joystick appears under the left thumb.
- **Top centre:** one goal card: purple, picture at the left breaking the frame, what to do, progress bar, green CLAIM when done.
- **Panels:** wide lilac header bar wider than the body, big icon breaking out at the left, white outlined title, dark purple body, a clear way out. YouTube asks us not to use an icon like its own close button in the top corner: use a red "DONE" tag or a back arrow. Trails and weights are big sideways cards, each with its own coloured background and a picture of the egg and its trail, name, rarity, "x2 strength" pill and price button (green if you can afford it, red if not).
- **Type:** Montserrat 900 and 800 (`vendor/fonts/`), white or bright, with a thick dark outline (#150C2B). Names of places and weights are big, coloured and float in the world.
- The dragon and giant scenes have the dragon's name, chance and luck bar top centre, where the section name was, and the egg card top right with the total luck.
- Works on phone upright, phone sideways (match the second batch), square and desktop. Upright phones: same places, smaller, main buttons across the bottom.

## 10. Technical contract

1. **No WebAssembly, eval or workers, no outside links.** Quantised GLB with no meshopt or Draco. Relative paths, plain file names.
2. Scripts are classic, one IIFE each, adding one object to the global `EGG`. Load order: three, three-addons, toy-material, data, core, assets, stage, world, hero, pets-material, pets-look, finishes, pets, bars, fx, sound, sky, flight, hatch, ui, skyui, main. Nothing runs at load time; `EGG.main.boot()` starts it all.
3. `next.html` is the new game while it is being built. `index.html` and `game.js` are the old game; leave them alone until the swap.
4. Models face +Z in the game, stand on y = 0. One material per atlas: `toyMaterial({ map })`, atlas 1024 WebP, each file under 512 KB. Every prop is one top-level node with a clear name; moving parts are children named `<prop>__<part>` with the pivot in the right place.
5. Hero bones: `bar, back, headTop` sockets, `bicepL/R, foreL/R` for arm growth. Clips (`lift` = one bicep curl, `pump` = fast repeat curl, `mega` = mega curl, `carry`/`carryrun` = bar hanging at the thighs): idle, run, jump, fall, land, lift, pump, mega, bounce, throw, watch, knockback, leanin, flinch, cheer, carry, carryrun, flex, wipe, plus `hold` (egg held in front with both hands).
6. Pets: `src/pets-material.js` (`EGG.petKit`), 9-bone skeleton, 3-colour zone atlas, face sheet, add-ons. `art/blender/petkit.py` explains how to add a body.
7. Budgets: park at most 100 draw calls and 180,000 triangles with shadows; 10 atlases; 3 MB before play can start; 10 MB in total. Quality steps for slow phones.
8. At most 2 bright flashes a second. `prefers-reduced-motion` removes shake and hard zoom. Pause and resume safe. Touch, mouse and keyboard. Never block Esc.
9. Blender: `$PY art/blender/<set>.py 1024 16` with `PY=/tmp/claude-0/s/693399703448/scratchpad/research/tech/venv/bin/python` (16 samples for drafts, 64 for final). Pack with `art/web/pack.mjs`. Raw output in `art/build/<set>/` (git-ignored).
10. Screenshots: Playwright, chromium flags `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`.

### Asset sets and node names

| Set | Files | Nodes |
|---|---|---|
| hero | `assets/hero.*`, `hero_face.webp` | skinned hero |
| city | `assets/city1.*`, `city2.*` | `tower_glass_a/b/c`, `tower_lattice`, `block_stone`, `block_brick`, `block_step`, `crane`, `wall`, `wall_corner`, `lights` (one swag section), `tree_a`, `tree_b`, `bush`, `billboard` |
| park | `assets/park1.*`, `park2.*` | `trailstall`, `upstall`, `gate`, `fence`, `fence_post`, `slotboard`, `ring` (dashed), `pad`, `portal` + `portal__swirl`, `recordsign`, `egg`, `egg_top`, `egg_bottom` (zigzag split of the same egg) |
| bars | `assets/bars1.*`, `bars2.*` | `bar_timber, bar_boulder, bar_iron, bar_tyre, bar_gold, bar_crystal, bar_magma, bar_thunder, bar_moon, bar_planet, bar_star, bar_hole`; along X, centred on the grip, grip radius .12 to .16 |
| more dragons | `assets/dragons_b.*` | `serpent`, `wyvern` (skinned), add-ons per type; same clips and claw sockets |
| dragons | `assets/dragons.*` | `dragon` (skinned, side-on flyer), add-ons per type `jungle_*, frost_*, fire_*, amethyst_*, void_*, rainbow_*`, `giant_mallet`; clips `fly, grab, carry, drop, roar` |
| sky | `assets/sky1.*`, `sky2.*`, `sky3.*` | scenery pieces for the 12 sections |
| pets | `assets/pets_a.*`, `pets_b.*`, `pets_c.*` | see petkit |

Old farm sets (`farm*`, `launch*`, `shops*`, old `bars1`) may be mined for parts, such as trees, fence and egg, and are deleted when nothing uses them.

### Who edits what while several teams work

- **Variety team:** `src/data.js`, `src/core.js`, `tools/test-core.js`, `tools/sim/run.js` (from the moment the first rules are finished until everything is joined), `src/finishes.js`, `src/dragons-b.js`, `src/ui-variety.js`, `assets/dragons_b.*`, `assets/cards2.webp`, `art/blender/dragons_b.py`. The park integrator uses the core as it is and reports problems instead of editing those files. Its API only gains things.
- Always read lists (dragons, finishes, sizes, egg titles, trails, weights, pets) from `EGG.data`; never count on a fixed number.
- **Hero team:** `art/blender/hero.py`, `assets/hero.*`, `assets/hero_face.webp` are being reworked by their own small team after the owner's feedback. Use them as they are; do not edit them.
- **Pet sizes** changed late (section 7, eight sizes from TEENY to TITANIC). If the core still has an older size table, whoever joins the game brings it up to date.
