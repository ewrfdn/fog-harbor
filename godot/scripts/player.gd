@tool
extends CharacterBody2D
class_name Player

signal stats_changed
signal player_died
signal camera_shake_requested(amount: float)
signal bullet_spawn_requested(pos: Vector2, dir: Vector2, damage: float, speed: float, knockback: float, style: String)

# Base stats
const BASE_HP := 100.0
const BASE_MOVE_SPEED := 230.0
const SPRINT_MULT := 1.62
const BASE_FIRE_RATE := 4.4
const BASE_DAMAGE := 25.0
const SHOTGUN_BASE_RATE := 2.35
const GATLING_BASE_RATE := 18.5
const WEAPON_PIVOT := Vector2(0.0, -21.0)

# Upgradeable stats
var max_hp: float = BASE_HP
var hp: float = BASE_HP
var hp_regen_rate: float = 0.0
var fire_rate_bonus: float = 0.0
var damage_bonus: float = 0.0
var move_speed_bonus: float = 0.0

# Temporary power weapons (30s)
var temp_weapon: String = ""
var temp_weapon_timer: float = 0.0
const TEMP_WEAPON_DURATION := 30.0

# Stamina for Shift sprint
var max_stamina: float = 100.0
var stamina: float = 100.0
var _sprint_exhausted: bool = false
var is_sprinting: bool = false

# Combat / animation state
var aim_angle: float = 0.0
var _facing: float = 1.0
var _fire_cooldown: float = 0.0
var _walk_cycle: float = 0.0
var _recoil_offset: float = 0.0
var _muzzle_flash_timer: float = 0.0
var _gatling_spin: float = 0.0
var _hit_flash_timer: float = 0.0
var _invuln_timer: float = 0.0
var _is_dead: bool = false

# Muzzle flash light only (no flashlight cone; scene has its own streetlamps/fires/police lights)
var _muzzle_light: PointLight2D = null
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 4
	_rng.randomize()

	if Engine.is_editor_hint():
		queue_redraw()
		return

	if get_node_or_null("PlayerCollision") == null:
		var col := CollisionShape2D.new()
		col.name = "PlayerCollision"
		var circle := CircleShape2D.new()
		circle.radius = 15.0
		col.shape = circle
		col.position = Vector2(0, -6)
		add_child(col)

	_muzzle_light = PointLight2D.new()
	_muzzle_light.texture = LightTextures.get_radial_light()
	_muzzle_light.texture_scale = 3.0
	_muzzle_light.color = Color(1.0, 0.76, 0.36, 1.0)
	_muzzle_light.energy = 0.0
	add_child(_muzzle_light)

	emit_signal("stats_changed")
	queue_redraw()


