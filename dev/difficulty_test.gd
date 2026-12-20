extends SceneTree
## Run with --headless --fixed-fps 60 --script "../dev/difficulty_test.gd".
## Keep actors still while exercising the real encounter and pickup directors.
const HEALTH:=[1.,1.5,2.,2.]
const START:=[6,7,9,9]
const PACKS:=[37,37,19,0]
const CRATES:=[32,32,16,0]
const HUNT_CAP:=[25,30,38,38]
const HOLD_CAP:=[44,53,66,66]
var game
var tier:int
var checks:=0
var failures:=0

func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("run")

func check(ok:bool,label:String):
	checks+=1
	if not ok:
		failures+=1
		print("FAIL tier ",tier," ",label)

func upgrades():
	var p=game.player
	p.hp=60.
	for i in 3:
		for id in ["max_hp","damage","fire_rate","move_speed","hp_regen"]:
			p.apply_upgrade(id)
	check(p.max_hp==130. and p.hp==90.,"three health cards preserve missing HP")
	check(is_equal_approx(p.move_speed_bonus,.15),"movement stacks")
	check(is_equal_approx(p.hp_regen_rate,.03),"regeneration stacks")
	p._fire_weapon()
	check(is_equal_approx(game.bullets.get_child(-1).damage,39.),"rifle damage stacks")
	check(is_equal_approx(p.shot_delay,1./(5.6*1.375)),"fire rate stacks")

func enemies(progress:float,cap:int):
	var base:={"walker":52.,"runner":39.,"brute":198.}
	for kind in base:
		game._spawn(kind,game.player.position+Vector3.LEFT*8.)
		var z=game.zombies.get_child(-1)
		var expected:float=base[kind]*(1.+progress*.58)*HEALTH[tier]
		check(is_equal_approx(z.hp,expected) and z.max_hp==z.hp,kind+" HP")
		if kind=="runner":
			check(is_equal_approx(z.move_speed,game.player.BASE_MOVE_SPEED*1.5),"runner speed")
	# Excess ticks expose both under-filled caps and last-batch overshoots.
	for i in 120:game._spawn_tick()
	var count:int=game.zombies.get_child_count()
	check(count==cap,"spawn cap %d, got %d"%[cap,count])

func boss(stage:int):
	var expected:float=[2980.,4260.,5740.][stage]*HEALTH[tier]
	var z=game.boss
	check(is_instance_valid(z) and z.stage==stage and z.hp==expected and z.max_hp==expected,"boss %d HP"%stage)

func run():
	var scene=load("res://scenes/Main.tscn")
	for i in 4:
		tier=i
		seed(29911)
		game=scene.instantiate()
		root.add_child(game)
		current_scene=game
		game.set_difficulty(tier)
		check(game._prefs.get_value("game","difficulty",-1)==tier,"remember selected tier")
		if tier==3:
			game.play_intro()
			game.set_difficulty(0)
			game.skip_film()
		else:game.start_run()
		paused=true
		var p=game.player
		check(game.difficulty==tier,"selection")
		game.set_difficulty((tier+1)%4)
		check(game.difficulty==tier,"difficulty is locked during play")
		check(game.zombies.get_child_count()==START[tier],"opening horde")
		var singles:=0
		for tick in 10:singles+=game._scaled_batch(1)
		check(singles==[10,12,15,15][tier],"fractional density across small batches")
		check(game.gears.size()==6 and game.supplies.size()==PACKS[tier],"gears and loose supplies")
		var crates:int=game.caches.filter(func(c):return c.payload>=0).size()
		check(crates==CRATES[tier] and game.caches.size()-crates==89,"crates and barrels")
		var kits:=0 if tier==3 else 1
		check(p.kit_count==kits,"starting kit")
		upgrades()
		enemies(0.,HUNT_CAP[tier])
		for gear in game.gears:
			p.position=gear.pos
			game._pickups(0.)
			if gear.id==0:check(p.hp==103.,"gear still heals")
			if game.found==2 and is_instance_valid(game.boss):
				boss(0)
				game.boss.take_damage(30000.,Vector3.RIGHT)
				game._pickups(0.)
		check(game.guardian_slain and game.found==6,"gear sequence")
		boss(1)
		p.kit_count=0
		p.hp=50.
		game.begin_hold()
		await process_frame
		await process_frame
		check(game.wave==1 and p.hp==p.max_hp and p.kit_count==kits,"boarding health and kit")
		for wave in [5,6]:
			p.hp=50.
			game._stage_time=60.*(wave-1)
			game.time_left=360.-game._stage_time
			game._defence_director()
			check(p.hp==65.,"wave still heals")
			boss(2)
		enemies(.52+.079*6,HOLD_CAP[tier])
		game.replay(false)
		for frame in 5:await process_frame
		game=current_scene
		check(game.difficulty==tier and game.ui.screen=="play","restart keeps difficulty")
		check(game.player.max_hp==100. and game.player.kit_count==kits,"restart resets upgrades and kits")
		check(game.supplies.size()==PACKS[tier] and game.gears.size()==6,"restart resets stock")
		game.queue_free()
		await process_frame
	print("DIFFICULTY ",checks," checks, ",failures," failures")
	quit(1 if failures else 0)
