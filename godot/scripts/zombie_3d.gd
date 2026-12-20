extends CharacterBody3D
class_name Zombie3D

signal died(pos:Vector3,xp_value:int,zombie_type:String,push:Vector3)
signal hit_taken(pos:Vector3,damage:float,knockback:Vector3,zombie_type:String)

var zombie_type:="walker"
var max_hp:=52.
var hp:=52.
var move_speed:=2.1
var contact_damage:=13.
var xp_value:=14
var body_radius:=.413
var target_player:Player3D
var town:RuinsMap3D
var _skin:Node3D
var _torso:Node3D
var _limbs:Array[Node3D]=[]
var _stride:=0.
var _walk_weight:=0.
const RUSH_SPEED:=12.6
const RUSH_DURATION:=.78
const RUSH_HALF_WIDTH:=1.06
var _cooldown:=0.
var _hit:=0.
var _kick:=Vector3.ZERO
var _course:=PackedVector2Array()
var _nav_clock:=0.
var _cursor:=0
var _alive:=true
var _windup:=0.
var _gait:=1.
var _scale:=1.
var _stuck:=0.
var _turn_dir:=1.
var _rush_cd:=1.5
var _rush_left:=0.
var telegraph:=0.
var rush_dir:=Vector3.FORWARD
var _offset:=0.
var variant:=""

func setup(kind:String,p:Vector3,player:Player3D,world:RuinsMap3D,progress:float,hp_mult:=1.) -> void:
	town=world
	target_player=player
	position=p
	zombie_type=kind
	_stride=randf_range(0,TAU)
	_turn_dir=1 if randf()>.5 else -1
	_gait=randf_range(.918,1.065)
	match kind:
		"runner":
			max_hp=39.
			move_speed=Player3D.BASE_MOVE_SPEED*1.5
			contact_damage=10
			xp_value=20
			body_radius=.364
			_scale=.94
		"brute":
			max_hp=198.
			move_speed=1.77
			contact_damage=24.
			xp_value=54
			body_radius=.605
			_scale=1.48
		_:
			move_speed=2.17
	# The red runner stays just below an unbuffed sprint, even in the final wave.
	if kind!="runner":move_speed*=_gait*(1.+progress*.23)
	_rush_cd=randf_range(.4,1.9)
	_offset=randf_range(-1.,1.)
	max_hp*=(1.+progress*.58)*hp_mult
	contact_damage*=1.+progress*.19
	hp=max_hp

func _ready() -> void:
	collision_layer=4
	collision_mask=1|2|4|8
	motion_mode=MOTION_MODE_FLOATING
	var c:=CollisionShape3D.new()
	var shape:=CapsuleShape3D.new()
	shape.radius=body_radius
	shape.height=1.83*_scale
	c.shape=shape
	c.position.y=shape.height*.5
	add_child(c)
	var key:=zombie_type.capitalize()
	if zombie_type=="walker":
		var local_skins:=["Patient","Deputy","Rigger","Clerk","Clerk","Rigger"]
		key=local_skins[town.district(position)] if randf()<.47 else ["Drifter","Clerk","Rigger","Patient","Deputy"].pick_random()
	variant=key
	_skin=Foundry.make(key)
	add_child(_skin)
	_skin.scale=Vector3.ONE*_scale
	_skin.position.y=.072
	_torso=_skin.get_node(key+"Spine")
	for bone in ["ThighL","ThighR","ShinL","ShinR","ArmL","ArmR","Head"]:
		_limbs.append(_skin.find_child(key+bone,true,false))
	var shadow:=Foundry.make("Contact")
	shadow.scale=Vector3.ONE*_scale
	shadow.position.y=.093
	add_child(shadow)
	_nav_clock=randf_range(0,.12)

func _steer(diff:Vector3,delta:float) -> Vector3:
	_nav_clock-=delta
	if _nav_clock<=0:
		_nav_clock=randf_range(.29,.51)
		_cursor=0
		var pos:=target_player.global_position
		var perp:=diff.normalized().cross(Vector3.UP)*body_radius*.91
		if _stuck<.29 and town.line_open(position+perp,pos+perp) and town.line_open(position-perp,pos-perp):
			_course.clear()
		else:
			_course=town.route(position,pos)
			_cursor=1 if _course.size()>1 else 0
	while _cursor<_course.size():
		var delta_p:=RuinsMap3D.place(_course[_cursor])-position
		if delta_p.length_squared()>.18:return delta_p.normalized()
		_cursor+=1
	return diff.normalized()

