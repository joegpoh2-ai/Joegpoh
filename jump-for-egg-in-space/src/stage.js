/* stage.js - renderer, light, sky, lawn and hills, camera, quality steps, blob shadows.  window.EGG.stage
   Nothing runs until init().

   init(canvas, { quality, reducedMotion })
   update(dt)                    camera, sun follow, wind, blobs. Call once a frame, AFTER the actors moved
   render()
   scene, camera, renderer       three objects.  hub: Group that holds everything on the ground (flight may hide it)
   resize()                      called by itself on window resize

   CAMERA  camera looks towards -z when yaw = 0
   view                          { target: Vector3 (feet of who we follow), yaw, pitch }  write these; yaw/pitch are smoothed
   shot(name | {dist,fov,pitch,yaw,lookY,side}, ms)   blend to a framing. Names: walk, lift, nest, hatch, shop, pen.  yaw given = absolute, undefined = keep the player's yaw
   snap()                        no smoothing on the next frame (teleport, first frame)
   director(fn | null)           fn(camera, dt) takes the camera over completely (flight). shake still applies
   shake(trauma 0..1)            adds trauma, rotation only.  kick(degrees)  one spring kick downwards
   portrait                      boolean, updated on resize
   project(vec3) -> {x, y, on}   css pixels, for UI labels

   LIGHT AND SKY
   dim(level 0..1, ms, {x,z,r,color})   stage light: 1 normal, .45 for hatch. The optional pool of light stays bright on the ground
   setSky({horizon, mid, top, stars, moon, clouds, fogNear, fogFar, fog, sun, hemi}, ms)   blends; setSky(null, ms) returns to the farm sky
   sun, hemi                     the two lights.  sunDir: unit vector towards the sun

   GROUND
   PATHS, pathDist(x, z)         the worn path as data; pathDist < 0 means "on the path"
   hillY(x, z)                   ground height outside the wall (0 inside)
   bakeGround(objects)           paints soft sun shadows and contact shade of static objects into the lawn (once, after the world is built)
   blob(opts) -> handle          soft round shadow. opts { follow: Object3D | null, r, d, x, z, k }. handle.x .z .r .y .on ; handle.remove()

   QUALITY   q = { level, dpr, shadow, visitors, fx }.  setQuality(0 best … 3), autoQuality(on), onQuality(fn)
   info()                        { calls, tris, tex, geo } of the last frame.  report() -> [name, triangles, shadow?] of what is in view, heaviest first */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE;
  const C = h => new T.Color(h), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, V3 = T.Vector3;
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const RADIUS = 56, HALF = 62;                             // wall radius; half size of the painted ground map
  const FARM = { horizon: '#D6F2EA', mid: '#4AA3F0', top: '#1F3FB8', stars: .55, moon: .5, clouds: 1, fog: '#A9C8EE', fogNear: 52, fogFar: 285, sun: 2.35, hemi: 1.0 };
  const SHOTS = { // landscape, portrait
    walk: [{ dist: 24, fov: 55, pitch: .24, lookY: 3.6 }, { dist: 26, fov: 60, pitch: .26, lookY: 3.2 }],
    lift: [{ dist: 13.5, fov: 50, pitch: .1, lookY: 4.1 }, { dist: 17, fov: 58, pitch: .12, lookY: 3.8 }],
    nest: [{ dist: 16, fov: 55, pitch: .02, lookY: 6 }, { dist: 20, fov: 60, pitch: .04, lookY: 5.4 }],
    hatch: [{ dist: 10, fov: 45, pitch: .12, lookY: 2.4 }, { dist: 14, fov: 52, pitch: .14, lookY: 2.6 }],
    shop: [{ dist: 12.5, fov: 48, pitch: .13, lookY: 3.7 }, { dist: 15.5, fov: 58, pitch: .15, lookY: 3.4 }],
    pen: [{ dist: 26, fov: 52, pitch: .4, lookY: 1.5 }, { dist: 32, fov: 60, pitch: .42, lookY: 1.5 }]
  };
  const S = { RADIUS, FARM, SHOTS, portrait: false, reduced: false };
  const sunDir = S.sunDir = new V3(-.50, .768, .40).normalize();         // over the viewer's left shoulder, 50 degrees up
  let R, scene, cam, sun, hemi, hub, W = 1, H = 1;

  /* ---------- painted textures ---------- */
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

  function detailTexture() { // R grass tufts, G dirt, B soft blotches. Tiles.
    const n = 1024, wrap = (x, f, X, Y, r) => { for (const ox of [-n, 0, n]) for (const oy of [-n, 0, n]) if (X + ox > -r && X + ox < n + r && Y + oy > -r && Y + oy < n + r) { x.save(); x.translate(X + ox, Y + oy); f(); x.restore(); } };
    const g = canvas(n, n), a = g.getContext('2d', { willReadFrequently: true }); a.fillStyle = '#808080'; a.fillRect(0, 0, n, n);
    for (let i = 0; i < 90; i++) { const X = rnd() * n, Y = rnd() * n, r = 60 + rnd() * 90, v = rnd() < .5 ? '150,150,150' : '104,104,104'; wrap(a, () => { const q = a.createRadialGradient(0, 0, 0, 0, 0, r); q.addColorStop(0, `rgba(${v},.35)`); q.addColorStop(1, `rgba(${v},0)`); a.fillStyle = q; a.fillRect(-r, -r, 2 * r, 2 * r); }, X, Y, r); }
    // a tuft: 3 to 5 fat tapered blades from one root, dark at the root, light at the tip
    const blade = (w, h, lean, c0, c1) => { const q = a.createLinearGradient(0, 0, lean * h, -h); q.addColorStop(0, c0); q.addColorStop(1, c1); a.fillStyle = q; a.beginPath(); a.moveTo(-w, 0); a.quadraticCurveTo(-w * .7 + lean * h * .25, -h * .6, lean * h, -h); a.quadraticCurveTo(w * .9 + lean * h * .5, -h * .5, w, 0); a.quadraticCurveTo(0, w * .8, -w, 0); a.fill(); };
    const spots = []; for (let i = 0; i < 1500 && spots.length < 330; i++) { const X = rnd() * n, Y = rnd() * n; if (spots.every(p => Math.hypot(((p[0] - X + 1.5 * n) % n) - n / 2, ((p[1] - Y + 1.5 * n) % n) - n / 2) > 38)) spots.push([X, Y]); }
    spots.sort((p, q) => p[1] - q[1]).forEach(([X, Y]) => { const s = .7 + rnd() * .75, dark = rnd() < .38, k = 3 + (rnd() * 3 | 0), L = [...Array(k)].map((_, i) => (i / (k - 1) - .5) * 1.5 + (rnd() - .5) * .25), hh = L.map(() => rnd());
      wrap(a, () => { a.fillStyle = 'rgba(70,70,70,.35)'; a.beginPath(); a.ellipse(4 * s, 3 * s, 15 * s, 6 * s, 0, 0, 7); a.fill(); L.forEach((l, i) => blade(4.6 * s, (17 + 15 * hh[i] - 9 * Math.abs(l)) * s, l * .75, dark ? '#5e5e5e' : '#7a7a7a', dark ? '#8c8c8c' : '#d8d8d8')); }, X, Y, 60); });
    const d = canvas(n, n), b = d.getContext('2d', { willReadFrequently: true }); b.fillStyle = '#808080'; b.fillRect(0, 0, n, n);
    for (let i = 0; i < 70; i++) { const X = rnd() * n, Y = rnd() * n, r = 40 + rnd() * 110, v = rnd() < .55 ? '158,158,158' : '96,96,96'; wrap(b, () => { const q = b.createRadialGradient(0, 0, 0, 0, 0, r); q.addColorStop(0, `rgba(${v},.4)`); q.addColorStop(1, `rgba(${v},0)`); b.fillStyle = q; b.fillRect(-r, -r, 2 * r, 2 * r); }, X, Y, r); }
    for (let i = 0; i < 85; i++) { // egg-shaped pebbles pressed into the dirt: a shadow, a body and one lit cap
      const X = rnd() * n, Y = rnd() * n, r = 5 + rnd() * rnd() * 17, t = rnd() * 6.3, egg = (x, y, k) => { b.beginPath(); b.ellipse(x, y, r * k, r * .72 * k, t, 0, 7); b.fill(); };
      wrap(b, () => { b.fillStyle = 'rgba(40,40,40,.4)'; egg(3 + r * .14, 3 + r * .12, 1.08); b.fillStyle = '#9b9b9b'; egg(0, 0, 1); b.fillStyle = '#c6c6c6'; egg(-r * .13, -r * .14, .74); }, X, Y, 40); }
    for (let i = 0; i < 26; i++) { const X = rnd() * n, Y = rnd() * n, t = rnd() * 6.3, l = 16 + rnd() * 26; wrap(b, () => { b.rotate(t); b.strokeStyle = 'rgba(60,60,60,.32)'; b.lineWidth = 3.4; b.lineCap = 'round'; b.beginPath(); b.moveTo(-l, 0); b.lineTo(-l * .4, 5); b.lineTo(l * .1, -4); b.lineTo(l, 4); b.stroke(); }, X, Y, 60); }
    const G = a.getImageData(0, 0, n, n), D = b.getImageData(0, 0, n, n).data, P = 8, lat = [...Array(3)].map((_, o) => [...Array((P << o) * (P << o))].map(rnd));
    const noise = (u, v) => { let s = 0, w = .55; for (let o = 0; o < 3; o++) { const m = P << o, x = u * m, y = v * m, i = x | 0, j = y | 0, fx = x - i, fy = y - j, sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy), L = lat[o], q = (a, b) => L[(a % m) + (b % m) * m]; s += w * lerp(lerp(q(i, j), q(i + 1, j), sx), lerp(q(i, j + 1), q(i + 1, j + 1), sx), sy); w *= .5; } return s / .9625; };
    const o = G.data; for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (y * n + x) * 4; o[i + 1] = D[i]; o[i + 2] = clamp((noise(x / n, y / n) - .5) * 1.7 + .5, 0, 1) * 255; }
    const t = new T.DataTexture(new Uint8Array(o.buffer), n, n, T.RGBAFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 8; t.needsUpdate = true; return t;
  }

  /* The one worn S-shaped path: start > mat > nest > gate, branches to the stalls. [half width, points…] */
  const PATHS = S.PATHS = [
    [1.75, [1.5, 24], [.2, 15], [-.6, 9], [-4.4, 4.6], [-6.4, .2], [-3.4, -3.6], [1.6, -4.6], [6.6, -6.4], [6.2, -11.6], [2.2, -15.6], [.3, -20], [0, -27]],
    [1.15, [-6.6, -1], [-9.6, -4.6], [-11.6, -8.6], [-12, -12]],
    [1, [-9.2, -3.4], [-11.6, -3.2], [-14.4, -3.6]],
    [1.1, [6, -12], [9, -13], [12.4, -14.8]]
  ];
  const PADS = [[-7, 0, 4.5], [7, -7, 4.4], [-12.2, -12.9, 2.7], [13, -15, 2.5], [0, -21, 3.1], [5, -18.2, 1.4], [-7.4, -19, 1.7], [-15.2, -4.2, 2.5], [0, -27, 2.4]];
  let samples = null;
  function pathDist(x, z) {
    if (!samples) { samples = []; for (const [w, ...p] of PATHS) { const c = new T.CatmullRomCurve3(p.map(q => new V3(q[0], 0, q[1])), false, 'centripetal'), n = p.length * 7; for (let i = 0; i <= n; i++) { const q = c.getPoint(i / n); samples.push([q.x, q.z, w * (1 + .16 * Math.sin(i * .9) + .1 * Math.sin(i * 2.3))]); } } for (const p of PADS) samples.push(p); }
    let d = 1e9, e = 0; for (const s of samples) { const q = Math.hypot(x - s[0], z - s[1]) - s[2]; if (q < d) d = q; if (q < 3) e += Math.exp(-q * 2.2); }
    return e > 0 ? Math.min(d + .55, -Math.log(e) / 2.2 + .55) : d;                      // smooth union, so junctions flare like real paths
  }
  S.pathDist = pathDist;
  function macroTexture() { const n = 384, D = new Uint8Array(n * n * 4); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = ((i + .5) / n * 2 - 1) * HALF, z = ((j + .5) / n * 2 - 1) * HALF, d = Math.abs(x) < 32 && z > -34 && z < 34 ? pathDist(x, z) : 9; D[(j * n + i) * 4] = clamp(.5 - d / 10, 0, 1) * 255; } const t = new T.DataTexture(D, n, n, T.RGBAFormat); t.minFilter = t.magFilter = T.LinearFilter; t.needsUpdate = true; return t; }

  /* ---------- hills: every bump is a lopsided egg, not a sine wave ---------- */
  const BUMPS = (() => { const L = []; for (let i = 0; i < 17; i++) { const a = i / 17 * 6.283 + (rnd() - .5) * .25; L.push([Math.cos(a) * (92 + rnd() * 18), Math.sin(a) * (92 + rnd() * 18), 24 + rnd() * 12, 4 + rnd() * 5.5, rnd() * 3.1, .66 + rnd() * .3]); } for (let i = 0; i < 15; i++) { const a = i / 15 * 6.283 + (rnd() - .5) * .3, r = 150 + rnd() * 24; L.push([Math.cos(a) * r, Math.sin(a) * r, 38 + rnd() * 24, 11 + rnd() * 10, rnd() * 3.1, .62 + rnd() * .35]); } return L; })();
  function hillY(x, z) { const r = Math.hypot(x, z); if (r < 60) return 0; let h = 0; for (const [bx, bz, w, k, t, q] of BUMPS) { const dx = x - bx, dz = z - bz, c = Math.cos(t), s = Math.sin(t), u = (dx * c + dz * s) / w, v = (-dx * s + dz * c) / (w * q), d = u * u + v * v; if (d < 1) { const e = k * Math.pow(1 - d, 1.7); h = Math.max(h, e) + Math.min(h, e) * .35; } } const f = clamp((r - 60) / 14, 0, 1); return h * f * f * (3 - 2 * f); }
  S.hillY = hillY;

  const LAWN = `uniform sampler2D uDetail, uMacro, uShadeMap; uniform vec3 uGA, uGB, uGL, uGD, uDirt, uDirtL, uDirtD, uHill, uFar, uHaze, uPoolCol; uniform vec4 uPool; uniform vec2 uSunXZ; varying vec3 vWp;
vec3 lawnTone( vec2 p, float lo ) {                                          // wide soft mown stripes, a little hand-driven
	float u = dot( p, vec2( 0.940, 0.342 ) ) + ( lo - 0.5 ) * 1.5; float s = sin( u * 0.4488 ); s = smoothstep( -0.16, 0.16, s );
	vec3 g = mix( uGB, uGA, s ); return mix( g, uGL, smoothstep( 0.55, 0.95, lo ) * 0.28 ); }
vec4 detail( vec2 p ) { vec4 a = texture2D( uDetail, p * 0.115 ); vec4 b = texture2D( uDetail, vec2( p.x * 0.82 + p.y * 0.57, p.y * 0.82 - p.x * 0.57 ) * 0.083 + 0.37 ); float k = smoothstep( 0.35, 0.65, texture2D( uDetail, p * 0.031 ).b ); return mix( a, b, k ); }
`;
  const GROUND = `{
	vec2 p = vWp.xz; float rad = length( p ), lo = texture2D( uDetail, p * 0.0143 ).b, mid = texture2D( uDetail, p * 0.047 + 0.2 ).b; vec4 d = detail( p );
	vec3 grass = lawnTone( p, lo ); float t = d.r - 0.5;
	grass = mix( grass, uGL, saturate( t * 1.25 ) ); grass = mix( grass, uGD, saturate( -t * 1.9 ) );
	// worn path: distance field broken up by grass tufts and noise, with a turf lip that throws a small shadow
	float raw = ( 0.5 - texture2D( uMacro, p / ${(HALF * 2).toFixed(1)} + 0.5 ).r ) * 10.0, rough = ( mid - 0.5 ) * 1.5 + ( d.b - 0.5 ) * 0.7 - t * 0.75, sd = raw + rough;
	float sl = ( 0.5 - texture2D( uMacro, ( p + uSunXZ * 0.42 ) / ${(HALF * 2).toFixed(1)} + 0.5 ).r ) * 10.0 + rough;
	vec3 dirt = mix( uDirt, uDirtL, saturate( ( d.g - 0.5 ) * 1.5 + smoothstep( -0.6, -2.2, raw ) * 0.35 ) ); dirt = mix( dirt, uDirtD, saturate( ( 0.5 - d.g ) * 2.2 ) * 0.8 );
	dirt = mix( dirt, uDirtD, smoothstep( -0.62, 0.05, sl ) * 0.8 );
	grass = mix( grass, uGD, smoothstep( 0.55, 0.0, sd ) * 0.35 * step( 0.0, sd ) ); grass = mix( grass, uGL, smoothstep( 0.26, 0.05, abs( sd - 0.16 ) ) * 0.55 );
	float isDirt = smoothstep( 0.05, -0.05, sd ); vec3 col = mix( grass, dirt, isDirt );
	// outside the wall: ploughed fields fading to blue hills
	float out1 = smoothstep( 57.0, 60.0, rad );
	if ( out1 > 0.0 ) {
		float an = atan( p.y, p.x ); vec2 q = vec2( an * 10.5 + 0.4 * sin( rad * 0.10 ), rad / 17.0 + 0.32 * sin( an * 9.0 ) + 0.1 * sin( an * 23.0 ) ); q.x += 0.5 * mod( floor( q.y ), 2.0 );
		vec2 c = floor( q ), f = fract( q ); float h = fract( sin( dot( c, vec2( 12.99, 78.23 ) ) ) * 43758.5 ), near = smoothstep( 142.0, 96.0, rad );
		float edge = min( min( f.x, 1.0 - f.x ) * 1.5, min( f.y, 1.0 - f.y ) ), rows = smoothstep( -0.25, 0.25, sin( ( h > 0.5 ? f.x * 1.5 : f.y ) * 62.8 ) );
		vec3 hill = mix( uGB * 0.92, uHill, smoothstep( 60.0, 92.0, rad ) ); hill = mix( hill, hill * vec3( 1.30, 1.18, 0.98 ), step( 0.66, h ) * near ); hill = mix( hill, hill * vec3( 0.84, 0.94, 1.06 ), step( h, 0.34 ) * near );
		hill *= 1.0 - ( 1.0 - rows ) * 0.075 * near; hill = mix( hill, uGD * 0.55, smoothstep( 0.052, 0.030, edge - ( lo - 0.5 ) * 0.02 ) * 0.6 * near ); hill *= 1.0 + ( lo - 0.5 ) * 0.22;
		hill = mix( hill, uFar, smoothstep( 110.0, 146.0, rad ) ); hill *= 1.0 + 0.24 * smoothstep( 2.0, 20.0, vWp.y );
		hill = mix( hill, uHaze, smoothstep( 9.0, 0.0, vWp.y ) * smoothstep( 92.0, 140.0, rad ) * 0.65 );
		col = mix( col, hill, out1 );
	}
	vec4 sh = texture2D( uShadeMap, p / ${(HALF * 2).toFixed(1)} + 0.5 ); sh *= 1.0 - out1;
	toyLit = 1.0 - sh.r * 0.92; col *= mix( vec3( 1.0 ), vec3( 0.40, 0.42, 0.66 ), saturate( sh.g * 1.05 ) );
	float pool = smoothstep( uPool.z, uPool.z * 0.25, distance( p, uPool.xy ) ) * uPool.w; diffuseColor.rgb *= col; poolAdd = col * uPoolCol * pool;
}`;
  let U = null, ground = null, tufts = null, shadeRT = null;
  function buildGround() {
    const flat = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); flat.needsUpdate = true;
    U = { uDetail: { value: detailTexture() }, uMacro: { value: macroTexture() }, uShadeMap: { value: flat }, uGA: { value: C('#86CE58') }, uGB: { value: C('#76C24C') }, uGL: { value: C('#B4E468') }, uGD: { value: C('#4C9C48') }, uDirt: { value: C('#EDC38A') }, uDirtL: { value: C('#FADFAE') }, uDirtD: { value: C('#C08A58') },
      uHill: { value: C('#2F8F7A') }, uFar: { value: C('#5F93CC') }, uHaze: { value: C('#9CCFE0') }, uPool: { value: new T.Vector4(0, 0, 1, 0) }, uPoolCol: { value: C('#ffe9b0') }, uSunXZ: { value: new T.Vector2(sunDir.x, sunDir.z).normalize() } };
    // a disc, then rings that get wider with distance: 1 draw call for lawn, fields and hills
    const seg = 140, rr = [0, 57, 61, 67, 73, 79, 85, 91, 97, 104, 112, 121, 130, 138, 146, 154, 163, 174, 190], pos = [], ix = [];
    rr.forEach(r => { for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, x = Math.cos(a) * r, z = Math.sin(a) * r; pos.push(x, hillY(x, z), z); } });
    for (let j = 0; j < rr.length - 1; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i, b = a + seg + 1; if (j) ix.push(a, a + 1, b); ix.push(a + 1, b + 1, b); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(ix); g.computeVertexNormals();
    const N = g.attributes.normal, P = g.attributes.position; for (let i = 0; i < P.count; i++) if (Math.hypot(P.getX(i), P.getZ(i)) < 58) N.setXYZ(i, 0, 1, 0); for (let j = 0; j < rr.length; j++) { const a = j * (seg + 1), b = a + seg; const n = new V3(N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)).normalize(); N.setXYZ(a, n.x, n.y, n.z); N.setXYZ(b, n.x, n.y, n.z); }
    const m = toyMaterial({ gloss: 0, rimAmt: 0, sssAmt: 0, wrap: .3, shade: '#8f86ea', shadeAmt: .5, uniforms: U, key: 'lawn', pars: LAWN + 'vec3 poolAdd = vec3( 0.0 );\n', frag: GROUND, vertPars: 'varying vec3 vWp;\n', vert: 'vWp = ( modelMatrix * vec4( position, 1.0 ) ).xyz;\n' });
    const obc = m.onBeforeCompile; m.onBeforeCompile = s => { obc(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'outgoingLight += poolAdd;\n#include <opaque_fragment>'); };
    ground = new T.Mesh(g, m); ground.receiveShadow = true; ground.name = 'ground'; hub.add(ground); buildTufts();
  }
  /* Chunky grass clumps that stand up along the path edge and the wall foot. They take the lawn colour under their root, so they melt into it. */
  function buildTufts() {
    const pos = [], nor = [], ix = [], bl = [[0, 0, .74, .1], [-.2, .08, .56, -.55], [.21, .05, .62, .6], [.04, .2, .44, .15]];
    bl.forEach(([x, z, h, l], n) => { const b = pos.length / 3, a = n * 1.3, cx = Math.cos(a), cz = Math.sin(a), w = .15; [[-.8, 0, 0], [.8, 0, 0], [-1.05, .42, .2], [1.05, .42, .2], [-.72, .8, .62], [.72, .8, .62], [0, 1, 1]].forEach(([s, y, k]) => { pos.push(x + s * w * cx + l * k * .5, y * h, z + s * w * cz + (y > .3 && y < .9 ? .05 : 0)); nor.push(s * cx * .5, .9, s * cz * .5 + .3); }); ix.push(b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4, b + 3, b + 5, b + 4, b + 4, b + 5, b + 6); });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); g.setIndex(ix);
    const m = toyMaterial({ gloss: 0, rimAmt: 0, sssAmt: 0, wrap: .8, shade: '#8f86ea', shadeAmt: .4, side: T.DoubleSide, sway: .055, uniforms: U, key: 'tuft', pars: LAWN + 'varying float vUp;\n', vertPars: 'varying vec3 vWp; varying float vUp;\n', vert: 'vWp = ( modelMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz; vUp = position.y;\n',
      frag: '{ float lo = texture2D( uDetail, vWp.xz * 0.0143 ).b; vec3 g = lawnTone( vWp.xz, lo ); diffuseColor.rgb = mix( mix( g, uGD, 0.45 ), mix( g, uGL, 0.55 ), smoothstep( 0.0, 0.75, vUp ) ); vec4 sh = texture2D( uShadeMap, vWp.xz / ' + (HALF * 2).toFixed(1) + ' + 0.5 ); toyLit = 1.0 - sh.r * 0.9; diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.45, 0.48, 0.7 ), sh.g ); }' });
    // DoubleSide flips the normal on back faces; keep it pointing up so both sides are lit alike
    const obc = m.onBeforeCompile; m.onBeforeCompile = s => { obc(s); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize( vNormal );'); };
    const M = new T.Matrix4(), Q = new T.Quaternion(), L = [], put = (x, z, s) => { const p = new V3(x, 0, z); Q.setFromAxisAngle(new V3(0, 1, 0), rnd() * 6.3); L.push(M.clone().compose(p, Q, new V3(s, s * (.75 + rnd() * .5), s))); };
    for (let i = 0; i < 9000 && L.length < 200; i++) { const x = (rnd() - .5) * 40, z = 22 - rnd() * 50, d = pathDist(x, z); if (d > .15 && d < .75 && Math.sin(x * 1.1 + z * .7) + Math.sin(z * 1.9) > -.1) { const n = 1 + (rnd() * 3 | 0); for (let k = 0; k < n; k++) put(x + (rnd() - .5) * 1.1, z + (rnd() - .5) * 1.1, .5 + rnd() * .55); } }
    for (let i = 0; i < 96; i++) { const a = i / 96 * 6.283 + rnd() * .03, r = 54.3 - rnd() * rnd() * 2.6; put(Math.cos(a) * r, Math.sin(a) * r, 1 + rnd() * .9); }
    tufts = new T.InstancedMesh(g, m, L.length); L.forEach((q, i) => tufts.setMatrixAt(i, q)); tufts.frustumCulled = false; tufts.name = 'tufts'; tufts.receiveShadow = true; hub.add(tufts); S.tufts = tufts;
  }

  /* ---------- static shade, rendered once: real shadows of the buildings, softer the higher the caster, plus contact shade ---------- */
  function bakeGround(objects, size) {
    size = size || (S.q.level > 1 ? 1024 : 2048); const quad = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), opt = { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, generateMipmaps: false }, A = new T.WebGLRenderTarget(size, size, opt), B = new T.WebGLRenderTarget(size, size, opt), OUT = new T.WebGLRenderTarget(size, size, opt), s2 = new T.Scene(), keep = R.getRenderTarget(), tm = R.toneMapping, cc = R.getClearColor(new T.Color()), ca = R.getClearAlpha(); R.toneMapping = T.NoToneMapping; R.setClearColor(0, 1);
    const cast = new T.ShaderMaterial({ side: T.DoubleSide, depthTest: false, depthWrite: false, blending: T.CustomBlending, blendEquation: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, uniforms: { uS: { value: sunDir }, uMode: { value: 0 } },
      vertexShader: `uniform vec3 uS; uniform float uMode; varying float vY; void main(){ vec4 p = vec4( position, 1.0 );\n#ifdef USE_INSTANCING\n p = instanceMatrix * p;\n#endif\n p = modelMatrix * p; vY = p.y; vec2 q = p.xz - uS.xz / uS.y * max( 0.0, p.y ) * ( 1.0 - uMode ); gl_Position = vec4( q.x / ${HALF.toFixed(1)}, q.y / ${HALF.toFixed(1)}, 0.0, 1.0 ); }`,
      fragmentShader: `uniform float uMode; varying float vY; void main(){ if ( uMode > 0.5 ) { float k = 1.0 - vY / 1.5; if ( k <= 0.0 ) discard; gl_FragColor = vec4( 0.0, 0.0, k * k * ( 3.0 - 2.0 * k ), 1.0 ); } else { if ( vY < 0.03 ) discard; gl_FragColor = vec4( 1.0, saturate( vY / 16.0 ), 0.0, 1.0 ); } }`.replace('saturate( vY / 16.0 )', 'clamp( vY / 16.0, 0.0, 1.0 )') });
    const swap = [], hid = []; objects.forEach(r => r.traverse(o => { if (o.isMesh && !o.isSkinnedMesh) { swap.push([o, o.material, o.parent, o.visible]); } }));
    scene.traverse(o => { if (o.isMesh || o.isSprite || o.isPoints) hid.push([o, o.visible]); }); hid.forEach(h => h[0].visible = false); swap.forEach(h => { h[0].visible = true; h[0].material = cast; h[0].fc = h[0].frustumCulled; h[0].frustumCulled = false; });
    const bg = scene.background; scene.background = null; const sh = R.shadowMap.enabled; R.shadowMap.enabled = false; R.setRenderTarget(A); R.autoClear = false; R.clear(); R.render(scene, quad); cast.uniforms.uMode.value = 1; R.render(scene, quad); R.autoClear = true; R.shadowMap.enabled = sh;
    swap.forEach(h => { h[0].material = h[1]; h[0].frustumCulled = h[0].fc; delete h[0].fc; }); hid.forEach(h => h[0].visible = h[1]); scene.background = bg;
    const post = (src, frag, dst, u) => { const m = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ depthTest: false, uniforms: Object.assign({ a: { value: src.texture } }, u), vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }', fragmentShader: 'uniform sampler2D a, b; varying vec2 v; uniform vec2 d;\n' + frag })); s2.add(m); R.setRenderTarget(dst); R.render(s2, quad); s2.remove(m); m.geometry.dispose(); m.material.dispose(); };
    const px = 1 / (HALF * 2), wide = (dx, dy) => ({ d: { value: new T.Vector2(dx * px, dy * px) } }), G9 = body => `void main(){ vec4 s = vec4( 0.0 ); float w = 0.0; for ( int i = -8; i <= 8; i++ ) { float f = float( i ) / 8.0, k = exp( -f * f * 3.2 ); s += texture2D( a, v + d * f ) * k; w += k; } s /= w; ${body} }`;
    // height first (wide), then sun shadow with that height as blur radius, then contact shade (medium)
    const HM = new T.WebGLRenderTarget(size >> 2, size >> 2, opt), HM2 = new T.WebGLRenderTarget(size >> 2, size >> 2, opt); post(A, G9('gl_FragColor = s;'), HM, wide(1.6, 0)); post(HM, G9('gl_FragColor = vec4( s.r, s.g / max( 0.05, s.r ), s.b, 1.0 );'), HM2, wide(0, 1.6));
    const VAR = `void main(){ vec4 h = texture2D( b, v ); float r = mix( 0.10, 1.0, smoothstep( 0.03, 0.95, h.g ) ); vec2 e = d * r; float s = 0.0, w = 0.0, c = 0.0, cw = 0.0; for ( int i = -8; i <= 8; i++ ) { float f = float( i ) / 8.0, k = exp( -f * f * 3.0 ); s += texture2D( a, v + e * f ).r * k; w += k; c += texture2D( a, v + d * 0.42 * f ).b * k; cw += k; } gl_FragColor = vec4( s / w, 0.0, c / cw, 1.0 ); }`;
    post(A, VAR, B, Object.assign(wide(1.7, 0), { b: { value: HM2.texture } })); post(B, VAR.replace('s / w, 0.0, c / cw', 's / w, c / cw, 0.0'), OUT, Object.assign(wide(0, 1.7), { b: { value: HM2.texture } }));
    R.setRenderTarget(keep); R.toneMapping = tm; R.setClearColor(cc, ca); A.dispose(); B.dispose(); HM.dispose(); HM2.dispose(); cast.dispose(); if (shadeRT) shadeRT.dispose(); shadeRT = OUT; U.uShadeMap.value = OUT.texture;
  }

  /* ---------- sky ---------- */
  let sky, puffs, SU, cur, from = null, to = null, skyT = 0, skyD = 0;
  function cloudSheet() { // 2 x 2 cells: three clouds and a daytime moon with a hen on it
    const n = 1024, h = 512, c = canvas(n, n), x = c.getContext('2d');
    // painted cumulus: one lilac body, a pale middle tone and a cream top that follow the whole form, then small lit crescents
    const cloud = (ox, oy, L) => { const u = canvas(h, h), a = u.getContext('2d'), body = (k, dx, dy, col) => { a.fillStyle = col; for (const [px, py, r] of L) { a.beginPath(); a.ellipse(px + dx * r, py + dy * r, r * k * 1.06, r * k, 0, 0, 7); a.fill(); } };
      body(1, 0, 0, '#a9c2f2'); const x0 = Math.min(...L.map(l => l[0] - l[2])) + 20, x1 = Math.max(...L.map(l => l[0] + l[2])) - 20; a.fillRect(x0 + 16, 306, x1 - x0 - 32, 60);
      a.globalCompositeOperation = 'source-atop'; body(1, -.05, -.16, '#cfdff9'); body(.98, -.09, -.30, '#ecf3ff'); body(.9, -.13, -.46, '#fffdf6'); for (const [px, py, r] of L) if (r > 40) { { const q = a.createRadialGradient(px - r * .2, py - r * .3, r * .5, px - r * .1, py - r * .15, r * 1.02); q.addColorStop(0, 'rgba(178,202,246,0)'); q.addColorStop(.86, 'rgba(178,202,246,0)'); q.addColorStop(1, 'rgba(178,202,246,.38)'); a.fillStyle = q; a.beginPath(); a.arc(px, py, r, -.4, 2.2); a.fill(); } }
      const b = a.createLinearGradient(0, 250, 0, 362); b.addColorStop(0, 'rgba(150,178,238,0)'); b.addColorStop(1, 'rgba(150,178,238,.75)'); a.fillStyle = b; a.fillRect(0, 0, h, h); a.globalCompositeOperation = 'destination-out'; const e = a.createLinearGradient(0, 350, 0, 372); e.addColorStop(0, 'rgba(0,0,0,0)'); e.addColorStop(1, '#000'); a.fillStyle = e; a.fillRect(0, 0, h, h); x.drawImage(u, ox, oy); };
    cloud(0, 0, [[60, 338, 28], [98, 318, 38], [142, 292, 48], [186, 262, 58], [242, 230, 72], [300, 240, 62], [344, 274, 54], [386, 300, 44], [424, 322, 34], [456, 340, 24], [250, 310, 60], [330, 326, 50], [180, 322, 46]]);
    cloud(h, 0, [[70, 340, 26], [112, 322, 38], [160, 306, 44], [212, 292, 48], [262, 262, 56], [312, 236, 60], [362, 262, 54], [404, 300, 44], [440, 330, 30], [260, 322, 46], [350, 322, 48]]);
    cloud(0, h, [[110, 338, 26], [150, 322, 36], [196, 304, 44], [246, 300, 42], [296, 282, 50], [344, 304, 42], [384, 328, 30], [270, 330, 36]]);
    x.save(); x.translate(h + 256, h + 256); x.beginPath(); x.arc(0, 0, 214, 0, 7); x.clip(); let q = x.createRadialGradient(-70, -80, 40, 0, 0, 220); q.addColorStop(0, '#ffffff'); q.addColorStop(1, '#dbe6ff'); x.fillStyle = q; x.fillRect(-256, -256, 512, 512);
    x.fillStyle = 'rgba(122,146,214,.55)'; x.beginPath(); x.moveTo(-104, -10); x.bezierCurveTo(-120, -64, -78, -104, -40, -96); x.bezierCurveTo(-6, -88, -2, -44, 22, -30); x.bezierCurveTo(56, -14, 74, -44, 104, -70); x.bezierCurveTo(118, -10, 112, 70, 34, 92); x.bezierCurveTo(-36, 106, -84, 62, -80, 14); x.lineTo(-112, 6); x.closePath(); x.fill(); // the hen in the moon
    x.beginPath(); x.moveTo(-74, -98); x.quadraticCurveTo(-78, -128, -58, -112); x.quadraticCurveTo(-50, -140, -38, -112); x.quadraticCurveTo(-20, -126, -22, -92); x.closePath(); x.fill(); x.fillRect(-14, 88, 9, 44); x.fillRect(24, 88, 9, 42); x.fillStyle = '#eef4ff'; x.beginPath(); x.arc(-62, -62, 9, 0, 7); x.fill();
    for (const [a, b, r] of [[120, 104, 26], [-130, 110, 20], [80, -140, 22], [-20, 168, 16], [-160, -60, 14]]) { x.fillStyle = 'rgba(122,146,214,.4)'; x.beginPath(); x.arc(a, b, r, 0, 7); x.fill(); x.fillStyle = 'rgba(255,255,255,.6)'; x.beginPath(); x.arc(a + 4, b + 5, r * .78, 0, 7); x.fill(); }
    q = x.createRadialGradient(-60, -70, 120, 0, 0, 214); q.addColorStop(0, 'rgba(90,120,210,0)'); q.addColorStop(1, 'rgba(90,120,210,.42)'); x.fillStyle = q; x.fillRect(-256, -256, 512, 512); x.restore();
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
  }
  function buildSky() {
    cur = {}; for (const k in FARM) cur[k] = typeof FARM[k] === 'string' ? C(FARM[k]) : FARM[k];
    SU = { uHor: { value: cur.horizon }, uMid: { value: cur.mid }, uTop: { value: cur.top }, uStars: { value: cur.stars }, uDim: { value: 1 }, uTime: toyMaterial.time };
    sky = new T.Mesh(new T.SphereGeometry(400, 16, 12), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: SU, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 ); }',
      fragmentShader: `varying vec3 d; uniform vec3 uHor, uMid, uTop; uniform float uStars, uDim, uTime; float h3( vec3 p ){ p = fract( p * 0.3183 + 0.1 ); p *= 17.0; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
void main(){ vec3 n = normalize( d ); float e = asin( clamp( n.y, -1.0, 1.0 ) ) * 57.2958;            // degrees above the horizon: space starts right above the farm
	vec3 c = mix( uHor, uMid, smoothstep( -1.0, 13.0, e ) ); c = mix( c, uTop, smoothstep( 7.0, 46.0, e ) );
	c += vec3( 0.10, 0.06, 0.0 ) * smoothstep( 0.35, 1.0, dot( n, normalize( vec3( -0.7, 0.12, 0.3 ) ) ) ) * smoothstep( 22.0, 0.0, abs( e ) );
	vec3 g = n * 62.0, id = floor( g ), f = fract( g ) - 0.5; float r = h3( id ); vec3 o = ( vec3( h3( id + 7.1 ), h3( id + 3.7 ), h3( id + 9.2 ) ) - 0.5 ) * 0.5; float dd = length( f - o );
	float s = step( 0.955, r ) * smoothstep( 0.17 * ( 0.45 + h3( id + 1.3 ) ), 0.02, dd ) * ( 0.75 + 0.25 * sin( uTime * 1.6 + r * 900.0 ) ); c += s * uStars * smoothstep( 8.0, 26.0, e );
	c *= mix( vec3( 0.20, 0.14, 0.46 ), vec3( 1.0 ), uDim ); gl_FragColor = vec4( c, 1.0 );
	#include <colorspace_fragment>
	gl_FragColor.rgb += ( h3( gl_FragCoord.xyz ) - 0.5 ) / 255.0; }` }));
    sky.renderOrder = -20; sky.frustumCulled = false; sky.name = 'sky'; scene.add(sky);
    // clouds and moon: one instanced quad draw. [azimuth from -z in degrees (right +), elevation, width in degrees, cell, alpha]
    const L = [[-8, 9.9, 5.0, 3, 1], [-29, 8.2, 13, 0, .95], [25, 9.4, 14, 1, .95], [9, 6.6, 8, 2, .85], [-17, 6.0, 7, 2, .8], [-41, 6.4, 8, 2, .8], [37, 6.2, 9, 0, .85], [52, 6, 17, 0, .9], [-58, 9, 21, 1, .9], [84, 10, 24, 0, .95], [-92, 6, 18, 2, .85], [118, 7, 20, 1, .9], [-128, 11, 24, 0, .95], [155, 6, 18, 2, .85], [-165, 8, 20, 1, .9], [40, 19, 20, 2, .8], [-42, 21, 24, 1, .8], [180, 20, 24, 0, .8]];
    const g = new T.PlaneGeometry(1, 1), A = new Float32Array(L.length * 4), B = new Float32Array(L.length * 2); L.forEach((l, i) => { A.set([l[0] * Math.PI / 180, l[1] * Math.PI / 180, l[2] * Math.PI / 180, l[3]], i * 4); B.set([l[4], l[3] === 3 ? 0 : .5 + (i * .37 % 1)], i * 2); }); const ig = new T.InstancedBufferGeometry(); ig.index = g.index; ig.attributes.position = g.attributes.position; ig.attributes.uv = g.attributes.uv; ig.setAttribute('aA', new T.InstancedBufferAttribute(A, 4)); ig.setAttribute('aB', new T.InstancedBufferAttribute(B, 2)); ig.instanceCount = L.length;
    SU.uMoon = { value: FARM.moon }; SU.uClouds = { value: 1 }; SU.uSheet = { value: cloudSheet() };
    puffs = new T.Mesh(ig, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: SU, vertexShader: `attribute vec4 aA; attribute vec2 aB; varying vec2 v; varying float vA, vE, vM; uniform float uTime, uMoon, uClouds; void main(){ float moon = step( 2.5, aA.w ), az = aA.x + uTime * 0.0011 * aB.y; vec3 f = vec3( sin( az ) * cos( aA.y ), sin( aA.y ), -cos( az ) * cos( aA.y ) ), r = vec3( cos( az ), 0.0, sin( az ) ), u = cross( r, f ); float w = tan( aA.z * 0.5 ) * 2.0;
	vec3 p = ( f + r * position.x * w + u * position.y * w ) * 390.0; vA = aB.x * mix( uClouds, uMoon, moon ); vM = moon; vE = p.y; v = vec2( uv.x * 0.5 + mod( aA.w, 2.0 ) * 0.5, uv.y * 0.5 + ( 1.0 - floor( aA.w * 0.5 ) ) * 0.5 ); gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * p, 1.0 ); gl_Position.z = gl_Position.w * 0.99999; }`,
      fragmentShader: `uniform sampler2D uSheet; uniform vec3 uHor; uniform float uDim; varying vec2 v; varying float vA, vE, vM; void main(){ vec4 t = texture2D( uSheet, v ); vec3 c = mix( mix( uHor, t.rgb, smoothstep( -10.0, 62.0, vE ) ), t.rgb, vM ); c *= mix( vec3( 0.20, 0.14, 0.46 ), vec3( 1.0 ), uDim ); gl_FragColor = vec4( c, t.a * vA );
	#include <colorspace_fragment>
}` })); puffs.renderOrder = -19; puffs.frustumCulled = false; puffs.name = 'clouds'; scene.add(puffs);
    scene.fog = new T.Fog(FARM.fog, FARM.fogNear, FARM.fogFar);
  }
  const snapSky = () => { const o = {}; for (const k in cur) o[k] = cur[k].isColor ? cur[k].clone() : cur[k]; return o; };
  function setSky(o, ms) { from = snapSky(); to = {}; const s = Object.assign({}, FARM, o); for (const k in FARM) to[k] = typeof s[k] === 'number' ? s[k] : new T.Color(s[k]); skyT = 0; skyD = (ms || 0) / 1000; if (!skyD) { stepSky(1); } }
  let dimV = 1, dimFrom = 1, dimTo = 1, dimT = 1, dimD = 1, poolTo = 0;
  function dim(level, ms, pool) { dimFrom = dimV; dimTo = level; dimD = Math.max(.001, (ms || 200) / 1000); dimT = 0; if (pool) { U.uPool.value.set(pool.x, pool.z, pool.r || 6, U.uPool.value.w); if (pool.color) U.uPoolCol.value.set(pool.color); } poolTo = pool ? (pool.k || .55) : 0; }
  function stepSky(dt) {
    if (to) { skyT += dt; const k = skyD ? clamp(skyT / skyD, 0, 1) : 1; for (const n in to) { if (to[n].isColor) cur[n].copy(from[n]).lerp(to[n], k); else cur[n] = lerp(from[n], to[n], k); } if (k >= 1) to = null; }
    if (dimT < 1) { dimT = Math.min(1, dimT + dt / dimD); const k = dimT * dimT * (3 - 2 * dimT); dimV = lerp(dimFrom, dimTo, k); U.uPool.value.w = lerp(U.uPool.value.w, poolTo, k); }
    SU.uStars.value = cur.stars + (1 - dimV) * .8; SU.uMoon.value = cur.moon; SU.uClouds.value = cur.clouds; SU.uDim.value = dimV; scene.fog.color.copy(cur.fog).multiplyScalar(dimV); scene.fog.near = cur.fogNear; scene.fog.far = cur.fogFar; sun.intensity = cur.sun * dimV; hemi.intensity = cur.hemi * lerp(.6, 1, dimV);
  }

  /* ---------- blobs ---------- */
  let blobMesh; const blobs = []; const bm = new T.Matrix4(), wp = new V3();
  function blob(o) { const b = Object.assign({ follow: null, x: 0, z: 0, y: 0, r: 1, d: 0, k: 1, on: true }, o); b.remove = () => { const i = blobs.indexOf(b); if (i >= 0) blobs.splice(i, 1); }; blobs.push(b); return b; }
  function stepBlobs() { let n = 0; for (const b of blobs) { if (!b.on || n >= 96) continue; let h = 0; if (b.follow) { if (!b.follow.visible) continue; b.follow.getWorldPosition(wp); b.x = wp.x; b.z = wp.z; b.y = EGG.world && EGG.world.stations.mat ? EGG.world.floorAt(b.x, b.z) : 0; h = Math.max(0, wp.y - b.y); } const s = b.k * 2.3 / (1 + h * .16); if (h > 26) continue; bm.makeScale(b.r * s, 1, (b.d || b.r) * s); bm.setPosition(b.x, b.y + .03, b.z); blobMesh.setMatrixAt(n++, bm); } blobMesh.count = n; blobMesh.instanceMatrix.needsUpdate = true; }

  /* ---------- camera ---------- */
  const view = S.view = { target: new V3(0, 0, 9), yaw: 0, pitch: null };
  const fr = { dist: 24, fov: 55, pitch: .24, lookY: 3.6, side: 0, yaw: undefined }; let fA = null, fB = Object.assign({}, fr), fT = 1, fD = 1, shotName = 'walk', direct = null, hard = true, yawS = 0, duck = 0, trauma = 0, kickV = 0, kickX = 0, clock = 0; const tgt = new V3(0, 0, 9);
  const pick = s => { if (typeof s === 'string') { shotName = s; return Object.assign({ side: 0, yaw: undefined }, SHOTS[s][S.portrait ? 1 : 0]); } const base = SHOTS[s.base || 'walk'][S.portrait ? 1 : 0]; shotName = s; return Object.assign({ side: 0, yaw: undefined }, base, s); };
  function shot(s, ms) { fA = Object.assign({}, fr); fB = pick(s); fT = 0; fD = Math.max(.001, (ms === undefined ? 450 : ms) / 1000); if (fB.yaw !== undefined) { let d = (fB.yaw - yawS) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; fA.yaw = yawS; fB.yaw = yawS + d; } if (!ms && ms !== undefined) { Object.assign(fr, fB); fT = fD; if (fB.yaw !== undefined) yawS = view.yaw = fB.yaw; } }
  const nz = (t, s) => { const i = Math.floor(t), f = t - i, h = n => { const v = Math.sin((n + s * 57.3) * 127.1) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; }, u = f * f * (3 - 2 * f); return h(i) * (1 - u) + h(i + 1) * u; };
  function stepCam(dt) {
    clock += dt;
    if (fT < fD) { fT = Math.min(fD, fT + dt); const k = ease(fT / fD); for (const n of ['dist', 'fov', 'pitch', 'lookY', 'side']) fr[n] = lerp(fA[n], fB[n], k); if (fB.yaw !== undefined) { yawS = view.yaw = lerp(fA.yaw, fB.yaw, k); } }
    if (direct) { direct(cam, dt); } else {
      const k = hard ? 1 : 1 - Math.exp(-dt * 11), ky = hard ? 1 : 1 - Math.exp(-dt * 14); tgt.x += (view.target.x - tgt.x) * k; tgt.z += (view.target.z - tgt.z) * k; tgt.y += (view.target.y * .55 - tgt.y) * (hard ? 1 : 1 - Math.exp(-dt * 6)); yawS += (view.yaw - yawS) * ky; hard = false;
      // something tall between us and the hero (cart, bus, mirror): rise and look over it
      const base = view.pitch === null || shotName !== 'walk' ? fr.pitch : view.pitch, W3 = EGG.world; let up = 0; if (W3 && W3.tallAt && shotName === 'walk') for (let i = 1; i <= 7; i++) { const q = fr.dist * (.08 + i * .1), h = W3.tallAt(tgt.x + Math.sin(yawS) * q, tgt.z + Math.cos(yawS) * q); if (h > 2.5) up = Math.max(up, clamp((h - fr.lookY + 1.2) / q - Math.tan(base), 0, .42)); } duck += (up - duck) * (k === 1 ? 1 : 1 - Math.exp(-dt * 4));
      const pitch = clamp(base + duck, -.12, 1.2), cx = Math.sin(yawS), cz = Math.cos(yawS), cp = Math.cos(pitch); let d = fr.dist; const lx = tgt.x + cz * fr.side, lz = tgt.z - cx * fr.side, ly = tgt.y + fr.lookY;
      for (let i = 0; i < 12 && Math.hypot(lx + cx * cp * d, lz + cz * cp * d) > RADIUS - 2.2; i++) d *= .93;    // never push the camera through the wall
      cam.position.set(lx + cx * cp * d, Math.max(.7, ly + Math.sin(pitch) * d), lz + cz * cp * d); cam.lookAt(lx, ly, lz); if (cam.fov !== fr.fov) { cam.fov = fr.fov; cam.updateProjectionMatrix(); }
    }
    trauma = Math.max(0, trauma - dt * 1.4); const sh = trauma * trauma * (S.reduced ? .2 : 1), D = Math.PI / 180; const w = 2 * Math.PI * 5; kickV += (-w * w * kickX - 2 * .5 * w * kickV) * Math.min(dt, .033); kickX += kickV * Math.min(dt, .033);
    if (sh > 1e-4 || Math.abs(kickX) > 1e-4) { cam.rotateX(2.2 * D * sh * nz(clock * 18, 1) - kickX * D * (S.reduced ? .2 : 1)); cam.rotateY(2.2 * D * sh * nz(clock * 18, 2)); cam.rotateZ(3.5 * D * sh * nz(clock * 14, 3)); }
    // one small shadow map that follows the action, moved in whole texels so edges do not crawl
    const f = direct ? S.shadowTarget || view.target : view.target, st = 24 / sun.shadow.mapSize.x, r = new V3(1, 0, 0).cross(sunDir).normalize(); void r; const gx = Math.round(f.x / st) * st, gz = Math.round(f.z / st) * st; sun.target.position.set(gx, 0, gz); sun.position.copy(sun.target.position).addScaledVector(sunDir, 40); sun.target.updateMatrixWorld();
  }
  const pv = new V3(); function project(v) { pv.copy(v).project(cam); return { x: (pv.x + 1) / 2 * W, y: (1 - pv.y) / 2 * H, on: pv.z < 1 && Math.abs(pv.x) < 1.1 && Math.abs(pv.y) < 1.1 }; }

  /* ---------- quality ---------- */
  const LEVELS = [{ dpr: 2, shadow: 1024, visitors: true, fx: 1 }, { dpr: 1.4, shadow: 1024, visitors: true, fx: .7 }, { dpr: 1, shadow: 512, visitors: true, fx: .5 }, { dpr: .8, shadow: 0, visitors: false, fx: .4 }], qf = []; S.q = Object.assign({ level: 0 }, LEVELS[0]);
  let auto = false, slow = 0, acc = 0, cnt = 0;
  function setQuality(l) { l = clamp(l | 0, 0, 3); S.q = Object.assign({ level: l }, LEVELS[l]); if (R) { const on = S.q.shadow > 0; sun.castShadow = on; if (on && sun.shadow.mapSize.x !== S.q.shadow) { sun.shadow.mapSize.set(S.q.shadow, S.q.shadow); if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; } } resize(); } qf.forEach(f => f(S.q)); }
  function watch(ms) { if (!auto || ms > 400) return; acc += ms; cnt++; if (acc > 2500) { const a = acc / cnt; acc = cnt = 0; slow = a > 25 ? slow + 1 : 0; if (slow >= 2 && S.q.level < 3) { slow = 0; setQuality(S.q.level + 1); } } }

  function resize() { W = innerWidth || 1; H = innerHeight || 1; const was = S.portrait; S.portrait = W / H < .9; R.setPixelRatio(S.fixedDpr || Math.min(S.q.dpr, window.devicePixelRatio || 1)); R.setSize(W, H, false); cam.aspect = W / H; cam.updateProjectionMatrix(); if (was !== S.portrait) { fB = pick(shotName); Object.assign(fr, fB); fT = fD; } }
  function init(canvas_, o) {
    o = o || {}; toyGrade(); S.reduced = !!o.reducedMotion;
    R = S.renderer = new T.WebGLRenderer({ canvas: canvas_, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.preserve }); R.toneMapping = T.CustomToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.info.autoReset = false;
    scene = S.scene = new T.Scene(); cam = S.camera = new T.PerspectiveCamera(55, 1, .3, 900); hub = S.hub = new T.Group(); hub.name = 'hub'; scene.add(hub);
    hemi = S.hemi = new T.HemisphereLight('#BFE3FF', '#6E7F4A', FARM.hemi); sun = S.sun = new T.DirectionalLight('#FFF1D0', FARM.sun); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 8, far: 70 }); sun.shadow.normalBias = .05; sun.shadow.bias = -.0006; sun.shadow.radius = 4; scene.add(hemi, sun, sun.target);
    buildSky(); buildGround(); blobMesh = blobShadows(96); hub.add(blobMesh);
    addEventListener('resize', resize); setQuality(o.quality === undefined ? 0 : o.quality); resize(); shot('walk', 0); snap(); return S;
  }
  const snap = () => { hard = true; };
  let last = null;
  function report() { const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)), L = {}; scene.traverseVisible(o => { if (!o.isMesh || (o.frustumCulled && !f.intersectsObject(o))) return; const g = o.geometry, n = (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : g.isInstancedBufferGeometry ? g.instanceCount : 1); let p = o; while (p && !p.name) p = p.parent; const k = (p ? p.name : '?') + (o.castShadow ? ' +shadow' : ''); (L[k] || (L[k] = [k, 0, 0]))[1] += n; L[k][2]++; }); return Object.values(L).sort((a, b) => b[1] - a[1]); }
  function update(dt) { toyMaterial.time.value += dt; stepSky(dt); stepCam(dt); if (hub.visible) stepBlobs(); }
  function render() { R.info.reset(); R.render(scene, cam); last = { calls: R.info.render.calls, tris: R.info.render.triangles, tex: R.info.memory.textures, geo: R.info.memory.geometries }; const n = performance.now(); if (S._t) watch(n - S._t); S._t = n; }
  Object.assign(S, { init, update, render, resize, shot, snap, director: f => { direct = f; if (!f) { hard = true; } }, shake: t => { trauma = Math.min(1, trauma + t); }, kick: d => { kickV += d * 60; }, project, dim, setSky, bakeGround, blob, setQuality, autoQuality: v => { auto = v; }, onQuality: f => { qf.push(f); }, info: () => last, report });
  EGG.stage = S;
})();
