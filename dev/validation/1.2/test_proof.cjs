const {chromium}=require('../../../web-src/node_modules/playwright-core')
const assert=require('node:assert/strict')
const {resolve}=require('node:path')
const {pathToFileURL}=require('node:url')
const file=pathToFileURL(resolve(__dirname,'../../../previews/流畅度与实时撤离.html')).href
;(async()=>{
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})
try{
for (const [w,h,mobile] of [[1440,900,false],[1080,760,false],[844,390,true],[390,844,true],[320,600,true]]){
  const p=await browser.newPage({viewport:{width:w,height:h},hasTouch:mobile,isMobile:mobile,deviceScaleFactor:1})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,170))})
  p.on('request',r=>{if(r.url().startsWith('http'))errors.push('unexpected remote')})
  await p.context().setOffline(true)
  await p.goto(file)
  const click=async target=>mobile?p.locator(target).tap():p.locator(target).click()
  const picture=async key=>{
    await p.evaluate(async()=>{await document.fonts.ready;scrollTo(0,0)})
    await p.waitForTimeout(100)
    await p.screenshot({path:resolve(__dirname,'show-'+w+'-'+key+'.jpg'),type:'jpeg',quality:89,fullPage:true})
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),key+' overflow at '+w)
  }
  await p.waitForFunction(()=>document.querySelector('#film').readyState>=1)
  assert.equal(await p.locator('#film').evaluate(v=>v.duration),14)
  await picture('start')
  await click('#play')
  await p.waitForFunction(()=>document.querySelector('#film').currentTime>.25)
  await click('#play')
  await click('#shoot')
  const value=()=>p.locator('#seek').inputValue()
  assert.equal(await value(),'210')
  await click('#next')
  await p.waitForFunction(()=>!document.querySelector('#film').seeking)
  assert.equal(await value(),'211')
  assert.equal(await p.locator('#newNum').innerText(),'0 / 832')
  await click('#prev')
  assert.equal(await value(),'210')
  if(!mobile){
    await p.keyboard.press('ArrowLeft')
    assert.equal(await value(),'209')
    await click('#expand')
    await p.waitForFunction(()=>!!document.fullscreenElement)
    await p.evaluate(()=>document.exitFullscreen())
  }
  await click('#speed')
  assert.equal(await p.locator('#film').evaluate(v=>v.playbackRate),.5)
  await click('#walk')
  assert.equal(await value(),'0')
  await click('#aNav')
  for(const key of ['0835','1776','2116','2460']){
    await click('[data-key="'+key+'"]')
    await p.waitForFunction(k=>[...document.querySelectorAll('.shots img')].every(i=>i.src.includes(k)&&i.complete&&i.naturalWidth===1440),key)
    if(key==='0835')await picture('air')
    if(key==='2116')await picture('shock')
    await click('#viewB');assert.equal(await p.locator('dialog').isVisible(),true)
    await click('#close')
  }
  await click('#mNav')
  await p.locator('#movement').waitFor({state:'visible',timeout:3500})
  assert.deepEqual(errors,[])
  await p.close()
  console.log(w,h,'offline playback, chapters, frame seek, two cameras and responsive layout pass')
}
} finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
