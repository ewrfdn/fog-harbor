import {mat4,vec3} from 'gl-matrix'
import type {Stage} from './stage'
import type {P} from './contract'

// The harbour moves down by 32 m for the fight. Return to absolute Blender
// coordinates for the entire rescue, including the pilot's path and first shot.
const X=128, Y=32.073, Z=211
const safe:P={x:X+5.53,z:Z+4.45}
const {sin,cos,exp,min,max,abs,sqrt,PI,atan2}=Math
const TAU=2*PI
const clamp=(x:number)=>min(1,max(0,x))
const lerp=(a:number,b:number,t:number)=>a+(b-a)*t
function smooth(a:number,b:number,t:number){
  const f=clamp((t-a)/(b-a))
  return f*f*(3-2*f)
}
function pose(m:mat4,x:number,y:number,z:number,pitch=0,yaw=0,roll=0,scale=1){
  // Godot Node3D uses YXZ euler order. Model-space axes stay in glTF.
  mat4.fromYRotation(m,yaw)
  if(pitch)mat4.rotateX(m,m,pitch)
  if(roll)mat4.rotateZ(m,m,roll)
  if(scale!==1){
    m[0]*=scale;m[1]*=scale;m[2]*=scale
    m[4]*=scale;m[5]*=scale;m[6]*=scale
    m[8]*=scale;m[9]*=scale;m[10]*=scale
  }
  m[12]=x;m[13]=y;m[14]=z
}
function localPoint(v:vec3,m:mat4,x:number,y:number,z:number){
  v[0]=x*m[0]+y*m[4]+z*m[8]+m[12]
  v[1]=x*m[1]+y*m[5]+z*m[9]+m[13]
  v[2]=x*m[2]+y*m[6]+z*m[10]+m[14]
}
function direction(out:vec3,from:vec3,x:number,y:number,z:number){
  vec3.set(out,x-from[0],y-from[1],z-from[2])
  vec3.normalize(out,out)
}
function lookBlend(out:vec3,a:vec3,b:vec3,t:number){
  // vec3.slerp divides by sin(angle), so take the limiting case explicitly.
  if(vec3.dot(a,b)>.99995){
    vec3.lerp(out,a,b,t)
    vec3.normalize(out,out)
  }else vec3.slerp(out,a,b,t)
}
const beacon=Array.from({length:32},(_,i)=>{
  const g=Math.round(lerp(183,32,i/31)),b=Math.round(lerp(107,17,i/31))
  return (0xff0000+256*g+b).toString(16)
})

/** Time-sampled counterpart of scripts/airlift.gd. No physics step, no
 * frame-dependent integration or random draws, so all cameras can be sought. */
export class Airlift {
  private path:P[]=[]
  private route:P[]=[]
  private distance=0
  private lastX=NaN
  private lastZ=NaN
  private flight=vec3.create()
  private pilot=vec3.create()
  private face=vec3.create()
  private bearing=vec3.create()
  private point=vec3.create()
  private human=mat4.create()
  private scratch=mat4.create()
  private rotor=mat4.create()
  private tail=mat4.create()
  private yaw=0
  private height=0
  private forward=0
  private gust=0
  private phase=0
  private slide=0
  private stepping=0
  private swing=0
  private clamber=0
  private crouch=0
  private lean=0
  private gaze=0

  frame(stage:Stage,t:number){
    const fallout=stage.name==='fallout'
    stage.near=.083
    stage.roll=0
    stage.black=0
    stage.spotPower=0
    stage.blast=t-(fallout?2.31:19)
    const x=stage.blast
    stage.glare=x<0?0:min(.93,.91*exp(-x*3.46)+.36*smooth(0,.14,x)*(1-smooth(.21,.68,x))+.078*exp(-x*1.4))
    if(fallout){
      stage.wash=0
      pose(stage.heli,0,-100,0)
      this.falloutCamera(stage,t)
      return
    }
    this.fly(stage,t)
    this.board(stage,t)
    this.camera(stage,t)
    this.lighting(stage,t)
    if(t<14.67)this.weather(stage,t)
  }

