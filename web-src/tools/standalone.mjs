import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
const root=fileURLToPath(new URL('../..',import.meta.url))
const web=path.join(root,'web')
const get=name=>fs.readFileSync(path.join(web,name))
const mime={'.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.ogg':'audio/ogg','.mp3':'audio/mpeg','.wav':'audio/wav','.webp':'image/webp','.svg':'image/svg+xml','.json':'application/json','.ttf':'font/ttf','.otf':'font/otf'}
const encode=file=>'data:'+mime[path.extname(file)]+';base64,'+get(file).toString('base64')
const css=get('style.css').toString().replace(/url\((assets\/[^)]+)\)/g,(_,f)=>'url('+encode(f)+')')
const main=get('main.js').toString().replace(/<\/script/ig,'<\\/script')
if(main.includes('__harborQA'))throw Error('Test build was not packaged')
let html=get('index.html').toString().replace('<html lang','<html data-package="standalone" lang')
  .replace('<link rel="manifest" href="game.webmanifest">','')
  .replace('href="assets/icon-180.png"','href="'+encode('assets/icon-180.png')+'"')
  .replace('<link rel="stylesheet" href="style.css">',()=>'<style>'+css+'</style>')
  .replace('<script defer src="main.js"></script>','').replace('href="assets/icon.svg"','href="'+encode('assets/icon.svg')+'"')
  .replace(/<link rel="preload"[^>]+>/g,'')
const chunks=[]
for(const p of fs.readdirSync(path.join(web,'assets'),{recursive:true})){
 const key=p.replaceAll('\\','/')
 const ext=path.extname(key)
 if(!/^(pbr\/.*\.webp|audio\/.*|cards\/.*|tactical\/.*|geometry\.json|.*\.bin|layout\.json)$/.test(key)||!mime[ext])continue
 chunks.push('<script id="asset-'+key+'" data-mime="'+mime[ext]+'" type="application/octet-stream">'+get('assets/'+key).toString('base64')+'</script>')
}
const licenses=fs.readdirSync(path.join(web,'licenses')).map(file=>get('licenses/'+file).toString()).join('\n').replace(/<\/script/gi,'<\\/script')
html=html.replace('</body>',()=>chunks.join('\n')+'<script type="text/plain" id="credits">'+licenses+'</script><script>'+main+'</script></body>')
const output=path.join(root,'雾港撤离-离线版.html')
fs.writeFileSync(output,html)
console.log('Embedded',chunks.length,'payloads,',Math.round(fs.statSync(output).size/1048576*10)/10,'MiB')

