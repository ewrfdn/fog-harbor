shader_type spatial;
render_mode unshaded, blend_add, shadows_disabled, cull_disabled, depth_draw_never, fog_disabled;
uniform float travel=0.;
uniform sampler2D grit : repeat_enable,filter_linear_mipmap;
varying vec2 uv;
void vertex(){
	uv=VERTEX.xy;
	float f=1.-uv.x;
	vec3 track=vec3(-198.*f,1.4+188.*f-42.*f*f,-78.*f);
	vec3 tangent=normalize(vec3(198.,-188.+84.*f,78.));
	vec3 side=normalize(cross(tangent,normalize(CAMERA_POSITION_WORLD-track)));
	float behind=max(0.,travel-uv.x);
	vec3 wind=side*(sin(uv.x*51.)+.52*cos(uv.x*81.)+.18*sin(uv.x*199.))*behind*3.;
	VERTEX=track+side*uv.y*(31.+17.*behind)+wind;
}
void fragment(){
	float gap=travel-uv.x;
	float span=clamp(gap,0.,1.);
	float smoke=texture(grit,uv*vec2(5.41,.63)-vec2(0.,travel*.231)).r;
	float grain=texture(grit,uv*vec2(17.,2.51)+vec2(0.,travel*.041)).r;
	float r=abs(uv.y+(smoke-.26)*(.07+.61*span));
	float flame=exp(-54.*r)*exp(-span*10.)*smoothstep(-.009,.004,gap);
	float heat=exp(-22.*abs(uv.y))*exp(-span*6.1)*smoothstep(-.015,.007,gap);
	float star=length(vec2(uv.y,gap*7.13));
	vec3 burn=vec3(8.5,4.,1.2)*flame+vec3(3.5,.48,.07)*heat;
	burn+=vec3(3.71,.81,.151)*exp(-star*9.);
	float turbulent=clamp(smoke*2.76+grain*1.78-.41,0.,1.);
	float gas=(1.-smoothstep(.006,.114+span*.267,r))*turbulent*smoothstep(.006,.11,gap);
	vec3 ash=mix(vec3(.28,.27,.24),vec3(.87,.31,.105),exp(-span*5.2))*gas;
	ALBEDO=burn+ash;
	ALPHA=(1.-smoothstep(.42,1.13,gap))*smoothstep(0.,.024,uv.x)*(1.-smoothstep(1.,1.54,travel));
}
