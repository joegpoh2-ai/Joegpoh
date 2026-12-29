/* sound.js - everything you hear. Small CC0 files (assets/sounds, see CREDITS.txt) layered with notes and noise made on the spot.  window.EGG.sound

   init({ base, allowed })         allowed: what YouTube says about audio right now. Makes no sound and asks for nothing
   unlock()                        call on the first tap or key: starts the audio, then loads the files (the short ones first, the music last)
   allow(bool)                     YouTube's audio switch: false is complete silence, also for the music
   pause()  resume()               the game was paused / goes on
   cue(name, a, b, c)              play one of CUES below. Unknown names do nothing
   music('park' | null, ms)        fades the loop in or out.   duck(k, ms) lowers the music for a moment (k 0..1)
   level(name)                     0..1 how much the pitch of a streak has climbed: used by cue('top')
   The loudness of the whole game is kept in check by a compressor. Never more than 24 voices */
(function () {
  const EGG = window.EGG = window.EGG || {}, S = {}, FILES = ['ui_tap', 'ui_ok', 'coin', 'buy', 'clank', 'pop1', 'pop2', 'pop3', 'swish', 'slam_punch', 'slam_plate', 'slam_low', 'slam_rock', 'slam_bell', 'whoosh_big', 'cannon', 'fanfare_small', 'fanfare_hit', 'firework', 'pet1', 'pet2', 'pet3'];
  let AC = null, out, sfx, mus, base = '', allowed = true, paused = false, buf = {}, song = null, want = null, noiseB = null, voices = 0, loading = false; const R = (a, b) => a + Math.random() * (b - a);

  S.init = o => { o = o || {}; base = o.base || ''; if (o.allowed === false) allowed = false; return S; };
  function start() {
    const C = window.AudioContext || window.webkitAudioContext; if (AC || !C) return; try { AC = new C({ latencyHint: 'interactive' }); } catch (e) { return; }
    const c = AC.createDynamicsCompressor(); c.threshold.value = -15; c.ratio.value = 5; c.attack.value = .003; c.release.value = .16; out = AC.createGain(); out.gain.value = allowed ? .9 : 0; out.connect(c); c.connect(AC.destination); sfx = AC.createGain(); sfx.connect(out); mus = AC.createGain(); mus.gain.value = 0; mus.connect(out);
    const n = AC.sampleRate * 1.5 | 0; noiseB = AC.createBuffer(1, n, AC.sampleRate); const d = noiseB.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  }
  const file = async n => { if (buf[n]) return buf[n]; try { const r = await fetch(base + 'assets/sounds/' + n + '.mp3'); if (!r.ok) return null; return buf[n] = await AC.decodeAudioData(await r.arrayBuffer()); } catch (e) { return null; } };
  S.unlock = () => { start(); if (!AC) return; if (allowed && !paused && AC.state !== 'running') AC.resume().catch(() => {}); if (!loading) { loading = true; Promise.all(FILES.map(file)).then(() => { if (want) playSong(); }); } };
  S.allow = v => { allowed = !!v; if (!AC) return; out.gain.setTargetAtTime(allowed ? .9 : 0, AC.currentTime, .02); if (allowed && !paused) AC.resume().catch(() => {}); else if (!allowed) AC.suspend().catch(() => {}); };
  S.pause = () => { paused = true; if (AC) AC.suspend().catch(() => {}); }; S.resume = () => { paused = false; if (AC && allowed) AC.resume().catch(() => {}); };
  const live = () => AC && allowed && !paused && AC.state === 'running' && voices < 24;

  /* building blocks: a file, a note, a breath of noise */
  function end(src, g, t) { voices++; src.onended = () => { voices--; try { g.disconnect(); } catch (e) { /* gone */ } }; if (t !== undefined) src.stop(t); }
  S.play = (n, o) => { if (!live() || !buf[n]) return; o = o || {}; const s = AC.createBufferSource(), g = AC.createGain(); s.buffer = buf[n]; s.playbackRate.value = (o.rate || 1) * R(.98, 1.02); g.gain.value = o.vol === undefined ? .6 : o.vol; let last = g; if (o.low) { const f = AC.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = o.low; s.connect(f); f.connect(g); } else s.connect(g); last.connect(sfx); s.start(AC.currentTime + (o.at || 0)); end(s, g); };
  S.tone = (f0, f1, dur, o) => { if (!live()) return; o = o || {}; const t = AC.currentTime + (o.at || 0), s = AC.createOscillator(), g = AC.createGain(), v = o.vol === undefined ? .3 : o.vol; s.type = o.type || 'sine'; s.frequency.setValueAtTime(f0, t); s.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur * (o.bend || 1)); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + (o.att || .004)); g.gain.exponentialRampToValueAtTime(.0001, t + dur); s.connect(g); g.connect(sfx); s.start(t); end(s, g, t + dur + .02); };
  S.noise = (dur, o) => { if (!live()) return; o = o || {}; const t = AC.currentTime + (o.at || 0), s = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain(), v = o.vol === undefined ? .2 : o.vol; s.buffer = noiseB; s.loop = true; f.type = o.type || 'bandpass'; f.Q.value = o.q || .8; f.frequency.setValueAtTime(o.f0 || 800, t); f.frequency.exponentialRampToValueAtTime(o.f1 || o.f0 || 800, t + dur); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + (o.att || .01)); g.gain.exponentialRampToValueAtTime(.0001, t + dur); s.connect(f); f.connect(g); g.connect(sfx); s.start(t, Math.random()); end(s, g, t + dur + .02); };
  const { play, tone, noise } = S, bell = (f, vol, dur, at) => { tone(f, f, dur || .7, { vol, at }); tone(f * 2.76, f * 2.76, (dur || .7) * .5, { vol: vol * .35, at }); }, thump = (vol, f, at) => { tone(f || 128, 42, .20, { vol, at, bend: .7 }); noise(.06, { f0: 900, f1: 200, vol: vol * .5, type: 'lowpass', at }); };
  const SCALE = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21], note = (n, b) => (b || 523.25) * Math.pow(2, SCALE[Math.max(0, n) % 10] / 12);                      // a major pentatonic scale: whatever comes together sounds right

  /* what a weight sounds like when it lands: [file, pitch, loudness, extra] */
  const HEAVY = { chips: ['slam_low', 1.25, .5], rocks: ['slam_rock', 1.05, .55], clang: ['slam_plate', .8, .55, () => play('clank', { vol: .3, rate: .7 })], bounce: ['slam_low', .85, .7, () => tone(150, 70, .22, { type: 'triangle', vol: .3 })], coins: ['slam_plate', 1.1, .45, () => { for (let i = 0; i < 3; i++) play('coin', { vol: .18, rate: 1 + i * .15, at: .04 + i * .05 }); }], shards: ['slam_bell', 1.5, .2, () => { bell(1568, .08, .5); bell(2093, .06, .5, .05); }], lava: ['slam_rock', .75, .6, () => noise(.5, { f0: 500, f1: 120, vol: .2 })], sparks: ['slam_plate', .7, .5, () => { noise(.12, { f0: 3800, f1: 1200, vol: .22, q: 2 }); noise(.08, { f0: 4600, f1: 2000, vol: .16, q: 2, at: .13 }); }], dust: ['slam_rock', .7, .6, () => noise(.35, { f0: 300, f1: 90, vol: .25 })], chime: ['slam_bell', .75, .3, () => bell(784, .1, .9)], glitter: ['slam_bell', 1.1, .3, () => { for (let i = 0; i < 4; i++) bell(note(5 + i, 784), .05, .4, i * .045); }], pull: ['slam_low', .55, .8, () => { tone(52, 160, .5, { vol: .35, att: .2 }); noise(.5, { f0: 90, f1: 700, vol: .2 }); }] };
  let streak = 0;
  const CUES = S.CUES = {
    tap: () => play('ui_tap', { vol: .5 }), ok: () => play('ui_ok', { vol: .4 }), open: () => { play('swish', { vol: .35, rate: .85 }); play('pop1', { vol: .28, rate: 1.1 }); }, close: () => play('swish', { vol: .3, rate: 1.2 }), page: () => { play('swish', { vol: .22, rate: 1.35 }); play('ui_tap', { vol: .3 }); },
    buy: () => { play('buy', { vol: .5 }); play('coin', { vol: .3, at: .05 }); }, no: () => { tone(196, 160, .10, { type: 'square', vol: .07 }); tone(147, 120, .16, { type: 'square', vol: .07, at: .10 }); }, slam: () => { thump(.5, 150); play('slam_punch', { vol: .4, rate: .8 }); },
    coin: i => play('coin', { vol: .2, rate: 1 + Math.min(8, i || 0) * .05 }), cash: () => { play('coin', { vol: .26 }); play('coin', { vol: .2, rate: 1.2, at: .05 }); },
    // curl: effort on the way up, a hit at the top that climbs with the streak, the weight caught at the thighs
    heave: (i, k) => { noise(.24, { f0: 240, f1: 900 + 60 * (i || 0), vol: .10 + .05 * (k || 0), att: .10, q: .6 }); tone(70 + (i || 0) * 3, 120, .22, { type: 'triangle', vol: .10, att: .08 }); },
    top: (n, i, mega) => { streak = n % 10; thump(mega ? .8 : .42, mega ? 170 : 140 - (i || 0) * 3); play('slam_punch', { vol: mega ? .55 : .3, rate: mega ? .75 : 1.05 }); bell(note(n % 10), .11, .35); if (mega) { play('fanfare_hit', { vol: .4 }); for (let q = 0; q < 5; q++) bell(note(q + 4), .10, .6, q * .05); noise(.5, { f0: 2400, f1: 300, vol: .2 }); } },
    catch: (kind, k) => { const h = HEAVY[kind] || HEAVY.rocks; play(h[0], { vol: h[2] * .34 * (k || 1), rate: h[1] * 1.25 }); thump(.16 * (k || 1), 96); },
    impact: (kind, k) => { const h = HEAVY[kind] || HEAVY.rocks; play(h[0], { vol: h[2] * (k || 1), rate: h[1] }); thump(.7 * (k || 1), 110); if (h[3] && (k || 1) > .6) h[3](); },
    windup: () => { noise(.7, { f0: 160, f1: 1500, vol: .18, att: .5, q: .7 }); tone(82, 210, .7, { type: 'sawtooth', vol: .05, att: .4 }); },
    step: r => noise(.045, { f0: 1500 * (r || 1), f1: 500, vol: .045, q: .5 }), jump: () => { tone(260, 520, .16, { type: 'triangle', vol: .14 }); play('swish', { vol: .18, rate: 1.3 }); }, land: k => { thump(.18 + .3 * (k || 0), 105); noise(.10, { f0: 900, f1: 250, vol: .10 }); },
    drop: () => { tone(1100, 160, .55, { vol: .10 }); noise(.55, { f0: 2600, f1: 300, vol: .10, att: .3 }); },
    // the throw
    ready: () => { play('pop2', { vol: .4 }); play('swish', { vol: .3 }); }, tick: v => tone(420 + 760 * (v || 0), 420 + 760 * (v || 0), .035, { type: 'square', vol: .022 }),
    aim: g => { play('clank', { vol: .25, rate: 1.5 }); if (g > 1) { for (let i = 0; i < 5; i++) bell(note(i + 3), .13, .6, i * .05); play('fanfare_hit', { vol: .4 }); } else bell(note(g ? 4 : 1), .14, .4); }, whip: () => { play('swish', { vol: .5, rate: .7 }); noise(.22, { f0: 300, f1: 2600, vol: .25, att: .12 }); }, throw: () => { play('cannon', { vol: .5 }); play('whoosh_big', { vol: .5, rate: 1.1 }); thump(.8, 160); }, fall: () => tone(1500, 330, 1.1, { vol: .07 }),
    crash: () => { play('slam_rock', { vol: .7, rate: .9 }); play('slam_low', { vol: .6, rate: .8 }); thump(.9, 120); }, wobble: () => { noise(.05, { f0: 2100, f1: 1200, vol: .12, q: 3 }); tone(300, 220, .06, { type: 'triangle', vol: .10 }); }, crack: n => { noise(.07, { f0: 3400, f1: 900, vol: .34, q: 1.4 }); play('pop3', { vol: .4, rate: .8 + (n || 0) * .15 }); thump(.2 + .1 * (n || 0), 150); },
    flick: () => { tone(900, 700, .03, { type: 'square', vol: .035 }); play('ui_tap', { vol: .3, rate: 1.2 }); }, burst: r => { play('firework', { vol: .5 }); play('pop1', { vol: .5, rate: .8 }); for (let i = 0; i < 3 + (r || 0) * 2; i++) bell(note(i + 2 + (r || 0)), .11, .7, .05 + i * .06); if (r > 1) play('fanfare_small', { vol: .45, at: .1 }); },
    // pets: small ones squeak, large ones rumble
    pet: (h, i) => play(['pet1', 'pet2', 'pet3'][(i || 0) % 3], { vol: h > 5 ? .5 : .28, rate: Math.max(.45, Math.min(2.1, Math.pow(2.6 / (h || 2.6), .45))) }), stomp: k => { tone(70, 32, .3, { vol: .30 * (k || 1) }); noise(.18, { f0: 160, f1: 60, vol: .16 * (k || 1), type: 'lowpass' }); }, pay: () => play('coin', { vol: .07, rate: 1.25 }), hop: () => play('pop2', { vol: .07, rate: 1.5 }),
    goal: () => { for (let i = 0; i < 4; i++) bell(note(i * 2 + 1), .13, .5, i * .07); play('fanfare_small', { vol: .4 }); }, up: () => { for (let i = 0; i < 6; i++) bell(note(i + 1), .10, .4, i * .045); play('fanfare_hit', { vol: .4 }); }, slot: () => { play('slam_low', { vol: .4, rate: 1.4 }); play('pop1', { vol: .4 }); bell(note(4), .13, .5, .06); bell(note(7), .13, .6, .14); },
    rebirth: () => { S.duck(.1, 2600); noise(1.6, { f0: 200, f1: 5200, vol: .3, att: 1.4 }); tone(110, 880, 1.6, { type: 'triangle', vol: .2, att: 1.2 }); play('cannon', { vol: .6, at: 1.6 }); for (let i = 0; i < 8; i++) bell(note(i + 1), .13, 1, 1.6 + i * .07); }, mute: () => {}
  };
  S.cue = (n, a, b, c) => { const f = CUES[n]; if (f && live()) try { f(a, b, c); } catch (e) { /* a sound may never stop the game */ } }; S.level = () => streak / 9;

  async function playSong() { if (!AC || !want || song === want) return; const n = want; const b = await file('music_' + n); if (!b || want !== n || S.src) return; const s = S.src = AC.createBufferSource(); s.buffer = b; s.loop = true; s.connect(mus); s.start(); song = n; mus.gain.cancelScheduledValues(AC.currentTime); mus.gain.setTargetAtTime(LOUD, AC.currentTime, .9); }
  const LOUD = .17; S.music = n => { want = n || null; if (!AC) return; if (!n) { mus.gain.setTargetAtTime(0, AC.currentTime, .3); return; } if (song === n) mus.gain.setTargetAtTime(LOUD, AC.currentTime, .5); else playSong(); };
  let duckT = 0; S.duck = (k, ms) => { if (!AC || !song) return; clearTimeout(duckT); mus.gain.setTargetAtTime(LOUD * k, AC.currentTime, .08); duckT = setTimeout(() => { if (want) mus.gain.setTargetAtTime(LOUD, AC.currentTime, .5); }, ms || 600); };
  Object.defineProperty(S, 'state', { get: () => ({ on: !!AC, allowed, paused, voices, song, files: Object.keys(buf).length }) }); EGG.sound = S;
})();
