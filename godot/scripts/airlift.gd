extends Node3D
## The KITE 71 rescue is staged over the actual combat deck. Coordinates are
## sampled from film time, including the skid contact points and wavefront.
const SET=preload("res://assets/models/Rescue.glb")
var RUN:=26.
var fallout:=false
const IGNITION:=19.
const PORT:=Vector3(128.,RuinsMap3D.ROOF_Y+.073,211.)
var game
var lens:Camera3D
var sky:Environment
var heli:Node3D
var stage:Node3D
var rotor:Node3D
var tail:Node3D
var door:Node3D
var spot:SpotLight3D
var signal_lamp:OmniLight3D
var deck_light:SpotLight3D
var hull_shadow:MeshInstance3D
var moon:DirectionalLight3D
var cloud:MeshInstance3D
var pressure:MeshInstance3D
var storm:ShaderMaterial
var rubble:ShaderMaterial
var bursts:Array[MultiMeshInstance3D]=[]
var cone:ShaderMaterial
var horizon:ShaderMaterial
var exposure:DirectionalLight3D
var pilot:Node3D
var spine:Node3D
var limbs:Array[Node3D]=[]
var path:=PackedVector3Array()
var route_len:=0.
var departure_cam:Vector3
var departure_look:Vector3
var wind:Array[Node3D]=[]
var specks:MultiMesh
var black:=0.
var glare:=0.
var flight_path:Vector3
const VOLUME:Texture3D=preload("res://assets/surfaces/StormField.res")
var distortion:ColorRect
var trail:MeshInstance3D
var tracer:Node3D
var write_arc:ShaderMaterial
var deck_beacon:OmniLight3D
var hero_shadow:Node3D

func setup(g) -> void:
	process_mode=Node.PROCESS_MODE_ALWAYS
	game=g
	fallout=game.timed_out
	if fallout:RUN=10.
	lens=game.camera
	departure_cam=lens.position
	departure_look=game.player.position+Vector3.UP*.62
	lens.near=.083
	sky=game.town.get_node("WorldEnvironment").environment.duplicate()
	sky.background_mode=Environment.BG_SKY
	sky.sky=Sky.new()
	horizon=ShaderMaterial.new()
	horizon.shader=preload("res://shaders/bay.gdshader")
	horizon.set_shader_parameter("field",Foundry.WEATHER)
	sky.sky.sky_material=horizon
	sky.sky.process_mode=Sky.PROCESS_MODE_REALTIME
	sky.sky.radiance_size=Sky.RADIANCE_SIZE_256
	sky.volumetric_fog_density=.008
	sky.volumetric_fog_temporal_reprojection_enabled=false
	sky.ambient_light_color=Color("aac3ed")
	sky.ambient_light_energy=.52
	sky.glow_hdr_threshold=1.17
	sky.glow_intensity=.76
	sky.glow_strength=1.08
	sky.ssr_enabled=false
	sky.fog_light_color=Color("435772")
	sky.fog_light_energy=.31
	sky.fog_density=.0041
	sky.fog_sky_affect=.17
	sky.tonemap_exposure=1.09
	lens.environment=sky
	stage=SET.instantiate()
	Foundry.apply_materials(stage,false)
	add_child(stage)
	heli=stage.get_node("Lift")
	rotor=heli.get_node("LiftRotor")
	tail=heli.get_node("LiftTail")
	if not fallout:
		_shutter_blur(rotor,.034,false)
		_shutter_blur(tail,.093,true)
	door=heli.get_node("LiftSlide")
	for node in heli.find_children("LiftGlazing*","MeshInstance3D",true,false):_sheen(node,.32,true)
	for node in heli.find_children("Lift*Blur","MeshInstance3D",true,false):_sheen(node,.106,false)
	_blast()
	if fallout:
		moon=game.town.get_node("Moon")
		heli.hide()
		heli.position=Vector3(0.,-100.,.0)
		exposure=DirectionalLight3D.new()
		exposure.light_specular=0.
		exposure.light_energy=0.
		exposure.light_volumetric_fog_energy=.23
		exposure.rotation_degrees=Vector3(-17.,180.,0.)
		add_child(exposure)
	else:
		_airframe()
		_weather()
		_rescue()
	frame_at(0.)

