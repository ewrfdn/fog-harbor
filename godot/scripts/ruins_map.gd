@tool
extends Node2D
class_name RuinsMap

const MAP_HALF_SIZE := 1400.0
const ROAD_HALF_WIDTH := 195.0
const WALL_HEIGHT := 46.0

# Static obstacle & prop data
var wall_rects: Array[Rect2] = []
var barricade_rects: Array[Dictionary] = []
var wrecked_cars: Array[Dictionary] = []
var rubble_piles: Array[Dictionary] = []
var cracks: Array[PackedVector2Array] = []
var streetlamps: Array[Dictionary] = []
var fire_barrels: Array[Dictionary] = []
var blood_decals: Array[Dictionary] = []
var biohazard_spots: Array[Vector2] = []

var _flicker_lights: Array[Dictionary] = []
var _runtime_container: Node2D = null
var _time: float = 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	z_index = -10
	_rng.seed = 19980928
	_clear_generated_data()
	_generate_map()
	_build_scene_lights_and_colliders()
	queue_redraw()


func _clear_generated_data() -> void:
	wall_rects.clear()
	barricade_rects.clear()
	wrecked_cars.clear()
	rubble_piles.clear()
	cracks.clear()
	streetlamps.clear()
	fire_barrels.clear()
	blood_decals.clear()
	biohazard_spots.clear()
	_flicker_lights.clear()
	if _runtime_container != null and is_instance_valid(_runtime_container):
		_runtime_container.queue_free()
		_runtime_container = null


func _process(delta: float) -> void:
	_time += delta
	for item: Dictionary in _flicker_lights:
		var light: PointLight2D = item["light"]
		if not is_instance_valid(light):
			continue
		var base_energy: float = item["base_energy"]
		var mode: String = item["mode"]
		var phase: float = item["phase"]
		if mode == "lamp":
			var wave: float = sin(_time * 2.2 + phase) * 0.05
			var glitch: float = 1.0
			if fmod(_time * 1.4 + phase, 9.5) < 0.14:
				glitch = 0.35 if int(_time * 36.0) % 2 == 0 else 0.95
			light.energy = maxf(0.18, (base_energy + wave) * glitch)
		elif mode == "fire":
			var pulse: float = sin(_time * 9.5 + phase) * 0.16 + sin(_time * 16.5 + phase * 2.0) * 0.09
			light.energy = base_energy + pulse
		elif mode == "police_red":
			light.energy = base_energy if fmod(_time * 2.6 + phase, 1.0) < 0.45 else 0.08
		elif mode == "police_blue":
			light.energy = base_energy if fmod(_time * 2.6 + phase, 1.0) >= 0.50 else 0.08
		elif mode == "hazard":
			light.energy = base_energy if fmod(_time + phase, 1.1) < 0.45 else 0.06
	if not Engine.is_editor_hint():
		queue_redraw()


func add_blood_splatter(pos: Vector2, base_color: Color = Color(0.45, 0.05, 0.06, 0.75), scale_mult: float = 1.0) -> void:
	var count: int = _rng.randi_range(3, 6)
	for _i in range(count):
		var offset := Vector2(_rng.randf_range(-18.0, 18.0), _rng.randf_range(-12.0, 12.0)) * scale_mult
		blood_decals.append({
			"pos": pos + offset,
			"radius": _rng.randf_range(4.0, 13.0) * scale_mult,
			"color": base_color.darkened(_rng.randf_range(0.0, 0.25))
		})
	while blood_decals.size() > 260:
		blood_decals.pop_front()
	queue_redraw()


