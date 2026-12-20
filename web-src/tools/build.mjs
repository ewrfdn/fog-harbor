import {build} from 'esbuild'
import fs from 'node:fs'
import {fileURLToPath} from 'node:url'
import {resolve} from 'node:path'
import {createHash} from 'node:crypto'
const base=fileURLToPath(new URL('..',import.meta.url)),out=resolve(base,'../web')
const entry='main'
await build({absWorkingDir:base,entryPoints:['src/'+entry+'.ts'],bundle:true,format:'iife',target:['chrome114','safari17','firefox118'],outfile:resolve(out,entry+'.js'),minify:true,legalComments:'eof',charset:'utf8',define:{__INSTRUMENT__:'false'}})
for(const file of ['index.html','style.css','game.webmanifest'])fs.copyFileSync(resolve(base,'src/'+file),resolve(out,file))


{
  const files=['index.html','main.js','style.css','game.webmanifest']
  for(const name of fs.readdirSync(resolve(out,'assets'),{recursive:true})){
    const f='assets/'+name.replaceAll('\\','/')
    if(fs.statSync(resolve(out,f)).isFile())files.push(f)
  }
  files.sort()
  const worker=fs.readFileSync(resolve(base,'src/offline-worker.js'),'utf8')
  const h=createHash('sha256').update(worker)
  for(const f of files)h.update(f).update(fs.readFileSync(resolve(out,f)))
  const version=h.digest('hex').slice(0,18)
  fs.writeFileSync(resolve(out,'service-worker.js'),worker.replace('__PRECACHE__',JSON.stringify(files)).replace('__VERSION__',version))
  console.log('Static release',version,files.length,'local files')
}
