import script from '../../godot/assets/voice.json'

type Cue=[start:number,end:number,speaker:string,line:string]
export type DialogueID=keyof typeof script.lines
export type SequenceID=keyof typeof script.films
export const films=script.films as Record<SequenceID,Cue[]>
const lines=script.lines as Record<DialogueID,Cue[]>

// Camera and radio subtitles use the same transcript. Update the live region
// only on a cue change, including when seeking or crossing a silent interval.
export class Subtitles {
  private current?:Cue
  private root:HTMLElement
  constructor(id:string){this.root=document.getElementById(id)!}
  show(cues?:Cue[],time=0){
    const cue=cues?.find(([start,end])=>time>=start&&time<end)
    if(cue===this.current)return
    this.current=cue
    this.root.hidden=!cue
    if(!cue){
      delete this.root.dataset.speaker
      this.root.querySelector('strong')!.textContent=''
      this.root.querySelector('span')!.textContent=''
      return
    }
    this.root.dataset.speaker=cue[2]
    this.root.querySelector('strong')!.textContent=cue[2]
    this.root.querySelector('span')!.textContent=cue[3]
  }
}

// Radio is independent of the capped pool of combat sounds. AudioBufferSource
// is single-use, so a paused line resumes with a fresh source at its offset.
export class Radio {
  private subtitle=new Subtitles('radio')
  private queue:DialogueID[]=[]
  private source?:AudioBufferSourceNode
  private offset=0
  private last?:number
  private waited=0

  get playing(){return !!this.source}
  get id(){return this.queue[0]}
  enqueue(id:DialogueID){
    // A new run or entering the lift invalidates all previous communications.
    if(id==='start'||id==='hold')this.clear()
    this.queue.push(id)
  }
  clear(){
    this.pause()
    this.queue.length=0
    this.offset=this.waited=0
  }
  private advance(){
    const now=this.source?.context.currentTime??performance.now()/1000
    const dt=this.last===undefined?0:Math.max(0,now-this.last)
    this.last=now
    return dt
  }
  pause(){
    this.offset+=this.advance()
    this.last=undefined
    this.source?.stop()
    this.source?.disconnect()
    this.source=undefined
    this.subtitle.show()
  }
  update(buffer?:AudioBuffer,output?:GainNode){
    if(!this.id)return
    const dt=this.advance()
    const cues=lines[this.id]
    // Allow a cold fetch a short head start. The lift is already in motion,
    // and silent clients should always receive the captions immediately.
    if(output&&!buffer&&this.id!=='hold'&&!this.offset&&this.waited<.65){
      this.waited+=dt
      return
    }
    this.offset+=dt
    if(this.offset>=Math.max(cues.at(-1)?.[1]??0,buffer?.duration??0)){
      this.queue.shift()
      this.pause()
      this.offset=this.waited=0
      return
    }
    if(buffer&&output&&!this.source&&this.offset<buffer.duration){
      const source=output.context.createBufferSource()
      source.buffer=buffer
      source.connect(output)
      source.start(0,this.offset)
      this.source=source
      this.last=output.context.currentTime
    }
    this.subtitle.show(cues,this.offset)
  }
}