func _shutter_blur(hub:MeshInstance3D,offset:float,is_tail:bool) -> void:
	# Physical blade geometry sampled across a short virtual shutter exposure.
	hub.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for j in 6:
		var echo:=MeshInstance3D.new()
		echo.mesh=hub.mesh
		hub.add_child(echo)
		var alpha:=.147*pow(.72,j)
		_sheen(echo,alpha,false)
		if is_tail:echo.rotation.x=-(j+1)*offset
		else:echo.rotation.y=-(j+1)*offset

func _sheen(obj:MeshInstance3D,opacity:float,glazing:bool) -> void:
	var surface:=StandardMaterial3D.new()
	surface.cull_mode=BaseMaterial3D.CULL_DISABLED
	surface.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	surface.albedo_color=Color(Color("4c7996") if glazing else Color("788087"),opacity)
	surface.roughness=.13 if glazing else .56
	surface.metallic=.28 if glazing else .025
	obj.material_override=surface
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _light(root:Node3D,p:Vector3,c:String,e:float,d:float) -> OmniLight3D:
	var l:=OmniLight3D.new()
	l.light_color=Color(c)
	l.position=p
	l.omni_range=d
	l.light_energy=e
	l.light_volumetric_fog_energy=.36
	l.light_specular=.31
	root.add_child(l)
	return l

func _airframe() -> void:
	moon=game.town.get_node("Moon")
	deck_beacon=_light(heli,Vector3(.45,2.465,0.),"ffb76b",.68,3.15)
	_light(heli,Vector3(0,2.49,2.07),"94c9fa",.58,3.26)
	_light(heli,Vector3(1.63,2.71,.05),"ffab56",1.11,4.7)
	_light(heli,Vector3(2.53,4.42,1.01),"b5dfff",2.27,7.4)
	for side in [-1.,1.]:
		for z in [1.98,-2.02]:_light(heli,Vector3(side*1.81,.781,z),"61ffa4" if side>0 else "ff3531",.86,1.73)
		_light(heli,Vector3(side*.49,1.425,3.89),"e5f8ff",1.78,2.63)
	signal_lamp=_light(heli,Vector3(0.,3.633,-1.807),"ff2922",2.41,4.82)
	# One directional pool of light gives the step, boots and runners
	# shared shadows. The contact patch also works in low quality mode.
	deck_light=SpotLight3D.new()
	deck_light.position=PORT+Vector3(4.31,6.05,5.76)
	deck_light.light_color=Color("9cd1ff")
	deck_light.light_energy=19.
	deck_light.light_volumetric_fog_energy=.18
	deck_light.spot_angle=54.
	deck_light.spot_range=18.
	deck_light.shadow_enabled=sky.ssao_enabled
	deck_light.shadow_blur=1.65
	add_child(deck_light)
	deck_light.look_at(PORT+Vector3(1.,1.,0.))
	hull_shadow=Foundry.make("Contact")
	hull_shadow.scale=Vector3(4.74,1.,7.31)
	add_child(hull_shadow)
	_light(self,PORT+Vector3(-5.43,3.47,-1.51),"fc9351",12.6,13.3)
	spot=SpotLight3D.new()
	spot.position=Vector3(0.,.328,3.12)
	spot.spot_range=60.
	spot.spot_angle=17.8
	spot.spot_attenuation=1.09
	spot.spot_angle_attenuation=1.73
	spot.light_color=Color("d2ebff")
	spot.light_energy=96.
	spot.light_specular=.21
	spot.light_volumetric_fog_energy=1.66
	spot.shadow_enabled=sky.ssao_enabled
	heli.add_child(spot)
	var rim:=SpotLight3D.new()
	rim.light_color=Color("a5c7fb")
	rim.light_energy=23.4
	rim.position=Vector3(-6.,9.,-1.)
	rim.spot_angle=53.
	rim.spot_range=20.
	rim.light_volumetric_fog_energy=.15
	heli.add_child(rim)
	rim.look_at(heli.position+Vector3.UP*1.9)
	exposure=DirectionalLight3D.new()
	exposure.light_color=Color("ffb36b")
	exposure.rotation_degrees=Vector3(-15.,180.,0.)
	exposure.light_volumetric_fog_energy=.23
	exposure.light_energy=0.
	exposure.light_specular=.0
	add_child(exposure)

