shader_type spatial;
render_mode cull_disabled;
uniform sampler2D reflection : filter_linear, repeat_disable;
uniform sampler2D grit : repeat_enable, filter_linear_mipmap;
uniform sampler2D paved : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec2 wp;
void vertex() { wp=VERTEX.xz; }
void fragment(){
	vec3 base=texture(paved,UV*.68).rgb;
	vec3 bump=texture(relief,UV*1.32).xyz;
	float stain=texture(grit,wp*.105).r;
	float pool=1.-smoothstep(.51,.94,length((wp-vec2(.14,1.61))*vec2(.331,.47))+(.27-stain)*3.1);
	float ridges=texture(grit,wp*vec2(.51,3.4)).r;
	float flow=texture(grit,wp*vec2(.4,1.)-vec2(TIME*.021,TIME*.084)).r;
	vec2 ripples=vec2(.001,.017)*(ridges+flow-.49);
	vec2 sky=vec2(SCREEN_UV.x,1.-SCREEN_UV.y)+ripples+(bump.rg-.5)*vec2(.004,.021);
	vec3 reflected=texture(reflection,sky).rgb;
	float reach=smoothstep(.18,.89,wp.y);
	float amount=clamp(.17+.86*pool+stain-.28,.024,1.) * reach;
	ALBEDO=mix(base*vec3(.48,.49,.55),vec3(.009,.011,.014),amount);
	NORMAL_MAP=mix(bump,vec3(.5,.5,1.),pool*.87);
	ROUGHNESS=mix(.42,.125,amount);
	SPECULAR=.24;
	EMISSION=reflected*amount*.39;
}
