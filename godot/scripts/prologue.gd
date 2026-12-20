extends Node3D
## One continuous camera move down the actual Blender facade. Game and enemy
## clocks are paused; this cue sheet alone drives the performers, rain and door.
const STORE=preload("res://assets/models/Prologue.glb")
const RUN:=32.66
var pulling:=false
var game
var lens:Camera3D
var house:Node3D
var ground:MeshInstance3D
var sky:Environment
var people:Array[Dictionary]=[]
var lead:Node3D
var bird:Node3D
var smoke:Array[Node3D]=[]
var fires:Array[Node3D]=[]
var lamps:Array[Light3D]=[]
var two:Array[Light3D]=[]
var panels:Array[Node3D]=[]
var gust:MultiMesh
var floats:MultiMesh
var sparks:MultiMesh
var rain_seeds:=PackedVector3Array()
var mirror:SubViewport
var glass:Camera3D
var black:=1.
var glare:=0.
var started:=false

func setup(g) -> void:
	game=g
	position=game.player.position-Vector3(.218,-.072,.98)
	process_mode=Node.PROCESS_MODE_ALWAYS
	lens=game.camera
	lens.far=34.
	lens.near=.095
	game.town.hide()
	game.vfx.hide()
	if is_instance_valid(game._intro_figures):game._intro_figures.hide()
	sky=game.town.get_node("WorldEnvironment").environment.duplicate()
	sky.background_color=Color("11131e")
	sky.ambient_light_color=Color("899eb7")
	sky.ambient_light_energy=.214
	sky.tonemap_exposure=.81
	sky.tonemap_mode=Environment.TONE_MAPPER_ACES
	sky.glow_strength=1.32
	sky.glow_hdr_threshold=.82
	sky.glow_hdr_scale=1.32
	sky.glow_bloom=.055
	sky.ssao_intensity=2.34
	sky.ssr_enabled=false
	sky.volumetric_fog_density=.018
	sky.volumetric_fog_albedo=Color("b3c4ce")
	sky.volumetric_fog_length=20.
	sky.volumetric_fog_ambient_inject=.091
	sky.volumetric_fog_temporal_reprojection_enabled=false
	sky.fog_density=.008
	sky.fog_light_energy=.24
	sky.adjustment_contrast=1.009
	lens.environment=sky
	house=STORE.instantiate()
	Foundry.apply_materials(house,false)
	add_child(house)
	bird=house.get_node("Prelude_Kite")
	for j in 30:panels.append(house.get_node("Prelude_Slat%02d"%j))
	ground=house.get_node("Prelude_RainMirror")
	_setup_pool()
	_lighting()
	_cast()
	_weather()
	frame_at(0.)

func _setup_pool() -> void:
	# A second, reflected 3D camera captures feet below the screen's horizon.
	# The road itself is excluded from its layer mask to avoid recursive rendering.
	if DisplayServer.get_name()=="headless":return
	ground.layers=1<<18
	mirror=SubViewport.new()
	mirror.size=Vector2i(864,486)
	mirror.gui_disable_input=true
	mirror.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(mirror)
	glass=Camera3D.new()
	glass.cull_mask=1
	glass.near=.1
	glass.far=22.
	glass.environment=sky.duplicate()
	glass.environment.volumetric_fog_enabled=false
	glass.environment.ssao_enabled=false
	glass.environment.glow_enabled=false
	mirror.add_child(glass)
	glass.current=true
	var water:=ShaderMaterial.new()
	water.shader=preload("res://shaders/puddle.gdshader")
	water.set_shader_parameter("reflection",mirror.get_texture())
	water.set_shader_parameter("grit",Foundry.WEATHER)
	water.set_shader_parameter("paved",load("res://assets/surfaces/concrete_pavement_02_Diffuse.jpg"))
	water.set_shader_parameter("relief",load("res://assets/surfaces/concrete_pavement_02_nor_gl.jpg"))
	ground.material_override=water

func _lamp(p:Vector3,c:String,e:float,r:float,shadows:=false) -> OmniLight3D:
	var l:=OmniLight3D.new()
	l.light_color=Color(c)
	l.position=p
	l.light_energy=e
	l.omni_range=r
	l.omni_attenuation=1.24
	l.light_specular=.29
	l.shadow_enabled=shadows and sky.ssao_enabled
	l.shadow_normal_bias=.07
	l.light_volumetric_fog_energy=.73
	add_child(l)
	return l

