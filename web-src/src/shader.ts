import { waterShaders,stormSurface,swellWG,swellGL } from './water'
import { fireShaders } from './ballistics'
import { fuelCloud } from './fuel'
// This small shared shading vocabulary compiles to WGSL and GLSL ES 3.00.
// Both backends use exactly the same linear-light colour ramps, material IDs and light list.
const body=`
  if(opt.x== -13.){return vec4(.14,.2,.29,1.);}
  vec3 p = pos;
  vec3 N = normalize(nor);
  vec3 V = normalize(u[4].xyz-p);
  vec3 ink = pow(max(tint.rgb,vec3(0.001)),vec3(2.2));
  vec3 emissive = vec3(0.0);
  vec2 fieldUV = (p.xz+vec2(208.0,165.0)) / 416.0;
  vec3 grain = maskAt(fieldUV);
  float occ=1.0;
  float spec=0.15;
  float rough=0.73;
  float alpha=1.0;
  float time=u[4].w;
  float dist=length(u[4].xyz-p);
  float brine=0.0;
  float gloss=0.0;
  float fine=u[7].z;
  if(opt.x>0.5 && p.y>1.02 && u[6].z<0.5) {
    vec2 relative=p.xz-u[5].xz;
    float depth=dot(relative,u[6].xy);
    float side=abs(dot(relative,vec2(-u[6].y,u[6].x)));
    float amount=smoothstep(-0.11,0.46,depth)*smoothstep(1.02,1.28,p.y);
    if(opt.x>1.5){
      amount=amount*(1.0-smoothstep(0.92,1.26,length(vec2(side,depth-p.y+1.08))));
    }else{
      amount=amount*(1.0-smoothstep(2.7,3.32,depth-p.y*1.01))*(1.0-smoothstep(5.3,6.1,side));
    }
    if(amount>0.001 && fract(52.982*fract(dot(floor(pixel),vec2(0.06711056,0.00583715))))<amount){discard;}
  }
  if(matId==@Shade){
    return vec4(0.008,0.016,0.024,(1.0-smoothstep(0.055,0.50,length(local.xz)*0.66))*0.69);
  }
  if(matId==@Rain){return vec4(0.69,0.81,0.86,0.29);}
  if(matId==@Ripple){return vec4(0.64,0.75,0.83,0.26);}
  if(matId==@Sprite){
    if(opt.y>5.5){
      vec4 plume=fuel_cloud(local.xz,opt.y,opt.z,-opt.x);
      // This buffer is already display-referred. Leave headroom for the lens
      // halo and the additive particles drawn above the opaque fuel.
      vec3 tone=pow(vec3(1.)-exp(-plume.rgb*vec3(.81,.66,.74)),vec3(.56));
      float baseFade=mix(smoothstep(.10,.58,p.y),1.,step(7.5,opt.y));
      vec3 grade=mix(vec3(.81,.72,.77),vec3(1.),step(7.5,opt.y));
      return vec4(tone*grade,plume.a*baseFade);
    }
    float a=sampleMap(local.xz*0.55+p.xz*0.09-vec2(0.031,0.067)*time,9).r;
    float b=sampleMap(local.xz*0.97+vec2(0.013,0.076)*time,9).r;
    if(opt.y>4.5){
      float life=opt.z;
      float burst=smoothstep(0.,.134,life)*(1.-smoothstep(.284,.93,life));
      float density=clamp((a-.298)*7.4+(b-.302)*6.7+.13,0.,1.);
      vec2 q=vec2(local.x+.098*local.z,local.z*1.72);
      float fan=1.-smoothstep(.014,.494,length(q));
      vec2 uvSalt=local.xz*vec2(.236,.128)+p.xz*.047+vec2(.05,-.036)*life;
      float drops=sampleMap(uvSalt,5).r;
      float fleck=smoothstep(.719,.895,drops)*density;
      return vec4(vec3(.671,.805,.877),burst*fan*(.029+.335*density+.59*fleck));
    }
    float f=clamp(0.36+(a-0.24)*3.17+(b-0.24)*1.95,0.04,0.89);
    vec3 col=vec3(0.51,0.56,0.61);
    if(opt.y>0.5){col=mix(vec3(0.91,0.48,0.168),vec3(0.15,0.16,0.17),smoothstep(1.2,3.7,p.y));}
    if(opt.y>1.5){col=vec3(0.95,0.19,0.05);}
    if(opt.y>2.5){col=vec3(0.087,0.081,0.079); f=f*opt.z;}
    if(opt.y>3.5){col=vec3(0.57,0.49,0.4);}
    return vec4(col,(1.0-smoothstep(0.01,0.48,length(local.xz)))*f*0.82);
  }
  if(matId==@Flame) {
    vec2 flameUV=vec2(local.x+local.z*0.49,local.y);
    float phase=sampleMap(flameUV*vec2(0.43,0.27)-vec2(0.15,0.68)*time,9).r;
    float heat=sampleMap(flameUV*vec2(0.182,0.195)-vec2(-0.075,0.388)*time,9).r;
    float intensity=clamp(1.02-0.54*local.y+2.39*(heat-0.25)+1.66*(phase-0.25)-0.49*length(local.xz),0.0,1.0);
    float veil=0.81*smoothstep(0.18,0.72,intensity)*(1.0-smoothstep(1.04,1.77,local.y));
    vec3 flare=mix(vec3(.72,.14,.01),vec3(.967,.53,.097),smoothstep(.1,.69,intensity));
    return vec4(mix(flare,vec3(1.,.825,.438),smoothstep(.64,.99,intensity)),veil*.62);
  }
  float texId=-1.0;
  @LAYERS
  if(matId==@Tarmac || matId==@Stripe){
    vec2 ground=p.xz*vec2(1.0,-1.0);
    vec2 q=ground*0.193;
    vec2 q2=vec2(ground.x*0.952-ground.y*0.305,ground.y*0.952+ground.x*0.305)*0.106;
    vec3 tile=sampleMap(q,1);
    vec3 stones=sampleMap(q2,0);
    float largeTone=sampleMap(ground*0.0455+vec2(0.51,0.09),2).r;
    float fleck=sampleMap(q*1.67,5).r;
    float cracks=sampleMap(q2,6).r;
    float grit=sampleMap(q2*0.76,5).r;
    float broken=smoothstep(0.32,0.43,1.0-cracks+0.26*(grain.b-0.44));
    float sand=smoothstep(0.28,0.79,grain.b*0.97+0.37*(fleck-0.51)+0.36*(grit-0.55));
    float height=grain.g+(grit-0.60)*0.37+(fleck-0.57)*0.13+(cracks-0.58)*0.15;
    float wet=smoothstep(0.505,0.645,height);
    float pool=smoothstep(0.60,0.681,height);
    float damp=smoothstep(0.12,0.68,height);
    vec3 base=mix(vec3(dot(tile,vec3(0.3,0.59,0.11))),tile,0.26);
    base=mix(base,stones,0.52);
    base=base*base*vec3(1.06,1.13,1.21)*clamp(largeTone*2.49,0.46,1.38)*clamp(1.06+(fleck-0.584)*1.68,0.36,1.82);
    vec3 split=sampleMap(q2,4);
    vec3 dust=sampleMap(ground*0.29,3);
    base=mix(base,mix(split,split.rrr,0.52)*split.rrr*0.81,broken*0.89);
    base=mix(base,dust*dust*0.65,sand*0.82)*mix(1.0,0.53,damp)*mix(1.0,0.57,pool);
    if(matId==@Stripe) {
      float wear=1.12-(fleck*0.53+grit*0.29+cracks*0.25)+grain.b*0.31+0.19*broken;
      float patch=1.0-smoothstep(0.52,0.63,wear);
      if(patch<0.06){discard;}
      base=mix(base,ink*mix(0.51,0.96,fleck)*(1.0-0.34*damp-0.21*pool),patch*0.82);
    }
    if(fine>0.5){
      float aggregate=fract(52.982*fract(dot(floor(ground*47.0),vec2(0.06711056,0.00583715))));
      base=base*(1.0+(aggregate-0.5)*0.36*(1.0-pool));
    }
    ink=base;
    occ=grain.r;
    vec2 bump=sampleMap(q2,7).xy-vec2(0.5);
    if(fine>0.5){bump=bump+sampleMap(q,8).xy-vec2(0.5);}
    float shine=sampleMap(ground*vec2(0.38,1.62),5).r-0.59;
    vec2 swash=vec2(0.054,0.168)*shine;
    if(fine>0.5 && wet>0.1){
      vec2 cell=p.xz*1.7;
      vec3 seed=fract(floor(cell.xyx)*vec3(0.1031,0.103,0.0973));
      seed=seed+vec3(dot(seed,seed.yzx+vec3(33.33)));
      seed=fract((seed.xxy+seed.yzz)*seed.zyx);
      vec2 radial=fract(cell)-vec2(0.25)-seed.xy*0.5;
      float life=fract(time*0.88+seed.z);
      float wave=length(radial)-life*0.58;
      float ring=sin(wave*137.0)*(1.0-smoothstep(0.012,0.054,abs(wave)));
      swash=swash+0.059*ring*normalize(radial+vec2(0.0001))*smoothstep(0.0,0.047,life)*(1.0-smoothstep(0.06,0.5,life));
    }
    bump=mix(bump*1.79,swash,pool*0.968);
    N=normalize(N+vec3(bump.x,0.0,-bump.y));
    rough=clamp(mix(0.69+(fleck-0.59)*0.6-0.28*damp+0.09*sand,0.185+shine*0.17,wet),0.14,0.88);
    spec=0.21+wet*0.13;
    gloss=mix(wet,pool,0.72);
    brine=clamp(0.65*wet+0.28*damp,0.0,1.0);
  }else if(texId>=0.0) {
    vec3 color=sampleMap(uv,int(texId));
    float gain=1.18;
    if(texId==9.0 || texId==14.0 || texId==15.0 || texId==12.0){gain=2.32;}
    if(texId==18.0 || texId==19.0 || texId==21.0 || texId==4.0){gain=1.62;}
    ink=ink*color*color*gain;
    float stain=sampleMap(p.xz*0.058,9).r*0.59+sampleMap(p.xz*0.219,9).r*0.41;
    if(N.y>0.6){
      float pool=smoothstep(0.258,0.326,stain+0.089*(grain.g-0.5));
      ink=ink*mix(1.23,0.59,pool)*clamp(3.53*stain,0.57,1.25);
      vec2 norm=sampleMap(uv*1.2,24).rg-vec2(0.5);
      N=normalize(N+vec3(norm.x,0.0,norm.y)*mix(1.32,0.19,pool));
      spec=0.28;
      rough=mix(0.49,0.21,pool);
      if(p.y<0.15){occ=grain.r;gloss=pool*0.58;brine=pool*0.69;}
    }else{
      ink=ink*(1.0-0.41*(1.0-smoothstep(0.3,3.46,p.y)));
    }
  }else if(matId==@Pixel || matId==@RedInk || matId==@AcidInk){
    // Preserve the pitted, vertically stained ink of the tracked opening sign.
    float oxide=sampleMap(local.xy*vec2(.69,1.18),9).r;
    float chip=sampleMap(local.xy*vec2(1.97,3.07),9).r;
    float drag=sampleMap(local.xy*vec2(1.,.074),9).r;
    float grainInk=clamp(oxide*2.+chip*1.24+drag-.085,.21,1.36);
    spec=.007;
    rough=.48+oxide*.78;
    if(matId==@Pixel){
      ink=ink*clamp(grainInk,.6,1.2);
      emissive=ink*.188;
    }else{
      if(chip+oxide*.56<.243 || (drag<.185 && chip<.175)){discard;}
      ink=ink*grainInk*mix(.52,1.,smoothstep(.11,.29,drag))*.67;
      if(matId==@RedInk){
        ink=ink*mix(vec3(.74,.17,.31),vec3(1.53,1.,1.),smoothstep(4.61,5.78,local.y));
        emissive=ink*.16;
      }else{emissive=ink*.64;}
    }
  }else if(matId==@Glass || matId==@Standing){
    float edge=pow(1.0-clamp(dot(N,V),0.0,1.0),2.9);
    vec3 bounced=reflect(-V,N);
    ink=ink+vec3(0.047,0.095,0.136)*(smoothstep(-0.06,0.69,bounced.y)*0.61+edge);
    emissive=ink*0.17;
    rough=0.23;
    spec=0.33;
    if(matId==@Standing){
      gloss=1.0;
      brine=1.0;
      ink=ink*0.27;
      vec2 shift=sampleMap(p.xz*vec2(0.25,0.68)+vec2(0.042,0.13)*time,24).rg-vec2(0.5);
      N=normalize(N+vec3(shift.x,0.0,shift.y)*0.32);
    }
  }else if(matId==@Steel || matId==@Car || matId==@Armour || matId==@Gold || matId==@Fabric){
    float dirt=sampleMap((local.xy+local.z*vec2(0.73,0.89))*1.24,9).r;
    ink=ink*clamp(0.34+dirt*2.73,0.48,1.45);
    rough=0.32+dirt*0.25;
    spec=0.24;
    if(matId==@Fabric){
      ink=ink+vec3(0.032,0.049,0.061)*pow(1.0-clamp(dot(N,V),0.0,1.0),2.0);
      rough=0.81;
      spec=0.11;
    }
  }else if(matId==@Sea && local.y<-.89 && p.z>146.){
    ${stormSurface}
  }else if(matId==@Sea){
    // The civic square's fountain shares this material, but has no tide.
    vec2 uvSea=p.xz*vec2(0.063,0.214);
    float waveA=sampleMap(uvSea+vec2(time*0.035,-time*0.073),9).r;
    float waveB=sampleMap(uvSea*1.83+vec2(-time*0.052,time*0.14),9).r;
    float rip=sampleMap(uvSea*vec2(3.53,5.7)+vec2(-time*0.078,-time*0.228),9).r;
    float waves=waveA*0.936+waveB*0.651+rip*0.66-0.557;
    vec2 swell=vec2(waveA-waveB,waves*1.57);
    float swellA=sin(p.z*8.3+time*2.36+waveA*11.0+waveB*5.3+sin(p.x*0.995+p.z*1.1)*1.9);
    float swellB=sin(p.z*15.0-p.x*1.65-time*2.16+rip*8.0+sin(p.x*3.13-p.z*2.6)*1.8);
    float line=(swellA+swellB)*0.029+0.067;
    float crests=smoothstep(0.023,0.316,waves+line-0.096);
    float glimmer=smoothstep(0.278,0.568,waves+line);
    vec3 sea=vec3(0.007,0.022,0.033)*(1.0+waves*1.14);
    vec3 foam=vec3(0.028,0.049,0.067)*crests+vec3(0.125,0.221,0.282)*glimmer;
    ink=sea;
    emissive=foam*0.63+sea*0.24;
    N=normalize(N+vec3(swell.x*0.35,0.0,swell.y*0.39));
    rough=0.24;
    spec=0.33;
  }else if(matId==@Blood){
    float blood=sampleMap(p.xz*0.77,9).r;
    if(blood<0.138){discard;}
    ink=ink*clamp(blood*3.37,0.36,1.05);
    rough=0.49;
  }else if(matId==@RubberMark){
    if(sampleMap(p.xz*0.97,9).r<0.224){discard;}
  }
  if(matId==@Weak){emissive=ink*0.88;}
  if(matId==@Crystal || matId==@Glow || matId==@Spark){emissive=ink*3.54;}
  if(matId==@Beacon){
    ink=mix(vec3(0.94,0.068,0.025),vec3(0.076,1.0,0.59),u[5].w);
    emissive=ink*(1.33+0.62*cos(time*4.0));
  }
  if(matId==@SirenBlue || matId==@SirenRed){
    float signVal=1.0;
    if(matId==@SirenBlue){signVal=-1.0;}
    emissive=ink*(0.19+5.7*smoothstep(0.11,0.3,signVal*sin(time*10.0)));
  }
  if(opt.x>-.5 && opt.x<0.5){emissive=emissive+vec3(0.91,0.21,0.06)*opt.z;}
  if(opt.y<-.5){
    // The gear remains sealed until the guardian falls.
    ink=vec3(.54,.024,.006);
    emissive=vec3(1.,.043,.01)*(.33+.113*sin(time*6.));
    if(matId==@Glow){emissive=emissive*3.51;}
  }
  vec3 sun=normalize(vec3(-0.5,0.82,-0.46));
  float shadow=shadowAt(p,N);
  vec3 flux=vec3(0.127,0.185,0.255)+max(0.0,dot(N,sun))*vec3(0.197,0.249,0.334)*shadow;
  vec3 glints=vec3(0.0);
  float tightness=mix(193.0,5.6,sqrt(rough));
  vec3 bounce=vec3(0.0);
  vec3 scatter=vec3(0.0);
  for(LIGHT_LOOP) {
    vec4 lp=u[16+i*2];
    if(lp.w<=0.0){break;}
    vec3 ray=lp.xyz-p;
    float r2=dot(ray,ray);
    vec4 light=u[17+i*2];
    float quick=1.;
    if(i>1 && float(i)<u[6].w){quick=.34;}
    if(fine>0.5 && (i>1 || u[6].z>0.5)){
      // Integrate single-scattering near the lamp only along the unobstructed ray.
      float travel=dot(ray,V);
      float radial2=max(0.0,r2-travel*travel);
      if(travel>-1.08 && travel<dist && radial2<11.6){
        float dust=smoothstep(-0.92,0.52,travel)*(1.0-smoothstep(4.0,11.6,radial2));
        float halo=0.00091/(0.054+radial2)+0.00039/(0.68+radial2);
        if(lp.w<6.0){halo=halo*0.73;}
        scatter=scatter+light.rgb*(light.w*dust*halo)*mix(.54,1.,quick);
      }
    }
    if(r2<lp.w*lp.w) {
      float d=sqrt(r2+0.0001);
      vec3 L=ray/d;
      float fall=1.0-d/lp.w;
      float magnitude=light.w*fall*fall/(1.5+d);
      float spot=1.0;
      if(i==0 && u[6].z<0.5){spot=smoothstep(0.882,0.999,dot(-L,u[8].xyz));}
      vec3 radiance=light.rgb*magnitude*spot;
      float diff=max(0.0,dot(N,L));
      flux=flux+radiance*diff;
      vec3 halfdir=normalize(L+V);
      float highlight=pow(max(0.0,dot(N,halfdir)),tightness);
      float clearcoat=0.17+brine*0.52;
      glints=glints+radiance*spec*highlight*(clearcoat+0.87*(1.0-rough))*(1.0-rough)*quick;
      if(brine>0.01 && i>1){
        // Broken elongated reflections under nearby coloured light sources.
        float streak=dot(N,halfdir);
        float tail=pow(max(0.0,streak),23.0)*pow(max(0.0,streak),24.0*abs(halfdir.x)+9.0);
        bounce=bounce+radiance*brine*0.134*tail*quick;
      }
    }
  }
  vec3 litColor=(ink*flux+glints+bounce)*occ+emissive;
  if(gloss>0.02){
    vec3 reflected=vec3(0.054,0.099,0.159);
    if(fine>0.5){
      vec2 axis=vec2(dot(N.xz,vec2(0.9266,-0.376)),dot(N.xz,vec2(0.376,0.9266)));
      vec2 coord=pixel/u[7].xy+axis*vec2(0.086,0.178)*mirrorSigns();
      vec2 blur=vec2(0.00018,0.00069)*mix(4.7,1.19,gloss);
      reflected=readMirror(coord)*0.55+(readMirror(coord+blur)+readMirror(coord-blur))*0.225;
    }
    float fresnel=pow(1.0-clamp(dot(N,V),0.0,1.0),2.2);
    float strength=clamp(gloss*(0.225+0.54*fresnel),0.0,0.81);
    litColor=mix(litColor,reflected*occ+glints+bounce,strength);
  }
  float fog=1.0-exp(-max(0.0,dist-12.0)*0.0102);
  litColor=mix(litColor,vec3(0.032,0.049,0.069),fog);
  litColor=litColor+scatter;
  vec3 mapped=litColor/(litColor+vec3(0.68));
  return vec4(pow(max(mapped,vec3(0.0)),vec3(0.495)),alpha);
`


