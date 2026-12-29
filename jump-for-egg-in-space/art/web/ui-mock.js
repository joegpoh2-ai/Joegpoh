// Example state for every screen. This file documents the shape EGG.ui.render() expects. Dev only.
(function () {
  const Z = [['Backyard', '0 m'], ['Treetops', '100 m'], ['Cloud Nine', '1.5K m'], ['Jet Stream', '12K m'], ['Stratosphere', '100K m'], ['Low Orbit', '800K m'], ['Moon', '6.5M m'], ['Red Planet', '50M m'], ['Ring Giant', '400M m'], ['Nebula', '3.2B m'], ['Star Nursery', '25B m'], ['Edge of the Universe', '200B m']];
  const P = 'Pebble Pup,Lawn Bunny,Puddle Duck,Golden Hamster,Hose Hydra,Lucky Clover Cat,Leafy Sprout,Branch Owl,Canopy Cat,Sunny Parrot,Treetop Stag,Secret Squirrel,Fluff Puff,Drizzle Kitty,Rainbow Bun,Storm Hawk,Thunder Golem,Rainbow Pegasus,Jet Pup,Gale Fish,Turbo Bun,Thunder Drake,Cyclone Serpent,Jet Captain,Ozone Owl,Aurora Fox,Frost Jelly,Sky Serpent,Northlight Stag,Frozen Sphinx,Satellite Bot,Orbit Otter,Comet Kit,Solar Drake,Meteor Wolf,Astro Hen,Crater Cat,Moon Bun,Lunar Bot,Eclipse Dragon,Lunar Phoenix,Moon King,Dust Devil,Rover Pup,Red Alien,Mars Phoenix,Lava Titan,Martian Emperor,Ring Fish,Gas Blob,Storm Alien,Ringmaster Drake,Saturn Serpent,Ring Sovereign,Nebula Jelly,Cosmic Cat,Void Alien,Starlight Phoenix,Cosmic Whale,Nebula Unicorn,Baby Star,Pulsar Pup,Quasar Bot,Supernova Dragon,Nova Titan,Big Bang Bunny,Infinity Blob,Galaxy Bun,Universe Alien,Omega Star,Void Emperor,The First Hen'.split(',');
  const ODDS = ['1 in 2', '1 in 4', '1 in 8', '1 in 20', '1 in 50', '1 in 166'], found = i => i < 14 ? i % 7 !== 5 : i < 36 ? (i * 7) % 5 < 3 && i % 6 < 5 : false;
  const pets = z => ODDS.map((o, r) => { const id = z * 6 + r, f = z === 1 || found(id); return { id, name: P[id], rarity: r, odds: o, found: f, stars: f ? (id * 3 + 1) % 6 : 0, golden: f && (id * 3 + 1) % 6 === 5 }; });
  const N = ['Speckled', 'Leafy', 'Bubble', 'Honey', 'Lava Lamp', 'Snowcone', 'Neon Zap', 'Candy Swirl', 'Comet', 'Aurora', 'Supernova', 'Wormhole'], M = [1, 1.2, 1.45, 1.75, 2.1, 2.5, 3, 3.6, 4.3, 5.2, 6.3, 7.5], C = [0, 120, 900, 7.5e3, 6e4, 4.5e5, 3.5e6, 27e6, 21e7, 16e8, 13e9, 1e11];
  window.UIMOCK = {
    mode: 'hub', sheet: null, coins: 48250, strength: 6420, rate: 318, gear: true, jump: true, stick: true,
    menu: { shop: { show: true, badge: 2 }, album: { show: true, badge: true }, rebirth: { show: true } },
    hint: '', goal: { pic: 'hen/3', text: 'Reach Jet Stream', now: 7480, max: 12000 },
    main: { kind: 'lift', label: 'LIFT', sub: '+20 strength', pic: 'bar/3' }, labels: [],
    shop: { rows: [
      { id: 'bar', big: true, tag: 'Next weight', pic: 'bar/4', name: 'Cowbells', line: 'Each lift: 20 to 50 strength', price: 30000, can: true },
      { id: 'arm', pic: 'arm', name: 'Rocket Arm', line: 'Throws go 1.3x higher', level: 4, max: 15, price: 12500, can: true },
      { id: 'magnet', pic: 'magnet', name: 'Coin Magnet', line: '+25% coins from pets', level: 7, max: 15, price: 61000, can: false },
      { id: 'luck', pic: 'feather', name: 'Lucky Feather', line: 'Rare pets show up more', level: 2, max: 10, price: 90000, can: false },
      { id: 'slots', pic: 'pen', name: 'Bigger Pen', line: 'Room for 1 more pet', level: 7, max: 7, state: 'max' },
      { id: 'auto', pic: 'auto', name: 'Treadmill Hen', line: 'She lifts when you rest', level: 1, max: 6, price: 220000, can: false }] },
    trails: { cards: N.map((n, i) => ({ id: i, name: n, line: `x${M[i]} strength`, price: C[i], state: i === 2 ? 'on' : i < 4 ? 'own' : i > 9 ? 'locked' : 'buy', can: C[i] <= 60000 })) },
    album: { page: 1, pages: Z.map((z, i) => ({ name: z[0], pic: 'hen/' + i, pets: pets(i), half: '3 minutes of coins', full: '+5% coins for good' })) },
    rebirth: { pic: 'helmet/2', name: 'Brass Rim Helmet', str: [1.5, 2], coin: [1.5, 2], can: true, frac: .62, need: 'Reach the Moon', keep: [['pet', 'All your pets'], ['trail', 'Egg paint'], ['flag', 'Best height'], ['star', 'Pet stars']], reset: [['coin', 'Coins'], ['glove', 'Strength'], ['bar', 'Weights'], ['arm', 'Upgrades']] },
    places: { list: Z.map((z, i) => ({ name: z[0], height: z[1], open: i < 6, sel: i === 3, found: pets(i).filter(p => p.found).length, pets: pets(i), paws: 2, hint: '2 more eggs here, then a new pet for sure' })) },
    settings: { rows: [{ id: 'sound', pic: 'sound', name: 'Sound', line: 'Thuds, clucks and bells', on: true }, { id: 'music', pic: 'note', name: 'Music', line: 'The hens hum along', on: false }, { id: 'gentle', pic: 'feather', name: 'Gentle effects', line: 'Less shake, softer light', on: false }] },
    rest: { pic: 'helmet/1', name: 'New helmet on!', line: 'Your pets are asleep and everything is saved. Good time for a break.' },
    hatch: null,
    _hatch: { id: 9, name: 'Sunny Parrot', rarity: 3, odds: '1 in 20', income: 52 },
    _repeat: { id: 6, name: 'Leafy Sprout', rarity: 0, odds: '1 in 2', income: 14, repeat: true, stars: 4, line: 'One more star turns it golden' },
    flight: { names: Z.map(z => z[0]), place: 4, bestAt: .52, luck: 'Luck x1.15', skip: 'Tap to go faster', egg: 'egg' },
  };
})();
