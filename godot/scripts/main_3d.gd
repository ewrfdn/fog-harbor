extends Node3D
## The search clock includes the trip to the quay. Boarding starts a separate six-minute defence.
enum Phase { INTRO, HUNT, RETURN, HOLD, WON, LOST }
const SEARCH_SECONDS:=18.*60.
const HOLD_SECONDS:=6.*60.
const DIFFICULTY_NAMES:=["简单","普通","困难","噩梦"]
const HP_MULT:=[1.,1.5,2.,2.]
const DENSITY_MULT:=[1.,1.2,1.5,1.5]
const SUPPLY_MULT:=[1.,1.,.5,0.]
const OPENING_SITES:=[
	Vector3(-10,0,2.9),Vector3(9.5,0,6.7),Vector3(12,0,.8),
	Vector3(1,0,11.6),Vector3(-6,0,15.2),Vector3(-12,0,8.6),
	Vector3(-3,0,10.1),Vector3(7,0,11.2),Vector3(-14,0,4),
]
const OFFSET:=Vector3(6.25,17.5,15.4)
const PICKUP_NAMES:=["急救包","霰弹枪","转管机枪"]
const UPGRADE_NAMES:={"shotgun_30s":"霰弹枪 · 30 秒","gatling_30s":"转管机枪 · 30 秒","fire_rate":"射速 +12.5%","damage":"子弹伤害 +10%","max_hp":"最大生命 +10%","hp_regen":"每秒恢复 +1%","move_speed":"移动速度 +5%"}
const REPORTS:=["保险丝","启动继电器","稳压器","燃油泵","点火线圈","传动皮带"]
@onready var town:RuinsMap3D=$RuinsMap3D
@onready var player:Player3D=$Player3D
@onready var camera:Camera3D=$Camera3D
@onready var zombies:Node3D=$Zombies
@onready var orbs:Node3D=$XpOrbs
@onready var bullets:Node3D=$Bullets
@onready var items:Node3D=$Pickups
@onready var vfx:Vfx3D=$Vfx3D
@onready var ui=$GameUI
var light_trails:=preload("res://scripts/firelight.gd").new()
var phase:=Phase.INTRO
var difficulty:=0
var _spawn_remainder:=0.
var time_left:=SEARCH_SECONDS
var elapsed:=0.
var kills:=0
var caches:Array[Node3D]=[]
var last_bang:=-1.
var level:=1
var xp:=0
var xp_needed:=56
var gears:Array[Dictionary]=[]
var supplies:Array[Dictionary]=[]
var found:=0
var exit_at:Vector3
var defence_at:Vector3
var target_id:=-1
var pinned:=-1
var route:=PackedVector2Array()
var destination:=Vector3.ZERO
var wave:=0
var failure:=""
var timed_out:=false
var zoom:=1.
var _next_spawn:=1.5
var _path_timer:=0.
var _stage_time:=0.
var _final_call:=false
var _quay_seen:=false
var _alerted:=false
var titans_down:=0
var guarded_gear:=-1
var guardian_slain:=false
var encounters:=[false,false,false]
var boss
var _pending:=0
var _cam_target:=Vector3.ZERO
var _shake:=0.
var _jolt_amount:=0.
var _jolt_phase:=0.
var _hit_snd:=0.
var _menu_clock:=0.
var _heavy_timer:=0.
var _hold_wave_bonus:=0
var _ambush:=0
var _guarded:={}
var _intro_figures:Node3D
var _intro_key:OmniLight3D
var _cover_place:=Vector3(-4.32,1.71,4.42)
var _cover_yaw:=-.882
var _cover_depth:=2.44
var _prefs:=ConfigFile.new()
var display_modes:=preload("res://scripts/display_modes.gd").new()
var combat_shake:=true
static var restart_difficulty:=-1
var film
var film_time:=0.
var film_started:=false
var _film_frozen:=false
var _latency:=0.
var _sync_in:=0.
var _film_rate:=1.
var clean_frame:=false
var lift_time:=0.
var lift_lamp:OmniLight3D

func _ready() -> void:
	get_tree().paused=false
	process_mode=Node.PROCESS_MODE_ALWAYS
	for child in [player,zombies,orbs,bullets,items]:
		child.process_mode=Node.PROCESS_MODE_PAUSABLE
	_load_settings()
	get_window().size_changed.connect(_viewport_changed)
	player.position=town.point(town.data.start)
	player._body.rotation.y=-.263
	player.aim=Vector3.BACK.rotated(Vector3.UP,-.263)
	player.previous_aim=player.aim
	player.reset_physics_interpolation()
	exit_at=town.point(town.data.exits[0])
	defence_at=town.point(town.data.defence)
	player.bullet_spawn_requested.connect(_bullet)
	player.camera_shake_requested.connect(func(value:float): _shake=maxf(_shake,value))
	player.player_died.connect(func():finish(false,"感染者突破了防线"))
	player.wounded.connect(_hurt)
	vfx.set_sources(town.data.steam)
	add_child(light_trails)
	player.shot.connect(_eject)
	AudioDesk.playing=false
	AudioDesk.defending=false
	AudioDesk.indoors=false
	ui.bind_game(self)
	if restart_difficulty>=0:
		difficulty=restart_difficulty
		restart_difficulty=-1
		start_run()
	else:
		_open_title()

