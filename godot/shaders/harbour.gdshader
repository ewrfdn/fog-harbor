shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#include "res://shaders/dust_front.gdshaderinc"
uniform sampler2D base_map : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bump_map : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear_map : repeat_enable, filter_linear_mipmap;
uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform bool textured = false;
uniform bool open_view = true;
uniform sampler2D field : filter_linear_mipmap, repeat_disable;
uniform bool glass = false;
uniform bool gate=false;
uniform bool unlocked=false;
uniform bool blood=false;
uniform bool rubber = false;
uniform bool enamel = false;
uniform bool clothing = false;
uniform float rain_amount : hint_range(0,1) = 0.0;
uniform float base_rough = 0.7;
uniform float tint_gain = 1.0;
uniform float metal = 0.0;
uniform float power = 0.0;
uniform float beacon = 0.0;
uniform vec3 focus;
instance uniform float vehicle=0.0;
uniform bool preview = false;
uniform float blast_time=-1.;
varying float damage;
varying float flame;
varying vec3 wp;
varying vec3 local;

float dither(vec2 uv) {
	return fract(52.982 * fract(dot(floor(uv),vec2(.06711056,.00583715))));
}
void vertex() {
	local=VERTEX;
	wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	damage=0.;flame=0.;
	// Damage follows the dense ground cloud, independently of the air pulse.
	if(blast_time>=0. && wp.z<181. && wp.y>-.02) {
		float behind=inside_dust(wp.xz,blast_time);
		float parcel=dust_parcel(wp.xz);
		// The ground floor holds until the rolling dust reaches it. Each roof
		// folds into a different height of charred wreckage under that same billow.
		damage=collapse_amount(behind,parcel);
		flame=smoothstep(-4.,5.,behind)*(.18+.82*exp(-max(.0,behind-3.)*.055));
		vec3 collapse=wall_shift(wp,damage,parcel);
		VERTEX+=inverse(mat3(MODEL_MATRIX))*collapse;
		wp+=collapse;
	}
}
void fragment() {
	vec3 dir=wp-focus;
	if(open_view && wp.y>0.90 && !preview) {
		// Remove only the near-side shell in the line of sight.
		vec2 axis=normalize(INV_VIEW_MATRIX[2].xz);
		float depth=dot(dir.xz,axis);
		float lateral=abs(dot(dir.xz,vec2(axis.y,-axis.x)));
		float mask=smoothstep(-.11,.46,depth)*smoothstep(1.02,1.28,wp.y);
		if(vehicle>.5) {
			float close=length(vec2(lateral,depth-wp.y+1.08));
			mask*=1.-smoothstep(.92,1.26,close);
		} else {
			mask*=1.0-smoothstep(2.7,3.32,depth-wp.y*1.01);
			mask*=1.0-smoothstep(5.3,6.1,lateral);
		}
		if(mask>0.001 && dither(FRAGCOORD.xy)<mask) discard;
	}
	vec3 ink=COLOR.rgb;
	float rough=base_rough;
	float glow=power;
	if(textured) {
		vec3 albedo=texture(base_map,UV).rgb;
		vec3 normal=texture(bump_map,UV).xyz;
		float wear=texture(wear_map,UV).r;
		ink*=albedo*tint_gain;
		float up=max(0.,(INV_VIEW_MATRIX*vec4(NORMAL,0.)).y);
		float wet=rain_amount*up;
		rough=mix(rough,wear,.52);
		if(wet>.01) {
			vec2 at=wp.xz;
			vec3 basin=texture(field,(at+vec2(208.,165.))/416.).rgb;
			float stain=texture(weather,at*.058).r*.59+texture(weather,at*.219).r*.41;
			stain+=.09*(basin.g-.5);
			float pool=smoothstep(.241,.294,stain);
			float pits=texture(weather,at*.72).r;
			pool*=smoothstep(.14,.264,pits);
			ink*=mix(1.37,.72,pool)*clamp(stain*3.53,.62,1.21);
			if(wp.y<.15){
				ink*=basin.r;
				AO=basin.r;
				AO_LIGHT_AFFECT=.61;
			}
			vec2 grain=texture(weather,at*vec2(.5,2.4)).rr;
			normal.xy=mix(normal.xy,vec2(.5)+(grain-.25)*.12,pool*.64);
			rough=mix(rough,clamp(.493-.268*pool+(pits-.23)*1.04,.19,.68),wet);
		}
		NORMAL_MAP=normal;
		NORMAL_MAP_DEPTH=mix(.75,.91,wet);
		if(wp.y>.137){
			float streak=texture(weather,vec2((wp.x+wp.z)*.36,wp.y*.027)).r;
			float grime=clamp((streak-.18)*3.3,0.,.53)*(1.-smoothstep(.25,3.4,wp.y));
			ink*=1.0-grime;
		}
		SPECULAR=.29;
	} else if(rubber){
		if(texture(weather,wp.xz*.97).r<.224) discard;
		rough=.376;
	} else if(glass){
		vec3 reflected=mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL);
		float edge=pow(1.-abs(dot(NORMAL,VIEW)),2.9);
		float pane=texture(weather,reflected.xy+vec2(reflected.z,0.)).r;
		ink+=smoothstep(-.06,.69,reflected.y)*vec3(.055,.102,.153)*(.21+1.8*pane);
		ink+=edge*vec3(.059,.113,.167);
		glow+=.21;
		rough=.16+pane*.38;
	} else if(enamel || clothing) {
		vec2 u=(local.xy+local.z*vec2(.73,.89));
		float oxidation=texture(weather,u*.85).r;
		float grain=texture(weather,u*3.4).r;
		ink*=clamp(.34+oxidation*1.73+grain*.98,.48,1.44);
		rough+=clamp((oxidation-.243)*1.49,-.11,.39);
		if(clothing){
			float edge=pow(1.-abs(dot(NORMAL,VIEW)),2.);
			ink+=edge*vec3(.034,.049,.061);
			rough=clamp(rough,.68,.94);
			SPECULAR=.19;
		}
	}
	if(blood){
		float a=texture(weather,wp.xz*.77).r;
		if(a<.138)discard;
		ink*=clamp(a*3.37,.36,1.05);
		rough=.42+a*.27;
		SPECULAR=.18;
	}
	if(gate){
		ink=unlocked?vec3(.076,1.,.59):vec3(.94,.068,.025);
		glow=1.33+.62*cos(TIME*4.);
	}
	if(beacon!=0.0) {
		float pulse=sin(TIME*10.0)*beacon;
		glow*=.043+.957*smoothstep(.11,.3,pulse);
	}
	if(blast_time>=0. && wp.z<181.){
		float charred=texture(weather,wp.xz*.059).r;
		ink=mix(ink,vec3(.073,.024,.011),damage*.91);
		ink+=vec3(.96,.168,.031)*smoothstep(.21,.38,charred)*flame;
		glow=glow*(1.-damage)+flame*(.53+4.27*smoothstep(.24,.46,charred));
	}
	ALBEDO=max(vec3(.001),ink);
	ROUGHNESS=rough;
	METALLIC=metal;
	EMISSION=ink*glow;
}

