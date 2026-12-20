import { difficulties } from './contract'
import type { Command, HudInput, Page, Simulation } from './contract'

export type Action = Command | 'auto' | 'mute' | 'less' | 'more' | 'high' | 'route' | 'help' | 'fullscreen' | 'resolution' | 'smaller' | 'shake' | 'landscape' | 'sprint' | `pin:${number}` | `perk:${number}` | `difficulty:${number}`
export type Point = { x:number; y:number }
export type Area = Point & { w:number; h:number }
export type Stick = Point & { r:number }
type Button = Area & { action:Action; round:boolean }
type Drag = { action:Action | 'moveStick' | 'aimStick' | 'trigger'; base:Point }

const clamp=(v:number,min:number,max:number)=>Math.min(max,Math.max(min,v))
const length=(a:Point,b:Point)=>Math.hypot(a.x-b.x,a.y-b.y)
const movement=['KeyA','KeyD','KeyS','KeyW','ShiftLeft','ShiftRight','ArrowLeft','ArrowUp','ArrowRight','ArrowDown']

/** One pointer ID owns at most one role, from down to release. An open menu
 * cannot hand a pointer already in flight over to the rifle or a new card. */
export class HarborControls {
  readonly input:HudInput={moveX:0,moveY:0,sprint:false,fire:false,pointerX:0,pointerY:0,stickX:0,stickY:0}
  readonly buttons:Button[]=[]
  left:Stick={x:84,y:84,r:54}
  right:Stick={x:160,y:84,r:54}
  leftActive:Point | null=null
  rightActive:Point | null=null
  sprintArmed=false
  touch=false
  private lastKind:'touch'|'mouse'|null=null
  private page:Page='title'
  private viewKey=''
  private selected=0
  private hover:Point|null=null
  private held=new Set<string>()
  private jobs=new Map<number,Drag>()
  private stickMove={x:0,y:0}
  private outerSprint=false
  private mouseShot=false
  private mouseSeen=false
  private armedAt=0
  private bounds:Area={x:0,y:0,w:1,h:1}
  private resources=new AbortController()

