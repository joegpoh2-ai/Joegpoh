/* dragons.js - the dragons that carry the eggs, the stone giant with the mallet, and the look of a dragon's egg. Classic script, adds EGG.dragons.
   Needs THREE (r159), three-addons.min.js, toy-material.js; the giant also needs pets-material.js with its set loaded (EGG.petKit).

   await EGG.dragons.load('assets/')                       // dragons.glb + dragons.webp. Or EGG.dragons.init({ gltf, atlas }) with files you loaded yourself
   const d = EGG.dragons.make('jungle');                   // jungle frost fire amethyst void rainbow (EGG.dragons.TYPES)
   scene.add(d.root); d.root.rotation.y = Math.PI / 2;     // nose points to +Z, so this makes it fly to the right of the screen. About 26 units long, belly at y = 0, middle at the origin
   d.play('fly');  d.update(dt);                           // fly (loop) grab (once, then carry) carry (loop) drop (once, then fly) roar (once, then what was on)
   d.hold([eggA, eggB, eggC]);                             // 1 to 3 Object3Ds whose origin is the TOP of the egg... see hold(); they hang in the claws and swing. d.release() gives them back
   d.clawL, d.clawR, d.clawM                               // sockets (Object3D, always upright), one per front claw and one between them
   d.on = name => {}                                       // 'close' when the claws shut, 'open' when they let go, 'flap' on every wing beat
   d.setFlash(k)  d.dispose()
   const g = EGG.dragons.giant();                          // { root, update(dt), play('idle'|'wind'|'smack'), hit, dispose }
   const s = EGG.dragons.eggSkin('frost');                 // see eggSkin() */
