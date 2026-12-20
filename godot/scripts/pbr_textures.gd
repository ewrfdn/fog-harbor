@tool
extends RefCounted
class_name PbrTextures

static var _cache: Dictionary = {}


static func get_wet_asphalt() -> StandardMaterial3D:
	if _cache.has("wet_asphalt"):
		return _cache["wet_asphalt"]

	var sz: int = 256
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var rough_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var grain := FastNoiseLite.new()
	grain.seed = 101
	grain.noise_type = FastNoiseLite.TYPE_SIMPLEX
	grain.frequency = 0.14
	grain.fractal_octaves = 4

	var puddle := FastNoiseLite.new()
	puddle.seed = 202
	puddle.noise_type = FastNoiseLite.TYPE_PERLIN
	puddle.frequency = 0.018
	puddle.fractal_octaves = 3

	var crack := FastNoiseLite.new()
	crack.seed = 303
	crack.noise_type = FastNoiseLite.TYPE_CELLULAR
	crack.frequency = 0.032

	for y in range(sz):
		for x in range(sz):
			var g: float = grain.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var p: float = puddle.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var c: float = absf(crack.get_noise_2d(float(x), float(y)))
			var is_crack: float = 1.0 if c < 0.045 else 0.0

			# Wet puddle zones have very low roughness (mirror-like wet night reflection)
			var wet: float = smoothstep(0.50, 0.64, p)
			var base_v: float = lerpf(0.065, 0.115, g) * (1.0 - wet * 0.35) * (1.0 - is_crack * 0.65)
			albedo_img.set_pixel(x, y, Color(base_v * 0.94, base_v * 0.98, base_v * 1.08, 1.0))

			var h: float = g * (1.0 - wet * 0.8) * (1.0 - is_crack * 0.9)
			bump_img.set_pixel(x, y, Color(h, h, h, 1.0))

			var rough_v: float = lerpf(0.84, 0.10, wet)
			rough_img.set_pixel(x, y, Color(rough_v, rough_v, rough_v, 1.0))

	bump_img.bump_map_to_normal_map(2.2)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 0.85
	mat.roughness_texture = ImageTexture.create_from_image(rough_img)
	mat.roughness = 1.0
	mat.metallic = 0.08
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(0.16, 0.16, 0.16)
	_cache["wet_asphalt"] = mat
	return mat


static func get_sidewalk_concrete() -> StandardMaterial3D:
	if _cache.has("sidewalk"):
		return _cache["sidewalk"]

	var sz: int = 256
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var noise := FastNoiseLite.new()
	noise.seed = 404
	noise.frequency = 0.07
	noise.fractal_octaves = 4

	var grime := FastNoiseLite.new()
	grime.seed = 405
	grime.frequency = 0.025

	for y in range(sz):
		for x in range(sz):
			var n: float = noise.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var gr: float = grime.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var seam: bool = (x % 128 < 4) or (y % 128 < 4)
			var v: float = lerpf(0.16, 0.25, n) * lerpf(0.76, 1.0, gr)
			if seam:
				v *= 0.45
			albedo_img.set_pixel(x, y, Color(v, v * 1.01, v * 1.02, 1.0))
			var h: float = 0.12 if seam else (0.55 + n * 0.35)
			bump_img.set_pixel(x, y, Color(h, h, h, 1.0))

	bump_img.bump_map_to_normal_map(2.5)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 0.9
	mat.roughness = 0.82
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(0.28, 0.28, 0.28)
	_cache["sidewalk"] = mat
	return mat


static func get_brick_wall(tint: Color = Color(0.26, 0.18, 0.16)) -> StandardMaterial3D:
	var key: String = "brick_%s" % tint.to_html(false)
	if _cache.has(key):
		return _cache[key]

	var sz: int = 256
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var noise := FastNoiseLite.new()
	noise.seed = 505
	noise.frequency = 0.08
	noise.fractal_octaves = 3

	var bw: int = 32
	var bh: int = 16
	for y in range(sz):
		var row: int = y / bh
		var ox: int = (bw / 2) if (row % 2 == 1) else 0
		for x in range(sz):
			var lx: int = (x + ox) % bw
			var ly: int = y % bh
			var mortar: bool = (lx < 3) or (ly < 3)
			var n: float = noise.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var brick_var: float = float(((row * 17 + ((x + ox) / bw) * 31) % 11)) / 11.0
			if mortar:
				var mv: float = 0.12 + n * 0.05
				albedo_img.set_pixel(x, y, Color(mv, mv, mv * 0.98, 1.0))
				bump_img.set_pixel(x, y, Color(0.18, 0.18, 0.18, 1.0))
			else:
				var shade: float = lerpf(0.75, 1.18, brick_var) * lerpf(0.84, 1.12, n)
				albedo_img.set_pixel(x, y, Color(tint.r * shade, tint.g * shade, tint.b * shade, 1.0))
				var h: float = 0.72 + n * 0.22
				bump_img.set_pixel(x, y, Color(h, h, h, 1.0))

	bump_img.bump_map_to_normal_map(3.0)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 1.0
	mat.roughness = 0.88
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(0.35, 0.35, 0.35)
	_cache[key] = mat
	return mat


