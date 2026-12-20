extends SceneTree
var game
var fail:=0
var dir:=""
var capture:=false
func _initialize():
	root.set_meta("temporary_preferences",true)
	dir=ProjectSettings.globalize_path("res://../dev/tmp/")
	capture=DisplayServer.get_name()!="headless" and Engine.get_write_movie_path().is_empty()
	call_deferred("test")
func frames(n:int):
	for t in n:await physics_frame
func snap(i:int):
	if not capture:return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg(dir+"drum%04d.jpg"%i,.95)
func assert_ok(test_value:bool,name_:String):
	print("PASS " if test_value else "FAIL ",name_)
	if not test_value:fail+=1
func shoot(p:Vector3):
	game.player.aim=(p-game.player.position).normalized()
	game.player.sight=game.camera.unproject_position(p+Vector3.UP*1.2)
	game.player._fire_weapon()
func test():
	seed(71)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	game.start_run()
	game.player.auto_fire=false
	game._next_spawn=999.
	for z in game.zombies.get_children():z.queue_free()
	await frames(5)
	var drum=game.caches[0]
	var pair=game.caches[1]
	var kit=game.caches[2]
	var count=game.supplies.size()
	var pos=game.player.position
	game.ui.msg_timer=0.
	game._spawn("walker",drum.position+Vector3.BACK*1.4)
	game._spawn("brute",pair.position+Vector3.LEFT*1.2)
	for z in game.zombies.get_children():z.set_physics_process(false)
	game.player.sight=game.camera.unproject_position(drum.position+Vector3.UP*1.22)
	await frames(27)
	await snap(0)
	shoot(drum.position)
	await frames(3)
	await snap(1)
	await frames(5)
	assert_ok(drum.fuse>=0. and not drum.spent,"short ignition delay")
	game.pause("pause")
	await frames(12)
	assert_ok(not drum.spent,"pause holds fuse")
	game.pause("play")
	await frames(9)
	await snap(2)
	await frames(10)
	await snap(3)
	await frames(28)
	assert_ok(drum.spent and pair.spent,"chain reaction")
	assert_ok(game.kills>=2,"explosive kills count")
	assert_ok(game.player.hp>=99,"safe at 7 m")
	assert_ok(drum.collision_layer==0 and pair.collision_layer==0,"barrels no longer block shots")
	await snap(4)
	await frames(84)
	await snap(5)
	shoot(kit.position)
	await frames(26)
	assert_ok(kit.spent and game.supplies.size()==count+1,"shoot cache to reveal weapon")
	await snap(6)
	game.player.position=kit.position
	await frames(5)
	assert_ok(game.player.temp_weapon=="shotgun","loot is usable")
	game.player.position=game.caches[3].position+Vector3.LEFT*2
	game.caches[3].ignite()
	await frames(9)
	assert_ok(game.player.hp<99,"nearby friendly blast")
	print("Interactables: ",game.caches.size(),", failures ",fail)
	quit(fail)