  private pathToSkids(stage:Stage){
    const start=stage.state.hero
    if(this.lastX===start.x&&this.lastZ===start.z)return
    this.lastX=start.x;this.lastZ=start.z
    this.distance=0
    let last:P={x:start.x,z:start.z}
    const path=this.path
    path.length=0
    path.push(last)
    for(const p of stage.nav.route(start,safe,this.route)){
      const length=Math.hypot(p.x-last.x,p.z-last.z)
      if(length>.2){this.distance+=length;path.push(p);last=p}
    }
    const length=Math.hypot(safe.x-last.x,safe.z-last.z)
    if(length>.02){this.distance+=length;path.push(safe)}
  }
  private samplePath(out:vec3,d:number){
    let a=this.path[0]
    for(let i=1;i<this.path.length;i++){
      const b=this.path[i]
      const span=Math.hypot(b.x-a.x,b.z-a.z)
      if(d<span){
        vec3.set(out,lerp(a.x,b.x,d/span),Y,lerp(a.z,b.z,d/span))
        return
      }
      d-=span
      a=b
    }
    vec3.set(out,a.x,Y,a.z)
  }
  private readonly survivorPose=(name:string,q:mat4)=>{
    const {stepping,swing,clamber,crouch,lean}=this
    let angle=0
    switch(name){
      case 'Flash':case 'Shotgun':case 'Gatling':return false
      case 'RangerSpine':
        pose(q,q[12],.925-.14*crouch-.11*lean,q[14],.16+.15*stepping+.58*lean,-.094*swing,.032*swing)
        return
      case 'RangerThighL':angle=-swing*.69-.89*max(0,clamber)-.69*crouch;break
      case 'RangerThighR':angle=swing*.69+.84*min(0,clamber)-.51*crouch;break
      case 'RangerShinL':angle=.53*max(0,-swing)+.61*max(0,clamber)+.71*crouch;break
      case 'RangerShinR':angle=.53*max(0,swing)-.61*min(0,clamber)+.56*crouch;break
      case 'RangerArmL':angle=-lean*1.17+.15*swing+.412;break
      case 'RangerArmR':angle=-lean*.59-.15*swing+.39;break
      case 'RangerHead':mat4.rotateY(q,q,this.gaze);angle=-.18+.28*lean;break
      case 'Rifle':pose(q,.18,.461,.044,.48-.39*lean,.17+.63*lean,.08);return
    }
    if(angle)mat4.rotateX(q,q,angle)
  }
  private board(stage:Stage,t:number){
    if(t>=15.3)return
    const point=this.pilot
    this.pathToSkids(stage)
    const a=smooth(7.57,8.19,t),b=smooth(8.11,8.62,t),c=smooth(8.52,9.13,t)
    const inside=smooth(9,9.59,t),lead=smooth(5.91,7.82,t)
    const d=min(1,t/max(.08,min(5.82,this.distance/5.8)))*this.distance
    this.samplePath(point,d)
    this.samplePath(this.point,min(this.distance,d+.46))
    const dx=this.point[0]-point[0],dz=this.point[2]-point[2]
    let yaw=Math.hypot(dx,dz)>.055?atan2(dx,dz):lerp(-2.25,-PI*.5,lead)
    this.stepping=d+.12<this.distance&&this.distance>.11?1:0
    this.swing=sin(d*3.9)*this.stepping+.85*sin(14.41*lead)*sin(lead*PI)
    this.clamber=sin(PI*a)-sin(PI*b)+sin(PI*c)
    this.crouch=smooth(8.2,9.14,t)
    this.lean=smooth(7.24,8.86,t)*(1-smooth(9.24,10.14,t))
    this.gaze=.26*sin(1.54*t)
    point[0]=lerp(lerp(lerp(lerp(point[0],X+2.27,lead),X+1.815,a),X+1.565,b),X+.83,c)
    point[1]=Y+lerp(lerp(.35*a,.69,b),.99,c)+.054*abs(this.swing)
    point[2]=lerp(lerp(point[2],Z+.005,lead),Z,a)
    yaw=lerp(yaw,.78,inside)
    if(t>=9.13){
      // Lock the feet to the moving cabin floor once the third step lands.
      localPoint(point,stage.heli,.83-inside*.46,.99,.094)
      yaw+=this.yaw
    }
    pose(this.human,point[0],point[1],point[2],0,yaw)
    stage.rig('Ranger',this.human,this.survivorPose)
    if(t<8.12){
      pose(this.scratch,point[0],Y+.022,point[2])
      stage.model('Contact',this.scratch)
    }
  }

