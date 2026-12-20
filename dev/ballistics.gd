extends SceneTree
## Standstill at the same crossing in both builds. Identical sight, frame cadence and seed.
var game
var dir:String
var tag:="after"
var snaps:=true
var clear_capture:=false
func _initialize():
	root.set_meta("temporary_preferences",true)
	dir=ProjectSettings.globalize_path("res://../dev/tmp/")
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("tag="):tag=arg.trim_prefix("tag=")
		if arg=="film":snaps=false
		if arg=="compare":clear_capture=true
	call_deferred("run")

func run():
	seed(7711)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	game.start_run()
	var p=game.player
	game._next_spawn=99999
	p.auto_fire=false
	p.position=Vector3(0,0,0)
	p.sight=Vector2(1160,570)
	game._cam_target=p.position
	game.ui.msg_timer=0
	if clear_capture:game.ui.hide()
	for z in game.zombies.get_children():z.queue_free()
	for _n in 33:await process_frame
	for weapon in ["rifle","shotgun","gatling"]:
		if weapon!="rifle":p.apply_upgrade(weapon+"_30s")
		p.shot_delay=0.
		p.auto_fire=true
		for n in (15 if snaps else 165):
			await process_frame
			if snaps and n in [0,1,2,3,4,5,6,9,12,14]:
				root.get_texture().get_image().save_jpg(dir+tag+"-"+weapon+"%02d.jpg"%n,.97)
		p.auto_fire=false
		for _n in (1 if snaps else 28):await process_frame
	print("Ballistics sweep ",tag," complete.")
	quit()
