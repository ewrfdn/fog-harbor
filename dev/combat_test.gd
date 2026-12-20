extends SceneTree
## Deterministic exercise for input edges, hit tests, fire cadence and dodge windows.
var g
var count:=0
var failures:=0
var test_count:=0

func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("run")
func check(ok:bool,label:String):
	test_count+=1
	if not ok:
		failures+=1
		print("FAIL ",label)
func frames(n:int):
	for j in n:await physics_frame
func button(pressed:bool):
	var m:=InputEventMouseButton.new()
	m.button_index=MOUSE_BUTTON_LEFT
	m.position=Vector2(1120,450)
	m.pressed=pressed
	root.push_input(m,true)
func run():
	seed(720)
	g=load("res://scenes/Main.tscn").instantiate()
	root.add_child(g)
	current_scene=g
	g.start_run()
	g._next_spawn=9999
	var p=g.player
	for z in g.zombies.get_children():z.queue_free()
	p.auto_fire=false
	p.bullet_spawn_requested.disconnect(g._bullet)
	p.shot.connect(func(_type):count+=1)
	await frames(5)
	check(count==0,"manual mode idle")
	button(true)
	await frames(24)
	check(count>=2 and count<=3,"manual trigger")
	g.pause("pause")
	g.pause("play")
	count=0
	await frames(24)
	check(count==0,"no residual trigger from menu")
	button(false)
	for k in ["","gatling","shotgun"]:
		for upgrades in range(4):
			p.temp_weapon=k
			p._set_weapon()
			p.temp_weapon_timer=50.
			p.fire_rate_bonus=upgrades*.125
			count=0
			p.auto_fire=true
			await frames(300)
			p.auto_fire=false
			var base:float=18.6 if k=="gatling" else (2.65 if k=="shotgun" else p.BASE_RATE)
			var expected:float=base*(1+p.fire_rate_bonus)*5.
			print(k," upgrades ",upgrades," 5s fired ",count," vs ",expected)
			check(absf(float(count)-expected)<1.05,"cadence "+k+str(upgrades))
			p.shot_delay=0.
	p.temp_weapon=""
	p._set_weapon()
	p.bullet_spawn_requested.connect(g._bullet)
	p.auto_fire=false
	p.position=Vector3(0,0,0)
	g._spawn("brute",Vector3(0,0,-1.17))
	var brute=g.zombies.get_child(0)
	brute.rush_dir=Vector3.FORWARD
	brute._rush_left=.6
	await frames(2)
	check(is_equal_approx(p.hp,p.max_hp),"charge cannot hit behind")
	brute.position=Vector3(0,0,-1.19)
	brute.rush_dir=Vector3.BACK
	brute._rush_left=.6
	await frames(2)
	check(p.hp<p.max_hp,"charge hits inside telegraph")
	brute.queue_free()
	await frames(2)
	# Fire horizontally across an imported solid wall, followed by a point-blank shot.
	var front:=Vector3(-37,0,-31.6)
	g._spawn("walker",front)
	var target=g.zombies.get_child(0)
	target.set_physics_process(false)
	var hp0=target.hp
	g._bullet(Vector3(-37,1.22,-35.9),Vector3.BACK,99.,138.,.6,"rifle")
	await frames(7)
	check(target.hp==hp0,"wall stops bullet")
	g._bullet(front+Vector3(0,1.22,-.88),Vector3.BACK,99.,138.,1.,"rifle")
	await frames(2)
	check(target.hp<hp0,"point blank swept bullet")
	print("COMBAT ",test_count," tests, ",failures," failures")
	quit(1 if failures else 0)

