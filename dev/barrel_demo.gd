extends SceneTree
## Capture at 60 Hz with --fixed-fps 60. The same single rifle shot can be
## replayed against an older PCK. No overrides to fuses, damage or VFX.
var game
var directory:=ProjectSettings.globalize_path("res://../dev/tmp/barrel/")

func _initialize():
	root.set_meta("temporary_preferences",true)
	DirAccess.make_dir_recursive_absolute(directory)
	call_deferred("run")

func active_blasts() -> Array:
	var blasts:=[]
	for child in game.vfx.get_children():
		if child.get_script() and child.get_script().resource_path.ends_with("/barrel_blast.gd"):
			blasts.append(child)
	return blasts

func run():
	seed(71)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	game.start_run()
	game._next_spawn=999.
	game.ui.hide()
	var hero=game.player
	hero.auto_fire=false
	var first=game.caches[0]
	var second=game.caches[1]
	for enemy in game.zombies.get_children():enemy.queue_free()
	hero.position=hero.position.move_toward(first.position,1.18)
	hero.aim=hero.position.direction_to(first.position)
	hero.reset_physics_interpolation()
	game._cam_target=hero.position+hero.aim*.76
	game.zoom=.93
	if "low" in OS.get_cmdline_user_args():game.set_quality(false)
	for offset in [Vector3(-2.9,0,1.6),Vector3(2.7,0,4.),Vector3(-.6,0,3.7),Vector3(-3.8,0,-1.3)]:
		game._spawn("walker",first.position+offset)
	var check_fx:=ResourceLoader.exists("res://scripts/barrel_blast.gd")
	var visual_ok:=true
	for n in 255:
		await process_frame
		if paused and game.ui.screen=="pause":game.pause("play")
		hero.sight=game.camera.unproject_position(first.position+Vector3.UP*1.2)
		if n==78:
			hero.aim=hero.position.direction_to(first.position)
			hero._fire_weapon()
		await RenderingServer.frame_post_draw
		if n==106 and check_fx:
			var bursts:=active_blasts()
			visual_ok=bursts.size()==2
			for burst in bursts:
				visual_ok=visual_ok and burst._clouds.visible_instance_count>=8 and burst._lights.visible_instance_count>8
			if visual_ok and "pause" in OS.get_cmdline_user_args():
				var age:float=bursts[0]._age
				var energy:float=bursts[0]._lamp.light_energy
				game.pause("pause")
				for j in 18:await process_frame
				visual_ok=age==bursts[0]._age and energy==bursts[0]._lamp.light_energy
				print("Frozen light and particles during pause: ",visual_ok)
				game.pause("play")
		if n in [75,90,93,97,101,106,114,121,132,148,164,196,243]:
			print("Frame ",n," spent=",first.spent,"/",second.spent," kills=",game.kills)
			if Engine.get_write_movie_path().is_empty():
				root.get_texture().get_image().save_jpg(directory+"shot%03d.jpg"%n,.98)
	var good:bool=first.spent and second.spent and hero.hp==100. and game.kills>=2
	if check_fx:
		good=good and visual_ok and active_blasts().is_empty()
		good=good and not is_instance_valid(first.lamp) and not is_instance_valid(second.lamp)
		print("Blast layers rendered and released: ",good)
	print("Chain capture complete: ",good)
	var desk=root.get_node("AudioDesk")
	desk.set_process(false)
	for voice in desk.get_children():
		if voice is AudioStreamPlayer:voice.stop()
	for j in 6:await process_frame
	quit(0 if good else 1)
