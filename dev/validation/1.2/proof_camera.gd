extends SceneTree
## Open the shipping airlift and hold simulation time fixed for both viewpoints.
var game
var folder:=""
var errors:=0
func _initialize():
	root.set_meta("temporary_preferences",true)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("folder="):folder=a.trim_prefix("folder=")
	DirAccess.make_dir_recursive_absolute(folder)
	AudioServer.set_bus_mute(0,true)
	call_deferred("shoot")
func photo(t:float,key:String):
	var rig=game.film
	var cam=game.camera
	if key!="main":
		rig.horizon.set_shader_parameter("detonation",(Vector3(0.,67.,0.)-cam.global_position).normalized())
		rig._incoming(t)
	for i in 9:await RenderingServer.frame_post_draw
	var name_:=folder+"/air-%04d-%s.jpg"%[roundi(t*100),key]
	var obj=rig.heli
	print(name_," lens ",cam.position," heli ",obj.position," pitch/yaw/roll ",obj.rotation_degrees)
	errors+=int(root.get_texture().get_image().save_jpg(name_,.959)!=OK)
func shoot():
	seed(1985)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	for i in 10:await process_frame
	game.start_run()
	game.found=6
	game.phase=game.Phase.RETURN
	game.begin_hold()
	game.finish(true)
	game.set_process(false)
	game.ui.visible=false
	var rig=game.film
	var cam=game.camera
	for t in [8.35,17.76,21.16,24.60]:
		game.film_time=t
		rig.frame_at(t)
		var pos:Transform3D=rig.heli.global_transform
		await photo(t,"main")
		var h:Vector3=rig.heli.position
		if t<9.:
			cam.position=h+Vector3(7.45,2.38,-8.1)
			cam.look_at(h+Vector3(.57,1.6,.22))
			cam.fov=34.
		elif t<19.:
			cam.position=h+Vector3(-20.,8.7,12.)
			cam.look_at(h+Vector3(0.,2.46,-2.))
			cam.fov=36.5
		elif t<22.:
			cam.position=h+Vector3(9.1,6.93,15.)
			cam.look_at(h+Vector3(-.75,2.93,-1.27))
			cam.fov=39.5
		else:
			cam.position=h+Vector3(7.8,7.15,9.2)
			cam.look_at(h+Vector3(-.36,1.55,-1.2))
			cam.fov=42.
		await photo(t,"side")
		errors+=int(not rig.heli.global_transform.is_equal_approx(pos))
		if t<9.:
			cam.position=h+Vector3(5.8,3.41,7.26)
			cam.look_at(h+Vector3(.86,1.66,.34))
			cam.fov=41.
		elif t<19.:
			cam.position=h+Vector3(9.7,2.5,24.66)
			cam.look_at(h+Vector3(-4.12,4.27,-1.06))
			cam.fov=37.
		else:
			cam.position=h+Vector3(.97,1.09,11.6)
			cam.look_at(h+Vector3(-.46,1.69,-.69))
			cam.fov=36.
		await photo(t,"alt")
		errors+=int(not rig.heli.global_transform.is_equal_approx(pos))
	game.queue_free()
	await process_frame
	root.get_node("AudioDesk").queue_free()
	for i in 8:await process_frame
	print("PAIRS 4, failures ",errors)
	quit(errors)