func _structure_breakup() -> void:
	rubble=ShaderMaterial.new()
	rubble.shader=preload("res://shaders/masonry.gdshader")
	var seeders:=RandomNumberGenerator.new()
	seeders.seed=60071
	for model in ["BlastMasonry","BlastGirder"]:
		var source:MeshInstance3D=stage.get_node(model)
		source.hide()
		if DisplayServer.get_name()=="headless":continue
		var puffs:=MultiMesh.new()
		puffs.transform_format=MultiMesh.TRANSFORM_3D
		puffs.use_custom_data=true
		puffs.mesh=source.mesh
		var locations:=PackedVector3Array()
		for item in game.town.data.barriers:
			if item[1]>152. or item[5]<4.12 or maxf(item[2],item[3])<3.5:continue
			var quantity:=clampi(roundi((item[2]+item[3])*.53),3,17)
			for k in (quantity if model=="BlastMasonry" else maxi(2,quantity/3)):
				var off:=Vector3(seeders.randf_range(-.49,.49)*item[2],0.,seeders.randf_range(.1,.5)*item[3])
				var origin:=Vector3(item[0],item[5]*seeders.randf_range(.62,1.21),item[1])+off.rotated(Vector3.UP,item[4])
				locations.append(origin)
		puffs.instance_count=locations.size()
		for i in locations.size():
			var basis:=Basis.from_euler(Vector3(seeders.randf()*5.,seeders.randf()*5.,seeders.randf()*5.))
			puffs.set_instance_transform(i,Transform3D(basis.scaled(Vector3.ONE*seeders.randf_range(.62,2.47)),locations[i]))
			puffs.set_instance_custom_data(i,Color(seeders.randf(),seeders.randf(),seeders.randf(),seeders.randf()))
		var node:=MultiMeshInstance3D.new()
		node.multimesh=puffs
		node.material_override=rubble
		node.extra_cull_margin=23.
		node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		bursts.append(node)

func _blast() -> void:
	_structure_breakup()
	trail=stage.get_node("Incoming")
	tracer=stage.get_node("FlarePoint")
	trail.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	trail.extra_cull_margin=348.
	write_arc=ShaderMaterial.new()
	write_arc.shader=preload("res://shaders/arrival_arc.gdshader")
	write_arc.set_shader_parameter("grit",Foundry.WEATHER)
	trail.material_override=write_arc
	distortion=ColorRect.new()
	var compress:=ShaderMaterial.new()
	compress.shader=preload("res://shaders/shockglass.gdshader")
	distortion.material=compress
	distortion.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(distortion)
	distortion.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cloud=stage.get_node("Envelope")
	pressure=stage.get_node("Pressure")
	for obj in [cloud,pressure]:obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	storm=ShaderMaterial.new()
	storm.shader=preload("res://shaders/firestorm.gdshader")
	cloud.material_override=storm
	cone=ShaderMaterial.new()
	cone.shader=preload("res://shaders/front.gdshader")
	cone.set_shader_parameter("grit",Foundry.WEATHER)
	pressure.material_override=cone
	if DisplayServer.get_name()=="headless":return
	# The exact 64³ field is baked once by bake_cloud.gd. Preparing a film no
	# longer blocks the first helicopter frame on a quarter-million RNG calls.
	storm.set_shader_parameter("texture3d",VOLUME)
	storm.set_shader_parameter("thrift",not sky.ssao_enabled)

