# Jump for Egg in Space

A 3D, walk-around training game made for YouTube Playables, in a Roblox-simulator style: a blocky avatar you move around a studded baseplate, a lift zone, a launch pad, two shop stands, a pen full of 3D pets, and bold outlined text with chunky buttons. Built with three.js (bundled in `vendor/`, MIT licence) and plain JavaScript, with no build step.

The gameplay is inspired by the genre of Roblox "throw" simulators (such as Throw An Egg Into Space). The name, art, pets, places, barbells, trails, prices and layout are original.

## How it plays

0. **Move.** Use the joystick (or WASD / arrow keys) to walk, JUMP (or Space) to jump, and drag the screen to turn the camera. Mouse wheel zooms.
1. **Lift.** Tap LIFT (or press Q) to lift the barbell and gain strength. Lifting on the yellow LIFT ZONE pad gives double. Every 10th lift is a MEGA LIFT worth ×5 (a bar on the LIFT button fills up towards it), and lifting fast builds a combo with fire around you (for show only). There are 12 barbells, each with its own 3D model, from Foam to Black Hole. The next one turns on a stand by the lift zone; step on the pad in front of it to buy it, and it drops from the sky into your hands.
2. **Throw.** Walk to the LAUNCH PAD and tap THROW! (or press E). If you're not on the pad, your avatar walks there for you. You turn to face the camera holding the egg while a rocket-shaped gauge fills. Tap again to launch: at the star for PERFECT (+25% height), or just below for GREAT (+10%). More strength means a higher throw. The camera follows the egg up past clouds, planes, satellites, the Moon, planets, a nebula and a galaxy: 12 places, from the Backyard to the Edge of the Universe. A height ladder shows how far up you are, and a gold ring in the sky marks your best throw.
3. **Hatch.** The egg crashes down, hops three times while its glow turns to the pet's rarity colour, and hatches a pet from the highest place it reached, showing its odds (such as "1 in 23"). There are 6 pets per place (Common, Rare, Epic, Legendary, Mythic and Secret), 72 in all, plus 6 Rebirth pets: 78 pets. A pet you haven't found before also pays an index bonus.
4. **Earn.** Your best pets live in the PET PEN, with their name, rarity and income over their heads, and earn coins every second, even while you're away (half speed, up to 2 hours). When you have two or more, the best one walks with you. Step on the pad by the pen to buy one more slot.
5. **Rebirth.** Once you're strong enough, tap Rebirth. You lose your coins, strength, Barbell, Auto lift, Rocket arm and Coin magnet, but keep all pets, trails, Pen slots, Lucky eggs and your best height. Each rebirth adds ×1 strength per lift and +50% coins for good, gives you a halo and aura, and at rebirths 1, 2, 3, 5, 7 and 10 gives you a free Rebirth pet. The strength needed goes up 6× each time.
6. **Upgrade.** Walk onto the green mat at the UPGRADES stand (or tap Shop) and spend coins on a better barbell, auto lifts, rocket arm (higher throws), more pen slots, lucky eggs (rarer pets) and a coin magnet (more coins).
7. **Trails.** The TRAILS stand (or the Trails tab in the shop) sells 12 egg trails. Each one repaints your egg, changes the ribbon behind it and multiplies the strength you get per lift, from ×1.3 to ×30. Everything is bought with coins you earn in the game. Then repeat.

When you've found all 78 pets, the game says so; you can keep rebirthing to grow stronger. Saves from the older 48-pet version are upgraded automatically.

## Action feel

Big moments use the same few tools, all in the "Impact feel" section of `game.js`: a very short freeze on impact, slow motion, camera zoom and shake, squash and stretch, ground cracks, shock rings, flying bits and layered sounds (thuds, whooshes, rising notes) made in code. Flashes are soft and never more than two a second. If the device asks for reduced motion, the freezes, zooms and streaks are off and shaking and flashes are much weaker.

## Picture quality

Dark cartoon outlines, painted textures on the weights and stands, bunting, crystals, mushrooms and a golden egg monument on the ground; layered clouds, rainbows, islands, whales, planets, comets and asteroids in the sky; and a glow pass over the top. On slow devices the game turns off the glow first, then lowers the resolution, then the shadows.


Bright, saturated colours, a gradient sky, glossy reflections, sharp sun shadows and a town of towers and rockets around the lawn, all made in code. The game draws at up to 2x resolution and lowers it by itself on slow devices.

## Files

- `index.html`: the page, styles and buttons. It loads the YouTube Playables SDK first, as YouTube requires.
- `game.js`: all the game code. The 3D world, avatar, barbells, eggs and pets are built from shapes in code, so there are no image or model files.
- `vendor/three.min.js`: the three.js 3D engine (r159, about 650 KB), bundled locally because Playables can't load code from other sites. `vendor/three-LICENSE.txt` is its MIT licence.
- `vendor/lilita-one.woff2`: the Lilita One font (10 KB), under the SIL Open Font License in `vendor/lilita-one-LICENSE.txt`.

## YouTube Playables setup already built in

- Loads `https://www.youtube.com/game_api/v1` before any game code.
- Calls `firstFrameReady()` once the first frame is drawn, and `gameReady()` once the save has loaded and the game can be played.
- Inside YouTube it saves only with `loadData()` and `saveData()`, and never saves before loading finishes. Outside YouTube it saves in the browser's local storage.
- Stops the game loop, timers and sound on `onPause`, and restarts them on `onResume`.
- Follows YouTube's sound setting (`isAudioEnabled` and `onAudioEnabledChange`). There's no mute button in the game.
- Sends the best throw height (in metres) with `sendScore`. This matches the best height kept in the save.
- Makes no outside network calls, has no links, logins or ads, never locks orientation, and doesn't block the Esc key.
- Works with touch, mouse and keyboard, and fits tall, square and wide screens.

## Try it locally

```bash
cd jump-for-egg-in-space
python3 -m http.server 8000
# open http://localhost:8000
```

## Submitting to YouTube Playables

1. Apply to join the Playables program at https://developers.google.com/youtube/gaming/playables. YouTube decides who gets in.
2. Check the game with YouTube's Playables SDK Test Suite: https://developers.google.com/youtube/gaming/playables/test_suite
3. Zip `index.html`, `game.js` and the `vendor` folder, with `index.html` at the top level of the zip, and upload the zip in the Playables developer portal.
4. Read the current certification requirements before you submit. YouTube updates them from time to time.
