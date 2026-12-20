shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "res://shaders/fuel_light.gdshaderinc"
varying vec2 local;
varying flat vec4 params;
void vertex(){
	local=VERTEX.xz;
	params=INSTANCE_CUSTOM;
}
void fragment(){
	ALBEDO=fuel_light(local,params.x,params.y,params.z)*params.w;
	ALPHA=1.;
}
