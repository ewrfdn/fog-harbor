extends CharacterBody2D
class_name Zombie

signal died(pos: Vector2, xp_value: int, zombie_type: String)
signal hit_taken(pos: Vector2, damage: float, knockback: Vector2, zombie_type: String)

var zombie_type: String = "walker" # "walker", "runner", "brute"
var max_hp: float = 55.0
var hp: float = 55.0
var move_speed: float = 95.0
var contact_damage: float = 14.0
var xp_value: int = 15
var knockback_resist: float = 0.0
var body_radius: float = 16.0

var target_player: Node2D = null
var _facing: float = 1.0
var _walk_cycle: float = 0.0
var _knockback_vel: Vector2 = Vector2.ZERO
var _hit_flash: float = 0.0
var _attack_cooldown: float = 0.0
var _slide_sign: float = 1.0
var _rng := RandomNumberGenerator.new()


func setup(ztype: String, spawn_pos: Vector2, player_ref: Node2D, difficulty_scale: float = 1.0) -> void:
	zombie_type = ztype
	global_position = spawn_pos
	target_player = player_ref
	_rng.randomize()
	_slide_sign = -1.0 if _rng.randf() < 0.5 else 1.0
	_walk_cycle = _rng.randf_range(0.0, TAU)

	match zombie_type:
		"walker":
			max_hp = 52.0 * difficulty_scale
			move_speed = _rng.randf_range(86.0, 104.0) * (1.0 + (difficulty_scale - 1.0) * 0.12)
			contact_damage = 14.0 * (1.0 + (difficulty_scale - 1.0) * 0.15)
			xp_value = 15
			knockback_resist = 0.0
			body_radius = 16.0
		"runner":
			max_hp = 32.0 * difficulty_scale
			move_speed = _rng.randf_range(168.0, 192.0) * (1.0 + (difficulty_scale - 1.0) * 0.10)
			contact_damage = 11.0 * (1.0 + (difficulty_scale - 1.0) * 0.15)
			xp_value = 20
			knockback_resist = 0.0
			body_radius = 14.0
		"brute":
			max_hp = 215.0 * difficulty_scale
			move_speed = _rng.randf_range(62.0, 74.0) * (1.0 + (difficulty_scale - 1.0) * 0.08)
			contact_damage = 26.0 * (1.0 + (difficulty_scale - 1.0) * 0.18)
			xp_value = 48
			knockback_resist = 0.72
			body_radius = 25.0
	hp = max_hp


func _ready() -> void:
	collision_layer = 4
	collision_mask = 1 | 2 | 4

	var col := CollisionShape2D.new()
	var cap := CapsuleShape2D.new()
	cap.radius = body_radius
	cap.height = body_radius * 2.5
	col.shape = cap
	col.position = Vector2(0, -body_radius * 0.95)
	add_child(col)
	queue_redraw()


func _physics_process(delta: float) -> void:
	if target_player == null or not is_instance_valid(target_player):
		return

	var to_player := target_player.global_position - global_position
	var dist: float = to_player.length()
	var dir := to_player / maxf(dist, 0.001)
	if absf(dir.x) > 0.05:
		_facing = -1.0 if dir.x < 0.0 else 1.0

	velocity = dir * move_speed + _knockback_vel
	_knockback_vel = _knockback_vel.lerp(Vector2.ZERO, delta * 9.0)

	move_and_slide()

	if get_slide_collision_count() > 0:
		for i in range(get_slide_collision_count()):
			var c := get_slide_collision(i)
			var collider := c.get_collider()
			if collider == target_player:
				_try_attack_player()
			elif collider is StaticBody2D:
				var tangent := Vector2(-dir.y, dir.x) * _slide_sign
				global_position += tangent * move_speed * 0.35 * delta

	if dist <= body_radius + 20.0:
		_try_attack_player()

	var anim_rate: float = 13.0 if zombie_type == "runner" else (5.5 if zombie_type == "brute" else 7.2)
	_walk_cycle += delta * anim_rate
	if _hit_flash > 0.0:
		_hit_flash -= delta
	if _attack_cooldown > 0.0:
		_attack_cooldown -= delta

	queue_redraw()


func _try_attack_player() -> void:
	if _attack_cooldown <= 0.0 and target_player.has_method("take_damage"):
		target_player.take_damage(contact_damage)
		_attack_cooldown = 0.65 if zombie_type == "runner" else (1.1 if zombie_type == "brute" else 0.85)