  private readonly aircraftPose=(name:string,q:mat4)=>{
    if(name==='LiftRotor')mat4.rotateY(q,q,this.phase)
    else if(name==='LiftTail')mat4.rotateX(q,q,this.phase*5.97)
    else if(name==='LiftSlide')q[14]=-2.37*this.slide
  }
  private fly(stage:Stage,t:number){
    const arrival=1-smooth(.01,5.77,t)
    const lift=max(0,t-10.58),speed=max(0,lift-1.31)
    const fwd=this.forward=2.4*min(speed,6)**2+28.8*max(0,speed-6)
    const altitude=this.height=15.9*arrival+6.7*lift**1.45/(1+lift*.38)
    const turn=smooth(13,19,t),bank=smooth(13.61,17,t)*(1-smooth(18.9,22,t))
    const landing=.116*sin(max(0,t-5.53)*11)*exp(-max(0,t-5.54)*3.1)
    const h=this.flight
    vec3.set(h,X-9.35*arrival-fwd*.115*turn,Y+altitude+landing,Z-39.4*arrival*arrival+fwd)

    // Airborne pressure reaches the helicopter before the ground dust.
    // Preserve the undisturbed route so the lens can lag behind the dip.
    const shock=max(0,t-20.8),gust=this.gust=smooth(0,.36,shock)*(1-smooth(1,3.84,shock))
    const roll=1.03*exp(-shock*1.03)*sin(shock*4.65)
    const pitch=.427*exp(-shock*.938)*sin(shock*4.16)
    const spin=-.47*exp(-shock*.72)*sin(shock*3.51)
    const drop=8.64*(smooth(.076,1.71,shock)-smooth(1.78,4.39,shock))
    this.yaw=.28*arrival-.91*turn-.12*bank+spin+.79*smooth(23.15,25.14,t)
    pose(stage.heli,h[0]+3.28*gust,h[1]-drop+1.07*roll,h[2]+3.8*gust,
      -.13*arrival+.119*smooth(10.95,14,t)-.063*turn+pitch,this.yaw,
      .061*arrival+.173*bank+roll+.019*sin(t*2.35)*smooth(.1,2.2,altitude))
    this.phase=TAU*(t*4.756+.257*min(3,lift)+.022*sin(t*4.7)-.98*smooth(.03,2.27,shock))
    this.slide=smooth(4.89,5.84,t)*(1-smooth(9.41,10.15,t))
    stage.wash=1-smooth(4,19,altitude)
    stage.rig('Lift',stage.heli,this.aircraftPose)

    if(altitude<4.6){
      const m=this.scratch
      pose(m,stage.heli[12],Y+.012,stage.heli[14]+.19,0,this.yaw)
      m[0]*=4.74;m[2]*=4.74;m[8]*=7.31;m[10]*=7.31
      stage.model('Contact',m,-8,.83*(1-smooth(.3,4.6,altitude)))
    }
    // The imported translucent rotor discs remain even on slow phones.
    const echoes=stage.tier===2?6:stage.tier===1?2:0
    if(!echoes)return
    const r=stage.local('LiftRotor',this.rotor),tail=stage.local('LiftTail',this.tail)
    mat4.multiply(r,stage.heli,r);mat4.rotateY(r,r,this.phase)
    mat4.multiply(tail,stage.heli,tail);mat4.rotateX(tail,tail,this.phase*5.97)
    let alpha=.147
    for(let i=0;i<echoes;i++){
      mat4.rotateY(r,r,-.034);mat4.rotateX(tail,tail,-.093)
      stage.model('LiftRotor',r,-7,alpha)
      stage.model('LiftTail',tail,-7,alpha)
      alpha*=.72
    }
  }

