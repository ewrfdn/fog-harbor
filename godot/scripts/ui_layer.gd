extends CanvasLayer
class_name GameUI

signal upgrade_chosen(upgrade_id: String)
signal restart_requested

# HUD widgets
var _hp_bar: ProgressBar
var _hp_val_label: Label
var _hp_regen_label: Label
var _stamina_bar: ProgressBar
var _stamina_label: Label
var _xp_bar: ProgressBar
var _lv_badge_label: Label
var _xp_val_label: Label
var _time_label: Label
var _kill_label: Label
var _weapon_name_label: Label
var _weapon_sub_label: Label
var _weapon_panel: PanelContainer
var _temp_bar: ProgressBar
var _stat_fire_lbl: Label
var _stat_dmg_lbl: Label
var _stat_spd_lbl: Label
var _stat_reg_lbl: Label
var _banner_panel: PanelContainer
var _banner_label: Label
var _banner_timer: float = 0.0

# Level-Up Modal
var _levelup_root: Control
var _levelup_lv_badge: Label
var _levelup_header_box: VBoxContainer
var _choice_cards: Array[Dictionary] = []
var _cover_cache: Dictionary = {}
var _current_choices: Array[Dictionary] = []

# Game Over Modal
var _gameover_root: Control
var _gameover_time_val: Label
var _gameover_kill_val: Label
var _gameover_lv_val: Label

# Cached UI gradient textures
var _card_fade_tex: GradientTexture2D
var _vignette_tex: GradientTexture2D
var _modal_vignette_tex: GradientTexture2D

# Custom crosshair node
var _crosshair: Control


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build_gradient_textures()
	_preload_card_covers()
	_build_hud()
	_build_levelup_modal()
	_build_gameover_modal()
	_build_crosshair()


func _process(delta: float) -> void:
	if _banner_timer > 0.0:
		_banner_timer -= delta
		if _banner_timer <= 0.35 and _banner_timer > 0.0:
			_banner_panel.modulate.a = clampf(_banner_timer / 0.35, 0.0, 1.0)
		elif _banner_timer <= 0.0:
			_banner_panel.visible = false
	if _crosshair != null:
		_crosshair.visible = (not _levelup_root.visible) and (not _gameover_root.visible)
		if _crosshair.visible:
			_crosshair.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if _levelup_root.visible:
			if event.keycode == KEY_1 and _current_choices.size() >= 1:
				_pick_choice(0)
			elif event.keycode == KEY_2 and _current_choices.size() >= 2:
				_pick_choice(1)
			elif event.keycode == KEY_3 and _current_choices.size() >= 3:
				_pick_choice(2)
		elif _gameover_root.visible:
			if event.keycode == KEY_R or event.keycode == KEY_SPACE or event.keycode == KEY_ENTER:
				emit_signal("restart_requested")


func update_hud(player: Player3D, level: int, xp: int, xp_needed: int, kills: int, elapsed: float) -> void:
	_hp_bar.max_value = player.max_hp
	_hp_bar.value = player.hp
	_hp_val_label.text = "%d / %d" % [int(ceil(player.hp)), int(round(player.max_hp))]
	if player.hp_regen_rate > 0.0:
		_hp_regen_label.visible = true
		_hp_regen_label.text = "+%.0f%%/s" % (player.hp_regen_rate * 100.0)
	else:
		_hp_regen_label.visible = false

	_stamina_bar.max_value = player.max_stamina
	_stamina_bar.value = player.stamina
	if player.is_sprinting:
		_stamina_label.text = "冲刺中 · 暂时停火"
		_stamina_label.add_theme_color_override("font_color", Color(1.0, 0.78, 0.28))
	else:
		_stamina_label.text = "SHIFT 冲刺体力"
		_stamina_label.add_theme_color_override("font_color", Color(0.68, 0.78, 0.88))

	_xp_bar.max_value = xp_needed
	_xp_bar.value = xp
	_lv_badge_label.text = "LV.%d" % level
	_xp_val_label.text = "%d / %d XP" % [xp, xp_needed]

	var mins: int = int(elapsed) / 60
	var secs: int = int(elapsed) % 60
	_time_label.text = "%02d:%02d" % [mins, secs]
	_kill_label.text = "击杀  %d" % kills

	if player.temp_weapon != "":
		_weapon_name_label.text = player.get_active_weapon_name()
		_weapon_name_label.add_theme_color_override("font_color", Color(1.0, 0.80, 0.28))
		_weapon_sub_label.text = "限时重火力  %.1fs" % player.temp_weapon_timer
		_weapon_sub_label.add_theme_color_override("font_color", Color(1.0, 0.62, 0.22))
		_temp_bar.visible = true
		_temp_bar.max_value = Player3D.TEMP_WEAPON_DURATION
		_temp_bar.value = player.temp_weapon_timer
		_weapon_panel.add_theme_stylebox_override("panel", _make_hud_panel(Color(0.98, 0.62, 0.16), false))
	else:
		_weapon_name_label.text = "M4 战术步枪"
		_weapon_name_label.add_theme_color_override("font_color", Color(0.94, 0.96, 0.98))
		_weapon_sub_label.text = "普通移动自动射击"
		_weapon_sub_label.add_theme_color_override("font_color", Color(0.62, 0.70, 0.78))
		_temp_bar.visible = false
		_weapon_panel.add_theme_stylebox_override("panel", _make_hud_panel(Color(0.32, 0.76, 0.92), false))

	_stat_fire_lbl.text = "射速 +%.1f%%" % (player.fire_rate_bonus * 100.0)
	_stat_dmg_lbl.text = "威力 +%.0f%%" % (player.damage_bonus * 100.0)
	_stat_spd_lbl.text = "移速 +%.0f%%" % (player.move_speed_bonus * 100.0)
	_stat_reg_lbl.text = "自愈 %.0f%%/s" % (player.hp_regen_rate * 100.0)


