extends SceneTree
## GPU timing test. Read back the actual common shader functions, not a CPU
## reimplementation. Each row is a different foundation, each column 1/60 s.
const SAMPLES:=361
const PROBE:="""
shader_type canvas_item;
render_mode unshaded, blend_disabled;
#include "res://shaders/dust_front.gdshaderinc"
uniform sampler2D coordinates:filter_nearest,repeat_disable;
void fragment(){
 vec2 p=texture(coordinates,vec2(.5,UV.y)).rg;
 float t=floor(UV.x*361.)/60.;
 float reach=inside_dust(p,t);
 float lost=collapse_amount(reach,dust_parcel(p));
 float launch=step(dust_arrival(p)+.018,t);
 float code=.35*step(.00001,lost)+.65*step(.999,lost);
 COLOR=vec4(step(.0,reach),code,launch,1.);
}
"""
func _initialize():
	root.set_meta("temporary_preferences",true)
	call_deferred("verify")
func verify():
	if DisplayServer.get_name()=="headless":
		print("A real rendering device is required")
		quit(2)
		return
	var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://assets/models/Layout.json"))
	var points:=PackedVector2Array()
	var blocks:=0
	var districts:={}
	for item in data.barriers:
		# Same building filters as the film's masonry emitters.
		if item[1]>152. or item[5]<4.12 or maxf(item[2],item[3])<3.5:continue
		var center:=Vector2(item[0],item[1])
		districts[(0 if center.x< -64. else 1 if center.x<64. else 2)+(3 if center.y>0. else 0)]=true
		blocks+=1
		points.append(center)
		for i in [-1.,1.]:
			for j in [-1.,1.]:
				points.append(center+Vector2(item[2]*i,item[3]*j).rotated(-item[4])*.49)
	for p in [Vector2(.2,.3),Vector2(40.,-8.9),Vector2(34.9,-12.56),Vector2(-10.,-193.),Vector2(33.,-210.),Vector2(101.,-190.),Vector2(-170.,-148.)]:
		points.append(p)
	var input:=Image.create(1,points.size(),false,Image.FORMAT_RGF)
	for i in points.size():input.set_pixel(0,i,Color(points[i].x,points[i].y,.0,1.))
	var viewport:=SubViewport.new()
	viewport.disable_3d=true
	viewport.size=Vector2i(SAMPLES,points.size())
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var material:=ShaderMaterial.new()
	material.shader=Shader.new()
	material.shader.code=PROBE
	material.set_shader_parameter("coordinates",ImageTexture.create_from_image(input))
	var rect:=ColorRect.new()
	rect.material=material
	rect.size=viewport.size
	viewport.add_child(rect)
	for _j in 5:await RenderingServer.frame_post_draw
	var result:=viewport.get_texture().get_image()
	var fail:=0
	var longest:=0
	var shortest:=9999
	var earliest:=9999
	var latest:=0
	var last_landing:=0
	var finished:=0
	for row in points.size():
		var start:=SAMPLES
		var fall:=SAMPLES
		var end:=SAMPLES
		var launch:=SAMPLES
		var invalid:=false
		for frame in SAMPLES:
			var sample:=result.get_pixel(frame,row)
			if sample.r>.5:start=mini(start,frame)
			if sample.g>.01:fall=mini(fall,frame)
			if sample.g>.94:end=mini(end,frame)
			if sample.b>.5:launch=mini(launch,frame)
			if (fall<frame and sample.g<.01) or (start<frame and sample.r<.5):invalid=true
		if start>fall or start>launch or fall>=end or end>=SAMPLES or launch-start>2 or fall-start>7 or invalid:
			if fail<6:print("ERROR at ",points[row]," arrival/fall/full/shard ",start," ",fall," ",end," ",launch)
			fail+=1
		longest=maxi(longest,fall-start)
		shortest=mini(shortest,fall-start)
		earliest=mini(earliest,start)
		latest=maxi(latest,start)
		last_landing=maxi(last_landing,end)
		finished+=int(end<SAMPLES)
	print("Ground samples ",points.size(),", structures ",blocks,", districts ",districts.size(),", shader evaluations ",points.size()*SAMPLES)
	print("At 60 fps: dust first ",earliest," last ",latest,", wall onset +",shortest,"..",longest," frames, last wall settled ",last_landing,", settled samples ",finished)
	if districts.size()!=6 or latest-earliest<180:fail+=1
	print("DUST failures ",fail)
	viewport.queue_free()
	await process_frame
	quit(1 if fail else 0)

