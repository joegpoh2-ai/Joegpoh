// ui-mock.js - dev only. Plays the real rules (src/data.js, src/core.js) for a moment and hands their view to the menus, so every screen is tested with true shapes and numbers.
//   UIMOCK.game(loops) -> a game that played for that long (always the same dice)      UIMOCK.SCREENS[name] = { at: loops, set: view => patch, after: ui => {} , bg }
(function () {
  const C = EGG.core, D = EGG.data, made = {}, T0 = 1.8e12;
  function game(n) {
    if (made[n]) return made[n]; const g = C.create('', T0, { rng: C.rng(11) });
    for (let k = 0; k < n; k++) { for (let i = 0; i < 40; i++) { g.tick(.2); g.tapLift(); } const v = g.view(); if (v.goalReady) g.claim('goal'); v.shop.forEach(s => { if (s.can && (s.key !== 'slots' || k % 3)) g.buy(s.key); }); v.trails.forEach(t => { if (t.can && !t.owned && k % 2) g.buy('trail', t.i); }); if (k % 2 === 0) { const s = g.startThrow(); if (s && s.ok) { g.resolveThrow(.6 + (k % 5) * .1); g.hatch(); } } }
    return made[n] = g;
  }
  const sheet = (k, more) => v => Object.assign({ sheet: k }, more && more(v)), fl = (o, d) => () => ({ mode: d ? 'dragon' : 'flight', dragon: d || null, flight: Object.assign({ section: 0, tier: 2, title: 0, luck: 1.46, eggs: 1 }, o) });
  const TT = D.TITLES || D.EGGS || [], tick = (seg, h, y) => u => u.tick({ flight: { seg, h, y: innerHeight * y } });
  const SCREENS = {
    first: { at: 0, set: () => ({ point: 'lift' }) }, hub: { at: 40, set: () => ({ point: null }) }, goal: { at: 6, set: v => ({ goal: { pic: 'trail:1', text: 'Buy the Ocean trail', now: 1, max: 1, pay: 900, ready: true }, auto: false, badge: { shop: 2, index: 3, rebirth: 0, pets: 1 } }) },
    late: { at: 420, set: () => ({ badge: { rebirth: true, index: 3 }, auto: true, point: 'throw' }) },
    meter: { at: 60, bg: 'meter', set: () => ({ mode: 'meter', multi: { n: 3, on: false }, clover: { n: 4, on: false, luck: 10 } }), after: u => u.tick({ meter: .47 }) }, meter2: { at: 60, bg: 'meter', set: () => ({ mode: 'meter', multi: { n: 3, on: true }, clover: { n: 3, on: true, luck: 10 } }), after: u => u.tick({ meter: .96 }) },
    flight: { at: 60, bg: 'city', set: fl({}), after: tick(2.32, '86 m', .34) }, flight2: { at: 300, bg: 'city', set: fl({ section: 4, tier: 1, title: 6, luck: 14.63, eggs: 3 }), after: tick(1.7, '46,000 km', .42) },
    dragon: { at: 60, bg: 'city', set: fl({ section: 1, tier: 0, title: 3, luck: 4.16 }, { i: 1, finish: 0, luck: 1 }), after: u => u.tick({ dragonLuck: 1.42 }) }, dragon2: { at: 60, bg: 'city', set: fl({ section: 8, tier: 2, title: 8, luck: 2160, eggs: 3 }, { i: 15, finish: 1, luck: 1 }), after: u => u.tick({ dragonLuck: 48.2 }) },
    trails: { at: 14, set: sheet('trails') }, trails2: { at: 14, set: sheet('trails'), after: () => { document.querySelector('.body').scrollLeft = 1700; document.querySelector('.body').scrollTop = 1300; } }, trails3: { at: 14, set: sheet('trails'), after: () => { document.querySelector('.body').scrollLeft = 1e4; document.querySelector('.body').scrollTop = 1e4; } },
    shop: { at: 14, set: sheet('shop') }, shop2: { at: 150, set: sheet('shop'), after: () => { document.querySelector('.body').scrollLeft = 1e4; } },
    index: { at: 150, page: 0, set: sheet('index') }, index4: { at: 420, page: 7, set: sheet('index') }, indexR: { at: 420, tab: 'rebirth', set: sheet('index') }, dragons: { at: 300, tab: 'dragons', set: sheet('index') }, detail: { at: 420, page: 0, set: sheet('index'), after: () => { const n = document.querySelector('.pt:not(.miss)'); if (n) n.click(); } },
    pets: { at: 150, set: sheet('pets') }, pets2: { at: 14, set: sheet('pets') }, pets0: { at: 0, set: sheet('pets') }, rebirth: { at: 14, set: sheet('rebirth') }, rebirth2: { at: 420, set: sheet('rebirth') }, away: { at: 60, set: v => ({ sheet: 'away', away: { cash: 48230 } }) },
    settings: { at: 60, set: () => ({ sheet: 'settings', settings: [{ id: 'sound', pic: 'sound', name: 'Sound', on: true }, { id: 'music', pic: 'note', name: 'Music', on: false }, { id: 'gentle', pic: 'calm', name: 'Less shaking', on: false }, { id: 'hair', pic: 'star', name: 'Hair', pick: ['#2b1a12', '#7a4a22', '#e8b43a', '#d8472a', '#3a7aff', '#ff5ac8'], at: 1 }, { id: 'skin', pic: 'arm', name: 'Skin', pick: ['#ffd9b8', '#f0b98a', '#c98a5a', '#8a5636', '#5a3522'], at: 2 }] }) },
    say: { at: 60, set: () => ({}), after: u => u.say({ text: 'MEGA LIFT!', sub: '+2,400 strength', pic: 'bar/3', ms: 9e5, tone: 'good' }) }, pump: { at: 60, set: () => ({}), after: u => u.pump(460, 9) },
    slamd: { at: 60, bg: 'city', set: () => ({ mode: 'show' }), after: u => u.dragon(1, 1, { hold: 1 }) }, slamb: { at: 60, set: () => ({}), after: u => u.slam({ text: 'TITAN BAR', sub: '+780K per lift', style: 'bar', color: '#ff7a3a', hold: 1 }) }, slamn: { at: 60, bg: 'city', set: () => ({ mode: 'show' }), after: u => u.slam({ text: 'NEW LEVEL!', sub: 'Clouds II', style: 'new', hold: 1 }) }, slamp: { at: 60, bg: 'city', set: () => ({ mode: 'show' }), after: u => u.slam({ text: 'Clouds', style: 'place', color: '#8adcff', hold: 1 }) },
  };
  TT.forEach((t, i) => { SCREENS['t' + i] = { at: 60, bg: 'city', set: () => ({ mode: 'show' }), after: u => u.title(i, { hold: 1 }) }; }); ['Common', 'Rare', 'Epic', 'Legendary', 'Mythic', 'Secret'].forEach((t, i) => { SCREENS['r' + i] = { at: 60, bg: 'city', set: () => ({ mode: 'show' }), after: u => u.slam({ text: t.toUpperCase(), style: 'rar/' + i, hold: 1 }) }; });
  window.UIMOCK = { game, SCREENS };
})();
