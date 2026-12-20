import {spawn} from 'node:child_process'
import assert from 'node:assert/strict'
import {chromium} from 'playwright-core'
import {observeDraws,skipFilm} from './session.mjs'
const s=spawn('python',['-B','-X','utf8','tools/share.py','--loopback-test','--no-open'],{windowsHide:true})
s.stderr.pipe(process.stderr)
const data=await new Promise((resolve,reject)=>{
  let output=''
  s.stdout.on('data',chunk=>{
    output+=chunk.toString()
    const found=output.match(/http:\/\/127\.0\.0\.1:\d+\/[^\s]+\/[a-z]*/g)
    if(found?.length===2)resolve(found)
  })
  s.on('error',reject);s.on('exit',()=>reject(new Error(output)))
})
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio']})
try{
  const [game,qr]=data
  for(const v of ['../','../../dev/route_test.gd','assets/','probe.html','assets/../bad']){
    assert.equal((await fetch(new URL(v,game))).status,404)
  }
  for(const scene of ['arrival','departure','fallout']){
    const url=new URL('assets/audio/'+scene+'.mp3',game)
    const head=await fetch(url,{method:'HEAD'})
    assert.equal(head.headers.get('content-type'),'audio/mpeg')
    const size=Number(head.headers.get('content-length'))
    assert(size>100000)
    const bytes=new Uint8Array(await (await fetch(url)).arrayBuffer())
    assert.equal(bytes.length,size)
    assert.ok(String.fromCharCode(...bytes.subarray(0,3))==='ID3'||bytes[0]===255)
    assert.equal((await fetch(new URL('assets/films/'+scene+'.mp4',game),{method:'HEAD'})).status,404)
  }
  const page=await browser.newPage({viewport:{width:1200,height:850}})
  await observeDraws(page)
  await page.goto(qr)
  assert(await page.locator('svg').count()===1)
  assert((await page.locator('body').innerText()).includes(game))
  await page.goto(game)
  await page.waitForFunction(()=>document.body.dataset.backend==='WebGPU'&&document.getElementById('boot').hidden)
  await page.keyboard.press('Enter')
  await skipFilm(page)
  console.log('QR console, static game paths and WebGPU passed under loopback. Project and test files not exposed.')
}finally{
  await browser.close()
  s.stdin.end('\n')
}