  private falloutCamera(stage:Stage,t:number){
    const spread=smooth(.23,6.61,t),drift=smooth(4.51,10,t)
    const hit=max(0,t-3.998)
    const shake=exp(-hit*2.42)*sin(hit*47.71)
    stage.far=1080
    vec3.set(stage.target,-7.1*drift,31+spread*55,0)
    vec3.set(stage.eye,75.2+spread*42+4.3*drift+cos(hit*65)*2.42*shake,
      43+spread*19.2+drift*1.8+2.57*shake,330+24*spread+11.6*drift+sin(hit*51.1)*1.87*shake)
    const arrival=1-smooth(.46,2.36,t)
    const narrow=clamp((1.58-stage.aspect)/.99)
    stage.target[0]-=61*narrow*arrival
    stage.target[1]+=14*narrow*arrival
    stage.fov=compose(32.6+spread*10.03+shake*.81,stage.aspect,1.13+.36*arrival,85)
  }

  private camera(stage:Stage,t:number){
    const h=this.flight,p=stage.eye,aim=stage.target
    const aspect=stage.aspect
    const narrow=clamp((1.58-aspect)/.99)
    stage.far=t<14.67?376:1170
    if(t<5.91){
      // Start *at* the previous camera, including mouse look and player zoom.
      const dolly=smooth(0,2.56,t),arc=sin(dolly*PI)
      let src=stage.previousEye,prev=stage.previousTarget
      const hero=stage.state.hero
      if(src[1]<Y+2||prev[1]<Y-2||(prev[0]-hero.x)**2+(prev[2]-hero.z)**2>25){
        // If the browser rebuilt the graphics device during the very first
        // dolly there is no previous scene. Recreate the last tactical pose.
        const px=hero.x+.76*sin(hero.yaw),pz=hero.z+.76*cos(hero.yaw)
        src=vec3.set(this.point,px+6.25,32+17.5,pz+15.4)
        prev=vec3.set(this.bearing,px,32+.62,pz)
      }
      const high=smooth(2.52,5.85,t)
      vec3.set(p,lerp(src[0],X+11.5,dolly),lerp(src[1],Y+2.13+high*.88,dolly)+4.13*arc,lerp(src[2],Z+10.88,dolly))
      const blend=.31*min(1,t/3.81)
      vec3.set(aim,lerp(prev[0],lerp(h[0],X+1.37,blend),dolly),
        lerp(prev[1],lerp(h[1]+1.65,Y+1.7,blend),dolly),lerp(prev[2],lerp(h[2],Z+1,blend),dolly))
      const initial=42.5*stage.state.settings.zoom
      const start=aspect<1?min(68,max(52,initial*1.28)):initial
      stage.fov=lerp(start,compose(43,aspect,1.18,87),dolly)+7.1*arc
    }else if(t<10.56){
      const u=smooth(5.84,10.54,t),follow=smooth(5.92,8.61,t)
      const f=.28+.34*follow-.105*narrow*(1-follow)
      vec3.set(p,X+7.87-1.58*u,Y+1.34+.76*u,Z+4.31-5.77*u)
      vec3.set(aim,lerp(this.pilot[0],X+1.07,f),lerp(this.pilot[1],Y+.51,f)+.93-.07*follow,lerp(this.pilot[2],Z,f))
      stage.fov=compose(lerp(46,34,follow),aspect,.94,77)
    }else if(t<14.67){
      const u=smooth(10.56,14.67,t)
      vec3.set(p,X+9.24+u*39.2,Y+1.41+u*21.77,Z+9.82+u*51)
      vec3.set(aim,h[0],h[1]+1.86-u*12.8,h[2]-1.23)
      stage.fov=compose(47+u*11,aspect,1.08,82)
    }else if(t<17.02){
      const u=smooth(14.67,17.02,t)
      vec3.set(p,h[0]+33.4-15.3*u,35+.39*cos(t*2.78)+16*u,h[2]+62.6-4.2*u)
      vec3.set(aim,h[0]-2,h[1]-lerp(12,8,u),h[2])
      stage.fov=compose(53-7*u,aspect,.94,72)
    }else{
      const u=1-exp(-(t-14.67)*.62),transition=smooth(14.67,18.51,t)
      const shock=max(0,t-20.81),out=smooth(19.44,25.99,t)
      const followDrop=smooth(.17,1.57,shock)-smooth(1.71,4.58,shock)
      vec3.set(p,h[0]+8.87-8*transition-8.68*out,h[1]+3.72+3.3*u-3.92*out-7.46*followDrop,h[2]+21.7+15.5*u+5.5*out)
      const face=this.face,urban=this.bearing
      direction(urban,p,21,44+24*out,-2)
      direction(face,p,h[0],h[1]+1.97,h[2]-1.38)
      lookBlend(face,face,urban,.84*transition+.09*out)
      if(t>23.47){
        // Release the tracking camera into the flight path. After the skid
        // passes overhead the lens keeps pointing at the city's horizon.
        const pass=(t-23.47)/1.92,stop=smooth(0,1,pass)
        p[0]=lerp(p[0],h[0]+.56,stop)
        p[1]=lerp(p[1],h[1]-1.93,stop)
        p[2]=lerp(p[2],h[2]+(1-pass)*36.1,stop)
        direction(urban,p,14,74,-2)
        lookBlend(face,face,urban,smooth(0,.63,pass))
        face[1]+=.128*smooth(.46,.95,pass)*(1-smooth(.94,1.302,pass))
        p[1]+=.104*sin(111*t)*exp(-abs(t-25.39)*8)
      }
      // Bring the distant trajectory towards the centre on a phone without
      // changing the flight, roll, blast propagation or the 16:9 framing.
      const inbound=1-smooth(17.24,18.92,t)
      const followArc=clamp((1.775-aspect)/.36)*inbound
      if(followArc){
        const arc=clamp((19-t)/(19-17.026))
        direction(urban,p,-198*arc,1.4+188*arc-42*arc*arc,-78*arc)
        lookBlend(face,face,urban,.32*followArc)
      }
      const shake=exp(-shock*2.5)*sin(shock*28)
      const fov=lerp(36.7,32.1,u)+out*3.88+shake*.68+4.2*smooth(18.6,21.1,t)
        +12.7*smooth(24.01,25.18,t)*(1-smooth(25.47,26.05,t))
      stage.fov=compose(fov,aspect,1.25+.28*inbound-.26*smooth(24.01,25.4,t),94)
      // Leave headroom for the tail during the roll. Ease back to the same
      // flyover axis on every display before the close overhead pass.
      if(aspect<1.72){
        const pan=(.14+.151*smooth(17.06,18.23,t))*(1-smooth(23.6,25.17,t))*clamp((1.72-aspect)/.48)
        const shift=pan*Math.tan(stage.fov*PI/360)*aspect/Math.hypot(face[0],face[2])
        const dx=-face[2]*shift,dz=face[0]*shift
        face[0]+=dx;face[2]+=dz
        vec3.normalize(face,face)
      }
      vec3.scaleAndAdd(aim,p,face,120)
      p[0]+=sin(shock*81)*1.85*shake
      p[1]+=2.27*shake
      p[2]+=1.75*cos(shock*57)*shake
    }
    stage.roll=.0026*sin(t*24)+.008*cos(t*2.91)
  }

