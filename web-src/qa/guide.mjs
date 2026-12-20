import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'
const out=path.resolve('../dev/tmp')
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio']})
try{
for(const [name,width,height] of [['pc',1440,900],['phone',390,844],['small',844,390],['mini',320,650]]){
 const mobile=name!=='pc'
 const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,350))})
 const snap=async tag=>{
   await page.evaluate(async()=>{await Promise.all([...document.images].filter(el=>!el.hidden).map(i=>i.decode()))})
   await page.screenshot({path:out+'/guide-'+name+'-'+tag+'.jpg',type:'jpeg',quality:92,fullPage:true})
 }
 await page.goto(pathToFileURL(path.resolve('../previews/雾港导览.html')).href)
 await page.evaluate(()=>document.fonts.ready)
 await snap('home')
 assert.equal(await page.locator('.pin').count(),8)
 await page.locator('#gears').check()
 assert.equal(await page.locator('.mark').count(),30)
 for(let i=1;i<=6;i++){
  await page.locator('.pin[data-id="'+i+'"]').click()
  assert.equal(await page.locator('.mark').count(),5)
  await page.evaluate(async()=>{await Promise.all([...document.images].filter(el=>!el.hidden).map(i=>i.decode()))})
 }
 await page.locator('#supplies').check()
 await snap('clues')
 await page.locator('#stage').click()
 await page.locator('#nextShot').click()
 assert(await page.locator('#big').isVisible())
 await page.keyboard.press('Escape')
 await page.locator('#reel').click()
 await page.locator('#movie').evaluate(async el=>{await el.play()})
 const t=await page.locator('#movie').evaluate(el=>el.duration)
 assert(Math.abs(t-60)<.5)
 await page.locator('#close').click()
 const bodyW=await page.evaluate(()=>document.body.scrollWidth)
 console.log(name,'width',bodyW,'film',t,'s',errors.slice(0,3))
 assert(bodyW<=width+1)
 assert.equal(errors.length,0)
 await page.close()
}
}finally{await browser.close()}