func _weather() -> void:
	for j in 41:
		var m:=Foundry.make("Billow")
		m.rotation.x=.91
		add_child(m)
		wind.append(m)
	var sparks:MultiMeshInstance3D=game.vfx._pool("Leaf",162)
	sparks.reparent(self,false)
	specks=sparks.multimesh

func _rescue() -> void:
	pilot=Foundry.make("Ranger")
	add_child(pilot)
	spine=pilot.get_node("RangerSpine")
	for key in ["Flash","Shotgun","Gatling","Rifle"]:spine.get_node(key).hide()
	spine.get_node("Rifle").show()
	for key in ["ThighL","ThighR","ShinL","ShinR","ArmL","ArmR","Head"]:
		limbs.append(pilot.find_child("Ranger"+key,true,false))
	hero_shadow=Foundry.make("Contact")
	add_child(hero_shadow)
	path.append(game.player.position+Vector3.UP*.073)
	var safe:=PORT+Vector3(5.53,0,4.45)
	for v in game.town.route(game.player.position,safe):
		var p:Vector3=game.town.place(v)+Vector3.UP*PORT.y
		if p.distance_to(path[-1])>.2:path.append(p)
	if path[-1].distance_to(safe)>.02:path.append(safe)
	for i in range(1,path.size()):route_len+=path[i-1].distance_to(path[i])

func _path_point(distance:float) -> Vector3:
	for i in range(1,path.size()):
		var span:=path[i-1].distance_to(path[i])
		if distance<span:return path[i-1].lerp(path[i],distance/span)
		distance-=span
	return path[-1]

func _board(t:float) -> void:
	var step_a:=smoothstep(7.57,8.19,t)
	var step_b:=smoothstep(8.11,8.62,t)
	var step_c:=smoothstep(8.52,9.13,t)
	var inside:=smoothstep(9.,9.59,t)
	var lean:=smoothstep(7.24,8.86,t)*(1.-smoothstep(9.24,10.14,t))
	var lead:=smoothstep(5.91,7.82,t)
	var time_needed:=minf(5.82,route_len/5.8)
	var d:=minf(t/maxf(.08,time_needed),1.)*route_len
	var dest:=_path_point(d)
	var forward:=_path_point(minf(route_len,d+.46))-dest
	var yaw:=atan2(-.98,-.12)
	if forward.length()>.055:
		yaw=atan2(forward.x,forward.z)
	else:yaw=lerp_angle(-2.25,-PI*.5,lead)
	var stepping:=1. if d+.12<route_len and route_len>.11 else 0.
	var point:=dest.lerp(PORT+Vector3(2.27,0.,.005),lead)
	point=point.lerp(PORT+Vector3(1.815,.35,0.),step_a)
	point=point.lerp(PORT+Vector3(1.565,.69,0.),step_b)
	point=point.lerp(PORT+Vector3(.83,.99,0.),step_c)
	var swing:=sin(d*3.9)*stepping+.85*sin(14.41*lead)*sin(lead*PI)
	var clamber:=sin(PI*step_a)-sin(PI*step_b)+sin(PI*step_c)
	yaw=lerp_angle(yaw,.78,inside)
	var crouch:=smoothstep(8.2,9.14,t)
	pilot.position=point+Vector3.UP*.054*absf(swing)
	pilot.rotation.y=yaw
	spine.position.y=.925-.14*crouch-.11*lean
	spine.rotation=Vector3(.16+.15*stepping+.58*lean,-.094*swing,.032*swing)
	limbs[0].rotation.x=-swing*.69-.89*maxf(0.,clamber)-.69*crouch
	limbs[1].rotation.x=swing*.69+.84*minf(.0,clamber)-.51*crouch
	limbs[2].rotation.x=.53*maxf(0.,-swing)+.61*maxf(0.,clamber)+.71*crouch
	limbs[3].rotation.x=.53*maxf(0.,swing)-.61*minf(0.,clamber)+.56*crouch
	limbs[4].rotation.x=-lean*1.17+.15*swing+.412
	limbs[5].rotation.x=-lean*.59-.15*swing+.39
	limbs[6].rotation.x=-.18+.28*lean
	limbs[6].rotation.y=.26*sin(1.54*t)
	var gun:Node3D=spine.get_node("Rifle")
	gun.rotation=Vector3(.48-.39*lean,.17+.63*lean,.08)
	gun.position=Vector3(.18,.461,.044)
	hero_shadow.position=Vector3(point.x,PORT.y+.022,point.z)
	hero_shadow.visible=t<8.12
	if t>=9.13:
		pilot.position=heli.to_global(Vector3(.83-inside*.46,.99,.094))
		pilot.rotation.y=heli.rotation.y+yaw
	pilot.visible=t<15.3
	door.position.z=-2.37*smoothstep(4.89,5.84,t)*(1.-smoothstep(9.41,10.15,t))

