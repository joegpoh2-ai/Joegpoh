// EGG.data: every table in the game. No logic, no DOM, no three.js. Also loads in node (tools/test-core.js, tools/sim).
// Saves refer to rows by position: never reorder or delete a row in PLACES, PETS, BARS or TRAILS.
(function (root) {
  'use strict';
  const EGG = root.EGG = root.EGG || {};

  // to: the name inside a sentence. h: height in metres where the place starts. hue: the one dominant colour of its sky. hen: who got there before you.
  const PLACES = [
    { key: 'backyard', name: 'Backyard', to: 'the Backyard', h: 0, hue: '#4AA3F0', hen: 'Clucky keeps watch from the weather vane.' },
    { key: 'treetops', name: 'Treetops', to: 'the Treetops', h: 100, hue: '#2F8F7A', hen: 'Beaky has binoculars. The owl would like some privacy.' },
    { key: 'cloud', name: 'Cloud Nine', to: 'Cloud Nine', h: 1500, hue: '#7FC4F5', hen: 'Peggy says the washing dries faster up here.' },
    { key: 'jet', name: 'Jet Stream', to: 'the Jet Stream', h: 12e3, hue: '#2C74D6', hen: 'Captain Drumstick built a plane from a barn door.' },
    { key: 'strato', name: 'Stratosphere', to: 'the Stratosphere', h: 1e5, hue: '#2B4FC2', hen: 'Dr Feathers is measuring the sky. It is this big.' },
    { key: 'orbit', name: 'Low Orbit', to: 'Low Orbit', h: 8e5, hue: '#2B3A9E', hen: 'Mission Coop has a window seat.' },
    { key: 'moon', name: 'The Moon', to: 'the Moon', h: 6.5e6, hue: '#4B4A9C', hen: 'Neil Armwing put up a picket fence. For the view.' },
    { key: 'mars', name: 'Red Planet', to: 'the Red Planet', h: 5e7, hue: '#B5512E', hen: 'Rusty is ploughing. Nothing has grown yet.' },
    { key: 'rings', name: 'Ring Giant', to: 'the Ring Giant', h: 4e8, hue: '#A99A3A', hen: 'Lap 9,204. Dot and Dash are still level.' },
    { key: 'nebula', name: 'Nebula', to: 'the Nebula', h: 3.2e9, hue: '#B23A8E', hen: 'Marina fishes from a whale. The whale is fine with it.' },
    { key: 'nursery', name: 'Star Nursery', to: 'the Star Nursery', h: 2.5e10, hue: '#18A79C', hen: 'Shh. The stars have only just dropped off.' },
    { key: 'edge', name: 'Edge of the Universe', to: 'the Edge of the Universe', h: 2e11, hue: '#1B1440', hen: 'Please wipe your feet.' },
  ];

  // w: chance weight. inc: income multiplier. lp: how strongly luck helps this rarity.
  const RARITY = [
    { name: 'Common', color: '#A9B2C4', w: 55, inc: 1, lp: 0 },
    { name: 'Rare', color: '#3E8FF2', w: 25, inc: 2, lp: 1 },
    { name: 'Epic', color: '#A757F0', w: 12, inc: 4, lp: 2 },
    { name: 'Legendary', color: '#FFA21F', w: 5, inc: 8, lp: 3 },
    { name: 'Mythic', color: '#F2385E', w: 2, inc: 16, lp: 3.3 },
    { name: 'Secret', color: '#18BFAE', w: 0.6, inc: 40, lp: 3.6 },
  ];

  // [name, body, [main, second, accent], what makes it special, album line]. Six per place, Common to Secret.
  const ROSTER = [
    [ // Backyard
      ['Pebble Pup', 'pup', ['#B9A68C', '#EFE3CF', '#7C6A58'], 'pebble patches', 'Fetches rocks. Only rocks.'],
      ['Lawn Bunny', 'hopper', ['#F3EFE6', '#74B84A', '#FF9DB0'], 'grass tail', 'Mows as it goes.'],
      ['Puddle Duck', 'duck', ['#FFD648', '#FF8A1E', '#3E8FF2'], 'wellies', 'Has never missed a puddle.'],
      ['Golden Hamster', 'chub', ['#F5A93A', '#FFF0D2', '#D96C2C'], 'huge cheeks', 'Lunch is in there somewhere.'],
      ['Hose Hydra', 'serpent', ['#35A853', '#FFD648', '#4FC3FF'], 'three hose heads', 'Waters the plants and the neighbours.'],
      ['Lucky Clover Cat', 'cat', ['#2FA95A', '#DFF5C2', '#FFC83D'], 'four-leaf tail', 'Lands on its feet. Finds a coin there.'],
    ],
    [ // Treetops
      ['Leafy Sprout', 'puff', ['#8ACB5B', '#E6F7B8', '#5E8E35'], 'head sprout', 'Please water. Please stop. Perfect.'],
      ['Branch Owl', 'owl', ['#9A6A44', '#F0D9B0', '#FFB52E'], 'twig eyebrows', 'Whooo left the light on?'],
      ['Canopy Cat', 'cat', ['#D98A45', '#5FAE4A', '#FFF0D2'], 'leaf mane', 'King of the shrubs.'],
      ['Sunny Parrot', 'raptor', ['#FF5B3A', '#FFD23A', '#2B9BE8'], 'long bright tail', 'Repeats everything. Everything.'],
      ['Treetop Stag', 'stag', ['#8A5A3A', '#F5DFB8', '#6FBF4F'], 'branch antlers', 'Birds rent the top floor.'],
      ['Secret Squirrel', 'longtail', ['#B4552D', '#D9BC8A', '#2C2358'], 'trench coat', 'You did not see it. It saw you.'],
    ],
    [ // Cloud Nine
      ['Fluff Puff', 'puff', ['#FFFFFF', '#CFE6FA', '#FF9DB0'], 'extra fluff', 'Ninety per cent fluff. Ten per cent puff.'],
      ['Drizzle Kitty', 'cat', ['#7F9FC4', '#E3EEF8', '#FF5B6E'], 'umbrella', 'Brings the umbrella and the rain.'],
      ['Rainbow Bun', 'hopper', ['#FF9AD5', '#FFF3B0', '#5CC8F5'], 'arched ears', 'Each ear is half a rainbow.'],
      ['Storm Hawk', 'raptor', ['#4C5A7E', '#DDE5F2', '#FFE04A'], 'bolt crest', 'Its hair does that by itself.'],
      ['Thunder Golem', 'golem', ['#6D7894', '#EEF3FB', '#FFD23A'], 'cloud arms', 'Claps once. Everybody hears it.'],
      ['Rainbow Pegasus', 'stag', ['#FFFFFF', '#FFB3DC', '#6FD3F7'], 'wings', 'Will not be parked with the horses.'],
    ],
    [ // Jet Stream
      ['Jet Pup', 'pup', ['#C9D2DE', '#FFFFFF', '#E8483A'], 'flying goggles', 'Head out of the window, always.'],
      ['Gale Fish', 'fish', ['#46C9DC', '#EAFBFF', '#FF8A5B'], 'sail fin', 'Swims upwind out of spite.'],
      ['Turbo Bun', 'hopper', ['#FF7A45', '#FFE9D6', '#4B5570'], 'rocket pack', 'Late for something. Still late.'],
      ['Thunder Drake', 'drake', ['#F6C12E', '#FFF3C4', '#5146A8'], 'bolt horns', 'Sneezes in capital letters.'],
      ['Cyclone Serpent', 'serpent', ['#7FD6E8', '#FFFFFF', '#2C74D6'], 'spinning rings', 'Dizzy since birth.'],
      ['Jet Captain', 'bot', ['#E4493B', '#FFF0D2', '#27407E'], 'propeller and cap', 'This is your captain beeping.'],
    ],
    [ // Stratosphere
      ['Ozone Owl', 'owl', ['#6E94F0', '#E9F1FF', '#FFCB47'], 'bubble helmet', 'Wise, and slightly echoey.'],
      ['Aurora Fox', 'pup', ['#2FCFA0', '#EFFFF7', '#A46BFF'], 'brush tail, tall ears', 'Paints the sky after bedtime.'],
      ['Frost Jelly', 'jelly', ['#A9E6FA', '#FFFFFF', '#5B8DEF'], 'icicle fringe', 'Wobbles until it cracks.'],
      ['Sky Serpent', 'serpent', ['#2F6BE8', '#BFE3FF', '#FF9F45'], 'long fins', 'Ties itself in clouds.'],
      ['Northlight Stag', 'stag', ['#26426E', '#7DF2C8', '#D58BFF'], 'ribbon antlers', 'The lights are on. It is home.'],
      ['Frozen Sphinx', 'cat', ['#CDEFFB', '#3E7FC2', '#FFD27A'], 'headdress and wings', 'Knows the answer. Forgot the riddle.'],
    ],
    [ // Low Orbit
      ['Satellite Bot', 'bot', ['#B9C3D3', '#2D4FA3', '#FFB81C'], 'solar wings', 'Can hear you from up there.'],
      ['Orbit Otter', 'longtail', ['#8E5F42', '#F2DEC2', '#FF5D7A'], 'ring float', 'Floats on its back in zero gravity.'],
      ['Comet Kit', 'cat', ['#FFA83D', '#FFF1CF', '#3FC6F2'], 'flame tail', 'Do not pet the hot end.'],
      ['Solar Drake', 'drake', ['#FF7A1F', '#FFE28A', '#C22F2F'], 'sun frill', 'Everything it owns is toast.'],
      ['Meteor Wolf', 'pup', ['#4E4657', '#FF6A2B', '#C9B8A6'], 'rock ruff', 'Howls at moons it has already hit.'],
      ['Astro Hen', 'duck', ['#F7F4EC', '#FF8A1E', '#18BFAE'], 'space suit', 'Employee of the month, 40 months running.'],
    ],
    [ // The Moon
      ['Crater Cat', 'cat', ['#B4B6C8', '#ECEDF5', '#7B7F9C'], 'craters', 'Slept through three landings.'],
      ['Moon Bun', 'hopper', ['#EAE6FF', '#9C8FE0', '#FFC46B'], 'moon-boots', 'One hop is about a week.'],
      ['Lunar Bot', 'bot', ['#8894F0', '#F1F3FF', '#FF7D5C'], 'dish head', 'Looking for signal since Tuesday.'],
      ['Eclipse Dragon', 'drake', ['#33295F', '#FFB347', '#7566C9'], 'dark halo', 'Turns the lights off when it leaves.'],
      ['Lunar Phoenix', 'raptor', ['#DDE4FF', '#8AA4F5', '#FFF6C9'], 'crescent wings', 'Rises again every 28 days.'],
      ['Moon King', 'stalker', ['#FFF3C2', '#7A3FA0', '#FFC21F'], 'crown and cape', 'Rules over mostly dust.'],
    ],
    [ // Red Planet
      ['Dust Devil', 'puff', ['#D9824F', '#F6D2A8', '#8E3E2A'], 'whirl base', 'Tidies nothing.'],
      ['Rover Pup', 'bot', ['#E3A45C', '#F9EBD0', '#3C6E8F'], 'dog ears', 'Good rover. Roll over, rover.'],
      ['Red Alien', 'stalker', ['#F04747', '#FFC9A8', '#7DE36A'], 'one tall eye', 'Came in peace. Stayed for snacks.'],
      ['Mars Phoenix', 'raptor', ['#E8361F', '#FFB02E', '#5E1D3A'], 'flame tail', 'Runs warm.'],
      ['Lava Titan', 'golem', ['#3E2B33', '#FF5A1F', '#FFC93A'], 'molten cracks', 'Excellent at barbecues.'],
      ['Martian Emperor', 'jelly', ['#D94F8C', '#FFE0C2', '#FFC21F'], 'crown and robe', 'Every tentacle has its own butler.'],
    ],
    [ // Ring Giant
      ['Ring Fish', 'fish', ['#F0BE6A', '#FFF3D6', '#8F6BD9'], 'its own ring', 'Swims in circles, professionally.'],
      ['Gas Blob', 'chub', ['#E9A66C', '#FBE3C0', '#B8683F'], 'inflated stripes', 'It was not me.'],
      ['Storm Alien', 'stalker', ['#A77BEA', '#E9DBFF', '#FFE04A'], 'cloud hat', 'Its hat is having a bad day.'],
      ['Ringmaster Drake', 'drake', ['#B3262E', '#FFD98A', '#221C44'], 'top hat', 'Ladies and gentlehens!'],
      ['Saturn Serpent', 'serpent', ['#E2C072', '#FFF2CC', '#4E63C9'], 'stacked rings', 'Married to the job. Several times.'],
      ['Ring Sovereign', 'star', ['#FFE08A', '#FFFFFF', '#C93F7A'], 'crown ring', 'Shines, but politely.'],
    ],
    [ // Nebula
      ['Nebula Jelly', 'jelly', ['#F272D0', '#FFD9F4', '#6A4BE0'], 'glowing bell', 'Lights up when tickled.'],
      ['Cosmic Cat', 'cat', ['#4A35A8', '#C6B5FF', '#FFE27A'], 'star map fur', 'Lost? Read the cat.'],
      ['Void Alien', 'stalker', ['#3B2A66', '#B79BFF', '#5CF2C2'], 'hood', 'Very shy. Enormous hood.'],
      ['Starlight Phoenix', 'raptor', ['#FFDF6B', '#FFFFFF', '#E657B8'], 'long star tail', 'Sheds glitter on the furniture.'],
      ['Cosmic Whale', 'fish', ['#3D55C9', '#DCE6FF', '#58C26B'], 'whale tail, island on its back', 'Island for rent. Moves a lot.'],
      ['Nebula Unicorn', 'stag', ['#FFC7EC', '#9A5BF0', '#FFE9A8'], 'horn and cloud mane', 'Mane by nature.'],
    ],
    [ // Star Nursery
      ['Baby Star', 'star', ['#FFEB7A', '#FFFFFF', '#FF8FB8'], 'bonnet', 'Up all night. Obviously.'],
      ['Pulsar Pup', 'pup', ['#5FDCF5', '#F0FDFF', '#FF5CA8'], 'glowing collar', 'Wags 600 times a second.'],
      ['Quasar Bot', 'bot', ['#F2608F', '#FFE4EC', '#3AE0D0'], 'beam eyes', 'Reads in bed without a torch.'],
      ['Supernova Dragon', 'drake', ['#E93BC4', '#FFE36B', '#4A1A8C'], 'burst wings', 'Makes an entrance. And a crater.'],
      ['Nova Titan', 'golem', ['#2F3F7A', '#FFF19A', '#FF8A3A'], 'star core', 'Big heart. Technically a star.'],
      ['Big Bang Bunny', 'hopper', ['#FFFFFF', '#FF6A3D', '#7A5CFF'], 'fuse ears', 'Started it.'],
    ],
    [ // Edge of the Universe
      ['Infinity Blob', 'chub', ['#8FF0A4', '#F0FFE9', '#2AA38C'], 'looped tail', 'Goes on a bit.'],
      ['Galaxy Bun', 'hopper', ['#5B46C9', '#E6C9FF', '#FFB84D'], 'galaxy ears', 'Two hundred billion stars per ear.'],
      ['Universe Alien', 'stalker', ['#2FD6C3', '#E4FFF9', '#FF6F91'], 'planet hat', 'Wears one planet. Owns nine.'],
      ['Omega Star', 'star', ['#FFFFFF', '#FFD23A', '#5E7BFF'], 'a second star inside', 'The last star in the book.'],
      ['Void Emperor', 'serpent', ['#1D1538', '#8F5BFF', '#FFC83D'], 'crown, see-through', 'Not all there. The rest is worse.'],
      ['The First Hen', 'duck', ['#FFF7E3', '#FFC21F', '#E8362E'], 'gold comb, wears the first egg', 'It was the hen. The hen came first.'],
    ],
  ];
  // Rebirth pets keep ids 72 to 77. need: rebirth that brings them. inc: coins a second.
  const REBORN = [
    ['Phoenix Chick', 'duck', ['#FFB52E', '#FFF0C2', '#F0452E'], 'small flame', 'Freshly back from the ashes.', 1, 4e3, 4],
    ['Reborn Bunny', 'hopper', ['#FFE27A', '#FFFFFF', '#6FC8F5'], 'halo', 'Been there. Hopped back.', 2, 1.6e4, 4],
    ['Flame Fox', 'pup', ['#F2542D', '#FFE8C7', '#FFB81C'], 'fire tail', 'Keeps the tent warm. Briefly.', 3, 6e4, 4],
    ['Cosmic Cub', 'chub', ['#4E62D9', '#C9F4FF', '#FF9DCB'], 'bear ears', 'Hibernates between galaxies.', 5, 1e6, 5],
    ['Eternal Drake', 'drake', ['#C83E9A', '#FFD9F0', '#3FD6C6'], 'four wings', 'Has seen every sequel.', 7, 2e7, 5],
    ['Infinity Phoenix', 'raptor', ['#FFFFFF', '#FF8A3A', '#7C5CFF'], 'looped tail', 'Rises, dies, rises. Mondays, mostly.', 10, 4e8, 5],
  ];
  const PET_BASE = 2, PET_GROW = 3.3;
  const pet = (id, place, r, a, inc, need) => ({ id, place, r, name: a[0], body: a[1], colors: a[2], look: a[3], line: a[4], inc, need: need || 0 });
  const PETS = [];
  ROSTER.forEach((row, z) => row.forEach((a, r) => PETS.push(pet(z * 6 + r, z, r, a, PET_BASE * Math.pow(PET_GROW, z) * RARITY[r].inc))));
  REBORN.forEach((a, i) => PETS.push(pet(72 + i, -1, a[7], a, a[6], a[5]))); // place -1: not from any place

  // gain: strength per lift. cost: price of this bar. width: in hero heights. hit: what the landing throws up (src/fx.js).
  const BARS = [
    { key: 'hay', name: 'Hay Bales', gain: 1, cost: 0, width: 1, hit: 'straw', line: 'Light, tickly, slightly chewed.' },
    { key: 'churn', name: 'Milk Churns', gain: 3, cost: 50, width: 1.08, hit: 'milk', line: 'Lift, do not shake.' },
    { key: 'pumpkin', name: 'Prize Pumpkins', gain: 8, cost: 400, width: 1.16, hit: 'seeds', line: 'First prize for heaviness.' },
    { key: 'tyre', name: 'Tractor Tyres', gain: 20, cost: 4000, width: 1.25, hit: 'bounce', line: 'The tractor is still looking for them.' },
    { key: 'bell', name: 'Cowbells', gain: 50, cost: 4e4, width: 1.34, hit: 'ring', line: 'Everyone will know you train.' },
    { key: 'booster', name: 'Rocket Boosters', gain: 130, cost: 3e5, width: 1.43, hit: 'cough', line: 'Only a little bit on fire.' },
    { key: 'crater', name: 'Crater Egg', gain: 350, cost: 2.5e6, width: 1.52, hit: 'moondust', line: 'Moon rock in a cracked eggshell.' },
    { key: 'meteor', name: 'Meteor', gain: 900, cost: 2.2e7, width: 1.62, hit: 'embers', line: 'Caught, not bought.' },
    { key: 'storm', name: 'Storm Jars', gain: 2400, cost: 2e8, width: 1.71, hit: 'arcs', line: 'Two jars of bad weather.' },
    { key: 'planet', name: 'Ringed Planets', gain: 6500, cost: 1.9e9, width: 1.81, hit: 'chime', line: 'The moons came free.' },
    { key: 'stars', name: 'Star Cages', gain: 18000, cost: 1.6e10, width: 1.9, hit: 'giggle', line: 'They like the ride.' },
    { key: 'hole', name: 'Black Holes', gain: 50000, cost: 1.5e11, width: 2, hit: 'pull', line: 'Keep your scarf tucked in.' },
  ];

  // Prices of level 1, 2, 3 and so on. from: best place you need before it is on sale. keep: survives a rebirth. at: station that sells it.
  const UPGRADES = {
    bar: { name: 'Next weight', line: 'More strength per lift', costs: BARS.slice(1).map(b => b.cost), from: 0, at: 'bars' },
    arm: { name: 'Rocket Arm', line: 'Eggs fly 30% higher', costs: [150, 1500, 1.5e4, 1.6e5, 1.5e6, 1.5e7, 1.4e8, 1.4e9, 1.5e10, 1.4e11, 1.2e12, 1.2e13], from: 2, at: 'shop' },
    magnet: { name: 'Coin Magnet', line: 'Pets earn 30% more', costs: [500, 4000, 3.5e4, 3e5, 2.5e6, 2e7, 1.8e8, 1.5e9, 1.2e10, 1e11, 8e11, 6e12], from: 3, at: 'shop' },
    luck: { name: 'Lucky Feather', line: 'Rare pets hatch more often', costs: [1000, 1e4, 1e5, 9e5, 8e6, 7.5e7, 7e8, 7e9, 6.5e10, 6e11], from: 4, keep: true, at: 'shop' },
    slots: { name: 'Pen Space', line: 'One more pet earns coins', costs: [1000, 1.5e4, 2.5e5, 4e6, 6e7, 1e9, 1.5e10], from: 3, keep: true, at: 'pen' },
    auto: { name: 'Treadmill Hen', line: 'Lifts for you, one lift every 2 seconds', costs: [1500, 4.5e4, 1.2e6, 3e7, 8e8, 2e10], from: 3, at: 'shop' },
  };

  // mult: strength per lift. Your best owned trail gives the power; you can wear any of them. ribbon: how the trail is drawn.
  const TRAILS = [
    { key: 'speckle', name: 'Barn Speckle', mult: 1, cost: 0, colors: ['#FFF3CF', '#C98A4B', '#FF9A6B'], ribbon: 'feathers', line: 'Fresh from the nest.' },
    { key: 'haywire', name: 'Haywire', mult: 1.2, cost: 120, colors: ['#F2C84B', '#C98A2B', '#7DB84A'], ribbon: 'straw', line: 'Straw. Straw everywhere.' },
    { key: 'milk', name: 'Spilt Milk', mult: 1.45, cost: 900, colors: ['#FFFFFF', '#BFE0F7', '#2C2358'], ribbon: 'splash', line: 'Do not cry over it.' },
    { key: 'jam', name: 'Jam Session', mult: 1.75, cost: 9000, colors: ['#D92C52', '#FF7D92', '#FFF0D2'], ribbon: 'drips', line: 'Sticky, with bits.' },
    { key: 'laundry', name: 'Laundry Day', mult: 2.1, cost: 7.5e4, colors: ['#5CC2F2', '#FFFFFF', '#FF6F61'], ribbon: 'socks', line: 'One sock is always missing.' },
    { key: 'firefly', name: 'Firefly Jar', mult: 2.5, cost: 6e5, colors: ['#1F3B4D', '#D8FF5C', '#FFB81C'], ribbon: 'dots', line: 'They follow the egg. Nobody asked them to.' },
    { key: 'jumplead', name: 'Jump Leads', mult: 3, cost: 4.5e6, colors: ['#3A3F55', '#FF4B2E', '#5CF0FF'], ribbon: 'sparks', line: 'Red goes on the egg.' },
    { key: 'beam', name: 'Tractor Beam', mult: 3.6, cost: 3.5e7, colors: ['#18BFAE', '#C9FFF3', '#35A853'], ribbon: 'rings', line: 'Borrowed from a very small tractor.' },
    { key: 'crumbs', name: 'Comet Crumbs', mult: 4.3, cost: 3e8, colors: ['#8F5A33', '#FFD98A', '#8FD9FF'], ribbon: 'crumbs', line: 'Someone had toast on a comet.' },
    { key: 'yolks', name: 'Northern Yolks', mult: 5.2, cost: 2.4e9, colors: ['#123A52', '#FFC21F', '#4FF0B0'], ribbon: 'curtain', line: 'The sky, sunny side up.' },
    { key: 'moult', name: 'Phoenix Moult', mult: 6.3, cost: 2e10, colors: ['#8C1D3F', '#FF7A1F', '#FFE27A'], ribbon: 'plumes', line: 'It will grow back.' },
    { key: 'scramble', name: 'Scrambled Spacetime', mult: 7.5, cost: 1.6e11, colors: ['#17102E', '#FF5CC8', '#FFF19A'], ribbon: 'folds', line: 'Arrives slightly before you throw it.' },
  ];

  const TRAILS_FROM = 1; // best place you need before the trail stand opens

  const REBIRTH = {
    first: 5, // the first rebirth opens at place 5 (Low Orbit), then one place further each time
    past: 2,  // after the last place, each rebirth needs this many times more height
    str: [1, 1.5, 2, 3, 4, 5.5, 7, 9, 12, 16, 21, 28], strGrow: 1.35,
    coin: [1, 1.5, 2, 2.5, 3, 4, 5, 6.5, 8, 10, 13, 17], coinGrow: 1.3,
    helmets: { 1: 'red comb', 2: 'brass rim', 3: 'painted flames', 5: 'crystal shell', 7: 'gold', 10: 'galaxy' },
  };

  // One goal at a time. need: [what, how much]. pay: at least this many coins, or sec seconds of income. at: station the arrow leads to.
  const g = (text, what, n, pay, sec, at) => ({ text, need: [what, n], pay, sec, at });
  const GOALS = [
    g('Lift 5 times', 'lifts', 5, 10, 0, 'mat'),
    g('Throw an egg', 'throws', 1, 10, 5, 'nest'),
    g('Get the Milk Churns', 'bar', 1, 20, 5, 'bars'),
    g('Reach the Treetops', 'place', 1, 40, 10, 'nest'),
    g('Pick a new trail', 'trails', 2, 60, 10, 'trails'),
    g('Find 3 pets', 'pets', 3, 80, 10, 'nest'),
    g('Get the Prize Pumpkins', 'bar', 2, 100, 10, 'bars'),
    g('Reach Cloud Nine', 'place', 2, 200, 10, 'nest'),
    g('Get a Rocket Arm', 'arm', 1, 200, 10, 'shop'),
    g('Find 5 pets', 'pets', 5, 300, 10, 'nest'),
    g('Reach the Jet Stream', 'place', 3, 600, 10, 'nest'),
    g('Make room in the pen', 'slots', 1, 800, 10, 'pen'),
    g('Hire the Treadmill Hen', 'auto', 1, 1000, 10, 'shop'),
    g('Reach the Stratosphere', 'place', 4, 3000, 10, 'nest'),
    g('Find 8 pets', 'pets', 8, 3000, 10, 'nest'),
    g('Get the Cowbells', 'bar', 4, 4000, 10, 'bars'),
    g('Reach Low Orbit', 'place', 5, 10000, 10, 'nest'),
    g('Do your first rebirth', 'rebirths', 1, 100, 20, 'rocket'),
    g('Find 12 pets', 'pets', 12, 500, 20, 'nest'),
    g('Reach the Moon', 'place', 6, 50000, 15, 'nest'),
  ];

  // Single numbers that shape the pace. Change one, then run tools/sim/run.js.
  const TUNE = {
    armStep: 1.3, magnetStep: 1.3, luckStep: 0.3,
    matBonus: 2, megaEvery: 10, megaMult: 5, autoRate: 0.5,
    perfect: { at: 0.9, mult: 1.25 }, great: { at: 0.7, mult: 1.1 }, okLow: 0.55, spread: 0.05,
    slots: 3, stars: 5, starInc: 0.2, paws: 4, newPetSec: 15, goldSec: 5, goalSec: 5,
    pageHalfSec: 180, pageFull: 0.05,
    feathers: [6, 8], featherLuck: 0.05, featherMax: 1.5, bags: [2, 3], bagSec: 2,
    awaySpeed: 0.25, awayCapSec: 600,
    unitsPerPlace: 42, // sky height in game units for each place
    fullShows: 4,      // the first throws always play the full hatch
  };

  EGG.data = { PLACES, RARITY, PETS, PER_PLACE: 6, PLACE_PETS: 72, BARS, UPGRADES, TRAILS, TRAILS_FROM, REBIRTH, GOALS, TUNE };
  if (typeof module !== 'undefined' && module.exports) module.exports = EGG.data;
})(typeof globalThis !== 'undefined' ? globalThis : this);
