// Reflect the animated meshes into a small colour/depth target. Only above-street
// surfaces are drawn. The wetness map in the regular surface pass decides where
// the tarmac is glossy enough to see this image. No other scene textures are needed.
export function waterShaders(materials:string[],vecs:number){
  const value=(key:string)=>materials.indexOf(key)
  const reflection=`
  if(p.y<0.128 || matId==@Shade || matId==@Rain || matId==@Ripple || matId==@Sprite){discard;}
  vec3 ink=rgb*rgb;
  vec3 color=ink*vec3(0.14,0.195,0.247);
  if(matId==@Glass){color=color+vec3(0.016,0.035,0.059);}
  if(matId==@Glow || matId==@Spark || matId==@Crystal){color=ink*2.17;}
  if(matId==@Weak){color=ink*0.75;}
  if(matId==@Beacon){
    color=mix(vec3(1.0,0.093,0.024),vec3(0.07,1.0,0.48),u[5].w);
  }
  if(matId==@SirenBlue || matId==@SirenRed){
    float pol=1.0;
    if(matId==@SirenBlue){pol=-1.0;}
    color=ink*(0.18+3.0*smoothstep(0.11,0.3,pol*sin(u[4].w*10.0)));
  }
  if(matId==@Flame){color=vec3(1.0,0.29,0.025)*(0.92+0.1*sin(u[4].w*17.0+p.y*8.0));}
  return vec4(color,1.0);
`.replace(/@([a-zA-Z0-9]+)/g,(_v,k)=>String(value(k)))
  const wgShader=`
struct Echo {
  @builtin(position) clip: vec4f,
  @location(0) world: vec3f,
  @location(1) tint: vec4f
}
@vertex fn mirrorVertex(input:Vertex)->Echo {
  let obj=mat4x4f(input.a,input.b,input.c,input.d)*vec4f(input.position,1.);
  let pos=vec4f(obj.x,.094-obj.y,obj.z,1.);
  var h=mat4x4f(u[0],u[1],u[2],u[3])*pos;
  h.z=(h.z+h.w)*.5;
  return Echo(h,obj.xyz,input.color);
}
@fragment fn mirrorFragment(e:Echo)->@location(0) vec4f{
  let matId=i32(e.tint.w*255.+.5);
  let p=e.world;
  let rgb=e.tint.rgb;
  ${reflection.replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=').replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f')}
}`
  const head=`#version 300 es
precision highp float;
precision highp int;
uniform vec4 u[${vecs}];
`
  const vert=head+`
layout(location=0) in vec3 position;
layout(location=2) in vec4 color;
layout(location=4) in vec4 a;
layout(location=5) in vec4 b;
layout(location=6) in vec4 c;
layout(location=7) in vec4 d;
out vec3 p;
out vec4 tint;
void main(){
  p=(mat4(a,b,c,d)*vec4(position,1.0)).xyz;
  gl_Position=mat4(u[0],u[1],u[2],u[3])*vec4(p.x,.094-p.y,p.z,1.);
  tint=color;
}
`
  const frag=head+`
in vec3 p;
in vec4 tint;
out vec4 outColor;
vec4 echoShade(){
  int matId=int(tint.w*255.+.5);
  vec3 rgb=tint.rgb;
  ${reflection}
}
void main(){outColor=echoShade();}
`
  return {wgShader,vert,frag}
}


// Gerstner components are evaluated in world metres. Longer swells enter
// from offshore, while reflected chop runs obliquely across their fronts.
// The first six components also drive the native extraction film. The last
// two resolve shorter waves over the dense section of the playable grid.
// [east, south, wavelength, amplitude, horizontal steepness, time offset]
const spectrum=[
  [.302,-.953,38.5,1.58,.71,0],
  [-.541,-.841,21.6,.99,.69,1.1],
  [.192,-.981,12.7,.532,.84,.16],
  [.812,-.584,8.81,.287,.81,0],
  [-.73,-.684,5.32,.16,.69,2.3],
  [-.15,.989,3.27,.089,.44,.4],
  [.891,.451,2.66,.078,.54,.11],
  [-.61,-.792,2.13,.051,.38,.58],
].map(([x,z,lambda,a,q,delay])=>{
  const k=2*Math.PI/lambda,omega=Math.sqrt(9.81*k)
  return {x,z,k,a,q,phase:-delay*omega,omega}
})
type Component=(typeof spectrum)[number]

