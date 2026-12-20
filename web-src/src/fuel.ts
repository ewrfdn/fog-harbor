// esbuild embeds both pure shader includes. Keep the colour, turbulence and
// cooling curves identical in Forward+, WebGL and WebGPU.
import cloud from '../../godot/shaders/fuel_cloud.gdshaderinc' with {type:'text'}
import light from '../../godot/shaders/fuel_light.gdshaderinc' with {type:'text'}

// This is the same GLSL subset as the street pass, plus named functions.
function toWGSL(source:string){
  return source.replace(/^(float|vec[234]) (fuel_\w+)\(([^)]*)\)/gm,(_,type,name,params:string)=>
      'fn '+name+'('+params.replace(/(float|vec[234]) (\w+)/g,'$2:$1')+')->'+type)
    .replace(/\b(vec[234]|float) (\w+)\s*=/g,'var $2:$1=')
    .replace(/\bfloat\b/g,'f32').replace(/\bvec([234])\b/g,'vec$1f')
}
export const fuelCloud={gl:cloud,wg:toWGSL(cloud)}
export const fuelLight={gl:light,wg:toWGSL(light)}