func take_damage(amount: float, kb: Vector2) -> void:
	hp -= amount
	_hit_flash = 0.11
	_knockback_vel += kb * (1.0 - knockback_resist)
	emit_signal("hit_taken", global_position + Vector2(0, -18), amount, kb, zombie_type)
	if hp <= 0.0:
		emit_signal("died", global_position, xp_value, zombie_type)
		queue_free()


func _draw() -> void:
	# Health bar above Brutes when damaged
	if hp < max_hp and zombie_type == "brute":
		var bw: float = 44.0
		var ratio: float = clampf(hp / max_hp, 0.0, 1.0)
		draw_rect(Rect2(-bw * 0.5, -76.0, bw, 6.0), Color(0.08, 0.08, 0.09, 0.88))
		draw_rect(Rect2(-bw * 0.5, -76.0, bw * ratio, 6.0), Color(0.88, 0.16, 0.18, 0.96))

	match zombie_type:
		"walker":
			_draw_45_walker()
		"runner":
			_draw_45_runner()
		"brute":
			_draw_45_brute()


func _draw_45_walker() -> void:
	var flash: bool = _hit_flash > 0.0
	var skin := Color(1.0, 0.90, 0.90) if flash else Color(0.48, 0.57, 0.44)
	var jacket := Color(0.92, 0.45, 0.45) if flash else Color(0.24, 0.26, 0.30)
	var pants := Color(0.75, 0.35, 0.35) if flash else Color(0.16, 0.17, 0.20)
	var blood := Color(0.58, 0.07, 0.08, 0.88)
	var stride: float = sin(_walk_cycle)
	var bob: float = absf(cos(_walk_cycle)) * 2.0
	var f: float = _facing

	# Oval 45° ground shadow
	draw_set_transform(Vector2(0, 2), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, 15.0, Color(0.0, 0.0, 0.0, 0.48))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# Shambling legs
	draw_line(Vector2(-4 * f, -13 - bob), Vector2(-4 * f - stride * 4.5, -1), pants.darkened(0.15), 5.5)
	draw_line(Vector2(4 * f, -13 - bob), Vector2(4 * f + stride * 4.5, -1), pants, 5.5)

	# Back outstretched arm
	draw_line(Vector2(2 * f, -26 - bob), Vector2(16 * f, -23 - bob + stride * 2.5), skin.darkened(0.14), 4.5)

	# Hunched tattered torso
	draw_rect(Rect2(-9 + f * 1.5, -30 - bob, 18, 18), jacket)
	draw_circle(Vector2(2 * f, -21 - bob), 4.5, blood)
	draw_circle(Vector2(-4 * f, -26 - bob), 3.0, blood)
	draw_rect(Rect2(-9 + f * 1.5, -30 - bob, 18, 18), Color(0.08, 0.09, 0.10), false, 1.4)

	# Decayed head slightly hunched forward
	var head := Vector2(3.5 * f, -36 - bob)
	draw_circle(head, 7.6, skin)
	draw_circle(head + Vector2(-2.0 * f, -3.5), 4.6, Color(0.15, 0.14, 0.13, 0.85))
	# Sunken mouth & glowing sickly eyes
	draw_rect(Rect2(head.x + 1.5 * f - 2.0, head.y + 3.0, 4.0, 2.2), Color(0.22, 0.06, 0.06))
	draw_circle(head + Vector2(2.2 * f, -0.5), 1.4, Color(0.88, 0.95, 0.35))
	draw_circle(head + Vector2(5.2 * f, -0.5), 1.4, Color(0.88, 0.95, 0.35))
	draw_arc(head, 7.8, 0.0, TAU, 16, Color(0.10, 0.12, 0.10), 1.2)

	# Front outstretched grasping arm
	draw_line(Vector2(-2 * f, -25 - bob), Vector2(17 * f, -20 - bob - stride * 2.5), jacket.lightened(0.06), 4.8)
	draw_circle(Vector2(18 * f, -20 - bob - stride * 2.5), 2.8, skin)


