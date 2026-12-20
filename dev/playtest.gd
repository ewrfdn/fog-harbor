extends SceneTree
## Continuous test using only normal movement, mouse, keys and the menu flow.
## -- seed=42 mode=normal|casual|extended|film|quickfilm [frames=95000]
## Both film modes use the same input, pauses and timing at --fixed-fps 30.
var g
var map
var pc
var tick:=0
var last_phase:=-1
var last_gears:=-1
var last_hp:=100.
var low:=100.
var grid:PackedVector2Array
var next:=0
var next_refresh:=0
var next_aim:=0
var last_place:=Vector3.ZERO
var last_goal:=Vector3.INF
var time_stuck:=0.
var steps:=0.
var missed:=0
var goal:=Vector3.ZERO
var seed_value:=42
var profile:="normal"
var max_frames:=95000
var slot:=-1
var commands:=0
var bad_mouse:=false
var _start_ms:=0
var film:=false
var had_map:=false
var _night_shift:=[Vector3(119,0,71),Vector3(148,0,73),Vector3(129,0,98),Vector3(97,0,76),Vector3(125,0,54)]
var _targets:=[Vector3(-7,0,-5),Vector3(7,0,-5),Vector3(7,0,5),Vector3(-7,0,5)]
var _boss_index:=-1
var _kills:=0
var _wave:=0
var _attacking:=""
var _weapon:=""
var _first_hit:=false
var _marked_items:={}
var _blast_count:=0
var _crates:=0
var _first_play:=true
var _side:=1.
var _near:Array=[]
var _hazards:Array=[]
var _lanes:Array=[]
var _move:=Vector3.ZERO
var _watching:=false
var _reassess:=0
var _dodge_ticks:=0
var _heavy_ticks:=0
var _seek_until:=0
var _supply_goal:=Vector3.INF
var _box
var _lit:Vector3=Vector3.INF
var _avoid_until:=-1
var _target_id:=0

func _initialize():
	root.set_meta("temporary_preferences",true)
	for a:String in OS.get_cmdline_user_args():
		if a.begins_with("seed="):seed_value=int(a.get_slice("=",1))
		if a.begins_with("mode="):profile=a.get_slice("=",1)
		if a.begins_with("frames="):max_frames=int(a.get_slice("=",1))
	film=profile in ["film","quickfilm"]
	seed(seed_value)
	call_deferred("start")

func mark(text:String):
	if film:print("CAMERA %.3f %s"%[Engine.get_process_frames()/30.,text])

func start():
	g=load("res://scenes/Main.tscn").instantiate()
	root.add_child(g)
	current_scene=g
	map=g.town
	pc=g.player
	_start_ms=Time.get_ticks_msec()
	await physics_frame
	await physics_frame
	print("BOT ",seed_value," ",profile)
	if film:
		mark("title")
		for frame in range(137):await process_frame
		mark("intro  arrival")
		g.play_intro()
		while g.ui.screen=="cinema":await physics_frame
		mark("intro end  player control")
	else:g.start_run()
	last_place=pc.position
	for x in g.gears:print("gear",x.id," ",x.pos)
	physics_frame.connect(step)

func report():
	print("nodes ",get_node_count()," RSS MB ",int(Performance.get_monitor(Performance.MEMORY_STATIC)/1048576)," / t %5.1f rem %5.1f phase %d gear %d hp %3d min %3d lv%2d kills%4d live%3d at %s behind %d"%[g.elapsed,g.time_left,g.phase,g.found,pc.hp,low,g.level,g.kills,g.zombies.get_child_count(),str(pc.position.snapped(Vector3.ONE*.1)),missed])

func press_key(code:int):
	for pressed in [true,false]:
		var event:=InputEventKey.new()
		event.keycode=code
		event.pressed=pressed
		root.push_input(event,true)

func boss_alive()->bool:
	return is_instance_valid(g.boss) and g.boss.hp>0. and not g.boss.is_queued_for_deletion()