func show_banner(text: String, color: Color = Color(0.95, 0.85, 0.32)) -> void:
	_banner_label.text = text
	_banner_label.add_theme_color_override("font_color", color)
	_banner_panel.add_theme_stylebox_override("panel", _make_tactical_box(Color(0.05, 0.06, 0.09, 0.88), color, 1, 4, 18, 8))
	_banner_panel.modulate.a = 1.0
	_banner_panel.visible = true
	_banner_timer = 2.6


func show_level_up(choices: Array[Dictionary], new_level: int) -> void:
	_current_choices = choices
	_levelup_lv_badge.text = "LEVEL UP  ·  LV.%d" % new_level

	for i in range(3):
		var card: Dictionary = _choice_cards[i]
		var card_box: PanelContainer = card["card_box"]
		var btn: Button = card["button"]
		var cover_rect: TextureRect = card["cover"]
		var decor: CardDecorOverlay = card["decor"]
		var hotkey_lbl: Label = card["hotkey"]
		var hotkey_panel: PanelContainer = card["hotkey_panel"]
		var tag_panel: PanelContainer = card["tag_panel"]
		var tag_lbl: Label = card["tag"]
		var accent_line: ColorRect = card["accent_line"]
		var title_lbl: Label = card["title"]
		var desc_lbl: Label = card["desc"]
		var cta_panel: PanelContainer = card["cta_panel"]
		var cta_lbl: Label = card["cta_lbl"]

		var item: Dictionary = choices[i]
		var accent: Color = item["accent"]
		var is_weapon: bool = (item["id"] == "shotgun_30s" or item["id"] == "gatling_30s")
		card["accent"] = accent
		card["is_weapon"] = is_weapon

		cover_rect.texture = _load_cover_texture(item.get("cover", ""))
		decor.accent_color = accent
		decor.queue_redraw()

		hotkey_lbl.text = "%d" % (i + 1)
		hotkey_panel.add_theme_stylebox_override("panel", _make_keycap_style(accent, false))

		tag_lbl.text = item["tag"]
		tag_lbl.add_theme_color_override("font_color", Color(0.98, 0.96, 0.90) if is_weapon else accent.lightened(0.35))
		var pill_sb := StyleBoxFlat.new()
		pill_sb.bg_color = Color(accent.r * 0.42, accent.g * 0.24, accent.b * 0.12, 0.92) if is_weapon else Color(0.06, 0.08, 0.11, 0.88)
		pill_sb.border_color = accent
		pill_sb.set_border_width_all(1)
		pill_sb.set_corner_radius_all(3)
		pill_sb.content_margin_left = 10
		pill_sb.content_margin_right = 10
		pill_sb.content_margin_top = 4
		pill_sb.content_margin_bottom = 4
		tag_panel.add_theme_stylebox_override("panel", pill_sb)

		accent_line.color = accent
		title_lbl.text = item["title"]
		desc_lbl.text = item["desc"]
		cta_lbl.text = "▶  立即装备  [ %d ]" % (i + 1) if is_weapon else "▶  选择强化  [ %d ]" % (i + 1)
		cta_lbl.add_theme_color_override("font_color", accent.lightened(0.28))

		_apply_card_visual_state(card, false)

		# Staggered cinematic deal-in animation
		card_box.pivot_offset = Vector2(168.0, 245.0)
		card_box.position = Vector2(0.0, 42.0)
		card_box.scale = Vector2(0.92, 0.92)
		card_box.modulate.a = 0.0
		btn.disabled = false

		var tw: Tween = create_tween()
		tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
		tw.set_parallel(true)
		tw.tween_property(card_box, "position:y", 0.0, 0.34).set_delay(float(i) * 0.065).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(card_box, "scale", Vector2.ONE, 0.34).set_delay(float(i) * 0.065).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(card_box, "modulate:a", 1.0, 0.22).set_delay(float(i) * 0.065)

	# Fade in header smoothly
	_levelup_header_box.modulate.a = 0.0
	var htw: Tween = create_tween()
	htw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	htw.tween_property(_levelup_header_box, "modulate:a", 1.0, 0.24)

	_levelup_root.visible = true
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)


