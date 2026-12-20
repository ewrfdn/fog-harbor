extends SceneTree
var game
var out=""
func _initialize():
	root.set_meta("temporary_preferences",true)
	out=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("play")
func snap(tag,frames=8):
	for i in frames:await process_frame
	if DisplayServer.get_name()!="headless":
		var image=root.get_texture().get_image()
		image.save_jpg(out+tag+".jpg",.94)
	print("PREVIEW ",tag," ",game.ui.screen," phase ",game.phase," @ ",game.player.position," health ",game.player.hp," kills ",game.kills," lvl ",game.level," timer ",game.time_left)
func play():
	seed(241421)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	await snap("title",32)
	game.ui._act("controls")
	await snap("controls")
	game.ui._act("back")
	game.ui._act("start")
	await snap("opening",64)
	game.skip_film()
	await snap("play",58)
	game.pause("map")
	await snap("map")
	game.pause("play")
	game.pause("pause")
	await snap("pause")
	game.pause("play")
	game._gain(59)
	await snap("cards")
	game.ui._act("perk1")
	if game.ui.screen=="upgrade":game.ui._act("perk0")
	await snap("street",120)
	for j in 6:
		if game.ui.screen=="upgrade":game.ui._act("perk0")
		var g=game.gears[j]
		game.player.position=g.pos
		game._cam_target=g.pos
		await snap("pick"+str(j),9)
		if j==2:
			game.boss.take_damage(30000.,Vector3.RIGHT)
			await snap("openlock",5)
	if game.ui.screen=="upgrade":game.ui._act("perk0")
	game.player.position=game.exit_at
	await snap("quay",90)
	game.pause("map")
	await snap("deckmap",8)
	game.pause("play")
	game.time_left=.02
	await snap("rescue",19)
	game.skip_film()
	await snap("win",72)
	quit()
