// Reproducible close camera shots. QA-only camera placements, never shipped.
import {chromium} from 'playwright-core'
import {build} from 'esbuild'
import path from 'node:path'
import fs from 'node:fs'
import {watchFilm,filmExit,seekFilm} from './session.mjs'
const base=process.env.PLACE||'src'
const tag=process.env.TAG||'light'
const out=path.resolve('../dev/tmp')
fs.mkdirSync(out,{recursive:true})
const built=await build({entryPoints:[base+'/main.ts'],bundle:true,format:'iife',target:'es2022',define:{__INSTRUMENT__:'true'},write:false})
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
const site=process.env.SITE||'http://127.0.0.1:8076/'
const scenarios={crash:[0,0],cross:[-2,-18],pavers:[-32,45],hospital:[-160,-22],city:[-32,-23],pier:[130,144],fence:[21,-37],lane:[-90,80],docks:[160,119],rail:[160,-91],corner:[3,74],tow:[-64,-72],mall:[-160,115],square:[-171,-109],yard:[128,211],movie:[-32,30],tower:[-32,-42],lights:[27,32],stop:[28,-37]}
scenarios.threshold=[40.218,-7.92]
scenarios.shelter=[40.2,-10.1]
try{
const modes=process.argv.slice(2)
const type=modes.shift()||'gpu'
const mobile=type.includes('mobile')
const page=await browser.newPage({isMobile:mobile,hasTouch:mobile,viewport:mobile?{width:844,height:390}:{width:1440,height:810},deviceScaleFactor:1})
const errors=[]
page.on('console',m=>{if(['warning','error'].includes(m.type())&&errors.length<5){errors.push(m.text().slice(0,850));console.log(errors.at(-1))}})
page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
await page.route('**/main.js',route=>route.fulfill({status:200,contentType:'text/javascript',body:Buffer.from(built.outputFiles[0].contents)}))
await page.goto(site+(type.includes('gl')?'?renderer=gl':''))
await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden,null,{timeout:25000})
const ready=await page.evaluate(()=>[document.body.dataset.backend,document.getElementById('boot').hidden])
console.log('startup',ready)
if(!ready[1]||errors.length)throw Error('failed to start')
const ss=async label=>page.screenshot({path:out+'/'+tag+'-'+type+'-'+label+'.jpg',type:'jpeg',quality:96,timeout:10000})
await page.waitForTimeout(880)
if(modes.includes('title'))await ss('title')
await page.evaluate(()=>{let {game:g}=window.__harborQA;g.command('start');g.step=()=>{};g.state.settings.muted=true;g.state.settings.zoom=.883;g.state.settings.help=false;g.state.msgTime=0;g.state.settings.auto=false})
for(const name of modes){
 const film=name.match(/^(sail|arrival|departure|fallout)([.\d]*)$/)
 if(film){
  const which=film[1]==='sail'?'departure':film[1]
  const second=Number(film[2])
  await page.evaluate(which=>{
    const {game:g,cinema}=window.__harborQA
    if(which==='arrival'){
      g.command('title')
      cinema.begin(which)
    }else if(which==='fallout'){
      g.state.time=0
      g.state.timedOut=true
      g.state.page='lost';g.state.phase='lost'
    }else{
      g.state.time=0
      g.state.page='won';g.state.phase='won'
    }
  },which)
  const {duration}=await watchFilm(page,which)
  await seekFilm(page,which,Math.min(duration-.05,second))
  await ss(name)
  await page.keyboard.press('Escape')
  await filmExit(page,which)
  if(which!=='arrival'){
    await ss(name+'-result')
    await page.evaluate(()=>window.__harborQA.game.command('restart'))
    await page.waitForFunction(()=>!window.__harborQA.cinema.result)
  }
  continue
 }
 if(!scenarios[name])continue
 await page.evaluate(async([x,z,high])=>{
  const {game:g,scene,b}=window.__harborQA
  const s=g.state
  s.hero.x=x;s.hero.z=z;s.hero.yaw=-.39
  s.settings.high=high
  scene.first=true
  s.interior=g.nav.interior(s.hero)
  scene.clock=1.63
  for(let i=0;i<14;i++)await new Promise(requestAnimationFrame)
 },[...scenarios[name],!mobile||type.includes('fine')])
 const result=await page.evaluate(()=>{const {scene,stats}=window.__harborQA;return [stats.fps,scene.canvas.width,scene.calls,Math.round(scene.triangles/1000)]})
 console.log(name,result)
 await ss(name)
}
if(errors.length)throw Error('render error')
}finally{await browser.close()}