func hide_level_up() -> void:
	_levelup_root.visible = false
	Input.set_mouse_mode(Input.MOUSE_MODE_HIDDEN)


func show_game_over(elapsed: float, kills: int, level: int) -> void:
	var mins: int = int(elapsed) / 60
	var secs: int = int(elapsed) % 60
	_gameover_time_val.text = "%02d:%02d" % [mins, secs]
	_gameover_kill_val.text = "%d" % kills
	_gameover_lv_val.text = "LV.%d" % level
	_gameover_root.visible = true
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)


func _pick_choice(index: int) -> void:
	if index < 0 or index >= _current_choices.size():
		return
	var chosen: Dictionary = _current_choices[index]
	hide_level_up()
	emit_signal("upgrade_chosen", chosen["id"])


func _on_card_hover(index: int, hovered: bool) -> void:
	if index < 0 or index >= _choice_cards.size():
		return
	var card: Dictionary = _choice_cards[index]
	var card_box: PanelContainer = card["card_box"]
	_apply_card_visual_state(card, hovered)

	var prev_tw: Variant = card.get("tween", null)
	if prev_tw is Tween and (prev_tw as Tween).is_valid():
		(prev_tw as Tween).kill()

	var tw: Tween = create_tween()
	card["tween"] = tw
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.set_parallel(true)
	if hovered:
		tw.tween_property(card_box, "position:y", -14.0, 0.16).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tw.tween_property(card_box, "scale", Vector2(1.045, 1.045), 0.16).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	else:
		tw.tween_property(card_box, "position:y", 0.0, 0.18).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tw.tween_property(card_box, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _apply_card_visual_state(card: Dictionary, hovered: bool) -> void:
	var card_box: PanelContainer = card["card_box"]
	var hotkey_panel: PanelContainer = card["hotkey_panel"]
	var hotkey_lbl: Label = card["hotkey"]
	var cta_panel: PanelContainer = card["cta_panel"]
	var cta_lbl: Label = card["cta_lbl"]
	var accent: Color = card.get("accent", Color(0.8, 0.8, 0.8))

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.075, 0.10, 0.98) if not hovered else Color(0.09, 0.11, 0.15, 1.0)
	sb.border_color = accent.lightened(0.32) if hovered else accent.darkened(0.28)
	sb.set_border_width_all(2 if hovered else 1)
	sb.border_width_top = 3
	sb.set_corner_radius_all(6)
	sb.set_content_margin_all(0)
	sb.shadow_color = Color(accent.r, accent.g, accent.b, 0.48 if hovered else 0.16)
	sb.shadow_size = 26 if hovered else 12
	sb.shadow_offset = Vector2(0, 6)
	card_box.add_theme_stylebox_override("panel", sb)

	hotkey_panel.add_theme_stylebox_override("panel", _make_keycap_style(accent, hovered))
	hotkey_lbl.add_theme_color_override("font_color", Color(0.05, 0.05, 0.06) if hovered else Color(0.98, 0.98, 1.0))

	var cta_sb := StyleBoxFlat.new()
	cta_sb.bg_color = Color(accent.r, accent.g, accent.b, 0.92) if hovered else Color(accent.r * 0.16, accent.g * 0.16, accent.b * 0.18, 0.85)
	cta_sb.border_color = accent if hovered else Color(accent.r, accent.g, accent.b, 0.42)
	cta_sb.set_border_width_all(1)
	cta_sb.set_corner_radius_all(4)
	cta_sb.content_margin_top = 8
	cta_sb.content_margin_bottom = 8
	cta_panel.add_theme_stylebox_override("panel", cta_sb)
	cta_lbl.add_theme_color_override("font_color", Color(0.05, 0.05, 0.06) if hovered else accent.lightened(0.30))


func _build_gradient_textures() -> void:
	# Smooth vertical fade for full-bleed card art -> dark obsidian card body
	var g1 := Gradient.new()
	g1.offsets = PackedFloat32Array([0.0, 0.50, 0.82, 1.0])
	g1.colors = PackedColorArray([
		Color(0.06, 0.075, 0.10, 0.0),
		Color(0.06, 0.075, 0.10, 0.10),
		Color(0.06, 0.075, 0.10, 0.82),
		Color(0.06, 0.075, 0.10, 1.0)
	])
	_card_fade_tex = GradientTexture2D.new()
	_card_fade_tex.gradient = g1
	_card_fade_tex.width = 2
	_card_fade_tex.height = 256
	_card_fade_tex.fill_from = Vector2(0.0, 0.0)
	_card_fade_tex.fill_to = Vector2(0.0, 1.0)

	# Subtle gameplay screen edge vignette
	var g2 := Gradient.new()
	g2.offsets = PackedFloat32Array([0.0, 0.58, 1.0])
	g2.colors = PackedColorArray([
		Color(0.0, 0.0, 0.0, 0.0),
		Color(0.0, 0.0, 0.02, 0.08),
		Color(0.0, 0.0, 0.02, 0.52)
	])
	_vignette_tex = GradientTexture2D.new()
	_vignette_tex.gradient = g2
	_vignette_tex.width = 256
	_vignette_tex.height = 256
	_vignette_tex.fill = GradientTexture2D.FILL_RADIAL
	_vignette_tex.fill_from = Vector2(0.5, 0.5)
	_vignette_tex.fill_to = Vector2(1.0, 0.5)

	# Cinematic dark radial modal backdrop for Level-Up
	var g3 := Gradient.new()
	g3.offsets = PackedFloat32Array([0.0, 0.65, 1.0])
	g3.colors = PackedColorArray([
		Color(0.03, 0.04, 0.06, 0.72),
		Color(0.02, 0.025, 0.04, 0.84),
		Color(0.06, 0.01, 0.015, 0.94)
	])
	_modal_vignette_tex = GradientTexture2D.new()
	_modal_vignette_tex.gradient = g3
	_modal_vignette_tex.width = 256
	_modal_vignette_tex.height = 256
	_modal_vignette_tex.fill = GradientTexture2D.FILL_RADIAL
	_modal_vignette_tex.fill_from = Vector2(0.5, 0.48)
	_modal_vignette_tex.fill_to = Vector2(1.05, 0.5)


