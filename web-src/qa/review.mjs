import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const url=pathToFileURL(path.resolve('../previews/行动回放.html')).href
const dir=path.resolve('../dev/tmp')
const b=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio']})
try{
  for(const [width,height] of [[1550,950],[848,410],[390,844],[320,650]]){
    const p=await b.newPage({viewport:{width,height},isMobile:width<900,hasTouch:width<900})
    const err=[]
    p.on('pageerror',e=>err.push(e.message));p.on('console',e=>{if(e.type()==='error')err.push(e.text())})
    await p.context().setOffline(true)
    await p.goto(url)
    await p.evaluate(async()=>await Promise.all([...document.images].map(i=>i.decode())))
    await p.evaluate(()=>document.fonts.ready)
    await p.screenshot({path:path.resolve(dir,'review-'+width+'.jpg'),type:'jpeg',quality:90,fullPage:true})
    assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
    assert.equal(await p.locator('.clip').count(),5)
    for(const index of [1,2,0,3,4]){
      await p.locator('.clip').nth(index).click()
      await p.waitForFunction(()=>{const v=document.querySelector('video');return v.readyState>1&&!v.paused&&v.currentTime>.1})
      const duration=await p.evaluate(()=>document.querySelector('video').duration)
      if(index===4){
        const [min,sec]=(await p.locator('.clip small').nth(4).innerText()).split(':').map(Number)
        assert.ok(Math.abs(duration-min*60-sec)<.51&&duration>450)
        assert.equal(await p.locator('#chapters button').count(),11)
      }else assert.ok(Math.abs(duration-[32.67,26,10,60][index])<.33)
      assert.equal(await p.locator('#detail').isVisible(),index===1||index===2)
      if(index===1||index===2){
        const start=index===2?3.15:19.84
        const pos=()=>p.locator('video').evaluate(v=>v.currentTime)
        await p.locator('#slow').click()
        await p.waitForFunction(t=>{const v=document.querySelector('video');return !v.paused&&v.playbackRate===.5&&v.currentTime>t+.15&&v.currentTime<t+2.98},start)
        await p.locator('video').evaluate((v,t)=>v.currentTime=t+2.97,start)
        await p.waitForFunction(t=>{const v=document.querySelector('video');return v.playbackRate===.5&&v.currentTime>=t-.05&&v.currentTime<t+.6},start)
        await p.locator('#next').click()
        await p.waitForFunction(()=>{const v=document.querySelector('video');return v.paused&&v.playbackRate===1&&!v.seeking})
        assert.equal(await p.locator('video').evaluate(v=>v.controls),false)
        const hold=await pos()
        await p.locator('#next').click()
        assert.ok(Math.abs((await pos())-hold-1/60)<.0003)
        await p.locator('#prev').click()
        assert.ok(Math.abs((await pos())-hold)<.0003)
        if(index===2){
          await p.locator('video').evaluate(v=>{v.currentTime=4.62})
          await p.waitForFunction(()=>!document.querySelector('video').seeking)
          assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
          await p.screenshot({path:path.resolve(dir,'ash-'+width+'.jpg'),type:'jpeg',quality:91,fullPage:true})
        }
        await p.locator('#normal').click()
        await p.waitForFunction(()=>{const v=document.querySelector('video');return v.controls&&!v.paused&&v.playbackRate===1})
      }
      await p.locator('#chapters button').last().click()
      await p.waitForFunction(()=>document.querySelector('video').currentTime>=Number(document.querySelector('#chapters button:last-child').dataset.at)-.1)
    }
    for(let i=0;i<4;i++){
      await p.locator('#weapons button').nth(i).click()
      await p.evaluate(async()=>await Promise.all([...document.querySelectorAll('#compare img')].map(i=>i.decode())))
    }
    await p.locator('#split').focus()
    await p.keyboard.press('End')
    assert.equal(await p.locator('#split').inputValue(),'100')
    assert.deepEqual(err,[])
    await p.goto(url+'#guardian')
    await p.reload()
    await p.waitForFunction(()=>{const v=document.querySelector('video');return v.paused&&v.duration>450&&v.currentTime>60&&!v.seeking})
    await p.goto(url+'#smoke')
    await p.reload()
    await p.waitForFunction(()=>{const v=document.querySelector('video');return v.paused&&Math.abs(v.currentTime-3.46)<.008&&!v.seeking})
    assert.deepEqual(err,[])
    console.log(width,'navigation, slider, ending loops, frame stepping and #smoke OK');await p.close()
  }
}finally{await b.close()}
