/* assets.js - loads GLB + WebP sets and hands out ready-to-use props.  window.EGG.assets

   SETS                      set name -> { map, face, mat }. Add a line here when a new art set ships.
   load(names, onProgress)   -> Promise<{ loaded, missing }>. onProgress(0..1, setName). A missing file is NOT an error: its props are simply absent.
   has(name) / first(a, b…)  is there a top-level node with this name (in any loaded set)? / first existing name or null
   names(set)                top-level node names of a set
   prop(name)                a fresh clone (Group) with the set's material on it. Moving parts are children called `<prop>__<part>`. null if absent
   part(group, 'blades')     finds `<prop>__blades` inside a prop, or null
   geo(name, opts)           one merged float BufferGeometry in prop space, for instancing. opts.skip = regexp of child names to leave out
   merge(list)               [{ geo, matrix, tint }] -> one BufferGeometry (static batching); tint (THREE.Color) becomes a vertex colour
   mat(set)                  the shared toyMaterial of a set; matVariant(set, opts, key) a cached variant (bend, sway, vertexColors…)
   hero()                    { root, clips, height } freshly skinned clone, faces +Z, or null
   recolour(H, {skin,hair})  repaints one hero (H from hero()); hex colours
   clips(set)                AnimationClips of a set
   warm(renderer)            uploads all atlases during loading, so nothing hitches on first view
   Contract: faces +Z, stands on y = 0, 1 unit = 1 game unit, one atlas per set. */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE;
  const SETS = {
    hero: { map: 'hero.webp', face: ['hero_face.webp', 'face.webp'], mat: { gloss: .28, rimAmt: .5, hueable: true } },
    farm: { map: 'farm.webp', mat: { gloss: .12, rimAmt: .2, sssAmt: .14 } },
    farm2: { map: 'farm2.webp', mat: { gloss: .06, rimAmt: .14, sssAmt: .1 } },
    launch: { map: 'launch.webp', mat: { gloss: .18, rimAmt: .24, sssAmt: .14 } },
    launch2: { map: 'launch2.webp', mat: { gloss: .18, rimAmt: .22, sssAmt: .14 } },
    shops: { map: 'shops.webp', mat: { gloss: .16, rimAmt: .22, sssAmt: .14 } },
    bars1: { map: 'bars1.webp', mat: { gloss: .3, rimAmt: .42 } },
    bars2: { map: 'bars2.webp', mat: { gloss: .3, rimAmt: .45 } },
    pets: { map: 'pets.webp', mat: { gloss: .6, rimAmt: .4, sss: '#ff4fa0' } },
    sky: { map: 'sky.webp', mat: { gloss: .25, rimAmt: .4 } }
  };
  const HERO_HEIGHT = 5.2;                                  // game units, without the helmet tuft
  const BASE = 'assets/', store = {}, index = {}, mats = {}, texs = {};
  let gl = null;
  const loader = () => gl || (gl = new THREEX.GLTFLoader());
  async function tex(url) { const t = await new T.TextureLoader().loadAsync(BASE + url); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; texs[url] = t; return t; }
  async function texAny(list) { for (const u of [].concat(list || [])) { if (texs[u]) return texs[u]; try { return await tex(u); } catch (e) { /* try the next name */ } } return null; }
  const kind = m => /face|eye/i.test(m && m.name || '') ? 'face' : /glow|lamp|light/i.test(m && m.name || '') ? 'glow' : 'atlas';

  function dress(root, set) {
    root.traverse(o => {
      if (!o.isMesh) return; const k = kind(o.userData.srcMat || (o.userData.srcMat = { name: o.material && o.material.name }));
      o.material = k === 'face' && store[set].face ? store[set].faceMat : k === 'glow' ? matVariant(set, { gloss: 0 }, 'glow') : mat(set);
      if (k === 'glow') o.material.userData.u.uGlow.value = .55;
      o.castShadow = k !== 'face'; o.receiveShadow = true; if (k === 'face') o.renderOrder = 2;
    });
    return root;
  }
  function mat(set) { return mats[set] || (mats[set] = toyMaterial(Object.assign({ map: store[set] && store[set].map }, SETS[set].mat))); }
  function matVariant(set, opts, key) { const k = set + ':' + (key || JSON.stringify(opts)); return mats[k] || (mats[k] = toyMaterial(Object.assign({ map: store[set] && store[set].map }, SETS[set].mat, opts))); }

  async function loadSet(name) {
    if (store[name]) return store[name].ok; const d = SETS[name]; if (!d) return false;
    const [g, map, face] = await Promise.all([loader().loadAsync(BASE + name + '.glb').catch(() => null), texAny(d.map), d.face ? texAny(d.face) : null]);
    if (!g || !map) { return false; }
    const s = store[name] = { ok: true, gltf: g, map, face, faceMat: null };
    if (face) { face.repeat.set(1 / 4, 1 / 2); s.faceMat = toyMaterial({ map: face, transparent: true, depthWrite: false, gloss: .1, rimAmt: 0 }); }
    g.scene.updateMatrixWorld(true);
    // a set may wrap everything in one parent; props are the first level that holds more than one child, or the scene's own children
    let top = g.scene; while (top.children.length === 1 && !top.children[0].isMesh && top.children[0].children.length > 1 && !/__|rig|hero/i.test(top.children[0].name) && top.children[0].children.every(c => c.children.length || c.isMesh) && top.children[0].children.some(c => /^[a-z]+_?/i.test(c.name) && c.name)) top = top.children[0];
    s.top = top; if (name !== 'hero') top.children.forEach(c => { if (c.name) index[clean(c.name)] = { set: name, node: c }; });
    return true;
  }
  const clean = n => String(n).toLowerCase().replace(/\.?\d{3}$/, '');       // Blender adds .001 to a repeated name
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
    if (face) { face.needsUpdate = true; faceMat = toyMaterial({ map: face, transparent: true, depthWrite: false, gloss: .1, rimAmt: 0 }); c.traverse(o => { if (o.isMesh && o.material === s.faceMat) o.material = faceMat; }); }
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
  EGG.assets = { SETS, HERO_HEIGHT, load, has, first, names, prop, part, parts, geo, merge, meshes, mat, matVariant, hero, recolour, clips, warm, texture: u => texs[u] || null, store };
})();