func _preload_card_covers() -> void:
	for item: Dictionary in UpgradeData.get_all_upgrades():
		var path: String = item.get("cover", "")
		if path != "":
			_load_cover_texture(path)


func _load_cover_texture(res_path: String) -> Texture2D:
	if res_path == "":
		return null
	if _cover_cache.has(res_path):
		return _cover_cache[res_path]

	var tex: Texture2D = null
	if ResourceLoader.exists(res_path):
		var loaded: Resource = ResourceLoader.load(res_path)
		if loaded is Texture2D:
			tex = loaded
	if tex == null:
		var abs_path: String = ProjectSettings.globalize_path(res_path)
		if FileAccess.file_exists(abs_path):
			var img := Image.load_from_file(abs_path)
			if img != null and not img.is_empty():
				tex = ImageTexture.create_from_image(img)
	if tex != null:
		_cover_cache[res_path] = tex
	return tex


func _build_hud() -> void:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	# Atmospheric cinematic corner vignette
	var vig := TextureRect.new()
	vig.set_anchors_preset(Control.PRESET_FULL_RECT)
	vig.texture = _vignette_tex
	vig.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vig.stretch_mode = TextureRect.STRETCH_SCALE
	vig.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(vig)

	# Top-Left Survival Status Panel (sharp tactical Biohazard glass with crimson left bar)
	var tl_panel := PanelContainer.new()
	tl_panel.position = Vector2(24, 20)
	tl_panel.custom_minimum_size = Vector2(360, 0)
	tl_panel.add_theme_stylebox_override("panel", _make_hud_panel(Color(0.88, 0.20, 0.20), true))
	tl_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tl_panel)

	var tl_box := VBoxContainer.new()
	tl_box.add_theme_constant_override("separation", 7)
	tl_panel.add_child(tl_box)

	# HP row
	var hp_row := HBoxContainer.new()
	tl_box.add_child(hp_row)
	var hp_title := _make_label("HP 生命值", 14, Color(0.96, 0.84, 0.84), true)
	hp_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hp_row.add_child(hp_title)
	_hp_regen_label = _make_label("+1%/s", 13, Color(0.38, 0.96, 0.68), true)
	_hp_regen_label.visible = false
	hp_row.add_child(_hp_regen_label)
	var hp_spacer := Control.new()
	hp_spacer.custom_minimum_size = Vector2(8, 0)
	hp_row.add_child(hp_spacer)
	_hp_val_label = _make_label("100 / 100", 15, Color(1.0, 0.96, 0.96), true)
	hp_row.add_child(_hp_val_label)
	_hp_bar = _make_bar(Color(0.88, 0.16, 0.18), Color(0.18, 0.05, 0.06), 16)
	tl_box.add_child(_hp_bar)

	# Stamina row
	_stamina_label = _make_label("SHIFT 冲刺体力", 12, Color(0.68, 0.78, 0.88), true)
	tl_box.add_child(_stamina_label)
	_stamina_bar = _make_bar(Color(0.24, 0.68, 0.96), Color(0.07, 0.13, 0.20), 9)
	tl_box.add_child(_stamina_bar)

	# Level & XP row
	var xp_row := HBoxContainer.new()
	tl_box.add_child(xp_row)
	_lv_badge_label = _make_label("LV.1", 14, Color(0.32, 0.96, 0.66), true)
	_lv_badge_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	xp_row.add_child(_lv_badge_label)
	_xp_val_label = _make_label("0 / 45 XP", 12, Color(0.70, 0.92, 0.82), true)
	xp_row.add_child(_xp_val_label)
	_xp_bar = _make_bar(Color(0.22, 0.90, 0.58), Color(0.06, 0.16, 0.12), 10)
	tl_box.add_child(_xp_bar)

	# Top-Center Tactical Timer & Kill Counter
	var tc_panel := PanelContainer.new()
	tc_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	tc_panel.offset_left = -120
	tc_panel.offset_right = 120
	tc_panel.offset_top = 18
	tc_panel.offset_bottom = 94
	tc_panel.add_theme_stylebox_override("panel", _make_tactical_box(Color(0.04, 0.05, 0.08, 0.82), Color(0.75, 0.20, 0.20, 0.80), 1, 4, 16, 8))
	tc_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(tc_panel)

	var tc_box := VBoxContainer.new()
	tc_box.alignment = BoxContainer.ALIGNMENT_CENTER
	tc_box.add_theme_constant_override("separation", 2)
	tc_panel.add_child(tc_box)

	_time_label = _make_label("00:00", 30, Color(0.98, 0.96, 0.92), true)
	_time_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tc_box.add_child(_time_label)

	_kill_label = _make_label("击杀  0", 14, Color(0.96, 0.40, 0.36), true)
	_kill_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tc_box.add_child(_kill_label)

	# Top-Right Weapon & Permanent Stats Panel
	_weapon_panel = PanelContainer.new()
	_weapon_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_weapon_panel.offset_left = -364
	_weapon_panel.offset_right = -24
	_weapon_panel.offset_top = 20
	_weapon_panel.offset_bottom = 148
	_weapon_panel.add_theme_stylebox_override("panel", _make_hud_panel(Color(0.32, 0.76, 0.92), false))
	_weapon_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_weapon_panel)

	var tr_box := VBoxContainer.new()
	tr_box.add_theme_constant_override("separation", 6)
	_weapon_panel.add_child(tr_box)

	var w_head := HBoxContainer.new()
	tr_box.add_child(w_head)
	_weapon_name_label = _make_label("M4 战术步枪", 17, Color(0.94, 0.96, 0.98), true)
	_weapon_name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	w_head.add_child(_weapon_name_label)
	_weapon_sub_label = _make_label("普通移动自动射击", 12, Color(0.62, 0.70, 0.78), true)
	w_head.add_child(_weapon_sub_label)

	_temp_bar = _make_bar(Color(1.0, 0.68, 0.16), Color(0.22, 0.14, 0.05), 11)
	_temp_bar.visible = false
	tr_box.add_child(_temp_bar)

	var sep := ColorRect.new()
	sep.custom_minimum_size = Vector2(0, 1)
	sep.color = Color(0.28, 0.34, 0.42, 0.45)
	tr_box.add_child(sep)

	var stat_grid := GridContainer.new()
	stat_grid.columns = 2
	stat_grid.add_theme_constant_override("h_separation", 18)
	stat_grid.add_theme_constant_override("v_separation", 4)
	tr_box.add_child(stat_grid)

	_stat_fire_lbl = _make_label("射速 +0.0%", 13, Color(0.45, 0.86, 0.98), true)
	_stat_dmg_lbl = _make_label("威力 +0%", 13, Color(0.96, 0.45, 0.42), true)
	_stat_spd_lbl = _make_label("移速 +0%", 13, Color(0.76, 0.64, 0.98), true)
	_stat_reg_lbl = _make_label("自愈 0%/s", 13, Color(0.44, 0.95, 0.68), true)
	stat_grid.add_child(_stat_fire_lbl)
	stat_grid.add_child(_stat_dmg_lbl)
	stat_grid.add_child(_stat_spd_lbl)
	stat_grid.add_child(_stat_reg_lbl)

	# Center Event Banner
	_banner_panel = PanelContainer.new()
	_banner_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_banner_panel.offset_left = -260
	_banner_panel.offset_right = 260
	_banner_panel.offset_top = 112
	_banner_panel.offset_bottom = 156
	_banner_panel.visible = false
	_banner_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_banner_panel)

	_banner_label = _make_label("", 19, Color(0.98, 0.84, 0.28), true)
	_banner_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner_panel.add_child(_banner_label)

	# Bottom-center sleek controls bar
	var hint_panel := PanelContainer.new()
	hint_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	hint_panel.offset_left = -380
	hint_panel.offset_right = 380
	hint_panel.offset_top = -44
	hint_panel.offset_bottom = -14
	hint_panel.add_theme_stylebox_override("panel", _make_tactical_box(Color(0.04, 0.05, 0.07, 0.62), Color(0.24, 0.28, 0.34, 0.45), 1, 4, 14, 4))
	hint_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hint_panel)

	var hint := _make_label("WASD 移动   ·   SHIFT 加速冲刺（停火）   ·   鼠标瞄准方向（普通移动自动射击）", 13, Color(0.78, 0.82, 0.88, 0.88), true)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint_panel.add_child(hint)