func _flight(t:float) -> void:
	var arrival:=1.-smoothstep(.01,5.77,t)
	var lift:=maxf(0.,t-10.58)
	var speed:=maxf(0.,lift-1.31)
	var rollout:=minf(speed,6.)
	var fwd:=2.4*rollout*rollout+28.8*maxf(0.,speed-6.)
	var climb:=6.7*pow(lift,1.45)/(1.+lift*.38)
	var altitude:=15.9*arrival+climb
	var turn:=smoothstep(13.,19.,t)
	var landing:=.116*sin(maxf(0.,t-5.53)*11.)*exp(-maxf(0.,t-5.54)*3.1)
	var bank:=smoothstep(13.61,17.,t)*(1.-smoothstep(18.9,22.,t))
	var shock:=maxf(0.,t-20.8)
	var roll:=1.03*exp(-shock*1.03)*sin(shock*4.65)
	var pitch:=.427*exp(-shock*.938)*sin(shock*4.16)
	var spin:=-.47*exp(-shock*.72)*sin(shock*3.51)
	var drop:=8.64*(smoothstep(.076,1.71,shock)-smoothstep(1.78,4.39,shock))
	var gust:=smoothstep(.0,.36,shock)*(1.-smoothstep(1.,3.84,shock))
	flight_path=PORT+Vector3(-9.35*arrival-fwd*.115*turn,altitude+landing,-39.4*arrival*arrival+fwd)
	heli.position=flight_path+Vector3(3.28*gust,-drop+1.07*roll,3.8*gust)
	heli.rotation=Vector3(-.13*arrival+.119*smoothstep(10.95,14.,t)-.063*turn+pitch,.28*arrival-.91*turn-.12*bank+spin+.79*smoothstep(23.15,25.14,t),
		.061*arrival+.173*bank+roll+.019*sin(t*2.35)*smoothstep(.1,2.2,altitude))
	# Five visible blades and the low-opacity disc, with no stepped rotation.
	var phase:=t*4.756+.257*minf(3.,lift)+.022*sin(t*4.7)
	# The main rotor loses speed with the transient loading, then recovers.
	phase-=.98*smoothstep(.03,2.27,shock)
	rotor.rotation.y=phase*TAU
	deck_light.visible=t<14.67
	hull_shadow.visible=altitude<4.6
	hull_shadow.position=Vector3(heli.position.x,PORT.y+.012,heli.position.z+.19)
	hull_shadow.rotation.y=heli.rotation.y
	hull_shadow.transparency=lerpf(.17,1.,smoothstep(.3,4.6,altitude))
	deck_beacon.light_energy=.68+5.26*pow(maxf(0.,sin(shock*11.7)),2.)*gust
	deck_beacon.light_color=Color("ffb76b").lerp(Color("ff2011"),gust)
	tail.rotation.x=phase*TAU*5.97
	signal_lamp.light_energy=4.2*pow(maxf(.0,sin(t*7.81)),10.)
	spot.light_energy=lerpf(144.,3.1,smoothstep(21.,42.,altitude))
	var sweep:=Vector3(2.54*sin(t*1.68),-minf(14.,altitude*.44),9.1)
	spot.look_at(PORT+sweep+Vector3(0.,.05,fwd))
	if t>14.6:spot.light_energy=.0
	var wash:=1.-smoothstep(4.,19.,altitude)
	for k in wind.size():
		var puff:=wind[k]
		puff.visible=wash>.02
		if not puff.visible:continue
		var a:=k*2.39+t*.46
		var r:=fposmod(k*.518+t*.68,1.)
		var pt:=Vector3(cos(a),0.,sin(a))*(2.54+10.1*r)
		puff.position=PORT+pt+Vector3.UP*(.12+.48*r+.35*sin(float(k)*.27+t))
		puff.scale=Vector3.ONE*(2.18+4.34*r)
		puff.transparency=1.-.33*wash*sin(r*PI)
	specks.visible_instance_count=162 if wash>.026 else 0
	if wash>.026:
		for i in 162:
			var f:=fposmod(t*(.63+.067*sin(i))+i*.618,1.)
			var a:=float(i)*2.34+t*.61
			var p:=Vector3(cos(a),0.,sin(a))*(1.84+11.3*f)
			p.y=.11+sin(f*PI)*(.7+.34*sin(i))
			var size:=wash*(.34+f*.76)
			var orient:=Basis.from_euler(Vector3(a+f*8.,a,t*17.4)).scaled(Vector3.ONE*size)
			specks.set_instance_transform(i,Transform3D(orient,PORT+p))

