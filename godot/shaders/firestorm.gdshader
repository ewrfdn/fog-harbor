shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_back, shadows_disabled, fog_disabled;
#include "res://shaders/dust_front.gdshaderinc"
uniform sampler3D texture3d : repeat_enable, filter_linear;
uniform sampler2D zbuffer : hint_depth_texture, repeat_disable, filter_nearest;
uniform float clock=0.;
uniform bool thrift=false;
varying vec3 wp;
void vertex() { wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; }

float noise3(vec3 p){
	return textureLod(texture3d,p*(1./64.),0.).r;
}
float sum3(vec3 p){
	float a=noise3(p);
	p=vec3(p.z*1.98,p.x*1.86,p.y*2.04)+vec3(6.12,5.51,7.56);
	a+=noise3(p)*.54;
	p=vec3(p.y*2.03,-p.x*2.17,p.z*2.01)+vec3(17.41,3.78,19.13);
	a+=noise3(p)*.263;
	p=p*2.04+vec3(8.48,9.81,-1.);
	a+=noise3(p)*.142;
	if(!thrift)a+=noise3(p*2.11)*.076;
	return a*.495;
}

float softmin(float x,float y,float fade) {
	float s=max(0.,fade-abs(x-y));
	return min(x,y)-s*s*.25/fade;
}
float shape(vec3 p,float rise,float size,float time){
	float r=length(p.xz);
	float vertical=p.y-rise;
	float swell=sin(clamp(p.y/rise,0.,1.)*3.14159);
	float cap=length(vec3(p.x,vertical*1.57,p.z))-size*.92;
	// The upper edge rolls back into an expanding toroidal shoulder.
	float roll=length(vec2((r-size*.64)*.93,(vertical+size*.142)*1.16))-size*.405;
	float column=max(abs(p.y-rise*.42)-rise*.52,r-size*(.394-.187*swell+.067*cos(p.y*.123+time*2.)));
	float lower=length(vec2(r-size*.31,(p.y-12.1)*1.28))-size*.27;
	float stem=softmin(column,lower,15.);
	float pulse=length(p-vec3(0.,24.,0.))-(size*(1.-smoothstep(.44,1.98,time))*.97);
	float tower=softmin(softmin(cap,roll,11.),stem,21.);
	return softmin(tower,pulse,16.);
}
vec3 ember(float v) {
	vec3 a=mix(vec3(.027,.021,.029),vec3(.26,.054,.016),smoothstep(.07,.36,v));
	a=mix(a,vec3(1.86,.22,.018),smoothstep(.33,.62,v));
	a=mix(a,vec3(6.,1.22,.062),smoothstep(.62,.87,v));
	return mix(a,vec3(8.6,5.42,1.45),smoothstep(.84,1.16,v));
}

