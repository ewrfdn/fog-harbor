extends SceneTree

func _initialize():
	call_deferred("tour")

func tour():
	var town=load("res://scenes/Harbour.tscn").instantiate()
	root.add_child(town)
	var camera=Camera3D.new()
	root.add_child(camera)
	camera.fov=41.0
	camera.far=90
	camera.current=true
	var ranger=root.get_node("Foundry").make("Ranger")
	root.add_child(ranger)
	for part in ["Flash","Shotgun","Gatling"]:
		ranger.find_child(part,true,false).hide()
	for p in [[0,0],[-32,-22],[-32,-42],[-32,45],[-160,115],[128,211],[28,-37],[-160,-20],[160,-91],[160,114],[-14,-7],[-17,7],[19,7],[21,-37],[27,32],[-171,-109],[-160,-24],[-32,-21],[160,119],[160,102],[0,26],[128,144],[0,-118],[-90,80],[-42,-29],[120,204],[-128,-69],[63,-69],[-61,3],[-158,-17],[165,-93],[110,211],[126,194],[-64,-72],[3,74]]:
		var focus=Vector3(p[0],0,p[1])
		town.follow(focus)
		camera.position=focus+Vector3(6.25,17.5,15.4)
		camera.look_at(focus+Vector3.UP*.65)
		ranger.position=focus
		ranger.rotation.y=2.32
		for i in range(16):
			await process_frame
		var img=root.get_texture().get_image()
		img.save_jpg(ProjectSettings.globalize_path("res://../dev/tmp/area%d_%d.jpg"%p),.94)
		print(p, " ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," calls ",Engine.get_frames_per_second()," fps")
	quit()