func _build_levelup_modal() -> void:
	_levelup_root = Control.new()
	_levelup_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_levelup_root.visible = false
	add_child(_levelup_root)

	# Full-screen dramatic vignette backdrop (no clunky outer HTML box!)
	var backdrop := TextureRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.texture = _modal_vignette_tex
	backdrop.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	backdrop.stretch_mode = TextureRect.STRETCH_SCALE
	_levelup_root.add_child(backdrop)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_levelup_root.add_child(center)

	var main_vb := VBoxContainer.new()
	main_vb.add_theme_constant_override("separation", 30)
	main_vb.alignment = BoxContainer.ALIGNMENT_CENTER
	center.add_child(main_vb)

	# Dramatic Tactical Header
	_levelup_header_box = VBoxContainer.new()
	_levelup_header_box.add_theme_constant_override("separation", 10)
	_levelup_header_box.alignment = BoxContainer.ALIGNMENT_CENTER
	main_vb.add_child(_levelup_header_box)

	var lv_pill := PanelContainer.new()
	lv_pill.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	lv_pill.add_theme_stylebox_override("panel", _make_tactical_box(Color(0.55, 0.10, 0.10, 0.90), Color(1.0, 0.36, 0.28, 0.95), 1, 3, 18, 5))
	_levelup_header_box.add_child(lv_pill)

	_levelup_lv_badge = _make_label("LEVEL UP  ·  LV.2", 15, Color(1.0, 0.92, 0.82), true)
	lv_pill.add_child(_levelup_lv_badge)

	# Title flanked by glowing tactical divider bars
	var title_row := HBoxContainer.new()
	title_row.alignment = BoxContainer.ALIGNMENT_CENTER
	title_row.add_theme_constant_override("separation", 20)
	_levelup_header_box.add_child(title_row)

	var l_bar := ColorRect.new()
	l_bar.custom_minimum_size = Vector2(180, 2)
	l_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	l_bar.color = Color(0.95, 0.30, 0.24, 0.72)
	title_row.add_child(l_bar)

	var main_title := _make_label("选择战术强化", 38, Color(0.98, 0.94, 0.84), true)
	main_title.add_theme_constant_override("shadow_offset_x", 0)
	main_title.add_theme_constant_override("shadow_offset_y", 3)
	main_title.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.85))
	title_row.add_child(main_title)

	var r_bar := ColorRect.new()
	r_bar.custom_minimum_size = Vector2(180, 2)
	r_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r_bar.color = Color(0.95, 0.30, 0.24, 0.72)
	title_row.add_child(r_bar)

	var sub := _make_label("鼠标点击卡牌，或按键盘  [ 1 ]   [ 2 ]   [ 3 ]  快速装备", 15, Color(0.72, 0.77, 0.84), true)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_levelup_header_box.add_child(sub)

	# 3 Full-Bleed Poster Skill Cards
	var cards_hb := HBoxContainer.new()
	cards_hb.add_theme_constant_override("separation", 34)
	cards_hb.alignment = BoxContainer.ALIGNMENT_CENTER
	main_vb.add_child(cards_hb)

	_choice_cards.clear()
	for i in range(3):
		# Fixed slot Control so hover lift & scale animate freely without HBoxContainer fighting
		var slot := Control.new()
		slot.custom_minimum_size = Vector2(336, 490)
		cards_hb.add_child(slot)

		var card_box := PanelContainer.new()
		card_box.size = Vector2(336, 490)
		card_box.custom_minimum_size = Vector2(336, 490)
		card_box.pivot_offset = Vector2(168.0, 245.0)
		slot.add_child(card_box)

		# Inner clip root for full-bleed art + text overlay
		var inner := Control.new()
		inner.set_anchors_preset(Control.PRESET_FULL_RECT)
		inner.clip_contents = true
		inner.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card_box.add_child(inner)

		# 1. Full-bleed Cover Artwork (upper 315px)
		var cover_rect := TextureRect.new()
		cover_rect.position = Vector2.ZERO
		cover_rect.size = Vector2(336, 326)
		cover_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		cover_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		cover_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.add_child(cover_rect)

		# 2. Seamless Dark Vertical Gradient Fade over artwork bottom
		var fade_rect := TextureRect.new()
		fade_rect.position = Vector2.ZERO
		fade_rect.size = Vector2(336, 330)
		fade_rect.texture = _card_fade_tex
		fade_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		fade_rect.stretch_mode = TextureRect.STRETCH_SCALE
		fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.add_child(fade_rect)

		# 3. Floating Top-Left Metallic Keycap Badge [1] [2] [3]
		var hotkey_panel := PanelContainer.new()
		hotkey_panel.position = Vector2(14, 14)
		hotkey_panel.custom_minimum_size = Vector2(34, 34)
		hotkey_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.add_child(hotkey_panel)

		var hotkey_lbl := _make_label("%d" % (i + 1), 16, Color(0.98, 0.98, 1.0), true)
		hotkey_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		hotkey_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		hotkey_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hotkey_panel.add_child(hotkey_lbl)

		# 4. Floating Top-Right Tag Ribbon
		var tag_panel := PanelContainer.new()
		tag_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		tag_panel.offset_left = -126
		tag_panel.offset_right = -14
		tag_panel.offset_top = 14
		tag_panel.offset_bottom = 44
		tag_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.add_child(tag_panel)

		var tag_lbl := _make_label("长期效果", 13, Color(0.95, 0.96, 0.98), true)
		tag_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		tag_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		tag_panel.add_child(tag_lbl)

		# 5. Bottom Tactical Content Area (Title + Accent Divider + Desc + CTA Footer)
		var info_margin := MarginContainer.new()
		info_margin.position = Vector2(0, 290)
		info_margin.size = Vector2(336, 200)
		info_margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_margin.add_theme_constant_override("margin_left", 20)
		info_margin.add_theme_constant_override("margin_right", 20)
		info_margin.add_theme_constant_override("margin_top", 8)
		info_margin.add_theme_constant_override("margin_bottom", 16)
		inner.add_child(info_margin)

		var info_vb := VBoxContainer.new()
		info_vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_vb.add_theme_constant_override("separation", 10)
		info_margin.add_child(info_vb)

		var title_lbl := _make_label("技能名称", 24, Color(0.99, 0.99, 1.0), true)
		title_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_vb.add_child(title_lbl)

		var accent_line := ColorRect.new()
		accent_line.custom_minimum_size = Vector2(56, 3)
		accent_line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		accent_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_vb.add_child(accent_line)

		var desc_lbl := _make_label("技能效果说明", 15, Color(0.80, 0.84, 0.90), false)
		desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc_lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL
		desc_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_vb.add_child(desc_lbl)

		var cta_panel := PanelContainer.new()
		cta_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_vb.add_child(cta_panel)

		var cta_lbl := _make_label("▶  选择强化", 14, Color(0.96, 0.96, 0.98), true)
		cta_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cta_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cta_panel.add_child(cta_lbl)

		# 6. Procedural Tactical Corner L-Brackets Overlay
		var decor := CardDecorOverlay.new()
		decor.set_anchors_preset(Control.PRESET_FULL_RECT)
		decor.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.add_child(decor)

		# 7. Transparent Interactive Hit-Button covering the full card
		var btn := Button.new()
		btn.set_anchors_preset(Control.PRESET_FULL_RECT)
		btn.flat = true
		btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		var empty_sb := StyleBoxEmpty.new()
		btn.add_theme_stylebox_override("normal", empty_sb)
		btn.add_theme_stylebox_override("hover", empty_sb)
		btn.add_theme_stylebox_override("pressed", empty_sb)
		btn.add_theme_stylebox_override("focus", empty_sb)
		btn.pressed.connect(_pick_choice.bind(i))
		btn.mouse_entered.connect(_on_card_hover.bind(i, true))
		btn.mouse_exited.connect(_on_card_hover.bind(i, false))
		card_box.add_child(btn)

		_choice_cards.append({
			"slot": slot,
			"card_box": card_box,
			"button": btn,
			"cover": cover_rect,
			"decor": decor,
			"hotkey_panel": hotkey_panel,
			"hotkey": hotkey_lbl,
			"tag_panel": tag_panel,
			"tag": tag_lbl,
			"accent_line": accent_line,
			"title": title_lbl,
			"desc": desc_lbl,
			"cta_panel": cta_panel,
			"cta_lbl": cta_lbl,
			"accent": Color.WHITE,
			"is_weapon": false
		})


