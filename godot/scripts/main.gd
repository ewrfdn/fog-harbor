extends Node2D

const MAX_ACTIVE_ZOMBIES := 85

@onready var _ruins_map: RuinsMap = $RuinsMap
@onready var _player: Player = $WorldYSort/Player
@onready var _camera: Camera2D = $WorldYSort/Player/Camera2D
@onready var _zombies_root: Node2D = $WorldYSort/Zombies
@onready var _orbs_root: Node2D = $WorldYSort/XpOrbs
@onready var _bullets_root: Node2D = $Bullets
@onready var _vfx: VfxLayer = $VfxLayer
@onready var _ui: GameUI = $GameUI

# Progression & game state
var _elapsed: float = 0.0
var _kills: int = 0
var _level: int = 1
var _xp: int = 0
var _xp_needed: int = 45
var _pending_levelups: int = 0
var _is_game_over: bool = false

# Spawning & camera shake
var _spawn_timer: float = 0.6
var _shake_amount: float = 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	get_tree().paused = false
	_rng.randomize()

	_player.bullet_spawn_requested.connect(_on_bullet_spawn_requested)
	_player.camera_shake_requested.connect(_on_camera_shake_requested)
	_player.player_died.connect(_on_player_died)
	_camera.make_current()

	_ui.upgrade_chosen.connect(_on_upgrade_chosen)
	_ui.restart_requested.connect(_on_restart_requested)

	# Initial wave around the intersection
	for _i in range(5):
		_spawn_zombie("walker")
	_spawn_zombie("runner")

	_ui.show_banner("生化废墟暗夜求生 —— 生存下去！", Color(0.95, 0.35, 0.32))
	_ui.update_hud(_player, _level, _xp, _xp_needed, _kills, _elapsed)


func _process(delta: float) -> void:
	if _is_game_over:
		return

	_elapsed += delta

	# Camera shake decay
	if _shake_amount > 0.05:
		_camera.offset = Vector2(
			_rng.randf_range(-_shake_amount, _shake_amount),
			_rng.randf_range(-_shake_amount, _shake_amount)
		)
		_shake_amount = lerpf(_shake_amount, 0.0, delta * 14.0)
	else:
		_camera.offset = Vector2.ZERO
		_shake_amount = 0.0

	# Escalating zombie spawner
	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		_spawn_wave_tick()

	_ui.update_hud(_player, _level, _xp, _xp_needed, _kills, _elapsed)


func _spawn_wave_tick() -> void:
	var active: int = _zombies_root.get_child_count()
	var interval: float = clampf(1.25 - _elapsed * 0.005, 0.36, 1.25)
	_spawn_timer = interval

	if active >= MAX_ACTIVE_ZOMBIES:
		return

	var batch: int = 1 + int(_elapsed / 50.0)
	batch = mini(batch, 4)

	for _i in range(batch):
		if _zombies_root.get_child_count() >= MAX_ACTIVE_ZOMBIES:
			break
		var ztype: String = _pick_zombie_type()
		_spawn_zombie(ztype)


func _pick_zombie_type() -> String:
	var r: float = _rng.randf()
	var brute_chance: float = 0.0
	if _elapsed >= 12.0 or _kills >= 6:
		brute_chance = clampf(0.10 + _elapsed * 0.0008, 0.10, 0.24)
	var runner_chance: float = clampf(0.22 + _elapsed * 0.0012, 0.22, 0.38)

	if r < brute_chance:
		return "brute"
	elif r < brute_chance + runner_chance:
		return "runner"
	return "walker"


func _spawn_zombie(ztype: String) -> void:
	var pos: Vector2 = _ruins_map.get_spawn_position(_player.global_position, 820.0, 1120.0)
	var difficulty: float = 1.0 + _elapsed / 120.0
	var z := Zombie.new()
	z.setup(ztype, pos, _player, difficulty)
	z.hit_taken.connect(_on_zombie_hit)
	z.died.connect(_on_zombie_died)
	_zombies_root.add_child(z)


func _on_bullet_spawn_requested(pos: Vector2, dir: Vector2, damage: float, speed: float, knockback: float, style: String) -> void:
	var b := Bullet.new()
	b.setup(pos, dir, damage, speed, knockback, style)
	_bullets_root.add_child(b)


func _on_camera_shake_requested(amount: float) -> void:
	_shake_amount = maxf(_shake_amount, amount)


func _on_zombie_hit(pos: Vector2, damage: float, knockback: Vector2, zombie_type: String) -> void:
	var blood_col := Color(0.55, 0.12, 0.42, 0.92) if zombie_type == "brute" else Color(0.72, 0.06, 0.08, 0.95)
	_vfx.spawn_blood_burst(pos, knockback, 6, blood_col)
	_vfx.spawn_damage_popup(pos, int(round(damage)), damage >= 35.0)


func _on_zombie_died(pos: Vector2, xp_value: int, zombie_type: String) -> void:
	_kills += 1
	var scale_mult: float = 1.6 if zombie_type == "brute" else 1.0
	var blood_col := Color(0.32, 0.06, 0.22, 0.72) if zombie_type == "brute" else Color(0.45, 0.04, 0.05, 0.72)
	_ruins_map.add_blood_splatter(pos, blood_col, scale_mult)
	_vfx.spawn_blood_burst(pos + Vector2(0, -16), Vector2.ZERO, 16 if zombie_type == "brute" else 10, blood_col.lightened(0.25))

	var orb := XpOrb.new()
	orb.setup(pos, xp_value, _player)
	orb.collected.connect(_on_xp_collected)
	_orbs_root.add_child(orb)


func _on_xp_collected(amount: int) -> void:
	if _is_game_over:
		return
	_xp += amount
	while _xp >= _xp_needed:
		_xp -= _xp_needed
		_level += 1
		_xp_needed = int(45 + (_level - 1) * 28 + pow(float(_level - 1), 1.35) * 10.0)
		_pending_levelups += 1

	if _pending_levelups > 0 and not get_tree().paused:
		_open_next_levelup()


func _open_next_levelup() -> void:
	_pending_levelups -= 1
	get_tree().paused = true
	var choices := UpgradeData.pick_three()
	_ui.show_level_up(choices, _level)


func _on_upgrade_chosen(upgrade_id: String) -> void:
	_player.apply_upgrade(upgrade_id)
	match upgrade_id:
		"shotgun_30s":
			_ui.show_banner("已装备【无限散弹枪】30秒！", Color(1.0, 0.62, 0.20))
		"gatling_30s":
			_ui.show_banner("已装备【加特林机枪】30秒！弹幕倾泻！", Color(1.0, 0.84, 0.24))
		"fire_rate":
			_ui.show_banner("射速永久提升 +12.5%！", Color(0.35, 0.88, 1.0))
		"damage":
			_ui.show_banner("子弹威力永久增大 +10%！", Color(0.98, 0.36, 0.36))
		"max_hp":
			_ui.show_banner("最大生命值永久 +10%！", Color(0.36, 0.92, 0.50))
		"hp_regen":
			_ui.show_banner("生命自动回复 +1%/秒！", Color(0.42, 0.96, 0.72))
		"move_speed":
			_ui.show_banner("移动速度永久 +5%！", Color(0.72, 0.62, 1.0))

	if _pending_levelups > 0:
		_open_next_levelup()
	else:
		get_tree().paused = false


func _on_player_died() -> void:
	_is_game_over = true
	get_tree().paused = true
	_ui.show_game_over(_elapsed, _kills, _level)


func _on_restart_requested() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()
