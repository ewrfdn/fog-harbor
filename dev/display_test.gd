extends SceneTree
## Exercise the real menu and display on a local GPU. Leave actual user:// settings untouched.
var game
var folder:=""
var checks:=0
var failures:=0
func _initialize():
	root.set_meta("temporary_preferences",true)
	folder=ProjectSettings.globalize_path("res://../dev/tmp/flow")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("folder="):folder=a.trim_prefix("folder=")
	DirAccess.make_dir_recursive_absolute(folder)
	call_deferred("go")
func check(ok:bool,label:String):
	checks+=1
	if not ok:
		print("FAIL ",label)
		failures+=1
func settle(n:=6):
	for i in n:await RenderingServer.frame_post_draw
func key(code:int):
	for down in [true,false]:
		var e:=InputEventKey.new()
		e.keycode=code
		e.pressed=down
		root.push_input(e,true)
func click(action:String,direction:=1):
	for b in game.ui.buttons:
		if b.action!=action:continue
		var r:Rect2=b.rect
		for down in [true,false]:
			var e:=InputEventMouseButton.new()
			e.position=Vector2(r.end.x-(332. if direction<0 else 36.),r.get_center().y)
			e.button_index=MOUSE_BUTTON_LEFT
			e.pressed=down
			root.push_input(e,true)
		return
	check(false,"missing button "+action)
func shot(label:String):
	await settle()
	var output:Vector2i=game.display_modes.selected()
	var actual:=Vector2(root.size)*root.scaling_3d_scale
	print(label," viewport ",root.size," 3D ",actual," choice ",output," in ",root.mode," at ",root.position," controls ",game.ui.buttons.size())
	if game.display_modes.fullscreen():
		check((actual-Vector2(output)).length()<1.6,"full screen render size "+label)
		check(absf(output.aspect()-root.size.aspect())<.003,"aspect")
	for b in game.ui.buttons:
		check(Rect2(Vector2(),game.ui.size).encloses(b.rect),"contained "+b.action)
	root.get_texture().get_image().save_jpg(folder+"/"+label+".jpg",.94)
