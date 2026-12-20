extends SceneTree
## Convert the game's authored 64 slices to a single R8 3D texture for both
## browser backends. Only needed when rebaking the Godot StormField resource.
func _initialize():
	if DisplayServer.get_name()=="headless":
		print("Use a GPU renderer for Texture3D readback.")
		quit(1)
		return
	var tex:Texture3D=load("res://assets/surfaces/StormField.res")
	var planes:=tex.get_data()
	if planes.size()!=64:
		quit(2)
		return
	var path:=ProjectSettings.globalize_path("res://../web/assets/storm.bin")
	var output:=FileAccess.open(path,FileAccess.WRITE)
	if not output:
		quit(3)
		return
	for plane in planes:
		if plane.get_format()!=Image.FORMAT_R8 or plane.get_size()!=Vector2i(64,64):
			quit(4)
			return
		output.store_buffer(plane.get_data())
	output.close()
	print("Packed StormField ",planes.size()," slices   SHA-256 ",FileAccess.get_sha256(path))
	quit()
