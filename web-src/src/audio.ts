import { urlFor, releaseURL } from './files'
import type {FrameState,Settings,Sound} from './contract'
import {Radio,type DialogueID,type SequenceID} from './dialogue'

const score = ['rain','port','pulse','surf']
const menu = new Set(['tap','gear','pack','rank','win','fail'])
// The stereo one-shots are compressed like the score, but play just once.
const effects = new Map([
  ['colossus',-3],['cast',-4],['crush',-3.5],['fall',-3],
  ['barrel',-4],['crates',-6],
])
const core = ['gear','tap','vo_start','rifle','step','impact','rain','splash','hurt','port','shard',
              'tile','leak','shotgun','gatling','howl0','howl1','howl2','pack','rank','alarm','win','fail',
              ...effects.keys()]
const gain = (db:number) => 10**(db/20)
const between = (a:number,b:number) => a+Math.random()*(b-a)

// Layout.rooms by district ID. The last entry is the offshore ferry.
const landmarks = [
  {name:'triage',   x:-160,z:-42, db:-9},
  {name:'tower',    x: -32,z:-42, db:-5},
  {name:'platform', x: 160,z:-114,db:-8},
  {name:'market',   x:-160,z:102, db:-5},
  {name:'reel',     x: -32,z:30,  db:-6},
  {name:'ferry',    x: 160,z:102, db:-8},
  {name:'ferry',    x: 109,z:182, db:-6},
]
type Voice = {
  name: string
  source: AudioBufferSourceNode
  level: GainNode
  world: boolean
  pan?: StereoPannerNode
}
type Station = {voice:Voice, id:number}
type ScoreBuffer={name:SequenceID,loading:boolean,buffer?:AudioBuffer}
type ScoreVoice={source:AudioBufferSourceNode,level:GainNode,began:number,offset:number,rate:number}

export class FieldSound {
  private context?:AudioContext
  private master?:GainNode
  private guns?:GainNode
  private radio=new Radio()
  private weather?:BiquadFilterNode
  private tracks=new Map<string,GainNode>()
  private buffers=new Map<string,AudioBuffer>()
  private voices=new Set<Voice>()
  private requested=new Set<string>()
  private queue:string[]=[]
  private decoding=0
  private started=false
  private pending?:{name:string,db:number,pitch:number,until:number}
  private muted=false
  private cinematic=false
  private scoreBuffer?:ScoreBuffer
  private scoreVoice?:ScoreVoice
  private blastAt=-1
  private blastEcho=false
  private scene?:FrameState
  private location?:Station
  private steps=0
  private quietUntil=2.5
  private dripAt=1.2
  private lastTime=0
  private hold=false
  private siteAt=landmarks.map(()=>0)
  private nextScan=0
  private targets=new WeakMap<AudioParam,number>()

  constructor(private settings:Settings){
    addEventListener('pointerdown',this.unlock,{capture:true,passive:true})
    addEventListener('touchend',this.unlock,{capture:true,passive:true})
    addEventListener('keydown',this.unlock,{capture:true})
    addEventListener('pagehide',()=>this.radio.pause())
    document.addEventListener('visibilitychange',()=>{
      if(document.hidden){
        this.pending=undefined
        this.radio.pause()
        this.stopVoices(true)
        void this.context?.suspend().catch(()=>{})
      }else if(this.context&&!this.settings.muted){
        void this.context.resume().catch(()=>{})
      }
    })
  }

  private unlock=()=>{
    if(document.hidden)return
    if(!this.context){
      const Ctor=window.AudioContext??(window as typeof window & {webkitAudioContext?:typeof AudioContext}).webkitAudioContext
      if(!Ctor)return
      try{
        const ctx=new Ctor()
        this.master=ctx.createGain()
        this.master.gain.value=0
        this.master.connect(ctx.destination)
        this.guns=ctx.createGain()
        this.guns.connect(this.master)
        this.weather=ctx.createBiquadFilter()
        this.weather.type='lowpass'
        this.weather.frequency.value=10800
        this.weather.Q.value=-3
        this.weather.connect(this.master)
        this.context=ctx
      }catch{return}
    }
    if(this.context.state!=='running')void this.context.resume().catch(()=>{})
    this.prime()
  }

  private prime(){
    if(this.started||this.settings.muted||this.settings.volume<.01)return
    this.started=true
    for(const name of core)this.request(name)
  }

