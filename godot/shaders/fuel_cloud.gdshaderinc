// Shared by Godot and the WebGL / WebGPU street pass. The age comes from
// the simulation so a paused blast keeps its exact silhouette.
float fuel_noise(vec2 p) {
	vec2 i=floor(p);
	vec2 s=fract(p);
	s=s*s*(vec2(3.)-2.*s);
	vec4 k=vec4(i.x)+vec4(0.,1.,0.,1.)+(vec4(i.y)+vec4(0.,0.,1.,1.))*157.;
	vec4 h=fract(k*.1031);
	h=h*(h+vec4(33.33));
	h=fract(2.*h*h);
	return mix(mix(h.x,h.y,s.x),mix(h.z,h.w,s.x),s.y);
}

// Rotate successive octaves to break up the lattice at the edge of a plume.
vec2 fuel_octave(vec2 p) {
	return vec2(1.71*p.x-1.24*p.y,1.24*p.x+1.71*p.y)+vec2(3.12,5.36);
}

vec4 fuel_cloud(vec2 uv,float role,float age,float seed) {
	vec2 q=uv*2.;
	float r=length(q);
	if(r>1.){return vec4(0.);}
	vec2 offset=vec2(seed*31.3,seed*13.71);
	if(role>8.5){
		// Glowing drops of fuel on a charred patch under the ruptured drum.
		vec2 ground=q*5.+offset;
		float pools=fuel_noise(ground)+.42*fuel_noise(fuel_octave(ground)*1.93);
		float rim=r+.42*(pools-.72);
		float charred=(1.-smoothstep(.38,.94,rim))*smoothstep(.06,.33,age)*(1.-smoothstep(1.2,2.35,age));
		float live=smoothstep(.86,1.21,pools+.094*sin(age*16.+q.x*7.));
		live=live*(1.-smoothstep(.48,1.61,age))*(1.-smoothstep(.48,.92,r));
		return vec4(vec3(.009,.008,.008)+vec3(4.2,.43,.018)*live,.71*charred+.27*live);
	}
	if(role>7.5){
		// A thin compression edge outruns the dirty wake. Both lie on the street.
		if(r<.39){return vec4(0.);}
		vec2 ray=q/r;
		float drift=fuel_noise(ray*5.+offset);
		float spray=fuel_noise(q*19.+offset-ray*age*7.);
		float front=.831+.026*(drift-.5)+.016*(spray-.5);
		float d=r-front;
		float lip=exp(-abs(d)*97.)*(.19+1.26*spray)*(.4+.81*drift);
		float wake=exp(-abs(d+.057)*13.)*(.26+drift)*(.23+spray);
		float opacity=(1.-smoothstep(.075,.50,age))*(1.-smoothstep(.88,1.,r));
		vec3 color=mix(vec3(1.7,.43,.09),vec3(.36,.24,.16),smoothstep(.05,.35,age));
		color=color+vec3(2.5,1.18,.45)*lip;
		return vec4(color,opacity*clamp(lip*.83+wake*.49,0.,.96));
	}

	// Transport the hot pockets up the face of each billow, rolling them
	// towards its rim. The very same field cools and breaks up into soot.
	float core=1.-smoothstep(6.,7.,role);
	float rise=age*.49+.38*(1.-exp(-4.7*age));
	vec2 p=q*(3.87-.83*rise)+offset-vec2(.39,2.34)*rise;
	vec2 curl=vec2(fuel_noise(p*.81),fuel_noise(p*.81+vec2(13.7,5.1)))-vec2(.5);
	p=p+curl*1.46+q*(r*r*1.7);
	float broad=fuel_noise(p);
	p=fuel_octave(p)+vec2(.37,-.85)*age;
	float middle=fuel_noise(p);
	p=fuel_octave(p);
	float fine=fuel_noise(p);
	float detail=fuel_noise(fuel_octave(p));
	float turbulence=dot(vec4(broad,middle,fine,detail),vec4(.51,.267,.146,.077))-.5;
	float edge=r+1.09*turbulence+.22*curl.x;
	float cooling=smoothstep(.11,1.,age*(1.24-seed*.35));
	float veil=smoothstep(.28,1.16,age);
	float alpha=(1.-smoothstep(.53-.20*veil,.88,edge))*(1.-smoothstep(.84,1.,r));
	alpha=alpha*(1.-smoothstep(.43+seed*.29,2.35,age))*(.98-.72*veil);
	alpha=alpha*(1.-core*smoothstep(.42,1.,age));
	float temp=.74+.096*core-.47*r-.16*q.y-.84*cooling;
	temp=temp+1.53*turbulence+.39*curl.y+.28*(fine-.5)+.21*exp(-age*12.);
	float scatter=clamp(.57+1.87*turbulence+.34*q.y,0.,1.);
	vec3 soot=mix(vec3(.009,.008,.011),vec3(.125,.101,.096),scatter*scatter);
	soot=soot+vec3(.33,.054,.008)*(1.-cooling)*smoothstep(.41,.92,r);
	vec3 flame=mix(soot,vec3(.68,.043,.006),smoothstep(.04,.36,temp));
	flame=mix(flame,vec3(3.13,.239,.01),smoothstep(.33,.60,temp));
	flame=mix(flame,vec3(4.92,1.15,.051),smoothstep(.58,.85,temp));
	flame=mix(flame,vec3(7.1,4.3,1.34),smoothstep(.84,1.19,temp));
	return vec4(flame,alpha);
}