func get_spawn_position(player_pos: Vector2, min_dist: float = 820.0, max_dist: float = 1120.0) -> Vector2:
	for _attempt in range(30):
		var ang: float = _rng.randf_range(0.0, TAU)
		var dist: float = _rng.randf_range(min_dist, max_dist)
		var candidate := player_pos + Vector2(cos(ang), sin(ang)) * dist
		candidate.x = clampf(candidate.x, -MAP_HALF_SIZE + 90.0, MAP_HALF_SIZE - 90.0)
		candidate.y = clampf(candidate.y, -MAP_HALF_SIZE + 90.0, MAP_HALF_SIZE - 90.0)
		if candidate.distance_to(player_pos) < min_dist * 0.72:
			continue
		if not _point_blocked(candidate, 44.0):
			return candidate
	var fallback_angle: float = _rng.randf_range(0.0, TAU)
	var fb := player_pos + Vector2(cos(fallback_angle), sin(fallback_angle)) * min_dist
	fb.x = clampf(fb.x, -MAP_HALF_SIZE + 100.0, MAP_HALF_SIZE - 100.0)
	fb.y = clampf(fb.y, -MAP_HALF_SIZE + 100.0, MAP_HALF_SIZE - 100.0)
	return fb


func _point_blocked(p: Vector2, margin: float) -> bool:
	for r: Rect2 in wall_rects:
		if r.grow(margin).has_point(p):
			return true
	for c: Dictionary in wrecked_cars:
		if p.distance_to(c["pos"]) < 66.0 + margin:
			return true
	for b: Dictionary in barricade_rects:
		if p.distance_to(b["pos"]) < 48.0 + margin:
			return true
	return false


