extends SceneTree
## Build the exact original seed offline. Use the GPU renderer for readback.
func _initialize():
	if DisplayServer.get_name()=="headless":
		push_error("Please run the baker on a GPU.")
		quit(1)
		return
	var rng:=RandomNumberGenerator.new()
	rng.seed=70413
	var slices:Array[Image]=[]
	for k in 64:
		var bytes:=PackedByteArray()
		bytes.resize(4096)
		for j in 4096:bytes[j]=rng.randi()&255
		slices.append(Image.create_from_data(64,64,false,Image.FORMAT_R8,bytes))
	var volume:=ImageTexture3D.new()
	var err:=volume.create(Image.FORMAT_R8,64,64,64,false,slices)
	var path:="res://assets/surfaces/StormField.res"
	if err==OK:err=ResourceSaver.save(volume,path)
	if err!=OK:
		print("ERROR saving 3D data ",err)
		quit(1)
		return
	var verified:ImageTexture3D=ResourceLoader.load(path,"ImageTexture3D",ResourceLoader.CACHE_MODE_IGNORE)
	var frames:=verified.get_data()
	var good:=frames.size()==slices.size()
	for k in frames.size():good=good and (frames[k].get_data()==slices[k].get_data())
	print("Storm volume ",frames.size()," slices, byte exact ",good)
	quit(0 if good else 1)