  private light(stage:Stage,x:number,y:number,z:number,color:string,power:number,radius:number){
    localPoint(this.point,stage.heli,x,y,z)
    stage.lamp(this.point[0],this.point[1],this.point[2],color,3*power,radius)
  }
  private lighting(stage:Stage,t:number){
    const shock=max(0,t-20.8)
    const gain=.68+5.26*max(0,sin(shock*11.7))**2*this.gust
    localPoint(stage.spot,stage.heli,0,.328,3.12)
    vec3.set(stage.spotAim,X+2.54*sin(t*1.68),Y+.05-min(14,this.height*.44),Z+9.1+this.forward)
    stage.spotPower=t>14.6?0:lerp(144,3.1,smooth(21,42,this.height))
    if(t<14.67){
      stage.lamp(X+4.31,Y+6.05,Z+5.76,'9cd1ff',29.6,18)
      stage.lamp(X-5.43,Y+3.47,Z-1.51,'fc9351',24.6,13.3)
    }
    this.light(stage,-6,9,-1,'a5c7fb',13.2,20)
    this.light(stage,.45,2.465,0,beacon[Math.round(31*this.gust)],gain,3.15)
    this.light(stage,0,2.49,2.07,'94c9fa',.58,3.26)
    this.light(stage,1.63,2.71,.05,'ffab56',1.11,4.7)
    this.light(stage,2.53,4.42,1.01,'b5dfff',2.27,7.4)
    this.light(stage,0,3.633,-1.807,'ff2922',4.2*max(0,sin(t*7.81))**10,4.82)
    for(let side=-1;side<=1;side+=2){
      this.light(stage,side*.49,1.425,3.89,'e5f8ff',1.78,2.63)
      if(stage.tier===0)continue
      const lamp=side>0?'61ffa4':'ff3531'
      this.light(stage,side*1.81,.781,1.98,lamp,.86,1.73)
      this.light(stage,side*1.81,.781,-2.02,lamp,.86,1.73)
    }
  }
  private weather(stage:Stage,t:number){
    const m=this.scratch,wash=stage.wash,eye=stage.eye,tier=stage.tier
    if(wash>.02){
      const billows=tier===2?41:tier===1?22:12
      const flecks=tier===2?162:tier===1?69:34
      for(let i=0;i<billows;i++){
        const a=i*2.39+t*.46,r=(i*.518+t*.68)%1
        const x=X+cos(a)*(2.54+10.1*r),z=Z+sin(a)*(2.54+10.1*r)
        pose(m,x,Y+.12+.48*r+.35*sin(i*.27+t),z,.91,atan2(eye[0]-x,eye[2]-z),0,2.18+4.34*r)
        stage.model('Billow',m,-8,.33*wash*sin(r*PI))
      }
      for(let i=0;i<flecks;i++){
        const f=(t*(.63+.067*sin(i))+i*.618)%1,a=i*2.34+t*.61,r=1.84+11.3*f
        pose(m,X+cos(a)*r,Y+.11+sin(f*PI)*(.7+.34*sin(i)),Z+sin(a)*r,a+f*8,a,t*17.4,wash*(.34+f*.76))
        stage.model('Leaf',m)
      }
    }
    // Keep drops out of the hub and cockpit after liftoff. Reject the
    // portions of the 46x39 m weather field outside the current lens.
    const seed=stage.seed,n=tier===2?1024:tier===1?520:270
    const size=tier===2?1:1.23
    const f=this.face
    vec3.subtract(f,stage.target,eye)
    vec3.normalize(f,f)
    const tanY=Math.tan(stage.fov*PI/360)*1.08,tanX=tanY*stage.aspect
    const len=1/max(.0001,sqrt(f[0]**2+f[2]**2))
    const rx=-f[2]*len,rz=f[0]*len
    const ux=-rz*f[1],uy=rz*f[0]-rx*f[2],uz=rx*f[1]
    for(let i=0;i<n;i++){
      const x0=X+seed[4*i]*46-23,z=Z+seed[4*i+2]*39-21
      const h=(seed[4*i+1]*11+264-t*(11+6*seed[4*i+3]))%11
      const x=x0-h*.15,y=Y+h
      const dx=x-eye[0],dy=y-eye[1],dz=z-eye[2]
      const depth=dx*f[0]+dy*f[1]+dz*f[2]
      if(depth>.78&&abs(dx*rx+dz*rz)<depth*tanX+.24&&abs(dx*ux+dy*uy+dz*uz)<depth*tanY+.24){
        pose(m,x,y,z,0,0,0,size)
        stage.model('Rainfall',m)
      }
      if(i>=n*.27)continue
      const hx=x0-eye[0],hy=Y+.09-eye[1]
      const ground=hx*f[0]+hy*f[1]+dz*f[2]
      if(ground<=0||abs(hx*rx+dz*rz)>tanX*ground+.3||abs(hx*ux+hy*uy+dz*uz)>tanY*ground+.3)continue
      const scale=.001+.64*((seed[4*i+1]*11+t)*2.74%1)
      pose(m,x0,Y+.09,z,0,0,0,scale)
      stage.model('Ripple',m)
    }
  }
}

// Widen the vertical angle only for narrow screens. Limits prevent a vertical
// phone from revealing parts of the set behind the camera during a close shot.
function compose(fov:number,aspect:number,minimum:number,limit:number){
  if(aspect>=minimum)return fov
  return min(limit,Math.atan(Math.tan(fov*PI/360)*minimum/max(.2,aspect))*360/PI)
}
