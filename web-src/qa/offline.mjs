import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {resolve} from 'node:path'
import fs from 'node:fs'
import {observeDraws,skipFilm} from './session.mjs'
const out=resolve('../dev/tmp')
fs.mkdirSync(out,{recursive:true})
const site=process.env.SITE||'http://127.0.0.1:8076/'
const engines=process.argv.slice(2)
for(const label of engines.length?engines:['chrome','msedge']){
 const browser=await chromium.launch({headless:true,channel:label,args:['--mute-audio']})
 const context=await browser.newContext({isMobile:true,hasTouch:true,viewport:{width:844,height:390},deviceScaleFactor:1.2})
 try{
  let log=[]
  const page=await context.newPage()
  page.on('console',e=>{if(['error','warning'].includes(e.type()))log.push(e.text().slice(0,360))})
  page.on('pageerror',e=>log.push(e.message.slice(0,300)))
  const start=Date.now()
  await page.goto(site)
  await page.waitForFunction(()=>document.body.dataset.offline==='ready'&&navigator.serviceWorker.controller&&document.getElementById('boot').hidden,null,{timeout:60000})
  const info=await page.evaluate(async()=>{
    const tags=await caches.keys()
    const game=tags.find(k=>k.startsWith('fog-harbor|'))
    const assets=await (await caches.open(game)).keys()
    const manifest=await (await fetch('game.webmanifest')).json()
    const films=assets.filter(r=>/\/films\/|\.(mp4|webm)$/i.test(r.url)).map(r=>r.url)
    const scores=assets.map(r=>r.url.split('/audio/')[1]).filter(f=>/^(arrival|departure|fallout)\.mp3$/.test(f)).sort()
    return {game,count:assets.length,films,scores,name:manifest.name,scope:manifest.scope,icons:manifest.icons,backend:document.body.dataset.backend}
  })
  console.log(label,'installed_ms',Date.now()-start,info)
  assert.ok(info.game)
  assert.ok(info.count>60)
  assert.deepEqual(info.films,[])
  assert.deepEqual(info.scores,['arrival.mp3','departure.mp3','fallout.mp3'])
  assert.equal(info.icons.length,2)
  await context.setOffline(true)
  const local=await context.newPage()
  await observeDraws(local)
  let served=0
  const fail=[]
  local.on('pageerror',e=>fail.push(e.message))
  local.on('requestfailed',q=>fail.push(q.url()+': '+q.failure()?.errorText))
  local.on('response',r=>{if(r.fromServiceWorker())served++})
  await page.close()
  for(const gl of [true,false]){
    await local.goto(site+(gl?'?renderer=gl':'index.html'))
    await local.waitForFunction(()=>document.getElementById('boot').hidden,null,{timeout:25000})
    assert.equal(await local.evaluate(()=>document.body.dataset.backend),gl?'WebGL 2':'WebGPU')
    // All three scores must decode from the service worker with no network.
    const sounds=await local.evaluate(async()=>{
      const ctx=new OfflineAudioContext(2,48000,48000),result=[]
      for(const key of ['arrival','departure','fallout']){
        const r=await fetch('assets/audio/'+key+'.mp3')
        const decoded=await ctx.decodeAudioData(await r.arrayBuffer())
        result.push([r.status,decoded.numberOfChannels,Math.round(decoded.duration*10)])
      }
      return result
    })
    assert.deepEqual(sounds,[[200,2,327],[200,2,260],[200,2,100]])
    await local.touchscreen.tap(173,201)
    await skipFilm(local,'arrival',true)
    await local.waitForTimeout(880)
    await local.screenshot({path:out+'/offline-'+label+'-'+(gl?'gl':'gpu')+'.jpg',type:'jpeg',quality:94})
  }
  console.log(label,'service worker responses',served,'offline failures',fail,'warnings',log.slice(0,2))
  assert.ok(served>48)
  assert.equal(fail.length,0)
  assert.equal(log.length,0)
 }finally{await browser.close()}
}
