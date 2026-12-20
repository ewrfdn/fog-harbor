import {mat4,vec3} from 'gl-matrix'
import type {Stage} from './stage'
import type {Geometry} from './assets'

// Distances, velocities and cues match scripts/prologue.gd. Everything is
// sampled from the clock, including the weather. No gameplay RNG is consumed.
const rail=[
  [0,13.95,0],[5.65,13.89,-.045],[8.72,10.76,-1.34],[10.72,8.23,-1.61],
  [12.74,5.17,-.75],[13.28,4.79,-.71],[15.72,1.41,-.15],[19.7,1.28,0],[30.81,1.252,0]
] as const
const crowd=[
  ['Patient',13.74,.84,1.71],['Deputy',14.12,1.37,1.78],['Drifter',14.66,1.96,1.92],
  ['Rigger',15.47,1.07,1.69],['Clerk',15.98,.63,1.77],['Patient',16.14,1.67,1.84],
  ['Runner',16.94,2.15,2.61],['Drifter',17.91,1.5,1.92]
] as const
const fire=[[-3.05,.45,.58],[-1.57,7.20,-.45]] as const
const slats=Array.from({length:30},(_,i)=>'Prelude_Slat'+String(i).padStart(2,'0'))
const {PI,sin,cos,abs,min,max}=Math
const mix=(a:number,b:number,t:number)=>a+(b-a)*t
const fract=(v:number)=>v-Math.floor(v)
function smooth(a:number,b:number,x:number){
  const u=max(0,min(1,(x-a)/(b-a)))
  return u*u*(3-2*u)
}
function track(t:number):number{
  for(let i=1;i<rail.length;i++){
    const r=rail[i]
    if(t>r[0])continue
    const l=rail[i-1],span=r[0]-l[0],u=max(0,(t-l[0])/span)
    return mix(l[1],r[1],u*u*(3-2*u))+span*u*(1-u)*((1-u)*l[2]-u*r[2])
  }
  return 1.252
}
// Godot Node3D Euler order is Y-X-Z. Keep the Blender pivots in the locals.
function rotate(m:mat4,x:number,y=0,z=0){
  if(y)mat4.rotateY(m,m,y)
  if(x)mat4.rotateX(m,m,x)
  if(z)mat4.rotateZ(m,m,z)
}
type SetPiece={name:string,world:mat4,inside:boolean,x:number,y:number,z:number,r:number}

export class Prologue{
  private geometry?:Geometry
  private pieces:SetPiece[]=[]
  private x=0
  private y=.072
  private z=0
  private scratch=mat4.create()
  private size=vec3.create()
  private wing=0
  private actorIndex=0
  private phase=0
  private gait=0
  private hobble=0
  private lean=0
  private walk=0
  private step=0
  private raise=0
  private reach=0
  private lower=0
  private gaze=0
  private t=0
  private rest=0

  private prepare(s:Stage){
    this.geometry=s.geometry
    this.x=s.layout.start[0]-.218
    this.z=s.layout.start[1]-.98
    this.pieces.length=0
    const cast=s.geometry.cast
    for(const node of cast.nodes){
      const name=node.name
      if(node.mesh===undefined||!name.startsWith('Prelude_')||
        name.startsWith('Prelude_Slat')||name.startsWith('Prelude_Wing')||
        name==='Prelude_Kite'||name==='Prelude_RainMirror')continue
      const world=s.local(name,mat4.create())
      world[12]+=this.x;world[13]+=this.y;world[14]+=this.z
      // The facade and interiors have unrotated glTF roots. Reject a floor
      // only if its complete bounding sphere is outside the shot. More than
      // one section means we don't have a single bound for the entire piece.
      const mesh=cast.meshes[node.mesh],b=mesh[0]
      if(!b)continue
      this.pieces.push({name,world,inside:name.startsWith('Prelude_Room'),
        x:world[12]+b.center[0],y:world[13]+b.center[1],z:world[14]+b.center[2],
        r:mesh.length===1?b.radius:Infinity})
    }
  }
  private place(x:number,y:number,z:number,rx=0,ry=0,rz=0,sx=1,sy=sx,sz=sx){
    const m=this.scratch
    mat4.identity(m)
    rotate(m,rx,ry,rz)
    if(sx!==1||sy!==1||sz!==1)mat4.scale(m,m,vec3.set(this.size,sx,sy,sz))
    m[12]=this.x+x;m[13]=this.y+y;m[14]=this.z+z
    return m
  }

