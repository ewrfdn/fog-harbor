// Additive radiance. Local +Y runs along each piece of incandescent debris.
vec3 fuel_light(vec2 uv,float role,float age,float seed) {
	if(role>8.5){
		float d=length(uv);
		float ember=exp(-d*13.)+.13*exp(-d*5.);
		return vec3(8.6,1.02+.64*seed,.061)*ember*(1.-smoothstep(.27,.50,d));
	}
	if(role<6.){
		float r=length(uv)*2.;
		vec2 axis=uv/max(.001,length(uv));
		float jets=pow(abs(sin(axis.x*7.+axis.y*5.+seed*21.)),19.);
		float flash=exp(-r*7.3);
		float flare=exp(-abs(uv.y)*94.-abs(uv.x)*7.5);
		return (vec3(8.2,4.1,1.65)*flash+vec3(2.9,1.23,.25)*(flare+jets*exp(-r*3.8)))
			*(1.-smoothstep(.67,1.,r))*smoothstep(-.15,-.05,uv.y);
	}
	float x=abs(uv.x);
	float head=exp(-abs(uv.y-.36)*22.-x*10.);
	float tail=smoothstep(-.5,.37,uv.y)*(1.-smoothstep(.35,.45,uv.y));
	float hot=exp(-x*27.)*tail;
	float halo=exp(-x*6.5)*tail;
	vec3 gold=mix(vec3(6.8,2.08,.27),vec3(3.1,.39,.032),smoothstep(.03,.58,age));
	return (vec3(9.6,4.58,1.05)*head+gold*(hot+.25*halo))*(1.-smoothstep(.35,.5,x));
}
