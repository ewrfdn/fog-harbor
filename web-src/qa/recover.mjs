// Exercise actual WebGL context loss on the site, on an offline single file and
// in an instrumented session where every retained field can also be compared.
import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
import {attach,observeDraws,skipFilm} from './session.mjs'
import fs from 'node:fs'
const out=resolve('../dev/tmp')
fs.mkdirSync(out,{recursive:true})
const label=process.env.BROWSER||'chrome'
const browser=await chromium.launch({headless:true,channel:label,args:['--mute-audio']})
try{
 for(const test of ['session','file','production','gpu']){
  const page=await browser.newPage({viewport:{width:915,height:412},hasTouch:true,isMobile:true,deviceScaleFactor:1})
  const inspect=test==='session', offline=test==='file',gpu=test==='gpu'
  const anomalies=[]
  page.on('pageerror',error=>anomalies.push(error.message))
  const screenshot=tag=>page.screenshot({path:out+'/reconnect-'+label+'-'+test+'-'+tag+'.jpg',type:'jpeg',quality:95})
  if(inspect)await attach(page)
  else await observeDraws(page)
  // For the GPU path, simulate a driver interruption via the device error callback.
  if(gpu)await page.addInitScript(()=>{
   const request=GPUAdapter.prototype.requestDevice
   GPUAdapter.prototype.requestDevice=async function(...args){
    const result=await request.apply(this,args)
    window.simulateInterruption=()=>result.dispatchEvent(new GPUUncapturedErrorEvent('uncapturederror',{error:new GPUInternalError('test interruption')}))
    return result
   }
  })
  if(offline)await page.context().setOffline(true)
  const base=offline?pathToFileURL(resolve('../雾港撤离-离线版.html')).href:process.env.SITE||'http://127.0.0.1:8076/'
  await page.goto(base+(gpu?'':'?renderer=gl'))
  await page.waitForFunction(()=>document.body.dataset.backend&&document.getElementById('boot').hidden)
  await page.touchscreen.tap(175,212)
  await skipFilm(page,'arrival',true)
  await page.waitForTimeout(904)
  const summary=()=>page.evaluate(()=>{
    const s=window.__harborQA?.game?.state
    if(!s)return null
    return [s.hero.x,s.hero.z,s.hero.hp,s.hero.stamina,s.hero.weapon,s.hero.kits,s.xp,s.level,s.kills,s.found,s.time,s.phase,s.page,s.zombies.length]
  })
  const first=await summary()
  if(inspect)assert.equal(first[12],'play')
  for(let i=0;i<2;i++){
    const orig=await page.locator('#scene').elementHandle()
    const event=await page.evaluate(sim=>{
      if(sim){window.simulateInterruption();return 'gpu'}
      const canvas=document.getElementById('scene')
      const context=canvas.getContext('webgl2')
      const ext=context?.getExtension('WEBGL_lose_context')
      if(!ext)return 'unavailable'
      ext.loseContext()
      return 'lost'
    },gpu&&i===0)
    assert.equal(event,gpu&&i===0?'gpu':'lost')
    await page.waitForFunction(()=>!document.getElementById('retry').hidden,null,{timeout:5000})
    assert.equal(await page.locator('#retry').innerText(),'恢复本局')
    const paused=await summary()
    if(inspect)assert.equal(paused[12],'pause')
    if(!i)await screenshot('paused')
    await page.locator('#retry').tap()
    await page.waitForFunction(()=>document.getElementById('boot').hidden,null,{timeout:14000})
    await page.waitForTimeout(240)
    assert.equal(await orig.evaluate(el=>el.isConnected),false)
    assert.equal(await page.evaluate(()=>document.body.dataset.backend),'WebGL 2')
    assert.deepEqual(await summary(),paused)
    if(!i)await screenshot('restored')
    await page.touchscreen.tap(228,155)
    await page.waitForTimeout(316)
    if(inspect){const current=await summary();assert.equal(current[12],'play');assert(current[10]<paused[10])}
  }
  await screenshot('running')
  console.log(label,test,'twice recovered, errors',anomalies)
  assert.equal(anomalies.length,0)
  await page.close()
 }
}finally{await browser.close()}
