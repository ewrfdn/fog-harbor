// node qa/fallout.mjs [--realtime] [pc] [mobile]
// Isolate the four endings by approaching each deadline on its last tick.
// No branch is selected by directly assigning a result or a timedOut flag.
import {chromium} from 'playwright-core'
import {attach,watchFilm,skipFilm,filmExit,seekFilm,filmRate} from './session.mjs'
import assert from 'node:assert/strict'
import path from 'node:path'

const site=process.env.SITE||'http://127.0.0.1:8076/'
const out=path.resolve('../dev/tmp')
const realtime=process.argv.includes('--realtime')
const modes=process.argv.slice(2).filter(v=>!v.startsWith('--'))
if(!modes.length)modes.push('pc','mobile')
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})
try{
  for(const mode of modes){
    const mobile=mode==='mobile'
    const page=await browser.newPage({isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,
      viewport:mobile?{width:844,height:390}:{width:1440,height:810}})
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
    page.on('console',m=>{if(['error','warning'].includes(m.type()))errors.push(m.text().slice(0,300))})
    await attach(page)
    await page.goto(site+(mobile?'?renderer=gl':''))
    await page.waitForFunction(()=>document.getElementById('boot').hidden)
    if(mobile)await page.touchscreen.tap(173,201)
    else await page.keyboard.press('Enter')
    await skipFilm(page,'arrival',mobile)
    const snapshot=label=>page.screenshot({path:path.join(out,'fallout-'+mode+'-'+label+'.jpg'),type:'jpeg',quality:94})
    const restart=async()=>{
      if(mobile){
        const [x,y]=await page.evaluate(()=>{
          const b=window.__harborQA.hud.controls.buttons.find(item=>item.action==='restart')
          return [b.x+b.w*.5,b.y+b.h*.5]
        })
        await page.touchscreen.tap(x,y)
      }else await page.keyboard.press('r')
      await page.waitForFunction(()=>{
        const q=window.__harborQA
        return q.hud.controls.page==='play'&&!q.game.state.timedOut&&q.game.state.found===0&&
          !q.cinema.active&&!q.cinema.result
      })
    }
    const deadline=(phase,count)=>page.evaluate(({phase,count})=>{
      const {game:g}=window.__harborQA,s=g.state
      s.phase=phase
      s.found=count
      for(const gear of s.gears)gear.got=gear.id<count
      if(phase==='hold'){s.wave=6;s.hero.x=s.deck.x;s.hero.z=s.deck.z}
      s.time=1/60
      s.elapsed=(phase==='hold'?1200:1080)-s.time
    },{phase,count})
    const audit=()=>page.evaluate(()=>{
      const {game:g,hud,cinema}=window.__harborQA
      const s=g.state
      return {ui:hud.controls.page,shell:s.page,timedOut:s.timedOut,found:s.found,elapsed:s.elapsed,
        active:cinema.active,ending:cinema.result??'',reason:s.lostReason,
        failed:window.failAudit.slice()}
    })
    await page.evaluate(()=>{
      const {game:g,cinema}=window.__harborQA
      const play=cinema.sound.play
      window.failAudit=[]
      g.sound=cinema.sound.play=(id,...args)=>{
        if(id==='fail')window.failAudit.push({active:cinema.active,hidden:document.getElementById('cinema').hidden})
        play(id,...args)
      }
    })
    await deadline('hunt',5)
    const countdown=await watchFilm(page,'fallout')
    await page.keyboard.press('r')
    const stillPlaying=await audit()
    assert.equal(stillPlaying.ui,'play','The failure HUD must wait for the animation')
    assert.equal(stillPlaying.shell,'lost')
    assert.equal(stillPlaying.timedOut,true)
    assert.equal(stillPlaying.found,5)
    assert.equal(stillPlaying.active,true)
    assert.equal(stillPlaying.ending,'')
    assert.deepEqual(stillPlaying.failed,[])
    await page.waitForFunction(()=>window.__harborQA.cinema.sound.scoreState==='playing')
    const sample=realtime?watchFilm:seekFilm
    const before=await sample(page,'fallout',1.47)
    const impact=await sample(page,'fallout',5.44)
    assert.ok(before.stage.blast<0&&impact.stage.blast>2)
    assert.equal(before.speaker,'飞行员')
    assert.equal(impact.speaker,'指挥部')
    assert.notDeepEqual(before.stage.eye,impact.stage.eye)
    assert.ok(impact.stage.heli[13]<0,'Rescue craft present in the timeout sequence')
    await snapshot('strike')
    if(!realtime){
      await seekFilm(page,'fallout',9.4)
      await filmRate(page,1)
    }
    await filmExit(page,'fallout',8000)
    const first=await audit()
    assert.equal(first.ending,'fallout')
    assert.equal(first.ui,'lost')
    assert.equal(first.elapsed,1080)
    assert.deepEqual(first.failed,[{active:false,hidden:true}])
    assert.ok(await page.evaluate(()=>window.__harborQA.scene.stage.blast>7))
    await snapshot('timeout')

    await restart()
    await page.evaluate(()=>{const g=window.__harborQA.game;g.hurt(g.state.hero.maxHp*2)})
    await page.waitForFunction(()=>window.__harborQA.hud.controls.page==='lost',null,{timeout:2500})
    const combat=await audit()
    assert.equal(combat.timedOut,false)
    assert.equal(combat.active,false)
    assert.equal(combat.ending,'')
    assert.equal(combat.failed.length,2)
    assert.notEqual(combat.reason,first.reason)
    await snapshot('combat')

    await restart()
    await deadline('hold',6)
    await skipFilm(page,'departure',mobile)
    const win=await audit()
    assert.equal(win.ui,'won')
    assert.equal(win.ending,'departure')
    assert.equal(win.timedOut,false)
    assert.equal(win.failed.length,2)
    assert.ok(await page.evaluate(()=>window.__harborQA.scene.stage.heli[13]>32))

    await restart()
    await deadline('return',6)
    await page.waitForFunction(()=>window.__harborQA.hud.controls.page==='lost',null,{timeout:2500})
    const missed=await audit()
    assert.equal(missed.timedOut,false)
    assert.equal(missed.found,6)
    assert.equal(missed.active,false)
    assert.equal(missed.ending,'')
    assert.equal(missed.failed.length,3)
    assert.notEqual(missed.reason,first.reason)
    await snapshot('quay')

    await restart()
    await deadline('hunt',0)
    await skipFilm(page,'fallout',mobile,'Escape')
    const replay=await audit()
    assert.equal(replay.ui,'lost')
    assert.equal(replay.ending,'fallout')
    assert.equal(replay.elapsed,1080)
    assert.equal(replay.failed.length,4)
    assert.ok(replay.failed.every(e=>!e.active&&e.hidden))
    await page.keyboard.press('Escape')
    await page.waitForFunction(()=>window.__harborQA.hud.controls.page==='title'&&!window.__harborQA.cinema.result)
    assert.equal((await audit()).timedOut,false)
    assert.deepEqual(errors,[])
    console.log(mode,'timeout, combat, rescue, missed gate, repeat and sound ordering passed',countdown.duration)
    await page.close()
  }
}finally{await browser.close()}