func _viewport_changed() -> void:
	# Invalidate the pointer recorded in the previous canvas coordinate system.
	player.sight=Vector2.INF

func _load_settings() -> void:
	if not get_tree().root.has_meta("temporary_preferences"):
		_prefs.load("user://field.cfg")
	var saved:Variant=_prefs.get_value("game","difficulty",0)
	difficulty=saved if saved is int and saved>=0 and saved<DIFFICULTY_NAMES.size() else 0
	add_child(display_modes)
	display_modes.install(get_window(),_prefs)
	combat_shake=_prefs.get_value("camera","shake",true)
	player.auto_fire=_prefs.get_value("control","automatic",true)
	AudioDesk.muted=_prefs.get_value("audio","muted",false)
	AudioDesk.volume=clampf(_prefs.get_value("audio","volume",.56),0,1)
	zoom=clampf(_prefs.get_value("camera","zoom",1.),.74,1.26)
	set_quality(_prefs.get_value("video","high",true))

func set_difficulty(index:int) -> void:
	if ui.screen!="title" or phase!=Phase.INTRO or index<0 or index>=DIFFICULTY_NAMES.size():return
	difficulty=index
	save_settings()

func set_quality(high:bool) -> void:
	var environment:Environment=town.get_node("WorldEnvironment").environment
	environment.ssr_enabled=high
	for key in ["CityTarmac","CityStripe"]:
		if Foundry.surfaces.has(key):Foundry.surfaces[key].set_shader_parameter("economy",not high)
	environment.ssao_enabled=high
	environment.volumetric_fog_enabled=high
	player._torch.shadow_enabled=high
	vfx.enabled=true
	_prefs.set_value("video","high",high)
	display_modes.refresh_quality()

func save_settings() -> void:
	_prefs.set_value("game","difficulty",difficulty)
	_prefs.set_value("audio","muted",AudioDesk.muted)
	_prefs.set_value("audio","volume",AudioDesk.volume)
	_prefs.set_value("control","automatic",player.auto_fire)
	_prefs.set_value("camera","zoom",zoom)
	_prefs.set_value("camera","shake",combat_shake)
	if not get_tree().root.has_meta("temporary_preferences"):
		_prefs.save("user://field.cfg")

func _open_title() -> void:
	phase=Phase.INTRO
	camera.far=136.
	town.set_backdrop(true)
	get_tree().paused=true
	town.preview=true
	player.hide()
	items.hide()
	ui.open("title")
	_prepare_cover()
	_title_view(0.)

func _prepare_cover() -> void:
	if is_instance_valid(_intro_figures):_intro_figures.free()
	_intro_figures=Node3D.new()
	add_child(_intro_figures)
	_intro_figures.position=Vector3(_cover_place.x,0,_cover_place.z)
	_intro_figures.rotation.y=_cover_yaw
	var lead:=Foundry.make("Ranger")
	_intro_figures.add_child(lead)
	for part in ["Flash","Gatling","Shotgun"]:lead.find_child(part,true,false).hide()
	lead.position=Vector3(1.06,.075,-_cover_depth)
	lead.rotation.y=PI+.414
	lead.get_node("RangerThighL").rotation.x=.35
	lead.get_node("RangerThighR").rotation.x=-.23
	_intro_key=OmniLight3D.new()
	_intro_key.position=Vector3(2.78,2.74,-3.37)
	_intro_key.light_color=Color("acd4ee")
	_intro_key.light_energy=1.64
	_intro_key.omni_range=5.7
	_intro_key.light_volumetric_fog_energy=.19
	_intro_figures.add_child(_intro_key)
	var far_light:=OmniLight3D.new()
	far_light.position=Vector3(-.37,2.12,-8.11)
	far_light.light_color=Color("f28d66")
	far_light.light_energy=2.13
	far_light.omni_range=6.9
	_intro_figures.add_child(far_light)
	for entry in [["Patient",-.18,-6.28],["Deputy",2.44,-8.54],["Drifter",-3.79,-10.91],["Runner",-1.68,-8.31],["Clerk",8.3,-13.91],["Rigger",-2.15,-12.14],["Brute",-.87,-11.16]]:
		var model:=Foundry.make(entry[0])
		model.position=Vector3(entry[1],.07,entry[2])
		model.rotation.y=atan2(1.-model.position.x,-model.position.z)
		model.scale=Vector3.ONE*(1.51 if entry[0]=="Brute" else 1.)
		_intro_figures.add_child(model)
		var contact:=Foundry.make("Contact")
		model.add_child(contact)
		contact.position.y=.044

