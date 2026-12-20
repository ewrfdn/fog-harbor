extends "../../playtest.gd"
## Exercise a full duration search using only the normal player bot.
## After reaching 5 gears, patrol the east side of the city and hold out.
var patrol_idx:=0
func choose_goal():
	super.choose_goal()
	if g.found<5:return
	if pc.position.distance_to(_night_shift[patrol_idx])<1.6:
		patrol_idx=(patrol_idx+1)%_night_shift.size()
	goal=_night_shift[patrol_idx]

func finish_test():
	physics_frame.disconnect(step)
	for action in ["move_right","move_left","move_up","move_down","sprint"]:
		Input.action_release(action)
	print("TERMINAL t=",g.elapsed," remaining=",g.time_left," gears=",g.found," health=",pc.hp," level=",g.level," kills=",g.kills," score=",g.scorecard().total)
	if not g.timed_out or g.found!=5 or pc.hp<=0 or g.ui.screen!="cinema" or absf(g.elapsed-1080.)>.018:
		print("FAILED ",g.failure," ",g.ui.screen)
		quit(1)
		return
	var saw_incoming:=false
	var saw_blast:=false
	var started:=Engine.get_process_frames()
	var lock:Vector3=pc.position
	var score:int=g.scorecard().total
	while g.ui.screen=="cinema":
		saw_incoming=saw_incoming or g.film.tracer.visible
		saw_blast=saw_blast or (g.film.cloud.visible and g.film_time>5.)
		await process_frame
	var frames:=Engine.get_process_frames()-started
	var passed:bool=saw_incoming and saw_blast and g.phase==g.Phase.LOST and g.ui.screen=="lost" and not g.failure.is_empty() and g.scorecard().total==score and pc.position==lock and frames>=598 and frames<=604
	print("TIMEOUT ",g.failure," page ",g.ui.screen," frames ",frames," missile ",saw_incoming," cloud ",saw_blast," stationary ",pc.position==lock," confirmed ",passed)
	quit(0 if passed else 1)