func _camera(t:float) -> void:
	var h:=flight_path
	var aim:=h+Vector3.UP*1.73
	var p:=Vector3.ZERO
	lens.far=376. if t<14.67 else 1170.
	if t<5.91:
		var dolly:=smoothstep(.0,2.56,t)
		# From the last player view down to the wet deck as the helicopter settles.
		var foot:=PORT+Vector3(11.5,2.13+smoothstep(2.52,5.85,t)*.88,10.88)
		p=departure_cam.lerp(foot,dolly)
		p+=Vector3.UP*4.13*sin(dolly*PI)
		aim=departure_look.lerp((h+Vector3.UP*1.65).lerp(PORT+Vector3(1.37,1.7,1.),.31*minf(1.,t/3.81)),dolly)
		lens.fov=lerpf(42.5*game.zoom,43.,dolly)+7.1*sin(dolly*PI)
	elif t<10.56:
		var u:=smoothstep(5.84,10.54,t)
		var follow:=smoothstep(5.92,8.61,t)
		p=PORT+Vector3(7.87-1.58*u,1.34+.76*u,4.31-5.77*u)
		aim=pilot.position.lerp(PORT+Vector3(1.07,.51,0),.28+.34*follow)+Vector3.UP*(.93-.07*follow)
		lens.fov=lerpf(46.,34.,follow)
	elif t<14.67:
		var u:=smoothstep(10.56,14.67,t)
		p=PORT+Vector3(9.24+u*39.2,1.41+u*21.77,9.82+u*51.)
		lens.fov=47.+u*11.
		aim=h+Vector3(0.,1.86,-1.23)
		aim.y-=u*12.8
	elif t<17.02:
		# Look back across the roof edge and the illuminated floors below it.
		var u:=smoothstep(14.67,17.02,t)
		p=h+Vector3(33.4-15.3*u,0.,62.6-4.2*u)
		p.y=35.+.39*cos(t*2.78)+16.*u
		aim=h+Vector3(-2.,-lerpf(12.,8.,u),0.)
		lens.fov=53.-7.*u
	else:
		var u:=1.-exp(-(t-14.67)*.62)
		var transition:=smoothstep(14.67,18.51,t)
		var shock:=maxf(0.,t-20.81)
		var out:=smoothstep(19.44,25.99,t)
		p=h+Vector3(8.87-8.*transition-8.68*out,3.72+3.3*u-3.92*out,21.7+15.5*u+5.5*out)
		# Follow the loss of lift with a slight delay rather than locking the camera
		# to the airframe, so the dip and the subsequent recovery stay in frame.
		var follow_drop:=smoothstep(.17,1.57,shock)-smoothstep(1.71,4.58,shock)
		p.y-=7.46*follow_drop
		var city:=Vector3(21.,44.+24.*out,-2.)
		var urban:Vector3=(city-p).normalized()
		var ship:Vector3=(h-p+Vector3(.0,1.97,-1.38)).normalized()
		var face:=ship.slerp(urban,.84*transition+.09*out)
		if t>23.47:
			# Stop the camera in the aircraft's path. The view keeps looking back at
			# the city after the belly, skids and finally the tail pass overhead.
			var pass_u:=(t-23.47)/1.92
			var target_p:=Vector3(.56,-1.93,(1.-pass_u)*36.1)
			p=p.lerp(h+target_p,smoothstep(.0,1.,pass_u))
			var far_bearing:=(Vector3(14.,74.,-2.)-p).normalized()
			face=face.slerp(far_bearing,smoothstep(.0,.63,pass_u))
			face.y+=.128*smoothstep(.46,.95,pass_u)*(1.-smoothstep(.94,1.302,pass_u))
			p.y+=.104*sin(111.*t)*exp(-absf(t-25.39)*8.)
		aim=p+face*120.
		var shake:=exp(-shock*2.5)*sin(shock*28.)
		p+=Vector3(sin(shock*81.)*1.85,2.27,1.75*cos(shock*57.))*shake
		lens.fov=lerpf(36.7,32.1,u)+out*3.88+shake*.68
		lens.fov+=4.2*smoothstep(18.6,21.1,t)+12.7*smoothstep(24.01,25.18,t)*(1.-smoothstep(25.47,26.05,t))
	lens.position=p
	lens.look_at(aim)
	lens.rotate_object_local(Vector3.FORWARD,.0026*sin(t*24.)+.008*cos(t*2.91))
	horizon.set_shader_parameter("detonation",(Vector3(0.,67.,0.)-p).normalized())