func _build_gameover_modal() -> void:
	_gameover_root = Control.new()
	_gameover_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_gameover_root.visible = false
	add_child(_gameover_root)

	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.07, 0.01, 0.015, 0.86)
	_gameover_root.add_child(dim)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_gameover_root.add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(540, 340)
	var go_sb := _make_tactical_box(Color(0.06, 0.045, 0.055, 0.96), Color(0.88, 0.16, 0.16, 0.95), 2, 6, 32, 28)
	go_sb.border_width_top = 4
	go_sb.shadow_color = Color(0.88, 0.12, 0.12, 0.35)
	go_sb.shadow_size = 28
	panel.add_theme_stylebox_override("panel", go_sb)
	center.add_child(panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 22)
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	panel.add_child(vb)

	var title := _make_label("YOU DIED  ·  任务失败", 34, Color(0.96, 0.24, 0.22), true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(title)

	# 3-column stat summary cards
	var stats_hb := HBoxContainer.new()
	stats_hb.alignment = BoxContainer.ALIGNMENT_CENTER
	stats_hb.add_theme_constant_override("separation", 18)
	vb.add_child(stats_hb)

	_gameover_time_val = _add_stat_tile(stats_hb, "生存时间", "00:00", Color(0.96, 0.92, 0.84))
	_gameover_kill_val = _add_stat_tile(stats_hb, "击杀丧尸", "0", Color(0.96, 0.40, 0.36))
	_gameover_lv_val = _add_stat_tile(stats_hb, "最终等级", "LV.1", Color(0.36, 0.94, 0.66))

	var restart_btn := Button.new()
	restart_btn.text = "重新投入战斗  (按 R 键)"
	restart_btn.custom_minimum_size = Vector2(260, 52)
	restart_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	restart_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	restart_btn.add_theme_font_size_override("font_size", 18)
	restart_btn.add_theme_stylebox_override("normal", _make_tactical_box(Color(0.68, 0.12, 0.14), Color(0.98, 0.38, 0.34), 2, 4, 16, 10))
	restart_btn.add_theme_stylebox_override("hover", _make_tactical_box(Color(0.86, 0.18, 0.18), Color(1.0, 0.58, 0.52), 2, 4, 16, 10))
	restart_btn.pressed.connect(func(): emit_signal("restart_requested"))
	vb.add_child(restart_btn)


func _add_stat_tile(parent: HBoxContainer, caption: String, val_text: String, val_col: Color) -> Label:
	var box := PanelContainer.new()
	box.custom_minimum_size = Vector2(146, 86)
	box.add_theme_stylebox_override("panel", _make_tactical_box(Color(0.09, 0.08, 0.10, 0.92), Color(0.32, 0.24, 0.26, 0.75), 1, 4, 10, 10))
	parent.add_child(box)

	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 4)
	box.add_child(vb)

	var cap_lbl := _make_label(caption, 13, Color(0.68, 0.70, 0.76), false)
	cap_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(cap_lbl)

	var val_lbl := _make_label(val_text, 24, val_col, true)
	val_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(val_lbl)
	return val_lbl


