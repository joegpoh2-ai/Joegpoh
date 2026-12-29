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
    BONE: {"root":[null,[0.0,0.0,0.0]],"body":["root",[0.0,0.0,0.12]],"hips":["body",[0.0,0.0,-0.12]],"tail1":["hips",[0.0,-0.022,-0.4]],"tail2":["tail1",[0.0,-0.062,-0.6]],"tail3":["tail2",[0.0,-0.085,-0.8]],"tail4":["tail3",[0.0,-0.065,-1.0]],"tail5":["tail4",[0.0,0.0169,-1.2]],"neck1":["body",[0.0,0.0432,0.38]],"neck2":["neck1",[0.0,0.1865,0.6]],"neck3":["neck2",[0.0,0.424,0.8]],"head":["neck3",[0.0,0.478,0.985]],"jaw":["head",[0.0,0.44,1.005]],"armL":["body",[0.18,-0.03,0.262]],"armR":["body",[-0.18,-0.03,0.262]],"foreL":["armL",[0.252,-0.25,0.09]],"foreR":["armR",[-0.252,-0.25,0.09]],"handL":["foreL",[0.22,-0.484,0.24]],"handR":["foreR",[-0.22,-0.484,0.24]],"toesL":["handL",[0.214,-0.556,0.296]],"toesR":["handR",[-0.214,-0.556,0.296]],"thumbL":["handL",[0.214,-0.556,0.236]],"thumbR":["handR",[-0.214,-0.556,0.236]],"clawL":["handL",[0.214,-0.586,0.266]],"clawR":["handR",[-0.214,-0.586,0.266]],"thighL":["hips",[0.158,-0.045,-0.206]],"thighR":["hips",[-0.158,-0.045,-0.206]],"shinL":["thighL",[0.22,-0.262,-0.166]],"shinR":["thighR",[-0.22,-0.262,-0.166]],"footL":["shinL",[0.194,-0.345,-0.5]],"footR":["shinR",[-0.194,-0.345,-0.5]],"wingAL":["body",[0.095,0.15,0.2]],"wingAR":["body",[-0.095,0.15,0.2]],"wingBL":["wingAL",[0.3825,0.2371,0.1]],"wingBR":["wingAR",[-0.3825,0.2371,0.1]],"wingCL":["wingBL",[0.7281,0.3388,0.3]],"wingCR":["wingBR",[-0.7281,0.3388,0.3]],"wingDL":["wingCL",[1.0726,0.4453,0.15]],"wingDR":["wingCR",[-1.0726,0.4453,0.15]]},
    SPINE: [[[-1.42,0.25,0.011,0.01,0.5866,-0.8099,0.011],["tail5","root",1.0]],[[-1.3897,0.2065,0.0147,0.0133,0.5583,-0.8296,0.0147],["tail5","root",1.0]],[[-1.3595,0.1626,0.0183,0.0167,0.5895,-0.8077,0.0183],["tail5","root",1.0]],[[-1.3293,0.1249,0.0219,0.02,0.6708,-0.7416,0.0219],["tail5","tail4",0.955]],[[-1.299,0.0943,0.0254,0.0232,0.726,-0.6877,0.0254],["tail5","tail4",0.829]],[[-1.2687,0.0673,0.0288,0.0264,0.764,-0.6451,0.0288],["tail5","tail4",0.703]],[[-1.2385,0.0433,0.0322,0.0295,0.8019,-0.5974,0.0322],["tail5","tail4",0.577]],[[-1.2083,0.0221,0.0357,0.0328,0.8388,-0.5444,0.0356],["tail4","tail5",0.549]],[[-1.178,0.0039,0.0392,0.0362,0.8727,-0.4881,0.0392],["tail4","tail5",0.675]],[[-1.1477,-0.0119,0.0428,0.0398,0.8978,-0.4403,0.0429],["tail4","tail5",0.801]],[[-1.1175,-0.0258,0.0464,0.0433,0.9179,-0.3967,0.0467],["tail4","tail5",0.927]],[[-1.0873,-0.0381,0.05,0.047,0.9349,-0.3547,0.0504],["tail4","tail3",0.936]],[[-1.057,-0.0488,0.0537,0.0507,0.9497,-0.3129,0.0543],["tail4","tail3",0.785]],[[-1.0267,-0.058,0.0575,0.0545,0.9628,-0.27,0.0583],["tail4","tail3",0.634]],[[-0.9965,-0.0658,0.0615,0.0585,0.9744,-0.2244,0.0625],["tail3","tail4",0.518]],[[-0.9662,-0.072,0.0655,0.0625,0.984,-0.1778,0.0668],["tail3","tail4",0.669]],[[-0.936,-0.0768,0.0696,0.0665,0.9906,-0.1364,0.0712],["tail3","tail4",0.82]],[[-0.9058,-0.0803,0.0738,0.0706,0.995,-0.0995,0.0756],["tail3","tail4",0.971]],[[-0.8755,-0.0828,0.0781,0.0749,0.9978,-0.066,0.0802],["tail3","tail2",0.877]],[[-0.8452,-0.0844,0.0824,0.0792,0.9994,-0.0351,0.0849],["tail3","tail2",0.726]],[[-0.815,-0.085,0.0868,0.0837,1.0,-0.006,0.0896],["tail3","tail2",0.575]],[[-0.7847,-0.0847,0.0913,0.0884,0.9995,0.0324,0.0945],["tail2","tail3",0.576]],[[-0.7545,-0.083,0.096,0.0934,0.9971,0.0749,0.0994],["tail2","tail3",0.728]],[[-0.7242,-0.0802,0.1007,0.0985,0.994,0.1087,0.1044],["tail2","tail3",0.879]],[[-0.694,-0.0764,0.1056,0.1038,0.991,0.1336,0.1095],["tail2","tail1",0.973]],[[-0.6637,-0.0721,0.1104,0.1091,0.9887,0.1497,0.1147],["tail2","tail1",0.835]],[[-0.6335,-0.0673,0.1151,0.1144,0.9876,0.1571,0.12],["tail2","tail1",0.698]],[[-0.6032,-0.0625,0.1195,0.1195,0.9871,0.16,0.1254],["tail2","tail1",0.56]],[[-0.573,-0.0573,0.1238,0.1245,0.9835,0.1807,0.131],["tail1","tail2",0.577]],[[-0.5427,-0.0514,0.128,0.1295,0.9797,0.2005,0.1369],["tail1","tail2",0.715]],[[-0.5125,-0.045,0.1321,0.1346,0.9775,0.2109,0.1429],["tail1","tail2",0.852]],[[-0.4823,-0.0384,0.1361,0.1395,0.9773,0.212,0.1489],["tail1","tail2",0.99]],[[-0.452,-0.032,0.1399,0.1443,0.9791,0.2036,0.1547],["tail1","hips",0.892]],[[-0.4217,-0.0259,0.1435,0.1489,0.9826,0.1856,0.1603],["tail1","hips",0.776]],[[-0.3915,-0.0205,0.1469,0.1532,0.9854,0.1703,0.1654],["tail1","hips",0.66]],[[-0.3612,-0.0154,0.1503,0.1574,0.9858,0.1678,0.1704],["tail1","hips",0.543]],[[-0.331,-0.0103,0.1536,0.1616,0.9868,0.1617,0.1752],["hips","tail1",0.573]],[[-0.3007,-0.0055,0.1567,0.1655,0.9887,0.1496,0.1798],["hips","tail1",0.689]],[[-0.2705,-0.0012,0.1594,0.1692,0.9913,0.1312,0.184],["hips","tail1",0.806]],[[-0.2403,0.0025,0.1618,0.1724,0.9943,0.1067,0.1878],["hips","tail1",0.922]],[[-0.21,0.0053,0.1635,0.1752,0.9971,0.0754,0.191],["hips","body",0.974]],[[-0.1797,0.007,0.1645,0.1772,0.9993,0.0361,0.1934],["hips","body",0.894]],[[-0.1495,0.0075,0.1643,0.1781,1.0,0.0011,0.1944],["hips","body",0.814]],[[-0.1193,0.0071,0.1634,0.1783,0.9998,-0.0218,0.1946],["hips","body",0.735]],[[-0.089,0.0063,0.1622,0.1783,0.9995,-0.033,0.1947],["hips","body",0.655]],[[-0.0587,0.0052,0.1613,0.1786,0.9995,-0.0328,0.1952],["hips","body",0.576]],[[-0.0285,0.0044,0.1611,0.1798,0.9998,-0.0209,0.1969],["body","hips",0.504]],[[0.0017,0.004,0.1621,0.1822,1.0,-0.0056,0.2003],["body","hips",0.584]],[[0.032,0.0038,0.1646,0.1865,0.9999,-0.0105,0.2061],["body","hips",0.663]],[[0.0623,0.0034,0.1681,0.1921,0.9999,-0.0127,0.2137],["body","hips",0.743]],[[0.0925,0.0031,0.1723,0.1986,1.0,-0.0075,0.2224],["body","hips",0.822]],[[0.1227,0.003,0.1767,0.2051,1.0,0.0054,0.2314],["body","hips",0.902]],[[0.153,0.0034,0.181,0.2113,0.9996,0.0275,0.2399],["body","hips",0.982]],[[0.1833,0.0048,0.1845,0.2162,0.998,0.0627,0.2471],["body","neck1",0.932]],[[0.2135,0.0073,0.1869,0.219,0.9952,0.0982,0.2518],["body","neck1",0.843]],[[0.2437,0.0107,0.1887,0.2203,0.992,0.1265,0.2552],["body","neck1",0.754]],[[0.274,0.0151,0.1899,0.2201,0.9864,0.1643,0.2571],["body","neck1",0.665]],[[0.3043,0.0208,0.1902,0.2185,0.9773,0.2116,0.2572],["body","neck1",0.576]],[[0.3345,0.0282,0.1896,0.2155,0.9638,0.2665,0.2554],["neck1","body",0.513]],[[0.3647,0.0377,0.1875,0.2112,0.9451,0.3265,0.2511],["neck1","body",0.602]],[[0.395,0.0492,0.1838,0.2047,0.922,0.387,0.2433],["neck1","body",0.691]],[[0.4253,0.063,0.1783,0.196,0.8973,0.4413,0.2322],["neck1","body",0.78]],[[0.4555,0.0789,0.1719,0.1862,0.8723,0.489,0.2192],["neck1","body",0.869]],[[0.4857,0.0969,0.1651,0.1763,0.848,0.5299,0.2059],["neck1","body",0.958]],[[0.516,0.1169,0.1586,0.1674,0.8178,0.5753,0.1935],["neck1","neck2",0.92]],[[0.5463,0.1396,0.1516,0.1586,0.7828,0.6222,0.1807],["neck1","neck2",0.769]],[[0.5765,0.165,0.1442,0.1499,0.7498,0.6616,0.1677],["neck1","neck2",0.617]],[[0.6068,0.193,0.137,0.1415,0.7187,0.6953,0.1551],["neck2","neck1",0.534]],[[0.637,0.2241,0.1303,0.1338,0.6649,0.7469,0.1439],["neck2","neck1",0.685]],[[0.6673,0.2608,0.124,0.1267,0.6169,0.7871,0.134],["neck2","neck1",0.836]],[[0.6975,0.3,0.1181,0.1204,0.6139,0.7894,0.1254],["neck2","neck1",0.987]],[[0.7277,0.3379,0.1128,0.1146,0.6184,0.7859,0.1182],["neck2","neck3",0.854]],[[0.758,0.377,0.1081,0.1095,0.6184,0.7859,0.1129],["neck2","neck3",0.695]],[[0.7883,0.4125,0.1043,0.1054,0.6939,0.7198,0.1087],["neck2","neck3",0.536]],[[0.8185,0.4399,0.1015,0.1022,0.7777,0.6285,0.1043],["neck3","neck2",0.624]],[[0.8487,0.4618,0.0997,0.1,0.8407,0.5413,0.1],["neck3","neck2",0.783]],[[0.879,0.4789,0.0981,0.0981,0.9003,0.4351,0.096],["neck3","neck2",0.942]],[[0.9093,0.4908,0.0959,0.096,0.9614,0.2737,0.0923],["neck3","head",0.84]],[[0.9395,0.4968,0.0933,0.094,0.9906,0.1364,0.0888],["neck3","head",0.588]],[[0.9698,0.5001,0.0907,0.092,0.9946,0.1034,0.0854],["head","neck3",0.665]],[[1.0,0.504,0.088,0.09,0.9882,0.153,0.082],["head","neck3",0.917]]],
    WING: {"arm":[[0.0902,0.1694,0.2],[0.2357,0.2057,0.15],[0.3825,0.2371,0.1],[0.5535,0.2952,0.2],[0.7281,0.3388,0.3]],"fingers":[[[0.7281,0.3388,0.3],[0.8828,0.397,0.3221],[1.0401,0.449,0.3182],[1.1923,0.4851,0.2622],[1.3227,0.4976,0.1611],[1.4316,0.4936,0.035]],[[0.7281,0.3388,0.3],[0.8642,0.397,0.2163],[0.9904,0.4426,0.1129],[1.0962,0.4668,-0.0175],[1.1703,0.4614,-0.1693],[1.2193,0.4355,-0.33]],[[0.7281,0.3388,0.3],[0.7965,0.3786,0.1504],[0.8557,0.4056,-0.0056],[0.8994,0.4118,-0.1687],[0.9091,0.3889,-0.3354],[0.9003,0.3508,-0.5]],[[0.7281,0.3388,0.3],[0.7239,0.3571,0.1371],[0.7064,0.3607,-0.0256],[0.674,0.347,-0.1856],[0.63,0.3138,-0.3398],[0.5801,0.271,-0.49]]]},
    TRIS: {"dragon":8376,"dragon__eye":504,"dragon__mouth":328,"dragon__whisker":310,"dragon__wing":616,"horn_sweep":133,"horn_bull":133,"horn_ram":175,"horn_long":114,"horn_antler":210,"horn_spiral":120,"jungle_thorn":30,"jungle_leaf":44,"jungle_blade":164,"frost_crystal":18,"frost_cluster":72,"frost_horn":108,"fire_flame":54,"fire_fork":67,"amethyst_plate":38,"void_shard":21,"rainbow_feather":56,"rainbow_lock":66,"giant_mallet":1402,"giant_cloud":520,"dragon__wing__mem":670} };
  /*END*/

  // ------------------------------------------------------------------ the six looks. pal: body (scales, belly, claws and mouth) / wings (skin, glow, edge) / eye (ink, iris, glint) / two for the add-ons
  const TYPES = {
    jungle: { name: 'Jungle Dragon', odds: 3, luck: 1.5, color: '#3ddc4a', pal: [['#17a53c', '#ffe45c', '#ff9d1f'], ['#0f9a48', '#c8f04a', '#ffc22e'], ['#1c1030', '#ffb818', '#ffffff'], ['#ffb02a', '#fff0a0', '#e8620c'], ['#35c437', '#c9f55a', '#0f7a34']], shade: '#1d4aa8', rim: '#d8ffb0', back: '#067a55', sss: '#ffd23a' },
    frost: { name: 'Frost Dragon', odds: 5, luck: 2, color: '#4ac8ff', pal: [['#2f9cf0', '#e4fbff', '#bff2ff'], ['#1f74dc', '#a8f0ff', '#f4ffff'], ['#0f1c4a', '#3df0ff', '#ffffff'], ['#8fe6ff', '#ffffff', '#3aa0ff'], ['#d8fbff', '#ffffff', '#58c8ff']], shade: '#3a3ad0', rim: '#e8fcff', back: '#1a5ad8', sss: '#8fdcff' },
    fire: { name: 'Fire Dragon', odds: 12, luck: 3, color: '#ff5a2a', pal: [['#e02a1c', '#ffc93a', '#ffd23e'], ['#b8121e', '#ff9a1c', '#ffe04a'], ['#3a0610', '#ffe13a', '#ffffff'], ['#ffb21c', '#fff3a0', '#ff4a10'], ['#ff7a14', '#ffe85a', '#e81e10']], shade: '#7a1470', rim: '#ffd8a0', back: '#a80f2c', sss: '#ff9a3a' },
    amethyst: { name: 'Amethyst Dragon', odds: 30, luck: 5, color: '#b45cff', pal: [['#8a35e0', '#f0c0ff', '#ffc53a'], ['#5f1fc0', '#e07cff', '#ff8ae8'], ['#240a48', '#ff5ad0', '#ffffff'], ['#a838ff', '#f29cff', '#5a12c8'], ['#ffc53a', '#fff0a8', '#e0862a']], shade: '#3a1ab0', rim: '#ffd0ff', back: '#5a1fc4', sss: '#ff7ae0' },
    void: { name: 'Void Dragon', odds: 100, luck: 10, color: '#8a4dff', pal: [['#241a4a', '#5a35c8', '#b48cff'], ['#1a1040', '#7a2cf0', '#e05cff'], ['#0a0420', '#f04cff', '#ffffff'], ['#3a2580', '#c08cff', '#150a38'], ['#7a3cff', '#ff9cff', '#2a1060']], shade: '#2a10a0', rim: '#c89cff', back: '#120a30', sss: '#a05aff' },
    rainbow: { name: 'Rainbow Dragon', odds: 400, luck: 25, color: '#ff7ad0', pal: [['#fdfaff', '#fff3d6', '#ffcf5a'], ['#fdfaff', '#ffffff', '#ffe9f6'], ['#3a2060', '#4ad8ff', '#ffffff'], ['#ffffff', '#ffffff', '#ffe08a'], ['#ffd45a', '#fff4c0', '#ffa83a']], shade: '#9ab4ff', rim: '#ffffff', back: '#ffe9f6', sss: '#ffb8dc' }
  };
  const MOUTH = ['#7a1034', '#ff6f8c', '#fffaf0'];
  const KIND = { skin: 0, wing: 1, horn: 2, crystal: 3, flame: 4, hair: 5, eye: 6, leaf: 7, mouth: 8 };

  // ------------------------------------------------------------------ material
  const VP = `attribute vec4 aD; attribute vec4 aE; varying vec4 vD; varying vec3 vRest; varying float vSw, vUp; uniform float uTime2, uFlow; uniform vec3 uWind;\n`;
  const VM = `{ vD = aD; vRest = position; vSw = aE.x; vUp = normal.y; float a = aE.x, ph = aE.y * 6.2831, w = aE.z;                     // aE: sway along the piece, phase, strength
	if ( w > 0.0 ) { float t = uTime2; vec3 d = vec3( sin( t * 5.1 + ph - a * 3.6 ), sin( t * 6.3 + ph * 1.7 - a * 4.2 ), 0.0 ) * a * a * w; d.z -= abs( d.x ) * .25; transformed += d * uFlow; } }\n`;
  const FP = `varying vec4 vD; varying vec3 vRest; varying float vSw, vUp; uniform float uTime2, uStars, uPearl, uIce, uHeat, uTorn, uEyeGlow, uMetal, uFacet; uniform vec3 uNight[ 4 ], dPal[ 18 ], dShade, dBack; uniform sampler2D map2; float dGloss = 1.0, dGlow = 0.0, dTrans = 0.0, dH = 0.0; vec3 dAdd = vec3( 0.0 ), dTint = vec3( 1.0 );
float h31( vec3 p ) { p = fract( p * vec3( .1031, .1030, .0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.x + p.y ) * p.z ); }
float n3( vec3 p ) { vec3 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( mix( h31( i ), h31( i + vec3( 1, 0, 0 ) ), f.x ), mix( h31( i + vec3( 0, 1, 0 ) ), h31( i + vec3( 1, 1, 0 ) ), f.x ), f.y ), mix( mix( h31( i + vec3( 0, 0, 1 ) ), h31( i + vec3( 1, 0, 1 ) ), f.x ), mix( h31( i + vec3( 0, 1, 1 ) ), h31( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z ); }
vec3 rainbow( float x ) { return .62 + .42 * cos( 6.2831 * ( x + vec3( 0.0, .36, .66 ) ) ); }
vec3 candy( float x ) { float i = floor( fract( x ) * 6.0 ), f = smoothstep( .25, .75, fract( fract( x ) * 6.0 ) ); vec3 a = i < 1. ? vec3( 1., .30, .62 ) : i < 2. ? vec3( 1., .56, .16 ) : i < 3. ? vec3( 1., .87, .20 ) : i < 4. ? vec3( .25, .86, .45 ) : i < 5. ? vec3( .14, .70, 1. ) : vec3( .58, .36, 1. ); vec3 b = i < 1. ? vec3( 1., .56, .16 ) : i < 2. ? vec3( 1., .87, .20 ) : i < 3. ? vec3( .25, .86, .45 ) : i < 4. ? vec3( .14, .70, 1. ) : i < 5. ? vec3( .58, .36, 1. ) : vec3( 1., .30, .62 ); return mix( a, b, f ); }
vec3 bumped( vec3 P, vec3 N, vec2 g, float fd ) { vec3 sx = dFdx( P ), sy = dFdy( P ), r1 = cross( sy, N ), r2 = cross( N, sx ); float det = dot( sx, r1 ) * fd; vec3 q = sign( det ) * ( g.x * r1 + g.y * r2 ); return normalize( abs( det ) * N - q ); }
`;
  const TX = `vec3 tx( vec2 u ) { vec2 dx = dFdx( vMapUv ), dy = dFdy( vMapUv ); return vD.w > .5 ? textureGrad( map2, u, dx, dy ).rgb : textureGrad( map, u, dx, dy ).rgb; }\n`;
  const FC = `{
	vec3 z = tx( vMapUv ); float s = max( z.r + z.g + z.b, 1e-3 ), k = s / 0.70; vec3 w = z / s; dH = k; float kd = floor( vD.x + .5 );
	int pi = int( vD.y + .5 ) * 3; vec3 a = dPal[ pi ], b = dPal[ pi + 1 ], c = dPal[ pi + 2 ]; float t = uTime2;
	if ( kd == 5.0 ) { float x = vRest.z * .62 + abs( vRest.x ) * .55 - vSw * .22 + fract( vD.z * .37 ) * .10 - t * .16; a = candy( x ); b = mix( a, vec3( 1.0 ), .55 ); c = candy( x + .12 ); }
	if ( kd == 0.0 ) a = mix( a, dBack, smoothstep( .15, .95, vUp ) * .75 );
	vec3 alb = a * w.r + b * w.g + c * w.b;
	if ( kd == 4.0 ) { float n = n3( vec3( vRest.x * 16.0, vRest.y * 16.0, vRest.z * 16.0 + t * 3.4 ) + vD.z * 9.0 ), q = clamp( vSw * 1.15 + ( n - .5 ) * .65, 0.0, 1.0 ); alb = mix( mix( b, a, smoothstep( .0, .26, q ) ), c, smoothstep( .26, .66, q ) ); alb = mix( alb, c * c * vec3( .85, .5, .6 ), smoothstep( .74, 1.0, q ) ); }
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
	if ( kd == 4.0 ) { dAdd = diffuseColor.rgb * ( .72 + .30 * ( 1.0 - vSw ) ); diffuseColor.rgb *= .30; }
}`;
  const FN = `
if ( vD.x < .5 ) { vec2 dx = dFdx( vMapUv ), dy = dFdy( vMapUv ); vec3 l = vec3( 1.0 ); float h0 = dot( tx( vMapUv ), l ); vec2 g = vec2( dot( tx( vMapUv + dx ), l ) - h0, dot( tx( vMapUv + dy ), l ) - h0 ); normal = bumped( - vViewPosition, normal, g * uBump, faceDirection ); }
else if ( vD.x > 2.5 && vD.x < 3.5 ) { vec3 fx = dFdx( vViewPosition ), fy = dFdy( vViewPosition ); normal = normalize( mix( normal, normalize( cross( fx, fy ) ), .82 ) ); }`;
  const FO = `{
	vec3 dV = normalize( vViewPosition ); float dF = 1.0 - saturate( dot( normal, dV ) ); vec3 dR = reflect( - dV, normal );
	#if NUM_DIR_LIGHTS > 0
	if ( dTrans > 0.0 ) { float bl = saturate( dot( - normal, directionalLights[ 0 ].direction ) * .7 + .3 ); outgoingLight += diffuseColor.rgb * directionalLights[ 0 ].color * bl * .26 * dTrans; }
	#endif
	if ( vD.x > 2.5 && vD.x < 3.5 ) { float q = n3( dR * 2.6 + vD.z ), q3 = n3( refract( - dV, normal, .75 ) * 4.0 + vRest * 14.0 ); outgoingLight = outgoingLight * ( .50 + .75 * q ) + diffuseColor.rgb * ( .16 + .75 * smoothstep( .35, .85, q3 ) + .45 * pow( dF, 2.0 ) ) + vec3( .95, .97, 1.0 ) * smoothstep( .74, .84, q ) * .40; }
	if ( vD.x < 1.5 ) {
		outgoingLight += uIce * ( vec3( .55, .85, 1.0 ) * pow( dF, 2.2 ) * .55 + smoothstep( .80, .95, n3( vRest * 95.0 + dV * 2.2 ) ) * .5 * vec3( .8, .95, 1.0 ) );
		if ( uHeat > 0.0 ) { float q = smoothstep( .34, .12, dH / 1.3 ) ; outgoingLight += uHeat * vec3( 1.0, .30, .04 ) * q * ( .6 + .4 * sin( uTime2 * 3.0 + vRest.z * 14.0 ) ) * ( 1.0 - step( .5, vD.x ) ) * .9; }
		if ( uPearl > 0.0 ) { vec3 p = rainbow( dot( normal, vec3( .7, .5, .3 ) ) * .75 + vRest.z * .5 + uTime2 * .05 ); outgoingLight = mix( outgoingLight, outgoingLight * ( .62 + .75 * p ), uPearl * ( .18 + .55 * dF ) ); outgoingLight += uPearl * p * pow( dF, 2.4 ) * .5; }
		if ( uStars > 0.0 ) {                                                             // the night sky shows through the skin: stars sit still behind the dragon
			vec2 sq = vViewPosition.xy / vViewPosition.z + vRest.xz * .010; vec3 st = vec3( 0.0 ); float neb = n3( vec3( sq * 13.0, uTime2 * .10 ) ) * .62 + n3( vec3( sq * 31.0, 4.0 - uTime2 * .13 ) ) * .38, ne2 = n3( vec3( sq * 17.0 + 9.0, uTime2 * .08 ) );
			for ( int i = 0; i < 2; i ++ ) { vec2 g = sq * ( i == 0 ? 46.0 : 104.0 ) + float( i ) * 7.3, id = floor( g ); float h = h31( vec3( id, 3.0 ) ); vec2 o = fract( g ) - .5 - ( vec2( h31( vec3( id, 1.7 ) ), h31( vec3( id, 5.1 ) ) ) - .5 ) * .7; float d = length( o ), rr = i == 0 ? .20 : .16, tw = .55 + .45 * sin( uTime2 * ( 2.0 + h * 3.0 ) + h * 60.0 ); float cr = i == 0 ? max( 0.0, 1.0 - 14.0 * abs( o.x * o.y ) / .02 * .05 - d * 3.2 ) * .5 : 0.0; st += step( i == 0 ? .52 : .60, h ) * ( smoothstep( rr, 0.0, d ) * 1.6 + cr ) * tw * mix( vec3( .70, .85, 1.0 ), vec3( 1.0, .72, 1.0 ), h31( vec3( id, 9.0 ) ) ); }
			vec3 sky = uNight[ 0 ] + uNight[ 1 ] * smoothstep( .42, .80, neb ) + uNight[ 2 ] * smoothstep( .52, .86, ne2 ) + st * ( 1.0 - pow( dF, 2.0 ) );
			float lum = dot( outgoingLight, vec3( .3, .5, .2 ) ); outgoingLight = mix( outgoingLight, sky + uNight[ 1 ] * lum * .8 + smoothstep( .35, .9, lum ) * .10, uStars * .92 ); outgoingLight += uStars * uNight[ 3 ] * ( pow( dF, 3.2 ) * 1.1 + .10 * dF ); }
	}
	outgoingLight += dAdd + diffuseColor.rgb * dGlow;
}\n`;
  const srgb = (c, v) => { const h = new T.Color(c).getHex(T.SRGBColorSpace); return (v || new V3()).set((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255); };
  function material(type) {
    const d = TYPES[type], F = { uStars: 0, uPearl: 0, uIce: 0, uHeat: 0, uTorn: 0, uEyeGlow: 0, uMetal: 0, uFacet: 0 }; Object.assign(F, { frost: { uIce: .55 }, fire: { uHeat: .8, uEyeGlow: .5 }, void: { uStars: 1, uTorn: 1, uEyeGlow: 2.2 }, rainbow: { uPearl: .9 }, amethyst: { uIce: .12 }, jungle: {} }[type]);
    const m = window.toyMaterial({ map: ATLAS, side: T.DoubleSide, sss: d.sss || '#ff7a5a', sssAmt: .16, rim: d.rim, rimAmt: .46, gloss: .62, wrap: .52, shade: '#a8a0f4', shadeAmt: .5 });
    const u = m.userData.d = { dPal: { value: Array.from({ length: 18 }, () => new V3()) }, dShade: { value: srgb(d.shade) }, dBack: { value: srgb(d.back) }, map2: { value: ATLAS2 }, uTime2: { value: 0 }, uFlow: { value: 1 }, uNight: { value: (d.night || ['#0b0526', '#4a1a9c', '#0f4f86', '#8a4cff']).map(c => new V3(...new T.Color(c).toArray())) }, uWind: { value: new V3() }, uBump: { value: .10 } };
    for (const k in F) u[k] = { value: F[k] }; d.pal.concat(d.pal.length < 6 ? [MOUTH] : []).forEach((p, i) => p.forEach((c, j) => srgb(c, u.dPal.value[i * 3 + j])));
    const toy = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      toy(s, r); Object.assign(s.uniforms, u); s.vertexShader = VP + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VM);
      s.fragmentShader = 'uniform float uBump;\n' + FP + s.fragmentShader.replace('#include <map_pars_fragment>', '#include <map_pars_fragment>\n' + TX).replace('#include <map_fragment>', FC).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + FN).replace('uGloss *', 'uGloss * dGloss *').replace('#include <opaque_fragment>', FO + '#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'dragon'; return m;
  }

  // ------------------------------------------------------------------ geometry
  let SRC = {}, ATLAS = null, ATLAS2 = null, BN = []; const GEO = {}, CLIPS = {};
  function init(o) {
    [ATLAS, ATLAS2] = [o.atlas, o.atlas2 || o.atlas].map(t => { t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; }); BN = Object.keys(TB.BONE); SRC = {}; read(o.gltf, 0); if (o.gltf2) read(o.gltf2, 1); return EGG.dragons;
  }
  /* More models for the same shader (dragons-b.js): node names free, sheet 0 or 1 */
  function read(g, sheet) {
    g.scene.updateMatrixWorld(true); g.scene.traverse(q => {
      if (!q.isMesh) return; let n = q, M; while (n.parent && (!n.name || /^mesh_\d/.test(n.name))) n = n.parent;
      if (q.isSkinnedMesh) M = q.skeleton.bones[0].matrixWorld.clone().multiply(q.skeleton.boneInverses[0]).multiply(q.bindMatrix); else M = q.matrixWorld.clone();
      const a = q.geometry.attributes, c = a.position.count, r = { sheet, n: c, pos: new Float32Array(c * 3), nor: new Float32Array(c * 3), uv: new Float32Array(c * 2), idx: q.geometry.index.array, si: null, sw: null }, v = new V3(), nm = new T.Matrix3().getNormalMatrix(M);
      for (let i = 0; i < c; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(M).toArray(r.pos, i * 3); v.fromBufferAttribute(a.normal, i).applyMatrix3(nm).normalize().toArray(r.nor, i * 3); r.uv[i * 2] = a.uv.getX(i); r.uv[i * 2 + 1] = a.uv.getY(i); }
      if (a.skinIndex) { const map = q.skeleton.bones.map(b => Math.max(0, BN.indexOf(b.name))); r.si = new Uint8Array(c * 4); r.sw = new Float32Array(c * 4); for (let i = 0; i < c; i++) for (let j = 0; j < 4; j++) { r.si[i * 4 + j] = map[a.skinIndex.getComponent(i, j)]; r.sw[i * 4 + j] = a.skinWeight.getComponent(i, j); } }
      SRC[n.name.replace(/\.?\d{3}$/, '')] = r;
    });
  }
  async function load(base) {
    if (ATLAS) return EGG.dragons; base = base == null ? 'assets/' : base; const G = new THREEX.GLTFLoader(), X = new T.TextureLoader();
    const [gltf, atlas, gltf2, atlas2] = await Promise.all([G.loadAsync(base + 'dragons.glb'), X.loadAsync(base + 'dragons.webp'), G.loadAsync(base + 'dragons2.glb'), X.loadAsync(base + 'dragons2.webp')]); return init({ gltf, atlas, gltf2, atlas2 });
  }
  const swap = b => /L$/.test(b) ? b.slice(0, -1) + 'R' : /R$/.test(b) ? b.slice(0, -1) + 'L' : b;

  /* A list of { src, M, flip, w: [bone, bone2, share], pal, kind, sway } becomes one buffer. */
  function assemble(L) {
    let n = 0, ni = 0; L.forEach(e => { n += e.s.n; ni += e.s.idx.length; });
    const P = new Float32Array(n * 3), N = new Int8Array(n * 4), U = new Float32Array(n * 2), D = new Uint8Array(n * 4), E = new Float32Array(n * 4), SI = new Uint8Array(n * 4), SW = new Float32Array(n * 4), I = n > 65535 ? new Uint32Array(ni) : new Uint16Array(ni), v = new V3(), nm = new T.Matrix3(); let o = 0, k = 0;
    L.forEach(e => {
      const { s, M, flip } = e; if (M) nm.getNormalMatrix(M); const seed = e.seed || 0;
      for (let i = 0; i < s.n; i++) {
        const q = o + i; v.fromArray(s.pos, i * 3); const lx = v.x, ly = v.y, lz = v.z; if (M) v.applyMatrix4(M); v.toArray(P, q * 3); const wx = v.x, wy = v.y, wz = v.z; v.fromArray(s.nor, i * 3); if (M) v.applyMatrix3(nm).normalize(); N[q * 4] = v.x * 127; N[q * 4 + 1] = v.y * 127; N[q * 4 + 2] = v.z * 127;
        D[q * 4] = e.kind || 0; D[q * 4 + 1] = e.pal || 0; D[q * 4 + 2] = seed % 97; D[q * 4 + 3] = s.sheet; const sw = e.sway ? e.sway(lx, ly, lz, wx, wy, wz) : null; if (sw) { E[q * 4] = sw[0]; E[q * 4 + 1] = sw[1] + seed * .37; E[q * 4 + 2] = sw[2]; }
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
    add('dragon', { pal: 0, kind: 0 }); add('dragon__eye', { pal: 2, kind: 6 }); add('dragon__mouth', { pal: 5, kind: 8 }); add('dragon__whisker', { pal: 0, kind: 2, sway: (x, y, z, X_, Y_, Z_) => [clamp((1.36 - Z_) / .7, 0, 1), .3 * Math.sign(X_), .055] });
    LOOK[type]({ add, wx, seed: () => seed });
    const g = assemble(L); return GEO[type] = { g, uses: 1, tris: g.index.count / 3 };
  }
  // ---- what grows on each dragon. ridge: a row along the back. crown: things on the head. fan: a bunch at the tip of the tail. wingAt: places on the left wing (all pairs are mirrored by `both`)
  const HO = [0, .478, 1.005], ID = new M4(), WN = new V3(-Math.sin(.2443), Math.cos(.2443), 0);
  const by = (len, k) => (x, y) => [clamp(y / len, 0, 1), 0, k];                                      // sway of a piece that grows along +Y
  function ridge(o, n, a, b, count, size, k) { // n: part or list, f from a (head end) to b (tail end), size(t) and options { th, tilt, lift, pal, kind, both, sway, turn }
    k = k || {}; const L = [].concat(n); for (let i = 0; i < count; i++) { const t = count > 1 ? i / (count - 1) : 0, f = lerp(a, b, k.ease ? Math.pow(t, k.ease) : t), th = typeof k.th === 'function' ? k.th(t, i) : k.th || 0, s = size(t, i), q = onSpine(f, th, -.012), j = k.jit || 0;
      const r = [(typeof k.tilt === 'function' ? k.tilt(t, i) : k.tilt || 0) + (rnd(i * 3 + 1) - .5) * j, (typeof k.turn === 'function' ? k.turn(t, i) : k.turn || 0) + (rnd(i * 5 + 2) - .5) * j, (rnd(i * 7 + 3) - .5) * j * .8 + (k.roll || 0)];
      o.add(L[i % L.length], { M: place(q.p, basis(q.N, q.T), r, s), w: q.w[2] > .985 ? [q.w[0]] : q.w, both: !!k.both, pal: k.pal == null ? 3 : k.pal, kind: k.kind == null ? KIND.horn : k.kind, sway: k.sway }); } }
  const crown = (o, n, p, r, s, k) => o.add(n, Object.assign({ M: place(new V3(HO[0] + p[0], HO[1] + p[1], HO[2] + p[2]), ID, r, s), w: ['head'], both: p[0] !== 0, pal: 4, kind: KIND.horn }, k));      // p: out, up, forward from the middle of the head
  const chin = (o, n, p, r, s, k) => crown(o, n, p, r, s, Object.assign({ w: ['jaw'] }, k));
  function fan(o, n, count, spread, size, k) { // a bunch at the tail tip: spread = half angle in the upright plane, k.flat turns it level, k.f0 where on the tail
    k = k || {}; const L = [].concat(n); for (let i = 0; i < count; i++) { const t = count > 1 ? i / (count - 1) * 2 - 1 : 0, s = spine(k.f0 == null ? -1.39 : k.f0), T_ = new V3(0, -s.th, -s.tf).normalize(), U = new V3(0, s.tf, -s.th).normalize(), X = new V3(1, 0, 0), a = t * spread, y = T_.clone().multiplyScalar(Math.cos(a)).addScaledVector(k.flat ? X : U, Math.sin(a)), z = (k.flat ? U : X).clone(), x = new V3().crossVectors(y, z);
      o.add(L[i % L.length], { M: place(new V3(0, s.h, s.f).addScaledVector(T_, k.lift || 0), new M4().makeBasis(x, y, z), [0, k.edge || 0, 0], size(Math.abs(t), i)), w: ['tail5'], pal: k.pal == null ? 3 : k.pal, kind: k.kind == null ? KIND.horn : k.kind, sway: k.sway }); } }
  const onLine = (P, t) => { const x = clamp(t, 0, 1) * (P.length - 1), i = Math.min(P.length - 2, x | 0), a = new V3(...P[i]), b = new V3(...P[i + 1]); return { p: a.clone().lerp(b, x - i), d: b.sub(a).normalize() }; };
  const wingW = p => { const u = (p.x - .095) / .97, d = .92 * smooth(.84, 1.34, u), c = smooth(0, .06, Math.hypot(p.x - TB.WING.arm[4][0], p.z - TB.WING.arm[4][2])); return c < .5 ? ['wingBL'] : d < .02 ? ['wingCL'] : ['wingDL', 'wingCL', d]; };
  function onWing(o, n, p, dir, s, k) { // piece lying in the wing: grows along dir, its face to the sky. k.up: stands off the wing by this angle
    const y = dir.clone().addScaledVector(WN, -dir.dot(WN)).normalize(), x = new V3().crossVectors(y, WN); o.add(n, Object.assign({ M: place(p, new M4().makeBasis(x, y, WN), [k && k.up || 0, k && k.spin || 0, 0], s), w: k && k.w || wingW(p), both: true, pal: 3, kind: KIND.horn }, k)); }
  const tips = (o, n, s, k) => TB.WING.fingers.forEach((F, i) => { const q = onLine(F, .985); onWing(o, n, q.p, q.d, typeof s === 'function' ? s(i) : s, k); });
  const LOOK = {
    jungle(o) {
      wings(o); const leaf = { pal: 4, kind: KIND.leaf, sway: by(.22, .02) }, blade = { pal: 4, kind: KIND.leaf, sway: by(.86, .05) };
      ridge(o, 'jungle_thorn', .94, .30, 9, t => lerp(.85, 1.75, t), { tilt: -.1 }); ridge(o, 'jungle_thorn', .20, -1.30, 17, t => lerp(1.80, .42, t), { tilt: -.12 });
      ridge(o, 'jungle_leaf', .97, .36, 9, t => lerp(1.0, 1.5, t), Object.assign({ th: .42, both: true, tilt: -.85, turn: -.35, jit: .3 }, leaf)); ridge(o, 'jungle_leaf', .93, .42, 7, t => lerp(.95, 1.35, t), Object.assign({ th: .85, both: true, tilt: -1.05, turn: -.5, jit: .3 }, leaf));
      crown(o, 'horn_antler', [.060, .100, -.040], [-.25, .25, -.28], 1.02, { pal: 3 });
      [[.092, .010, -.075, -1.25, .75, 1.15], [.098, -.030, -.050, -1.55, 1.0, 1.0], [.080, .060, -.090, -1.0, .4, 1.1], [.090, -.065, -.02, -1.9, 1.1, .8]].forEach(a => crown(o, 'jungle_leaf', a.slice(0, 3), [a[3], a[4], 0], a[5], leaf)); chin(o, 'jungle_leaf', [0, -.115, .345], [2.5, 0, 0], .72, leaf); chin(o, 'jungle_leaf', [.018, -.110, .315], [2.7, 0, .3], .6, leaf);
      fan(o, 'jungle_blade', 5, 1.05, t => lerp(.50, .30, t), Object.assign({ lift: -.03 }, blade));
      TB.WING.fingers.forEach((F, i) => { const L = [1.10, .93, .95, .95][i], q = onLine(F, .10), e = onLine(F, 1).p; onWing(o, 'jungle_blade', q.p.addScaledVector(WN, .012), e.clone().sub(q.p), [[1.05, 1.35, 1.45, 1.35][i], L * e.distanceTo(q.p) / .80, 1], Object.assign({}, blade, { w: wingW(onLine(F, .30).p), sway: (x, y) => [clamp(y / .86, 0, 1), i * .2, .03] })); });
    },
    frost(o) {
      wings(o); const c = { kind: KIND.crystal };
      ridge(o, ['frost_crystal', 'frost_crystal', 'frost_cluster'], .95, -1.28, 27, (t, i) => (t < .42 ? lerp(.70, 1.75, t / .42) : lerp(1.75, .45, (t - .42) / .58)) * (i % 3 === 2 ? 1.1 : .85 + .3 * rnd(i)), Object.assign({ tilt: -.35, jit: .35 }, c));
      ridge(o, 'frost_crystal', .32, -.20, 6, t => 1.0 - .3 * Math.abs(t - .4), Object.assign({ th: .62, both: true, tilt: -.5, jit: .5, pal: 4 }, c));
      crown(o, 'frost_horn', [.058, .095, -.040], [-.35, 0, -.30], 1.05, c); crown(o, 'frost_crystal', [.108, .018, -.085], [-1.35, .5, 0], .95, c); crown(o, 'frost_crystal', [.104, -.030, -.060], [-1.65, .7, 0], .75, c); crown(o, 'frost_crystal', [.030, .130, -.035], [-.5, 0, -.1], .7, c); crown(o, 'frost_crystal', [0, .075, .290], [-.7, 0, 0], .42, c);
      [[0, -.112, .355, 2.75, .62], [.026, -.108, .30, 2.9, .50], [.034, -.108, .23, 3.0, .42], [.040, -.105, .16, 3.0, .34]].forEach(a => chin(o, 'frost_crystal', a.slice(0, 3), [a[3], 0, 0], a[4], Object.assign({ pal: 4 }, c)));
      fan(o, 'frost_crystal', 5, 1.0, t => lerp(1.75, 1.0, t), Object.assign({ lift: -.02 }, c)); fan(o, 'frost_crystal', 2, .75, () => 1.15, Object.assign({ flat: true }, c));
      tips(o, 'frost_crystal', i => [.8, 1.0, .8], c); const w = new V3(...TB.WING.arm[4]); onWing(o, 'frost_cluster', w, new V3(.5, 0, .8), 1.1, Object.assign({ w: ['wingBL'] }, c)); const e = new V3(...TB.WING.arm[2]); onWing(o, 'frost_crystal', e, new V3(0, 0, -1), 1.2, Object.assign({ w: ['wingBL'], up: .5 }, c));
    },
    fire(o) {
      wings(o); const fl = (s, k) => Object.assign({ pal: 3, kind: KIND.flame, sway: (x, y) => [clamp(y / .30, 0, 1), 0, .05 * s] }, k), F2 = ['fire_flame', 'fire_fork', 'fire_flame'];
      ridge(o, F2, .99, .28, 14, (t, i) => lerp(1.05, 1.75, t) * (i % 2 ? .85 : 1.08), fl(1, { tilt: -.55, jit: .25 })); ridge(o, F2, .985, .34, 11, (t, i) => lerp(.95, 1.45, t) * (i % 2 ? 1 : .8), fl(1, { th: .42, both: true, tilt: -.75, jit: .3 })); ridge(o, F2, .97, .42, 8, (t, i) => lerp(.80, 1.15, t), fl(1, { th: .85, both: true, tilt: -1.0, turn: -.2, jit: .3 }));
      ridge(o, F2, .20, -1.25, 19, (t, i) => lerp(1.45, .55, t) * (i % 2 ? .75 : 1), fl(1, { tilt: -.65, jit: .2 }));
      crown(o, 'horn_bull', [.066, .092, -.030], [-.35, .1, -.35], 1.0, { pal: 4 }); crown(o, 'horn_sweep', [.100, .000, -.090], [-.5, .45, 0], .42, { pal: 4 }); [[0, .125, .00, -.75, 1.05], [.030, .115, -.05, -.95, 1.0], [.060, .070, -.10, -1.25, .95], [.075, .010, -.11, -1.5, .85]].forEach(a => crown(o, 'fire_flame', a.slice(0, 3), [a[3], .15, 0], a[4], fl(1)));
      [[0, -.110, .350, 2.55, .55], [.022, -.106, .31, 2.6, .45], [.034, -.106, .25, 2.7, .36]].forEach(a => chin(o, 'fire_flame', a.slice(0, 3), [a[3], 0, 0], a[4], fl(1)));
      fan(o, ['fire_flame', 'fire_fork'], 7, .85, t => lerp(1.95, 1.0, t), fl(1.4, { lift: -.05, edge: 1.57 })); fan(o, 'fire_flame', 3, .5, t => lerp(1.6, 1.3, t), fl(1.4, { flat: true, lift: -.03 }));
      TB.WING.fingers.forEach((F, i) => { const q = onLine(F, .97); onWing(o, 'fire_flame', q.p, q.d, [.62, .62, .62], fl(.6, { spin: 1.57 })); });
      ridgeLimb(o, 'fire_flame', 'thighL', [[.24, -.02, -.20], [.27, -.12, -.17]], [-1.9, -.2, 0], .9, fl(1));
    },
    amethyst(o) {
      wings(o); const g = { kind: KIND.crystal, pal: 3 };
      const env = t => t < .30 ? lerp(.55, 1.55, t / .30) : lerp(1.55, .34, (t - .30) / .70);
      ridge(o, 'amethyst_plate', .93, -1.18, 17, (t, i) => env(t), Object.assign({ th: .30, both: true, tilt: -.18, roll: -.12 }, g)); ridge(o, 'amethyst_plate', .86, -1.0, 13, t => env(t) * .55, Object.assign({ th: .82, both: true, tilt: -.45 }, g));
      crown(o, 'horn_ram', [.070, .072, -.040], [0, .12, 0], 1.02, {}); crown(o, 'amethyst_plate', [0, .112, .020], [-.5, 0, 0], .62, g); crown(o, 'amethyst_plate', [0, .088, .115], [-.5, 0, 0], .42, g); crown(o, 'amethyst_plate', [.105, -.020, -.070], [-1.5, .6, 0], .62, g); chin(o, 'amethyst_plate', [0, -.105, .345], [2.7, 0, 0], .42, g); crown(o, 'horn_sweep', [.100, -.045, -.050], [-.95, .5, .2], .34, {});
      fan(o, 'amethyst_plate', 5, 1.05, t => lerp(1.50, .85, t), Object.assign({ lift: -.02 }, g)); fan(o, 'amethyst_plate', 2, .7, () => .85, Object.assign({ flat: true, edge: 0 }, g));
      tips(o, 'amethyst_plate', i => [.55, .62, .55], Object.assign({ spin: 1.57 }, g)); [.25, .5, .75].forEach((t, i) => { const q = onLine(TB.WING.fingers[0], t); onWing(o, 'amethyst_plate', q.p, new V3(.6, 0, .8), .50 - .08 * i, Object.assign({ up: .1, spin: 1.57 }, g)); });
      const w = new V3(...TB.WING.arm[4]); onWing(o, 'amethyst_plate', w, new V3(.4, 0, .9), .75, Object.assign({ w: ['wingBL'], up: .4 }, g));
    },
    void(o) {
      wings(o); const h = { pal: 3, kind: KIND.horn }, g = { pal: 4, kind: KIND.crystal };
      ridge(o, 'void_shard', .93, .10, 10, (t, i) => lerp(.55, 1.30, t) * (i % 2 ? .72 : 1), Object.assign({ tilt: -.35, jit: .15 }, h)); ridge(o, 'void_shard', .02, -1.30, 15, (t, i) => lerp(1.25, .38, t) * (i % 2 ? .70 : 1), Object.assign({ tilt: -.45, jit: .15 }, h)); ridge(o, 'void_shard', .34, -.25, 5, t => .72 - .3 * Math.abs(t - .3), Object.assign({ th: .75, both: true, tilt: -.85, turn: -.3 }, h));
      crown(o, 'horn_long', [.060, .100, -.045], [-.10, .10, -.10], 1.08, h); crown(o, 'horn_long', [.092, .050, -.075], [-.55, .40, .1], .72, h); crown(o, 'void_shard', [.104, -.010, -.080], [-1.45, .7, 0], .62, h); crown(o, 'void_shard', [.095, -.055, -.045], [-1.7, .9, 0], .46, h); chin(o, 'void_shard', [0, -.105, .345], [2.35, 0, 0], .42, h);
      fan(o, 'void_shard', 4, 1.0, (t, i) => [1.35, .95, .95, 1.35][i], Object.assign({ lift: -.03, edge: 1.57 }, h));
      tips(o, 'void_shard', .62, Object.assign({ spin: 1.57 }, h)); const w = new V3(...TB.WING.arm[4]); onWing(o, 'void_shard', w, new V3(.5, 0, .9), .9, Object.assign({}, h, { w: ['wingBL'], up: .3 }));
    },
    rainbow(o) {
      const hair = k => Object.assign({ pal: 3, kind: KIND.hair, sway: (x, y, z) => [clamp(-z / .41, 0, 1), 0, .05] }, k), fe = (row, k) => Object.assign({ pal: 3, kind: KIND.hair, sway: (x, y) => [clamp(y / .62, 0, 1), row * .3, .018] }, k), W = TB.WING;
      // three rows of feathers: long ones from the fingers, middle ones from the fore arm, short ones on top that hide the roots
      const E = new V3(...W.arm[2]), H = new V3(...W.arm[4]), Sh = new V3(...W.arm[0]), dirAt = a => new V3(Math.sin(a), 0, -Math.cos(a));
      const row = (n, list) => list.forEach((q, i) => onWing(o, 'rainbow_feather', q.p.clone().addScaledVector(WN, q.up || 0), q.d, q.s, fe(n, { seed: undefined, w: q.w, up: q.tilt || 0 })));
      const outer = [], mid = [], top = []; for (let i = 0; i < 11; i++) { const t = i / 10, a = lerp(2.02, .22, t), p = H.clone().add(dirAt(a).multiplyScalar(.05)); outer.push({ p, d: dirAt(a), s: [1.35, lerp(1.62, 1.12, Math.pow(t, .8)), 1], up: .004 + t * .012, w: t < .45 ? ['wingDL', 'wingCL', .45 - t * .6] : ['wingCL'] }); }
      for (let i = 0; i < 9; i++) { const t = i / 8, p = H.clone().lerp(E, t); mid.push({ p, d: dirAt(lerp(.24, -.10, t)), s: [1.35, lerp(1.10, .92, t), 1], up: .016 + t * .008, w: ['wingBL'] }); } for (let i = 0; i < 5; i++) { const t = (i + .6) / 5, p = E.clone().lerp(Sh, t); mid.push({ p, d: dirAt(lerp(-.10, -.02, t)), s: [1.35, lerp(.92, .70, t), 1], up: .024, w: t < .7 ? ['wingAL'] : ['wingAL', 'body', .5] }); }
      for (let i = 0; i < 7; i++) { const t = i / 6; top.push({ p: H.clone().add(dirAt(lerp(1.95, .4, t)).multiplyScalar(.03)), d: dirAt(lerp(1.95, .4, t)), s: [1.0, lerp(.80, .56, t), 1], up: .030, w: ['wingCL'] }); } for (let i = 0; i < 9; i++) { const t = i / 8, p = t < .6 ? H.clone().lerp(E, t / .6) : E.clone().lerp(Sh, (t - .6) / .4 * .85); top.push({ p, d: dirAt(lerp(.25, -.05, t)), s: [1.05, .50, 1], up: .036, w: t < .6 ? ['wingBL'] : ['wingAL'] }); }
      row(0, outer); row(1, mid); top.forEach(q => [1, -1].forEach(f => onWing(o, 'rainbow_feather', q.p.clone().addScaledVector(WN, f > 0 ? q.up : -.016), q.d, q.s, { pal: 1, kind: KIND.skin, w: q.w, sway: (x, y) => [clamp(y / .62, 0, 1), .6, .012] })));
      const kk = { tilt: -.10, jit: .4 }; ridge(o, 'rainbow_lock', 1.00, .22, 13, t => lerp(.95, 1.35, t), hair(kk)); ridge(o, 'rainbow_lock', .98, .26, 11, t => lerp(.95, 1.30, t), hair({ th: .42, both: true, tilt: -.18, turn: -.15, jit: .4 })); ridge(o, 'rainbow_lock', .96, .36, 8, t => lerp(.85, 1.10, t), hair({ th: .85, both: true, tilt: -.25, turn: -.3, jit: .4 }));
      ridge(o, 'rainbow_lock', .16, -1.30, 14, t => lerp(1.05, .60, t), hair({ tilt: -.12, jit: .2 }));
      crown(o, 'horn_spiral', [0, .098, .075], [.30, 0, 0], .92, {}); crown(o, 'horn_antler', [.066, .096, -.050], [-.35, .15, -.20], .72, {}); [[.030, .125, -.03, -.2, 0], [.070, .100, -.07, -.3, .3], [.095, .040, -.09, -.45, .5], [.100, -.020, -.07, -.6, .6], [0, .130, .0, .1, 0]].forEach(a => crown(o, 'rainbow_lock', a.slice(0, 3), [a[3], a[4], 0], .95, hair())); chin(o, 'rainbow_lock', [0, -.100, .355], [-1.0, 0, 0], .62, hair()); chin(o, 'rainbow_lock', [.022, -.100, .325], [-.95, .2, 0], .5, hair());
      const s = spine(-1.30); for (let i = 0; i < 9; i++) o.add('rainbow_lock', { M: place(new V3(0, s.h, s.f), new M4().makeRotationX(-Math.atan2(s.th, s.tf)), [(i % 3 - 1) * .38, ((i / 3 | 0) - 1) * .42, i], [1.35, 1.35, 1.75 - .25 * Math.abs(i % 3 - 1)]), w: ['tail5'], pal: 3, kind: KIND.hair, sway: (x, y, z) => [clamp(-z / .41, 0, 1), i * .1, .10] });
    }
  };
  function ridgeLimb(o, n, bone, P, r, s, k) { P.forEach((p, i) => o.add(n, Object.assign({ M: place(new V3(...p), ID, r, s * (1 - .15 * i)), w: [bone], both: true }, k))); }
  function wings(o, how) { o.add('dragon__wing', { pal: 1, kind: how === 'bones' ? KIND.horn : KIND.wing, sway: o.wx }); if (how !== 'bones') o.add('dragon__wing__mem', { pal: 1, kind: KIND.wing, sway: o.wx }); }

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
  const LEGS = (R, k, t) => { R.thighL = [.34 * k + .04 * sn(t, .1), 0, .10]; R.thighR = [.26 * k + .04 * sn(t, .2), 0, -.10]; R.shinL = [-.16 * k + .05 * sn(t, .0), 0, 0]; R.shinR = [-.06 * k + .05 * sn(t, .1), 0, 0]; R.footL = [.10 + .06 * sn(t, -.1), 0, 0]; R.footR = [.16 + .06 * sn(t, 0), 0, 0]; };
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
