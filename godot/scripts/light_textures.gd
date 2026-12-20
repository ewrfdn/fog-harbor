@tool
extends RefCounted
class_name LightTextures

static var _radial_tex: ImageTexture = null
static var _cone_tex: ImageTexture = null


static func get_radial_light() -> ImageTexture:
	if _radial_tex != null:
		return _radial_tex
	var size := 128
	var img := Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
	var center := Vector2(size * 0.5, size * 0.5)
	var radius := size * 0.5
	for y in range(size):
		for x in range(size):
			var d := Vector2(x, y).distance_to(center) / radius
			if d >= 1.0:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
			else:
				var falloff := pow(1.0 - d, 2.0)
				img.set_pixel(x, y, Color(1.0, 1.0, 1.0, falloff))
	_radial_tex = ImageTexture.create_from_image(img)
	return _radial_tex


static func get_flashlight_cone() -> ImageTexture:
	if _cone_tex != null:
		return _cone_tex
	var w := 256
	var h := 256
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	var origin := Vector2(12.0, h * 0.5)
	var max_dist := float(w - 16)
	var half_angle := deg_to_rad(36.0)
	for y in range(h):
		for x in range(w):
			var v := Vector2(x, y) - origin
			var dist := v.length()
			if dist < 2.0:
				img.set_pixel(x, y, Color(1.0, 1.0, 1.0, 0.95))
				continue
			if v.x < -4.0 or dist > max_dist:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			var ang := absf(atan2(v.y, v.x))
			if ang > half_angle:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			var dist_t := clampf(1.0 - (dist / max_dist), 0.0, 1.0)
			var ang_t := clampf(1.0 - (ang / half_angle), 0.0, 1.0)
			var alpha := pow(dist_t, 1.35) * smoothstep(0.0, 0.45, ang_t)
			img.set_pixel(x, y, Color(1.0, 1.0, 1.0, alpha))
	_cone_tex = ImageTexture.create_from_image(img)
	return _cone_tex
