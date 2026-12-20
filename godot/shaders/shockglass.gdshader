shader_type canvas_item;
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture,filter_linear,repeat_disable;
uniform float hit=0.;
uniform vec2 centre=vec2(.43,.63);
void fragment(){
	vec2 p=SCREEN_UV-centre;
	vec2 scale=vec2(SCREEN_PIXEL_SIZE.y/SCREEN_PIXEL_SIZE.x,1.);
	float d=length(p*scale);
	float rise=smoothstep(-.13,.01,hit);
	float ring=exp(-abs(d-.2-hit*6.7)*17.)*rise;
	float jolt=rise*exp(-max(.0,hit)*6.);
	vec2 axis=p*(.047*ring+.024*jolt*sin(hit*57.));
	vec2 from=SCREEN_UV-axis;
	vec3 a=texture(screen,from+axis*.34).rgb;
	vec3 b=texture(screen,from-axis*.49).rgb;
	vec3 c=texture(screen,from).rgb;
	vec3 displaced=vec3(a.r,c.g,b.b);
	vec3 cloud=vec3(.69,.736,.761);
	COLOR=vec4(mix(displaced,cloud,ring*.22+jolt*.077),1.);
}
