extends Node
## Presentation is separate from gameplay. Use real client sizes for windows.
## Fullscreen stays at the desktop refresh and aspect; resize only its 3D buffer.
const WINDOW_SIZES:=[Vector2i(960,540),Vector2i(1152,648),Vector2i(1280,720),
	Vector2i(1366,768),Vector2i(1440,810),Vector2i(1600,900),Vector2i(1920,1080),
	Vector2i(2048,1152),Vector2i(2304,1296),Vector2i(2560,1440),Vector2i(3200,1800),Vector2i(3840,2160)]
const FULL_HEIGHTS:=[540,648,720,810,900,1080,1200,1440,1600,1800,2160]
const FALLBACK:=Vector2i(1440,810)
var win:Window
var prefs:ConfigFile
var _client:=FALLBACK
var _previous:=Vector2i.ZERO
var _saved_position:=false
var _full_height:=0
var _desktop:=false
var _updating:=false
var _last_mode:=-1
var _sizes:Array[Vector2i]=[]
var _key:=Vector3i(-1,-1,-1)
var _was_maximized:=false

func install(window:Window, config:ConfigFile) -> void:
	win=window
	prefs=config
	process_mode=Node.PROCESS_MODE_ALWAYS
	_desktop=DisplayServer.get_name()!="headless"
	if not _desktop:return
	_client=win.size if win.mode==Window.MODE_WINDOWED else FALLBACK
	var saved:Variant=prefs.get_value("video","window_size",Vector2i.ZERO)
	if saved is Vector2i and saved.x>=640 and saved.y>=360:
		_client=saved
	var value:Variant=prefs.get_value("video","full_height",0)
	if value is int and value>=360 and value<=8640:_full_height=value
	var keep:=win.has_meta("temporary_preferences") or not Engine.get_write_movie_path().is_empty()
	var args:=OS.get_cmdline_args()
	if args.has("--resolution") or args.has("--windowed") or args.has("--fullscreen") or args.has("--maximized"):keep=true
	# Respect capture sizes and external launch overrides. Never resize a
	# console run or restore a fullscreen preference into the editor's embed.
	if not keep and not Engine.is_embedded_in_editor():
		if bool(prefs.get_value("video","fullscreen",false)):
			if not fullscreen():
				_previous=win.position
				_saved_position=win.size==_client
				win.mode=Window.MODE_FULLSCREEN
		elif win.mode==Window.MODE_WINDOWED:
			var size:=_fit(_client)
			if win.size!=size:_place(size,true)
	elif win.mode==Window.MODE_WINDOWED:
		_client=win.size
	elif saved==Vector2i.ZERO:
		_client=FALLBACK
	win.size_changed.connect(_resized)
	_sync()

func fullscreen() -> bool:
	return _desktop and win.mode in [Window.MODE_FULLSCREEN,Window.MODE_EXCLUSIVE_FULLSCREEN]

func _work_area() -> Rect2i:
	var area:=DisplayServer.screen_get_usable_rect(win.current_screen)
	if area.size.x<320 or area.size.y<240:
		area=Rect2i(DisplayServer.screen_get_position(win.current_screen),DisplayServer.screen_get_size(win.current_screen))
	return area

func _window_limit() -> Vector2i:
	var area:=_work_area()
	# Leave the complete title bar reachable even on a high-DPI laptop.
	var frame:=Vector2i(16,44)
	if win.mode==Window.MODE_WINDOWED:
		frame=frame.max(DisplayServer.window_get_size_with_decorations()-win.size)
	return (area.size-frame).max(Vector2i(320,200))

func _fit(request:Vector2i) -> Vector2i:
	var limit:=_window_limit()
	if request.x<=limit.x and request.y<=limit.y:return request
	for i in range(WINDOW_SIZES.size()-1,-1,-1):
		var test:Vector2i=WINDOW_SIZES[i]
		if test.x<=limit.x and test.y<=limit.y:return test
	return _aspect(limit,mini(limit.y,roundi(limit.x*9./16.)),true)

func _aspect(size:Vector2i,h:int,wide:=false) -> Vector2i:
	return Vector2i(roundi(h*(16./9. if wide else float(size.x)/maxi(1,size.y))),h)

