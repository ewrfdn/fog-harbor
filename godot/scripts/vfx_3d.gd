extends Node3D
class_name Vfx3D

const RAIN_COUNT:=1050
const DROP_COUNT:=285
var _droplets:Array[Dictionary]=[]
var _rain:MultiMeshInstance3D
var _splash:MultiMeshInstance3D
const WEATHER_SHEET=preload("res://shaders/street_rain.gdshader")
var _at:=Vector3.ZERO
var _time:=0.
var intensity:=1.
var enabled:=true
var _seeds:=PackedVector3Array()
# Visual-only randomness is independent from weapons, drops and enemy AI.
var _rnd:=RandomNumberGenerator.new()
var _parts:Dictionary={}
var _field_bits:Array[Fragment]=[]
var _fires:=PackedVector3Array()
var _idle:=0.
var _spark_time:=-1.
var _render:=false
const DEBRIS_LIMITS:={"DrumPetal":32,"ShellCase":64,"ShellRed":15,"Cinder":100,"Splinter":38,"Receipt":21,"Gazette":9,"Leaf":35}

class Fragment:
	var p:Vector3
	var v:Vector3
	var twist:Vector3
	var life:float
	var rot:Vector3
	var bounce:=0
	var type:String
	var size:float

func _ready() -> void:
	_rain=_pool("Rainfall",RAIN_COUNT,true)
	_splash=_pool("Ripple",DROP_COUNT,true)
	for i in RAIN_COUNT:
		_seeds.append(Vector3(randf_range(-23,23),randf_range(0,11),randf_range(-21,18)))
	_render=DisplayServer.get_name()!="headless"
	if not _render:return
	_prepare_weather(_rain,false)
	_prepare_weather(_splash,true)
	_rnd.seed=13858
	for key:String in DEBRIS_LIMITS:
		var pool:=_pool(key,DEBRIS_LIMITS[key]).multimesh
		pool.visible_instance_count=0
		_parts[key]=pool

func _prepare_weather(sheet:MultiMeshInstance3D,splash:bool) -> void:
	var layer:=ShaderMaterial.new()
	layer.shader=WEATHER_SHEET
	layer.set_shader_parameter("ripple",splash)
	sheet.material_override=layer
	# The vertex shader wraps streaks around this node rather than moving
	# individual instances. Bounds must include the complete animated region.
	sheet.custom_aabb=AABB(Vector3(-26.,-1.,-22.),Vector3(51.,14.,42.))
	var mesh:=sheet.multimesh
	for i in mesh.instance_count:
		var p:=_seeds[i]
		var pack:=Color((p.x+23.)/46.,p.y/11.,(p.z+21.)/39.,.5+fmod(p.x,3.)/6.)
		mesh.set_instance_transform(i,Transform3D.IDENTITY)
		mesh.set_instance_custom_data(i,pack)

func _pool(key:String,count:int,weather:=false) -> MultiMeshInstance3D:
	var node:=MultiMeshInstance3D.new()
	var pool:=MultiMesh.new()
	pool.transform_format=MultiMesh.TRANSFORM_3D
	pool.use_custom_data=weather
	pool.mesh=Foundry.mesh(key)
	pool.instance_count=count
	node.multimesh=pool
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return node

func track(pos:Vector3,indoors:bool) -> void:
	_at=pos
	_rain.visible=enabled and not indoors
	_splash.visible=_rain.visible

func spawn_blood_burst(pos:Vector3,dir:Vector3,count:=7,is_brute:=false) -> void:
	var base:=dir.normalized() if not dir.is_zero_approx() else Vector3.RIGHT
	for i in mini(count,128-_droplets.size()):
		var model:=Foundry.make("Drop")
		model.position=pos
		model.scale=Vector3.ONE*randf_range(.49,1.03)*(1.21 if is_brute else 1.)
		model.rotation.y=randf_range(0,TAU)
		add_child(model)
		var v:=base.rotated(Vector3.UP,randf_range(-1.3,1.3))*randf_range(1.1,5.15)+Vector3.UP*randf_range(.5,2.91)
		_droplets.append({"n":model,"v":v,"t":randf_range(.21,.43)})

