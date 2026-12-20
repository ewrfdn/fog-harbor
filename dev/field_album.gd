extends SceneTree
## Stage the game's own rooms and streets without the HUD for the interactive field guide.
var out:=""
var stage
var camera:Camera3D
var weather
var count:=0

func _initialize():
	out=ProjectSettings.globalize_path("res://../dev/tmp/")
	call_deferred("tour")

func picture(label:String,focal:Vector3,offset:Vector3,angle:float=48.,inside:=false):
	count+=1
	stage.preview=not inside
	var center:=Vector3(focal.x,0,focal.z)
	stage.follow(center)
	weather.track(center,inside)
	camera.position=focal+offset
	camera.fov=angle
	camera.look_at(focal)
	for n in 20:
		await process_frame
	await RenderingServer.frame_post_draw
	var ref:=root.get_texture().get_image()
	ref.save_jpg(out+"plate-"+label+".jpg",.953)
	ref.resize(384,216,Image.INTERPOLATE_LANCZOS)
	ref.save_jpg(out+"small-"+label+".jpg",.87)
	print("SHOT ",label," ",camera.position)

func tour():
	seed(55792)
	stage=load("res://scenes/Harbour.tscn").instantiate()
	root.add_child(stage)
	weather=load("res://scripts/vfx_3d.gd").new()
	root.add_child(weather)
	weather.set_sources(stage.data.steam)
	camera=Camera3D.new()
	camera.far=112.
	camera.near=.12
	camera.current=true
	root.add_child(camera)
	if "details" in OS.get_cmdline_user_args():
		await picture("d00",Vector3(-3.9,.29,-3.),Vector3(5.9,1.61,4.17),42.)
		await picture("d01",Vector3(-4.75,.091,-2.38),Vector3(4.7,1.07,1.79),41.)
		await picture("d02",Vector3(-5.34,.23,-2.46),Vector3(.37,2.4,5.37),40.)
		await picture("d03",Vector3(-6.17,.39,-3.27),Vector3(-5.26,1.7,4.1),44.)
		await picture("d04",Vector3(4.19,.26,-1.95),Vector3(.37,2.31,5.3),40.)
		await picture("d05",Vector3(91,.37,-103.),Vector3(-3.6,6.24,7.25),46.)
		await picture("d06",Vector3(93,1.67,-111.),Vector3(-9.6,10.24,12.25),50.)
		await picture("d07",Vector3(94,.67,-109.),Vector3(-2.6,6.24,8.25),50.)
		await picture("d08",Vector3(142,1.88,-119),Vector3(-6.85,4.63,9.4),47.)
		await picture("d09",Vector3(142,1.61,-119),Vector3(-5.37,7.24,11.24),53.)
		await picture("d10",Vector3(111,2.7,126),Vector3(-7.13,6.55,10.67),46.)
		await picture("d11",Vector3(38,.44,-107.),Vector3(-4.64,4.86,1.3),58.)
		quit()
		return
	await picture("00a",Vector3(40.2,1.93,-8.9),Vector3(2.66,3.46,10.68),48.)
	await picture("00b",Vector3(-4.51,.18,-2.81),Vector3(3.47,1.19,4.28),41.)
	await picture("00c",Vector3(3.27,.35,-1.97),Vector3(-4.08,2.9,6.84),49.)
	await picture("00d",Vector3(1,0,-19),Vector3(7,15,18),52.)
	var places=[[-160,-42],[-32,-42],[160,-114],[-160,102],[-32,30],[160,102]]
	for i in range(6):
		var id:="0"+str(i+1)
		var home:=Vector3(places[i][0],0,places[i][1])
		await picture(id+"a",home+Vector3(0,4.25,6),Vector3(6.4,4.3,19.88),49.)
		await picture(id+"b",home+Vector3(0,.63,0),Vector3(5.31,17.33,13.09),46.,true)
		await picture(id+"d",home+Vector3(0,2.59,8.3),Vector3(-9.35,14.22 if i==2 else 12.82,20.54 if i==2 else 17.32),53.)
	await picture("01c",Vector3(-167,1.25,-23),Vector3(6.4,6.7,10.6),48.)
	await picture("02c",Vector3(-29,.55,-96),Vector3(5.6,8.,13.),48.)
	await picture("03c",Vector3(149,1.25,-105),Vector3(7.4,5.7,15.6),45.)
	await picture("04c",Vector3(-156,1.15,117),Vector3(-6.4,5.7,9.68),54.)
	await picture("05c",Vector3(34,1.08,34),Vector3(-6,7.19,14),47.)
	await picture("06c",Vector3(97,.65,46),Vector3(9.3,18.63,13.),49.)
	await picture("07a",Vector3(128,1.,144),Vector3(-10.43,6.35,-14.91),45.)
	stage.move_ship(0.)
	await picture("07b",Vector3(128,.27,211),Vector3(9.31,23.48,25.64),53.)
	await picture("07c",Vector3(128.,.78,209.),Vector3(10,4.4,-18.6),54.)
	await picture("07d",Vector3(126,2.,194),Vector3(12,11,-32),46.)
	await picture("08a",Vector3(2,.21,72),Vector3(6.86,7.89,7.54),47.)
	await picture("08b",Vector3(64,.21,72),Vector3(-8.1,10.65,-13.21),44.)
	await picture("08c",Vector3(-128,.21,-72),Vector3(6.6,5.71,12.75),46.)
	await picture("08d",Vector3(0,.42,-118),Vector3(5.47,8.64,-14.),43.)
	await picture("09a",Vector3(96,.71,-97),Vector3(-3,11.,17.),54.)
	await picture("09b",Vector3(-32,.71,117),Vector3(-9.4,9.21,12.35),58.)
	await picture("09c",Vector3(-99,.67,-38),Vector3(-4,6.04,5.77),54.)
	print(count," survey photographs")
	quit()