func _title_view(dt:float) -> void:
	_menu_clock+=dt*.24
	var angle:=_cover_yaw
	var forward:=Vector3.FORWARD.rotated(Vector3.UP,angle)
	var right:=Vector3.RIGHT.rotated(Vector3.UP,angle)
	var aim:=_cover_place+forward*9.-Vector3.UP*.83
	camera.fov=49.
	camera.position=_cover_place+right*(.22*sin(_menu_clock))+Vector3.UP*(.093*cos(_menu_clock))
	camera.look_at(aim)
	var i:=0
	for actor in _intro_figures.get_children():
		if actor is Light3D:continue
		var base:=str(actor.name)
		var torso:Node3D=actor.get_node(base+"Spine")
		var t:=_menu_clock*6.7+float(i*5)
		torso.rotation.x=(-.062+.018*sin(t)) if i==0 else (.38+.094*sin(t))
		torso.rotation.y=.08*sin(t*.51)
		if i>0:
			torso.rotation.z=.16*sin(t*.7)
			torso.get_node(base+"ArmL").rotation.x=-.856+.246*sin(t)
			torso.get_node(base+"ArmR").rotation.x=-.563-.36*sin(t)
			torso.get_node(base+"Head").rotation.x=-.32
			torso.get_node(base+"Head").rotation.z=.27*sin(.7*t)
			actor.get_node(base+"ThighL").rotation.x=.277*signf(cos(i*2.1))
			actor.get_node(base+"ThighR").rotation.x=-.333*signf(cos(i*2.1))
		i+=1
	town.follow(aim)
	vfx.track(aim,false)

func play_intro() -> void:
	if phase!=Phase.INTRO or is_instance_valid(film):return
	_place_pickups()
	_run_film(preload("res://scripts/prologue.gd").new(),"arrival")

func _run_film(stage,track:String) -> void:
	film_time=0.
	_film_frozen=false
	film_started=false
	_sync_in=.25
	_film_rate=1.
	film=stage
	add_child(film)
	film.setup(self)
	ui.open("cinema")
	get_tree().paused=true
	film.set_meta("track",track)

func skip_film() -> void:
	if not is_instance_valid(film):return
	AudioDesk.film("")
	if phase==Phase.INTRO:
		film.release()
		film=null
		start_run()
		ui.fade=.40
	else:
		film.frame_at(film.RUN)
		film_time=film.RUN
		ui.open("lost" if timed_out else "won")
		AudioDesk.play("fail" if timed_out else "win",-7.)

func start_run() -> void:
	_place_pickups()
	get_tree().paused=false
	if is_instance_valid(_intro_figures):_intro_figures.queue_free()
	player.show()
	player._torch.look_at(player.position+player.aim*8.-Vector3.UP*.42)
	items.show()
	town.preview=false
	town.set_backdrop(false)
	camera.far=82.
	phase=Phase.HUNT
	AudioDesk.playing=true
	AudioDesk.play("gear",-8,.71)
	player.previous_aim=player.aim
	player.reset_physics_interpolation()
	_cam_target=player.position
	camera.fov=42.5*zoom
	_update_camera(0.)
	_update_path()
	ui.open("play")
	ui.notice("集齐六件零件，赶到六码头闸机",Color("ffcc7a"),4.)
	AudioDesk.speak("start")
	for pos in OPENING_SITES.slice(0,roundi(6*DENSITY_MULT[difficulty])):
		_spawn("walker",town.place(Vector2(town.nearest_cell(player.position+pos))*town.CELL))

# Sample by payload so a repeating map pattern cannot eliminate an entire
# weapon type. Carry rounding across types and keep the original spawn order.
func _stocked(rows:Array,first_kind:int) -> Array:
	var fraction:float=SUPPLY_MULT[difficulty]
	if fraction==1.:return rows
	var keep:={}
	var n:=0
	for kind in range(first_kind,first_kind+PICKUP_NAMES.size()):
		for i in rows.size():
			if int(rows[i][0])!=kind:continue
			if roundi((n+1)*fraction)>roundi(n*fraction):keep[i]=true
			n+=1
	var result:=[]
	for i in rows.size():
		if int(rows[i][0])<first_kind or keep.has(i):result.append(rows[i])
	return result

func _place_pickups() -> void:
	# The intro shows these objects before handing over to the player.
	# A direct restart skips the intro and builds them here instead.
	if not gears.is_empty():return
	if SUPPLY_MULT[difficulty]==0.:player.kit_count=0
	for id in range(6):
		var spots:Array=town.data.gears.filter(func(v):return int(v[0])==id)
		var pos:=town.point(spots.pick_random())
		var model:=Foundry.make("Cog")
		items.add_child(model)
		model.position=pos+Vector3.UP*.97
		model.reset_physics_interpolation()
		var lamp:=OmniLight3D.new()
		lamp.omni_range=4.4
		lamp.light_energy=4.7
		lamp.light_color=Color("ffa62e")
		model.add_child(lamp)
		gears.append({"id":id,"pos":pos,"mesh":model,"got":false})
	for item:Array in _stocked(town.data.supplies,0):
		drop_kit(int(item[0]),town.point(item))
	# Props use 0 for barrels and 1..3 for breakable supply crates.
	for entry:Array in _stocked(town.data.get("props",[]),1):
		var cache:=preload("res://scripts/street_cache.gd").new()
		cache.install(self,entry)
		items.add_child(cache)
		caches.append(cache)

func drop_kit(kind:int,point:Vector3) -> void:
	var model:=Foundry.make(["Medic","Shells","Ammo"][kind])
	model.position=point+Vector3.UP*.095
	model.rotation.y=randf_range(-.38,.38)
	items.add_child(model)
	model.reset_physics_interpolation()
	supplies.append({"pos":point,"mesh":model,"kind":kind,"used":false})

