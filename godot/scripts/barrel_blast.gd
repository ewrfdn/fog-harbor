extends Node3D
## One blended batch for the pressure front and rolling fuel, one additive
## batch for the ignition flash and incandescent metal. No gameplay RNG.
const CLOUD:=preload("res://shaders/fuel_cloud.gdshader")
const LIGHT:=preload("res://shaders/fuel_light.gdshader")
const LIFE:=2.35
const FRONT_TIME:=.50
const STREAKS:=36
const LOBES:=8
const EMBERS:=16
var _age:=-1.
var _lamp:OmniLight3D
var _clouds:MultiMesh
var _lights:MultiMesh
var _random:=PackedFloat32Array()

func _init(at:Vector3,source:OmniLight3D) -> void:
	process_mode=PROCESS_MODE_PAUSABLE
	position=at
	_lamp=source
	_lamp.omni_range=13.5
	_lamp.light_specular=.48
	_lamp.light_volumetric_fog_energy=.19
	var rng:=RandomNumberGenerator.new()
	rng.seed=hash(at)
	for j in 1+LOBES*5+STREAKS*5:_random.append(rng.randf())

func _ready() -> void:
	_clouds=_batch(CLOUD,LOBES+3,1)
	_lights=_batch(LIGHT,STREAKS+EMBERS+1,2)

func _batch(shader:Shader,capacity:int,priority:int) -> MultiMesh:
	var batch:=MultiMesh.new()
	batch.transform_format=MultiMesh.TRANSFORM_3D
	batch.use_custom_data=true
	batch.mesh=Foundry.mesh("Billow")
	# Fixed bounds prevent two transparent batches swapping depth order as
	# individual sparks burn out on opposite sides of a chain reaction.
	batch.custom_aabb=AABB(Vector3(-10.,-3.,-10.),Vector3(20.,12.,20.))
	batch.instance_count=capacity
	batch.visible_instance_count=0
	var mat:=ShaderMaterial.new()
	mat.shader=shader
	mat.render_priority=priority
	var node:=MultiMeshInstance3D.new()
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	node.multimesh=batch
	node.material_override=mat
	add_child(node)
	return batch

func _put(batch:MultiMesh,id:int,axes:Basis,p:Vector3,role:float,t:float,key:float,gain:=1.) -> void:
	batch.set_instance_transform(id,Transform3D(axes,p))
	batch.set_instance_custom_data(id,Color(role,t,key,gain))

func _process(dt:float) -> void:
	# Even at a low frame rate the first draw gets one full flash.
	_age=0. if _age<0. else _age+dt
	if _age>LIFE+.055:
		queue_free()
		return
	var lens:=get_viewport().get_camera_3d()
	if not lens:return
	var view:=lens.global_basis
	var face:=Basis(view.x,-view.z,view.y)
	if _lamp:
		_lamp.light_energy=88.*exp(-17.*_age)+14.*(1.-smoothstep(.16,1.08,_age))
		_lamp.light_color=Color("ffce85").lerp(Color("ff4516"),smoothstep(0.,.32,_age))
		if _age>=1.08:
			_lamp.queue_free()
			_lamp=null
	_billows(face)
	if _age<1.96:_shower(face,lens.global_position-position)
	else:_lights.visible_instance_count=0

func _billows(face:Basis) -> void:
	var key:=_random[0]
	var n:=0
	_put(_clouds,n,Basis.IDENTITY*5.,Vector3.UP*.132,9.,_age,key)
	n+=1
	if _age<FRONT_TIME:
		var travel:=1.-pow(1.-_age/FRONT_TIME,2.)
		var span:=2.42*(.56+5.36*travel)
		_put(_clouds,n,Basis.IDENTITY*span,Vector3.UP*.18,8.,_age,key)
		n+=1
	for j in LOBES:
		var i:=1+j*5
		var t:=_age-.055*_random[i]
		if t<0. or t>=LIFE:continue
		var a:=TAU*(key+(j+.8*_random[i+1])/LOBES)
		var spread:=1.-exp(-10.*t)
		var r:=(1.2+1.05*_random[i+2])*spread
		var h:=.58+(.57+1.04*_random[i+3])*spread+1.42*t
		var size:=.57+(2.83+1.8*_random[i+4])*(1.-exp(-16.*t))+.87*t
		var centre:=Vector3(sin(a)*r+.41*t*t,h,cos(a)*r)
		_put(_clouds,n,face*size,centre,7.,t,_random[i+4])
		n+=1
	if _age<1.:
		var size:=1.6+4.9*(1.-exp(-18.*_age))
		_put(_clouds,n,face*size,Vector3.UP*(.98+_age*2.92),6.,_age,key)
		n+=1
	_clouds.visible_instance_count=n

func _shower(face:Basis,eye:Vector3) -> void:
	var key:=_random[0]
	var n:=0
	if _age<.19:
		var size:=8.6+2.*smoothstep(0.,.12,_age)
		_put(_lights,n,face*size,Vector3.UP*1.2,5.,_age,key,1.-smoothstep(.016,.19,_age))
		n+=1
	# Air drag cuts down the initial velocity. Align each tapered streak
	# to the tangent of its arc, including the return towards the pavement.
	var drag:=exp(-3.8*_age)
	for j in STREAKS:
		var i:=1+LOBES*5+j*5
		var life:=.32+.53*_random[i]
		if _age>=life:continue
		var a:=TAU*(key+(j+_random[i+1])/STREAKS)
		var speed:=10.+22.*_random[i+2]
		var launch:=Vector3(speed*sin(a),1.8+14.*_random[i+3],speed*cos(a))
		var tip:=launch*((1.-drag)/3.8)+Vector3.UP*(.87-6.5*_age*_age)
		if tip.y<.1:continue
		var velocity:=launch*drag-Vector3.UP*13.*_age
		var along:=velocity.normalized()
		var across:=(eye-tip).cross(along).normalized()
		var width:=.16+.16*_random[i+4]
		var trail:=along*minf(.28+velocity.length()*.087,2.56)*minf(1.,.14+_age*14.)
		var frame:=Basis(across*width,along.cross(across),trail)
		var gain:=(.75+_random[i+4])*(1.-smoothstep(.35*life,life,_age))
		_put(_lights,n,frame,tip-trail*.36,8.,_age,_random[i],gain)
		n+=1
	# Smaller flecks entrained in the rising smoke outlive the ballistic spray.
	for j in EMBERS:
		var i:=1+LOBES*5+j*5
		var t:=_age-.19-.39*_random[i+2]
		var life:=.64+.74*_random[i+3]
		if t<=0. or t>=life:continue
		var a:=TAU*_random[i+1]+.16*sin(6.*t+j)
		var r:=(.61+2.67*_random[i])*(1.-exp(-7.*(t+.13)))
		var point:=Vector3(r*sin(a)+t*.84,.53+t*(1.74+2.6*_random[i+4]),r*cos(a))
		var glow:=smoothstep(0.,.1,t)*(1.-smoothstep(life*.48,life,t))*(.78+.22*sin(23.*t+j))
		_put(_lights,n,face*(.16+.18*_random[i+1]),point,9.,t,_random[i],glow)
		n+=1
	_lights.visible_instance_count=n