func _place(target:Vector2i,center:=false) -> void:
	var area:=_work_area()
	var border:=win.position-DisplayServer.window_get_position_with_decorations()
	var frame:=DisplayServer.window_get_size_with_decorations()-win.size
	var middle:=win.position+win.size/2
	if center:middle=area.position+area.size/2
	var pos:=middle-target/2
	if _saved_position:pos=_previous
	_saved_position=false
	var minpos:=area.position+border
	var maxpos:=(area.end-target-frame+border).max(minpos)
	win.size=target
	win.position=pos.clamp(minpos,maxpos)
	_client=win.size

func _resized() -> void:
	if _updating or not is_inside_tree():return
	_sync()

func _sync() -> void:
	if not _desktop or win.mode==Window.MODE_MINIMIZED:return
	if win.size.x<64 or win.size.y<64:return
	var mode:=int(win.mode)
	if _last_mode!=mode:
		_last_mode=mode
		_key=Vector3i(-1,-1,-1)
	if win.mode==Window.MODE_WINDOWED:
		_client=win.size
	var scale_3d:=1.
	if fullscreen():
		var output:=selected()
		scale_3d=float(output.y)/maxi(1,win.size.y)
	elif not bool(prefs.get_value("video","high",true)):
		scale_3d=.78
	# The interface is drawn independently at the actual output resolution.
	if not is_equal_approx(win.scaling_3d_scale,scale_3d):
		win.scaling_3d_scale=scale_3d

func refresh_quality() -> void:
	if not _desktop:return
	_sync()

func choices() -> Array[Vector2i]:
	if not _desktop:return [FALLBACK]
	var full:=fullscreen()
	var limit:=win.size if full else _window_limit()
	var key:=Vector3i(limit.x,limit.y,int(full))
	if _key==key and not _sizes.is_empty():return _sizes
	_key=key
	_sizes.clear()
	if full:
		for height in FULL_HEIGHTS:
			if height>=limit.y:break
			if height>=limit.y*.25:_sizes.append(_aspect(limit,height))
		_sizes.append(limit)
	else:
		for size:Vector2i in WINDOW_SIZES:
			if size.x<=limit.x and size.y<=limit.y:_sizes.append(size)
		if _sizes.is_empty():_sizes.append(_fit(FALLBACK))
	return _sizes

func selected() -> Vector2i:
	if not _desktop:return FALLBACK
	if not fullscreen():return win.size
	var list:=choices()
	var h:=_full_height if _full_height>0 else mini(1080,_client.y)
	var best:=list[0]
	for item in list:
		if absi(item.y-h)<absi(best.y-h):best=item
	return best

func step(by:int) -> void:
	if not _desktop:return
	var previous:=selected()
	var full:=fullscreen()
	var list:=choices()
	var idx:=list.find(previous)
	if idx<0:
		idx=0
		while idx<list.size() and list[idx].x<previous.x:idx+=1
		if by>0:idx-=1
	var target:=list[posmod(idx+by,list.size())]
	_updating=true
	if full:
		_full_height=target.y
		prefs.set_value("video","full_height",_full_height)
	else:
		if win.mode!=Window.MODE_WINDOWED:win.mode=Window.MODE_WINDOWED
		_place(_fit(target))
		prefs.set_value("video","window_size",_client)
	_updating=false
	_sync()

func toggle() -> void:
	if not _desktop:return
	_updating=true
	if fullscreen():
		win.mode=Window.MODE_WINDOWED
		_place(_fit(_client),true)
		if _was_maximized:win.mode=Window.MODE_MAXIMIZED
	else:
		_was_maximized=win.mode==Window.MODE_MAXIMIZED
		if win.mode==Window.MODE_WINDOWED:
			_client=win.size
			_previous=win.position
			_saved_position=true
		if _full_height==0:_full_height=mini(1080,_client.y)
		win.mode=Window.MODE_FULLSCREEN
	prefs.set_value("video","fullscreen",fullscreen())
	prefs.set_value("video","window_size",_client)
	if _full_height>0:prefs.set_value("video","full_height",_full_height)
	_updating=false
	_sync()

