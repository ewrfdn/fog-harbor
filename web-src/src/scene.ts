import {mat4,vec3} from 'gl-matrix'
import type {P,Actor,Drum,FrameState,Hero,Zombie,Layout,Project} from './contract'
import type {Geometry,ModelNode,Section} from './assets'
import type {Backend,Commands,Draw} from './device'
import {FRAME_SIZE} from './shader'
import {Burst} from './ballistics'
import {bossPose} from './colossus'
import {surgeAt} from './water'
import {fixedDensity} from './display'
import {Stage} from './stage'
import {Prologue} from './prologue'
import {Airlift} from './airlift'
import type {Film} from './cinema'
import type {HarborNav} from './nav'

const TAU=2*Math.PI
const ROOF_Y=32
const clamp=(v:number,a=0,b=1)=>Math.max(a,Math.min(v,b))
function ease(v:number){const t=clamp(v);return t*t*(3-2*t)}
const unit=[1,1,1] as const
const origin=[0,0,0] as const
const identity=[0,0,0,1] as const
const up=[0,1,0] as const
const muzzleTint=[1,.565,.195],impactTint=[1,.296,.063],blastTint=[1,.26,.031],woundTint=[1,.103,.021]
type Bound={x:number,y:number,z:number,r:number,first:number,count:number,mid:number,far:number}
type WorldPiece={name:string,vehicle:number,matrix:mat4,sections:Bound[],room?:number,cover?:boolean}
type Light={x:number,y:number,z:number,color:number[],power:number,radius:number,mode:string,rank:number}
type Item={mesh:number,transform:mat4,a:number,b:number,c:number}
type Casing={x:number,y:number,z:number,vx:number,vy:number,vz:number,yaw:number,roll:number,life:number,red:boolean,bounce:number}
type Seawall={x:number,z:number,nx:number,nz:number,phase:number,period:number}
const vtmp=vec3.create()
function gltf(m:mat4,node:ModelNode){
  return mat4.fromRotationTranslationScale(m,node.rotation||identity,node.translation||origin,node.scale||unit)
}
function bound(section:Section,m:mat4){
  vec3.transformMat4(vtmp,section.center,m)
  return {x:vtmp[0],y:vtmp[1],z:vtmp[2],r:section.radius*Math.max(Math.hypot(m[0],m[1],m[2]),Math.hypot(m[4],m[5],m[6]),Math.hypot(m[8],m[9],m[10])),first:section.first,count:section.count,mid:section.mid??section.count,far:section.far??section.count}
}
function rgb(hex:string){let n=parseInt(hex,16);return [Math.pow((n>>16)/255,2.16),Math.pow(((n>>8)&255)/255,2.16),Math.pow((n&255)/255,2.16)]}
function illumination(x:number,y:number,z:number,color:string,power:number,radius:number,mode='steady'):Light{
  return {x,y,z,color:rgb(color),power,radius,mode,rank:0}
}
const titleActors:[string,number,number][]=[['Patient',-.18,-6.28],['Deputy',2.44,-8.54],['Drifter',-3.79,-10.91],['Runner',-1.68,-8.31],['Clerk',8.3,-13.91],['Rigger',-2.15,-12.14],['Brute',-.87,-11.16]]
const effectNames=new Set(['Sprite','Billow','Rainfall','Bonfire','Contact','Ripple'])
const STILL:Actor={x:0,z:0,yaw:0,stride:0,motion:0,scale:1,hit:0,hp:100,maxHp:100,model:'Ranger'}

export class HarborScene {
  private vp=mat4.create()
  private inv=mat4.create()
  private eye=vec3.create()
  private target=vec3.create()
  private view=mat4.create()
  private projection=mat4.create()
  private frustum=new Float32Array(24)
  private pieces:WorldPiece[]=[]
  // Camera, actors and effects share the current walking plane. Move the
  // complete harbour by the opposite amount, preserving its vertical scale.
  private elevation=0
  private riding=false
  private liftClock=0
  private actors:Record<string,ModelNode>={}
  private meshNames:string[]=[]
  private batches:Item[][]=[]
  private nBatch:number[]=[]
  private locals:mat4[]=[]
  private worldLights:Light[]=[]
  private nearby:Light[]=[]
  private commands:Commands={frame:new Float32Array(FRAME_SIZE),opaque:[],blend:[],bursts:[],transforms:new Float32Array(8192*20),used:0}
  private clock=0
  private endX=109
  private endZ=181.5
  private first=true
  private oldPhase=''
  private zoom=1
  private aspect=1
  private w=1
  private h=1
  private seed=new Float32Array(3200)
  private transparent:boolean[]=[]
  private visual:mat4=mat4.create()
  private playerMatrix=mat4.create()
  private stem=mat4.create()
  private sailor=mat4.create()
  private boatNode?:ModelNode
  private titlePose:Actor[]=[]
  private cabinLights:Light[]=[]
  private cases:Casing[]=[]
  private lastShot=0
  private lastHeroX=0
  private lastHeroZ=0
  private forward=1
  private strafe=0
  private recoil=0
  private intro=false
  private bore=vec3.create()
  private transverse=vec3.create()
  private sideNormal=vec3.create()
  private flare=mat4.create()
  private billboard=mat4.create()
  private detonations:Drum[]=[]
  private muzzle=vec3.create()
  private origins=new WeakMap<object,{x:number,y:number,z:number}>()
  private hotMuzzle=false
  private flashes:Light[]=[]
  private cutaway=false
  private beaches:Seawall[]=[]
  private facingX=.376
  private facingZ=.927
  private focusX=0
  private focusZ=0
  private dpr=1
  private manualHeight=0
  private limit=1
  private cooldown=0
  private lastWidth=0
  private lastHeight=0
  readonly stage:Stage
  filmFrame=0
  private prologue=new Prologue()
  private airlift=new Airlift()
  private flightEcho:Item[]=[]
  private slow=0
  private quick=0
  private renderDt=0
  private shadowsFrom=vec3.create()
  private shadowsTo=vec3.create()
  private lastFilmW=0
  private lastFilmH=0
  private staged:Item[]=[]
  private stagedCount=0
  private splinters:{mesh:number,rest:mat4,start:number,r:number,spin:number,heat:number}[]=[]
  public calls=0
  public triangles=0
  constructor(private geometry:Geometry,private layout:Layout,private canvas:HTMLCanvasElement,public backend:Backend){
    this.stage=new Stage(geometry,layout,(mesh,m,a,b,c,blend)=>{
      const n=this.stagedCount++
      const e=this.staged[n]??(this.staged[n]={mesh,transform:mat4.create(),a,b,c})
      mat4.copy(e.transform,m);e.mesh=mesh;e.a=a;e.b=b;e.c=c
    })
    const city=geometry.harbour
    const rooms=new Map(layout.rooms.map(row=>[row[0],row]))
    for(const node of city.nodes){
      if(node.mesh===undefined)continue
      if(node.name==='RescueBoat'){this.boatNode=node;this.endX=node.translation![0];this.endZ=node.translation![2]}
      const m=gltf(mat4.create(),node)
      const piece:WorldPiece={matrix:m,name:node.name,vehicle:/^(Sedan|Patrol|Tram|Van|Cab|Rescue_|EvacBus)/.test(node.name)?2:1,sections:city.meshes[node.mesh].map(x=>bound(x,m))}
      const cover=node.name.match(/^(Crown|Roof)_(\d+)/)
      if(cover){
        piece.room=layout.rooms.indexOf(rooms.get(+cover[2])!)
        piece.cover=cover[1]==='Crown'
        if(node.name==='Crown_6')piece.vehicle=0
      }
      this.pieces.push(piece)
    }
    for(const node of geometry.cast.nodes){
      this.actors[node.name]=node
      if(node.mesh!==undefined){
        this.meshNames[node.mesh]=node.name
        this.transparent[node.mesh]=effectNames.has(node.name)||/^(LiftGlazing|LiftBlur|LiftTailBlur|Incoming$|Pressure$)/.test(node.name)
        this.batches[node.mesh]=[]
        this.nBatch[node.mesh]=0
      }
    }
    this.locals=geometry.cast.nodes.map(()=>mat4.create())
    this.worldLights=layout.lights.map(a=>illumination(a[0],a[2]+(a[1]>185?ROOF_Y:0),a[1],a[3],a[4],a[5],a[6]))
    this.shoreline()
    for(let i=0;i<this.seed.length;i++)this.seed[i]=Math.random()
    this.seedTitle()
    this.seedFragments()
    this.resize(0,true,false,60)
  }