func record():
	if last_phase!=g.phase or last_gears!=g.found or tick%1800==0:
		mark("phase %d gears %d clock %.2f"%[g.phase,g.found,g.time_left])
		report()
		last_phase=g.phase
		last_gears=g.found
		_seek_until=0
	if _wave!=g.wave:
		_wave=g.wave
		mark("wave %d"%_wave)
	if boss_alive():
		if g.boss.stage!=_boss_index:
			_boss_index=g.boss.stage
			_attacking=""
			_reassess=0
			next_aim=0
			var info:="BOSS %d SPAWN %s t=%.2f hp=%d at %s"%[_boss_index+1,g.boss.title,g.elapsed,g.boss.hp,str(g.boss.position.snapped(Vector3.ONE*.1))]
			print(info)
			mark(info)
		if g.boss.assault!=_attacking:
			_attacking=g.boss.assault
			_reassess=0
			if not _attacking.is_empty():mark("BOSS %d WARNING %s"%[_boss_index+1,_attacking])
		_heavy_ticks+=1
	if g.titans_down!=_kills:
		_kills=g.titans_down
		var info:="BOSS %d KILL t=%.2f player_hp=%d total=%d"%[_boss_index+1,g.elapsed,pc.hp,_kills]
		print(info)
		mark(info)
		next_refresh=0
		_reassess=0
		next_aim=0
	if pc.temp_weapon!=_weapon:
		_weapon=pc.temp_weapon
		mark("weapon "+pc.get_active_weapon_name())
	if pc.hp<last_hp and not _first_hit:
		mark("first wound %.1f"%pc.hp)
		_first_hit=true
	last_hp=pc.hp
	low=minf(low,pc.hp)

func finish_test():
	physics_frame.disconnect(step)
	for action in ["move_right","move_left","move_up","move_down","sprint"]:
		Input.action_release(action)
	var result:=0 if g.phase==g.Phase.WON else 1
	if film:
		if result==0:
			mark("departure  airlift")
			var ignition:=false
			while g.ui.screen=="cinema":
				if not ignition and g.film_time>=19.:
					mark("departure  ignition")
					ignition=true
				await process_frame
			if g.ui.screen!="won":
				print("Unexpected result page ",g.ui.screen)
				result=1
			mark("score  "+g.ui.screen)
		if g.ui.screen in ["lost","won"]:
			while g.ui._time_here<4.5:await process_frame
		mark("end  "+g.ui.screen)
	print("BOSS SUMMARY ",g.encounters," down ",g.titans_down," fight_ticks ",_heavy_ticks," dodge_ticks ",_dodge_ticks," barrels ",_blast_count," crates ",_crates)
	var outcome:String="won" if result==0 else g.ui.screen
	print("END ",outcome," ",g.failure," hp_min ",low," walked ",steps," real_ms ",Time.get_ticks_msec()-_start_ms," commands ",commands)
	if film:
		g.queue_free()
		await process_frame
		root.get_node("AudioDesk").queue_free()
		for i in range(10):await process_frame
	quit(result)

func pick_upgrade():
	# Use the offered cards in their actual order. Early regeneration makes a
	# long crossing possible. When cornered, an immediate weapon can matter more.
	var urgent:bool=pc.hp<pc.max_hp*.44 and pc.kit_count==0
	var fighting:bool=boss_alive() or _near.size()>=4
	var temporary:bool=pc.temp_weapon_timer>8.
	var ratings:={
		"hp_regen":9.2 if pc.hp_regen_rate<.019 else 6.1,
		"damage":6.9/(1.+pc.damage_bonus),
		"fire_rate":7.1/(1.+pc.fire_rate_bonus),
		"max_hp":9.8 if urgent else (5.83 if pc.max_hp<125 else 4.3),
		"move_speed":5.95 if pc.move_speed_bonus<.09 else 3.25,
		"shotgun_30s":1.8 if temporary else (7.42 if fighting else 4.25),
		"gatling_30s":2.3 if temporary else (10.2 if fighting else 5.52)
	}
	var best:=-1.
	var which:=0
	for index in g.ui.choices.size():
		var score:float=ratings[g.ui.choices[index].id]
		if best<score:
			best=score
			which=index
	var id:String=g.ui.choices[which].id
	mark("perk %s lv%d"%[id,g.level])
	print("PERK ",id)
	press_key(KEY_1+which)


func supply_value(kind:int)->float:
	if kind==0:
		if pc.kit_count>=2:return 0.
		if pc.kit_count==0:return 13.8 if pc.hp<pc.max_hp*.72 else 9.
		return 4.62
	if pc.temp_weapon_timer>6. or pc.temp_weapon=="gatling":return 0.
	return 10.2 if kind==2 else 6.74

