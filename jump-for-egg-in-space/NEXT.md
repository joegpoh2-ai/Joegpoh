# Where we stopped (29 December 2026)

The owner said to stop and carry on another day. Do not restart anything until they ask. `DESIGN.md` is the rulebook.

## Done
- `next.html` is a playable park: walk, bicep curls, 12 weights, shops, pen, index, rebirth, saving. The flight and the egg opening in it are simple stand-ins.
- New character (`art/blender/hero.py`, `assets/hero.*`). Shown to the owner, who has not yet said whether they like it.
- `index.html` and `game.js` are still the old game, untouched, until the new one is tested.

## Half done (drafts, not checked, not used by the game yet)
- Dragons: `art/blender/dragons.py`, `src/dragons.js` (body shape only)
- Sky: `art/blender/sky.py`, `sky_far.py`, `src/sky.js`
- 12 more pet bodies: `art/blender/pets_b.py`, `pets_c.py`, `src/pets-c.js`
- 8 pet sizes: `drafts/sizes/` (tests passed in the draft; prices still need retuning before it replaces `src/data.js` and `src/core.js`)
- 10 pet finishes: `drafts/finishes/`

## Still to do
1. Fix the review list below.
2. Finish the drafts above, then the real flight and the long egg opening. The briefs are in `drafts/plan/stage2.js`.
3. Join everything, test, swap `next.html` in as `index.html`, update the artifact and the upload zip, then delete `drafts/`.

Never tested: a real phone, inside YouTube, sound by ear.

The owner's screenshots are not in the repository because they show other players' names. If they are gone, ask for them again.

## Review of the park: 7.4 out of 10, likeness 8.6 out of 10
None of these fixes has been made yet.

