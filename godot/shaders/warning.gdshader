shader_type spatial;
render_mode blend_add, cull_disabled, unshaded, depth_draw_never, shadows_disabled;
void fragment(){
	ALBEDO=COLOR.rgb*(2.02+.39*sin(TIME*13.));
	ALPHA=.81;
}
