shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

// Keep the same Blender meshes and world anchored seed pattern as the CPU
// simulation. Each draw only needs one shared time and the observer location.
uniform float storm_time=0.;
uniform bool ripple=false;
void vertex(){
	vec2 observer=MODEL_MATRIX[3].xz;
	vec2 span=vec2(46.,39.);
	vec2 low=vec2(-23.,-21.);
	vec2 pattern=mod(INSTANCE_CUSTOM.xz*span-observer,span)+low;
	float seed_y=INSTANCE_CUSTOM.y*11.;
	if(ripple){
		VERTEX*=.001+.64*fract((seed_y+storm_time)*2.74);
		VERTEX+=vec3(pattern.x,.09,pattern.y);
	}else{
		float speed=11.+INSTANCE_CUSTOM.w*6.;
		float height=mod(seed_y-storm_time*speed,11.);
		VERTEX+=vec3(pattern.x-height*.15,height,pattern.y);
	}
}
void fragment(){
	ALBEDO=ripple?vec3(.42,.54,.61):vec3(.44,.62,.65);
	ALPHA=ripple?.24:.31;
}
