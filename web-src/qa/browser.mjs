import { chromium } from 'playwright-core'
import path from 'node:path'
import {attach,skipFilm} from './session.mjs'
import assert from 'node:assert/strict'
const out=path.resolve('../dev/tmp')
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--mute-audio']})
const scenarios={
  pc:[1440,810,false,false],mobile:[915,412,true,false],portrait:[390,844,true,false],gl:[1280,720,false,true],mg:[844,390,true,true],compact:[667,375,true,false]
}
async function inspect(key){
 const [width,height,mobile,gl]=scenarios[key]
 const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1})
 let errors=[]
 page.on('console',m=>{if(['error','warning'].includes(m.type())&&errors.length<4){console.log(m.type(),m.text().slice(0,720));errors.push(m.text())}})
 page.on('pageerror',e=>{if(errors.length<4)console.log(e.message.slice(0,520));errors.push(e.message)})
 const url=(process.env.SITE||'http://127.0.0.1:8076/')+(gl?'?renderer=gl':'')
 await attach(page)
 await page.goto(url)
 await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden,null,{timeout:24000})
 const ss=tag=>page.screenshot({path:out+'/web-'+key+'-'+tag+'.jpg',type:'jpeg',quality:95})
 await page.waitForTimeout(630)
 console.log(key,await page.evaluate(()=>{
  const q=window.__harborQA
  return [document.body.dataset.backend,q?.stats,q?.scene.calls,q?.scene.triangles,q?.hud.touch,q?.game.state.page,q?.hud.controls.buttons.map(x=>[x.action,x.x,x.y,x.w,x.h].map(v=>typeof v==='number'?Math.round(v):v))]
 }))
 await ss('title')
 assert.ok(await page.evaluate(()=>document.getElementById('boot').hidden),'Renderer failed to load')
 async function action(id){
  const at=await page.evaluate(id=>{const b=window.__harborQA.hud.controls.buttons.find(a=>a.action===id);return b&&[b.x+b.w/2,b.y+b.h/2]},id)
  if(at)await(mobile?page.touchscreen.tap(...at):page.mouse.click(...at))
  else console.log('missing',id)
  await page.waitForTimeout(300)
 }
 await action('start')
 await skipFilm(page,'arrival',mobile)
 await page.waitForTimeout(530)
 await ss('game')
 const state=()=>page.evaluate(()=>{
   const q=window.__harborQA
   return [q.game.state.page,q.stats.fps,q.scene.calls,q.scene.triangles,q.game.state.elapsed,q.game.state.hero.x,q.game.state.hero.z,q.hud.controls.buttons.map(x=>x.action)]
 })
 console.log(key,'playing',await state())
 assert.equal((await state())[0],'play')
 if(mobile) await action('map'); else await page.keyboard.press('m')
 await page.waitForTimeout(270)
 await ss('map')
 console.log(key,'map',await state())
 assert.equal((await state())[0],'map')
 assert.deepEqual(errors,[])
 await page.close()
}
try{for(const name of process.argv.slice(2))await inspect(name)}finally{await browser.close()}