func _process(delta:float) -> void:
	_time+=delta
	if _render:
		_scatter(0. if get_tree().paused else minf(delta,.05))
	if _render and _rain.is_visible_in_tree():
		var origin:=Vector3(_at.x,_at.y,_at.z)
		_rain.position=origin
		_splash.position=origin
		_rain.material_override.set_shader_parameter("storm_time",_time)
		_splash.material_override.set_shader_parameter("storm_time",_time)
	for i in range(_droplets.size()-1,-1,-1):
		var d:=_droplets[i]
		var n:Node3D=d.n
		d.t-=delta
		d.v.y-=17*delta
		n.position+=d.v*delta
		n.rotation.x+=delta*12.
		if n.position.y<.09 or d.t<=0:
			n.queue_free()
			_droplets.remove_at(i)


func set_sources(records:Array) -> void:
	for p:Array in records:
		if p[3]==1:_fires.append(Vector3(p[0],p[2],p[1]))

func _bit(key:String,p:Vector3,v:Vector3,lifetime:float,scale_factor:float=1.) -> void:
	if _field_bits.size()>=184:return
	var f:=Fragment.new()
	f.type=key
	f.p=p
	f.v=v
	f.rot=Vector3(_rnd.randf_range(-1,1),_rnd.randf_range(-PI,PI),0)
	f.twist=Vector3(_rnd.randf_range(-21,21),_rnd.randf_range(-15,15),_rnd.randf_range(-22,22))
	f.size=scale_factor
	f.life=lifetime
	_field_bits.append(f)

func eject(origin:Vector3,aim:Vector3,gun:String) -> void:
	if not _render:return
	var right:=Vector3(-aim.z,0,aim.x)
	var p:=origin+Vector3.UP*1.36+aim*.511+right*.235
	var v:=right*_rnd.randf_range(1.97,3.31)+aim*_rnd.randf_range(-1.51,-.41)+Vector3.UP*_rnd.randf_range(1.34,2.97)
	_bit("ShellRed" if gun=="shotgun" else "ShellCase",p,v,2.14 if gun=="gatling" else 3.79)

func impact(place:Vector3,normal:Vector3) -> void:
	if not _render or _at.distance_squared_to(place)>530.0:return
	# One burst per close group of pellets, so a solid wall can't hide the scene.
	if _time-_spark_time<.025:return
	_spark_time=_time
	for i in 5:
		var d:=normal.rotated(Vector3.UP,_rnd.randf_range(-1.24,1.24))
		var v:=d*_rnd.randf_range(1.37,6.42)+Vector3.UP*_rnd.randf_range(-.89,2.24)
		_bit("Splinter" if i==0 else "Cinder",place+normal*.046,v,.63 if i==0 else _rnd.randf_range(.096,.206),_rnd.randf_range(.77,1.63))

func _drift(total:Dictionary,dt:float) -> void:
	if not _rain.visible:return
	# Positions wrap outside the camera frustum. Long gusts send the smaller scraps
	# farther, and let the newspaper settle again between gusts.
	var count:=54 if _at.z<156. else 0
	for i in count:
		var seed:=_seeds[i+73]
		var key:="Gazette" if i%8==1 else ("Receipt" if i%3==0 else "Leaf")
		var t:=_time*(.86+fposmod(seed.x,1.)*.19)+seed.y
		var wind:=.58+.41*sin(t*.69)+.19*sin(_time*.38)
		var gust:=pow(maxf(0,sin(t*1.2+seed.z)),4.)
		var x:=wrapf(seed.x+t*1.27+.89*wind-_at.x,-23.,23.)+_at.x
		var z:=wrapf(seed.z+t*.28+.45*sin(t*1.21)-_at.z,-19.,19.)+_at.z
		if z>151. or absf(x)>198.:continue
		var plane:=.128+gust*(.26+.54*wind)+.041*absf(sin(t*3.01))
		var r:=Vector3(.127*sin(t*2.3)+gust*sin(t*6.3),seed.z+t*.71+wind,.16*sin(t*4.9)+gust*sin(t*8.26))
		_put(total,key,Vector3(x,plane,z),r,.9+.22*sin(seed.x))
	_idle-=dt
	if _idle<=0:
		_idle=.124
		for fire:Vector3 in _fires:
			if fire.distance_squared_to(_at)>400.:continue
			var p:=fire+Vector3(_rnd.randf_range(-.38,.38),.59,_rnd.randf_range(-.4,.4))
			var v:=Vector3(_rnd.randf_range(.15,1.58),_rnd.randf_range(1.61,3.73),_rnd.randf_range(-.37,.37))
			_bit("Cinder",p,v,_rnd.randf_range(.43,1.23),_rnd.randf_range(.29,.59))