func _process(dt:float) -> void:
	if ui.screen=="lift":
		if not _film_frozen:
			lift_time+=dt
			if lift_time>=6.:_arrive_roof()
			else:_lift_frame(lift_time)
		return
	if is_instance_valid(film):
		if ui.screen=="cinema" and not _film_frozen:
			if not film_started:
				film_started=true
				AudioDesk.film(film.get_meta("track"))
				if AudioDesk.score and Engine.get_write_movie_path().is_empty():
					_latency=AudioServer.get_output_latency()
			else:
				film_time+=dt*_film_rate
				_sync_in-=dt
				if _sync_in<=0.:
					_sync_in=.20
					_film_rate=1.
					var score_node:=AudioDesk.score
					if score_node and score_node.playing and Engine.get_write_movie_path().is_empty():
						var cue:=score_node.get_playback_position()+AudioServer.get_time_since_last_mix()-_latency
						# Ease a late scene back into sync without skipping helicopter
						# poses, moving backwards or polling the audio driver every frame.
						_film_rate+=clampf((cue-film_time-.023)*1.25,0.,.09)
			film.frame_at(film_time)
			if film_time>=film.RUN:skip_film()
		return
	if phase==Phase.INTRO:
		_title_view(dt)
		return
	if phase==Phase.WON:return
	if get_tree().paused:return
	if phase==Phase.HOLD:
		if time_left<15. and not _final_call:
			_final_call=true
			ui.notice("救援机已到上空，坚持到着陆",Color("82e7cc"),4.)
			AudioDesk.play("gear",-6,.55)
			AudioDesk.speak("final")
	_update_camera(dt)

# Only the moving, physics-driven branches interpolate. The camera, rain, HUD
# and film rig update directly at render cadence and never interpolate twice.
static func rendered_position(actor:Node3D) -> Vector3:
	if not actor.is_inside_tree():return actor.position
	if not Engine.is_in_physics_frame() and actor.is_physics_interpolated_and_enabled():
		return actor.get_global_transform_interpolated().origin
	return actor.global_position

func _update_camera(dt:float) -> void:
	var subject:=rendered_position(player)
	var heading:=player.aim
	if player.is_physics_interpolated_and_enabled() and not Engine.is_in_physics_frame():
		heading=player.previous_aim.lerp(heading,clampf(Engine.get_physics_interpolation_fraction(),0.,1.))
	var look:=subject+heading*.76
	_cam_target=_cam_target.lerp(look,1.-exp(-dt*9.7))
	# A short, damped kick per shot. Independent of the render rate and the
	# gameplay RNG, with no fresh random camera rotation between adjacent frames.
	_jolt_phase=fmod(_jolt_phase+dt,16.)
	_jolt_amount=lerpf(_jolt_amount,_shake,1.-exp(-dt*56.)) if combat_shake else 0.
	var noise:=Vector3(sin(_jolt_phase*TAU*8.5),.42*cos(_jolt_phase*TAU*10.5),.81*cos(_jolt_phase*TAU*7.))*_jolt_amount
	_shake*=exp(-dt*18.)
	camera.fov=lerpf(camera.fov,42.5*zoom,clampf(dt*10.,0,1))
	camera.position=_cam_target+OFFSET+noise
	camera.look_at(_cam_target+Vector3.UP*.62)
	town.follow(subject)
	vfx.track(subject,town.interior>=0)
	AudioDesk.indoors=town.interior>=0

func _physics_process(delta:float) -> void:
	if get_tree().paused or phase in [Phase.INTRO,Phase.WON,Phase.LOST]:return
	elapsed+=delta
	_stage_time+=delta
	_hit_snd-=delta
	time_left=maxf(0.,time_left-delta)
	if time_left<=0.00001:
		timed_out=phase==Phase.HUNT and found<6
		finish(phase==Phase.HOLD,"未能在 18 分钟内收齐零件，城区已毁" if timed_out else "港口封锁，未能及时抵达闸机")
		return
	if time_left<60 and not _alerted and phase!=Phase.HOLD:
		_alerted=true
		ui.notice("最后一分钟，闸机即将封闭",Color("ff7354"))
		AudioDesk.play("alarm",-7)
		AudioDesk.speak("warning")
	_pickups(delta)
	if phase==Phase.HUNT and player.position.distance_to(exit_at)<6.4 and not _quay_seen:
		ui.notice("闸机仍锁定，还缺 %d 件零件"%(6-found),Color("ff885e"))
		_quay_seen=true
	if phase==Phase.RETURN and player.position.distance_to(exit_at)<4.52:
		begin_hold(true)
		return
	if phase==Phase.HOLD:
		_defence_director()
	else:
		_path_timer-=delta
		if _path_timer<=0:
			_path_timer=.47
			_update_path()
	_next_spawn-=delta
	if _next_spawn<=0:_spawn_tick()
	if _pending>0 and not get_tree().paused:_choose()