void fragment(){
	vec3 ro=CAMERA_POSITION_WORLD;
	vec3 dir=normalize(wp-ro);
	float endDepth=texture(zbuffer,SCREEN_UV).x;
	vec4 screen=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,endDepth,1.);
	float endDist=length(screen.xyz/max(screen.w,1.e-6));
	vec3 invdir=mix(vec3(-1.),vec3(1.),greaterThanEqual(dir,vec3(0.)))/max(abs(dir),vec3(1.e-5));
	vec3 sa=(vec3(-313.,-.84,-251.)-ro)*invdir;
	vec3 sb=(vec3(313.,281.,251.)-ro)*invdir;
	vec3 nearv=min(sa,sb);
	vec3 farv=max(sa,sb);
	float first=max(0.,max(nearv.x,max(nearv.y,nearv.z)));
	float last=min(endDist,min(farv.x,min(farv.y,farv.z)));
	if(last<=first)discard;
	float time=max(.001,clock);
	float grow=1.-exp(-time*.68);
	float rise=12.+144.*(1.-exp(-time*.405));
	float size=6.2+88.*grow;
	float pulse=exp(-time*1.48);
	float fog=0.;
	float strength=0.;
	vec3 accum=vec3(0.);
	float through=1.;
	float width=1.26+grow*2.97;
	if(thrift)width*=1.52;
	float jitter=fract(52.982*fract(dot(floor(FRAGCOORD.xy),vec2(.06711056,.00583715))));
	float d=first+jitter*width;
	for(int i=0;i<96;i++) {
		if(d>last || through<.012)break;
		vec3 q=ro+dir*d;
		float r=length(q.xz);
		float column=shape(q,rise,size,time);
		float reach=inside_dust(q.xz,time);
		// A rounded cross section curls over the outermost street. The lip
		// touches ground at reach=0 and is a storey high before walls can fail.
		float edgeWidth=5.85+8.3*grow;
		float top=4.+14.*noise3(q*.053+vec3(2.33,-time*.23,time*.33));
		float apron=length(vec2(max(.0,edgeWidth-reach),max(.0,q.y-top*.46)*1.14))-edgeWidth;
		float form=softmin(column,apron,8.);
		float step_d=max(width,(form-22.)*.66);
		if(form<29.){
			vec3 a=q;
			a.xz+=vec2(-3.24,1.44)*time*(q.y*.005);
			a.y-=rise*.73;
			float roll=smoothstep(rise*.61,rise+.1,q.y);
			a.xz*=1.-roll*.041*time;
			a.y-=roll*15.*sin(r*.039-time*.63);
			float curtain=smoothstep(-4.,8.,column-apron);
			vec3 turbulent_point=q;
			turbulent_point.xz-=q.xz*(.58*min(dust_radius(time)*.55,65.)/max(1.,r))+vec2(-3.08,1.43)*time;
			turbulent_point.y-=time*5.1+6.2*noise3(vec3(q.xz*.087,time*.51));
			vec3 tex=mix(a*(.051-.019*grow),turbulent_point*.081,curtain);
			float pockets=sum3(tex);
			float rib=abs(2.*noise3(tex*2.79)-1.);
			float granular=noise3(tex*7.41);
			float turbulence=((pockets-.5)*1.73+.11*(rib-.47))*(13.+42.*grow);
			// Fine billows and rolling shadows over a continuous, opaque underlayer.
			float dust=clamp((turbulence*(.89+.29*smoothstep(.0,24.,reach))-apron)*.13+.18,0.,1.);
			dust=max(dust,smoothstep(.0,6.1,reach)*(1.-smoothstep(3.,11.,q.y))*.83);
			float dens=mix(clamp((turbulence-form)*.104+.22,0.,1.),dust,curtain);
			if(dens>.002){
				float opacity=1.-exp(-.257*step_d*dens);
				float caph=(q.y-rise)/size;
				float low=1.-smoothstep(.09,.36,q.y/rise);
				float root=exp(-r/max(8.,size*.51))*low;
				float boil=(1.-pockets)*1.01+.14*granular+.12*rib;
				float convection=smoothstep(.04,.69,caph);
				float ins=.29*root+.13*(1.-low)+.08*(1.-convection);
				float hot=boil+ins+.32*pulse-.148-.398*smoothstep(1.3,8.,time);
				hot-=.227*convection+.43*low*smoothstep(.72,1.83,r/size);
				hot+=.14*smoothstep(-.2,.29,caph)*smoothstep(.65,.93,r/size);
				hot+=.15*noise3(tex*.59+vec3(0.,time*.21,0.))+.13*max(0.,-form/size);
				vec3 tint=ember(hot);
				float veil=smoothstep(.423,.827,pockets+.133*granular);
				float rim=smoothstep(-.066,.64,q.y/29.);
				float eddies=noise3(tex*.66+vec3(.34,0.,.12));
				float backlit=clamp(.21+1.2*veil+.27*rim-.57*eddies,0.,1.);
				vec3 ash=mix(vec3(.008,.009,.013),vec3(.236,.137,.087),backlit);
				ash+=vec3(1.24,.269,.064)*pow(1.-veil,2.7)*smoothstep(.34,.91,eddies)*(.18+.82*rim);
				ash+=vec3(.56,.133,.027)*max(0.,1.-r/(size*1.7))*smoothstep(.28,.87,granular);
				tint=mix(tint,ash,curtain*.94);
				float gas=pow(max(.0,1.-dens),1.45);
				tint+=vec3(.181,.147,.119)*(.09+.68*convection+gas*.66)*(pockets*.59+.45);
				vec3 rimLight=vec3(.92,.174,.019)*gas*exp(-max(.0,form)*.079)*(1.-curtain*.79);
				accum+=(tint+rimLight)*opacity*through;
				through*=1.-opacity;
			}
			float scattering=exp(-max(.0,form)*.11)*(.019+.093*pulse)*(1.-.92*curtain);
			strength+=scattering*through*.66;
			fog+=scattering*through*.063;
		}
		d+=step_d;
	}
	float alpha=clamp(1.-through+fog,0.,1.);
	if(alpha<.001)discard;
	ALBEDO=(accum+vec3(.918,.136,.015)*strength)/max(.001,alpha);
	ALPHA=alpha;
}
