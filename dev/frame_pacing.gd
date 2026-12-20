extends SceneTree
## Per rendered frame. frame_post_draw intervals are engine wall times,
## not a scan-out measurement. Always sample the camera and visible body together.
## -- mode=walk|shoot|outro|hold tag=walk seconds=15 [folder=...]
var game
var tag:="sample"
var bench:="walk"
var path:=""
var nsec:=15.
var samples:=0
var cap:=0
var last_us:=0
var start_us:=0
var last_physics:=0
var rows:=PackedStringArray()
var pre_us:=0
var physics_begin:=0
var physics_count_us:=0
var post_end:=0
var prework:=0
var presentation_delay:=0
var seen_pauses:=0
var actor
func _initialize():
	root.set_meta("temporary_preferences",true)
	AudioServer.set_bus_mute(0,true) # Only this test process, never system audio.
	path=ProjectSettings.globalize_path(get_script().resource_path).get_base_dir()+"/tmp/flow/"
	for arg in OS.get_cmdline_user_args():
		var v:=arg.get_slice("=",1)
		match arg.get_slice("=",0):
			"tag":tag=v
			"mode":bench=v
			"seconds":nsec=float(v)
			"samples":samples=int(v)
			"cap":cap=int(v)
			"folder":path=v+"/"
	if not tag.is_valid_filename() or DirAccess.make_dir_recursive_absolute(path)!=OK:
		print("Invalid output ",path,tag)
		quit(2)
		return
	call_deferred("go")

func go():
	seed(42)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	if cap>0:Engine.max_fps=cap
	for i in 18:await process_frame
	print("MODE ",bench," audio ",AudioServer.get_driver_name()," ",DisplayServer.get_name()," window ",root.size," scale ",root.scaling_3d_scale," refresh ",DisplayServer.screen_get_refresh_rate()," fps cap ",Engine.max_fps," physics ",Engine.physics_ticks_per_second," interp ",is_physics_interpolation_enabled()," vsync ",DisplayServer.window_get_vsync_mode()," visual ",root.get_visible_rect().size," render ",RenderingServer.get_video_adapter_name())
	var setup_begin:=Time.get_ticks_usec()
	if bench=="intro":game.play_intro()
	elif bench!="title":
		game.start_run()
		actor=game.player
		actor.set_process_input(false)
		game.ui.set_process_input(false)
		if bench in ["walk","shoot","low","far","idle","route"]:
			game._next_spawn=500.
			for z in game.zombies.get_children():z.queue_free()
			if bench=="low":game.set_quality(false)
			if bench=="far":game.set_pin(3)
			if bench=="route":game.set_pin(2)
			actor.auto_fire=bench=="shoot"
			actor.sight=Vector2(1280.,450.)
			# A short sweep in a driving lane. No props or gore on the anchor.
			if bench!="idle":
				actor.position=Vector3(-9.,0.,.15)
				actor.reset_physics_interpolation()
				game._cam_target=actor.position
				game._update_camera(0.)
		if bench=="outro":
			game.found=6
			game.phase=game.Phase.RETURN
			game.begin_hold()
			game.finish(true)
		if bench=="timeout":
			game.time_left=.001
			game._physics_process(1./60.)
		if bench=="hold":
			game.found=6
			game.phase=game.Phase.RETURN
			game.begin_hold()
			actor.auto_fire=true
			for z in 21:game._spawn("walker",game.defence_at+Vector3.FORWARD.rotated(Vector3.UP,z*.299)*13.)
	if bench in ["walk","shoot","low","far","route","hold","hunter"]:
		physics_frame.connect(input_step)
	print("setup_us ",Time.get_ticks_usec()-setup_begin)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(),true)
	process_frame.connect(before)
	RenderingServer.frame_pre_draw.connect(drawing)
	RenderingServer.frame_post_draw.connect(after)
	start_us=Time.get_ticks_usec()
	last_us=start_us
	pre_us=start_us
	last_physics=Engine.get_physics_frames()
	post_end=last_us
	rows.append("time,ms,dt,steps,physics_us,tasks_us,gpu_ms,cpu_ms,calls,triangles,x,y,z,camx,camy,camz,vx,vz,px,py,ax,az,shake,nav,live,compilations,simtime,paused,first_tick,physics_step,scene,render,after,focus")