func _pickups(dt:float) -> void:
	for gear in gears:
		if gear.got:continue
		var model:Node3D=gear.mesh
		model.rotation=Vector3(.78,elapsed*1.96,0)
		model.position.y=1.+sin(elapsed*3.5)*.13
		var distance:=player.position.distance_to(gear.pos)
		if distance<35. and distance>27. and not _guarded.has(gear.id):
			_guarded[gear.id]=true
			var guards:=_scaled_batch(5)
			for n in guards:
				var wanted:Vector3=gear.pos+Vector3.FORWARD.rotated(Vector3.UP,n*TAU/guards)*randf_range(2.77,6.4)
				var guard_pos:=town.place(Vector2(town.nearest_cell(wanted))*town.CELL)
				if not town.clear(town.cell_at(guard_pos)) or player.position.distance_to(guard_pos)<21:continue
				_spawn("brute" if n==0 and found>=2 else ("runner" if n==2 else "walker"),guard_pos)
		if distance>4.75:continue
		if not town.line_open(player.position,gear.pos):continue
		if found==2:
			if guarded_gear<0:
				_summon(0)
				if not encounters[0]:continue
				guarded_gear=gear.id
				pinned=gear.id
				_update_path()
				gear.mesh.get_child(0).light_color=Color("ff482a")
				ui.notice("第三件零件已锁定，先击杀断链者",Color("ff8253"),4.1)
				AudioDesk.speak("guard")
			if gear.id!=guarded_gear or not guardian_slain:continue
		if distance>1.64:continue
		gear.got=true
		model.hide()
		found+=1
		_ambush=3
		if found==3:guarded_gear=-1
		if found==6:_summon(1)
		if gear.id==pinned:pinned=-1
		AudioDesk.play("gear",-2,1.+found*.052)
		player.hp=minf(player.max_hp,player.hp+13.)
		_gain(34)
		if found==6:
			phase=Phase.RETURN
			town.set_gate(true)
			ui.notice("零件已集齐，前往东南角的六码头闸机",Color("81f4d6"),4.4)
			AudioDesk.speak("return")
		else:
			var report:String=REPORTS[gear.id]
			ui.notice("零件 %d / 6　%s"%[found,report],Color("ffcd70"),3.7)
			AudioDesk.speak("site%d"%gear.id)
		_update_path()
	for kit in supplies:
		if kit.used or player.position.distance_to(kit.pos)>1.29:continue
		if not town.line_open(player.position,kit.pos):continue
		if kit.kind==0:
			if player.kit_count>=Player3D.KIT_CAPACITY:continue
			player.kit_count+=1
		else:
			player.apply_upgrade("shotgun_30s" if kit.kind==1 else "gatling_30s")
		kit.used=true
		kit.mesh.hide()
		AudioDesk.play("pack",-5)
		ui.notice("急救包 +1　按 F 治疗" if kit.kind==0 else PICKUP_NAMES[kit.kind]+"已装备，持续 30 秒",Color("83efd4"))

func _update_path() -> void:
	if phase==Phase.HOLD:
		target_id=-1
		route.clear()
		return
	target_id=-1
	destination=exit_at
	if found<6:
		var best:=INF
		for gear in gears:
			if gear.got:continue
			var dist:=player.position.distance_to(gear.pos)
			if gear.id==pinned:dist=-1
			if dist<best:
				best=dist
				target_id=gear.id
				destination=gear.pos
	route=town.route(player.position,destination)

func set_pin(id:int) -> void:
	if guarded_gear>=0:return
	if phase!=Phase.HUNT or (id>=0 and (id>=gears.size() or gears[id].got)):return
	pinned=-1 if pinned==id else id
	_update_path()
	AudioDesk.play("tap",-6)

func begin_hold(ride:=false) -> void:
	if phase!=Phase.RETURN or found!=6:return
	phase=Phase.HOLD
	time_left=HOLD_SECONDS
	_stage_time=0
	_next_spawn=.69
	_spawn_remainder=0.
	_heavy_timer=0
	for root in [zombies,orbs,bullets]:
		for child in root.get_children():
			child.set_physics_process(false)
			child.queue_free()
	light_trails.clear()
	boss=null
	player.position=defence_at
	player.previous_aim=player.aim
	player.reset_physics_interpolation()
	player.hp=player.max_hp
	player.stamina=player.max_stamina
	if SUPPLY_MULT[difficulty]>0.:player.kit_count=maxi(1,player.kit_count)
	player.invulnerable=2.
	_cam_target=defence_at
	_shake=0.
	_jolt_amount=0.
	_update_path()
	_update_camera(0)
	ui.fade=0.
	AudioDesk.defending=true
	_defence_director()
	items.hide()
	if ride and DisplayServer.get_name()!="headless":
		# During the ride the rig owns the actor at render frequency.
		player.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
		player._flash_timer=0.
		player._fire.hide()
		player._torch.hide()
		player._rim.hide()
		player._stride=0.
		for limb in [player._left,player._right,player._shin_l,player._shin_r]:limb.rotation=Vector3.ZERO
		ui.open("lift")
		_film_frozen=false
		get_tree().paused=true
		AudioDesk.in_lift=true
		town.preview=true
		lift_time=0.
		lift_lamp=OmniLight3D.new()
		lift_lamp.light_color=Color("b5e3ff")
		lift_lamp.light_energy=7.
		lift_lamp.omni_range=7.
		add_child(lift_lamp)
		_lift_frame(0.)
	else:
		_arrive_roof()

