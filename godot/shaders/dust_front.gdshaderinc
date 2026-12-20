// A single ground contact in world metres, shared by the rubble and the
// participating medium. Positive values are BEHIND the dense lip of dust.
// The high-altitude pressure pulse is separate and never moves a facade.
const float DUST_SPEED=62.;
const float DUST_DRAG=2.35;
const float DUST_END=5.8;
float dust_radius(float t){
	float a=clamp(t,0.,DUST_END);
	return a*(DUST_SPEED-DUST_DRAG*a);
}
float dust_distance(vec2 at){
	float s=length(at);
	// Resistance along the waterline and different channel widths between blocks.
	float lee=max(at.y-151.,0.)*2.32+max(abs(at.x)-225.,0.)*.67;
	float edge=(3.2*sin(at.x*.059+at.y*.047)+1.92*sin(at.y*.127-at.x*.096)+1.44*cos(at.x*.206+at.y*.082))
			*smoothstep(4.,34.,s);
	return s+lee+edge;
}
float inside_dust(vec2 at, float t){
	return dust_radius(t)-dust_distance(at);
}
// Stable inverse of dust_radius. A shard outside the actual smoke footprint
// must never launch, even if the camera lingers after the front stalls.
float dust_arrival(vec2 at){
	float d=dust_distance(at);
	if(d>dust_radius(DUST_END))return 100000.;
	return 2.*d/(DUST_SPEED+sqrt(max(.01,DUST_SPEED*DUST_SPEED-4.*DUST_DRAG*d)));
}
// Sign letters and their supporting wall need exactly the same deformation.
// Use the original foundation coordinate throughout, including for the lean.
float dust_parcel(vec2 at){
	return fract(sin(dot(floor(at/6.5),vec2(21.71,51.49)))*751.51);
}
float collapse_amount(float behind,float parcel){
	return smoothstep(1.4+1.7*parcel,17.5+11.*parcel,behind);
}
vec3 wall_shift(vec3 at,float damage,float parcel){
	float height=max(0.,at.y-.12);
	vec3 shift=vec3(0.);
	shift.y=-height*damage*(.75+.18*parcel);
	shift.xz=at.xz/max(1.,length(at.xz))*smoothstep(.0,.53,damage)*min(height,14.)*(.085+.19*parcel);
	return shift;
}
