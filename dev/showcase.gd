extends SceneTree
## Independent studio turntable made from the imported Cast library. No source scene edits.
const SIZE:=Vector2i(2400,1350)
const ACTORS:=["Ranger","Drifter","Patient","Deputy","Clerk","Rigger","Runner","Brute"]
const PROPS:=["Rifle","Shotgun","Gatling","Cog","Medic","Shells","Ammo"]
var stage:SubViewport
var foundry
var bodies:Array[Node3D]=[]
var exhibits:Array[MeshInstance3D]=[]
var out:=""
var film:=false

class Caption extends Control:
	var cn
	var num
	var white:=Color("f4f1e8")
	var light:=Color("a5bcc4")
	var gold:=Color("ffbc5d")
	var green:=Color("83e6cc")
	var edge:=Color("34515e")
	func label(value:String,at:Vector2,sz:int,c:Color,align:=0,latin:=false):
		var family:Font=num if latin else cn
		var width=family.get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x
		draw_string(family,at-Vector2(width*.5*align,0.),value,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,c)
	func _draw():
		draw_rect(Rect2(0,0,1600,94),Color("08161c"))
		for i in 5:
			var x:=52.+i*11.
			draw_line(Vector2(x,61),Vector2(x+9,32),gold,6.,true)
		label("雾港撤离",Vector2(123,62),39,white)
		label("FOG   HARBOR   /   06",Vector2(318,59),26,light,0,true)
		label("人物与装备",Vector2(1545,59),26,white,2)
		for y in [94,451,544,839]:draw_line(Vector2(44,y),Vector2(1556,y),edge,1.,true)
		var names:=["救援队员","流浪者","病患","警员","店员","装卸工","疾行者","重装感染者"]
		var role:=["玩家","游荡型","游荡型","游荡型","游荡型","游荡型","追击型","冲锋型"]
		for j in 8:
			var x:=136.+j*189.7
			var cap:=green if j==0 else (Color("ff8863") if j>5 else light)
			if j>0:draw_line(Vector2(x-95,138),Vector2(x-95,435),Color("26404c"),1.)
			label(names[j],Vector2(x,489),23,white,1)
			label(role[j],Vector2(x,518),16,cap,1)
			draw_rect(Rect2(x-26,449,52,3),cap)
		label("携行武器",Vector2(53,595),23,gold)
		label("拾取物品",Vector2(974,595),23,gold)
		var prop_names:=["突击步枪","霰弹枪","转管机枪","传动齿轮","急救包","霰弹补给","机枪补给"]
		for j in 7:
			var x:=197.+j*295. if j<3 else 1042.+(j-3)*144.
			label(prop_names[j],Vector2(x,803),20,white,1)
		draw_line(Vector2(935,577),Vector2(935,809),edge,1.3)
		label("CAST   /   BLENDER        •        GODOT    4.7",Vector2(53,876),19,light,0,true)
		label("场景模型展示    /    独立布光，按画面调整比例",Vector2(1547,876),16,light,2)

func _initialize():
	out=ProjectSettings.globalize_path("res://../dev/tmp/")
	film="film" in OS.get_cmdline_user_args()
	call_deferred("setup")

func light(angle:Vector3,co:Color,power:float,shadow:=false):
	var d=DirectionalLight3D.new()
	stage.add_child(d)
	d.rotation_degrees=angle
	d.light_energy=power
	d.light_color=co
	d.shadow_enabled=shadow
	d.directional_shadow_max_distance=32
	d.shadow_blur=1.37
	d.light_specular=0.