func _lift_frame(t:float) -> void:
	var travel:=smoothstep(1.37,5.07,t)
	var rise:=travel*RuinsMap3D.ROOF_Y
	var cage:Node3D=town.get_node("Harbour/FreightLift")
	cage.position.y=rise
	var foot:=Vector3(128.,rise,181.5)
	player.position=foot
	player._body.rotation.y=0.
	player.reset_physics_interpolation()
	lift_lamp.position=foot+Vector3(.24,2.63,-1.23)
	var wide:=smoothstep(.92,4.9,t)
	var view:=foot+Vector3(2.6+wide*23.,2.13+4.*wide,-9.48-wide*18.)
	var target:=foot+Vector3(0.,1.29-2.3*wide,0.)
	camera.far=225.
	camera.fov=44.+wide*8.
	var panel:=t<1.35
	var reach:=smoothstep(.04,.48,t)*(1.-smoothstep(.65,1.27,t))
	var low:=1. if panel else 1.-smoothstep(4.4,5.,t)
	player._spine.rotation=Vector3(.03*low,0.,0.)
	player._spine.position.y=.927
	player._spine.get_node("RangerArmL").rotation=Vector3(.96*low-1.2*reach,0.,.06*low)
	player._spine.get_node("RangerArmR").rotation=Vector3(.86*low,0.,-.12*low)
	var gun:Node3D=player._guns[player.temp_weapon]
	gun.rotation=Vector3(1.1*low,.18*low,0.)
	gun.position=Vector3(.09+.23*low,.44+.034*low,.115+.042*low)
	lift_lamp.light_energy=1.42 if panel else 7.
	if t<1.35:
		# The six indicators go green when the generator comes up to speed.
		town.set_gate(t>=.47)
		player.position=Vector3(123.66,0.,148.90)
		player._body.rotation.y=-1.05
		player.reset_physics_interpolation()
		lift_lamp.position=Vector3(124.4,3.34,146.62)
		view=Vector3(120.67+.28*t,2.26,145.49+.48*t)
		target=Vector3(123.41,1.34,149.42)
		camera.fov=39.
	else:
		town.set_gate(true)
	if t>=5.1:
		var a:=smoothstep(5.1,6.,t)
		var deck:=defence_at+Vector3.UP*RuinsMap3D.ROOF_Y
		target=deck+Vector3.UP*.62
		view=deck+Vector3(24.,35.,34.).lerp(OFFSET,a)
		camera.fov=lerpf(50.,42.5*zoom,a)
		player.position=deck
		player.reset_physics_interpolation()
	camera.position=view
	camera.look_at(target)
	town.follow(player.position)
	vfx.track(player.position,false)
	vfx._splash.hide()

func _arrive_roof() -> void:
	if is_instance_valid(lift_lamp):lift_lamp.queue_free()
	AudioDesk.in_lift=false
	town.get_node("Harbour/FreightLift").position.y=RuinsMap3D.ROOF_Y
	town.set_floor(RuinsMap3D.ROOF_Y)
	player.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_ON
	player._torch.show()
	player._rim.show()
	town.preview=false
	player.position=defence_at
	player.reset_physics_interpolation()
	camera.far=160.
	camera.fov=42.5*zoom
	_update_camera(0.)
	get_tree().paused=false
	ui.open("play")
	ui.notice("守住楼顶停机坪六分钟，等待直升机",Color("ffad74"),4.)

func _defence_director() -> void:
	var next_wave:=clampi(1+int(_stage_time/60.),1,6)
	if wave==next_wave:return
	wave=next_wave
	if wave>=5:_summon(2)
	AudioDesk.play("alarm",-8,.83+wave*.05)
	if wave==1:
		AudioDesk.speak("hold")
	else:
		ui.notice("最后一分钟，救援机正在接近" if wave==6 else "第 %d 波感染者正向楼顶逼近"%wave,Color("ffad74"),4.)
		if wave in [3,5,6]:AudioDesk.speak("wave%d"%wave)
	if wave>1:
		player.hp=minf(player.max_hp,player.hp+15.)
		_hold_wave_bonus=wave


func heavy_site(offscreen:=false) -> Vector3:
	# Check shoulder clearance on each side of the broad body and prefer a
	# visible approach, accounting for connected streets and the isolated pier.
	var origin:=player.position
	var best:=-INF
	var where:=Vector3.INF
	var heading:=player.last_direction if player.velocity.length_squared()>3. else player.aim
	for ring in ([21.,25.] if offscreen else [10.5,14.,8.5,18.]):
		for n in 24:
			var axis:=heading.rotated(Vector3.UP,TAU*(float(n)+.5)/24.)
			var cell:=town.cell_at(origin+axis*float(ring))
			if not town.clear(cell):continue
			var is_deck:=cell.y>209
			if is_deck!=(phase==Phase.HOLD):continue
			var p:=town.place(Vector2(cell)*town.CELL)
			if offscreen and camera.is_position_in_frustum(p+Vector3.UP*1.5):continue
			var score:=axis.dot(heading)*1.36-.18*absf(float(ring)-10.5)
			if town.line_open(p,origin,1.1):score+=6.
			if camera.is_position_in_frustum(p+Vector3.UP*1.4):score+=1.44
			for adj in [Vector2i.UP,Vector2i.DOWN,Vector2i.LEFT,Vector2i.RIGHT]:
				if not town.clear(cell+adj):score-=1.35
			if score>best:
				best=score
				where=p
	return where

