extends Node3D
class_name RuinsMap3D
## All visible geometry is imported from Blender. Layout.json is its collision / anchor companion.
const DATA_PATH := "res://assets/models/Layout.json"
const BOUNDS := Rect2(-199.5,-151.5,399.,303.)
const DECK := Rect2(100.23,187.23,55.54,47.54)
const ROOF_Y := 32.
var floor_y:=0.
const NAMES := ["圣湾急诊中心","钟楼市政厅","东线车站","河岸夜市","长夜影院","六码头"]
const CELL := 0.8
const MARGIN := 0.67
var data: Dictionary
var layout := AStarGrid2D.new()
var roofs := {}
var crowns := {}
var sources: Array[Dictionary]=[]
var lamps := {}
var emitters := {}
var floor_stains:Array[Node3D]=[]
var observer:=Vector3.ZERO
var distant:Array[Node3D]=[]
var preview:=false
var _last:=Vector3(400,0,0)
var _phase:=0.0
var interior:=-1
var _refresh:=0.0
var gate_open:=false
var boat:Node3D
var _ship_anchor:=Vector3.ZERO
var _pilot:SpotLight3D
var _incoming:=0.

static func flat(p:Vector3) -> Vector2:
	return Vector2(p.x,p.z)

static func place(p:Vector2) -> Vector3:
	return Vector3(p.x,0,p.y)

static func point(item:Array) -> Vector3:
	return Vector3(item[-2],0,item[-1])

static func district(p:Vector3) -> int:
	return (0 if p.x< -64 else (1 if p.x<64 else 2))+(3 if p.z>0 else 0)

func _ready() -> void:
	data=JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	Foundry.apply_materials($Harbour,true)
	for child in $Harbour.get_children():
		if str(child.name).begins_with("MenuDistant"):
			distant.append(child)
			child.hide()
		if str(child.name).begins_with("Roof_"):
			roofs[int(str(child.name).get_slice("_",1))]=child
		if str(child.name).begins_with("Crown_"):
			crowns[int(str(child.name).get_slice("_",1))]=child
	boat=$Harbour.get_node_or_null("RescueBoat")
	if boat!=null:_ship_anchor=boat.position
	_build_collision()
	for item:Array in data.lights:
		var height:float=item[2]+(ROOF_Y if item[1]>185. else 0.)
		sources.append({"p":Vector3(item[0],height,item[1]),"color":Color(item[3]),"power":float(item[4]),"r":float(item[5]),"kind":item[6]})
	set_gate(false)
	move_ship(0.)
	follow(Vector3.ZERO)

func _build_collision() -> void:
	layout.region=Rect2i(-250,-190,501,485)
	layout.cell_size=Vector2.ONE*CELL
	layout.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	layout.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	layout.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	layout.update()
	layout.fill_solid_region(layout.region)
	layout.fill_solid_region(Rect2i(-248,-188,497,377),false)
	layout.fill_solid_region(Rect2i(127,235,68,58),false)
	# Local physics bodies keep the broad phase fine-grained, even in the larger districts.
	var groups:Dictionary={}
	for item:Array in data.barriers:
		var p:=Vector2(item[0],item[1])
		var half:=Vector2(item[2],item[3])*.5
		var angle:float=item[4]
		var height:float=item[5]
		var key:=(p/24.).floor()
		if not groups.has(key):
			var body:=StaticBody3D.new()
			body.collision_layer=1
			body.collision_mask=0
			add_child(body)
			groups[key]=body
		var col:=CollisionShape3D.new()
		var shape:=BoxShape3D.new()
		shape.size=Vector3(half.x*2,height+.2,half.y*2)
		col.shape=shape
		col.position=place(p)+Vector3.UP*(height*.5-.1)
		col.rotation.y=angle
		groups[key].add_child(col)
		var size:=half+Vector2.ONE*MARGIN
		var ext:=Vector2(absf(cos(angle))*size.x+absf(sin(angle))*size.y,absf(sin(angle))*size.x+absf(cos(angle))*size.y)
		var lo:=Vector2i(((p-ext)/CELL).ceil())
		var hi:=Vector2i(((p+ext)/CELL).floor())
		for y in range(lo.y,hi.y+1):
			for x in range(lo.x,hi.x+1):
				var cell:=Vector2i(x,y)
				var d:=(Vector2(cell)*CELL-p).rotated(angle).abs()
				if d.x<=size.x and d.y<=size.y and layout.is_in_boundsv(cell):
					layout.set_point_solid(cell)

	_remove_isolated_cells()

