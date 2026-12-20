import {fuelLight} from './fuel'
// A separate additive draw pass reads the Blender Billow card in local XZ.
// The centreline follows the 3D bore, with depth tests against the street.
// These effects never modify collision data, shadow maps or scene depth.
export const Burst = {
  streak:0, muzzle:1, strike:2, tip:3, warning:4, blast:5, shock:6, fuse:7, spark:8, ember:9,
} as const

// Share the optical profile between WGSL and GLSL. The main scene buffer is
// already tone-mapped, so compress radiance only at this pass's output.
const radiance=`
  float age=max(0.,burst.x);
  float strength=burst.y;
  float seed=burst.z;
  float role=burst.w;
  vec3 col=vec3(0.);
  float pixelWidth=fwidth(q.x*extent.x);
  if(role<.5) {
    float x=q.x*extent.x;
    float s=q.y+.5;
    float d=s*extent.y;
    float k=smoothstep(0.,max(.002,min(extent.y*.32,1.35)),d+.16)*(1.-smoothstep(.92,1.,s));
    float line=(1.-smoothstep(.019,.041,age))*k;
    // Preserve a subpixel core on phones and at reduced internal resolution.
    float coreWidth=clamp(pixelWidth*27.,1.,2.44);
    float kern=abs(x)/(max(.31,k)*coreWidth);
    float core=1.-smoothstep(.008,.036,kern);
    float halo=exp(-abs(x)*19.6)+.16*exp(-abs(x)*5.8);
    // The desktop HDR bloom has a long amber shoulder. Reconstruct its
    // low-frequency part before the small WebGL/WebGPU lens filter.
    // Pellet cores remain distinct even where all eight wakes overlap.
    float air=exp(-3.1*x*x)*(1.-smoothstep(.47,.817,abs(x)))*mix(.16,1.,smoothstep(.38,.62,strength));
    float amber=mix(.267,.534,smoothstep(.09,.46,abs(x)));
    col=(vec3(6.03,3.04,1.31)*core+vec3(1.92,.451,.171)*halo+vec3(amber,.19,.059)*air)*line;
    float gas=smoothstep(.015,.047,age)*(1.-smoothstep(.051,.16,age));
    float swirl=d*2.38+seed*31.-age*7.;
    float billow=fireNoise(swirl)+.48*fireNoise(swirl*3.51)-.74;
    float drift=(age+.044)*(.78*billow+.66*s);
    float r=abs(x-drift)/(.026+age*.33+billow*.024);
    float ribbon=(.63+billow*.68)*exp(-1.7*r*r)+.26*exp(-.15*r*r);
    col=col+mix(vec3(.48,.4,.35),vec3(.18,.18,.19),s)*gas*ribbon*k*1.64;
  }else if(role<1.5){
    vec2 v=vec2(q.x*2.52,q.y*2.52-.025);
    float radius=length(v);
    float t=atan2(v.y,v.x+.00001)+seed;
    float spokes=pow(abs(cos(t*3.+.14*sin(t*5.))),17.);
    float jet=length(vec2(v.x*1.84,v.y-.053));
    float taper=1.-smoothstep(.013,.083,age);
    float foggy=smoothstep(.12,.47,radius)*exp(-radius*.79);
    col=(vec3(7.78,4.27,1.89)*exp(-jet*28.)+vec3(.79,.27,.037)*exp(-radius*11.)
      +vec3(2.2,1.28,.47)*spokes*exp(-radius*12.)+vec3(.093,.054,.012)*exp(-radius*2.13)
      +vec3(.23,.106,.021)*foggy)*(1.-smoothstep(.69,1.225,radius))*taper;
  }else if(role<2.5){
    float radius=length(q);
    float t=atan2(q.y,q.x+.00001)+seed;
    float flare=pow(abs(sin(t*4.+seed)),29.);
    col=(vec3(4.4,2.2,.49)*exp(-radius*22.)+vec3(1.15,.28,.064)*(.29+flare)*exp(-radius*7.))
      *(1.-smoothstep(.26,.49,radius))*(1.-smoothstep(.006,.075,age));
  }else if(role<3.5){
    float d=length(vec2(q.x*6.2,q.y-.15));
    col=(vec3(9.,4.9,1.71)*exp(-d*d*21.)+vec3(1.24,.31,.076)*exp(-4.5*d))
      *(1.-smoothstep(.25,.49,abs(q.y)));
  }else if(role<4.5){
    // The paired engraved dials are a real mesh, visibly interrupted by cover.
    col=tint*tint*(2.02+.39*sin(u[4].w*13.))*.92;
  }else if(role<5.5||role>7.5){
    col=fuel_light(q,role,age,seed);
  }else if(role<6.5){
    float r=length(q);
    float t=atan2(q.y,q.x+.00001);
    float v=abs(r-.43-.013*sin(t*9.+seed)-.006*sin(t*19.+age));
    col=vec3(.65,.49,.32)
      *(.5*exp(-v*21.)+exp(-v*86.))*(1.-smoothstep(.462,.5,r));
  }else{
    float r=length(q);
    col=vec3(3.8,.58,.073)*exp(-r*11.)*(1.-smoothstep(.17,.49,r));
  }
  vec3 exposed=vec3(1.)-exp(-col*strength*vec3(.52,.49,.46));
  return vec4(exposed,0.);
`

export function fireShaders(vecs:number){
  const wg=`
${fuelLight.wg}
struct FirePoint{
  @builtin(position) clip:vec4f,
  @location(0) local:vec2f,
  @location(1) @interpolate(flat) dimensions:vec2f,
  @location(2) @interpolate(flat) options:vec4f,
  @location(3) ink:vec3f,
}
@vertex fn fireVertex(input:Vertex)->FirePoint{
  let pos=mat4x4f(input.a,input.b,input.c,input.d)*vec4f(input.position,1.);
  var h=mat4x4f(u[0],u[1],u[2],u[3])*pos;
  h.z=(h.z+h.w)*.5;
  return FirePoint(h,input.position.xz,vec2f(length(input.a.xyz),length(input.c.xyz)),input.opt,input.color.xyz);
}
fn fireKey(n:f32)->f32{return fract(sin(n*73.147+47.61)*2473.19);}
fn fireNoise(x:f32)->f32{
  let n=floor(x);
  return mix(fireKey(n),fireKey(n+1.),smoothstep(0.,1.,fract(x)));
}
@fragment fn fireFragment(input:FirePoint)->@location(0) vec4f{
  let q=input.local;
  let extent=input.dimensions;
  let burst=input.options;
  let tint=input.ink;
  ${radiance.replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=').replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f')}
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
layout(location=8) in vec4 options;
out vec2 q;
flat out vec2 extent;
flat out vec4 burst;
out vec3 tint;
void main(){
  vec4 position3D=mat4(a,b,c,d)*vec4(position,1.);
  gl_Position=mat4(u[0],u[1],u[2],u[3])*position3D;
  q=position.xz;
  extent=vec2(length(a.xyz),length(c.xyz));
  burst=options;
  tint=color.xyz;
}`
  const frag=head+`
in vec2 q;
flat in vec2 extent;
flat in vec4 burst;
in vec3 tint;
out vec4 outColor;
float fireKey(float n){return fract(sin(n*73.147+47.61)*2473.19);}
float fireNoise(float x){
  float n=floor(x);
  return mix(fireKey(n),fireKey(n+1.),smoothstep(0.,1.,fract(x)));
}
${fuelLight.gl}
vec4 energy(){
  ${radiance.replaceAll('atan2(', 'atan(')}
}
void main(){outColor=energy();}
`
  return {wg,vert,frag}
}
