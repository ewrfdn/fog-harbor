extends Node2D
class_name XpOrb

signal collected(xp_amount: int)

var xp_amount: int = 15
var target_player: Node2D = null
var _pulse: float = 0.0
var _magnet_speed: float = 0.0
var _is_big: bool = false

const MAGNET_RADIUS := 155.0
const COLLECT_RADIUS := 22.0


func setup(pos: Vector2, amount: int, player_ref: Node2D) -> void:
	global_position = pos
	xp_amount = amount
	target_player = player_ref
	_is_big = amount >= 35
	_pulse = randf_range(0.0, TAU)


func _ready() -> void:
	z_index = 2
	# Keep XP crystals visibly glowing in the dark night ruins
	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	material = mat
	queue_redraw()


func _process(delta: float) -> void:
	_pulse += delta * 5.0
	if target_player != null and is_instance_valid(target_player):
		var to_p := target_player.global_position - global_position
		var dist := to_p.length()
		if dist <= COLLECT_RADIUS:
			emit_signal("collected", xp_amount)
			queue_free()
			return
		elif dist <= MAGNET_RADIUS or _magnet_speed > 0.0:
			_magnet_speed = minf(560.0, _magnet_speed + 980.0 * delta)
			global_position += (to_p / maxf(dist, 0.001)) * _magnet_speed * delta
	queue_redraw()


func _draw() -> void:
	var glow := 0.85 + sin(_pulse) * 0.15
	var r := 8.0 if _is_big else 5.5
	var outer_col := Color(0.18, 0.95, 0.65, 0.28 * glow) if not _is_big else Color(0.35, 0.85, 1.0, 0.34 * glow)
	var core_col := Color(0.28, 1.0, 0.72, 0.95) if not _is_big else Color(0.45, 0.92, 1.0, 0.98)

	# Outer soft aura
	draw_circle(Vector2.ZERO, r * 1.9, outer_col)
	# Diamond crystal shape
	var pts := PackedVector2Array([
		Vector2(0, -r),
		Vector2(r * 0.72, 0),
		Vector2(0, r),
		Vector2(-r * 0.72, 0)
	])
	draw_colored_polygon(pts, core_col)
	draw_circle(Vector2(-r * 0.15, -r * 0.2), r * 0.28, Color(0.92, 1.0, 0.96, 0.95))