### Fix
- 1. BUG: the 2x luck button cannot be tapped. Steps: any throw, any size, tap the round 2x gift. In src/ui.js the full-screen .tapzone (line 223) comes after .layer.sky (line 222), and ui.css line 102 gives it pointer-events:auto in flight and dragon mode. It covers the button: elementFromPoint at the button's centre returns 'tapzone'. The tap never doubles luck and hurries the flight instead, so the button vanishes sooner. The Space key works (luck went to 3x and 'LUCKY' slammed). Fix: put tapzone before the sky layer in the HTML, or give .layer.sky a higher z-index. The real flight.js will inherit this bug because it is in ui.js and ui.css. Add a test that taps with the mouse at the button's centre.
- 2. Your pets are nearly invisible from the start view, so the payoff of the whole game is missing. In park/start-desktop.png and start-phone.png the pen looks like an empty lawn with 2 or 3 tiny dark blobs, and their labels sit on top of the gate and slot board. In the reference a gold pig stands big and shiny right behind the fence. Fix in src/pets.js: put the best 4 or 5 pets in a front row 3 to 6 units behind the fence, either side of the gate opening. Scale them so they read at start distance (at least the hero's height for the best two), face them to the camera, and send the rest behind. Fade labels unless the hero is within about 12 units, and never draw one over the gate board or slot board.
- 3. Phone upright: the next thing to buy is off screen. At 412x915 the floating weight, its name, its price, the yellow pad and the white arrow are all cut off at the right edge ('Cryst / +1.87K'), and the trail stall is half cut at the left. A phone player sees no goal. Fix in stage.js and world.js: for portrait, pull the ring and pad towards the middle (about x 7 to 8) or pull the camera back about 25% with a wider fov, so stall, hero and pad all fit. Whenever the goal is off screen, show a big white arrow with the price at the screen edge, pointing to it.
- 4. The white arrow covers what it points at. It sits on the weight's name in every start picture ('Crystal [arrow] r', 'Gold B'), and the price floats over the lower half of the weight. Fix: put the arrow over the yellow pad only, bobbing just above the price as in the reference. Lift the weight's name block about 1.5 units, move the price to the pad's front edge, and never draw two world labels in the same screen box.
- 5. The next weight often shows end-on and reads as a small lump (d00.png, both start pictures). The reference weights are always big and readable. Fix in bars.js: swing it plus or minus 35 degrees round broadside to the camera instead of a full spin, make it 25 to 35% bigger over the ring, and give the weight you can afford a soft glow and thin dark rim.
- 6. Walking towards the camera breaks the picture. Hold S or pull the stick down from the start: the camera stays put, stops at the wall (z about 41.8), the hero slides down behind LIFT and THROW until only his hair shows, then the view snaps round to look straight down at him by the wall (sheet critic_park/s_g1.png, frames 2 to 4 and 14). Fix: when the hero's screen position drops below about 62% of the height, ease the yaw behind him over about 0.8 s or back the camera up, and clamp him inside a safe box above the buttons. Also treat the gate arch as an obstacle: with the hero near (0,20) and the camera turned half round, the lens sits inside the paw medallion and one brown block fills the screen (t/f-c.png; I reached that by placing hero and yaw directly, not by dragging).
- 7. Loading: 7.97 MB (46 files) had been fetched by the time a brand-new game was ready, against the 3 MB budget. A new player needs only the hero, city1 and city2, park1 and park2, the timber and boulder weights, icons and font. Load bars2, pets_a beyond the first level, park2_eggs (403 KB), cards and the later weights after the first LIFT is on screen. Total fetched in a late-save session was 8.48 MB before the sky, dragon and new pet sets arrive, so the 10 MB total is already at risk.
- 8. The hatch reveal hides the pet. The word COMMON covers the hero's whole upper body and sits on top of the pup, the name is grey and half-transparent, and the pet is only about 130 px tall. hatch.js is a stand-in, so build the real one to these rules: pet at least 45% of screen height in the centre, rarity word above it, name and $ per second below it, nothing over its face, the hero stepped back out of the frame, and silhouettes as the main event.
- 9. The flight is a stand-in and shows it. 'Clouds II, 3,765 m' and 'Sky's Edge, 14 km' still show the same office towers at the same height, and at 15 m the egg is already level with skyscraper roofs. Lit rows and window grids repeat plainly. The dragon is only a word on a flat purple sky with nothing carrying the egg. This is the biggest gap to the second batch of screenshots. Put the height line on top of the egg and keep it off the 2x button, which it now cuts through.
- 10. Red '!' badges shine through open panels. The Pets badge draws bright over the dimmed screen beside or over the panel edge in Upgrades, Index, Rebirth and Trail Shop, at tablet, phone sideways and phone upright. Hide HUD badges while a panel is open, or raise the panel's z-index above them in ui.css.
- 11. Phone sideways: the goal card's '+1 clover' is cut by the CLAIM button, the 'Trail Shop' sign is half hidden behind the card, and THROW! covers the hero's legs and the bottom of the weight. Move the hero up about 8% of the height in the landscape framing and shorten the card text.
- 12. The goal card hides things on tablet. While lifting, the 'BEST 373 km' sign is fully covered, leaving two posts and a sliver of digits. Lower or shift the record sign, or make the card about 15% narrower after 3 seconds. Fade any world sign that is under the card or under the round Pets button ('$21M' and 'Moon Bar' are cut by it).
- 13. The normal curl could hit harder. The pose, strained face, sweat, dust and mega curl are very good, but on a normal rep the bar stays almost straight, the biceps do not visibly swell at game size and the plates do not wobble at the top. Add a visible bar bend that grows with the weight, scale the biceps bones 1.25 to 1.35 for 120 ms at the hit, a 40 to 60 ms hit-stop and a 2 degree camera kick. From behind, the default view, the curl reads only as elbows moving, so swing the lift camera 25 to 35 degrees to the side when he starts lifting.
- 14. The meter shot hides the character. The egg covers him from chin to hips and also covers his hands, so the first front view of your hero is a hairdo and an egg. Make the egg about 20% smaller, hold it lower and a little to one side, show fingers round its sides, and give him an excited face. Keep the clover card off the YOUR PEN board behind it.
- 15. The face goes dull olive at game size, because the top light puts it in shade while the arms stay bright (b-r07.png, a1i.png). Add a soft warm fill on the head material or lift the baked shade on the face by about 15%, and add a catch light in the eyes.
- 16. Wrong or draft words and icons. The pet called 'Treetop Stag' shows a green-eared puppy. Index levels read like designer notes ('Street and shopfronts', 'Glass windows', 'Rooftops and cranes'). Rebirth uses the rocket icon for 'Strength per lift' where the arm belongs. The Rebirth bar looks completely full while the goal is not reached and no button appears: show '8/9' and cap the bar short of full.
- 17. Esc does nothing on the throw meter, although it closes panels. HOLD TO CANCEL does work (tested). Let Esc cancel the meter too, without blocking the key.
- 18. The white ground chevrons read as torn paper when the camera is low (b-r07.png, lifts). Make them rounder and thicker, let them slide towards the goal, and hide them while lifting.

### Keep
- The first picture. Lawn, stall, gate, wall and glass city match the owner's screenshots in place, brightness and gloss, and the studs, bevels and materials look built rather than coded. The owner would recognise it at once.
- The three colossal pets (ice dragon, crowned gold, flame owl). They are our own designs, they look expensive and they sell the dream.
- The character. He is now a real, likeable, athletic teenager with thick arms, simple closed fists, a friendly face, good hair and good trainers. None of the three views looks cursed, and his arms visibly grow by the late save.
- The bicep curl itself: thighs to shoulders, elbows in, straining red face, sweat, dust, and the mega curl with crack ring, shockwave and grin. There is no squat or press anywhere in what I played.
- The weights: Crown/Gold, Crystal, Thunder (angry storm clouds) and Boulder with moss and snail are as good as or better than the reference.
- The buy moment: close-up, big name slam, '+N per lift', bills flying, then the weight drops into his hands.
- The interface: panels, trail cards, egg art, icons, outlined Montserrat, coloured numbers. It is at commercial level at all three sizes and none of it looks like web cards.
- The opening flow: only LIFT with one arrow on screen, first egg in the air about 5 seconds in, first pet back in the park at about 12.6 seconds, first trail at about 32 seconds. What to do is clear at once on tablet and sideways phone.
- Technical health: no console errors and no missing files in any of my runs, 34 to 66 draw calls in the park. Triangles reach 180,351 with a late save, right at the 180,000 limit, so add nothing more there without trimming. Real frame rate on a phone and the sound are untested: I only had a software renderer and no audio.

### Perhaps too close to the other game (the owner wants it very similar, so decide with them)
- The egg held at the meter and thrown: an off-white shell covered in raised square plates with a few tan ones. This is almost exactly the reference's 'Plain Egg' and is the closest model copy in the game. Use the look already on our T-shirt, stall and THROW button instead (speckles, or a painted zigzag band on a smooth glossy shell), or round or hexagonal plates in our own colours.
- The name 'Trail Shop' is their exact sign and panel title, on the same lilac woven header with a gold star at the left. Rename it, for example 'Egg Trails' or 'Trail Stall'. The rainbow comet icon is ours and fine.
- Throw screen wording repeated word for word: 'TAP TO THROW!', 'HOLD TO CANCEL', 'TRIPLE THROW' with an ON/OFF block, and the clover card's 'TAP TO USE 1' and '4 LEFT'. Change most of them, for example 'TAP!', 'HOLD TO STOP', '3 EGGS', 'USE 1' and 'x4'.
- My Pets panel: the title 'My Pets', 'Equip Best' and the order of the three bottom buttons (yellow, pink, red) match theirs. Suggest 'Your Pets', 'Best Team', and a different button order or colours.
- The stall: blue and white striped scalloped awning, three pots dripping three colours and a cyan glowing ring in front is the same picture as theirs. The model is our own, but change the awning colours (violet and cream, or yellow and white) and keep the rainbow egg on the roof as the main sign.
- The wall: brown studded brick, pale two-tone checker cap with teeth, and a green garland with bows and coloured bulbs is very near theirs. The garland with bows also still reads as Christmas, which the rulebook forbids. Swap it for festival flags or paper lanterns and tint the cap.
- The slot board's '7 > 8' beside a red paw with a price plate below is the same layout and format as theirs. Small change: '+1 pet' with a pen icon.