func seek_supply():
	_supply_goal=Vector3.INF
	_box=null
	_seek_until=tick+19
	var best:=0.
	var here:Vector3=pc.position
	var route_dir:Vector3=(goal-here).normalized()
	for pack in g.supplies:
		if pack.used:continue
		var d:=here.distance_to(pack.pos)
		if d>13.85 or d<.47:continue
		var margin:=supply_value(pack.kind)-d
		if margin<=0:continue
		var bearing:Vector3=(pack.pos-here).normalized()
		margin+=bearing.dot(route_dir)*1.29
		if margin<=best or not map.line_open(here,pack.pos):continue
		if boss_alive() and d>5.58:continue
		best=margin
		_supply_goal=pack.pos
	for box in g.caches:
		if box.payload<0 or box.spent or box.fuse>=0:continue
		var d:=here.distance_to(box.position)
		if d>10.2:continue
		var score:=supply_value(box.payload)-d
		if score<=best or not map.line_open(here,box.position):continue
		if boss_alive() and d>4.9:continue
		best=score
		_box=box
		_supply_goal=box.position

func choose_goal():
	if g.phase==g.Phase.HOLD:
		if slot<0 or goal.z<175 or pc.position.distance_to(goal)<1.6:
			slot=(slot+1)%4
		goal=g.defence_at+_targets[slot]
	elif profile=="extended" and g.found==6 and g.time_left>34:
		if slot<0 or pc.position.distance_to(goal)<1.6:
			slot=(slot+1)%5
		goal=_night_shift[slot]
	else:
		slot=-1
		goal=g.destination
	# Pursue the second attacker too, even though the gate is already open.
	if boss_alive():goal=g.boss.position
	if tick>=_seek_until:seek_supply()
	if _supply_goal.is_finite() and pc.position.distance_to(_supply_goal)>.6:
		goal=_supply_goal

func course()->Vector3:
	var here:Vector3=pc.position
	if goal.distance_to(last_goal)>1.1 or tick>=next_refresh or time_stuck>.49:
		grid=map.route(here,goal)
		next=0
		next_refresh=tick+50
		last_goal=goal
	while next<grid.size() and here.distance_to(map.place(grid[next]))<.52:next+=1
	var p:Vector3=map.place(grid[next]) if next<grid.size() else goal
	if p.distance_squared_to(here)<.035:p=goal
	return (p-here).normalized()

func choose_barrel(priority:float)->Vector3:
	var best:=0.
	var picked:=Vector3.INF
	var here:Vector3=pc.position
	for drum in g.caches:
		if drum.spent or drum.payload>=0 or drum.fuse>=0:continue
		var d:=here.distance_to(drum.position)
		if d<6.48 or d>15.6:continue
		var worth:=0.
		for z in _near:
			var reach:float=z.position.distance_to(drum.position)
			if reach>5.64 or not map.line_open(drum.position,z.position,.93):continue
			worth+=(1.2 if reach<3.9 else .69)*(2.2 if z.zombie_type in ["brute","colossus"] else 1.)
		if worth<.66 and g.elapsed>.42:continue
		if g.elapsed<.42 and d<8.25:worth+=2.06
		worth-=d*.021
		if worth<=best or priority<2.1 or not map.line_open(here,drum.position,1.22):continue
		# A nearby second barrel can carry the blast back toward the player.
		var connected:=false
		for other in g.caches:
			if other.payload>=0 or other.spent or other==drum:continue
			if other.position.distance_to(drum.position)<4.39 and here.distance_to(other.position)<5.98:
				connected=true
				break
		if not connected:
			picked=drum.position
			best=worth
	return picked

