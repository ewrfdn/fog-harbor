extends SceneTree
## Capture exact, reproducible film cue points without pausing the renderer.
var game
var intro:=true
var fallout:=false
var roll:=false
var prefix:="a"
var directory:=""
var cue:=[]
func _initialize():
	root.set_meta("temporary_preferences",true)
	directory=ProjectSettings.globalize_path("res://../dev/tmp/")
	for opt in OS.get_cmdline_user_args():
		if opt=="ending":intro=false
		if opt=="fallout":
			intro=false
			fallout=true
		if opt=="record":roll=true
		if opt.begins_with("tag="):prefix=opt.get_slice("=",1)
		if opt.begins_with("cues="):
			for s in opt.get_slice("=",1).split(","):cue.append(float(s))
	call_deferred("perform")
func perform():
	seed(41742)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	game.clean_frame=true
	if intro:
		game.play_intro()
	elif fallout:
		game.start_run()
		game.time_left=.0001
		game._physics_process(1./60.)
	else:
		game.start_run()
		game.phase=game.Phase.RETURN
		game.found=6
		game.begin_hold()
		game.finish(true)
	if not is_instance_valid(game.film):
		print("MISSING sequence")
		quit(2)
		return
	if roll:
		print("FILM START ",Engine.get_process_frames(),"  ", game.film.RUN)
		while game.ui.screen=="cinema":
			await process_frame
		print("FILM END ",Engine.get_process_frames())
		for j in 3:await process_frame
		game.queue_free()
		await process_frame
		root.get_node("AudioDesk").queue_free()
		for j in 8:await process_frame
		quit()
		return
	game.set_process(false)
	if cue.is_empty():
		cue=[2.75,5.77,8.75,10.75,12.75,13.19,15.81,17.63,19.59,22.53,24.95,25.87,26.34,27.48,28.24,29.24,30.23] if intro else [0.44,2.4,4.6,5.9,7.2,8.4,9.3,10.4,12.5,14.7,16.3,18.7,19.12,19.5,20.4,21.25,22.7,24.6,25.99]
	for t in cue:
		game.film_time=t
		game.film.frame_at(t)
		for _j in 5:await RenderingServer.frame_post_draw
		var path:=directory+prefix+"%04d.jpg"%int(round(t*100.))
		root.get_texture().get_image().save_jpg(path,.956)
		print("shot ",path)
	game.skip_film()
	for i in 5:await process_frame
	quit()
