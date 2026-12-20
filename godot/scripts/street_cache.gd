extends StaticBody3D
## Layer 8 only participates in movement and firearm ray tests. Damage and cover
## checks use the permanent city on layer 1. Linked fuses are delayed one by one.
const RANGE:=5.82
const CHAIN:=4.38
var game
var payload:=-1
var spent:=false
var fuse:=-1.
var blocked:Array[Vector2i]=[]
var mesh:Node3D
var lamp:OmniLight3D

func install(g,entry:Array) -> void:
	game=g
	position=Vector3(entry[1],0.,entry[2])
	rotation.y=entry[3]
	payload=int(entry[0])-1
	collision_layer=8
	collision_mask=0
	var c:=CollisionShape3D.new()
	var sh:=CylinderShape3D.new()
	sh.radius=.425 if payload<0 else .551
	sh.height=1.36
	c.shape=sh
	c.position.y=.68
	add_child(c)
	mesh=Foundry.make("OilBarrel" if payload<0 else "SupplyCrate")
	mesh.position.y=.078
	add_child(mesh)
	# Remember only walkable cells; removing a drum cannot open a solid wall.
	var grid:RuinsMap3D=game.town
	var mid:=grid.cell_at(position)
	for i in range(-2,3):
		for j in range(-2,3):
			var cell:=mid+Vector2i(i,j)
			if not grid.clear(cell):continue
			if grid.place(Vector2(cell)*grid.CELL).distance_to(position)<sh.radius+.693:
				grid.layout.set_point_solid(cell,true)
				blocked.append(cell)
	set_physics_process(false)

func _ready() -> void:
	set_physics_process(fuse>=0.)

func ignite(lag:=.084) -> void:
	if spent:return
	if fuse>=0.:
		fuse=minf(fuse,lag)
		return
	fuse=lag if payload<0 else .025
	set_physics_process(true)
	if payload>=0:return
	lamp=OmniLight3D.new()
	lamp.light_color=Color("ff922d")
	lamp.position.y=1.48
	lamp.omni_range=3.1
	lamp.light_energy=4.
	lamp.light_volumetric_fog_energy=.36
	add_child(lamp)

func _physics_process(dt:float) -> void:
	if spent or fuse<0.:return
	fuse-=dt
	if fuse>0:return
	spent=true
	set_physics_process(false)
	collision_layer=0
	mesh.hide()
	for cell in blocked:game.town.layout.set_point_solid(cell,false)
	blocked.clear()
	if payload>=0:
		game.vfx.open_cache(position)
		game.drop_kit(payload,position)
		AudioDesk.play("crates",-6.)
		return
	_detonate()

func _detonate() -> void:
	var stump:=Foundry.make("CharredDrum")
	stump.position.y=.075
	add_child(stump)
	game.vfx.blast(position,lamp)
	var player:Player3D=game.player
	var d:=position.distance_to(player.position)
	if game.elapsed-game.last_bang>.075 and d<26.:
		AudioDesk.play("barrel",-4.-maxf(0.,d-7.)*.78,.94+fmod(absf(position.x),.12))
		game.last_bang=game.elapsed
	game._shake=maxf(game._shake,.47*clampf(1.-d/21.,0.,1.))
	for enemy:Zombie3D in game.zombies.get_children():
		if enemy.hp<=0:continue
		var away:=enemy.position-position
		var dist:=away.length()
		if dist>RANGE or not game.town.line_open(position,enemy.position,.93):continue
		var damage:=lerpf(86.,522.,1.-smoothstep(.65,RANGE,dist))
		enemy.take_damage(damage,away.normalized()*14.)
	if d<5.12 and game.town.line_open(position,player.position,.81):
		player.take_damage(lerpf(8.,45.,1.-smoothstep(.64,5.12,d)))
	for cache in game.caches:
		if cache.spent:continue
		var reach:=position.distance_to(cache.position)
		if reach>(CHAIN if cache.payload<0 else 3.17):continue
		if game.town.line_open(position,cache.position,.71):cache.ignite(.079+reach*.018)
