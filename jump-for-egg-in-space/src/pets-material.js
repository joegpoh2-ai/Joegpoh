/* pets-material.js - one shader and one builder for every pet. Classic script; needs THREE (r159) and toy-material.js. Adds EGG.petKit.

   const kit = EGG.petKit;
   kit.init({ gltf, atlas, face });                      // assets/pets_a.glb (THREEX.GLTFLoader), assets/pets_a.webp, assets/pets_face.webp (TextureLoader). More sets: kit.add({ gltf, atlas })
   const pet = kit.make({ body: 'pup', colors: ['#c98a4b', '#fff0d2', '#5b3a2e'], eye: 'glossy', mouth: 'smile', iris: '#3aa0ff',
                          parts: ['collar', 'strawhat'], partColors: [['#b23a34', '#ffb81c', '#8f5a33'], ['#f0c860', '#b23a34', '#e0b050']], without: ['ears'], scale: 2.4, golden: false });
   // partColors: one list of 3 for every part, or one list per part (4 palettes at most)
   scene.add(pet.mesh);                                  // ONE draw call, skinned on root, body, head, earL, earR, tail1, tail2, limbL, limbR (+ wingL, wingR when it wears wings)
   pet.mixer.clipAction(kit.clip('idle')).play(); pet.mixer.update(dt); pet.flap(time);      // walk clip for this body: kit.BODIES[pet.body].walk
   pet.setFace('joy', 'open'); pet.setFace(); pet.wink(); pet.look(x, y); pet.setColors([...], [...]); pet.dispose();

   Atlas: R, G, B = share of colour 1, 2, 3 times painted light (0.70 = the colour itself). Load both pictures as data (init does it): flipY off, no colour space. */
