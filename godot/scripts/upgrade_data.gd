extends RefCounted
class_name UpgradeData

static func get_all_upgrades() -> Array[Dictionary]:
	return [
		{
			"id": "shotgun_30s",
			"title": "无限散弹枪 (30s)",
			"tag": "限时重火力",
			"desc": "30秒无限散弹枪，大威力、多子弹扇形轰击",
			"accent": Color(0.96, 0.52, 0.16),
			"cover": "res://assets/cards/shotgun_30s.jpg"
		},
		{
			"id": "gatling_30s",
			"title": "加特林机枪 (30s)",
			"tag": "限时重火力",
			"desc": "30秒加特林机枪，极高射速倾泻密集弹幕",
			"accent": Color(0.98, 0.78, 0.18),
			"cover": "res://assets/cards/gatling_30s.jpg"
		},
		{
			"id": "fire_rate",
			"title": "射速强化",
			"tag": "长期效果",
			"desc": "子弹射速永久提升 +12.5%",
			"accent": Color(0.32, 0.82, 0.96),
			"cover": "res://assets/cards/fire_rate.jpg"
		},
		{
			"id": "damage",
			"title": "火力增幅",
			"tag": "长期效果",
			"desc": "子弹威力永久增大 +10%",
			"accent": Color(0.92, 0.28, 0.28),
			"cover": "res://assets/cards/damage.jpg"
		},
		{
			"id": "max_hp",
			"title": "体能强化",
			"tag": "长期效果",
			"desc": "个人最大血条永久增加 +10%（并回复新增血量）",
			"accent": Color(0.30, 0.86, 0.44),
			"cover": "res://assets/cards/max_hp.jpg"
		},
		{
			"id": "hp_regen",
			"title": "生命自愈",
			"tag": "长期效果",
			"desc": "每秒自动回复速度 +1% 最大生命值（基础为 0）",
			"accent": Color(0.42, 0.95, 0.68),
			"cover": "res://assets/cards/hp_regen.jpg"
		},
		{
			"id": "move_speed",
			"title": "敏捷步伐",
			"tag": "长期效果",
			"desc": "移动速度永久增加 +5%",
			"accent": Color(0.68, 0.56, 0.98),
			"cover": "res://assets/cards/move_speed.jpg"
		}
	]


static func pick_three() -> Array[Dictionary]:
	var pool := get_all_upgrades()
	pool.shuffle()
	var result: Array[Dictionary] = []
	result.append(pool[0])
	result.append(pool[1])
	result.append(pool[2])
	return result