func _generate_map() -> void:
	# 1. Ruined building walls in the 4 city quadrants
	var quadrants: Array[Vector2] = [
		Vector2(-1, -1),
		Vector2(1, -1),
		Vector2(-1, 1),
		Vector2(1, 1)
	]
	for q: Vector2 in quadrants:
		var bx: float = q.x * 540.0
		var by: float = q.y * 540.0
		wall_rects.append(Rect2(bx - 130.0, by - 130.0, 220.0, 32.0))
		wall_rects.append(Rect2(bx - 130.0, by - 98.0, 32.0, 170.0))
		wall_rects.append(Rect2(bx + 58.0, by + 18.0, 32.0, 112.0))
		wall_rects.append(Rect2(bx - 40.0, by + 100.0, 130.0, 32.0))

		var ox: float = q.x * 1020.0
		var oy: float = q.y * 980.0
		wall_rects.append(Rect2(ox - 150.0, oy - 90.0, 240.0, 34.0))
		wall_rects.append(Rect2(ox - 150.0, oy + 40.0, 34.0, 140.0))
		wall_rects.append(Rect2(ox + 90.0, oy - 60.0, 34.0, 180.0))

		wall_rects.append(Rect2(q.x * 980.0 - 45.0, q.y * 420.0 - 30.0, 90.0, 56.0))
		wall_rects.append(Rect2(q.x * 420.0 - 35.0, q.y * 980.0 - 35.0, 74.0, 62.0))

	# 2. Wrecked abandoned cars & Biohazard RPD-style police cruisers (45° oblique cars)
	var car_specs: Array[Dictionary] = [
		{"pos": Vector2(-365, -88), "dir": 1.0, "color": Color(0.22, 0.25, 0.30), "police": true, "hazard": false},
		{"pos": Vector2(465, 92), "dir": -1.0, "color": Color(0.38, 0.17, 0.16), "police": false, "hazard": true},
		{"pos": Vector2(-105, 440), "dir": 1.0, "color": Color(0.20, 0.26, 0.32), "police": false, "hazard": true},
		{"pos": Vector2(115, -490), "dir": -1.0, "color": Color(0.34, 0.31, 0.22), "police": true, "hazard": false},
		{"pos": Vector2(-860, 75), "dir": 1.0, "color": Color(0.24, 0.28, 0.24), "police": false, "hazard": false},
		{"pos": Vector2(920, -90), "dir": -1.0, "color": Color(0.32, 0.22, 0.25), "police": false, "hazard": true},
		{"pos": Vector2(85, 910), "dir": 1.0, "color": Color(0.25, 0.26, 0.30), "police": false, "hazard": false},
		{"pos": Vector2(-95, -940), "dir": -1.0, "color": Color(0.36, 0.28, 0.20), "police": false, "hazard": false},
	]
	for c: Dictionary in car_specs:
		wrecked_cars.append(c)

	# 3. Military quarantine concrete barricades
	var bar_specs: Array[Dictionary] = [
		{"pos": Vector2(-245, -245), "vertical": false},
		{"pos": Vector2(245, 245), "vertical": false},
		{"pos": Vector2(-245, 245), "vertical": false},
		{"pos": Vector2(245, -245), "vertical": false},
		{"pos": Vector2(-680, -135), "vertical": false},
		{"pos": Vector2(690, 140), "vertical": false},
		{"pos": Vector2(-145, 700), "vertical": true},
		{"pos": Vector2(145, -710), "vertical": true},
	]
	for b: Dictionary in bar_specs:
		barricade_rects.append(b)

	# 4. Streetlamps (including 4 around central intersection + avenues for rich scene lighting)
	var lamp_positions: Array[Vector2] = [
		Vector2(-230, -230), Vector2(230, -230),
		Vector2(-230, 230), Vector2(230, 230),
		Vector2(-680, -230), Vector2(680, 230),
		Vector2(-680, 230), Vector2(680, -230),
		Vector2(-230, 720), Vector2(230, -720),
		Vector2(-1120, 230), Vector2(1120, -230),
		Vector2(230, 1120), Vector2(-230, -1120),
	]
	for lp: Vector2 in lamp_positions:
		streetlamps.append({"pos": lp, "phase": _rng.randf_range(0.0, TAU)})

	# 5. Burning oil barrels
	var barrel_positions: Array[Vector2] = [
		Vector2(-340, 310), Vector2(360, -320),
		Vector2(-780, -680), Vector2(790, 710),
		Vector2(-780, 740), Vector2(760, -720),
	]
	for bp: Vector2 in barrel_positions:
		fire_barrels.append({"pos": bp, "phase": _rng.randf_range(0.0, TAU)})

	# 6. Biohazard ground markings
	biohazard_spots = [
		Vector2(0, -115), Vector2(0, 115),
		Vector2(-520, 0), Vector2(520, 0),
	]

	# 7. Asphalt cracks & rubble
	for _i in range(75):
		var start := Vector2(_rng.randf_range(-MAP_HALF_SIZE + 80, MAP_HALF_SIZE - 80), _rng.randf_range(-MAP_HALF_SIZE + 80, MAP_HALF_SIZE - 80))
		var pts := PackedVector2Array()
		pts.append(start)
		var cur := start
		var ang: float = _rng.randf_range(0.0, TAU)
		for _s in range(_rng.randi_range(3, 6)):
			ang += _rng.randf_range(-0.65, 0.65)
			cur += Vector2(cos(ang), sin(ang)) * _rng.randf_range(18.0, 42.0)
			pts.append(cur)
		cracks.append(pts)

	for _i in range(130):
		rubble_piles.append({
			"pos": Vector2(_rng.randf_range(-MAP_HALF_SIZE + 60, MAP_HALF_SIZE - 60), _rng.randf_range(-MAP_HALF_SIZE + 60, MAP_HALF_SIZE - 60)),
			"radius": _rng.randf_range(4.0, 14.0),
			"shade": _rng.randf_range(0.16, 0.28)
		})

	for _i in range(28):
		var bp := Vector2(_rng.randf_range(-1150, 1150), _rng.randf_range(-1150, 1150))
		if bp.length() > 140.0:
			blood_decals.append({
				"pos": bp,
				"radius": _rng.randf_range(8.0, 20.0),
				"color": Color(0.28, 0.04, 0.05, 0.58)
			})


