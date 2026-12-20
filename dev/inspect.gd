extends SceneTree

func _initialize():
	for kind in ["Harbour", "Cast"]:
		var node = load("res://assets/models/"+kind+".glb").instantiate()
		var names = {}
		print(kind,"  ", node.get_child_count())
		for c in node.get_children():
			if c.name.contains("Roof") or c.name.contains("Concourse") or kind=="Cast":
				print(c.name," ",c.position, " ", c.get_child_count())
			if c is MeshInstance3D:
				for i in c.mesh.get_surface_count():
					var m=c.mesh.surface_get_material(i)
					if m: names[m.resource_name]=m.vertex_color_use_as_albedo
		print(names)
		node.free()
	quit()
