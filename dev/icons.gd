extends SceneTree

# Rasterise the game's original vector icon at the sizes used by web launchers.
func _initialize():
	var source:=FileAccess.get_file_as_string("res://icon.svg")
	for size in [180,192,512]:
		var img:=Image.new()
		var result:=img.load_svg_from_string(source,size/256.)
		if result!=OK:
			push_error("Could not rasterise icon")
			quit(1)
			return
		var canvas=Image.create(size,size,false,Image.FORMAT_RGBA8)
		canvas.fill(Color("0b171c"))
		canvas.blend_rect(img,Rect2i(0,0,size,size),Vector2i.ZERO)
		canvas.convert(Image.FORMAT_RGB8)
		var error=canvas.save_png(ProjectSettings.globalize_path("res://../web/assets/icon-%d.png"%size))
		if error!=OK:
			push_error("Could not save icon")
			quit(1)
			return
		print("Fog Harbor  ",size)
	quit()
