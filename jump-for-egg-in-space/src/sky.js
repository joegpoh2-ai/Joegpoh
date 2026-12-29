/* sky.js - the 36 levels the egg flies through, and the two special skies.  window.EGG.sky
   Needs THREE (r159), three-addons.min.js (GLTFLoader), toy-material.js called before (toyGrade). Files: assets/sky1..3.glb/.webp, sky_far_<section>.webp, sky_fx.webp and,
   for the Big City, city1/city2. Own shader, own lights: the lights of stage.js do not touch it. Sections and levels count from 0.

   await EGG.sky.load(section)     loads what that section needs (and, in the background, the one above it). Files of sections further away are thrown out. Safe to call again
   EGG.sky.ready(section)          true when its art is there
   scene.add(EGG.sky.root)         the whole scenery. Its origin is where the egg hangs: put root.position on the egg's anchor and root.rotation.y on the yaw of the throw, then leave both alone.
                                   The scenery moves past, the egg stays (nothing ever gets big numbers). root.visible = false costs nothing
   EGG.sky.set(h)                  height in levels, 0 .. 36: 4.5 = middle of Clouds II. Places and recycles the pieces round the egg. Cheap, call it every frame.  EGG.sky.UNITS = game units per level
   EGG.sky.update(dt, camera)      once a frame after set(): wind, spin, twinkle, and the painted sky follows the camera's turns
   EGG.sky.frame(camera, dx, dy)   puts a camera where the pictures were composed: egg in the middle, seen from the side and slightly below. Handles every screen shape. dx, dy: small drift in units
   EGG.sky.blur(0..1)              the blitz look: stretched scenery, smeared sky, speed lines
   EGG.sky.special('storm' | 'dragon' | null, ms)   violet storm with rushing lines, or the wide painted cloud sky that rolls to the left while the dragon flies right; null = back to the levels
   EGG.sky.pan                     units per second the dragon sky rolls (default 26)
   EGG.sky.light(h)                { sun, hemi, sunColor, skyColor, groundColor } that suit the egg at that height, for stage.js
   EGG.sky.info()                  { calls, tris, pieces } of what is on now
   EGG.sky.dispose()               frees everything */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, S = { UNITS: 64, pan: 26, BASE: 'assets/' }, V3 = T.Vector3, M4 = T.Matrix4, C = h => new T.Color(h), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, D = Math.PI / 180;
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, rnd = s => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const H = S.UNITS, DIST = [25, 30], FOV = [54, 64];                              // camera distance and field of view: [wide screens, upright phones]
  const SETS_OF = [['city1', 'city2'], ['sky1'], ['sky1'], ['sky1'], ['sky1'], ['sky2'], ['sky2'], ['sky2'], ['sky2'], ['sky3'], ['sky3'], ['sky3']];
  const KEYS = ['city', 'clouds', 'edge', 'orbit', 'moon', 'mars', 'belt', 'rings', 'nebula', 'nursery', 'hole', 'end'];

  /* ------------------------------------------------------------------ the levels
     env   sun, up, dn, shade: light. haze: [low, high, distance]. stars 0..1. dust: [colour, size, shape 0 dot 1 spark 2 flake 3 streak, how many 0..1]
     n m f near, middle and far pieces: [name, side -1 .. 1, height in the level 0 .. 1, options]
           near: side is the edge of the screen it leans on. middle, far: side is where it stands, 0 = middle, 1 = edge
           options  k scale, z depth, u how far in (near), y turn in degrees, t tint, h hue turn in degrees, spin [x, y, z] turns per second, tilt [x, z] degrees, bob units, g extra light
     c     painted clouds and mist: [cell 0..5, x -1 .. 1, height, depth, width, colour, strength]
     e     ribbons of light: see ETHER */
  const LV = [];
  const L = (i, o) => { LV[i] = Object.assign({ n: [], m: [], f: [], c: [], e: [] }, o); };
  //LEVELS

  const DEF = { sun: '#fff4dc', sunK: 1.5, up: '#cfe6ff', dn: '#8fb4ff', amb: .62, shade: '#7f8cf0', rim: '#d8f0ff', rimK: .35, dir: [-.5, .72, .48], haze: ['#a8dcff', '#4aa8ff', 150], stars: 0, dust: ['#ffffff', 1, 0, .3] };
  const env = i => { const l = LV[clamp(i, 0, 35)]; if (!l) return env0(); if (!l.E) { const e = Object.assign({}, DEF, l.env); l.E = { sun: C(e.sun).multiplyScalar(e.sunK), up: C(e.up).multiplyScalar(e.amb), dn: C(e.dn).multiplyScalar(e.amb), shade: C(e.shade), rim: C(e.rim).multiplyScalar(e.rimK), dir: new V3(...e.dir).normalize(), hzL: C(e.haze[0]), hzH: C(e.haze[1]), hzD: e.haze[2], stars: e.stars, dustC: C(e.dust[0]), dustS: e.dust[1], dustT: e.dust[2], dustN: e.dust[3], raw: e }; } return l.E; };
  let E0 = null; const env0 = () => { if (!E0) { LV[99] = { env: {} }; const k = LV[0]; LV[0] = LV[99]; delete LV[99]; E0 = env(0); LV[0] = k; } return E0; };

  /* ------------------------------------------------------------------ shaders */
  const U = { uTime: { value: 0 }, uBlur: { value: 0 }, uSun: { value: C('#fff') }, uUp: { value: C('#fff') }, uDn: { value: C('#fff') }, uShade: { value: C('#fff') }, uRim: { value: C('#fff') }, uDir: { value: new V3(0, 1, 0) }, uHzL: { value: C('#fff') }, uHzH: { value: C('#fff') }, uHzD: { value: 150 }, uRes: { value: new T.Vector2(1, 1) }, uFade: { value: 1 } };
  const VERT = `attribute vec4 aTint; attribute vec4 aFx; uniform float uTime, uBlur; varying vec2 vUv; varying vec3 vN, vW; varying vec4 vT, vF;
#ifdef VCOL
attribute vec3 color;
#endif
void main() { vUv = uv; vec3 p = position; mat3 m3 = mat3( instanceMatrix ); vec3 s2 = vec3( dot( m3[ 0 ], m3[ 0 ] ), dot( m3[ 1 ], m3[ 1 ] ), dot( m3[ 2 ], m3[ 2 ] ) );
	if ( aFx.w > 0.0 ) { float q = p.z; p.y += sin( uTime * 2.2 - q * 0.9 ) * aFx.w * q * q * ( q < 0.0 ? 0.030 : 0.006 ); p.x += cos( uTime * 1.3 - q * 0.6 ) * aFx.w * q * q * 0.010; }        // swimmers: the tail beats, along Z
	vec4 w = instanceMatrix * vec4( p, 1.0 ); w.y = instanceMatrix[ 3 ].y + ( w.y - instanceMatrix[ 3 ].y ) * ( 1.0 + uBlur * 0.9 );
	vN = normalize( mat3( modelMatrix ) * ( m3 * ( normal / s2 ) ) ); vec4 W = modelMatrix * w; vW = W.xyz; vT = aTint; vF = aFx;
#ifdef VCOL
	vT.rgb *= color;
#endif
	gl_Position = projectionMatrix * viewMatrix * W; }`;
  const FRAG = `uniform sampler2D map; uniform vec3 uSun, uUp, uDn, uShade, uRim, uDir, uHzL, uHzH; uniform vec2 uRes; uniform float uHzD, uBlur, uTime, uFade; varying vec2 vUv; varying vec3 vN, vW; varying vec4 vT, vF;
vec3 hueTurn( vec3 c, float a ){ vec3 k = vec3( 0.57735 ); float s = sin( a ), q = cos( a ); return max( vec3( 0.0 ), c * q + cross( k, c ) * s + k * dot( k, c ) * ( 1.0 - q ) ); }
void main() { vec4 t = texture2D( map, vUv, uBlur * 4.0 ); vec3 N = normalize( vN ), V = normalize( cameraPosition - vW ); 
#ifdef CITY
	float win = saturate( ( 1.0 - t.a ) * 2.0 ), glow = win * 0.62, shine = 0.15 + win * 0.7;
#else
	float glow = saturate( ( 0.5 - t.a ) * 2.0 ), shine = t.a > 0.5 ? ( 1.0 - t.a ) * 2.0 : 0.25;
#endif
	vec3 alb = vF.y == 0.0 ? t.rgb : hueTurn( t.rgb, vF.y ); alb *= mix( vT.rgb, vec3( 1.0 ), glow * 0.7 );
	float nl = dot( N, uDir ), d = smoothstep( -0.42, 0.9, nl ), nv = saturate( dot( N, V ) ), band = d * ( 1.0 - d ) * 4.0;
	vec3 c = alb * ( mix( uDn, uUp, N.y * 0.5 + 0.5 ) + uSun * d + uSun * vec3( 0.20, 0.05, 0.02 ) * band ); c *= mix( uShade, vec3( 1.0 ), saturate( 0.30 + d ) );
	float fr = pow( 1.0 - nv, 2.6 ); c += uRim * fr * ( 0.35 + 0.65 * saturate( N.y * 0.6 + 0.5 ) );
	vec3 Hh = normalize( uDir + V ); float sp = saturate( dot( N, Hh ) ); c += uSun * ( smoothstep( 0.0, 1.0, pow( sp, 64.0 ) ) * 0.7 * shine + pow( sp, 10.0 ) * 0.14 * shine );
	vec3 r = reflect( -V, N ); vec3 e = mix( uHzL, uHzH, saturate( r.y * 1.2 + 0.3 ) ) * 1.1 + smoothstep( 0.08, 0.0, abs( r.y - 0.12 - r.x * 0.18 ) ) * 0.8; float met = smoothstep( 0.52, 0.7, shine );
	c = mix( c, alb * ( 0.35 + 1.25 * e ) + pow( sp, 30.0 ) * 0.5, met * 0.55 ); c += e * fr * 0.35 * smoothstep( 0.2, 0.6, shine );
	c = mix( c, alb * ( 1.35 + vT.a ), glow );
	float dist = length( vW - cameraPosition ), hz = 1.0 - exp( -pow( dist / uHzD, 1.5 ) ); vec3 H = mix( uHzL, uHzH, saturate( gl_FragCoord.y / uRes.y ) ); c = mix( c, H, clamp( hz * vF.z * ( 1.0 - 0.45 * glow ), 0.0, 0.92 ) );
	gl_FragColor = vec4( c, 1.0 );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`;
  const material = (map, city) => new T.ShaderMaterial({ uniforms: Object.assign({ map: { value: map } }, U), defines: city ? { CITY: 1, VCOL: 1 } : {}, vertexShader: VERT, fragmentShader: FRAG });

  /* the painted sky: one screen-filling quad. A painting is three levels tall; the next section's painting comes in from above */
  const B = { uA: { value: null }, uB: { value: null }, uOA: { value: new T.Vector4() }, uOB: { value: new T.Vector4() }, uEdge: { value: 2 }, uBlur: U.uBlur, uTurn: { value: new T.Vector2() }, uGain: { value: 1 }, uMix: { value: 0 }, uC: { value: null }, uOC: { value: new T.Vector4() } };
  const BACKF = `uniform sampler2D uA, uB, uC; uniform vec4 uOA, uOB, uOC; uniform float uEdge, uBlur, uGain, uMix; uniform vec2 uTurn; varying vec2 q;
vec3 pic( sampler2D s, vec4 o ) { vec2 p = o.xy + q * o.zw + uTurn * vec2( o.z, o.w ); p.x = 1.0 - abs( 1.0 - mod( p.x + 2.0, 2.0 ) ); if ( uBlur < 0.02 ) return texture2D( s, p ).rgb; vec3 c = vec3( 0.0 ); for ( int i = 0; i < 6; i ++ ) c += texture2D( s, p + vec2( 0.0, ( float( i ) - 2.5 ) * 0.05 * uBlur ), 2.0 * uBlur ).rgb; return c / 6.0; }
void main() { float k = smoothstep( uEdge - 0.45, uEdge + 0.45, q.y ); vec3 c = k < 0.001 ? pic( uA, uOA ) : k > 0.999 ? pic( uB, uOB ) : mix( pic( uA, uOA ), pic( uB, uOB ), k ); if ( uMix > 0.001 ) c = mix( c, pic( uC, uOC ), uMix );
	gl_FragColor = vec4( c * uGain, 1.0 );
	#include <colorspace_fragment>
}`;
  /* stars that stay sharp, whatever the painting's size */
  const ST = { uK: { value: 0 }, uScroll: { value: 0 }, uTime: U.uTime, uPx: { value: 1 }, uAsp: { value: 1 }, uBlur: U.uBlur, uTint: { value: C('#ffffff') } };
  const STARV = `attribute vec4 aS; uniform float uK, uScroll, uTime, uPx, uAsp, uBlur; varying vec3 vC; varying float vS; void main() { float y = fract( position.y - uScroll * position.z ); gl_Position = vec4( position.x * 2.0 - 1.0, y * 2.0 - 1.0, 0.999, 1.0 ); float tw = 0.65 + 0.35 * sin( uTime * ( 1.0 + aS.y * 3.0 ) + aS.z * 6.28 ); vC = mix( vec3( 0.75, 0.88, 1.0 ), mix( vec3( 1.0, 0.86, 0.6 ), vec3( 1.0, 0.75, 0.95 ), step( 0.5, aS.w ) ), step( 0.6, aS.z ) ) * tw * uK; vS = aS.x; gl_PointSize = uPx * ( 2.0 + 13.0 * aS.x * aS.x * aS.x ) * ( 1.0 - 0.7 * uBlur ); }`;
  const STARF = `varying vec3 vC; varying float vS; uniform vec3 uTint; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length( p ), k = smoothstep( 1.0, 0.0, r ); float c = pow( k, 3.0 ) + ( vS > 0.55 ? max( 0.0, 1.0 - abs( p.x * p.y ) * 60.0 ) * k * k * 0.9 : 0.0 ); gl_FragColor = vec4( vC * uTint * c, 1.0 );
	#include <colorspace_fragment>
}`;
  /* things in the air that rush past: dust, sparks, snow, embers */
  const DU = { uTime: U.uTime, uY: { value: 0 }, uCol: { value: C('#ffffff') }, uSize: { value: 1 }, uShape: { value: 0 }, uAmt: { value: 0 }, uPx: { value: 900 }, uBlur: U.uBlur, uW: { value: new T.Vector2(1, 1) } };
  const DUSTV = `attribute vec3 aR; uniform float uTime, uY, uSize, uPx, uAmt, uBlur; uniform vec2 uW; varying float vA, vR; void main() { vec3 p = position; p.xy *= uW; p.y = ( fract( position.y - uY * 0.9 / 60.0 + aR.x * 7.0 ) - 0.5 ) * 60.0; p.x += sin( uTime * 0.7 + aR.x * 40.0 ) * 1.2; vec4 v = modelViewMatrix * vec4( p, 1.0 ); gl_Position = projectionMatrix * v; vA = step( aR.y, uAmt ) * smoothstep( 4.0, 12.0, -v.z ) * ( 0.55 + 0.45 * sin( uTime * 3.0 + aR.x * 50.0 ) ); vR = aR.z * 6.28 + uTime * ( aR.x - 0.5 ) * 2.0; gl_PointSize = uSize * ( 0.12 + 0.34 * aR.z * aR.z ) * uPx / -v.z; }`;
  const DUSTF = `uniform vec3 uCol; uniform float uShape; varying float vA, vR; void main() { if ( vA < 0.01 ) discard; vec2 p = gl_PointCoord * 2.0 - 1.0; float r = length( p ), k; if ( uShape < 0.5 ) k = smoothstep( 1.0, 0.1, r ); else if ( uShape < 1.5 ) k = max( 0.0, 1.0 - sqrt( abs( p.x ) ) - sqrt( abs( p.y ) ) + 0.12 ) * 2.2 + 0.35 * pow( max( 0.0, 1.0 - r ), 2.0 ); else if ( uShape < 2.5 ) { float a = atan( p.y, p.x ) + vR; k = smoothstep( 0.06, 0.0, abs( sin( a * 3.0 ) ) * r - 0.05 ) * smoothstep( 1.0, 0.8, r ) + smoothstep( 0.4, 0.2, r ); } else { float s = sin( vR ), c = cos( vR ); p = vec2( c * p.x - s * p.y, s * p.x + c * p.y ); k = smoothstep( 1.0, 0.5, length( p * vec2( 1.0, 2.4 ) ) ); }
	gl_FragColor = vec4( uCol, saturate( k ) * vA );
	#include <colorspace_fragment>
}`;
  /* painted clouds on cards (sky_fx.webp: 2 x 3 cells) */
  const MISTV = `attribute vec4 aCell; attribute vec4 aCol; varying vec2 vUv; varying vec4 vC; void main() { vUv = ( aCell.xy + vec2( aCell.z > 0.0 ? uv.x : 1.0 - uv.x, 1.0 - uv.y ) ) / vec2( 2.0, 3.0 ); vC = aCol; vec4 w = instanceMatrix * vec4( position, 1.0 ); vec4 v = modelViewMatrix * w; vC.a *= smoothstep( 3.0, 14.0, -v.z ); gl_Position = projectionMatrix * v; }`;
  const MISTF = `uniform sampler2D map; uniform float uBlur; varying vec2 vUv; varying vec4 vC; void main() { vec4 t = texture2D( map, vUv, uBlur * 3.0 ); float a = t.a * vC.a; if ( a < 0.004 ) discard; gl_FragColor = vec4( t.rgb * vC.rgb, a );
	#include <colorspace_fragment>
}`;
  /* ribbons of light, one strip bent in the shader. aA: kind, length, width, phase.  kinds: 0 aurora curtain, 1 wind, 2 tail (bright at its start), 3 arc bent round the middle, 4 beam */
  const ETHV = `attribute vec4 aA, aC1, aC2; uniform float uTime, uBlur; varying vec2 vQ; varying vec4 vA, vB; varying float vK; void main() { float u = position.x, v = position.y, k = aA.x, ph = aA.w, t = uTime; vec3 p; vQ = vec2( u, v ); vK = k; vA = aC1; vB = aC2;
	if ( k < 0.5 ) { float x = ( u - 0.5 ) * aA.y, w = sin( u * 7.0 + t * 0.35 + ph ) * 5.0 + sin( u * 17.0 - t * 0.5 + ph * 2.0 ) * 1.6; p = vec3( x + sin( u * 11.0 + t * 0.2 + ph ) * 2.2, ( v - 0.2 ) * aA.z * ( 0.8 + 0.3 * sin( u * 5.0 + ph + t * 0.3 ) ) + sin( u * 4.0 + ph ) * 3.0, w * 2.0 ); vQ.x = u * 60.0 + sin( u * 9.0 + t * 0.4 ) * 2.0; }
	else if ( k < 1.5 ) { float x = ( u - 0.5 ) * aA.y; p = vec3( x, sin( u * 6.0 + ph + t * 0.8 ) * aA.z * 1.6 + ( v - 0.5 ) * aA.z * sin( 3.14159 * u ), cos( u * 5.0 + ph ) * 4.0 ); }
	else if ( k < 2.5 ) { p = vec3( ( v - 0.5 ) * aA.z * ( 0.35 + u * 1.3 ) + sin( u * 5.0 - t * 2.0 + ph ) * u * aA.z * 0.12, u * aA.y, 0.0 ); }
	else if ( k < 3.5 ) { float a = ( u - 0.5 ) * aA.w; float r = aA.y + ( v - 0.5 ) * aA.z * ( 0.25 + 0.75 * sin( 3.14159 * u ) ); p = vec3( sin( a ) * r, cos( a ) * r, 0.0 ); }
	else { p = vec3( ( v - 0.5 ) * aA.z * ( 1.0 + u * 1.5 ), u * aA.y, 0.0 ); }
	gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( p, 1.0 ); }`;
  const ETHF = `uniform float uTime; varying vec2 vQ; varying vec4 vA, vB; varying float vK; float n1( float x ) { float i = floor( x ), f = fract( x ); f = f * f * ( 3.0 - 2.0 * f ); return mix( fract( sin( i * 127.1 ) * 43758.5 ), fract( sin( ( i + 1.0 ) * 127.1 ) * 43758.5 ), f ); }
void main() { float a, m; if ( vK < 0.5 ) { float r = 0.45 + 0.55 * n1( vQ.x * 0.9 ) + 0.35 * n1( vQ.x * 3.1 + uTime * 0.6 ); float e = smoothstep( 0.0, 3.0, vQ.x ) * smoothstep( 60.0, 54.0, vQ.x ); a = r * e * smoothstep( 0.0, 0.10, vQ.y ) * pow( 1.0 - vQ.y, 1.5 ) + 0.8 * e * exp( -pow( ( vQ.y - 0.09 ) / 0.05, 2.0 ) ); m = smoothstep( 0.05, 0.75, vQ.y + 0.15 * r ); }
	else if ( vK < 1.5 ) { float s = 4.0 * vQ.y * ( 1.0 - vQ.y ); a = s * s * smoothstep( 0.0, 0.25, vQ.x ) * smoothstep( 1.0, 0.6, vQ.x ) * ( 0.55 + 0.45 * sin( vQ.x * 26.0 - uTime * 5.0 + vQ.y * 6.0 ) ); m = vQ.y; }
	else if ( vK < 2.5 ) { float s = 1.0 - abs( vQ.y * 2.0 - 1.0 ); a = pow( s, 1.4 ) * pow( 1.0 - vQ.x, 1.3 ) * ( 0.7 + 0.5 * n1( vQ.y * 14.0 + vQ.x * 3.0 - uTime * 3.0 ) ); m = vQ.x * 0.8 + ( 1.0 - s ) * 0.4; }
	else if ( vK < 3.5 ) { float s = 4.0 * vQ.y * ( 1.0 - vQ.y ), q = 4.0 * vQ.x * ( 1.0 - vQ.x ); a = pow( s, 1.5 ) * q * ( 0.6 + 0.5 * n1( vQ.y * 9.0 + 3.0 ) ) + smoothstep( 0.10, 0.0, abs( vQ.y - 0.5 ) ) * q; m = vQ.y; }
	else { float s = 1.0 - abs( vQ.y * 2.0 - 1.0 ); a = s * s * ( 1.0 - vQ.x ) * smoothstep( 0.0, 0.03, vQ.x ); m = vQ.x; }
	vec4 c = mix( vA, vB, saturate( m ) ); gl_FragColor = vec4( c.rgb * c.a * a, 1.0 );
	#include <colorspace_fragment>
}`;
  /* speed lines on top of everything: straight up for the blitz, out of the middle for the storm */
  const LN = { uK: { value: 0 }, uRad: { value: 0 }, uTime: U.uTime, uAsp: { value: 1.7 }, uCol: { value: C('#ffffff') } };
  const LINEF = `uniform float uK, uRad, uTime, uAsp; uniform vec3 uCol; varying vec2 q; float h1( float n ) { return fract( sin( n * 91.7 ) * 4375.8 ); }
float line( float x, float y, float n, float sp ) { float i = floor( x * n ), f = fract( x * n ) - 0.5, r = h1( i + n ), len = 0.12 + 0.30 * h1( i * 3.1 + n ), p = fract( y * 0.6 + r * 7.0 + uTime * sp * ( 0.7 + 0.6 * r ) ); return step( 0.45, r ) * smoothstep( 0.5, 0.0, abs( f ) * ( 1.6 + 2.0 * r ) ) * smoothstep( 0.0, 0.04, p ) * smoothstep( len, 0.0, p ); }
void main() { vec2 p = ( q - 0.5 ) * vec2( uAsp, 1.0 ); float a; if ( uRad < 0.5 ) a = line( q.x * uAsp, q.y, 22.0, 2.4 ) * 0.6 + line( q.x * uAsp + 0.31, q.y, 46.0, 3.2 ) * 0.4; else { float r = length( p ), t = atan( p.y, p.x ) / 6.2832 + 0.5, e = smoothstep( 0.28, 0.80, r ); float i = floor( t * 110.0 ), f = fract( t * 110.0 ) - 0.5, w = h1( i ), s = floor( uTime * 9.0 ) ; w = fract( w + h1( s + i * 0.37 ) ); a = step( 0.42, w ) * smoothstep( 0.5, 0.05, abs( f ) * ( 1.0 + w ) ) * smoothstep( 0.30 + 0.32 * w, 0.95, r ) * 0.8 * e; }
	gl_FragColor = vec4( uCol * a * uK, 1.0 );
	#include <colorspace_fragment>
}`;
  const QV = 'varying vec2 q; void main() { q = position.xy * 0.5 + 0.5; gl_Position = vec4( position.xy, 0.9999, 1.0 ); }';

  /* ------------------------------------------------------------------ files */
  const files = {}, pieces = {}; let fx = null, fxJob = null, gl = null;            // pieces: name -> { set, parts: [{ geo, base, spin }], r, box }
  const tex = async (u, flip) => { const t = await new T.TextureLoader().loadAsync(S.BASE + u); t.flipY = !!flip; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t; };
  function loadSet(n) {
    if (files[n]) return files[n].job; const f = files[n] = { ok: false }; const A = EGG.assets, city = /^city/.test(n);
    return f.job = (async () => {
      const [g, map] = await Promise.all([(gl || (gl = new THREEX.GLTFLoader())).loadAsync(S.BASE + n + '.glb'), tex(n + '.webp')]); if (files[n] !== f) { map.dispose(); return false; }
      f.map = map; f.mat = material(map, city); g.scene.updateMatrixWorld(true); f.names = []; let top = g.scene; while (top.children.length === 1 && !top.children[0].isMesh) top = top.children[0];
      top.children.forEach(o => { const name = o.name.toLowerCase(), ps = [], box = new T.Box3(), inv = new M4().copy(o.matrixWorld); if (/__/.test(name)) return; o.position.set(0, 0, 0); if (city) o.rotation.set(0, 0, 0); void inv;
        o.updateMatrixWorld(true); const push = (m, spin) => { const geo = plain(m.geometry, m.matrixWorld, spin ? m : null, city); ps.push({ geo, base: spin ? new M4().copy(m.matrixWorld) : null, name: m.name }); if (!geo.boundingBox) geo.computeBoundingBox(); const b = geo.boundingBox.clone(); if (spin) b.applyMatrix4(new M4().copyPosition(m.matrixWorld)); box.union(b); };
        const walk = (m, sp) => { sp = sp || (/__/.test(m.name) ? m : null); if (m.isMesh) push(m, sp); m.children.forEach(q => walk(q, sp)); }; walk(o, null);
        const c = box.getCenter(new V3()), z = box.getSize(new V3()); pieces[name] = { set: n, parts: ps, box, c, r: Math.max(z.x, z.z) / 2, h: z.y }; f.names.push(name); });
      f.ok = true; return true;
    })().catch(e => { delete files[n]; console.warn('sky: ' + n, e); return false; });
  }
  /* quantised attributes -> one buffer in piece space, quantisation undone where a part turns by itself */
  function plain(g, m, pivot, vcol) {
    const a = g.attributes, n = a.position.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3), v = new V3(), out = new T.BufferGeometry(), nm = new T.Matrix3(), M = pivot ? new M4().makeScale(...new V3().setFromMatrixScale(m).toArray()) : m; if (pivot) m.scale(new V3(1, 1, 1).divide(new V3().setFromMatrixScale(m))); nm.getNormalMatrix(M);
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(M).toArray(P, i * 3); v.fromBufferAttribute(a.normal, i).applyMatrix3(nm).normalize().toArray(N, i * 3); }
    out.setAttribute('position', new T.BufferAttribute(P, 3)); out.setAttribute('normal', new T.BufferAttribute(N, 3)); out.setAttribute('uv', a.uv); if (vcol) { if (a.color) out.setAttribute('color', a.color); else { const c = new Float32Array(n * 3).fill(1); out.setAttribute('color', new T.BufferAttribute(c, 3)); } } out.setIndex(g.index); return out;
  }
  function dropSet(n) { const f = files[n]; if (!f) return; delete files[n]; (f.names || []).forEach(k => { pieces[k].parts.forEach(p => { if (p.im) { p.im.removeFromParent(); p.im.dispose(); } p.geo.dispose(); }); delete pieces[k]; }); f.map && f.map.dispose(); f.mat && f.mat.dispose(); }
  const far = {}; const FAR = i => 'sky_far_' + i + '.webp';
  function loadFar(k) { if (far[k]) return far[k].job; const f = far[k] = {}; return f.job = tex(FAR(k), true).then(t => { if (far[k] !== f) { t.dispose(); return false; } t.wrapS = T.MirroredRepeatWrapping; t.anisotropy = 1; f.tex = t; return true; }, () => { delete far[k]; return false; }); }
  function dropFar(k) { const f = far[k]; delete far[k]; f && f.tex && f.tex.dispose(); }
  function loadFx() { return fxJob || (fxJob = tex('sky_fx.webp').then(t => { fx = t; mist.material.uniforms.map.value = t; return true; }, () => false)); }
  let want = -1;
  S.load = async function (section, o) {
    section = clamp(section | 0, 0, 11); want = section; build(); const keep = new Set([...SETS_OF[section], ...(section < 11 ? SETS_OF[section + 1] : [])]);
    const now = Promise.all([loadFx(), loadFar(KEYS[section]), ...SETS_OF[section].map(loadSet)]); await now; if (want !== section) return S.ready(section);
    Object.keys(files).forEach(n => { if (!keep.has(n)) dropSet(n); }); Object.keys(far).forEach(k => { const i = KEYS.indexOf(k); if (i >= 0 && Math.abs(i - section) > 1) dropFar(k); });
    if (section < 11 && !(o && o.alone)) Promise.all([loadFar(KEYS[section + 1]), ...SETS_OF[section + 1].map(loadSet)]); return S.ready(section);
  };
  S.ready = s => !!(far[KEYS[s]] && far[KEYS[s]].tex && SETS_OF[s].every(n => files[n] && files[n].ok));

  /* ------------------------------------------------------------------ meshes that are always there */
  const root = S.root = new T.Group(); root.name = 'sky36'; let built = false, back, stars, dust, mist, ether, lines, tmp = new M4(), dummy = new T.Object3D(), h0 = -1, view = { hw: 1, hh: 1, asp: 1.7, port: 0 };
  const quad = () => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); return g; };
  const NMIST = 26, NETH = 14;
  function build() {
    if (built) return; built = true; const add = (m, order, name) => { m.frustumCulled = false; m.renderOrder = order; m.name = name; root.add(m); return m; }, px = new T.DataTexture(new Uint8Array([90, 170, 255, 255]), 1, 1); px.needsUpdate = true; B.uA.value = B.uB.value = B.uC.value = px;
    back = add(new T.Mesh(quad(), new T.ShaderMaterial({ uniforms: B, vertexShader: QV, fragmentShader: BACKF, depthTest: false, depthWrite: false, toneMapped: false })), -10, 'painting');
    { const n = 420, p = new Float32Array(n * 3), s = new Float32Array(n * 4); for (let i = 0; i < n; i++) { p.set([rnd(i), rnd(i + .37), .25 + .5 * rnd(i + .7)], i * 3); s.set([rnd(i + 5.1), rnd(i + 6.2), rnd(i + 7.3), rnd(i + 8.4)], i * 4); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('aS', new T.BufferAttribute(s, 4)); stars = add(new T.Points(g, new T.ShaderMaterial({ uniforms: ST, vertexShader: STARV, fragmentShader: STARF, blending: T.AdditiveBlending, depthTest: false, depthWrite: false, transparent: false, toneMapped: false })), -9, 'stars'); }
    { const n = 170, p = new Float32Array(n * 3), s = new Float32Array(n * 3); for (let i = 0; i < n; i++) { p.set([rnd(i + .1) * 2 - 1, rnd(i + .9), lerp(12, -40, rnd(i + .4))], i * 3); s.set([rnd(i + 1.1), i / n, rnd(i + 3.3)], i * 3); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('aR', new T.BufferAttribute(s, 3)); dust = add(new T.Points(g, new T.ShaderMaterial({ uniforms: DU, vertexShader: DUSTV, fragmentShader: DUSTF, transparent: true, depthWrite: false, toneMapped: false })), 6, 'dust'); }
    { const g = new T.InstancedBufferGeometry(), q = new T.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv); g.setAttribute('aCell', new T.InstancedBufferAttribute(new Float32Array(NMIST * 4), 4)); g.setAttribute('aCol', new T.InstancedBufferAttribute(new Float32Array(NMIST * 4), 4)); const m = new T.InstancedMesh(g, new T.ShaderMaterial({ uniforms: { map: { value: null }, uBlur: U.uBlur }, vertexShader: MISTV, fragmentShader: MISTF, transparent: true, depthWrite: false, toneMapped: false }), NMIST); m.count = 0; mist = add(m, 4, 'mist'); }
    { const q = new T.PlaneGeometry(1, 1, 60, 6); q.translate(.5, .5, 0); const g = new T.InstancedBufferGeometry(); g.index = q.index; g.setAttribute('position', q.attributes.position); for (const k of ['aA', 'aC1', 'aC2']) g.setAttribute(k, new T.InstancedBufferAttribute(new Float32Array(NETH * 4), 4)); const m = new T.InstancedMesh(g, new T.ShaderMaterial({ uniforms: { uTime: U.uTime, uBlur: U.uBlur }, vertexShader: ETHV, fragmentShader: ETHF, blending: T.AdditiveBlending, side: T.DoubleSide, transparent: true, depthWrite: false, toneMapped: false }), NETH); m.count = 0; ether = add(m, 3, 'light'); }
    lines = add(new T.Mesh(quad(), new T.ShaderMaterial({ uniforms: LN, vertexShader: QV, fragmentShader: LINEF, blending: T.AdditiveBlending, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })), 30, 'lines'); lines.visible = false;
  }
  const CAP = 14;
  function mesh(p, mat) { if (p.im) return p.im; const g = p.geo; g.setAttribute('aTint', new T.InstancedBufferAttribute(new Float32Array(CAP * 4), 4)); g.setAttribute('aFx', new T.InstancedBufferAttribute(new Float32Array(CAP * 4), 4)); const m = p.im = new T.InstancedMesh(g, mat, CAP); m.frustumCulled = false; m.count = 0; m.name = p.name; root.add(m); return m; }

  /* ------------------------------------------------------------------ placing */
  const HAZE = { n: .55, m: 1, f: 1.25 }, Z = { n: [-5, 5], m: [-34, 12], f: [-92, 20] }, K = { n: 4, m: 5.2, f: 9 };
  function prep(l, i) {           // fills in what the table leaves open, once
    if (l.P) return l.P; l.P = []; let q = i * 17.3;
    for (const lane of ['n', 'm', 'f']) for (const [name, s, y, o_] of l[lane]) { const o = o_ || {}; q += 1.7; const r = rnd(q), r2 = rnd(q + .5);
      l.P.push({ name, lane, s, y: (i + y) * H, z: o.z !== undefined ? o.z : Z[lane][0] - Z[lane][1] * (r - .3), k: K[lane] * (o.k || 1) * (lane === 'n' ? 1 : .94 + r2 * .12), u: o.u, ry: (o.y !== undefined ? o.y : (r - .5) * 50) * D, tilt: o.tilt, spin: o.spin, tint: C(o.t || '#ffffff'), hue: (o.h || 0) * D, bob: o.bob || 0, g: o.g || 0, hz: o.hz !== undefined ? o.hz : HAZE[lane], swim: o.swim || 0, ph: r * 6.28, sway: o.sway, x: o.x }); }
    return l.P;
  }
  const _q = new T.Quaternion(), _e = new T.Euler(), _p = new V3(), _s = new V3(), _m = new M4(), _m2 = new M4();
  function fill() {
    const h = S.h, time = U.uTime.value, lo = h * H, on = {}; let n = 0; S.count = 0; if (mode) { hideAll(on); ribbons(null); return; }
    for (let i = Math.floor(h) - 1; i <= Math.floor(h) + 1; i++) { const l = LV[i]; if (!l) continue;
      for (const p of prep(l, i)) { const g = pieces[p.name]; if (!g) continue; const y = p.y - lo, d = view.d - p.z, hh = d * view.tan * 1.12 + Math.abs(y) * 0, k = p.k * (p.lane === 'n' ? view.kn : p.lane === 'm' ? view.km : 1), mid = p.abs ? 0 : g.c.y * k; const cy = y - (p.z - view.d) * 0 ; if (Math.abs(cy - view.cy - view.pitch * d) > hh + g.h * k * .6 * (1 + U.uBlur.value) + 2) continue;
        const hw = d * view.tan * view.asp; let x = p.x !== undefined ? p.x : p.lane === 'n' ? p.s * (hw * (p.u === undefined ? .50 : p.u) + g.r * k * .82) : p.s * hw * (p.lane === 'm' ? .92 : 1);
        const im = place(g, p, x, y - mid + (p.bob ? Math.sin(time * .9 + p.ph) * p.bob : 0), k, time, on); if (im) n++; } }
    hideAll(on); S.count = n;
  }
  function place(g, p, x, y, k, time, on) {
    const f = files[g.set]; if (!f || !f.ok) return 0; const sp = p.spin; if (sp) _e.set(sp[0] * time * 6.283 + p.ph, sp[1] * time * 6.283 + p.ry, sp[2] * time * 6.283); else _e.set(p.tilt ? p.tilt[0] * D : 0, p.ry + (p.sway ? Math.sin(time * .7 + p.ph) * p.sway * D : 0), p.tilt ? p.tilt[1] * D : 0, 'YXZ'); if (sp) _e.order = 'XYZ'; _q.setFromEuler(_e);
    if (sp) { _p.copy(g.c).multiplyScalar(-k).applyQuaternion(_q); _p.x += x; _p.y += y + g.c.y * k; _p.z += p.z; } else _p.set(x, y, p.z); _m.compose(_p, _q, _s.setScalar(k)); if (p.sy) _m.scale(_s.set(1, p.sy, 1));
    for (const q of g.parts) { const im = mesh(q, f.mat), c = on[im.id] || 0; if (c >= CAP) continue; if (q.base) { _m2.makeRotationY(time * (/(\d+)$/.test(q.name) ? .6 : .35) * (p.ph > 3 ? 1 : -1)); _m2.premultiply(q.base).premultiply(_m); im.setMatrixAt(c, _m2); } else im.setMatrixAt(c, _m);
      const a = q.geo.attributes, t = p.tint; a.aTint.setXYZW(c, t.r, t.g, t.b, p.g); a.aFx.setXYZW(c, 0, p.hue, p.hz, p.swim); on[im.id] = c + 1; on['m' + im.id] = im; }
    return 1;
  }
  function hideAll(on) { for (const k in pieces) for (const q of pieces[k].parts) if (q.im) { const c = on[q.im.id] || 0; q.im.count = c; q.im.visible = c > 0; if (c) { q.im.instanceMatrix.needsUpdate = true; q.geo.attributes.aTint.needsUpdate = q.geo.attributes.aFx.needsUpdate = true; } } }
  /* clouds on cards and ribbons of light */
  const cardA = [];
  function cards() {
    if (!mist) return; const h = S.h, lo = h * H, A = mist.geometry.attributes; cardA.length = 0;
    if (mode) { const d = SPEC[mode]; d.c.forEach((c, i) => { const w = c[4], span = view.d * 2 * view.tan * 4 + w * 2, sx = mode === 'dragon' ? ((c[1] * span - panX * c[7]) % span + span * 1.5) % span - span / 2 : c[1] * (view.d - c[3]) * view.tan * view.asp; cardA.push([c[0], sx, c[2] * (view.d - c[3]) * view.tan + view.cy + view.pitch * (view.d - c[3]), c[3], w, c[5], c[6], i % 2 ? 1 : -1]); }); }
    else for (let i = Math.floor(h) - 1; i <= Math.floor(h) + 1; i++) { const l = LV[i]; if (l) l.c.forEach((c, j) => { const y = (i + c[2]) * H - lo, d = view.d - c[3], w = c[4] * lerp(1, .8, view.port); if (Math.abs(y - view.cy - view.pitch * d) < d * view.tan + w * .5) cardA.push([c[0], c[1] * d * view.tan * view.asp, y, c[3], w, c[5], c[6] * smooth(1.6, 1.1, Math.abs(i + .5 - h)), (i + j) % 2 ? 1 : -1]); }); }
    cardA.sort((a, b) => a[3] - b[3]); const n = Math.min(NMIST, cardA.length); for (let i = 0; i < n; i++) { const c = cardA[i], col = TC(c[5]); _m.makeScale(c[4], c[4] * .5, 1).setPosition(c[1], c[2], c[3]); mist.setMatrixAt(i, _m); A.aCell.setXYZW(i, c[0] % 2, Math.floor(c[0] / 2), c[7], 0); A.aCol.setXYZW(i, col.r, col.g, col.b, c[6]); }
    mist.count = n; mist.visible = n > 0; mist.instanceMatrix.needsUpdate = A.aCell.needsUpdate = A.aCol.needsUpdate = true;
  }
  const tcs = {}, TC = h => tcs[h] || (tcs[h] = C(h)), KIND = { aurora: 0, wind: 1, tail: 2, arc: 3, beam: 4 };
  /* e: [kind, x -1..1, height, depth, length, width, colour a, colour b, strength, turn in degrees, phase or angle] */
  function ribbons() {
    if (!ether) return; let n = 0; const h = S.h, lo = h * H, A = ether.geometry.attributes; const put = (e, y, x) => { if (n >= NETH) return; const a = TC(e[6]), b = TC(e[7]); _m.makeRotationZ((e[9] || 0) * D).setPosition(x, y, e[3]); ether.setMatrixAt(n, _m); A.aA.setXYZW(n, KIND[e[0]], e[4], e[5], e[10] || n * 1.7); A.aC1.setXYZW(n, a.r, a.g, a.b, e[8]); A.aC2.setXYZW(n, b.r, b.g, b.b, e[8]); n++; };
    if (!mode) for (let i = Math.floor(h) - 1; i <= Math.floor(h) + 1; i++) { const l = LV[i]; if (l) l.e.forEach(e => { const d = view.d - e[3], y = (i + e[2]) * H - lo; if (Math.abs(y - view.cy - view.pitch * d) < d * view.tan + Math.max(e[4], e[5])) put(e, y, e[1] * d * view.tan * view.asp); }); }
    ether.count = n; ether.visible = n > 0; ether.instanceMatrix.needsUpdate = A.aA.needsUpdate = A.aC1.needsUpdate = A.aC2.needsUpdate = true;
  }

  /* ------------------------------------------------------------------ camera, light, painting */
  let blurK = 0, mode = null, mixT = 0, mixD = 0, panX = 0, modeFrom = null; S.h = .5;
  S.frame = function (cam, dx, dy) {
    const a = cam.aspect || innerWidth / innerHeight; view.port = smooth(1.25, .62, a); view.d = lerp(DIST[0], DIST[1], view.port); const fov = lerp(FOV[0], FOV[1], view.port); view.tan = Math.tan(fov * D / 2); view.asp = a; view.pitch = Math.tan(9 * D); view.cy = -view.d * view.pitch + 1.2;
    view.kn = lerp(1, .62, view.port); view.km = lerp(1, .72, view.port); cam.fov = fov; cam.near = 1; cam.far = 900; cam.updateProjectionMatrix(); _p.set((dx || 0) + 1.2, view.cy + (dy || 0), view.d); cam.position.copy(_p); root.updateMatrixWorld(); root.localToWorld(cam.position); _s.set((dx || 0) * .4, view.cy + view.pitch * view.d + (dy || 0) * .4, 0); root.localToWorld(_s); cam.up.set(0, 1, 0); cam.lookAt(_s); cam.updateMatrixWorld(); return cam;
  };
  const cur = { sun: C('#fff'), up: C('#fff'), dn: C('#fff'), shade: C('#fff'), rim: C('#fff'), dir: new V3(), hzL: C('#fff'), hzH: C('#fff'), hzD: 100, stars: 0 };
  function mood(h) {
    const i = Math.floor(h), f = h - i, up = f > .5, a = env(i), b = env(up ? i + 1 : i - 1), w = up ? smooth(.90, 1.10, f) : 1 - smooth(-.10, .10, f);
    for (const k of ['sun', 'up', 'dn', 'shade', 'rim', 'hzL', 'hzH']) cur[k].copy(a[k]).lerp(b[k], w); cur.dir.copy(a.dir).lerp(b.dir, w).normalize(); cur.hzD = lerp(a.hzD, b.hzD, w); cur.stars = lerp(a.stars, b.stars, w); const n = w > .5 ? b : a; cur.dustC = n.dustC; cur.dustS = n.dustS; cur.dustT = n.dustT; cur.dustN = n.dustN * (1 - 2 * Math.min(w, 1 - w)); return cur;
  }
  const PH = 2;                                                                    // a painting is 2 times as tall as wide
  function window4(o, tier) { const wide = view.asp, hh = Math.min(.60, 1 / wide), ww = Math.min(1, hh * wide), v = clamp(tier / 3, 0, 1) * (PH - hh); o.set((1 - ww) / 2, v / PH, ww, hh / PH); }
  S.set = function (h) {
    build(); S.h = h = clamp(h, 0, 35.999); const sec = Math.floor(h / 3), t = h - sec * 3, e = mood(h);
    U.uSun.value.copy(e.sun); U.uUp.value.copy(e.up); U.uDn.value.copy(e.dn); U.uShade.value.copy(e.shade); U.uRim.value.copy(e.rim); U.uDir.value.copy(e.dir).applyQuaternion(root.quaternion); U.uHzL.value.copy(e.hzL); U.uHzH.value.copy(e.hzH); U.uHzD.value = e.hzD;
    let lo = sec, edge = 2; if (t > 2.8 && sec < 11) edge = lerp(1.5, .5, (t - 2.8) / .2); else if (t < .2 && sec > 0) { lo = sec - 1; edge = lerp(.5, -.5, t / .2); }
    const fa = far[KEYS[lo]], fb = far[KEYS[lo + 1]]; if (fa && fa.tex) B.uA.value = fa.tex; if (fb && fb.tex) B.uB.value = fb.tex; else if (fa && fa.tex) B.uB.value = fa.tex; window4(B.uOA.value, h - lo * 3); window4(B.uOB.value, h - lo * 3 - 3); B.uEdge.value = edge;
    if (!mode) { ST.uK.value = e.stars; DU.uCol.value.copy(e.dustC); DU.uSize.value = e.dustS; DU.uShape.value = e.dustT; DU.uAmt.value = e.dustN; } ST.uScroll.value = h * .22; DU.uY.value = h * H; fill(); cards(); ribbons();
  };
  S.update = function (dt, cam) {
    build(); U.uTime.value += dt; if (mode === 'dragon') { panX += dt * S.pan; } if (mixD) { mixT += dt / mixD; if (mixT >= 1) { mixT = 1; mixD = 0; } } else mixT = 1;
    const R = renderer(), pr = R ? R.getPixelRatio() : 1; if (cam) { const v = new T.Vector2(); R ? R.getDrawingBufferSize(v) : v.set(innerWidth, innerHeight); U.uRes.value.copy(v); const px = v.y; ST.uPx.value = Math.max(1, px / 900) * 1.15; DU.uPx.value = px / (2 * Math.tan(cam.fov * D / 2)); DU.uW.value.set(view.asp * 26 + 6, 1); LN.uAsp.value = view.asp;
      cam.getWorldDirection(_p); _q.copy(root.quaternion).invert(); _p.applyQuaternion(_q); B.uTurn.value.set(clamp(Math.atan2(_p.x, -_p.z) * .5, -.3, .3), clamp((Math.asin(_p.y) - Math.atan(view.pitch)) * .5, -.3, .3)); } void pr;
    const on = mode ? 1 : 0; B.uMix.value = mode || mixD ? (on ? smooth(0, 1, mixT) : 1 - smooth(0, 1, mixT)) : 0; const sp = SPEC[mode || modeFrom]; if (sp && B.uMix.value > 0) { const f = far[sp.far]; if (f && f.tex) B.uC.value = f.tex; const a = view.asp, w = Math.min(1, a * sp.hh), hh = Math.min(sp.hh, 1 / a); B.uOC.value.set((1 - w) / 2 + (mode === 'dragon' ? panX * .0011 : 0), (1 - hh * sp.ph) * .5, w, hh * sp.ph); }
    U.uBlur.value += (blurK - U.uBlur.value) * Math.min(1, dt * 14 + (dt > .2 ? 1 : 0)); const storm = mode === 'storm'; LN.uRad.value = storm ? 1 : 0; LN.uK.value = storm ? .55 * mixT : U.uBlur.value * .8; LN.uCol.value.set(storm ? '#cfc4ff' : '#ffffff'); lines.visible = LN.uK.value > .01;
    if (mode) { const d = SPEC[mode]; ST.uK.value = d.stars || 0; DU.uCol.value.set(d.dust[0]); DU.uSize.value = d.dust[1]; DU.uShape.value = d.dust[2]; DU.uAmt.value = d.dust[3]; }
    fill(); cards(); if (!mode) ribbons();
  };
  const renderer = () => S.renderer || (EGG.stage && EGG.stage.renderer) || null;
  S.blur = k => { blurK = clamp(k, 0, 1); };
  //SPECIAL
  S.special = function (name, ms) { build(); modeFrom = mode; mode = name || null; mixT = 0; mixD = (ms || 0) / 1000; if (!mixD) mixT = 1; panX = 0; return name ? Promise.all([loadFx(), loadFar(SPEC[name].far)]) : Promise.resolve(); };
  S.light = h => { const e = mood(clamp(h, 0, 35.999)); return { sun: 2.2, hemi: 1.1, sunColor: '#' + e.sun.clone().multiplyScalar(1 / Math.max(e.sun.r, e.sun.g, e.sun.b)).getHexString(), skyColor: '#' + e.up.clone().multiplyScalar(1 / Math.max(e.up.r, e.up.g, e.up.b)).getHexString(), groundColor: '#' + e.dn.clone().multiplyScalar(1 / Math.max(e.dn.r, e.dn.g, e.dn.b)).getHexString() }; };
  S.info = () => { let calls = 0, tris = 0; root.traverse(o => { if ((o.isMesh || o.isPoints) && o.visible && !(o.isInstancedMesh && !o.count)) { calls++; if (o.isMesh) tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : 1); } }); return { calls, tris, pieces: S.count, sets: Object.keys(files), far: Object.keys(far) }; };
  S.dispose = function () { Object.keys(files).forEach(dropSet); Object.keys(far).forEach(dropFar); if (fx) fx.dispose(); fx = fxJob = null; root.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); root.clear(); root.removeFromParent(); built = false; mist = ether = null; want = -1; mode = modeFrom = null; };
  Object.assign(S, { LV, KEYS, pieces, files, view, env }); EGG.sky = S;
})();
