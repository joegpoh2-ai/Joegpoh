/* stage.js - renderer, light, sky, studded lawn, camera, world text, quality steps, blob shadows.  window.EGG.stage
   Nothing runs until init().

   init(canvas, { quality, reducedMotion })
   ready                         Promise: resolves when the text font is in (labels draw from then on). Await it before the first picture
   update(dt)                    camera, sun follow, wind, blobs, text. Call once a frame, AFTER the actors moved
   render()
   scene, camera, renderer       three objects.  hub: Group that holds everything on the ground (flight may hide it)
   resize()                      called by itself on window resize

   CAMERA  camera looks towards -z when yaw = 0
   view                          { target: Vector3 (feet of who we follow), yaw, pitch }  write these; yaw/pitch are smoothed.  pitch null = the framing's own
   shot(name | {dist,fov,pitch,yaw,lookY,side,at}, ms)   blend to a framing (ms 450, 0 = cut).  yaw given = absolute, undefined = keep the player's yaw.  `base` picks a framing to start from
        follow (= walk)          behind and above, whole park in view. Distance follows the screen shape
        lift                     closer and lower, from behind, so the weight fills the picture
        liftfront                the same from the front (menus, title screen)
        meter                    film shot for the throw: low, from the front, hero left of the middle, colossal pets behind. Use meter(hero) below
        buy                      close-up of the next weight over its ring. Use buy() below
        hatch, shop, pen, wide
        side                     moves the picture sideways: > 0 puts the target left of the middle
        at: Vector3              look here instead of at view.target
   meter(heroGroup, ms)          turns the hero to the camera and sets the meter shot. -> { yaw } (camera yaw). End with shot('follow') and view.yaw = what you want
   buy(ms)                       close-up of the next weight. Hides the hero, who would stand in the picture; the next shot() or director() brings him back
   snap()                        no smoothing on the next frame (teleport, first frame)
   director(fn | null, ms)       fn(camera, dt) takes the camera over completely (flight). With ms the picture glides from where it is now into fn's camera,
                                 and director(null, ms) glides back to the followed hero.  shake and kick still apply
   pose()                        { pos, quat, fov } of the camera now (for a flight that starts from the park view)
   shake(trauma 0..1)            adds trauma, rotation only.  kick(degrees)  one spring kick downwards.  punch(k)  short zoom-in, k .05 to .2
   portrait, aspect              updated on resize
   project(vec3) -> {x, y, on}   css pixels, for UI labels

   TEXT IN THE WORLD  one draw call for every letter in the game; Montserrat 900, thick dark edge
   label({ pos | follow, dy, size, yaw, minPx, maxPx, far, near, bias, alpha, align, hidden }, lines) -> L
        lines        'text' | [line, …]; a line = { t, c, c2, o, s } or [run, run, …] with runs { t, c, c2, o }.  c top colour, c2 bottom colour, o edge colour, s size of this line (1)
        icons        letters in ICON: ICON.paw  ICON.down  ICON.up  ICON.clover  ICON.coin  ICON.lock  ICON.star
        size         height of a capital letter in world units.  minPx / maxPx keep it readable: capital height in css pixels
        yaw          undefined = always faces the camera; a number = painted on a board that faces that way
        far, near    fades out beyond far / closer than near
   L.set(lines)  L.pos  L.scale  L.alpha  L.hidden  L.remove()      set() with the same text costs nothing

   LIGHT AND SKY
   dim(level 0..1, ms, {x,z,r,color})   stage light: 1 normal, .45 for hatch. The optional pool of light stays bright on the ground
   setSky({horizon, mid, top, stars, clouds, sunDisc, fogNear, fogFar, fog, sun, hemi}, ms)   blends; setSky(null, ms) returns to the park sky (PARK)
   sun, hemi                     the two lights.  sunDir: unit vector towards the sun

   GROUND
   HALF_PARK, TILE               the lawn is a square of +-46 units, one checker square is 2.875 (4 x 4 studs)
   bakeGround(objects)           paints soft sun shadows and contact shade of static objects into the lawn (once, after the world is built)
   blob(opts) -> handle          soft round shadow. opts { follow: Object3D | null, r, d, x, z, k }. handle.x .z .r .y .on ; handle.remove()

   QUALITY   q = { level, dpr, shadow, visitors, fx, relief }.  setQuality(0 best … 3), autoQuality(on), onQuality(fn)
   info()                        { calls, tris, tex, geo } of the last frame.  report() -> [name, triangles, shadow?] of what is in view, heaviest first */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE;
  const C = h => new T.Color(h), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, V3 = T.Vector3;
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const PARK_HALF = 46, HALF = 60, TILE = PARK_HALF / 16;           // lawn half size; half size of the shade map; one checker square
  const PARK = { horizon: '#7FD6F4', mid: '#2A9DF0', top: '#0568DC', stars: 0, clouds: 1, sunDisc: 1, fog: '#5FB6F2', fogNear: 95, fogFar: 520, sun: 2.5, hemi: 1.12 };
  /* framings: [wide phone 2.2 : 1, tablet 1.4 : 1, upright]. Everything in between is blended by the screen shape */
  const SHOTS = {
    follow: [{ dist: 17.5, fov: 62, pitch: .17, lookY: 4.6 }, { dist: 31, fov: 66, pitch: .185, lookY: 5.2 }, { dist: 35, fov: 72, pitch: .205, lookY: 7.6 }],
    lift: [{ dist: 13.4, fov: 56, pitch: .13, lookY: 3.2 }, { dist: 15.4, fov: 58, pitch: .14, lookY: 3.2 }, { dist: 21, fov: 66, pitch: .17, lookY: 4.4 }],
    meter: [{ dist: 10.4, fov: 48, pitch: -.03, lookY: 3.5, side: 2.6 }, { dist: 12.6, fov: 50, pitch: -.03, lookY: 3.4, side: 2.2 }, { dist: 16.5, fov: 56, pitch: -.02, lookY: 3.3, side: 1.1 }],
    buy: [{ dist: 12.4, fov: 50, pitch: .04, lookY: 3.7 }, { dist: 13.6, fov: 54, pitch: .04, lookY: 3.8 }, { dist: 18, fov: 62, pitch: .04, lookY: 4.2 }],
    hatch: [{ dist: 10, fov: 45, pitch: .12, lookY: 2.4 }, { dist: 11, fov: 46, pitch: .12, lookY: 2.5 }, { dist: 14, fov: 52, pitch: .14, lookY: 2.6 }],
    shop: [{ dist: 15, fov: 52, pitch: .13, lookY: 4.4 }, { dist: 17, fov: 54, pitch: .15, lookY: 4.4 }, { dist: 20, fov: 62, pitch: .17, lookY: 4 }],
    pen: [{ dist: 26, fov: 54, pitch: .36, lookY: 1.5 }, { dist: 29, fov: 56, pitch: .38, lookY: 1.5 }, { dist: 34, fov: 64, pitch: .42, lookY: 1.5 }],
    wide: [{ dist: 34, fov: 66, pitch: .34, lookY: 4 }, { dist: 37, fov: 68, pitch: .36, lookY: 4 }, { dist: 40, fov: 74, pitch: .38, lookY: 4 }]
  };
  SHOTS.walk = SHOTS.follow; SHOTS.liftfront = SHOTS.lift;
  const S = { HALF_PARK: PARK_HALF, RADIUS: PARK_HALF, TILE, PARK, SHOTS, portrait: false, aspect: 1, reduced: false };
  const sunDir = S.sunDir = new V3(-.44, .84, .36).normalize();         // over the viewer's left shoulder, 56 degrees up
  let R, scene, cam, sun, hemi, hub, W = 1, H = 1;

  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

  /* ---------- the lawn: moulded two-tone checker with raised studs ---------- */
  /* One stud in its cell: R, G slope (x, z), B height, A shade in the groove round its foot. Repeats, and its mip levels run to flat, so far away it is calm by itself. */
  function studTexture() {
    const n = 256, D = new Uint8Array(n * n * 4), half = .255, cr = .115, bev = .062;
    const sd = (x, y) => { const qx = Math.abs(x) - half + cr, qy = Math.abs(y) - half + cr; return Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - cr; };
    const hgt = (x, y) => { const d = sd(x, y), t = clamp(.5 - d / bev, 0, 1); return t * t * (3 - 2 * t) * (1 - .10 * clamp(1 + d * 5, 0, 1)); };   // rounded shoulder, a hair of a dish on top
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = (i + .5) / n - .5, y = (j + .5) / n - .5, e = .012, d = sd(x, y), o = (j * n + i) * 4;
      D[o] = clamp(.5 - (hgt(x + e, y) - hgt(x - e, y)) * .5, 0, 1) * 255; D[o + 1] = clamp(.5 - (hgt(x, y + e) - hgt(x, y - e)) * .5, 0, 1) * 255; D[o + 2] = hgt(x, y) * 255; D[o + 3] = (d < -.01 ? 1 : 1 - Math.exp(-Math.pow((d + .01) / .07, 1.2))) * 255; }
    const t = new T.DataTexture(D, n, n, T.RGBAFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = Math.min(16, R.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t;
  }
  function noiseTexture() { // soft blotches, tiles
    const n = 128, P = 6, lat = [0, 1, 2].map(o => Array.from({ length: (P << o) * (P << o) }, rnd)), D = new Uint8Array(n * n * 4);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let s = 0, w = .55; for (let o = 0; o < 3; o++) { const m = P << o, u = x / n * m, v = y / n * m, i = u | 0, j = v | 0, fx = u - i, fy = v - j, sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy), L = lat[o], q = (a, b) => L[(a % m) + (b % m) * m]; s += w * lerp(lerp(q(i, j), q(i + 1, j), sx), lerp(q(i, j + 1), q(i + 1, j + 1), sx), sy); w *= .5; } const v = clamp((s / .9625 - .5) * 1.7 + .5, 0, 1) * 255, k = (y * n + x) * 4; D[k] = D[k + 1] = D[k + 2] = v; D[k + 3] = 255; }
    const t = new T.DataTexture(D, n, n, T.RGBAFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.needsUpdate = true; return t;
  }
  const LAWN = `uniform sampler2D uStud, uNoise, uShadeMap; uniform vec3 uGA, uGB, uPave, uRoad, uPoolCol; uniform vec4 uPool; uniform vec2 uSunXZ; uniform vec3 uSunV; uniform float uRelief, uDay; varying vec3 vWp; vec3 lawnAdd = vec3( 0.0 ), lawnFull = vec3( 0.0 );
float checker( vec2 p, vec2 w ) { w += 0.004; vec2 i = 2.0 * ( abs( fract( ( p - 0.5 * w ) * 0.5 ) - 0.5 ) - abs( fract( ( p + 0.5 * w ) * 0.5 ) - 0.5 ) ) / w; return 0.5 - 0.5 * i.x * i.y; }   // area-filtered: never shimmers
float band( float x, float a, float b, float w ) { return smoothstep( a - w, a + w, x ) - smoothstep( b - w, b + w, x ); }
`;
  const GROUND = `{
	vec2 p = vWp.xz, ap = abs( p ); float edge = max( ap.x, ap.y ); vec3 Vw = normalize( cameraPosition - vWp ); float camD = distance( cameraPosition, vWp ), lo = texture2D( uNoise, p * 0.011 ).r, mid = texture2D( uNoise, p * 0.067 + 0.3 ).r;
	const float pitch = ${(TILE / 4).toFixed(6)};
	vec2 uv = p / pitch, gx = dFdx( uv ), gy = dFdy( uv ); float fw = max( length( gx ), length( gy ) ), near = clamp( 1.55 - fw * 2.6, 0.0, 1.0 );
	vec2 q = uv; if ( uRelief > 0.5 && fw < 0.3 ) { vec2 step2 = Vw.xz / max( Vw.y, 0.28 ) * 0.13; float hh = textureGrad( uStud, q + 0.5 + step2 * 0.5, gx, gy ).b; for ( int i = 0; i < 3; i++ ) { hh = mix( hh, textureGrad( uStud, uv + step2 * hh + 0.5, gx, gy ).b, 0.65 ); } q = uv + step2 * hh; }   // the studs really stand up: a ray that meets a stud meets it nearer to you
	vec4 st = textureGrad( uStud, q + 0.5, gx, gy ); vec2 sl = ( st.rg - 0.5 ) * 2.0;
	float ck = checker( uv / 4.0, fwidth( uv ) / 4.0 ); vec3 g = mix( uGB, uGA, ck );
	vec2 id = floor( uv / 4.0 ); float r = fract( sin( dot( id, vec2( 12.99, 78.23 ) ) ) * 43758.5 ); g *= 1.0 + ( r - 0.5 ) * 0.05 * near + ( lo - 0.5 ) * 0.10 + ( mid - 0.5 ) * 0.05;
	float lit = dot( sl, uSunXZ ); g *= 1.0 - 0.62 * saturate( -lit * 1.25 ) * near; g = mix( g, g * 1.06 + vec3( 0.20, 0.26, 0.03 ), saturate( lit * 1.2 ) * 0.85 * near );   // sun side of a stud catches light, the other side drops
	g *= mix( 1.0, 0.74 + 0.26 * st.a, near ); g *= 1.0 + ( st.b - 0.25 ) * 0.07 * near;
	vec3 hv = normalize( uSunV + Vw ); vec3 sn = normalize( vec3( sl.x * 0.9, 1.0, sl.y * 0.9 ) ); lawnAdd += vec3( 0.75, 1.0, 0.45 ) * pow( saturate( dot( sn, hv ) ), 48.0 ) * 0.16 * near;
	g *= 1.0 - 0.16 * smoothstep( ${(PARK_HALF - 5).toFixed(1)}, ${PARK_HALF.toFixed(1)}, edge );
	// outside the wall: pavement, a ring road with dashes, then blocks of grass and paving under the towers
	if ( edge > ${(PARK_HALF + .2).toFixed(1)} ) {
		float w = fwidth( edge ) + 0.02; vec3 pave = uPave * ( 0.94 + 0.10 * checker( p / 3.0, fwidth( p ) / 3.0 ) ) * ( 0.95 + 0.1 * mid ); vec3 road = uRoad * ( 0.94 + 0.12 * mid );
		float along = ap.x > ap.y ? p.y : p.x; float dash = band( edge, 60.8, 61.2, w ) * band( fract( along / 6.0 ), 0.2, 0.75, fwidth( along ) / 6.0 + 0.01 ); road = mix( road, vec3( 0.86, 0.90, 0.95 ), max( dash, band( edge, 55.4, 55.75, w ) + band( edge, 66.25, 66.6, w ) ) );
		vec3 block = mix( pave, mix( uGB, uGA, ck ) * 0.86, band( edge, 74.0, 400.0, 0.4 ) * step( 0.5, fract( ( p.x + p.y ) / 46.0 + lo * 0.4 ) ) );
		g = mix( pave, road, band( edge, 54.6, 67.4, w ) ); g = mix( g, block, smoothstep( 67.4 - w, 67.4 + w, edge ) ); lawnAdd *= 0.0;
	}
	vec4 sh = texture2D( uShadeMap, p / ${(HALF * 2).toFixed(1)} + 0.5 ); sh *= step( edge, ${HALF.toFixed(1)} );
	toyLit = 1.0 - sh.r * 0.62; lawnAdd *= 1.0 - sh.r; g *= mix( vec3( 1.0 ), vec3( 0.34, 0.52, 0.40 ), saturate( sh.g * 0.95 ) );
	float pool = smoothstep( uPool.z, uPool.z * 0.25, distance( p, uPool.xy ) ) * uPool.w; lawnAdd += g * uPoolCol * pool; diffuseColor.rgb *= g; lawnFull = g;
}`;
  let U = null, ground = null, tufts = null, shadeRT = null;
  function buildGround() {
    const flat = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); flat.needsUpdate = true;
    U = S.lawnU = { uStud: { value: studTexture() }, uNoise: { value: noiseTexture() }, uShadeMap: { value: flat }, uGA: { value: C('#7AF30A') }, uGB: { value: C('#54E40A') }, uPave: { value: C('#C3CEDF') }, uRoad: { value: C('#4B5B86') }, uPool: { value: new T.Vector4(0, 0, 1, 0) }, uPoolCol: { value: C('#ffe9b0') }, uSunXZ: { value: new T.Vector2(sunDir.x, sunDir.z).normalize() }, uSunV: { value: sunDir }, uRelief: { value: 1 }, uDay: { value: 1 } };
    const m = toyMaterial({ gloss: 0, rimAmt: 0, sssAmt: 0, wrap: .3, shade: '#57c79a', shadeAmt: .35, uniforms: U, key: 'lawn', pars: LAWN, frag: GROUND, vertPars: 'varying vec3 vWp;\n', vert: 'vWp = ( modelMatrix * vec4( position, 1.0 ) ).xyz;\n' });
    const obc = m.onBeforeCompile; m.onBeforeCompile = s => { obc(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'outgoingLight = mix( outgoingLight, lawnFull * 0.92 * uDay, 0.36 ) + lawnAdd;\n#include <opaque_fragment>'); };
    ground = new T.Mesh(new T.PlaneGeometry(900, 900, 6, 6).rotateX(-Math.PI / 2), m); ground.receiveShadow = true; ground.name = 'ground'; hub.add(ground); buildTufts();
  }
  /* fat rounded leaves in clumps along the foot of the wall */
  function buildTufts() {
    const pos = [], nor = [], ix = [], up = [], bl = [[0, 0, 1.15, .06, .32], [-.36, .1, .84, -.5, .28], [.38, .06, .92, .52, .29], [.1, .32, .6, .2, .27], [-.62, .24, .48, -.7, .24]];
    const prof = [[.6, 0], [1, .42], [.8, .8]];
    bl.forEach(([x, z, h, l, w], n) => { const a = (n * 1.7 % 1 - .5) * .9, cx = Math.cos(a), cz = Math.sin(a), b0 = pos.length / 3;
      prof.forEach(([k, y]) => { const c = l * y * y * h; for (const s of [-1, 0, 1]) { const bulge = s ? 0 : .5 * w * k; pos.push(x + s * w * k * cx + c - bulge * cz, y * h, z + s * w * k * cz + bulge * cx); const v = new V3(s * .8 * cx - .5 * cz, .55, s * .8 * cz + .5 * cx).normalize(); nor.push(v.x, v.y, v.z); up.push(y); } });
      pos.push(x + l * h, h, z); nor.push(0, 1, 0); up.push(1); const m = prof.length; for (let r = 0; r < m - 1; r++) for (let s = 0; s < 2; s++) { const i = b0 + r * 3 + s; ix.push(i, i + 1, i + 3, i + 1, i + 4, i + 3); } const t = b0 + (m - 1) * 3; ix.push(t, t + 1, t + 3, t + 1, t + 2, t + 3); });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); g.setAttribute('aUp', new T.Float32BufferAttribute(up, 1)); g.setIndex(ix);
    const m = toyMaterial({ gloss: .2, rimAmt: .1, sssAmt: 0, wrap: .7, shade: '#57c79a', shadeAmt: .35, side: T.DoubleSide, sway: .03, key: 'tuft', pars: 'varying float vUp;\n', vertPars: 'attribute float aUp; varying float vUp;\n', vert: 'vUp = aUp;\n', frag: 'diffuseColor.rgb = mix( vec3( 0.004, 0.20, 0.012 ), mix( vec3( 0.012, 0.55, 0.006 ), vec3( 0.14, 0.86, 0.004 ), smoothstep( 0.35, 1.0, vUp ) ), smoothstep( 0.0, 0.45, vUp ) );' });
    const obc = m.onBeforeCompile; m.onBeforeCompile = s => { obc(s); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize( vNormal );'); };
    const M = new T.Matrix4(), Q = new T.Quaternion(), L = [], Y = new V3(0, 1, 0);
    for (let side = 0; side < 4; side++) for (let t = -PARK_HALF + 1; t < PARK_HALF - 1; t += 1.1 + rnd() * 1.8) { if (Math.sin(t * .55 + side * 2) + Math.sin(t * 1.3) * .6 < -.35) continue; const d = PARK_HALF - .5 - rnd() * rnd() * 1.5, a = side * Math.PI / 2, x = Math.cos(a) * d - Math.sin(a) * t, z = Math.sin(a) * d + Math.cos(a) * t, s = .8 + rnd() * .75; Q.setFromAxisAngle(Y, -a - Math.PI / 2 + (rnd() - .5) * 1.4); L.push(M.clone().compose(new V3(x, -.05, z), Q, new V3(s, s * (.8 + rnd() * .5), s))); }
    for (let i = L.length - 1; i > 0; i--) { const j = rnd() * (i + 1) | 0, q = L[i]; L[i] = L[j]; L[j] = q; } L.length = Math.ceil(L.length * .55);                       // thinned evenly: the triangles are worth more in the pets
    tufts = new T.InstancedMesh(g, m, L.length); L.forEach((q, i) => tufts.setMatrixAt(i, q)); tufts.frustumCulled = false; tufts.name = 'tufts'; tufts.receiveShadow = false; hub.add(tufts); S.tufts = tufts;
  }

  /* ---------- static shade, rendered once: real shadows of the buildings, softer the higher the caster, plus contact shade ---------- */
  function bakeGround(objects, size) {
    size = size || (S.q.level > 1 ? 1024 : 2048); const quad = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), opt = { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, generateMipmaps: false }, A = new T.WebGLRenderTarget(size, size, opt), B = new T.WebGLRenderTarget(size, size, opt), OUT = new T.WebGLRenderTarget(size, size, opt), s2 = new T.Scene(), keep = R.getRenderTarget(), tm = R.toneMapping, cc = R.getClearColor(new T.Color()), ca = R.getClearAlpha(); R.toneMapping = T.NoToneMapping; R.setClearColor(0, 1);
    const cast = new T.ShaderMaterial({ side: T.DoubleSide, depthTest: false, depthWrite: false, blending: T.CustomBlending, blendEquation: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, uniforms: { uS: { value: sunDir }, uMode: { value: 0 } },
      vertexShader: `uniform vec3 uS; uniform float uMode; varying float vY; void main(){ vec4 p = vec4( position, 1.0 );\n#ifdef USE_INSTANCING\n p = instanceMatrix * p;\n#endif\n p = modelMatrix * p; vY = p.y; vec2 q = p.xz - uS.xz / uS.y * max( 0.0, p.y ) * ( 1.0 - uMode ); gl_Position = vec4( q.x / ${HALF.toFixed(1)}, q.y / ${HALF.toFixed(1)}, 0.0, 1.0 ); }`,
      fragmentShader: 'uniform float uMode; varying float vY; void main(){ if ( uMode > 0.5 ) { float k = 1.0 - vY / 1.5; if ( k <= 0.0 ) discard; gl_FragColor = vec4( 0.0, 0.0, k * k * ( 3.0 - 2.0 * k ), 1.0 ); } else { if ( vY < 0.03 ) discard; gl_FragColor = vec4( 1.0, clamp( vY / 16.0, 0.0, 1.0 ), 0.0, 1.0 ); } }' });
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
  /* 2 x 2 cells of cumulus, modelled: a heap of balls melted together, lit by the park's sun, blue bounce below. No outlines, no flat shapes. */
  function cloudSheet() {
    const n = 512, HH = 256, out = canvas(n * 2, HH * 2), x2 = out.getContext('2d'), K = .085, l = new V3(-.55, .66, .52).normalize();
    const cell = (ox, oy, big, s0) => { seed = s0; const B = []; for (const [x, y, r] of big) { B.push([x, y, 0, r]); const m = 4 + Math.round(r / 14); for (let i = 0; i < m; i++) { const a = -.1 - (i + .15 + rnd() * .7) / m * 2.9, q = .62 + rnd() * .3, z = Math.sqrt(1 - q * q); B.push([x + Math.cos(a) * r * q, y + Math.sin(a) * r * q, z * r * .8, r * (.34 + rnd() * .2)]); } }
      const A = new Float32Array(n * HH); for (const [x, y, z, r] of B) for (let j = Math.max(0, y - r | 0); j < Math.min(HH, y + r + 1); j++) for (let i = Math.max(0, x - r | 0); i < Math.min(n, x + r + 1); i++) { const d = r * r - (i - x) * (i - x) - (j - y) * (j - y); if (d > 0) A[j * n + i] += Math.exp(K * (z + Math.sqrt(d))); }
      const h = (i, j) => { const a = A[clamp(j, 0, HH - 1) * n + clamp(i, 0, n - 1)]; return a > 1 ? Math.log(a) / K : 0; }, im = x2.createImageData(n, HH), D = im.data, N = new V3(), top = [255, 255, 255], sh = [150, 196, 246], bn = [112, 168, 240];
      for (let j = 0; j < HH; j++) for (let i = 0; i < n; i++) { const c = h(i, j), o = (j * n + i) * 4; if (!c) continue; N.set(h(i - 2, j) - h(i + 2, j), h(i, j + 2) - h(i, j - 2), 4.6).normalize(); const li = clamp(N.dot(l) * .78 + .34, 0, 1), base = clamp((j - 150) / 88, 0, 1), k = clamp(li * li * (3 - 2 * li) * 1.12 - base * .42, 0, 1); for (let q = 0; q < 3; q++) D[o + q] = lerp(lerp(sh[q], bn[q], base), top[q], k); const flat = 1 - clamp((j - 222) / 16, 0, 1); D[o + 3] = 255 * clamp(c / 16, 0, 1) * flat; }
      x2.putImageData(im, ox, oy); };
    cell(0, 0, [[70, 206, 34], [118, 180, 46], [176, 146, 60], [244, 110, 74], [312, 140, 62], [368, 170, 50], [420, 200, 36], [240, 190, 62], [330, 198, 48], [160, 200, 44]], 101);
    cell(n, 0, [[60, 212, 26], [104, 196, 36], [156, 178, 44], [214, 168, 46], [276, 144, 56], [334, 158, 52], [390, 186, 42], [440, 208, 28], [250, 200, 46]], 57);
    cell(0, HH, [[120, 210, 26], [160, 192, 38], [214, 170, 50], [270, 184, 44], [318, 200, 34], [356, 214, 24]], 911);
    cell(n, HH, [[90, 212, 24], [130, 200, 32], [186, 186, 40], [250, 196, 36], [300, 178, 46], [360, 196, 36], [404, 212, 24]], 33);
    const t = new T.CanvasTexture(out); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
  }
  function buildSky() {
    cur = {}; for (const k in PARK) cur[k] = typeof PARK[k] === 'string' ? C(PARK[k]) : PARK[k];
    SU = { uHor: { value: cur.horizon }, uMid: { value: cur.mid }, uTop: { value: cur.top }, uStars: { value: 0 }, uSunK: { value: 1 }, uSunD: { value: sunDir }, uDim: { value: 1 }, uTime: toyMaterial.time };
    sky = new T.Mesh(new T.SphereGeometry(400, 16, 12), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: SU, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 ); }',
      fragmentShader: `varying vec3 d; uniform vec3 uHor, uMid, uTop, uSunD; uniform float uStars, uDim, uTime, uSunK; float h3( vec3 p ){ p = fract( p * 0.3183 + 0.1 ); p *= 17.0; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
void main(){ vec3 n = normalize( d ); float e = asin( clamp( n.y, -1.0, 1.0 ) ) * 57.2958;            // degrees above the horizon
	vec3 c = mix( uHor, uMid, smoothstep( -2.0, 20.0, e ) ); c = mix( c, uTop, smoothstep( 10.0, 52.0, e ) );
	float s = dot( n, uSunD ), ring = acos( clamp( s, -1.0, 1.0 ) ) * 57.2958; c += uSunK * ( vec3( 1.0, 0.93, 0.70 ) * smoothstep( 5.2, 4.6, ring ) + vec3( 0.55, 0.50, 0.30 ) * exp( -max( 0.0, ring - 4.6 ) * 0.16 ) + vec3( 0.16, 0.14, 0.06 ) * exp( -ring * 0.035 ) );   // the sun: a clean disc in a soft glow
	if ( uStars > 0.01 ) { vec3 g = n * 62.0, id = floor( g ), f = fract( g ) - 0.5; float r = h3( id ); vec3 o = ( vec3( h3( id + 7.1 ), h3( id + 3.7 ), h3( id + 9.2 ) ) - 0.5 ) * 0.5; float dd = length( f - o );
	c += step( 0.955, r ) * smoothstep( 0.17 * ( 0.45 + h3( id + 1.3 ) ), 0.02, dd ) * ( 0.75 + 0.25 * sin( uTime * 1.6 + r * 900.0 ) ) * uStars * smoothstep( 8.0, 26.0, e ); }
	c *= mix( vec3( 0.20, 0.14, 0.46 ), vec3( 1.0 ), uDim ); gl_FragColor = vec4( c, 1.0 );
	#include <colorspace_fragment>
	gl_FragColor.rgb += ( h3( gl_FragCoord.xyz ) - 0.5 ) / 255.0; }` }));
    sky.renderOrder = -20; sky.frustumCulled = false; sky.name = 'sky'; scene.add(sky);
    // clouds: one instanced draw. [azimuth from -z in degrees (right +), elevation, width in degrees, cell, alpha]
    const L = [[-64, 16, 34, 0], [-30, 27, 30, 1], [4, 19, 22, 2], [26, 31, 36, 0], [52, 15, 28, 3], [88, 24, 40, 1], [120, 14, 26, 2], [150, 29, 38, 0], [-172, 17, 34, 1], [-140, 26, 30, 3], [-104, 21, 38, 0], [-8, 44, 30, 3], [70, 46, 34, 2], [-80, 48, 32, 1], [170, 50, 34, 0], [-48, 8, 16, 2], [38, 9, 18, 1], [105, 8, 18, 3], [-125, 9, 18, 0]];
    const g = new T.PlaneGeometry(1, .5), A = new Float32Array(L.length * 4), B = new Float32Array(L.length); L.forEach((l, i) => { A.set([l[0] * Math.PI / 180, l[1] * Math.PI / 180, l[2] * Math.PI / 180, l[3]], i * 4); B[i] = .5 + (i * .37 % 1); }); const ig = new T.InstancedBufferGeometry(); ig.index = g.index; ig.attributes.position = g.attributes.position; ig.attributes.uv = g.attributes.uv; ig.setAttribute('aA', new T.InstancedBufferAttribute(A, 4)); ig.setAttribute('aB', new T.InstancedBufferAttribute(B, 1)); ig.instanceCount = L.length;
    SU.uClouds = { value: 1 }; SU.uSheet = { value: cloudSheet() };
    puffs = new T.Mesh(ig, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: SU, vertexShader: `attribute vec4 aA; attribute float aB; varying vec2 v; varying float vE; uniform float uTime; void main(){ float az = aA.x + uTime * 0.0016 * aB; vec3 f = vec3( sin( az ) * cos( aA.y ), sin( aA.y ), -cos( az ) * cos( aA.y ) ), r = vec3( cos( az ), 0.0, sin( az ) ), u = cross( r, f ); float w = tan( aA.z * 0.5 ) * 2.0;
	vec3 p = ( f + r * position.x * w + u * position.y * w ) * 390.0; vE = p.y; v = vec2( uv.x * 0.5 + mod( aA.w, 2.0 ) * 0.5, uv.y * 0.5 + ( 1.0 - floor( aA.w * 0.5 ) ) * 0.5 ); gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * p, 1.0 ); gl_Position.z = gl_Position.w * 0.99999; }`,
      fragmentShader: `uniform sampler2D uSheet; uniform vec3 uHor; uniform float uDim, uClouds; varying vec2 v; varying float vE; void main(){ vec4 t = texture2D( uSheet, v ); vec3 c = mix( mix( uHor, t.rgb, 0.35 ), t.rgb, smoothstep( 0.0, 90.0, vE ) ); c *= mix( vec3( 0.20, 0.14, 0.46 ), vec3( 1.0 ), uDim ); gl_FragColor = vec4( c, t.a * uClouds );
	#include <colorspace_fragment>
}` })); puffs.renderOrder = -19; puffs.frustumCulled = false; puffs.name = 'clouds'; scene.add(puffs);
    scene.fog = new T.Fog(PARK.fog, PARK.fogNear, PARK.fogFar);
  }
  const snapSky = () => { const o = {}; for (const k in cur) o[k] = cur[k].isColor ? cur[k].clone() : cur[k]; return o; };
  function setSky(o, ms) { from = snapSky(); to = {}; const s = Object.assign({}, PARK, o); for (const k in PARK) to[k] = typeof s[k] === 'number' ? s[k] : new T.Color(s[k]); skyT = 0; skyD = (ms || 0) / 1000; if (!skyD) { stepSky(1); } }
  let dimV = 1, dimFrom = 1, dimTo = 1, dimT = 1, dimD = 1, poolTo = 0;
  function dim(level, ms, pool) { dimFrom = dimV; dimTo = level; dimD = Math.max(.001, (ms || 200) / 1000); dimT = 0; if (pool) { U.uPool.value.set(pool.x, pool.z, pool.r || 6, U.uPool.value.w); if (pool.color) U.uPoolCol.value.set(pool.color); } poolTo = pool ? (pool.k || .55) : 0; }
  function stepSky(dt) {
    if (to) { skyT += dt; const k = skyD ? clamp(skyT / skyD, 0, 1) : 1; for (const n in to) { if (to[n].isColor) cur[n].copy(from[n]).lerp(to[n], k); else cur[n] = lerp(from[n], to[n], k); } if (k >= 1) to = null; }
    if (dimT < 1) { dimT = Math.min(1, dimT + dt / dimD); const k = dimT * dimT * (3 - 2 * dimT); dimV = lerp(dimFrom, dimTo, k); U.uPool.value.w = lerp(U.uPool.value.w, poolTo, k); }
    SU.uStars.value = cur.stars + (1 - dimV) * .8; SU.uSunK.value = cur.sunDisc * dimV; SU.uClouds.value = cur.clouds; SU.uDim.value = dimV; puffs.visible = cur.clouds > .01; scene.fog.color.copy(cur.fog).multiplyScalar(dimV); scene.fog.near = cur.fogNear; scene.fog.far = cur.fogFar; U.uDay.value = dimV; sun.intensity = cur.sun * dimV; hemi.intensity = cur.hemi * lerp(.6, 1, dimV);
  }

  /* ---------- blobs ---------- */
  let blobMesh; const blobs = []; const bm = new T.Matrix4(), wp = new V3();
  function blob(o) { const b = Object.assign({ follow: null, x: 0, z: 0, y: 0, r: 1, d: 0, k: 1, on: true }, o); b.remove = () => { const i = blobs.indexOf(b); if (i >= 0) blobs.splice(i, 1); }; blobs.push(b); return b; }
  function stepBlobs() { let n = 0; for (const b of blobs) { if (!b.on || n >= 96) continue; let h = 0; if (b.follow) { if (!b.follow.visible || !b.follow.parent) continue; b.follow.getWorldPosition(wp); b.x = wp.x; b.z = wp.z; b.y = EGG.world && EGG.world.floorAt ? EGG.world.floorAt(b.x, b.z) : 0; h = Math.max(0, wp.y - b.y); } const s = b.k * 2.3 / (1 + h * .16); if (h > 26) continue; bm.makeScale(b.r * s, 1, (b.d || b.r) * s); bm.setPosition(b.x, b.y + .03, b.z); blobMesh.setMatrixAt(n++, bm); } blobMesh.count = n; blobMesh.instanceMatrix.needsUpdate = true; }

  /* ---------- text in the world ---------- */
  const ICON = S.ICON = { paw: '\uE001', down: '\uE002', up: '\uE003', clover: '\uE004', coin: '\uE005', lock: '\uE006', star: '\uE007' }, INK = '#150C2B';
  const FS = 100, CAP = .70, PADX = 22, ROW = 158, BASE = 116, TW = 2048, TH = 1024, NL = 256, MAXQ = 4096;   // font size in the atlas, Montserrat's capital height, cell padding, row height, baseline in the row
  const glyph = {}; let textMesh = null, LT = null, LD = null, textDirty = true, textOn = false; const labels = [], slots = []; for (let i = NL - 1; i >= 0; i--) slots.push(i);
  function glyphAtlas() { // R = the letter, G = the letter with its thick edge
    const c = canvas(TW, TH), x = c.getContext('2d'), F = '900 ' + FS + 'px EggWorld, Montserrat, "Arial Black", sans-serif'; x.fillStyle = '#000'; x.fillRect(0, 0, TW, TH); x.font = F; x.textBaseline = 'alphabetic'; x.lineJoin = x.lineCap = 'round'; x.globalCompositeOperation = 'lighter';
    let px = 0, py = 0; const E = 27, chars = []; for (let i = 33; i < 127; i++) chars.push(String.fromCharCode(i)); chars.push('×', '∞', '…', '’', '·');
    const put = (ch, w, paint) => { const cw = Math.ceil(w + PADX * 2); if (px + cw > TW) { px = 0; py += ROW; } const ox = px + PADX, oy = py + BASE; x.save(); x.beginPath(); x.rect(px, py, cw, ROW); x.clip(); paint(ox, oy); x.restore(); glyph[ch] = { u: px / TW, v: 1 - (py + ROW) / TH, uw: cw / TW, vh: ROW / TH, w: cw / FS, h: ROW / FS, adv: w / FS }; px += cw; };
    for (const ch of chars) put(ch, x.measureText(ch).width, (ox, oy) => { x.fillStyle = '#ff0000'; x.fillText(ch, ox, oy); x.globalCompositeOperation = 'lighten'; x.strokeStyle = x.fillStyle = '#00ff00'; x.lineWidth = E; x.strokeText(ch, ox, oy); x.strokeText(ch, ox, oy + 5); x.globalCompositeOperation = 'lighter'; x.fillStyle = '#ff0000'; x.fillText(ch, ox, oy); });
    const P = { [ICON.paw]: [84, p => { p.ellipse(42, -20, 24, 20, 0, 0, 7); p.closePath(); for (const [a, b, r, s, t] of [[12, -42, 9.5, 13, -.5], [31, -62, 10, 14, -.12], [54, -62, 10, 14, .12], [73, -42, 9.5, 13, .5]]) { p.moveTo(a + r, b); p.ellipse(a, b, r, s, t, 0, 7); p.closePath(); } }],
      [ICON.down]: [104, p => { const s = [[34, -88], [70, -88], [70, -46], [98, -46], [52, 4], [6, -46], [34, -46]]; s.forEach((q, i) => i ? p.lineTo(...q) : p.moveTo(...q)); p.closePath(); }], [ICON.up]: [62, p => { p.moveTo(31, -58); p.lineTo(58, -12); p.lineTo(4, -12); p.closePath(); }],
      [ICON.clover]: [84, p => { for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + i * Math.PI / 2, X = 42 + Math.cos(a) * 21, Y = -38 + Math.sin(a) * 21; p.moveTo(X + 19, Y); p.arc(X, Y, 19, 0, 7); p.closePath(); } p.moveTo(40, -36); p.lineTo(48, -36); p.lineTo(60, 6); p.lineTo(50, 8); p.closePath(); }], [ICON.coin]: [80, p => { p.arc(40, -35, 35, 0, 7); }], [ICON.lock]: [72, p => { p.roundRect(6, -44, 60, 46, 10); p.moveTo(16, -40); p.lineTo(16, -52); p.arc(36, -52, 20, Math.PI, 0); p.lineTo(56, -40); p.closePath(); }],
      [ICON.star]: [88, p => { for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 20 : 42; p[i ? 'lineTo' : 'moveTo'](44 + Math.cos(a) * r, -36 + Math.sin(a) * r); } p.closePath(); }] };
    for (const k in P) put(k, P[k][0], (ox, oy) => { const p = new Path2D(); P[k][1](p); x.translate(ox, oy); x.lineWidth = 5; x.fillStyle = x.strokeStyle = '#ff0000'; x.fill(p); x.stroke(p); x.globalCompositeOperation = 'lighten'; x.lineWidth = E + 3; x.fillStyle = x.strokeStyle = '#00ff00'; x.fill(p); x.stroke(p); x.translate(0, 5); x.stroke(p); x.globalCompositeOperation = 'lighter'; });
    // the red pass was drawn twice to survive 'lighten'; clamp keeps it at full
    const pair = {}; S._kern = (a, b) => { const k = a + b; if (pair[k] === undefined) pair[k] = (x.measureText(k).width - x.measureText(a).width - x.measureText(b).width) / FS; return pair[k]; };
    const t = new T.CanvasTexture(c); t.colorSpace = T.NoColorSpace; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.anisotropy = 4; return t;
  }
  function buildText() {
    LD = new Float32Array(NL * 3 * 4); LT = new T.DataTexture(LD, 3, NL, T.RGBAFormat, T.FloatType); LT.minFilter = LT.magFilter = T.NearestFilter; LT.needsUpdate = true;
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0], 3)); g.setIndex([0, 1, 2, 2, 1, 3]); const at = (n, k, t) => { const a = t ? new T.InstancedBufferAttribute(new Uint8Array(MAXQ * k), k, true) : new T.InstancedBufferAttribute(new Float32Array(MAXQ * k), k); a.setUsage(T.DynamicDrawUsage); g.setAttribute(n, a); };
    at('aRect', 4); at('aUV', 4); at('aTop', 4, 1); at('aBot', 4, 1); at('aL', 2); g.instanceCount = 0;
    const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uGl: { value: glyphAtlas() }, uLT: { value: LT }, uPx: { value: 500 }, uDim: { value: 1 } },
      vertexShader: `attribute vec4 aRect, aUV, aTop, aBot; attribute vec2 aL; uniform sampler2D uLT; uniform float uPx; varying vec2 v, vT; varying vec4 vA, vB; varying float vK, vAl;
void main(){ float r = ( aL.x + 0.5 ) / ${NL.toFixed(1)}; vec4 a = texture2D( uLT, vec2( 0.166667, r ) ), b = texture2D( uLT, vec2( 0.5, r ) ), c = texture2D( uLT, vec2( 0.833333, r ) );   // a: xyz, size   b: yaw (or 99), alpha, min px, max px   c: near, far, bias
	v = aUV.xy + position.xy * aUV.zw; vT = vec2( aRect.y + position.y * aRect.w, aBot.a ); vA = aTop; vB = aBot; vK = aL.y; vec2 o = aRect.xy + position.xy * aRect.zw; vec4 mv = viewMatrix * vec4( a.xyz, 1.0 ); float dist = max( 0.1, -mv.z ), px = a.w * uPx / dist, k = a.w * clamp( px, b.z, b.w ) / px;
	if ( b.x > 50.0 ) mv.xy += o * k; else mv = viewMatrix * vec4( a.xyz + ( vec3( cos( b.x ), 0.0, -sin( b.x ) ) * o.x + vec3( 0.0, 1.0, 0.0 ) * o.y ) * k, 1.0 );
	vAl = b.y * smoothstep( c.x, c.x * 1.6, dist ) * ( 1.0 - smoothstep( c.y * 0.85, c.y, dist ) ); mv.xyz *= max( 0.2, ( dist - c.z ) / dist ); gl_Position = vAl < 0.004 ? vec4( 2.0, 2.0, 2.0, 1.0 ) : projectionMatrix * mv; }`,
      fragmentShader: `uniform sampler2D uGl; uniform float uDim; varying vec2 v, vT; varying vec4 vA, vB; varying float vK, vAl; void main(){ vec4 t = texture2D( uGl, v ); float a = smoothstep( 0.16, 0.84, vK > 0.5 ? t.r : t.g ); vec3 c = mix( vB.rgb, vA.rgb, smoothstep( 0.05, 0.90, ( vT.x - vA.a * 10.0 ) / max( 0.05, vT.y * 4.0 ) ) ); gl_FragColor = vec4( c * uDim, a * vAl ); if ( gl_FragColor.a < 0.004 ) discard; }` });
    textMesh = new T.Mesh(g, m); textMesh.frustumCulled = false; textMesh.renderOrder = 40; textMesh.name = 'text'; scene.add(textMesh); textOn = true; textDirty = true;
  }
  const hex = c => { const v = C(c).getHex(T.SRGBColorSpace); return [v >> 16 & 255, v >> 8 & 255, v & 255]; };
  /* Positions are in capital heights: the label's size is the height of a capital letter. aTop.a carries the line's baseline for the colour run. */
  function layText() {
    const g = textMesh.geometry, A = g.attributes, k = 1 / CAP; let n = 0; const quad = (gl, x, y, s, top, bot, slot, fill) => { if (n >= MAXQ) return; A.aRect.array.set([x - PADX / FS * k * s, y - (ROW - BASE) / FS * k * s, gl.w * k * s, gl.h * k * s], n * 4); A.aUV.array.set([gl.u, gl.v, gl.uw, gl.vh], n * 4); A.aTop.array.set([...top, clamp(y / 10, 0, 1) * 255], n * 4); A.aBot.array.set([...bot, clamp(s / 4, 0, 1) * 255], n * 4); A.aL.array.set([slot, fill], n * 2); n++; };
    for (const L of labels) { const lines = L.lines, hgt = lines.map(l => (l.s || 1) * 1.62), total = hgt.reduce((a, b) => a + b, 0) - .62 * ((lines[lines.length - 1] || {}).s || 1); let y = L.o.valign === 'middle' ? total / 2 : total;
      const Q = []; lines.forEach((l, i) => { const s = l.s || 1; y -= s; let w = 0, prev = null; const G = []; for (const r of l.runs) { const top = hex(r.c || '#ffffff'), bot = hex(r.c2 || r.c || '#ffffff'), ink = hex(r.o || INK); for (const ch of String(r.t)) { if (ch === ' ') { w += .27 * k * s; prev = null; continue; } const gl = glyph[ch] || glyph['?']; if (prev) w += S._kern(prev, ch) * k * s; G.push([gl, w, top, bot, ink]); w += (gl.adv + .012) * k * s; prev = ch; } }
        const x0 = L.o.align === 'left' ? 0 : L.o.align === 'right' ? -w : -w / 2; G.forEach(q => Q.push([q[0], x0 + q[1], y, s, q[2], q[3], q[4]])); y -= .62 * s; void i; });
      Q.forEach(q => quad(q[0], q[1], q[2], q[3], q[6], q[6], L.slot, 0)); Q.forEach(q => quad(q[0], q[1], q[2], q[3], q[4], q[5], L.slot, 1)); }
    g.instanceCount = n; for (const a of ['aRect', 'aUV', 'aTop', 'aBot', 'aL']) { A[a].needsUpdate = true; A[a].clearUpdateRanges(); A[a].addUpdateRange(0, n * A[a].itemSize); } textDirty = false;
  }
  const norm = L => (Array.isArray(L) ? L : [L]).map(l => typeof l === 'string' ? { s: 1, runs: [{ t: l }] } : Array.isArray(l) ? { s: l[0] && l[0].s || 1, runs: l } : { s: l.s || 1, runs: l.runs || [l] });
  function label(o, lines) {
    o = Object.assign({ size: 1, dy: 0, minPx: 0, maxPx: 400, near: 1.5, far: 400, bias: 1.2, alpha: 1 }, o); if (!slots.length) return null; const L = { o, slot: slots.pop(), pos: o.pos ? new V3().copy(o.pos) : new V3(), scale: 1, alpha: o.alpha, hidden: !!o.hidden, follow: o.follow || null, dy: o.dy, key: '', lines: [] };
    L.set = l => { const n = norm(l), k = JSON.stringify(n); if (k === L.key) return L; L.key = k; L.lines = n; textDirty = true; return L; }; L.remove = () => { const i = labels.indexOf(L); if (i >= 0) { labels.splice(i, 1); slots.push(L.slot); textDirty = true; } }; labels.push(L); return L.set(lines || '');
  }
  function stepText() { if (!textOn) return; let far = 1e9; for (const L of labels) { L.d = L.pos.distanceToSquared(cam.position); if (L.d > far * 1.05) textDirty = true; far = L.d; } if (textDirty) { labels.sort((a, b) => b.d - a.d); layText(); }   // nearest label is drawn last
    for (const L of labels) { const i = L.slot * 12, o = L.o; let vis = L.hidden ? 0 : L.alpha; if (L.follow) { if (!L.follow.parent) vis = 0; else L.follow.getWorldPosition(L.pos); } if (vis && o.hub !== false && !hub.visible) vis = 0; LD[i] = L.pos.x; LD[i + 1] = L.pos.y + L.dy; LD[i + 2] = L.pos.z; LD[i + 3] = Math.max(1e-4, o.size * L.scale); LD[i + 4] = o.yaw === undefined ? 99 : o.yaw; if (vis && !L.follow && o.size > .5) { const e = Math.hypot(L.pos.x - cam.position.x, L.pos.y - cam.position.y, L.pos.z - cam.position.z); if (e < 16) vis *= clamp((e - 9) / 7, 0, 1); } LD[i + 5] = vis; LD[i + 6] = o.minPx * L.scale; LD[i + 7] = Math.max(.01, o.maxPx * L.scale); LD[i + 8] = o.near; LD[i + 9] = o.far; LD[i + 10] = o.bias; } LT.needsUpdate = true; textMesh.material.uniforms.uPx.value = H / 2 / Math.tan(cam.fov * Math.PI / 360); textMesh.material.uniforms.uDim.value = lerp(.6, 1, dimV); }

  /* ---------- camera ---------- */
  const view = S.view = { target: new V3(0, 0, 9), yaw: 0, pitch: null }; const KEYS = ['dist', 'fov', 'pitch', 'lookY', 'side'];
  const fr = { dist: 27, fov: 61, pitch: .3, lookY: 3.6, side: 0, yaw: undefined }; let fA = null, fB = Object.assign({}, fr), fT = 1, fD = 1, shotName = 'follow', direct = null, hard = true, yawS = 0, duck = 0, pull = 0, trauma = 0, kickV = 0, kickX = 0, punchK = 0, clock = 0, at = null; const tgt = new V3(0, 0, 9);
  function framing(name) { const L = SHOTS[name] || SHOTS.follow; if (S.portrait) { const k = clamp((S.aspect - .72) / .2, 0, 1), o = {}; for (const n of KEYS) o[n] = lerp(L[2][n] || 0, L[1][n] || 0, k); return o; } const k = clamp((S.aspect - 1.4) / .8, 0, 1), o = {}; for (const n of KEYS) o[n] = lerp(L[1][n] || 0, L[0][n] || 0, k); if (S.aspect < 1.3) { const q = clamp((1.3 - S.aspect) / .4, 0, 1); o.dist *= 1 + q * .12; } return o; }
  const pick = s => { if (typeof s === 'string') { shotName = s; at = null; return Object.assign({ yaw: undefined }, framing(s)); } shotName = s; at = s.at || null; return Object.assign({ yaw: undefined }, framing(s.base || 'follow'), s); };
  const near = (a, b) => { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return b + d; };
  let fillV = .14, fillTo = .14; const heroMats = () => { const L = []; hub.traverse(o => { if (o.name === 'hero') o.traverse(q => { if (q.isMesh && q.material.userData.u && q.material.userData.u.uFill && !L.includes(q.material)) L.push(q.material); }); }); return L; };
  function shot(s, ms) { comeBack(); fillTo = .14; fA = Object.assign({}, fr); fB = pick(s); fT = 0; fD = Math.max(.001, (ms === undefined ? 450 : ms) / 1000); if (fB.yaw !== undefined) { fA.yaw = yawS; fB.yaw = near(fB.yaw, yawS); } if (!ms && ms !== undefined) { Object.assign(fr, fB); fT = fD; if (fB.yaw !== undefined) yawS = view.yaw = fB.yaw; } }
  /* The throw is filmed from the front: the hero turns to the lens, the colossal pets and the towers stand behind. */
  function meter(g, ms) { const P = EGG.world && EGG.world.throwSpot ? EGG.world.throwSpot(g.position) : { yaw: Math.PI, x: g.position.x, z: g.position.z }; g.position.x = P.x; g.position.z = P.z; g.rotation.y = P.face !== undefined ? P.face : P.yaw; shot({ base: 'meter', yaw: P.yaw }, ms === undefined ? 380 : ms); fillTo = .34; return { yaw: P.yaw }; }
  let away = null; const comeBack = () => { if (away) { away.visible = true; away = null; } };
  function buy(ms) { const s = EGG.world && EGG.world.stations.ring; if (!s) return; shot({ base: 'buy', yaw: s.cam, at: new V3(s.x, 0, s.z) }, ms === undefined ? 420 : ms); const h = hub.getObjectByName('hero'); if (h && h.visible) { h.visible = false; away = h; } }
  const nz = (t, s) => { const i = Math.floor(t), f = t - i, h = n => { const v = Math.sin((n + s * 57.3) * 127.1) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; }, u = f * f * (3 - 2 * f); return h(i) * (1 - u) + h(i + 1) * u; };
  const gFrom = { pos: new V3(), quat: new T.Quaternion(), fov: 60 }; let gT = 1, gD = 1; const glide = ms => { gFrom.pos.copy(cam.position); gFrom.quat.copy(cam.quaternion); gFrom.fov = cam.fov; gT = 0; gD = Math.max(.001, (ms || 0) / 1000); };
  function director(f, ms) { comeBack(); if (ms) glide(ms); else gT = 1; direct = f; if (!f) { hard = true; cam.up.set(0, 1, 0); } }
  function stepCam(dt) {
    clock += dt; if (Math.abs(fillTo - fillV) > .002) { fillV += (fillTo - fillV) * (1 - Math.exp(-dt * 8)); heroMats().forEach(m => { m.userData.u.uFill.value = fillV; }); }
    if (fT < fD) { fT = Math.min(fD, fT + dt); const k = ease(fT / fD); for (const n of KEYS) fr[n] = lerp(fA[n], fB[n], k); if (fB.yaw !== undefined) { yawS = view.yaw = lerp(fA.yaw, fB.yaw, k); } }
    if (direct) { direct(cam, dt); } else {
      const go = at || view.target, k = hard ? 1 : 1 - Math.exp(-dt * 11), ky = hard ? 1 : 1 - Math.exp(-dt * 14); tgt.x += (go.x - tgt.x) * k; tgt.z += (go.z - tgt.z) * k; tgt.y += (go.y * .55 - tgt.y) * (hard ? 1 : 1 - Math.exp(-dt * 6)); yawS += (view.yaw - yawS) * ky; hard = false; const walk = shotName === 'follow' || shotName === 'walk', over = walk || shotName === 'lift';
      // something tall between us and the hero (stall, gate): rise and look over it
      const base = view.pitch === null || !walk ? fr.pitch : view.pitch, W3 = EGG.world; let up = 0, near = 1e9; if (W3 && W3.tallAt && over) for (let i = 1; i <= 7; i++) { const q = fr.dist * (.08 + i * .1), h = W3.tallAt(tgt.x + Math.sin(yawS) * q, tgt.z + Math.cos(yawS) * q); if (h > 2.5) up = Math.max(up, clamp(Math.atan((h - fr.lookY + 1.2) / q) - base, 0, .42)); if (h > 6 && q > 4) near = Math.min(near, Math.max(8.5, q - 2)); } if (near < fr.dist) up = Math.min(up, .16); duck += (up - duck) * (k === 1 ? 1 : 1 - Math.exp(-dt * 4));
      const LIM = PARK_HALF - 4.2, sx = Math.sin(yawS), cz = Math.cos(yawS), lx = tgt.x + cz * fr.side, lz = tgt.z - sx * fr.side, ly = tgt.y + fr.lookY; let pitch = clamp(base + duck, -.12, 1.2), d = fr.dist;
      // the camera never goes through the wall: it comes closer and climbs a little instead
      const reach = Math.min(sx ? (Math.sign(sx) * LIM - lx) / sx : 1e9, cz ? (Math.sign(cz) * LIM - lz) / cz : 1e9), want = d * Math.cos(pitch); if (want > reach && reach > 0) { const q = clamp(1 - reach / want, 0, 1); pitch = Math.min(1.1, pitch + q * .55); d = Math.max(5, Math.min(d, reach / Math.cos(pitch))); }
      if (W3 && W3.solidAt && over) { let q = Math.min(d, near); const c1 = Math.cos(pitch), s1 = Math.sin(pitch), L2 = v => clamp(v, -LIM, LIM); while (q > 9 && W3.solidAt(L2(lx + sx * c1 * q), ly + s1 * q, L2(lz + cz * c1 * q))) q -= 1; pull += (d - q - pull) * (k === 1 ? 1 : 1 - Math.exp(-dt * 7)); d -= pull; }        // nor into a tree, and it stays in front of a stall
      const cp = Math.cos(pitch); cam.position.set(clamp(lx + sx * cp * d, -LIM, LIM), Math.max(.7, ly + Math.sin(pitch) * d), clamp(lz + cz * cp * d, -LIM, LIM)); cam.lookAt(lx, ly, lz); if (cam.fov !== fr.fov) { cam.fov = fr.fov; cam.updateProjectionMatrix(); }
    }
    if (gT < 1) { gT = Math.min(1, gT + dt / gD); const k = ease(gT); cam.position.lerpVectors(gFrom.pos, cam.position, k); cam.quaternion.slerpQuaternions(gFrom.quat, cam.quaternion, k); cam.fov = lerp(gFrom.fov, cam.fov, k); cam.updateProjectionMatrix(); if (!direct) fr.fovDirty = 1; }
    if (punchK > .001) { punchK *= Math.exp(-dt * 9); cam.fov = (direct ? cam.fov : fr.fov) * (1 - punchK * (S.reduced ? .15 : 1)); cam.updateProjectionMatrix(); }
    trauma = Math.max(0, trauma - dt * 1.4); const sh = trauma * trauma * (S.reduced ? .2 : 1), D = Math.PI / 180; const w = 2 * Math.PI * 5; kickV += (-w * w * kickX - 2 * .5 * w * kickV) * Math.min(dt, .033); kickX += kickV * Math.min(dt, .033);
    if (sh > 1e-4 || Math.abs(kickX) > 1e-4) { cam.rotateX(2.2 * D * sh * nz(clock * 18, 1) - kickX * D * (S.reduced ? .2 : 1)); cam.rotateY(2.2 * D * sh * nz(clock * 18, 2)); cam.rotateZ(3.5 * D * sh * nz(clock * 14, 3)); }
    // one small shadow map that follows the action, moved in whole texels so edges do not crawl
    const f = direct ? S.shadowTarget || view.target : view.target, st = 24 / sun.shadow.mapSize.x, gx = Math.round(f.x / st) * st, gz = Math.round(f.z / st) * st; sun.target.position.set(gx, 0, gz); sun.position.copy(sun.target.position).addScaledVector(sunDir, 40); sun.target.updateMatrixWorld(); cam.updateMatrixWorld();
  }
  const pv = new V3(); function project(v) { pv.copy(v).project(cam); return { x: (pv.x + 1) / 2 * W, y: (1 - pv.y) / 2 * H, on: pv.z < 1 && Math.abs(pv.x) < 1.1 && Math.abs(pv.y) < 1.1 }; }

  /* ---------- quality ---------- */
  const LEVELS = [{ dpr: 2, shadow: 1024, visitors: true, fx: 1, relief: 1 }, { dpr: 1.4, shadow: 1024, visitors: true, fx: .7, relief: 1 }, { dpr: 1, shadow: 512, visitors: true, fx: .5, relief: 0 }, { dpr: .8, shadow: 0, visitors: false, fx: .4, relief: 0 }], qf = []; S.q = Object.assign({ level: 0 }, LEVELS[0]);
  let auto = false, slow = 0, acc = 0, cnt = 0;
  function setQuality(l) { l = clamp(l | 0, 0, 3); S.q = Object.assign({ level: l }, LEVELS[l]); if (R) { const on = S.q.shadow > 0; sun.castShadow = on; if (on && sun.shadow.mapSize.x !== S.q.shadow) { sun.shadow.mapSize.set(S.q.shadow, S.q.shadow); if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; } } U.uRelief.value = S.q.relief; resize(); } qf.forEach(f => f(S.q)); }
  function watch(ms) { if (!auto || ms > 400) return; acc += ms; cnt++; if (acc > 2500) { const a = acc / cnt; acc = cnt = 0; slow = a > 25 ? slow + 1 : 0; if (slow >= 2 && S.q.level < 3) { slow = 0; setQuality(S.q.level + 1); } } }

  function resize() { W = innerWidth || 1; H = innerHeight || 1; S.aspect = W / H; S.portrait = S.aspect < .92; R.setPixelRatio(S.fixedDpr || Math.min(S.q.dpr, window.devicePixelRatio || 1)); R.setSize(W, H, false); cam.aspect = S.aspect; cam.updateProjectionMatrix(); const y = fB.yaw; fB = pick(shotName); if (y !== undefined) fB.yaw = y; if (fT >= fD) Object.assign(fr, fB); }
  function init(canvas_, o) {
    o = o || {}; toyGrade(); S.reduced = !!o.reducedMotion;
    R = S.renderer = new T.WebGLRenderer({ canvas: canvas_, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.preserve }); R.toneMapping = T.CustomToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.info.autoReset = false;
    scene = S.scene = new T.Scene(); cam = S.camera = new T.PerspectiveCamera(60, 1, .3, 900); hub = S.hub = new T.Group(); hub.name = 'hub'; scene.add(hub);
    hemi = S.hemi = new T.HemisphereLight('#CFE8FF', '#7FB45A', PARK.hemi); sun = S.sun = new T.DirectionalLight('#FFF6E2', PARK.sun); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 8, far: 70 }); sun.shadow.normalBias = .05; sun.shadow.bias = -.0006; sun.shadow.radius = 4; scene.add(hemi, sun, sun.target);
    buildSky(); buildGround(); blobMesh = blobShadows(96, '#0a5a1e'); hub.add(blobMesh);
    let font = Promise.resolve(); try { const f = new FontFace('EggWorld', 'url(vendor/fonts/montserrat-900.woff2)', { weight: '900' }); font = f.load().then(q => { document.fonts.add(q); }, () => {}); } catch (e) { /* the fallback font is used */ } S.ready = font.then(() => { buildText(); });
    addEventListener('resize', resize); setQuality(o.quality === undefined ? 0 : o.quality); resize(); shot('follow', 0); snap(); return S;
  }
  const snap = () => { hard = true; };
  let last = null;
  function report() { const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)), L = {}; scene.traverseVisible(o => { if (!o.isMesh || (o.frustumCulled && !f.intersectsObject(o))) return; const g = o.geometry, n = (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : g.isInstancedBufferGeometry ? g.instanceCount : 1); let p = o; while (p && !p.name) p = p.parent; const k = (p ? p.name : '?') + (o.castShadow ? ' +shadow' : ''); (L[k] || (L[k] = [k, 0, 0]))[1] += n; L[k][2]++; }); return Object.values(L).sort((a, b) => b[1] - a[1]); }
  function update(dt) { toyMaterial.time.value += dt; stepSky(dt); stepCam(dt); if (hub.visible) stepBlobs(); stepText(); }
  function render() { if (S.onRender) S.onRender(cam); R.info.reset(); R.render(scene, cam); last = { calls: R.info.render.calls, tris: R.info.render.triangles, tex: R.info.memory.textures, geo: R.info.memory.geometries }; const n = performance.now(); if (S._t) watch(n - S._t); S._t = n; }
  Object.assign(S, { init, update, render, resize, shot, meter, buy, snap, director, pose: () => ({ pos: cam.position.clone(), quat: cam.quaternion.clone(), fov: cam.fov }), shake: t => { trauma = Math.min(1, trauma + t); }, kick: d => { kickV += d * 60; }, punch: k => { punchK = Math.max(punchK, k); }, project, label, dim, setSky, bakeGround, blob, setQuality, autoQuality: v => { auto = v; }, onQuality: f => { qf.push(f); }, info: () => last, report });
  EGG.stage = S;
})();
