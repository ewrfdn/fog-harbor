// Ground contact, arc, sky, exposure and the airframe are all evaluated
// at the current camera. Vertices, the volume and the masonry use the
// desktop front equation in metres, including its slowdown at the quay.
import dust from '../../godot/shaders/dust_front.gdshaderinc' with {type:'text'}

export function wgsl(source:string){
  return source
    .replace(/^const float (\w+)=/gm,'const $1:f32=')
    .replace(/^(float|vec[234]) (\w+)\(([^)]*)\)\s*\{/gm,(_,type,name,params:string)=>
      'fn '+name+'('+params.replace(/(float|vec[234]|int) (\w+)/g,'$2:$1')+')->'+type+'{')
    .replace(/\b(vec[234]|float|int) (\w+)\s*=/g,'var $2:$1=')
    .replace(/\bfloat\b/g,'f32').replace(/\bint\b/g,'i32').replace(/\bvec([234])\b/g,'vec$1f')
    .replace(/\b(at|target|smooth|patch|active|filter|shared|external|cast|common|sample|pass|varying)\b/g,'fh_$1')
}
// Multi-component swizzle assignment is deliberately avoided for WGSL.
export const frontGL=dust.replace('shift.xz=at.xz','vec2 drift=at.xz')
 .replace('return shift;','return vec3(drift.x,shift.y,drift.y);')

export const shotVertex=frontGL+`
vec3 shotWorld(vec3 point,vec3 raw,vec4 opt){
  if(opt.x== -11.){
    float f=1.-raw.x;
    vec3 track=vec3(-198.*f,1.4+188.*f-42.*f*f,-78.*f);
    vec3 tangent=normalize(vec3(198.,-188.+84.*f,78.));
    vec3 side=normalize(cross(tangent,normalize(u[4].xyz-track)));
    float tail=max(0.,opt.y-raw.x);
    vec3 wind=side*(sin(raw.x*51.)+.52*cos(raw.x*81.)+.18*sin(raw.x*199.))*tail*3.;
    return track+side*raw.y*(31.+17.*tail)+wind;
  }
  if(opt.x== -10.){
    float ripple=sin(raw.x*47.+raw.z*19.)+.52*cos(raw.x*74.+raw.z*61.);
    return point*vec3(1.+ripple*.008,.98+ripple*.19,1.+ripple*.008);
  }
  if(u[14].x>1.5 && u[14].z>=0. && (opt.x>.5||opt.x== -3.) && point.z<181. && point.y>-.02){
    float reach=inside_dust(point.xz,u[14].z);
    if(reach>0.){
      float parcel=dust_parcel(point.xz);
      return point+wall_shift(point,collapse_amount(reach,parcel),parcel);
    }
  }
  return point;
}
`