func setup():
	foundry=root.get_node("Foundry")
	stage=SubViewport.new()
	stage.size=SIZE
	stage.own_world_3d=true
	stage.msaa_3d=Viewport.MSAA_4X
	stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var sky=WorldEnvironment.new()
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("10232b")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("9bb9ca")
	env.ambient_light_energy=.59
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=1.03
	env.tonemap_white=5.
	env.ssao_enabled=true
	env.ssao_radius=.6
	env.ssao_intensity=2.7
	env.glow_enabled=false
	env.glow_intensity=.34
	sky.environment=env
	stage.add_child(sky)
	var cam:=Camera3D.new()
	stage.add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect=Camera3D.KEEP_WIDTH
	cam.size=16.
	cam.position=Vector3(0,0,18)
	cam.current=true
	light(Vector3(-43,-34,0),Color("fff2df"),1.18,true)
	light(Vector3(-13,56,0),Color("95c8ee"),.69)
	light(Vector3(-31,151,0),Color("ffbb71"),1.81)
	for i in 8:
		var key=ACTORS[i]
		var model=foundry.make(key)
		stage.add_child(model)
		var size:=1.33 if i==0 else (1.374 if i!=7 else 1.55)
		model.scale=Vector3.ONE*size
		model.position=Vector3(-6.64+i*1.897+(.092 if i==0 else 0.),.26,0)
		if i==0:
			for name in ["Shotgun","Gatling","Flash"]:model.find_child(name,true,false).hide()
		bodies.append(model)
	for key in PROPS:
		var piece:MeshInstance3D=foundry.library.find_child(key,true,false).duplicate()
		stage.add_child(piece)
		piece.visible=true
		exhibits.append(piece)
	var titles=Caption.new()
	titles.cn=load("res://assets/fonts/HarbourSC.otf")
	titles.num=load("res://assets/fonts/BarlowCondensed-Bold.ttf")
	stage.add_child(titles)
	titles.scale=Vector2.ONE*(SIZE.x/1600.)
	if film:
		var rect=TextureRect.new()
		root.add_child(rect)
		rect.texture=stage.get_texture()
		rect.position=Vector2.ZERO
		rect.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
		rect.size=root.get_visible_rect().size
	for n in (378 if film else 16):
		pose(maxf(0,n-7)/30.)
		await process_frame
		await RenderingServer.frame_post_draw
		if n==9:
			var img=stage.get_texture().get_image()
			img.save_jpg(out+"showcase.jpg",.963)
			img.resize(1440,810,Image.INTERPOLATE_LANCZOS)
			img.save_jpg(out+"showcaseSmall.jpg",.953)
	root.get_node("AudioDesk").queue_free()
	for i in 12:await process_frame
	quit()

func pose(seconds:float):
	var cycle:=TAU*seconds/12.
	for i in 8:
		var key:String=ACTORS[i]
		var a:=bodies[i]
		var yaw:=-.38 if i==0 else (-.29 if i%2 else .29)
		var bend:=.06 if i==0 else (.41 if i==6 else (.19 if i==7 else .25))
		var t:=cycle*5.+i*2.89
		a.rotation=Vector3(.103,(yaw+.18*sin(cycle)) if i==0 else (yaw+cycle),.0)
		if i>0:a.position.x=-6.64+i*1.897-sin(yaw+cycle)*(.52 if i==7 else .346)
		var chest:=a.get_node(key+"Spine") as Node3D
		chest.rotation=Vector3(bend+sin(t)*.028,0,.062*sin(t*.8))
		for part in ["L","R"]:
			var sign_side:=1. if part=="L" else -1.
			var thigh:=a.get_node(key+"Thigh"+part) as Node3D
			thigh.rotation.x=sign_side*(.21 if i!=6 else .45)
			thigh.rotation.z=-sign_side*.115
			if i:
				var arm:=a.find_child(key+"Arm"+part,true,false) as Node3D
				arm.rotation.x=-.39-sign_side*.28+.12*sin(t)
				arm.rotation.z=-sign_side*(.06 if i==7 else .084)
		if i:
			var head:=a.find_child(key+"Head",true,false) as Node3D
			head.rotation.x=-bend*1.13
			head.rotation.y=sin(t*.6)*.16
	for i in 7:
		var node=exhibits[i]
		var x:=197.+i*295. if i<3 else 1042.+(i-3)*144.
		var box:AABB=node.mesh.get_aabb()
		var rot:=Basis.from_euler(Vector3(.08,1.36+.3*sin(cycle),-.074+sin(cycle)*.095)) if i<3 else Basis.from_euler(Vector3(.51,-.42+cycle,0))
		var bounds:AABB=Transform3D(rot,Vector3.ZERO)*box
		var mult:=minf((2.67 if i<3 else 1.21)/bounds.size.x,1.36/bounds.size.y)
		var oriented:=rot.scaled(Vector3.ONE*mult)
		node.transform=Transform3D(oriented,Vector3(x/100.-8.,-2.46,0)-oriented*box.get_center())

