/* assets.js - loads GLB + WebP sets and hands out ready-to-use props.  window.EGG.assets

   SETS                      set name -> { map, face, mat }. Add a line here when a new art set ships.
   load(names, onProgress)   -> Promise<{ loaded, missing }>. onProgress(0..1, setName). A missing file is NOT an error: its props are simply absent.
                             names default to every set; PARK_SETS is the short list the park needs before play can start
   loadPets(names)           pets_a (then b, c) into EGG.petKit with their face sheet -> Promise<bool>. Safe to call twice; petsReady says whether kit.make works. PET_SETS lists the files
   has(name) / first(a, b…)  is there a top-level node with this name (in any loaded set)? / first existing name or null
   names(set)                top-level node names of a set
   prop(name)                a fresh clone (Group) with the set's material on it. Moving parts are children called `<prop>__<part>`. null if absent
   part(group, 'blades')     finds `<prop>__blades` inside a prop, or null
   geo(name, opts)           one merged float BufferGeometry in prop space, for instancing. opts.skip = regexp of child names to leave out
   merge(list)               [{ geo, matrix, tint }] -> one BufferGeometry (static batching); tint (THREE.Color) becomes a vertex colour
   mat(set)                  the shared toyMaterial of a set; matVariant(set, opts, key) a cached variant (bend, sway, vertexColors…)
   egg(look, node, tint)     an egg in one of EGG_LOOKS (number = egg title in EGG.data, or name). node: 'egg' (default) egg_top egg_bottom egg_crack_1..3 egg_horns shellbit_a …; tint for dragon eggs
   eggLook(group, look, tint)   changes the look of an egg that is already there
   hero()                    { root, clips, height } freshly skinned clone, faces +Z, or null
   recolour(H, {skin,hair})  repaints one hero (H from hero()); hex colours
   clips(set)                AnimationClips of a set
   warm(renderer)            uploads all atlases during loading, so nothing hitches on first view
   Contract: faces +Z, stands on y = 0, 1 unit = 1 game unit, one atlas per set. */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE;
  /* City atlases carry their shine in the alpha (1 - shine / 2): glass, lit rooms and lamps keep their colour in the shade and catch the sky. By the city artist */
  const GLASS = { key: 'win', frag: `{ float w = saturate( ( 1.0 - sampledDiffuseColor.a ) * 2.0 ); vec3 V0 = normalize( vViewPosition ), N0 = normalize( vNormal ), r = ( vec4( reflect( -V0, N0 ), 0.0 ) * viewMatrix ).xyz;
	float f = pow( 1.0 - saturate( dot( N0, V0 ) ), 3.0 ), q = fract( r.y * 1.25 + ( r.x + r.z ) * 0.6 ), b = smoothstep( 0.0, 0.03, q ) * smoothstep( 0.20, 0.17, q ) + 0.6 * smoothstep( 0.25, 0.27, q ) * smoothstep( 0.32, 0.30, q );
	totalEmissiveRadiance += w * ( diffuseColor.rgb * 0.80 + vec3( 0.16, 0.42, 0.62 ) * ( 0.75 * f + 0.20 * b ) ); diffuseColor.rgb *= 1.0 - 0.62 * w; }` };
  const SETS = {
    hero: { map: 'hero.webp', face: ['hero_face.webp', 'face.webp'], mat: { gloss: .28, rimAmt: .4, hueable: true, fill: .14 } },
    city1: { map: 'city1.webp', mat: { gloss: .32, rimAmt: .12, sssAmt: .05, fill: .42, shade: '#8fb4ff', shadeAmt: .3, vertexColors: true, ...GLASS } },
    city2: { map: 'city2.webp', mat: { gloss: .16, rimAmt: .12, sssAmt: .1, fill: .36, shade: '#a8c0ff', shadeAmt: .32, vertexColors: true, ...GLASS } },
    park1: { map: 'park1.webp', mat: { gloss: .3, rimAmt: .2, sssAmt: .12, shade: '#ffa85c', shadeAmt: .3 } },
    park2: { map: 'park2.webp', eggs: 'park2_eggs.webp', mat: { gloss: .34, rimAmt: .24, sssAmt: .12, shade: '#ffa85c', shadeAmt: .3 } },
    bars1: { map: 'bars1.webp', mat: { gloss: .3, rimAmt: .36, finish: true } },
    bars2: { map: 'bars2.webp', mat: { gloss: .3, rimAmt: .4, finish: true } },
    dragons: { map: 'dragons.webp', mat: { gloss: .4, rimAmt: .4 } },
    sky1: { map: 'sky1.webp', mat: { gloss: .3, rimAmt: .3 } }, sky2: { map: 'sky2.webp', mat: { gloss: .3, rimAmt: .3 } }, sky3: { map: 'sky3.webp', mat: { gloss: .3, rimAmt: .3 } }
  };
  /* The egg has a sheet of its own, 3 x 4 cells, one per look. The first ten follow EGG.data's egg titles, then a rainbow egg and the scaled dragon egg */
  const EGG_LOOKS = ['basic', 'lucky', 'extra', 'mega', 'super', 'ultra', 'epic', 'legendary', 'mythic', 'cosmic', 'rainbow', 'scale'], EGG_SHEET = [3, 4], EGG_MAT = { gloss: .55, rimAmt: .5, sssAmt: .1, fill: .12 };
  const PARK_SETS = ['hero', 'city1', 'city2', 'park1', 'park2', 'bars1'];   // what the park needs before play can start; the rest may follow with a second load()
  const PET_SETS = ['pets_a', 'pets_b', 'pets_c'];
  const HERO_HEIGHT = 5.2;                                  // game units, without the helmet tuft
  const BASE = 'assets/', store = {}, index = {}, mats = {}, texs = {};
  let gl = null;
  const loader = () => gl || (gl = new THREEX.GLTFLoader());
  async function tex(url) { const t = await new T.TextureLoader().loadAsync(BASE + url); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; texs[url] = t; return t; }
  /* a picture that nobody needs at once (the 400 kB sheet of egg looks): a plain cream one now, the real one when more() is called */
  const lazy = []; function later(u) { if (texs[u]) return texs[u]; const c = document.createElement('canvas'); c.width = c.height = 8; const x = c.getContext('2d'); x.fillStyle = '#f6ead2'; x.fillRect(0, 0, 8, 8); const t = texs[u] = new T.CanvasTexture(c); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; lazy.push([u, t]); return t; }
  const more = () => Promise.all(lazy.splice(0).map(async ([u, t]) => { try { const q = await new T.TextureLoader().loadAsync(BASE + u); t.dispose(); t.image = q.image; t.needsUpdate = true; } catch (e) { lazy.push([u, t]); } }));
  async function texAny(list) { for (const u of [].concat(list || [])) { if (texs[u]) return texs[u]; try { return await tex(u); } catch (e) { /* try the next name */ } } return null; }
  const kind = m => /^egg/i.test(m && m.name || '') ? 'egg' : /face|eye/i.test(m && m.name || '') ? 'face' : /glow|lamp|light/i.test(m && m.name || '') ? 'glow' : 'atlas';

  function dress(root, set) {
    root.traverse(o => {
      if (!o.isMesh) return; const k = kind(o.userData.srcMat || (o.userData.srcMat = { name: o.material && o.material.name }));
      o.material = k === 'egg' && store[set].eggs ? eggMat(0) : k === 'face' && store[set].face ? store[set].faceMat : k === 'glow' ? matVariant(set, { gloss: 0 }, 'glow') : mat(set);
      if (k === 'glow') o.material.userData.u.uGlow.value = .55;
      o.castShadow = k !== 'face'; o.receiveShadow = true; if (k === 'face') o.renderOrder = 2;
    });
    return root;
  }
  function eggMat(look, tint) {
    const i = Math.max(0, typeof look === 'string' ? EGG_LOOKS.indexOf(look) : look | 0) % EGG_LOOKS.length, k = 'egg:' + i + (tint || ''); if (mats[k]) return mats[k]; const sheet = texs[SETS.park2.eggs]; if (!sheet) return mat('park2');
    const t = sheet.clone(); t.offset.set((i % EGG_SHEET[0]) / EGG_SHEET[0], Math.floor(i / EGG_SHEET[0]) / EGG_SHEET[1]); t.needsUpdate = true; return mats[k] = toyMaterial(Object.assign({ map: t, color: tint }, EGG_MAT));
  }
  /* any egg part, or a group of them: switch the look at any time (one material per look, shared). tint: a colour laid over the look, for the dragons' scaled eggs */
  function eggLook(g, look, tint) { const m = eggMat(look, tint); g && g.traverse(o => { if (o.isMesh && kind(o.userData.srcMat) === 'egg') o.material = m; }); return g; }
  const egg = (look, node, tint) => { const g = prop(node || 'egg'); return g ? eggLook(g, look, tint) : null; };
  function mat(set) { return mats[set] || (mats[set] = toyMaterial(Object.assign({ map: store[set] && store[set].map }, SETS[set].mat))); }
  function matVariant(set, opts, key) { const k = set + ':' + (key || JSON.stringify(opts)); return mats[k] || (mats[k] = toyMaterial(Object.assign({ map: store[set] && store[set].map }, SETS[set].mat, opts))); }

  async function loadSet(name) {
    if (store[name]) return store[name].ok; const d = SETS[name]; if (!d) return false;
    const [g, map, face, eggs] = await Promise.all([loader().loadAsync(BASE + name + '.glb').catch(() => null), texAny(d.map), d.face ? texAny(d.face) : null, d.eggs ? later(d.eggs) : null]);
    if (!g || !map) { return false; }
    const s = store[name] = { ok: true, gltf: g, map, face, eggs, faceMat: null };
    if (face) { face.repeat.set(1 / 4, 1 / 2); s.faceMat = toyMaterial({ map: face, transparent: true, depthWrite: false, gloss: .1, rimAmt: 0, fill: .14 }); }
    g.scene.updateMatrixWorld(true);
    // a set may wrap everything in one parent; props are the first level that holds more than one child, or the scene's own children
    let top = g.scene; while (top.children.length === 1 && !top.children[0].isMesh && top.children[0].children.length > 1 && !/__|rig|hero/i.test(top.children[0].name) && top.children[0].children.every(c => c.children.length || c.isMesh) && top.children[0].children.some(c => /^[a-z]+_?/i.test(c.name) && c.name)) top = top.children[0];
    s.top = top; if (name !== 'hero') top.children.forEach(c => { if (c.name) index[clean(c.name)] = { set: name, node: c }; });
    return true;
  }
  const clean = n => String(n).toLowerCase().replace(/\.?\d{3}$/, '');       // Blender adds .001 to a repeated name
  /* pets have their own material and builder (src/pets-material.js); here they only get their files */
  const petJobs = {}; let petFace = null;
  function loadPets(names) {
    const kit = EGG.petKit; if (!kit) return Promise.resolve(false); const raw = u => texs[u] ? Promise.resolve(texs[u]) : new T.TextureLoader().loadAsync(BASE + u).then(t => (texs[u] = t), () => null);
    return Promise.all((names || PET_SETS).map(n => petJobs[n] || (petJobs[n] = (async () => { const [g, atlas, face] = await Promise.all([loader().loadAsync(BASE + n + '.glb').catch(() => null), raw(n + '.webp'), petFace || (petFace = raw('pets_face.webp'))]); if (!g || !atlas || !face) return false; kit.add({ gltf: g, atlas, face: EGG.assets.petsReady ? undefined : face }); EGG.assets.petsReady = true; return true; })()))).then(L => L.some(Boolean));
  }
  async function load(names, onProgress) {
    names = names || Object.keys(SETS); let done = 0; const loaded = [], missing = [];
    await Promise.all(names.map(async n => { (await loadSet(n) ? loaded : missing).push(n); done++; onProgress && onProgress(done / names.length, n); }));
    return { loaded, missing };
  }
  const has = n => !!index[clean(n)];
  const first = (...a) => { for (const n of a.flat()) if (n && has(n)) return clean(n); return null; };
  const names = set => Object.keys(index).filter(k => !set || index[k].set === set);

  function prop(name) {
    const e = index[clean(name)]; if (!e) return null; const g = new T.Group(), c = e.node.clone(true); g.name = clean(name);
    c.position.set(0, 0, 0); g.add(c); g.userData.set = e.set; return dress(g, e.set);
  }
  function part(g, p) { let r = null; const re = new RegExp('__' + p + '(\\.?\\d{3})?$', 'i'); g && g.traverse(o => { if (!r && re.test(o.name)) r = o; }); return r; }
  function parts(g, p) { const r = [], re = new RegExp('__' + p, 'i'); g && g.traverse(o => { if (re.test(o.name) && !(o.parent && re.test(o.parent.name))) r.push(o); }); return r; }

  /* any mesh list -> one float geometry. Quantised attributes become plain floats so they can share a buffer. */
  function merge(list) {
    let nv = 0, ni = 0; for (const l of list) { nv += l.geo.attributes.position.count; ni += l.geo.index ? l.geo.index.count : l.geo.attributes.position.count; }
    const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), U = new Float32Array(nv * 2), tinted = list.some(l => l.tint || l.geo.attributes.color), C = tinted ? new Float32Array(nv * 3) : null, I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
    const v = new T.Vector3(), nm = new T.Matrix3(); let o = 0, k = 0;
    for (const l of list) {
      const a = l.geo.attributes, p = a.position, n = a.normal, u = a.uv, c = a.color, m = l.matrix || new T.Matrix4(), flip = m.determinant() < 0; nm.getNormalMatrix(m);
      for (let i = 0; i < p.count; i++) {
        v.fromBufferAttribute(p, i).applyMatrix4(m).toArray(P, (o + i) * 3);
        if (n) v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray(N, (o + i) * 3);
        if (u) { U[(o + i) * 2] = u.getX(i); U[(o + i) * 2 + 1] = u.getY(i); }
        if (C) { const q = (o + i) * 3, t = l.tint; C[q] = (c ? c.getX(i) : 1) * (t ? t.r : 1); C[q + 1] = (c ? c.getY(i) : 1) * (t ? t.g : 1); C[q + 2] = (c ? c.getZ(i) : 1) * (t ? t.b : 1); }
      }
      const cnt = l.geo.index ? l.geo.index.count : p.count, at = j => l.geo.index ? l.geo.index.getX(j) : j;
      for (let j = 0; j < cnt; j += 3) { I[k++] = o + at(j); I[k++] = o + at(j + (flip ? 2 : 1)); I[k++] = o + at(j + (flip ? 1 : 2)); }
      o += p.count;
    }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(N, 3)); g.setAttribute('uv', new T.BufferAttribute(U, 2)); if (C) g.setAttribute('color', new T.BufferAttribute(C, 3)); g.setIndex(new T.BufferAttribute(I, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); return g;
  }
  function meshes(root, skip, base) {           // -> merge() list, matrices relative to `base` (default: root)
    const out = [], inv = new T.Matrix4(); (base || root).updateWorldMatrix(true, true); inv.copy((base || root).matrixWorld).invert();
    (function walk(o) { if (skip && o !== root && skip.test(o.name)) return; if (o.isMesh) out.push({ geo: o.geometry, matrix: new T.Matrix4().multiplyMatrices(inv, o.matrixWorld), mesh: o }); o.children.forEach(walk); })(root); return out;
  }
  function geo(name, opts) { const g = prop(name); if (!g) return null; const l = meshes(g, opts && opts.skip); return l.length ? merge(l) : null; }

  function hero() {
    const s = store.hero; if (!s) return null; const c = THREEX.cloneSkinned(s.gltf.scene); dress(c, 'hero'); c.updateMatrixWorld(true);
    c.traverse(o => { if (o.isSkinnedMesh) { o.frustumCulled = false; o.receiveShadow = false; } });   // the held bar must never darken the face
    const face = s.face ? s.face.clone() : null; let faceMat = null;        // every hero has its own expression
    if (face) { face.needsUpdate = true; faceMat = toyMaterial({ map: face, transparent: true, depthWrite: false, gloss: .1, rimAmt: 0, fill: .14 }); c.traverse(o => { if (o.isMesh && o.material === s.faceMat) o.material = faceMat; }); }
    if (s.raw === undefined) { // bind-pose height up to the top of the head: the head bone's skin without the tuft would need art data, so the art may override it with scene.userData.height
      let hi = 0; const v = new T.Vector3(); c.traverse(o => { if (!o.isSkinnedMesh || o.material === faceMat) return; const p = o.geometry.attributes.position; for (let i = 0; i < p.count; i += 3) { v.fromBufferAttribute(p, i); o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld); if (v.y > hi) hi = v.y; } }); s.raw = hi; }
    const raw = (s.gltf.scene.userData && s.gltf.scene.userData.height) || s.raw, k = raw > 3.6 ? 1 : HERO_HEIGHT / raw;
    return { root: c, clips: s.gltf.animations, scale: k, height: raw * k, face, faceMat };
  }
  /* Skin and hair: the atlas alpha marks the texels (250 skin, 240 hair). Paints a private copy of the atlas for one hero. */
  const BASE_SKIN = [255, 196, 150], BASE_HAIR = [138, 67, 38];
  function recolour(H, o) {
    const s = store.hero; if (!H || !s || !o) return; const im = s.map.image; if (!s.px) { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); s.px = x.getImageData(0, 0, c.width, c.height); }
    const src = s.px.data, out = new ImageData(im.width, im.height), d = out.data, ratio = (c, b) => { const v = new T.Color(c), r = [0, 1, 2].map(i => parseInt(v.getHexString().substr(i * 2, 2), 16) / b[i]); return r; }, S = o.skin ? ratio(o.skin, BASE_SKIN) : null, R = o.hair ? ratio(o.hair, BASE_HAIR) : null;
    for (let i = 0; i < src.length; i += 4) { const a = src[i + 3], k = a > 245 && a < 253 ? S : a > 234 && a < 246 ? R : null; if (k) { d[i] = Math.min(255, src[i] * k[0]); d[i + 1] = Math.min(255, src[i + 1] * k[1]); d[i + 2] = Math.min(255, src[i + 2] * k[2]); } else { d[i] = src[i]; d[i + 1] = src[i + 1]; d[i + 2] = src[i + 2]; } d[i + 3] = 255; }
    const c = H.canvas || (H.canvas = document.createElement('canvas')); c.width = im.width; c.height = im.height; c.getContext('2d').putImageData(out, 0, 0);
    if (!H.map) { H.map = new T.CanvasTexture(c); H.map.flipY = false; H.map.colorSpace = T.SRGBColorSpace; H.map.anisotropy = 4; const m = toyMaterial(Object.assign({}, SETS.hero.mat, { map: H.map })); H.root.traverse(q => { if (q.isMesh && q.material === mat('hero')) q.material = m; }); } H.map.needsUpdate = true;
  }
  const clips = set => store[set] ? store[set].gltf.animations : [];
  function warm(renderer) { Object.values(texs).forEach(t => renderer.initTexture(t)); }
  EGG.assets = { more, SETS, PARK_SETS, PET_SETS, HERO_HEIGHT, petsReady: false, load, loadPets, has, first, names, prop, part, parts, geo, merge, meshes, mat, matVariant, egg, eggLook, EGG_LOOKS, hero, recolour, clips, warm, texture: u => texs[u] || null, store };
})();