func _build_crosshair() -> void:
	_crosshair = CrosshairOverlay.new()
	_crosshair.set_anchors_preset(Control.PRESET_FULL_RECT)
	_crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_crosshair)
	Input.set_mouse_mode(Input.MOUSE_MODE_HIDDEN)


func _make_label(text: String, font_size: int, color: Color, with_shadow: bool = false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	if with_shadow:
		l.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.85))
		l.add_theme_constant_override("shadow_offset_x", 1)
		l.add_theme_constant_override("shadow_offset_y", 2)
	return l


func _make_bar(fill_col: Color, bg_col: Color, height: int) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(0, height)
	bar.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = bg_col
	bg.border_color = Color(1.0, 1.0, 1.0, 0.08)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(3)
	var fill := StyleBoxFlat.new()
	fill.bg_color = fill_col
	fill.set_corner_radius_all(2)
	bar.add_theme_stylebox_override("background", bg)
	bar.add_theme_stylebox_override("fill", fill)
	return bar


func _make_hud_panel(accent: Color, left_accent: bool) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.04, 0.05, 0.075, 0.82)
	sb.border_color = Color(accent.r, accent.g, accent.b, 0.55)
	sb.set_border_width_all(1)
	if left_accent:
		sb.border_width_left = 4
	else:
		sb.border_width_right = 4
	sb.set_corner_radius_all(4)
	sb.shadow_color = Color(0.0, 0.0, 0.0, 0.45)
	sb.shadow_size = 10
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 11
	sb.content_margin_bottom = 11
	return sb


