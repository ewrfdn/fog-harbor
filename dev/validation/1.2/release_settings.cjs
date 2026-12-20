const {chromium}=require('../../../web-src/node_modules/playwright-core')
const assert=require('node:assert/strict')
const {resolve}=require('node:path')
const {pathToFileURL}=require('node:url')
const file=pathToFileURL(resolve(__dirname,'../../../雾港撤离-离线版.html')).href
;(async()=>{
for(const channel of ['chrome','msedge']){
 const browser=await chromium.launch({channel,headless:true,args:['--mute-audio']})
 try{
  for(const gl of [false,true]){
   const p=await browser.newPage({viewport:{width:1440,height:810}})
   const errors=[]
   p.on('pageerror',e=>errors.push(e.message))
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,170))})
   p.on('request',r=>{if(r.url().startsWith('http'))errors.push('unexpected remote')})
   await p.context().setOffline(true)
   const ready=async()=>{await p.waitForFunction(()=>document.getElementById('boot').hidden);await p.waitForTimeout(250)}
   const size=async(h)=>p.waitForFunction(h=>document.getElementById('scene').height===h,h,{timeout:3500})
   const touch=async(x,y)=>{await p.mouse.click(x,y);await p.waitForTimeout(160)}
   await p.goto(file+(gl?'?renderer=gl':''))
   await ready()
   const backend=await p.evaluate(()=>document.body.dataset.backend)
   assert.equal(backend,gl?'WebGL 2':'WebGPU')
   assert.equal(await p.evaluate(()=>!!window.__harborQA),false)
   await touch(218,595)
   await touch(941,258)
   await size(360)
   await touch(941,258)
   await size(450)
   await touch(925,360)
   await touch(920,208)
   await p.waitForFunction(()=>!!document.fullscreenElement)
   await size(450)
   await touch(920,208)
   await p.waitForFunction(()=>!document.fullscreenElement)
   await p.reload()
   await ready()
   await size(450)
   await touch(219,598)
   await p.screenshot({path:resolve(__dirname,'direct-'+channel+(gl?'-gl':'-gpu')+'.jpg'),type:'jpeg',quality:92})
   const state=await p.evaluate(()=>JSON.parse(localStorage.getItem('harbour.preferences.v1')))
   assert.equal(state.shake,false)
   assert.equal(state.resolution,450)
   assert.deepEqual(await p.evaluate(()=>['scene','hud'].map(id=>{let c=document.getElementById(id);return [c.width,c.height]})),[[800,450],[1440,810]])
   await touch(723,258);await size(360)
   await touch(723,258);await size(810)
   await p.close()
   assert.deepEqual(errors,[])
   console.log(channel,backend,'file offline, 360 -> 450, fullscreen in/out, reload preserves 800x450, 1440x810 HUD, shake off, return to automatic OK')
  }
 }finally{await browser.close()}
}
})().catch(e=>{console.error(e);process.exitCode=1})
