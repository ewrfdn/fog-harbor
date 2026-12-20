extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var g=load("res://assets/models/Harbour.glb").instantiate()
	for c in g.get_children():
		if c.name in ["Lot_23","Lot_20","Street_2_3"]:
			print(c.name)
			for i in c.mesh.get_surface_count():
				var a=c.mesh.surface_get_arrays(i)
				var color=a[Mesh.ARRAY_COLOR]
				print(c.mesh.surface_get_material(i).resource_name," ",color[0] if color!=null else "NONE")
	g.free()
	quit()
