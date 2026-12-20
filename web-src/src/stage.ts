import {mat4,vec3} from 'gl-matrix'
import type {Geometry,ModelNode} from './assets'
import type {FrameState,Layout} from './contract'
import type {HarborNav} from './nav'
import type {Film} from './cinema'

const identity=[0,0,0,1] as const, zero=[0,0,0] as const, one=[1,1,1] as const
const colors=new Map<string,number[]>()
type Pose=(name:string,local:mat4)=>boolean|void
type Submit=(mesh:number,world:mat4,a:number,b:number,c:number,blend:boolean)=>void
function restore(m:mat4,node:ModelNode){
  return mat4.fromRotationTranslationScale(m,node.rotation||identity,node.translation||zero,node.scale||one)
}
// World-space scene graph, shared by the interactive viewport and both
// narrative sequences. The clock only selects a pose. Nothing is pre-rendered.
export class Stage {
  name:Film|undefined
  time=0
  state!:FrameState
  nav!:HarborNav
  eye=vec3.create()
  target=vec3.create()
  previousEye=vec3.create()
  previousTarget=vec3.create()
  heli=mat4.create()
  spot=vec3.create()
  spotAim=vec3.create()
  spotPower=0
  wash=0
  roll=0
  fov=42.5
  near=.095
  far=82
  blast=-100
  black=0
  glare=0
  handoff=0
  aspect=16/9
  mobile=false
  tier=2
  lightCount=0
  lights=new Float32Array(14*8)
  seed=new Float32Array(4096)
  private byName=new Map<string,ModelNode>()
  private locals:mat4[]=[]
  private bases:mat4[]=[]
  constructor(public geometry:Geometry,public layout:Layout,private submit:Submit){
    let n=3107
    for(let i=0;i<this.seed.length;i++){
      n^=n<<13;n^=n>>>17;n^=n<<5
      this.seed[i]=(n>>>0)/4294967296
    }
    for(const node of geometry.cast.nodes){
      this.byName.set(node.name,node)
      this.locals.push(mat4.create())
      this.bases.push(restore(mat4.create(),node))
    }
  }
  begin(name:Film,time:number,state:FrameState,nav:HarborNav,aspect:number,mobile:boolean,tier:number){
    this.name=name;this.time=time;this.state=state;this.nav=nav
    this.aspect=aspect;this.mobile=mobile;this.tier=tier
    this.lightCount=this.handoff=this.glare=this.black=this.roll=this.wash=this.spotPower=0
    this.lights.fill(0)
    this.blast=-100
    this.near=.095;this.far=82;this.fov=42.5
    mat4.identity(this.heli)
  }
  lamp(x:number,y:number,z:number,hex:string,power:number,radius:number){
    if(this.lightCount>=14||power<.001||radius<=0)return
    let rgb=colors.get(hex)
    if(!rgb){
      const n=parseInt(hex,16)
      rgb=[((n>>16)/255)**2.16,(((n>>8)&255)/255)**2.16,((n&255)/255)**2.16]
      colors.set(hex,rgb)
    }
    const off=this.lightCount++*8,l=this.lights
    l[off]=x;l[off+1]=y;l[off+2]=z;l[off+3]=radius;l[off+4]=rgb[0];l[off+5]=rgb[1];l[off+6]=rgb[2];l[off+7]=power
  }
  local(name:string,out:mat4):mat4{
    return restore(out,this.byName.get(name)!)
  }
  model(name:string,world:mat4,a=0,b=0,c=0){
    const node=this.byName.get(name)
    if(!node)throw Error('场景中没有模型 '+name)
    if(node.mesh!==undefined)this.emit(node,world,a,b,c)
  }
  private emit(node:ModelNode,world:mat4,a:number,b:number,c:number){
    const name=node.name
    if(name.startsWith('LiftGlazing'))a=-5
    if(name==='LiftBlur'||name==='LiftTailBlur'){a=-7;b=.106}
    if(name==='Prelude_RainMirror')a=-6
    if(name==='LiftRotor'||name==='LiftTail'){
      if(a===0)a=-4
    }
    this.submit(node.mesh!,world,a,b,c,a===-5||a===-7||a===-8||a===-10||a===-11)
  }
  rig(name:string,world:mat4,adjust?:Pose){
    const root=this.byName.get(name)
    if(!root)throw Error('场景中没有根节点 '+name)
    if(root.mesh!==undefined)this.emit(root,world,0,0,0)
    if(root.children)this.children(root.children,world,adjust)
  }
  private children(ids:number[],parent:mat4,pose?:Pose){
    for(const id of ids){
      const child=this.geometry.cast.nodes[id]
      const m=mat4.copy(this.locals[id],this.bases[id])
      if(pose&&pose(child.name,m)===false)continue
      mat4.multiply(m,parent,m)
      if(child.mesh!==undefined)this.emit(child,m,0,0,0)
      if(child.children)this.children(child.children,m,pose)
    }
  }
}
