extends SceneTree
## Scene-level checks. Synthetic input, no private APIs and no changes to game logic.
var main
var checks:=0
var errors:=0
var effects
var controls
var previous={}
func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("exercise")
func wait_frames(n:=3):
	for j in n:await process_frame
func check(test:bool,note:String):
	checks+=1
	if not test:
		errors+=1
		print("FAIL ",note)
func key(k:int):
	var event:=InputEventKey.new()
	event.keycode=k
	event.pressed=true
	root.push_input(event,true)
	event=event.duplicate()
	event.pressed=false
	root.push_input(event,true)
func click(x,y):
	var event:=InputEventMouseButton.new()
	event.position=Vector2(x,y)
	event.button_index=MOUSE_BUTTON_LEFT
	event.pressed=true
	root.push_input(event,true)
	event=event.duplicate()
	event.pressed=false
	root.push_input(event,true)
func load_scene():
	main=load("res://scenes/Main.tscn").instantiate()
	root.add_child(main)
	current_scene=main
	await wait_frames(4)
func again():
	main.replay(false)
	await wait_frames(5)
	main=current_scene
	check(main!=null and main.phase==1 and main.ui.screen=="play","restart")
func collect():
	main.set_pin(5)
	for i in 6:
		var prev:int=main.found
		main.player.position=main.gears[i].pos
		await wait_frames(4)
		if i==2:
			check(main.found==2 and main.guarded_gear==2 and main.boss!=null,"guardian gate")
			main.boss.take_damage(30000.,Vector3.RIGHT)
			await wait_frames(3)
			main.set_pin(5)
		if main.ui.screen=="upgrade":main.ui._act("perk0")
		check(main.found==prev+1,"collected %d"%i)
		check(main.pinned==(5 if i<5 else -1),"pinned waypoint survives detour")
		await wait_frames(4)
		check(main.found==prev+1,"no duplicate")
	check(main.phase==2 and main.town.gate_open,"return to quay")
	main.player.position=main.exit_at
	await wait_frames(3)
	check(main.phase==3 and main.wave==1 and main.time_left>359.8 and main.time_left<=360.,"defence starts")