// Shot-relative time and the same phase convention as the vertex shader.
// Shore spray is emitted only where the leading face of a swell reaches
// the sea wall. Positive velocity corresponds to rising water.
export function surgeAt(x:number,z:number,time:number){
  let lift=0,rise=0
  for(const w of spectrum){
    const a=(x*w.x+z*w.z)*w.k-time*w.omega+w.phase
    lift+=w.a*Math.sin(a)
    rise-=w.a*w.omega*Math.cos(a)
  }
  const t=Math.min(1,Math.max(0,(z-180)/112))
  const packet=(.49+.66*t*t*(3-2*t))*(.84+.111*Math.cos(x*.073+z*.033+time*.26))
  return packet*(lift+.215*rise)
}

// Packing four swells in a vector keeps a short, branch-free vertex path
// on mobile. Use the same displacement derivatives for normals and foam.
function train(id:number){
  const rows=spectrum.slice(id*4,id*4+4)
  const dot=(f:(wave:Component)=>number)=>'vec4('+rows.map(w=>f(w).toFixed(7)).join(',')+')'
  return `
    vec4 angle${id}=at.x*${dot(w=>w.x*w.k)}+at.y*${dot(w=>w.z*w.k)}
      -time*${dot(w=>w.omega)}+${dot(w=>w.phase)};
    vec4 rise${id}=sin(angle${id})*packet;
    vec4 along${id}=cos(angle${id})*packet;
    lift=lift+dot(rise${id},${dot(w=>w.a)});
    drift=drift+vec2(dot(along${id},${dot(w=>w.x*w.a*w.q)}),
                     dot(along${id},${dot(w=>w.z*w.a*w.q)}));
    slope=slope+vec2(dot(along${id},${dot(w=>w.x*w.k*w.a)}),
                     dot(along${id},${dot(w=>w.z*w.k*w.a)}));
    warp=warp+vec3(dot(rise${id},${dot(w=>w.x*w.x*w.k*w.a*w.q)}),
                   dot(rise${id},${dot(w=>w.x*w.z*w.k*w.a*w.q)}),
                   dot(rise${id},${dot(w=>w.z*w.z*w.k*w.a*w.q)}));
  `
}

// Horizontal distance to the nearest wet side of the authored harbour.
// Include the steps, landing fingers, mooring piles and elevated footbridge.
// A negative value means that the mesh is beneath an opaque pier.
const signedBox=`
  vec2 e=abs(p)-halfSize;
  return min(max(e.x,e.y),0.)+length(max(e,vec2(0.)));
`
const shoreDistance=`
  vec2 q=abs(at-vec2(128.,211.));
  float d=boxRange(q,vec2(28.,24.));
  d=min(d,boxRange(q-vec2(0.,29.),vec2(4.35,5.35)));
  d=min(d,boxRange(q-vec2(35.,0.),vec2(7.1,3.35)));
  d=min(d,boxRange(at-vec2(128.,164.245),vec2(3.645,12.675)));
  vec2 bollard=q-vec2(35.,4.*min(4.,floor(q.y*.25+.5)));
  d=min(d,boxRange(bollard,vec2(1.)));
  d=min(d,boxRange(at-vec2(0.,151.3),vec2(198.1,3.337)));
  d=min(d,boxRange(at-vec2(-9.,261.),vec2(188.,4.)));
  return d;
`

const swell=`
  float edge=harborEdge(at);
  float deep=smoothstep(.1,5.4,edge);
  float packet=mix(.49,1.15,smoothstep(180.,292.,at.y))*(.84+.111*cos(at.x*.073+at.y*.033+time*.26));
  float lift=0.;
  vec2 drift=vec2(0.);
  vec2 slope=vec2(0.);
  vec3 warp=vec3(0.);
  ${train(0)}
  ${train(1)}
  // Suppress orbital motion just under the quayside. Even a simultaneous
  // constructive crest stays below the thinnest landing plate (y=-.335).
  float orbit=.061+.939*deep;
  float vertical=mix(.24,1.,deep);
  drift=drift*orbit;
  float waterline=lift*vertical+.099*(1.-deep);
  // One cell plus the largest horizontal excursion must remain under the
  // deck. The coast beyond the combat zone has wider Blender grid cells.
  float coarse=1.-smoothstep(61.,90.,at.x)+smoothstep(163.,189.,at.x);
  float apron=1.78+5.12*coarse;
  float ceiling=mix(.49,1.907,smoothstep(apron,apron+4.02,edge));
  float floorLimit=mix(-.252,-1.936,deep);
  float limit=mix(floorLimit,ceiling,step(0.,waterline));
  float excess=waterline/limit;
  float response=1./sqrt(1.+excess*excess);
  float travel=waterline*response;
  slope=slope*vertical*response*response;
  warp=warp*orbit;
  vec3 tangentX=vec3(1.-warp.x,slope.x,-warp.y);
  vec3 tangentZ=vec3(-warp.y,slope.y,1.-warp.z);
  vec3 area=cross(tangentZ,tangentX);
  // At a crest, adjacent particles converge. Preserve compression in the
  // spare UV channel so the fragment shader can advect the whitecap.
  float curl=clamp((1.-area.y)+lift*.065,0.,1.);
  return WavePoint(vec3(drift.x,travel,drift.y),normalize(area),vec2(curl,edge));
`
const toWG=(s:string)=>s.replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=')
  .replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f')