func go():
	seed(42)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	await settle(12)
	print("desktop ",DisplayServer.screen_get_size(root.current_screen)," safe ",DisplayServer.screen_get_usable_rect(root.current_screen)," refresh ",DisplayServer.screen_get_refresh_rate()," choices ",game.display_modes.choices())
	var start:=root.size
	click("options")
	await shot("prefs-window")
	check(game.ui.screen=="options" and game.ui.buttons.size()>=7,"open options")
	click("resolution",-1)
	await settle()
	var smaller:=root.size
	check(smaller.x<start.x,"window smaller")
	check(game._prefs.get_value("video","window_size",Vector2i.ZERO)==smaller,"stored window size")
	game.ui.selected=1
	key(KEY_RIGHT)
	await settle()
	check(root.size==start,"cycle back")
	click("resolution")
	await settle()
	var larger:=root.size
	check(larger.x>start.x or start==game.display_modes.choices()[-1],"window larger")
	click("shake")
	check(not game.combat_shake,"toggle combat shake")
	click("quality")
	check(not game._prefs.get_value("video","high",true),"quality switches")
	click("volume",-1)
	check(is_equal_approx(root.get_node("AudioDesk").volume,.4),"lower volume")
	click("mute")
	check(root.get_node("AudioDesk").muted,"mute")
	click("automatic")
	check(not game.player.auto_fire,"manual fire")
	await shot("prefs-low")
	click("fullscreen")
	await shot("prefs-full")
	check(root.mode==Window.MODE_FULLSCREEN,"mouse full")
	var initial:=game.display_modes.selected() as Vector2i
	var native_size:=root.size
	click("resolution",-1)
	await shot("prefs-full-small")
	var choice:=game.display_modes.selected() as Vector2i
	check(choice!=initial and root.size==native_size,"3D selection independent of desktop")
	key(KEY_F11)
	await settle()
	check(not game.display_modes.fullscreen() and root.size==larger,"F11 restores window")
	key(KEY_F11)
	await settle()
	check(root.mode==Window.MODE_FULLSCREEN and game.display_modes.selected()==choice,"F11 restores full size")
	check(game._prefs.get_value("video","fullscreen",false)==true,"flag stored")
	check(game._prefs.get_value("video","full_height",-1)==choice.y,"target stored")
	click("fullscreen")
	await settle()
	check(root.size==larger and not game.display_modes.fullscreen(),"mouse restores window")
	click("resolution",-1)
	await settle()
	check(root.size==start,"restore nominal size")
	key(KEY_ESCAPE)
	await settle()
	check(game.ui.screen=="title","return title")
	game.start_run()
	await settle(4)
	key(KEY_ESCAPE)
	await settle()
	if game.ui.screen=="play":game.pause("pause")
	await settle()
	click("options")
	await settle()
	check(game.ui.screen=="options" and paused,"open from pause")
	var paused_time:float=game.time_left
	click("resolution",-1)
	await shot("prefs-paused")
	check(is_equal_approx(paused_time,game.time_left),"game stays paused")
	click("back")
	await settle()
	check(game.ui.screen=="pause","resume page")
	click("resume")
	await settle()
	check(game.ui.screen=="play" and game.time_left<paused_time,"resume gameplay")
	click_in_game()
	await shot("prefs-play")
	# Resize in combat, then enter the animated lift. Check two handoffs
	# with different parents / world heights and the paused mission clock.
	key(KEY_F11)
	await settle(5)
	check(game.display_modes.fullscreen(),"play F11")
	key(KEY_F11)
	await settle(5)
	check(not game.display_modes.fullscreen(),"window again")
	if game.ui.screen=="pause":game.pause("play")
	game.found=6
	game.phase=game.Phase.RETURN
	game.begin_hold(true)
	await settle(18)
	check(game.ui.screen=="lift" and paused,"lift paused")
	check(not game.player.is_physics_interpolated_and_enabled(),"lift rig updates once per rendered frame")
	var eye:=Vector3.ZERO
	var avatar:=Vector3.ZERO
	var max_jump:=0.
	var max_delta:=0.
	var last_t:=0.
	while game.ui.screen=="lift":
		var t:float=game.lift_time
		var anchor:Vector3=game.player._body.global_position
		if t>1. and t<4.65 and last_t>.8:
			max_jump=maxf(max_jump,absf(anchor.y-avatar.y))
			max_delta=maxf(max_delta,t-last_t)
		avatar=anchor
		eye=game.camera.position
		last_t=t
		await process_frame
	check(is_equal_approx(game.time_left,360.) or game.time_left>=359.93,"six minutes preserved")
	check(game.ui.screen=="play" and not paused,"lift returns to play")
	check(game.player.is_physics_interpolated_and_enabled(),"walking interpolation restored")
	var jump:float=absf(eye.y-game.camera.position.y)-game.town.floor_y
	check(absf(jump)<.1,"camera alignment at roof")
	check(game.player.position.distance_to(game.defence_at)<.14,"player alignment at roof")
	print("RIDE last ",last_t,"s, exit camera mismatch ",absf(jump)," m, peak step ",max_jump,"m, frame delta ",max_delta)
	await shot("prefs-roof")
	game.finish(true)
	await settle(12)
	check(game.ui.screen=="cinema" and is_instance_valid(game.film.heli),"real time rescue")
	check(not game.camera.is_physics_interpolated_and_enabled(),"movie camera not interpolated twice")
	# The real scene is free to draw at the chosen resolution.
	if game.display_modes.fullscreen():game.display_modes.toggle()
	print("DISPLAY ",checks," checks, ",failures," failures")
	quit(0 if failures==0 else 1)

func click_in_game():
	var e:=InputEventMouseMotion.new()
	e.position=game.ui.size*Vector2(.73,.47)
	root.push_input(e,true)
	check(game.player.sight.distance_to(e.position)<1.,"scaled viewport aim")

