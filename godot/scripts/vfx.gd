extends Node2D
class_name VfxLayer

var _particles: Array[Dictionary] = []
var _popups: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	z_index = 12
	_rng.randomize()


func spawn_blood_burst(pos: Vector2, dir: Vector2, count: int = 8, color: Color = Color(0.68, 0.06, 0.08, 0.95)) -> void:
	var base_ang := dir.angle() if dir.length_squared() > 0.01 else _rng.randf_range(0.0, TAU)
	for _i in range(count):
		var ang := base_ang + _rng.randf_range(-0.9, 0.9)
		var spd := _rng.randf_range(75.0, 240.0)
		_particles.append({
			"pos": pos,
			"vel": Vector2(cos(ang), sin(ang)) * spd,
			"radius": _rng.randf_range(2.2, 5.2),
			"life": _rng.randf_range(0.18, 0.42),
			"max_life": 0.42,
			"color": color.darkened(_rng.randf_range(0.0, 0.25))
		})


func spawn_damage_popup(pos: Vector2, amount: int, is_big: bool = false) -> void:
	_popups.append({
		"pos": pos + Vector2(_rng.randf_range(-10.0, 10.0), -18.0),
		"text": str(amount),
		"life": 0.55,
		"max_life": 0.55,
		"color": Color(1.0, 0.85, 0.28) if is_big else Color(0.96, 0.92, 0.88),
		"size": 16 if is_big else 13
	})


func _process(delta: float) -> void:
	var dirty := false
	for i in range(_particles.size() - 1, -1, -1):
		var p := _particles[i]
		p["pos"] += p["vel"] * delta
		p["vel"] *= pow(0.06, delta)
		p["life"] -= delta
		dirty = true
		if p["life"] <= 0.0:
			_particles.remove_at(i)

	for i in range(_popups.size() - 1, -1, -1):
		var pop := _popups[i]
		pop["pos"].y -= 42.0 * delta
		pop["life"] -= delta
		dirty = true
		if pop["life"] <= 0.0:
			_popups.remove_at(i)

	if dirty:
		queue_redraw()


func _draw() -> void:
	for p in _particles:
		var a := clampf(p["life"] / p["max_life"], 0.0, 1.0)
		var c: Color = p["color"]
		c.a = a
		draw_circle(p["pos"], p["radius"] * (0.5 + 0.5 * a), c)

	var font := ThemeDB.fallback_font
	for pop in _popups:
		var a := clampf(pop["life"] / pop["max_life"], 0.0, 1.0)
		var c: Color = pop["color"]
		c.a = a
		draw_string(font, pop["pos"], pop["text"], HORIZONTAL_ALIGNMENT_CENTER, -1, pop["size"], c)
