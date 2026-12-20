// Postprocessing runs in two downscaled passes and a final fullscreen resolve.
// Screen-space light diffusion is independent from the CSS pixel resolution of the HUD.
const wgBase=`
@group(0) @binding(0) var linearSample:sampler;
@group(0) @binding(1) var image:texture_2d<f32>;
@group(0) @binding(2) var glow:texture_2d<f32>;
struct Fullscreen { @builtin(position) position:vec4f, @location(0) uv: vec2f }
@vertex fn vertex(@builtin(vertex_index) i:u32)->Fullscreen{
 let p=vec2f(f32((i<<1u)&2u),f32(i&2u));
 return Fullscreen(vec4f(p*2.-vec2f(1.),.5,1.),vec2f(p.x,1.-p.y));
}
fn sceneAt(p:vec2f)->vec3f{return textureSampleLevel(image,linearSample,p,0.).rgb;}
fn glowAt(p:vec2f)->vec3f{return textureSampleLevel(glow,linearSample,p,0.).rgb;}
fn hot(c:vec3f)->vec3f{
 let v=max(max(c.x,c.y),c.z);
 return c*smoothstep(.46,.85,v);
}
`
const glBase=`#version 300 es
precision highp float;
uniform sampler2D image;
uniform sampler2D glow;
in vec2 uv;
out vec4 finalColor;
vec3 sceneAt(vec2 p){return texture(image,p).rgb;}
vec3 glowAt(vec2 p){return texture(glow,p).rgb;}
vec3 hot(vec3 c){return c*smoothstep(.46,.85,max(max(c.x,c.y),c.z));}
`
const fullscreen=`#version 300 es
precision highp float;
out vec2 uv;
void main(){
  vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
  gl_Position=vec4(p*2.-1.,.5,1.);
  uv=p;
}
`
const passes=[
`
  vec3 c=hot(sceneAt(uv+d*vec2(-1.,-1.)))+hot(sceneAt(uv+d*vec2(1.,1.)))+
         hot(sceneAt(uv+d*vec2(-1.,1.)))+hot(sceneAt(uv+d*vec2(1.,-1.)));
  return vec4(c*.25,1.);
`,`
  vec3 c=sceneAt(uv)*.18;
  c=c+(sceneAt(uv+vec2(d.x*1.47,0.))+sceneAt(uv-vec2(d.x*1.47,0.)))*.245;
  c=c+(sceneAt(uv+vec2(d.x*3.34,0.))+sceneAt(uv-vec2(d.x*3.34,0.)))*.123;
  c=c+(sceneAt(uv+vec2(d.x*6.03,0.))+sceneAt(uv-vec2(d.x*6.03,0.)))*.042;
  return vec4(c,1.);
`,`
  vec3 c=sceneAt(uv);
  vec3 n=sceneAt(uv+vec2(d.x*.63,0.));
  vec3 s=sceneAt(uv-vec2(d.x*.63,0.));
  vec3 e=sceneAt(uv+vec2(0.,d.y*.63));
  vec3 w=sceneAt(uv-vec2(0.,d.y*.63));
  vec3 edge=max(abs(n-s),abs(e-w));
  float contrast=dot(edge,vec3(.30,.54,.16));
  c=mix(c,(n+s+e+w)*.25,.39*smoothstep(.075,.45,contrast));
  vec3 halo=glowAt(uv)*.18;
  halo=halo+(glowAt(uv+vec2(0.,d.y*5.88))+glowAt(uv-vec2(0.,d.y*5.88)))*.245;
  halo=halo+(glowAt(uv+vec2(0.,d.y*13.36))+glowAt(uv-vec2(0.,d.y*13.36)))*.123;
  halo=halo+(glowAt(uv+vec2(0.,d.y*24.12))+glowAt(uv-vec2(0.,d.y*24.12)))*.042;
  vec3 graded=max(c*1.13-vec3(.037,.032,.028),vec3(.008,.013,.019));
  graded=graded+halo*vec3(.95,.90,.91);
  vec2 edgeUV=uv-vec2(.5);
  graded=graded*(1.0-.224*smoothstep(.106,.48,dot(edgeUV,edgeUV)));
  return vec4(graded,1.);
`]
const wg=passes.map((code,i)=>wgBase+`
@fragment fn fragment(f:Fullscreen)->@location(0) vec4f {
  let uv=f.uv;
  let d=vec2f(1.)/vec2f(textureDimensions(image));
  ${code.replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=').replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f')}
}`)
const glsl=passes.map(code=>glBase+`
void main(){
  vec2 d=1./vec2(textureSize(image,0));
  ${code.replace('return vec4(','finalColor=vec4(')}
}`)