func _build_scene_lights_and_colliders() -> void:
	_runtime_container = Node2D.new()
	_runtime_container.name = "_GeneratedMapNodes"
	add_child(_runtime_container)

	# Scene lights (visible both in editor AND in-game!)
	for sl: Dictionary in streetlamps:
		var l := PointLight2D.new()
		l.position = sl["pos"] + Vector2(0, -18)
		l.texture = LightTextures.get_radial_light()
		l.texture_scale = 7.4
		l.color = Color(1.0, 0.90, 0.66, 1.0) # Warm sodium-vapor streetlamp
		l.energy = 1.15
		_runtime_container.add_child(l)
		_flicker_lights.append({"light": l, "base_energy": 1.15, "mode": "lamp", "phase": sl["phase"]})

	for fb: Dictionary in fire_barrels:
		var fl := PointLight2D.new()
		fl.position = fb["pos"] + Vector2(0, -14)
		fl.texture = LightTextures.get_radial_light()
		fl.texture_scale = 5.6
		fl.color = Color(1.0, 0.48, 0.16, 1.0) # Warm orange burning barrel fire
		fl.energy = 1.35
		_runtime_container.add_child(fl)
		_flicker_lights.append({"light": fl, "base_energy": 1.35, "mode": "fire", "phase": fb["phase"]})

	for c: Dictionary in wrecked_cars:
		if c["police"]:
			var red_l := PointLight2D.new()
			red_l.position = c["pos"] + Vector2(-10, -24)
			red_l.texture = LightTextures.get_radial_light()
			red_l.texture_scale = 4.5
			red_l.color = Color(1.0, 0.16, 0.14, 1.0)
			red_l.energy = 1.15
			_runtime_container.add_child(red_l)
			_flicker_lights.append({"light": red_l, "base_energy": 1.15, "mode": "police_red", "phase": 0.0})

			var blue_l := PointLight2D.new()
			blue_l.position = c["pos"] + Vector2(10, -24)
			blue_l.texture = LightTextures.get_radial_light()
			blue_l.texture_scale = 4.5
			blue_l.color = Color(0.18, 0.48, 1.0, 1.0)
			blue_l.energy = 1.15
			_runtime_container.add_child(blue_l)
			_flicker_lights.append({"light": blue_l, "base_energy": 1.15, "mode": "police_blue", "phase": 0.0})
		elif c["hazard"]:
			var hl := PointLight2D.new()
			hl.position = c["pos"] + Vector2(36.0 * float(c["dir"]), -6.0)
			hl.texture = LightTextures.get_radial_light()
			hl.texture_scale = 3.2
			hl.color = Color(1.0, 0.62, 0.14, 1.0)
			hl.energy = 0.85
			_runtime_container.add_child(hl)
			_flicker_lights.append({"light": hl, "base_energy": 0.85, "mode": "hazard", "phase": _rng.randf_range(0.0, 1.1)})

	# Colliders only needed at runtime
	if Engine.is_editor_hint():
		return

	var boundary_thickness: float = 60.0
	var span: float = MAP_HALF_SIZE * 2.0 + boundary_thickness * 2.0
	var perimeter: Array[Rect2] = [
		Rect2(-MAP_HALF_SIZE - boundary_thickness, -MAP_HALF_SIZE - boundary_thickness, span, boundary_thickness),
		Rect2(-MAP_HALF_SIZE - boundary_thickness, MAP_HALF_SIZE, span, boundary_thickness),
		Rect2(-MAP_HALF_SIZE - boundary_thickness, -MAP_HALF_SIZE, boundary_thickness, MAP_HALF_SIZE * 2.0),
		Rect2(MAP_HALF_SIZE, -MAP_HALF_SIZE, boundary_thickness, MAP_HALF_SIZE * 2.0),
	]
	for pr: Rect2 in perimeter:
		_add_static_box(pr.get_center(), pr.size)

	for wr: Rect2 in wall_rects:
		_add_static_box(wr.get_center(), wr.size)

	for c: Dictionary in wrecked_cars:
		_add_static_box(c["pos"], Vector2(96.0, 42.0))

	for b: Dictionary in barricade_rects:
		var sz := Vector2(24.0, 74.0) if b["vertical"] else Vector2(78.0, 22.0)
		_add_static_box(b["pos"], sz)

	for fb: Dictionary in fire_barrels:
		_add_static_circle(fb["pos"], 16.0)


func _add_static_box(center: Vector2, box_size: Vector2) -> void:
	var body := StaticBody2D.new()
	body.position = center
	body.collision_layer = 1
	body.collision_mask = 0
	var shape := CollisionShape2D.new()
	var rect_shape := RectangleShape2D.new()
	rect_shape.size = box_size
	shape.shape = rect_shape
	body.add_child(shape)
	_runtime_container.add_child(body)


