/* pets-c.js - pet set C: Fish, Bot, Stalker, Puff, Star, Longtail and 9 add-ons. Classic script, load right after pets-material.js. Extends EGG.petKit, adds no new global.

   The bodies and add-ons switch on by themselves the moment assets/pets_c.* arrives in kit.add() (assets.loadPets does that), so nothing has to wait for them.
   It also makes three things better for EVERY body, in kit.make():
     - colours: a pet made without partColors gets kit.PART_COLORS for each add-on ('@1' '@2' '@3' = the pet's own colours), not one palette for all of them
     - fit: the sockets 'globe' (bubble), 'cans' (headphones), 'eyes' (shades) and 'body' (satring) are measured on the body itself when its table has none, so these add-ons fit all 18 bodies
     - swaps: a horn, wing, tail or hat add-on makes the body leave out its own horns, wings, tail or top knot (o.without still wins)
   kit.FACES[id] = { eye, mouth, iris, ink } suggested face for a roster row of this set.   bubble: glass is drawn by the pet's own material, still one draw call */
(function () {
  const T = window.THREE, EGG = window.EGG = window.EGG || {}, kit = EGG.petKit; if (!kit) return console.warn('pets-c.js needs pets-material.js first');
  // written by art/blender/pets_c.py, do not edit by hand
  /*TABLES*/
  const BODIES = {}, PARTS = {};
  /*END*/

  /* hand-set sockets where measuring is not good enough: [place, turn as quaternion, scale] in game axes */
  const FIT = {};
  const PART_COLORS = { bubble: ['#f4f7ff', '#bfeaff', '#ff8a1f'], antenna: ['#3b3a5e', '#ffe23a', '@3'], panelwing: ['#e9eef8', '#2456d8', '#ff9d1f'], satring: ['#ffc93a', '#fff1c0', '#ff7ab0'], crystals: ['#5cc8ff', '#d9fbff', '#6a5a9a'], headphones: ['#ff3f7f', '#ffffff', '#2b2447'],
    cap: ['#ffffff', '#22356f', '#ffc62e'], hardhat: ['#ffc21a', '#fff7cf', '#4a4660'], shades: ['#241a38', '#3a2a78', '#ffc62e'],
    shellhat: ['#fff1d8', '#d9a06a', '#c98a4b'], crown: ['#ffc42e', '#38c0f0', '#d02c58'], strawhat: ['#f3cf6a', '#d23c34', '#e0b050'], sprout: ['#6fd03c', '#3f9a34', '#8f5a33'], ramhorn: ['#f2dcb4', '#c98a4b', '#8f5a33'], bolthorn: ['#ffd02e', '#fffbe0', '#ffffff'], antler: ['#a8683c', '#fff0d2', '#6cc63c'], featherwing: ['#ffffff', '@3', '#ffffff'],
    collar: ['#d23c34', '#ffc23a', '#8f5a33'], scarf: ['#ff4b3a', '#ffe9c0', '#ffffff'], goggles: ['#c98f3c', '#37cbbb', '#5b3a2e'], rocketpack: ['#f2e2c4', '#e8483f', '#8f5a33'], brushtail: ['@1', '@2', '@3'] };
  const SWAP = { horn: ['horns', 'nubs'], wing: ['wings'], tail: ['tail'], hat: ['sprout', 'curl', 'aerial'], back: ['fin'], cans: ['pods'] };
  const F = (eye, mouth, iris, ink) => { const o = {}; if (eye) o.eye = eye; if (mouth) o.mouth = mouth; if (iris) o.iris = iris; if (ink) o.ink = ink; return o; };
  const FACES = {};

  /* ---------- glass and the bot's dark screen: small additions to the pet shader, only for pets that need them ---------- */
  const LIN = 'diffuseColor.rgb = pow( max( col, vec3( 0.0 ) ), vec3( 2.2 ) );', FACE_AT = 'vec2 f = vFace.xy, fx = dFdx( f )';
  function patch(pet, glass, screen) {
    const m = pet.material, old = m.onBeforeCompile, key = m.customProgramCacheKey, u = { cGlass: { value: glass } };
    if (glass > 0) m.transparent = true;                                                                    // depth is still written; the glass comes last in the index, so it blends over the pet inside
    m.onBeforeCompile = (s, r) => {
      old(s, r); Object.assign(s.uniforms, u); let f = s.fragmentShader; if (!f.includes(LIN) || !f.includes(FACE_AT)) return console.warn('pets-c.js: pets-material.js changed, glass and screen are off');
      if (screen) f = f.replace(FACE_AT, 'float scr = ( vPal < .5 ? 1.0 : 0.0 ) * ( 1.0 - smoothstep( .16, .24, k ) ); { vec2 q = vFace.xy; float gl = smoothstep( .012, .0, abs( abs( q.x * .8 + q.y - .66 ) - .055 ) - .030 * step( .0, q.x * .8 + q.y - .66 ) ); col = mix( col, mix( vec3( .035, .030, .10 ), vec3( .10, .13, .30 ), smoothstep( .56, .88, q.y ) ) + vec3( .05, .07, .12 ) * gl, scr ); }\n\t' + FACE_AT);
      if (glass > 0) f = 'uniform float cGlass; float petGl = 0.0, petHi = 0.0;\n' + f.replace(LIN, 'if ( abs( vPal - cGlass ) < .5 ) { petGl = smoothstep( .75, .95, w.g ); petHi = smoothstep( 1.0, 1.35, k ) * petGl; }\n\t' + LIN)
        .replace(/#include <opaque_fragment>/, '{ float gf = pow( 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ), 2.4 ); vec3 gc = mix( pow( pPal[ int( cGlass + .5 ) * 3 + 1 ], vec3( 2.2 ) ), vec3( .92, 1.0, 1.0 ), max( petHi, gf * .7 ) ); outgoingLight = mix( outgoingLight, gc * .95 + outgoingLight * .10, petGl ); diffuseColor.a = mix( 1.0, clamp( .10 + gf * .78 + petHi * .72, 0.0, .94 ), petGl ); }\n#include <opaque_fragment>');
      s.fragmentShader = f;
    };
    m.customProgramCacheKey = () => key() + (glass > 0 ? '-glass' : '') + (screen ? '-screen' : ''); m.needsUpdate = true;
  }

  /* ---------- fit: read the head and the middle of a body off its own mesh, once ---------- */
  const add0 = kit.add, make0 = kit.make, HEAD = 2; let measuring = false;
  function measure(name) {
    const B = kit.BODIES[name]; if (B.fitted) return; B.fitted = true; measuring = true; let p; try { p = make0({ body: name, parts: [], without: B.pieces.slice(), colors: ['#fff', '#fff', '#fff'] }); } catch (e) { measuring = false; B.fitted = false; return; } measuring = false;
    const g = p.mesh.geometry, P = g.attributes.position, I = g.attributes.skinIndex, W = g.attributes.skinWeight, FM = g.attributes.aFace, w = (i, b) => { let q = 0; for (let j = 0; j < 4; j++) if (I.getComponent(i, j) === b) q += W.getComponent(i, j); return q; };
    const lo = [9, 9, 9], hi = [-9, -9, -9], f = B.face, ex = f.eye[0], ey = f.eye[1], er = f.eye[2]; let ez = -9, mid = 0; const at = B.at;
    const hy = B.bones.head[1];
    for (let i = 0; i < P.count; i++) { const q = [P.getX(i), P.getY(i), P.getZ(i)]; if (w(i, HEAD) > .6) for (let j = 0; j < 3; j++) { lo[j] = Math.min(lo[j], q[j]); hi[j] = Math.max(hi[j], q[j]); } if (FM.getX(i) && Math.hypot(Math.abs(q[0]) - ex, q[1] - ey) < er * 1.15) ez = Math.max(ez, q[2]); }
    const c = [0, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2], h = [(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2], id = [0, 0, 0, 1], by = B.bones.body[1] * .4 + hy * .6; let br = 0;
    for (let i = 0; i < P.count; i++) if (Math.abs(P.getY(i) - by) < .09 && w(i, 7) + w(i, 8) + w(i, 3) + w(i, 4) + w(i, 5) + w(i, 6) < .4) br = Math.max(br, Math.abs(P.getX(i)));
    const set = (k, v) => { if (!at[k]) at[k] = v; }, R = Math.max(h[0], h[2], h[1]) * 1.16 / .40; void mid;
    set('globe', [c, id, [Math.max(h[0] * 1.17 / .4, R * .92), Math.max(h[1] * 1.17 / .4, R * .9), Math.max(h[2] * 1.17 / .4, R * .92)]]);
    set('cans', [[0, c[1], c[2] - h[2] * .08], id, [h[0] / .30, h[1] / .272, (h[0] + h[1]) / .56]]);
    set('eyes', [[0, ey + er * .08, ez + .006], id, [ex / .142, er / .078, (ex / .142 + er / .078) / 2]]);
    set('body', [[0, by, B.bones.body[2] * .5 + .02], id, [br / .375, br / .375, br / .375]]);
    p.dispose(); return { lo, hi, ez, by, br };
  }
  function add(o) {
    const r = add0(o); let mine = false; o.gltf.scene.traverse(q => { if (/^body_fish/.test(q.name)) mine = true; });
    if (mine) { Object.assign(kit.BODIES, BODIES); Object.assign(kit.PARTS, PARTS); }
    for (const b in FIT) if (kit.BODIES[b]) for (const k in FIT[b]) kit.BODIES[b].at[k] = FIT[b][k]; return r;
  }
  const own = (c, o) => c.map(x => /^@/.test(x) ? (o.colors || [])[+x[1] - 1] || '#ffffff' : x);
  function make(a) {
    const o = {}, B = kit.BODIES[a.body]; for (const k in a) if (a[k] !== undefined) o[k] = a[k]; if (!B) return make0(o);
    let parts = (o.parts || []).slice(), pc = o.partColors && (Array.isArray(o.partColors[0]) ? o.partColors.slice() : parts.map(() => o.partColors)); if (pc) while (pc.length < parts.length) pc.push(pc[pc.length - 1]);
    if (parts.some(q => kit.PARTS[q] && !B.at[kit.PARTS[q].at])) measure(o.body);
    if (!pc) pc = parts.map(q => own(PART_COLORS[q] || kit.PART_COLORS[q] || ['#ffb81c', '#fff0d2', '#b23a34'], o));
    const g = parts.indexOf('bubble'); if (g >= 0 && g < parts.length - 1) { parts.push(parts.splice(g, 1)[0]); pc.push(pc.splice(g, 1)[0]); }                    // the glass must be drawn last
    if (!o.without) { const out = new Set(); parts.forEach(q => { const d = kit.PARTS[q]; d && (SWAP[d.at] || []).forEach(x => out.add(x)); if (/^(bubble)$/.test(q)) SWAP.hat.forEach(x => out.add(x)); }); o.without = B.pieces.filter(q => out.has(q)); }
    o.parts = parts; if (parts.length) o.partColors = pc; const pet = make0(o), glass = kit.PARTS.bubble && parts.includes('bubble') ? Math.min(parts.length - 1, 3) + 1 : 0; if (glass || (B.mat && B.mat.screen)) patch(pet, glass, B.mat && B.mat.screen); return pet;
  }
  kit.add = kit.init = add; kit.make = make; kit.measure = measure; kit.PART_COLORS = Object.assign(kit.PART_COLORS || {}, PART_COLORS); kit.FACES = Object.assign(kit.FACES || {}, FACES);
})();