func _physics_process(delta: float) -> void:
	if Engine.is_editor_hint() or _is_dead:
		return

	# 1. Mouse aim direction (from chest/weapon pivot)
	var mouse_pos := get_global_mouse_position()
	var pivot_world := global_position + WEAPON_PIVOT
	aim_angle = (mouse_pos - pivot_world).angle()
	_facing = -1.0 if cos(aim_angle) < 0.0 else 1.0

	# 2. WASD movement + Shift sprint
	var move_dir := Vector2.ZERO
	if Input.is_action_pressed("move_up") or Input.is_key_pressed(KEY_W):
		move_dir.y -= 1.0
	if Input.is_action_pressed("move_down") or Input.is_key_pressed(KEY_S):
		move_dir.y += 1.0
	if Input.is_action_pressed("move_left") or Input.is_key_pressed(KEY_A):
		move_dir.x -= 1.0
	if Input.is_action_pressed("move_right") or Input.is_key_pressed(KEY_D):
		move_dir.x += 1.0
	if move_dir.length_squared() > 0.0:
		move_dir = move_dir.normalized()

	var shift_held: bool = Input.is_action_pressed("sprint") or Input.is_key_pressed(KEY_SHIFT)
	var wants_sprint: bool = shift_held and move_dir.length_squared() > 0.0 and not _sprint_exhausted

	if wants_sprint and stamina > 0.0:
		is_sprinting = true
		stamina = maxf(0.0, stamina - 34.0 * delta)
		if stamina <= 0.0:
			_sprint_exhausted = true
			is_sprinting = false
	else:
		is_sprinting = false
		stamina = minf(max_stamina, stamina + 24.0 * delta)
		if _sprint_exhausted and stamina >= 25.0:
			_sprint_exhausted = false

	var speed: float = BASE_MOVE_SPEED * (1.0 + move_speed_bonus)
	if is_sprinting:
		speed *= SPRINT_MULT

	velocity = move_dir * speed
	move_and_slide()

	if velocity.length() > 10.0:
		_walk_cycle += delta * (14.5 if is_sprinting else 9.2)
	else:
		_walk_cycle = lerpf(_walk_cycle, 0.0, delta * 9.0)

	# 3. Auto HP Regeneration
	if hp_regen_rate > 0.0 and hp < max_hp:
		hp = minf(max_hp, hp + max_hp * hp_regen_rate * delta)

	# 4. Temporary weapon countdown
	if temp_weapon != "":
		temp_weapon_timer -= delta
		if temp_weapon_timer <= 0.0:
			temp_weapon = ""
			temp_weapon_timer = 0.0
			emit_signal("stats_changed")

	# 5. Auto-fire when walking normally or standing still (pauses during Shift sprint)
	_fire_cooldown = maxf(0.0, _fire_cooldown - delta)
	if not is_sprinting:
		if _fire_cooldown <= 0.0:
			_fire_weapon()
		if temp_weapon == "gatling":
			_gatling_spin += delta * 28.0
	else:
		_gatling_spin += delta * 2.0

	# 6. Visual timers
	_recoil_offset = lerpf(_recoil_offset, 0.0, delta * 18.0)
	if _muzzle_light != null:
		if _muzzle_flash_timer > 0.0:
			_muzzle_flash_timer -= delta
			_muzzle_light.position = WEAPON_PIVOT + Vector2(30.0, 0.0).rotated(aim_angle)
			_muzzle_light.energy = 1.65 if temp_weapon == "shotgun" else 1.15
		else:
			_muzzle_light.energy = 0.0

	if _hit_flash_timer > 0.0:
		_hit_flash_timer -= delta
	if _invuln_timer > 0.0:
		_invuln_timer -= delta

	queue_redraw()


func _fire_weapon() -> void:
	var fire_rate_mult: float = 1.0 + fire_rate_bonus
	var dmg_mult: float = 1.0 + damage_bonus
	var muzzle_world := global_position + WEAPON_PIVOT + Vector2(30.0, 0.0).rotated(aim_angle)

	if temp_weapon == "shotgun":
		var pellets: int = 7
		var spread_rad: float = deg_to_rad(28.0)
		var pellet_dmg: float = BASE_DAMAGE * 1.35 * dmg_mult
		for i in range(pellets):
			var frac: float = float(i) / float(pellets - 1) - 0.5
			var jitter: float = _rng.randf_range(-0.035, 0.035)
			var dir := Vector2.RIGHT.rotated(aim_angle + frac * spread_rad + jitter)
			emit_signal("bullet_spawn_requested", muzzle_world, dir, pellet_dmg, 960.0, 240.0, "shotgun")
		_fire_cooldown = 1.0 / (SHOTGUN_BASE_RATE * fire_rate_mult)
		_recoil_offset = 6.5
		_muzzle_flash_timer = 0.065
		emit_signal("camera_shake_requested", 5.5)

	elif temp_weapon == "gatling":
		var spread: float = _rng.randf_range(-0.105, 0.105)
		var dir := Vector2.RIGHT.rotated(aim_angle + spread)
		var dmg: float = BASE_DAMAGE * 0.72 * dmg_mult
		var barrel_world := global_position + WEAPON_PIVOT + Vector2(34.0, sin(_gatling_spin) * 2.5).rotated(aim_angle)
		emit_signal("bullet_spawn_requested", barrel_world, dir, dmg, 1160.0, 85.0, "gatling")
		_fire_cooldown = 1.0 / (GATLING_BASE_RATE * fire_rate_mult)
		_recoil_offset = 3.2
		_muzzle_flash_timer = 0.04
		emit_signal("camera_shake_requested", 2.2)

	else:
		var spread: float = _rng.randf_range(-0.028, 0.028)
		var dir := Vector2.RIGHT.rotated(aim_angle + spread)
		var dmg: float = BASE_DAMAGE * dmg_mult
		emit_signal("bullet_spawn_requested", muzzle_world, dir, dmg, 1040.0, 125.0, "rifle")
		_fire_cooldown = 1.0 / (BASE_FIRE_RATE * fire_rate_mult)
		_recoil_offset = 3.6
		_muzzle_flash_timer = 0.045
		emit_signal("camera_shake_requested", 1.5)


