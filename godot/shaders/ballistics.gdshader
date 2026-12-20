shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Shared Blender unit card. X is cross-bore distance and Z points downrange.
// The depth test remains on: a streetlight, sign, etc. can interrupt the trail.
instance uniform vec4 burst = vec4(0.0, 1.0, 0.0, 1.0); // age (s), power, variation, kind
varying vec2 uv_fire;
varying vec2 extent;
float key(float n) { return fract(sin(n * 73.147 + 47.61) * 2473.19); }
float noise1(float x) {
	float n = floor(x);
	return mix(key(n), key(n + 1.), smoothstep(0., 1., fract(x)));
}
void vertex() {
	uv_fire=VERTEX.xz;
	extent = vec2(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[2].xyz));
}
void fragment() {
	float age = max(0.,burst.x);
	float strength = burst.y;
	float s = uv_fire.y+.5;
	float seed=burst.z;
	float role=burst.w;
	vec3 col=vec3(0.);
	if (role<.5) {
		float x=uv_fire.x*extent.x;
		float d=s*extent.y;
		float k = smoothstep(0.,min(extent.y*.32,1.35),d+.16) * (1.-smoothstep(.92,1.,s));
		float line=(1.-smoothstep(.019,.041,age))*k;
		float kern=abs(x)/max(.31,k);
		float core=1.-smoothstep(.008,.036,kern);
		float halo=exp(-abs(x)*19.6)+.16*exp(-abs(x)*5.8);
		col=(vec3(6.03,2.94,1.19)*core+vec3(1.99,.276,.048)*halo)*line;
		// Broken, turbulent gas left behind after the first two hot frames.
		float gas=smoothstep(.015,.047,age)*(1.-smoothstep(.051,.16,age));
		float swirl=d*2.38+seed*31.-age*7.;
		float billow=(noise1(swirl)+.48*noise1(swirl*3.51))-.74;
		float drift=(age+.044)*(.78*billow+.66*s);
		float r=abs(x-drift)/(.026+age*.33+billow*.024);
		float ribbon=(.63+billow*.68)*exp(-1.7*r*r)+.26*exp(-.15*r*r);
		col+=mix(vec3(.48,.38,.30),vec3(.18,.17,.17),s)*gas*ribbon*k;
	} else if (role<1.5) {
		// Muzzle: yellow-white jet, orange skirt, thin off-axis ports.
		vec2 q=vec2(uv_fire.x,uv_fire.y-.025);
		float radius=length(q);
		float t=atan(q.y,q.x)+seed;
		float spokes=pow(abs(cos(t*3.+.14*sin(t*5.))),17.);
		float mask=1.-smoothstep(.19,.5,radius);
		float jet=length(vec2(q.x*1.84,q.y-.053));
		float taper=1.-smoothstep(.013,.083,age);
		col=(vec3(10.3,6.7,2.8)*exp(-jet*22.)+vec3(1.71,.43,.083)*exp(-radius*9.)
			+vec3(2.3,1.47,.61)*spokes*exp(-radius*11.)) * mask*taper;
	} else if(role<2.5) {
		vec2 q=uv_fire;
		float r=length(q);
		float t=atan(q.y,q.x)+seed;
		float flare=pow(abs(sin(t*4.+seed)),29.);
		col=(vec3(4.4,2.2,.49)*exp(-r*22.)+vec3(1.15,.28,.064)*(.29+flare)*exp(-r*7.))
			*(1.-smoothstep(.26,.49,r))*(1.-smoothstep(.006,.075,age));
	} else {
		// A compact travelling tip follows actual projectile motion.
		float d=length(vec2(uv_fire.x*6.2,uv_fire.y-.15));
		col=vec3(9.,4.9,1.71)*exp(-d*d*21.)+vec3(1.24,.31,.076)*exp(-4.5*d);
		col*=1.-smoothstep(.25,.49,abs(uv_fire.y));
	}
	ALBEDO=col*strength;
	ALPHA=1.;
}
