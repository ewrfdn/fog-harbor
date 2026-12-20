extends Node
## Keep speech separate from the rotating pool of weapon and environment sounds.
const VOICE_SCRIPT := "res://assets/voice.json"
const SOUND_NAMES := ["rifle","shotgun","gatling","hurt","impact","shard","gear","rank",
	"howl0","howl1","howl2","win","fail","alarm","step","splash","deck","tile","leak","tap","pack"]
const MENU_CUES := ["tap","gear","pack","rank","win","fail"]
const SITES := ["triage","tower","platform","market","reel","ferry","ferry"]
const SITE_LEVEL := [-9.,-5.,-8.,-5.,-6.,-8.,-6.]
const SCREEN_RIGHT := Vector2(.9266,-.376)
var samples:Dictionary = {}
var voices:Array[AudioStreamPlayer] = []
var loops:Dictionary = {}
var muted := false:
	set(value):
		muted=value
		_mix_dialogue()
var playing := false:
	set(value):
		playing=value
		if not playing:
			in_lift=false
			_stop_dialogue()
var defending := false
var indoors := false
var volume := .65:
	set(value):
		volume=value
		_mix_dialogue()
var _volume := 0.
var _index := 0
var _was_live := false
var _was_defending := false
var _silent := false
var _world_voice:Array[bool] = []
var _steps := 0
var _rng := RandomNumberGenerator.new()
var _countdown := 0.
var _next_drop := 0.
var _shelter := 0.
var _bus_names:Array[StringName] = []
var _zone:AudioStreamPlayer
var _pan:AudioEffectPanner
var _roof:AudioEffectLowPassFilter
var _last_scene := 0
var _player:Node3D
var _sources:Dictionary = {}
var _next_site:Dictionary = {}
var _active_site := -1
var _scan := 0.
var _time := 0.
var _quiet_until := 0.
var score:AudioStreamPlayer
var _film_audio:Dictionary={}
var _speech_audio:Dictionary={}
var _scoring:=false
var in_lift:=false
var _radio:AudioStreamPlayer
var _voice_bus:=-1
var _effects_bus:=-1
var _duck:=0.
var _films:Dictionary={}
var _lines:Dictionary={}
var _line:=""
var _line_time:=0.
var _next_line:=""


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if FileAccess.file_exists(VOICE_SCRIPT):
		var script_data:Variant=JSON.parse_string(FileAccess.get_file_as_string(VOICE_SCRIPT))
		if script_data is Dictionary:
			_films=script_data.get("films",{})
			_lines=script_data.get("lines",{})
	if DisplayServer.get_name()=="headless" or (AudioServer.get_driver_name()=="Dummy" and Engine.get_write_movie_path().is_empty()):
		return
	_rng.randomize()
	for id in SOUND_NAMES + SITES:
		if not samples.has(id):
			var key:String=("v2_"+id) if id in ["shotgun","gatling","rifle"] else id
			samples[id] = load("res://assets/audio/"+key+".wav")
	for id in ["colossus","cast","crush","fall","barrel","crates"]:
		var file:="res://assets/audio/"+str(id)+".ogg"
		if ResourceLoader.exists(file):samples[id]=load(file)
	# Resolve these at startup. Kills, mission cues and the first frame of
	# an airlift must never wait for a fresh filesystem read or resource import.
	for id in _lines:
		var clip:="res://assets/audio/vo_"+str(id)+".wav"
		if ResourceLoader.exists(clip):_speech_audio[id]=load(clip)
	for track in ["arrival","departure","fallout"]:
		var recording:="res://assets/audio/"+str(track)+".ogg"
		if ResourceLoader.exists(recording):_film_audio[track]=load(recording)
	var dialogue:=_bus("Dialogue")
	_voice_bus=AudioServer.get_bus_index(dialogue)
	_mix_dialogue()
	_radio=AudioStreamPlayer.new()
	_radio.bus=dialogue
	add_child(_radio)
	score=AudioStreamPlayer.new()
	score.bus=dialogue
	score.volume_db=-2.
	add_child(score)
	var effects:=_bus("Effects")
	_effects_bus=AudioServer.get_bus_index(effects)
	for i in range(24):
		var voice:=AudioStreamPlayer.new()
		voice.bus=effects
		add_child(voice)
		voices.append(voice)
		_world_voice.append(false)
	_pan = AudioEffectPanner.new()
	_zone = AudioStreamPlayer.new()
	_zone.bus = _bus("Landmark",_pan)
	add_child(_zone)
	_roof = AudioEffectLowPassFilter.new()
	_roof.cutoff_hz = 10800.
	var street_bus:=_bus("Weather",_roof)
	for id in ["rain","port","pulse","surf"]:
		var stream:AudioStreamOggVorbis=load("res://assets/audio/"+id+".ogg")
		stream.loop = true
		var v:=AudioStreamPlayer.new()
		v.stream = stream
		v.volume_db = -80.
		if id!="pulse":v.bus = street_bus
		add_child(v)
		if id!="pulse":v.play()
		loops[id] = v


