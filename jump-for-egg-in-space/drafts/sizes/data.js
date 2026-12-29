// EGG.data: every table in the game. No logic, no DOM, no three.js. Also loads in node (tools/test-core.js, tools/sim).
// Saves refer to rows by position: never reorder or delete a row in ROSTER, BARS, TRAILS, FINISHES, SIZES, DRAGONS or DRAGON_FINISHES. Add new rows at the end.
// Always read the length from the list, never count on a number.
//
//   SECTIONS[12]  { i, key, name, hue '#..' the main colour of its sky, levels: [three level numbers] }
//   LEVELS[36]    { i, section, tier 0..2, name 'Clouds II', look 'cloud castles', m height in metres, power throw power that reaches it, pets: [4 pet ids, commonest first] }
//   PETS[150]     { id, name, body, colors: [main, second, accent], parts: [ADDONS keys], look what to notice, line one short joke for the index, level, section, tier (all -1 for a rebirth pet),
//                   r row of RARITY, inc $ a second, chance 0..1 and oneIn (a plain egg landing on its level, any finish and size), need which rebirth brings it, 0 for sky pets,
//                   natural how big this kind is by nature (hamster 0.8, whale 1.25), kg what a normal-sized one weighs }
//   RARITY[6]     { name, color, inc income against a Common of the same level }
//   TIERS[3]      { r: [rarity of its 4 pets], oneIn, p: [chance in %, plain egg] }              LUCK_POW: how hard luck pulls on each of the 4
//   FINISHES[10]  { key, name '' for plain, oneIn (0 for plain), x income, pow how hard luck pulls, color, colors: [3 for effects] }
//   SIZES[8]      { key, name '' for normal, order 0 smallest .. 7 biggest, oneIn (0 for normal), x income, pow, h height in the park in units (the hero is 5.2), scale h against a normal pet,
//                   color, colors: [2, top and bottom] for its chip and gem }     SIZE_ORDER: the same rows from smallest to biggest, for every list on screen
//                   One pet stands h x natural x (1 - TUNE.heightSpread .. 1 + TUNE.heightSpread) tall: ask the core (height, scale and weight of every pet), never work it out again
//   DRAGONS[16]   { key, name, oneIn throws, luck, body 'dragon' 'serpent' 'wyvern', color of its name, egg: [scales, second, horns], line }
//   DRAGON_FINISHES[4] { key, name '' for plain, oneIn dragons, luck, color }
//   TITLES[10]    { key, name 'MEGA LUCKY', at total luck from which the egg is called this, shell: [2 egg colours], glow, color of the text }
//   CLOVER        { name, luck, section won for each new section, page for a finished index page }
//   BARS[12]      { key model is 'bar_' + key, name, gain strength per lift, cost }
//   TRAILS[20]    { key, name, mult strength, cost, r, colors: [3], card: [2 background colours] }     TRAIL_ORDER: the same rows sorted by price, for the shop
//   UPGRADES      { key: { name, line, costs: [price of level 1, 2, ..], from level that opens it, orThrows or this many throws, keep through rebirth, after key, at 'pad' 'upgrades' 'slots' } }
//   GOALS[]       { pic, text, need: [what, how many], pay, sec, at, clover }     REBIRTH, ADDONS, TUNE: see below
(function (root) {
  'use strict';
  const EGG = root.EGG = root.EGG || {};
  const NUMERAL = ['I', 'II', 'III'];

  // hue: the one dominant colour of its sky. levels: [what you see there, true height in metres].
  const KM = 1e3, LY = 9.461e15; // a light year in metres
  const SECTIONS = [
    { key: 'city', name: 'Big City', hue: '#3E9BFF', levels: [['street and shopfronts', 0], ['glass windows', 40], ['rooftops and cranes', 150]] },
    { key: 'clouds', name: 'Clouds', hue: '#7CCBFF', levels: [['fluffy clouds', 600], ['cloud castles', 2 * KM], ['thunderheads', 6 * KM]] },
    { key: 'sky', name: "Sky's Edge", hue: '#2F6BFF', levels: [['jet stream and balloons', 12 * KM], ['aurora', 100 * KM], ['curve of the Earth', 200 * KM]] },
    { key: 'orbit', name: 'Low Orbit', hue: '#2A3FC8', levels: [['satellites', 400 * KM], ['space station', 900 * KM], ['solar farm', 2e3 * KM]] },
    { key: 'moon', name: 'The Moon', hue: '#6A6BD8', levels: [['approach', 1e5 * KM], ['craters and base', 3.8e5 * KM], ['dark side crystals', 4e5 * KM]] },
    { key: 'mars', name: 'Red Planet', hue: '#F0592B', levels: [['canyons', 5.5e7 * KM], ['dust storm', 8e7 * KM], ['volcano', 1.2e8 * KM]] },
    { key: 'belt', name: 'Asteroid Belt', hue: '#A8743A', levels: [['tumbling rocks', 2.5e8 * KM], ['mining', 3.5e8 * KM], ['ice comets', 5e8 * KM]] },
    { key: 'rings', name: 'Ring Giant', hue: '#F2C14A', levels: [['bands', 1.2e9 * KM], ['rings close up', 1.3e9 * KM], ['moons', 1.5e9 * KM]] },
    { key: 'nebula', name: 'Nebula', hue: '#F03FB4', levels: [['pink clouds', 1300 * LY], ['space whales', 2500 * LY], ['glowing pillars', 5e3 * LY]] },
    { key: 'nursery', name: 'Star Nursery', hue: '#14C7B8', levels: [['baby stars', 8e3 * LY], ['binary suns', 1.1e4 * LY], ['supernova', 1.6e4 * LY]] },
    { key: 'hole', name: 'Black Hole', hue: '#5B1FB8', levels: [['bending light', 2.4e4 * LY], ['the disc', 2.6e4 * LY], ['the edge', 2.7e4 * LY]] },
    { key: 'edge', name: 'Edge of the Universe', hue: '#FFD98A', levels: [['broken tiles of space', 1e9 * LY], ['golden doors', 1.3e10 * LY], ['white light', 4.6e10 * LY]] },
  ];
  // Throw power (strength x Throw Power) that reaches each of the 36 levels.
  const POWER = [
    0, 200, 500, 1600, 4100, 9400, 1.9e4, 5e4, 1.5e5, 4.9e5, 1.2e6, 3.5e6,
    7.1e6, 9.6e6, 1.7e7, 4.8e7, 6.4e7, 1.2e8, 2.6e8, 3.7e8, 8.6e8, 1.5e9, 2.1e9, 5.1e9,
    9.3e9, 1.3e10, 2e10, 4e10, 5.8e10, 1.1e11, 2.1e11, 3.6e11, 8e11, 1.7e12, 3.4e12, 6.4e12,
  ];

  // inc: income compared with a Common pet from the same level.
  const RARITY = [
    { name: 'Common', color: '#B9C4D6', inc: 1 },
    { name: 'Rare', color: '#3E9BFF', inc: 1.7 },
    { name: 'Epic', color: '#B45CFF', inc: 3 },
    { name: 'Legendary', color: '#FFB01F', inc: 5.5 },
    { name: 'Mythic', color: '#FF3B6B', inc: 10 },
    { name: 'Secret', color: '#19E3C2', inc: 25 },
  ];
  // What the three levels of a section hold, commonest first. oneIn: chance of a plain egg; the commonest pet gets what is left. p: the same in %.
  // Luck L turns p into p x L^LUCK_POW (then all four are scaled to 100% again), so 2x luck is 2x the chance of the rarest pet for as long as it is rare.
  const TIERS = [
    { r: [0, 1, 2, 5], oneIn: [0, 4, 15, 1000] },
    { r: [0, 1, 3, 4], oneIn: [0, 3, 15, 100] },
    { r: [2, 3, 4, 5], oneIn: [0, 5, 20, 2000] },
  ];
  TIERS.forEach(t => { t.p = t.oneIn.map(n => (n ? 100 / n : 0)); t.p[0] = 100 - t.p[1] - t.p[2] - t.p[3]; });
  const LUCK_POW = [0, 0.3, 0.6, 1];

  // Every egg rolls once for the finish and once for the size. The chance of each is exactly 1 in oneIn for a plain egg; plain is what is left. x: income.
  // Luck L turns 1 / oneIn into L^pow / oneIn (scaled to 100% again): the rarer the finish, the more luck helps.
  const FINISHES = [
    { key: 'plain', name: '', oneIn: 0, x: 1, pow: 0, color: '#FFFFFF', colors: ['#FFFFFF', '#E6ECF5', '#C8D2E0'] },
    { key: 'gold', name: 'Gold', oneIn: 12, x: 2, pow: 0.12, color: '#FFC928', colors: ['#FFC21F', '#FFF1A8', '#B86A00'] },
    { key: 'frozen', name: 'Frozen', oneIn: 20, x: 2.5, pow: 0.16, color: '#9FE8FF', colors: ['#BFF2FF', '#FFFFFF', '#4FA8F0'] },
    { key: 'candy', name: 'Candy', oneIn: 30, x: 3, pow: 0.2, color: '#FF8AC8', colors: ['#FF7FC0', '#FFFFFF', '#5CE8C8'] },
    { key: 'lava', name: 'Lava', oneIn: 50, x: 4, pow: 0.24, color: '#FF6A2B', colors: ['#2B1418', '#FF5A1F', '#FFD23A'] },
    { key: 'neon', name: 'Neon', oneIn: 80, x: 5, pow: 0.28, color: '#4DFFB0', colors: ['#12122E', '#39FF9A', '#F03FFF'] },
    { key: 'crystal', name: 'Crystal', oneIn: 150, x: 7, pow: 0.32, color: '#6FE9FF', colors: ['#7FEFFF', '#FFFFFF', '#8F7BFF'] },
    { key: 'shadow', name: 'Shadow', oneIn: 300, x: 10, pow: 0.36, color: '#9A5CFF', colors: ['#0B0714', '#3A1C66', '#FF3B6B'] },
    { key: 'rainbow', name: 'Rainbow', oneIn: 700, x: 15, pow: 0.4, color: '#FF6FD0', colors: ['#FF4F6B', '#FFD93A', '#3FB8FF'] },
    { key: 'galaxy', name: 'Galaxy', oneIn: 2000, x: 30, pow: 0.45, color: '#8F7BFF', colors: ['#1A1048', '#7A3FF0', '#FF9FF0'] },
  ];
  // The row is the saved number, in the order they were added (row 3 used to be called Colossal). SIZE_ORDER is the order to show them in. h: height in units, the hero is 5.2.
  // Small and Normal earn the same; everything else is a treasure, the tiny ones too.
  const SIZES = [
    { key: 'normal', name: '', order: 3, oneIn: 0, x: 1, pow: 0, h: 2.6, color: '#FFFFFF', colors: ['#FFFFFF', '#C8D2E0'] },
    { key: 'big', name: 'Big', order: 4, oneIn: 6, x: 1.5, pow: 0.12, h: 4, color: '#7CF03A', colors: ['#B4FF5C', '#2FB81F'] },
    { key: 'huge', name: 'HUGE', order: 5, oneIn: 30, x: 3, pow: 0.2, h: 6.5, color: '#FFC928', colors: ['#FFE45C', '#F28A00'] },
    { key: 'titanic', name: 'TITANIC', order: 7, oneIn: 1000, x: 15, pow: 0.38, h: 20, color: '#FF3B6B', colors: ['#FF6F9A', '#B0104A'] },
    { key: 'teeny', name: 'TEENY', order: 0, oneIn: 60, x: 4, pow: 0.24, h: 0.6, color: '#FF8AF0', colors: ['#FFB3F7', '#D63FD0'] },
    { key: 'tiny', name: 'Tiny', order: 1, oneIn: 12, x: 1.5, pow: 0.12, h: 1.1, color: '#6FE9FF', colors: ['#A8F5FF', '#1FA0E8'] },
    { key: 'small', name: 'Small', order: 2, oneIn: 5, x: 1, pow: 0, h: 1.8, color: '#A9C6FF', colors: ['#D4E3FF', '#6C8FE0'] },
    { key: 'giant', name: 'GIANT', order: 6, oneIn: 150, x: 6, pow: 0.3, h: 11, color: '#FF7A2B', colors: ['#FFB03A', '#E0401A'] },
  ];
  SIZES.forEach(z => { z.scale = Math.round(z.h / SIZES[0].h * 1000) / 1000; });
  const SIZE_ORDER = SIZES.map((_, i) => i).sort((a, b) => SIZES[a].order - SIZES[b].order);
  // How big each kind is by nature, against the height in SIZES, and what a normal-sized one weighs in kilos: [natural, kg]. First every body, then the pets that differ from their body.
  const BODY_SIZE = {
    pup: [1, 24], hopper: [0.9, 12], duck: [0.86, 9], chub: [0.84, 11], serpent: [1.08, 40], cat: [0.92, 14], puff: [0.88, 1.5], owl: [0.9, 10], raptor: [1.06, 20], stag: [1.15, 70],
    longtail: [0.84, 8], golem: [1.2, 320], fish: [0.96, 30], drake: [1.14, 110], bot: [1, 95], jelly: [0.94, 18], stalker: [1.1, 65], star: [0.9, 140],
  };
  const PET_SIZE = {
    1: [0.86, 9], 3: [0.8, 6], 9: [1, 12], 10: [1.2, 110], 11: [0.82, 7], 12: [0.86, 0.4], 25: [0.94, 15], 34: [1.12, 48], 39: [1.22, 190], 42: [0.96, 0.8], 46: [1.25, 420], 47: [1.05, 40], 48: [0.9, 16],
    49: [0.96, 0.3], 51: [1.18, 140], 52: [1.14, 90], 53: [1.05, 260], 58: [1.25, 480], 60: [0.8, 70], 63: [1.22, 210], 64: [1.24, 440], 66: [1.02, 90], 69: [1.15, 500], 70: [1.18, 130], 71: [0.9, 11],
    72: [0.82, 4], 75: [1.1, 75], 76: [1.18, 160], 78: [0.84, 0.6], 79: [0.94, 0.2], 80: [0.96, 0.1], 81: [1.2, 180], 83: [0.96, 0.3], 84: [0.8, 0.9], 86: [0.88, 14], 87: [0.98, 5], 90: [0.8, 3], 93: [1.25, 260],
    95: [1.05, 300], 96: [0.8, 3], 97: [0.86, 2], 99: [1.18, 120], 100: [1.16, 240], 102: [0.8, 0.1], 103: [1, 160], 105: [1.2, 230], 109: [1.2, 520], 111: [1.18, 130], 118: [1.2, 280], 119: [1.06, 0.7],
    120: [0.98, 45], 122: [1.12, 13], 125: [0.92, 6], 127: [1.16, 95], 132: [0.92, 6], 136: [0.8, 0.2], 137: [0.96, 20], 138: [0.8, 6], 139: [1.2, 200], 144: [0.8, 2], 146: [1.16, 40], 147: [1, 380], 149: [1.25, 400],
  };

  // The egg's title follows the total luck of the throw: bought Luck x clover x dragon x 2 for every button.
  const TITLES = [
    { key: 'basic', name: 'BASIC', at: 1, shell: ['#FFE9CF', '#FFB98A'], glow: '#FFF3D6', color: '#FFFFFF' },
    { key: 'lucky', name: 'LUCKY', at: 2, shell: ['#7BF26B', '#1FA84A'], glow: '#A8FF8A', color: '#6BFF5A' },
    { key: 'extra', name: 'EXTRA LUCKY', at: 4, shell: ['#5CF2D0', '#0F9E9A'], glow: '#9AFFEA', color: '#4DF5DA' },
    { key: 'mega', name: 'MEGA LUCKY', at: 8, shell: ['#5CC8FF', '#1F5BE8'], glow: '#8FE0FF', color: '#58C4FF' },
    { key: 'super', name: 'SUPER LUCKY', at: 16, shell: ['#C77BFF', '#6A24D8'], glow: '#D9A0FF', color: '#C983FF' },
    { key: 'ultra', name: 'ULTRA LUCKY', at: 32, shell: ['#FF6FC8', '#C41F8A'], glow: '#FFB0E6', color: '#FF7AD0' },
    { key: 'epic', name: 'EPIC LUCK', at: 64, shell: ['#FF8A3A', '#D92B1F'], glow: '#FFC08A', color: '#FF8A4A' },
    { key: 'legendary', name: 'LEGENDARY LUCK', at: 128, shell: ['#FFF08A', '#F2A80F'], glow: '#FFF3B0', color: '#FFD83A' },
    { key: 'mythic', name: 'MYTHIC LUCK', at: 256, shell: ['#FF3B6B', '#4A0F5C'], glow: '#FF8AA8', color: '#FF4F7D' },
    { key: 'cosmic', name: 'COSMIC LUCK', at: 512, shell: ['#2A1470', '#FF6FE0'], glow: '#C9A8FF', color: '#B99BFF' },
  ];

  // One roll a throw, at most one dragon: the chance of each is exactly 1 in oneIn. luck multiplies with everything else. egg: what the eggs turn into.
  // body: which model. 'dragon' is in assets/dragons.*, 'serpent' and 'wyvern' in assets/dragons_b.*. line: for the dragon book.
  const dr = (key, name, oneIn, luck, body, color, egg, line) => ({ key, name: name + ' Dragon', oneIn, luck, body, color, egg, line });
  const DRAGONS = [
    dr('jungle', 'Jungle', 3, 1.5, 'dragon', '#3FD13A', ['#2FAE3A', '#B6F04A', '#F2E6B8'], 'Smells of cut grass.'),
    dr('frost', 'Frost', 5, 2, 'dragon', '#4FC8FF', ['#5CC8FF', '#E6FAFF', '#FFFFFF'], 'Leaves the sky door open.'),
    dr('ocean', 'Ocean', 10, 2.5, 'serpent', '#1FE0C8', ['#12A8A0', '#7FF5E0', '#FF7F6B'], 'Always a bit damp.'),
    dr('fire', 'Fire', 12, 3, 'dragon', '#FF5A2B', ['#E8331F', '#FFB52E', '#FFE27A'], 'Eggs arrive warm.'),
    dr('sand', 'Sand', 20, 3.5, 'wyvern', '#FFC24A', ['#D99A3F', '#FFE9B0', '#7A4A1F'], 'Gets everywhere.'),
    dr('stone', 'Stone', 25, 4, 'wyvern', '#A8D08A', ['#7C8478', '#6FB04A', '#5CF2E0'], 'Heavier than it looks.'),
    dr('amethyst', 'Amethyst', 30, 5, 'dragon', '#B45CFF', ['#8A3FE8', '#E3B8FF', '#FFD98A'], 'Twinkles when it lands.'),
    dr('storm', 'Storm', 35, 5.5, 'serpent', '#FFE84A', ['#3E4A78', '#8FA4E0', '#FFF04A'], 'You hear it later.'),
    dr('candy', 'Candy', 50, 6, 'wyvern', '#FF8AD0', ['#FF8AC8', '#A8F5DC', '#FFFFFF'], 'Do not lick the dragon.'),
    dr('royal', 'Royal', 75, 8, 'dragon', '#FF4A5F', ['#F7F2EA', '#C41F3A', '#FFC93A'], 'Expects a small bow.'),
    dr('void', 'Void', 100, 10, 'dragon', '#9A6BFF', ['#1E1440', '#8F5BFF', '#5CF2FF'], 'Mostly not there.'),
    dr('robot', 'Robot', 150, 12, 'wyvern', '#5CF0FF', ['#9AA8BC', '#2E3A52', '#3FF0FF'], 'Update finished. Roar.'),
    dr('bone', 'Bone', 200, 15, 'dragon', '#A8FF7A', ['#F2EBD5', '#8A8468', '#6BFF5A'], 'Rattles in the wind.'),
    dr('shadow', 'Shadow', 300, 20, 'serpent', '#FF3B5C', ['#14080F', '#5A0F24', '#FF2B4F'], 'Behind you. Now it is not.'),
    dr('rainbow', 'Rainbow', 400, 25, 'dragon', '#FF7AD9', ['#FFFFFF', '#FF8AD6', '#6FE3FF'], 'Every colour, all at once.'),
    dr('galaxy', 'Galaxy', 1000, 50, 'serpent', '#8FA0FF', ['#1A1450', '#6A4BE0', '#FFE9A8'], 'Wears planets as earrings.'),
  ];
  // A dragon you meet rolls once for its finish. The slam shows both chances multiplied: GOLDEN FROST DRAGON, 1 in 50.
  const DRAGON_FINISHES = [
    { key: 'plain', name: '', oneIn: 0, luck: 1, color: null },
    { key: 'golden', name: 'Golden', oneIn: 10, luck: 2, color: '#FFD23A' },
    { key: 'crystal', name: 'Crystal', oneIn: 50, luck: 3, color: '#8FF2FF' },
    { key: 'cosmic', name: 'Cosmic', oneIn: 250, luck: 5, color: '#C78AFF' },
  ];
  const CLOVER = { name: 'Lucky Clover', luck: 10, section: 1, page: 3 }; // section: for each new section. page: for a finished index page.

  // Add-ons a pet can wear. at: socket. have: already modelled in pets_a (src/pets-material.js PARTS); the others are still to be made.
  const ADDONS = {
    shellhat: { at: 'hat', have: 1 }, crown: { at: 'hat', have: 1 }, strawhat: { at: 'hat', have: 1 }, sprout: { at: 'hat', have: 1 },
    ramhorn: { at: 'horn', have: 1 }, bolthorn: { at: 'horn', have: 1 }, antler: { at: 'horn', have: 1 }, featherwing: { at: 'wing', have: 1 },
    collar: { at: 'neck', have: 1 }, scarf: { at: 'neck', have: 1 }, goggles: { at: 'brow', have: 1 }, rocketpack: { at: 'back', have: 1 }, brushtail: { at: 'tail', have: 1 },
    bubble: { at: 'hat', what: 'glass space helmet' }, cap: { at: 'hat', what: 'captain cap with badge' }, hardhat: { at: 'hat', what: 'miner helmet with lamp' },
    tophat: { at: 'hat', what: 'tall hat with band' }, nightcap: { at: 'hat', what: 'floppy sleeping cap with pompom' }, halo: { at: 'hat', what: 'floating glowing hoop' },
    antenna: { at: 'hat', what: 'two springy feelers with glowing balls' }, headphones: { at: 'hat', what: 'chunky headphones' }, unihorn: { at: 'horn', what: 'one twisted horn' },
    batwing: { at: 'wing', what: 'webbed wings' }, panelwing: { at: 'wing', what: 'blue solar panels' }, shades: { at: 'brow', what: 'sunglasses' },
    mane: { at: 'neck', what: 'thick wavy ruff: fur, cloud or flame by colour' }, bowtie: { at: 'neck', what: 'big bow tie' }, cape: { at: 'back', what: 'cape with high collar' },
    crystals: { at: 'back', what: 'row of cut gems' }, flametail: { at: 'tail', what: 'curling flame' }, satring: { at: 'body', what: 'tilted planet ring round the middle' },
  };

  // [name, body, [main, second, accent], add-ons, what to notice, index line]. The row number is the saved id.
  const ROSTER = [
    // 0-11 Big City
    ['Pebble Pup', 'pup', ['#B9A68C', '#EFE3CF', '#7C6A58'], ['collar'], 'pebble patches', 'Fetches rocks. Only rocks.'],
    ['Lawn Bunny', 'hopper', ['#F3EFE6', '#74B84A', '#FF9DB0'], ['sprout'], 'grass-green belly', 'Mows as it goes.'],
    ['Puddle Duck', 'duck', ['#FFD648', '#FF8A1E', '#3E8FF2'], ['scarf'], 'blue rain scarf', 'Has never missed a puddle.'],
    ['Golden Hamster', 'chub', ['#F5A93A', '#FFF0D2', '#D96C2C'], ['bowtie'], 'huge cheeks', 'Lunch is in there somewhere.'],
    ['Hose Hydra', 'serpent', ['#35A853', '#FFD648', '#4FC3FF'], ['strawhat'], 'garden-hose stripes', 'Waters the plants and the neighbours.'],
    ['Lucky Clover Cat', 'cat', ['#2FA95A', '#DFF5C2', '#FFC83D'], ['sprout', 'collar'], 'four-leaf sprout, gold bell', 'Lands on its feet. Finds a coin there.'],
    ['Leafy Sprout', 'puff', ['#8ACB5B', '#E6F7B8', '#5E8E35'], ['sprout'], 'head sprout', 'Please water. Please stop. Perfect.'],
    ['Branch Owl', 'owl', ['#9A6A44', '#F0D9B0', '#FFB52E'], ['antler'], 'twig horns', 'Whooo left the light on?'],
    ['Canopy Cat', 'cat', ['#D98A45', '#FFF0D2', '#5FAE4A'], ['mane'], 'leaf mane', 'King of the shrubs.'],
    ['Sunny Parrot', 'raptor', ['#FF5B3A', '#FFD23A', '#2B9BE8'], ['shades'], 'sunglasses', 'Repeats everything. Everything.'],
    ['Treetop Stag', 'stag', ['#8A5A3A', '#F5DFB8', '#6FBF4F'], ['sprout'], 'leafy antlers', 'Birds rent the top floor.'],
    ['Secret Squirrel', 'longtail', ['#B4552D', '#D9BC8A', '#2C2358'], ['tophat', 'shades'], 'hat and dark glasses', 'You did not see it. It saw you.'],
    // 12-23 Clouds
    ['Fluff Puff', 'puff', ['#FFFFFF', '#CFE6FA', '#FF9DB0'], [], 'extra fluff', 'Ninety per cent fluff. Ten per cent puff.'],
    ['Drizzle Kitty', 'cat', ['#7F9FC4', '#E3EEF8', '#FF5B6E'], ['scarf'], 'red rain scarf', 'Brings the scarf and the rain.'],
    ['Rainbow Bun', 'hopper', ['#FF9AD5', '#FFF3B0', '#5CC8F5'], ['halo'], 'rainbow hoop', 'Each ear is half a rainbow.'],
    ['Storm Hawk', 'raptor', ['#4C5A7E', '#DDE5F2', '#FFE04A'], ['bolthorn'], 'bolt crest', 'Its hair does that by itself.'],
    ['Thunder Golem', 'golem', ['#6D7894', '#EEF3FB', '#FFD23A'], ['bolthorn'], 'cloud arms', 'Claps once. Everybody hears it.'],
    ['Rainbow Pegasus', 'stag', ['#FFFFFF', '#FFB3DC', '#6FD3F7'], ['featherwing', 'mane'], 'wings and rainbow mane', 'Too posh for the bus.'],
    ['Jet Pup', 'pup', ['#C9D2DE', '#FFFFFF', '#E8483A'], ['goggles'], 'flying goggles', 'Head out of the window, always.'],
    ['Gale Fish', 'fish', ['#46C9DC', '#EAFBFF', '#FF8A5B'], ['scarf'], 'sail fin', 'Swims upwind out of spite.'],
    ['Turbo Bun', 'hopper', ['#FF7A45', '#FFE9D6', '#4B5570'], ['rocketpack', 'goggles'], 'rocket pack', 'Late for something. Still late.'],
    ['Thunder Drake', 'drake', ['#F6C12E', '#FFF3C4', '#5146A8'], ['bolthorn'], 'bolt horns', 'Sneezes in capital letters.'],
    ['Cyclone Serpent', 'serpent', ['#7FD6E8', '#FFFFFF', '#2C74D6'], ['satring'], 'spinning ring', 'Dizzy since birth.'],
    ['Jet Captain', 'bot', ['#E4493B', '#FFF0D2', '#27407E'], ['cap', 'featherwing'], 'captain cap and wings', 'This is your captain beeping.'],
    // 24-29 Sky's Edge
    ['Ozone Owl', 'owl', ['#6E94F0', '#E9F1FF', '#FFCB47'], ['bubble'], 'glass helmet', 'Wise, and slightly echoey.'],
    ['Aurora Fox', 'pup', ['#2FCFA0', '#EFFFF7', '#A46BFF'], ['brushtail'], 'brush tail', 'Paints the sky after bedtime.'],
    ['Frost Jelly', 'jelly', ['#A9E6FA', '#FFFFFF', '#5B8DEF'], ['crystals'], 'icicles', 'Wobbles until it cracks.'],
    ['Sky Serpent', 'serpent', ['#2F6BE8', '#BFE3FF', '#FF9F45'], ['batwing'], 'long fins', 'Ties itself in clouds.'],
    ['Northlight Stag', 'stag', ['#26426E', '#7DF2C8', '#D58BFF'], ['mane'], 'ribbon mane', 'The lights are on. It is home.'],
    ['Frozen Sphinx', 'cat', ['#CDEFFB', '#3E7FC2', '#FFD27A'], ['crown', 'featherwing'], 'crown and wings', 'Knows the answer. Forgot the riddle.'],
    // 30-35 Low Orbit
    ['Satellite Bot', 'bot', ['#B9C3D3', '#2D4FA3', '#FFB81C'], ['panelwing'], 'solar wings', 'Can hear you from up there.'],
    ['Orbit Otter', 'longtail', ['#8E5F42', '#F2DEC2', '#FF5D7A'], ['satring'], 'ring float', 'Floats on its back in zero gravity.'],
    ['Comet Kit', 'cat', ['#FFA83D', '#FFF1CF', '#3FC6F2'], ['flametail'], 'flame tail', 'Do not pet the hot end.'],
    ['Solar Drake', 'drake', ['#FF7A1F', '#FFE28A', '#C22F2F'], ['mane'], 'sun frill', 'Everything it owns is toast.'],
    ['Meteor Wolf', 'pup', ['#4E4657', '#C9B8A6', '#FF6A2B'], ['mane', 'flametail'], 'smouldering ruff', 'Howls at moons it has already hit.'],
    ['Astro Duck', 'duck', ['#F7F4EC', '#18BFAE', '#FF8A1E'], ['bubble', 'rocketpack'], 'space suit', 'One small waddle for a duck.'],
    // 36-41 The Moon
    ['Crater Cat', 'cat', ['#B4B6C8', '#ECEDF5', '#7B7F9C'], [], 'craters', 'Slept through three landings.'],
    ['Moon Bun', 'hopper', ['#EAE6FF', '#9C8FE0', '#FFC46B'], ['bubble'], 'glass helmet', 'One hop is about a week.'],
    ['Lunar Bot', 'bot', ['#8894F0', '#F1F3FF', '#FF7D5C'], ['antenna'], 'springy feelers', 'Looking for signal since Tuesday.'],
    ['Eclipse Dragon', 'drake', ['#33295F', '#FFB347', '#7566C9'], ['halo'], 'dark halo', 'Turns the lights off when it leaves.'],
    ['Lunar Phoenix', 'raptor', ['#DDE4FF', '#8AA4F5', '#FFF6C9'], ['halo', 'brushtail'], 'moon halo', 'Rises again every 28 days.'],
    ['Moon King', 'stalker', ['#FFF3C2', '#7A3FA0', '#FFC21F'], ['crown', 'cape'], 'crown and cape', 'Rules over mostly dust.'],
    // 42-47 Red Planet
    ['Dust Devil', 'puff', ['#D9824F', '#F6D2A8', '#8E3E2A'], ['ramhorn'], 'whirl and tiny horns', 'Tidies nothing.'],
    ['Rover Pup', 'bot', ['#E3A45C', '#F9EBD0', '#3C6E8F'], ['collar'], 'dog collar', 'Good rover. Roll over, rover.'],
    ['Red Alien', 'stalker', ['#F04747', '#FFC9A8', '#7DE36A'], ['antenna'], 'one tall eye', 'Came in peace. Stayed for snacks.'],
    ['Mars Phoenix', 'raptor', ['#E8361F', '#FFB02E', '#5E1D3A'], ['flametail'], 'flame tail', 'Runs warm.'],
    ['Lava Titan', 'golem', ['#3E2B33', '#FF5A1F', '#FFC93A'], ['ramhorn'], 'molten cracks', 'Excellent at barbecues.'],
    ['Martian Emperor', 'jelly', ['#D94F8C', '#FFE0C2', '#FFC21F'], ['crown', 'cape'], 'crown and cape', 'Every tentacle has its own butler.'],
    // 48-53 Ring Giant
    ['Ring Fish', 'fish', ['#F0BE6A', '#FFF3D6', '#8F6BD9'], ['satring'], 'its own ring', 'Swims in circles, professionally.'],
    ['Gas Blob', 'chub', ['#E9A66C', '#FBE3C0', '#B8683F'], [], 'inflated stripes', 'It was not me.'],
    ['Storm Alien', 'stalker', ['#A77BEA', '#E9DBFF', '#FFE04A'], ['bolthorn'], 'bolt horns', 'Its hat is having a bad day.'],
    ['Ringmaster Drake', 'drake', ['#B3262E', '#FFD98A', '#221C44'], ['tophat', 'bowtie'], 'top hat', 'Ladies, gentlemen and jellies!'],
    ['Saturn Serpent', 'serpent', ['#E2C072', '#FFF2CC', '#4E63C9'], ['satring', 'collar'], 'stacked rings', 'Married to the job. Several times.'],
    ['Ring Sovereign', 'star', ['#FFE08A', '#FFFFFF', '#C93F7A'], ['crown', 'satring'], 'crown and ring', 'Shines, but politely.'],
    // 54-59 Nebula
    ['Nebula Jelly', 'jelly', ['#F272D0', '#FFD9F4', '#6A4BE0'], [], 'glowing bell', 'Lights up when tickled.'],
    ['Cosmic Cat', 'cat', ['#4A35A8', '#C6B5FF', '#FFE27A'], ['collar'], 'star map fur', 'Lost? Read the cat.'],
    ['Void Alien', 'stalker', ['#3B2A66', '#B79BFF', '#5CF2C2'], ['cape'], 'high collar', 'Very shy. Enormous cape.'],
    ['Starlight Phoenix', 'raptor', ['#FFDF6B', '#FFFFFF', '#E657B8'], ['halo', 'flametail'], 'long star tail', 'Sheds glitter on the furniture.'],
    ['Cosmic Whale', 'fish', ['#3D55C9', '#DCE6FF', '#58C26B'], ['sprout'], 'an island on its back', 'Island for rent. Moves a lot.'],
    ['Nebula Unicorn', 'stag', ['#FFC7EC', '#9A5BF0', '#FFE9A8'], ['unihorn', 'mane'], 'horn and cloud mane', 'Mane by nature.'],
    // 60-65 Star Nursery
    ['Baby Star', 'star', ['#FFEB7A', '#FFFFFF', '#FF8FB8'], ['nightcap'], 'sleeping cap', 'Up all night. Obviously.'],
    ['Pulsar Pup', 'pup', ['#5FDCF5', '#F0FDFF', '#FF5CA8'], ['collar', 'antenna'], 'glowing collar', 'Wags 600 times a second.'],
    ['Quasar Bot', 'bot', ['#F2608F', '#FFE4EC', '#3AE0D0'], ['headphones'], 'beam eyes', 'Reads in bed without a torch.'],
    ['Supernova Dragon', 'drake', ['#E93BC4', '#FFE36B', '#4A1A8C'], ['flametail', 'crystals'], 'burst wings', 'Makes an entrance. And a crater.'],
    ['Nova Titan', 'golem', ['#2F3F7A', '#FFF19A', '#FF8A3A'], ['halo'], 'star core', 'Big heart. Technically a star.'],
    ['Big Bang Bunny', 'hopper', ['#FFFFFF', '#FF6A3D', '#7A5CFF'], ['flametail', 'crown'], 'lit fuse', 'Started it.'],
    // 66-71 Edge of the Universe
    ['Infinity Blob', 'chub', ['#8FF0A4', '#F0FFE9', '#2AA38C'], ['satring'], 'endless ring', 'Goes on a bit.'],
    ['Galaxy Bun', 'hopper', ['#5B46C9', '#E6C9FF', '#FFB84D'], ['satring'], 'galaxy belt', 'Two hundred billion stars per ear.'],
    ['Universe Alien', 'stalker', ['#2FD6C3', '#E4FFF9', '#FF6F91'], ['satring', 'antenna'], 'planet belt', 'Wears one planet. Owns nine.'],
    ['Omega Star', 'star', ['#FFFFFF', '#FFD23A', '#5E7BFF'], ['featherwing', 'halo'], 'wings of light', 'The last star in the book.'],
    ['Void Emperor', 'serpent', ['#1D1538', '#8F5BFF', '#FFC83D'], ['crown', 'cape'], 'crown and cape', 'Not all there. The rest is worse.'],
    ['The First Duck', 'duck', ['#FFF7E3', '#FFC21F', '#E8362E'], ['shellhat', 'cape'], 'wears the first egg', 'What came first? This duck.'],
    // 72-77 Rebirth pets
    ['Phoenix Chick', 'duck', ['#FFB52E', '#FFF0C2', '#F0452E'], ['flametail'], 'small flame', 'Freshly back from the ashes.'],
    ['Reborn Bunny', 'hopper', ['#FFE27A', '#FFFFFF', '#6FC8F5'], ['halo', 'featherwing'], 'halo', 'Been there. Hopped back.'],
    ['Flame Fox', 'pup', ['#F2542D', '#FFE8C7', '#FFB81C'], ['flametail', 'mane'], 'fire tail', 'Warm hugs. Very warm.'],
    ['Cosmic Cub', 'chub', ['#4E62D9', '#C9F4FF', '#FF9DCB'], ['bubble', 'cape'], 'space hero', 'Hibernates between galaxies.'],
    ['Eternal Drake', 'drake', ['#C83E9A', '#FFD9F0', '#3FD6C6'], ['featherwing', 'crown'], 'four wings', 'Has seen every sequel.'],
    ['Infinity Phoenix', 'raptor', ['#FFFFFF', '#FF8A3A', '#7C5CFF'], ['flametail', 'crown'], 'endless flame', 'Rises, dies, rises. Mondays, mostly.'],
    // 78-83 Sky's Edge
    ['Night Light', 'puff', ['#C9F7E1', '#FFFFFF', '#FF8AD0'], ['antenna'], 'soft green glow', 'Switches itself on at dusk.'],
    ['Balloon Fish', 'fish', ['#FF5470', '#FFE66B', '#3AA7FF'], ['collar'], 'balloon stripes', 'Fear nothing. Except pins.'],
    ['Paper Swift', 'raptor', ['#F4F7FF', '#FF7A5C', '#5E8DF5'], ['goggles'], 'folded paper wings', 'Folded, not hatched.'],
    ['Disco Yeti', 'golem', ['#F2F6FF', '#FF62C0', '#36E0F0'], ['shades', 'headphones'], 'mirror-ball belly', 'Dances when nobody looks.'],
    ['Sunset Drake', 'drake', ['#FF6F4F', '#FFD08A', '#7A3BC8'], ['crystals'], 'sunset scales', 'Breathes the good kind of orange.'],
    ['Loon Balloon', 'duck', ['#E93A5C', '#FFE9B8', '#2AB7E8'], ['goggles', 'collar'], 'striped like a hot-air balloon', 'Mostly hot air.'],
    // 84-89 Low Orbit
    ['Zero Gerbil', 'chub', ['#E8C39A', '#FFFFFF', '#FF6A4D'], ['bubble'], 'glass helmet', 'Weighs nothing. Eats everything.'],
    ['Radar Owl', 'owl', ['#3F7F78', '#D9F5E8', '#FF7A3A'], ['headphones'], 'dish ears', 'Heard you open that snack.'],
    ['Solar Flounder', 'fish', ['#1F4FB8', '#8FD0FF', '#FFD23A'], ['panelwing'], 'solar panel fins', 'Charges lying down.'],
    ['Space Spaghetti', 'jelly', ['#FFE3A0', '#FFF6DC', '#E8432E'], ['tophat'], 'noodle legs, saucy hat', 'Please do not twirl.'],
    ['Scrap Golem', 'golem', ['#8C97A8', '#FF8B3D', '#3FD0E0'], ['hardhat'], 'bolted from old satellites', 'Built from lost spoons.'],
    ['Shooting Star', 'star', ['#FFC93A', '#FFF9DC', '#3E7BFF'], ['flametail', 'cape'], 'blue flame tail', 'Makes its own wishes.'],
    // 90-95 The Moon
    ['Cheddar Mouse', 'longtail', ['#FFC23A', '#FFF0B8', '#E8792B'], ['scarf'], 'cheese spots', 'Came for the cheese. Stayed.'],
    ['Moonwalk Duck', 'duck', ['#3A3D58', '#F4F6FF', '#FFC93D'], ['tophat'], 'shiny shoes', 'Only walks backwards.'],
    ['Midnight Owl', 'owl', ['#272B5C', '#A9B4F2', '#F5E58A'], ['halo'], 'moon-ring halo', 'Goes to bed at noon.'],
    ['Moon Moose', 'stag', ['#6F7FA8', '#E3E9FA', '#FFD977'], ['bubble'], 'antlers through the helmet', 'Still waiting for grass.'],
    ['Crystal Cobra', 'serpent', ['#5A3FC0', '#D7C4FF', '#4FE8F0'], ['crystals'], 'crystal hood', 'Rattles like a chandelier.'],
    ['Blue Moon', 'star', ['#4C8DFF', '#D9ECFF', '#FFFFFF'], ['nightcap', 'satring'], 'sleeping cap and ring', 'Turns up once in a while.'],
    // 96-101 Red Planet
    ['Canyon Gecko', 'longtail', ['#8A5CD6', '#FFD9A0', '#FF8A3A'], ['strawhat'], 'sun hat', 'Sticks to cliffs. And to you.'],
    ['Dust Bunny', 'hopper', ['#C98E6B', '#F7DFC6', '#8A4A7A'], ['scarf'], 'fluffy with dust', 'Lives under the planet.'],
    ['Hot Dog', 'pup', ['#F2B56B', '#D9372B', '#FFC21F'], ['flametail'], 'mustard stripe', 'Extra mustard. Extra magma.'],
    ['Sand Shark', 'fish', ['#D9A65C', '#FFF0CF', '#4A6E8C'], ['ramhorn'], 'dune fins', 'Hums its own scary music.'],
    ['Rust Drake', 'drake', ['#3E8C8C', '#E8C8A0', '#D9622E'], ['batwing', 'hardhat'], 'rusty plates', 'Needs a drop of oil.'],
    ['Little Green Duck', 'duck', ['#6FD93A', '#E8FFC2', '#C24BE8'], ['antenna', 'cape'], 'feelers and cape', 'Take me to your pond.'],
    // 102-113 Asteroid Belt
    ['Space Lint', 'puff', ['#A9A3C9', '#E9E4F7', '#F0A35C'], ['cap'], 'pocket fluff', 'Found in a very big pocket.'],
    ['Rocky Road', 'chub', ['#6B4030', '#FFE3D0', '#FF8FB0'], ['hardhat'], 'marshmallow bumps', 'Chewy, with bits.'],
    ['Space Goat', 'stag', ['#EDE6DA', '#B08A64', '#4C5C8A'], ['ramhorn', 'collar'], 'curled horns', 'Ate a satellite. Regrets nothing.'],
    ['Last Dino', 'drake', ['#5FA04A', '#F2E2A8', '#E8662E'], ['crystals', 'scarf'], 'back plates', 'Came to complain about the rock.'],
    ['Digger Pup', 'pup', ['#F2B632', '#FFF3D0', '#3D4256'], ['hardhat'], 'miner helmet', 'Buried a bone. Found a planet.'],
    ['Drill Bot', 'bot', ['#4A5266', '#F28C1F', '#FFE04A'], ['hardhat', 'goggles'], 'warning stripes', 'A boring job. Loves it.'],
    ['Midnight Magpie', 'raptor', ['#1E2438', '#F5F8FF', '#1FC8B4'], ['collar', 'tophat'], 'stolen necklace', 'If it shines, it is mine.'],
    ['Diamond Golem', 'golem', ['#8FE8F5', '#FFFFFF', '#3A8FD9'], ['crystals'], 'cut like a gem', 'Good under pressure.'],
    ['Slush Cat', 'cat', ['#3FC8F0', '#EFFBFF', '#FF4F7D'], ['nightcap'], 'two-flavour fur', 'Blue tongue. Blue everything.'],
    ['Ice Narwhal', 'fish', ['#8FB6E8', '#F4FAFF', '#F2A8D0'], ['unihorn'], 'long twisted horn', 'The pointy end goes first.'],
    ['Brain Freeze', 'jelly', ['#FF9FC0', '#EFFCFF', '#4FD0FF'], ['crystals', 'scarf'], 'frosted top', 'Ate the comet too fast.'],
    ['Snowglobe Owl', 'owl', ['#F7FBFF', '#5AA8E8', '#E8413A'], ['bubble', 'scarf'], 'snow inside the glass', 'Please do not shake.'],
    // 114-119 Ring Giant
    ['Toffee Puff', 'puff', ['#7A3F28', '#FFE8B8', '#E8963A'], ['bowtie'], 'swirled like a sweet', 'Stuck to something. Again.'],
    ['Hula Cat', 'cat', ['#F2E3C8', '#FF9A5C', '#3FB86F'], ['satring'], 'hula hoop', 'World record: still going.'],
    ['Moon Juggler', 'longtail', ['#5E4FC2', '#FFE7B0', '#FF5D8F'], ['tophat', 'bowtie'], 'juggling tail', 'Has only dropped two.'],
    ['DJ Orbit', 'bot', ['#22264A', '#35E0D8', '#FF4FA8'], ['headphones', 'shades'], 'big headphones', 'Spins rings all night.'],
    ['Gong Golem', 'golem', ['#2F9E94', '#FFD94A', '#B3342E'], ['satring'], 'gong on its chest', 'Bonk. Everybody up.'],
    ['Gas Genie', 'jelly', ['#4FA8E8', '#FFE08A', '#F25CC0'], ['tophat', 'collar'], 'smoke legs', 'Three wishes. Two are wind.'],
    // 120-125 Nebula
    ['Bubblegum Pig', 'chub', ['#FF7FB8', '#FFD9EA', '#A83FE0'], ['shades'], 'bubble cheeks', 'Pop. Sorry.'],
    ['Space Urchin', 'puff', ['#6A3FD0', '#FFB8F0', '#3FE8D0'], ['crystals'], 'soft spikes', 'Hug it slowly.'],
    ['Flamingoose', 'duck', ['#FFF4F2', '#FF6F91', '#2E2A4A'], ['shades'], 'very long neck, dark glasses', 'Honks on one leg.'],
    ['Coral Golem', 'golem', ['#FF7A6B', '#FFE0C8', '#2FB8C8'], ['antler'], 'coral branches', 'Three fish pay it rent.'],
    ['Neon Drake', 'drake', ['#1C1838', '#FF3FA8', '#3FF0FF'], ['headphones'], 'glowing edges', 'Buzzes after midnight.'],
    ['Daydream Bun', 'hopper', ['#B8E8FF', '#FFF6D8', '#FF8FE0'], ['halo', 'mane'], 'cloud ruff', 'You made it up. It came anyway.'],
    // 126-131 Star Nursery
    ['Sunspot Cat', 'cat', ['#FFB52E', '#FFF2C8', '#A8431F'], ['collar'], 'sunspots', 'Freckles, actually.'],
    ['Snooze Bear', 'chub', ['#7F8FE8', '#F0EDFF', '#FFD66B'], ['nightcap'], 'sleeping cap', 'Five more million years.'],
    ['Lullaby Owl', 'owl', ['#F2A8D8', '#FFF4FA', '#5C6BE0'], ['nightcap', 'bowtie'], 'bedtime outfit', 'Sings everyone awake.'],
    ['Binary Bird', 'raptor', ['#2FC8F0', '#FFE9A0', '#F2572E'], ['antenna'], 'one side hot, one side cool', 'Only says yes and no.'],
    ['Sun Noodle', 'serpent', ['#FFCF3F', '#FFF8D8', '#E8542B'], ['mane'], 'sunray ruff', 'Slightly overcooked.'],
    ['Star Sitter', 'stalker', ['#23B8A8', '#FFF0C8', '#FFC23A'], ['nightcap', 'cape'], 'tired eyes', 'Paid in yawns.'],
    // 132-143 Black Hole
    ['Stretchy Ferret', 'longtail', ['#E8D9C2', '#8A5C48', '#7A4FE0'], ['scarf'], 'far too long', 'Was shorter this morning.'],
    ['Mirror Fish', 'fish', ['#C8D3E8', '#FFFFFF', '#9A4FF0'], ['shades'], 'mirror scales', 'Thinks you are the fish.'],
    ['Backwards Owl', 'owl', ['#8C3FC8', '#F5D9FF', '#3FE0A0'], ['cap'], 'cap on backwards', 'Ooohw, it says.'],
    ['Deja Vulture', 'raptor', ['#5A2F4F', '#FFD9C2', '#FF9A2E'], ['mane', 'tophat'], 'feather ruff', 'Have we met? Have we met?'],
    ['Lost Sock', 'puff', ['#F0F2FA', '#3FA8F0', '#FF5A4F'], ['nightcap'], 'striped like a sock', 'So this is where they go.'],
    ['Disc Dog', 'pup', ['#FF8A2B', '#2A1D4A', '#FFE27A'], ['satring'], 'glowing disc', 'Fetch takes for ever.'],
    ['Donut Hamster', 'chub', ['#D98F4F', '#FF8AC8', '#6FE0FF'], ['satring', 'sprout'], 'icing and sprinkles', 'Nobody has seen the middle.'],
    ['Gravity Ape', 'golem', ['#34304F', '#B08CFF', '#FF5C7A'], ['crystals', 'collar'], 'floating rocks', 'Everything falls for it.'],
    ['Maybe Cat', 'cat', ['#1F1B33', '#F5F0FF', '#8CFF5C'], ['bubble'], 'half see-through', 'Open the egg to be sure.'],
    ['Ink Drake', 'drake', ['#15132B', '#3F6BE8', '#F0E8FF'], ['mane'], 'dripping ink', 'Spilled the night.'],
    ['Endless Eel', 'serpent', ['#0F4F5C', '#5CF2D0', '#FF6FB0'], ['halo', 'flametail'], 'glowing dots', 'Still looking for its other end.'],
    ['Star Eater', 'stalker', ['#120E24', '#FF8A1F', '#FFF0B0'], ['crown', 'cape', 'batwing'], 'ring of fire round its mouth', 'Still a bit peckish.'],
    // 144-149 Edge of the Universe
    ['Door Mouse', 'longtail', ['#C8B8E8', '#FFFFFF', '#E8A82E'], ['bowtie'], 'tiny bell-boy bow', 'Knock first.'],
    ['Loading Bot', 'bot', ['#F5F7FF', '#7A8CFF', '#3FE07A'], ['halo'], 'spinning circle', '99 per cent done. Since for ever.'],
    ['Jigsaw Golem', 'golem', ['#3FA0E8', '#FFD94F', '#F25C5C'], ['cap'], 'one piece missing', 'The last bit is under your sofa.'],
    ['Golden Retriever', 'pup', ['#FFD24A', '#FFFFFF', '#D9862B'], ['featherwing', 'collar'], 'pure gold', 'Only retrieves gold.'],
    ['Keyhole Owl', 'owl', ['#C99A3A', '#FFF6D0', '#5B3FA8'], ['crown'], 'keyhole eyes', 'Sees everything. One bit at a time.'],
    ['Final Boss', 'drake', ['#FF4FA0', '#FFF3D9', '#3A2FA8'], ['crown', 'cape', 'shades'], 'dressed to win', 'Come back with bigger arms.'],
  ];

  // The four pets of each level, commonest first (TIERS says which rarity each place in the row is).
  const LEVEL_PETS = [
    [0, 1, 2, 5], [6, 7, 3, 4], [8, 9, 10, 11],
    [12, 13, 14, 17], [18, 19, 15, 22], [20, 21, 16, 23],
    [24, 79, 80, 83], [78, 25, 81, 28], [26, 27, 82, 29],
    [30, 85, 32, 89], [84, 31, 87, 88], [86, 33, 34, 35],
    [90, 37, 38, 95], [36, 91, 93, 40], [92, 39, 94, 41],
    [96, 43, 44, 101], [42, 97, 99, 100], [98, 45, 46, 47],
    [102, 103, 104, 105], [106, 107, 108, 109], [110, 111, 112, 113],
    [114, 49, 50, 119], [48, 115, 117, 52], [116, 51, 118, 53],
    [120, 55, 122, 59], [54, 121, 123, 58], [56, 57, 124, 125],
    [60, 127, 128, 131], [126, 61, 129, 130], [62, 63, 64, 65],
    [132, 133, 134, 135], [136, 137, 138, 139], [140, 141, 142, 143],
    [66, 145, 146, 149], [144, 67, 147, 148], [68, 69, 70, 71],
  ];
  const PET_BASE = 2, PET_GROW = 1.55; // $ a second of the first Common pet, and growth per level
  const commonInc = level => PET_BASE * Math.pow(PET_GROW, level);
  const round2 = n => { const e = Math.pow(10, Math.max(0, Math.floor(Math.log10(n)) - 1)); return n < 10 ? Math.round(n * 10) / 10 : Math.round(n / e) * e; }; // two clean digits

  const LEVELS = [];
  SECTIONS.forEach((s, z) => { s.i = z; s.levels = s.levels.map(([look, m], tier) => {
    const i = z * 3 + tier;
    LEVELS.push({ i, section: z, tier, name: s.name + ' ' + NUMERAL[tier], look, m, power: POWER[i], pets: LEVEL_PETS[i] });
    return i;
  }); });
  // level -1: not from the sky. need: the rebirth that brings this pet. chance: of a plain egg that lands on its level.
  const PETS = ROSTER.map((a, id) => ({ id, name: a[0], body: a[1], colors: a[2], parts: a[3], look: a[4], line: a[5], level: -1, section: -1, tier: -1, r: 5, inc: 0, chance: 0, oneIn: 0, need: 0,
    natural: (PET_SIZE[id] || BODY_SIZE[a[1]])[0], kg: (PET_SIZE[id] || BODY_SIZE[a[1]])[1] }));
  LEVELS.forEach(l => l.pets.forEach((id, k) => {
    const t = TIERS[l.tier], p = PETS[id];
    Object.assign(p, { level: l.i, section: l.section, tier: l.tier, r: t.r[k], chance: t.p[k] / 100, oneIn: t.oneIn[k] || 100 / t.p[k], inc: round2(commonInc(l.i) * RARITY[t.r[k]].inc) });
  }));

  // gain: strength per lift. Model names: 'bar_' + key.
  const BARS = [
    { key: 'timber', name: 'Timber Bar', gain: 5, cost: 0 },
    { key: 'boulder', name: 'Boulder Bar', gain: 15, cost: 500 },
    { key: 'iron', name: 'Iron Bar', gain: 40, cost: 3500 },
    { key: 'tyre', name: 'Monster Tyre Bar', gain: 110, cost: 2.5e4 },
    { key: 'gold', name: 'Gold Bar', gain: 300, cost: 1.1e5 },
    { key: 'crystal', name: 'Crystal Bar', gain: 850, cost: 2.6e6 },
    { key: 'magma', name: 'Magma Bar', gain: 2400, cost: 2.5e7 },
    { key: 'thunder', name: 'Thunder Bar', gain: 7000, cost: 2.7e8 },
    { key: 'moon', name: 'Moon Bar', gain: 2e4, cost: 4.3e9 },
    { key: 'planet', name: 'Planet Bar', gain: 6e4, cost: 4.9e10 },
    { key: 'star', name: 'Star Bar', gain: 1.8e5, cost: 5.3e11 },
    { key: 'hole', name: 'Black Hole Bar', gain: 5.5e5, cost: 4.2e12 },
  ];

  // Prices of level 1, 2, 3 and so on. from: level of the sky you must have reached once before it is on sale. keep: survives a rebirth.
  // after: only on sale once you own that one. at: where it is sold.
  const UPGRADES = {
    bar: { name: 'Next weight', line: 'More strength', costs: BARS.slice(1).map(b => b.cost), from: 0, at: 'pad' },
    power: { name: 'Throw Power', line: 'Throw 30% harder', costs: [5600, 4.9e4, 1.6e6, 6.2e6, 2.9e7, 2.1e8, 1.1e9, 1.3e10, 1.1e11, 1.1e12, 5.9e12, 5.4e13], from: 3, keep: true, at: 'upgrades' },
    cash: { name: 'Pet Cash', line: 'Pets earn 30% more', costs: [1.6e4, 6.4e4, 2.2e6, 9.5e6, 8.5e7, 3.4e8, 2.3e9, 2.1e10, 1.6e11, 1.5e12, 9.6e12, 6.3e13], from: 4, keep: true, at: 'upgrades' },
    luck: { name: 'Luck', line: 'Rare pets more often', costs: [3.5e4, 5e5, 5.1e6, 4.8e7, 8.1e8, 1.1e10, 2.1e11, 2.2e12, 1.7e13, 7.5e13], from: 5, keep: true, at: 'upgrades' },
    slots: { name: 'Pen Slot', line: 'One more pet earns', costs: [4700, 1.4e5, 4.3e6, 2e7, 1.7e8, 1.6e9, 3.2e10, 3.7e11, 2.7e12, 2.9e13], from: 3, keep: true, at: 'slots' },
    auto: { name: 'Auto Lift', line: 'Lifts by itself', costs: [3.9e4], from: 5, orThrows: 12, keep: true, at: 'upgrades' },
    double: { name: 'Double Throw', line: '2 eggs at a time', costs: [2.3e5], from: 7, keep: true, at: 'upgrades' },
    triple: { name: 'Triple Throw', line: '3 eggs at a time', costs: [3.6e6], from: 9, keep: true, after: 'double', at: 'upgrades' },
  };

  // mult: strength per lift. The best trail you own gives the power; you can wear any of them. card: background of its card, top and bottom.
  // The row number is the saved id, in the order they were added. The shop shows TRAIL_ORDER.
  const TRAILS = [
    { key: 'cloud', name: 'Cloud', mult: 1.2, cost: 50, r: 0, colors: ['#FFFFFF', '#CFE4FF', '#9FC4F5'], card: ['#8FA6C8', '#E8F2FF'] },
    { key: 'ocean', name: 'Ocean', mult: 1.4, cost: 1700, r: 0, colors: ['#1FA0FF', '#7FF0FF', '#0A4FD0'], card: ['#0B3FA8', '#22C8F5'] },
    { key: 'cherry', name: 'Cherry', mult: 1.9, cost: 3e4, r: 0, colors: ['#FF2B4F', '#FF9FB0', '#A80F2E'], card: ['#8F0A28', '#FF5C7A'] },
    { key: 'lava', name: 'Lava', mult: 2.6, cost: 9.9e5, r: 1, colors: ['#FF6A1A', '#FFD23A', '#8F1A0A'], card: ['#3F0A0A', '#FF6A1A'] },
    { key: 'frost', name: 'Frost', mult: 3.6, cost: 1.4e7, r: 1, colors: ['#9FF0FF', '#FFFFFF', '#4F8FF0'], card: ['#1F5FB8', '#BFF6FF'] },
    { key: 'storm', name: 'Storm', mult: 5, cost: 1.3e8, r: 2, colors: ['#5C6FE8', '#FFF04A', '#28245C'], card: ['#1A1840', '#5C6FE8'] },
    { key: 'gold', name: 'Gold', mult: 6.8, cost: 1.4e9, r: 2, colors: ['#FFC21F', '#FFF3B0', '#D9770A'], card: ['#A85A0A', '#FFD94A'] },
    { key: 'rainbow', name: 'Rainbow', mult: 9.5, cost: 1.6e10, r: 3, colors: ['#FF4F6B', '#FFD93A', '#3FB8FF'], card: ['#2FA0F0', '#FF8FD9'] },
    { key: 'galaxy', name: 'Galaxy', mult: 11, cost: 7.5e10, r: 3, colors: ['#5B2FD0', '#FF6FE0', '#1A1048'], card: ['#120A38', '#7A3FF0'] },
    { key: 'neon', name: 'Neon', mult: 13, cost: 2.7e11, r: 4, colors: ['#39FF8A', '#F03FFF', '#0AF0FF'], card: ['#0A0A28', '#0FB87A'] },
    { key: 'candy', name: 'Candy', mult: 15.5, cost: 7.4e11, r: 4, colors: ['#FF7FC8', '#FFFFFF', '#5CE8D0'], card: ['#D93F9A', '#FFD0EC'] },
    { key: 'secret', name: 'Secret', mult: 30, cost: 4.3e13, r: 5, colors: ['#1A1030', '#FFE27A', '#B45CFF'], card: ['#000000', '#3F1F7A'] },
    { key: 'slime', name: 'Slime', mult: 1.6, cost: 8500, r: 0, colors: ['#8CF02B', '#E6FF8A', '#2F9E1F'], card: ['#1F6B1A', '#B6F53A'] },
    { key: 'sakura', name: 'Sakura', mult: 2.2, cost: 8.6e4, r: 1, colors: ['#FFB3D1', '#FFFFFF', '#E85C94'], card: ['#C43F7A', '#FFD9E8'] },
    { key: 'pixel', name: 'Pixel', mult: 3.1, cost: 3.1e6, r: 1, colors: ['#FF4F6B', '#3FE07A', '#3F8CFF'], card: ['#1F2A6B', '#4FC3FF'] },
    { key: 'toxic', name: 'Toxic', mult: 4.2, cost: 3.4e7, r: 2, colors: ['#B6FF1F', '#7A1FD0', '#1A2B0A'], card: ['#2A0F4A', '#9AE81F'] },
    { key: 'comet', name: 'Comet', mult: 5.8, cost: 5e8, r: 2, colors: ['#5CE8FF', '#FFFFFF', '#2447D0'], card: ['#0A1A5C', '#4FB8FF'] },
    { key: 'phantom', name: 'Phantom', mult: 8, cost: 7.5e9, r: 3, colors: ['#C9FFF0', '#5CF2D0', '#2A4A6B'], card: ['#122A3F', '#7FE8D8'] },
    { key: 'dragonfire', name: 'Dragonfire', mult: 18.5, cost: 1.9e12, r: 4, colors: ['#FF3B1F', '#FFE04A', '#3FD13A'], card: ['#5C0A14', '#FF8A1F'] },
    { key: 'cosmic', name: 'Cosmic', mult: 22, cost: 7e12, r: 4, colors: ['#FFFFFF', '#FF8AF0', '#4F6BFF'], card: ['#1F0A5C', '#FF6FC8'] },
  ];
  const TRAIL_ORDER = TRAILS.map((t, i) => i).sort((a, b) => TRAILS[a].cost - TRAILS[b].cost);

  // first: level that opens the first rebirth (Low Orbit I), then one section further each time. past: after the last section, times more power each time.
  const REBIRTH = {
    first: 9, step: 3, past: 3,
    str: [1, 1.5, 2, 3, 4, 5.5, 7, 9, 12, 16, 21, 28], strGrow: 1.35,
    cash: [1, 1.5, 2, 2.5, 3, 4, 5, 6.5, 8, 10, 13, 17], cashGrow: 1.3,
    pets: { 1: 72, 2: 73, 3: 74, 5: 75, 7: 76, 10: 77 },
  };
  Object.keys(REBIRTH.pets).forEach(n => { // as strong as a Secret pet from the section that opens the rebirth
    const l = Math.min(35, REBIRTH.first + REBIRTH.step * (n - 1) + 1);
    Object.assign(PETS[REBIRTH.pets[n]], { need: +n, inc: round2(commonInc(l) * RARITY[5].inc) });
  });

  // One goal at a time. pic: picture for the card. need: [what, how much]. pay: at least this much cash, or sec seconds of income. clover: clovers on top.
  // at: where the white arrows lead.
  const g = (pic, text, what, n, pay, sec, at, clover) => ({ pic, text, need: [what, n], pay, sec, at, clover: clover || 0 });
  const GOALS = [
    g('lift', 'Lift 5 times', 'lifts', 5, 10, 0, 'lift'),
    g('egg', 'Throw an egg', 'throws', 1, 15, 5, 'throw'),
    g('trail:0', 'Buy the Cloud Trail', 'trails', 1, 20, 5, 'trails'),
    g('bar:1', 'Buy the Boulder Bar', 'bar', 1, 30, 5, 'pad'),
    g('level:1', 'Reach Big City II', 'level', 1, 50, 8, 'throw'),
    g('pets', 'Find 4 pets', 'pets', 4, 80, 8, 'throw', 1),
    g('dragon', 'Meet 2 dragons', 'dragons', 2, 100, 8, 'throw'),
    g('level:3', 'Reach Clouds I', 'level', 3, 150, 8, 'throw'),
    g('bar:2', 'Buy the Iron Bar', 'bar', 2, 150, 8, 'pad'),
    g('slots', 'Add a pen slot', 'slots', 1, 300, 8, 'slots'),
    g('power', 'Buy Throw Power', 'power', 1, 300, 8, 'upgrades'),
    g('level:5', 'Reach Clouds III', 'level', 5, 600, 8, 'throw', 1),
    g('auto', 'Buy Auto Lift', 'auto', 1, 800, 8, 'upgrades'),
    g('level:6', "Reach Sky's Edge I", 'level', 6, 1500, 8, 'throw'),
    g('pets', 'Find 10 pets', 'pets', 10, 2000, 8, 'throw', 1),
    g('bar:4', 'Buy the Gold Bar', 'bar', 4, 4000, 8, 'pad'),
    g('double', 'Buy Double Throw', 'double', 1, 5000, 8, 'upgrades'),
    g('level:9', 'Reach Low Orbit I', 'level', 9, 9000, 8, 'throw'),
    g('rebirth', 'Do your first Rebirth', 'rebirths', 1, 500, 15, 'portal', 2),
    g('pets', 'Find 20 pets', 'pets', 20, 500, 15, 'throw', 1),
    g('triple', 'Buy Triple Throw', 'triple', 1, 5000, 15, 'upgrades'),
    g('level:12', 'Reach The Moon I', 'level', 12, 5e4, 10, 'throw'),
  ];

  // Single numbers that shape the pace. Change one, then run tools/sim/run.js.
  const TUNE = {
    powerStep: 1.3, cashStep: 1.3, luckStep: 0.25,
    megaEvery: 10, megaMult: 5, autoRate: 2,
    perfect: { at: 0.92, mult: 1.25 }, great: { at: 0.7, mult: 1.1 }, meterLow: 0.6, spread: 0.04, // meter: 0.92 and up is the rainbow strip
    slots: 5, bag: 100, dry: 5, newPetSec: 8, sellSec: 20, goalSec: 6,
    boost: { life: [1.2, 1.6], gap: 0.08, more: 0.15, max: 6, x: 0.8, y: [0.3, 0.7] }, // more: chance of a third button. max: buttons a throw
    time: { up: 3, upMore: 4.2, down: 2.8, downMore: 4.2, dragonFirst: 4, dragon: 2.6 }, // seconds. dragonFirst: the first time you meet this kind of dragon
    // The show, seconds by rarity: until the silhouettes stop, then after that for a pet with something new, and for one without (after the stop, so nothing is given away). size: at least this long after the stop.
    show: { stop: [3.1, 3.1, 3.4, 3.8, 3.9, 4], after: [1.8, 1.8, 2, 2.6, 2.8, 3], again: [0.9, 0.9, 1.2, 2, 2.3, 3], size: { huge: 1.4, teeny: 1.9, giant: 2.6, titanic: 3.6 }, step: 0.35, hurryAfter: 3 },
    jungleThrow: 3, // the first two throws of a new game have no dragon, to keep them simple; this one always meets the Jungle Dragon; after it only the dice count
    // A pet earns at most cap times a Common pet of the highest level you have reached: petCap[0] at the ground, rising to petCap[1] at level petCap[2]. So a very
    // lucky early pet is a rocket, not the end of the game, and it goes on growing while you climb.
    petCap: [30, 60, 9],
    // No two pets of a size are equally tall: up to this much more or less. Weight grows with height ^ weightPow (3 would be true to life, 5 is funnier: from 12 g to 640 t).
    heightSpread: 0.12, weightPow: 5,
    // A dragon you had not met before (each finish counts) pays this many seconds of income: book[0] + book[1] for every doubling of its '1 in N'. At least book[2].
    book: [0, 2.5, 15],
    awaySpeed: 0.25, awayCapSec: 600,
  };

  EGG.data = { NUMERAL, LY, commonInc, SECTIONS, LEVELS, RARITY, TIERS, LUCK_POW, FINISHES, SIZES, SIZE_ORDER, TITLES, DRAGONS, DRAGON_FINISHES, CLOVER, ADDONS, PETS, SKY_PETS: 144, BARS, UPGRADES, TRAILS, TRAIL_ORDER, REBIRTH, GOALS, TUNE };
  if (typeof module !== 'undefined' && module.exports) module.exports = EGG.data;
})(typeof globalThis !== 'undefined' ? globalThis : this);
