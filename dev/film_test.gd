extends SceneTree
## Recurring in-app scene changes at production speed (with fixed 60 fps).
## Fixtures accelerate only the mission clocks, not the films or blend curves.
var game
var flags:=0
var count:=0
var folder:=""
func _initialize():
	root.set_meta("temporary_preferences",true)
	folder=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("run")
func test(ok:bool,name_:String):
	count+=1
	if not ok:
		print("FAIL ",name_)
		flags+=1
func until(t:float):
	while current_scene.ui.screen=="cinema" and current_scene.film_time<t:
		await process_frame
func snap(name_:String):
	if DisplayServer.get_name()=="headless":return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg(folder+"filmcheck-"+name_+".jpg",.947)
func reload(title:bool):
	game.replay(title)
	for i in 5:await process_frame
	game=current_scene
	test(game.film==null and game.titans_down==0 and not game.timed_out,"film released")
	for mat in root.get_node("Foundry").building_materials:
		test(is_equal_approx(mat.get_shader_parameter("blast_time"),-1.),"material reset")
func check_contact(expected_time:float):
	var foundry=root.get_node("Foundry")
	test(is_equal_approx(game.film.storm.get_shader_parameter("clock"),expected_time),"volume clock")
	test(is_equal_approx(game.film.rubble.get_shader_parameter("clock"),expected_time),"masonry clock")
	var checked:=0
	for node in [game.town.get_node("Harbour/Crown_6"),game.town.get_node("Harbour/Shelter_06"),game.film.stage.get_node("IndustrialHeights")]:
		for idx in node.mesh.get_surface_count():
			var surface=node.mesh.surface_get_material(idx)
			if surface.shader==foundry.FX:continue
			checked+=1
			test(foundry.building_materials.has(surface),"missing facade "+node.name+" / "+surface.resource_name)
	test(checked>5,"registered facade count")
	for mat in foundry.building_materials:
		test(is_equal_approx(mat.get_shader_parameter("blast_time"),expected_time),"wall timing "+mat.resource_name)
	for key in ["KitSea","CitySea"]:
		if foundry.surfaces.has(key):test(is_equal_approx(foundry.surfaces[key].get_shader_parameter("skyline"),expected_time),"sea lighting "+key)
	for mesh in game.film.heli.find_children("*","MeshInstance3D",true,false):
		if mesh.mesh==null:continue
		for idx in mesh.mesh.get_surface_count():
			test(not foundry.building_materials.has(mesh.mesh.surface_get_material(idx)),"aircraft isolated")
	print("Front clocks agree ",snappedf(expected_time,.001)," / materials ",foundry.building_materials.size()," / special surfaces ",checked)

func reverse_angle():
	if DisplayServer.get_name()=="headless":return
	# Additional inspection from the opposite end of the avenue. Restore
	# both the film clock and lens before the next normal process update.
	game.set_process(false)
	var now:float=game.film_time
	for t in [3.03,4.16,4.79,5.69,6.47]:
		game.film.frame_at(t)
		game.camera.position=Vector3(-237.,81.,-267.)
		game.camera.look_at(Vector3(.0,28.,-.0),Vector3.UP)
		game.camera.fov=45.
		for j in 3:await RenderingServer.frame_post_draw
		await snap("reverse%03d"%roundi(t*100.))
	game.film.frame_at(now)
	game.set_process(true)

func run():
	seed(1985)
	game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	game.ui._act("start")
	await until(21.9)
	test(paused and game.time_left==1080. and game.elapsed==0.,"paused storefront")
	await until(32.61)
	var last:Vector3=game.film.lead.global_position
	var eye:Vector3=game.camera.global_position
	await until(33.)
	test(game.phase==1 and not paused and game.ui.screen=="play","auto handoff")
	test(last.distance_to(game.player._body.global_position)<.08,"continuity of player")
	test(eye.distance_to(game.camera.global_position)<.11,"continuity of crane")
	test(game.camera.environment==null and game.town.visible and game.player.visible,"world visible")
	print("OPEN ",game.player.position," drift ",last.distance_to(game.player._body.global_position)," m, eye ",eye.distance_to(game.camera.global_position))
	await snap("street")
	for i in 2:
		game.found=5 if i==0 else 0
		game.time_left=.035
		game.set_quality(i==0)
		for j in 8:await process_frame
		test(game.timed_out and game.phase==5 and paused,"timed out")
		await until(1.65)
		test(game.film.tracer.visible and not game.film.heli.visible,"timeout incoming")
		await until(4.65)
		test(game.film.cloud.visible and not game.film.tracer.visible,"dust and cloud")
		check_contact(game.film_time-2.31)
		await snap("collapse"+str(i))
		if i==0:await reverse_angle()
		await until(10.5)
		test(game.ui.screen=="lost" and game.time_left==0,"timeout result")
		await snap("failure"+str(i))
		print("TIMEOUT ",i," ",game.failure," score ",game.scorecard().total)
		await reload(false)
		test(not paused and game.player.position.distance_to(Vector3(40.218,0,-7.92))<.01,"restart at same threshold")
	game.found=6
	game.phase=2
	game.begin_hold()
	game._stage_time=359.98
	game.time_left=.04
	for j in 7:await process_frame
	test(game.ui.screen=="cinema" and game.phase==4,"airlift started")
	await until(5.9)
	test(absf(game.film.heli.position.y-game.town.ROOF_Y)<.22 and game.film.door.position.z< -2.25,"roof landing")
	await until(8.4)
	test(game.film.pilot.visible and game.film.pilot.position.y>game.town.ROOF_Y+.33,"skid contact")
	await until(10.3)
	test(is_zero_approx(game.film.door.position.z),"door closes")
	await until(18.7)
	test(game.film.tracer.visible and not game.film.cloud.visible and game.film.heli.position.z>300.,"flight ahead of detonation")
	await until(21.11)
	test(game.film.cloud.visible and absf(game.film.heli.rotation.z)>.51,"impact rolls airframe")
	check_contact(game.film_time-19.)
	await until(22.48)
	check_contact(game.film_time-19.)
	test(game.film.flight_path.y-game.film.heli.position.y>6.8,"loss of lift")
	await until(24.83)
	test(absf(game.film.heli.rotation.z)<.092,"recovered")
	await until(25.95)
	test(game.camera.is_position_behind(game.film.heli.position),"fly over")
	await until(26.6)
	test(game.ui.screen=="won" and game.scorecard().total==14000,"score on completion")
	await reload(true)
	test(game.ui.screen=="title","menu after outcome")
	print("FILM ",count," checks, ",flags," failures")
	quit(flags)
