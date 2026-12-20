// Fullscreen and the internal 3D buffer have different lifetimes. Do not
// change browser zoom, host DPI, or the browser's own fullscreen shortcut.
import { chromium } from 'playwright-core'
import { attach,skipFilm } from './session.mjs'
import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
import path from 'node:path'

const folder=path.resolve('../dev/tmp/flow')
await mkdir(folder,{recursive:true})
const origin=process.env.SITE||'http://127.0.0.1:8076/'
const profiles={desktop:[1440,810,false,1],laptop:[1560,1040,false,2],land:[844,390,true,2],portrait:[390,844,true,2],mini:[320,560,true,2],compact:[568,320,true,1.5]}
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})
async function trial(mode){
 const gl=mode.endsWith('gl')
 const [width,height,mobile,deviceScaleFactor]=profiles[mode.replace(/gl$/,'')]
 const p=await browser.newPage({viewport:{width,height},hasTouch:mobile,isMobile:mobile,deviceScaleFactor})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,250))})
 await attach(p)
 await p.goto(origin+(gl?'?renderer=gl':''))
 const ready=async page=>p.waitForFunction(page=>window.__harborQA?.hud.controls.page===page&&document.querySelector('#boot').hidden,page)
 await ready('title')
 const state=()=>p.evaluate(()=>{
    const q=window.__harborQA,c=document.querySelector('#scene'),hud=document.querySelector('#hud')
    return {page:q.hud.controls.page,backend:document.body.dataset.backend,full:!!document.fullscreenElement,
      size:[c.width,c.height],css:[c.clientWidth,c.clientHeight],ui:[hud.width,hud.height],
      clock:q.game.state.time,settings:{...q.game.state.settings},buttons:q.hud.controls.buttons}
 })
 const snap=async tag=>p.screenshot({path:path.resolve(folder,'web-'+mode+'-'+tag+'.jpg'),type:'jpeg',quality:93,scale:'css'})
 async function press(action){
   const b=(await state()).buttons.find(b=>b.action===action)
   assert.ok(b,mode+' needs '+action)
   const x=b.x+b.w/2,y=b.y+b.h/2
   await(mobile?p.touchscreen.tap(x,y):p.mouse.click(x,y))
   await p.waitForTimeout(140)
 }
 function geometry(st){
    const [w,h]=st.css
    for(const b of st.buttons){
      assert.ok(b.x>=-.1&&b.y>=-.1&&b.x+b.w<=w+.1&&b.y+b.h<=h+.1,mode+' '+JSON.stringify(b))
      assert.ok(b.w>=26&&b.h>=26,mode+' small control '+b.action)
    }
    for(let i=0;i<st.buttons.length;i++)for(const b of st.buttons.slice(i+1)){
      const a=st.buttons[i],x=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),y=Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)
      assert.ok(x<.1||y<.1,mode+' overlap '+a.action+' '+b.action)
    }
    assert.ok(Math.abs(st.size[0]*h-st.size[1]*w)<(w+h)*.6,mode+' aspect')
 }
 try{
   await press('options');await ready('options')
   const initial=await state()
   assert.equal(initial.backend,gl?'WebGL 2':'WebGPU')
   assert.equal(initial.settings.resolution,0)
   assert.equal(initial.settings.shake,true)
   geometry(initial)
   await snap('auto')
   await press('resolution')
   let low=await state()
   assert.equal(low.settings.resolution,360)
   assert.equal(Math.min(...low.size),360)
   assert.deepEqual(low.ui,initial.ui)
   await press('resolution')
   assert.equal((await state()).settings.resolution,450)
   await press('smaller')
   assert.equal((await state()).settings.resolution,360)
   if(!mobile){
      await p.keyboard.press('ArrowRight')
      await p.waitForTimeout(100)
      assert.equal((await state()).settings.resolution,450)
      await p.keyboard.press('ArrowLeft')
      await p.waitForTimeout(100)
   }
   await press('shake')
   assert.equal((await state()).settings.shake,false)
   await press('high')
   assert.deepEqual((await state()).size,low.size)
   await snap('fixed')
   if(!mobile){
     await press('fullscreen')
     await p.waitForFunction(()=>!!document.fullscreenElement)
     const full=await state()
     assert.equal(Math.min(...full.size),360)
     geometry(full)
     await press('fullscreen')
     await p.waitForFunction(()=>!document.fullscreenElement)
   }else{
     await p.setViewportSize({width:height,height:width})
     await p.waitForTimeout(350)
     const rotated=await state()
     geometry(rotated)
     assert.equal(Math.min(...rotated.size),360)
     assert.equal(rotated.page,'options')
     await snap('rotate')
     await p.setViewportSize({width,height})
     await p.waitForTimeout(400)
   }
   await p.waitForFunction(()=>JSON.parse(localStorage.getItem('harbour.preferences.v1')||'{}').resolution===360)
   await p.reload();await ready('title')
   const restored=await state()
   assert.equal(restored.settings.resolution,360)
   assert.equal(restored.settings.shake,false)
   assert.equal(Math.min(...restored.size),360)
   await press('start');await skipFilm(p,'arrival',mobile)
   await ready('play')
   if(mobile)await press('pause')
   else await p.keyboard.press('Escape')
   await ready('pause');await press('options');await ready('options')
   const paused=await state()
   await press('smaller')
   assert.equal((await state()).settings.resolution,0)
   await press('smaller')
   const max=await state()
   assert.equal(max.settings.resolution,-1)
   geometry(max)
   await press('resolution')
   assert.equal((await state()).settings.resolution,0)
   assert.equal((await state()).clock,paused.clock)
   await press('back');await ready('pause')
   await press('resume');await ready('play')
   assert.deepEqual(errors,[])
   console.log(mode,initial.backend,'automatic',initial.size.join('x'),'fixed',low.size.join('x'),'max',max.size.join('x'),mobile?'rotate OK':'fullscreen OK','persistence, pause, resume OK')
 }catch(e){
   await snap('failure').catch(()=>{})
   console.log(mode,errors,JSON.stringify(await state()).slice(0,650))
   throw e
 }finally{await p.close()}
}
try{
 const args=process.argv.slice(2)
 for(const mode of args.length?args:['desktop','desktopgl','land','portraitgl','mini','compactgl'])await trial(mode)
}finally{await browser.close()}