export const swellWG=`
struct WavePoint{delta:vec3f,normal:vec3f,contact:vec2f,}
fn boxRange(p:vec2f,halfSize:vec2f)->f32{${toWG(signedBox)}}
fn harborEdge(at:vec2f)->f32{${toWG(shoreDistance)}}
fn surge(at:vec2f,time:f32)->WavePoint{${toWG(swell)}}
`
export const swellGL=`
struct WavePoint{vec3 delta;vec3 normal;vec2 contact;};
float boxRange(vec2 p,vec2 halfSize){${signedBox}}
float harborEdge(vec2 at){${shoreDistance}}
WavePoint surge(vec2 at,float time){${swell}}
`


// Fragment detail travels in the same direction as the dominant swell. Noise
// comes from the existing roughness atlas, not an extra network texture.
export const stormSurface=`
    vec2 launch=u[9].xy;
    vec2 leeway=vec2(dot(p.xz,vec2(.961,.278)),dot(p.xz,vec2(-.278,.961)));
    vec2 drift=leeway+vec2(.08,1.51)*time;
    vec2 flow=leeway.yx*vec2(-1.,1.)+vec2(-.82,-.27)*time;
    float banks=sampleMap(drift*vec2(.073,.093),9).r-.304;
    float rip=sampleMap(flow*vec2(.071,.066),5).r-.611;
    vec2 curlUV=vec2(drift.x+1.47*rip,drift.y+2.76*banks);
    float spume=sampleMap(curlUV*vec2(.149,.12),5).r;
    float flecks=sampleMap(curlUV*vec2(.51,.365),9).r-.302;
    vec2 grainN=sampleMap((leeway+vec2(.12,.97)*time)*vec2(.087,.169),7).xy-vec2(.499);
    if(fine>.5){
      grainN=grainN+sampleMap(flow*vec2(.297,.223),8).xy-vec2(.499);
    }
    // Wind ripples ride across the long-wave normal at four wavelengths.
    // Small coherent rotations of the phase field break up parallel lines.
    float beam=sin(dot(leeway,vec2(1.98,.64))-.83*time+2.17*rip);
    float eddy=cos(dot(leeway,vec2(-1.47,1.95))+1.241*time+3.2*banks);
    vec4 capillary=sin(leeway.x*vec4(.721,-3.763,4.291,6.805)
                     +leeway.y*vec4(5.14,6.39,9.83,-13.712)
                     +time*vec4(7.145,8.526,10.254,-12.25)
                     +beam*vec4(1.82,-2.89,.87,2.455)+eddy*vec4(-.41,1.72,-2.7,1.292));
    float chop=capillary.x;
    float crosswind=capillary.y;
    vec2 ripples=vec2(dot(capillary,vec4(.019,-.052,.038,-.047)),
                      dot(capillary,vec4(.105,.064,.076,.054)))+grainN*1.96;
    float edgeDist=max(.0,uv.y);
    float rolling=uv.x;
    float height=p.y+.92;
    float cellular=clamp((spume-.55)*3.87+banks*4.2+rip*.56+flecks*7.72,.0,1.);
    float push=smoothstep(-.24,.44,height+.072*chop+.26*rip);
    float frothLine=rolling+(.61-spume)*.32+rip*.49+banks*1.52+flecks*.974;
    float ridge=1.-smoothstep(.029,.296,abs(dot(N.xz,vec2(.278,-.961))+.023+ripples.y*.35));
    float crest=smoothstep(.186,.358,frothLine);
    float streaks=smoothstep(.16,.51,frothLine+chop*.042+crosswind*.061+height*.076);
    float white=crest*(.069+.92*cellular)*(.31+.89*ridge)+streaks*(.049+.46*cellular);
    // A surge pushes a ragged apron of foam up the wall. The receding
    // scalloped waterline is disturbed independently by reflected chop.
    float noiseRim=banks*2.81+rip*.74+chop*.053+crosswind*.029;
    float span=.13+push*.78+noiseRim;
    float lapping=exp(-abs(edgeDist-span)*6.5)*(.28+.71*push);
    float impact=1.-smoothstep(.014,max(.18,.55+1.55*span),edgeDist);
    float backwash=exp(-edgeDist*5.)*(.43+.55*push)+impact*(.11+.59*push);
    white=white+(backwash+lapping)*(.132+1.02*cellular);
    // The vessel is moving toward the west. A narrow V-shaped wake widens
    // downstream, with foam breaking on the moored hull even when idle.
    vec2 hull=p.xz-launch;
    float aft=hull.x*(1.-2.*step(0.,u[9].z));
    float side=abs(hull.y);
    float bow=smoothstep(-14.3,-4.2,aft);
    float turbulent=side+noiseRim*1.64;
    float spread=abs(turbulent-(1.78+bow*1.68+.187*(aft+13.)));
    float spray=(1.-smoothstep(.11,.52+.045*max(0.,aft+12.),spread))*smoothstep(-14.2,-9.3,aft)*(1.-smoothstep(3.,38.,aft));
    float trail=(1.-smoothstep(2.28,4.02+.092*max(0.,aft),turbulent))*smoothstep(12.1,14.5,aft)*(1.-smoothstep(13.5,51.,aft));
    float bowWash=1.-smoothstep(.14,1.53,abs(turbulent-3.39));
    float froth=(spray*.76+trail*.78)*abs(u[9].z)+bowWash*(1.-smoothstep(8.4,12.63,abs(hull.x)))*.57;
    white=clamp(white+froth*(.38+.71*cellular),0.,1.);
    N=normalize(N+vec3(ripples.x,0.,ripples.y)*(.89+white*.59));
    vec3 viewRay=reflect(-V,N);
    float fresnel=pow(1.-clamp(dot(N,V),0.,1.),3.31);
    float horizon=1.-smoothstep(.04,.68,viewRay.y);
    float glimmer=max(.0,dot(viewRay,vec3(-.548,.437,-.714)));
    float shine=.043*pow(glimmer,24.)+.29*pow(glimmer,148.)+.71*pow(glimmer,569.);
    float litSlope=smoothstep(-.82,.89,height-N.z*.35);
    vec3 bodyColor=mix(vec3(.0019,.012,.024),vec3(.008,.056,.076),litSlope);
    vec3 scattered=vec3(.015,.092,.092)*rolling*push;
    vec3 sky=mix(vec3(.012,.036,.079),vec3(.123,.224,.29),horizon);
    vec3 brokenLight=sky*(.053+fresnel*.52)+vec3(.31,.58,.83)*shine;
    if(fine>.5){
      vec2 offset=vec2(dot(N.xz,vec2(.9266,-.376)),dot(N.xz,vec2(.376,.9266)));
      vec2 point=pixel/u[7].xy+(offset*vec2(.097,.19)+vec2(0.,p.y*.065))*mirrorSigns();
      vec3 quay=readMirror(point);
      brokenLight=brokenLight+quay*quay*(.185+.57*fresnel);
    }
    float wavering=hull.x+noiseRim*1.92+sin(hull.y*5.71+chop*2.7)*.26;
    float deckGlow=(1.-smoothstep(2.,12.,side))*(.16+rolling+cellular*.51);
    brokenLight=brokenLight+vec3(.23,.127,.03)*deckGlow*(1.-smoothstep(.0,1.47,abs(wavering+4.96)));
    brokenLight=brokenLight+vec3(.054,.136,.19)*deckGlow*(1.-smoothstep(.02,1.83,abs(wavering+.76)));
    brokenLight=brokenLight+vec3(.16,.021,.008)*deckGlow*(1.-smoothstep(.02,1.61,abs(wavering+8.74)));
    ink=mix(bodyColor,vec3(.258,.387,.404),white);
    emissive=mix(scattered+brokenLight,vec3(.211,.293,.319),white);
    spec=mix(.49,.25,white);
    rough=mix(.151,.51,white);
    brine=1.-white*.83;
`

