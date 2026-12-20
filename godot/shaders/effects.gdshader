shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform int effect=0;
instance uniform float soot=0.0;
uniform sampler2D cloud : repeat_enable, filter_linear_mipmap;
varying vec3 local;
varying vec3 world;
void vertex(){
	local=VERTEX;
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	if (effect==1){
		float t=TIME*8.+local.x*15.+local.z*8.;
		VERTEX.y*=.83+.24*sin(t)+.17*cos(t*.71);
		VERTEX.x+=VERTEX.y*(.17+.08*sin(t*.79));
		VERTEX.z+=.126*sin(t)*VERTEX.y;
	}
}
void fragment(){
	float alpha=1.;
	vec3 tint=COLOR.rgb;
	if(effect==0) {
		alpha=(1.-smoothstep(.06,.5,length(local.xz)*.66))*.78;
		tint=vec3(.001,.002,.005);
	} else if(effect==1) {
		vec2 at=vec2(local.x+local.z*.49,local.y);
		float a=texture(cloud,at*vec2(.43,.27)-vec2(TIME*.15,TIME*.68)).r;
		float b=texture(cloud,at*vec2(.151,.27)-vec2(-TIME*.075,TIME*.36)).r;
		float fire=clamp(1.02-.54*local.y+2.37*(b-.25)+1.63*(a-.25)-.47*length(local.xz),0.,1.);
		alpha=.85*smoothstep(.18,.71,fire)*(1.-smoothstep(1.07,1.88,local.y));
		tint=mix(vec3(.81,.074,.016),vec3(2.38,.51,.033),smoothstep(.1,.68,fire));
		tint+=vec3(1.8,1.14,.31)*smoothstep(.62,.98,fire);
	} else if(effect==2) {
		float puff=texture(cloud,local.xz*.55+world.xz*.09-vec2(TIME*.031,TIME*.067)).r;
		float billow=texture(cloud,local.xz*.91+vec2(.01,TIME*.07)).r;
		float f=clamp(.46+(puff-.24)*2.61+(billow-.24)*1.54,.04,.82);
		alpha=(1.-smoothstep(.02,.48,length(local.xz)))*f*.76;
		tint=mix(vec3(.245,.306,.356),mix(vec3(.65,.149,.039),vec3(.052,.048,.05),smoothstep(.52,2.6,world.y)),min(1.,soot));
		if(soot>1.5)tint=vec3(1.21,.045,.018);
	} else if(effect==3){
		alpha=.31;
		tint=vec3(.44,.62,.65);
	} else if(effect==4) {
		alpha=.24;
		tint=vec3(.42,.54,.61);
	}
	ALBEDO=tint;
	ALPHA=alpha;
}