func _remove_isolated_cells() -> void:
	# A thin gap between two angled bodies can leave one unconnected free cell.
	# Only admit regions that are reachable from one of the two level entrances.
	var visited:=PackedByteArray()
	var size:=layout.region.size
	var origin:=layout.region.position
	visited.resize(size.x*size.y)
	var frontier:Array[Vector2i]=[cell_at(point(data.start)),cell_at(point(data.defence))]
	var count:=0
	while count<frontier.size():
		var node:=frontier[count]
		count+=1
		for offset in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var next:Vector2i=node+offset
			var k:=(next.y-origin.y)*size.x+next.x-origin.x
			if visited[k]==0 and clear(next):
				visited[k]=1
				frontier.append(next)
	for y in size.y:
		for x in size.x:
			if visited[y*size.x+x]!=0:continue
			var test:=origin+Vector2i(x,y)
			if clear(test):layout.set_point_solid(test,true)

func cell_at(p:Vector3) -> Vector2i:
	return Vector2i((flat(p)/CELL).round())

func clear(cell:Vector2i) -> bool:
	return layout.is_in_boundsv(cell) and not layout.is_point_solid(cell)

func nearest_cell(p:Vector3) -> Vector2i:
	var base:=cell_at(p)
	if clear(base):return base
	var closest:=base
	var best:=INF
	for limit in range(1,7):
		for y in range(-limit,limit+1):
			for x in range(-limit,limit+1):
				var q:=base+Vector2i(x,y)
				if not clear(q):continue
				var d:=(Vector2(q)*CELL).distance_squared_to(flat(p))
				if d<best:
					closest=q
					best=d
		if best<INF:return closest
	return base

func route(a:Vector3,b:Vector3) -> PackedVector2Array:
	var u:=nearest_cell(a)
	var v:=nearest_cell(b)
	if not clear(u) or not clear(v):return []
	return layout.get_point_path(u,v)

func line_open(a:Vector3,b:Vector3,y:=.55) -> bool:
	var p:=PhysicsRayQueryParameters3D.create(a+Vector3.UP*y,b+Vector3.UP*y,1)
	return get_world_3d().direct_space_state.intersect_ray(p).is_empty()

func spawn_site(player:Vector3,arena:bool,heading:=Vector3.ZERO) -> Vector3:
	for i in range(52):
		var v:Vector3
		if arena:
			v=point(data.defence)
			match randi()%4:
				0: v+=Vector3(randf_range(-3,3),0,-22.45)
				1: v+=Vector3(randf_range(-3,3),0,22.45)
				2: v+=Vector3(-26.33,0,randf_range(-2.65,2.65))
				3: v+=Vector3(26.33,0,randf_range(-2.65,2.65))
			if v.distance_to(player)<16.0 or v.distance_to(player)>42:continue
		else:
			var bias:=heading.rotated(Vector3.UP,randf_range(-.93,.93)) if i<8 and randf()<.38 and not heading.is_zero_approx() else Vector3.FORWARD.rotated(Vector3.UP,randf_range(0,TAU))
			v=player+bias*randf_range(20.,30.)
			if not BOUNDS.has_point(flat(v)):continue
		var c:=cell_at(v)
		if clear(c):return place(Vector2(c)*CELL)
	return Vector3.INF

