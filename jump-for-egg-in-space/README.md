# Jump for Egg in Space

A tap-to-train idle game made for YouTube Playables. Plain HTML and JavaScript with no libraries and no build step.

## How it plays

1. **Curl.** Tap Curl, tap the scene, or press Space or C to gain strength.
2. **Throw.** Tap Throw egg, or press T. More strength means a higher throw. The egg passes 12 places, from the Backyard to the Edge of the Universe.
3. **Hatch.** The egg lands and hatches a pet from the highest place it reached. There are 4 pets per place (Common, Rare, Epic, Legendary), 48 in all.
4. **Earn.** Your best pets join your team and earn coins every second, even while you're away (half speed, up to 2 hours).
5. **Upgrade.** Spend coins on a better dumbbell, auto curls, rocket arm (higher throws), more pet slots, lucky eggs (rarer pets) and a coin magnet (more coins). Then repeat.

When you've found all 48 pets, the game says so; you can keep playing to max out your upgrades.

## Files

- `index.html`: the page, styles and buttons. It loads the YouTube Playables SDK first, as YouTube requires.
- `game.js`: all the game code and drawings. The art is drawn in code, so there are no image files.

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
3. Zip `index.html` and `game.js`, with both files at the top level of the zip, and upload the zip in the Playables developer portal.
4. Read the current certification requirements before you submit. YouTube updates them from time to time.
