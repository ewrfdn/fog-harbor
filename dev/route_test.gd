extends SceneTree
## Run with Godot --headless --script ../dev/route_test.gd from the project.
var issues:=0
var samples:=0
var walls:PhysicsDirectSpaceState3D
var query:=PhysicsShapeQueryParameters3D.new()
var world
func _initialize():
	call_deferred("check")

func at(p:Vector3) -> bool:
	samples+=1
	query.transform=Transform3D(Basis.IDENTITY,p+Vector3.UP*.935)
	return walls.intersect_shape(query,1).is_empty()

func verify(start:Vector3,end:Vector3,id:String):
	var path:PackedVector2Array=world.route(start,end)
	if path.is_empty():
		print("NO ROUTE ",id," ",end)
		issues+=1
		return
	var last:=start
	for i in range(path.size()+1):
		var p:Vector3=world.place(path[i]) if i<path.size() else end
		for j in [0.33,.66,1.]:
			var x:=last.lerp(p,j)
			if not at(x):
				print("HIT ",id," ",end," close to ",x)
				issues+=1
				return
		last=p

func check():
	root.set_meta("temporary_preferences",true)
	var game=load("res://scenes/Main.tscn").instantiate()
	root.add_child(game)
	current_scene=game
	world=game.town
	paused=false
	var capsule:=CapsuleShape3D.new()
	capsule.radius=.414
	capsule.height=1.87
	query.shape=capsule
	query.collision_mask=1|8
	await physics_frame
	await physics_frame
	walls=world.get_world_3d().direct_space_state
	var count:=0
	for key in ["gears","supplies","exits"]:
		for entry in world.data[key]:
			var end:Vector3=world.point(entry)
			var base:Vector3=world.point(world.data.start) if end.z<170 else world.point(world.data.defence)
			verify(base,end,"%s %d"%[key,count])
			if key=="gears":verify(end,world.point(world.data.exits[0]),"quay "+str(count))
			count+=1
	for entry in world.data.rooms:
		var pt:=Vector3(entry[1],0,entry[2])
		if int(entry[0])==6:
			verify(world.point(world.data.start),Vector3(40.2,0,-10.66),"shelter")
			continue
		for diff in [Vector3(14,0,0),Vector3(0,0,10.15)]:
			verify(pt-diff,pt+diff,"door "+str(entry[0]))
			var path=world.route(pt-diff,pt+diff)
			if path.size()>46:print("DETOUR ",entry," steps ",path.size())
	print("ANCHORS ",count," PHYSICS CONTACT TESTS ",samples," FAILURES ",issues)
	quit(0 if not issues else 1)