  private lens(s:Stage,t:number,h:number,k:number){
    // Preserve the width of the neon sign on narrow screens, then gradually
    // reframe around the survivor. Landscape matches the native lens.
    const portrait=1-smooth(.55,1.53,s.aspect)
    const x=this.x-.075+.045*sin(t*.44)+.248*portrait
    const z=this.z+8.405+.044*sin(t*.79)
    const focus=portrait*(.34*(1-smooth(1.5,4,h))-1.58*smooth(9.1,13.6,h))
    const fov=26.87+4.94*smooth(13.68,16.23,t)-1.54*smooth(23.63,30.66,t)
    const width=1.71-.33*smooth(13.25,16,t)-.32*smooth(22.6,26.6,t)
    const close=min(79,360/PI*Math.atan(Math.tan(fov*PI/360)*max(1,width/s.aspect)))
    const zoom=42.5*s.state.settings.zoom
    const playFov=s.aspect<1?min(68,max(52,zoom*1.28)):zoom
    const px=s.layout.start[0],pz=s.layout.start[1]
    // The gameplay rig includes a short look-ahead along the gun barrel.
    // Introduce it only in the last part of the crane move, without moving
    // the character off the actual threshold.
    const look=.76*smooth(.63,.999,k)
    const tx=px+look*sin(-.263),tz=pz+look*cos(-.263)
    s.roll=0;s.near=mix(.095,.12,k);s.far=mix(34,82,k)
    s.fov=mix(close,playFov,k)
    vec3.set(s.eye,mix(x,tx+6.25,k),mix(this.y+h,18.12,k)+1.69*sin(k*PI),mix(z,tz+15.4,k))
    vec3.set(s.target,mix(x,tx,k),mix(this.y+h+focus,.62,k),mix(pz,tz,k))
  }
  private flap=(name:string,m:mat4)=>{
    if(name==='Prelude_WingL')rotate(m,this.wing)
    if(name==='Prelude_WingR')rotate(m,-this.wing)
  }
  private shutter(s:Stage,t:number,bottom:number,top:number){
    let height=smooth(23.64,26.74,t)*3.15
    if(t>23.61&&t<26.74)height+=.012*sin(t*57)
    // Each blade has its own UV strip, grime and hardware. Its centre follows
    // the same 148 mm guide arc as its tangent, rather than sliding through it.
    for(let i=0;i<slats.length;i++){
      const d=height+.05+i*.1,a=max(0,(d-2.955)/.148)
      if(a>=PI)break
      const y=min(2.955,d)+sin(a)*.148
      if(y+.17<bottom||y-.17>top)continue
      s.model(slats[i],this.place(.2,y,-.044+.148*(1-cos(a)),a))
    }
  }
  private facade(s:Stage,t:number,k:number){
    const room=t>23.6
    const eye=s.eye
    const pitch=Math.atan2(s.target[1]-eye[1],eye[2]-s.target[2])
    const a=sin(pitch),b=cos(pitch),angle=s.fov*PI/360
    const halfY=Math.tan(angle),halfX=halfY*s.aspect
    const normX=Math.hypot(1,halfX),normY=Math.hypot(1,halfY)
    // Until the crane turns, the lens faces the facade squarely. The back
    // edge of the mirror is 25 cm behind the facade. Include a little slack
    // for the rolled blades and retain the whole set when the camera turns.
    const depth=eye[2]-this.z+.29
    const bottom=k>0?-Infinity:eye[1]-this.y+depth*Math.tan(pitch-angle)
    const top=k>0?Infinity:eye[1]-this.y+depth*Math.tan(pitch+angle)
    for(const piece of this.pieces){
      if(piece.inside&&!room)continue
      if(piece.name==='Prelude_Apron'&&k>.024)continue
      if(!k){
        const dy=piece.y-eye[1],dz=piece.z-eye[2],d=a*dy-b*dz
        if(abs(piece.x-eye[0])>d*halfX+piece.r*normX)continue
        if(abs(b*dy+a*dz)>d*halfY+piece.r*normY)continue
      }
      s.model(piece.name,piece.world)
    }
    if(bottom<3.3)this.shutter(s,t,bottom,top)
    if(bottom<.01)s.model('Prelude_RainMirror',this.place(0,0,0),0,0,1-smooth(.06,.64,k))
    if(t<7.35){
      const u=max(0,t-5.66),a=smooth(0,.38,u)
      this.wing=1.06*sin(u*39)*a-.21*(1-a)
      s.rig('Prelude_Kite',this.place(1.86+u*2.65,12.617+u*1.26,.25+u*1.65,0,
          -.26-.33*a,-.036*sin(t*7)+.26*a),this.flap)
    }
  }
  private shamble=(name:string,m:mat4)=>{
    const f=this.phase,g=this.gait,b=this.hobble,j=this.actorIndex
    if(name.endsWith('Spine'))rotate(m,this.lean+.068*b,.17*g,.13*b)
    else if(name.endsWith('Head'))rotate(m,-.81*this.lean+.267*b,.22*sin(f*.38),-.13)
    else if(name.endsWith('ThighL'))rotate(m,-.61*g)
    else if(name.endsWith('ThighR'))rotate(m,.54*g)
    else if(name.endsWith('ShinL'))rotate(m,.62*max(0,cos(f)))
    else if(name.endsWith('ShinR'))rotate(m,.51*max(0,-cos(f)))
    else if(name.endsWith('ArmL'))rotate(m,-.46+.48*g+.29*b)
    else if(name.endsWith('ArmR'))rotate(m,-.77-.46*g-.31*b-.23*sin(j*1.6))
  }
  private passers(s:Stage,t:number){
    const halfWidth=Math.tan(s.fov*PI/360)*s.aspect
    for(let i=0;i<crowd.length;i++){
      const row=crowd[i],elapsed=t-row[1]
      const x=elapsed*row[3]-4
      if(abs(x)>1.22+(8.65-row[2])*halfWidth)continue
      this.actorIndex=i
      const phase=this.phase=elapsed*3.24*row[3]+5.8*i
      const gait=this.gait=sin(phase),hobble=this.hobble=cos(.5*phase)
      this.lean=.26+.13*sin(i*3.7)+.057*cos(phase*2)
      const xx=x+.044*gait,yy=.017+.026*abs(gait),zz=row[2]+.157*hobble
      const yaw=PI*.5-.097*hobble
      s.rig(row[0],this.place(xx,yy,zz,0,yaw),this.shamble)
      s.model('Contact',this.place(xx,yy+.006,zz,0,yaw,0,.81,.84,1.15))
    }
  }
  private shoulder=(name:string,m:mat4)=>{
    if(name==='Flash'||name==='Shotgun'||name==='Gatling')return false
    const down=1-this.raise,step=this.step,reach=this.reach,out=1-this.rest
    switch(name){
      case 'RangerThighL':rotate(m,(-.48*step-.13*this.raise)*out);break
      case 'RangerThighR':rotate(m,(.48*step+.16*this.raise)*out);break
      case 'RangerShinL':rotate(m,.4*max(0,cos(3.88*PI*this.walk))*sin(PI*this.walk));break
      case 'RangerShinR':rotate(m,.4*max(0,-cos(3.88*PI*this.walk))*sin(PI*this.walk));break
      case 'RangerSpine':
        m[13]=mix(.925-.097*this.lower+.009*sin(this.t*3.52),m[13],this.rest)
        rotate(m,mix(.124+.212*this.lower-.09*this.raise,.01,this.rest),-.088*step,.04*step)
        break
      case 'RangerHead':
        rotate(m,(-.105+.03*cos(this.t*3.5)+.097*this.lower)*out,
          (-this.gaze*.5+.56*sin(this.t*2.19)*smooth(28.65,29.43,this.t))*out,.021*sin(this.t)*out)
        break
      case 'RangerArmL':rotate(m,down*(.95+.27*step)-reach*2.58,-.33*down,(.021+reach*.43)*out);break
      case 'RangerArmR':rotate(m,down*(.82-.18*step),.27*down,-.126*down);break
      case 'Rifle':
        rotate(m,down*(1.12-.136*step),.17*down,.05*down)
        m[12]=.09+.233*down;m[13]=mix(.476-.039*down,m[13],this.rest);m[14]=.115-.196*down
        break
    }
  }
  private enter(s:Stage,t:number,k:number){
    const p=this.walk=smooth(26.65,29.05,t)
    this.t=t
    this.reach=smooth(24.7,25.66,t)*(1-smooth(26.44,27.12,t))
    this.lower=.97*this.reach+.24*(1-smooth(26.22,27.42,t))
    this.raise=smooth(29.47,30.19,t)
    this.gaze=smooth(26.65,27.73,t)-smooth(28.51,29.63,t)
    this.step=sin(3.88*PI*p)*sin(Math.sqrt(p)*PI)
    this.rest=smooth(.7,.98,k)
    const x=.218+.032*this.step,y=.016+.027*abs(this.step)-.009*this.rest,z=-.81+p*1.79
    s.rig('Ranger',this.place(x,y,z,0,.238*this.gaze-.263*this.raise),this.shoulder)
    s.model('Contact',this.place(x,mix(y+.005,.024,this.rest),z))
  }