func take_damage(amount: float) -> void:
	if _is_dead or _invuln_timer > 0.0:
		return
	hp = maxf(0.0, hp - amount)
	_hit_flash_timer = 0.18
	_invuln_timer = 0.38
	emit_signal("camera_shake_requested", 9.0)
	emit_signal("stats_changed")
	if hp <= 0.0:
		_is_dead = true
		emit_signal("player_died")


func apply_upgrade(upgrade_id: String) -> void:
	match upgrade_id:
		"shotgun_30s":
			temp_weapon = "shotgun"
			temp_weapon_timer = TEMP_WEAPON_DURATION
		"gatling_30s":
			temp_weapon = "gatling"
			temp_weapon_timer = TEMP_WEAPON_DURATION
		"fire_rate":
			fire_rate_bonus += 0.125
		"damage":
			damage_bonus += 0.10
		"max_hp":
			var added: float = BASE_HP * 0.10
			max_hp += added
			hp = minf(max_hp, hp + added)
		"hp_regen":
			hp_regen_rate += 0.01
		"move_speed":
			move_speed_bonus += 0.05
	emit_signal("stats_changed")


func get_active_weapon_name() -> String:
	if temp_weapon == "shotgun":
		return "无限散弹枪"
	if temp_weapon == "gatling":
		return "加特林机枪"
	return "战术步枪"