export function lensGPU(dev:GPUDevice,format:GPUTextureFormat){
  const sample=dev.createSampler({minFilter:'linear',magFilter:'linear'})
  const layout=dev.createBindGroupLayout({entries:[
    {binding:0,visibility:GPUShaderStage.FRAGMENT,sampler:{}},
    {binding:1,visibility:GPUShaderStage.FRAGMENT,texture:{}},
    {binding:2,visibility:GPUShaderStage.FRAGMENT,texture:{}}
  ]})
  const pLayout=dev.createPipelineLayout({bindGroupLayouts:[layout]})
  const pipelines=wg.map(code=>{
    const module=dev.createShaderModule({code})
    return dev.createRenderPipeline({layout:pLayout,vertex:{module,entryPoint:'vertex'},fragment:{module,entryPoint:'fragment',targets:[{format}]}})
  })
  let surfaces:GPUTexture[]=[]
  let views:GPUTextureView[]=[]
  let groups:GPUBindGroup[]=[]
  return {
    resize(w:number,h:number){
      surfaces.forEach(x=>x.destroy())
      surfaces=[1,4,4].map(den=>dev.createTexture({format,size:[Math.max(1,w/den|0),Math.max(1,h/den|0)],usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING}))
      views=surfaces.map(x=>x.createView())
      groups=[[0,0],[1,1],[0,2]].map(([a,b])=>dev.createBindGroup({layout,entries:[
        {binding:0,resource:sample},{binding:1,resource:views[a]},{binding:2,resource:views[b]}
      ]}))
      return views[0]
    },
    resolve(encoder:GPUCommandEncoder,dest:GPUTextureView){
      for(let i=0;i<3;i++){
        const p=encoder.beginRenderPass({colorAttachments:[{view:i===2?dest:views[i+1],loadOp:'clear',clearValue:[0,0,0,1],storeOp:'store'}]})
        p.setPipeline(pipelines[i]);p.setBindGroup(0,groups[i]);p.draw(3);p.end()
      }
    }
  }
}

export function lensGL(gl:WebGL2RenderingContext,link:(v:string,f:string)=>{prog:WebGLProgram}){
  const fbo=passes.map(()=>gl.createFramebuffer())
  const textures=passes.map(()=>gl.createTexture())
  const depth=gl.createRenderbuffer()
  const pipelines=glsl.map(code=>{
    const {prog}=link(fullscreen,code)
    gl.useProgram(prog)
    gl.uniform1i(gl.getUniformLocation(prog,'image'),3)
    gl.uniform1i(gl.getUniformLocation(prog,'glow'),4)
    return prog
  })
  let w=0,h=0
  return {
    bind(){
      if(w!==gl.drawingBufferWidth||h!==gl.drawingBufferHeight){
        w=gl.drawingBufferWidth;h=gl.drawingBufferHeight
        gl.activeTexture(gl.TEXTURE3)
        for(let k=0;k<3;k++){
          gl.bindFramebuffer(gl.FRAMEBUFFER,fbo[k])
          gl.bindTexture(gl.TEXTURE_2D,textures[k])
          gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,k?Math.max(w>>2,1):w,k?Math.max(h>>2,1):h,0,gl.RGBA,gl.UNSIGNED_BYTE,null)
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
          gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,textures[k],0)
        }
        gl.bindFramebuffer(gl.FRAMEBUFFER,fbo[0])
        gl.bindRenderbuffer(gl.RENDERBUFFER,depth)
        gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h)
        gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth)
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER,fbo[0])
      gl.viewport(0,0,w,h)
    },
    resolve(){
      gl.bindVertexArray(null)
      gl.disable(gl.BLEND);gl.disable(gl.DEPTH_TEST)
      for(let i=0;i<3;i++){
        gl.bindFramebuffer(gl.FRAMEBUFFER,i===2?null:fbo[i+1])
        gl.viewport(0,0,i===2?w:Math.max(w>>2,1),i===2?h:Math.max(h>>2,1))
        gl.useProgram(pipelines[i])
        gl.activeTexture(gl.TEXTURE3)
        gl.bindTexture(gl.TEXTURE_2D,textures[i===1?1:0])
        gl.activeTexture(gl.TEXTURE4)
        gl.bindTexture(gl.TEXTURE_2D,textures[i===2?2:0])
        gl.drawArrays(gl.TRIANGLES,0,3)
      }
      gl.enable(gl.DEPTH_TEST)
    }
  }
}
