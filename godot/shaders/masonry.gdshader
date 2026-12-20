shader_type spatial;
render_mode cull_disabled,diffuse_burley;
#include "res://shaders/dust_front.gdshaderinc"
uniform float clock=0.;
varying float glow;
varying float debris;
void vertex(){
	vec3 home=MODEL_MATRIX[3].xyz;
	float age=clock-dust_arrival(home.xz);
	vec4 spin=INSTANCE_CUSTOM;
	float live=age-.018-.084*spin.w;
	float flight=max(live,0.);
	float fall=home.y+flight*(spin.x*13.+.41-14.2*flight);
	float radius=smoothstep(.0,.045,live)*smoothstep(.0,1.,fall);
	mat3 axes=mat3(MODEL_MATRIX);
	vec2 dir=normalize(home.xz+vec2(.1))*(4.6+9.1*spin.y);
	dir+=vec2(dir.y,-dir.x)*(spin.z-.5);
	vec3 launch=vec3(dir.x*flight,fall-home.y,dir.y*flight);
	float angle=flight*(7.+spin.w*10.);
	VERTEX.xz=mat2(vec2(cos(angle),sin(angle)),vec2(-sin(angle),cos(angle)))*VERTEX.xz;
	VERTEX*=radius*.83;
	VERTEX+=inverse(axes)*launch;
	glow=spin.w*smoothstep(0.,.1,age)*(1.-smoothstep(.36,1.29,age));
	debris=spin.x;
}
void fragment(){
	ALBEDO=COLOR.rgb*vec3(.33,.17,.12);
	EMISSION=vec3(3.7,.78,.14)*glow*smoothstep(.82,.993,debris);
	ROUGHNESS=.86;
}