static func get_rusted_metal(base_col: Color) -> StandardMaterial3D:
	var key: String = "rust_%s" % base_col.to_html(false)
	if _cache.has(key):
		return _cache[key]

	var sz: int = 128
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var rough_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var rust_noise := FastNoiseLite.new()
	rust_noise.seed = 606
	rust_noise.frequency = 0.05
	rust_noise.fractal_octaves = 4

	var rust_col := Color(0.32, 0.13, 0.06)
	for y in range(sz):
		for x in range(sz):
			var r: float = rust_noise.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var rust_mask: float = smoothstep(0.56, 0.72, r)
			var col: Color = base_col.lerp(rust_col, rust_mask * 0.82)
			albedo_img.set_pixel(x, y, col)
			var h: float = lerpf(0.65, 0.35, rust_mask) + (r * 0.15)
			bump_img.set_pixel(x, y, Color(h, h, h, 1.0))
			var rg: float = lerpf(0.36, 0.90, rust_mask)
			rough_img.set_pixel(x, y, Color(rg, rg, rg, 1.0))

	bump_img.bump_map_to_normal_map(2.0)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 0.75
	mat.roughness_texture = ImageTexture.create_from_image(rough_img)
	mat.roughness = 1.0
	mat.metallic = 0.45
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(0.6, 0.6, 0.6)
	_cache[key] = mat
	return mat


static func get_tactical_fabric(base_col: Color) -> StandardMaterial3D:
	var key: String = "fabric_%s" % base_col.to_html(false)
	if _cache.has(key):
		return _cache[key]

	var sz: int = 128
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var noise := FastNoiseLite.new()
	noise.seed = 707
	noise.frequency = 0.12

	for y in range(sz):
		for x in range(sz):
			var weave: float = 1.0 if ((x / 2 + y / 2) % 2 == 0) else 0.88
			var n: float = noise.get_noise_2d(float(x), float(y)) * 0.1 + 0.95
			var s: float = weave * n
			albedo_img.set_pixel(x, y, Color(base_col.r * s, base_col.g * s, base_col.b * s, 1.0))
			var h: float = 0.65 if weave > 0.95 else 0.42
			bump_img.set_pixel(x, y, Color(h, h, h, 1.0))

	bump_img.bump_map_to_normal_map(1.6)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 0.55
	mat.roughness = 0.86
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(2.4, 2.4, 2.4)
	_cache[key] = mat
	return mat


static func get_zombie_flesh(base_col: Color) -> StandardMaterial3D:
	var key: String = "zflesh_%s" % base_col.to_html(false)
	if _cache.has(key):
		return _cache[key]

	var sz: int = 128
	var albedo_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)
	var bump_img := Image.create_empty(sz, sz, false, Image.FORMAT_RGBA8)

	var vein := FastNoiseLite.new()
	vein.seed = 808
	vein.frequency = 0.08
	vein.fractal_octaves = 4

	var blood_col := Color(0.38, 0.04, 0.05)
	for y in range(sz):
		for x in range(sz):
			var v: float = vein.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var bruise: float = smoothstep(0.62, 0.78, v)
			var col: Color = base_col.lerp(blood_col, bruise * 0.58)
			col = col.darkened((1.0 - v) * 0.18)
			albedo_img.set_pixel(x, y, col)
			bump_img.set_pixel(x, y, Color(v, v, v, 1.0))

	bump_img.bump_map_to_normal_map(2.2)

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(albedo_img)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bump_img)
	mat.normal_scale = 0.85
	mat.roughness = 0.68
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(2.0, 2.0, 2.0)
	_cache[key] = mat
	return mat


static func get_neon_sign_mat(bg_col: Color, glow_col: Color) -> StandardMaterial3D:
	var key: String = "neon_%s" % glow_col.to_html(false)
	if _cache.has(key):
		return _cache[key]

	var w: int = 256
	var h: int = 64
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	img.fill(bg_col)
	# Glowing border frame + medical/biohazard cross emblem + horizontal lettering bars
	for y in range(h):
		for x in range(w):
			var border: bool = x < 5 or x >= w - 5 or y < 5 or y >= h - 5
			var cross_v: bool = (x >= 22 and x <= 34 and y >= 14 and y <= 50)
			var cross_h: bool = (x >= 10 and x <= 46 and y >= 26 and y <= 38)
			var bar1: bool = (x >= 62 and x <= 236 and y >= 16 and y <= 26 and ((x / 18) % 2 == 0 or (y >= 20 and y <= 22)))
			var bar2: bool = (x >= 62 and x <= 200 and y >= 36 and y <= 46 and ((x / 14) % 2 == 1 or (y >= 40 and y <= 42)))
			if border or cross_v or cross_h or bar1 or bar2:
				img.set_pixel(x, y, glow_col)

	var tex := ImageTexture.create_from_image(img)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = tex
	mat.emission_enabled = true
	mat.emission_texture = tex
	mat.emission_energy_multiplier = 2.8
	_cache[key] = mat
	return mat