func _pool(p:Vector3,look:Vector3,c:String,e:float,r:float,angle:float) -> SpotLight3D:
	var l:=SpotLight3D.new()
	l.light_color=Color(c)
	l.position=p
	l.light_energy=e
	l.light_specular=.21
	l.spot_range=r
	l.spot_angle=angle
	l.spot_attenuation=1.17
	l.spot_angle_attenuation=.92
	l.light_volumetric_fog_energy=.42
	add_child(l)
	l.look_at(position+look,Vector3.UP)
	return l

func _lighting() -> void:
	for a in [-1.,1.]:
		two.append(_pool(Vector3(.2+a*1.31,15.11,.9),Vector3(.2+a*1.22,13.86,.13),"dcaeff",2.48,4.,61.))
		_pool(Vector3(.2+a*1.19,5.92,.992),Vector3(.2+a*1.02,4.73,.126),"ffe4cd",3.1,4.4,57.)
	_pool(Vector3(2.06,6.63,.28),Vector3(2.06,7.97,.05),"ffc486",1.53,3.65,49.)
	_pool(Vector3(-.87,9.44,.28),Vector3(-.87,10.78,.03),"e5bd86",1.1,3.64,44.)
	_pool(Vector3(2.06,12.25,.29),Vector3(2.06,10.77,.04),"efb2ff",1.29,3.67,49.)
	_lamp(Vector3(.05,2.07,-6.37),"ffde9e",.52,2.65,true)
	_lamp(Vector3(1.91,3.12,-7.06),"ffdeae",1.49,4.9,true)
	_lamp(Vector3(.2,2.81,-1.02),"b7ffdd",1.06,5.87,true)
	_lamp(Vector3(-1.94,1.12,-3.06),"adffd0",.21,2.38)
	_lamp(Vector3(1.18,2.64,-4.16),"c9fce5",.36,4.7)
	_lamp(Vector3(3.85,3.3,1.27),"72b8dd",.56,6.3)
	_lamp(Vector3(-1.68,1.76,.31),"7495ae",.37,4.)
	_lamp(Vector3(-2.61,12.78,1.14),"eeb979",.75,4.)
	_lamp(Vector3(-2.25,8.45,1.93),"7ea4cd",.74,5.)
	_lamp(Vector3(.29,3.12,1.36),"879fbf",1.,5.45)
	# Fire basket and lit window each have their own dancing light and soot.
	lamps.append(_lamp(Vector3(-3.05,.77,.62),"ff6c26",3.13,4.45))
	lamps.append(_lamp(Vector3(-1.72,7.61,-.25),"ff5b22",3.48,3.57))
	for centre in [Vector3(-3.05,.45,.58),Vector3(-1.57,7.20,-.45)]:
		var fire:=Foundry.make("Bonfire")
		fire.position=centre
		add_child(fire)
		fires.append(fire)
		for n in 11:
			var ash:=Foundry.make("Billow")
			ash.set_instance_shader_parameter("soot",1.)
			ash.rotation.x=-PI*.5
			smoke.append(ash)
			add_child(ash)

func _cast() -> void:
	var crowd:=[["Patient",13.74,.84,1.71],["Deputy",14.12,1.37,1.78],["Drifter",14.66,1.96,1.92],["Rigger",15.47,1.07,1.69],
		["Clerk",15.98,.63,1.77],["Patient",16.14,1.67,1.84],["Runner",16.94,2.15,2.61],["Drifter",17.91,1.5,1.92]]
	for j in crowd.size():
		var row:Array=crowd[j]
		var body:=Foundry.make(row[0])
		var source:String=row[0]
		var joints:Array[Node3D]=[]
		for part in ["Spine","ThighL","ThighR","ShinL","ShinR","ArmL","ArmR","Head"]:
			joints.append(body.find_child(source+part,true,false))
		people.append({"actor":body,"joints":joints,"cue":row[1],"z":row[2],"v":row[3]})
		add_child(body)
		var contact:=Foundry.make("Contact")
		body.add_child(contact)
		contact.position.y=.006
		contact.scale=Vector3(.81,.84,1.15)
	lead=Foundry.make("Ranger")
	add_child(lead)
	for part in ["Flash","Shotgun","Gatling"]:lead.find_child(part,true,false).hide()
	var shade:=Foundry.make("Contact")
	lead.add_child(shade)
	shade.position.y=.005