func set_backdrop(active:bool) -> void:
	for node:Node3D in distant:
		node.visible=active

func follow(p:Vector3) -> void:
	observer=p
	Foundry.focus(p,preview)
	var at:=flat(p)
	interior=-1
	for item:Array in data.rooms:
		var d:=(Vector2(item[1],item[2])-at).abs()
		if d.x<item[3]*.5 and d.y<item[4]*.5:interior=int(item[0])
		if crowns.has(int(item[0])):
			var delta_z:float=at.y-item[2]
			if int(item[0])==6:
				# Keep the open storefront intact until we actually pass the shutter.
				crowns[6].visible=preview or d.x>11. or delta_z>3.81 or delta_z< -13.4
			else:
				crowns[int(item[0])].visible=preview or d.x>12.8 or delta_z< -10.8 or delta_z>13.6
		if roofs.has(int(item[0])):
			roofs[int(item[0])].visible=preview or d.x>17.2 or d.y>16.
	if _last.distance_squared_to(p)>3.24:
		_last=p
		_refresh_nearby()

# Simulation uses a local XZ plane. Keep the city, water and roof in a single
# rigid frame while changing the origin from street level to the landing pad.
func set_floor(height:float) -> void:
	if floor_y==height:return
	var delta:=floor_y-height
	floor_y=height
	$Harbour.position.y=-height
	for source:Dictionary in sources:source.p.y+=delta
	for node:Node3D in lamps.values():node.position.y+=delta
	for node:Node3D in emitters.values():node.position.y+=delta
	for node:Node3D in floor_stains:node.position.y+=delta
	_last=Vector3(-2000.,0.,0.)

func _refresh_nearby() -> void:
	for i in sources.size():
		var info:Dictionary=sources[i]
		var distance:float=info.p.distance_squared_to(observer)
		if distance>1849:
			if lamps.has(i):
				lamps[i].queue_free()
				lamps.erase(i)
			continue
		if not lamps.has(i):
			var omni:=OmniLight3D.new()
			omni.position=info.p
			omni.light_color=info.color
			omni.omni_range=info.r
			omni.omni_attenuation=1.02
			omni.light_energy=info.power
			omni.light_specular=.35
			omni.light_volumetric_fog_energy=.46 if info.kind=="fire" else .18
			add_child(omni)
			lamps[i]=omni
	for i in data.steam.size():
		var entry:Array=data.steam[i]
		var anchor:=Vector3(entry[0],entry[2]+(ROOF_Y if entry[1]>185. else 0.)-floor_y,entry[1])
		if anchor.distance_squared_to(observer)>1521:
			if emitters.has(i):
				emitters[i].queue_free()
				emitters.erase(i)
			continue
		if emitters.has(i):continue
		var root:=Node3D.new()
		root.position=anchor
		add_child(root)
		emitters[i]=root
		if i>=data.steam.size()-2:root.scale=Vector3(.39,.438,.419)
		if entry[3]==1:
			var f:=Foundry.make("Bonfire")
			root.add_child(f)
		for n in range(5):
			var smoke:=Foundry.make("Billow") as MeshInstance3D
			smoke.rotation_degrees.x=49.
			smoke.set_instance_shader_parameter("soot",float(entry[3]))
			root.add_child(smoke)