func _bus(label:String,effect:AudioEffect=null) -> StringName:
	var key:=StringName("FogHarbour_%s_%d"%[label,get_instance_id()])
	var slot:=AudioServer.bus_count
	AudioServer.add_bus()
	AudioServer.set_bus_name(slot,key)
	AudioServer.set_bus_send(slot,&"Master")
	if effect:AudioServer.add_bus_effect(slot,effect)
	_bus_names.append(key)
	return key


func _exit_tree() -> void:
	for key in _bus_names:
		var i:=AudioServer.get_bus_index(key)
		if i>0:AudioServer.remove_bus(i)


func _mix_dialogue() -> void:
	if _voice_bus<0:return
	# Keep the transport running while muted so captions and unmuting stay in sync.
	AudioServer.set_bus_mute(_voice_bus,muted or volume<.01)
	AudioServer.set_bus_volume_db(_voice_bus,linear_to_db(maxf(.0001,volume)))


func _stop_dialogue() -> void:
	if _radio:_radio.stop()
	_line=""
	_line_time=0.
	_next_line=""


func speak(id:String) -> void:
	if not playing or _scoring:return
	# A warning and a pickup may coincide. Stage changes supersede old directions.
	if not _line.is_empty() and (id=="warning" or id.begins_with("site")):
		_next_line=id
		return
	_stop_dialogue()
	_line=id
	if not _radio:return
	if _speech_audio.has(id):
		_radio.stream=_speech_audio[id]
		_radio.play()
		_radio.stream_paused=get_tree().paused and not in_lift


func cue_at(track:="",at:=0.) -> Array:
	var cues:Array
	if track.is_empty():
		if _line.is_empty():return []
		cues=_lines.get(_line,[])
		at=_line_time
	else:
		cues=_films.get(track,[])
	for cue:Array in cues:
		if at>=cue[0] and at<cue[1]:return cue
	return []


func _update_dialogue(dt:float) -> void:
	if _line.is_empty():return
	var frozen:=get_tree().paused and not in_lift
	if _radio and _radio.stream_paused!=frozen:_radio.stream_paused=frozen
	if frozen:return
	if _radio and _radio.playing:
		var position:=_radio.get_playback_position()+AudioServer.get_time_since_last_mix()-AudioServer.get_output_latency()
		_line_time=maxf(_line_time,position)
		return
	# Continue through the last subtitle, including on systems without an audio device.
	_line_time+=dt
	var cues:Array=_lines.get(_line,[])
	if not cues.is_empty() and _line_time<cues.back()[1]:return
	var next:=_next_line
	_stop_dialogue()
	if not next.is_empty():speak(next)


func _surface() -> String:
	_steps+=1
	if defending:return "deck"
	if indoors:return "tile"
	if is_instance_valid(_player) and _player.is_inside_tree():
		var p:=_player.global_position
		# Road centrelines match the authored 64 by 72 metre street grid.
		var street:=absf(wrapf(p.x,-32.,32.))<6.1 or absf(wrapf(p.z,-36.,36.))<6.1
		if street and (_steps%3==0 or sin(p.x*.741+p.z*.562)>.69):return "splash"
	return "step"


func play(id:String,db:=0.,pitch:=1.) -> void:
	if muted or volume<.01 or voices.is_empty():return
	var world:=id not in MENU_CUES
	if world and (not playing or get_tree().paused):return
	if id=="step":id=_surface()
	if not samples.has(id):return
	var voice:=voices[_index]
	_world_voice[_index]=world
	_index=(_index+1)%voices.size()
	voice.stream=samples[id]
	voice.pitch_scale=pitch
	voice.volume_db=db-6.+linear_to_db(volume)
	voice.play()


func _bind_world() -> void:
	var scene:=get_tree().current_scene
	if not is_instance_valid(scene) or scene.get_instance_id()==_last_scene:return
	_last_scene=scene.get_instance_id()
	_player=scene.get_node_or_null("Player3D") as Node3D
	_sources.clear()
	var town:=scene.get_node_or_null("RuinsMap3D")
	if town!=null:
		var data:Variant=town.get("data")
		if data is Dictionary:
			for room:Array in data.get("rooms",[]):
				_sources[int(room[0])]=Vector2(room[1],room[2])
			var quay:Array=data.get("defence",[])
			if quay.size()==2:_sources[6]=Vector2(quay[0]-19.,quay[1]-29.)
	_next_site.clear()
	_quiet_until=2.5
	_time=0.
	_countdown=4.
	_next_drop=3.
	_steps=0
	_was_defending=false
	_stop_world()


func _stop_world() -> void:
	if _zone:_zone.stop()
	_active_site=-1
	for i in voices.size():
		if _world_voice[i]:voices[i].stop()


