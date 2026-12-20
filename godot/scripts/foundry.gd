extends Node
## Single shared instance library. Only lights, colliders & game logic live outside Blender.
const LIBRARY := preload("res://assets/models/Cast.glb")
const TIDE := preload("res://shaders/tide.gdshader")
const TARMAC := preload("res://shaders/asphalt.gdshader")
const FIELD := preload("res://assets/surfaces/Basin.png")
const SURFACE := preload("res://shaders/harbour.gdshader")
const FX := preload("res://shaders/effects.gdshader")
const WEATHER := preload("res://assets/surfaces/concrete_floor_damaged_01_Diffuse.jpg")
const MAPS := {
	"Tarmac":"asphalt_04", "Paver":"concrete_pavement_02", "Masonry":"factory_brick",
	"Brick":"red_bricks_04", "Cast":"dirty_concrete", "Grime":"concrete_floor_damaged_01",
	"Cobbles":"pavement_04", "Shutter":"rusted_shutter", "Ivory":"painted_worn_brick",
	"Soil":"grass_path_2", "Fracture":"broken_brick_wall", "Corrode":"rusty_metal_02",
	"Debris":"concrete_debris", "Rubble":"rubble", "Stained":"concrete_wall_007",
	"Worn":"concrete_floor_worn_02", "AsphaltPatch":"road_damaged_2", "Plate":"metal_grate_rusty",
	"Damaged":"worn_brick_wall"
}
const FX_NAMES := ["Shade","Flame","Sprite","Rain","Ripple"]
const GLOW := {"Glow":2.9, "Weak":0.88,"Crystal":2.5, "Spark":7.0, "SirenBlue":5., "SirenRed":5.}
var library: Node3D
var surfaces := {}
var building_materials: Array[ShaderMaterial]=[]

func _ready() -> void:
	library=LIBRARY.instantiate()
	apply_materials(library,false)

func _exit_tree() -> void:
	library.free()

func make(key:String) -> Node3D:
	var model:Node3D = library.get_node(key).duplicate()
	model.position=Vector3.ZERO
	return model

func mesh(key:String) -> Mesh:
	return library.get_node(key).mesh

func apply_materials(root:Node, city:bool) -> void:
	for node in root.find_children("*","MeshInstance3D",true,false):
		var m:Mesh = node.mesh
		if city and str(node.name).get_slice("_",0) in ["Sedan","Cab","Patrol","Tram","Van","Rescue","EvacBus"]:
			node.set_instance_shader_parameter("vehicle",1.0)
		for i in m.get_surface_count():
			var original:=m.surface_get_material(i)
			if original==null or original is ShaderMaterial:
				continue
			# The shelter sign and the bay skyline are never cut away for player
			# visibility. Keep their blast uniforms separate from the actors.
			var backdrop:=node.name=="Crown_6" or node.name=="IndustrialHeights"
			m.surface_set_material(i,_material(original.resource_name,city or backdrop,backdrop))
		if node.name in ["Rainfall","Ripple","Pool","Contact","Billow","Bonfire","Tracer","Shard","Drop","Flash"]:
			node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func focus(at:Vector3,preview:=false) -> void:
	for surface in building_materials:
		surface.set_shader_parameter("focus",at)
		surface.set_shader_parameter("preview",preview)

func _material(key:String,city:bool,backdrop:=false) -> ShaderMaterial:
	var ref:=("Skyline" if backdrop else ("City" if city else "Kit"))+key
	if surfaces.has(ref):return surfaces[ref]
	var m:=ShaderMaterial.new()
	surfaces[ref]=m
	m.resource_name=ref
	if key in ["Pixel","RedInk","AcidInk"]:
		m.shader=preload("res://shaders/sign_paint.gdshader")
		if city:building_materials.append(m)
		m.set_shader_parameter("ink",["Pixel","RedInk","AcidInk"].find(key))
		m.set_shader_parameter("grit",WEATHER)
		return m
	if key=="Warning":
		m.shader=preload("res://shaders/warning.gdshader")
		return m
	if key in FX_NAMES:
		m.shader=FX
		m.set_shader_parameter("effect",FX_NAMES.find(key))
		m.set_shader_parameter("cloud",WEATHER)
		return m
	if key=="Sea":
		m.shader=TIDE
		m.set_shader_parameter("wind_sea",preload("res://assets/surfaces/WindSea.png"))
		return m
	if key in ["Tarmac","Stripe"]:
		m.shader=TARMAC
		m.set_shader_parameter("paint",key=="Stripe")
		m.set_shader_parameter("field",FIELD)
		for pair in [
			["binder","asphalt_07_Diffuse"],["binder_normal","asphalt_07_nor_gl"],
			["aggregate","asphalt_02_Diffuse"],["aggregate_normal","asphalt_02_nor_gl"],
			["crack_relief","road_damaged_2_Displacement"],["cracked","road_damaged_2_Diffuse"],
			["cracked_normal","road_damaged_2_nor_gl"],["gravel","concrete_debris_Diffuse"],
			["gravel_normal","concrete_debris_nor_gl"],["erosion","asphalt_02_Displacement"],
			["far_detail","aerial_asphalt_01_Diffuse"]
		]:
			m.set_shader_parameter(pair[0],load("res://assets/surfaces/%s.jpg"%pair[1]))
		return m
	m.shader=SURFACE
	m.set_shader_parameter("field",FIELD)
	m.set_shader_parameter("gate",key=="Beacon")
	m.set_shader_parameter("blood",key=="Blood")
	m.set_shader_parameter("glass",key in ["Glass","Standing"])
	m.set_shader_parameter("rubber",key=="RubberMark")
	if key=="Standing":
		m.set_shader_parameter("base_rough",.124)
		m.set_shader_parameter("metal",.18)
	m.set_shader_parameter("enamel",key in ["Car","Armour","Steel"])
	m.set_shader_parameter("clothing",key=="Fabric")
	if city:building_materials.append(m)
	m.set_shader_parameter("open_view",city and not backdrop)
	m.set_shader_parameter("weather",WEATHER)
	if MAPS.has(key):
		m.set_shader_parameter("textured",true)
		m.set_shader_parameter("tint_gain",2.34 if key in ["Grime","Cobbles","Shutter","Brick"] else (1.55 if key in ["Corrode","Fracture","Stained","AsphaltPatch"] else 1.11))
		for pair in [["base_map","Diffuse"],["bump_map","nor_gl"],["wear_map","Rough"]]:
			var path:="res://assets/surfaces/%s_%s.jpg" % [MAPS[key],pair[1]]
			m.set_shader_parameter(pair[0],load(path))
		m.set_shader_parameter("rain_amount",0.34 if key in ["Cast","Masonry","Brick","Shutter","Ivory"] else (0.1 if key=="Soil" else 1.0))
	if key in ["Car","Glass","Gold","Steel","Armour"]:
		m.set_shader_parameter("metal",0.37 if key!="Glass" else .22)
		m.set_shader_parameter("base_rough",.18 if key in ["Glass","Car"] else .32)
	if key=="Blood":m.set_shader_parameter("base_rough",.28)
	if key in GLOW:m.set_shader_parameter("power",GLOW[key])
	if key.begins_with("Siren"):m.set_shader_parameter("beacon",1.0 if key=="SirenRed" else -1.0)
	return m