func exercise():
	seed(29911)
	await load_scene()
	check(paused and main.ui.screen=="title","menu")
	await wait_frames(18)
	# _draw need not be called by a headless display; registered controls are checked in a GPU run.
	if main.ui.buttons.size()>0:
		click(root.size.x*.0+212,root.get_visible_rect().size.y*.49+144.)
		check(main.ui.screen=="controls","controls mouse")
		key(KEY_ESCAPE)
		await wait_frames(24)
		key(KEY_ENTER)
	else:
		main.ui._act("start")
	await wait_frames(4)
	check(paused and main.ui.screen=="cinema" and main.time_left==1080.,"start rolls film, search clock frozen")
	key(KEY_SPACE)
	await wait_frames(2)
	check(not paused and main.phase==1,"enter game")
	check(main.player.position.distance_to(Vector3(40.218,0,-7.92))<.01,"play starts at the shelter threshold")
	check(main.gears.size()==6 and main.supplies.size()==37,"gear & supply counts")
	for i in 6:
		var pt=main.gears[i].pos
		previous[i]=pt
		check(main.town.district(pt)==i,"distinct gear sector %d"%i)
	var desk=root.get_node("AudioDesk")
	var old_mute=desk.muted
	var old_level=desk.volume
	desk.volume=0.
	desk.muted=true
	desk.mute_toggle()
	check(desk.volume>.001 and not desk.muted,"toggle after zero volume")
	desk.muted=old_mute
	desk.volume=old_level
	var original_fire:bool=main.player.auto_fire
	key(KEY_T)
	check(original_fire!=main.player.auto_fire,"trigger toggle")
	key(KEY_T)
	key(KEY_M)
	var before=main.time_left
	await wait_frames(12)
	check(paused and main.ui.screen=="map" and is_equal_approx(before,main.time_left),"map stops clock")
	var route_visible:bool=main.ui._route_hint
	key(KEY_G)
	check(main.ui._route_hint!=route_visible,"route keyboard in map")
	key(KEY_G)
	key(KEY_6)
	check(main.target_id==5 and main.pinned==5 and main.route.size()>10,"route pin")
	key(KEY_6)
	check(main.pinned==-1,"unpin")
	key(KEY_TAB)
	check(not paused and main.ui.screen=="play","escape map")
	key(KEY_ESCAPE)
	await wait_frames(7)
	check(paused and main.ui.screen=="pause","pause")
	key(KEY_ESCAPE)
	check(not paused,"resume")
	var p=main.player
	var origin=p.position
	Input.action_press("move_up")
	Input.action_press("sprint")
	await wait_frames(12)
	check(p.is_sprinting and p.stamina<99. and p.position.distance_to(origin)>.95,"sprint, stamina")
	Input.action_release("sprint")
	Input.action_release("move_up")
	p.position=Vector3.ZERO
	p.invulnerable=0
	p.take_damage(45)
	check(is_equal_approx(p.hp,55.),"damage")
	key(KEY_F)
	check(p.hp==p.max_hp and p.kit_count==0,"first aid")
	p.position=main.supplies[0].pos
	await wait_frames(3)
	check(p.temp_weapon=="shotgun" and main.supplies[0].used,"pickup")
	p.temp_weapon_timer=.02
	await wait_frames(4)
	check(p.temp_weapon=="" and p._guns[""].visible,"weapon expiry")
	p.apply_upgrade("shotgun_30s")
	p._fire_weapon()
	p.apply_upgrade("gatling_30s")
	check(p.shot_delay<=.001 and not p._fire.visible,"weapon switch resets old muzzle and cooldown")
	main._gain(56)
	await wait_frames(3)
	check(paused and main.ui.screen=="upgrade" and main.ui.choices.size()==3,"three perks")
	var ids=[]
	for item in main.ui.choices:check(not ids.has(item.id),"unique perk");ids.append(item.id)
	before=main.time_left
	await wait_frames(23)
	check(is_equal_approx(before,main.time_left),"upgrade stops clock")
	key(KEY_2)
	check(not paused,"perk hotkey")
	p.position=main.exit_at
	await wait_frames(4)
	check(main.phase==1 and not main.town.gate_open,"entry locked")
	main.time_left=.02
	await wait_frames(5)
	check(paused and main.phase==5 and main.ui.screen=="cinema" and main.timed_out,"search timeout starts city sequence")
	check(main.film.fallout and not main.film.heli.visible,"no airlift on timeout")
	key(KEY_SPACE)
	await wait_frames(3)
	check(paused and main.phase==5 and main.ui.screen=="lost","search timeout")
	await again()
	main.found=6
	main.phase=2
	main.time_left=.02
	await wait_frames(5)
	check(main.phase==5 and main.ui.screen=="lost" and not main.timed_out,"missed gate has separate failure")
	await again()
	var changed=0
	for i in 6:
		if previous[i]!=main.gears[i].pos:changed+=1
	check(changed>0,"new run randomisation")
	main.player.take_damage(210)
	check(paused and main.phase==5 and main.ui.screen=="lost" and not main.timed_out,"death")
	await again()
	await collect()
	check(main.player.hp==main.player.max_hp and main.phase==3,"transfer and heal")
	for i in range(1,6):
		main._stage_time=60.*i
		main.time_left=360.-main._stage_time
		await wait_frames(3)
		check(main.wave==i+1,"wave %d"%(i+1))
	main.time_left=.018
	await wait_frames(24)
	check(paused and main.phase==4 and main.ui.screen=="cinema" and main.film.heli!=null,"survival starts airlift")
	key(KEY_ESCAPE)
	await wait_frames(4)
	check(paused and main.phase==4 and main.ui.screen=="won","survival")
	check(main.scorecard().total==main.kills*100+main.titans_down*2500+14000,"victory score")
	main.replay(true)
	await wait_frames(5)
	check(current_scene.phase==0 and current_scene.ui.screen=="title","back to title")
	print("REGRESSION ",checks," tests, ",errors," failures, ",changed,"/6 new locations")
	quit(0 if errors==0 else 1)