export const flightObjects=`
  float shot=u[14].x;
  float blast=u[14].z;
  float filmTime=u[14].y;
  vec3 p=pos;
  vec3 N=normalize(nor);
  vec3 V=normalize(u[4].xyz-p);
  if(opt.x== -13.){
    vec3 v=-V;
    vec2 plane=v.xz/(max(.0,v.y)+.079);
    float haze=smoothstep(-.055,.07,v.y);
    float a=coverCloud(plane+filmTime*vec2(.017,.023));
    float rim=mix(.31,coverCloud(plane*1.65-filmTime*vec2(.026,.021)),haze);
    float cover=mix(.57,smoothstep(.178,.362,a*.68+rim*.31),haze);
    vec3 night=mix(vec3(.038,.072,.121),vec3(.005,.011,.031),smoothstep(-.03,.41,v.y));
    float moon=pow(max(.0,dot(v,normalize(vec3(-.58,.378,-.7)))),32.);
    night=night+vec3(.055,.114,.194)*moon;
    night=night*(.64+.79*cover)+vec3(.023,.034,.048)*pow(cover,1.6);
    if(blast>=0.){
      vec3 towards=normalize(vec3(0.,67.,0.)-u[4].xyz);
      float d=length(v-towards);
      float pulse=exp(-blast*3.2);
      float horizon=exp(-d*(4.6-1.26*smoothstep(0.,2.,blast)));
      night=night*(.79+.3*rim)+(vec3(.94,.199,.071)+vec3(.8,.6,.39)*pulse)
        *horizon*(.105+cover*.73+rim*rim*.68)*(1.12+pulse*4.);
    }
    return vec4(sqrt(night/(night+vec3(.91))),1.);
  }
  if(opt.x== -5.){
    float edge=pow(1.-abs(dot(N,V)),3.);
    vec3 ray=reflect(-V,N);
    float stripe=pow(max(0.,dot(ray,normalize(vec3(.05,.7,-.63)))),94.);
    vec3 sky=mix(vec3(.092,.172,.235),vec3(.39,.524,.668),smoothstep(-.14,.77,ray.y));
    return vec4(sky+vec3(stripe*.57),.266+.28*edge);
  }
  if(opt.x== -7.){return vec4(.372,.414,.446,opt.y);}
  if(opt.x== -11.){
    float travel=opt.y;
    vec2 arcUV=local.xy;
    float gap=travel-arcUV.x;
    if(gap<-.021){discard;}
    float span=clamp(gap,0.,1.);
    float smoke=sampleMap(arcUV*vec2(5.41,.63)-vec2(0.,travel*.231),9).r;
    float freckle=sampleMap(arcUV*vec2(17.,2.51)+vec2(0.,travel*.041),9).r;
    float r=abs(arcUV.y+(smoke-.29)*(.07+.61*span));
    float flame=exp(-54.*r)*exp(-span*10.)*smoothstep(-.009,.004,gap);
    float heat=exp(-22.*abs(arcUV.y))*exp(-span*6.1)*smoothstep(-.015,.007,gap);
    float star=length(vec2(arcUV.y,gap*7.13));
    vec3 burn=vec3(8.5,4.,1.2)*flame+vec3(3.5,.48,.07)*heat+vec3(3.71,.81,.151)*exp(-star*9.);
    float turbulent=clamp(smoke*2.76+freckle*1.78-.41,0.,1.);
    float gas=(1.-smoothstep(.006,.114+span*.267,r))*turbulent*smoothstep(.006,.11,gap);
    vec3 ash=mix(vec3(.28,.27,.24),vec3(.87,.31,.105),exp(-span*5.2))*gas;
    float a=(1.-smoothstep(.42,1.13,gap))*smoothstep(0.,.024,arcUV.x)*(1.-smoothstep(1.,1.54,travel));
    vec3 light=burn+ash;
    float amount=clamp(light.x*2.05+gas*.37,0.,1.);
    return vec4(sqrt(light/(light+vec3(.49)))+vec3(.115,.105,.09),a*amount);
  }
  if(opt.x== -10.){
    float q=sampleMap(p.xz*.024,9).r;
    float edge=sampleMap(p.xz*.071,9).r;
    float l=length(local.xz)+.092*(q-.27);
    float hot=exp(-abs(l-.934)*33.);
    vec3 flare=mix(vec3(.374,.349,.321),vec3(.96,.719,.53),hot);
    return vec4(flare*(q*.95+edge*.88+.18),.46*(1.-smoothstep(.954,1.,l))*(1.-smoothstep(1.44,3.05,blast))*smoothstep(.71,.93,l));
  }
  if(opt.x== -2.){return vec4(1.,.974,.751,1.);}
  if(opt.x== -9.){
    float glow=opt.y*smoothstep(.82,.993,opt.z);
    return vec4(tint.rgb*vec3(.35,.23,.16)+vec3(1.75,.536,.12)*glow,1.);
  }
  if(opt.x== -6.){
    vec2 floorUV=p.xz*.56;
    vec2 shift=sampleMap(floorUV*vec2(.41,.79)+vec2(.007,.023)*filmTime,24).rg-vec2(.5);
    float gravel=sampleMap(floorUV*1.4,9).r;
    float wet=smoothstep(.11,.34,gravel);
    vec2 coord=pixel/u[7].xy+shift*vec2(.019,.033)*mirrorSigns();
    vec2 bias=vec2(.0006,.001);
    vec3 mirrored=readMirror(coord)*.62+(readMirror(coord+bias)+readMirror(coord-bias))*.19;
    float base=sampleMap(floorUV,14).r;
    float pool=clamp(.89+wet*.09-gravel*.15,0.,1.);
    vec3 reflection=sqrt(max(mirrored,vec3(.0008)))*(.65+.26*wet);
    vec3 pavement=vec3(.036,.051,.069)*(.63+base+.36*gravel);
    return vec4(mix(pavement,reflection,pool),1.);
  }
`
export const cloudsGL=`
float coverCloud(vec2 uvp){
  return sampleMap(uvp*.012,9).r*.69+sampleMap(uvp*.041,9).r*.24+sampleMap(uvp*.14,9).r*.07;
}
`

