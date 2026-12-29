/* toy-material.js - classic script, needs window.THREE (r159). Cheap "vinyl toy" shading on top of a baked atlas.
   MeshLambertMaterial (per-pixel in r144+) keeps skinning, instancing, fog and shadows; we only swap the light ramp and add rim + gloss. */
(function () {
  const T = window.THREE;
  const RAMP = `void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float nl = dot( geometryNormal, directLight.direction );
	float d = smoothstep( -uWrap, 0.85, nl );                       // wrapped: the dark side never goes flat
	float edge = d * ( 1.0 - d ) * 4.0;                              // band where light turns into shade
	vec3 lit = directLight.color * mix( vec3( d ), vec3( d ) + uSss * edge, uSssAmt ); // fake skin scatter: warm glow in that band
	reflectedLight.directDiffuse += lit * BRDF_Lambert( material.diffuseColor );
}`;
  const FINISH = `{
	vec3 V = normalize( vViewPosition ); vec3 upV = normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
	float fr = pow( 1.0 - saturate( dot( normal, V ) ), 2.6 );
	outgoingLight += uRim * fr * ( 0.25 + 0.75 * saturate( dot( normal, upV ) * 0.6 + 0.4 ) );   // sky-coloured rim, stronger on top
	#if NUM_DIR_LIGHTS > 0
	vec3 Hh = normalize( directionalLights[ 0 ].direction + V ); float sp = saturate( dot( normal, Hh ) );
	outgoingLight += uGloss * ( smoothstep( 0.0, 1.0, pow( sp, 60.0 ) ) * 0.55 + pow( sp, 12.0 ) * 0.10 );   // soft plastic highlight
	#endif
}
#include <opaque_fragment>`;
  // hue-turn matrix, keeps grey/white/black where they are: one baked pet -> many colourways
  const HUE = `vec3 hueTurn( vec3 c, float a ){ vec3 k = vec3( 0.57735 ); float s = sin( a ), q = cos( a ); return c * q + cross( k, c ) * s + k * dot( k, c ) * ( 1.0 - q ); }\n`;
  window.toyMaterial = function (o) {
    o = Object.assign({ wrap: 0.45, sss: '#ff5a3c', sssAmt: 0.22, rim: '#9fd8ff', rimAmt: 0.35, gloss: 0.5, hue: 0, instancedHue: false }, o);
    const m = new T.MeshLambertMaterial({ map: o.map || null, color: o.color || '#ffffff', transparent: !!o.transparent, depthWrite: o.depthWrite !== false });
    const u = m.userData.u = { uWrap: { value: o.wrap }, uSss: { value: new T.Color(o.sss) }, uSssAmt: { value: o.sssAmt }, uRim: { value: new T.Color(o.rim).multiplyScalar(o.rimAmt) }, uGloss: { value: o.gloss }, uHue: { value: o.hue } };
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u); const D = o.instancedHue ? 'varying float vHue;\n' : 'uniform float uHue;\n';
      if (o.instancedHue) s.vertexShader = 'attribute float aHue; varying float vHue;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vHue = aHue;');
      const pars = T.ShaderChunk.lights_lambert_pars_fragment, i = pars.indexOf('void RE_Direct_Lambert'), j = pars.indexOf('void RE_IndirectDiffuse_Lambert');
      s.fragmentShader = 'uniform float uWrap, uSssAmt, uGloss; uniform vec3 uSss, uRim;\n' + D + HUE + s.fragmentShader
        .replace('#include <lights_lambert_pars_fragment>', pars.slice(0, i) + RAMP + '\n' + pars.slice(j))
        .replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb = max( vec3( 0.0 ), hueTurn( diffuseColor.rgb, ' + (o.instancedHue ? 'vHue' : 'uHue') + ' ) );')
        .replace('#include <opaque_fragment>', FINISH);
    };
    m.customProgramCacheKey = () => 'toy' + (o.instancedHue ? 'i' : '');
    return m;
  };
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
    const t = new T.CanvasTexture(c), m = new T.MeshBasicMaterial({ color: color || '#0c3a1c', alphaMap: null, map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false }), q = new T.InstancedMesh(new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m, max); q.count = 0; q.renderOrder = 1; q.frustumCulled = false; return q;
  };
})();
