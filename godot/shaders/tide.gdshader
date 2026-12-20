shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D wind_sea : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float skyline=-1.;
uniform float film_time=-1.;
uniform vec3 launch=vec3(109.,181.5,0.);
uniform vec3 wash=vec3(0.,-20.,0.);
varying vec3 water_point;
varying vec4 surf;
varying float ocean;
varying float wave_height;
const float TAU_W=6.283185307;
// Deep-water dispersion. Accumulate exact partial derivatives of each
// trochoid along with the choppy horizontal displacement for crest foam.
void train(vec2 p,vec2 wind,float wavelength,float amplitude,float chop,float t,
		inout vec3 shift,inout vec3 dx,inout vec3 dz) {
	float k=TAU_W/wavelength;
	float theta=k*dot(p,wind)-sqrt(9.81*k)*t;
	float a=sin(theta), b=cos(theta);
	shift+=amplitude*vec3(chop*wind.x*b,a,chop*wind.y*b);
	vec3 grad=amplitude*k*vec3(-chop*wind.x*a,b,-chop*wind.y*a);
	dx+=grad*wind.x;
	dz+=grad*wind.y;
}
float sdBox(vec2 p,vec2 b){
	vec2 x=abs(p)-b;
	return length(max(x,vec2(0.)))+min(max(x.x,x.y),0.);
}
float frontRadius(float t) {
	return max(0.,237.*t-9.*t*t);
}
void vertex(){
	water_point=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	vec2 p=water_point.xz;
	ocean=(water_point.y<-.53&&p.y>146.)?1.:0.;
	float t=film_time<0.?TIME:film_time;
	float curl=0.;
	vec3 q=vec3(0.);
	vec3 dx=vec3(1.,0.,0.),dz=vec3(0.,0.,1.);
	float edge=0.;
	float shockFoam=0.;
	float flying_spray=0.;
	if(ocean>.5){
		vec2 deck=p-vec2(128.,211.);
		float d=sdBox(deck,vec2(28.,24.));
		d=min(d,sdBox(deck,vec2(4.44,34.6)));
		d=min(d,sdBox(deck,vec2(42.,3.47)));
		if(p.x>97.&&p.x<165.)d=min(d,sdBox(p-vec2(128.,164.6),vec2(4.21,14.3)));
		d=min(d,p.y-152.);
		float pier=sdBox(p-vec2(-9.,261.),vec2(188.,4.));
		float harbourDistance=min(d,pier);
		float open=smoothstep(180.,292.,p.y);
		float offshore=smoothstep(265.,324.,p.y);
		// Swell packets arrive at different angles. Keep full resolution in
		// the low pass, but suppress sub-grid frequencies in the distance.
		float detail=(1.-smoothstep(374.,530.,p.y))*smoothstep(-121.,75.,p.x)*(1.-smoothstep(175.,290.,p.x));
		float envelope=mix(.49,1.15,open)*(.84+.111*cos(p.x*.073+p.y*.033+t*.26));
		float guard=mix(.10,1.,smoothstep(.2,6.6,harbourDistance));
		float A=guard*envelope;
		train(p,vec2(-.181,-.9835),67.4,1.48*offshore,.65,t+2.46,q,dx,dz);
		train(p,vec2(.302,-.953),38.5,1.58*A,.71,t,q,dx,dz);
		train(p,vec2(-.541,-.841),21.6,.99*A,.69,t+1.1,q,dx,dz);
		train(p,vec2(.192,-.981),12.7,.532*A,.84,t+.16,q,dx,dz);
		train(p,vec2(.812,-.584),8.81,.287*A,.81,t,q,dx,dz);
		train(p,vec2(-.73,-.684),5.32,.178*A*detail,.69,t+2.3,q,dx,dz);
		train(p,vec2(-.15,.989),3.27,.102*A*detail,.44,t+.4,q,dx,dz);
		// The horizontal Jacobian measures the area actually squeezed at a
		// crest. High, unbroken swells should transmit light, not turn white.
		curl=1.-(dx.x*dz.z-dx.z*dz.x);
		edge=(1.-smoothstep(.08,2.46,abs(harbourDistance)))*(.57+.37*sin(t*2.2+p.x*.52+p.y*.96));
		q.y+=edge*.436*guard;
		if(skyline>0.){
			float delta=frontRadius(skyline)-length(p);
			vec2 n=normalize(p);
			float impact=smoothstep(-5.,2.,delta)*exp(-max(.0,delta)*.027);
			float train_height=3.37*cos(delta*.381)+.77*cos(delta*.913);
			q.y+=impact*guard*train_height;
			q.xz+=impact*guard*n*.88;
			float dY=impact*guard*(1.28*sin(delta*.381)+.703*sin(delta*.913));
			dx.y+=dY*n.x;
			dz.y+=dY*n.y;
			shockFoam=impact*(.28+.72*smoothstep(-1.,2.7,train_height));
		}
		if(wash.y>0.) {
			float radius=length(p-wash.xz);
			float down=(1.-smoothstep(7.,39.,wash.y))*(1.-smoothstep(6.,20.,radius));
			float phase=radius*2.8-t*10.1;
			q.y+=(sin(phase)*.18-.23)*down*guard;
			vec2 gradient=(p-wash.xz)/max(radius,.1)*cos(phase)*.504*down*guard;
			dx.y+=gradient.x;
			dz.y+=gradient.y;
			flying_spray=down*smoothstep(1.3,5.2,radius)*(.64+.36*sin(phase));
		}
		water_point+=q;
		VERTEX+=inverse(mat3(MODEL_MATRIX))*q;
		NORMAL=normalize(inverse(mat3(MODEL_MATRIX))*cross(dz,dx));
	}
	surf=vec4(curl,edge,shockFoam,flying_spray);
	wave_height=q.y;
}
void fragment(){
	vec3 p=water_point;
	float t=film_time<0.?TIME:film_time;
	vec3 v=normalize(CAMERA_POSITION_WORLD-p);
	vec3 face=normalize(mat3(INV_VIEW_MATRIX)*NORMAL);
	// Each band has its own wind direction. Short ripples travel more slowly
	// and dissolve via mipmaps at grazing angles.
	mat2 wind=mat2(vec2(.955,.296),vec2(-.296,.955));
	mat2 crosswind=mat2(vec2(.779,-.627),vec2(.627,.779));
	vec2 uv=wind*p.xz;
	vec3 long_rip=texture(wind_sea,uv/43.+vec2(.007,.048)*t).rgb;
	vec3 short_rip=texture(wind_sea,(crosswind*p.xz)/17.+vec2(-.016,.076)*t).rgb;
	vec3 grain=texture(wind_sea,(uv+.19*long_rip.rg)/6.+vec2(.017,.123)*t).rgb;
	vec2 slope=transpose(wind)*((long_rip.rg-.5)*vec2(.46,.71)+(grain.rg-.5)*vec2(.26,.38));
	slope+=transpose(crosswind)*((short_rip.rg-.5)*vec2(.39,.54));
	vec3 n=normalize(face+vec3(slope.x,0.,slope.y));
	NORMAL=normalize(mat3(VIEW_MATRIX)*n);
	vec3 r=reflect(-v,n);
	float fresnel=pow(1.-clamp(dot(n,v),0.,1.),4.);
	// White water breaks in patches on the steepest ridges. Longer streaks
	// are carried shoreward with the crest and fade down its rear slope.
	vec2 drift=uv*vec2(.031,.062)+vec2(.007,.208)*t;
	float bands=texture(wind_sea,drift+.038*short_rip.rg).b;
	float lace=texture(wind_sea,drift*2.62+.064*long_rip.rg-vec2(.02,.28)*t).b;
	float holes=bands*.5+lace*.32+grain.b*.18;
	float breaking=surf.x+.039*wave_height+.33*(bands-.4)+.14*(short_rip.b-.4);
	float cap=smoothstep(.345,.64,breaking);
	float crest=smoothstep(.19,.48,breaking);
	float foam=cap*(.135+1.09*smoothstep(.24,.56,holes));
	foam+=crest*smoothstep(.49,.76,holes)*.66;
	foam+=(surf.y+1.42*surf.z+1.2*surf.w)*(.18+1.11*holes);
	float height=smoothstep(-1.77,1.86,wave_height);
	float open_sky=smoothstep(-.06,.13,r.y);
	float lit=smoothstep(-.19,.76,dot(face,normalize(vec3(-.53,.45,-.67))));
	float firelight=smoothstep(.0,.42,skyline);
	float burn=1.-.64*smoothstep(1.8,7.,skyline);
	vec3 sea=mix(vec3(.001,.006,.014),vec3(.006,.048,.069),height*(.42+.58*lit));
	// The moon lights the thin lip from behind. Mask the horizon below the
	// normal and keep some of the deep turquoise visible through the sky.
	float lip=smoothstep(.06,.47,surf.x)*height*(.37+.63*smoothstep(-.13,.45,face.z));
	vec3 bloom=vec3(.008,.086,.108)*lip*(1.-.64*firelight);
	vec3 sky=mix(vec3(.135,.241,.35),vec3(.014,.042,.087),smoothstep(.0,.58,r.y));
	sky=mix(sky,vec3(.235,.101,.092)*burn,firelight*.78);
	float moon=max(0.,dot(r,normalize(vec3(-.58,.378,-.7))));
	vec3 silver=vec3(.31,.59,.92)*(.27*pow(moon,31.)+.91*pow(moon,186.)+1.52*pow(moon,640.));
	bloom+=(sky*(.051+.66*fresnel)+silver*(.17+.83*fresnel)*(1.-.78*firelight))*open_sky;
	if(ocean>.5){
		vec2 hull=p.xz-launch.xy;
		float side=abs(hull.y);
		float ahead=hull.x+.34*(bands-.37);
		float edge=(1.-smoothstep(.18,1.4,abs(side-3.39)))*(1.-smoothstep(8.4,13.5,abs(ahead)));
		float wave=1.-smoothstep(.29,1.4,abs(side-(3.45+max(ahead,0.)*.19)));
		foam+=(.49*edge+wave*abs(launch.z)*smoothstep(5.,15.,ahead)*(1.-smoothstep(12.,32.,ahead)))*(.27+holes);
		bloom+=vec3(.28,.17,.053)*(.09+.79*holes)*exp(-.13*side-abs(ahead+3.56)*.86);
		// Port floodlights and warning lamps break into short reflections.
		for(int j=0;j<4;j++){
			vec3 l=vec3(111.,5.46,232.);
			if(j==1)l=vec3(145.,5.46,232.);
			if(j==2)l=vec3(110.,1.74,217.);
			if(j==3)l=vec3(128.,3.5,229.);
			vec3 direction=normalize(l-p);
			float shine=pow(max(.0,dot(direction,r)),276.);
			float cut=clamp(1.-distance(p,l)/147.,0.,1.);
			bloom+=(j>1?vec3(2.74,.622,.09):vec3(.85,1.43,1.98))*shine*cut*cut*(1.-firelight);
		}
	}
	vec3 foam_light=vec3(.56,.73,.79);
	if(skyline>=0.){
		// Sample the angular footprint of the fireball in world space. Its
		// vertical reflection stretches and fragments as each facet tips.
		float altitude=16.+152.*(1.-exp(-skyline*.42));
		vec3 fire=normalize(vec3(.0,altitude,.0)-p);
		float align=max(0.,dot(r,fire));
		float glint=pow(align,80.)+.29*pow(align,19.)+1.24*pow(align,413.);
		float scatter=exp(-8.*abs(r.x-fire.x)-3.*abs(r.y-fire.y));
		float flash=exp(-skyline*3.46);
		vec3 heat=mix(vec3(1.7,.386,.057),vec3(3.4,1.96,.72),flash);
		bloom+=heat*burn*open_sky*(.18*scatter+glint*(.35+.82*fresnel));
		foam_light=mix(foam_light,vec3(1.14,.52,.295),.63*lit*burn);
	}
	foam=clamp(foam*ocean,.0,1.);
	vec3 froth=foam_light*(.45+.73*holes);
	ALBEDO=mix(sea,froth,foam);
	EMISSION=bloom*(1.-.89*foam)+froth*foam*.19;
	ROUGHNESS=mix(.153+.078*grain.b,.59,foam);
	SPECULAR=mix(.37,.18,foam);
}