  private lights(s:Stage,t:number,h:number,k:number){
    const x=this.x,y=this.y,z=this.z
    // Local pools at the lettering, the store and the stair landing. Hand off
    // their slots to the street lamps as the crane clears the storefront.
    const near=1-smooth(.33,.6,k)
    const top=smooth(7.9,10.8,h)
    const windowLight=smooth(2.32,4.32,h)*(1-smooth(12.8,15.1,h))
    const lower=(1-smooth(6.45,9.35,h))*near
    const room=smooth(23.52,24.89,t)*near
    if(top>0){
      const intermittent=(t>4.4&&t<4.48)||(t>4.56&&t<4.635)
      s.lamp(x-1.11,y+15.11,z+.9,'dcaeff',6.15*top,4)
      s.lamp(x+1.51,y+15.11,z+.9,'dcaeff',6.15*top*(intermittent?.12:1),4)
      s.lamp(x-2.61,y+12.78,z+1.14,'eeb979',2.25*top,4)
    }
    if(windowLight>0){
      s.lamp(x+2.06,y+6.63,z+.28,'ffc486',4.59*windowLight,3.65)
      s.lamp(x-.87,y+9.44,z+.28,'e5bd86',3.3*windowLight,3.64)
      s.lamp(x+2.06,y+12.25,z+.29,'efb2ff',3.87*windowLight,3.67)
      s.lamp(x-2.25,y+8.45,z+1.93,'7ea4cd',2.22*windowLight,5)
    }
    if(lower>0){
      s.lamp(x+3.85,y+3.3,z+1.27,'72b8dd',1.68*lower,6.3)
      s.lamp(x-1.68,y+1.76,z+.31,'7495ae',1.11*lower,4)
      s.lamp(x+.29,y+3.12,z+1.36,'879fbf',3*lower,5.45)
      s.lamp(x-.99,y+5.92,z+.992,'ffe4cd',9.3*lower,4.4)
      s.lamp(x+1.39,y+5.92,z+.992,'ffe4cd',9.3*lower,4.4)
    }
    if(room>0){
      s.lamp(x+.2,y+2.81,z-1.02,'b7ffdd',3.18*room,5.87)
      s.lamp(x+1.91,y+3.12,z-7.06,'ffdeae',4.47*room,4.9)
      s.lamp(x+.05,y+2.07,z-6.37,'ffde9e',1.56*room,2.65)
      s.lamp(x-1.94,y+1.12,z-3.06,'adffd0',.63*room,2.38)
      s.lamp(x+1.18,y+2.64,z-4.16,'c9fce5',1.08*room,4.7)
    }
  }

