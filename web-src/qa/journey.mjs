// node qa/journey.mjs [pc] [gl] [--batch=40]
// Browser regression against the local game server. The JS bundle is built exclusively
// in memory. The campaign uses the normal simulation at 60 Hz with unmodified settings,
// random gears, health, inventory, XP, position, timers and enemy director.
import { chromium } from 'playwright-core'
import { build } from 'esbuild'
import { mkdir, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
import {watchFilm,skipFilm,seekFilm} from './session.mjs'

const base = fileURLToPath(new URL('../',import.meta.url))
const out = path.resolve(base,'../dev/tmp')
const url = process.env.SITE||'http://127.0.0.1:8076/'
const args = process.argv.slice(2)
const batch = Number(args.find(s=>s.startsWith('--batch='))?.split('=')[1]??40)
const modes = args.filter(s=>!s.startsWith('--'))
if (!modes.length) modes.push('pc','gl')
assert.ok(Number.isInteger(batch) && batch>=1 && batch<=240)
assert.ok(modes.every(x=>x==='pc'||x==='gl'),'Expected pc (WebGPU) or gl (WebGL 2 + touch)')
await mkdir(out,{recursive:true})
const bundle = await build({
  absWorkingDir:base,entryPoints:['src/main.ts'],bundle:true,write:false,format:'iife',
  target:['chrome114','safari17','firefox118'],charset:'utf8',define:{__INSTRUMENT__:'true'},
})

// Runs inside the instrumented page. Feed normal DOM input into the actual key and
// touch handlers, then reuse their axes and the renderer's inverse projection.
// The title, map, level-up and restart buttons use Playwright clicks/taps.
function installPilot({batch,touch}) {
  const {game,scene,hud,stats}=window.__harborQA
  const state=game.state, input=hud.input, controls=hud.controls
  const canvas=document.getElementById('hud')
  const step=game.step.bind(game), render=scene.draw.bind(scene)
  const settings={...state.settings}
  const right=15.4/Math.hypot(6.25,15.4), back=6.25/Math.hypot(6.25,15.4)
  const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
  const circuit=[[-7,-5],[7,-5],[7,5],[-7,5]]
  const ratings={damage:6,fire_rate:5,hp_regen:8,max_hp:4,move_speed:2,shotgun_30s:3,gatling_30s:4}
  const regions=new Set(), waves=new Set(), enemies=new Set(), weapons=new Set()
  const captured=new Set(), held=new Set()
  const peaks={calls:0,triangles:0,instances:0,zombies:0,fx:0,shots:0,batch:0}
  const counts={frames:0,movingFrames:0,calls:0,triangles:0,ticks:0,holdTicks:0,keyboard:0,pointer:0,dualStick:0,sprints:0}
  const gears=state.gears.map(g=>({id:g.id,x:g.x,z:g.z}))
  const pickups=[], phases=[],bosses=[]
  let sealed=-1
  let event='title',lastFrame=-1,previous='',lastPhase='title',still=0,travel=0,low=100
  let lane=-1,goal=null,path=[],index=0,nextRoute=0,aimX=0,aimZ=-1,hunting=false
  const actions={moveX:0,moveY:0,sprint:false,fire:false,aimX:0,aimZ:-1}
  const summary=()=>({
    backend:stats.backend,touch:hud.touch,settings,gears,pickups,phases,bosses,guardedGear:sealed,
    encounters:[...state.encounters],titansDown:state.titansDown,guardianSlain:state.guardianSlain,
    counts:{...counts},peaks:{...peaks},regions:[...regions],waves:[...waves],models:[...enemies],weapons:[...weapons],
    minHP:+low.toFixed(2),metres:Math.round(travel),
  })
  const snapshot=()=>({
    event,page:state.page,phase:state.phase,frame:counts.frames,elapsed:+state.elapsed.toFixed(3),seconds:+state.time.toFixed(3),
    found:state.found,level:state.level,kills:state.kills,region:state.region,room:state.interior,wave:state.wave,
    x:+state.hero.x.toFixed(2),z:+state.hero.z.toFixed(2),hp:+state.hero.hp.toFixed(2),weapon:state.hero.weapon,
    actors:state.zombies.length,calls:scene.calls,triangles:scene.triangles,instances:scene.commands.used,
    viewport:[innerWidth,innerHeight],buffer:[scene.canvas.width,scene.canvas.height],
    lockedGear:state.lockedGear,bossHealth:state.boss?.hp??null,film:document.getElementById('cinema').dataset.film,
    victory:+(scene.stage.name==='departure'?scene.stage.time:0).toFixed(2),
  })
  const stop=tag=>{event=tag;captured.add(tag)}
  function keyboard(code,on) {
    if(held.has(code)===on)return
    if(on)held.add(code)
    else held.delete(code)
    window.dispatchEvent(new KeyboardEvent(on?'keydown':'keyup',{code,bubbles:true,cancelable:true}))
    counts.keyboard++
  }
  function pointer(type,id,x,y) {
    canvas.dispatchEvent(new PointerEvent(type,{
      pointerType:touch?'touch':'mouse',pointerId:id,button:0,buttons:type==='pointerup'?0:1,
      clientX:x,clientY:y,bubbles:true,cancelable:true,
    }))
    counts.pointer++
  }
  function heal(){
    if(touch){
      const b=controls.buttons.find(b=>b.action==='heal')
      if(!b)throw Error('Touch heal button is missing')
      for(const type of ['pointerdown','pointerup'])pointer(type,93,b.x+b.w*.5,b.y+b.h*.5)
    }else{
      keyboard('KeyF',true)
      keyboard('KeyF',false)
    }
  }
  function aimPointer(){
    const h=state.hero, target=scene.project(h.x+aimX*3.8,1.2,h.z+aimZ*3.8)
    if(target.x<0||target.x>innerWidth||target.y<0||target.y>innerHeight)return false
    pointer('pointermove',91,target.x,target.y)
    return true
  }
  // Strafe rather than spinning on the locked gear. Only use the eight real
  // stick / WASD directions. Probes are copies, never the simulated character.
  function sidestep(x,y){
    const {hero:h,boss,rocks}=state
    const attack=boss?.boss,rock=rocks[0]
    const danger=rock?.target??(attack?.assault?attack.warning:null)
    const radius=rock?.extent??attack?.radius??0
    const guardian=attack?.stage===0
    if(!guardian&&(!danger||dist(h,danger)>radius+3.1))return [x,y]
    let weight=-Infinity,best=[x,y]
    const near=state.zombies.filter(e=>!e.dead&&dist(h,e)<4.7)
    for(let i=0;i<8;i++){
      const u=Math.cos(i*Math.PI/4),v=Math.sin(i*Math.PI/4)
      const probe={x:h.x,z:h.z}
      game.nav.move(probe,(u*right+v*back)*2.85,(v*right-u*back)*2.85,.414)
      const moved=dist(probe,h)
      let score=moved+(guardian?.04:.65)*(u*x+v*y)
      if(guardian){
        const turn=((h.x-boss.x)*(probe.z-h.z)-(h.z-boss.z)*(probe.x-h.x))/(dist(h,boss)||1)
        score+=.62*turn-Math.abs(dist(boss,probe)-6.9)
        if(!game.nav.open(probe,boss,1.22))score-=8
      }
      if(danger)score-=Math.max(0,radius+.84-dist(danger,probe))*6.5
      for(const enemy of near)score-=Math.max(0,2.4-dist(enemy,probe))*2.7
      if(score>weight){weight=score;best=[u,v]}
    }
    return best
  }
  function steer(){
    const h=state.hero
    // Follow the real HUD route. On the breakwater, patrol between four lane ends.
    if(state.phase==='hold'){
      if(lane<0||dist(h,goal)<1.6){
        lane=(lane+1)%circuit.length
        goal={x:state.deck.x+circuit[lane][0],z:state.deck.z+circuit[lane][1]}
        nextRoute=0
      }
      if(counts.ticks>=nextRoute){
        path=game.nav.route(h,goal)
        nextRoute=counts.ticks+66
        index=0
      }
    }else{
      goal=state.destination
      path=state.route
      index=0
      while(index+1<path.length&&dist(h,path[index+1])<dist(h,path[index]))index++
      if(path.length&&dist(h,path[index])<.63)index++
    }
    if(!path.length)throw Error('No route to '+JSON.stringify(goal))
    while(index<path.length&&dist(h,path[index])<.47)index++
    const q=path[index]||goal
    const dx=q.x-h.x,dz=q.z-h.z,length=Math.hypot(dx,dz)||1
    const [x,y]=sidestep((dx*right-dz*back)/length,(dx*back+dz*right)/length)
    if(counts.ticks%4===0){
      let best=Infinity
      for(const z of state.zombies){
        enemies.add(z.model)
        if(z.dead)continue
        const d=dist(h,z),score=d*(z.kind==='runner'?.81:1)
        if(d>17||score>=best||!game.nav.open(h,z,1.22))continue
        best=score
        aimX=(z.x-h.x)/d
        aimZ=(z.z-h.z)/d
      }
      hunting=best!==Infinity
      if(!hunting){aimX=dx/length;aimZ=dz/length}
    }
    if(touch){
      const l=controls.left,r=controls.right
      if(!controls.leftActive)pointer('pointerdown',91,l.x,l.y)
      if(!controls.rightActive)pointer('pointerdown',92,r.x,r.y)
      pointer('pointermove',91,l.x+x*l.r*.81,l.y+y*l.r*.81)
      pointer('pointermove',92,r.x+(aimX*right-aimZ*back)*r.r*.81,r.y+(aimX*back+aimZ*right)*r.r*.81)
      if(!controls.leftActive||!controls.rightActive||!input.fire)throw Error('Dual-stick control lost')
      counts.dualStick++
      actions.aimX=input.stickX*.9266+input.stickY*.376
      actions.aimZ=-input.stickX*.376+input.stickY*.9266
    }else{
      // Avoid impossible off-canvas cursor input if acceleration outruns the camera.
      if(!aimPointer())return false
      const dir=Math.round(Math.atan2(y,x)*4/Math.PI)
      const mx=Math.round(Math.cos(dir*Math.PI/4)),my=Math.round(Math.sin(dir*Math.PI/4))
      keyboard('KeyW',my<0);keyboard('KeyS',my>0)
      keyboard('KeyA',mx<0);keyboard('KeyD',mx>0)
      keyboard('ShiftLeft',!hunting&&h.stamina>15&&state.phase!=='hold')
      const aim=scene.pointer(input.pointerX,input.pointerY,h)
      actions.aimX=aim.x
      actions.aimZ=aim.z
    }
    actions.moveX=input.moveX
    actions.moveY=input.moveY
    actions.fire=input.fire
    actions.sprint=input.sprint
    if(Math.hypot(actions.moveX,actions.moveY)<.8)throw Error('Movement input not registered')
    if(h.hp<h.maxHp*.47&&h.kits>0)heal()
    return true
  }

  function note(tag){
    if(!captured.has(tag)){stop(tag);return true}
    return false
  }
  function checkpoint(){
    if(state.page!=='play'){stop(state.page);return}
    if(state.boss){
      const b=state.boss.boss
      if(note('boss-'+(b.stage+1)))return
      if(b.assault==='投掷'&&state.boss.telegraph<.48&&note('windup'))return
    }
    if(state.rocks.length&&note('airborne'))return
    // The entrance to each district's objective is more informative than a
    // post-pickup shot, when the gear has already disappeared.
    if(state.phase==='hunt'){
      for(const g of state.gears){
        if(!g.got&&dist(state.hero,g)<4.5&&game.nav.open(state.hero,g)&&note('district-'+(g.id+1)))return
      }
    }
    for(const g of state.gears)if(g.got&&note('district-'+(g.id+1)))return
    if(state.phase==='return'){
      if(note('return'))return
      if(dist(state.hero,state.exit)<9.5)note('gate')
    }
    if(state.phase==='hold'){
      if(note('board'))return
      if(360-state.time>=60*(state.wave-1)+18&&note('wave-'+state.wave))return
      if(state.time<9)note('last-call')
    }
  }
  function tick(){
    const h=state.hero
    const before=state.phase,found=state.found
    const x=h.x,z=h.z
    if(!steer())return false
    step(1/60,actions)
    counts.ticks++
    if(state.boss){
      const b=state.boss.boss
      if(!bosses.some(z=>z.stage===b.stage)){
        bosses.push({stage:b.stage,tick:counts.ticks,found:state.found,wave:state.wave,phase:state.phase})
        enemies.add(state.boss.model)
      }
      if(b.stage===0){
        if(sealed<0)sealed=state.lockedGear
        if(sealed<0||state.lockedGear!==sealed||state.target!==sealed||state.found!==2||state.gears[sealed].got)
          throw Error('Third gear not held by the guardian')
      }
    }
    if(state.found>=3&&(!state.guardianSlain||sealed<0||!state.gears[sealed].got||state.lockedGear!==-1))
      throw Error('Third gear bypassed the boss')
    if(h.sprint)counts.sprints++
    if(before==='hold')counts.holdTicks++
    if(lastPhase!==state.phase){
      phases.push({phase:state.phase,tick:counts.ticks,seconds:+state.time.toFixed(3)})
      lastPhase=state.phase
    }
    if(state.found>found){
      const index=state.gears.findIndex(g=>g.got&&!pickups.some(row=>row.id===g.id))
      if(index<0)throw Error('Missing pickup event')
      pickups.push({id:index,tick:counts.ticks,region:state.region,interior:state.interior,x:+h.x.toFixed(2),z:+h.z.toFixed(2)})
    }
    const moved=Math.hypot(x-h.x,z-h.z)
    if(moved<.025)still++
    else still=0
    if(still>80)throw Error('Blocked for 80 ticks at '+x+','+z)
    if(counts.ticks>86400)throw Error('Exceeded normal campaign duration')
    travel+=Math.min(moved,.21)
    low=Math.min(low,h.hp)
    peaks.zombies=Math.max(peaks.zombies,state.zombies.length)
    peaks.fx=Math.max(peaks.fx,state.fx.length)
    peaks.shots=Math.max(peaks.shots,state.shots.length)
    weapons.add(h.weapon)
    if(state.wave)waves.add(state.wave)
    if(before==='hunt'||before==='return')regions.add(state.region)
    checkpoint()
    return true
  }
  // Keep the application's own RAF, draw calls, HUD and audio alive. Batch only
  // 1/60-s simulation steps, once per rendered frame. Stop on individual ticks.
  game.step=()=>{
    if(event||counts.frames===lastFrame||previous!=='play'||state.page!=='play')return
    lastFrame=counts.frames
    let n=0
    while(!event&&n<batch){
      // Give the camera time to follow. This also keeps points of interest in frame.
      const p=scene.project(state.hero.x,1.2,state.hero.z)
      if(p.x<innerWidth*.19||p.x>innerWidth*.81||p.y<innerHeight*.19||p.y>innerHeight*.81)break
      if(!tick())break
      n++
    }
    if(n)counts.movingFrames++
    peaks.batch=Math.max(peaks.batch,n)
  }
  scene.draw=(...args)=>{
    render(...args)
    counts.frames++
    counts.calls+=scene.calls
    counts.triangles+=scene.triangles
    peaks.calls=Math.max(peaks.calls,scene.calls)
    peaks.triangles=Math.max(peaks.triangles,scene.triangles)
    peaks.instances=Math.max(peaks.instances,scene.commands.used)
    if(!touch&&state.page==='play'&&previous==='play'&&event)aimPointer()
    if(previous!==state.page)held.clear()
    previous=state.page
  }
  window.__journey={
    summary,snapshot,get event(){return event},
    resume:()=>{event=''},
    pick:()=>{
      const scores=state.choices.map(k=>k==='hp_regen'&&state.hero.regen>=.02?4:ratings[k])
      return scores.indexOf(Math.max(...scores))
    },
    resetOK:()=>state===game.state&&state.elapsed===0&&state.time===1080&&state.page==='play'&&
      state.phase==='hunt'&&state.found===0&&state.kills===0&&state.hero.hp===100&&state.level===1&&
      !state.boss&&!state.encounters.some(Boolean)&&!state.titansDown&&state.lockedGear===-1&&
      !state.guardianSlain&&!state.timedOut&&!state.rocks.length&&!document.getElementById('cinema').dataset.film&&
      !document.getElementById('cinema').dataset.result&&
      state.gears.length===6&&state.gears.every(g=>!g.got)
  }
}

async function trial(browser,mode) {
  const touch=mode==='gl',backend=touch?'WebGL 2':'WebGPU'
  const viewport=touch?{width:667,height:375}:{width:1366,height:768}
  const page=await browser.newPage({viewport,deviceScaleFactor:touch?1.5:1,isMobile:touch,hasTouch:touch})
  const prefix=path.join(out,'journey-'+mode+'-')
  const errors=[],warnings=[],images=[],upgrades=[]
  const started=performance.now()
  let intercepted=0
  page.on('pageerror',e=>errors.push(e.message.slice(0,480)))
  page.on('requestfailed',r=>errors.push(r.url()+' '+r.failure()?.errorText))
  page.on('console',m=>{
    if(m.type()==='error')errors.push(m.text().slice(0,480))
    if(m.type()==='warning')warnings.push(m.text().slice(0,480))
  })
  await page.route('**/main.js',route=>{
    intercepted++
    return route.fulfill({contentType:'text/javascript; charset=utf-8',body:bundle.outputFiles[0].text})
  })
  const ready=async fn=>{
    await page.waitForFunction(fn,null,{timeout:55000})
    if(errors.length)throw Error(errors[0])
    if(await page.locator('#retry').isVisible())throw Error(await page.locator('#hint').innerText())
  }
  const snap=async(tag,delay=450)=>{
    await page.waitForTimeout(delay)
    const name=path.basename(prefix)+String(images.length).padStart(2,'0')+'-'+tag+'.jpg'
    const data=await page.evaluate(()=>window.__journey.snapshot())
    assert.ok(data.calls>0&&data.triangles>0&&data.instances>0,'Empty scene at '+tag)
    await page.screenshot({path:path.join(out,name),type:'jpeg',quality:94})
    images.push({tag,name,...data})
    return data
  }
  const press=async(id)=>{
    await page.waitForFunction(id=>window.__harborQA.hud.controls.buttons.some(b=>b.action===id),id,{timeout:5000})
    const [x,y]=await page.evaluate(id=>{
      const b=window.__harborQA.hud.controls.buttons.find(b=>b.action===id)
      return[b.x+b.w*.5,b.y+b.h*.5]
    },id)
    assert.ok(x>0&&x<viewport.width&&y>0&&y<viewport.height,'Button outside viewport '+id)
    if(touch)await page.touchscreen.tap(x,y)
    else await page.mouse.click(x,y)
  }
  const pageIs=async name=>page.waitForFunction(name=>window.__harborQA.game.state.page===name,name,{timeout:5000})
  try{
    await page.goto(url+(touch?'?renderer=gl':''),{waitUntil:'domcontentloaded'})
    await ready(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden)
    assert.equal(intercepted,1)
    const device=await page.evaluate(async()=>{
      const q=window.__harborQA
      const adapter=q.stats.backend==='WebGPU'?await navigator.gpu.requestAdapter():null
      return {backend:q.stats.backend,touch:q.hud.touch,adapter:adapter?.info?.description??'',fallback:adapter?.info?.isFallbackAdapter??null}
    })
    assert.equal(device.backend,backend)
    assert.equal(device.touch,touch)
    await page.evaluate(installPilot,{batch,touch})
    const title=await snap('title',220)
    assert.equal(title.page,'title')
    await press('start')
    await watchFilm(page,'arrival')
    await seekFilm(page,'arrival',2.62)
    await snap('arrival',0)
    await skipFilm(page,'arrival',touch)
    await pageIs('play')
    const start=await snap('start',250)
    assert.equal(start.seconds,1080)
    if(touch)await press('map')
    else await page.keyboard.press('m')
    await pageIs('map')
    await snap('map',180)
    if(touch)await press('resume')
    else await page.keyboard.press('m')
    await pageIs('play')
    console.log(mode,backend,viewport.width+'x'+viewport.height,'started')
    let won
    for(let round=0;round<100;round++){
      await page.evaluate(()=>window.__journey.resume())
      await ready(()=>!!window.__journey.event||!document.getElementById('retry').hidden)
      const event=await page.evaluate(()=>window.__journey.event)
      if(event==='upgrade'){
        const choice=await page.evaluate(()=>{
          const i=window.__journey.pick(),s=window.__harborQA.game.state
          return {index:i,perk:s.choices[i],level:s.level,options:s.choices.join(',')}
        })
        if(!upgrades.length)await snap('upgrade')
        else await page.waitForTimeout(175)
        await press('perk:'+choice.index)
        upgrades.push(choice)
        await page.waitForFunction(prev=>{
          const q=window.__harborQA.game.state
          return q.page!=='upgrade'||q.choices.join(',')!==prev
        },choice.options,{timeout:3000})
        continue
      }
      if(event==='won')await watchFilm(page,'departure')
      const view=await snap(event)
      if(event==='lost')throw Error('Campaign lost '+JSON.stringify(view))
      if(event==='board'||event==='return')console.log(mode,event,view.elapsed+'s',view.kills+' kills')
      if(event==='won'){won=view;break}
    }
    assert.ok(won,'Campaign did not end')
    assert.equal(won.seconds,0)
    assert.equal(won.found,6)
    assert.ok(won.hp>0)
    await seekFilm(page,'departure',Math.max(3,won.victory+.3))
    const ending=await snap('departure',0)
    assert.ok(ending.victory>won.victory)
    await skipFilm(page,'departure',touch,'Escape')
    await page.waitForFunction(()=>window.__harborQA.hud.resultClock>=.98)
    const finale=await snap('aftermath',120)
    assert.ok(finale.victory>=25.9)
    assert.equal(finale.page,'won')
    assert.equal(finale.seconds,0)
    assert.equal(finale.elapsed,won.elapsed)
    assert.equal(finale.film,undefined)
    const summary=await page.evaluate(()=>window.__journey.summary())
    await press('restart')
    await pageIs('play')
    const restart=await snap('restart')
    assert.ok(await page.evaluate(()=>window.__journey.resetOK()),'Restart did not reset the campaign')
    assert.equal(restart.found,0)
    assert.equal(summary.counts.holdTicks,21600)
    for(const key of ['regions','pickups','waves'])assert.equal(summary[key].length,6,key)
    assert.equal(summary.models.length,8)
    assert.ok(summary.models.includes('Colossus'))
    assert.deepEqual(summary.encounters,[true,true,true])
    assert.deepEqual(summary.bosses.map(b=>[b.stage,b.phase,b.found]),[[0,'hunt',2],[1,'return',6],[2,'hold',6]])
    assert.equal(summary.bosses[2].wave,5)
    assert.ok(summary.titansDown>=1&&summary.guardianSlain)
    assert.equal(summary.pickups[2].id,summary.guardedGear)
    assert.deepEqual(summary.phases.map(p=>p.phase),['hunt','return','hold','won'])
    assert.ok(summary.counts.ticks>21600&&summary.counts.movingFrames>0)
    assert.ok(summary.counts.pointer>0)
    if(touch)assert.equal(summary.counts.dualStick,summary.counts.ticks)
    else assert.ok(summary.counts.keyboard>0)
    for(const id of [1,2,3,4,5,6]){
      assert.ok(images.some(i=>i.tag==='district-'+id))
      assert.ok(images.some(i=>i.tag==='wave-'+id))
    }
    assert.deepEqual(errors,[])
    const elapsedMs=Math.round(performance.now()-started)
    await writeFile(prefix+'report.json',JSON.stringify({device,batch,elapsedMs,...summary,images,upgrades,errors,warnings},null,2))
    console.log(mode,'won',won.elapsed+'s',won.kills+' kills',summary.counts.ticks+' ticks',summary.counts.frames+' frames',
      summary.counts.calls+' calls',images.length+' images','peak',JSON.stringify(summary.peaks),'warnings',warnings.length,'restart OK')
    assert.deepEqual(warnings,[])
  }catch(e){
    const state=await page.evaluate(()=>window.__journey?.snapshot()).catch(()=>undefined)
    console.error(mode,state||'not started',errors.slice(0,2),warnings.slice(0,2))
    await page.screenshot({path:prefix+'failure.jpg',type:'jpeg',quality:91}).catch(()=>{})
    throw e
  }finally{await page.close()}
}

const browser=await chromium.launch({
  channel:process.env.BROWSER||'chrome',headless:true,
  args:['--mute-audio','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'],
})
try{for(const mode of modes)await trial(browser,mode)}
finally{await browser.close()}
