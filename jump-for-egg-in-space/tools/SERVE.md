# Looking at the game

The new game loads GLB files, so it needs http; a double-clicked file does not work.

    node tools/shots.js --serve            # http://127.0.0.1:8080/next.html   the game
                                           # http://127.0.0.1:8080/__engine    only the farm, no rules and no menus

Playwright must be findable: `export NODE_PATH=$(npm root -g)`.

Pictures with frozen time, draw calls and triangles:

    node tools/shots.js start lift-lock    # engine shots, 1600x900 and 412x915
    node tools/shots.js --game start shop  # the same through next.html (EGG.main.shot(name) sets the state)
    node tools/shots.js --size=desktop --report --grey start

`--draft` uses art from art/build that has not been packed into assets/ yet. All options are at the top of tools/shots.js.
In the browser console of /__engine: `X.step(ms)` moves time, `EGG.stage.render()` draws, `X.at(x, z, degrees)` moves the hero.