func _radiance(t:float) -> void:
	var a:=t-IGNITION
	_incoming(t)
	var far_shot:=t>=14.67
	var x:=maxf(.0,a)
	moon.light_energy=.64 if not far_shot else .558
	sky.ssao_enabled=game._prefs.get_value("video","high",true) and not far_shot
	sky.volumetric_fog_enabled=sky.ssao_enabled
	sky.ambient_light_energy=.52 if far_shot else .39
	sky.fog_density=.0036 if not far_shot else .00096
	sky.fog_light_energy=.33 if not far_shot else .24
	sky.fog_light_color=Color("435772").lerp(Color("bd6245"),smoothstep(0.,2.,a)*.58)
	cloud.visible=a>=0.
	pressure.visible=a>.03 and a<3.32
	horizon.set_shader_parameter("front",a)
	storm.set_shader_parameter("clock",x)
	rubble.set_shader_parameter("clock",x)
	for part in bursts:part.visible=a>=0. and a<7.3
	cone.set_shader_parameter("clock",x)
	var front:=maxf(.01,x*(237.-9.*x))
	pressure.scale=Vector3(front,clampf(front/143.,.19,1.63),front)
	pressure.position.y=.92
	for key in ["CitySea","KitSea"]:
		if Foundry.surfaces.has(key):
			var sea:ShaderMaterial=Foundry.surfaces[key]
			sea.set_shader_parameter("skyline",a)
			sea.set_shader_parameter("wash",heli.position)
			sea.set_shader_parameter("film_time",t)
	for m in Foundry.building_materials:
		m.set_shader_parameter("blast_time",a)
	glare=0.
	if a>=0.:
		var flash:=exp(-x*3.46)
		var flank:=smoothstep(0.,.14,x)*(1.-smoothstep(.21,.68,x))
		exposure.light_energy=26.*flash+4.42*exp(-.31*x)+.85
		exposure.light_color=Color("ff6222").lerp(Color("fff2ab"),flash)
		glare=clampf(.91*flash+.36*flank+.078*exp(-x*1.4),0.,.93)
		sky.tonemap_exposure=1.08-.57*smoothstep(.23,.73,x)+.22*smoothstep(.89,3.6,x)
		sky.glow_hdr_threshold=1.42
		sky.glow_intensity=.664
	else:
		exposure.light_energy=0.
		sky.tonemap_exposure=1.09-.257*smoothstep(4.7,6.1,t)*(1.-smoothstep(10.6,11.75,t))
		sky.glow_hdr_threshold=1.17
		sky.glow_intensity=.76

