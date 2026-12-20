extends SceneTree
## Start with --fixed-fps 60. With a display, save real HUD frames for review.
var game
var failures:=0
var checks:=0

func _initialize() -> void:
	root.set_meta("temporary_preferences",true)
	call_deferred("run")

func check(ok:bool,label:String) -> void:
	checks+=1
	if not ok:
		failures+=1
		print("FAIL ",label)

func click(point:Vector2) -> void:
	var event:=InputEventMouseButton.new()
	event.button_index=MOUSE_BUTTON_LEFT
	event.position=point
	event.pressed=true
	root.push_input(event,true)
	check(game.player._manual_trigger==(game.difficulty==3),"only the visible slot intercepts clicks")
	event=event.duplicate()
	event.pressed=false
	root.push_input(event,true)

func capture(label:String) -> void:
	game.ui.msg_timer=0.
	game.player.sight=game.ui.size*Vector2(.65,.47)
	for i in 5:await process_frame
	if DisplayServer.get_name()=="headless":return
	var folder:=ProjectSettings.globalize_path("res://../dev/tmp/item-hud")
	DirAccess.make_dir_recursive_absolute(folder)
	var frame:=root.get_texture().get_image()
	check(frame.save_jpg(folder.path_join(label+".jpg"),.97)==OK,"capture "+label)

func run() -> void:
	seed(208)
	var scene=load("res://scenes/Main.tscn")
	for tier in [0,3]:
		game=scene.instantiate()
		root.add_child(game)
		current_scene=game
		game.set_difficulty(tier)
		game.start_run()
		game.elapsed=5.
		var p=game.player
		var ui=game.ui
		p.auto_fire=false
		var point:Vector2=ui._kit_rect().get_center()
		if tier==3:
			p.apply_upgrade("gatling_30s")
			p.hp=40.
			click(point)
			check(p.kit_count==0 and p.hp==40. and ui.message!="没有急救包","nightmare has no kit button")
			await capture("nightmare")
			break
		click(point)
		check(not p.can_heal() and p.kit_count==1,"full HP")
		await capture("full")
		p.hp=p.max_hp-.49
		check(not p.can_heal(),"fractional HP above healing threshold")
		p.hp=p.max_hp-.5
		check(p.can_heal(),"exact healing threshold")
		p.hp=30.
		var crate=game.caches.filter(func(c):return c.payload==1)[0]
		crate.ignite()
		crate._physics_process(.1)
		check(game.supplies.back().kind==1 and crate.spent,"crate to pickup")
		await capture("drop")
		p.apply_upgrade("shotgun_30s")
		p.temp_weapon_timer=19.5
		await capture("ready")
		click(point)
		check(p.kit_count==0 and p.hp==90. and not p.can_heal(),"use last kit")
		await capture("empty")
		game.drop_kit(0,p.position)
		p.kit_count=p.KIT_CAPACITY
		game._pickups(0.)
		check(not game.supplies.back().used,"full inventory leaves pickup")
		await capture("capacity")
		var f:=InputEventKey.new()
		f.keycode=KEY_F
		f.pressed=true
		root.push_input(f,true)
		check(p.hp==p.max_hp and p.kit_count==2,"keyboard healing")
		game._pickups(0.)
		check(game.supplies.back().used and p.kit_count==3,"restock after healing")
		p.temp_weapon_timer=.001
		await capture("expired")
		check(p.temp_weapon=="" and p.kit_count==3,"expiry returns to rifle")
		game.queue_free()
		await process_frame
	print("ITEM HUD ",checks," checks, ",failures," failures")
	quit(1 if failures else 0)