(function () {
  const T = window.THREE, EGG = window.EGG = window.EGG || {}, V3 = T.Vector3, M4 = T.Matrix4, S = 10;       // S: one Blender metre is ten game units
  // written by art/blender/dragons.py, do not edit by hand
  /*TABLES*/
  const TB = {
    BONE: {"root":[null,[0.0,0.0,0.0]],"body":["root",[0.0,0.0,0.12]],"hips":["body",[0.0,0.0,-0.12]],"tail1":["hips",[0.0,-0.022,-0.4]],"tail2":["tail1",[0.0,-0.055,-0.6]],"tail3":["tail2",[0.0,-0.075,-0.8]],"tail4":["tail3",[0.0,-0.055,-1.0]],"tail5":["tail4",[0.0,0.0209,-1.2]],"neck1":["body",[0.0,0.0406,0.38]],"neck2":["neck1",[0.0,0.1736,0.6]],"neck3":["neck2",[0.0,0.402,0.8]],"head":["neck3",[0.0,0.478,0.985]],"jaw":["head",[0.0,0.44,1.005]],"armL":["body",[0.14,-0.025,0.25]],"armR":["body",[-0.14,-0.025,0.25]],"foreL":["armL",[0.203,-0.232,0.108]],"foreR":["armR",[-0.203,-0.232,0.108]],"handL":["foreL",[0.18,-0.475,0.236]],"handR":["foreR",[-0.18,-0.475,0.236]],"toesL":["handL",[0.177,-0.545,0.29]],"toesR":["handR",[-0.177,-0.545,0.29]],"thumbL":["handL",[0.177,-0.545,0.23]],"thumbR":["handR",[-0.177,-0.545,0.23]],"clawL":["handL",[0.177,-0.575,0.26]],"clawR":["handR",[-0.177,-0.575,0.26]],"thighL":["hips",[0.122,-0.045,-0.205]],"thighR":["hips",[-0.122,-0.045,-0.205]],"shinL":["thighL",[0.168,-0.25,-0.165]],"shinR":["thighR",[-0.168,-0.25,-0.165]],"footL":["shinL",[0.154,-0.308,-0.475]],"footR":["shinR",[-0.154,-0.308,-0.475]],"wingAL":["body",[0.085,0.135,0.2]],"wingAR":["body",[-0.085,0.135,0.2]],"wingBL":["wingAL",[0.3725,0.2221,0.1]],"wingBR":["wingAR",[-0.3725,0.2221,0.1]],"wingCL":["wingBL",[0.7181,0.3238,0.3]],"wingCR":["wingBR",[-0.7181,0.3238,0.3]]},
    SPINE: [[[-1.42,0.235,0.009,0.008,0.6159,-0.7878,0.009],["tail5","root",1.0]],[[-1.3897,0.1946,0.0121,0.0108,0.587,-0.8096,0.0121],["tail5","root",1.0]],[[-1.3595,0.1539,0.0152,0.0136,0.6189,-0.7854,0.0152],["tail5","root",1.0]],[[-1.3293,0.1191,0.0181,0.0162,0.7007,-0.7134,0.0181],["tail5","tail4",0.955]],[[-1.299,0.0911,0.0209,0.0187,0.7569,-0.6536,0.0209],["tail5","tail4",0.829]],[[-1.2687,0.0665,0.0235,0.0211,0.7942,-0.6076,0.0235],["tail5","tail4",0.703]],[[-1.2385,0.0448,0.026,0.0234,0.829,-0.5591,0.026],["tail5","tail4",0.577]],[[-1.2083,0.0256,0.0286,0.0257,0.8613,-0.5081,0.0286],["tail4","tail5",0.549]],[[-1.178,0.009,0.0312,0.0282,0.8899,-0.4561,0.0312],["tail4","tail5",0.675]],[[-1.1477,-0.0055,0.0338,0.0306,0.9112,-0.4119,0.0338],["tail4","tail5",0.801]],[[-1.1175,-0.0184,0.0365,0.0331,0.9283,-0.3717,0.0365],["tail4","tail5",0.927]],[[-1.0873,-0.0298,0.0391,0.0355,0.9429,-0.333,0.0391],["tail4","tail3",0.936]],[[-1.057,-0.0398,0.0418,0.0381,0.9556,-0.2944,0.0418],["tail4","tail3",0.785]],[[-1.0267,-0.0484,0.0446,0.0406,0.9669,-0.2549,0.0446],["tail4","tail3",0.634]],[[-0.9965,-0.0557,0.0473,0.0433,0.977,-0.213,0.0473],["tail3","tail4",0.518]],[[-0.9662,-0.0617,0.0501,0.046,0.9852,-0.1711,0.0501],["tail3","tail4",0.669]],[[-0.936,-0.0663,0.0529,0.0487,0.991,-0.1338,0.0528],["tail3","tail4",0.82]],[[-0.9058,-0.0698,0.0557,0.0515,0.9949,-0.1002,0.0556],["tail3","tail4",0.971]],[[-0.8755,-0.0724,0.0586,0.0544,0.9976,-0.0694,0.0584],["tail3","tail2",0.877]],[[-0.8452,-0.0741,0.0615,0.0573,0.9991,-0.0406,0.0613],["tail3","tail2",0.726]],[[-0.815,-0.0749,0.0645,0.0604,0.9999,-0.0129,0.0644],["tail3","tail2",0.575]],[[-0.7847,-0.0748,0.0676,0.0637,0.9997,0.0241,0.0676],["tail2","tail3",0.576]],[[-0.7545,-0.0734,0.0707,0.067,0.9979,0.0648,0.071],["tail2","tail3",0.728]],[[-0.7242,-0.0709,0.0739,0.0705,0.9953,0.0965,0.0744],["tail2","tail3",0.879]],[[-0.694,-0.0676,0.0772,0.074,0.9929,0.119,0.0779],["tail2","tail1",0.973]],[[-0.6637,-0.0637,0.0806,0.0777,0.9912,0.1324,0.0816],["tail2","tail1",0.835]],[[-0.6335,-0.0596,0.084,0.0816,0.9906,0.1368,0.0855],["tail2","tail1",0.698]],[[-0.6032,-0.0554,0.0876,0.0856,0.9907,0.1359,0.0896],["tail2","tail1",0.56]],[[-0.573,-0.0511,0.0914,0.0898,0.9884,0.1517,0.0939],["tail1","tail2",0.577]],[[-0.5427,-0.0462,0.0953,0.0943,0.9859,0.1676,0.0986],["tail1","tail2",0.715]],[[-0.5125,-0.0409,0.0994,0.0989,0.9845,0.1756,0.1036],["tail1","tail2",0.852]],[[-0.4823,-0.0354,0.1035,0.1036,0.9844,0.1758,0.1086],["tail1","tail2",0.99]],[[-0.452,-0.0301,0.1076,0.1083,0.9858,0.1679,0.1136],["tail1","hips",0.892]],[[-0.4217,-0.0252,0.1114,0.1129,0.9884,0.1519,0.1186],["tail1","hips",0.776]],[[-0.3915,-0.0208,0.115,0.1172,0.9905,0.1374,0.1233],["tail1","hips",0.66]],[[-0.3612,-0.0167,0.1185,0.1215,0.9911,0.1329,0.1282],["tail1","hips",0.543]],[[-0.331,-0.0127,0.1219,0.1259,0.992,0.1264,0.133],["hips","tail1",0.573]],[[-0.3007,-0.009,0.1252,0.1301,0.9932,0.1162,0.1379],["hips","tail1",0.689]],[[-0.2705,-0.0057,0.1282,0.1342,0.9948,0.1021,0.1425],["hips","tail1",0.806]],[[-0.2403,-0.0029,0.131,0.1378,0.9964,0.0842,0.1469],["hips","tail1",0.922]],[[-0.21,-0.0006,0.1333,0.141,0.998,0.062,0.1508],["hips","body",0.974]],[[-0.1797,0.0008,0.1351,0.1436,0.9994,0.0325,0.1541],["hips","body",0.894]],[[-0.1495,0.0014,0.1364,0.1454,1.0,0.0058,0.1566],["hips","body",0.814]],[[-0.1193,0.0013,0.1371,0.1466,0.9999,-0.011,0.1587],["hips","body",0.735]],[[-0.089,0.0008,0.1377,0.1476,0.9998,-0.0182,0.1606],["hips","body",0.655]],[[-0.0587,0.0002,0.1382,0.1487,0.9999,-0.016,0.1626],["hips","body",0.576]],[[-0.0285,-0.0001,0.139,0.1501,1.0,-0.0042,0.165],["body","hips",0.504]],[[0.0017,0.0,0.1401,0.1522,0.9999,0.0108,0.1682],["body","hips",0.584]],[[0.032,0.0004,0.1418,0.1552,0.9999,0.0102,0.1726],["body","hips",0.663]],[[0.0623,0.0007,0.1438,0.1589,0.9999,0.011,0.1778],["body","hips",0.743]],[[0.0925,0.0011,0.146,0.163,0.9999,0.0169,0.1835],["body","hips",0.822]],[[0.1227,0.0017,0.1482,0.167,0.9996,0.0283,0.1891],["body","hips",0.902]],[[0.153,0.0028,0.1501,0.1706,0.9989,0.0464,0.1943],["body","hips",0.982]],[[0.1833,0.0046,0.1516,0.1732,0.9972,0.0741,0.1984],["body","neck1",0.932]],[[0.2135,0.0073,0.1522,0.1742,0.9949,0.1005,0.2009],["body","neck1",0.843]],[[0.2437,0.0107,0.1521,0.1738,0.9926,0.1216,0.2021],["body","neck1",0.754]],[[0.274,0.0148,0.1515,0.1721,0.9882,0.1527,0.202],["body","neck1",0.665]],[[0.3043,0.0201,0.1501,0.1693,0.9809,0.1943,0.2006],["body","neck1",0.576]],[[0.3345,0.0269,0.1482,0.1656,0.9695,0.2452,0.1977],["neck1","body",0.513]],[[0.3647,0.0355,0.1455,0.1612,0.9533,0.3018,0.1931],["neck1","body",0.602]],[[0.395,0.0461,0.1418,0.1556,0.9343,0.3565,0.1859],["neck1","body",0.691]],[[0.4253,0.0586,0.1371,0.1486,0.913,0.4078,0.1763],["neck1","body",0.78]],[[0.4555,0.0731,0.1318,0.1408,0.8901,0.4557,0.1654],["neck1","body",0.869]],[[0.4857,0.0896,0.1264,0.1333,0.8661,0.4997,0.1546],["neck1","body",0.958]],[[0.516,0.1082,0.1214,0.1266,0.8359,0.5488,0.1452],["neck1","neck2",0.92]],[[0.5463,0.1294,0.1162,0.1202,0.8014,0.598,0.1362],["neck1","neck2",0.769]],[[0.5765,0.1533,0.111,0.1141,0.7689,0.6393,0.1275],["neck1","neck2",0.617]],[[0.6068,0.1797,0.106,0.1083,0.7383,0.6744,0.1193],["neck2","neck1",0.534]],[[0.637,0.2091,0.1015,0.1032,0.6863,0.7273,0.1121],["neck2","neck1",0.685]],[[0.6673,0.2437,0.0974,0.0988,0.6382,0.7699,0.106],["neck2","neck1",0.836]],[[0.6975,0.2809,0.0938,0.095,0.6318,0.7751,0.1008],["neck2","neck1",0.987]],[[0.7277,0.3173,0.0908,0.0916,0.6312,0.7756,0.0961],["neck2","neck3",0.854]],[[0.758,0.3554,0.0883,0.0888,0.6265,0.7794,0.0922],["neck2","neck3",0.695]],[[0.7883,0.3904,0.0866,0.0866,0.6939,0.7199,0.0891],["neck2","neck3",0.536]],[[0.8185,0.4183,0.0854,0.0853,0.7663,0.6424,0.0866],["neck3","neck2",0.624]],[[0.8487,0.4415,0.085,0.0848,0.8222,0.569,0.0849],["neck3","neck2",0.783]],[[0.879,0.4601,0.0845,0.0844,0.8815,0.4721,0.0831],["neck3","neck2",0.942]],[[0.9093,0.4735,0.0834,0.0835,0.947,0.3203,0.0808],["neck3","head",0.84]],[[0.9395,0.4812,0.0817,0.0824,0.9813,0.1923,0.078],["neck3","head",0.588]],[[0.9698,0.4864,0.0798,0.0812,0.9869,0.1611,0.075],["head","neck3",0.665]],[[1.0,0.492,0.078,0.08,0.9782,0.2079,0.072],["head","neck3",0.917]]],
    WING: {"arm":[[0.0802,0.1544,0.2],[0.2257,0.1907,0.15],[0.3725,0.2221,0.1],[0.5435,0.2802,0.2],[0.7181,0.3238,0.3]],"fingers":[[[0.7181,0.3238,0.3],[0.8728,0.382,0.3221],[1.0301,0.434,0.3182],[1.1823,0.4701,0.2622],[1.3127,0.4826,0.1611],[1.4216,0.4786,0.035]],[[0.7181,0.3238,0.3],[0.8542,0.382,0.2163],[0.9804,0.4276,0.1129],[1.0862,0.4518,-0.0175],[1.1603,0.4464,-0.1693],[1.2093,0.4205,-0.33]],[[0.7181,0.3238,0.3],[0.7865,0.3636,0.1504],[0.8457,0.3906,-0.0056],[0.8894,0.3968,-0.1687],[0.8991,0.3739,-0.3354],[0.8903,0.3358,-0.5]],[[0.7181,0.3238,0.3],[0.7139,0.3421,0.1371],[0.6964,0.3457,-0.0256],[0.664,0.332,-0.1856],[0.62,0.2988,-0.3398],[0.5701,0.256,-0.49]]]},
    TRIS: {"dragon":6942,"dragon__eye":384,"dragon__whisker":270,"dragon__wing":1198} };
  /*END*/

  // ------------------------------------------------------------------ the six looks. pal: body (scales, belly, claws and mouth) / wings (skin, glow, edge) / eye (ink, iris, glint) / two for the add-ons
  const TYPES = {
    jungle: { name: 'Jungle Dragon', odds: 3, luck: 1.5, color: '#3ddc4a', pal: [['#17a53c', '#ffe45c', '#ff9d1f'], ['#0f9a48', '#c8f04a', '#ffc22e'], ['#1c1030', '#ffb818', '#ffffff'], ['#ffb02a', '#fff0a0', '#e8620c'], ['#35c437', '#c9f55a', '#0f7a34']], shade: '#1d4aa8', rim: '#d8ffb0' },
    frost: { name: 'Frost Dragon', odds: 5, luck: 2, color: '#4ac8ff', pal: [['#2f9cf0', '#e4fbff', '#bff2ff'], ['#1f74dc', '#a8f0ff', '#f4ffff'], ['#0f1c4a', '#3df0ff', '#ffffff'], ['#8fe6ff', '#ffffff', '#3aa0ff'], ['#d8fbff', '#ffffff', '#58c8ff']], shade: '#3a3ad0', rim: '#e8fcff' },
    fire: { name: 'Fire Dragon', odds: 12, luck: 3, color: '#ff5a2a', pal: [['#e02a1c', '#ffc93a', '#ffd23e'], ['#b8121e', '#ff9a1c', '#ffe04a'], ['#3a0610', '#ffe13a', '#ffffff'], ['#ffb21c', '#fff3a0', '#ff4a10'], ['#ff7a14', '#ffe85a', '#e81e10']], shade: '#7a1470', rim: '#ffd8a0' },
    amethyst: { name: 'Amethyst Dragon', odds: 30, luck: 5, color: '#b45cff', pal: [['#8a35e0', '#f0c0ff', '#ffc53a'], ['#5f1fc0', '#e07cff', '#ff8ae8'], ['#240a48', '#ff5ad0', '#ffffff'], ['#c46bff', '#ffd8ff', '#7a24e8'], ['#ffc53a', '#fff0a8', '#e0862a']], shade: '#3a1ab0', rim: '#ffd0ff' },
    void: { name: 'Void Dragon', odds: 100, luck: 10, color: '#8a4dff', pal: [['#241a4a', '#5a35c8', '#b48cff'], ['#1a1040', '#7a2cf0', '#e05cff'], ['#0a0420', '#f04cff', '#ffffff'], ['#3a2580', '#c08cff', '#150a38'], ['#7a3cff', '#ff9cff', '#2a1060']], shade: '#2a10a0', rim: '#c89cff' },
    rainbow: { name: 'Rainbow Dragon', odds: 400, luck: 25, color: '#ff7ad0', pal: [['#f4ecff', '#fff6e0', '#ffcf5a'], ['#f0e4ff', '#ffffff', '#ffd0f0'], ['#3a2060', '#4ad8ff', '#ffffff'], ['#ffffff', '#ffffff', '#ffe08a'], ['#ffd45a', '#fff4c0', '#ffa83a']], shade: '#7a6af0', rim: '#ffffff' }
  };
  const KIND = { skin: 0, wing: 1, horn: 2, crystal: 3, flame: 4, hair: 5, eye: 6, leaf: 7 };

  // ------------------------------------------------------------------ material
  const VP = `attribute vec4 aD; attribute vec4 aE; varying vec4 vD; varying vec3 vRest; varying float vSw; uniform float uTime2, uFlow; uniform vec3 uWind;\n`;
  const VM = `{ vD = aD; vRest = position; vSw = aE.x; float a = aE.x, ph = aE.y * 6.2831, w = aE.z;                     // aE: sway along the piece, phase, strength
	if ( w > 0.0 ) { float t = uTime2; vec3 d = vec3( sin( t * 5.1 + ph - a * 3.6 ), sin( t * 6.3 + ph * 1.7 - a * 4.2 ), 0.0 ) * a * a * w; d.z -= abs( d.x ) * .25; transformed += d * uFlow; } }\n`;
  const FP = `varying vec4 vD; varying vec3 vRest; varying float vSw; uniform float uTime2, uStars, uPearl, uIce, uHeat, uTorn, uEyeGlow; uniform vec3 dPal[ 15 ], dShade; float dGloss = 1.0, dGlow = 0.0, dTrans = 0.0, dH = 0.0; vec3 dAdd = vec3( 0.0 ), dTint = vec3( 1.0 );
float h31( vec3 p ) { p = fract( p * vec3( .1031, .1030, .0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.x + p.y ) * p.z ); }
float n3( vec3 p ) { vec3 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( mix( h31( i ), h31( i + vec3( 1, 0, 0 ) ), f.x ), mix( h31( i + vec3( 0, 1, 0 ) ), h31( i + vec3( 1, 1, 0 ) ), f.x ), f.y ), mix( mix( h31( i + vec3( 0, 0, 1 ) ), h31( i + vec3( 1, 0, 1 ) ), f.x ), mix( h31( i + vec3( 0, 1, 1 ) ), h31( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z ); }
vec3 rainbow( float x ) { return clamp( abs( fract( x + vec3( 0.0, .667, .333 ) ) * 6.0 - 3.0 ) - 1.0, 0.0, 1.0 ); }
vec3 candy( float x ) { vec3 c = rainbow( x ); return mix( vec3( .98, .36, .72 ), vec3( 1.0 ), .0 ) * 0.0 + c * .82 + .18 * vec3( 1.0 - c.g * .3, 1.0, 1.0 ); }
vec3 bumped( vec3 P, vec3 N, vec2 g, float fd ) { vec3 sx = dFdx( P ), sy = dFdy( P ), r1 = cross( sy, N ), r2 = cross( N, sx ); float det = dot( sx, r1 ) * fd; vec3 q = sign( det ) * ( g.x * r1 + g.y * r2 ); return normalize( abs( det ) * N - q ); }
`;
  const FC = `{
	vec3 z = texture2D( map, vMapUv ).rgb; float s = max( z.r + z.g + z.b, 1e-3 ), k = s / 0.70; vec3 w = z / s; dH = k; float kd = floor( vD.x + .5 );
	int pi = int( vD.y + .5 ) * 3; vec3 a = dPal[ pi ], b = dPal[ pi + 1 ], c = dPal[ pi + 2 ]; float t = uTime2;
	if ( kd == 5.0 ) { float x = vRest.z * .55 - vSw * .30 + vD.z * .13 - t * .22; a = candy( x ); b = mix( a, vec3( 1.0 ), .55 ); c = candy( x + .12 ); }
	vec3 alb = a * w.r + b * w.g + c * w.b;
	if ( kd == 4.0 ) { float n = n3( vec3( vRest.x * 16.0, vRest.y * 16.0, vRest.z * 16.0 + t * 3.4 ) + vD.z * 9.0 ), q = clamp( vSw * 1.15 + ( n - .5 ) * .65, 0.0, 1.0 ); alb = mix( mix( b, a, smoothstep( .0, .42, q ) ), c, smoothstep( .45, .95, q ) ); dGlow = 1.0; }
	vec3 deep = alb * alb * .66 + alb * dShade * .30;
	vec3 col = mix( deep, alb, smoothstep( .12, 1.0, k ) ) * mix( .52, 1.0, smoothstep( 0.05, .55, k ) );
	col = mix( col, vec3( 1.0, .99, .95 ), clamp( ( k - 1.0 ) * .62, 0.0, .55 ) );
	if ( kd == 1.0 ) dTrans = 1.0; if ( kd == 7.0 ) dTrans = .75;
	if ( kd == 1.0 && uTorn > 0.0 ) {                                                     // smoke wings: the edge frays and drifts away
		float n = n3( vRest * vec3( 22.0, 22.0, 22.0 ) + vec3( 0.0, 0.0, t * 1.1 ) ) * .62 + n3( vRest * 58.0 + vec3( t * .6, 0.0, t * 1.9 ) ) * .38; float e = smoothstep( .55, 1.05, vSw ) * .85 + smoothstep( .15, .6, vSw ) * .14; float q = n - e;
		if ( q < .06 ) discard; dGlow = max( dGlow, ( 1.0 - smoothstep( .06, .26, q ) ) * 1.0 ); col = mix( col, c, 1.0 - smoothstep( .06, .30, q ) );
	}
	if ( kd == 3.0 ) dGloss = 2.4; else if ( kd == 2.0 ) dGloss = 1.25; else if ( kd == 6.0 ) dGloss = 3.2; else if ( kd == 4.0 ) dGloss = 0.0; else if ( kd == 5.0 ) dGloss = 1.0; else if ( kd == 1.0 ) dGloss = .55; else dGloss = .55 + .75 * smoothstep( .7, 1.2, k );
	if ( kd == 6.0 ) dGlow = uEyeGlow * w.g + .25 * w.g;
	diffuseColor.rgb = pow( max( col, vec3( 0.0 ) ), vec3( 2.2 ) );
	if ( kd == 4.0 ) { dAdd = diffuseColor.rgb * ( .85 + .35 * ( 1.0 - vSw ) ); diffuseColor.rgb *= .25; }
}`;
  const FN = `
if ( vD.x < .5 ) { vec2 dx = dFdx( vMapUv ), dy = dFdy( vMapUv ); vec3 l = vec3( 1.0 ); float h0 = dot( texture2D( map, vMapUv ).rgb, l ); vec2 g = vec2( dot( texture2D( map, vMapUv + dx ).rgb, l ) - h0, dot( texture2D( map, vMapUv + dy ).rgb, l ) - h0 ); normal = bumped( - vViewPosition, normal, g * uBump, faceDirection ); }
else if ( vD.x > 2.5 && vD.x < 3.5 ) { vec3 fx = dFdx( vViewPosition ), fy = dFdy( vViewPosition ); normal = normalize( mix( normal, normalize( cross( fx, fy ) ), .82 ) ); }`;
  const FO = `{
	vec3 dV = normalize( vViewPosition ); float dF = 1.0 - saturate( dot( normal, dV ) ); vec3 dR = reflect( - dV, normal );
	#if NUM_DIR_LIGHTS > 0
	if ( dTrans > 0.0 ) { float bl = saturate( dot( - normal, directionalLights[ 0 ].direction ) * .7 + .3 ); outgoingLight += diffuseColor.rgb * directionalLights[ 0 ].color * bl * .26 * dTrans; }
	#endif
	if ( vD.x > 2.5 && vD.x < 3.5 ) { float q = n3( dR * 3.1 + vRest * 9.0 ); outgoingLight = outgoingLight * ( .72 + .6 * q ) + diffuseColor.rgb * ( .20 + .55 * pow( dF, 1.6 ) ) + vec3( .9, .95, 1.0 ) * smoothstep( .72, .90, q ) * .42; }
	if ( vD.x < 1.5 ) {
		outgoingLight += uIce * ( vec3( .55, .85, 1.0 ) * pow( dF, 2.2 ) * .55 + smoothstep( .80, .95, n3( vRest * 95.0 + dV * 2.2 ) ) * .5 * vec3( .8, .95, 1.0 ) );
		if ( uHeat > 0.0 ) { float q = smoothstep( .34, .12, dH / 1.3 ) ; outgoingLight += uHeat * vec3( 1.0, .30, .04 ) * q * ( .6 + .4 * sin( uTime2 * 3.0 + vRest.z * 14.0 ) ) * ( 1.0 - step( .5, vD.x ) ) * .9; }
		if ( uPearl > 0.0 ) { vec3 p = rainbow( dot( normal, vec3( .7, .5, .3 ) ) * .75 + vRest.z * .5 + uTime2 * .05 ); outgoingLight = mix( outgoingLight, outgoingLight * ( .62 + .75 * p ), uPearl * ( .18 + .55 * dF ) ); outgoingLight += uPearl * p * pow( dF, 2.4 ) * .5; }
		if ( uStars > 0.0 ) {                                                             // the night sky shows through the skin: stars sit still behind the dragon
			vec3 vd = - normalize( ( vec4( dV, 0.0 ) * viewMatrix ).xyz ); vec3 st = vec3( 0.0 ); float neb = n3( vd * 9.0 + vec3( uTime2 * .05 ) ) * .6 + n3( vd * 23.0 ) * .4;
			for ( int i = 0; i < 2; i ++ ) { vec3 g = vd * ( i == 0 ? 46.0 : 95.0 ) + float( i ) * 7.3; vec3 id = floor( g ); float h = h31( id ); vec3 o = fract( g ) - .5 - ( vec3( h31( id + 1.7 ), h31( id + 4.1 ), h31( id + 8.3 ) ) - .5 ) * .6; float d = length( o ); float r = i == 0 ? .16 : .15; st += step( .72, h ) * smoothstep( r, 0.0, d ) * ( .6 + .4 * sin( uTime2 * 3.0 + h * 60.0 ) ) * mix( vec3( .75, .85, 1.0 ), vec3( 1.0, .7, 1.0 ), h31( id + 2.0 ) ) * ( i == 0 ? 2.2 : 1.2 ); }
			float in_ = 1.0 - pow( dF, 1.4 ); vec3 sky = mix( vec3( .012, .006, .05 ), vec3( .20, .035, .42 ), smoothstep( .38, .74, neb ) ) + vec3( .02, .16, .34 ) * smoothstep( .55, .85, n3( vd * 13.0 + 5.0 ) ) + st * in_;
			outgoingLight = mix( outgoingLight, sky + outgoingLight * .42, uStars * .80 ); outgoingLight += uStars * vec3( .40, .10, 1.0 ) * pow( dF, 2.0 ) * .95; }
	}
	outgoingLight += dAdd + diffuseColor.rgb * dGlow;
}\n`;
  const srgb = (c, v) => { const h = new T.Color(c).getHex(T.SRGBColorSpace); return (v || new V3()).set((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255); };
  function material(type) {
    const d = TYPES[type], F = { uStars: 0, uPearl: 0, uIce: 0, uHeat: 0, uTorn: 0, uEyeGlow: 0 }; Object.assign(F, { frost: { uIce: .55 }, fire: { uHeat: .8, uEyeGlow: .5 }, void: { uStars: 1, uTorn: 1, uEyeGlow: 2.2 }, rainbow: { uPearl: .9 }, amethyst: { uIce: .12 }, jungle: {} }[type]);
    const m = window.toyMaterial({ map: ATLAS, side: T.DoubleSide, sss: '#ff7a5a', sssAmt: .16, rim: d.rim, rimAmt: .46, gloss: .62, wrap: .52, shade: '#a8a0f4', shadeAmt: .5 });
    const u = m.userData.d = { dPal: { value: Array.from({ length: 15 }, () => new V3()) }, dShade: { value: srgb(d.shade) }, uTime2: { value: 0 }, uFlow: { value: 1 }, uWind: { value: new V3() }, uBump: { value: .10 } };
    for (const k in F) u[k] = { value: F[k] }; d.pal.forEach((p, i) => p.forEach((c, j) => srgb(c, u.dPal.value[i * 3 + j])));
    const toy = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      toy(s, r); Object.assign(s.uniforms, u); s.vertexShader = VP + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VM);
      s.fragmentShader = 'uniform float uBump;\n' + FP + s.fragmentShader.replace('#include <map_fragment>', FC).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + FN).replace('uGloss *', 'uGloss * dGloss *').replace('#include <opaque_fragment>', FO + '#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'dragon'; return m;
  }

  // ------------------------------------------------------------------ geometry
  let SRC = {}, ATLAS = null, BN = []; const GEO = {}, CLIPS = {};
  function init(o) {
    ATLAS = o.atlas; ATLAS.flipY = false; ATLAS.colorSpace = T.NoColorSpace; ATLAS.anisotropy = 8; ATLAS.needsUpdate = true; BN = Object.keys(TB.BONE); const g = o.gltf; g.scene.updateMatrixWorld(true); SRC = {}; const top = {};
    g.scene.traverse(q => {
      if (!q.isMesh) return; let n = q; while (n && !/^(dragon|jungle|frost|fire|amethyst|void|rainbow|giant|egg)/.test(n.name)) n = n.parent; if (!n) return; let M;
      if (q.isSkinnedMesh) M = q.skeleton.bones[0].matrixWorld.clone().multiply(q.skeleton.boneInverses[0]).multiply(q.bindMatrix); else M = q.matrixWorld.clone();
      const a = q.geometry.attributes, c = a.position.count, r = { n: c, pos: new Float32Array(c * 3), nor: new Float32Array(c * 3), uv: new Float32Array(c * 2), idx: q.geometry.index.array, si: null, sw: null }, v = new V3(), nm = new T.Matrix3().getNormalMatrix(M);
      for (let i = 0; i < c; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(M).toArray(r.pos, i * 3); v.fromBufferAttribute(a.normal, i).applyMatrix3(nm).normalize().toArray(r.nor, i * 3); r.uv[i * 2] = a.uv.getX(i); r.uv[i * 2 + 1] = a.uv.getY(i); }
      if (a.skinIndex) { const map = q.skeleton.bones.map(b => Math.max(0, BN.indexOf(b.name))); r.si = new Uint8Array(c * 4); r.sw = new Float32Array(c * 4); for (let i = 0; i < c; i++) for (let j = 0; j < 4; j++) { r.si[i * 4 + j] = map[a.skinIndex.getComponent(i, j)]; r.sw[i * 4 + j] = a.skinWeight.getComponent(i, j); } }
      SRC[n.name] = r;
    });
    return EGG.dragons;
  }
  async function load(base) { if (ATLAS) return EGG.dragons; base = base == null ? 'assets/' : base; const [gltf, atlas] = await Promise.all([new THREEX.GLTFLoader().loadAsync(base + 'dragons.glb'), new T.TextureLoader().loadAsync(base + 'dragons.webp')]); return init({ gltf, atlas }); }
  const swap = b => /L$/.test(b) ? b.slice(0, -1) + 'R' : /R$/.test(b) ? b.slice(0, -1) + 'L' : b;

  /* A list of { src, M, flip, w: [bone, bone2, share], pal, kind, sway } becomes one buffer. */
  function assemble(L) {
    let n = 0, ni = 0; L.forEach(e => { n += e.s.n; ni += e.s.idx.length; });
    const P = new Float32Array(n * 3), N = new Int8Array(n * 4), U = new Float32Array(n * 2), D = new Uint8Array(n * 4), E = new Float32Array(n * 4), SI = new Uint8Array(n * 4), SW = new Float32Array(n * 4), I = n > 65535 ? new Uint32Array(ni) : new Uint16Array(ni), v = new V3(), nm = new T.Matrix3(); let o = 0, k = 0;
    L.forEach(e => {
      const { s, M, flip } = e; if (M) nm.getNormalMatrix(M); const seed = e.seed || 0;
      for (let i = 0; i < s.n; i++) {
        const q = o + i; v.fromArray(s.pos, i * 3); const lx = v.x, ly = v.y, lz = v.z; if (M) v.applyMatrix4(M); v.toArray(P, q * 3); const wx = v.x, wy = v.y, wz = v.z; v.fromArray(s.nor, i * 3); if (M) v.applyMatrix3(nm).normalize(); N[q * 4] = v.x * 127; N[q * 4 + 1] = v.y * 127; N[q * 4 + 2] = v.z * 127;
        D[q * 4] = e.kind || 0; D[q * 4 + 1] = e.pal || 0; D[q * 4 + 2] = seed % 97; const sw = e.sway ? e.sway(lx, ly, lz, wx, wy, wz) : null; if (sw) { E[q * 4] = sw[0]; E[q * 4 + 1] = sw[1] + seed * .37; E[q * 4 + 2] = sw[2]; }
        if (e.w) { const a = e.w; SI[q * 4] = BN.indexOf(a[0]); SW[q * 4] = a[2] == null ? 1 : a[2]; if (a[2] != null) { SI[q * 4 + 1] = BN.indexOf(a[1]); SW[q * 4 + 1] = 1 - a[2]; } } else for (let j = 0; j < 4; j++) { SI[q * 4 + j] = s.si[i * 4 + j]; SW[q * 4 + j] = s.sw[i * 4 + j]; }
      }
      U.set(s.uv, o * 2); for (let i = 0; i < s.idx.length; i += 3) { I[k++] = s.idx[i] + o; I[k++] = s.idx[i + (flip ? 2 : 1)] + o; I[k++] = s.idx[i + (flip ? 1 : 2)] + o; } o += s.n;
    });
    const g = new T.BufferGeometry(), B = (a, c, z) => new T.BufferAttribute(a, c, z); g.setAttribute('position', B(P, 3)); g.setAttribute('normal', B(N, 4, true)); g.setAttribute('uv', B(U, 2)); g.setAttribute('aD', B(D, 4)); g.setAttribute('aE', B(E, 4)); g.setAttribute('skinIndex', B(SI, 4)); g.setAttribute('skinWeight', B(SW, 4)); g.setIndex(B(I, 1)); g.boundingSphere = new T.Sphere(new V3(0, 0, 0), 2.4); g.boundingBox = new T.Box3(new V3(-2, -2, -2), new V3(2, 2, 2)); return g;
  }
  // ---- places to plant things
  const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  function spine(f) { const L = TB.SPINE, i = clamp((f + 1.42) / 2.42 * (L.length - 1), 0, L.length - 1.001), a = L[i | 0], b = L[(i | 0) + 1], t = i % 1, p = a[0].map((x, j) => lerp(x, b[0][j], t)); return { f: p[0], h: p[1], up: p[2], side: p[3], tf: p[4], th: p[5], down: p[6], w: (t < .5 ? a : b)[1] }; }
  function onSpine(f, th, lift) { // point and frame on the skin: th = angle from the back, 0 .. pi
    const s = spine(f), L = Math.hypot(s.tf, s.th), T_ = new V3(0, s.th / L, s.tf / L), U = new V3(0, s.tf / L, -s.th / L), c = Math.cos(th), n = Math.sin(th), r = c > 0 ? s.up : s.down, N = new V3(n / s.side, 0, 0).addScaledVector(U, c / r).normalize();
    return { p: new V3(n * s.side, s.h, s.f).addScaledVector(U, c * r).addScaledVector(N, lift || 0), N, T: T_, w: s.w, s };
  }
  const E3 = new T.Euler(), basis = (N, T_) => { const z = T_.clone().addScaledVector(N, -T_.dot(N)).normalize(), x = new V3().crossVectors(N, z); return new M4().makeBasis(x, N, z); };
  /* add-ons are modelled standing on the origin: +Y is out of the skin, +Z looks to the head */
  const place = (p, B, r, s) => new M4().setPosition(p).multiply(B).multiply(new M4().makeRotationFromEuler(E3.set(r[0] || 0, r[1] || 0, r[2] || 0, 'YXZ'))).scale(new V3(...(Array.isArray(s) ? s : [s, s, s])));
  const rnd = i => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5453; return x - Math.floor(x); };

  function build(type) {
    if (GEO[type]) { GEO[type].uses++; return GEO[type]; }
    const L = [], X = new M4().makeScale(-1, 1, 1); let seed = 1;
    const add = (n, o) => { const s = SRC[n]; if (!s) return; o = Object.assign({ s, seed: seed++ }, o); L.push(o); if (o.both) { const m = Object.assign({}, o); m.M = X.clone().multiply(o.M); m.flip = !o.flip; m.w = [swap(o.w[0]), swap(o.w[1] || 'root'), o.w[2]]; m.seed = seed++; L.push(m); } };
    const wx = (x, y, z, X_, Y_, Z_) => { const d = clamp((Math.hypot(Math.abs(X_) - .74, Z_ - .30) - .06) / .68, 0, 1); return [d, 1.1 * Math.abs(X_) + .7 * Z_, .028]; };
    add('dragon', { pal: 0, kind: 0 }); add('dragon__eye', { pal: 2, kind: 6 }); add('dragon__whisker', { pal: 0, kind: 2, sway: (x, y, z, X_, Y_, Z_) => [clamp((1.36 - Z_) / .7, 0, 1), .3 * Math.sign(X_), .055] });
    LOOK[type]({ add, wx, seed: () => seed });
    const g = assemble(L); return GEO[type] = { g, uses: 1, tris: g.index.count / 3 };
  }
  const LOOK = {
    jungle(o) { wings(o); }, frost(o) { wings(o); }, fire(o) { wings(o); }, amethyst(o) { wings(o); }, void(o) { wings(o); }, rainbow(o) { wings(o); }
  };
  function wings(o) { o.add('dragon__wing', { pal: 1, kind: 1, sway: o.wx }); }

  // ------------------------------------------------------------------ skeleton and clips. Angles in the dragon's own axes: x = nose down (+), y = turn to its left, z = left side up
  function skeleton() {
    const b = {}, P = TB.BONE; BN.forEach(n => { b[n] = new T.Bone(); b[n].name = n; }); BN.forEach(n => { const [p, a] = P[n], c = p ? P[p][1] : [0, 0, 0]; b[n].position.set(a[0] - c[0], a[1] - c[1], a[2] - c[2]); if (p) b[p].add(b[n]); }); b.root.updateMatrixWorld(true); return { b, sk: new T.Skeleton(BN.map(n => b[n])) };
  }
  const TAU = Math.PI * 2, sn = (t, p) => Math.sin(TAU * (t + (p || 0)));
  const key = (t, k) => { for (let i = 0; i < k.length - 1; i++) if (t <= k[i + 1][0]) { let q = clamp((t - k[i][0]) / (k[i + 1][0] - k[i][0]), 0, 1); q = q * q * (3 - 2 * q); return lerp(k[i][1], k[i + 1][1], q); } return k[k.length - 1][1]; };
  /* One wing beat. t = 0 top of the stroke. The down stroke is fast and wide open, the up stroke slower with the wrist folded. */
  function beat(R, t, o) {
    const q = t % 1, DN = .44, a = q < DN ? .5 + .5 * Math.cos(Math.PI * q / DN) : .5 - .5 * Math.cos(Math.PI * (q - DN) / (1 - DN)), v = q < DN ? -Math.sin(Math.PI * q / DN) : Math.sin(Math.PI * (q - DN) / (1 - DN)); // a: height 0..1, v: -1 driving down, +1 lifting
    const hi = o.hi == null ? 1.02 : o.hi, lo = o.lo == null ? -.50 : o.lo, A = lerp(lo, hi, a) - .24, up = Math.max(0, v), dn = Math.max(0, -v), k = o.fold == null ? 1 : o.fold;
    const set = (s, g) => { R['wingA' + s] = [-.10 + .30 * dn - .26 * up + (o.pitch || 0), g * (.16 + .16 * up * k + (o.sweep || 0)), g * A]; R['wingB' + s] = [0, g * (-.10 + .42 * up * k), g * (.20 * dn - .52 * up * k - .04)]; R['wingC' + s] = [.10 * dn, g * (.06 + .46 * up * k), g * (.34 * dn - .46 * up * k + .02)]; };
    set('L', 1); set('R', -1); return { a, v };
  }
  function wave(R, t, amp, lift) {                         // the swimming S that runs from the chest to the tip of the tail
    for (let i = 1; i <= 5; i++) R['tail' + i] = [lift * [.05, .10, .20, .30, .34][i - 1] + amp * [.07, .11, .15, .19, .23][i - 1] * sn(t, -.11 * i), amp * [.03, .05, .07, .10, .12][i - 1] * sn(t, .22 - .10 * i), 0];
    R.hips = [amp * .05 * sn(t, .02), 0, 0];
  }
  const LEGS = (R, k, t) => { R.thighL = [.34 * k + .04 * sn(t, .1), 0, .10]; R.thighR = [.26 * k + .04 * sn(t, .2), 0, -.10]; R.shinL = [.22 * k + .05 * sn(t, .0), 0, 0]; R.shinR = [.30 * k + .05 * sn(t, .1), 0, 0]; R.footL = [.10 + .06 * sn(t, -.1), 0, 0]; R.footR = [.16 + .06 * sn(t, 0), 0, 0]; };
  const GRIP = (R, k) => { R.toesL = R.toesR = [-.75 * k, 0, 0]; R.thumbL = R.thumbR = [.75 * k, 0, 0]; };          // 1 = wide open, 0 = closed round an egg
  const ARMS = (R, l, r) => { R.armL = [l[0], 0, .06]; R.foreL = [l[1], 0, 0]; R.handL = [l[2], 0, 0]; R.armR = [r[0], 0, -.06]; R.foreR = [r[1], 0, 0]; R.handR = [r[2], 0, 0]; };
  const mixv = (a, b, t) => a.map((x, i) => lerp(x, b[i], t));
  const TUCK = [.62, -.72, .55], TUCK2 = [.50, -.62, .50], CL = [.40, .10, -.50], CR = [-.52, .16, .36];              // arm, fore arm, hand: folded back in flight / holding an egg, far one behind, near one in front
  const necks = (R, a, b, c, h, y) => { R.neck1 = [a, (y || 0) * .3, 0]; R.neck2 = [b, (y || 0) * .3, 0]; R.neck3 = [c, (y || 0) * .3, 0]; R.head = [h, (y || 0) * .4, 0]; };
  const POSE = {
    fly: [1.12, true, t => { const R = {}, w = beat(R, t, {}); wave(R, t, 1, 1); LEGS(R, 1, t); ARMS(R, TUCK, TUCK2); GRIP(R, .35); R.root = [-.05 - .05 * w.v, 0, 0, 0, -.055 * (w.a - .5) * 2, 0]; R.body = [.03 * sn(t, .1), 0, .03 * sn(t)]; necks(R, .05 + .06 * sn(t, .30), .05 * sn(t, .18), -.06 + .05 * sn(t, .05), .08 - .09 * sn(t, .25)); R.jaw = [.05 + .03 * sn(t), 0, 0]; return R; }],
    carry: [1.26, true, t => { const R = {}, w = beat(R, t, { hi: 1.10, lo: -.42 }); wave(R, t, 1.1, 1.1); LEGS(R, .9, t); ARMS(R, [CL[0] + .04 * sn(t, .1), CL[1] - .05 * sn(t, .2), CL[2]], [CR[0] + .04 * sn(t, .15), CR[1] - .05 * sn(t, .25), CR[2]]); GRIP(R, 0); R.root = [-.10 - .07 * w.v, 0, 0, 0, -.085 * (w.a - .5) * 2, 0]; R.body = [.04 * sn(t, .1), 0, .035 * sn(t)]; necks(R, .02 + .07 * sn(t, .30), .06 * sn(t, .18), -.02 + .06 * sn(t, .05), .14 - .10 * sn(t, .25)); R.jaw = [.09 + .04 * sn(t), 0, 0]; return R; }],
    grab: [.86, false, t => { const R = {}, r = key(t, [[0, 0], [.42, 1], [.62, 1], [1, 1]]), op = key(t, [[0, .35], [.25, 1], [.50, 1], [.62, 0], [1, 0]]), dip = key(t, [[0, 0], [.45, 1], [1, 0]]); const w = beat(R, key(t, [[0, 0], [.45, 1.10], [1, 2]]) % 1, { hi: 1.15, lo: -.35 }); wave(R, t, 1, 1 + dip); LEGS(R, 1 - .6 * dip, t); ARMS(R, mixv(TUCK, CL, r).map((x, i) => x - dip * [.35, -.1, 0][i]), mixv(TUCK2, CR, r).map((x, i) => x - dip * [.30, -.1, 0][i])); GRIP(R, op); R.root = [-.05 - .26 * dip, 0, 0, 0, -.10 * dip, 0]; R.body = [-.08 * dip, 0, 0]; necks(R, .05 + .24 * dip, .24 * dip, .16 * dip - .04, .12 + .10 * dip); R.jaw = [.06 + .22 * dip, 0, 0]; return R; }],
    drop: [1.30, false, t => { const R = {}, k = key(t, [[0, 0], [.18, -.25], [.42, 1], [.68, 1], [1, 0]]), op = key(t, [[0, 0], [.26, 0], [.36, 1], [.72, 1], [1, .35]]), a = key(t, [[0, 0], [.22, -.3], [.40, 1], [.70, .8], [1, 0]]), tk = smooth(.70, 1, t); beat(R, key(t, [[0, 0], [.30, .5], [.45, .98], [.70, 1.05], [1, 2]]) % 1, { hi: 1.30, lo: -.45, fold: .5 }); wave(R, t, 1, 1 + .9 * k); LEGS(R, 1 - .5 * k, t); ARMS(R, mixv(CL, TUCK, tk).map((x, i) => x + a * [-.55, .15, -.10][i]), mixv(CR, TUCK2, tk).map((x, i) => x + a * [-.35, .20, -.15][i])); GRIP(R, op); R.root = [-.08 - .30 * k, 0, 0, 0, .10 * k, 0]; R.body = [-.10 * k, 0, 0]; necks(R, .03 - .20 * k, -.26 * k, -.30 * k, .12 - .30 * k); const q = key(t, [[0, .08], [.28, .10], [.42, 1], [.72, .9], [1, .05]]); R.jaw = [.62 * q + .03 * sn(t * 9) * q, 0, 0]; return R; }],
    roar: [1.50, false, t => { const R = {}, k = key(t, [[0, 0], [.28, -1], [.46, 1], [.80, .9], [1, 0]]), b = Math.max(0, -k), f = Math.max(0, k), s = sn(t * 16) * f; beat(R, t * 1, { hi: 1.2 }); wave(R, t, 1.2, 1 + .5 * f); LEGS(R, 1, t); ARMS(R, TUCK, TUCK2); GRIP(R, .35 + .6 * f); R.root = [-.06 - .12 * b + .02 * s, 0, 0, 0, 0, .06 * f]; R.body = [0, 0, .02 * s]; necks(R, -.30 * b + .22 * f, -.30 * b + .12 * f, -.10 * b - .10 * f, .30 * b - .10 * f + .02 * s); R.jaw = [.05 + .72 * f + .03 * s, 0, 0]; return R; }]
  };
  function clip(n) {
    if (CLIPS[n]) return CLIPS[n]; const [dur, loop, fn] = POSE[n], N = Math.round(dur * 30), times = [], Q = {}, P = {}, q = new T.Quaternion(); for (let i = 0; i <= N; i++) { const t = i / N, R = fn(loop ? t % 1 : t); times.push(t * dur); BN.forEach(b => { const r = R[b]; if (!r) return; q.setFromEuler(E3.set(r[0], r[1], r[2], 'YZX')); (Q[b] = Q[b] || []).push(q.x, q.y, q.z, q.w); if (r.length > 3) { const c = TB.BONE[b][1]; (P[b] = P[b] || []).push(c[0] + r[3], c[1] + r[4], c[2] + r[5]); } }); }
    const tr = []; for (const b in Q) tr.push(new T.QuaternionKeyframeTrack(b + '.quaternion', times, Q[b])); for (const b in P) tr.push(new T.VectorKeyframeTrack(b + '.position', times, P[b])); return CLIPS[n] = new T.AnimationClip(n, dur, tr);
  }
  const NEXT = { grab: 'carry', drop: 'fly', roar: null }, EVENT = { grab: [['close', .52]], drop: [['open', .34]], fly: [['flap', .06]], carry: [['flap', .06]] };

  function make(type, o) {
    o = o || {}; const G = build(type), m = material(type), u = m.userData.d, mesh = new T.SkinnedMesh(G.g, m), K = skeleton(), b = K.b; mesh.name = 'dragon_' + type; mesh.add(b.root); mesh.bind(K.sk, new M4()); mesh.scale.setScalar(S); mesh.castShadow = false; mesh.receiveShadow = false; mesh.frustumCulled = false;
    const root = new T.Group(); root.name = 'dragon'; root.add(mesh); const mixer = new T.AnimationMixer(mesh); let now = null, cur = null, prev = null, held = [], time = rnd(type.length) * 9; const swing = { x: 0, vx: 0, lx: null, tmp: new V3() };
    const sock = ['clawL', 'clawR', 'clawM'].map(n => { const q = new T.Group(); q.name = n; root.add(q); return q; }), q = new T.Quaternion(), v = new V3(), v2 = new V3();
    const d = { root, mesh, type, info: TYPES[type], material: m, bones: b, mixer, clips: Object.keys(POSE), clawL: sock[0], clawR: sock[1], clawM: sock[2], tris: G.tris, on: null, speed: 1, get state() { return cur; },
      play(n, k) { k = k || {}; const c = clip(n), a = mixer.clipAction(c), loop = POSE[n][1]; a.reset(); a.setLoop(loop ? T.LoopRepeat : T.LoopOnce, Infinity); a.clampWhenFinished = true; a.enabled = true; a.setEffectiveWeight(1); a.setEffectiveTimeScale(k.speed || 1); if (now && now !== a) { a.play(); now.crossFadeTo(a, k.fade == null ? .22 : k.fade, false); } else a.play(); if (POSE[cur] && POSE[cur][1]) prev = cur; now = a; cur = n; d._t = 0; if (k.at) { a.time = k.at * c.duration; d._t = a.time; } return a; },
      update(dt) {
        dt *= d.speed; time += dt; u.uTime2.value = time; const t0 = d._t; mixer.update(dt);
        if (now) { const D = POSE[cur][0], t1 = now.time; (EVENT[cur] || []).forEach(([n, at]) => { const x = at * D; if (t1 >= t0 ? t0 < x && x <= t1 : x > t0 || x <= t1) d.on && d.on(n); }); d._t = t1; if (!POSE[cur][1] && t1 >= D - 1e-4) d.play(NEXT[cur] || prev || 'fly', { fade: .16 }); }
        sockets(dt); return d; },
      hold(eggs) { d.release(); held = eggs.filter(Boolean); const at = held.length === 1 ? [sock[2]] : held.length === 2 ? [sock[1], sock[0]] : [sock[1], sock[2], sock[0]]; held.forEach((e, i) => { at[i].add(e); }); return d; },
      release() { const p = root.parent; held.forEach(e => { if (p) p.attach(e); }); const h = held; held = []; return h; },
      setFlash(k) { m.userData.u.uFlash.value = k; }, dispose() { m.dispose(); K.sk.dispose(); if (!--G.uses) { G.g.dispose(); delete GEO[type]; } root.removeFromParent(); } };
    function sockets(dt) {
      mesh.updateMatrixWorld(true); root.getWorldPosition(v2); if (swing.lx === null) swing.lx = v2.x; if (dt > 0) { const ax = clamp((v2.x - swing.lx) / dt, -60, 60); swing.lx = v2.x; swing.vx += (-swing.x * 46 - swing.vx * 5 - ax * .10) * dt; swing.x += swing.vx * dt; }
      ['L', 'R'].forEach((s, i) => { v.setFromMatrixPosition(b['claw' + s].matrixWorld); root.worldToLocal(v); sock[i].position.copy(v); sock[i].rotation.set(.05 * Math.sin(time * 5 + i), 0, .06 * Math.sin(time * 4.1 + i * 2)); }); sock[2].position.addVectors(sock[0].position, sock[1].position).multiplyScalar(.5); sock[2].position.y -= .1; sock[2].rotation.set(.05 * Math.sin(time * 4.6 + 1), 0, .05 * Math.sin(time * 3.7));
    }
    d.play(o.clip || 'fly', { fade: 0 }); d.update(0); return d;
  }

  EGG.dragons = { TYPES, KIND, LOOK, init, load, make, build, clip, get ready() { return !!ATLAS; }, _: { SRC: () => SRC, onSpine, spine, basis, place, rnd, wings, TB: () => TB, POSE, material } };
})();