const mapIndices:Record<string,number>={Paver:10,Masonry:11,Brick:12,Cast:13,Grime:9,Cobbles:14,Shutter:15,Ivory:16,Soil:17,Fracture:18,Debris:3,Corrode:19,Stained:21,Rubble:20,AsphaltPatch:4,Damaged:23,Plate:22,Worn:25}
function shadeSource(materials:string[],wg:boolean){
  const lookup=(key:string)=>{const i=materials.indexOf(key);if(i<0)throw new Error('缺少表面 '+key);return i}
  const layers=Object.entries(mapIndices).map(([key,index])=>'if(matId=='+lookup(key)+'){texId='+index+'.0;}').join('\n  ')
  let source=body.replace('@LAYERS',layers).replace(/@([a-zA-Z0-9]+)/g,(_v,k)=>String(lookup(k))).replaceAll('patch','coverage')
  source=source.replace('LIGHT_LOOP',wg?'var i:i32=0; i<14; i=i+1':'int i=0;i<14;++i')
  if(wg)source=source.replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=').replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f').replace(/\bint\(/g,'i32(')
  return source
}
export const FRAME_VEC4=52
export const FRAME_SIZE=FRAME_VEC4*4
export function sources(materials:string[]){
  const sea=materials.indexOf('Sea')
  const functions=`
    vec3 bent=position;
    if(material==${materials.indexOf('Flame')}){
      float t=u[4].w*8.0+position.x*15.0+position.z*8.0;
      bent.y=position.y*(0.83+0.25*sin(t)+0.15*cos(t*0.71));
      bent.x=bent.x+bent.y*(0.17+0.08*sin(t*0.79));
      bent.z=bent.z+0.126*sin(t)*bent.y;
    }
  `
  const wgFunctions=functions.replace('vec3 bent','var bent:vec3f').replace('float t','var t:f32')
  const water=waterShaders(materials,FRAME_VEC4)
  const wg=`
diagnostic(off, derivative_uniformity);
@group(0) @binding(0) var<uniform> u: array<vec4f,${FRAME_VEC4}>;
@group(0) @binding(1) var linearSampler: sampler;
@group(0) @binding(2) var maps: texture_2d_array<f32>;
@group(0) @binding(3) var basin: texture_2d<f32>;
@group(0) @binding(4) var comparator: sampler_comparison;
@group(0) @binding(5) var shadows: texture_depth_2d;
@group(0) @binding(6) var mirrorMap: texture_2d<f32>;
fn mirrorSigns()->vec2f{return vec2f(1.,1.);}
fn readMirror(point:vec2f)->vec3f {
  return textureSampleLevel(mirrorMap,linearSampler,clamp(point,vec2f(.005),vec2f(.995)),0.).rgb;
}
struct Vertex {
  @location(0) position:vec3f,
  @location(1) normal:vec4f,
  @location(2) color:vec4f,
  @location(3) uv:vec2f,
  @location(4) a:vec4f, @location(5) b:vec4f, @location(6) c:vec4f, @location(7) d:vec4f,
  @location(8) opt:vec4f,
}
struct Fragment {
  @builtin(position) clip: vec4f,
  @location(0) local: vec3f,
  @location(1) world: vec3f,
  @location(2) norm: vec3f,
  @location(3) tint: vec4f,
  @location(4) uv: vec2f,
  @location(5) @interpolate(flat) mid: i32,
  @location(6) @interpolate(flat) opt:vec4f,
}
${swellWG}
@vertex fn depth(input:Vertex)->@builtin(position) vec4f{
  let pos=mat4x4f(input.a,input.b,input.c,input.d)*vec4f(input.position,1.);
  var h=mat4x4f(u[10],u[11],u[12],u[13])*pos;
  if(input.opt.x>.5 && pos.y>3.4 && u[6].z<.5 && dot(pos.xz-u[5].xz,u[6].xy)>1.){h.z=2.0;}
  if(i32(input.color.w*255.+.5)==${sea} && pos.y<0. && pos.z>147.){h.z=2.;}
  h.z=h.z*.5+.5;
  return h;
}
@vertex fn vertex(input: Vertex)->Fragment {
  var out:Fragment;
  let model=mat4x4f(input.a,input.b,input.c,input.d);
  let material=i32(input.color.w*255.+.5);
  let position=input.position;
  ${wgFunctions}
  var world=model*vec4f(bent,1.);
  out.norm=(model*vec4f(input.normal.xyz,0.)).xyz;
  out.uv=input.uv;
  if(material==${sea} && abs(world.y+u[5].y+.92)<.02 && world.z>=148. && world.z<=274. && abs(world.x)<=303.01){
    let wave=surge(world.xz,u[4].w);
    world=world+vec4f(wave.delta,0.);
    out.norm=wave.normal;
    out.uv=wave.contact;
  }
  var h=mat4x4f(u[0],u[1],u[2],u[3])*world;
  h.z=(h.z+h.w)*.5;
  if(input.opt.x== -13.){h.z=h.w;}
  out.clip=h;
  out.local=position;
  out.world=world.xyz;
  out.tint=input.color;
  out.mid=material;
  out.opt=input.opt;
  return out;
}
fn sampleMap(uv:vec2f,n:i32)->vec3f {return textureSample(maps,linearSampler,uv,n).rgb;}
fn maskAt(uv:vec2f)->vec3f {return textureSample(basin,linearSampler,clamp(uv,vec2f(.002),vec2f(.998))).rgb;}
fn shadowAt(p:vec3f,n:vec3f)->f32{
  if(u[7].z<.5){return 1.;}
  let clip=(mat4x4f(u[10],u[11],u[12],u[13])*vec4f(p+n*.034,1.)).xyz;
  if(max(abs(clip.x),abs(clip.y))>.996){return 1.;}
  return .18+.82*textureSampleCompareLevel(shadows,comparator,clip.xy*vec2f(.5,-.5)+vec2f(.5),clip.z*.5+.4988);
}
${fuelCloud.wg}
@fragment fn fragment(input:Fragment)->@location(0) vec4f{
  let pos=input.world;
  let nor=input.norm;
  let tint=input.tint;
  let local=input.local;
  let opt=input.opt;
  let uv=input.uv;
  let matId=input.mid;
  let pixel=input.clip.xy;
  ${shadeSource(materials,true)}
}
`
  const common=`#version 300 es
precision highp float;
precision highp int;
uniform vec4 u[${FRAME_VEC4}];
`
  const inputs=`
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec4 color;
layout(location=3) in vec2 aUV;
layout(location=4) in vec4 a;
layout(location=5) in vec4 b;
layout(location=6) in vec4 c;
layout(location=7) in vec4 d;
layout(location=8) in vec4 options;
`
  const depth=common+inputs+`
void main(){
  vec4 world=mat4(a,b,c,d)*vec4(position,1.);
  gl_Position=mat4(u[10],u[11],u[12],u[13])*world;
  if(options.x>.5 && world.y>3.4 && u[6].z<.5 && dot(world.xz-u[5].xz,u[6].xy)>1.)gl_Position.z=2.;
  if(int(color.w*255.+.5)==${sea} && world.y<0. && world.z>147.)gl_Position.z=2.;
}
`
  const vertex=common+inputs+`
${swellGL}
out vec3 local, pos, nor;
out vec4 tint;
out vec2 uv;
flat out int matId;
flat out vec4 opt;
void main(){
  mat4 model=mat4(a,b,c,d);
  int material=int(color.a*255.+.5);
  ${functions}
  vec4 w=model*vec4(bent,1.);
  local=position;
  nor=(model*vec4(normal.xyz,0.)).xyz;
  tint=color;uv=aUV;matId=material;opt=options;
  if(material==${sea} && abs(w.y+u[5].y+.92)<.02 && w.z>=148. && w.z<=274. && abs(w.x)<=303.01){
    WavePoint wave=surge(w.xz,u[4].w);
    w.xyz+=wave.delta;
    nor=wave.normal;
    uv=wave.contact;
  }
  pos=w.xyz;
  gl_Position=mat4(u[0],u[1],u[2],u[3])*w;
  if(options.x== -13.)gl_Position.z=gl_Position.w;
}
`
  const fragment=common+`
in vec3 local, pos, nor;
in vec4 tint;
in vec2 uv;
flat in int matId;
flat in vec4 opt;
uniform highp sampler2DArray maps;
uniform highp sampler2D basin;
uniform highp sampler2DShadow shadows;
uniform highp sampler2D mirrorMap;
vec2 mirrorSigns(){return vec2(1.,-1.);}
vec3 readMirror(vec2 loc){return textureLod(mirrorMap,clamp(loc,vec2(.005),vec2(.995)),0.).rgb;}
out vec4 outColor;
${fuelCloud.gl}
vec3 sampleMap(vec2 coord,int layer){return texture(maps,vec3(coord,float(layer))).rgb;}
vec3 maskAt(vec2 coord){return texture(basin,clamp(coord,vec2(.002),vec2(.998))).rgb;}
float shadowAt(vec3 p,vec3 n){
  if(u[7].z<.5)return 1.;
  vec3 q=(mat4(u[10],u[11],u[12],u[13])*vec4(p+n*.034,1.)).xyz;
  if(max(abs(q.x),abs(q.y))>.996)return 1.;
  return .18+.82*texture(shadows,q*.5+vec3(.5,.5,.4988));
}
vec4 shade(){
  vec2 pixel=gl_FragCoord.xy;
  ${shadeSource(materials,false)}
}
void main(){outColor=shade();}
`
  const fire=fireShaders(FRAME_VEC4)
  return {wg:wg+water.wgShader+fire.wg,vertex,fragment,depth,water,fire}
}

