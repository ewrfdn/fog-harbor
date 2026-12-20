extends SceneTree
func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("go")
func go():
	var g=load("res://scenes/Main.tscn").instantiate()
	root.add_child(g)
	var k=0
	var variants=[[4.44,2.03,5.53,.15,2.55],[-3.02,1.92,5.83,-.52,2.46],[1.83,1.67,5.3,-.285,2.12],[-32.,1.99,56.7,.01,2.24],[-161.,1.91,126.,.02,2.61],[-4.5,1.86,5.52,-.49,2.28],[112.,1.71,-44.,.69,2.24],[-4.3,1.89,4.37,-.88,2.16]]
	for v in variants:
		g._cover_place=Vector3(v[0],v[1],v[2])
		g._cover_yaw=v[3]
		g._cover_depth=v[4]
		g._prepare_cover()
		for i in range(16):await process_frame
		root.get_texture().get_image().save_jpg(ProjectSettings.globalize_path("res://../dev/tmp/title%d.jpg"%k),.92)
		k+=1
	quit()
