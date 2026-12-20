extends SceneTree
# Separate preference file used to exercise each half of a real restart.
var folder:=""
var mode:=""
var fails:=0
var test_count:=0
func _initialize():
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("folder="):folder=arg.trim_prefix("folder=")+"/"
		if arg.begins_with("pass="):mode=arg.trim_prefix("pass=")
	call_deferred("run")
func wait_frames(n:=6):
	for i in n:await RenderingServer.frame_post_draw
func check(ok:bool,msg:String):
	test_count+=1
	if not ok:
		fails+=1
		print("FAIL ",msg)
func run():
	var file:=folder+"display-isolated.cfg"
	var settings:=ConfigFile.new()
	if mode!="write":check(settings.load(file)==OK,"load previous config")
	var display=load("res://scripts/display_modes.gd").new()
	root.add_child(display)
	print("args ",OS.get_cmdline_args()," start ",root.size," current desktop ",DisplayServer.screen_get_size(root.current_screen))
	display.install(root,settings)
	await wait_frames()
	var actual=display.selected()
	print(mode," REOPEN ",root.size," full ",display.fullscreen()," target ",actual," scale ",root.scaling_3d_scale)
	match mode:
		"write":
			check(not display.fullscreen(),"window init")
			while root.size.x>1280:display.step(-1)
			await wait_frames()
			check(root.size.x==1280,"window to 720p")
			display.toggle()
			await wait_frames()
			display.step(1)
			await wait_frames()
			check(display.fullscreen(),"enter fullscreen")
			check(root.size==DisplayServer.screen_get_size(root.current_screen),"desktop intact")
			check(settings.save(file)==OK,"write first")
		"full":
			check(display.fullscreen(),"reopened full")
			check(settings.get_value("video","full_height",0)==actual.y,"restored 3D size")
			check(absf(root.scaling_3d_scale*root.size.y-actual.y)<.2,"actual 3D buffer")
			display.toggle()
			await wait_frames()
			check(root.size==Vector2i(1280,720),"old window size remembered")
			check(not display.fullscreen(),"exit full")
			check(settings.save(file)==OK,"write second")
		"window":
			check(not display.fullscreen() and root.size==Vector2i(1280,720),"restored window")
			var choices=display.choices()
			for item in choices:
				display.step(1)
				await wait_frames(3)
				var bounds:=DisplayServer.screen_get_usable_rect(root.current_screen)
				var rect:=Rect2i(DisplayServer.window_get_position_with_decorations(),DisplayServer.window_get_size_with_decorations())
				check(bounds.encloses(rect),"window onscreen "+str(rect))
				check(root.size==display.selected(),"size actual")
			check(root.size==Vector2i(1280,720),"window full cycle")
			display.toggle()
			await wait_frames()
			var old=display.selected()
			for item in display.choices():
				display.step(1)
				await wait_frames(2)
				if not display.fullscreen():check(false,"unexpected exit")
				var resolution:Vector2i=display.selected()
				check(absf(root.scaling_3d_scale*root.size.y-resolution.y)<.2,"full target "+str(resolution))
				check(absf(resolution.aspect()-root.size.aspect())<.002,"full aspect")
			check(display.selected()==old,"full cycle")
			display.toggle()
			await wait_frames()
			check(root.size==Vector2i(1280,720),"final window")
			settings.set_value("video","window_size",Vector2i(8192,5555))
			settings.save(file)
		"moved":
			check(not display.fullscreen(),"restored window on smaller monitor")
			var visible:=DisplayServer.screen_get_usable_rect(root.current_screen)
			check(visible.encloses(Rect2i(DisplayServer.window_get_position_with_decorations(),DisplayServer.window_get_size_with_decorations())),"oversized saved resolution safely reduced")
	print("RETURN ",root.size," selected ",display.selected()," ",test_count," checks, ",fails," failures")
	quit(fails)

