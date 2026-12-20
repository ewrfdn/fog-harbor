extends Zombie3D
## A dockworker mutated by the outbreak. One encounter at each of the three milestones.
## All attack targets are committed before impact. The launched rock is no longer
## parented to its thrower, so interrupting before and after release feel different.
const BANNER:=["断链者  ·  追猎","断链者  ·  封港","断链者  ·  狂潮"]
const HEALTH:=[2980.,4260.,5740.]
const SPEED:=[3.48,3.83,4.08]
const SLAM:=[29.,34.,37.]
const CAST:=[23.,27.,32.]
var stage:=0
var title:=""
var game
var roar:=.87
var rage:=false
var assault:=""
var warning:=Vector3.ZERO
var radius:=0.
var _duration:=0.
var _recover:=0.
var _cast_cd:=1.38
var _foot_cool:=0.
var _missing:=0.
var _held:Node3D
var _forearm:Node3D
var _left_wrist:Node3D
var _scope:Node3D
var _dial:Node3D
var _step_phase:=0
var _wound:OmniLight3D

func prepare(owner_game,index:int,p:Vector3) -> void:
	game=owner_game
	stage=index
	title=BANNER[index]
	setup("colossus",p,game.player,game.town,0.)
	max_hp=HEALTH[index]*game.HP_MULT[game.difficulty]
	hp=max_hp
	contact_damage=SLAM[index]
	move_speed=SPEED[index]
	body_radius=.66
	xp_value=145+45*index

func _ready() -> void:
	super._ready()
	var hitbox:=get_child(0) as CollisionShape3D
	hitbox.shape.height=3.09
	hitbox.position.y=1.545
	var shadow:Node3D=get_child(2)
	shadow.scale=Vector3.ONE*2.44
	_skin.rotation.y=_facing(target_player.position-position)
	_forearm=_skin.find_child("ColossusForearmR",true,false)
	_left_wrist=_skin.find_child("ColossusForearmL",true,false)
	_held=Foundry.make("Breaker")
	_forearm.add_child(_held)
	_held.position=Vector3(.016,-.94,.19)
	_held.hide()
	_scope=Foundry.make("WarningRing")
	add_child(_scope)
	_scope.hide()
	_dial=Foundry.make("WarningRing")
	add_child(_dial)
	_dial.hide()
	_wound=OmniLight3D.new()
	_wound.light_color=Color("ff5827")
	_wound.omni_range=3.6
	_wound.light_energy=1.4
	_wound.light_volumetric_fog_energy=.12
	_wound.position=Vector3(.26,.84,.55)
	_torso.add_child(_wound)

func _facing(v:Vector3) -> float:
	return atan2(v.x,v.z)

func _physics_process(dt:float) -> void:
	if not _alive or target_player.hp<=0:return
	_cooldown=maxf(0.,_cooldown-dt)
	_cast_cd=maxf(0.,_cast_cd-dt)
	_hit=maxf(0.,_hit-dt)
	_recover=maxf(0.,_recover-dt)
	_foot_cool=maxf(0.,_foot_cool-dt)
	var diff:=target_player.position-position
	var dist:=diff.length()
	if not rage and hp<.37*max_hp:
		rage=true
		_cast_cd=minf(_cast_cd,.41)
		AudioDesk.play("colossus",-7.,1.12)
	var speed:=move_speed*(1.2 if rage else 1.)
	var direction:=diff.normalized()
	if roar>0.:
		roar=maxf(0.,roar-dt)
		speed=0.
	elif _recover>0:
		speed=0.
	else:
		var sight:=town.line_open(position,target_player.position,1.1)
		if assault.is_empty() and _cooldown<=0. and sight:
			if dist<3.45:_commit(false,direction)
			elif _cast_cd<=0. and dist<18.6:_commit(true,direction)
		if not assault.is_empty():
			speed=0.
			direction=(warning-position).normalized()
			telegraph=maxf(0.,telegraph-dt)
			_scope.rotation.y+=dt*1.42
			_dial.rotation.y-=dt*2.63
			_dial.scale=Vector3.ONE*radius*(.21+.75*(1.-telegraph/_duration))
			if telegraph<=0:_release()
		else:
			direction=_steer(diff,dt)
			if _stuck>.31:direction=direction.rotated(Vector3.UP,_turn_dir*.88)
			if _stuck>.91:
				_turn_dir*=-1
				_stuck=0.
			if dist<1.52:speed=0.
			# Long sprints can break contact. Re-enter from an unseen street,
			# preserving health, instead of silently despawning the encounter.
			_missing=_missing+dt if dist>36. else 0.
			if _missing>2.4:
				var rejoin:Vector3=game.heavy_site(true)
				if rejoin.is_finite():
					position=rejoin
					reset_physics_interpolation()
					_nav_clock=0.
					_cast_cd=1.16
					AudioDesk.play("colossus",-10.,1.11)
				_missing=0.
	_skin.rotation.y=lerp_angle(_skin.rotation.y,_facing(direction),1.-exp(-dt*8.8))
	velocity=direction*speed+_kick
	move_and_slide()
	global_position.y=0.
	_kick=_kick.move_toward(Vector3.ZERO,dt*22.)
	_stuck=_stuck+dt if speed>0. and get_position_delta().length()<speed*dt*.21 else 0.
	_pose(dt)