  constructor(private canvas:HTMLCanvasElement, private game:Simulation, private act:(a:Action)=>void) {
    canvas.tabIndex=0
    canvas.style.touchAction='none'
    canvas.style.userSelect='none'
    // Selection is indicated on the active button. The native focus ring
    // surrounds the entire canvas and can mask the outer edge of the radar.
    canvas.style.outline='none'
    canvas.setAttribute('aria-label','雾港撤离。标题页用左右键或数字 1 到 4 选择难度，上下键选择菜单，回车确认。游戏中按 Esc 暂停。')
    const opt={passive:false,signal:this.resources.signal}
    canvas.addEventListener('pointerdown',this.down,opt)
    canvas.addEventListener('pointermove',this.move,opt)
    canvas.addEventListener('pointerup',this.up,opt)
    canvas.addEventListener('pointercancel',this.cancel,opt)
    canvas.addEventListener('lostpointercapture',this.cancel,opt)
    canvas.addEventListener('blur',()=>this.clear(),opt)
    canvas.addEventListener('pointerleave',()=>{this.hover=null},opt)
    canvas.addEventListener('contextmenu',e=>e.preventDefault(),opt)
    canvas.addEventListener('wheel',e=>{
      if(e.ctrlKey||e.metaKey||this.game.state.page!=='play')return
      e.preventDefault()
      const cfg=this.game.state.settings
      cfg.zoom=clamp(cfg.zoom+Math.sign(e.deltaY)*.067,.74,1.26)
    },opt)
    window.addEventListener('keydown',this.keydown,opt)
    window.addEventListener('keyup',this.keyup,opt)
    window.addEventListener('blur',this.blur,opt)
    document.addEventListener('visibilitychange',()=>{if(document.hidden)this.blur()},opt)
  }
  dispose(){
    this.clear()
    this.resources.abort()
    this.canvas.style.cursor=''
  }
  private key(){
    const state=this.game.state
    return state.page==='upgrade'?state.page+state.choices.join('/'):state.page
  }
  begin(view:Area,touch:boolean) {
    const bounds=this.bounds
    if(bounds.w!==view.w||bounds.h!==view.h||bounds.x!==view.x||bounds.y!==view.y){
      this.clear()
      this.bounds=view
      if(!this.mouseSeen){
        this.input.pointerX=view.x+view.w*.69
        this.input.pointerY=view.y+view.h*.4
      }else{
        this.input.pointerX=clamp(this.input.pointerX,view.x,view.x+view.w)
        this.input.pointerY=clamp(this.input.pointerY,view.y,view.y+view.h)
      }
    }
    this.touch=this.lastKind?this.lastKind==='touch':touch
    const key=this.key()
    if(this.viewKey!==key){
      this.clear()
      this.viewKey=key
      this.page=this.game.state.page
      this.selected=0
      this.hover=null
      this.armedAt=performance.now()+(this.page==='upgrade'?155:0)
    }
    const cursor=this.page==='play'?'none':this.hover&&this.at(this.hover)?'pointer':'default'
    if(this.canvas.style.cursor!==cursor)this.canvas.style.cursor=cursor
    this.buttons.length=0
  }
  button(action:Action,x:number,y:number,w:number,h:number,round=false){
    const b={action,x,y,w,h,round}
    const index=this.buttons.length
    this.buttons.push(b)
    if(this.hover&&this.inside(b,this.hover))this.selected=index
    return this.selected===index
  }
  private inside(b:Button,p:Point){
    return b.round ? Math.hypot(p.x-b.x-b.w/2,p.y-b.y-b.h/2)<=b.w*.5 :
      p.x>=b.x&&p.x<=b.x+b.w&&p.y>=b.y&&p.y<=b.y+b.h
  }
  private at(p:Point){
    for(let i=this.buttons.length-1;i>=0;i--){
      if(this.inside(this.buttons[i],p))return this.buttons[i]
    }
  }
  private pointer(e:PointerEvent):Point {
    const rect=this.canvas.getBoundingClientRect()
    const p={x:e.clientX-rect.left,y:e.clientY-rect.top}
    if(e.pointerType==='mouse'){
      this.lastKind='mouse'
      this.touch=false
      this.mouseSeen=true
      this.input.pointerX=p.x
      this.input.pointerY=p.y
    }else{
      this.lastKind='touch'
      this.touch=true
    }
    return p
  }
  private down=(e:PointerEvent)=>{
    if(this.canvas.inert||e.ctrlKey||e.metaKey||this.viewKey!==this.key())return
    const p=this.pointer(e)
    if(e.button===2&&this.page==='map'){
      e.preventDefault()
      this.act('pin:-1')
      return
    }
    if(e.button!==0||performance.now()<this.armedAt)return
    e.preventDefault()
    this.canvas.focus({preventScroll:true})
    try{this.canvas.setPointerCapture(e.pointerId)}catch{/* Window lost the pointer before capture. */}
    const hit=this.at(p)
    if(hit){
      this.selected=this.buttons.indexOf(hit)
      this.jobs.set(e.pointerId,{action:hit.action,base:p})
      if(hit.action==='sprint'){
        this.sprintArmed=!this.sprintArmed
        this.axes()
      }
      return
    }
    if(this.page!=='play')return
    if(e.pointerType==='mouse'){
      this.jobs.set(e.pointerId,{action:'trigger',base:p})
      this.mouseShot=true
      this.axes()
      return
    }
    const region=this.bounds
    if(p.y<region.y+region.h*.31)return
    const left=p.x<region.x+region.w*.5
    const stick=left?this.left:this.right
    if(left?this.leftActive:this.rightActive)return
    // An off-centre press can immediately throw an existing stick. Elsewhere,
    // a new stick rises under that thumb without jumping to maximum speed.
    const fixed=length(stick,p)<stick.r*1.32
    const base=fixed?{x:stick.x,y:stick.y}:{
      x:clamp(p.x,region.x+stick.r,region.x+region.w-stick.r),
      y:clamp(p.y,region.y+stick.r,region.y+region.h-stick.r)
    }
    if(left)this.leftActive=base
    else this.rightActive=base
    this.jobs.set(e.pointerId,{action:left?'moveStick':'aimStick',base})
    this.stick(left,base,p)
  }
  private move=(e:PointerEvent)=>{
    const p=this.pointer(e)
    const job=this.jobs.get(e.pointerId)
    if(this.viewKey!==this.key())return
    if(job?.action==='moveStick'||job?.action==='aimStick'){
      e.preventDefault()
      this.stick(job.action==='moveStick',job.base,p)
    }else if(e.pointerType==='mouse'){
      this.hover=p
      const hit=this.at(p)
      if(hit)this.selected=this.buttons.indexOf(hit)
    }
  }
  private stick(left:boolean,base:Point,p:Point){
    const r=left?this.left.r:this.right.r
    const d=length(base,p)
    const strength=clamp((d/r-.104)/.648,0,1)
    const x=(p.x-base.x)*strength/Math.max(1,d)
    const y=(p.y-base.y)*strength/Math.max(1,d)
    if(left){
      this.stickMove={x,y}
      this.outerSprint=d>r*(this.outerSprint?1.18:1.38)
    }else{
      this.input.stickX=x
      this.input.stickY=y
    }
    this.axes()
  }
  private release(id:number){
    const job=this.jobs.get(id)
    if(!job)return
    this.jobs.delete(id)
    if(job.action==='moveStick'){
      this.leftActive=null
      this.stickMove={x:0,y:0}
      this.outerSprint=false
      this.sprintArmed=false
    }else if(job.action==='aimStick'){
      this.rightActive=null
      this.input.stickX=0
      this.input.stickY=0
    }else if(job.action==='trigger')this.mouseShot=false
    this.axes()
    return job
  }
  private up=(e:PointerEvent)=>{
    const job=this.release(e.pointerId)
    if(!job||this.viewKey!==this.key())return
    const p=this.pointer(e)
    if(this.canvas.hasPointerCapture(e.pointerId))this.canvas.releasePointerCapture(e.pointerId)
    if(job.action==='trigger'||job.action==='moveStick'||job.action==='aimStick'||job.action==='sprint')return
    if(this.at(p)?.action!==job.action||length(job.base,p)>38)return
    this.command(job.action)
  }
  private cancel=(e:PointerEvent)=>{this.release(e.pointerId)}

