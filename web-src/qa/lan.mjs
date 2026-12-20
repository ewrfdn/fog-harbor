// Browser security-context coverage. All traffic is fulfilled from local release files.
// No DNS or request leaves the test process.
import {chromium} from 'playwright-core'
import fs from 'node:fs'
import assert from 'node:assert/strict'
import path from 'node:path'
import {observeDraws,skipFilm} from './session.mjs'
const out=path.resolve('../dev/tmp')
fs.mkdirSync(out,{recursive:true})
const root=path.resolve('../web')
const prefix='/harbor/run1/'
const base='http://phone-preview.test'+prefix
const types={'.js':'text/javascript','.css':'text/css','.html':'text/html; charset=UTF-8','.webmanifest':'application/manifest+json','.otf':'font/otf','.ttf':'font/ttf','.webp':'image/webp','.svg':'image/svg+xml','.png':'image/png','.wav':'audio/wav','.mp3':'audio/mpeg','.bin':'application/octet-stream','.json':'application/json'}
for(const channel of ['chrome','msedge']){
 const b=await chromium.launch({channel,headless:true,args:['--mute-audio']})
 try{
  const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2.25,isMobile:true,hasTouch:true})
  await ctx.route('**/*',async r=>{
   const req=r.request(),url=req.url()
   if(!url.startsWith(base))return r.abort()
   const loc=path.resolve(root,decodeURIComponent(new URL(url).pathname.slice(prefix.length))||'index.html')
   if(!loc.startsWith(root+path.sep)||!fs.existsSync(loc)||!fs.statSync(loc).isFile())return r.abort()
   return r.fulfill({path:loc,contentType:types[path.extname(loc)]})
  })
  const page=await ctx.newPage()
  await observeDraws(page)
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(['warning','error'].includes(m.type()))errors.push(m.text().slice(0,300))})
  await page.goto(base)
  await page.waitForFunction(()=>document.body.dataset.backend&&document.getElementById('boot').hidden)
  assert.deepEqual(await page.evaluate(()=>[isSecureContext,document.body.dataset.backend,!!window.__harborQA]),[false,'WebGL 2',false])
  const ss=async tag=>{await page.waitForTimeout(540);await page.screenshot({path:out+'/lan-'+channel+'-'+tag+'.jpg',quality:95,type:'jpeg',scale:'css'})}
  await ss('portrait')
  await page.setViewportSize({width:844,height:390})
  await ss('landscape')
  await page.touchscreen.tap(174,201)
  await skipFilm(page,'arrival',true)
  await ss('run')
  const cdp=await ctx.newCDPSession(page)
  const a={id:1,x:102,y:303},z={id:2,x:740,y:304}
  const touch=(type,touchPoints)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints})
  await touch('touchStart',[a,z])
  await touch('touchMove',[{...a,x:144},{...z,y:259}])
  await ss('dual')
  await touch('touchEnd',[])
  await page.setViewportSize({width:390,height:844})
  await ss('turn')
  await page.setViewportSize({width:844,height:390})
  await ss('after')
  assert.deepEqual(errors,[])
  console.log(channel,'non-secure HTTP + nested path, GL fallback, touch and rotations OK')
 }finally{await b.close()}
}