func _physics_process(delta:float) -> void:
	if not _alive or target_player.hp<=0:return
	var diff:=target_player.global_position-global_position
	var dist:=diff.length()
	if dist>51:
		queue_free()
		return
	_cooldown=maxf(0,_cooldown-delta)
	_hit=maxf(0,_hit-delta)
	var direction:=_steer(diff,delta)
	var can_reach:=dist<.87+body_radius and town.line_open(position,target_player.position,.57)
	# A brute commits to a telegraphed line and can be sidestepped.
	_rush_cd-=delta
	if zombie_type=="brute" and _rush_cd<=0 and dist>4.1 and dist<11.8 and _windup<=0:
		if town.line_open(position,target_player.position):
			telegraph=.81
			rush_dir=diff.normalized()
			_rush_cd=6.3
			AudioDesk.play("howl1",-9.,.692)
	if telegraph>0:
		telegraph=maxf(0.,telegraph-delta)
		direction=rush_dir
		if telegraph==0:_rush_left=RUSH_DURATION
	if _rush_left>0:
		_rush_left-=delta
		direction=rush_dir
		var facing:=diff.dot(rush_dir)
		var side:=absf(diff.dot(rush_dir.cross(Vector3.UP)))
		if can_reach and facing>0. and side<=RUSH_HALF_WIDTH:
			target_player.take_damage(contact_damage*1.19)
			_rush_left=0.
			_cooldown=1.6
	if can_reach and _cooldown<=0 and _windup<=0 and telegraph<=0 and _rush_left<=0:
		_windup=.45 if zombie_type=="brute" else .228
	if _windup>0:
		_windup-=delta
		if _windup<=0:
			if dist<1.16+body_radius and town.line_open(position,target_player.position,.63):
				target_player.take_damage(contact_damage)
			_cooldown=1.28 if zombie_type=="brute" else .81
	if _stuck>.31 and _rush_left<=0:
		direction=direction.rotated(Vector3.UP,_turn_dir*.91)
	if _stuck>.97:
		_turn_dir*=-1
		_stuck=0
	var active_speed:=move_speed*(.24 if _windup>0 else (0.37 if _hit>.07 else 1.0))
	if _rush_left>0:active_speed=RUSH_SPEED
	if telegraph>0:active_speed=0.
	velocity=direction*(0.0 if _rush_left<=0 and can_reach and dist<.58+body_radius else active_speed)+_kick
	move_and_slide()
	global_position.y=0
	if _rush_left>0:
		for i in get_slide_collision_count():
			var contact:=get_slide_collision(i)
			if contact.get_collider() is StaticBody3D and contact.get_normal().dot(rush_dir)<-.28:
				_rush_left=0.
				_cooldown=.72
				AudioDesk.play("impact",-9,.6)
				break
	_kick=_kick.move_toward(Vector3.ZERO,delta*26.)
	_stuck=_stuck+delta if get_position_delta().length()<delta*active_speed*.23 and not can_reach else 0.
	_skin.rotation.y=lerp_angle(_skin.rotation.y,atan2(direction.x,direction.z),1.-exp(-delta*11.))
	var speed:=get_position_delta().length()/maxf(delta,.0001)
	_walk_weight=move_toward(_walk_weight,clampf(speed/move_speed,0.,1.),delta*8.)
	var frequency:=6.22 if zombie_type=="walker" else (4.59 if zombie_type=="brute" else 17.)
	_stride+=delta*(_gait*frequency*_walk_weight if _rush_left<=0 else 16.)
	var swing:=sin(_stride)*_walk_weight
	var poison:=.32 if zombie_type=="runner" else .19
	var reach:=.76 if _windup>0 or _rush_left>0 else 0.
	if telegraph>0:poison=.71-telegraph*.27
	_torso.rotation=Vector3(poison+reach*.28+cos(_stride*2)*.041-_hit*2.63,swing*.12,swing*.117)
	_torso.position.y=.917+.05*absf(swing)
	_limbs[0].rotation.x=.56*swing
	_limbs[1].rotation.x=-.53*swing
	_limbs[2].rotation.x=.54*_walk_weight*maxf(-cos(_stride),0)
	_limbs[3].rotation.x=.48*_walk_weight*maxf(cos(_stride),0)
	_limbs[4].rotation.x=-.475-swing*.36-reach+_offset*.19
	_limbs[5].rotation.x=-.586+swing*.43-reach-_offset*.1
	_limbs[6].rotation.x=-poison*.86+.091*sin(_stride*.6)
	_limbs[6].rotation.z=.21*_offset+sin(_stride*.5)*.074

func take_damage(amount:float,push:Vector3) -> void:
	if not _alive:return
	hp-=amount
	_hit=.14
	_kick=push*(.19 if zombie_type=="brute" else 1.)
	hit_taken.emit(global_position+Vector3.UP*1.16,amount,push,zombie_type)
	if hp>0:return
	_alive=false
	collision_layer=0
	collision_mask=0
	died.emit(position,xp_value,zombie_type,push)
	set_physics_process(false)
	var tw:=create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_parallel(true)
	tw.tween_property(_skin,"rotation:x",-1.53,1.18 if zombie_type=="colossus" else .31).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(_skin,"position:y",.205,.88 if zombie_type=="colossus" else .27)
	tw.tween_property(_skin,"position:y",-.61,.68).set_delay(3.57)
	tw.chain().tween_callback(queue_free)

