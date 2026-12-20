extends CharacterBody3D
class_name Player3D

signal player_died
signal wounded
signal camera_shake_requested(amount:float)
signal bullet_spawn_requested(pos:Vector3,dir:Vector3,damage:float,speed:float,knockback:float,style:String)
signal shot(style:String)
const BASE_MOVE_SPEED:=6.35
const SPRINT_MULT:=1.58
const TEMP_WEAPON_DURATION:=30.
const KIT_CAPACITY:=3
const KIT_RECOVERY:=.6
const BASE_DAMAGE:=30.
const BASE_RATE:=5.6
const BASE_HP:=100.
var hp:=BASE_HP
var max_hp:=BASE_HP
var stamina:=100.
var max_stamina:=100.
var hp_regen_rate:=0.
var fire_rate_bonus:=0.
var damage_bonus:=0.
var move_speed_bonus:=0.
var temp_weapon:=""
var temp_weapon_timer:=0.
var is_sprinting:=false
var auto_fire:=true
var aim:=Vector3.FORWARD
var previous_aim:=Vector3.FORWARD
var invulnerable:=0.
var kit_count:=1
var shot_delay:=0.
var _exhausted:=false
var _recoil:=0.
var _step:=0.
var _flash_timer:=0.
var _flash_power:=0.
var _impact:=0.
var _body:Node3D
var _spine:Node3D
var _left:Node3D
var _right:Node3D
var _shin_l:Node3D
var _shin_r:Node3D
var _fire:Node3D
var _flash:=OmniLight3D.new()
var _torch:=SpotLight3D.new()
var _rim:=OmniLight3D.new()
var _guns:Dictionary
var _stride:=0.
var _step_sound:=0.
var last_direction:=Vector3.FORWARD
var sight:=Vector2.INF
var _manual_trigger:=false

func release_trigger() -> void:
	_manual_trigger=false

