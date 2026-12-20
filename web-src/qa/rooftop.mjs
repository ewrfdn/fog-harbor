import {chromium} from 'playwright-core'
import {attach,skipFilm,watchFilm,seekFilm} from './session.mjs'
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
import {mkdir} from 'node:fs/promises'
import {resolve,extname} from 'node:path'
import assert from 'node:assert/strict'
const www=resolve('../web'),out=resolve('../dev/tmp/voice')
await mkdir(out,{recursive:true})
const server=createServer(async (req,res)=>{
  const p=new URL(req.url,'http://localhost').pathname
  const f=resolve(www,'.'+(p==='/'?'/index.html':p))
  if(!f.startsWith(www)){res.writeHead(403);res.end();return}
  try{
    const b=await readFile(f)
    res.writeHead(200,{'Content-Type':({'.css':'text/css','.js':'application/javascript','.html':'text/html','.wav':'audio/wav','.mp3':'audio/mpeg','.woff2':'font/woff2','.svg':'image/svg+xml'})[extname(f)]||'application/octet-stream'})
    res.end(b)
  }catch{res.writeHead(404);res.end()}
})
server.listen(0,'127.0.0.1')
await new Promise(r=>server.once('listening',r))
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio']})
try{
 for(const mobile of [false,true]){
 const vp=mobile?{width:844,height:390}:{width:1280,height:720}
 const page=await browser.newPage({viewport:vp,isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(['warning','error'].includes(m.type()))errors.push(m.text().slice(0,570))})
 const tag=mobile?'gl':'gpu'
 await attach(page)
 await page.goto('http://127.0.0.1:'+server.address().port+'/'+(mobile?'?renderer=gl':''))
 await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden)
 console.log(tag,await page.evaluate(()=>document.body.dataset.backend),errors)
 if(mobile)await page.touchscreen.tap(173,201)
 else await page.keyboard.press('Enter')
 await skipFilm(page,'arrival',mobile)
 const snap=async n=>{await page.screenshot({path:out+'/'+tag+n+'.jpg',type:'jpeg',quality:93})}
 await page.waitForTimeout(760);await snap('start')
 await page.evaluate(()=>{
   const g=window.__harborQA.game,s=g.state
   s.phase='return';s.found=6;s.gears.forEach(x=>x.got=true);s.zombies.length=0
   s.hero.x=s.exit.x;s.hero.z=s.exit.z-5
 })
 await page.waitForTimeout(540)
 await snap('gate')
 await page.evaluate(()=>{const s=window.__harborQA.game.state;s.hero.z=s.exit.z})
 for(const t of [.48,2.3,4.48,5.18]){
    await page.waitForFunction(t=>window.__harborQA.game.state.lift>=t,t,{timeout:9000})
    const info=await page.evaluate(()=>{const q=window.__harborQA;return [q.game.state.lift,q.scene.elevation,q.game.state.time,document.querySelector('#radio').innerText]})
    console.log(tag,t,info)
    assert.equal(info[2],360)
    await snap('ride'+Math.round(t*10))
 }
 await page.waitForFunction(()=>window.__harborQA.game.state.time<359.8)
 await snap('roof')
 const h=await page.evaluate(()=>window.__harborQA.scene.elevation)
 assert.equal(h,32)
 await page.evaluate(()=>{const s=window.__harborQA.game.state;s.time=.1;s.wave=6})
 await watchFilm(page,'departure',.4)
 const landed=await seekFilm(page,'departure',5.25);await snap('landing')
 const airborne=await seekFilm(page,'departure',14.83);await snap('flying')
 assert.ok(airborne.stage.heli[13]>landed.stage.heli[13]+2)
 assert.notDeepEqual(airborne.stage.eye,landed.stage.eye)
 console.log(tag,'checked',errors)
 assert.deepEqual(errors,[])
 await page.close()
 }
}finally{await browser.close();server.close()}
