// Local cross-engine compatibility. A simulated phone viewport is not real hardware.
import {firefox,webkit,chromium} from 'playwright-core'
import {resolve} from 'node:path'
import {mkdir} from 'node:fs/promises'
import {observeDraws,skipFilm} from './session.mjs'
const out=resolve('../dev/tmp')
await mkdir(out,{recursive:true})
const site=process.env.SITE||'http://127.0.0.1:8076/'
for(const engine of process.argv.slice(2)) {
 const isWebKit=engine==='webkit',isFF=engine==='firefox'
 let browser
 try{
  const type=isWebKit?webkit:isFF?firefox:chromium
  browser=await type.launch({headless:true,...(!isWebKit&&!isFF?{channel:engine,args:['--mute-audio']}:{})})
  const page=await browser.newPage({viewport:isWebKit?{width:844,height:390}:{width:1280,height:720},hasTouch:isWebKit,isMobile:isWebKit,deviceScaleFactor:1})
  const logs=[]
  await observeDraws(page)
  page.on('pageerror',e=>logs.push('pageerror '+e.message))
  page.on('console',e=>{if(['error','warning'].includes(e.type()))logs.push(e.text().slice(0,560))})
  await page.goto(site,{waitUntil:'domcontentloaded'})
  await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden,null,{timeout:36000})
  const status=await page.evaluate(()=>({version:navigator.userAgent,backend:document.body.dataset.backend,problem:!document.getElementById('retry').hidden&&document.getElementById('hint').innerText,gl:!!document.createElement('canvas').getContext('webgl2'),GPU:!!navigator.gpu}))
  console.log(engine,status,logs.slice(0,3))
  if(status.backend){
   await page.waitForTimeout(500)
   await page.screenshot({path:out+'/ua-'+engine+'-title.jpg',type:'jpeg',quality:90})
   if(isWebKit)await page.touchscreen.tap(173,201)
   else await page.keyboard.press('Enter')
   await skipFilm(page,'arrival',isWebKit)
   await page.waitForTimeout(680)
   await page.screenshot({path:out+'/ua-'+engine+'-play.jpg',type:'jpeg',quality:90})
  }
 }catch(e){console.log(engine,e.message.slice(0,500))}
 finally{await browser?.close()}
}