// Spotlight is evaluated against the airframe pose, not against a screen UV.
export const stageLight=`
  if(shot>.5&&shot<1.5){
    float nearSet=1.-smoothstep(.28,.68,u[15].x);
    float street=smoothstep(13.7,15.4,filmTime);
    float indoor=1.-smoothstep(-10.,-8.41,p.z);
    float open=smoothstep(23.64,26.74,filmTime);
    vec3 base=mix(vec3(.13,.129,.166),vec3(.105,.135,.17),street);
    vec3 mood=mix(base,vec3(.48,.63,.48),indoor*open);
    float edgeRim=pow(1.-clamp(abs(dot(V,N)),0.,1.),2.74);
    float total=dot(flux,vec3(.25,.6,.15));
    vec3 rim=mix(vec3(.019,.039,.049),vec3(.15,.048,.019),smoothstep(2.6,3.47,40.-p.x));
    float warm=exp(-length(p-vec3(36.95,.84,-8.28))*1.64);
    float litSide=warm*(.34+.66*max(.0,dot(N,normalize(vec3(36.95,.84,-8.28)-p))));
    float occlusion=.33+.67*smoothstep(.05,1.36,p.y);
    vec3 grade=ink*max(flux-vec3(.117,.177,.233),vec3(.026,.043,.07))*mood*occlusion;
    grade=grade+ink*vec3(1.13,.241,.039)*litSide;
    grade=grade+rim*edgeRim*(.16+.42*max(.0,N.y))+.26*glints+.33*bounce;
    grade=grade+emissive*.85;
    if(matId==@Pixel||matId==@RedInk||matId==@AcidInk){
      grade=ink*min(total*.366,.674)+emissive;
    }
    litColor=mix(litColor,grade,nearSet);
    scatter=scatter*(.28+.58*street);
  }
  if(shot>1.5){
    float exposure=u[45].w;
    if(exposure>0.){
      vec3 away=p-u[45].xyz;
      float sq=dot(away,away);
      float cone=dot(normalize(away),u[46].xyz);
      float gain=exposure*smoothstep(.937,.999,cone)/(sq+6.);
      litColor=litColor+vec3(.61,.802,1.)*gain*(.17+.58*ink)*max(.0,-dot(N,normalize(away)));
    }
    float distanceToCraft=length(p-u[44].xyz);
    float rotor=1.-smoothstep(6.,12.,distanceToCraft);
    float farfield=smoothstep(90.,300.,dist);
    float port=1.-smoothstep(30.,68.,length(p.xz-vec2(128.,211.)));
    vec3 pad=p-vec3(128.,32.,211.);
    float flood=smoothstep(-.2,.12,N.y)*exp(-.029*dot(pad.xz,pad.xz))*port;
    if(matId!=@Sea){
      float distanceLight=mix(1.,.53,farfield);
      vec3 key=(ink*flux+glints+bounce)*occ;
      litColor=key*distanceLight*(.81-.24*rotor)+emissive*.69;
      litColor=litColor+ink*vec3(.49,.32,.209)*flood;
      if(shot<2.5&&filmTime<15.2){
        vec3 radiance=vec3(.181,.15,.1)*max(0.,N.y)*smoothstep(-.31,.96,N.x);
        litColor=litColor+ink*radiance*rotor+vec3(.018,.026,.046)*rotor;
      }
      if(blast>=0.){
        float heat=exp(-.29*blast);
        vec3 incident=normalize(vec3(.0,48.,0.)-p);
        float towards=max(0.,dot(N,incident));
        float specular=pow(max(0.,dot(reflect(-V,N),incident)),13.);
        vec3 amber=vec3(.974,.194,.034);
        float flash=exp(-3.46*blast);
        float amount=heat+flash*3.6;
        litColor=litColor+ink*amber*(.064+.79*towards)*amount+amber*specular*.46*amount;
        if(p.z<181.&&opt.x!= -4.){
          float behind=inside_dust(p.xz,blast);
          float flame=smoothstep(-4.,5.,behind)*(.18+.82*exp(-max(.0,behind-3.)*.055));
          litColor=litColor*(1.-.84*smoothstep(3.,27.,behind))+vec3(.315,.056,.008)*flame;
        }
      }
    }
  }
`

export const stageAir=`
  if(shot>.5&&shot<1.5){
    float enter=1.-smoothstep(.31,.64,u[15].x);
    fog=fog*(1.-enter*.89);
    hazeColor=mix(hazeColor,vec3(.019,.028,.034),enter);
  }
  if(shot>1.5){
    float dust=smoothstep(-.08,1.39,blast);
    vec3 tintAir=mix(vec3(.016,.026,.046),vec3(.094,.038,.031),dust);
    fog=1.-exp(-max(0.,dist-19.)*mix(.0024,.00092,u[46].w));
    hazeColor=tintAir;
    if(opt.x== -3.){
      litColor=litColor*vec3(.45,.49,.59);
      hazeColor=hazeColor*.64;
    }
  }
  litColor=mix(litColor,hazeColor,fog);
  litColor=litColor+scatter;
  if(shot>.5&&shot<1.5){
    float window=1.-smoothstep(.32,.64,u[15].x);
    float sep=smoothstep(11.,16.,filmTime);
    vec3 point=vec3(36.95,.91,-8.28)-u[4].xyz;
    float side=length(cross(point,-V));
    vec3 fire=vec3(.123,.022,.006)*exp(-side*1.93)*sep*window;
    litColor=litColor+fire;
  }
`
