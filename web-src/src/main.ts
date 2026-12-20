import {standalone} from './files'
import {storedHeight} from './display'
import {hardware,loadAssets} from './assets'
import {makeBackend} from './device'
import {HarborScene} from './scene'
import {HarborGame} from './game'
import {HarborHUD} from './hud'
import {FieldSound} from './audio'
import {Cinema} from './cinema'
import {difficulties} from './contract'
import type {Settings,Controls,DeviceInfo,Simulation} from './contract'

declare const __INSTRUMENT__:boolean
const el=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T
const boot=el('boot'),progress=el('progress'),percent=el('percent'),fill=el('fill'),hint=el('hint')
const retry=el<HTMLButtonElement>('retry')
const query=new URLSearchParams(location.search)
let manual= query.get('renderer')==='gl'
let stopped=false
let recover:((reason:unknown)=>void)|null=null
let rate=0
function update(n:number,label:string){
  if(stopped && !retry.hidden)return
  rate=Math.max(rate,Math.round(n))
  percent.textContent=rate+'%';fill.style.width=rate+'%';progress.textContent=label
}
function problem(reason:unknown){
  if(stopped)return
  stopped=true
  if(recover){recover(reason);return}
  console.error(reason)
  boot.hidden=false
  const file=location.protocol==='file:'&&!standalone
  const note=String(reason instanceof Error?reason.message:reason)
  progress.textContent=file?'请打开单文件离线版':'游戏启动中断'
  percent.textContent=''
  hint.textContent=file?'请双击“雾港撤离-离线版.html”，或将整个网页版目录放到静态网站。':note.slice(0,156)
  retry.hidden=false
  const compatibility=!manual && /webgpu|adapter|设备|管线|shader/i.test(note)
  retry.textContent=compatibility?'尝试 WebGL 2 兼容模式':'重新载入'
  retry.onclick=()=>{if(!compatibility)location.reload();else{query.set('renderer','gl');location.search=query.toString()}}
}
function options(mobile:boolean):Settings{
  let saved:Partial<Settings>={}
  try{saved=JSON.parse(localStorage.getItem('harbour.preferences.v1')||'{}')||{}}catch{}
  const flag=(key:keyof Settings,fallback=true)=>typeof saved[key]==='boolean'?!!saved[key]:fallback
  const number=(key:'zoom'|'volume',min:number,max:number,def:number)=>Number.isFinite(saved[key])?Math.min(max,Math.max(min,saved[key]!)):def
  const {difficulty=0}=saved
  return {resolution:storedHeight(saved.resolution),shake:flag('shake'),difficulty:Number.isInteger(difficulty)&&difficulties[difficulty]?difficulty:0,
    auto:flag('auto'),volume:number('volume',0,1,.56),muted:flag('muted',false),high:flag('high',!mobile),zoom:number('zoom',.74,1.26,1),help:flag('help'),route:flag('route')}
}
function input(sim:HarborGame,hud:HarborHUD,scene:HarborScene,out:Controls){
  const h=hud.input, state=sim.state
  out.fire=h.fire;out.moveX=h.moveX;out.moveY=h.moveY;out.sprint=h.sprint
  if(hud.touch){
    let x=h.stickX,y=h.stickY
    if(Math.hypot(x,y)<.12){
      if(state.settings.auto){
        let distance=20
        let aimX=0,aimZ=0
        for(const z of state.zombies){
          if(z.dead>0||z.hp<=0)continue
          const d=Math.hypot(z.x-state.hero.x,z.z-state.hero.z)
          if(d>=distance||!sim.nav.open(state.hero,z,1.22))continue
          const at=scene.project(z.x,1.2,z.z)
          if(at.x<0||at.y<0||at.x>innerWidth||at.y>innerHeight)continue
          distance=d;aimX=z.x-state.hero.x;aimZ=z.z-state.hero.z
        }
        if(distance<20){out.aimX=aimX;out.aimZ=aimZ;return}
      }
      x=h.moveX;y=h.moveY
    }
    out.aimX=x*.9266+y*.376
    out.aimZ=-x*.376+y*.9266
  }else{
    const aim=scene.pointer(h.pointerX,h.pointerY,state.hero)
    out.aimX=aim.x;out.aimZ=aim.z
  }
}
async function run(){
  if(!standalone&&location.protocol==='file:')throw Error('本地文件模式不支持加载 3D 资产')
  const touch=matchMedia('(pointer:coarse)').matches||(!matchMedia('(pointer:fine)').matches&&navigator.maxTouchPoints>0)
  const cfg=options(touch)
  const audio=new FieldSound(cfg)
  const label=el<HTMLCanvasElement>('hud')
  let canvas=el<HTMLCanvasElement>('scene')
  let generation=0
  const replaceCanvas=()=>{
    const fresh=canvas.cloneNode(false) as HTMLCanvasElement
    canvas.replaceWith(fresh);canvas=fresh
  }
  async function attachRenderer(){
    const id=++generation
    // A hidden mobile tab can keep its JS world and lose its graphics device.
    // Only the current canvas is allowed to report a loss to this session.
    const lost=(why:string)=>{if(id===generation)problem(why)}
    const hw=await hardware(canvas,manual)
    const resources=await loadAssets((n,total,msg)=>update(n*92/total,msg))
    update(92,'准备渲染管线')
    let backend
    try{
      try{
        backend=await makeBackend(hw,resources,lost)
      }catch(e){
        if(!hw.device)throw e
        console.warn('WebGPU fallback:',e)
        hw.device.destroy()
        replaceCanvas()
        manual=true
        backend=await makeBackend(await hardware(canvas,true),resources,lost)
      }
    }finally{
      resources.atlas.forEach(x=>x.close())
      resources.field.close()
      resources.harbour=resources.cast=resources.storm=new Uint8Array(0)
    }
    return {scene:new HarborScene(resources.geometry,resources.layout,canvas,backend),layout:resources.layout}
  }
  let {scene,layout}=await attachRenderer()
  update(96,'检查港口通路')
  const game=new HarborGame(layout,cfg,audio.play)
  game.onDialogue=audio.speak
  const cinema=new Cinema(label,cfg,audio)
  // Intercept the title gesture synchronously so mobile browsers can start
  // inline audio. Direct simulation commands and restarts remain immediate.
  const actions:Simulation={
    get state(){return game.state},
    step:(dt,ctrl)=>game.step(dt,ctrl),
    command(name,value){
      if(cinema.active)return
      if(name==='start'&&game.state.page==='title'){
        game.dressOpening()
        cinema.begin('arrival')
      }
      else game.command(name,value)
    }
  }
  const hud=new HarborHUD(label,actions,layout,audio.play)
  const ctrl:Controls={moveX:0,moveY:0,sprint:false,fire:false,aimX:0,aimZ:-1}
  const stats:DeviceInfo={backend:scene.backend.kind,touch,fps:60}
  let last=performance.now(),acc=0,t=0,frames=0,prev=''
  const saveOptions=()=>{
    const current=JSON.stringify(cfg)
    if(current!==prev){prev=current;try{localStorage.setItem('harbour.preferences.v1',current)}catch{}}
  }
  const pause=()=>{if(game.state.page==='play')game.command('pause');acc=0;last=performance.now();saveOptions()}
  addEventListener('pagehide',pause)
  document.addEventListener('visibilitychange',pause)
  const inspect=()=>{if(__INSTRUMENT__)Object.assign(window,{__harborQA:{game,scene,hud,stats,ctrl,cinema}})}
  inspect()
  let frameHandle=0
  const draw=(now:number)=>{
    if(stopped)return
    try{
      const dt=Math.max(.0001,Math.min(.2,(now-last)/1000))
      last=now
      if(document.hidden){frameHandle=requestAnimationFrame(draw);return}
      if(game.state.lift&&game.state.page==='play'){
        game.state.lift+=dt
        if(game.state.lift>=6)game.state.lift=0
        acc=0
      }else if(!cinema.active&&game.state.page==='play'){
        acc+=dt
        input(game,hud,scene,ctrl)
        while(acc>=1/60){
          const approaching=game.state.phase==='return'
          game.step(1/60,ctrl)
          if(approaching&&game.state.phase==='hold'){
            game.state.lift=.0001
            acc=0
            break
          }
          acc-=1/60
        }
      }else acc=0
      const state=game.state
      const ending=state.phase==='won'?'departure':state.phase==='lost'&&state.timedOut?'fallout':null
      if(cinema.result&&cinema.result!==ending)cinema.resetResult()
      if(ending&&!cinema.result&&!cinema.active)cinema.begin(ending)
      if(state.phase==='hold')cinema.prepareResult('departure')
      if(state.phase==='hunt'&&state.time<18)cinema.prepareResult('fallout')
      if(cinema.active){
        const completed=cinema.advance(dt)
        if(!completed){
          scene.drawFilm(game.state,game.nav,cinema.name!,cinema.time,dt,hud.touch,cinema.paused)
          if(!stopped)frameHandle=requestAnimationFrame(draw)
          return
        }
        if(completed==='arrival')game.command('start')
        acc=0
        frames=t=0
      }
      if(cinema.result)scene.drawFilm(game.state,game.nav,cinema.result,cinema.duration,dt,hud.touch,true)
      else scene.draw(game.state,dt,hud.touch,stats.fps)
      audio.update(game.state)
      hud.draw(dt,scene.project,stats)
      t+=dt;frames++
      if(t>.6){
        stats.fps=Math.round(frames/t);t=0;frames=0
        saveOptions()
      }
      if(!stopped)frameHandle=requestAnimationFrame(draw)
    }catch(e){problem(e)}
  }
  await Promise.all([document.fonts.load('700 28px Harbour').catch(()=>{}),document.fonts.load('700 28px Barlow').catch(()=>{})])
  scene.draw(game.state,0,touch,60)
  hud.draw(0,scene.project,stats)
  update(100,'就绪')
  document.body.dataset.backend=stats.backend
  recover=(reason:unknown)=>{
    cancelAnimationFrame(frameHandle)
    cinema.deviceLost(true)
    pause()
    audio.update(game.state)
    const active=game.state.phase!=='title'&&game.state.page!=='won'&&game.state.page!=='lost'
    const explain=(message:string)=>{
      progress.textContent=active?'图形设备中断，本局已暂停':'图形设备已断开'
      percent.textContent=''
      hint.textContent=message
      retry.textContent=active?'恢复本局':'恢复画面'
      retry.hidden=false
      boot.hidden=false
      retry.focus({preventScroll:true})
    }
    explain(active?'角色位置、零件和剩余时间仍在当前页面。请保持此页打开。':'可以重新连接图形设备，无需重新进入页面。')
    console.info('Render paused',reason)
    retry.onclick=async()=>{
      if(retry.hidden)return
      retry.hidden=true
      rate=0;manual=true
      update(0,'正在恢复画面')
      try{
        replaceCanvas()
        const fresh=await attachRenderer()
        scene=fresh.scene
        stats.backend=scene.backend.kind
        stats.fps=60;frames=0;acc=0;t=0
        inspect()
        pause()
        if(cinema.name)scene.drawFilm(game.state,game.nav,cinema.name,cinema.time,0,hud.touch,true)
        else scene.draw(game.state,0,hud.touch,60)
        if(!cinema.active)hud.draw(0,scene.project,stats)
        document.body.dataset.backend=stats.backend
        label.focus({preventScroll:true})
        stopped=false
        boot.hidden=true
        cinema.deviceLost(false)
        last=performance.now()
        frameHandle=requestAnimationFrame(draw)
      }catch(error){
        explain('重新连接失败，请检查网络与硬件加速后重试。'+String(error).slice(0,84))
      }
    }
  }
  if(!__INSTRUMENT__ && !standalone && window.isSecureContext && 'serviceWorker' in navigator && !document.documentElement.dataset.session){
    // This is optional. Private browsing, low storage and insecure LAN visits can
    // still use the running game without a local copy.
    navigator.serviceWorker.register('./service-worker.js',{scope:'./',updateViaCache:'none'})
      .then(()=>navigator.serviceWorker.ready)
      .then(()=>{document.body.dataset.offline='ready'})
      .catch(()=>{document.body.dataset.offline='online'})
  }
  frameHandle=requestAnimationFrame(()=>{if(!stopped){boot.hidden=true;frameHandle=requestAnimationFrame(draw)}})
}
run().catch(problem)