func input_step():
	if physics_begin==0:physics_begin=Time.get_ticks_usec()
	if game.ui.screen=="pause":
		seen_pauses+=1
		game.pause("play")
	if bench in ["walk","shoot","low","far","route","hold"]:
		actor.sight=Vector2(1280.,450.)
	if game.ui.screen=="map":game.pause("play")
	if game.ui.screen=="upgrade":
		game.upgrade(game.ui.choices[0].id)
	if game.ui.screen!="play":return
	var sign_x:=1. if fmod(game.elapsed,5.)<2.5 else -1.
	if bench=="hold":sign_x=1. if fmod(game.elapsed,4.)<2. else -1.
	if bench=="hunter":
		Input.action_press("move_right")
		actor.sight=Vector2(1380.,408.)
	else:
		Input.action_press("move_right" if sign_x>0 else "move_left",.92661)
		Input.action_press("move_down" if sign_x>0 else "move_up",.37607)
		Input.action_release("move_left" if sign_x>0 else "move_right")
		Input.action_release("move_up" if sign_x>0 else "move_down")
func before():
	pre_us=Time.get_ticks_usec()
	if physics_begin==0:physics_begin=pre_us
	physics_count_us=pre_us-physics_begin
	presentation_delay=physics_begin-post_end
	physics_begin=0

func drawing():
	prework=Time.get_ticks_usec()-pre_us

func after():
	var now:=Time.get_ticks_usec()
	var rid:=root.get_viewport_rid()
	var c:Vector3=game.camera.global_position
	var target=game.player
	var model=target._body
	var vp:Vector3=model.get_global_transform_interpolated().origin if is_physics_interpolation_enabled() and model.is_physics_interpolated_and_enabled() else model.global_position
	var screen:Vector2=game.camera.unproject_position(vp+Vector3.UP*.91)
	var ticks:=Engine.get_physics_frames()
	var stats=[(now-start_us)*.000001,(now-last_us)*.001,game.get_process_delta_time()*1000,ticks-last_physics,roundi(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)*1000000),now-pre_us,RenderingServer.viewport_get_measured_render_time_gpu(rid),RenderingServer.viewport_get_measured_render_time_cpu(rid),root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),vp.x,vp.y,vp.z,c.x,c.y,c.z,target.velocity.x,target.velocity.z,screen.x,screen.y,target.aim.x,target.aim.z,game._shake,game._path_timer,game.zombies.get_child_count(),Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW),game.elapsed,seen_pauses,presentation_delay,physics_count_us,prework,now-pre_us-prework,post_end-last_us,int(root.has_focus())]
	rows.append(",".join(stats))
	last_us=now
	last_physics=ticks
	if (samples>0 and rows.size()-1>=samples) or (samples==0 and last_us-start_us>nsec*1.e6):done.call_deferred()
	post_end=Time.get_ticks_usec()

func done():
	RenderingServer.frame_post_draw.disconnect(after)
	process_frame.disconnect(before)
	RenderingServer.frame_pre_draw.disconnect(drawing)
	var p=path+tag+".csv"
	var f=FileAccess.open(p,FileAccess.WRITE)
	if f:
		f.store_string("\n".join(rows))
	print("DONE ",tag," ",p," samples ",rows.size()-1," elapsed ",game.elapsed," screen ",game.ui.screen," at ",game.player.position)
	if physics_frame.is_connected(input_step):physics_frame.disconnect(input_step)
	if f:f.close()
	game.queue_free()
	await process_frame
	root.get_node("AudioDesk").queue_free()
	for i in range(11):await process_frame
	quit(0 if f else 2)