func _add_static_circle(center: Vector2, radius: float) -> void:
	var body := StaticBody2D.new()
	body.position = center
	body.collision_layer = 1
	body.collision_mask = 0
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = radius
	shape.shape = c
	body.add_child(shape)
	_runtime_container.add_child(body)


func _draw() -> void:
	var full_rect := Rect2(-MAP_HALF_SIZE, -MAP_HALF_SIZE, MAP_HALF_SIZE * 2.0, MAP_HALF_SIZE * 2.0)

	# 1. Base ruined concrete / dirt ground
	draw_rect(full_rect, Color(0.18, 0.19, 0.21, 1.0))

	# Subtle 45°-feel foreshortened tile grid (wider than tall)
	var grid_col := Color(0.13, 0.14, 0.16, 0.55)
	var x: float = -MAP_HALF_SIZE
	while x <= MAP_HALF_SIZE:
		draw_line(Vector2(x, -MAP_HALF_SIZE), Vector2(x, MAP_HALF_SIZE), grid_col, 2.0)
		x += 140.0
	var y: float = -MAP_HALF_SIZE
	while y <= MAP_HALF_SIZE:
		draw_line(Vector2(-MAP_HALF_SIZE, y), Vector2(MAP_HALF_SIZE, y), grid_col, 2.0)
		y += 100.0

	# 2. Raised sidewalks with 45° curb lip
	var sw: float = ROAD_HALF_WIDTH + 48.0
	var sw_col := Color(0.25, 0.26, 0.28, 1.0)
	draw_rect(Rect2(-MAP_HALF_SIZE, -sw, MAP_HALF_SIZE * 2.0, sw * 2.0), sw_col)
	draw_rect(Rect2(-sw, -MAP_HALF_SIZE, sw * 2.0, MAP_HALF_SIZE * 2.0), sw_col)
	# Curb edge depth highlight
	draw_rect(Rect2(-MAP_HALF_SIZE, -ROAD_HALF_WIDTH - 8.0, MAP_HALF_SIZE * 2.0, 8.0), Color(0.15, 0.16, 0.17, 1.0))

	# 3. Cracked dark asphalt avenues
	var road_col := Color(0.12, 0.125, 0.14, 1.0)
	draw_rect(Rect2(-MAP_HALF_SIZE, -ROAD_HALF_WIDTH, MAP_HALF_SIZE * 2.0, ROAD_HALF_WIDTH * 2.0), road_col)
	draw_rect(Rect2(-ROAD_HALF_WIDTH, -MAP_HALF_SIZE, ROAD_HALF_WIDTH * 2.0, MAP_HALF_SIZE * 2.0), road_col)

	# Faded yellow road centerlines
	var dash_col := Color(0.62, 0.50, 0.16, 0.62)
	var d: float = -MAP_HALF_SIZE + 40.0
	while d < MAP_HALF_SIZE - 40.0:
		if absf(d) > ROAD_HALF_WIDTH + 30.0:
			draw_rect(Rect2(d, -4.0, 54.0, 8.0), dash_col)
			draw_rect(Rect2(-4.0, d, 8.0, 54.0), dash_col)
		d += 108.0

	# Crosswalk stripes
	var cw_col := Color(0.50, 0.52, 0.52, 0.38)
	for i in range(-4, 5):
		var off: float = i * 34.0
		draw_rect(Rect2(off - 9.0, -ROAD_HALF_WIDTH - 4.0, 18.0, 42.0), cw_col)
		draw_rect(Rect2(off - 9.0, ROAD_HALF_WIDTH - 38.0, 18.0, 42.0), cw_col)
		draw_rect(Rect2(-ROAD_HALF_WIDTH - 4.0, off - 9.0, 42.0, 18.0), cw_col)
		draw_rect(Rect2(ROAD_HALF_WIDTH - 38.0, off - 9.0, 42.0, 18.0), cw_col)

	# 4. Biohazard ground markings (foreshortened oval feel for 45° camera)
	for sp: Vector2 in biohazard_spots:
		_draw_biohazard_mark(sp, 28.0)

	# 5. Asphalt cracks
	for c_pts: PackedVector2Array in cracks:
		draw_polyline(c_pts, Color(0.05, 0.05, 0.06, 0.72), 2.0)

	# 6. Rubble debris
	for rb: Dictionary in rubble_piles:
		var s: float = rb["shade"]
		var r: float = rb["radius"]
		var p: Vector2 = rb["pos"]
		draw_circle(p + Vector2(3, 3), r, Color(0.03, 0.03, 0.04, 0.45))
		draw_circle(p, r, Color(s, s * 0.98, s * 0.95, 0.9))
		draw_circle(p + Vector2(-2, -3), r * 0.55, Color(s + 0.09, s + 0.09, s + 0.08, 0.9))

	# 7. Blood splatters (foreshortened slightly in Y for 45° perspective)
	for bd: Dictionary in blood_decals:
		var p: Vector2 = bd["pos"]
		var r: float = bd["radius"]
		draw_set_transform(p, 0.0, Vector2(1.0, 0.72))
		draw_circle(Vector2.ZERO, r, bd["color"])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# 8. 45° Extruded Ruined Building Walls (sorted by Y so southern walls overlap northern ones)
	var sorted_walls: Array[Rect2] = wall_rects.duplicate()
	sorted_walls.sort_custom(func(a: Rect2, b: Rect2) -> bool: return a.end.y < b.end.y)
	for wr: Rect2 in sorted_walls:
		_draw_45_wall(wr)

	# 9. 45° Concrete military barricades
	for b: Dictionary in barricade_rects:
		_draw_45_barricade(b["pos"], b["vertical"])

	# 10. 45° Wrecked cars & police cruisers
	for c: Dictionary in wrecked_cars:
		_draw_45_car(c["pos"], c["dir"], c["color"], c["police"], c["hazard"])

	# 11. 45° Burning oil barrels
	for fb: Dictionary in fire_barrels:
		_draw_45_fire_barrel(fb["pos"], fb["phase"])

	# 12. 45° Tall streetlamp poles
	for sl: Dictionary in streetlamps:
		_draw_45_streetlamp(sl["pos"])

	# 13. Perimeter quarantine warning border
	draw_rect(full_rect, Color(0.70, 0.20, 0.16, 0.88), false, 8.0)