  // Operate in CSS pixels. The scene can use an adaptive internal resolution independently of HUD.
  private resize(dt:number,high:boolean,mobile:boolean,fps:number,height=0){
    const w=this.w=Math.max(1,this.canvas.clientWidth)
    const h=this.h=Math.max(1,this.canvas.clientHeight)
    this.aspect=w/h
    this.cooldown-=dt
    if(!this.lastWidth||this.lastWidth!==w||this.lastHeight!==h||this.manualHeight!==height){
      this.manualHeight=height
      this.lastWidth=w;this.lastHeight=h;this.limit=1;this.cooldown=2.7
    }
    if(!height&&this.cooldown<=0){
      if(fps>0 && fps<32)this.limit=Math.max(.63,this.limit-.1)
      if(fps>54)this.limit=Math.min(1,this.limit+.045)
      this.cooldown=2.7
    }
    const maxPixels=mobile?(high?1280000:800000):(high?2580000:1350000)
    this.dpr=height?fixedDensity(w,h,height):Math.min(devicePixelRatio||1,mobile?2:1.4,Math.sqrt(maxPixels/(w*h)))*this.limit
    const dw=Math.max(1,Math.round(w*this.dpr)),dh=Math.max(1,Math.round(h*this.dpr))
    if(this.canvas.width!==dw||this.canvas.height!==dh){this.canvas.width=dw;this.canvas.height=dh}
  }
  project:Project=(x,y,z)=>{
    const m=this.vp
    const d=x*m[3]+y*m[7]+z*m[11]+m[15]
    return {x:(1+(x*m[0]+y*m[4]+z*m[8]+m[12])/d)*.5*this.w,y:(1-(x*m[1]+y*m[5]+z*m[9]+m[13])/d)*.5*this.h,visible:d>.12}
  }
  pointer(x:number,y:number,hero:P){
    vec3.transformMat4(vtmp,[x*2/this.w-1,1-y*2/this.h,.35],this.inv)
    const f=(1.2-this.eye[1])/(vtmp[1]-this.eye[1])
    const dx=this.eye[0]+(vtmp[0]-this.eye[0])*f-hero.x
    const dz=this.eye[2]+(vtmp[2]-this.eye[2])*f-hero.z
    const r=Math.max(.01,Math.hypot(dx,dz))
    return {x:dx/r,z:dz/r}
  }
  private seedTitle(){
    const yaw=-.882, x=-4.32,z=4.42
    const loc=(a:number,b:number)=>({x:x+a*Math.cos(yaw)+b*Math.sin(yaw),z:z+b*Math.cos(yaw)-a*Math.sin(yaw)})
    this.titlePose=[{...STILL,...loc(1.06,-2.44),yaw:yaw+Math.PI+.414},...titleActors.map(([model,a,b])=>({...STILL,model,...loc(a,b),yaw:yaw+Math.atan2(1.-a,-b),scale:model==='Brute'?1.51:1.})) ]
    const a=loc(2.78,-3.37),b=loc(-.37,-8.11)
    this.cabinLights=[illumination(a.x,2.74,a.z,'acd4ee',4.6,5.7),illumination(b.x,2.12,b.z,'f28d66',7.1,6.9)]
  }
  private camera(s:FrameState,dt:number){
    const p=s.hero
    const reset=this.oldPhase!==s.phase
    const dx=p.x-this.lastHeroX,dz=p.z-this.lastHeroZ,travel=Math.hypot(dx,dz)
    this.lastHeroX=p.x
    this.lastHeroZ=p.z
    this.hotMuzzle=p.flash>0||s.streaks.some(r=>r.age<(r.style==='shotgun'?.079:r.style==='gatling'?.042:.063))
    if(reset){
      this.forward=1;this.strafe=0;this.recoil=0
      this.cases.length=0;this.lastShot=0
    }
    else if(s.page==='play'){
      if(travel>.001){
        const c=Math.cos(p.yaw),sn=Math.sin(p.yaw)
        this.forward=(sn*dx+c*dz)/travel
        this.strafe=(c*dx-sn*dz)/travel
      }
      this.recoil=Math.max(0,this.recoil-dt*1.23)
      if(p.shotNumber!==this.lastShot)this.recoil=p.weapon==='shotgun'?.185:p.weapon==='gatling'?.052:.097
    }
    this.intro=s.phase==='title'
    const portrait=this.aspect<1
    let fov=42.5
    if(this.intro){
      const yaw=-.882, c=Math.cos(yaw),a=Math.sin(yaw)
      const wobble=.22*Math.sin(this.clock*.24)
      const lateral=portrait?.72:0
      vec3.set(this.eye,-4.32+wobble*c,1.71+.093*Math.cos(this.clock*.24),4.42-wobble*a)
      vec3.set(this.target,-4.32-a*9+lateral*c,.88,4.42-c*9-lateral*a)
      fov=portrait?64:49
      this.focusX=this.target[0];this.focusZ=this.target[2]
    }else{
      this.focusX=p.x;this.focusZ=p.z
      const a=(reset||this.first)?1:1-Math.exp(-dt*9.7)
      this.target[0]+=(p.x+.76*Math.sin(p.yaw)-this.target[0])*a
      this.target[1]=.62
      this.target[2]+=(p.z+.76*Math.cos(p.yaw)-this.target[2])*a
      const shake=s.page==='play'&&s.settings.shake!==false?s.shake:0
      const jitter=()=>shake*(Math.random()*2-1)
      vec3.set(this.eye,this.target[0]+6.25+jitter(),17.5+jitter()*.4,this.target[2]+15.4+jitter())
      this.zoom+=(s.settings.zoom-this.zoom)*a
      fov*=this.zoom
      if(portrait)fov=Math.min(68,Math.max(52,fov*1.28))
    }
    if(s.lift){
      const t=s.lift
      if(t<1.35){
        vec3.set(this.eye,120.67+.28*t,2.26,145.49+.48*t)
        vec3.set(this.target,123.41,1.34,149.42)
        fov=39
      }else if(this.riding){
        const wide=ease((t-.92)/3.98)
        vec3.set(this.eye,130.6+23*wide,2.13+4*wide,172.02-18*wide)
        vec3.set(this.target,128,1.29-2.3*wide,181.5)
        fov=44+8*wide
      }else{
        const a=ease((t-5.1)/.9)
        vec3.set(this.target,128,.62,211)
        vec3.set(this.eye,152-17.75*a,35-17.5*a,245-18.6*a)
        fov=50*(1-a)+42.5*this.zoom*a
      }
      if(portrait){
        const end=ease((t-5.1)/.9)
        fov=Math.min(86,fov*1.5)*(1-end)+Math.min(68,Math.max(52,42.5*this.zoom*1.28))*end
      }
    }
    this.first=false;this.oldPhase=s.phase
    mat4.lookAt(this.view,this.eye,this.target,up)
    mat4.perspective(this.projection,fov*Math.PI/180,this.aspect,.12,s.lift?225:this.elevation?160:this.intro?136:82)
    mat4.multiply(this.vp,this.projection,this.view)
    mat4.invert(this.inv,this.vp)
    this.planes()
    const frame=this.commands.frame
    frame.fill(0,56,64)
    frame.set(this.vp)
    frame.set(this.eye,16)
    frame[19]=this.clock
    frame.set([p.x,this.elevation,p.z,s.found===6&&(!s.lift||s.lift>=.47)?1:0],20)
    frame.set([this.facingX,this.facingZ,this.intro||s.lift?1:0,0],24)
    frame.set([this.canvas.width,this.canvas.height,s.settings.high?1:0,0],28)
    frame.set([Math.sin(p.yaw)*.967,-.249,Math.cos(p.yaw)*.967,p.flash],32)
    mat4.lookAt(this.view,[this.focusX-18,31,this.focusZ-16],[this.focusX,1,this.focusZ],up)
    mat4.ortho(this.projection,-22,22,-22,22,.1,73.)
    mat4.multiply(this.view,this.projection,this.view)
    frame.set(this.view,40)
  }
  private planes(){
    const m=this.vp
    for(let n=0;n<6;n++){
      const sign=n%2?1:-1, row=n>>1
      const a=m[3]+sign*m[row], b=m[7]+sign*m[row+4], c=m[11]+sign*m[row+8]
      const d=m[15]+sign*m[row+12]
      const k=1/Math.hypot(a,b,c),idx=n*4
      this.frustum[idx]=a*k;this.frustum[idx+1]=b*k;this.frustum[idx+2]=c*k;this.frustum[idx+3]=d*k
    }
  }
  private visible(x:number,y:number,z:number,r:number){
    const f=this.frustum
    for(let i=0;i<24;i+=4)if(x*f[i]+y*f[i+1]+z*f[i+2]+f[i+3] < -r)return false
    return true
  }
  private matrix(m:mat4,a=0,b=0,c=0,d=0){
    const dst=this.commands.transforms
    const offset=this.commands.used++
    const i=20*offset
    dst.set(m,i);dst[i+16]=a;dst[i+17]=b;dst[i+18]=c;dst[i+19]=d
    return offset
  }
  private wharf(s:FrameState,stage?:Stage){
    // The distant harbour traffic stays in the world. The extraction film
    // owns the victory camera; the survivor remains at the landing zone.
    const ending=stage&&stage.name!=='arrival'
    const wide=ending&&(stage.name==='fallout'||stage.time>=14.67)
    const scenic=ending&&(wide||stage.time>=10.56)
    const dx=stage?0:(ease(1-s.time/92)-1)*95.
    const throttle=Math.sin(Math.PI*clamp(1-s.time/92))
    this.commands.frame.set([this.endX+dx,this.endZ,throttle,0],36)
    this.cutaway=false
    for(const p of this.pieces){
      if((stage||!this.intro)&&p.name.startsWith('MenuDistant'))continue
      if(stage&&stage.name==='arrival'&&stage.handoff<.6&&(p.name==='Crown_6'||p.name==='Shelter_06'))continue
      if(ending&&p.name==='Lock_06'&&stage.tier<2){
        const {first,count}=this.geometry.harbour.mobileSea
        this.commands.opaque.push({kit:false,instances:1,first,count,offset:this.matrix(p.matrix,p.vehicle)})
        continue
      }
      if(scenic&&p.vehicle===2&&stage.tier<2&&Math.hypot(this.eye[0]-p.matrix[12],this.eye[2]-p.matrix[14])>137)continue
      if(p.room!==undefined && (!this.intro||(stage?.name==='arrival'&&stage.handoff>=.6))){
        const r=this.layout.rooms[p.room]
        const x=Math.abs(this.focusX-r[1]),z=this.focusZ-r[2]
        if(r[0]===6){
          if(x<=11&&z<=3.81&&z>=-13.4){this.cutaway=true;continue}
        }else if(p.cover?(x<12.8&&z>=-10.8&&z<=13.6):(x<=17.2&&Math.abs(z)<=16))continue
      }
      const ferry=p.name==='RescueBoat'
      const dy=p.name==='FreightLift'?(ending?ROOF_Y:0):-this.elevation
      let block=-1,previous:Draw|undefined
      if(ferry && this.boatNode){
        gltf(this.sailor,this.boatNode)
        this.sailor[12]+=dx;this.sailor[13]+=.07*Math.sin(this.clock)
        mat4.rotateY(this.sailor,this.sailor,Math.PI)
        mat4.rotateX(this.sailor,this.sailor,.012*Math.sin(this.clock*.8))
        mat4.rotateZ(this.sailor,this.sailor,.021*Math.cos(this.clock*.63))
      }
      for(const k of p.sections){
        // The water grid shares the Lock_06 mesh with the concrete deck.
        // Its offline section bounds are flat at mean sea level.
        const margin=p.name==='Lock_06'&&k.y<-.55?3.42:.05
        if(!this.visible(k.x+(ferry?dx:0),k.y+dy,k.z,k.r+margin))continue
        let count=k.count
        if(ending&&p.name!=='Lock_06'){
          const distance=Math.hypot(k.x-this.eye[0],k.z-this.eye[2])-k.r*.42
          const farStart=stage.tier===2?270:stage.tier===1?140:97
          const midStart=stage.tier===2?124:stage.tier===1?74:47
          if(distance>farStart)count=k.far
          else if(distance>midStart)count=k.mid
          if(!count)continue
        }
        if(block===-1){
          block=this.matrix(ferry?this.sailor:p.matrix,p.vehicle)
          this.commands.transforms[block*20+13]+=dy
        }
        if(previous && previous.first+previous.count===k.first){previous.count+=count;continue}
        previous={kit:false,first:k.first,count,instances:1,offset:block}
        this.commands.opaque.push(previous)
      }
    }
  }
  private hiddenShopFX(x:number,y:number,z:number){
    return this.cutaway&&y>4&&Math.abs(x-40)<5.1&&Math.abs(z+9)<2.2
  }