  // The three authored soundtracks have their own weather, speech and music.
  // Duck the field bus and clear any queued radio line at the cut.
  setCinematic(active:boolean){
    if(active===this.cinematic)return
    this.cinematic=active
    this.pending=undefined
    this.blastAt=-1
    if(active){
      this.stopVoices(true)
      this.radio.clear()
    }else this.pauseScore()
    if(this.master){
      const volume=active||this.settings.muted?0:this.settings.volume
      this.target(this.master.gain,volume,.024)
    }
  }

  // Only the next or current soundtrack needs a decoded PCM buffer. Keep the
  // compressed single-file URL for replays. A fetch which finishes after a
  // skip can never play itself or overwrite a newer sequence's buffer.
  prepareScore(name:SequenceID){
    const ctx=this.context
    if(!ctx||this.settings.muted||this.settings.volume<.01||this.scoreBuffer?.name===name)return
    const score:ScoreBuffer={name,loading:true}
    this.scoreBuffer=score
    void this.decodeScore(ctx,score)
  }
  private async decodeScore(ctx:AudioContext,score:ScoreBuffer){
    try{
      const response=await fetch(urlFor('audio/'+score.name+'.mp3'))
      if(!response.ok||this.scoreBuffer!==score)return
      const bytes=await response.arrayBuffer()
      if(this.scoreBuffer===score)score.buffer=await ctx.decodeAudioData(bytes)
    }catch{/* A device without audio still runs the 3D sequence and captions. */}
    finally{score.loading=false}
  }

  get scoreState(){
    if(this.settings.muted||this.settings.volume<.01)return 'muted'
    if(this.context?.state!=='running')return 'locked'
    if(this.scoreVoice)return 'playing'
    if(this.scoreBuffer?.loading)return 'loading'
    return this.scoreBuffer?.buffer?'ready':'silent'
  }
  get scoreTime(){
    const voice=this.scoreVoice
    if(!voice||this.context?.state!=='running')return undefined
    return voice.offset+Math.max(0,this.context.currentTime-voice.began)*voice.rate
  }
  private get scoreGain(){
    return this.settings.muted||this.settings.volume<.01?0:this.settings.volume*gain(-2)
  }
  mixScore(){
    if(this.scoreVoice)this.target(this.scoreVoice.level.gain,this.scoreGain,.012)
  }
  resumeScore(){
    if(!document.hidden&&this.context&&this.context.state!=='running')this.unlock()
  }
  startScore(name:SequenceID,offset:number,rate:number){
    const ctx=this.context,track=this.scoreBuffer
    if(!this.cinematic||this.scoreVoice||!ctx||ctx.state!=='running'||!this.scoreGain||rate<=0||
       !track?.buffer||track.name!==name||offset>=track.buffer.duration)return
    // This bus bypasses the ducked game master. The camera follows this
    // AudioContext's clock, including after focus or output-device changes.
    const source=ctx.createBufferSource(),level=ctx.createGain()
    source.buffer=track.buffer
    source.playbackRate.value=rate
    level.gain.value=this.scoreGain
    source.connect(level)
    level.connect(ctx.destination)
    const began=ctx.currentTime
    source.start(began,offset)
    this.scoreVoice={source,level,began,offset,rate}
  }
  pauseScore(){
    const voice=this.scoreVoice
    this.scoreVoice=undefined
    if(!voice)return
    voice.source.stop()
    voice.source.disconnect()
    voice.level.disconnect()
  }

  // Limit concurrent audio decodes. Long stems are decoded only once, and
  // the defence track is not requested during the initial city exploration.
  private request(name:string,priority=false){
    if(!this.context)return
    if(this.requested.has(name)){
      const index=priority?this.queue.indexOf(name):-1
      if(index>0){this.queue.splice(index,1);this.queue.unshift(name)}
      return
    }
    this.requested.add(name)
    if(priority)this.queue.unshift(name)
    else this.queue.push(name)
    this.pump()
  }

  private pump(){
    const ctx=this.context
    if(!ctx||this.settings.muted||this.settings.volume<.01)return
    while(this.decoding<3&&this.queue.length){
      const name=this.queue.shift()!
      this.decoding++
      void this.load(ctx,name).finally(()=>{this.decoding--;this.pump()})
    }
  }