  private embers(s:Stage,t:number,h:number,k:number){
    const high=s.tier===2,low=s.tier===0
    const soot=high?11:low?5:8
    const count=high?99:low?28:54
    const v=s.seed
    const reach=k>0?Infinity:1.18+9.4*Math.tan(s.fov*PI/360)
    for(let i=0;i<2;i++){
      const centre=fire[i],x=centre[0],y=centre[1],z=centre[2]
      const flicker=.93+.076*sin(t*12+i)+.138*sin(t*17.3+i*7)
      const influence=(i?smooth(1,3.3,h):1-smooth(6.65,9,h))*(1-smooth(.43,.6,k))
      s.lamp(this.x+(i?-1.72:-3.05),this.y+(i?7.61:.77),this.z+(i?-.25:.62),
        i?'ff5b22':'ff6c26',flicker*(i?7.29:4.41)*influence,i?3.57:4.45)
      if(y>h+reach||y+3.2<h-reach)continue
      s.model('Bonfire',this.place(x,y,z,0,0,0,.359,.459*flicker,.314))
      for(let j=0;j<soot;j++){
        const a=fract(j/soot+t*.421)
        const m=this.place(x+.29*sin(j+.76*t)+a*.41,y+.47+1.8*a,z+.02*sin(j),
          -PI*.5,0,0,.89+1.14*a)
        s.model('Billow',m,0,3,(.27-.26*a**1.16)*(high?1.83:low?3.05:2.26))
      }
      for(let j=i;j<count;j+=2){
        const u=v[j*3]*10-5,w=v[j*3+1]*5.8,q=v[j*3+2]*5.07+.36
        const a=fract(w+t*(.76+.045*u))
        s.model('Cinder',this.place(x+u*.042+.15*a*cos(t*4+q)+.24*a,
          y+.39+a*(.56+q*.16),z+sin(w)*.164,t*3,u,1.1,(1-a)*.47))
      }
    }
  }
  private rain(s:Stage,t:number,h:number,k:number){
    const high=s.tier===2,low=s.tier===0
    const count=high?380:low?166:260,wet=h<3.2?(high?61:low?18:39):0
    const v=s.seed,ex=s.eye[0]-this.x,ez=s.eye[2]-this.z
    const half=Math.tan(s.fov*PI/360)
    const width=low?.67:high?.42:.54
    for(let i=0;i<count;i++){
      const x=v[i*3]*10-5,base=v[i*3+1]*5.8,z=v[i*3+2]*5.07+.36
      const d=(ez-z)*half
      if(i<wet){
        const r=fract(t*1.3+base)*.49+.003
        s.model('Ripple',this.place(x,.004,z,0,0,0,r))
      }
      const dy=fract((base-t*(11+x*.41))/5.8)*5.8,px=x-dy*.13,y=dy+h-2.62
      if(y<0)continue
      if(!k&&(abs(px-ex)>d*s.aspect+.32||abs(y-h)>d+1.06))continue
      s.model('Rainfall',this.place(px,y,z,0,0,0,width,.46,width))
    }
  }
  frame(s:Stage,t:number){
    if(this.geometry!==s.geometry)this.prepare(s)
    const k=s.handoff=smooth(29.85,32.66,t)
    const h=track(t)
    s.black=1-smooth(.54,2.42,t)
    this.lens(s,t,h,k)
    if(k<=.6){
      this.facade(s,t,k)
      this.lights(s,t,h,k)
      this.embers(s,t,h,k)
      if(t>12&&t<24.5)this.passers(s,t)
      if(k<=.39)this.rain(s,t,h,k)
    }
    // All seven interior sets and the armed survivor are fully occluded while
    // the door is down. Their first frame precedes its movement by 40 ms.
    if(t>23.6)this.enter(s,t,k)
  }
}