func _summon(index:int) -> void:
	if encounters[index]:return
	var at:=heavy_site()
	if not at.is_finite():at=town.spawn_site(player.position,phase==Phase.HOLD)
	if not at.is_finite():return
	encounters[index]=true
	# A player who escaped the first chase should never face two bosses at once.
	if is_instance_valid(boss) and boss.hp>0:
		boss.set_physics_process(false)
		boss.queue_free()
	boss=preload("res://scripts/colossus.gd").new()
	boss.prepare(self,index,at)
	boss.hit_taken.connect(_impact)
	boss.died.connect(_killed)
	zombies.add_child(boss)
	boss.reset_physics_interpolation()
	AudioDesk.play("colossus",-2.,1.-.07*index)
	_shake=.25

# Carry fractional enemies across small batches (e.g. five singles give six on normal).
func _scaled_batch(base:int) -> int:
	var exact:float=base*DENSITY_MULT[difficulty]+_spawn_remainder
	var count:=roundi(exact)
	_spawn_remainder=exact-count
	return count

func _spawn_tick() -> void:
	var final:=phase==Phase.HOLD
	var count:=zombies.get_child_count()
	var intensity:=clampf(.076*found+elapsed/920.,0.,1.)
	var cap:=int(25+22*intensity) if not final else (26+3*wave)
	cap=roundi(cap*DENSITY_MULT[difficulty])
	if final:
		var beat:=fmod(_stage_time,60.)
		_next_spawn=.93-.057*wave
		if beat>53 and wave<6:_next_spawn=2.4
	else:_next_spawn=1.27-.54*intensity
	if count>=cap:return
	var batch:=1
	if final:
		if randf()<.12+wave*.091:batch+=1
		if _hold_wave_bonus>0:
			batch+=2
			_hold_wave_bonus=0
	elif randf()<.21+.35*intensity:batch+=1
	if not final and _ambush>0:
		batch+=2
		_ambush-=1
	for j in mini(_scaled_batch(batch),cap-count):
		var spawn:=town.spawn_site(player.position,final,player.last_direction if player.velocity.length_squared()>3.0 else Vector3.ZERO)
		if not spawn.is_finite():continue
		if camera.is_position_in_frustum(spawn+Vector3.UP) and not final:
			if player.position.distance_to(spawn)<24:continue
		var kind:="walker"
		var roll:=randf()
		var brute_chance:=.058+.008*wave if final else .065*intensity
		if (roll<brute_chance or (final and wave>=3 and j==0 and _heavy_timer+9.<elapsed)) and elapsed>21 and _heavy_timer<=elapsed:
			kind="brute"
			_heavy_timer=elapsed+(7. if final else 14.)
		elif roll<brute_chance+(.165+.021*wave if final else .14+.12*intensity):
			kind="runner"
		_spawn(kind,spawn)

func _spawn(kind:String,where:Vector3) -> void:
	var z:=Zombie3D.new()
	var scale_factor:=.52+.079*wave if phase==Phase.HOLD else clampf(elapsed/1070.+found*.067,0,1.)
	z.setup(kind,where,player,town,scale_factor,HP_MULT[difficulty])
	z.hit_taken.connect(_impact)
	z.died.connect(_killed)
	zombies.add_child(z)
	z.reset_physics_interpolation()

func _eject(style:String) -> void:
	AudioDesk.play(style,-8.5 if style=="gatling" else -6.,randf_range(.943,1.045))
	vfx.eject(player.position,player.aim,style)
	light_trails.plume(player._fire.global_position,player.aim,style)

func _bullet(pos:Vector3,dir:Vector3,dmg:float,speed:float,kb:float,style:String) -> void:
	var b:=Bullet3D.new()
	b.setup(pos,dir,dmg,speed,kb,style)
	b.muzzle_drift=Basis(Vector3.UP,-b.rotation.y)*(player._fire.global_position-pos)
	b.muzzle_drift.z=0.
	b.struck.connect(vfx.impact)
	b.struck.connect(light_trails.strike)
	light_trails.tracer(pos,dir,player._fire.global_position,style)
	bullets.add_child(b)
	b.reset_physics_interpolation()

func _impact(pos:Vector3,_dmg:float,push:Vector3,kind:String) -> void:
	vfx.spawn_blood_burst(pos,push,5,kind in ["brute","colossus"])
	ui.hit=.11
	if _hit_snd<=0:
		_hit_snd=.075
		AudioDesk.play("impact",-7,randf_range(.82,1.13))