  private async load(ctx:AudioContext,name:string){
    const loop=score.includes(name)
    const path='audio/'+name+(loop||effects.has(name)?'.mp3':'.wav')
    try{
      const response=await fetch(urlFor(path))
      if(!response.ok)return
      const audio=await ctx.decodeAudioData(await response.arrayBuffer())
      releaseURL(path)
      if(loop){
        const source=ctx.createBufferSource(),track=ctx.createGain()
        track.gain.value=0
        track.connect(name==='pulse'?this.master!:this.weather!)
        source.buffer=audio
        source.loop=true
        source.connect(track)
        source.start()
        this.tracks.set(name,track)
      }else this.buffers.set(name,audio)
    }catch{ /* Audio is optional on devices that cannot decode a specific file. */ }
  }

  private target(param:AudioParam,value:number,duration:number){
    if(this.targets.get(param)===value)return
    this.targets.set(param,value)
    const now=this.context!.currentTime
    param.cancelScheduledValues(now)
    param.setTargetAtTime(value,now,duration)
  }

  private surface():string{
    const scene=this.scene
    this.steps++
    if(!scene)return 'step'
    if(scene.phase==='hold')return 'deck'
    if(scene.interior>=0)return 'tile'
    const {x,z}=scene.hero
    const street=Math.abs(x-Math.round(x/64)*64)<6.1||Math.abs(z-Math.round(z/72)*72)<6.1
    return street&&(this.steps%3===0||Math.sin(x*.741+z*.562)>.69)?'splash':'step'
  }

  private release(voice:Voice){
    this.voices.delete(voice)
    if(this.location?.voice===voice)this.location=undefined
    voice.source.disconnect()
    voice.level.disconnect()
    voice.pan?.disconnect()
  }

  private stopVoices(all=false){
    for(const v of this.voices)if(all||v.world){
      this.release(v)
      v.source.stop()
    }
  }

  private makeVoice(name:string,db:number,pitch:number,spatial=false):Voice|undefined{
    const ctx=this.context
    if(!ctx||ctx.state!=='running'||this.settings.muted||this.settings.volume<.01||this.cinematic)return
    const buffer=this.buffers.get(name)
    if(!buffer){this.request(name,true);return}
    // Chain reactions may destroy several barrels on the same physics tick.
    // Keep the first report and a quieter second perspective in each group.
    if(name==='barrel'){
      if(ctx.currentTime-this.blastAt<.085){
        if(this.blastEcho)return
        this.blastEcho=true
        db-=8
      }else{
        this.blastAt=ctx.currentTime
        this.blastEcho=false
      }
    }
    if(this.voices.size>=24){
      const oldest=[...this.voices].find(v=>v.world&&!v.pan&&!effects.has(v.name))
        ??this.voices.values().next().value
      if(oldest){this.release(oldest);oldest.source.stop()}
    }
    const source=ctx.createBufferSource(),level=ctx.createGain()
    const voice:Voice={name,source,level,world:!menu.has(name)}
    level.gain.value=spatial?0:gain(db-6)
    source.buffer=buffer
    source.playbackRate.value=pitch
    source.connect(level)
    if(spatial&&ctx.createStereoPanner){
      voice.pan=ctx.createStereoPanner()
      level.connect(voice.pan);voice.pan.connect(this.master!)
    }else level.connect(name==='rifle'||name==='shotgun'||name==='gatling'?this.guns!:this.master!)
    this.voices.add(voice)
    source.onended=()=>this.release(voice)
    source.start()
    return voice
  }

  play:Sound=(name,db=effects.get(name)??0,pitch=1)=>{
    if(this.cinematic||this.settings.muted||this.settings.volume<.01)return
    // The very first tap both unlocks iOS audio and starts the run. Hold
    // just one short-lived confirmation while the initial sample decodes.
    if((name==='gear'||name==='tap')&&this.context&&
       (this.context.state!=='running'||!this.buffers.has(name))){
      if(name==='gear'||this.pending?.name!=='gear'){
        this.pending={name,db,pitch,until:performance.now()+(name==='tap'?200:550)}
      }
      return
    }
    this.makeVoice(name==='step'?this.surface():name,db,pitch)
  }

  speak=(id:DialogueID)=>{
    this.radio.enqueue(id)
    this.request('vo_'+id,true)
    if(id==='return')this.request('vo_hold')
  }