func _process(delta:float) -> void:
	_phase+=delta
	for i:int in lamps:
		var light:OmniLight3D=lamps[i]
		var source:Dictionary=sources[i]
		var scale_light:float=1.
		var t:=_phase+i
		match source.kind:
			"red":scale_light=.04+.96*smoothstep(.11,.3,sin(_phase*10.))
			"blue":scale_light=.04+.96*smoothstep(.11,.3,-sin(_phase*10.))
			"gate":
				light.light_color=Color("58f3cc") if gate_open else Color("ff5036")
				scale_light=.72+.27*sin(t*4.)
			"fire":scale_light=1.+.11*sin(t*14.)+.093*cos(t*26.)
			"neon","lamp":
				if i%4==0 and sin(t*1.35)>.961:scale_light=.27 if sin(t*51.)>0 else .86
		light.light_energy=scale_light*source.power*(1.65 if source.kind in ["fire","blue","red","headlamp"] else (3.23 if source.kind=="steady" else 3.65))*(1.-smoothstep(33.,43.,observer.distance_to(light.position)))
	for i:int in emitters:
		var e:Node3D=emitters[i]
		if i==data.steam.size()-1 and crowns.has(6):e.visible=crowns[6].visible
		for j in e.get_child_count():
			var cloud:Node3D=e.get_child(j)
			if cloud.name=="Bonfire":continue
			var f:=fposmod(_phase*.39+j*.2+i*.173,1.)
			cloud.position=Vector3(f*f*1.88+.27*sin(f*9),.41+f*4.45,f*.52)
			cloud.scale=Vector3.ONE*maxf(.01,(1.9+f*3.4)*sin(f*PI))

func set_gate(active:bool) -> void:
	gate_open=active
	if Foundry.surfaces.has("CityBeacon"):
		Foundry.surfaces["CityBeacon"].set_shader_parameter("unlocked",active)

func move_ship(approach:float,departure:=0.) -> void:
	if boat==null:return
	var t:=clampf(approach,0.,1.)
	boat.position=_ship_anchor+Vector3((-1.+smoothstep(0.,1.,t))*95.-departure,.071*sin(_phase*.9),0.)
	if Foundry.surfaces.has("CitySea"):
		var throttle:float=sin(t*PI)
		if departure>0.:throttle=-(1.-minf(departure/93.,1.))
		Foundry.surfaces["CitySea"].set_shader_parameter("launch",Vector3(boat.position.x,boat.position.z,throttle))
	boat.rotation.y=PI
	boat.rotation.x=.012*sin(_phase*.8)
	boat.rotation.z=.021*cos(_phase*.63)
	if t>0.64 and not _pilot:
		_pilot=SpotLight3D.new()
		_pilot.position=Vector3(4.62,5.59,0.)
		_pilot.light_color=Color("bceaff")
		_pilot.light_energy=79.
		_pilot.spot_range=57.
		_pilot.spot_angle=18.2
		_pilot.spot_angle_attenuation=1.24
		_pilot.spot_attenuation=1.1
		_pilot.light_volumetric_fog_energy=1.56
		_pilot.light_specular=.16
		boat.add_child(_pilot)
		var deck_light:=OmniLight3D.new()
		deck_light.position=Vector3(.8,6.85,5.35)
		deck_light.light_color=Color("92c8f6")
		deck_light.omni_range=13.6
		deck_light.light_energy=8.7
		deck_light.light_specular=.21
		deck_light.light_volumetric_fog_energy=.09
		boat.add_child(deck_light)
		var lantern:=OmniLight3D.new()
		lantern.position=Vector3(6.27,4.4,3.04)
		lantern.light_color=Color("ffd39c")
		lantern.omni_range=6.14
		lantern.light_energy=3.4
		lantern.light_specular=.23
		lantern.light_volumetric_fog_energy=.12
		boat.add_child(lantern)
	if _pilot:
		_pilot.look_at(Vector3(130+sin(_phase*.43)*21.,0.,201.+cos(_phase*.74)*6.6))

func add_blood_splatter(pos:Vector3,big:=false,heading:=Vector3.ZERO) -> void:
	var mi:=Foundry.make("Pool")
	mi.position=Vector3(pos.x,.102+randf()*.008,pos.z)
	mi.rotation.y=randf()*TAU if heading.is_zero_approx() else atan2(heading.x,heading.z)+randf_range(-.3,.3)
	mi.scale=Vector3.ONE*(1.33 if big else randf_range(.63,.95))
	add_child(mi)
	floor_stains.append(mi)
	if floor_stains.size()>92:floor_stains.pop_front().queue_free()

