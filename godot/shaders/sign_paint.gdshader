shader_type spatial;
render_mode cull_disabled, diffuse_burley;
#include "res://shaders/dust_front.gdshaderinc"
uniform sampler2D grit : repeat_enable, filter_linear_mipmap;
uniform int ink=0;
uniform float blast_time=-1.;
varying vec2 p;
varying float damage;
void vertex(){
	p=VERTEX.xy;
	damage=.0;
	if(blast_time>=0.){
		vec3 at=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
		float parcel=dust_parcel(at.xz);
		damage=collapse_amount(inside_dust(at.xz,blast_time),parcel);
		VERTEX+=inverse(mat3(MODEL_MATRIX))*wall_shift(at,damage,parcel);
	}
}
void fragment(){
	float oxidised=texture(grit,p*vec2(.69,1.18)).r;
	float chip=texture(grit,p*vec2(1.97,3.07)).r;
	float drag=texture(grit,p*vec2(1.,.074)).r;
	float style=clamp(oxidised*2.+chip*1.24+drag-.085,.21,1.36);
	vec3 rgb=COLOR.rgb;
	float energy=0.;
	SPECULAR=.007;
	if(ink==0){
		rgb*=clamp(style,.6,1.2);
		energy=.188;
	}else {
		if(chip+oxidised*.56<.243 || (drag<.185 && chip<.175))discard;
		float stain=mix(.52,1.,smoothstep(.11,.29,drag));
		rgb*=style*stain*.67;
		if(ink==1){
			rgb*=mix(vec3(.74,.17,.31),vec3(1.53,1.,1.),smoothstep(4.61,5.78,p.y));
			energy=.16;
		} else energy=.64;
	}
	ROUGHNESS=.48+oxidised*.78;
	ALBEDO=mix(rgb,vec3(.073,.024,.011),damage*.91);
	EMISSION=rgb*energy*(1.-damage);
}
