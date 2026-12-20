// Generated manifest is local to this game directory. A fresh build installs
// atomically and remains waiting until the preceding run has closed.
const files=__PRECACHE__
const prefix='fog-harbor|'+self.registration.scope+'|'
const key=prefix+'__VERSION__'
const root=new URL('./',self.location.href)
const entry=new URL('index.html',root).href
const allowed=new Set(files.map(f=>new URL(f,root).href))
self.addEventListener('install',event=>{
  event.waitUntil((async()=>{
    const cache=await caches.open(key)
    try{
      // Small batches keep simultaneous decodes and the network queue bounded.
      for(let i=0;i<files.length;i+=6){
        await cache.addAll(files.slice(i,i+6).map(f=>new Request(new URL(f,root),{cache:'no-cache',credentials:'same-origin',redirect:'error'})))
      }
    }catch(error){
      await caches.delete(key)
      throw error
    }
  })())
})
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const tag of await caches.keys())if(tag.startsWith(prefix)&&tag!==key)await caches.delete(tag)
  await self.clients.claim()
})()))
// The install pass stores whole files. Inline MP4 players often begin with
// a two-byte probe, then seek into the same asset without a network.
async function clipRange(cached,value){
  const span=/^bytes=(\d*)-(\d*)$/i.exec(value.trim())
  if(!span||(!span[1]&&!span[2]))return cached
  const body=await cached.blob()
  const size=body.size
  const first=span[1]?Number(span[1]):Math.max(0,size-Number(span[2]))
  const last=span[1]&&span[2]?Math.min(size-1,Number(span[2])):size-1
  if(first>=size||first>last)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+size}})
  return new Response(body.slice(first,last+1,'video/mp4'),{status:206,headers:{
    'Content-Type':'video/mp4','Accept-Ranges':'bytes',
    'Content-Range':'bytes '+first+'-'+last+'/'+size,'Content-Length':String(last-first+1)
  }})
}
self.addEventListener('fetch',event=>{
  const request=event.request
  if(request.method!=='GET')return
  const url=new URL(request.url)
  if(url.origin!==root.origin)return
  const range=request.headers.get('range')
  if(range&&!url.pathname.endsWith('.mp4'))return
  if(url.pathname===root.pathname||url.pathname===root.pathname+'index.html'){
    url.search=''
    url.href=entry
  }
  if(!allowed.has(url.href))return
  event.respondWith(caches.open(key).then(async cache=>{
    const cached=await cache.match(url.href)
    if(!cached)return fetch(request)
    return range?clipRange(cached,range):cached
  }))
})