func _weather() -> void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=3107
	for j in 380:rain_seeds.append(Vector3(rng.randf_range(-5.,5.),rng.randf_range(0.,5.8),rng.randf_range(.36,5.43)))
	gust=game.vfx._pool("Rainfall",380).multimesh
	floats=game.vfx._pool("Ripple",61).multimesh
	sparks=game.vfx._pool("Cinder",99).multimesh
	# Transfer the three multi-mesh instances to this stage, outside the city FX.
	for j in 3:
		var layer:MultiMeshInstance3D=game.vfx.get_child(-1)
		if layer.multimesh==gust:layer.transparency=.695
		layer.reparent(self,false)

func _wind(t:float,h:float) -> void:
	for i in fires.size():
		var f:=.93+.076*sin(t*12.+i)+.138*sin(t*17.3+float(i)*7.)
		lamps[i].light_energy=f*(1.47 if not i else 2.43)
		fires[i].scale=Vector3(.359,.459*f,.314)
		for n in 11:
			var a:=fposmod(float(n)/11.+t*.421,1.)
			var m:=smoke[i*11+n]
			m.position=fires[i].position+Vector3(.29*sin(n+.76*t)+a*.41,.47+1.8*a,.02*sin(n))
			m.scale=Vector3.ONE*(.89+1.14*a)
			m.transparency=.73+.26*pow(a,1.16)
	for i in 99:
		var v:=rain_seeds[i]
		var a:=fposmod(v.y+t*(.76+.045*v.x),1.)
		var p:Vector3=fires[i%2].position+Vector3(v.x*.042+.15*a*cos(t*4.+v.z)+.24*a,.39+a*(.56+v.z*.16),sin(v.y)*.164)
		sparks.set_instance_transform(i,Transform3D(Basis.from_euler(Vector3(t*3.,v.x,1.1)).scaled(Vector3.ONE*(1.-a)*.47),p))
	for i in rain_seeds.size():
		var v:=rain_seeds[i]
		var y:=fposmod(v.y-t*(11.+v.x*.41),5.8)
		gust.set_instance_transform(i,Transform3D(Basis.IDENTITY.scaled(Vector3(.42,.46,.44)),Vector3(v.x-y*.13,y+h-2.62,v.z)))
		if i<61:
			var r:=fposmod(t*1.3+v.y,1.)*.49+.003
			floats.set_instance_transform(i,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*r),Vector3(v.x,.004,v.z)))

func _mob(t:float) -> void:
	for j in people.size():
		var row:=people[j]
		var actor:Node3D=row.actor
		var x:float=(t-row.cue)*row.v-4.
		actor.visible=absf(x)<5.
		if not actor.visible:continue
		var f:float=(t-row.cue)*(3.24*row.v)+5.8*j
		var gait:=sin(f)
		var hobble:=cos(f*.5)
		actor.position=Vector3(x+.044*gait,.017+.026*absf(gait),row.z+.157*hobble)
		actor.rotation.y=PI*.5-.097*hobble
		var joints:Array=row.joints
		var lean:=.26+.13*sin(j*3.7)+.057*cos(f*2.)
		joints[0].rotation=Vector3(lean+.068*hobble,.17*gait,.13*hobble)
		joints[1].rotation.x=-.61*gait
		joints[2].rotation.x=.54*gait
		joints[3].rotation.x=.62*maxf(0.,cos(f))
		joints[4].rotation.x=.51*maxf(0.,-cos(f))
		joints[5].rotation.x=-.46+.48*gait+.29*hobble
		joints[6].rotation.x=-.77-.46*gait-.31*hobble-.23*sin(float(j)*1.6)
		joints[7].rotation=Vector3(-lean*.81+.267*hobble,.22*sin(f*.38),-.13)

