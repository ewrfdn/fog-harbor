// node qa/cinema.mjs [--realtime] [pc] [mobile]
// In the default run, sample exact poses before a natural finish. With
// --realtime both takes run in real time, including all dialogue and music.
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import path from 'node:path'
import {attach,watchFilm,filmExit,skipFilm,seekFilm,filmRate} from './session.mjs'

const out=path.resolve('../dev/tmp')
const site=process.env.SITE||'http://127.0.0.1:8076/'
const realtime=process.argv.includes('--realtime')
const modes=process.argv.slice(2).filter(v=>!v.startsWith('--'))
if(!modes.length)modes.push('pc','mobile')
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})
try{
  for(const mode of modes){
    const mobile=mode==='mobile'
    const viewport=mobile?{width:844,height:390}:{width:1440,height:810}
    const page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1})
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
    page.on('console',m=>{if(['warning','error'].includes(m.type()))errors.push(m.text().slice(0,280))})
    await attach(page)
    if(mobile)await page.addInitScript(()=>{
      // Simulate an audio device refusing unlock until the next touch.
      window.holdAudio=true
      window.AudioContext=class extends AudioContext{
        constructor(...args){super(...args);void this.suspend()}
        resume(){
          return window.holdAudio?Promise.reject(new DOMException('Gesture needed','NotAllowedError')):super.resume()
        }
      }
    })
    await page.goto(site+(mobile?'?renderer=gl':''))
    await page.waitForFunction(()=>document.getElementById('boot').hidden)
    const start=async()=>{
      if(mobile)await page.touchscreen.tap(173,201)
      else await page.keyboard.press('Enter')
    }
    const snapshot=label=>page.screenshot({path:path.join(out,'cinema-'+mode+'-'+label+'.jpg'),type:'jpeg',quality:95,scale:'css'})
    const mark=async(name,time,label)=>{
      const shot=await (realtime?watchFilm:seekFilm)(page,name,time)
      if(label)await snapshot(label)
      return shot
    }
    const finish=async name=>{
      if(!realtime)await filmRate(page,1)
      await filmExit(page,name,9200)
    }
    await start()
    const intro=await watchFilm(page)
    assert.equal(intro.muted,mobile)
    if(mobile){
      await page.evaluate(()=>{window.holdAudio=false})
      await page.locator('#cinema-audio').tap()
    }
    await page.waitForFunction(()=>window.__harborQA.cinema.sound.scoreState==='playing',null,{timeout:7000})
    const test=await page.evaluate(async()=>{
      const {cinema:c,scene}=window.__harborQA
      // Omit several camera samples while Web Audio continues. A controller
      // tied to a capped simulation dt would now drift behind the dialogue.
      const start=c.time,original=c.advance,until=performance.now()+355
      return new Promise(resolve=>{
        c.advance=function(dt){
          if(performance.now()<until)return null
          this.advance=original
          const moved=original.call(this,dt)
          resolve({elapsed:c.time-start,lag:Math.abs(c.time-c.sound.scoreTime),
            frames:scene.filmFrame,channels:c.sound.scoreBuffer.buffer.numberOfChannels})
          return moved
        }
      })
    })
    assert.ok(test.elapsed>.29&&test.lag<.075&&test.frames>0&&test.channels===2,JSON.stringify(test))
    for(const code of ['KeyM','KeyR','KeyF','KeyT','KeyW'])await page.keyboard.press(code)
    for(const [hide,show] of [['pagehide','pageshow'],['blur','focus'],['device','device']]){
      const suspended=await page.evaluate(async([hide,show])=>{
        const c=window.__harborQA.cinema
        if(hide==='device')c.deviceLost(true)
        else dispatchEvent(new Event(hide))
        const before=c.time
        await new Promise(done=>setTimeout(done,140))
        const held=c.paused&&Math.abs(c.time-before)<.005&&c.sound.scoreTime===undefined
        if(show==='device')c.deviceLost(false)
        else dispatchEvent(new Event(show))
        return held
      },[hide,show])
      assert.ok(suspended,'Clock continued during '+hide)
      await page.waitForFunction(()=>window.__harborQA.cinema.sound.scoreState==='playing',null,{timeout:4000})
    }
    await page.keyboard.press('KeyV')
    assert.equal((await watchFilm(page)).muted,true)
    await page.keyboard.press('KeyV')
    assert.equal((await watchFilm(page)).muted,false)
    const sign=await mark('arrival',3.45,'roof')
    assert.equal(sign.speaker,'指挥部')
    const street=await mark('arrival',18.17,'crowd')
    assert.equal(street.speaker,'飞行员')
    assert.ok(sign.stage.eye[1]>street.stage.eye[1]+8,'Camera did not descend to the street')
    const shelter=await mark('arrival',26.87,'shelter')
    assert.equal(shelter.speaker,'主角')
    const exit=await mark('arrival',32.12,'threshold')
    assert.ok(exit.stage.eye[1]>shelter.stage.eye[1]+6,'Camera did not hand off at the store')
    await finish('arrival')
    const first=await page.evaluate(()=>{
      const {game:g,scene}=window.__harborQA,s=g.state
      return {point:[s.hero.x,s.hero.z],start:scene.layout.start,time:s.time,elapsed:s.elapsed,
        kits:s.hero.kits,auto:s.settings.auto,page:s.page}
    })
    assert.equal(first.page,'play')
    assert.equal(first.kits,1)
    assert.equal(first.auto,true)
    assert.deepEqual(first.point,first.start)
    assert.ok(first.time>1079&&first.elapsed<1)
    await snapshot('control')
    await page.evaluate(()=>{
      const {game:g}=window.__harborQA,s=g.state
      s.hero.x=s.deck.x;s.hero.z=s.deck.z
      s.phase='hold';s.time=1/60;s.wave=6;s.found=6
    })
    const ending=await watchFilm(page,'departure')
    await page.waitForFunction(()=>window.__harborQA.cinema.sound.scoreState==='playing')
    const landed=await mark('departure',6.16,'landed')
    const boarding=await mark('departure',8.64,'boarding')
    const flying=await mark('departure',15.11,'airborne')
    const blast=await mark('departure',21.65,'skyline')
    const horizon=await mark('departure',25.21)
    assert.ok(boarding.stage.heli[13]<ending.stage.heli[13]-6&&flying.stage.heli[13]>landed.stage.heli[13]+3)
    assert.equal(landed.speaker,'飞行员')
    assert.equal(horizon.speaker,'飞行员')
    assert.ok(flying.stage.blast<0&&blast.stage.blast>2)
    assert.notDeepEqual(landed.stage.eye,flying.stage.eye)
    await finish('departure')
    await page.waitForFunction(()=>window.__harborQA.hud.resultClock>=.98)
    await snapshot('won')
    const endPose=await page.evaluate(()=>{
      const {scene,cinema}=window.__harborQA
      return [scene.stage.name,scene.stage.time,scene.stage.blast,scene.filmFrame,cinema.sound.scoreTime]
    })
    assert.ok(endPose[0]==='departure'&&endPose[1]>=25.9&&endPose[2]>6&&endPose[3]>horizon.stage.frame&&endPose[4]===undefined)
    await page.keyboard.press('Escape')
    await page.waitForFunction(()=>window.__harborQA.hud.controls.page==='title'&&!window.__harborQA.cinema.result)
    await start()
    await skipFilm(page,'arrival',mobile,'Enter')
    assert.equal(await page.evaluate(()=>window.__harborQA.game.state.page),'play')
    assert.deepEqual(errors,[])
    console.log(mode,'real-time 3D, context pause, audio, captions, landing, blast and restart OK',test,endPose)
    await page.close()
  }
}finally{await browser.close()}