  private command(a:Action){
    const before=this.key()
    this.act(a)
    if(a.startsWith('difficulty:')){
      // Return focus to Start so Enter immediately begins the chosen run.
      this.hover=null
      this.selected=0
    }
    if(before!==this.key()||a.startsWith('perk:')){
      this.clear()
      this.viewKey=''
    }
  }
  private axes(){
    const on=(...codes:string[])=>Number(codes.some(c=>this.held.has(c)))
    const x=this.stickMove.x+on('KeyD','ArrowRight')-on('KeyA','ArrowLeft')
    const y=this.stickMove.y+on('KeyS','ArrowDown')-on('KeyW','ArrowUp')
    const m=Math.max(1,Math.hypot(x,y))
    this.input.moveX=x/m
    this.input.moveY=y/m
    this.input.sprint=this.sprintArmed||this.outerSprint||!!on('ShiftLeft','ShiftRight')
    this.input.fire=this.mouseShot||this.rightActive!==null
  }
  private clear(){
    this.held.clear()
    for(const id of this.jobs.keys())if(this.canvas.hasPointerCapture(id))this.canvas.releasePointerCapture(id)
    this.jobs.clear()
    this.mouseShot=this.outerSprint=this.sprintArmed=false
    this.leftActive=this.rightActive=null
    this.stickMove={x:0,y:0}
    this.input.stickX=this.input.stickY=0
    this.axes()
  }
  private blur=()=>{
    this.clear()
    if(this.canvas.isConnected&&this.game.state.page==='play')this.command('pause')
  }
  private keyup=(e:KeyboardEvent)=>{
    if(this.held.delete(e.code))this.axes()
  }
  private keydown=(e:KeyboardEvent)=>{
    if(this.canvas.inert||e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||e.isComposing||!this.canvas.isConnected)return
    const focus=document.activeElement
    if(focus&&focus!==document.body&&focus!==document.documentElement&&focus!==this.canvas)return
    if(this.key()!==this.viewKey)return
    const key=e.code
    const page=this.page
    if(!this.jobs.size&&key!=='KeyV'){
      this.lastKind='mouse'
      this.touch=false
    }
    const digit=Number(key.match(/^(?:Digit|Numpad)([1-6])$/)?.[1]||0)
    if(page==='play'&&movement.includes(key)){
      e.preventDefault()
      if(e.repeat)return
      this.held.add(key)
      this.axes()
      return
    }
    let a:Action|undefined
    if(key==='KeyV')a='mute'
    else if(page==='options'&&['ArrowLeft','ArrowRight','KeyA','KeyD'].includes(key)
      && ['resolution','smaller'].includes(this.buttons[this.selected]?.action)){
      const minus=key==='ArrowLeft'||key==='KeyA'
      this.hover=null
      a=minus?'smaller':'resolution'
      this.selected=this.buttons.findIndex(b=>b.action===a)
    }
    else if(page==='title'&&digit>0&&digit<=difficulties.length)a=`difficulty:${digit-1}`
    else if(page==='title'&&['ArrowLeft','ArrowRight','KeyA','KeyD'].includes(key)){
      const delta=key==='ArrowLeft'||key==='KeyA'?-1:1
      const n=difficulties.length
      a=`difficulty:${(this.game.state.settings.difficulty+delta+n)%n}`
    }else if(page==='play'){
      if(key==='Escape')a='pause'
      if(key==='KeyM'||key==='Tab')a='map'
      if(key==='KeyF'&&difficulties[this.game.state.settings.difficulty].supply)a='heal'
      if(key==='KeyT')a='auto'
      if(key==='KeyG')a='route'
      if(key==='KeyH')a='help'
    }else if(page==='map'){
      if(['Escape','Enter','NumpadEnter','KeyM','Tab'].includes(key))a='resume'
      if(key==='KeyG')a='route'
      if(digit>0&&this.game.state.phase==='hunt')a=`pin:${digit-1}`
    }else if(page==='upgrade'&&digit>=1&&digit<=3){
      a=`perk:${digit-1}`
    }else if((page==='won'||page==='lost')&&key==='KeyR')a='restart'
    else if(key==='Escape'&&page!=='title'&&page!=='upgrade')a='back'
    else if(this.buttons.length){
      const neg=['ArrowUp','ArrowLeft','KeyW','KeyA'].includes(key)||(key==='Tab'&&e.shiftKey)
      if(neg||['ArrowDown','ArrowRight','KeyS','KeyD','Tab'].includes(key)){
        e.preventDefault()
        if(!e.repeat){
          this.hover=null
          const n=this.buttons.length
          // Up/down move through menu rows. Left/right control difficulty.
          for(let i=0;i<n;i++){
            this.selected=(this.selected+(neg?-1:1)+n)%n
            if(!this.buttons[this.selected].action.startsWith('difficulty:'))break
          }
        }
        return
      }
      if(['Enter','NumpadEnter','Space'].includes(key))a=this.buttons[this.selected]?.action
    }
    if(a){
      e.preventDefault()
      if(!e.repeat&&performance.now()>=this.armedAt)this.command(a)
    }
  }
}