func _enter(t:float) -> void:
	var p:=smoothstep(26.65,29.05,t)
	var reach:=smoothstep(24.7,25.66,t)*(1.-smoothstep(26.44,27.12,t))
	var lower:float=.97*reach+.24*(1.-smoothstep(26.22,27.42,t))
	var raise_gun:=smoothstep(29.47,30.19,t)
	var step:=sin(3.88*PI*p)*sin(sqrt(p)*PI)
	var gaze:=smoothstep(26.65,27.73,t)-smoothstep(28.51,29.63,t)
	lead.position=Vector3(.218+.032*step,.016+.027*absf(step),-.81+p*1.79)
	lead.rotation.y=.238*gaze-.263*raise_gun
	lead.get_node("RangerThighL").rotation.x=-.48*step-.13*raise_gun
	lead.get_node("RangerThighR").rotation.x=.48*step+.16*raise_gun
	lead.find_child("RangerShinL",true,false).rotation.x=.4*maxf(0.,cos(3.88*PI*p))*sin(PI*p)
	lead.find_child("RangerShinR",true,false).rotation.x=.4*maxf(0.,-cos(3.88*PI*p))*sin(PI*p)
	var spine:Node3D=lead.get_node("RangerSpine")
	spine.position.y=.925-.097*lower+.009*sin(t*3.52)
	spine.rotation=Vector3(.124+.212*lower-.09*raise_gun,-.088*step,.04*step)
	spine.get_node("RangerHead").rotation=Vector3(-.105+.03*cos(t*3.5)+.097*lower,-gaze*.5+.56*sin(t*2.19)*smoothstep(28.65,29.43,t),.021*sin(t))
	var down:=1.-raise_gun
	spine.get_node("RangerArmL").rotation=Vector3(down*(.95+.27*step)-reach*2.58,-.33*down,.021+reach*.43)
	spine.get_node("RangerArmR").rotation=Vector3(down*(.82-.18*step),.27*down,-.126*down)
	var rifle:Node3D=spine.get_node("Rifle")
	rifle.rotation=Vector3(down*(1.12-.136*step),.17*down,.05*down)
	rifle.position=Vector3(.09+.233*down,.476-.039*down,.115-.196*down)

func _roll(t:float) -> void:
	var height:=smoothstep(23.64,26.74,t)*3.15
	if t>23.61 and t<26.74:height+=.012*sin(t*57.)
	for i in 30:
		var dist:=height+.05+i*.1
		var arc:=maxf(0.,(dist-2.955)/.148)
		var panel:=panels[i]
		panel.visible=arc<PI
		panel.rotation.x=arc
		panel.position=Vector3(.2,minf(2.955,dist)+sin(arc)*.148,-.044+.148*(1.-cos(arc)))

func _track(t:float) -> float:
	# Cubic Hermite keys are metres with authored speeds in metres per second.
	const KEYS:=[[0.,13.95,0.],[5.65,13.89,-.045],[8.72,10.76,-1.34],[10.72,8.23,-1.61],
		[12.74,5.17,-.75],[13.28,4.79,-.71],[15.72,1.41,-.15],[19.7,1.28,0.],[30.81,1.252,0.]]
	for j in range(1,KEYS.size()):
		if t>KEYS[j][0]:continue
		var l:Array=KEYS[j-1]
		var r:Array=KEYS[j]
		var span:float=r[0]-l[0]
		var f:float=clampf((t-l[0])/span,0.,1.)
		return lerpf(l[1],r[1],f*f*(3.-2.*f))+span*f*(1.-f)*((1.-f)*l[2]-f*r[2])
	return 1.252

func frame_at(t:float) -> void:
	black=1.-smoothstep(.54,2.42,t)
	var h:=_track(t)
	lens.fov=26.87+4.94*smoothstep(13.68,16.23,t)-1.54*smoothstep(23.63,30.66,t)
	lens.position=position+Vector3(-.075+.045*sin(t*.44),h,8.405+.044*sin(t*.79))
	lens.rotation=Vector3.ZERO
	var flap:=maxf(0.,t-5.66)
	var airborne:=smoothstep(0.,.38,flap)
	bird.visible=t<7.35
	bird.position=Vector3(1.86+flap*2.65,.0+12.617+flap*1.26,.25+flap*1.65)
	bird.rotation=Vector3(.0,-.26-.33*airborne,-.036*(sin(t*7.))+.26*airborne)
	var f:=1.06*sin(flap*39.)*airborne-.21*(1.-airborne)
	bird.get_node("Prelude_WingR").rotation.x=-f
	bird.get_node("Prelude_WingL").rotation.x=f
	for i in 2:
		two[i].light_energy=2.05*(.12 if i==1 and (t>4.4 and t<4.48 or t>4.56 and t<4.635) else 1.)
	if glass:
		mirror.render_target_update_mode=SubViewport.UPDATE_ALWAYS if h<3.16 else SubViewport.UPDATE_DISABLED
		glass.fov=lens.fov
		glass.position=position+(lens.position-position)*Vector3(1.,-1.,1.)
	_wind(t,h)
	_roll(t)
	_mob(t)
	_enter(t)
	if t>=29.85:_handoff(t)

