extends Node3D
## The instantaneous optical trace is clipped independently of the swept projectile.
## Only Bullet3D deals damage. No render work or extra ray casts occur on a server.
const SHADER=preload("res://shaders/ballistics.gdshader")
static var surface:ShaderMaterial
var _active:Array[MeshInstance3D]=[]
var _spare:Array[MeshInstance3D]=[]
var _rng:=RandomNumberGenerator.new()
var _contact:OmniLight3D
var _lit:=0.
var _can_render:=false

static func plate() -> MeshInstance3D:
	if surface==null:
		surface=ShaderMaterial.new()
		surface.shader=SHADER
	var mesh:=Foundry.make("Billow") as MeshInstance3D
	mesh.material_override=surface
	mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	return mesh

func _ready() -> void:
	_can_render=DisplayServer.get_name()!="headless"
	process_mode=Node.PROCESS_MODE_PAUSABLE
	if not _can_render:return
	_rng.seed=5321
	_contact=OmniLight3D.new()
	_contact.light_energy=0.
	_contact.omni_range=2.7
	_contact.light_color=Color("ff9349")
	_contact.light_volumetric_fog_energy=.04
	_contact.light_specular=.24
	add_child(_contact)

func _place(p:Vector3,axis:Vector3,width:float,extent:float,weight:float,kind:int) -> void:
	if _active.size()>=64:return
	var card:MeshInstance3D
	if _spare.is_empty():
		card=plate()
		add_child(card)
	else:
		card=_spare.pop_back()
		card.show()
	var lens:=get_viewport().get_camera_3d()
	var normal:Vector3=(lens.global_position-p).normalized()
	var across:=normal.cross(axis).normalized()
	if across.is_zero_approx():across=Vector3.RIGHT
	card.transform=Transform3D(Basis(across*width,axis.cross(across),axis*extent),p)
	card.set_instance_shader_parameter("burst",Vector4(-.001,weight,_rng.randf()*7.,float(kind)))
	_active.append(card)

func plume(origin:Vector3,direction:Vector3,style:String) -> void:
	if not _can_render:return
	var rotary:=style=="gatling"
	var size:=3.11 if style=="shotgun" else (1.92 if rotary else 2.36)
	_place(origin,direction,size,size,1.21 if style=="shotgun" else (.73 if rotary else 1.),1)

func tracer(origin:Vector3,dir:Vector3,muzzle:Vector3,style:String) -> void:
	if not _can_render:return
	var rotary:=style=="gatling"
	var scatter:=style=="shotgun"
	var ray:=PhysicsRayQueryParameters3D.create(origin,origin+dir*(17.33 if scatter else 33.33),1|4|8)
	ray.hit_from_inside=true
	var hit:=get_world_3d().direct_space_state.intersect_ray(ray)
	var reach:Vector3=ray.to if hit.is_empty() else hit.position
	var end:=origin.lerp(reach,minf(1.,(_rng.randf_range(5.9,11.8) if scatter else 19.6)/maxf(.1,origin.distance_to(reach))))
	if (end-muzzle).dot(dir)<.1:return
	var delta:=end-muzzle
	var strength:=_rng.randf_range(.12,.36) if scatter else (.64 if rotary else 1.)
	_place(muzzle+delta*.5,delta.normalized(),1.65,delta.length(),strength,0)

func strike(where:Vector3,n:Vector3) -> void:
	if not _can_render:return
	_lit=.085
	_contact.position=where+n*.34
	_contact.light_energy=6.8
	_place(where+n*.079,Vector3.UP,1.68,1.68,1.25,2)

func clear() -> void:
	for card in _active:
		card.hide()
		_spare.append(card)
	_active.clear()
	_lit=0.
	if _contact:_contact.light_energy=0.

func _process(dt:float) -> void:
	if _lit>0:
		_lit=maxf(0.,_lit-dt)
		_contact.light_energy=6.8*pow(_lit/.085,2)
	for i in range(_active.size()-1,-1,-1):
		var m:=_active[i]
		var data:Vector4=m.get_instance_shader_parameter("burst")
		# Keep the first luminous frame when the GPU is running below 30 Hz.
		data.x=0. if data.x<0. else data.x+dt
		if data.x>(.16 if data.w==0. else .084):
			_active.remove_at(i)
			m.hide()
			_spare.append(m)
		else:m.set_instance_shader_parameter("burst",data)
