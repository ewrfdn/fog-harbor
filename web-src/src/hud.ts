import type { Command, DeviceInfo, FrameState, Hud, HudInput, Layout, Project, Simulation, Sound } from './contract'
import { canHeal, difficulties, districts, kitCapacity, kitRecovery, perks, scorecard, weaponDuration } from './contract'
import { Atlas, C } from './atlas'
import type { SymbolName } from './atlas'
import { urlFor } from './files'
import { HarborControls } from './controls'
import {nextHeight,sizeLabel} from './display'
import type { Action, Area, Point, Stick } from './controls'

const cards:Record<string,[string,string,string]>={
  shotgun_30s:['战术霰弹枪','扇形散射，持续 30 秒','#ff985b'],
  gatling_30s:['转管机枪','连续扫射，持续 30 秒',C.gold],
  fire_rate:['射速强化','每层增加基础射速的 12.5%',C.blue],
  damage:['火力增幅','每层增加基础子弹伤害的 10%',C.red],
  max_hp:['体能强化','每层增加初始生命上限的 10%，补足新增生命','#8feda8'],
  hp_regen:['生命自愈','每层每秒恢复最大生命值的 1%',C.green],
  move_speed:['敏捷步伐','每层增加基础移速的 5%','#baa0ff']
}
const weaponNames={rifle:'突击步枪',shotgun:'霰弹枪',gatling:'转管机枪'}
const clamp=(v:number,lo:number,hi:number)=>Math.max(lo,Math.min(v,hi))
const pad=(v:number,n=2)=>String(Math.round(v)).padStart(n,'0')
function clock(seconds:number){
  const value=Math.ceil(Math.max(seconds-.00001,0))
  return pad(Math.floor(value/60))+':'+pad(value%60)
}
type FullscreenElement=HTMLElement & {webkitRequestFullscreen?:()=>Promise<void>}
type SafariDoc=Document & {webkitFullscreenElement?:Element;webkitExitFullscreen?:()=>Promise<void>}

export class HarborHUD extends Atlas implements Hud {
  readonly input:HudInput
  private controls:HarborControls
  private radio=document.getElementById('radio')!
  private subtitleLayout=''
  private images=new Map<string,HTMLImageElement>()
  private width=1
  private height=1
  private safe:Area={x:0,y:0,w:1,h:1}
  private total=0
  private resultClock=0
  private info:DeviceInfo={touch:false,backend:'WebGPU',fps:0}
  private tip=''
  private tipTime=0
  private lastVolume=.6
  private needsSize=true
  private density=1
  private vignette?:CanvasGradient
  private redEdge?:CanvasGradient
  private shade?:CanvasGradient
  private lifecycle=new AbortController()

  constructor(private canvas:HTMLCanvasElement,private game:Simulation,layout:Layout,private sound:Sound){
    const ctx=canvas.getContext('2d',{alpha:true})
    if(!ctx)throw new Error('无法创建战术界面')
    super(ctx,layout)
    this.controls=new HarborControls(canvas,game,a=>this.activate(a))
    this.input=this.controls.input
    for(const key of perks){
      const image=new Image()
      image.decoding='async'
      image.src=urlFor('cards/'+key+'.webp')
      this.images.set(key,image)
    }
    for(const side of ['left','right','top','bottom']){
      canvas.style.setProperty('--harbor-'+side,'env(safe-area-inset-'+side+', 0px)')
    }
    const opt={signal:this.lifecycle.signal}
    const invalidate=()=>{this.needsSize=true}
    window.addEventListener('resize',invalidate,opt)
    window.visualViewport?.addEventListener('resize',invalidate,opt)
    document.addEventListener('fullscreenchange',invalidate,opt)
    document.addEventListener('webkitfullscreenchange',invalidate,opt)
    this.resize()
    this.controls.begin(this.safe,navigator.maxTouchPoints>0)
  }
  dispose(){
    this.lifecycle.abort()
    this.controls.dispose()
  }
  get touch(){return this.controls.touch}
  private get small(){return this.safe.h<585||this.safe.w<830}
  private get portrait(){return this.safe.h>this.safe.w*1.055||this.safe.w<491}
  private get unit(){return clamp(Math.min(this.safe.w/1600,this.safe.h/900),.62,1.62)}
  private get state():FrameState{return this.game.state}
  private get difficulty(){return difficulties[this.state.settings.difficulty]}

