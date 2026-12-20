extends SceneTree
# Isolated end-camera review, separate from the unmodified playthrough in playtest.gd.
var game
var out:=""

func _initialize():
	root.set_meta("temporary_preferences",true)
	out=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("run")

func stage(label:String):
	for f in 26:await process_frame
	root.get_texture().get_image().save_jpg(out+"harbor_"+label+".jpg",.95)
	print(label," ",game.camera.position," draws ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))

func run():
	seed(241421)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	await stage("night")
	game.start_run()
	game.found=6
	game.phase=game.Phase.RETURN
	game.begin_hold()
	game.time_left=15.
	game.ui.hide()
	game.player.position=Vector3(116,0,190)
	game._cam_target=game.player.position
	await stage("boarding")
	game.finish(true)
	for sec in [0,5,22,64,240]:
		game._sail=float(sec)
		await stage("sail_"+str(sec))
	quit()
