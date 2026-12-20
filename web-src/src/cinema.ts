import type {FieldSound} from './audio'
import type {Settings} from './contract'
import {films,Subtitles,type SequenceID} from './dialogue'

declare const __INSTRUMENT__:boolean
export type Film=SequenceID
type Ending=Exclude<Film,'arrival'>
const caption:Record<Film,string>={arrival:'雾港撤离开场',departure:'直升机撤离',fallout:'核打击'}
const duration:Record<Film,number>={arrival:32.66,departure:26,fallout:10}
type Take={
  name:Film, time:number, last:number, rate:number, ready:boolean,
  waiting:number, done:boolean, suspended:boolean
}
const node=(id:string)=>document.getElementById(id)!
const now=()=>performance.now()*.001

/** One clock for the 3D camera, choreography, sound and subtitles.
 * A stalled or low-frequency RAF samples the true audio position on return.
 * Without a sound device the same timeline uses the monotonic browser clock.
 * The hunting/defence clocks stay parked until the handoff in main.ts. */
export class Cinema {
  private subtitle=new Subtitles('cinema-subtitle')
  private root=node('cinema')
  private play=node('cinema-play')
  private volume=node('cinema-audio')
  private soundHint=this.volume.querySelector('span')!
  private skip=node('cinema-skip')
  private cue?:Take
  private lost=false
  private outside=false
  private blurred=false
  private ending?:Ending
  private requested?:boolean
  declare readonly debug?:{seek:(seconds:number)=>void,rate:(times:number)=>void}
  get active(){return !!this.cue}
  get result(){return this.ending}
  get name(){return this.cue?.name??this.ending}
  get duration(){const name=this.name;return name?duration[name]:0}
  get time(){return this.cue?.time??this.duration}
  get paused(){return !!this.cue&&(this.cue.suspended||this.cue.rate===0)}
  private get suspended(){return this.lost||this.outside||this.blurred||document.hidden}

  constructor(private hud:HTMLCanvasElement,private settings:Settings,private sound:FieldSound){
    this.skip.onclick=()=>this.end()
    // A touch can unlock the context between pointerdown and click. Preserve
    // the action shown at press time so that first gesture actually unmutes.
    this.volume.onpointerdown=()=>{this.requested=this.volume.dataset.muted==='true'}
    this.volume.onclick=event=>{
      this.toggleSound(event.detail?this.requested:undefined)
      this.requested=undefined
    }
    this.play.onclick=()=>{this.blurred=false;this.visibility()}
    this.root.addEventListener('contextmenu',event=>event.preventDefault())
    window.addEventListener('keydown',this.keys,true)
    document.addEventListener('visibilitychange',()=>this.visibility())
    window.addEventListener('pagehide',()=>{this.outside=true;this.visibility()})
    window.addEventListener('pageshow',()=>{this.outside=false;this.visibility()})
    window.addEventListener('blur',()=>{this.blurred=true;this.visibility()})
    window.addEventListener('focus',()=>{this.blurred=false;this.visibility()})
    // Only the in-memory browser test bundle can alter time. No debug handlers
    // or lookup keys are present in the production build.
    if(__INSTRUMENT__){
      const resync=(time:number,rate:number)=>{
        const cue=this.cue
        if(!cue||!Number.isFinite(time)||!Number.isFinite(rate))return
        this.sound.pauseScore()
        cue.time=Math.min(this.duration,Math.max(0,time))
        cue.rate=Math.max(0,Math.min(rate,4))
        cue.last=now()
        cue.ready=true
        this.show(cue)
      }
      this.debug={seek:t=>resync(t,this.cue?.rate??1),rate:r=>resync(this.time,r)}
    }
  }

