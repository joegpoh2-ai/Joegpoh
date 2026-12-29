/* toy-material.js - classic script, needs window.THREE (r159). Cheap "vinyl toy" shading on top of a baked atlas.
   MeshLambertMaterial (per-pixel in r144+) keeps skinning, instancing, fog and shadows; we only swap the light ramp and add rim + gloss.

   toyGrade()                 call once BEFORE the first render, then renderer.toneMapping = THREE.CustomToneMapping
   toyMaterial(options)       options, all optional:
       map, color             baked atlas / plain tint
       wrap sss sssAmt        light ramp and the warm glow where light turns to shade
       rim rimAmt             sky-coloured edge light. Hero, held bar, egg: .45 or more. Buildings: .2
       gloss                  0 matte wood and cloth, .3 satin, .7 glossy eggs, .9 gold
       shade shadeAmt         colour that unlit areas lean to (violet)
       vertexColors transparent depthWrite side
       instancedHue           per-instance attribute aHue (hue turn, radians)
       sway                   >0: tops of plants move in the wind (toyMaterial.time drives it)
       fill                   light from the lens, so a face turned from the sun still reads (hero .1; stage.meter raises it): uniform uFill
       finish                 true: the atlas alpha is a finish mask (alpha = 1 - shine / 2; shine 0 matte, .3 satin, .5 wet gloss, over .55 polished metal). Adds a small sky reflection
       bend                   true: adds uBend / uHalf, droops the two ends of a barbell (bars.js drives it)
       uniforms pars frag vert key   extension hooks used by stage.js for the lawn; `key` must be unique per variant
     material.userData.u      live uniforms: uFlash (0..1 to white), uFlashCol, uGlow (adds the map itself as light), uRim, uGloss, uHue, uBend, uHalf
   toyMaterial.time           shared { value: seconds }, advanced by stage.update
   blobShadows(max, color)    one instanced quad mesh for soft round shadows (stage.blob wraps it) */