  private instance(mesh:number,m:mat4,a=0,b=0,c=0){
    const n=this.nBatch[mesh]++
    const list=this.batches[mesh]
    let item=list[n]
    if(!item){
      item={mesh,transform:mat4.create(),a,b,c}
      list.push(item)
    }
    mat4.copy(item.transform,m);item.a=a;item.b=b;item.c=c
  }
  private simple(name:string,x:number,y:number,z:number,yaw=0,scale=1,tilt=0,power=0,extra=0){
    if(!this.visible(x,y,z,Math.max(.42,scale*1.7)))return
    const m=this.visual
    mat4.fromYRotation(m,yaw)
    m[12]=x;m[13]=y;m[14]=z
    if(tilt)mat4.rotateX(m,m,tilt)
    if(scale!==1)mat4.scale(m,m,[scale,scale,scale])
    this.instance(this.actors[name].mesh!,m,0,power,extra)
  }
  private flush(){
    for(let i=0;i<this.batches.length;i++){
      const n=this.nBatch[i]
      if(!n)continue
      const offset=this.commands.used
      for(let j=0;j<n;j++){
        const e=this.batches[i][j]
        this.matrix(e.transform,e.a,e.b,e.c)
      }
      const out=this.transparent[i]?this.commands.blend:this.commands.opaque
      for(const section of this.geometry.cast.meshes[i])out.push({kit:true,instances:n,first:section.first,count:section.count,offset})
    }
  }
  private body(a:Actor,h:Hero|undefined,z:Zombie|undefined,pose:number){
    const dead=z?.dead||0
    if(!this.visible(a.x,1,a.z,z?.boss?4.2:2.6))return
    const m=this.playerMatrix
    const root=this.actors[a.model]
    if(!root)return
    const hero=a.model==='Ranger'
    const heavy=z?.boss?bossPose(z):null
    const t=this.intro?this.clock*1.65+pose*5:a.stride
    const swing=a.motion*Math.sin(t)
    const rush=z?.telegraph||0
    const collapse=ease(dead/.32)
    const sink=ease((dead-3.54)/.69)
    const walk=this.intro?.04:a.motion
    mat4.fromYRotation(m,a.yaw)
    m[12]=a.x;m[13]=.079+collapse*.131-.78*sink;m[14]=a.z
    if(dead>0)mat4.rotateX(m,m,-1.53*collapse)
    if(a.scale!==1)mat4.scale(m,m,[a.scale,a.scale,a.scale])
    this.simple('Contact',a.x,.096,a.z,0,a.scale*(heavy?1.94:1))
    const drive=(k:number,parent:mat4)=>{
      const node=this.geometry.cast.nodes[k],q=this.locals[k],name=node.name
      const weapon=h?.weapon||'rifle'
      if(name==='Shotgun'&&weapon!=='shotgun'||name==='Gatling'&&weapon!=='gatling'||name==='Rifle'&&weapon!=='rifle'||name==='Flash'&&!h)return
      const part=name.substring(a.model.length)
      gltf(q,node)
      if(heavy){
        if(part==='Spine')q[13]=heavy.height
        const r=part==='Spine'?heavy.spine:part==='Head'?heavy.head:part==='ArmL'?heavy.armL:part==='ArmR'?heavy.armR:null
        if(r){
          mat4.rotateY(q,q,r.y)
          mat4.rotateX(q,q,r.x)
          mat4.rotateZ(q,q,r.z)
        }else{
          const angle=part==='ForearmL'?heavy.forearmL:part==='ForearmR'?heavy.forearmR:
            part==='ThighL'?heavy.thighL:part==='ThighR'?heavy.thighR:part==='ShinL'?heavy.shinL:part==='ShinR'?heavy.shinR:0
          mat4.rotateX(q,q,angle)
        }
      }else if(part==='Spine'){
        q[13]+=.054*Math.abs(swing)
        let lean=hero?(h?.sprint?.23:.01)-this.recoil-a.hit:(z?.kind==='runner'?.33:.19)-a.hit*2.6+(rush?.45:0)
        if(this.intro)lean=hero?-.062+.018*Math.sin(t):.38+.094*Math.sin(t)
        mat4.rotateX(q,q,lean)
        mat4.rotateZ(q,q,this.intro&&!hero?.16*Math.sin(.7*t):swing*.094)
        if(this.intro)mat4.rotateY(q,q,.08*Math.sin(t*.51))
      }else if(part.startsWith('Thigh')){
        const side=part.endsWith('L')?1:-1
        const mag=this.intro?(hero?.285:.31*Math.sign(Math.cos(pose*2.1))):swing*(hero?1:.55)
        if(hero&&!this.intro){
          mat4.rotateZ(q,q,side*mag*this.strafe)
          mat4.rotateX(q,q,side*mag*this.forward)
        }else mat4.rotateX(q,q,side*mag)
      }else if(part.startsWith('Shin')){
        mat4.rotateX(q,q,Math.max(0,Math.cos(t)*(part.endsWith('L')?-1:1))*walk*.63)
      }else if(!hero && part.startsWith('Arm')){
        const ext=z?.windup?.63:0
        const lean=this.intro?-.72+.34*Math.sin(t):-.49-ext
        mat4.rotateX(q,q,lean+swing*(part.endsWith('L')?-.41:.36))
      }else if(!hero && part==='Head'){
        mat4.rotateX(q,q,-.236)
        mat4.rotateZ(q,q,.17*Math.sin(.63*t+.391*pose))
      }else if(name==='Rifle'||name==='Shotgun'||name==='Gatling'){
        q[14]=.115-this.recoil*.65
      }else if(name==='Flash'){
        q[14]=weapon==='gatling'?1.66:1.4
        mat4.rotateZ(q,q,t+this.clock*73.)
        const sc=weapon==='shotgun'?1.17:weapon==='gatling'?.71:.79
        mat4.scale(q,q,[sc,sc,sc])
      }
      if(hero&&this.riding){
        const low=1-ease((this.liftClock-4.4)/.6)
        const reach=ease((this.liftClock-.04)/.44)*(1-ease((this.liftClock-.65)/.62))
        if(part==='ArmL')mat4.rotateX(q,q,.96*low-1.2*reach)
        if(part==='ArmR')mat4.rotateX(q,q,.86*low)
        if(name==='Rifle'||name==='Shotgun'||name==='Gatling'){
          q[12]=.09+.23*low;q[13]=.44+.034*low;q[14]=.115+.042*low
          mat4.rotateY(q,q,.18*low)
          mat4.rotateX(q,q,1.1*low)
        }
      }
      mat4.multiply(q,parent,q)
      if(name==='Flash'){
        vec3.set(this.muzzle,q[12],q[13],q[14])
        if(!this.hotMuzzle)return
      }
      if(heavy&&!dead){
        if(part==='Spine'){
          vec3.transformMat4(vtmp,[.26,.84,.55],q)
          this.lamp(vtmp[0],vtmp[1],vtmp[2],3.6,woundTint,heavy.wound*2.06)
        }else if(part==='ForearmR'&&z?.boss?.assault==='投掷'){
          mat4.translate(this.stem,q,[.016,-.94,.19])
          this.instance(this.actors.Breaker.mesh!,this.stem)
        }
      }
      if(node.mesh!==undefined)this.instance(node.mesh,q,0,0,a.hit*2.12)
      if(node.children)for(const i of node.children)drive(i,q)
    }
    if(root.children)for(const i of root.children)drive(i,m)
  }
  private brass(s:FrameState,dt:number,mobile:boolean){
    // Rendering independent of the run's random stream. Bound the pool on a phone.
    const h=s.hero,cases=this.cases
    if(h.shotNumber!==this.lastShot){
      this.lastShot=h.shotNumber
      const x=Math.sin(h.yaw),z=Math.cos(h.yaw)
      const v=1.92+Math.random()*1.44,u=-1.42+Math.random()
      if(cases.length>=(mobile?21:59))cases.shift()
      cases.push({x:h.x+x*.511-z*.235,y:1.36,z:h.z+z*.511+x*.235,
        vx:-v*z+u*x,vy:1.51+Math.random()*1.35,vz:v*x+u*z,yaw:h.yaw,roll:0,bounce:0,
        life:h.weapon==='gatling'?2.14:3.79,red:h.weapon==='shotgun'})
    }
    const delta=s.page==='play'?Math.min(.055,dt):0
    for(let i=cases.length-1;i>=0;i--){
      const shell=cases[i]
      shell.life-=delta
      if(shell.life<=0){cases.splice(i,1);continue}
      if(shell.bounce<3){
        shell.vy-=14.6*delta
        shell.x+=shell.vx*delta;shell.z+=shell.vz*delta;shell.y+=shell.vy*delta
        shell.yaw+=16*delta;shell.roll+=22*delta
        if(shell.y<.105){
          shell.y=.105
          shell.vy*=-.29;shell.vx*=.57;shell.vz*=.57
          shell.bounce++
          if(shell.bounce===3)shell.roll=0
        }
      }
      this.simple(shell.red?'ShellRed':'ShellCase',shell.x,shell.y,shell.z,shell.yaw,Math.min(1,shell.life*2.7),shell.roll)
    }
  }
  private lamp(x:number,y:number,z:number,radius:number,color:number[],power:number){
    if(power<.015||!this.visible(x,y,z,radius))return
    const rank=power/(1+.021*((x-this.focusX)**2+(z-this.focusZ)**2))
    this.flashes.push({x,y,z,radius,color,power,mode:'flash',rank})
  }
  private shine(asset:'Billow'|'WarningRing',m:mat4,age:number,power:number,seed:number,role:number){
    const mesh=this.actors[asset].mesh!
    const offset=this.matrix(m,age,power,seed,role)
    const list=this.commands.bursts
    for(const section of this.geometry.cast.meshes[mesh]){
      const last=list[list.length-1]
      if(last&&last.first===section.first&&last.offset+last.instances===offset)last.instances++
      else list.push({kit:true,instances:1,first:section.first,count:section.count,offset})
    }
  }
  private pulse(x:number,y:number,z:number,dx:number,dy:number,dz:number,width:number,length:number,
                age:number,power:number,seed:number,role:number){
    if(power<.001||!this.visible(x,y,z,(width+length)*.5))return
    // The long dimension always coincides with the bore. Rotate around it
    // toward the lens so the tracer does not vanish when fired up the street.
    const axis=this.bore, side=this.transverse, normal=this.sideNormal
    vec3.set(axis,dx,dy,dz)
    vec3.normalize(axis,axis)
    vec3.set(normal,this.eye[0]-x,this.eye[1]-y,this.eye[2]-z)
    vec3.cross(side,normal,axis)
    if(vec3.squaredLength(side)<.00001)vec3.set(side,1,0,0)
    vec3.normalize(side,side)
    vec3.cross(normal,axis,side)
    const m=this.flare
    mat4.set(m,side[0]*width,side[1]*width,side[2]*width,0,
      normal[0],normal[1],normal[2],0,axis[0]*length,axis[1]*length,axis[2]*length,0,
      x,y,z,1)
    this.shine('Billow',m,age,power,seed,role)
  }
  private reticle(at:P,r:number,size:number,age:number,flying:boolean){
    if(!this.visible(at.x,.14,at.z,r))return
    for(const dial of [false,true]){
      const x=dial?Math.max(.03,r*size):r
      const m=this.flare
      mat4.fromYRotation(m,age*(dial?(flying?-4.25:-2.63):(flying?2.63:1.42)))
      mat4.scale(m,m,[x,x,x])
      m[12]=at.x;m[13]=.143;m[14]=at.z
      this.shine('WarningRing',m,age,1,0,Burst.warning)
    }
  }
  private shock(x:number,y:number,z:number,radius:number,life:number,mobile:boolean){
    const progress=clamp(1-life/.44), m=this.flare, at=1-(1-progress)**2
    const span=Math.max(.1,radius*2.29*at)
    mat4.fromScaling(m,[span,1,span])
    m[12]=x;m[13]=Math.max(.143,y);m[14]=z
    this.shine('Billow',m,progress,(1-progress)*.73,0,Burst.shock)
    const n=mobile?5:8
    for(let j=0;j<n;j++){
      const a=TAU*j/n+this.seed[118+j]*.17
      this.simple('Billow',x+Math.sin(a)*radius*at,y+.18+at*(.2+.61*this.seed[127+j]),
        z+Math.cos(a)*radius*at,0,.46+progress*2.12,-.73,4,1-ease(progress))
    }
  }
  private gunfire(s:FrameState){
    const hero=s.hero
    let previousVolley=-1
    for(const ray of s.streaks){
      const rotary=ray.style==='gatling', scatter=ray.style==='shotgun'
      const aim=ray.aim??ray.yaw, fwdX=Math.sin(aim), fwdZ=Math.cos(aim)
      const muzzleLength=rotary?1.66:1.4
      let m=this.origins.get(ray)
      // At a low rendering rate, multiple 60 Hz simulation steps may precede
      // the first draw. Preserve one luminous frame without slowing the shot.
      const age=m?ray.age:Math.min(.012,ray.age)
      if(!m){
        const current=Math.cos(aim-hero.yaw)>.97
        m=current?{x:ray.x+this.muzzle[0]-hero.x,y:this.muzzle[1],z:ray.z+this.muzzle[2]-hero.z}:
          {x:ray.x+muzzleLength*fwdX+.09*fwdZ,y:1.476,z:ray.z+muzzleLength*fwdZ-.09*fwdX}
        this.origins.set(ray,m)
      }
      const seed=ray.seed*7
      if(age<.084&&(!scatter||previousVolley!==ray.age)){
        previousVolley=ray.age
        const size=(scatter?3.11:rotary?1.92:2.36)*2.52
        this.pulse(m.x,m.y,m.z,fwdX,0,fwdZ,size,size,age,scatter?1.13:rotary?.73:1,seed,Burst.muzzle)
        const left=(scatter?.092:rotary?.055:.076)-age
        this.lamp(m.x,m.y,m.z,6.82,muzzleTint,(scatter?21:rotary?8.4:15.5)*ease(left/.062))
      }
      // Collision and the weapon's optical range were resolved at firing time.
      const reach=ray.reach
      const dx=ray.x+Math.sin(ray.yaw)*reach-m.x, dz=ray.z+Math.cos(ray.yaw)*reach-m.z
      const dy=1.22-m.y
      if(dx*fwdX+dz*fwdZ<.1)continue
      const gain=scatter?.12+.24*((ray.seed*19.37)%1):rotary?.64:1
      this.pulse(m.x+dx*.5,m.y+dy*.5,m.z+dz*.5,dx,dy,dz,1.65,Math.hypot(dx,dy,dz),age,gain,seed,Burst.streak)
    }
    for(const shot of s.shots){
      const age=shot.age??0
      if(age<.039)continue
      const dx=Math.sin(shot.yaw),dz=Math.cos(shot.yaw),scatter=shot.style==='shotgun'
      const drift=1-clamp(age/.317)
      this.pulse(shot.x-dx*.39+dz*.09*drift,1.22+.247*drift,shot.z-dz*.39-dx*.09*drift,
        dx,0,dz,.88,scatter?.91:1.62,0,scatter?.57:.94,0,Burst.tip)
    }
  }
  private barrelCard(x:number,y:number,z:number,size:number,seed:number,role:number,age:number){
    const m=this.flare
    if(role>=8)mat4.fromScaling(m,[size,1,size])
    else mat4.scale(m,this.billboard,[size,1,size])
    m[12]=x;m[13]=y;m[14]=z
    if(role===Burst.blast)this.shine('Billow',m,age,1-ease(age/.19),seed,Burst.blast)
    else this.instance(this.actors.Billow.mesh!,m,-seed,role,age)
  }
  private barrelSparks(x:number,z:number,age:number,seed:number,mobile:boolean){
    // Integrate horizontal drag analytically so a slow frame or a pause never
    // changes a spark's trajectory. Its bright point is at local Z = .36.
    const noise=this.seed,base=Math.floor(seed*(noise.length-36*6))
    const drag=Math.exp(-3.2*age)
    for(let j=0;age<.85&&j<(mobile?18:36);j++){
      const i=base+6*j
      const life=.32+.53*noise[i]
      if(age>=life)continue
      const a=seed*TAU+j*2.4+.76*noise[i+1],sx=Math.sin(a),sz=Math.cos(a)
      const kick=10+17.5*noise[i+2],lift=2.5+8.6*noise[i+3]
      const r=.18+kick*(1-drag)/3.2,h=.83+age*(lift-10.5*age)
      if(h<.13)continue
      const vr=kick*drag,vy=lift-21*age,speed=Math.hypot(vr,vy)
      const length=clamp(.092*speed,1,2.5)*Math.min(1,.14+age*14)
      const back=.36*length/speed,center=r-vr*back
      const gain=(.82+.47*noise[i+4])*(1-ease((age/life-.34)/.66))
      this.pulse(x+sx*center,h-vy*back,z+sz*center,sx*vr,vy,sz*vr,
        .16+.16*noise[i+5],length,age,gain,noise[i+4],Burst.spark)
    }
    // A slower updraft carries tiny glowing flakes through the cooling smoke.
    for(let j=0;j<(mobile?8:16);j++){
      const i=base+6*j,t=age-.19-.39*noise[i+2],life=.64+.74*noise[i+3]
      if(t<=0||t>=life)continue
      const a=TAU*noise[i+1]+.16*Math.sin(6*t+j)
      const r=(.61+2.67*noise[i])*(1-Math.exp(-7*(t+.13)))
      const size=.16+.18*noise[i+1],m=this.flare
      mat4.scale(m,this.billboard,[size,1,size])
      m[12]=x+r*Math.sin(a)+t*.84;m[13]=.53+t*(1.74+2.6*noise[i+4]);m[14]=z+r*Math.cos(a)
      const glow=ease(t/.1)*(1-ease((t/life-.48)/.52))*(.78+.22*Math.sin(23*t+j))
      this.shine('Billow',m,t,glow,noise[i],Burst.ember)
    }
  }
  private barrelLayers(mobile:boolean){
    // The shared Billow mesh lies in local XZ. Turn Z up the screen and
    // batch each layer across the whole chain so a ground ring never paints
    // over another barrel's rising fireball.
    mat4.targetTo(this.billboard,this.eye,this.target,up)
    mat4.rotateX(this.billboard,this.billboard,-Math.PI/2)
    for(let role=9;role>=6;role--)for(const {x,z,age} of this.detonations){
      const seed=Math.abs(x*.294+z*.584)%1
      if(role===9){
        if(age<2.35)this.barrelCard(x,.13,z,5,seed,role,age)
      }else if(role===8){
        if(age<.5)this.barrelCard(x,.18,z,2.42*(.56+5.36*(1-(1-age/.5)**2)),seed,role,age)
      }else if(role===7){
        const n=mobile?5:8,noise=this.seed,base=Math.floor(seed*(noise.length-8*5))
        for(let j=0;j<n;j++){
          const i=base+5*j,t=age-.055*noise[i]
          if(t<0||t>=2.35)continue
          const a=TAU*(seed+(j+.8*noise[i+1])/n)
          const spread=1-(1-clamp(t/.3))**3,drift=clamp((t-.26)/2.09)
          const r=(1.2+1.05*noise[i+2])*spread+.46*drift
          const h=.75+(.55+1.2*noise[i+3])*spread+(2.4+1.35*noise[i+2])*drift
          const size=.43+(2.97+1.8*noise[i+4])*(1-(1-clamp(t/.15))**2)+1.45*drift
          this.barrelCard(x+r*Math.sin(a)+1.36*drift,h,z+r*Math.cos(a),size,noise[i+1],role,t)
        }
      }else{
        if(age<1)this.barrelCard(x,.96+.64*ease(age/.24)+age*1.25,z,1.6+4.9*(1-(1-clamp(age/.16))**2),seed,role,age)
        if(age<.19)this.barrelCard(x,1.2,z,8.6+2*ease(age/.12),seed,Burst.blast,age)
        if(age<1.96)this.barrelSparks(x,z,age,seed,mobile)
      }
    }
  }
  private scenery(s:FrameState,mobile:boolean){
    this.detonations.length=0
    for(const p of s.props){
      const x=p.x,z=p.z
      if(!this.visible(x,.9,z,p.spent&&p.age<2.41?9:1.58))continue
      if(!p.spent){
        const primed=p.fuse>=0
        const blink=primed?.66+.34*Math.sin(39*p.fuse):0
        this.simple(p.kind==='barrel'?'OilBarrel':'SupplyCrate',x,.092,z,p.yaw,1,0,0,blink)
        this.simple('Contact',x,.108,z,0,p.kind==='barrel'?1.07:1.22)
        if(primed){
          this.pulse(x,1.353,z,0,1,0,2.4,2.4,p.fuse,blink,0,Burst.fuse)
          this.lamp(x,1.451,z,3.8,blastTint,7*blink)
        }
        continue
      }
      if(p.kind!=='barrel')continue
      const age=p.age, seed=Math.abs(x*.294+z*.584)
      this.simple('CharredDrum',x,.092,z,p.yaw)
      this.simple('Contact',x,.109,z,p.yaw,1.42)
      if(age>=2.41)continue
      this.detonations.push(p)
      if(age<1.08){
        const fade=ease(age/.32)
        const energy=88*Math.exp(-age*17)+14*(1-ease((age-.16)/.92))
        this.lamp(x,1.36,z,13.5,[1,.68-.596*fade,.279-.272*fade],energy)
      }
      if(age<1.26){
        const fragments=mobile?5:8
        for(let j=0;j<fragments;j++){
          const a=TAU*j/fragments+seed
          const r=.26+age*(1.73+8.87*this.seed[920+j])
          const h=.58+age*(.95+6.75*this.seed[942+j])-9.463*age*age
          if(h<.131)continue
          this.simple('DrumPetal',x+r*Math.sin(a),h,z+r*Math.cos(a),a+age*7.8,
            1.31+.83*this.seed[893+j],age*(12+3*j))
        }
      }
    }
    if(this.detonations.length)this.barrelLayers(mobile)
  }
  private shoreline(){
    // Sample only exposed faces. Leave the ferry landing, crossing and walkways
    // free of spray and keep its origins on the water side of each railing.
    const wall=(x:number,z:number,nx:number,nz:number)=>{
      const v=Math.sin(x*95.737+z*427.24)*3287.78
      const w=Math.cos(x*472.24+z*65.71)*917.19
      const slip=.473*Math.sin(x*20.38+z*31.76)
      this.beaches.push({x:x+nz*slip,z:z+nx*slip,nx,nz,phase:v-Math.floor(v),period:.91+.32*(w-Math.floor(w))})
    }
    for(let x=-197;x<197;x+=1.45)if(Math.abs(x-128)>4.2)wall(x,154.67,0,1)
    for(const side of [-1,1]){
      for(let x=-27.66;x<27.71;x+=1.23)if(Math.abs(x)>4.61)wall(128+x,211+24*side,0,side)
      for(let z=-23.66;z<23.71;z+=1.25)if(Math.abs(z)>3.76)wall(128+28*side,211+z,side,0)
    }
  }
  private spray(mobile:boolean){
    if(this.focusZ<127)return
    const t=this.clock
    for(const spot of this.beaches){
      const {x,z,nx,nz,phase,period}=spot
      if((x-this.focusX)**2+(z-this.focusZ)**2>1024||!this.visible(x,.36,z,3))continue
      if(mobile&&phase<.22)continue
      const age=(t+period*phase)%period
      const pressure=surgeAt(x+nx*.49,z+nz*.49,t-age)
      if(pressure<.24)continue
      const strength=ease((pressure-.16)/1.03)
      const lift=(2.36+(1.82+.96*phase)*strength)*age-4.905*age*age
      const drift=.18+age*(.54+phase*.61)
      const size=(1.11+strength*1.27)*(.72+age)
      this.simple('Billow',x+nx*drift+.48*age,-.591+lift,z+nz*drift,.385,size,.83,5,age/period)
    }
  }
  private gusts(mobile:boolean){
    if(this.focusZ>156)return
    const n=mobile?23:54,seed=this.seed
    for(let i=0;i<n;i++){
      const p=3*i+153
      const u=seed[p]*46,v=seed[p+2]*38,t=this.clock*(.86+.19*seed[p])+seed[p+1]*11
      const wind=.58+.41*Math.sin(t*.69)+.19*Math.sin(this.clock*.38)
      const gust=Math.max(0,Math.sin(t*1.2+v))**4
      const x=(u+1.27*t+.89*wind-this.focusX+460)%46+this.focusX-23
      const z=(v+.28*t+.45*Math.sin(t*1.21)-this.focusZ+380)%38+this.focusZ-19
      if(z>151||Math.abs(x)>198)continue
      const y=.128+gust*(.26+.54*wind)+.041*Math.abs(Math.sin(t*3.01))
      this.simple(i%8===1?'Gazette':i%3===0?'Receipt':'Leaf',x,y,z,v+t*.71+wind,.91+.22*Math.sin(u),.127*Math.sin(t*2.3)+gust*Math.sin(t*6.3))
    }
  }
  private effects(s:FrameState,mobile:boolean,dt:number){
    const t=this.clock
    this.flashes.length=0
    if(!this.intro){
      this.body(s.hero,s.hero,undefined,0)
      this.brass(s,dt,mobile)
      let id=1
      for(const z of s.zombies)this.body(z,undefined,z,id++)
      for(const g of s.gears)if(!g.got){
        const locked=g.id===s.lockedGear&&!s.guardianSlain
        this.simple('Cog',g.x,1+Math.sin(t*3.5)*.13,g.z,t*1.96,1,.78,locked?-1:0)
      }
      for(const p of s.packs)if(!p.used&&s.phase!=='hold')this.simple(['Medic','Shells','Ammo'][p.kind],p.x,.094,p.z,.21*Math.cos(p.x))
      const heavy=s.boss, b=heavy?.boss
      if(heavy&&b&&b.assault&&heavy.telegraph>0){
        const elapsed=Math.max(0,b.duration-heavy.telegraph)
        this.reticle(b.warning,b.radius,.21+.75*clamp(elapsed/Math.max(.001,b.duration)),elapsed,false)
      }
      for(const rock of s.rocks){
        this.reticle(rock.target,rock.extent,1-clamp(rock.age/rock.travel),rock.age,true)
        this.simple('Contact',rock.x,.106,rock.z,0,.64+rock.y*.052)
        const m=this.stem
        mat4.fromYRotation(m,rock.age*2.88)
        mat4.rotateX(m,m,rock.age*4.5);mat4.rotateZ(m,m,rock.age*2.6)
        m[12]=rock.x;m[13]=rock.y;m[14]=rock.z
        this.instance(this.actors.Breaker.mesh!,m)
      }
      this.gunfire(s)
      if(s.phase!=='hold')this.scenery(s,mobile)
      for(const f of s.fx){
        if(f.type==='xp')this.simple('Shard',f.x,f.y,f.z,f.yaw,f.scale)
        if(f.type==='pool')this.simple('Pool',f.x,f.y,f.z,f.yaw,f.scale)
        if(f.type==='blood')this.simple('Drop',f.x,f.y,f.z,f.yaw,f.scale,t*15)
        if(f.type==='spark')this.simple(f.scale<.61?'Splinter':'Cinder',f.x,f.y,f.z,f.yaw,f.scale*1.39,t*5)
        if(f.type==='smash')this.shock(f.x,f.y,f.z,f.scale,f.life,mobile)
        if(f.type==='strike'){
          const dx=Math.sin(f.yaw),dz=Math.cos(f.yaw)
          this.pulse(f.x+dx*.079,f.y,f.z+dz*.079,0,1,0,1.68,1.68,.085-f.life,1.25,f.yaw,Burst.strike)
          this.lamp(f.x+dx*.34,f.y,f.z+dz*.34,2.7,impactTint,10.2*clamp(f.life/.085)**2)
        }
      }
    }else this.titlePose.forEach((a,i)=>this.body(a,undefined,undefined,i))
    let i=0
    for(const anchor of this.layout.steam){
      i++
      const a=this.elevation||anchor[1]>185?[anchor[0],anchor[1],anchor[2]+(anchor[1]>185?ROOF_Y:0)-this.elevation,anchor[3]]:anchor
      if((a[0]-this.focusX)**2+(a[1]-this.focusZ)**2>1560)continue
      if(this.hiddenShopFX(a[0],a[2],a[1]))continue
      const scale=Math.abs(a[0]-40)<4.35&&Math.abs(a[1]+9)<1.26?.419:1
      if(a[3]===1){
        this.simple('Bonfire',a[0],a[2],a[1],0,scale)
        for(let k=0;k<(mobile?3:7);k++){
          const life=(t*(.82+.09*k)+k*.15+i*.57)%1
          const drift=life*(.45+1.16*this.seed[k+i])+.29*Math.cos(life*4+k+i)
          this.simple('Cinder',a[0]+drift*scale,a[2]+(.47+3.43*life)*scale,a[1]+Math.sin(life*6+i+k)*.43*scale,t*4+k,.63*(1.-life)*scale,t)
        }
      }
      for(let j=0;j<(mobile?3:6);j++){
        const rate=(t*.35+j/(mobile?3:6)+i*.173)%1
        this.simple('Billow',a[0]+scale*(rate*rate*1.9+.23*Math.sin(rate*8)),a[2]+scale*(.46+4.13*rate),a[1]+rate*.55*scale,0,scale*(2.14+rate*3.95)*Math.sin(rate*Math.PI),this.intro?1.39:.85,a[3])
      }
    }
    if(s.interior>=0 && !this.intro)return
    if(!this.elevation)this.spray(mobile)
    this.gusts(mobile)
    const n=mobile?520:1000
    for(let i=0;i<n;i++){
      const seed=this.seed
      const y=(seed[i*3]*11+1100000-t*(13.2+seed[i*3+1]*3))%11
      const x=(seed[i*3+1]*46-this.focusX+460)%46+this.focusX-23
      const z=(seed[i*3+2]*38-this.focusZ+380)%38+this.focusZ-19
      this.simple('Rainfall',x-y*.15,y,z,0,mobile?1.6:1.1)
      if(i<n/4&&!this.riding)this.simple('Ripple',x,.099,z,0,Math.max(.01,.676*((seed[i*3]+t*2.74)%1)))
    }
  }
  private light(s:FrameState){
    const frame=this.commands.frame
    frame.fill(0,64,176)
    const hero=s.hero, t=this.clock
    const nearby=this.nearby
    nearby.length=0
    let i=0
    const put=(x:number,y:number,z:number,rad:number,color:number[],power:number)=>{
      if(i>=14)return
      const k=64+8*i++
      frame[k]=x;frame[k+1]=y;frame[k+2]=z;frame[k+3]=rad
      frame[k+4]=color[0];frame[k+5]=color[1];frame[k+6]=color[2];frame[k+7]=power
    }
    if(!this.intro){
      const dx=Math.sin(hero.yaw),dz=Math.cos(hero.yaw)
      put(hero.x+dx*.28,1.84,hero.z+dz*.28,17,[1,.855,.665],s.lift?1.3:34)
      put(hero.x+.25,2.86,hero.z+(s.lift?-1.23:.9),6.2,[.7,.81,1],s.lift?2.6:8.25)
      this.flashes.sort((a,b)=>b.rank-a.rank)
      // Keep six slots free for nearby lamps even during a chain explosion.
      for(const l of this.flashes){
        if(i>=8)break
        put(l.x,l.y,l.z,l.radius,l.color,l.power)
      }
      frame[27]=i
      for(const g of s.gears)if(!g.got&&(hero.x-g.x)**2+(hero.z-g.z)**2<286){
        const locked=g.id===s.lockedGear&&!s.guardianSlain
        put(g.x,1.2,g.z,5.2,locked?[1,.039,.012]:[1,.43,.03],6.15)
      }
    }
    if(this.intro)for(const glow of this.cabinLights)put(glow.x,glow.y,glow.z,glow.radius,glow.color,glow.power)
    for(const l of this.worldLights){
      const dx=l.x-this.focusX,dz=l.z-this.focusZ
      const r2=dx*dx+dz*dz
      if(r2>33*33)continue
      if(this.hiddenShopFX(l.x,l.y,l.z))continue
      l.rank=r2/(.85+.024*l.radius)
      nearby.push(l)
    }
    nearby.sort((a,b)=>a.rank-b.rank)
    for(const l of nearby){
      if(i>=14)break
      let gain=4.17, col=l.color
      if(l.mode==='lamp')gain=6.68
      if(l.mode==='headlamp')gain=3.35
      if(l.mode==='fire')gain=3.09+.13*Math.sin(14*t)+.16*Math.cos(26*t)
      if(l.mode==='red'||l.mode==='blue')gain=Math.sin(t*10)*(l.mode==='red'?1:-1)>.1?3.84:.044
      if(l.mode==='gate'){gain=2.62+Math.sin(t*4)*.8;col=s.found===6?[.15,1,.65]:[1,.097,.042]}
      put(l.x,l.y-this.elevation,l.z,l.radius,col,l.power*gain)
    }
  }
  private seedFragments(){
    // Original GPU dust field in ground metres. A stone starts moving only when
    // that front reaches its own block, never at the faster aerial shock time.
    let seed=60071
    const random=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
    for(const block of this.layout.barriers){
      const [cx,cz,w,d,yaw,h]=block
      if(cz>152||h<4.12||Math.max(w,d)<3.5)continue
      const a=Math.cos(yaw),b=Math.sin(yaw)
      const n=clamp(Math.round((w+d)*.53),3,17)
      for(let i=0;i<n+Math.max(2,n/3|0);i++){
        const ox=(random()-.5)*.98*w,oz=(.1+random()*.4)*d
        const x=cx+a*ox+b*oz,z=cz-b*ox+a*oz
        const radius=Math.hypot(x,z),lee=Math.max(z-151,0)*2.32+Math.max(Math.abs(x)-225,0)*.67
        const dist=radius+lee+(3.2*Math.sin(x*.059+z*.047)+1.92*Math.sin(z*.127-x*.096)+1.44*Math.cos(x*.206+z*.082))*ease((radius-4)/30)
        if(dist>5.8*(62-2.35*5.8))continue
        const start=2*dist/(62+Math.sqrt(Math.max(.01,62*62-9.4*dist)))+.018+.084*random()
        const rest=mat4.create()
        mat4.fromYRotation(rest,random()*5)
        mat4.rotateX(rest,rest,random()*5)
        mat4.rotateZ(rest,rest,random()*5)
        let scale=.62+1.85*random()
        mat4.scale(rest,rest,[scale,scale,scale])
        rest[12]=x;rest[13]=h*(.62+.59*random());rest[14]=z
        const mesh=i<n?this.actors.BlastMasonry.mesh!:this.actors.BlastGirder.mesh!
        this.splinters.push({mesh,rest,start,r:random(),spin:random(),heat:random()})
      }
    }
    this.splinters.sort((a,b)=>a.start-b.start)
  }
  private impact(s:Stage){
    const age=s.blast, m=this.visual
    const f=(age+1.974)/1.974
    if(f>=0&&f<1.55){
      mat4.identity(m);s.model('Incoming',m,-11,f)
      if(f<1){
        const a=1-f
        m[12]=-198*a;m[13]=1.4+188*a-42*a*a;m[14]=-78*a
        s.model('FlarePoint',m,-2)
      }
    }
    if(age<0)return
    if(age>.03&&age<3.05){
      const rad=age*(237-9*age)
      mat4.fromScaling(m,[rad,clamp(rad/143,.19,1.63),rad]);m[13]=.92
      s.model('Pressure',m,-10,age)
    }
    const stride=s.tier===0?5:s.tier===1?2:1
    for(let i=0;i<this.splinters.length;i+=stride){
      const part=this.splinters[i]
      const t=age-part.start
      if(t<0)break
      if(t>2.7)continue
      const r=part.rest
      const y=r[13]+t*(13*part.r+.41-14.2*t)
      if(y<=0)continue
      const v=t*(4.6+9.1*part.spin)/Math.max(1,Math.hypot(r[12],r[14]))
      const tangent=part.heat-.5
      const x=r[12]+v*(r[12]+r[14]*tangent),z=r[14]+v*(r[14]-r[12]*tangent)
      if(!this.visible(x,y,z,3))continue
      mat4.rotateY(m,r,t*(7+10*part.spin))
      const a=.83*ease(t/.045)*ease(y)
      for(let k=0;k<12;k++)m[k]*=a
      m[12]=x;m[13]=y;m[14]=z
      this.instance(part.mesh,m,-9,part.heat*ease(t*10)*(1-ease((t-.36)/.93)),part.r)
    }
  }
  private stageCamera(s:Stage){
    const f=this.commands.frame
    vec3.copy(this.eye,s.eye);vec3.copy(this.target,s.target)
    mat4.lookAt(this.view,this.eye,this.target,up)
    if(s.roll){
      mat4.fromZRotation(this.inv,s.roll)
      mat4.multiply(this.view,this.inv,this.view)
    }
    const v=this.view
    const ky=Math.tan(s.fov*Math.PI/360),kx=ky*this.aspect
    // Three unprojected ray axes, also used in the reduced-resolution volume pass.
    f.set([v[0]*kx,v[4]*kx,v[8]*kx,0,v[1]*ky,v[5]*ky,v[9]*ky,0,-v[2],-v[6],-v[10],0],192)
    mat4.perspective(this.projection,s.fov*Math.PI/180,this.aspect,s.near,s.far)
    mat4.multiply(this.vp,this.projection,this.view)
    mat4.invert(this.inv,this.vp)
    this.planes()
    const intro=s.name==='arrival'
    const wide=s.name==='fallout'||(!intro&&s.time>=14.67)
    const roof=!intro&&!wide
    this.focusX=intro?s.state.hero.x:128
    this.focusZ=intro?s.state.hero.z:211
    const high=s.tier===2&&!wide
    f.set(this.vp);f.set(this.eye,16);f[19]=s.time
    f.set([this.focusX,0,this.focusZ,roof||s.name==='departure'?1:0],20)
    f.set([.376,.927,1,0,this.canvas.width,this.canvas.height,high?1:0,0],24)
    f.set([0,0,0,0,this.endX,this.endZ,0,0],32)
    if(intro&&s.handoff<.61){
      vec3.set(this.shadowsFrom,43,10,2.5)
      vec3.set(this.shadowsTo,40,Math.max(1,s.eye[1]*.61),-9)
    }else{
      const y=intro?0:32
      vec3.set(this.shadowsFrom,this.focusX+(roof?4.31:-18),y+(roof?6.05:31),this.focusZ+(roof?5.76:-16))
      vec3.set(this.shadowsTo,this.focusX,1+y,this.focusZ)
    }
    mat4.lookAt(v,this.shadowsFrom,this.shadowsTo,up)
    const radius=intro?(s.handoff<.6?10:22):12
    mat4.ortho(this.projection,-radius,radius,-radius,radius,.075,76)
    mat4.multiply(v,this.projection,v)
    f.set(v,40)
    const mode=intro?1:s.name==='departure'?2:3
    const reflect=intro&&s.time>=13.3&&s.handoff<.35
    f.set([mode,s.time,s.blast,s.tier,s.handoff,s.glare,s.black,reflect?1:0],56)
    f.set([s.heli[12],s.heli[13],s.heli[14],s.wash],176)
    f.set(s.spot,180);f[183]=s.spotPower
    vec3.subtract(vtmp,s.spotAim,s.spot)
    vec3.normalize(vtmp,vtmp)
    f.set(vtmp,184);f[187]=wide?1:0
    f.set([s.near,s.far,s.blast-(mode===3?1.84:2),(s.blast+1.974)/1.974],188)
    const centre=this.project(0,44,0)
    f.set([centre.visible?centre.x/this.w:.5,centre.visible?centre.y/this.h:.5,0,0],204)
    if(intro&&s.handoff>=.57){this.intro=false;this.flashes.length=0;this.light(s.state);this.intro=true}
    else f.set(s.lights,64)
  }
  private drawStageModels(s:Stage){
    let n=0
    for(let i=0;i<this.stagedCount;i++){
      const e=this.staged[i],m=e.transform
      const section=this.geometry.cast.meshes[e.mesh][0]
      if(!section)continue
      const name=this.meshNames[e.mesh]
      if(name==='OpenWater'&&s.tier<2){
        const {first,count}=this.geometry.cast.mobileSea
        this.commands.opaque.push({kit:true,first,count,instances:1,offset:this.matrix(m,-14)})
        continue
      }
      if(e.a!==-11&&e.a!==-13&&e.a!==-10){
        vec3.transformMat4(vtmp,section.center,m)
        const radius=section.radius*Math.max(Math.hypot(m[0],m[1],m[2]),Math.hypot(m[4],m[5],m[6]),Math.hypot(m[8],m[9],m[10]))
        if(!this.visible(vtmp[0],vtmp[1],vtmp[2],radius+.12))continue
      }
      if(e.a===-7){this.flightEcho[n++]=e;continue}
      this.instance(e.mesh,m,e.a,e.b,e.c)
    }
    this.flush()
    // The same rotor mesh is first depth-writing and then sampled at a short
    // shutter interval with translucent echoes. Keep these draws distinct.
    for(let i=0;i<n;i++){
      const e=this.flightEcho[i],section=this.geometry.cast.meshes[e.mesh][0]
      const off=this.matrix(e.transform,e.a,e.b,e.c)
      const list=this.commands.blend,prev=list[list.length-1]
      if(prev&&prev.first===section.first&&prev.kit&&prev.offset+prev.instances===off)prev.instances++
      else list.push({kit:true,instances:1,first:section.first,count:section.count,offset:off})
    }
  }
  // Only the presentation buffer is adaptive. Input, subtitles, and the
  // soundtrack stay on their own clock, even when a phone drops to 24 Hz.
  private shotQuality=2
  private filmDensity=1
  private smoothMs=16.7
  private cooldownFilm=0
  private filmResize(s:FrameState,dt:number,mobile:boolean,started:boolean,paused:boolean,wide:boolean){
    const w=this.w=Math.max(1,this.canvas.clientWidth),h=this.h=Math.max(1,this.canvas.clientHeight)
    this.aspect=w/h
    const top=mobile?(s.settings.high?1:1):s.settings.high?2:1
    if(started){
      this.shotQuality=top;this.smoothMs=mobile?26:16.7
      this.filmDensity=1;this.cooldownFilm=.8;this.slow=this.quick=0
    }
    if(!paused&&dt>0&&dt<.18){
      this.smoothMs+=.12*(1000*dt-this.smoothMs)
      this.cooldownFilm-=dt
      if(this.smoothMs>(mobile?40:30))this.slow+=dt
      else this.slow=Math.max(0,this.slow-dt)
      if(this.smoothMs<(mobile?33:20))this.quick+=dt
      else this.quick=0
      if(this.cooldownFilm<=0){
        if(this.slow>.31){
          this.shotQuality=Math.max(0,this.shotQuality-1)
          this.filmDensity=Math.max(.58,this.filmDensity*.83)
          this.cooldownFilm=1.2;this.slow=0
        }else if(this.quick>3.2){
          this.filmDensity=Math.min(1,this.filmDensity+.09)
          this.shotQuality=Math.min(top,this.shotQuality+1)
          this.cooldownFilm=2.4;this.quick=0
        }
      }
    }
    // Bound mobile fill rate even on 3x phone screens. Prevent oscillating
    // allocations by selecting budgets only at cuts and with hysteresis.
    const maxPixels=mobile?(wide?414720:s.settings.high?786432:575000):(s.settings.high?2200000:1260000)
    const key=s.settings.resolution||0
    const ratio=key?fixedDensity(w,h,key):Math.min(devicePixelRatio||1,mobile?2:1.4,Math.sqrt(maxPixels/(w*h)))*this.filmDensity
    const dw=Math.max(1,Math.round(w*ratio)),dh=Math.max(1,Math.round(h*ratio))
    if(this.canvas.width!==dw||this.canvas.height!==dh){this.canvas.width=dw;this.canvas.height=dh}
  }
  drawFilm(state:FrameState,nav:HarborNav,name:Film,time:number,dt:number,mobile:boolean,paused:boolean){
    const s=this.stage,first=s.name!==name,arrival=name==='arrival'
    const w=this.canvas.clientWidth,h=this.canvas.clientHeight
    const force=first||w!==this.lastFilmW||h!==this.lastFilmH
    this.renderDt+=dt
    if(!force&&time===s.time&&paused)return
    if(!force&&mobile&&!paused&&this.renderDt<.028&&Math.abs(time-s.time)<.05)return
    if(first){
      vec3.copy(s.previousEye,this.eye)
      vec3.copy(s.previousTarget,this.target)
      s.previousEye[1]+=this.elevation;s.previousTarget[1]+=this.elevation
      if(name==='departure'&&Math.abs(s.previousEye[0]-state.hero.x)>28){
        vec3.set(s.previousEye,state.hero.x+6.25,50.12,state.hero.z+15.4)
        vec3.set(s.previousTarget,state.hero.x,32.62,state.hero.z)
      }
    }
    this.lastFilmW=w;this.lastFilmH=h
    const wide=name==='fallout'||(name==='departure'&&time>=14.67)
    this.filmResize(state,this.renderDt,mobile,first,paused,wide)
    this.renderDt=0
    this.stagedCount=0
    this.intro=true;this.elevation=0;this.riding=false
    this.commands.used=0
    this.commands.opaque.length=this.commands.blend.length=this.commands.bursts.length=0
    this.nBatch.fill(0)
    s.begin(name,time,state,nav,this.aspect,mobile,this.shotQuality)
    if(arrival)this.prologue.frame(s,time)
    else this.airlift.frame(s,time)
    this.stageCamera(s)
    if(!arrival){
      // Enclose the camera with the original Blender envelope. The shader
      // projects its surface to the far plane and shades the coastal sky.
      const m=mat4.identity(this.visual)
      m[12]=this.eye[0];m[13]=this.eye[1]-140;m[14]=this.eye[2]
      s.model('Envelope',m,-13)
      mat4.identity(m)
      if(time>1.2||name==='fallout'){
        s.model('IndustrialHeights',m,-3)
        if(wide||time>10.56)s.model('OpenWater',m,-14)
      }
      this.impact(s)
    }
    if(!arrival||s.handoff>0)this.wharf(state,s)
    if(arrival&&s.handoff>.39){
      this.intro=false
      this.scenery(state,mobile)
      for(const p of state.packs)this.simple(['Medic','Shells','Ammo'][p.kind],p.x,.094,p.z,.21*Math.cos(p.x))
      for(const g of state.gears)this.simple('Cog',g.x,1+Math.sin(this.clock*3.5)*.13,g.z,this.clock*1.96,1,.78)
      this.intro=true
    }
    this.drawStageModels(s)
    this.filmFrame++
    this.calls=this.commands.opaque.length+this.commands.blend.length+this.commands.bursts.length
    this.triangles=0
    for(const call of this.commands.opaque)this.triangles+=call.instances*call.count/3
    for(const call of this.commands.blend)this.triangles+=call.instances*call.count/3
    this.backend.render(this.commands)
  }

