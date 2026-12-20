extends Node3D
class_name Bullet3D
## A ray spanning the entire travelled segment cannot tunnel through a thin door frame.
signal struck(p:Vector3,normal:Vector3)
var direction:Vector3
var speed:float
var damage:float
var knockback:float
var remaining:float
var advance:=1.33
var _trace:Node3D
var _age:=0.
var muzzle_drift:=Vector3.ZERO

func setup(pos:Vector3,dir:Vector3,dmg:float,spd:float,kb:float,style:String) -> void:
	position=pos
	direction=dir.normalized()
	rotation.y=atan2(dir.x,dir.z)
	speed=spd
	damage=dmg
	knockback=kb
	remaining=16. if style=="shotgun" else 32.
	var tip:=preload("res://scripts/firelight.gd").plate()
	tip.set_instance_shader_parameter("burst",Vector4(0.,.57 if style=="shotgun" else .94,0.,3.))
	tip.scale=Vector3(.88,1.,1.62 if style!="shotgun" else .91)
	tip.position.z=-.39
	_trace=tip
	_trace.hide()
	add_child(_trace)

func _physics_process(delta:float) -> void:
	var dst:=position+direction*(advance+speed*delta)
	advance=0.
	var query:=PhysicsRayQueryParameters3D.create(position,dst,1|4|8)
	query.hit_from_inside=true
	var hit:=get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		if hit.collider.has_method("ignite"):
			hit.collider.ignite()
			struck.emit(hit.position,-direction)
		elif hit.collider is Zombie3D:
			hit.collider.take_damage(damage,direction*knockback)
		else:
			var normal:Vector3=hit.normal
			struck.emit(hit.position,normal if normal.length_squared()>.3 else -direction)
		queue_free()
		return
	position=dst
	_age+=delta
	_trace.visible=_age>.039
	_trace.position=Vector3(0,0,-.39)+muzzle_drift*(1.-minf(1.,_age/.317))
	remaining-=speed*delta
	if remaining<=0:queue_free()

