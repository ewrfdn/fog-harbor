shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Wet bitumen. All texture coordinates are in real-world metres so the chipped
// lettering, potholes, waterline and exposed aggregate agree across mesh seams.
uniform sampler2D binder : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D binder_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D aggregate : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D aggregate_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D crack_relief : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cracked : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cracked_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D erosion : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D far_detail : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D field : filter_linear_mipmap, repeat_disable;
uniform bool paint=false;
uniform bool economy=false;
varying vec2 xz;
void vertex() {
	xz=(MODEL_MATRIX*vec4(VERTEX,1.0)).xz;
}
// A small portion of the rain reaches the pooled surface each frame.
vec2 rings(vec2 at) {
	vec2 g=at*1.7;
	vec2 cell=floor(g);
	vec3 h=fract(cell.xyx*vec3(.1031,.103,.0973));
	h+=dot(h,h.yzx+33.33);
	h=fract((h.xxy+h.yzz)*h.zyx);
	vec2 a=fract(g)-.25-h.xy*.5;
	float d=length(a);
	float t=fract(TIME*.88+h.z);
	float wave=d-t*.58;
	float ring=sin(wave*137.)*(1.-smoothstep(.012,.054,abs(wave)));
	return ring*normalize(a+vec2(.0001))*smoothstep(0.,.047,t)*(1.-smoothstep(.06,.5,t));
}
void fragment() {
	vec2 uv=xz*vec2(1.,-1.);
	vec3 baked=texture(field,(xz+vec2(208.,165.))/416.).rgb;
	vec2 fine_uv=uv*.193;
	vec2 med_uv=mat2(vec2(.952,.305),vec2(-.305,.952))*uv*.106;
	vec2 wear_uv=uv*.0455+vec2(.51,.09);
	vec3 road=texture(binder,fine_uv).rgb;
	vec3 macro=texture(far_detail,wear_uv).rgb;
	float grit=texture(erosion,med_uv*.76).r;
	float fleck=texture(erosion,fine_uv*1.67).r;
	float scar=texture(crack_relief,med_uv).r;
	float broken=smoothstep(.32,.43,1.-scar+.26*(baked.b-.44));
	float sand=smoothstep(.28,.79,baked.b*.97+.37*(fleck-.51)+.36*(grit-.55));
	float base_depth=baked.g+(grit-.60)*.37+(fleck-.57)*.13+(scar-.58)*.15;
	float wet=smoothstep(.505,.645,base_depth);
	float puddle=smoothstep(.60,.681,base_depth);
	float damp=smoothstep(.12,.68,base_depth);
	vec3 stones=texture(aggregate,med_uv).rgb;
	vec3 dust=texture(gravel,uv*.29).rgb;
	vec3 split=texture(cracked,med_uv).rgb;
	vec3 dark_brown=mix(vec3(dot(road,vec3(.3,.59,.11))),road,.23);
	vec3 base=mix(dark_brown*vec3(1.12,1.22,1.33),stones*vec3(.91,.98,1.05),.49);
	base*=clamp(macro.r*5.3+.325,.47,1.42);
	base*=clamp(1.06+(fleck-.584)*1.68,.36,1.82);
	base=mix(base,mix(split,split.rrr,.54)*.79,broken*.89);
	base=mix(base,dust*.65,sand*.83);
	base*=mix(1.,.54,damp);
	base*=mix(1.,.58,puddle);
	if(paint){
		float wear=1.12-(fleck*.53+grit*.29+scar*.25)+baked.b*.31;
		float amount=1.-smoothstep(.52,.63,wear+.19*broken);
		if(amount<.06)discard;
		vec3 brushed=COLOR.rgb*mix(.51,.96,clamp(fleck,0.,1.))*(1.-.34*damp-.21*puddle);
		base=mix(base,brushed,amount*.82);
	}
	vec2 normal=texture(binder_normal,fine_uv).rg-.5;
	normal+=.81*(texture(aggregate_normal,med_uv).rg-.5);
	if (!economy){
		normal=mix(normal,texture(cracked_normal,med_uv).rg-.5,broken*.69);
		normal=mix(normal,texture(gravel_normal,uv*.29).rg-.5,sand*.78);
	}
	float glint=texture(erosion,uv*vec2(.38,1.62)).r-.59;
	vec2 spec_wave=vec2(glint*.049,glint*.172);
	if(!economy && wet>.03) spec_wave+=.048*rings(xz);
	normal=mix(normal*.979,spec_wave,puddle*.949);
	NORMAL_MAP=vec3(clamp(normal+vec2(.50),vec2(0.),vec2(1.)),1.);
	NORMAL_MAP_DEPTH=1.17;
	ALBEDO=base*baked.r;
	float grain=clamp((fleck-.59)*.57,-.17,.17);
	ROUGHNESS=clamp(mix(.69+grain-.28*damp+(.09*sand),.183+grain*.3,wet)+.057*broken,.139,.88);
	SPECULAR=mix(.23,.325,wet)*mix(.26,1.,baked.r);
	AO=baked.r;
	AO_LIGHT_AFFECT=.64;
}