func _killed(pos:Vector3,value:int,kind:String,push:Vector3) -> void:
	kills+=1
	if kind=="colossus" and guarded_gear>=0:
		guardian_slain=true
		gears[guarded_gear].mesh.get_child(0).light_color=Color("ffbc41")
		ui.notice("封锁解除，拾取第三件零件",Color("a4efcb"),4.)
	var big:=kind in ["brute","colossus"]
	town.add_blood_splatter(pos,big,push)
	vfx.spawn_blood_burst(pos+Vector3.UP*1.13,Vector3.ZERO,13 if big else 7,big)
	var crystal:=XpOrb3D.new()
	crystal.setup(pos,value,player)
	crystal.collected.connect(_gain)
	orbs.add_child(crystal)
	crystal.reset_physics_interpolation()
	if kind=="brute":AudioDesk.play("howl2",-11,.59)

func _gain(amount:int) -> void:
	if phase in [Phase.LOST,Phase.WON]:return
	xp+=amount
	if amount!=34:AudioDesk.play("shard",-16,randf_range(.92,1.18))
	while xp>=xp_needed:
		xp-=xp_needed
		level+=1
		xp_needed=52+level*25+roundi(pow(level,1.24)*4.)
		_pending+=1

func _choose() -> void:
	_pending-=1
	get_tree().paused=true
	var pool:=UpgradeData.get_all_upgrades().filter(func(data):
		if data.id=="hp_regen":return player.hp_regen_rate<.0299
		if data.id=="move_speed":return player.move_speed_bonus<.29
		return true
	)
	pool.shuffle()
	AudioDesk.play("rank",-5)
	ui.offer(pool.slice(0,3))

func upgrade(id:String) -> void:
	if ui.screen!="upgrade":return
	player.apply_upgrade(id)
	ui.notice(UPGRADE_NAMES[id],Color("8cefd1"),2.1)
	if _pending>0:
		_choose()
	else:
		ui.open("play")
		get_tree().paused=false

func _hurt() -> void:
	ui.hurt=.48
	AudioDesk.play("hurt",-4)

func use_kit() -> void:
	if player.heal():
		ui.notice("已使用急救包",Color("9eefb4"))
		AudioDesk.play("pack",-5)
	else:
		ui.notice("没有急救包" if player.kit_count==0 else "生命值已满",Color("eee0bb"))

func pause(to:String) -> void:
	if phase not in [Phase.HUNT,Phase.RETURN,Phase.HOLD]:return
	if ui.screen=="upgrade":return
	get_tree().paused=to!="play"
	ui.open(to)
	if to=="play":save_settings()

func scorecard() -> Dictionary:
	var secured:=6 if phase==Phase.WON else maxi(0,wave-1)
	var points:=[kills*100,titans_down*2500,found*1000,secured*500,5000 if phase==Phase.WON else 0]
	var labels:=["击杀 × %d"%kills,"首领奖励 × %d"%titans_down,"零件 × %d"%found,"防守 × %d"%secured,"成功撤离"]
	var score:=0
	for value:int in points:score+=value
	return {"labels":labels,"points":points,"total":score}

func finish(win:bool,reason:="") -> void:
	if phase in [Phase.WON,Phase.LOST]:return
	phase=Phase.WON if win else Phase.LOST
	failure="" if win else reason
	AudioDesk.playing=false
	AudioDesk.defending=false
	get_tree().paused=true
	if win or timed_out:
		if win:
			town.set_floor(0.)
			player.position.y=RuinsMap3D.ROOF_Y
			camera.position.y+=RuinsMap3D.ROOF_Y
		camera.far=260.
		town.preview=true
		player.hide()
		bullets.hide()
		orbs.hide()
		items.hide()
		zombies.hide()
		light_trails.clear()
		ui.fade=0.
		_run_film(preload("res://scripts/airlift.gd").new(),"fallout" if timed_out else "departure")
	else:
		AudioDesk.play("fail",-2)
		ui.open("lost")
	save_settings()

func replay(title:=false) -> void:
	save_settings()
	AudioDesk.playing=false
	AudioDesk.film("")
	restart_difficulty=-1 if title else difficulty
	get_tree().paused=false
	get_tree().reload_current_scene.call_deferred()

func _notification(what:int) -> void:
	if what not in [NOTIFICATION_WM_WINDOW_FOCUS_IN,NOTIFICATION_WM_WINDOW_FOCUS_OUT,NOTIFICATION_WM_CLOSE_REQUEST]:return
	if not is_node_ready() or not is_instance_valid(ui):return
	if ui.screen in ["lift","cinema"] and Engine.get_write_movie_path().is_empty() and DisplayServer.get_name()!="headless" and not get_tree().root.has_meta("temporary_preferences"):
		if what in [NOTIFICATION_WM_WINDOW_FOCUS_OUT,NOTIFICATION_WM_WINDOW_FOCUS_IN]:
			_film_frozen=what==NOTIFICATION_WM_WINDOW_FOCUS_OUT
			if ui.screen=="lift":AudioDesk.in_lift=not _film_frozen
			if AudioDesk.score:AudioDesk.score.stream_paused=_film_frozen
	if what==NOTIFICATION_WM_WINDOW_FOCUS_OUT and is_node_ready() and ui.screen=="play":
		pause("pause")
	if what==NOTIFICATION_WM_CLOSE_REQUEST and is_node_ready():save_settings()

