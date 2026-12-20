// Standalone timeline probe. Only the test page loads the instrumented bundle.
import {chromium} from 'playwright-core'
import {attach} from './session.mjs'
import {mkdir,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const [tag="frames",profile="gpu",spec="a2.8,10,17,25.5,27.6,30,31.7,32.65;d4,8.35,17.76,21.16,24.6;f1.6,4,6.2"]=process.argv.slice(2)
const gl=profile.includes('gl'),mobile=profile.includes('phone')||profile.includes('tall')
const [width,height]=profile.includes('tall')?[390,844]:profile.includes('phone')?[844,390]:profile.includes('full')?[1440,810]:[960,540]
const out=resolve('../dev/tmp/realtime',tag)
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})
const origin=process.env.SITE||'http://127.0.0.1:8294/'
const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:mobile?2:1,isMobile:mobile,hasTouch:mobile})
const issues=[]
page.on('pageerror',e=>{issues.push(e.message);console.log(e.stack||e.message)})
page.on('console',m=>{if(['warning','error'].includes(m.type())){console.log(m.type(),m.text().slice(0,1500));issues.push(m.text().slice(0,500))}})
page.on('request',r=>{if(/\.mp4|\.webm|assets\/films\//.test(r.url()))issues.push(r.url())})
const observations=[]
try{
 await attach(page)
 await page.goto(origin+(gl?'?renderer=gl':''))
 await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden,null,{timeout:40000})
 const status=await page.evaluate(()=>[document.body.dataset.backend,document.getElementById('hint').innerText,!!window.__harborQA])
 console.log('Device',profile,...status)
 assert(status[2]&&status[0]===(gl?'WebGL 2':'WebGPU'))
 for(const chunk of spec.split(';')){
  const mode=chunk[0],name={a:'arrival',d:'departure',f:'fallout'}[mode]
  await page.evaluate(name=>{
    const {game,cinema}=window.__harborQA,s=game.state
    if(cinema.active){document.getElementById('cinema-skip').click();cinema.advance(0)}
    cinema.resetResult()
    if(name==='arrival')game.dressOpening()
    else{
      if(s.page==='title')game.command('start')
      s.phase=name==='departure'?'won':'lost'
      s.page=s.phase;s.timedOut=name==='fallout'
      if(name==='departure'){s.hero.x=121.44;s.hero.z=217.8;s.found=6;s.wave=6}
    }
    cinema.begin(name)
    cinema.debug.rate(0)
  },name)
  for(const second of chunk.slice(1).split(',').map(Number)){
    const key=mode+second
    await page.evaluate(t=>window.__harborQA.cinema.debug.seek(t),second)
    await page.waitForFunction(({second,name})=>{
       const s=window.__harborQA.scene.stage
       return s.name===name&&Math.abs(s.time-second)<.002||!document.getElementById('retry').hidden
    },{second,name},{timeout:9000})
    const point=await page.evaluate(()=>{
     const q=window.__harborQA,{scene}=q,stage=scene.stage,canvas=scene.canvas
     const vec=v=>Array.from(v,n=>+n.toFixed(3))
     return {name:stage.name,time:stage.time,w:canvas.width,h:canvas.height,tier:stage.tier,eye:vec(stage.eye),target:vec(stage.target),heli:vec(stage.heli.slice(12,15)),fov:stage.fov,blast:stage.blast,tri:scene.triangles,calls:scene.calls,ff:scene.filmFrame,lights:stage.lightCount,pose:scene.commands.used,video:!!document.querySelector('video'),issue:!document.getElementById('retry').hidden}
    })
    console.log(key,point.w+'x'+point.h,point.tri+' tris',point.calls+' calls',point.lights+' lights')
    assert(!point.video&&!point.issue&&point.tri>500&&point.calls>1&&point.pose<8192)
    observations.push(point)
    await page.waitForTimeout(85)
    await page.screenshot({path:resolve(out,key+'.jpg'),type:'jpeg',quality:95,scale:profile.includes('retina')?'device':'css'})
  }
 }
 assert.deepEqual(issues,[])
}finally{
 await writeFile(resolve(out,'timeline.json'),JSON.stringify(observations,null,2))
 await browser.close()
}