func _incoming(t:float) -> void:
	var f:=(t-17.026)/(IGNITION-17.026)
	var arc:=1.-clampf(f,0.,1.)
	tracer.visible=f>=0. and f<=1.
	trail.visible=f>=0. and f<1.55
	if trail.visible:
		tracer.position=Vector3(-198.*arc,1.4+188.*arc-42.*arc*arc,-78.*arc)
		write_arc.set_shader_parameter("travel",f)
	var impact:=t-(20.84 if fallout else 21.00)
	distortion.visible=impact>-.146 and impact<.86
	if distortion.visible:
		distortion.material.set_shader_parameter("hit",impact)
		var centre:=lens.unproject_position(Vector3(.0,44.,.0))
		distortion.material.set_shader_parameter("centre",centre/get_viewport().get_visible_rect().size)

func frame_at(t:float) -> void:
	if fallout:
		var spread:=smoothstep(.23,6.61,t)
		var drift:=smoothstep(4.51,10.,t)
		var hit:=maxf(.0,t-3.998)
		var shake:=exp(-hit*2.42)*sin(hit*47.71)
		var dest:=Vector3(-7.1*drift,31.+spread*55.,0.)
		lens.far=1080.
		lens.fov=32.6+spread*10.03+shake*.81
		lens.position=Vector3(75.2+spread*42.+4.3*drift,43.+spread*19.2+drift*1.8,330.+24.*spread+11.6*drift)
		lens.position+=Vector3(cos(hit*65.)*2.42,2.57,sin(hit*51.1)*1.87)*shake
		lens.look_at(dest)
		horizon.set_shader_parameter("detonation",(dest-lens.position).normalized())
		game.vfx.hide()
		game.town.follow(Vector3(0.,0.,61.))
		_radiance(t+16.69)
		return
	_flight(t)
	_board(t)
	_camera(t)
	_radiance(t)
	game.town.follow(PORT)
	game.vfx.visible=t<14.67
	if game.vfx.visible:game.vfx.track(PORT,false)

func _exit_tree() -> void:
	# Imported city materials are shared across retries and title scenes.
	for m in Foundry.building_materials:m.set_shader_parameter("blast_time",-1.)
	for key in ["CitySea","KitSea"]:
		if Foundry.surfaces.has(key):
			var sea:ShaderMaterial=Foundry.surfaces[key]
			sea.set_shader_parameter("skyline",-1.)
			sea.set_shader_parameter("film_time",-1.)
			sea.set_shader_parameter("wash",Vector3(0,-20,0))