func _nearby(dt:float) -> void:
	_time+=dt
	if defending!=_was_defending:
		_was_defending=defending
		_zone.stop()
		_active_site=-1
		_quiet_until=_time+7.5
	if indoors:
		_next_drop-=dt
		if _next_drop<=0.:
			_next_drop=_rng.randf_range(3.2,6.7)
			play("leak",-10.,_rng.randf_range(.78,1.12))
	else:
		_next_drop=1.2
	_countdown-=dt
	if _countdown<=0:
		_countdown=_rng.randf_range(3.5,9.5)
		play("howl"+str(_rng.randi_range(0,2)),-14.,_rng.randf_range(.69,1.07))
	if not is_instance_valid(_player) or not _player.is_inside_tree():return
	var pos:=_player.global_position
	var here:=Vector2(pos.x,pos.z)
	_scan-=dt
	if _scan<=0. and _time>=_quiet_until and not _zone.playing:
		_scan=.18
		var nearest:=-1
		var best:=66. if defending else 29.
		for id:int in _sources:
			if (id==6)!=defending or _time<float(_next_site.get(id,0.)):continue
			var distance:=here.distance_to(_sources[id])
			if distance<best:
				best=distance
				nearest=id
		if nearest>=0:
			_active_site=nearest
			_zone.stream=samples[SITES[nearest]]
			_zone.pitch_scale=_rng.randf_range(.974,1.016)
			_zone.volume_db=-80.
			_zone.play()
			_next_site[nearest]=_time+(_rng.randf_range(38.,58.) if defending else _rng.randf_range(24.,39.))
			_quiet_until=_time+9.
			_countdown=maxf(_countdown,3.1)
	if not _zone.playing or _active_site<0:return
	var offset:Vector2=_sources[_active_site]-here
	var distance:=offset.length()
	var reach:=73. if defending else 40.
	var weight:=1.-smoothstep(8.,reach,distance)
	_pan.pan=clampf(offset.dot(SCREEN_RIGHT)/maxf(7.,distance),-.8,.8)
	_zone.volume_db=SITE_LEVEL[_active_site]-6.+linear_to_db(maxf(.0001,volume*weight))+_duck


func _silence() -> void:
	_volume=0.
	_silent=true
	_stop_world()
	for v in voices:v.stop()
	for v:AudioStreamPlayer in loops.values():
		v.volume_db=-80.
		v.stream_paused=true


func _process(dt:float) -> void:
	_update_dialogue(dt)
	if not _radio:return
	var speaking:=_radio.playing and not _radio.stream_paused
	var gain:=move_toward(_duck,-7. if speaking else 0.,dt*(95. if speaking else 19.))
	if gain!=_duck:
		_duck=gain
		AudioServer.set_bus_volume_db(_effects_bus,_duck)
	if muted or volume<.01:
		if not _silent:_silence()
		return
	if _silent:
		for v:AudioStreamPlayer in loops.values():v.stream_paused=false
		_silent=false
	var live:=playing and not get_tree().paused
	if live:
		_bind_world()
		_nearby(dt)
	elif _was_live:
		_stop_world()
	_was_live=live
	_volume=move_toward(_volume,volume,dt*1.8)
	var mix:=linear_to_db(maxf(.0001,_volume))
	var damp:=-23. if _scoring and score.playing else (-7. if playing and not live else _duck*.55)
	_shelter=move_toward(_shelter,1. if indoors and playing else 0.,dt*2.45)
	_roof.cutoff_hz=lerpf(10800.,1450.,_shelter)
	loops.rain.volume_db=mix+lerpf(-14.,-23.,_shelter)+damp
	loops.port.volume_db=mix+(-21. if defending else -13.)+damp-_shelter*3.
	var proximity:=0.
	if playing and is_instance_valid(_player):
		proximity=1. if defending else smoothstep(98.,148.,_player.position.z)
	loops.surf.volume_db=mix-12.+linear_to_db(maxf(proximity,.0001))+damp-_shelter*7.
	var pulse:AudioStreamPlayer=loops.pulse
	if playing and defending and not pulse.playing:pulse.play()
	var target:=mix+(-15. if playing and defending else -80.)+damp
	pulse.volume_db=move_toward(pulse.volume_db,target,dt*45.)
	if not defending and pulse.volume_db<=-78. and pulse.playing:pulse.stop()


func film(name_key:String) -> void:
	_scoring=not name_key.is_empty()
	if _scoring:_stop_dialogue()
	if not score:return
	score.stop()
	if not _scoring:return
	_stop_world()
	if not _film_audio.has(name_key):return
	score.stream=_film_audio[name_key]
	score.stream_paused=false
	score.play()

func mute_toggle() -> void:
	muted=not muted
	if not muted and volume<.01:volume=.6
	if muted:_silence()