func _draw_45_wall(wr: Rect2) -> void:
	# Angled ground drop shadow
	var shadow_poly := PackedVector2Array([
		Vector2(wr.position.x, wr.end.y),
		Vector2(wr.end.x, wr.end.y),
		Vector2(wr.end.x + 24.0, wr.end.y + 18.0),
		Vector2(wr.position.x + 24.0, wr.end.y + 18.0)
	])
	draw_colored_polygon(shadow_poly, Color(0.02, 0.02, 0.03, 0.58))

	# Vertical front concrete facade (45° extruded face)
	var front_rect := Rect2(wr.position.x, wr.end.y - WALL_HEIGHT, wr.size.x, WALL_HEIGHT)
	draw_rect(front_rect, Color(0.24, 0.23, 0.24, 1.0))
	# Grime gradient near base of wall
	draw_rect(Rect2(front_rect.position.x, front_rect.end.y - 12.0, front_rect.size.x, 12.0), Color(0.14, 0.14, 0.15, 0.85))
	# Horizontal concrete panel seam
	draw_line(
		Vector2(front_rect.position.x, front_rect.position.y + WALL_HEIGHT * 0.5),
		Vector2(front_rect.end.x, front_rect.position.y + WALL_HEIGHT * 0.5),
		Color(0.14, 0.14, 0.15, 0.75), 2.0
	)
	# Broken dark window slits on wide walls
	if wr.size.x >= 120.0:
		var win_x: float = wr.position.x + 28.0
		while win_x < wr.end.x - 36.0:
			draw_rect(Rect2(win_x, front_rect.position.y + 10.0, 22.0, 18.0), Color(0.06, 0.07, 0.09, 0.92))
			draw_rect(Rect2(win_x, front_rect.position.y + 10.0, 22.0, 18.0), Color(0.32, 0.31, 0.30, 0.8), false, 1.5)
			win_x += 58.0
	draw_rect(front_rect, Color(0.10, 0.10, 0.11, 1.0), false, 2.0)

	# Top roof slab shifted up by WALL_HEIGHT
	var roof_rect := Rect2(wr.position.x, wr.position.y - WALL_HEIGHT, wr.size.x, wr.size.y)
	draw_rect(roof_rect, Color(0.34, 0.33, 0.32, 1.0))
	draw_rect(Rect2(roof_rect.position.x, roof_rect.end.y - 5.0, roof_rect.size.x, 5.0), Color(0.44, 0.43, 0.41, 1.0))
	draw_rect(roof_rect, Color(0.12, 0.12, 0.13, 1.0), false, 2.0)