  deviceLost(value:boolean){
    this.lost=value
    this.visibility()
  }
  private visibility(){
    const cue=this.cue
    if(!cue||cue.done||this.suspended===cue.suspended)return
    const t=now()
    if(this.suspended){
      this.sample(cue,t)
      this.sound.pauseScore()
    }else{
      cue.last=t
      this.sound.resumeScore()
      this.root.focus({preventScroll:true})
    }
    cue.suspended=this.suspended
    this.play.hidden=!cue.suspended
    this.show(cue)
  }
  private keys=(event:KeyboardEvent)=>{
    if(!this.active||this.lost||event.ctrlKey||event.metaKey||event.altKey||event.isComposing)return
    const code=event.code
    if(code==='Tab')return
    const accept=code==='Space'||code==='Enter'||code==='NumpadEnter'
    if(accept&&(event.target===this.play||event.target===this.volume)){
      if(event.repeat)event.preventDefault()
      return
    }
    event.preventDefault()
    event.stopImmediatePropagation()
    if(event.repeat)return
    if(accept||code==='Escape')this.end()
    else if(code==='KeyV')this.toggleSound()
  }
  private toggleSound(enable=this.volume.dataset.muted==='true'){
    const cue=this.cue
    if(!cue||cue.done)return
    const cfg=this.settings
    cfg.muted=!enable
    if(!cfg.muted){
      if(cfg.volume<.01)cfg.volume=.56
      this.sound.resumeScore()
      this.sound.prepareScore(cue.name)
    }
    this.sound.mixScore()
    this.show(cue)
    this.root.focus({preventScroll:true})
  }
  private show(cue:Take){
    this.subtitle.show(films[cue.name],cue.time)
    const key=this.sound.scoreState
    const quiet=key==='locked'||key==='muted'||key==='silent'
    if(this.volume.dataset.muted!==String(quiet)){
      this.volume.dataset.muted=String(quiet)
      this.volume.setAttribute('aria-label',quiet?'开启声音':'静音')
    }
    this.soundHint.hidden=key!=='locked'
    // Small DOM status fields also expose progress to release smoke checks.
    if(this.root.dataset.audio!==key)this.root.dataset.audio=key
    const tick=cue.time.toFixed(2),paused=String(this.paused)
    if(this.root.dataset.time!==tick)this.root.dataset.time=tick
    if(this.root.dataset.paused!==paused)this.root.dataset.paused=paused
  }
  private end(){
    if(this.cue)this.cue.done=true
  }
  begin(name:Film){
    if(this.active)return
    const t=now()
    const cue:Take=this.cue={name,time:0,last:t,rate:1,ready:false,waiting:0,
      done:false,suspended:this.suspended}
    this.resetResult()
    this.requested=undefined
    this.sound.setCinematic(true)
    this.sound.prepareScore(name)
    this.root.dataset.film=name
    this.root.dataset.duration=String(duration[name])
    this.root.setAttribute('aria-label',caption[name])
    this.play.hidden=!cue.suspended
    this.root.hidden=false
    this.root.focus({preventScroll:true})
    this.hud.inert=true
    this.show(cue)
  }
  prepareResult(ending:Ending){
    if(!this.active&&this.sound.scoreState!=='locked')this.sound.prepareScore(ending)
  }
  resetResult(){
    this.ending=undefined
    delete this.root.dataset.result
  }

  private sample(cue:Take,t:number){
    const delta=Math.max(0,t-cue.last)
    cue.last=t
    if(cue.suspended||cue.rate===0)return
    if(!cue.ready){
      // Allow a short cold-start decode. A missing soundtrack never stops play.
      cue.waiting+=delta
      if(this.sound.scoreState==='loading'&&cue.waiting<.46)return
      cue.ready=true
    }else{
      const cursor=this.sound.scoreTime
      if(cursor===undefined){
        // An interrupted mobile audio device can resume at an old clock value.
        // Discard that source and seek the replacement to the current frame.
        this.sound.pauseScore()
        cue.time+=delta*cue.rate
      }else cue.time=Math.max(cue.time,cursor)
    }
    cue.time=Math.min(cue.time,duration[cue.name])
    if(cue.time<duration[cue.name]){
      this.sound.startScore(cue.name,cue.time,cue.rate)
    }
  }

  /** A completed ending retains the stage and its final pose under the HUD.
   * The prologue hands the live camera directly back to the armed player. */
  advance(_dt:number):Film|null{
    const cue=this.cue
    if(!cue||this.lost)return null
    if(!cue.done){
      this.sample(cue,now())
      this.show(cue)
      if(cue.time<duration[cue.name])return null
    }
    this.cue=undefined
    this.subtitle.show()
    this.sound.setCinematic(false)
    if(cue.name!=='arrival'){
      this.ending=cue.name
      this.root.dataset.result=cue.name
    }
    this.root.hidden=true
    delete this.root.dataset.film
    delete this.root.dataset.audio
    delete this.root.dataset.time
    delete this.root.dataset.duration
    delete this.root.dataset.paused
    this.hud.inert=false
    this.hud.focus({preventScroll:true})
    if(cue.name!=='arrival')this.sound.play(cue.name==='departure'?'win':'fail',-7)
    return cue.name
  }
}
