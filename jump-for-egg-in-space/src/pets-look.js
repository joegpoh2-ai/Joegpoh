/* pets-look.js - finishes for petKit pets: gold, crystal, rainbow, and flame for the giants.  window.EGG.petLook   (load after pets-material.js)

   EGG.petLook.apply(pet, look, opts)      pet from EGG.petKit.make(). look: 'gold' | 'crystal' | 'rainbow' | 'flame' | null (back to normal). Can be called again at any time; eyes and mouth stay as they are
        opts.facet   how many facets fit into one pet height (gold 5, crystal 6)
        opts.big     true for the giants in the park: wider veins, more light from inside
   EGG.petLook.LOOKS                       names.   pet.lookName holds the current one
   One program per look and no extra draw call, texture or pass. Time runs with toyMaterial.time. */
(function () {
  const T = window.THREE, EGG = window.EGG = window.EGG || {}, LOOKS = ['gold', 'crystal', 'rainbow', 'flame'];
  const PARS = `uniform float lkFacet, lkBig, lkTime; vec3 lkN = vec3( 0.0 ), lkAdd = vec3( 0.0 ); float lkKeep = 0.0, lkEdge = 1.0, lkRnd = 0.5; vec3 lkCol = vec3( 0.0 );
vec3 lkHash( vec3 p ) { p = fract( p * vec3( 0.1031, 0.1030, 0.0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.xxy + p.yxx ) * p.zyx ); }
/* cut-gem facets: the nearest seed gives the facet its tilt and tone, the distance to the next one gives the bright seam */
void lkCells( vec3 p ) { vec3 b = floor( p - 0.5 ), m1 = vec3( 9.0 ), m2 = vec3( 9.0 ), h1 = vec3( 0.0 ); float d1 = 1e3, d2 = 1e3;
	for ( int i = 0; i < 8; i++ ) { vec3 o = vec3( float( i & 1 ), float( ( i >> 1 ) & 1 ), float( i >> 2 ) ), c = b + o, h = lkHash( c + 7.3 ), r = c + 0.5 + ( h - 0.5 ) * 0.62 - p; float d = dot( r, r ); if ( d < d1 ) { d2 = d1; m2 = m1; d1 = d; m1 = r; h1 = h; } else if ( d < d2 ) { d2 = d; m2 = r; } }
	lkEdge = dot( 0.5 * ( m1 + m2 ), normalize( m2 - m1 + 1e-5 ) ); lkN = h1 * 2.0 - 1.0; lkRnd = fract( h1.x * 7.0 + h1.y * 3.0 ); }
vec3 lkHue( float h ) { return saturate( abs( fract( h + vec3( 0.0, 0.6667, 0.3333 ) ) * 6.0 - 3.0 ) - 1.0 ); }
`;
  // runs on the finished display colour `col` of the pet (sRGB values), before it turns linear. k: painted light
  const ALB = {
    crystal: `lkCells( vFace.xyz * lkFacet ); float lw = min( 0.02, fwidth( lkEdge ) ); float seam = 1.0 - smoothstep( 0.002 + 0.006 * lkBig, 0.016 + 0.030 * lkBig + lw, lkEdge ); float g = dot( col, vec3( 0.3, 0.59, 0.11 ) );
	vec3 own = max( vec3( 0.0 ), mix( vec3( g ), col, 1.45 ) ); own /= max( 0.12, max( own.r, max( own.g, own.b ) ) ); own = mix( own, vec3( 0.30, 0.88, 1.0 ), 0.38 ) * mix( vec3( 0.70, 0.90, 1.0 ), vec3( 0.80, 1.0, 1.0 ), lkRnd );      // giants keep their own colour, turned to clear ice
	vec3 pri = mix( lkHue( 0.49 + 0.42 * fract( lkRnd * 1.7 + vFace.y * 0.35 ) ), vec3( 1.0 ), 0.30 ); vec3 ice = mix( pri, own, lkBig ) * mix( 0.66, 1.0, smoothstep( 0.0, 0.55, g ) ) * ( 0.82 + 0.30 * fract( lkRnd * 3.0 ) );                       // small ones are a prism: aqua, violet, pink from facet to facet
	ice = mix( ice, vec3( 0.95, 0.99, 1.0 ), smoothstep( 0.78, 1.0, fract( lkRnd * 5.0 ) ) * 0.60 ); lkCol = mix( ice, mix( ice, vec3( 0.95, 1.0, 1.0 ), 0.85 ), seam * ( 0.55 + 0.25 * lkBig ) ); col = mix( lkCol, col, lkKeep );`,
    gold: `float g = pow( saturate( dot( col, vec3( 0.36, 0.52, 0.12 ) ) ), 0.75 ); if ( lkBig > 0.5 ) lkCells( vFace.xyz * lkFacet ); lkCol = vec3( mix( 0.52, 1.06, smoothstep( 0.05, 0.85, g ) ) * ( 1.0 + ( lkRnd - 0.5 ) * 0.12 * lkBig ) ); col = mix( vec3( 1.0, 0.72, 0.10 ) * lkCol, col, lkKeep );`,
    rainbow: `float g = dot( col, vec3( 0.3, 0.59, 0.11 ) ), h = vFace.y * 0.75 - vFace.z * 0.45 + 0.12 * sin( vFace.x * 7.0 + lkTime * 0.9 ) - lkTime * 0.16; vec3 rb = lkHue( h ); rb = mix( rb, vec3( 1.0 ), 0.20 ); lkCol = rb * mix( 0.62, 1.12, smoothstep( 0.05, 0.75, g ) ); lkCol = mix( lkCol, vec3( 1.0 ), smoothstep( 0.8, 1.0, g ) * 0.35 ); col = mix( lkCol, col, lkKeep );`,
    flame: `vec3 q = vFace.xyz * vec3( 5.0, 3.2, 5.0 ) - vec3( 0.0, lkTime * 0.85, 0.0 ); float n = sin( q.x + 1.7 * sin( q.y * 1.3 + q.z ) ) * sin( q.y * 1.7 + 1.3 * sin( q.z * 1.4 + q.x ) ) * 0.5 + 0.5; n = mix( n, sin( q.z * 1.9 + 2.1 * sin( q.y * 2.3 + q.x * 0.7 ) ) * 0.5 + 0.5, 0.4 ); lkCells( vFace.xyz * lkFacet + vec3( 0.0, 0.12 * sin( lkTime * 0.6 ), 0.0 ) ); float seam = 1.0 - smoothstep( 0.02, 0.12 + min( 0.03, fwidth( lkEdge ) ), lkEdge ), g = dot( col, vec3( 0.3, 0.59, 0.11 ) );
	float t = saturate( vFace.y * 0.55 + n * 0.42 + g * 0.25 - 0.12 ); vec3 f = mix( vec3( 0.62, 0.02, 0.06 ), vec3( 1.0, 0.24, 0.02 ), smoothstep( 0.05, 0.42, t ) ); f = mix( f, vec3( 1.0, 0.66, 0.05 ), smoothstep( 0.42, 0.78, t ) ); f = mix( f, vec3( 1.0, 0.95, 0.45 ), smoothstep( 0.78, 1.05, t ) ); lkCol = mix( f, vec3( 1.0, 0.86, 0.28 ), seam * ( 0.45 + 0.45 * n ) ); lkRnd = n; lkEdge = seam; col = mix( lkCol, col, lkKeep );`
  };
  const SLIV = 'float lkSl = 1.0 - smoothstep( 0.22, 0.65, length( fwidth( normal ) ) );';   // hair-thin triangles where two body parts meet must not light up
  const NRM = { crystal: 'normal = normalize( normal + ( viewMatrix * vec4( lkN, 0.0 ) ).xyz * 0.55 * ( 1.0 - lkKeep ) );', gold: 'if ( lkBig > 0.5 ) normal = normalize( normal + ( viewMatrix * vec4( lkN, 0.0 ) ).xyz * 0.20 * ( 1.0 - lkKeep ) );', rainbow: '', flame: 'normal = normalize( normal + ( viewMatrix * vec4( lkN, 0.0 ) ).xyz * 0.18 * ( 1.0 - lkKeep ) );' };
  const OUT = {
    crystal: `{ vec3 V3 = normalize( vViewPosition ); float nv = saturate( dot( normal, V3 ) ), fr = lkSl * pow( 1.0 - nv, 3.0 ); vec3 rf = ( vec4( reflect( -V3, normal ), 0.0 ) * viewMatrix ).xyz, rt = ( vec4( refract( -V3, normal, 0.78 ), 0.0 ) * viewMatrix ).xyz; vec3 e = toyEnv( rf ), c = diffuseColor.rgb;
	float inner = 0.5 + 0.5 * sin( dot( rt, vec3( 7.0, 9.0, 5.0 ) ) + lkRnd * 6.0 ); vec3 cr = c * ( 0.50 + 1.05 * inner ) + c * c * 0.40; cr = mix( cr, outgoingLight, 0.34 ); cr += e * ( 0.06 + 0.50 * fr ) + mix( vec3( 0.45, 0.85, 1.0 ), vec3( 1.0, 0.55, 0.95 ), 0.5 + 0.5 * normal.x ) * fr * 0.42; float tw = pow( saturate( sin( lkTime * 1.3 + lkRnd * 40.0 ) ), 24.0 ); cr += vec3( 0.8, 0.95, 1.0 ) * tw * 0.35 * step( 0.6, lkRnd ); outgoingLight = mix( cr, outgoingLight, lkKeep ); }`,
    gold: `{ vec3 V3 = normalize( vViewPosition ); vec3 rf = ( vec4( reflect( -V3, normal ), 0.0 ) * viewMatrix ).xyz; float y = rf.y, fr = lkSl * pow( 1.0 - saturate( dot( normal, V3 ) ), 3.0 );   // polished metal: only what it mirrors, a warm room with a dark horizon and two lamps
	float v = 0.34 + 0.50 * smoothstep( -0.05, 0.85, y ) - 0.30 * exp( -pow( ( y + 0.02 ) * 4.2, 2.0 ) ) + 0.34 * smoothstep( -0.25, -0.95, y ); v += 0.55 * smoothstep( 0.80, 0.96, dot( rf, normalize( vec3( -0.50, 0.62, 0.60 ) ) ) ) + 0.22 * smoothstep( 0.86, 0.97, dot( rf, normalize( vec3( 0.85, 0.25, 0.45 ) ) ) );
	vec3 au = mix( vec3( 0.20, 0.050, 0.0 ), vec3( 0.95, 0.42, 0.008 ), smoothstep( 0.02, 0.52, v ) ); au = mix( au, vec3( 1.0, 0.80, 0.16 ), smoothstep( 0.45, 0.82, v ) ); au = mix( au, vec3( 1.0, 0.97, 0.72 ), smoothstep( 0.85, 1.25, v ) ); au *= lkCol.r * ( 0.74 + 0.30 * saturate( toySun * 2.0 ) ); au += vec3( 1.0, 0.66, 0.12 ) * fr * 0.30; outgoingLight = mix( au, outgoingLight, lkKeep ); }`,
    rainbow: `{ vec3 V3 = normalize( vViewPosition ); float fr = lkSl * pow( 1.0 - saturate( dot( normal, V3 ) ), 2.0 ); vec3 rf = ( vec4( reflect( -V3, normal ), 0.0 ) * viewMatrix ).xyz; outgoingLight += ( 1.0 - lkKeep ) * ( diffuseColor.rgb * 0.22 + toyEnv( rf ) * ( 0.05 + 0.35 * fr ) + pow( lkHue( vFace.y * 0.75 + 0.35 - lkTime * 0.16 ), vec3( 2.2 ) ) * fr * 0.45 ); }`,
    flame: `{ vec3 V3 = normalize( vViewPosition ); float fr = lkSl * pow( 1.0 - saturate( dot( normal, V3 ) ), 2.2 ); outgoingLight = mix( mix( outgoingLight, diffuseColor.rgb * 1.10, 0.46 ) + vec3( 1.0, 0.42, 0.04 ) * fr * 0.75 + vec3( 1.0, 0.5, 0.05 ) * lkEdge * ( 0.10 + 0.22 * lkRnd ), outgoingLight, lkKeep ); }`
  };
  const LIN = 'diffuseColor.rgb = pow( max( col, vec3( 0.0 ) ), vec3( 2.2 ) );', MOUTH = 'col = mix( col, petInk( t ) * lit, t.a );', EYE = 'col = mix( col, ec * lit, t.a );';
  function apply(pet, look, o) {
    const m = pet.material, d = m.userData; o = o || {}; if (!d.plain) d.plain = { obc: m.onBeforeCompile, key: m.customProgramCacheKey, gloss: d.u.uGloss.value }; pet.lookName = look || null; m.needsUpdate = true;
    if (!look || !ALB[look]) { m.onBeforeCompile = d.plain.obc; m.customProgramCacheKey = d.plain.key; d.u.uGloss.value = d.plain.gloss; return pet; }
    const u = d.look = { lkFacet: { value: o.facet || { gold: 5, crystal: 6, flame: 5 }[look] || 6 }, lkBig: { value: o.big ? 1 : 0 }, lkTime: toyMaterial.time }; d.u.uGloss.value = { gold: .5, crystal: .9, rainbow: .7, flame: .15 }[look];
    m.onBeforeCompile = (s, r) => { d.plain.obc(s, r); Object.assign(s.uniforms, u); let f = s.fragmentShader; if (!f.includes(LIN)) { console.warn('petLook: pets-material.js changed, look "' + look + '" is off'); return; }
      f = f.split(MOUTH).join(MOUTH + ' lkKeep = max( lkKeep, t.a );').split(EYE).join(EYE + ' lkKeep = max( lkKeep, t.a );').replace(LIN, '{ ' + ALB[look] + ' }\n' + LIN).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + SLIV + '\n' + NRM[look]); const i = f.lastIndexOf('#include <opaque_fragment>'); f = f.slice(0, i) + OUT[look] + '\n' + f.slice(i); s.fragmentShader = toyMaterial.ENV + PARS + f; };
    m.customProgramCacheKey = () => 'pet-' + look; return pet;
  }
  EGG.petLook = { LOOKS, apply };
})();