  private resize(){
    const {canvas,ctx}=this
    const w=canvas.clientWidth||window.innerWidth,h=canvas.clientHeight||window.innerHeight
    const dpr=Math.min(window.devicePixelRatio||1,2.25,Math.sqrt(6300000/(w*h)))
    if(!this.needsSize&&this.width===w&&this.height===h&&this.density===dpr)return
    this.needsSize=false
    this.width=w;this.height=h;this.density=dpr
    canvas.width=Math.max(1,Math.round(w*dpr))
    canvas.height=Math.max(1,Math.round(h*dpr))
    ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0)
    ctx.lineJoin='round'
    const css=getComputedStyle(canvas)
    const pad=(k:string)=>Math.max(0,parseFloat(css.getPropertyValue('--harbor-'+k))||0)
    const x=pad('left'),y=pad('top')
    this.safe={x,y,w:Math.max(1,w-x-pad('right')),h:Math.max(1,h-y-pad('bottom'))}
    const d=Math.hypot(w,h)*.5
    this.vignette=ctx.createRadialGradient(w/2,h/2,d*.19,w/2,h/2,d)
    this.vignette.addColorStop(0,'rgba(0,0,0,0)')
    this.vignette.addColorStop(.61,'rgba(0,4,7,.09)')
    this.vignette.addColorStop(1,'rgba(0,2,5,.66)')
    this.redEdge=ctx.createRadialGradient(w/2,h/2,d*.15,w/2,h/2,d)
    this.redEdge.addColorStop(0,'rgba(75,0,0,0)')
    this.redEdge.addColorStop(.6,'rgba(118,4,1,.17)')
    this.redEdge.addColorStop(1,'rgba(194,19,5,.88)')
    if(this.portrait){
      this.shade=ctx.createLinearGradient(0,0,0,h)
      this.shade.addColorStop(0,'rgba(1,7,10,.95)')
      this.shade.addColorStop(.24,'rgba(3,10,15,.77)')
      this.shade.addColorStop(.43,'rgba(1,7,13,.15)')
      this.shade.addColorStop(.76,'rgba(2,7,11,.82)')
      this.shade.addColorStop(1,'rgba(2,7,11,.97)')
    }else{
      this.shade=ctx.createLinearGradient(0,0,w,0)
      this.shade.addColorStop(0,'rgba(2,6,9,.985)')
      this.shade.addColorStop(.295,'rgba(2,7,12,.83)')
      this.shade.addColorStop(.64,'rgba(3,8,10,.16)')
      this.shade.addColorStop(1,'rgba(2,6,8,.08)')
    }
  }
  private overlay(c:string|CanvasGradient|undefined,alpha=1){
    if(!c)return
    this.ctx.globalAlpha=alpha
    this.ctx.fillStyle=c
    this.ctx.fillRect(0,0,this.width,this.height)
    this.ctx.globalAlpha=1
  }
  private get fullscreen(){
    return !!(document.fullscreenElement||(document as SafariDoc).webkitFullscreenElement)
  }
  private async expand(rotate=false){
    const doc=document as SafariDoc
    const root=document.documentElement as FullscreenElement
    try{
      if(this.fullscreen&&!rotate){
        if(doc.exitFullscreen)await doc.exitFullscreen()
        else await doc.webkitExitFullscreen?.()
        return
      }
      if(!this.fullscreen){
        if(root.requestFullscreen)await root.requestFullscreen()
        else if(root.webkitRequestFullscreen)await root.webkitRequestFullscreen()
        else throw new Error()
      }
      if(rotate||(this.touch&&this.portrait)){
        const orientation=window.screen.orientation as ScreenOrientation & {lock?:(mode:string)=>Promise<void>}
        try{
          if(!orientation?.lock)throw new Error()
          await orientation.lock('landscape')
        }catch{
          if(rotate)this.notify('请关闭系统方向锁定，再将手机横过来')
        }
      }
    }catch{
      this.notify(this.touch?'浏览器未开启全屏，可旋转手机横屏游玩':'浏览器未开启全屏，请使用浏览器的全屏命令')
    }
  }
  private notify(message:string){
    this.tip=message
    this.tipTime=2.2
  }
  private activate(a:Action){
    const {settings:cfg,page}=this.state
    if(a!=='mute'&&a!=='less'&&a!=='more')this.sound('tap',-8)
    if(a.startsWith('difficulty:')){
      const index=Number(a.split(':')[1])
      if(page==='title'&&difficulties[index])cfg.difficulty=index
      return
    }
    if(a.startsWith('perk:')||a.startsWith('pin:')){
      const [key,value]=a.split(':')
      this.game.command(key==='pin'?'pin':'perk',Number(value))
      return
    }
    switch(a){
      case 'auto':
        cfg.auto=!cfg.auto
        if(page==='play')this.notify(cfg.auto?'自动连射已开启':this.touch?'按住右摇杆射击':'按住鼠标左键射击')
        break
      case 'route':cfg.route=!cfg.route;break
      case 'help':cfg.help=!cfg.help;break
      case 'mute':
        if(cfg.volume>0)this.lastVolume=cfg.volume
        cfg.muted=!cfg.muted
        if(!cfg.muted&&cfg.volume<=0)cfg.volume=this.lastVolume
        if(!cfg.muted)this.sound('tap',-8)
        if(page==='play')this.notify(cfg.muted?'游戏静音':'游戏声音已开启')
        break
      case 'more':
      case 'less':
        if(cfg.volume>0)this.lastVolume=cfg.volume
        cfg.volume=clamp((Math.round(cfg.volume*10)+(a==='more'?1:-1))/10,0,1)
        cfg.muted=cfg.volume<=0
        if(!cfg.muted)this.sound('tap',-8)
        break
      case 'high':cfg.high=!cfg.high;break
      case 'shake':cfg.shake=cfg.shake===false;break
      case 'resolution':
      case 'smaller':
        cfg.resolution=nextHeight(this.canvas.clientWidth||1,this.canvas.clientHeight||1,cfg.resolution||0,a==='smaller'?-1:1)
        break
      case 'fullscreen':void this.expand();break
      case 'landscape':void this.expand(true);break
      case 'sprint':break
      case 'heal':
        this.tipTime=0
        this.game.command('heal')
        break
      default:
        this.tipTime=0
        this.game.command(a as Command)
    }
  }
  draw(dt:number,project:Project,info:DeviceInfo){
    this.info=info
    this.resize()
    const page=this.state.page
    this.controls.begin(this.safe,info.touch)
    this.total+=dt
    this.resultClock=page==='won'?this.resultClock+dt:0
    this.tipTime=Math.max(0,this.tipTime-dt)
    this.ctx.clearRect(0,0,this.width,this.height)
    this.overlay(this.vignette)
    switch(page){
      case 'title':this.title();break
      case 'play':this.play(project);break
      case 'map':this.map();break
      case 'upgrade':this.upgrade();break
      case 'won':
      case 'lost':this.result();break
      default:this.dialog()
    }
    if(this.tipTime>0&&page!=='play')this.notice(this.tip,this.safe.y+this.safe.h*.91,15,C.gold)
  }
  private button(action:Action,label:string,x:number,y:number,w:number,h:number,tail='',fs=h*.373,icon?:SymbolName){
    const hot=this.controls.button(action,x,y,w,h)
    const fg=hot?C.ink:C.paper
    const gap=Math.max(10,h*.339)
    const right=tail||'»'
    this.rect(x,y,w,h,hot?C.gold:'rgba(15,27,34,.92)')
    if(!hot)this.rect(x,y+h-1,w,1,C.edge)
    if(icon)this.symbol(icon,x+gap+fs*.516,y+h/2,fs*.483,fg)
    const l=x+gap+(icon?fs*1.584:0)
    const tailW=Math.min(w*.532,tail?Math.max(fs*1.41,Array.from(right).length*fs*.811):fs*1.28)
    this.text(label,l,y+h*.495,fs,fg,'left',false,Math.max(12,x+w-l-gap*1.7-tailW))
    this.text(right,x+w-gap,y+h*.496,tail?fs*.838:fs*1.249,hot?C.ink:C.muted,'right',!tail,tailW)
  }
  private stripes(x:number,y:number,s:number){
    for(let i=0;i<5;i++)this.line(x+i*11*s,y+10*s,x+(i*11+9)*s,y-12*s,C.gold,5*s)
    this.text('生 化 废 墟',x+79*s,y,22*s,C.gold)
  }
  private port(x:number,y:number,s:number){
    this.text('06',x-12*s,y-41*s,88*s,'#d3dcdbbd','right',true)
    this.text('S O U T H   Q U A Y',x-12*s,y+9*s,18*s,C.paper,'right',true)
    this.rect(x,y-76*s,4*s,92*s,C.gold)
  }

  private difficultyPicker(x:number,y:number,w:number,h:number){
    const {hp,density,supply}=this.difficulty
    const gap=h*.14,bw=(w-gap*(difficulties.length-1))/difficulties.length
    this.text('行动难度',x,y,h*.405,C.gold,'left',false,w*.45,true)
    if(!this.touch)this.text('← → 切换    /    1–4 直选',x+w,y,h*.33,C.muted,'right',false,w*.56,true)
    const top=y+h*.5
    difficulties.forEach(({name},i)=>{
      const left=x+i*(bw+gap)
      const hot=this.controls.button(`difficulty:${i}`,left,top,bw,h)
      const active=this.state.settings.difficulty===i
      this.rect(left,top,bw,h,active?'#38291a':hot?'#283b44':'rgba(15,27,34,.94)')
      this.outline(left,top,bw,h,active?C.gold:hot?C.paper:C.edge,active?Math.max(1.5,h*.043):1)
      this.text(name,left+bw/2,top+h*.49,h*.44,active?C.gold:C.paper,'center',false,bw*.86)
    })
    this.text(`僵尸血量 ×${hp}   密度 ×${density}   地图补给 ${supply*100}%`,x,y+h*2.02,h*.362,C.muted,'left',false,w,true)
  }

  private title(){
    this.overlay(this.shade)
    const {x,y,w,h}=this.safe
    const wide=this.fullscreen?'退出全屏':'进入全屏'
    if(this.portrait){
      const k=Math.min(w/392,h/721,1.58)
      const l=x+w*.077,bw=w*.846
      const top=y+Math.max(h*.063,31*k)
      this.stripes(l+3*k,top,k*.79)
      this.text('雾港撤离',l-3*k,top+56*k,k*67,C.paper,'left',false,bw)
      this.text('F O G    H A R B O R',l+1,top+108*k,22*k,C.muted,'left',true)
      this.text(this.info.backend,l+bw,top,15*k,C.muted,'right',true)
      this.text('18 分钟内集齐六件零件，赶到六码头闸机。',l,top+156*k,16*k,C.paper,'left',false,bw)
      this.text('守住楼顶停机坪 6 分钟，等最后一班直升机。',l,top+183*k,16*k,C.muted,'left',false,bw)
      const bottom=y+h-Math.max(24*k,h*.037)
      const dy=Math.min(h*.084,63*k)
      const menu=bottom-dy*4-23*k
      this.button('start','开始行动',l,menu,bw,dy*.90,this.touch?'':'回车',20*k)
      this.button('controls','操作说明',l,menu+dy,bw,dy*.86,'',18*k)
      this.button('options','游戏设置',l,menu+dy*2,bw,dy*.86,'',18*k)
      this.button('fullscreen',wide,l,menu+dy*3,bw,dy*.86,'',18*k,'expand')
      this.symbol('rotate',l+10*k,bottom,10*k,C.gold)
      this.text(this.touch?'建议横屏 · 点此尝试旋转屏幕':'建议使用横向窗口，也可直接开始',l+34*k,bottom,14*k,C.muted,'left',false,bw-37*k)
      if(this.touch)this.controls.button('landscape',l,bottom-22*k,bw,44*k)
      this.difficultyPicker(l,menu-128*k,bw,46*k)
      return
    }
    if(this.small){
      const k=Math.min(w/727,h/389,1.389)
      const l=x+w*.061,top=y+(h-365*k)*.5
      const bw=Math.min(w*.439,284*k)
      this.stripes(l+2*k,top+15*k,.658*k)
      this.text('雾港撤离',l-3*k,top+61*k,57*k,C.paper,'left',false,bw)
      this.text('F O G    H A R B O R',l,top+105*k,17*k,C.muted,'left',true)
      this.text('集齐六件零件，赶到六码头闸机。',l,top+136*k,13.41*k,C.paper,'left',false,bw)
      this.button('start','开始行动',l,top+162*k,bw,46*k,this.touch?'':'回车',17*k)
      this.button('controls','操作说明',l,top+215*k,bw,43*k,'',16*k)
      this.button('options','游戏设置',l,top+265*k,bw,43*k,'',16*k)
      this.button('fullscreen',wide,l,top+315*k,bw,43*k,'',16*k,'expand')
      this.text('18:00  /  搜索       06:00  /  坚守',x+w-29*k,y+26*k,13*k,C.paper,'right',false,w*.45,true)
      this.text(this.info.backend,x+w-29*k,y+50*k,15*k,C.muted,'right',true,96*k,true)
      const panelW=Math.min(w*.437,337*k),panelX=x+w*.939-panelW
      this.rect(panelX-14*k,top+222*k,panelW+28*k,136*k,C.panel)
      this.difficultyPicker(panelX,top+247*k,panelW,42*k)
      return
    }
    const u=this.unit,l=x+w*.071,t=y+h*.49-309*u
    this.stripes(l+3*u,t-66*u,u)
    this.text('雾港撤离',l-7*u,t+26*u,114*u,C.paper)
    this.text('F O G    H A R B O R',l+3*u,t+110*u,38*u,C.muted,'left',true,249*u)
    this.rect(l+274*u,t+112*u,185*u,2*u,C.edge)
    this.text('集齐六件零件，赶到六码头闸机。',l,t+162*u,21*u,C.muted)
    this.button('start','开始行动',l,t+354*u,372*u,68*u,this.touch?'':'回车',23*u)
    this.button('controls','操作说明',l,t+432*u,372*u,58*u,'',22*u)
    this.button('options','游戏设置',l,t+500*u,372*u,58*u,'',22*u)
    this.button('fullscreen',wide,l,t+568*u,372*u,58*u,'',22*u,'expand')
    this.difficultyPicker(l,t+217*u,372*u,48*u)
    this.text('18:00    /    搜索',l,y+h-59*u,16*u,C.muted)
    this.text('06:00    /    坚守',l+182*u,y+h-59*u,16*u,C.muted)
    this.text(this.info.backend,l+374*u,y+h-59*u,19*u,C.muted,'right',true)
    this.port(x+w-57*u,y+h-58*u,u)
  }
  private dialog(){
    this.overlay('rgba(0,9,14,.72)')
    const {x,y,w,h}=this.safe
    const s=this.state,page=s.page,cfg=s.settings
    const options=page==='options',help=page==='controls',confirm=page==='confirm'
    const flat=this.small&&!this.portrait
    const unit=flat?clamp(Math.min(w/745,h/396),.62,1.25):this.portrait?Math.min(w/412,h/733,1.42):this.unit
    const bw=Math.min(w-17*unit,(flat?(confirm?441:702):this.portrait?386:help?734:624)*unit)
    const bh=(flat?(confirm?258:help?353:options?362:322):confirm?337:options?705:help?650:554)*unit
    const boxY=y+(h-bh)/2,boxX=x+(w-bw)/2
    const gap=(flat?18:this.portrait?19:41)*unit
    const l=boxX+gap,rowW=bw-2*gap
    this.rect(boxX,boxY,bw,bh,'rgba(8,19,26,.988)')
    this.rect(boxX,boxY,bw,3.48*unit,C.gold)
    this.outline(boxX,boxY,bw,bh,C.edge)
    const title=options?'游戏设置':confirm?'放弃这次行动？':help?'操作说明':'行动暂停'
    const titleY=boxY+(flat?36:61)*unit
    this.text(title,l,titleY,(flat?24:this.portrait?27:39)*unit,C.paper)
    if(options)this.text(this.info.backend,l+rowW,titleY,(flat?17:23)*unit,C.gold,'right',true)
    if(confirm){
      this.text('本局进度会丢失。',l,boxY+(flat?78:116)*unit,(flat?16:20)*unit,C.muted)
      this.button('back','留在本局',l,boxY+(flat?109:163)*unit,rowW,(flat?49:59)*unit,this.touch?'':'Esc',unit*(flat?16:21))
      this.button('title','返回标题',l,boxY+(flat?173:235)*unit,rowW,(flat?49:59)*unit,'',unit*(flat?16:21))
      return
    }
    if(help){
      const touch=this.touch
      const supplies=this.difficulty.supply>0
      const rows=touch?[
        ['左摇杆','拖动行走，继续推过外圈可冲刺'],
        ['右摇杆','拖动瞄准射击，自动连射时可辅助瞄准'],
        ['冲刺键','点击切换，松开左摇杆结束冲刺'],
        supplies?['急救包','点按治疗，靠近补给自动拾取']:['自动拾取','靠近零件和经验碎片，地图无补给'],
        ['雷达','点开地图，点零件设置目标'],
        ['升级','轻触一张强化卡，继续行动'],
        ['暂停键','查看设置或返回标题'],
        ['全屏','横屏时双手操作更舒适']
      ]:[
        ['W A S D  /  方向键','沿屏幕方向移动'],
        ['鼠标  /  T','瞄准，切换自动连射或按住左键'],
        ['Shift  /  滚轮','冲刺时停止射击，滚轮调远近'],
        ['M  /  Tab','暂停并打开地图，点击零件选目标'],
        ['G  /  H','切换地面路线或按键提示'],
        supplies?['F  /  点击急救包','受伤后治疗，靠近补给自动拾取']:['靠近道具','自动拾取零件和经验碎片，地图无补给'],
        ['1   2   3','升级三选一，也可用鼠标点击'],
        ['Esc  /  V','暂停游戏或静音']
      ]
      const start=boxY+(flat?75:128)*unit
      const fs=unit*(flat?15:this.portrait?14.25:19)
      const step=unit*(flat?28:48)
      for(let i=0;i<rows.length;i++){
        const row=rows[i],ry=start+i*step
        this.line(l,ry-step*.51,l+rowW,ry-step*.51,C.edge)
        this.text(row[0],l,ry,fs,C.gold,'left',false,rowW*(touch ? .24 : .31))
        this.text(row[1],l+rowW,ry,fs,C.paper,'right',false,rowW*(touch ? .726 : .66))
      }
      if(!flat)this.text((supplies?'红桶会连爆，黄箱有补给。':'红桶会连爆，地图无补给。')+'第三件零件由断链者看守。',l,boxY+532*unit,fs,C.green,'left',false,rowW)
      this.button('back','返回',l,boxY+bh-(flat?58:95)*unit,rowW,(flat?42:58)*unit,this.touch?'':'Esc',fs*1.1)
      return
    }
    if(page==='pause'){
      const summary=clock(s.time)+'   /   '+s.found+' 件零件   /   '+s.kills+' 击杀'
      this.text(this.difficulty.name+'难度',flat?l+120*unit:l+rowW,titleY,(flat?16:20)*unit,C.gold,flat?'left':'right')
      this.text(summary,flat?l+rowW:l,flat?titleY:boxY+116*unit,(flat?15:19)*unit,C.muted,flat?'right':'left',false,rowW*(flat?.6:1))
      const start=boxY+(flat?80:162)*unit
      const actions:[Action,string][]=[['resume','继续游戏'],['controls','操作说明'],['options','游戏设置'],['confirm','放弃本局']]
      for(let i=0;i<actions.length;i++){
        const [a,label]=actions[i]
        const aw=flat?(rowW-10*unit)*.5:rowW
        this.button(a,label,l+(flat?i%2*(aw+10*unit):0),start+(flat?Math.floor(i/2)*73:i*69)*unit,aw,(flat?61:58)*unit,i===0&&!this.touch?'Esc':'',(flat?19:22)*unit)
      }
      const h=s.hero,pct=(v:number)=>+(v*100).toFixed(1)+'%'
      this.text('火力 +'+pct(h.damageBonus)+'    射速 +'+pct(h.fireBonus)+'    移速 +'+pct(h.speedBonus)+'    自愈 '+pct(h.regen)+' / 秒',l,boxY+bh-49*unit,(flat?15:17)*unit,C.muted,'left',false,rowW)
      return
    }
    const list:[Action,string,string][]=[
      ['fullscreen','显示模式',this.fullscreen?'全屏':'窗口'],
      ['resolution','3D 分辨率',sizeLabel(this.canvas.clientWidth||1,this.canvas.clientHeight||1,cfg.resolution||0)],
      ['high','画面质量',cfg.high?'精细':'流畅'],['shake','战斗镜头震动',cfg.shake===false?'关闭':'开启'],
      ['auto','射击方式',cfg.auto?'自动连射':this.touch?'按住右摇杆':'按住左键'],
      ['mute','游戏声音',cfg.muted?'关闭':'开启'],['less','音量',''],
      ['route','地面路线',cfg.route?'显示':'隐藏'],['help','操作提示',cfg.help?'显示':'隐藏'],
      ['back','返回',this.touch?'':'Esc']
    ]
    const start=boxY+(flat?72:107)*unit
    const ah=unit*(flat?47:50),step=unit*(flat?54:57),fs=unit*(flat?16:this.portrait?18:21)
    const ww=flat?(rowW-12*unit)/2:rowW
    list.forEach(([a,label,tail],i)=>{
      const ax=l+(flat?Math.floor(i/5)*(ww+12*unit):0)
      const ay=start+(flat?i%5:i)*step
      if(a==='resolution'){
        this.rect(ax,ay,ww,ah,'#14242e')
        const bw=Math.min(ah,ww*.14),last=ax+ww-bw
        const first=last-bw-ww*.356
        this.text(label,ax+ah*.32,ay+ah*.5,fs,C.paper,'left',false,first-ax-ah*.48)
        this.text(tail,(first+bw+last)/2,ay+ah*.5,fs*.91,C.green,'center',false,ww*.341)
        for(const [bx,act,symbol] of [[first,'smaller','‹'],[last,'resolution','›']] as const){
          const hot=this.controls.button(act,bx,ay,bw,ah)
          this.rect(bx,ay,bw,ah,hot?C.gold:'#23343e')
          this.text(symbol,bx+bw*.5,ay+ah*.455,fs*1.38,hot?C.ink:C.paper,'center')
        }
      }else if(a==='less'){
        this.rect(ax,ay,ww,ah,'#121f27')
        this.text('音量',ax+ah*.32,ay+ah*.5,fs,C.paper)
        this.text(Math.round(cfg.volume*100)+'%',ax+ww*.454,ay+ah*.5,fs*1.1,C.muted,'center',true)
        for(const sign of [-1,1]){
          const bx=ax+ww-(sign===1?1:2.06)*ah
          const hot=this.controls.button(sign>0?'more':'less',bx,ay,ah,ah)
          this.rect(bx,ay,ah,ah,hot?C.gold:'#23343e')
          this.text(sign>0?'+':'−',bx+ah/2,ay+ah*.478,fs*1.39,hot?C.ink:C.paper,'center')
        }
      }else this.button(a,label,ax,ay,ww,ah,tail,fs)
    })
  }


  private upgrade(){
    this.overlay('rgba(2,10,15,.851)')
    const {x,y,w,h}=this.safe,cx=x+w/2
    const vertical=this.portrait
    const u=vertical?Math.min(w/394,h/746,1.45):Math.min(w/1227,h/731,1.66)
    const t=y+(h-(vertical?694:664)*u)/2
    this.text('L E V E L    '+pad(this.state.level),cx,t+19*u,(vertical?18:25)*u,C.gold,'center',true)
    this.text('选择一项强化',cx,t+69*u,(vertical?31:43)*u,C.paper,'center')
    for(let i=0;i<3;i++){
      const key=this.state.choices[i]
      if(!key||!cards[key])continue
      const [name,desc,accent]=cards[key]
      const bw=vertical?w*.908:346*u,bh=(vertical?155:455)*u
      const bx=vertical?cx-bw*.5:cx+(-551+i*378)*u
      const by=t+(vertical?114+i*173:132)*u
      const active=this.controls.button(`perk:${i}`,bx,by,bw,bh)
      const sy=by-(active&&!vertical&&!this.touch?7*u:0)
      const iw=vertical?Math.min(bw*.369,bh):bw-4*u,ih=vertical?bh:284*u
      this.rect(bx,sy,bw,bh,'#111e24')
      const image=this.images.get(key)
      if(image&&image.complete&&image.naturalWidth>0){
        const scale=Math.max(iw/image.naturalWidth,ih/image.naturalHeight)
        const sw=iw/scale,sh=ih/scale
        this.ctx.drawImage(image,(image.naturalWidth-sw)/2,(image.naturalHeight-sh)/2,sw,sh,bx+(vertical?0:2*u),sy+(vertical?0:2*u),iw,ih)
      }
      const tx=bx+(vertical?iw+16*u:22*u),textW=bx+bw-tx-14*u
      if(vertical)this.rect(bx+iw,sy,2*u,bh,accent)
      else this.rect(bx,sy+284*u,bw,3*u,accent)
      this.outline(bx,sy,bw,bh,active?C.gold:C.edge,active?3*u:1)
      const d=(vertical?30:42)*u,p=vertical?9*u:17*u
      this.rect(bx+p,sy+p,d,d,active?C.gold:C.ink)
      this.text(String(i+1),bx+p+d*.5,sy+p+d*.5,d*.736,active?C.ink:C.paper,'center',true)
      this.text(key.endsWith('30s')?'限时武器':'本局强化',tx,sy+(vertical?31:317)*u,(vertical?13:Math.max(17,11/u))*u,accent,'left',false,textW)
      this.text(name,tx,sy+(vertical?66:359)*u,(vertical?24:32)*u,C.paper,'left',false,textW)
      const fs=vertical?14*u:Math.max(12,19*u)
      const parts=vertical&&desc.length>12?desc.split('，'):[desc]
      parts.forEach((part,j)=>this.text(part,tx,sy+((vertical?106:408)+j*20)*u,fs,C.muted,'left',false,textW))
    }
    this.text(this.touch?'轻触卡片继续     ·     倒计时已暂停':'按 1 / 2 / 3 或点击选择     ·     倒计时已暂停',cx,t+(vertical?662:635)*u,Math.max(12,(vertical?15:19)*u),C.muted,'center',false,w*.94)
  }
  private result(){
    const s=this.state,win=s.page==='won'
    const {x,y,w,h}=this.safe
    const portrait=this.portrait
    const u=portrait?Math.min(w/416,h/680,1.44):Math.min(w/(win?1240:976),h/619,1.62)
    const t=y+h/2
    if(win)this.overlay(this.shade)
    this.overlay(win?'rgba(2,7,9,.189)':s.timedOut?'rgba(12,7,10,.615)':'rgba(2,9,15,.816)')
    const left=win&&!portrait
    const center=left?x+w*.076:x+w*.5
    const align=left?'left':'center'
    const accent=win?C.green:C.red
    const bw=portrait?w*.871:(win?488:784)*u
    const bx=left?center:center-bw*.5
    const record=scorecard(s)
    if(win){
      const shown=Math.round(record.total*(1-(1-Math.min(1,this.resultClock/.93))**3))
      this.text('K I T E   7 1     /     S O U T H   Q U A Y',center,t-259*u,22*u,accent,align,true,bw)
      this.text('撤离成功',center,t-184*u,(portrait?57:73)*u,C.paper,align,false,bw)
      this.text('本轮得分',bx,t-103*u,23*u,C.gold,'left')
      this.text(''+shown,bx+bw,t-107*u,62*u,C.gold,'right',true,bw*.6)
      this.rect(bx,t-65*u,bw,u,C.edge)
      record.labels.forEach((name,i)=>{
        this.text(name,bx,t+(-42+i*31)*u,19*u,C.paper,'left')
        this.text('+'+record.points[i],bx+bw,t+(-42+i*31)*u,22*u,C.green,'right',true)
      })
      this.rect(bx,t+104*u,bw,u,C.edge)
      this.text(this.difficulty.name+'   /   行动时间   '+clock(s.elapsed)+'   /   等级   '+pad(s.level),center,t+143*u,19*u,C.muted,align,false,bw)
    }else{
      this.text('S I G N A L    L O S T',center,t-236*u,27*u,accent,align,true,bw)
      this.text(s.timedOut?'任务失败':'行动失败',center,t-156*u,(portrait?61:84)*u,C.paper,align,false,bw)
      this.text(s.lostReason,center,t-78*u,(portrait?17:22)*u,C.muted,align,false,bw)
      this.rect(bx,t-28*u,bw,1,C.edge)
      const stats=[['生存时间',clock(s.elapsed)],['击杀',''+s.kills],['零件',s.found+'/6'],['等级',''+s.level]]
      const cell=bw/stats.length
      stats.forEach(([k,v],i)=>{
        const sx=bx+(i+.5)*cell
        this.text(k,sx,t+13*u,(portrait?15:18)*u,C.muted,align)
        this.text(v,sx,t+67*u,(portrait?36:48)*u,C.paper,align,true,cell*.9)
      })
      this.rect(bx,t+109*u,bw,1,C.edge)
      this.text(this.difficulty.name+'   /   本轮得分   '+record.total,center,t+144*u,20*u,C.gold,'center',false,bw)
    }
    const width=left||portrait?bw:592*u
    const px=left?bx:center-width/2,btn=(width-16*u)/2
    const hh=portrait?52*u:Math.max(39,59*u)
    this.button('restart','重新行动',px,t+189*u,btn,hh,this.touch?'':'R',Math.max(13,(portrait?18:22)*u))
    this.button('title','返回标题',px+btn+16*u,t+189*u,btn,hh,this.touch?'':'Esc',Math.max(13,(portrait?18:22)*u))
  }
  private map(){
    const g=this.state
    const hold=g.phase==='hold',search=g.phase==='hunt'
    const {x,y,w,h}=this.safe
    const v=this.portrait
    const flat=this.small&&!v
    this.overlay('rgba(2,10,16,.951)')
    const u=v?Math.min(w/393,h/703,1.389):flat?Math.min(w/731,h/391,1.25):this.unit
    const top=y+(h-(v?687:flat?369:818)*u)*.5
    const width=v?Math.min(w*.93,387*u):(flat?691:1257)*u
    const l=x+(w-width)/2
    const chartW=v?width:(flat?422:914)*u
    const chartH=chartW*.757
    const chartY=top+(flat?30:v?53:66)*u
    const mapName=hold?'六码头楼顶停机坪':'雾港城区'
    this.text(mapName,l,top+(flat?12:v?19:24)*u,(flat?19:v?22:33)*u,C.paper)
    this.text('北 ↑',l+chartW,top+(flat?12:v?20:28)*u,(flat?13:v?13:19)*u,C.muted,'right')
    if(v)this.text(clock(g.time),l+chartW*.646,top+17*u,31*u,C.gold,'center',true)
    this.chart(g,{x:l,y:chartY,w:chartW,h:chartH},this.total,(id,p,r)=>{
      this.controls.button(`pin:${id}`,p.x-r,p.y-r,2*r,2*r,true)
    })
    const legend=chartY+chartH+(flat?14:v?18:34)*u
    const fs=(flat?12:v?13:17)*u
    if(this.difficulty.supply){
      this.symbol('kit',l+fs*.49,legend,fs*.401,C.green)
      this.text('急救包',l+fs*1.48,legend,fs,C.muted)
      this.symbol('ammo',l+fs*6.362,legend,fs*.437,C.gold)
      this.text('武器补给',l+fs*7.331,legend,fs,C.muted)
    }else this.text('噩梦 · 无地图补给',l,legend,fs,C.muted)
    if(!hold){
      const rw=fs*9.9
      this.controls.button('route',l+chartW-rw,legend-fs*1.44,rw,fs*2.88)
      this.text((this.touch?'':'G   ')+'地面路线  '+(g.settings.route?'开':'关'),l+chartW,legend,fs,g.settings.route?C.gold:C.muted,'right')
    }
    const panelX=v?l:l+chartW+(flat?25:43)*u,pw=l+width-panelX
    const panelY=v?legend+44*u:top+(flat?27:94)*u
    this.text('行动暂停',panelX,panelY,(flat?20:v?17:31)*u,C.paper)
    if(!v){
      this.text(clock(g.time),flat?panelX+pw:panelX,panelY+(flat?-2:69)*u,(flat?37:64)*u,C.gold,flat?'right':'left',true)
    }
    const basis=panelY+(v?0:flat?41:141)*u
    const rowFont=(flat?14:v?14.2:20)*u
    if(hold){
      this.text('第 '+g.wave+' / 6 波',v?panelX+pw:panelX,basis,rowFont*1.2,C.green,v?'right':'left')
      this.text('守住停机坪，等待直升机',panelX,basis+(flat?56:73)*u,rowFont*1.1,C.paper,'left',false,pw)
      this.text('感染者会从四面涌上楼顶。',panelX,basis+(flat?115:143)*u,rowFont,C.muted,'left',false,pw)
      this.text('每波开始时恢复部分生命。',panelX,basis+(flat?144:182)*u,rowFont,C.muted,'left',false,pw)
    }else{
      this.text('已回收  '+g.found+' / 6',v?panelX+pw:panelX,basis,rowFont,v?C.gold:C.paper,v?'right':'left')
      const rowH=(v?46:flat?31:54)*u
      const rowW=v?(pw-7*u)*.5:pw
      const start=basis+(v?46:flat?32:47)*u
      for(let i=0;i<6;i++){
        const done=g.gears[i]?.got
        const pin=g.pinned===i,near=g.target===i
        const c=done?C.green:near?C.gold:C.muted
        const rx=panelX+(v?i%2*(rowW+7*u):0)
        const ry=start+(v?Math.floor(i/2):i)*rowH
        if(!done)this.controls.button(`pin:${i}`,rx,ry-rowH*.494,rowW,rowH*.986)
        if(v||near)this.rect(rx,ry-rowH*.438,rowW,rowH*.876,near?'#ffbd5616':'#abc4d210')
        const padX=v?7*u:0
        this.text(pad(i+1),rx+padX,ry,rowFont*1.148,c,'left',true)
        this.text(districts[i],rx+padX+rowFont*1.91,ry,rowFont,c,'left',false,rowW-rowFont*(v?5.28:5.5))
        const tail=done?(v?'完成':'已收集'):pin?(v?'标记':'已标记'):near?'最近':''
        this.text(tail,rx+rowW-rowFont*.45,ry,rowFont*.811,c,'right')
      }
      const desc=g.lockedGear>=0?(g.guardianSlain?'封锁解除，回到标记处拾取零件':'第三件零件已锁定，先击杀断链者'):search?
        (this.touch?'点选零件或区域，再点一次取消标记':'按 1–6 或点选零件，右键取消标记'):'到六码头闸机，发电机将自动启动'
      const after=start+(v?2:5)*rowH+(v?54:flat?31:67)*u
      this.text(desc,panelX,after,(v?14:flat?13:17)*u,search?C.muted:C.green,'left',false,pw)
    }
    const bh=(v?49:flat?42:59)*u
    this.button('resume','关闭地图',panelX,top+(v?626:flat?319:721)*u,pw,bh,this.touch?'':'M',(v?18:flat?15:21)*u)
  }


  private bar(x:number,y:number,w:number,h:number,f:number,color:string,segments=1){
    this.rect(x,y,w,h,'rgba(78,100,103,.53)')
    this.rect(x,y,w*clamp(f,0,1),h,color)
    for(let i=1;i<segments;i++)this.rect(x+i*w/segments,y,Math.max(.88,h*.18),h,C.ink)
  }
  private kitSlot(x:number,y:number,u:number,small=false){
    const h=this.state.hero,ready=canHeal(h),empty=!h.kits
    const tint=ready?C.green:C.muted
    const amount=h.kits+' / '+kitCapacity
    const w=(small?108:192)*u,height=(small?42:78)*u
    this.rect(x,y,w,height,C.panel)
    this.rect(x,y,(small?2.5:4)*u,height,ready?C.green:C.soft)
    if(small){
      this.symbol('medbag',x+16*u,y+21*u,9*u,empty?C.soft:C.green)
      this.text('急救包',x+31*u,y+12*u,13*u,empty?C.muted:C.paper)
      this.text(amount,x+w-7*u,y+12*u,15*u,empty?C.soft:C.green,'right',true,27*u)
      this.text('[F]  '+(ready?'治疗':empty?'用完':'满血'),x+31*u,y+30*u,12*u,tint)
    }else{
      const hint=ready?'治疗 +'+Math.round(kitRecovery*100)+'%':empty?'已用完':'生命已满'
      this.symbol('medbag',x+30*u,y+39*u,16*u,empty?C.soft:C.green)
      this.text('急救包',x+57*u,y+27*u,22*u,empty?C.muted:C.paper)
      this.text(amount,x+w-14*u,y+27*u,25*u,empty?C.soft:C.green,'right',true,46*u)
      if(ready)this.rect(x+57*u,y+44*u,24*u,22*u,C.green)
      else this.outline(x+57*u,y+44*u,24*u,22*u,C.soft,1.4*u)
      this.text('F',x+69*u,y+55*u,20*u,ready?C.ink:C.muted,'center',true)
      this.text(hint,x+90*u,y+55*u,16*u,tint,'left',false,94*u)
    }
    this.controls.button('heal',x,y,w,height)
    const {pointerX:px,pointerY:py}=this.input
    const hover=px>=x&&px<=x+w&&py>=y&&py<=y+height
    if(hover){
      this.outline(x,y,w,height,ready?C.green:C.soft,1.6*u)
      this.circle(px,py,4*u,C.ink)
      this.circle(px,py,2.6*u,C.paper)
    }
    return hover
  }
  // The text can wrap to two lines. Keep it between the two thumb pads on
  // phones and between the weapon panel and the radar on larger screens.
  private placeRadio(bottom:number,maxWidth:number,px:number){
    if(this.radio.hidden)return
    const {x,y,w,h}=this.safe
    const css=`left:${x+w/2}px;bottom:${this.height-y-h+bottom}px;max-width:${maxWidth}px;font-size:${px}px`
    if(this.subtitleLayout===css)return
    this.radio.style.cssText=this.subtitleLayout=css
  }
  private play(project:Project){
    const s=this.state,hero=s.hero
    const {x,y,w,h}=this.safe,cx=x+w*.5,b=y+h,r=x+w
    if(s.lift){
      this.placeRadio(h*.09,w*.9,clamp(Math.min(w/23,h/28),14,30))
      return
    }
    const talking=!this.radio.hidden
    const hold=s.phase==='hold',done=s.found===6
    const accent=s.time<=60?C.red:done?C.green:C.gold
    const low=hero.hp/hero.maxHp<.28
    const danger=Math.max(low ? .321+.203*Math.sin(6*this.total) : 0,s.hurt*2)
    if(danger>.001)this.overlay(this.redEdge,Math.min(1,danger))
    const zone=hold?'楼顶停机坪 / 06':districts[s.region]||'雾港'
    const stateText=hold?'第 '+s.wave+' / 6 波防守':done?'赶到六码头闸机':'港口封锁倒计时'
    const health=Math.min(Math.round(hero.maxHp),Math.ceil(hero.hp))
    const status=hero.sprint?'冲刺中，已停火':s.settings.auto?'自动连射':this.touch?'右摇杆射击':'按住左键射击'
    const word=weaponNames[hero.weapon]
    const ammo=hero.weaponTime>0?hero.weaponTime.toFixed(1)+' 秒':''
    const weaponTint=ammo?C.packs[hero.weapon==='shotgun'?1:2]:C.gold
    const msg=this.tipTime>0?this.tip:s.msgTime>0?s.msg:''
    const compact=this.touch||this.small||this.portrait
    let overKit=false
    this.markers(project,compact)
    if(s.boss?.boss)this.heavy(project,compact)
    if(s.elapsed<2.54&&s.phase==='hunt'){
      const f=s.elapsed,amp=Math.min(1,f/.21,(2.54-f)/.52)
      const px=compact?clamp(Math.min(w/23,h/18),15,23):36*this.unit
      this.ctx.save()
      this.ctx.globalAlpha=clamp(amp,0,1)
      this.ctx.translate(cx,y+(compact?(this.portrait?116:88)*clamp(this.portrait?w/401:Math.min(w/779,h/394),.817,1.46):162*this.unit))
      this.ctx.transform(1,-.027,-.162,1,0,0)
      this.text('封锁之夜',0,0,px,'#fa5538','center',false,px*6,true)
      this.line(-px*2.21,px*.67,px*2.22,px*.55,'#de482b',px*.059)
      this.ctx.restore()
    }
    if(!compact){
      const u=this.unit
      this.rect(x+29*u,y+26*u,331*u,108*u,C.panel)
      this.rect(x+29*u,y+26*u,4*u,108*u,low?C.red:C.gold)
      this.symbol('kit',x+60*u,y+54*u,10*u,C.red)
      this.text(String(health),x+81*u,y+54*u,33*u,C.paper,'left',true,57*u)
      this.text('/ '+Math.round(hero.maxHp),x+143*u,y+55*u,20*u,C.muted,'left',true)
      this.text('LV. '+pad(s.level),x+338*u,y+54*u,24*u,C.green,'right',true)
      this.bar(x+51*u,y+75*u,286*u,12*u,hero.hp/hero.maxHp,C.red,10)
      this.bar(x+51*u,y+94*u,286*u,6*u,hero.stamina/100,C.gold,5)
      this.bar(x+51*u,y+109*u,286*u,5*u,s.xp/s.xpNeeded,C.green)
      this.text('击杀   '+pad(s.kills,3),x+39*u,y+156*u,19*u,C.paper,'left',false,125*u,true)
      this.text('经验  '+s.xp+' / '+s.xpNeeded,x+169*u,y+156*u,17*u,C.muted,'left',false,188*u,true)
      this.rect(cx-125*u,y+18*u,250*u,91*u,C.panel)
      this.rect(cx-125*u,y+18*u,250*u,3*u,accent)
      this.text(clock(s.time),cx,y+57*u,55*u,s.time<=60?accent:C.paper,'center',true)
      this.text(stateText,cx,y+94*u,16*u,accent,'center')
      this.rect(r-332*u,y+26*u,302*u,95*u,C.panel)
      this.symbol('gear',r-298*u,y+57*u,15*u,accent)
      this.text(s.lockedGear<0?'发电机零件':s.guardianSlain?'零件已解锁':'击杀断链者',r-270*u,y+56*u,20*u)
      this.text(s.found+' / 6',r-52*u,y+57*u,31*u,accent,'right',true)
      for(let i=0;i<6;i++)this.rect(r-(310-i*44)*u,y+87*u,38*u,9*u,s.gears[i]?.got?accent:C.bars)
      this.text(zone,r-39*u,y+143*u,19*u,C.paper,'right',false,288*u,true)
      this.rect(x+29*u,b-108*u,214*u,78*u,C.panel)
      this.rect(x+29*u,b-108*u,4*u,78*u,ammo?weaponTint:C.green)
      this.symbol('ammo',x+55*u,b-69*u,14*u,weaponTint)
      this.text(word,x+77*u,b-81*u,22*u)
      this.text(status,x+77*u,b-53*u,16*u,C.muted)
      if(ammo){
        this.text(ammo,x+231*u,b-81*u,16*u,weaponTint,'right',false,52*u)
        this.bar(x+33*u,b-33*u,210*u,3*u,hero.weaponTime/weaponDuration,weaponTint)
      }
      if(this.difficulty.supply)overKit=this.kitSlot(x+251*u,b-108*u,u)
      else{
        this.rect(x+251*u,b-108*u,116*u,78*u,C.panel)
        this.text(this.difficulty.name,x+309*u,b-81*u,21*u,C.gold,'center')
        this.text('无补给',x+309*u,b-53*u,16*u,C.muted,'center')
      }
      this.placeRadio(25*u,w-914*u,Math.max(13,21*u))
      if(!talking&&s.settings.help)this.text('Shift  冲刺    T  射击方式    M  地图    Esc  暂停',cx,b-51*u,16*u,'#cbd6da','center',false,551*u,true)
      this.radar(s,r-149*u,b-159*u,107*u)
      this.controls.button('map',r-256*u,b-266*u,214*u,214*u,true)
      this.text('M   战术地图',r-149*u,b-29*u,16*u,C.paper,'center',false,188*u,true)
      if(msg)this.notice(msg,b-126*u,21*u,done?C.green:C.gold,w-914*u)
    }else{
      const v=this.portrait
      const k=clamp(v?w/401:Math.min(w/779,h/394),.817,1.46)
      const inset=9*k
      const top=y+inset
      const side=clamp(w*(v ? .297 : .233),96*k,224*k)
      const left=x+inset,px=r-inset-42*k
      const hpH=(v?54:62)*k
      this.rect(left,top,side,hpH,C.panel)
      this.rect(left,top,2.6*k,hpH,low?C.red:C.gold)
      this.symbol('kit',left+15*k,top+14*k,5.7*k,C.red)
      this.text(String(health),left+25*k,top+14*k,20*k,C.paper,'left',true,side*.27)
      this.text('LV. '+pad(s.level),left+side-9*k,top+14*k,15*k,C.green,'right',true)
      const bw=side-20*k
      this.bar(left+10*k,top+26*k,bw,6.3*k,hero.hp/hero.maxHp,C.red,10)
      this.bar(left+10*k,top+36*k,bw,4*k,hero.stamina/100,C.gold,5)
      this.bar(left+10*k,top+44*k,bw,3.6*k,s.xp/s.xpNeeded,C.green)
      if(!v)this.text('击杀 '+pad(s.kills,3)+'  ·  经验 '+s.xp+'/'+s.xpNeeded,left+8*k,top+hpH+12*k,Math.max(11,12.5*k),C.paper,'left',false,side,true)
      else this.text('击杀 '+pad(s.kills,3),left+4*k,top+hpH+13*k,Math.max(11,12*k),C.paper,'left',false,side,true)
      const tw=v?Math.min(103*k,w*.282):Math.min(153*k,w*.246)
      const clockH=(v?54:57)*k
      this.rect(cx-tw/2,top,tw,clockH,C.panel)
      this.rect(cx-tw/2,top,tw,2.3*k,accent)
      this.text(clock(s.time),cx,top+19*k,30*k,s.time<=60?accent:C.paper,'center',true,tw-9*k)
      this.text(stateText,cx,top+clockH-12*k,Math.max(10.6,11.6*k),accent,'center',false,tw-7*k)
      const rw=clamp(px-(cx+tw/2)-13*k,49*k,139*k)
      const rx=px-rw-6*k
      this.rect(rx,top,rw,42*k,C.panel)
      this.symbol('gear',rx+rw*.227,top+16*k,8.7*k,accent)
      this.text(s.found+' / 6',rx+rw*.657,top+16*k,18*k,accent,'center',true,rw*.49)
      for(let i=0;i<6;i++)this.rect(rx+rw*(.07+i*.146),top+31*k,rw*.118,4*k,s.gears[i]?.got?accent:C.bars)
      this.rect(px,top,42*k,42*k,C.panel)
      this.symbol('pause',px+21*k,top+21*k,12*k,C.paper)
      const pauseR=Math.max(22,23*k)
      this.controls.button('pause',px+21*k-pauseR,top+21*k-pauseR,2*pauseR,2*pauseR)
      const rad=(v?43:39)*k,radarX=r-inset-rad-2*k,radarY=top+rad+54*k
      this.radar(s,radarX,radarY,rad)
      this.controls.button('map',radarX-rad-6*k,radarY-rad-6*k,2*rad+12*k,2*rad+12*k)
      this.symbol('map',radarX-rad*.69,radarY+rad*.783,8*k,C.paper)
      if(s.settings.help)this.text('地图',radarX+6*k,radarY+rad+9*k,Math.max(10.2,11*k),C.paper,'center',false,61*k,true)
      if(!v)this.text(zone,radarX-rad-13*k,top+56*k,Math.max(10.4,12*k),C.paper,'right',false,116*k,true)
      else this.text(zone,cx,top+clockH+14*k,12*k,C.paper,'center',false,tw,true)
      const ww=Math.min((v?135:174)*k,w*(v ? .378 : .285))
      const wy=b-50*k
      this.rect(cx-ww/2,wy,ww,42*k,C.panel)
      this.symbol('ammo',cx-ww/2+14*k,wy+14*k,7.6*k,weaponTint)
      this.text(word,cx-ww/2+27*k,wy+13*k,14*k,C.paper,'left',false,ww-34*k-(ammo?ww*.37:0))
      if(ammo)this.text(ammo,cx+ww/2-7*k,wy+13*k,11*k,weaponTint,'right',false,ww*.35)
      this.text(status,cx,wy+30*k,Math.max(10.4,11*k),C.muted,'center',false,ww-6*k)
      if(ammo)this.bar(cx-ww/2,wy+39*k,ww,3*k,hero.weaponTime/weaponDuration,weaponTint)
      // In portrait the sprint and first-aid buttons are directly above the
      // sticks. Keep the radio below the radar instead, even on short phones.
      this.placeRadio(v?h-248*k:55*k,v?w*.94:Math.max(w*.36,w-458*k),Math.max(12,(v?15:14)*k))
      const noticeY=talking?(v?y+179*k:y+111*k):(v?y+h*.698:wy-22*k)
      const noticeW=v?w*.873:talking?w*.314:w*.402
      if(msg)this.notice(msg,noticeY,Math.max(11.3,13*k),done?C.green:C.gold,noticeW,talking&&!v?left:undefined)
      if(this.touch)this.mobileControls(k)
      else if(this.difficulty.supply)overKit=this.kitSlot(r-inset-108*k,wy,k,true)
      if(!this.touch&&s.settings.help)this.text('Shift 冲刺    T 切换射击    M 地图    '+(this.difficulty.supply?'F 治疗    ':'')+'Esc 暂停',left+3*k,b-19*k,12*k,C.paper,'left',false,(w-ww)*.46,true)
    }
    if(!this.touch&&!overKit)this.crosshair(this.input.pointerX,this.input.pointerY,compact ? .86 : this.unit)
    else if(this.controls.rightActive){
      const p=project(hero.x,1.22,hero.z)
      const len=Math.hypot(this.input.stickX,this.input.stickY)
      const d=Math.min(w,h)*.201
      if(len>.17)this.crosshair(p.x+this.input.stickX/len*d,p.y+this.input.stickY/len*d,.742)
    }
  }
  private notice(message:string,cy:number,px:number,c:string,maxW=this.safe.w*.789,left?:number){
    const {x,w}=this.safe
    const ctx=this.ctx
    ctx.font=this.font(px)
    const tw=Math.min(ctx.measureText(message).width+px*2.18,maxW)
    const l=left??x+(w-tw)/2
    this.rect(l,cy-px*1.18,tw,px*2.36,C.panel)
    this.rect(l,cy-px*1.18,px*.191,px*2.36,c)
    this.text(message,l+tw/2,cy,px,c,'center',false,tw-px*1.33)
  }
  private crosshair(x:number,y:number,u:number){
    const d=this.ctx
    d.save()
    d.translate(x,y)
    d.scale(u,u)
    for(let i=0;i<4;i++){
      this.line(6,0,17,0,C.ink,4)
      this.line(6,0,17,0,C.paper,2.13)
      if(this.state.hit>0)this.line(4,4,9,9,C.red,2.78)
      d.rotate(Math.PI/2)
    }
    this.circle(0,0,1.95,C.gold)
    d.restore()
  }


  private mobileControls(k:number){
    const {x,y,w,h}=this.safe
    const v=this.portrait
    const input=this.input,ctl=this.controls,s=this.state
    const radius=Math.min((v?54:56)*k,w*.159,h*.172)
    const inset=radius*(v?1.403:1.764)
    const bottom=y+h-radius*(v?1.824:1.594)
    ctl.left={x:x+inset,y:bottom,r:radius}
    ctl.right={x:x+w-inset,y:bottom,r:radius}
    const pad=(base:Stick,active:Point|null,mx:number,my:number,caption:string,color:string)=>{
      const o=active||base
      this.circle(o.x,o.y,radius,'rgba(3,12,18,.47)')
      this.circle(o.x,o.y,radius,active?color:'rgba(222,232,229,.48)',1.56*k)
      this.circle(o.x,o.y,radius*.798,'rgba(227,238,235,.19)',.88*k)
      for(const n of [-1,1]){
        this.line(o.x+radius*n*.83,o.y,o.x+radius*n*.981,o.y,'#e0e9dfba',1.33*k)
        this.line(o.x,o.y+radius*n*.83,o.x,o.y+radius*n*.981,'#e0e9dfba',1.33*k)
      }
      const kx=o.x+mx*radius*.623,ky=o.y+my*radius*.623
      this.circle(kx,ky,radius*.385,active?'#19282ced':'#bcd1ce44')
      this.circle(kx,ky,radius*.384,active?color:'#d5e4e2bd',1.47*k)
      if(active)this.circle(kx,ky,4*k,color)
      else if(s.settings.help)this.text(caption,o.x,o.y,Math.max(10.4,12*k),C.paper,'center',false,radius*.671,true)
    }
    pad(ctl.left,ctl.leftActive,input.moveX,input.moveY,'移动',C.green)
    pad(ctl.right,ctl.rightActive,input.stickX,input.stickY,'射击',C.gold)
    const r=Math.min(27*k,radius*.518)
    const ax=ctl.left.x+radius*(v ? .764 : 1.495)
    const ay=bottom-radius*(v?1.651:.819)
    const right=x+w-(ax-x)
    const active=input.sprint||s.hero.sprint
    this.circle(ax,ay,r,active?C.gold:C.panel)
    this.circle(ax,ay,r,active?C.paper:C.gold,1.48*k)
    this.symbol('sprint',ax,ay,r*.546,active?C.ink:C.gold)
    const hit=Math.max(r+3,21)
    ctl.button('sprint',ax-hit,ay-hit,hit*2,hit*2,true)
    const captionY=ay-r-10*k
    if(s.settings.help)this.text('冲刺',ax,captionY,Math.max(10.25,11*k),C.paper,'center',false,r*2.5,true)
    if(!this.difficulty.supply)return
    const ready=canHeal(s.hero),empty=!s.hero.kits
    const tint=ready?C.green:C.muted
    this.circle(right,ay,r,C.panel)
    this.circle(right,ay,r,tint,(ready?2.2:1.48)*k)
    this.symbol('medbag',right,ay-r*.29,r*.39,empty?C.soft:C.green)
    this.text(s.hero.kits+' / '+kitCapacity,right,ay+r*.48,Math.max(11,14*k),empty?C.muted:C.paper,'center',true,r*1.43)
    ctl.button('heal',right-hit,ay-hit,hit*2,hit*2,true)
    const hint=ready?'治疗':empty?'用完':'满血'
    this.text('急救包 · '+hint,right,captionY,Math.max(10.25,11*k),ready?C.green:C.paper,'center',false,68*k,true)
  }
  private heavy(project:Project,compact:boolean) {
    const {x,y,w,h}=this.safe
    const v=this.portrait, a=this.state.boss!, b=a.boss!
    const k=compact?clamp(v?w/401:Math.min(w/779,h/394),.817,1.46):this.unit
    const cx=x+w*.5
    const at=y+(compact?(v?100:71):118)*k
    const width=compact?Math.min(w*(v?.459:.41),278*k):Math.min(w*.32,446*k)
    const left=cx-width*.5,fs=compact?12*k:18*k
    const ink=b.rage?'#ff4326':'#ff7a46'
    const d=Math.hypot(a.x-this.state.hero.x,a.z-this.state.hero.z)
    const call=b.roar>0?'出现':b.assault|| (b.rage?'狂暴':'逼近')
    this.rect(left-.54*fs,at,width+1.08*fs,fs*2.62,'rgba(23,11,9,.88)')
    this.text(b.title,left,at+.94*fs,fs,C.paper,'left',false,width*.58)
    this.text(call+'   '+Math.round(d)+' m',cx+width/2,at+.94*fs,fs*.94,ink,'right',false,width*.4)
    this.bar(left,at+1.79*fs,width,fs*.409,a.hp/a.maxHp,ink,12)
    const head=project(a.x,3.76,a.z)
    if(head.visible && head.y>at+fs*2.86&&head.y<y+h*.85&&head.x>x+20&&head.x<x+w-20){
      if(b.assault)this.text(b.assault,head.x,head.y,fs,C.gold,'center',false,4*fs,true)
      else {
        this.line(head.x-.44*fs,head.y-.45*fs,head.x,head.y,ink,.21*fs)
        this.line(head.x+.44*fs,head.y-.45*fs,head.x,head.y,ink,.21*fs)
      }
    }else{
      const dX=a.x-this.state.hero.x,dZ=a.z-this.state.hero.z
      const dir=Math.atan2((.376*dX+.9266*dZ)*.73,.9266*dX-.376*dZ)
      const off=Math.min(w*.38/Math.max(.01,Math.abs(Math.cos(dir))),h*.255/Math.max(.01,Math.abs(Math.sin(dir))))
      const g=this.ctx
      g.save()
      g.translate(cx+off*Math.cos(dir),y+h/2+off*Math.sin(dir))
      g.rotate(dir)
      this.circle(0,0,fs*.85,C.panel)
      this.circle(0,0,fs*.78,ink,Math.max(1.4,fs*.113))
      this.line(-.3*fs,-.42*fs,.39*fs,0,ink,.21*fs)
      this.line(-.3*fs,.42*fs,.39*fs,0,ink,.21*fs)
      g.restore()
    }
  }
  private markers(project:Project,compact:boolean){
    const s=this.state,p=s.hero,{x,y,w,h}=this.safe
    const k=compact?clamp(Math.min(w/720,h/413),.64,1):this.unit
    const base=project(p.x,.14,p.z)
    const near=(pt:Point)=>pt.x>x+12*k&&pt.x<x+w-12*k&&pt.y>y+12*k&&pt.y<y+h-12*k
    const deck=s.phase==='hold'
    for(const actor of s.zombies){
      if(actor.kind!=='brute'||actor.hp<=0)continue
      const head=project(actor.x,3.12,actor.z)
      if(!head.visible||!near(head))continue
      this.rect(head.x-33*k,head.y-5*k,66*k,9*k,C.ink)
      this.bar(head.x-31*k,head.y-3*k,62*k,5*k,actor.hp/actor.maxHp,C.red)
      if(actor.telegraph>0){
        const a=project(actor.x,.17,actor.z)
        const b=project(actor.x+actor.rush.x*10,.17,actor.z+actor.rush.z*10)
        if(Number.isFinite(b.x)&&Number.isFinite(b.y)){
          this.line(a.x,a.y,b.x,b.y,'#fc442849',38*k)
          this.line(a.x,a.y,b.x,b.y,C.red,2*k)
        }
        this.text('突进',head.x,head.y-16*k,Math.max(11,16*k),C.red,'center',false,54,true)
      }
    }
    // Keep distant icons small and expand only the closest visible supply.
    let nearest=7*7,at:Point|undefined,label='',ink=C.gold
    for(const pack of s.packs){
      const d2=(pack.x-p.x)**2+(pack.z-p.z)**2
      if(pack.used||deck!==(pack.z>175)||d2>26*26)continue
      // Leave the character visible when standing over a spare kit.
      const q=project(pack.x,1.395+Math.max(0,1-d2/4),pack.z)
      if(!q.visible||!near(q))continue
      this.circle(q.x,q.y,13*k,C.panel)
      this.symbol(pack.kind===0?'kit':'ammo',q.x,q.y,7.34*k,C.packs[pack.kind])
      if(d2<nearest){
        nearest=d2
        at=q
        const full=pack.kind===0&&p.kits>=kitCapacity
        label=pack.kind===0?(full?'急救包 · 已满':'急救包'):pack.kind===1?weaponNames.shotgun:weaponNames.gatling
        ink=full?C.muted:C.packs[pack.kind]
      }
    }
    for(const box of s.props){
      if(box.kind!=='crate'||box.spent||box.fuse>=0||deck!==(box.z>175))continue
      const d2=(box.x-p.x)**2+(box.z-p.z)**2
      if(d2>=nearest)continue
      const q=project(box.x,1.6,box.z)
      if(!q.visible||!near(q))continue
      nearest=d2
      at=q
      label='射击开箱'
      ink=C.gold
    }
    if(at){
      const fs=compact?Math.max(11,13*k):17*k
      const half=(label.length*.5+.64)*fs
      const mx=clamp(at.x,x+half+3,x+w-half-3)
      const my=at.y-1.88*fs
      this.rect(mx-half,my-.89*fs,half*2,1.78*fs,C.panel)
      this.text(label,mx,my,fs,ink,'center')
      this.line(at.x-4*k,my+.9*fs,at.x,my+1.15*fs,ink,2*k)
      this.line(at.x+4*k,my+.9*fs,at.x,my+1.15*fs,ink,2*k)
    }
    if(deck)return
    const ready=s.found===6
    const tint=ready?C.green:C.gold
    const dist=Math.hypot(s.destination.x-p.x,s.destination.z-p.z)
    if(s.settings.route&&s.route.length>1&&dist>3.2){
      for(let i=1;i<Math.min(s.route.length-1,13);i++){
        const a=s.route[i],b=s.route[i+1],q=project(a.x,.135,a.z)
        if(!q.visible||q.y<y+63*k||q.y>y+h-82*k||Math.hypot(q.x-base.x,q.y-base.y)<30*k)continue
        const frac=.724+.276*Math.cos(i*.9-this.total*4)
        this.ctx.globalAlpha=frac
        this.circle(q.x,q.y,4.65*k,'#091116bd')
        this.circle(q.x,q.y,3.437*k,tint)
        if(i===4||i===9){
          const next=project(b.x,.137,b.z)
          this.ctx.save()
          this.ctx.translate(q.x,q.y)
          this.ctx.rotate(Math.atan2(next.y-q.y,next.x-q.x))
          for(const j of [-1,1]){
            this.line(-8*k,6*k*j,0,0,C.ink,4*k)
            this.line(-8*k,6*k*j,0,0,tint,2.4*k)
          }
          this.ctx.restore()
        }
        this.ctx.globalAlpha=1
      }
    }
    let marked=false
    const hideY=(compact?88:155)*k
    for(const target of ready?[s.exit]:s.gears){
      if('got' in target&&target.got)continue
      const q=project(target.x,ready?2.02:2.38,target.z)
      if(!q.visible||!near(q)||q.y<y+hideY||q.y>y+h-(compact?91:124)*k)continue
      // A projected pickup underneath a fixed HUD element still needs a
      // visible guide. In particular the east edge is often under the radar.
      const inRadar=compact?q.x>x+w-122*k&&q.y<y+181*k:q.x>x+w-288*k&&q.y>y+h-297*k
      const inThumbs=this.touch&&q.y>y+h-(this.portrait?246:174)*k&&(q.x<x+w*.293||q.x>x+w*.707)
      if(inRadar||inThumbs)continue
      const active=ready||('id' in target&&s.target===target.id)
      if(active)marked=true
      this.circle(q.x,q.y,21*k,C.panel)
      const locked='id' in target && s.lockedGear>=0 && (!s.guardianSlain||target.id!==s.lockedGear)
      this.circle(q.x,q.y,21*k,locked?C.red:tint,1.71*k)
      if(locked){
        this.circle(q.x,q.y-3*k,7*k,C.red,2.8*k)
        this.rect(q.x-10*k,q.y-4*k,20*k,14*k,C.red)
        this.circle(q.x,q.y+2*k,2.5*k,C.ink)
      }else this.symbol(ready?'exit':'gear',q.x,q.y,13.67*k,tint)
      this.line(q.x,q.y+21*k,q.x,q.y+34*k,tint,2*k)
    }
    if(marked||!Number.isFinite(dist)||dist<.1)return
    const dx=s.destination.x-p.x,dz=s.destination.z-p.z
    const vx=.9266*dx-.376*dz,vy=(.376*dx+.9266*dz)*.73
    const angle=Math.atan2(vy,vx)
    const ux=Math.cos(angle),uy=Math.sin(angle)
    const freeX=compact?w*(this.portrait ? .324 : .224):w*.313
    const freeY=compact?h*(this.portrait ? .159 : .192):h*.254
    const step=Math.min(freeX/Math.max(.001,Math.abs(ux)),freeY/Math.max(.001,Math.abs(uy)))
    const ax=x+w*.5+step*ux,ay=y+h*.5+step*uy
    const radius=compact?Math.max(12,15*k):20*k
    const g=this.ctx
    this.circle(ax,ay,radius,C.panel)
    this.symbol(ready?'exit':'gear',ax,ay,radius*.67,tint)
    g.save()
    g.translate(ax,ay)
    g.rotate(angle)
    g.beginPath()
    g.moveTo(radius*1.79,0);g.lineTo(radius*1.132,radius*.394);g.lineTo(radius*1.132,-radius*.394)
    g.closePath()
    g.strokeStyle=C.ink;g.lineWidth=2;g.stroke()
    g.fillStyle=tint;g.fill()
    g.restore()
    const above=compact&&uy>.3
    const ty=ay+(above?-1:1)*radius*(uy>.639&&!above?2.52:1.82)
    this.text((ready?'闸机  ':'')+Math.max(1,Math.round(dist))+' m',ax,ty,Math.max(11,17*k),tint,'center',false,123*k,true)
  }
}