func _make_tactical_box(bg: Color, border: Color, border_w: int, radius: int, pad_x: int, pad_y: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad_x
	sb.content_margin_right = pad_x
	sb.content_margin_top = pad_y
	sb.content_margin_bottom = pad_y
	return sb


func _make_keycap_style(accent: Color, active: bool) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = accent if active else Color(0.06, 0.07, 0.10, 0.90)
	sb.border_color = accent.lightened(0.3) if active else accent
	sb.set_border_width_all(1)
	sb.border_width_bottom = 3
	sb.set_corner_radius_all(4)
	return sb


class CardDecorOverlay extends Control:
	var accent_color: Color = Color(0.9, 0.5, 0.2)

	func _draw() -> void:
		var w: float = size.x
		var h: float = size.y
		var c: Color = accent_color.lightened(0.18)
		c.a = 0.85
		var L: float = 16.0
		var m: float = 6.0
		# Top-left L-bracket
		draw_line(Vector2(m, m), Vector2(m + L, m), c, 2.0)
		draw_line(Vector2(m, m), Vector2(m, m + L), c, 2.0)
		# Top-right L-bracket
		draw_line(Vector2(w - m, m), Vector2(w - m - L, m), c, 2.0)
		draw_line(Vector2(w - m, m), Vector2(w - m, m + L), c, 2.0)
		# Bottom-left L-bracket
		draw_line(Vector2(m, h - m), Vector2(m + L, h - m), c, 2.0)
		draw_line(Vector2(m, h - m), Vector2(m, h - m - L), c, 2.0)
		# Bottom-right L-bracket
		draw_line(Vector2(w - m, h - m), Vector2(w - m - L, h - m), c, 2.0)
		draw_line(Vector2(w - m, h - m), Vector2(w - m, h - m - L), c, 2.0)


class CrosshairOverlay extends Control:
	func _draw() -> void:
		var m := get_viewport().get_mouse_position()
		var col := Color(0.95, 0.25, 0.22, 0.92)
		var r: float = 10.0
		draw_arc(m, r, 0.0, TAU, 24, col, 1.8)
		draw_line(m + Vector2(-r - 5, 0), m + Vector2(-4, 0), col, 1.8)
		draw_line(m + Vector2(4, 0), m + Vector2(r + 5, 0), col, 1.8)
		draw_line(m + Vector2(0, -r - 5), m + Vector2(0, -4), col, 1.8)
		draw_line(m + Vector2(0, 4), m + Vector2(0, r + 5), col, 1.8)
		draw_circle(m, 2.0, Color(1.0, 0.9, 0.6, 0.95))