(function () {
  const T = window.THREE, EGG = window.EGG = window.EGG || {};
  const EYES = ['glossy', 'tall', 'bead', 'sleepy', 'fierce', 'googly', 'slit', 'star', 'blink', 'joy', 'squeeze', 'dizzy', 'heart', 'wow', 'sad', 'glow'];
  const MOUTHS = ['smile', 'cat', 'open', 'buck', 'oh', 'fang', 'jagged', 'wobble', 'blep', 'flat', 'chew', 'cheer', 'sad', 'grin', 'none', 'smirk'];
  const GLINT = { glossy: 1, tall: 1, bead: .8, sleepy: .8, fierce: .8, googly: .55, slit: .8, star: .7, wow: .85, sad: 1, heart: .6 };
  // written by art/blender/petkit.py, do not edit by hand
  /*TABLES*/
  const BODIES = {
    pup: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.24,-0.1],"head":[0.0,0.46,0.1],"earL":[0.225,0.85,0.16],"earR":[-0.185,0.87,0.15],"tail1":[0.0,0.37,-0.3],"tail2":[0.0,0.5,-0.41],"limbL":[0.12,0.22,-0.03],"limbR":[-0.12,0.22,-0.03]},"face":{"eye":[0.142,0.65,0.086],"mouth":[0.462,0.078],"cheek":[0.245,0.535,0.05]},"front":0.3131,"walk":"trot","mat":{"gloss":0.14,"blushAmt":0.5},"pieces":["ears","tail"],"at":{"hat":[[0.02,0.915,0.18],[0.0523,0.0,-0.0,0.9986],[1.08,1.08,1.08]],"horn":[[0.09,0.88,0.285],[0.0872,0.0,-0.0,0.9962],[1.0,1.0,1.0]],"brow":[[0.0,0.815,0.205],[-0.0698,0.0,-0.0,0.9976],[1.24,1.1,1.12]],"neck":[[0.0,0.42,0.15],[0.2079,0.0,-0.0,0.9781],[1.14,1.1,1.08]],"back":[[0.0,0.425,-0.05],[0.6428,0.0,-0.0,0.766],[1.15,1.15,1.15]],"wing":[[0.115,0.415,-0.02],[0.0,0.0,-0.0,1.0],[0.95,0.95,0.95]],"tail":[[0.0,0.345,-0.3],[0.0,0.0,-0.0,1.0],[0.95,0.95,0.95]]},"tris":2017},
    hopper: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.1,-0.05],"head":[0.0,0.42,-0.0],"earL":[0.095,0.8,-0.02],"earR":[-0.095,0.8,-0.02],"tail1":[0.0,0.17,-0.26],"tail2":[0.0,0.19,-0.34],"limbL":[0.17,0.08,-0.06],"limbR":[-0.17,0.08,-0.06]},"face":{"eye":[0.142,0.645,0.082],"mouth":[0.503,0.076],"cheek":[0.215,0.525,0.05]},"front":0.1284,"walk":"hop","mat":{"gloss":0.12,"blushAmt":0.45},"pieces":["ears","tail"],"at":{"hat":[[0.0,0.868,0.09],[0.0523,0.0,-0.0,0.9986],[0.9,0.9,0.9]],"horn":[[0.062,0.835,0.15],[0.1562,-0.0082,-0.0517,0.9863],[0.78,0.78,0.78]],"brow":[[0.0,0.77,0.07],[-0.0523,0.0,-0.0,0.9986],[0.98,0.95,0.95]],"neck":[[0.0,0.415,0.045],[0.0872,0.0,-0.0,0.9962],[1.3,1.05,1.3]],"back":[[0.0,0.38,-0.24],[-0.1219,0.0,-0.0,0.9925],[0.9,0.9,0.9]],"wing":[[0.105,0.38,-0.19],[0.0,0.0,-0.0,1.0],[0.95,0.95,0.95]],"tail":[[0.0,0.13,-0.265],[0.0,0.0,-0.0,1.0],[0.9,0.9,0.9]]},"tris":2068},
    drake: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.18,-0.06],"head":[0.0,0.48,-0.0],"earL":[0.095,0.43,-0.175],"earR":[-0.095,0.43,-0.175],"tail1":[0.0,0.18,-0.22],"tail2":[0.05,0.15,-0.47],"limbL":[0.14,0.13,-0.02],"limbR":[-0.14,0.13,-0.02]},"face":{"eye":[0.142,0.8,0.09],"mouth":[0.59,0.125],"cheek":[0.2,0.66,0.0]},"front":0.1617,"walk":"walk","mat":{"gloss":0.3,"blushAmt":0},"pieces":["horns","wings"],"at":{"hat":[[0.0,0.85,-0.005],[-0.0523,0.0,-0.0,0.9986],[0.92,0.92,0.92]],"horn":[[0.12,0.82,-0.045],[-0.1212,0.0127,-0.1037,0.9871],[1.0,1.0,1.0]],"brow":[[0.0,0.89,0.03],[-0.1392,0.0,-0.0,0.9903],[1.04,0.9,1.04]],"neck":[[0.0,0.465,-0.02],[0.0523,0.0,-0.0,0.9986],[1.05,0.95,1.05]],"back":[[0.0,0.4,-0.27],[-0.1219,0.0,-0.0,0.9925],[0.9,0.9,0.9]],"wing":[[0.09,0.42,-0.185],[0.0,0.0,-0.0,1.0],[1.0,1.0,1.0]],"tail":[[0.0,0.15,-0.3],[0.0,0.0,-0.0,1.0],[0.8,0.8,0.8]]},"tris":2575,"parent":{"earL":"body","earR":"body"}},
    owl: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.1,-0.02],"head":[0.0,0.44,-0.02],"earL":[0.105,0.8,0.13],"earR":[-0.105,0.8,0.13],"tail1":[0.0,0.17,-0.27],"tail2":[0.0,0.13,-0.36],"limbL":[0.3,0.5,-0.03],"limbR":[-0.3,0.5,-0.03]},"face":{"eye":[0.158,0.58,0.128],"mouth":[0.36,0.001],"cheek":[0.262,0.5,0.0]},"front":0.2004,"walk":"waddle","mat":{"gloss":0.1,"blushAmt":0},"pieces":["ears","tail"],"at":{"hat":[[0.0,0.835,0.005],[0.0262,0.0,-0.0,0.9997],[1.05,1.05,1.05]],"horn":[[0.13,0.795,0.04],[0.0,0.0,-0.1908,0.9816],[0.95,0.95,0.95]],"brow":[[0.0,0.775,0.02],[-0.0872,0.0,-0.0,0.9962],[1.12,1.0,1.14]],"neck":[[0.0,0.39,-0.015],[0.0349,0.0,-0.0,0.9994],[2.2,1.4,1.98]],"back":[[0.0,0.4,-0.31],[-0.0349,0.0,-0.0,0.9994],[0.95,0.95,0.95]],"wing":[[0.12,0.46,-0.26],[0.0,0.0,-0.0,1.0],[0.95,0.95,0.95]],"tail":[[0.0,0.16,-0.27],[0.0,0.0,-0.0,1.0],[0.9,0.9,0.9]]},"tris":2198,"parent":{"limbL":"body","limbR":"body"}},
    jelly: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.46,0.0],"head":[0.0,0.52,0.0],"earL":[0.3,0.475,-0.02],"earR":[-0.3,0.475,-0.02],"tail1":[0.0,0.4,-0.13],"tail2":[0.0,0.22,-0.19],"limbL":[0.12,0.41,0.08],"limbR":[-0.12,0.41,0.08]},"face":{"eye":[0.15,0.655,0.094],"mouth":[0.56,0.092],"cheek":[0.25,0.555,0.05]},"front":0.1539,"walk":"hover","mat":{"gloss":0.75,"jelly":0.5,"blushAmt":0.6},"pieces":["ribbons"],"at":{"hat":[[0.0,0.925,0.0],[0.0,0.0,-0.0,1.0],[1.0,1.0,1.0]],"horn":[[0.165,0.87,0.02],[0.0,0.0,-0.225,0.9744],[0.95,0.95,0.95]],"brow":[[0.0,0.8,0.0],[-0.0698,0.0,-0.0,0.9976],[1.24,1.0,1.28]],"neck":[[0.0,0.425,0.0],[0.0,0.0,-0.0,1.0],[2.15,1.2,2.08]],"back":[[0.0,0.6,-0.34],[0.0,0.0,-0.0,1.0],[0.9,0.9,0.9]],"wing":[[0.17,0.6,-0.28],[0.0,0.0,-0.0,1.0],[0.95,0.95,0.95]],"tail":[[0.0,0.4,-0.15],[0.0,0.0,-0.0,1.0],[0.8,0.8,0.8]]},"tris":2029,"parent":{"limbL":"body","limbR":"body","earL":"body","earR":"body"}},
    golem: {"bones":{"root":[0.0,0.0,0.0],"body":[0.0,0.2,-0.05],"head":[0.0,0.56,0.1],"earL":[0.02,0.98,0.03],"earR":[-0.02,0.98,0.03],"tail1":[0.0,0.22,-0.3],"tail2":[0.0,0.15,-0.44],"limbL":[0.33,0.62,-0.02],"limbR":[-0.33,0.62,-0.02]},"face":{"eye":[0.132,0.765,0.092],"mouth":[0.59,0.125],"cheek":[0.165,0.64,0.0]},"front":0.1778,"walk":"stomp","mat":{"gloss":0.0,"blushAmt":0},"pieces":["sprout","tail"],"at":{"hat":[[0.0,0.99,0.11],[0.0,0.0,-0.0,1.0],[1.0,1.0,1.0]],"horn":[[0.17,0.94,0.1],[0.0,0.0,-0.225,0.9744],[1.05,1.05,1.05]],"brow":[[0.0,0.86,0.11],[-0.0523,0.0,-0.0,0.9986],[1.18,1.0,1.2]],"neck":[[0.0,0.52,0.02],[0.1219,0.0,-0.0,0.9925],[1.82,1.15,1.65]],"back":[[0.0,0.46,-0.32],[-0.0349,0.0,-0.0,0.9994],[1.0,1.0,1.0]],"wing":[[0.14,0.56,-0.28],[0.0,0.0,-0.0,1.0],[1.05,1.05,1.05]],"tail":[[0.0,0.2,-0.3],[0.0,0.0,-0.0,1.0],[0.9,0.9,0.9]]},"tris":2227,"parent":{"limbL":"body","limbR":"body"}} }, PARTS = {
    shellhat: {"at":"hat","bone":"head","pair":false,"tris":260},
    crown: {"at":"hat","bone":"head","pair":false,"tris":450},
    strawhat: {"at":"hat","bone":"head","pair":false,"tris":514},
    sprout: {"at":"hat","bone":"head","pair":false,"tris":281},
    ramhorn: {"at":"horn","bone":"head","pair":true,"tris":756},
    bolthorn: {"at":"horn","bone":"head","pair":true,"tris":184},
    antler: {"at":"horn","bone":"head","pair":true,"tris":638},
    featherwing: {"at":"wing","bone":"wing","pair":true,"tris":712},
    collar: {"at":"neck","bone":"body","pair":false,"tris":466},
    scarf: {"at":"neck","bone":"body","pair":false,"tris":396},
    goggles: {"at":"brow","bone":"head","pair":false,"tris":399},
    rocketpack: {"at":"back","bone":"body","pair":false,"tris":548},
    brushtail: {"at":"tail","bone":"tail","pair":false,"tris":330} };
  /*END*/

  // ------------------------------------------------------------------ material
  const VERT_P = 'attribute float aPal; attribute float aFace; varying float vPal, vMask; varying vec4 vFace;\n';
  const FRAG_P = `uniform vec3 pPal[ 15 ]; uniform vec3 pInk, pIris, pTongue, pBlush, pShade; uniform vec4 pEye, pCells; uniform vec2 pLook, pCheek; uniform float pGlint, pBlushAmt, pJelly; uniform sampler2D pFace;
uniform float pFront; varying float vPal, vMask; varying vec4 vFace; float petGloss = 1.0;
vec4 petCell( vec2 p, float n, float eye, vec2 dx, vec2 dy ) {   // p in -1..1 inside one cell of the sheet
	vec2 c = vec2( mod( n, 4.0 ), floor( n / 4.0 ) ), h = eye > .5 ? vec2( .25, 1. / 6. ) : vec2( .25, 1. / 12. ); vec2 s = vec2( .5, -.5 ) * h;
	if ( max( abs( p.x ), abs( p.y ) ) > .985 ) return vec4( 0.0 );
	return textureGrad( pFace, ( c + .5 ) * h + vec2( 0.0, eye > .5 ? 0.0 : 2. / 3. ) + p * s, dx * s, dy * s );
}
vec3 petInk( vec4 t ) { return pInk * max( 0.0, 1.0 - t.r - t.g - t.b ) + pIris * t.r + vec3( 1.0, .985, .96 ) * t.g + pTongue * t.b; }
`;
  const FRAG_C = `{
	vec3 z = texture2D( map, vMapUv ).rgb; float s = max( z.r + z.g + z.b, 1e-3 ), k = s / 0.70; vec3 w = z / s;
	int pi = int( vPal + .5 ) * 3; vec3 a = pPal[ pi ], b = pPal[ pi + 1 ], c = pPal[ pi + 2 ];
	vec3 alb = a * w.r + b * w.g + c * w.b;
	vec3 deep = alb * alb * .66 + alb * pShade * .27;                                                   // shade = the same colour, richer and leaning violet, never grey
	vec3 col = mix( deep, alb, smoothstep( .12, 1.0, k ) ) * mix( .60, 1.0, smoothstep( 0.05, .5, k ) );
	col = mix( col, vec3( 1.0, .99, .95 ), clamp( ( k - 1.0 ) * .85, 0.0, .6 ) );
	vec2 f = vFace.xy, fx = dFdx( f ), fy = dFdy( f );
	if ( vMask > .5 && vFace.z > pFront && vFace.w > -.4 ) {
		float sd = f.x < 0.0 ? -1.0 : 1.0; vec2 m = vec2( sd, 1.0 );
		float ck = length( vec2( abs( f.x ) - pCheek.x, ( f.y - pCheek.y ) * 1.35 ) ) / max( pEye.w, 1e-4 ); col = mix( col, pBlush, pBlushAmt * ( 1.0 - smoothstep( .55, 1.05, ck ) ) * step( 1e-3, pEye.w ) );
		vec2 q = ( f - vec2( 0.0, pCells.w ) ) / pCells.z; vec4 t = petCell( q * vec2( 1.0, 2.0 ), pCells.y, 0.0, fx / pCells.z * vec2( 1.0, 2.0 ), fy / pCells.z * vec2( 1.0, 2.0 ) );
		float lit = mix( 1.0, clamp( k, .5, 1.1 ), .35 ); col = mix( col, petInk( t ) * lit, t.a );
		vec2 e = ( f - pEye.xy * m - pLook * pEye.z ) / pEye.z; float cell = sd > 0.0 ? floor( pCells.x / 32.0 ) : mod( pCells.x, 32.0 );      // left and right eye may differ (wink)
		t = petCell( e * m, cell, 1.0, fx * m / pEye.z, fy * m / pEye.z ); vec3 ec = petInk( t );
		float aa = length( fx + fy ) / pEye.z; vec2 g1 = ( e - vec2( .20, .36 ) ) / vec2( .22, .25 ), g2 = ( e - vec2( -.26, -.10 ) ) / vec2( .10, .11 );
		float gl = max( 1.0 - smoothstep( 1.0 - aa * 3.0, 1.0 + aa * 3.0, length( g1 ) / max( pGlint, .01 ) ), .9 * ( 1.0 - smoothstep( 1.0 - aa * 6.0, 1.0 + aa * 6.0, length( g2 ) / max( pGlint, .01 ) ) ) );
		if ( cell < 7.5 || cell > 11.5 ) ec = mix( ec, vec3( 1.0 ), gl * step( .02, pGlint ) );
		col = mix( col, ec * lit, t.a ); petGloss = mix( 1.0, 1.6, t.a );
	}
	diffuseColor.rgb = pow( max( col, vec3( 0.0 ) ), vec3( 2.2 ) );
}`;
  const JELLY = `{ float jf = 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ); vec3 jc = pow( pPal[ 1 ], vec3( 2.2 ) ); outgoingLight = mix( outgoingLight, outgoingLight * .7 + jc * .42, pJelly * smoothstep( .45, 1.0, jf ) ); outgoingLight += pJelly * diffuseColor.rgb * .20; }`;
  const srgb = (c, v) => { const h = new T.Color(c).getHex(T.SRGBColorSpace); return (v || new T.Vector3()).set((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255); };
  const GOLD = [['#ffbf1f', '#fff2b0', '#e8890c'], ['#fff2b0', '#ff9a1a', '#ffcf3a']];
  function material(o) {
    const m = window.toyMaterial({ map: o.atlas, sss: '#ff6a5a', sssAmt: .20, rim: '#a8dcff', rimAmt: o.jelly ? .22 : .34, gloss: o.golden ? 1.0 : o.gloss != null ? o.gloss : .42, wrap: .5 });
    const u = m.userData.p = { pPal: { value: Array.from({ length: 15 }, () => new T.Vector3()) }, pInk: { value: srgb(o.ink || '#2a1233') }, pIris: { value: srgb(o.iris || '#3aa8ff') }, pTongue: { value: srgb(o.tongue || '#ff6f86') }, pBlush: { value: srgb(o.blush || '#ff6f8e') }, pShade: { value: srgb(o.shade || '#6a3a9a') },
      pEye: { value: new T.Vector4() }, pCells: { value: new T.Vector4() }, pLook: { value: new T.Vector2() }, pCheek: { value: new T.Vector2() }, pGlint: { value: 1 }, pFront: { value: o.front || 0 }, pBlushAmt: { value: o.blushAmt != null ? o.blushAmt : .55 }, pJelly: { value: o.jelly || 0 }, pFace: { value: o.face } };
    const toy = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      toy(s, r); Object.assign(s.uniforms, u);
      s.vertexShader = VERT_P + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vPal = aPal; vFace = vec4( position, normal.z ); vMask = aFace;');
      s.fragmentShader = FRAG_P + s.fragmentShader.replace('#include <map_fragment>', FRAG_C).replace('uGloss *', 'uGloss * petGloss *').replace('#include <opaque_fragment>', JELLY + '\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'pet'; return m;
  }

  // ------------------------------------------------------------------ geometry: body + pieces + add-ons -> one buffer
  const SRC = {}, GEO = {}, CLIPS = {}; let FACE = null; const V3 = T.Vector3, BN = ['root', 'body', 'head', 'earL', 'earR', 'tail1', 'tail2', 'limbL', 'limbR', 'wingL', 'wingR'];
  const PAR = { body: 'root', head: 'body', earL: 'head', earR: 'head', tail1: 'body', tail2: 'tail1', limbL: 'root', limbR: 'root', wingL: 'body', wingR: 'body' };
  function read(mesh, M) {                                  // undo the quantisation: plain float arrays in game units
    const g = mesh.geometry, P = g.attributes.position, N = g.attributes.normal, n = P.count, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), v = new V3(), nm = new T.Matrix3().getNormalMatrix(M);
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(P, i).applyMatrix4(M).toArray(pos, i * 3); v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize().toArray(nor, i * 3); }
    const flat = (a, k) => { const r = new Float32Array(n * k); if (a) for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) r[i * k + j] = a.getComponent(i, j); return r; };
    return { n, pos, nor, uv: flat(g.attributes.uv, 2), idx: g.index.array, si: g.attributes.skinIndex ? flat(g.attributes.skinIndex, 4) : null, sw: g.attributes.skinWeight ? flat(g.attributes.skinWeight, 4) : null };
  }
  function add(o) {
    const { gltf, atlas } = o; if (o.face) { FACE = o.face; prep(FACE); } prep(atlas); gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse(q => {
      if (!q.isMesh) return; let nm = q; while (nm && !/^(body|part)_/.test(nm.name)) nm = nm.parent; if (!nm) return; let M;
      if (q.isSkinnedMesh) { const b = q.skeleton.bones[0]; M = b.matrixWorld.clone().multiply(q.skeleton.boneInverses[0]).multiply(q.bindMatrix); }     // any bone gives the same answer: the file is in rest pose
      else { M = q.matrixWorld.clone(); }
      const r = read(q, M); r.atlas = atlas; if (r.si) { const map = q.skeleton.bones.map(b => BN.indexOf(b.name)); r.si = r.si.map(i => Math.max(0, map[i])); } SRC[nm.name] = r;
    });
    gltf.animations.forEach(c => { if (!CLIPS[c.name]) CLIPS[c.name] = c; });
  }
  const prep = t => { t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = 4; t.needsUpdate = true; };
  function build(body, parts, without) {
    const key = body + '|' + parts.join() + '|' + without.join(); if (GEO[key]) { GEO[key].uses++; return GEO[key]; }
    const B = BODIES[body], L = [], tm = new T.Matrix4(), q = new T.Quaternion();
    const put = (s, M, flip, bone, pal) => L.push({ s, M, flip, bone, pal }); put(SRC['body_' + body], null, false, null, 0); L[0].face = B.face; if (SRC['body_' + body + '__x']) put(SRC['body_' + body + '__x'], null, false, null, 0);
    B.pieces.forEach(p => without.includes(p) || put(SRC['body_' + body + '__' + p], null, false, null, 0));
    let wings = null;
    parts.forEach((p, i) => { const d = PARTS[p], a = d && B.at[d.at]; if (!a) return console.warn('petKit: no place for', p, 'on', body); if (d.bone === 'wing') wings = a[0];
      const M = new T.Matrix4().compose(new V3(...a[0]), q.set(...a[1]), new V3(...a[2])); put(SRC['part_' + p], M, false, d.bone === 'wing' ? 'wingL' : d.bone, Math.min(i, 3) + 1);
      if (d.pair) put(SRC['part_' + p], tm.clone().makeScale(-1, 1, 1).multiply(M), true, d.bone === 'wing' ? 'wingR' : d.bone, Math.min(i, 3) + 1); });
    let n = 0, ni = 0; L.forEach(e => { n += e.s.n; ni += e.s.idx.length; });
    const A = { position: new Float32Array(n * 3), normal: new Int8Array(n * 4), uv: new Float32Array(n * 2), aFace: new Uint8Array(n), aPal: new Uint8Array(n), skinIndex: new Uint8Array(n * 4), skinWeight: new Float32Array(n * 4) }, I = new Uint16Array(ni), v = new V3(), nm = new T.Matrix3(); let o = 0, k = 0;
    L.forEach(({ s, M, flip, bone, pal, face }) => { if (M) nm.getNormalMatrix(M);
      for (let i = 0; i < s.n; i++) { v.fromArray(s.pos, i * 3); if (M) v.applyMatrix4(M); v.toArray(A.position, (o + i) * 3); const y = v.y, z = v.z; v.fromArray(s.nor, i * 3); if (M) v.applyMatrix3(nm).normalize(); A.normal.set([v.x * 127, v.y * 127, v.z * 127, 0], (o + i) * 4);
        A.aPal[o + i] = pal; if (face) A.aFace[o + i] = 1; if (s.si) for (let j = 0; j < 4; j++) { A.skinIndex[(o + i) * 4 + j] = s.si[i * 4 + j]; A.skinWeight[(o + i) * 4 + j] = s.sw[i * 4 + j]; }
        else if (bone === 'tail') { const t = B.bones.tail1, h = Math.min(1, Math.max(0, (Math.hypot(y - t[1], z - t[2]) - .12) / .2)); A.skinIndex.set([5, 6, 0, 0], (o + i) * 4); A.skinWeight.set([1 - h, h, 0, 0], (o + i) * 4); }
        else { A.skinIndex[(o + i) * 4] = BN.indexOf(bone); A.skinWeight[(o + i) * 4] = 1; } }
      A.uv.set(s.uv, o * 2); for (let i = 0; i < s.idx.length; i += 3) { I[k++] = s.idx[i] + o; I[k++] = s.idx[i + (flip ? 2 : 1)] + o; I[k++] = s.idx[i + (flip ? 1 : 2)] + o; } o += s.n; });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(A.position, 3)); g.setAttribute('normal', new T.BufferAttribute(A.normal, 4, true)); g.setAttribute('uv', new T.BufferAttribute(A.uv, 2)); g.setAttribute('aFace', new T.BufferAttribute(A.aFace, 1)); g.setAttribute('aPal', new T.BufferAttribute(A.aPal, 1)); g.setAttribute('skinIndex', new T.BufferAttribute(A.skinIndex, 4)); g.setAttribute('skinWeight', new T.BufferAttribute(A.skinWeight, 4)); g.setIndex(new T.BufferAttribute(I, 1)); g.computeBoundingSphere(); g.boundingSphere.radius *= 1.35;
    return GEO[key] = { g, key, wings, uses: 1, atlas: SRC['body_' + body].atlas };
  }
  function skeleton(B, wings) {
    const P = Object.assign({}, B.bones), b = {}, par = Object.assign({}, PAR, B.parent); if (wings) { P.wingL = wings; P.wingR = [-wings[0], wings[1], wings[2]]; } const names = BN.filter(n => P[n]);
    names.forEach(n => { b[n] = new T.Bone(); b[n].name = n; }); names.forEach(n => { const p = par[n], a = P[n], c = p ? P[p] : [0, 0, 0]; b[n].position.set(a[0] - c[0], a[1] - c[1], a[2] - c[2]); if (p) b[p].add(b[n]); });
    b.root.updateMatrixWorld(true); return { b, sk: new T.Skeleton(names.map(n => b[n])) };
  }
  function make(o) {
    const B = BODIES[o.body]; o = Object.assign({}, B.mat, o);
    const G = build(o.body, o.parts || [], o.without || []), m = material({ atlas: G.atlas, face: FACE, front: B.front, ...o }), u = m.userData.p, mesh = new T.SkinnedMesh(G.g, m), S = skeleton(B, G.wings); mesh.name = o.body; mesh.add(S.b.root); mesh.bind(S.sk, new T.Matrix4()); mesh.scale.setScalar(o.scale || kit.SCALE);
    const F = B.face, pet = { mesh, bones: S.b, body: o.body, material: m, mixer: new T.AnimationMixer(mesh), tris: G.g.index.count / 3,
      setColors(c, d) { (c || []).forEach((x, i) => srgb(x, u.pPal.value[i])); if (d) for (let k = 0; k < 4; k++) (Array.isArray(d[0]) ? d[Math.min(k, d.length - 1)] : d).forEach((x, i) => srgb(x, u.pPal.value[k * 3 + 3 + i])); },
      setFace(eye, mouth, eyeR) { const e = eye || o.eye || 'glossy', l = EYES.indexOf(e), r = eyeR ? EYES.indexOf(eyeR) : l; u.pCells.value.set(l * 32 + r, MOUTHS.indexOf(mouth || o.mouth || 'smile'), F.mouth[1], F.mouth[0]); u.pGlint.value = GLINT[e] || 0; },
      wink() { pet.setFace(null, null, 'joy'); }, look(x, y) { u.pLook.value.set(x, y); },
      flap(t, amt) { const a = Math.sin(t * 9) * (amt == null ? .45 : amt); if (S.b.wingL) { S.b.wingL.rotation.set(0, -a * .5, a); S.b.wingR.rotation.set(0, a * .5, -a); } },
      dispose() { m.dispose(); S.sk.dispose(); if (!--G.uses) { G.g.dispose(); delete GEO[G.key]; } } };
    u.pEye.value.set(F.eye[0], F.eye[1], F.eye[2] * (o.eyeSize || 1), F.cheek[2]); u.pCheek.value.set(F.cheek[0], F.cheek[1]);
    pet.setColors(o.golden ? GOLD[0] : o.colors, o.golden ? GOLD[1] : o.partColors || ['#ffb81c', '#fff0d2', '#b23a34']); pet.setFace(); return pet;
  }
  const kit = EGG.petKit = { SCALE: 2.4, BODIES, PARTS, EYES, MOUTHS, init: add, add, make, material, clip: n => CLIPS[n], clips: CLIPS };
})();