func aim():
	var nearest:=INF
	var here:Vector3=pc.position
	var best:Vector3=here+pc.last_direction*7.
	var locked:=0
	var speed:=42. if pc.temp_weapon=="shotgun" else 54.
	_near.clear()
	for z in g.zombies.get_children():
		if z.hp<=0:continue
		var delta:Vector3=z.position-here
		var d:=delta.length()
		if d>19.6:continue
		_near.append(z)
		if d>16.9:continue
		var score:float=d
		if z.zombie_type=="runner":score*=.72
		if z.zombie_type=="colossus":score*=.68
		if z.zombie_type=="brute" and (z.telegraph>0. or z._rush_left>0.):score*=.62
		if z.get_instance_id()==_target_id:score*=.885
		if score>=nearest or not map.line_open(here,z.position,1.22):continue
		nearest=score
		locked=z.get_instance_id()
		best=z.position+z.velocity*clampf((d-1.33)/speed+.021,0.,.245)
		if profile=="casual":best+=Vector3(randf_range(-.38,.38),0,randf_range(-.38,.38))
	_target_id=locked
	var drum:=choose_barrel(nearest)
	if drum.is_finite():
		best=drum
		_lit=drum
		_avoid_until=tick+34
	elif is_instance_valid(_box) and not _box.spent and _box.fuse<0 and nearest>3.1 and map.line_open(here,_box.position,1.22):
		best=_box.position
	var offset:Vector3=best-here
	offset.y=0.
	if offset.length_squared()<15.5 and offset.length_squared()>.01:
		best=here+offset.normalized()*3.96
	_watching=locked!=0 or drum.is_finite() or is_instance_valid(_box)
	var motion:=InputEventMouseMotion.new()
	motion.position=g.camera.unproject_position(best+Vector3.UP*1.2)
	if film:
		var border:=root.get_visible_rect().size*.5
		var local:Vector2=motion.position-border
		local/=maxf(1.,maxf(absf(local.x)/(border.x-60),absf(local.y)/(border.y-60)))
		motion.position=local+border
		if pc.sight.is_finite() and not _first_play:
			motion.position=pc.sight.lerp(motion.position,.931 if nearest<3.4 else .812)
	root.push_input(motion,true)
	commands+=1
	if pc.sight.distance_to(motion.position)>4 and not bad_mouse:
		bad_mouse=true
		print("MOUSE VERIFY ",root.get_mouse_position()," ",motion.position)
	next_aim=tick+(12 if profile=="casual" else (2 if nearest<3.7 else 4))
	_first_play=false

func read_threats():
	_hazards.clear()
	_lanes.clear()
	if boss_alive() and g.boss.assault!="":
		var delay:float=g.boss.telegraph+(.60 if g.boss.assault=="投掷" else 0.)
		_hazards.append([g.boss.warning,g.boss.radius,delay])
	for projectile in g.bullets.get_children():
		if projectile.has_method("_slam") and is_instance_valid(projectile.rock):
			_hazards.append([projectile.target,projectile.extent,projectile.travel-projectile.age])
	for z in _near:
		if not is_instance_valid(z) or z.hp<=0 or z.zombie_type!="brute":continue
		if z.telegraph>0. or z._rush_left>.0:
			_lanes.append([z.position,z.rush_dir])
	if tick<_avoid_until:_hazards.append([_lit,5.18,.26])
	for p in g.caches:
		if p.spent:
			var id:int=p.get_instance_id()
			if not _marked_items.has(id):
				_marked_items[id]=true
				if p.payload<0:
					_blast_count+=1
					mark("barrel  "+str(p.position.snapped(Vector3.ONE*.1)))
				else:
					_crates+=1
					mark("crate  "+str(p.position.snapped(Vector3.ONE*.1)))
					_seek_until=0
			continue
		if p.fuse>=0. and p.payload<0 and pc.position.distance_to(p.position)<8.:
			_hazards.append([p.position,5.15,p.fuse])