func _commit(throwing:bool,direction:Vector3) -> void:
	assault="投掷" if throwing else "重砸"
	_duration=(.87-.067*stage if throwing else .84-.081*stage)*(.90 if rage else 1.)
	telegraph=_duration
	radius=(2.24 if throwing else 2.68)+stage*.15
	warning=position+direction*1.75
	if throwing:
		var predicted:Vector3=target_player.position+target_player.velocity.limit_length(6.5)*(.34+.06*stage)
		warning=predicted if town.clear(town.cell_at(predicted)) and town.line_open(position,predicted,1.08) else target_player.position
		_held.show()
	AudioDesk.play("howl2",-10.5,.64 if throwing else .78)
	for r in [_scope,_dial]:
		r.global_position=warning+Vector3.UP*.143
		r.scale=Vector3.ONE*radius
		r.show()
		r.reset_physics_interpolation()

func _release() -> void:
	_recover=.53
	_cooldown=1.42 if not rage else 1.19
	var lob:=assault=="投掷"
	var hit_amount:float=CAST[stage] if lob else SLAM[stage]
	var source:=_held.global_position if lob else position+Vector3.UP*1.25
	_scope.hide()
	_dial.hide()
	_held.hide()
	assault=""
	if lob:
		_cast_cd=4.82-stage*.49-(.52 if rage else 0.)
		AudioDesk.play("cast",-3.,.96+.05*stage)
	var arc:=Attack.new()
	game.bullets.add_child(arc)
	arc.launch(game,source,warning,radius,hit_amount,lob)