(function () {
  const T = window.THREE, TIME = { value: 0 }; let toyMaterialEnv = '';
  const RAMP = `float toyLit = 1.0, toySun = 0.0, toyFin = 1.0;
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float nl = dot( geometryNormal, directLight.direction );
	float d = smoothstep( -uWrap, 0.85, nl );                       // wrapped: the dark side never goes flat
	float edge = d * ( 1.0 - d ) * 4.0;                              // band where light turns into shade
	vec3 lit = directLight.color * toyLit * mix( vec3( d ), vec3( d ) + uSss * edge, uSssAmt ); // fake skin scatter: warm glow in that band
	toySun += dot( lit, vec3( 0.12 ) );
	reflectedLight.directDiffuse += lit * BRDF_Lambert( material.diffuseColor );
}`;
  const FINISH = `{
	vec3 V = normalize( vViewPosition ); vec3 upV = normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
	outgoingLight *= mix( uShade, vec3( 1.0 ), saturate( toySun ) );                               // shade leans violet, never grey
	float fr = pow( 1.0 - saturate( dot( normal, V ) ), 2.6 );
	outgoingLight += uRim * fr * ( 0.25 + 0.75 * saturate( dot( normal, upV ) * 0.6 + 0.4 ) );   // sky-coloured rim, stronger on top
	#if NUM_DIR_LIGHTS > 0
	vec3 Hh = normalize( directionalLights[ 0 ].direction + V ); float sp = saturate( dot( normal, Hh ) );
	outgoingLight += uGloss * toyFin * toyLit * ( smoothstep( 0.0, 1.0, pow( sp, 60.0 ) ) * 0.55 + pow( sp, 12.0 ) * 0.10 );   // soft plastic highlight
	#endif
	outgoingLight += diffuseColor.rgb * ( uGlow + uFill * ( 0.35 + 0.65 * saturate( dot( normal, V ) ) ) * ( 1.0 - 0.7 * saturate( toySun * 1.2 ) ) );
	outgoingLight = mix( outgoingLight, uFlashCol, uFlash );
}
#include <opaque_fragment>`;
  // mirror of the park: bright sky above, a light band at the horizon, green below. Enough for metal and wet paint
  const ENV = `vec3 toyEnv( vec3 r ) { float y = r.y; vec3 c = mix( vec3( 0.10, 0.45, 0.95 ), vec3( 0.62, 0.90, 1.0 ), smoothstep( 0.75, 0.0, y ) ); c = mix( c, vec3( 1.0, 0.98, 0.90 ), smoothstep( 0.16, 0.0, abs( y - 0.10 ) ) * 0.9 ); c = mix( c, vec3( 0.10, 0.34, 0.12 ), smoothstep( 0.02, -0.16, y ) ); return c + vec3( 1.0, 0.9, 0.7 ) * smoothstep( 0.90, 0.985, dot( r, normalize( vec3( -0.52, 0.74, 0.43 ) ) ) ) * 1.6; }\n`;
  const SHINE = `{ float sh = ( 1.0 - sampledDiffuseColor.a ) * 2.0; vec3 V2 = normalize( vViewPosition ), rw = ( vec4( reflect( -V2, normal ), 0.0 ) * viewMatrix ).xyz, e = toyEnv( rw ); float f2 = pow( 1.0 - saturate( dot( normal, V2 ) ), 4.0 ), metal = smoothstep( 0.52, 0.66, sh );
	outgoingLight = mix( outgoingLight, diffuseColor.rgb * ( 0.30 + 1.45 * e ), metal * 0.62 ); outgoingLight += e * ( 0.03 + 0.5 * f2 ) * smoothstep( 0.25, 0.6, sh ) * ( 1.0 - metal * 0.6 ); toyFin = 0.35 + 2.0 * sh; }\n`;
  toyMaterialEnv = ENV;
  // hue-turn matrix, keeps grey/white/black where they are: one baked pet -> many colourways
  const HUE = `vec3 hueTurn( vec3 c, float a ){ vec3 k = vec3( 0.57735 ); float s = sin( a ), q = cos( a ); return c * q + cross( k, c ) * s + k * dot( k, c ) * ( 1.0 - q ); }\n`;
  const SWAY = `{ vec3 wp = position;
	#ifdef USE_INSTANCING
	wp = ( instanceMatrix * vec4( position, 1.0 ) ).xyz;
	#endif
	float k = uSway * max( 0.0, position.y ); transformed.x += k * ( sin( uTime * 1.7 + wp.x * 0.35 + wp.z * 0.21 ) + 0.4 * sin( uTime * 4.1 + wp.x * 1.3 ) ); transformed.z += k * 0.6 * cos( uTime * 1.3 + wp.z * 0.4 ); }\n`;
  // the two ends hang (or whip up) as a parabola; the grip in the middle stays put
  const BEND = `{ float bx = max( 0.0, abs( ( uBarM * vec4( position, 1.0 ) ).x ) / uHalf - 0.3 ) / 0.7; transformed += uBarDown * uBend * bx * bx; }\n`;
  const toyMaterial = window.toyMaterial = function (o) {
    o = Object.assign({ wrap: 0.45, sss: '#ff5a3c', sssAmt: 0.22, rim: '#9fd8ff', rimAmt: 0.35, gloss: 0.5, hue: 0, instancedHue: false, shade: '#a894f0', shadeAmt: 0.55, sway: 0, bend: false, finish: false, fill: 0, key: '' }, o);
    const m = new T.MeshLambertMaterial({ map: o.map || null, color: o.color || '#ffffff', transparent: !!o.transparent, depthWrite: o.depthWrite !== false, vertexColors: !!o.vertexColors, side: o.side === undefined ? T.FrontSide : o.side, alphaTest: o.alphaTest || 0 });
    const u = m.userData.u = Object.assign({
      uWrap: { value: o.wrap }, uSss: { value: new T.Color(o.sss) }, uSssAmt: { value: o.sssAmt }, uRim: { value: new T.Color(o.rim).multiplyScalar(o.rimAmt) }, uGloss: { value: o.gloss }, uHue: { value: o.hue },
      uShade: { value: new T.Color('#ffffff').lerp(new T.Color(o.shade), o.shadeAmt) }, uFlash: { value: 0 }, uFlashCol: { value: new T.Color('#ffffff') }, uGlow: { value: 0 }, uFill: { value: o.fill }, uSway: { value: o.sway }, uTime: TIME,
      uBend: { value: 0 }, uHalf: { value: 1 }, uBarM: { value: new T.Matrix4() }, uBarDown: { value: new T.Vector3(0, -1, 0) }
    }, o.uniforms);
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u); const D = o.instancedHue ? 'varying float vHue;\n' : 'uniform float uHue;\n';
      let v = '', vp = o.vertPars || '';
      if (o.instancedHue) { vp += 'attribute float aHue; varying float vHue;\n'; v += ' vHue = aHue;\n'; }
      if (o.sway) { vp += 'uniform float uSway, uTime;\n'; v += SWAY; }
      if (o.bend) { vp += 'uniform float uBend, uHalf; uniform mat4 uBarM; uniform vec3 uBarDown;\n'; v += BEND; }
      v += o.vert || '';
      if (v || vp) s.vertexShader = vp + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + v);
      const pars = T.ShaderChunk.lights_lambert_pars_fragment, i = pars.indexOf('void RE_Direct_Lambert'), j = pars.indexOf('void RE_IndirectDiffuse_Lambert');
      s.fragmentShader = 'uniform float uWrap, uSssAmt, uGloss, uFlash, uGlow, uFill; uniform vec3 uSss, uRim, uShade, uFlashCol;\n' + D + HUE + s.fragmentShader
        .replace('#include <lights_lambert_pars_fragment>', pars.slice(0, i) + RAMP + '\n' + pars.slice(j) + '\n' + (o.pars || ''))
        .replace('#include <map_fragment>', '#include <map_fragment>\n' + (o.instancedHue || o.hue || o.hueable ? 'diffuseColor.rgb = max( vec3( 0.0 ), hueTurn( diffuseColor.rgb, ' + (o.instancedHue ? 'vHue' : 'uHue') + ' ) );\n' : '') + (o.frag || ''))
        .replace('#include <opaque_fragment>', (o.finish && o.map ? SHINE : '') + FINISH); if (o.finish) s.fragmentShader = ENV + s.fragmentShader;
    };
    m.customProgramCacheKey = () => 'toy' + (o.instancedHue ? 'i' : o.hue || o.hueable ? 'h' : '') + (o.sway ? 's' : '') + (o.bend ? 'b' : '') + (o.finish && o.map ? 'f' : '') + o.key;
    return m;
  };
  toyMaterial.time = TIME; toyMaterial.ENV = toyMaterialEnv;               // GLSL: vec3 toyEnv( worldDirection )
  /* Final look. r159 has no AgX or Neutral constant, so the curve goes into CustomToneMapping: renderer.toneMapping = THREE.CustomToneMapping. Call once BEFORE the first render. */
  window.toyGrade = function (o) {
    o = Object.assign({ sat: 1.12, contrast: 0.12, shoulder: 0.76, lift: '#120a2a', liftAmt: 0.06 }, o); const l = new T.Color(o.lift);
    T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\([^}]*\}/, `vec3 CustomToneMapping( vec3 c ) {
	c *= toneMappingExposure; float p = max( c.r, max( c.g, c.b ) ); const float s = ${o.shoulder.toFixed(3)};
	if ( p > s ) { float q = s + ( 1.0 - s ) * ( 1.0 - exp( -( p - s ) / ( 1.0 - s ) ) ); c *= q / p; c = mix( c, vec3( q ), saturate( ( p - 1.0 ) * 0.18 ) ); }  // roll off by the peak channel: hue stays put
	float g = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); c = max( vec3( 0.0 ), mix( vec3( g ), c, ${o.sat.toFixed(3)} ) );
	vec3 k = sqrt( min( c, 1.0 ) ); k = mix( k, k * k * ( 3.0 - 2.0 * k ), ${o.contrast.toFixed(3)} ); c = k * k;                        // gentle S curve
	return c + vec3( ${l.r.toFixed(4)}, ${l.g.toFixed(4)}, ${l.b.toFixed(4)} ) * ${o.liftAmt.toFixed(3)} * ( 1.0 - g );                    // blacks lean violet, never dead
}`);
  };
  /* Blob shadow: one instanced quad draw for everything that moves. */
  window.blobShadows = function (max, color) {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 2, 32, 32, 31); g.addColorStop(0, 'rgba(255,255,255,.85)'); g.addColorStop(.45, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    const t = new T.CanvasTexture(c), m = new T.MeshBasicMaterial({ color: color || '#1a2350', map: t, transparent: true, opacity: .62, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false }), q = new T.InstancedMesh(new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m, max); q.count = 0; q.renderOrder = 1; q.frustumCulled = false; return q;
  };
})();
