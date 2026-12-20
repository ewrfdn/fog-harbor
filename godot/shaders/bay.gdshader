shader_type sky;
// Moonlight seeping through low coastal clouds, warmed from below after the flash.
uniform sampler2D field : repeat_enable, filter_linear;
uniform float front=-1.;
uniform vec3 detonation=vec3(0.0,0.1,-1.);
float cover(vec2 p) {
	return texture(field,p*.012).r*.69+texture(field,p*.041).r*.24+texture(field,p*.14).r*.07;
}
void sky(){
	vec3 v=EYEDIR;
	// Fade distant cloud detail below the horizon in the high rooftop shots.
	vec2 plane=v.xz/(max(.0,v.y)+.079);
	float a=cover(plane+TIME*vec2(.017,.023));
	float rim=cover(plane*1.65-TIME*vec2(.026,.021));
	float haze=smoothstep(-.055,.07,v.y);
	rim=mix(.31,rim,haze);
	float c=mix(.57,smoothstep(.178,.362,a*.68+rim*.31),haze);
	vec3 night=mix(vec3(.032,.069,.107),vec3(.004,.009,.029),smoothstep(-.03,.41,v.y));
	float moon=pow(max(0.,dot(v,normalize(vec3(-.58,.378,-.7)))),32.);
	night+=vec3(.07,.13,.23)*moon;
	night*=.64+.79*c;
	night+=vec3(.029,.036,.044)*pow(c,1.6);
	if(front>=0.) {
		float d=length(v-detonation);
		float pulse=exp(-front*3.2);
		float horizon=exp(-d*(4.6-1.26*smoothstep(0.,2.,front)));
		night*=.89+.3*rim;
		night+=(vec3(1.18,.232,.042)+vec3(.8,.6,.39)*pulse)
			*horizon*(.105+c*.73+rim*rim*.68)*(1.12+pulse*4.);
	}
	COLOR=night;
}
