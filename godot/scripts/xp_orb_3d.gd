extends Node3D
class_name XpOrb3D
signal collected(xp_amount:int)

var _amount:int
var _target:Player3D
var _pulse:=0.
var _speed:=0.
var _age:=0.
var _crystal:Node3D

func setup(pos:Vector3,amount:int,player:Player3D) -> void:
	position=pos+Vector3.UP*.39
	_target=player
	_amount=amount
	_pulse=randf_range(0,TAU)
	_crystal=Foundry.make("Shard")
	if amount>=35:_crystal.scale=Vector3.ONE*1.67
	add_child(_crystal)

func _physics_process(delta:float) -> void:
	_age+=delta
	_pulse+=delta*4.5
	_crystal.rotation.y+=delta*3.
	_crystal.position.y=sin(_pulse)*.124
	var dest:=_target.position+Vector3.UP*.61
	var dist:=dest.distance_to(position)
	if dist<.93:
		collected.emit(_amount)
		queue_free()
	elif dist<6.7 or _speed>0:
		_speed=minf(23,_speed+36*delta)
		position=position.move_toward(dest,_speed*delta)
	elif _age>50 or dist>58:queue_free()