func _draw() -> void:
	# 45° Three-Quarter Upright Adult Male Survivor (origin = feet for Y-sorting)
	var stride: float = sin(_walk_cycle)
	var bob: float = absf(cos(_walk_cycle)) * (3.5 if is_sprinting else 2.0)
	var lean_x: float = (4.0 if is_sprinting else 0.0) * _facing

	var flash: bool = _hit_flash_timer > 0.0
	var pants_col := Color(0.85, 0.30, 0.30) if flash else Color(0.18, 0.21, 0.24)
	var jacket_col := Color(0.90, 0.32, 0.32) if flash else Color(0.25, 0.32, 0.27)
	var vest_col := Color(0.95, 0.40, 0.40) if flash else Color(0.14, 0.16, 0.19)
	var skin_col := Color(1.0, 0.65, 0.65) if flash else Color(0.86, 0.68, 0.56)
	var hair_col := Color(0.11, 0.09, 0.08)
	var boot_col := Color(0.10, 0.09, 0.09)
	var outline := Color(0.06, 0.07, 0.08)

	# 1. Oval 45° ground shadow
	draw_set_transform(Vector2(0, 2), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, 16.0, Color(0.0, 0.0, 0.0, 0.52))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# 2. Legs & Combat Boots (animated stepping)
	var step_x: float = stride * (7.5 if is_sprinting else 5.0)
	var left_hip := Vector2(-4.5 * _facing, -14.0 - bob * 0.5)
	var right_hip := Vector2(4.5 * _facing, -14.0 - bob * 0.5)
	var left_foot := Vector2(-4.5 * _facing - step_x, -2.0 + maxf(0.0, -stride) * 3.0)
	var right_foot := Vector2(4.5 * _facing + step_x, -2.0 + maxf(0.0, stride) * 3.0)

	draw_line(left_hip, left_foot, pants_col.darkened(0.12), 6.2)
	draw_line(right_hip, right_foot, pants_col, 6.2)
	draw_rect(Rect2(left_foot - Vector2(4.0, 2.5), Vector2(8.5, 5.0)), boot_col)
	draw_rect(Rect2(right_foot - Vector2(4.0, 2.5), Vector2(8.5, 5.0)), boot_col)

	# 3. Broad Masculine Torso (tactical field jacket + Kevlar vest)
	var torso_top := -31.0 - bob
	draw_rect(Rect2(-10.0 + lean_x * 0.4, torso_top, 20.0, 18.0), jacket_col)
	# Tactical vest + chest pouches + belt
	draw_rect(Rect2(-8.0 + lean_x * 0.4, torso_top + 1.0, 16.0, 15.0), vest_col)
	draw_rect(Rect2(-9.5 + lean_x * 0.4, torso_top + 15.0, 19.0, 3.0), Color(0.10, 0.10, 0.11))
	draw_rect(Rect2(-6.0 + lean_x * 0.4, torso_top + 10.0, 4.5, 4.0), Color(0.24, 0.27, 0.30))
	draw_rect(Rect2(1.5 + lean_x * 0.4, torso_top + 10.0, 4.5, 4.0), Color(0.24, 0.27, 0.30))
	draw_rect(Rect2(-10.0 + lean_x * 0.4, torso_top, 20.0, 18.0), outline, false, 1.5)

	# 4. Adult Male Head (neck, jawline, face, eyes, short dark tactical haircut)
	var head_pos := Vector2(lean_x * 0.7, -38.5 - bob)
	# Neck
	draw_rect(Rect2(head_pos.x - 3.5, head_pos.y + 5.5, 7.0, 5.0), skin_col.darkened(0.12))
	# Head + jawline
	draw_circle(head_pos, 8.2, skin_col)
	draw_rect(Rect2(head_pos.x - 6.5, head_pos.y, 13.0, 7.5), skin_col)
	# Short dark male hair (top + back)
	draw_arc(head_pos + Vector2(0, -1.5), 8.2, PI, TAU, 16, hair_col, 4.5)
	draw_circle(head_pos + Vector2(-2.2 * _facing, -3.5), 6.2, hair_col)
	draw_rect(Rect2(head_pos.x - 8.0, head_pos.y - 7.0, 16.0, 5.0), hair_col)
	# Eyes & serious brow facing aim side
	var eye_y: float = head_pos.y + 0.5
	draw_circle(Vector2(head_pos.x + 2.0 * _facing, eye_y), 1.3, Color(0.10, 0.10, 0.12))
	draw_circle(Vector2(head_pos.x + 5.2 * _facing, eye_y), 1.3, Color(0.10, 0.10, 0.12))
	# Subtle stubble / jaw shadow
	draw_rect(Rect2(head_pos.x - 4.0, head_pos.y + 4.8, 8.5, 2.2), Color(0.32, 0.25, 0.20, 0.35))
	draw_arc(head_pos, 8.4, 0.0, TAU, 20, outline, 1.3)

	# 5. Arms & Active Weapon (rotates 360° toward mouse, or tucked while sprinting)
	var pivot := WEAPON_PIVOT + Vector2(lean_x * 0.4, -bob)
	if is_sprinting:
		draw_line(pivot + Vector2(-8 * _facing, -3), pivot + Vector2(8 * _facing, 5), jacket_col.darkened(0.08), 5.0)
		draw_line(pivot + Vector2(6 * _facing, -4), pivot + Vector2(14 * _facing, -12), Color(0.24, 0.26, 0.29), 4.0)
	else:
		var flip_y: float = -1.0 if _facing < 0.0 else 1.0
		draw_set_transform(pivot, aim_angle, Vector2(1.0, flip_y))
		var recoil: float = -_recoil_offset

		# Faint tactical red laser sight on default rifle
		if temp_weapon == "" and not Engine.is_editor_hint():
			draw_line(Vector2(28.0 + recoil, -1.0), Vector2(210.0, -1.0), Color(1.0, 0.16, 0.16, 0.20), 1.2)

		# Support arm & trigger arm
		draw_line(Vector2(-3.0, -4.0), Vector2(14.0 + recoil, 1.5), jacket_col.darkened(0.08), 4.8)
		draw_line(Vector2(-3.0, 4.0), Vector2(8.0 + recoil, 2.5), jacket_col, 4.8)
		draw_circle(Vector2(14.5 + recoil, 1.5), 2.8, Color(0.16, 0.16, 0.18))
		draw_circle(Vector2(8.5 + recoil, 2.5), 2.8, Color(0.16, 0.16, 0.18))

		_draw_weapon(recoil)

		# Muzzle flash
		if _muzzle_flash_timer > 0.0:
			var fx: float = 31.0 + recoil
			var fscale: float = 1.75 if temp_weapon == "shotgun" else (1.35 if temp_weapon == "gatling" else 1.0)
			draw_circle(Vector2(fx + 5.0 * fscale, -1.0), 6.5 * fscale, Color(1.0, 0.65, 0.18, 0.80))
			draw_circle(Vector2(fx + 3.0 * fscale, -1.0), 3.6 * fscale, Color(1.0, 0.96, 0.72, 0.96))
			draw_line(Vector2(fx, -1.0), Vector2(fx + 14.0 * fscale, -1.0), Color(1.0, 0.92, 0.55, 0.9), 2.5)
			draw_line(Vector2(fx + 3.0, -1.0 - 7.0 * fscale), Vector2(fx + 3.0, -1.0 + 7.0 * fscale), Color(1.0, 0.85, 0.45, 0.85), 2.0)

		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_weapon(recoil: float) -> void:
	if temp_weapon == "shotgun":
		draw_rect(Rect2(2.0 + recoil, -4.0, 14.0, 5.5), Color(0.22, 0.24, 0.26))
		draw_rect(Rect2(15.0 + recoil, -4.0, 16.0, 5.0), Color(0.34, 0.36, 0.40))
		draw_rect(Rect2(16.0 + recoil, -1.0, 9.0, 4.0), Color(0.48, 0.28, 0.15))
		draw_rect(Rect2(29.0 + recoil, -4.5, 4.0, 5.5), Color(0.14, 0.15, 0.16))
	elif temp_weapon == "gatling":
		draw_circle(Vector2(10.0 + recoil, 6.0), 5.5, Color(0.22, 0.27, 0.19))
		draw_rect(Rect2(4.0 + recoil, -5.0, 13.0, 9.0), Color(0.20, 0.22, 0.26))
		var spin_off: float = sin(_gatling_spin) * 1.4
		draw_line(Vector2(17.0 + recoil, -3.5 + spin_off), Vector2(35.0 + recoil, -3.5 + spin_off), Color(0.48, 0.52, 0.56), 2.2)
		draw_line(Vector2(17.0 + recoil, -0.5), Vector2(35.0 + recoil, -0.5), Color(0.34, 0.38, 0.42), 2.4)
		draw_line(Vector2(17.0 + recoil, 2.5 - spin_off), Vector2(35.0 + recoil, 2.5 - spin_off), Color(0.48, 0.52, 0.56), 2.2)
		draw_rect(Rect2(24.0 + recoil, -4.5, 2.6, 8.0), Color(0.15, 0.16, 0.18))
		draw_rect(Rect2(32.0 + recoil, -4.5, 2.6, 8.0), Color(0.15, 0.16, 0.18))
	else:
		# Tactical assault rifle
		draw_rect(Rect2(2.0 + recoil, -3.5, 16.0, 5.0), Color(0.20, 0.22, 0.26))
		draw_rect(Rect2(18.0 + recoil, -2.8, 12.0, 3.0), Color(0.32, 0.35, 0.40))
		draw_rect(Rect2(10.0 + recoil, 1.5, 4.0, 5.0), Color(0.15, 0.16, 0.18)) # Magazine