func _put(total:Dictionary,key:String,p:Vector3,rot:Vector3,amount:float) -> void:
	var id:int=total.get(key,0)
	var multimesh:MultiMesh=_parts[key]
	if id>=multimesh.instance_count:return
	multimesh.set_instance_transform(id,Transform3D(Basis.from_euler(rot).scaled(Vector3.ONE*amount),p))
	total[key]=id+1

func _scatter(dt:float) -> void:
	var total:Dictionary={}
	_drift(total,dt)
	for i in range(_field_bits.size()-1,-1,-1):
		var f:=_field_bits[i]
		f.life-=dt
		if f.life<=0 or f.p.distance_squared_to(_at)>804.:
			_field_bits.remove_at(i)
			continue
		if f.bounce<3:
			var ember:=f.type=="Cinder" and f.size<.6
			f.v.y-=(1.8 if ember else 14.6)*dt
			f.p+=f.v*dt
			f.rot+=f.twist*dt
			if f.p.y<.105:
				f.p.y=.105
				f.v*=Vector3(.57,-.29,.57)
				f.twist*=.57
				f.bounce+=1
				if f.bounce==3:f.rot.z=0.
		var fade_time:=.068 if f.type=="Cinder" else .37
		_put(total,f.type,f.p,f.rot,f.size*clampf(f.life/fade_time,.01,1.0))
	for key:String in _parts:
		_parts[key].visible_instance_count=total.get(key,0)

func smash(at:Vector3,radius:float) -> void:
	if not _render:return
	var light_pos:=at+Vector3.UP*.31
	for j in 24:
		var direction:=Vector3.FORWARD.rotated(Vector3.UP,TAU*(j+_rnd.randf())/24.)
		_bit("Splinter" if j%3!=0 else "Cinder",light_pos,direction*_rnd.randf_range(1.26,6.96)+Vector3.UP*_rnd.randf_range(.31,5.64),_rnd.randf_range(.58,1.23),_rnd.randf_range(.81,2.98))
		if j%3!=0:continue
		var plume:=Foundry.make("Billow")
		plume.position=light_pos+direction*.17
		plume.rotation=Vector3(-.73,0.,0.)
		plume.scale=Vector3.ONE*.46
		add_child(plume)
		var tw:=plume.create_tween().set_parallel(true)
		tw.tween_property(plume,"position",light_pos+direction*radius+Vector3.UP*_rnd.randf_range(.22,.79),.54).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(plume,"scale",Vector3.ONE*2.47,.53)
		tw.tween_property(plume,"transparency",1.,.43).set_delay(.11)
		tw.chain().tween_callback(plume.queue_free)

func open_cache(pos:Vector3) -> void:
	if not _render:return
	for j in 18:
		var axis:=Vector3.FORWARD.rotated(Vector3.UP,j*2.38)
		_bit("Splinter" if j%3 else "Receipt",pos+Vector3.UP*.78,axis*_rnd.randf_range(1.5,5.2)+Vector3.UP*_rnd.randf_range(.32,3.45),_rnd.randf_range(.62,1.37),_rnd.randf_range(.85,2.13))

func blast(pos:Vector3,lamp:OmniLight3D) -> void:
	if not _render:
		lamp.queue_free()
		return
	add_child(preload("res://scripts/barrel_blast.gd").new(pos,lamp))
	var here:=pos+Vector3.UP*.48
	for j in 38:
		var direction:=Vector3.FORWARD.rotated(Vector3.UP,TAU*(j+_rnd.randf())/38.)
		var speed:=_rnd.randf_range(1.73,10.6)
		var v:=direction*speed+Vector3.UP*_rnd.randf_range(.95,7.7)
		_bit("DrumPetal" if j%5==0 else "Cinder",here,v,_rnd.randf_range(1.31,2.14) if j%5==0 else _rnd.randf_range(.27,.73),_rnd.randf_range(.41,1.44))
