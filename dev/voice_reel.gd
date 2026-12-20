extends SceneTree
## Short in-engine edit. The two jump cuts omit exploration and most of the siege.
var g
var hero
func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("record")

func mark(label:String):
	print(label," ",Engine.get_process_frames()/30.," ",g.ui.screen," ",hero.position)

func steer(v:Vector3):
	var x:=v.dot(g.camera.global_basis.x)
	var d:Vector3=g.camera.global_basis.z
	d.y=0.
	var z:=v.dot(d.normalized())
	for pair in [["move_right",x],["move_left",-x],["move_up",-z],["move_down",z]]:
		if pair[1]>.01:Input.action_press(pair[0],pair[1])
		else:Input.action_release(pair[0])

func aim():
	var distance:=INF
	var target:Vector3=hero.position+Vector3(4.,0.,9.)
	for mob in g.zombies.get_children():
		if mob.hp<=0:continue
		var d:float=hero.position.distance_to(mob.position)
		if d<distance and g.town.line_open(hero.position,mob.position):
			target=mob.position
			distance=d
	hero.sight=g.camera.unproject_position(target+Vector3.UP*1.2)

func record():
	seed(42)
	g=load("res://scenes/Main.tscn").instantiate()
	root.add_child(g)
	current_scene=g
	hero=g.player
	var audio=root.get_node("AudioDesk")
	audio.volume=.84
	g.play_intro()
	mark("INTRO")
	while g.ui.screen=="cinema":await process_frame
	mark("BRIEF")
	g.xp_needed=160
	for i in 442:
		if i<35:steer(Vector3.BACK*.77)
		elif i<87:steer(Vector3.RIGHT*.68)
		else:steer(Vector3.ZERO)
		aim()
		await process_frame
	for m in g.zombies.get_children():m.queue_free()
	for o in g.orbs.get_children():o.queue_free()
	steer(Vector3.ZERO)
	g.time_left=149.
	hero.position=Vector3(128.,0.,113.6)
	hero.reset_physics_interpolation()
	g._cam_target=hero.position
	g._update_camera(0.)
	g.found=6
	for gear in g.gears:
		gear.got=true
		gear.mesh.hide()
	g.phase=g.Phase.RETURN
	g.town.set_gate(true)
	g._update_path()
	g.ui.notice("零件已集齐，前往东南角的六码头闸机",Color("81f4d6"),4.4)
	audio.speak("return")
	mark("GATE")
	for i in 175:
		if g.phase==g.Phase.HOLD:break
		hero.sight=g.camera.unproject_position(Vector3(128.,1.2,148.))
		steer(Vector3.BACK)
		await process_frame
	steer(Vector3.ZERO)
	if g.ui.screen!="lift":
		mark("GATE FAILED")
		quit(2)
		return
	mark("RIDE")
	while g.ui.screen=="lift":await process_frame
	mark("ROOF")
	for i in 172:
		aim()
		await process_frame
	g.wave=6
	g._stage_time=356.5
	g.time_left=3.5
	g.encounters[2]=true
	mark("LANDING")
	while g.phase==g.Phase.HOLD:
		aim()
		await process_frame
	mark("EXTRACTION")
	while g.ui.screen=="cinema":await process_frame
	mark("END")
	g.queue_free()
	await process_frame
	audio.queue_free()
	for j in 7:await process_frame
	quit()