  private nearby(s:FrameState){
    const {x,z}=s.hero
    const time=s.elapsed
    if(this.hold!==(s.phase==='hold')){
      this.hold=s.phase==='hold'
      this.quietUntil=time+7.5
      if(this.location){
        const v=this.location.voice
        this.release(v)
        v.source.stop()
      }
    }
    if(s.interior<0)this.dripAt=time+1.2
    else if(time>=this.dripAt){
      this.play('leak',-10,between(.78,1.12))
      this.dripAt=time+between(3.2,6.7)
    }
    if(time>=this.nextScan){
      this.nextScan=time+.18
      if(!this.hold){
        if(s.time<75)this.request('vo_warning')
        if(s.found===2)this.request('vo_guard')
        if(s.found===5)this.request('vo_return')
        else for(const part of s.gears){
          if(!part.got&&Math.hypot(part.x-x,part.z-z)<28)this.request('vo_site'+part.id)
        }
      }else if(s.time<30)this.request('vo_final')
      else if(s.wave===2||s.wave===4||s.wave===5)this.request('vo_wave'+(s.wave+1))
      for(let i=0;i<landmarks.length;i++){
        if((i===6)!==this.hold)continue
        const site=landmarks[i],d=Math.hypot(site.x-x,site.z-z)
        if(d>(this.hold?76:49))continue
        this.request(site.name)
        if(this.location||time<this.quietUntil||time<this.siteAt[i]||d>(this.hold?66:29))continue
        const voice=this.makeVoice(site.name,site.db,between(.974,1.016),true)
        if(voice){
          this.location={voice,id:i}
          this.quietUntil=time+9
          this.siteAt[i]=time+(this.hold?between(38,58):between(24,39))
        }
      }
    }
    if(!this.location)return
    const {id,voice}=this.location
    const site=landmarks[id],dx=site.x-x,dz=site.z-z,d=Math.hypot(dx,dz)
    const p=Math.min(1,Math.max(0,(d-8)/((this.hold?73:40)-8)))
    const weight=1.-p*p*(3.-2.*p)
    const screen=(dx*.9266-dz*.376)/Math.max(7,d)
    if(voice.pan)this.target(voice.pan.pan,Math.min(.8,Math.max(-.8,screen)),.042)
    this.target(voice.level.gain,gain(site.db-6)*weight,.064)
  }

  update(s:FrameState){
    this.scene=s
    const live=s.page==='play'&&!document.hidden
    const silent=s.settings.muted||s.settings.volume<.01
    if(this.radio.id){
      if(this.cinematic||s.phase==='won'||s.phase==='lost'||s.phase==='title')this.radio.clear()
      else if(!live)this.radio.pause()
      else{
        const key='vo_'+this.radio.id
        this.request(key,true)
        this.radio.update(this.buffers.get(key),!silent&&this.context?.state==='running'?this.master:undefined)
      }
    }
    if(!this.context||!this.master)return
    const speaking=this.radio.playing
    if(this.guns)this.target(this.guns.gain,speaking?gain(-8):1,speaking?.018:.15)
    if(s.elapsed<this.lastTime){
      this.stopVoices()
      this.siteAt.fill(0)
      this.quietUntil=2.5
      this.dripAt=1.2
      this.nextScan=this.steps=0
      this.hold=false
      this.blastAt=-1
    }
    this.lastTime=s.elapsed
    if(silent){
      if(!this.muted){
        this.pending=undefined
        this.stopVoices(true)
        this.target(this.master.gain,0,.012)
        this.muted=true
      }
      return
    }
    if(this.muted){this.muted=false;this.pump()}
    this.prime()
    if(this.cinematic)return
    if(this.pending){
      const {name,db,pitch,until}=this.pending
      if(performance.now()>until)this.pending=undefined
      else if(this.context.state==='running'&&this.buffers.has(name)){
        this.pending=undefined
        this.makeVoice(name,db,pitch)
      }
    }
    const hold=s.phase==='hold'
    const title=s.phase==='title'
    if(live){
      if(s.hero.z>90||hold)this.request('surf')
      if(s.found>=5||hold){this.request('pulse');this.request('deck')}
      this.nearby(s)
    }else this.stopVoices()
    const quiet=speaking?gain(-4):live||title?1:gain(-7)
    const inside=s.interior>=0&&!title&&(s.phase==='hunt'||s.phase==='return')
    this.target(this.master.gain,s.settings.volume,.033)
    if(this.weather)this.target(this.weather.frequency,inside?1450:10800,.17)
    for(const [name,track] of this.tracks){
      const shore=title?0:hold?1:Math.min(1,Math.max(0,(s.hero.z-98)/50))
      const loud=name==='surf'?-12+20*Math.log10(Math.max(.0001,shore*shore*(3-2*shore)))-(inside?7:0):name==='rain'?(inside?-23:-14):name==='port'?(hold?-21:inside?-16:-13):(hold?-15:-80)
      this.target(track.gain,gain(loud)*quiet,.21)
    }
  }
}

