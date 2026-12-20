extends SceneTree
## Compare imported scene and mesh data independently of generated file metadata.
var seen={}
var report:=HashingContext.new()
var objects:=0
var surfaces:=0
var vertices:=0
var faces:=0
func append_data(value):
	var raw:=var_to_bytes(value)
	if raw.size():report.update(raw)
func visit(node:Node):
	objects+=1
	var xform:Variant=node.transform if node is Node3D else null
	append_data([node.name,node.get_class(),xform,node.get_child_count()])
	if node is MeshInstance3D:
		var mesh:ArrayMesh=node.mesh as ArrayMesh
		if mesh and not seen.has(mesh):
			seen[mesh]=seen.size()
			for i in mesh.get_surface_count():
				surfaces+=1
				var arr:=mesh.surface_get_arrays(i)
				var mat:=mesh.surface_get_material(i)
				var primitive:int=mesh.surface_get_primitive_type(i)
				vertices+=arr[Mesh.ARRAY_VERTEX].size()
				faces+=(arr[Mesh.ARRAY_INDEX].size() if arr[Mesh.ARRAY_INDEX]!=null else arr[Mesh.ARRAY_VERTEX].size())/3
				append_data([primitive,mat.resource_name if mat else "",arr])
		append_data(seen.get(mesh,-1))
	for c in node.get_children():visit(c)
func _initialize():
	for part in ["Harbour","Cast","Prologue","Rescue"]:
		report.start(HashingContext.HASH_SHA256)
		var scene=load("res://assets/models/"+part+".glb").instantiate()
		visit(scene)
		scene.free()
		print(part,"  ",report.finish().hex_encode())
	print("Objects ",objects," meshes ",seen.size()," surfaces ",surfaces," vertices ",vertices," faces ",faces)
	seen.clear()
	quit()
