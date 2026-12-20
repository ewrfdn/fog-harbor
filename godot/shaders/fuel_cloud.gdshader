shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "res://shaders/fuel_cloud.gdshaderinc"
varying vec2 local;
varying float height;
varying flat vec4 params;
void vertex(){
	local=VERTEX.xz;
	height=(MODEL_MATRIX*vec4(VERTEX,1.)).y;
	params=INSTANCE_CUSTOM;
}
void fragment(){
	vec4 cloud=fuel_cloud(local,params.x,params.y,params.z);
	ALBEDO=cloud.rgb;
	ALPHA=cloud.a*(params.x<7.5?smoothstep(.10,.58,height):1.);
}
