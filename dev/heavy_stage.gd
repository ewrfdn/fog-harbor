extends SceneTree
## Stage three real, independent milestones and let one full attack run.
var g
var capture:=false
var folder:=""
var fails:=0
func _initialize():
	root.set_meta("temporary_preferences",true)
	capture=DisplayServer.get_name()!="headless"
	folder=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("test")
func wait_idle(n:=1):
	for i in n:await physics_frame
func check(what:bool,desc:String):
	if not what:fails+=1
	print("PASS " if what else "FAILED ",desc)
func snap(tag):
	if not capture:return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg(folder+"boss"+tag+".jpg",.96)
func clear():
	for z in g.zombies.get_children():z.queue_free()
	g._next_spawn=1000.
	await wait_idle(1)
func settle():
	while g.ui.screen=="upgrade":
		g.ui._act("perk0")
		await wait_idle(3)
func test():
	seed(7421)
	g=load("res://scenes/Main.tscn").instantiate()
	root.add_child(g)
	current_scene=g
	g.start_run()
	var p=g.player
	p.auto_fire=false
	p.sight=Vector2(461,221)
	await wait_idle(9)
	await snap("0000")
	p.position.z-=2.56
	g._cam_target=p.position
	await wait_idle(5)
	await snap("0001")
	await clear()
	for k in range(2):
		p.position=g.gears[k].pos
		await wait_idle(5)
		await settle()
	check(g.found==2,"two collected")
	g._next_spawn=9999.
	p.position=g.gears[5].pos
	g._cam_target=p.position
	await wait_idle(9)
	check(g.found==2 and is_instance_valid(g.boss) and g.guarded_gear==5,"third by order blocks auto pickup")
	if not is_instance_valid(g.boss):quit(1);return
	check(g.boss.hp==2980. and g.boss.max_hp==2980.,"guardian spawns at full health")
	print(g.boss.title," ",g.boss.position," ",g.boss.hp)
	await snap("0002")
	g.set_pin(3)
	p.position=g.gears[3].pos
	await wait_idle(4)
	check(g.found==2 and g.target_id==5 and not g.gears[3].got,"other gear cannot bypass")
	p.position=Vector3(0,0,0)
	g._cam_target=p.position
	g.boss.position=Vector3(-6.76,0,2.)
	p.hp=p.max_hp
	p.invulnerable=0.
	await wait_idle(41)
	await snap("0003")
	var i:=0
	while g.boss.assault!="投掷" and i<160:
		i+=1
		await wait_idle(1)
	check(g.boss.assault=="投掷","throw is telegraphed")
	await wait_idle(35)
	await snap("0004")
	await wait_idle(30)
	await snap("0005")
	await wait_idle(37)
	await snap("0006")
	check(p.hp<p.max_hp,"rock landed and dealt damage")
	var hp=p.hp
	for n in 178:
		if g.boss.assault=="重砸":break
		await wait_idle(1)
	check(g.boss.assault=="重砸","slam is telegraphed")
	await wait_idle(31)
	await snap("0007")
	p.position=Vector3(5.,0,2.)
	await wait_idle(40)
	check(p.hp==hp,"dodge outside locked area")
	g.boss.take_damage(1490.,Vector3.RIGHT)
	check(g.boss.hp==1490. and not g.guardian_slain,"half health keeps the gear locked")
	g.boss.take_damage(1490.,Vector3.RIGHT)
	await wait_idle(4)
	check(g.guardian_slain and g.found==2,"death unlocks original gear")
	p.position=g.gears[5].pos
	await wait_idle(4)
	await settle()
	check(g.found==3 and g.gears[5].got and g.guarded_gear==-1,"claim after defeat")
	for k in [3,2,4]:
		p.position=g.gears[k].pos
		await wait_idle(4)
		await settle()
	check(g.found==6 and g.phase==2 and g.boss.stage==1,"sixth gear return encounter")
	check(g.boss.hp==4260. and g.boss.max_hp==4260.,"return boss spawns at full health")
	g.begin_hold()
	await wait_idle(3)
	check(g.boss==null,"no repeat on crossing portal")
	g._stage_time=240.
	g.time_left=120.
	await wait_idle(5)
	check(g.wave==5 and g.boss.stage==2 and g.encounters==[true,true,true],"hold encounter")
	check(g.boss.hp==5740. and g.boss.max_hp==5740.,"hold boss spawns at full health")
	var last=g.boss
	g._stage_time=300.
	await wait_idle(4)
	check(g.boss==last,"no duplicates in wave 6")
	print("Heavy validation failures ",fails)
	quit(fails)