func _handoff(t:float) -> void:
	# Keep the actor fixed at one set of world coordinates. A crane raises the
	# lens above the exact threshold used by the live collision and navigation map.
	var k:=smoothstep(29.85,RUN,t)
	var point:Vector3=game.player.position
	var aim:=Vector3(lens.position.x,lens.position.y,point.z)
	var actual:Environment=game.town.get_node("WorldEnvironment").environment
	if not pulling:
		game.town.preview=false
		game.town.set_backdrop(false)
		game.town.follow(point)
		game.town.get_node("Harbour/Crown_6").hide()
		game.town.get_node("Harbour/Shelter_06").hide()
		game.town.show()
		for i in game.town.emitters:
			if i>=game.town.data.steam.size()-2:game.town.emitters[i].hide()
		pulling=true
	var daylight:=smoothstep(.1,.98,k)
	var moon:DirectionalLight3D=game.town.get_node("Moon")
	moon.light_energy=.51*daylight
	var close_ratio:=1.-smoothstep(.06,.64,k)
	for i in game.town.lamps:
		var pos:Vector3=game.town.lamps[i].position
		if pos.distance_squared_to(point)<86.:
			game.town.lamps[i].visible=k>.29
	lens.position=lens.position.lerp(point+game.OFFSET,k)
	lens.position.y+=1.69*sin(k*PI)
	lens.look_at(aim.lerp(point+Vector3.UP*.62,k))
	lens.fov=lerpf(lens.fov,42.5*game.zoom,k)
	lens.far=lerpf(34.,82.,k)
	sky.ambient_light_energy=lerpf(.214,actual.ambient_light_energy,daylight)
	sky.ambient_light_color=Color("899eb7").lerp(actual.ambient_light_color,daylight)
	sky.tonemap_exposure=lerpf(.81,actual.tonemap_exposure,daylight)
	sky.volumetric_fog_density=lerpf(.018,actual.volumetric_fog_density,daylight)
	sky.volumetric_fog_length=lerpf(20.,actual.volumetric_fog_length,daylight)
	sky.adjustment_contrast=lerpf(1.009,actual.adjustment_contrast,daylight)
	if k>.024:
		if mirror:mirror.render_target_update_mode=SubViewport.UPDATE_DISABLED
		ground.transparency=1.-close_ratio
		house.get_node("Prelude_Apron").hide()
	if k>.39:
		game.vfx.show()
		game.vfx.track(point,false)
		game.items.show()
		gust.visible_instance_count=0
	if k>.6:
		house.hide()
		game.town.get_node("Harbour/Crown_6").show()
		game.town.get_node("Harbour/Shelter_06").show()
		lens.environment=null
		for i in game.town.emitters:game.town.emitters[i].show()
		for l in get_children():
			if l is Light3D:l.hide()
		for f in fires:f.hide()
		for m in smoke:m.hide()
		if k>.88:
			lead.hide()
			game.player.show()

func release() -> void:
	game.town.get_node("Moon").light_energy=.51
	game.town.get_node("Harbour/Crown_6").show()
	game.town.get_node("Harbour/Shelter_06").show()
	for i in game.town.emitters:game.town.emitters[i].show()
	for i in game.town.lamps:game.town.lamps[i].show()
	game.town.show()
	game.vfx.show()
	lens.near=.12
	lens.environment=null
	hide()
	if mirror:mirror.render_target_update_mode=SubViewport.UPDATE_DISABLED
	queue_free()
