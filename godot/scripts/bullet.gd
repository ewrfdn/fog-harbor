extends Area2D
class_name Bullet

var direction: Vector2 = Vector2.RIGHT
var speed: float = 980.0
var damage: float = 24.0
var knockback: float = 120.0
var lifetime: float = 0.85
var style: String = "rifle" # "rifle", "shotgun", "gatling"
var _hit_done := false


func setup(pos: Vector2, dir: Vector2, dmg: float, spd: float, kb: float, bullet_style: String) -> void:
	global_position = pos
	direction = dir.normalized()
	rotation = direction.angle()
	damage = dmg
	speed = spd
	knockback = kb
	style = bullet_style
	if style == "shotgun":
		lifetime = 0.42
	elif style == "gatling":
		lifetime = 0.78
	else:
		lifetime = 0.85


func _ready() -> void:
	z_index = 4
	collision_layer = 8
	collision_mask = 1 | 4 # World walls (1) + Zombies (4)
	monitoring = true
	monitorable = false

	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 5.5 if style == "shotgun" else 4.0
	shape.shape = circle
	add_child(shape)

	body_entered.connect(_on_body_entered)
	queue_redraw()


func _physics_process(delta: float) -> void:
	global_position += direction * speed * delta
	lifetime -= delta
	if lifetime <= 0.0:
		queue_free()


func _on_body_entered(body: Node2D) -> void:
	if _hit_done:
		return
	if body.has_method("take_damage"):
		_hit_done = true
		body.take_damage(damage, direction * knockback)
		queue_free()
	else:
		# Hit a wall or wrecked car
		_hit_done = true
		queue_free()


func _draw() -> void:
	if style == "shotgun":
		# Heavy glowing orange-gold buckshot pellet with short fiery tail
		draw_line(Vector2(-16, 0), Vector2(4, 0), Color(1.0, 0.55, 0.15, 0.55), 5.0)
		draw_line(Vector2(-10, 0), Vector2(5, 0), Color(1.0, 0.88, 0.45, 0.95), 3.0)
		draw_circle(Vector2(3, 0), 3.2, Color(1.0, 0.97, 0.8, 1.0))
	elif style == "gatling":
		# Dense rapid tracer round
		draw_line(Vector2(-24, 0), Vector2(5, 0), Color(1.0, 0.78, 0.22, 0.50), 3.4)
		draw_line(Vector2(-12, 0), Vector2(6, 0), Color(1.0, 0.95, 0.65, 0.95), 2.0)
		draw_circle(Vector2(5, 0), 2.2, Color(1.0, 1.0, 0.9, 1.0))
	else:
		# Standard rifle tracer
		draw_line(Vector2(-20, 0), Vector2(5, 0), Color(0.95, 0.85, 0.45, 0.45), 3.2)
		draw_line(Vector2(-10, 0), Vector2(5, 0), Color(1.0, 0.95, 0.72, 0.95), 2.0)
		draw_circle(Vector2(4, 0), 2.4, Color(1.0, 1.0, 0.92, 1.0))
