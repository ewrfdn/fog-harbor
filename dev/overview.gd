extends SceneTree
## Orthographic survey in engine metres. Display bounds match the tactical maps.
const RES:=10
var out:=""
var stage:SubViewport
var town
var camera:Camera3D
func _initialize():
	out=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("render")

func create_view():
	stage=SubViewport.new()
	stage.size=Vector2i(133*RES,int(151.5*RES))
	stage.own_world_3d=true
	stage.msaa_3d=Viewport.MSAA_2X
	stage.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	town=load("res://scenes/Harbour.tscn").instantiate()
	stage.add_child(town)
	town.preview=true
	town.set_process(false)
	town.follow(Vector3.ZERO)
	town.set_backdrop(false)
	var env=town.get_node("WorldEnvironment").environment
	env.fog_enabled=false
	env.volumetric_fog_enabled=false
	env.ssr_enabled=false
	env.ssao_enabled=true
	env.ambient_light_energy=.59
	env.tonemap_exposure=1.24
	env.adjustment_saturation=1.03
	var moon=town.get_node("Moon")
	moon.directional_shadow_max_distance=225.
	moon.shadow_blur=1.08
	moon.light_energy=.7
	for i in town.sources.size():
		var lamp:OmniLight3D=town.lamps.get(i)
		if lamp==null:
			lamp=OmniLight3D.new()
			town.add_child(lamp)
		var item=town.sources[i]
		lamp.position=item.p
		lamp.light_color=item.color
		lamp.omni_range=item.r
		lamp.omni_attenuation=1.02
		lamp.light_energy=item.power*(1.6 if item.kind in ["fire","blue","red","headlamp"] else 3.03)
		lamp.light_specular=.21
		lamp.shadow_enabled=false
	camera=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_WIDTH
	camera.far=226.
	camera.near=1.
	camera.rotation.x=-PI/2
	stage.add_child(camera)
	camera.current=true

func collect(at:Vector3,width:float):
	camera.position=at
	camera.size=width
	for f in 5:await process_frame
	await RenderingServer.frame_post_draw
	var image=stage.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image

func render():
	create_view()
	for roof in town.roofs.values():roof.visible=false
	for crown in town.crowns.values():crown.visible=false
	var city=Image.create(399*RES,303*RES,false,Image.FORMAT_RGB8)
	for j in 2:
		for i in 3:
			var img=await collect(Vector3(133*(i-1),104,151.5*(j-.5)),133.)
			city.blit_rect(img,Rect2i(Vector2i.ZERO,img.get_size()),Vector2i(i,j)*stage.size)
			print("tile",i,j," ",img.get_size())
	city.save_jpg(out+"overhead.jpg",.96)
	if "publish" in OS.get_cmdline_user_args():
		city.resize(1596,1212,Image.INTERPOLATE_LANCZOS)
		city.save_jpg(ProjectSettings.globalize_path("res://assets/tactical/Centre.jpg"),.88)
	city.resize(1197,909,Image.INTERPOLATE_LANCZOS)
	city.save_jpg(out+"overhead_small.jpg",.92)
	stage.size=Vector2i(1666,1426)
	var quay=await collect(Vector3(128,104,211),55.54)
	quay.save_jpg(out+"quayside.jpg",.955)
	if "publish" in OS.get_cmdline_user_args():
		quay.resize(1111,951,Image.INTERPOLATE_LANCZOS)
		quay.save_jpg(ProjectSettings.globalize_path("res://assets/tactical/Deck.jpg"),.87)
	quay.resize(833,713,Image.INTERPOLATE_LANCZOS)
	quay.save_jpg(out+"quayside_small.jpg",.92)
	quit()