func _draw_45_runner() -> void:
	var flash: bool = _hit_flash > 0.0
	var skin := Color(1.0, 0.90, 0.90) if flash else Color(0.62, 0.44, 0.42)
	var rags := Color(0.95, 0.42, 0.42) if flash else Color(0.32, 0.14, 0.16)
	var stride: float = sin(_walk_cycle)
	var bob: float = absf(cos(_walk_cycle)) * 3.5
	var f: float = _facing

	# Shadow
	draw_set_transform(Vector2(0, 2), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, 14.0, Color(0.0, 0.0, 0.0, 0.48))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# Fast pumping legs
	draw_line(Vector2(-3 * f, -12 - bob), Vector2(-3 * f - stride * 8.5, -1), Color(0.18, 0.12, 0.13), 4.8)
	draw_line(Vector2(3 * f, -12 - bob), Vector2(3 * f + stride * 8.5, -1), Color(0.24, 0.14, 0.15), 4.8)

	# Hunched forward lean torso
	var torso_poly := PackedVector2Array([
		Vector2(-7 * f, -12 - bob),
		Vector2(6 * f, -12 - bob),
		Vector2(10 * f, -27 - bob),
		Vector2(-4 * f, -27 - bob)
	])
	draw_colored_polygon(torso_poly, rags)

	# Gaunt bloody head thrust forward
	var head := Vector2(8.0 * f, -31.5 - bob)
	draw_circle(head, 6.8, skin)
	draw_circle(head + Vector2(2.4 * f, -0.5), 1.6, Color(1.0, 0.16, 0.14))
	draw_circle(head + Vector2(5.2 * f, -0.5), 1.6, Color(1.0, 0.16, 0.14))
	draw_arc(head, 7.0, 0.0, TAU, 16, Color(0.16, 0.07, 0.08), 1.2)

	# Clawed arms slashing rapidly
	draw_line(Vector2(2 * f, -24 - bob), Vector2(17 * f + stride * 5.0, -18 - bob), skin, 3.8)
	draw_circle(Vector2(18 * f + stride * 5.0, -18 - bob), 2.8, Color(0.72, 0.12, 0.12))


func _draw_45_brute() -> void:
	var flash: bool = _hit_flash > 0.0
	var skin := Color(1.0, 0.85, 0.85) if flash else Color(0.40, 0.35, 0.45)
	var muscle := Color(0.95, 0.45, 0.45) if flash else Color(0.26, 0.22, 0.30)
	var pustule := Color(0.78, 0.96, 0.22, 0.94)
	var stride: float = sin(_walk_cycle)
	var bob: float = absf(cos(_walk_cycle)) * 3.0
	var f: float = _facing

	# Heavy ground shadow
	draw_set_transform(Vector2(0, 4), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, 26.0, Color(0.0, 0.0, 0.0, 0.56))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# Massive stomping legs
	draw_line(Vector2(-8 * f, -20 - bob), Vector2(-8 * f - stride * 6.0, -1), muscle.darkened(0.25), 10.5)
	draw_line(Vector2(8 * f, -20 - bob), Vector2(8 * f + stride * 6.0, -1), muscle.darkened(0.15), 10.5)

	# Back giant arm
	draw_line(Vector2(8 * f, -42 - bob), Vector2(24 * f, -26 - bob + stride * 4.0), skin.darkened(0.15), 9.0)

	# Hulking muscular torso + broad mutated shoulders
	draw_circle(Vector2(-12 * f, -42 - bob), 10.5, skin)
	draw_circle(Vector2(11 * f, -42 - bob), 10.5, skin)
	draw_rect(Rect2(-17, -48 - bob, 34, 30), muscle)
	# Exposed rib scars
	draw_line(Vector2(-6, -34 - bob), Vector2(6, -34 - bob), Color(0.55, 0.16, 0.20), 2.5)
	draw_line(Vector2(-5, -29 - bob), Vector2(5, -29 - bob), Color(0.55, 0.16, 0.20), 2.2)
	# Glowing biohazard mutation pustules
	draw_circle(Vector2(-10 * f, -44 - bob), 4.6, pustule)
	draw_circle(Vector2(7 * f, -38 - bob), 3.8, pustule)
	draw_circle(Vector2(-4 * f, -26 - bob), 3.2, pustule)
	draw_rect(Rect2(-17, -48 - bob, 34, 30), Color(0.09, 0.08, 0.11), false, 2.0)

	# Small heavy mutated Tyrant head
	var head := Vector2(4.0 * f, -55 - bob)
	draw_circle(head, 9.8, skin.lightened(0.06))
	draw_circle(head + Vector2(3.0 * f, -1.0), 2.2, Color(1.0, 0.42, 0.12))
	draw_circle(head + Vector2(7.0 * f, -1.0), 2.2, Color(1.0, 0.42, 0.12))
	draw_arc(head, 10.0, 0.0, TAU, 18, Color(0.10, 0.09, 0.12), 1.6)

	# Front massive clawed arm
	draw_line(Vector2(-10 * f, -40 - bob), Vector2(20 * f, -22 - bob - stride * 4.0), skin, 9.5)
	draw_circle(Vector2(21 * f, -22 - bob - stride * 4.0), 5.8, Color(0.55, 0.14, 0.16))
