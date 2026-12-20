import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
import {observeDraws,skipFilm} from './session.mjs'
const out=path.resolve('../dev/tmp')
const channel=process.env.BROWSER||'chrome'
const browser=await chromium.launch({channel,headless:true,args:['--mute-audio']})
try{
for(const target of process.argv.slice(2)){
  const file=target.includes('file')
  const gl=target.includes('gl'),mobile=target.includes('mobile')
  const base=file?pathToFileURL(path.resolve('../雾港撤离-离线版.html')).href:process.env.SITE||'http://127.0.0.1:8076/'
  const page=await browser.newPage({viewport:mobile?{width:844,height:390}:{width:1440,height:810},hasTouch:mobile,isMobile:mobile,deviceScaleFactor:mobile?1.5:1})
  await observeDraws(page)
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(['warning','error'].includes(m.type()))errors.push(m.text().slice(0,320))})
  if(file){
    await page.route('**/*',route=>{if(/^https?:/.test(route.request().url())){errors.push('remote dependency');return route.abort()}return route.continue()})
    await page.context().setOffline(true)
  }
  const t=Date.now()
  await page.goto(base+(gl?'?renderer=gl':''))
  await page.waitForFunction(()=>document.querySelector('#boot').hidden||!document.querySelector('#retry').hidden,null,{timeout:28000})
  const state=await page.evaluate(async()=>{
    const adapter=await navigator.gpu?.requestAdapter()
    return [document.body.dataset.backend,document.getElementById('hint').innerText,!!window.__harborQA,adapter?.info?.isFallbackAdapter??null,window.isSecureContext]
  })
  console.log(target,'ready_ms',Date.now()-t,...state,errors.slice(0,3))
  assert.equal(state[0],gl?'WebGL 2':'WebGPU')
  assert(!state[2])
  if(file){
    assert.equal(await page.locator('[id^="asset-films/"],[data-mime^="video/"]').count(),0)
    assert.deepEqual(await page.evaluate(()=>['arrival','departure','fallout']
      .map(f=>document.getElementById('asset-audio/'+f+'.mp3')?.dataset.mime)),
      ['audio/mpeg','audio/mpeg','audio/mpeg'])
  }
  const ss=label=>page.screenshot({path:out+'/'+channel+'-'+target+'-'+label+'.jpg',type:'jpeg',quality:94,scale:'css'})
  await ss('menu')
  if(mobile)await page.touchscreen.tap(173,201)
  else await page.keyboard.press('Enter')
  await skipFilm(page,'arrival',mobile)
  if(!mobile){await page.mouse.move(331,405);await page.keyboard.down('d')}
  await page.waitForTimeout(980)
  if(!mobile)await page.keyboard.up('d')
  await ss('run')
  if(!mobile){
    await page.keyboard.press('m');await page.waitForTimeout(210)
    await ss('map')
    await page.keyboard.press('Escape')
    await page.waitForTimeout(460)
  }
  await page.close()
  assert.deepEqual(errors,[])
}
}finally{await browser.close()}