func _draw_45_barricade(pos: Vector2, vertical: bool) -> void:
	var w: float = 24.0 if vertical else 78.0
	var d: float = 74.0 if vertical else 22.0
	var h: float = 18.0
	# Shadow
	draw_rect(Rect2(pos.x - w * 0.5 + 8.0, pos.y - d * 0.5 + 7.0, w, d), Color(0.02, 0.02, 0.03, 0.52))
	# Front face
	var front := Rect2(pos.x - w * 0.5, pos.y + d * 0.5 - h, w, h)
	draw_rect(front, Color(0.28, 0.29, 0.30, 1.0))
	# Hazard stripes on front face
	if not vertical:
		for i in range(-2, 3):
			draw_rect(Rect2(pos.x + i * 16.0 - 4.0, front.position.y + 3.0, 8.0, h - 6.0), Color(0.82, 0.64, 0.14, 0.85))
	draw_rect(front, Color(0.10, 0.10, 0.11, 1.0), false, 1.8)
	# Top cap
	var top := Rect2(pos.x - w * 0.5, pos.y - d * 0.5 - h, w, d)
	draw_rect(top, Color(0.38, 0.39, 0.40, 1.0))
	draw_rect(top, Color(0.12, 0.12, 0.13, 1.0), false, 1.8)