func _unhandled_input(event:InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
		_manual_trigger=event.pressed

func _input(event:InputEvent) -> void:
	if event is InputEventMouseMotion or event is InputEventMouseButton:
		sight=event.position

func _ready() -> void:
	collision_layer=2
	collision_mask=1|4|8
	motion_mode=MOTION_MODE_FLOATING
	var cs:=CollisionShape3D.new()
	var cap:=CapsuleShape3D.new()
	cap.radius=.414
	cap.height=1.87
	cs.shape=cap
	cs.position.y=.935
	add_child(cs)
	_body=Foundry.make("Ranger")
	_body.position.y=.084
	add_child(_body)
	_spine=_body.get_node("RangerSpine")
	_left=_body.get_node("RangerThighL")
	_right=_body.get_node("RangerThighR")
	_shin_l=_left.get_node("RangerShinL")
	_shin_r=_right.get_node("RangerShinR")
	_fire=_spine.get_node("Flash")
	_fire.hide()
	_guns={"":_spine.get_node("Rifle"),"shotgun":_spine.get_node("Shotgun"),"gatling":_spine.get_node("Gatling")}
	_set_weapon()
	var shadow:=Foundry.make("Contact")
	shadow.position.y=.097
	add_child(shadow)
	_flash.omni_range=6.82
	_flash.light_color=Color("ffc67a")
	_flash.light_energy=0
	_flash.light_specular=.23
	_flash.light_volumetric_fog_energy=.09
	_fire.add_child(_flash)
	_torch.light_color=Color("ffeaca")
	_torch.light_energy=15.
	_torch.spot_range=17.
	_torch.spot_angle=24.
	_torch.spot_attenuation=1.57
	_torch.spot_angle_attenuation=.85
	_torch.light_specular=.11
	_torch.light_volumetric_fog_energy=.87
	_torch.position.y=1.78
	_torch.shadow_enabled=true
	_torch.shadow_bias=.052
	add_child(_torch)
	_rim.light_color=Color("cde5fa")
	_rim.position=Vector3(.32,2.75,.93)
	_rim.omni_range=5.6
	_rim.light_energy=2.9
	_rim.light_volumetric_fog_energy=.04
	_rim.light_specular=.08
	add_child(_rim)
	_body.rotation.y=PI

func _physics_process(delta:float) -> void:
	if hp<=0:return
	var cam:=get_viewport().get_camera_3d()
	if cam==null:return
	previous_aim=aim
	var mouse:=sight if sight.is_finite() else get_viewport().get_mouse_position()
	var point:Variant=Plane(Vector3.UP,1.2).intersects_ray(cam.project_ray_origin(mouse),cam.project_ray_normal(mouse))
	if point!=null:
		var diff:Vector3=point-global_position
		diff.y=0
		if diff.length_squared()>.012:aim=diff.normalized()
	var input:=Input.get_vector("move_left","move_right","move_up","move_down")
	var direction:=cam.global_basis.x*input.x+Vector3(cam.global_basis.z.x,0,cam.global_basis.z.z).normalized()*input.y
	is_sprinting=Input.is_action_pressed("sprint") and direction.length_squared()>.1 and not _exhausted
	if is_sprinting:
		stamina=maxf(0,stamina-delta*29)
		if stamina<=0:
			_exhausted=true
			is_sprinting=false
	else:
		stamina=minf(max_stamina,stamina+delta*22)
		if stamina>28:_exhausted=false
	velocity=direction*BASE_MOVE_SPEED*(1.+move_speed_bonus)*(SPRINT_MULT if is_sprinting else 1.)
	move_and_slide()
	global_position.y=0
	var moving:=get_position_delta().length_squared()>.0001
	if moving:last_direction=direction.normalized()
	_animate(delta,moving)
	if temp_weapon!="":
		temp_weapon_timer=maxf(0,temp_weapon_timer-delta)
		if temp_weapon_timer<=0:
			temp_weapon=""
			_set_weapon()
	var firing:=not is_sprinting and (auto_fire or _manual_trigger)
	if shot_delay>0:shot_delay-=delta
	if not firing:shot_delay=maxf(0,shot_delay)
	invulnerable=maxf(0,invulnerable-delta)
	hp=minf(max_hp,hp+max_hp*hp_regen_rate*delta)
	while firing and shot_delay<=0:
		_fire_weapon()

func _animate(dt:float,moving:bool) -> void:
	var yaw:=atan2(aim.x,aim.z)
	_body.rotation.y=lerp_angle(_body.rotation.y,yaw,1.-exp(-dt*29.))
	_torch.position=Vector3.UP*1.86+aim*.46
	_torch.look_at(global_position+aim*9.-Vector3.UP*.42,Vector3.UP)
	_stride=move_toward(_stride,(.84 if is_sprinting else .56) if moving else 0.,dt*4.6)
	_step+=dt*(17. if is_sprinting else 12.) if moving else 0.
	var side:=last_direction.rotated(Vector3.UP,-_body.rotation.y)
	var swing:=_stride*sin(_step)
	_left.rotation=Vector3(swing*side.z,0,swing*side.x)
	_right.rotation=-_left.rotation
	_shin_l.rotation.x=maxf(0.,-cos(_step))*_stride*.92
	_shin_r.rotation.x=maxf(0.,cos(_step))*_stride*.92
	_spine.position.y=.927+.054*absf(sin(_step))*_stride
	_spine.rotation.x=lerpf(_spine.rotation.x,(.227 if is_sprinting else .021)-_recoil-_impact,dt*15.)
	_spine.rotation.z=cos(_step)*_stride*.061
	_step_sound-=dt
	if moving and _step_sound<=0:
		_step_sound=.19 if is_sprinting else .27
		AudioDesk.play("step",-16,randf_range(.86,1.18))
	_recoil=move_toward(_recoil,0,dt*1.23)
	_impact=move_toward(_impact,0,dt*1.83)
	_flash_timer=maxf(_flash_timer-dt,0)
	_fire.visible=_flash_timer>.013
	_flash.light_energy=_flash_power*smoothstep(.0,.062,_flash_timer)
	_guns[temp_weapon].position.z=.115-_recoil*.68

func _fire_weapon() -> void:
	var style:=temp_weapon if temp_weapon!="" else "rifle"
	var shotgun:=style=="shotgun"
	var rotary:=style=="gatling"
	var rate:float=2.65 if shotgun else (18.6 if rotary else BASE_RATE)
	shot_delay+=1./(rate*(1.+fire_rate_bonus))
	_body.rotation.y=atan2(aim.x,aim.z)
	_recoil=.185 if shotgun else (.052 if rotary else .097)
	_flash_timer=.092 if shotgun else (.055 if rotary else .076)
	_flash_power=16. if shotgun else (6.35 if rotary else 11.8)
	_flash.light_energy=_flash_power
	_fire.visible=true
	_fire.rotation.z=randf_range(-PI,PI)
	_fire.scale=Vector3.ONE*(1.17 if shotgun else (.71 if rotary else .79))
	_fire.position.z=1.66 if rotary else 1.4
	camera_shake_requested.emit(.19 if shotgun else (.05 if rotary else .057))
	var dmg:=BASE_DAMAGE*(1.+damage_bonus)*(1.3 if shotgun else (.82 if rotary else 1.))
	for j in range(8 if shotgun else 1):
		var angle:=randf_range(-.014,.014)
		if shotgun:angle+=(float(j)/7.-.5)*.53
		if rotary:angle*=5.
		# Start at the shoulder. The first swept segment checks enemies pressed against the gun.
		bullet_spawn_requested.emit(global_position+Vector3.UP*1.22,aim.rotated(Vector3.UP,angle),dmg,42. if shotgun else 54.,7. if shotgun else 3.8,style)
	shot.emit(style)

func take_damage(amount:float) -> void:
	if invulnerable>0 or hp<=0:return
	hp=maxf(0,hp-amount)
	invulnerable=.64
	_impact=.34
	camera_shake_requested.emit(.32)
	wounded.emit()
	if hp<=0:player_died.emit()

func can_heal() -> bool:
	return kit_count>0 and hp<=max_hp-.5

func heal() -> bool:
	if not can_heal():return false
	kit_count-=1
	hp=minf(max_hp,hp+max_hp*KIT_RECOVERY)
	return true

func apply_upgrade(id:String) -> void:
	match id:
		"shotgun_30s","gatling_30s":
			temp_weapon=id.get_slice("_",0)
			temp_weapon_timer=TEMP_WEAPON_DURATION
			_set_weapon()
		"fire_rate":fire_rate_bonus+=.125
		"damage":damage_bonus+=.10
		"max_hp":
			var added:=BASE_HP*.10
			max_hp+=added
			hp+=added
		"hp_regen":hp_regen_rate+=.01
		"move_speed":move_speed_bonus+=.05

func _set_weapon() -> void:
	shot_delay=0.
	_flash_timer=0.
	_recoil=0.
	_fire.hide()
	_flash.light_energy=0.
	for key:String in _guns:
		_guns[key].position.z=.115
		_guns[key].visible=key==temp_weapon

func get_active_weapon_name() -> String:
	return "霰弹枪" if temp_weapon=="shotgun" else ("转管机枪" if temp_weapon=="gatling" else "突击步枪")