# Probe short walkable arcs and avoid the *committed* landing position.
# This does not alter any body, collision mask, cooldown or health value.
func plan(base:Vector3)->Vector3:
	var here:Vector3=pc.position
	var giant:=boss_alive()
	var distance:float=here.distance_to(g.boss.position) if giant else INF
	var orbit:bool=giant and distance<11.6 and map.line_open(here,g.boss.position,1.22)
	var danger:=not _hazards.is_empty() or not _lanes.is_empty()
	var crowd:Array=[]
	for z in _near:
		if not is_instance_valid(z) or z.hp<=0:continue
		if here.distance_squared_to(z.position)<34.7:crowd.append(z)
	if not danger and not orbit and crowd.is_empty() and time_stuck<.29:return base
	if danger:_dodge_ticks+=5
	var best:=-INF
	var best_dir:=base
	var running:float=6.35*(1.+pc.move_speed_bonus)
	var range_goal:=5.18 if pc.temp_weapon=="shotgun" else 7.24
	var away:Vector3=(here-g.boss.position).normalized() if giant else Vector3.ZERO
	var lateral:=away.cross(Vector3.UP)*_side
	var n:=16 if giant or danger else 10
	for i in range(-1,n):
		var dir:=base if i==-1 else Vector3(sin(i*TAU/n),0,cos(i*TAU/n))
		if dir.length_squared()<.5:continue
		var score:=dir.dot(_move)*1.16+dir.dot(base)*(.11 if orbit else 5.3)
		var travel:=0.
		for reach:float in [.55,1.21,2.05,2.93,3.82]:
			if not map.clear(map.cell_at(here+dir*reach)):break
			travel=reach
		if travel<.5:
			if i>=0 and time_stuck<.32:continue
			travel=.43
			score-=1.28
		if not map.line_open(here,here+dir*travel):
			if i>=0:continue
			score-=2.
		var probe:=here+dir*travel
		score+=.64*travel
		if time_stuck>.32:score-=_move.dot(dir)*3.
		if orbit:
			var after:float=probe.distance_to(g.boss.position)
			score+=1.96*dir.dot(lateral)-1.32*absf(after-range_goal)
			if not map.line_open(probe,g.boss.position,1.22):score-=4.6
			if distance<3.8:score+=3.15*dir.dot(away)
			if g.phase==g.Phase.RETURN and probe.distance_to(g.exit_at)<6.2:score-=15.
		for z in crowd:
			var shift:Vector3=z.position-here
			var along:=clampf(dir.dot(shift),0.,travel)
			var clearance:=shift.distance_to(dir*along)
			var width:float=z.body_radius+1.04
			score-=maxf(0.,width-clearance)*2.86
			score-=maxf(0.,width+.42-probe.distance_to(z.position))*.82
		for v in _hazards:
			var centre:Vector3=v[0]
			var radius:float=v[1]+.59
			var predicted:=here+dir*minf(travel,maxf(.55,v[2]*running))
			var after:=predicted.distance_to(centre)
			score-=maxf(0.,radius-after)*11.6
			score+=minf(after,radius+.58)*1.72
			if here.distance_to(centre)>radius and after<radius:score-=4.58
		for lane in _lanes:
			var shift:Vector3=probe-lane[0]
			var advance:float=shift.dot(lane[1])
			if advance>-.29 and advance<10.4:
				var margin:=shift.distance_to(lane[1]*advance)
				score-=maxf(0.,1.65-margin)*9.46
		if score>best:
			best=score
			best_dir=dir
	if orbit and best_dir.dot(lateral)<-.64:_side*=-1.
	return best_dir

func move():
	if tick>=_reassess:
		_reassess=tick+5
		choose_goal()
		read_threats()
		_move=plan(course())
		if not _hazards.is_empty() or not _lanes.is_empty():next_refresh=0
	var right:Vector3=g.camera.global_basis.x
	var back:Vector3=g.camera.global_basis.z
	back.y=0
	var vx:=_move.dot(right)
	var vy:=_move.dot(back.normalized())
	for pair in [["move_right",vx],["move_left",-vx],["move_up",-vy],["move_down",vy]]:
		if pair[1]>.035:Input.action_press(pair[0],pair[1])
		else:Input.action_release(pair[0])
	if not _watching and not boss_alive() and g.phase!=g.Phase.HOLD and g.elapsed>6. and pc.stamina>17.:
		Input.action_press("sprint")
	else:Input.action_release("sprint")

func step():
	tick+=1
	record()
	if g.phase in [g.Phase.LOST,g.Phase.WON] or tick>=max_frames:
		finish_test()
		return
	if g.ui.screen=="upgrade":
		var delay:=.216
		if film:delay=2.27 if g.level<4 else 1.13
		if g.ui._time_here>=delay:pick_upgrade()
		return
	if g.ui.screen=="pause":press_key(KEY_ESCAPE)
	if film and not had_map and g.elapsed>2.:
		press_key(KEY_M)
		had_map=true
		mark("map")
	if g.ui.screen=="map":
		if g.ui._time_here>3.45:
			press_key(KEY_M)
			mark("map end")
		return
	if tick>=next_aim:aim()
	if pc.hp<pc.max_hp*(.58 if boss_alive() else .47) and pc.kit_count>0:
		press_key(KEY_F)
		mark("first aid")
	move()
	var moved:=last_place.distance_to(pc.position)
	steps+=minf(.2,moved)
	if moved<.025:time_stuck+=1./60.
	else:time_stuck=0.
	last_place=pc.position
	if time_stuck>1.3:
		print("STUCK ",pc.position, " vel ",pc.velocity," movement ", pc.get_position_delta()," requested ", Input.get_vector("move_left","move_right","move_up","move_down")," to ",goal," next ",grid[next] if next<grid.size() else Vector2.ZERO)
		missed+=1
		time_stuck=0.
		if missed>4:
			physics_frame.disconnect(step)
			quit(2)

