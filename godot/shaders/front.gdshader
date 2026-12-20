shader_type spatial;
render_mode blend_add, cull_disabled, unshaded, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D grit : repeat_enable, filter_linear_mipmap;
uniform float clock=0.;
varying vec3 p;
varying vec3 wp;
void vertex() {
	p=VERTEX;
	float jitter=sin(p.x*47.+p.z*19.)+.52*cos(p.x*74.+p.z*61.);
	VERTEX.xz*=1.+jitter*.008;
	VERTEX.y*=.98+jitter*.19;
	wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
	float grain=texture(grit,wp.xz*.024).r;
	float edge=texture(grit,wp.xz*.071).r;
	float l=length(p.xz)+.092*(grain-.27);
	float hot=exp(-abs(l-.934)*33.);
	vec3 flare=mix(vec3(.092,.086,.083),vec3(.67,.467,.34),hot);
	ALBEDO=flare*(grain*.95+edge*.88+.18);
	ALPHA=.46*(1.-smoothstep(.954,1.,l))*(1.-smoothstep(1.44,3.05,clock))*smoothstep(.71,.93,l);
}