func _pose(dt:float) -> void:
	var speed:=get_position_delta().length()/maxf(dt,.0001)
	_walk_weight=move_toward(_walk_weight,clampf(speed/move_speed,0.,1.),dt*6.)
	_stride+=dt*(6.84 if rage else 5.65)*_walk_weight
	var swing:=sin(_stride)*_walk_weight
	var intensity:=sin(roar/.87*PI)
	var prep:=0. if assault.is_empty() else 1.-telegraph/_duration
	var lift:=smoothstep(0.,.53,prep)*(1.-smoothstep(.82,1.11,prep))
	var left:=lift if assault=="重砸" else 0.
	var right:=lift if assault=="投掷" else 0.
	var heave:=(1.-smoothstep(.11,.53,_recover))*smoothstep(0.,.24,_recover)
	var headdown:=smoothstep(0.,.2,_recover)
	_torso.rotation=Vector3(.17+.058*cos(_stride*2.)-.28*intensity-.36*lift+.64*headdown-_hit*.95,.19*swing-.47*right+.22*heave,.10*swing-.19*right)
	_torso.position.y=1.35+absf(swing)*.095-.12*headdown
	_limbs[0].rotation.x=swing*.72
	_limbs[1].rotation.x=-swing*.72
	_limbs[2].rotation.x=.59*_walk_weight*maxf(-cos(_stride),0)
	_limbs[3].rotation.x=.59*_walk_weight*maxf(cos(_stride),0)
	_limbs[4].rotation=Vector3(-.55-.52*swing-1.93*left-.68*right-.43*intensity-.55*headdown,0.,-.12-.71*intensity)
	_limbs[5].rotation=Vector3(-.29+.40*swing-2.51*lift-.38*intensity-.88*headdown,0.,.10+.58*intensity+.26*right)
	_forearm.rotation.x=-.18-.59*right-.18*intensity-.26*left
	_left_wrist.rotation.x=-.31-.32*left
	_limbs[6].rotation=Vector3(-.19-.35*intensity+.38*lift,0.,.061*sin(_stride))
	_wound.light_energy=(2.58 if rage else 1.09)+intensity*1.48+lift*2.13
	var phase:=floori((_stride+.66)/PI)
	if phase!=_step_phase and speed>1.4 and _foot_cool<=0.:
		_step_phase=phase
		_foot_cool=.32
		var d:=position.distance_to(target_player.position)
		if d<15.:
			AudioDesk.play("deck",-7.-d*.53,.58+.059*(_step_phase%2))
			game._shake=maxf(game._shake,.063*(1.-d/15.))

func take_damage(amount:float,push:Vector3) -> void:
	if not _alive:return
	if hp<=amount:
		_scope.hide()
		_dial.hide()
		_held.hide()
		_wound.hide()
		AudioDesk.play("fall",-2.,.97+.026*stage)
		game._shake=maxf(game._shake,.31)
		game.titans_down+=1
		game.ui.notice("断链者倒下   ·   获得经验晶体",Color("fda460"),2.3)
	super.take_damage(amount,push*.031)

class Attack:
	extends Node3D
	var game
	var rock:Node3D
	var target:Vector3
	var source:Vector3
	var age:=0.
	var travel:=.7
	var extent:=0.
	var amount:=0.
	var seal:Node3D
	var dial:Node3D

	func launch(g,start:Vector3,aim:Vector3,r:float,power:float,lob:bool) -> void:
		game=g
		source=start
		target=aim
		extent=r
		amount=power
		if not lob:
			_slam()
			return
		travel=clampf(start.distance_to(aim)*.045,.60,.95)
		rock=Foundry.make("Breaker")
		rock.position=source
		add_child(rock)
		seal=Foundry.make("WarningRing")
		dial=Foundry.make("WarningRing")
		for part in [seal,dial]:
			add_child(part)
			part.position=aim+Vector3.UP*.143
			part.scale=Vector3.ONE*r
		reset_physics_interpolation()

	func _physics_process(dt:float) -> void:
		if not is_instance_valid(rock) or is_queued_for_deletion():return
		age+=dt
		var f:=clampf(age/travel,0.,1.)
		var pos:=source.lerp(target+Vector3.UP*.27,f)+Vector3.UP*(4.*f*(1.-f)*2.35)
		var test:=PhysicsRayQueryParameters3D.create(rock.position,pos,1)
		var obstruction:=get_world_3d().direct_space_state.intersect_ray(test)
		if not obstruction.is_empty():
			target=obstruction.position+obstruction.normal*.13
			_slam()
			return
		rock.position=pos
		rock.rotation+=Vector3(4.5,2.88,2.6)*dt
		dial.rotation.y-=dt*4.25
		dial.scale=Vector3.ONE*maxf(.03,extent*(1.-f))
		seal.rotation.y+=dt*2.63
		if f>=1.:_slam()

	func _slam() -> void:
		var p:Player3D=game.player
		var range_to:float=target.distance_to(p.position)
		if range_to<extent and game.town.line_open(target,p.position,.73):
			p.take_damage(amount)
		game.vfx.smash(target,extent)
		AudioDesk.play("crush",maxf(-18.,-1.7-range_to*.79),.94 if rock else .82)
		game._shake=maxf(game._shake,.37*clampf(1.-range_to/15.,0.,1.))
		queue_free()