func _draw_45_car(pos: Vector2, dir: float, body_col: Color, police: bool, hazard: bool) -> void:
	draw_set_transform(pos, 0.0, Vector2(dir, 1.0))
	# Ground shadow
	draw_rect(Rect2(-50, -8, 106, 32), Color(0.02, 0.02, 0.03, 0.58))
	# Tires (visible from 45° side view)
	draw_circle(Vector2(-28, 14), 10.0, Color(0.08, 0.08, 0.09))
	draw_circle(Vector2(-28, 14), 4.5, Color(0.32, 0.34, 0.36))
	draw_circle(Vector2(28, 14), 10.0, Color(0.08, 0.08, 0.09))
	draw_circle(Vector2(28, 14), 4.5, Color(0.32, 0.34, 0.36))
	# Lower side chassis (45° side wall)
	draw_rect(Rect2(-48, -8, 96, 22), body_col.darkened(0.16))
	if police:
		# Classic RPD white side door panel
		draw_rect(Rect2(-18, -7, 36, 19), Color(0.76, 0.78, 0.80))
	# Hood & trunk top surface
	draw_rect(Rect2(-48, -22, 96, 15), body_col)
	# Cabin side windows & roof (elevated in 45° view)
	draw_rect(Rect2(-24, -34, 48, 14), body_col.lightened(0.08))
	# Slanted windshield & side glass
	draw_rect(Rect2(-20, -21, 18, 11), Color(0.10, 0.14, 0.19, 0.92))
	draw_rect(Rect2(2, -21, 18, 11), Color(0.10, 0.14, 0.19, 0.92))
	# Shattered glass cracks
	draw_line(Vector2(5, -19), Vector2(16, -11), Color(0.72, 0.78, 0.84, 0.55), 1.4)
	# Outlines
	draw_rect(Rect2(-48, -22, 96, 36), Color(0.07, 0.07, 0.08), false, 2.0)
	draw_rect(Rect2(-24, -34, 48, 14), Color(0.07, 0.07, 0.08), false, 1.8)

	# Police rooftop red/blue lightbar
	if police:
		var red_on: bool = fmod(_time * 2.6, 1.0) < 0.45
		draw_rect(Rect2(-10, -39, 10, 6), Color(1.0, 0.18, 0.16) if red_on else Color(0.35, 0.08, 0.08))
		draw_rect(Rect2(0, -39, 10, 6), Color(0.20, 0.55, 1.0) if not red_on else Color(0.08, 0.16, 0.35))
	elif hazard and fmod(_time, 1.1) < 0.45:
		draw_circle(Vector2(47, -4), 4.5, Color(1.0, 0.70, 0.16, 0.95))

	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_45_fire_barrel(pos: Vector2, phase: float) -> void:
	# Shadow
	draw_set_transform(pos + Vector2(6, 5), 0.0, Vector2(1.0, 0.65))
	draw_circle(Vector2.ZERO, 18.0, Color(0.02, 0.02, 0.03, 0.58))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# Cylindrical barrel side (45° upright)
	draw_rect(Rect2(pos.x - 14.0, pos.y - 24.0, 28.0, 26.0), Color(0.26, 0.18, 0.15))
	draw_line(Vector2(pos.x - 14.0, pos.y - 12.0), Vector2(pos.x + 14.0, pos.y - 12.0), Color(0.14, 0.10, 0.09), 2.0)
	draw_rect(Rect2(pos.x - 14.0, pos.y - 24.0, 28.0, 26.0), Color(0.08, 0.07, 0.07), false, 1.8)
	# Oval top opening
	draw_set_transform(pos + Vector2(0, -24), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, 14.0, Color(0.12, 0.09, 0.08))
	draw_arc(Vector2.ZERO, 14.0, 0.0, TAU, 18, Color(0.36, 0.28, 0.24), 2.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# Rising animated fire flames
	var flick: float = sin(_time * 13.0 + phase) * 3.0
	draw_circle(pos + Vector2(0, -28), 11.0, Color(0.96, 0.36, 0.08, 0.9))
	draw_circle(pos + Vector2(flick * 0.6, -34 + flick * 0.4), 7.5, Color(1.0, 0.68, 0.16, 0.94))
	draw_circle(pos + Vector2(-flick * 0.4, -31), 4.8, Color(1.0, 0.92, 0.42, 0.96))


func _draw_45_streetlamp(pos: Vector2) -> void:
	# Shadow on pavement
	draw_line(pos, pos + Vector2(32, 16), Color(0.02, 0.02, 0.03, 0.45), 6.0)
	# Pole base
	draw_circle(pos, 7.0, Color(0.18, 0.20, 0.22))
	# Tall vertical metal pole (45° perspective height)
	draw_line(pos, pos + Vector2(0, -64), Color(0.24, 0.26, 0.29), 5.0)
	# Overhanging arm toward road
	var arm_dir: float = -1.0 if pos.x > 0.0 else 1.0
	draw_line(pos + Vector2(0, -62), pos + Vector2(arm_dir * 22.0, -68), Color(0.26, 0.28, 0.32), 4.0)
	# Glowing lamp head
	var head_pos := pos + Vector2(arm_dir * 24.0, -66)
	draw_circle(head_pos, 9.0, Color(1.0, 0.90, 0.62, 0.35))
	draw_circle(head_pos, 5.0, Color(1.0, 0.96, 0.78, 0.98))


func _draw_biohazard_mark(center: Vector2, r: float) -> void:
	draw_set_transform(center, 0.0, Vector2(1.0, 0.72))
	var col := Color(0.75, 0.58, 0.12, 0.30)
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 24, col, 3.0)
	for i in range(3):
		var a: float = i * (TAU / 3.0) - PI * 0.5
		var c := Vector2(cos(a), sin(a)) * (r * 0.42)
		draw_arc(c, r * 0.36, 0.0, TAU, 16, col, 3.0)
	draw_circle(Vector2.ZERO, r * 0.16, Color(0.12, 0.125, 0.14, 0.9))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