  draw(s:FrameState,dt:number,mobile:boolean,fps:number){
    if(this.stage.name){this.stage.name=undefined;this.first=true;this.commands.frame.fill(0,176);this.renderDt=0}
    this.riding=!!s.lift&&s.lift<5.1
    this.liftClock=s.lift||0
    const roof=s.phase==='hold'||s.phase==='won'||(s.phase==='lost'&&s.wave>0)
    this.elevation=this.riding?ROOF_Y*ease((s.lift!-1.37)/3.7):roof?ROOF_Y:0
    if(this.riding){
      const atPanel=s.lift!<1.35
      s={...s,hero:{...s.hero,x:atPanel?123.66:128,z:atPanel?148.9:181.5,yaw:atPanel?-1.05:0,motion:0,flash:0}}
    }
    if(!document.hidden)this.clock+=dt
    this.resize(dt,s.settings.high,mobile,fps,s.settings.resolution)
    this.camera(s,dt)
    this.commands.used=0
    this.commands.opaque.length=0;this.commands.blend.length=0;this.commands.bursts.length=0
    this.nBatch.fill(0)
    this.wharf(s)
    this.effects(s,mobile,dt)
    this.flush()
    this.light(s)
    this.calls=this.commands.opaque.length+this.commands.blend.length+this.commands.bursts.length
    this.triangles=0
    for(const call of this.commands.opaque)this.triangles+=call.instances*call.count/3
    this.backend.render(this.commands)
  }
}

