extends Control
## HUD, radio and map share the same world anchors used by physics.
const CITY_IMAGE:=preload("res://assets/tactical/Centre.jpg")
const QUAY_IMAGE:=preload("res://assets/tactical/Deck.jpg")
const CN:=preload("res://assets/fonts/HarbourSC.otf")
const NUM:=preload("res://assets/fonts/BarlowCondensed-Bold.ttf")
const TECH:=preload("res://assets/fonts/BarlowCondensed-SemiBold.ttf")
const WHITE:=Color("f4f2e6")
const MUTED:=Color("adbac0")
const SOFT:=Color("7b969e")
const INK:=Color("0a1117")
const GOLD:=Color("ffbd56")
const RED:=Color("ff6647")
const GREEN:=Color("73ead0")
const BLUE:=Color("73c9f6")
const SPEAKER_COLORS:={"指挥部":GOLD,"飞行员":BLUE,"主角":GREEN}
const PANEL:=Color(.015,.038,.051,.89)
const LINES:=Color(.63,.78,.8,.22)
const KIT_COLORS:=[Color("79e7ba"),Color("ff9d64"),Color("ffc875")]
const CARD_NAMES:={"shotgun_30s":"战术霰弹枪","gatling_30s":"转管机枪","fire_rate":"射速强化","damage":"火力增幅","max_hp":"体能强化","hp_regen":"生命自愈","move_speed":"敏捷步伐"}
const EXPLAIN:={"shotgun_30s":"扇形散射，持续 30 秒","gatling_30s":"连续扫射，持续 30 秒","fire_rate":"每层增加基础射速的 12.5%","damage":"每层增加基础子弹伤害的 10%","max_hp":"每层增加初始生命上限的 10% 并补足增量","hp_regen":"每层每秒恢复最大生命值的 1%","move_speed":"每层增加基础移速的 5%"}
var game
var hero:Player3D
var cam:Camera3D
var town:RuinsMap3D
var screen:="title"
var buttons:Array[Dictionary]=[]
var elapsed:=0.
var hit:=0.
var hurt:=0.
var fade:=0.
var choices:Array=[]
var selected:=0
var message:=""
var msg_color:=WHITE
var msg_timer:=0.
var _time_here:=0.
var _hover:=-1
var _origin:="title"
var _tex:Dictionary={}
var _gradient:=GradientTexture2D.new()
var _shade:=GradientTexture2D.new()
var _blood:=GradientTexture2D.new()
var _help:=true
var _mouse_mode:=true
var _boot:=false
var _route_hint:=true
var _radar_geometry:Array[PackedVector2Array]=[]
var _radar_near:Array[PackedVector2Array]=[]
var _radar_anchor:=Vector2.INF
var _radar_range:=-1.

func bind_game(ref:Node) -> void:
	process_mode=Node.PROCESS_MODE_ALWAYS
	game=ref
	hero=game.player
	town=game.town
	cam=game.camera
	_prepare_radar()
	for data in UpgradeData.get_all_upgrades():
		_tex[data.id]=load(data.cover)
	_gradient.gradient=Gradient.new()
	_gradient.gradient.offsets=PackedFloat32Array([0.,.29,.64,1.])
	_gradient.gradient.colors=PackedColorArray([Color(.008,.022,.032,.985),Color(.009,.023,.034,.84),Color(.012,.032,.04,.16),Color(.012,.027,.034,.08)])
	_gradient.width=1024
	_gradient.height=4
	for g in [_shade,_blood]:
		g.fill=GradientTexture2D.FILL_RADIAL
		g.fill_from=Vector2(.5,.5)
		g.fill_to=Vector2(1.,1.)
		g.gradient=Gradient.new()
		g.gradient.offsets=PackedFloat32Array([.28,.72,1.])
		g.width=768
		g.height=432
	_shade.gradient.colors=PackedColorArray([Color(0,0,0,0),Color(.003,.009,.013,.093),Color(.001,.004,.009,.67)])
	_blood.gradient.colors=PackedColorArray([Color(.38,0,0,0),Color(.48,.012,.004,.17),Color(.7,.05,.02,.84)])
	_boot=true

func open(page:String) -> void:
	screen=page
	_time_here=0
	buttons.clear()
	selected=0
	_hover=-1
	hero.release_trigger()
	Input.mouse_mode=Input.MOUSE_MODE_HIDDEN if screen in ["play","lift"] else Input.MOUSE_MODE_VISIBLE
	queue_redraw()

func offer(cards:Array) -> void:
	choices=cards
	open("upgrade")

func notice(text:String,color:=WHITE,duration:=2.5) -> void:
	message=text
	msg_color=color
	msg_timer=duration

func _process(dt:float) -> void:
	elapsed+=dt
	_time_here+=dt
	fade=maxf(0,fade-dt*1.75)
	if screen=="play":
		hit=maxf(0,hit-dt)
		hurt=maxf(0,hurt-dt)
		msg_timer=maxf(0,msg_timer-dt)
	queue_redraw()

func _input(event:InputEvent) -> void:
	if not _boot:return
	if event is InputEventMouseMotion:
		_mouse_mode=true
		return
	if event is InputEventMouseButton:
		if not event.pressed:return
		if screen=="play":
			if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
				game.zoom=clampf(game.zoom+(-.067 if event.button_index==MOUSE_BUTTON_WHEEL_UP else .067),.74,1.26)
			elif event.button_index==MOUSE_BUTTON_LEFT and _over_kit(event.position):
				get_viewport().set_input_as_handled()
				game.use_kit()
			return
		if event.button_index==MOUSE_BUTTON_RIGHT and screen=="map":
			game.set_pin(-1)
			return
		if event.button_index==MOUSE_BUTTON_LEFT:
			if screen=="upgrade" and _time_here<.24:return
			if screen=="title":
				for i in range(game.DIFFICULTY_NAMES.size()):
					if _difficulty_rect(i).has_point(event.position):
						_choose_difficulty(i)
						get_viewport().set_input_as_handled()
						return
			for b in buttons:
				if b.rect.has_point(event.position):
					var action:String=b.action
					if screen=="options" and event.position.x < b.rect.end.x-184.:
						if action=="resolution":action="smaller"
						if action=="volume":action="softer"
					_act(action)
					get_viewport().set_input_as_handled()
					return
	if not event is InputEventKey or not event.pressed or event.echo:return
	var key:int=event.keycode
	if key==KEY_F11:
		_act("fullscreen")
		get_viewport().set_input_as_handled()
		return
	if key==KEY_V:
		_act("mute")
		return
	if screen=="lift":return
	if screen=="cinema":
		if key in [KEY_ENTER,KEY_SPACE,KEY_ESCAPE]:
			game.skip_film()
			get_viewport().set_input_as_handled()
		return
	if screen=="play":
		match key:
			KEY_ESCAPE:game.pause("pause")
			KEY_M,KEY_TAB:game.pause("map")
			KEY_F:game.use_kit()
			KEY_T:_act("automatic")
			KEY_G:_route_hint=not _route_hint
			KEY_H:_help=not _help
		return
	if screen=="map":
		if key in [KEY_M,KEY_TAB,KEY_ESCAPE,KEY_ENTER]:game.pause("play")
		elif key==KEY_G:_route_hint=not _route_hint
		elif key>=KEY_1 and key<=KEY_6 and game.phase==game.Phase.HUNT:game.set_pin(key-KEY_1)
		return
	if screen=="upgrade" and key>=KEY_1 and key<=KEY_3:
		if _time_here>.18:_act("perk"+str(key-KEY_1))
		return
	if screen=="title":
		if key>=KEY_1 and key<=KEY_4:
			_choose_difficulty(key-KEY_1)
			return
		if key in [KEY_LEFT,KEY_A,KEY_RIGHT,KEY_D]:
			var step:=1 if key in [KEY_RIGHT,KEY_D] else -1
			_choose_difficulty(posmod(game.difficulty+step,game.DIFFICULTY_NAMES.size()))
			return
	if screen in ["won","lost"] and key==KEY_R:
		_act("restart")
		return
	if key==KEY_ESCAPE:
		match screen:
			"pause":game.pause("play")
			"options","controls":open(_origin)
			"won","lost":game.replay(true)
			"confirm":open("pause")
		return
	if buttons.is_empty():return
	if screen=="options" and key in [KEY_LEFT,KEY_A,KEY_RIGHT,KEY_D]:
		_mouse_mode=false
		var action:String=buttons[clampi(selected,0,buttons.size()-1)].action
		if action!="back":
			if key in [KEY_LEFT,KEY_A]:
				if action=="resolution":action="smaller"
				if action=="volume":action="softer"
			_act(action)
		get_viewport().set_input_as_handled()
		return
	if key in [KEY_DOWN,KEY_S,KEY_RIGHT,KEY_D,KEY_UP,KEY_W,KEY_LEFT,KEY_A]:
		_mouse_mode=false
		selected=posmod(selected+(1 if key in [KEY_DOWN,KEY_S,KEY_RIGHT,KEY_D] else -1),buttons.size())
		AudioDesk.play("tap",-10)
	elif key in [KEY_ENTER,KEY_SPACE] and _time_here>.19:
		_act(buttons[clampi(selected,0,buttons.size()-1)].action)

func _act(action:String) -> void:
	AudioDesk.play("tap",-8)
	if action.begins_with("perk"):
		game.upgrade(choices[int(action[-1])].id)
		return
	if action.begins_with("pin"):
		game.set_pin(int(action[-1]))
		return
	match action:
		"start":game.play_intro()
		"skip":game.skip_film()
		"resume":game.pause("play")
		"restart":game.replay()
		"title":game.replay(true)
		"exit":
			game.save_settings()
			get_tree().quit()
		"controls","options":
			_origin=screen
			open(action)
		"confirm":open("confirm")
		"cancel":open("pause")
		"back":
			game.save_settings()
			open(_origin)
		"automatic":
			hero.auto_fire=not hero.auto_fire
			game.save_settings()
			notice("自动连射已开启" if hero.auto_fire else "按住鼠标左键开火",GOLD)
		"mute":
			AudioDesk.mute_toggle()
			game.save_settings()
			notice("游戏静音" if AudioDesk.muted else "游戏声音已开启",GOLD)
		"fullscreen":
			game.display_modes.toggle()
			game.save_settings()
		"resolution","smaller":
			game.display_modes.step(-1 if action=="smaller" else 1)
			game.save_settings()
		"shake":
			game.combat_shake=not game.combat_shake
			game.save_settings()
		"volume","softer":
			AudioDesk.volume=fposmod(roundf(AudioDesk.volume*5)+(-1. if action=="softer" else 1.),6.)*.2
			AudioDesk.muted=AudioDesk.volume<.01
			game.save_settings()
		"quality":
			game.set_quality(not game._prefs.get_value("video","high",true))
			game.save_settings()

func _text(txt:String,x:float,y:float,px:int,co:=WHITE,face:Font=CN,align:=0,shadow:=false) -> void:
	var at:=Vector2(x,y)
	if align!=0:
		at.x-=face.get_string_size(txt,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x*(.5 if align==1 else 1.)
	at=at.round()
	if shadow:draw_string_outline(face,at,txt,HORIZONTAL_ALIGNMENT_LEFT,-1,px,6,Color(.002,.005,.009,.83))
	draw_string(face,at,txt,HORIZONTAL_ALIGNMENT_LEFT,-1,px,co)

func _box(x:float,y:float,w:float,h:float,color:Color) -> void:
	if w>0 and h>0:draw_rect(Rect2(x,y,w,h),color)
func _frame(r:Rect2,co:Color,th:=1.) -> void:draw_rect(r,co,false,th)
func _line(a:Vector2,b:Vector2,c:Color,th:=1.) -> void:draw_line(a,b,c,th,true)
func _icon(pos:Vector2,r:float,co:Color,kind:="gear") -> void:
	if kind=="gear":
		for i in range(8):
			var d:=Vector2.RIGHT.rotated(i*TAU/8.)
			_line(pos+d*r*.54,pos+d*r,co,r*.34)
		draw_arc(pos,r*.605,0,TAU,24,co,r*.378,true)
	elif kind=="cross":
		_box(pos.x-r,pos.y-r*.3,2*r,.6*r,co)
		_box(pos.x-.3*r,pos.y-r,.6*r,2*r,co)
	elif kind=="medbag":
		_frame(Rect2(pos.x-r*.4,pos.y-r*.88,r*.8,r*.48),co,r*.16)
		_box(pos.x-r,pos.y-r*.58,2*r,1.4*r,co)
		_icon(pos+Vector2(0,r*.12),r*.47,INK,"cross")
	elif kind=="exit":
		draw_arc(pos+Vector2(0,-.53*r),r*.22,0,TAU,24,co,.18*r,true)
		_line(pos-Vector2(.65*r,.15*r),pos+Vector2(.65*r,-.15*r),co,r*.17)
		_line(pos-Vector2(0,.4*r),pos+Vector2(0,.91*r),co,r*.18)
		draw_arc(pos,r*.85,.27,PI-.27,18,co,r*.19,true)
	else:
		for a in [-.43,0.,.43]:
			_line(pos+Vector2(a*r,.7*r),pos+Vector2(a*r,-.63*r),co,.254*r)

func _register(rect:Rect2,id:String) -> bool:
	var k:=buttons.size()
	buttons.append({"rect":rect,"action":id})
	var hot:=rect.has_point(get_local_mouse_position()) and _mouse_mode
	if hot:selected=k
	return hot or (selected==k and (not _mouse_mode or _hover<0))

func _action(text:String,x:float,y:float,w:float,id:String,tail:="",h:=58.) -> void:
	var r:=Rect2(x,y,w,h)
	var active:=_register(r,id)
	_box(x,y,w,h,GOLD if active else Color(.055,.097,.115,.83))
	if not active:_box(x,y+h-1,w,1,LINES)
	var co:=INK if active else WHITE
	_text(text,x+22,y+h*.5+8,22,co)
	if tail!="":_text(tail,x+w-21,y+h*.5+7,18,co if active else MUTED,CN,2)
	else:_text(">>",x+w-20,y+h*.5+8,23,co if active else SOFT,NUM,2)

func _draw() -> void:
	if not _boot or not is_instance_valid(game):return
	if _mouse_mode:
		_hover=-1
		for i in buttons.size():
			if buttons[i].rect.has_point(get_local_mouse_position()):_hover=i
	buttons.clear()
	if screen=="lift":
		if not game.clean_frame:_subtitle(AudioDesk.cue_at(),true)
		return
	draw_texture_rect(_shade,Rect2(Vector2.ZERO,size),false)
	match screen:
		"play":_hud()
		"cinema":_cinema()
		"title":_title()
		"map":_atlas()
		"upgrade":_cards()
		"won","lost":_result()
		_:_dialog()
	if fade>0:_box(0,0,size.x,size.y,Color(.02,.04,.055,fade))

func _cinema() -> void:
	if not is_instance_valid(game.film):return
	if game.film.black>0:_box(0.,0.,size.x,size.y,Color(0.,0.,0.,game.film.black))
	if game.film.glare>0:_box(0.,0.,size.x,size.y,Color(1.,.939,.72,game.film.glare))
	if game.clean_frame:return
	_subtitle(AudioDesk.cue_at(game.film.get_meta("track"),game.film_time),true)
	var r:=Rect2(size.x-189.,size.y-68.,157.,40.)
	var hover:=_register(r,"skip")
	_box(r.position.x,r.position.y,r.size.x,r.size.y,Color(.018,.03,.031,.76 if hover else .43))
	_text("空格   跳过  >>",r.get_center().x,r.get_center().y+6,17,GOLD if hover else Color("c2c8c8"),CN,1)

func _subtitle(cue:Array,cinematic:=false) -> void:
	if cue.is_empty():return
	var speaker:String=cue[2]
	var words:String=cue[3]
	var color:Color=SPEAKER_COLORS.get(speaker,GOLD)
	var label_px:=21 if cinematic else 18
	var px:=28 if cinematic else 23
	var label_width:=CN.get_string_size(speaker,HORIZONTAL_ALIGNMENT_LEFT,-1,label_px).x
	var width:=label_width+CN.get_string_size(words,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x+68.
	var x:=roundf((size.x-width)*.5)
	var y:=size.y-(91. if cinematic else 61.)
	var half:=31. if cinematic else 24.
	_box(x,y-half,width,half*2.,Color(.009,.026,.037,.87))
	_text(speaker,x+20.,y+label_px*.36,label_px,color)
	_box(x+label_width+33.,y-px*.42,2.,px*.84,Color(color,.63))
	_text(words,x+label_width+48.,y+px*.36,px,WHITE)

static func clock_text(seconds:float) -> String:
	var value:=ceili(maxf(seconds,0))
	return "%02d:%02d"%[value/60,value%60]


func _choose_difficulty(index:int) -> void:
	AudioDesk.play("tap",-8)
	game.set_difficulty(index)
	_mouse_mode=false
	selected=0

func _title_origin() -> Vector2:
	return Vector2(size.x*.071,size.y*.49-309.)

func _difficulty_rect(index:int) -> Rect2:
	return Rect2(_title_origin()+Vector2(95*index,240),Vector2(87,50))

func _title() -> void:
	var origin:=_title_origin()
	var x:=origin.x
	var y:=origin.y
	draw_texture_rect(_gradient,Rect2(Vector2.ZERO,size),false)
	for i in range(5):
		_line(Vector2(x+i*11,y-55),Vector2(x+9+i*11,y-77),GOLD,5.)
	_text("生 化 废 墟",x+79,y-57,22,GOLD)
	_text("雾港撤离",x-7,y+75,114,WHITE)
	_text("F O G    H A R B O R",x+3,y+126,38,MUTED,NUM)
	_box(x+275,y+112,185,2,LINES)
	_text("集齐六件零件，赶到六码头闸机",x,y+171,20,WHITE)
	_text("行动难度",x,y+222,20,GOLD)
	_text("← → 切换    /    1–4 直选",x+372,y+222,16,MUTED,CN,2)
	var level:int=game.difficulty
	for i in range(game.DIFFICULTY_NAMES.size()):
		var r:=_difficulty_rect(i)
		var hot:=_mouse_mode and r.has_point(get_local_mouse_position())
		var current:=i==level
		draw_rect(r,Color("382e20") if current else Color("13242bf0"))
		_frame(r,GOLD if current else (WHITE if hot else LINES),2. if current else 1.)
		_text(game.DIFFICULTY_NAMES[i],r.get_center().x,r.get_center().y+7,20,GOLD if current else WHITE,CN,1)
	var detail:="僵尸血量 ×%s    密度 ×%s    地图补给 %d%%"%[String.num(game.HP_MULT[level],1),String.num(game.DENSITY_MULT[level],1),roundi(game.SUPPLY_MULT[level]*100)]
	_text(detail,x,y+325,18,MUTED)
	_action("开始行动",x,y+354,372,"start","回车",68)
	_action("操作说明",x,y+432,372,"controls")
	_action("游戏设置",x,y+500,372,"options")
	_action("退出游戏",x,y+568,372,"exit")
	_text("18:00   /   搜索",x,size.y-53,16,MUTED)
	_text("06:00   /   坚守",x+182,size.y-53,16,MUTED)
	_text("06",size.x-69,size.y-74,88,Color(1,1,1,.69),NUM,2)
	_text("S O U T H   Q U A Y",size.x-70,size.y-46,19,WHITE,TECH,2)
	_box(size.x-57,size.y-127,4,82,GOLD)

func _dialog() -> void:
	_box(0,0,size.x,size.y,Color(.004,.017,.025,.67))
	var w:=668. if screen=="options" else (584. if screen!="controls" else 728.)
	var h:float={"controls":626.,"options":748.,"pause":565.,"confirm":347.}.get(screen,560.)
	var x:=size.x*.5-w*.5
	var y:=size.y*.5-h*.5
	_box(x,y,w,h,Color("0b151cfb"))
	_box(x,y,w,4,GOLD)
	_frame(Rect2(x,y,w,h),LINES)
	var headline:String={"controls":"操作说明","options":"游戏设置","pause":"行动暂停","confirm":"放弃这次行动？"}[screen]
	x+=39
	w-=78
	_text(headline,x,y+78,39)
	match screen:
		"pause":
			_text(game.DIFFICULTY_NAMES[game.difficulty]+"难度",x+w,y+78,20,GOLD,CN,2)
			_text("%s   /   %d 件零件   /   %d 击杀"%[clock_text(game.time_left),game.found,game.kills],x,y+123,20,MUTED)
			_action("继续游戏",x,y+165,w,"resume","Esc")
			_action("操作说明",x,y+234,w,"controls")
			_action("游戏设置",x,y+303,w,"options")
			_action("放弃本局",x,y+372,w,"confirm")
			_text("火力 +%d%%    射速 +%.1f%%    移速 +%d%%    自愈 %d%% / 秒"%[roundi(hero.damage_bonus*100),hero.fire_rate_bonus*100,roundi(hero.move_speed_bonus*100),roundi(hero.hp_regen_rate*100)],x,y+506,17,MUTED)
		"confirm":
			_text("本局进度会丢失。",x,y+124,21,MUTED)
			_action("继续本局",x,y+169,w,"cancel")
			_action("返回标题",x,y+239,w,"title")
		"options":
			_options(x,y,w)
		"controls":
			var rows:=[["W A S D   /   方向键","按屏幕方向移动"],["鼠标   /   T","瞄准，切换自动连射或按住左键"],["Shift   /   滚轮","冲刺时停止射击，滚轮调远近"],["M   /   Tab","暂停并展开地图，点击零件选择目标"],["G   /   H","切换地面路线或按键提示"],["F   /   点击急救包","受伤后治疗，靠近补给自动拾取"],["1   2   3","升级三选一，也可用鼠标点击"],["Esc   /   V   /   F11","暂停游戏、静音、切换全屏"]]
			var hint:="红桶会连爆，黄箱有补给。"
			if game.SUPPLY_MULT[game.difficulty]==0.:
				rows[5]=["靠近道具","自动拾取零件和经验碎片"]
				hint="红桶会连爆，噩梦难度没有补给。"
			for i in rows.size():
				_box(x,y+105+i*45,w,1,LINES)
				_text(rows[i][0],x,y+136+i*45,19,GOLD)
				_text(rows[i][1],x+w,y+136+i*45,19,WHITE,CN,2)
			_text(hint+"第三件零件由断链者看守。",x,y+501,19,GREEN)
			_action("返回",x,y+534,w,"back","Esc")

func _setting_row(x:float,y:float,w:float,label:String,id:String,value:String) -> void:
	var rect:=Rect2(x,y,w,55.)
	var active:=_register(rect,id)
	var fg:=INK if active else WHITE
	_box(x,y,w,55.,GOLD if active else Color("14242e"))
	_text(label,x+20,y+35,21,fg)
	var cc:=x+w-184.
	_text(value,cc,y+35,20,fg if active else GREEN,CN,1)
	for direction in [-1,1]:
		var mid:=Vector2(cc+direction*148.,y+27.5)
		var inside:bool=_mouse_mode and rect.has_point(get_local_mouse_position()) and (get_local_mouse_position().x-cc)*direction>0.
		if inside:_box(mid.x-21.,y+7.,42.,41.,Color(0.,0.,0.,.135))
		var c:=fg if active else SOFT
		var d:=Vector2(3.3*direction,.0)
		_line(mid-d-Vector2(0,7),mid+d,c,2.2)
		_line(mid+d,mid-d+Vector2(0,7),c,2.2)

func _options(x:float,y:float,w:float) -> void:
	var full:bool=game.display_modes.fullscreen()
	var output:Vector2i=game.display_modes.selected()
	var label:="%d × %d"%[output.x,output.y]
	if full and output==get_window().size:label+="  原生"
	_text("F11  切换全屏",x+w,y+74,17,MUTED,CN,2)
	_text("显示",x,y+122,17,GOLD)
	_box(x+56,y+115,w-56,1,LINES)
	_setting_row(x,y+140,w,"显示模式","fullscreen","全屏" if full else "窗口")
	_setting_row(x,y+203,w,"3D 分辨率" if full else "窗口分辨率","resolution",label)
	_setting_row(x,y+266,w,"画面质量","quality","精细" if game._prefs.get_value("video","high",true) else "流畅")
	_setting_row(x,y+329,w,"战斗镜头震动","shake","开启" if game.combat_shake else "关闭")
	_text("操作与声音",x,y+425,17,GOLD)
	_box(x+108,y+418,w-108,1,LINES)
	_setting_row(x,y+443,w,"射击方式","automatic","自动连射" if hero.auto_fire else "按住左键")
	_setting_row(x,y+506,w,"游戏声音","mute","关闭" if AudioDesk.muted else "开启")
	_setting_row(x,y+569,w,"音量","volume","%d%%"%roundi(AudioDesk.volume*100))
	_action("返回",x,y+654,w,"back","Esc")

func _cards() -> void:
	_box(0,0,size.x,size.y,Color(.003,.014,.02,.84))
	var y:=size.y*.5-335.
	var cx:=size.x*.5
	_text("L E V E L    %02d"%game.level,cx,y+23,25,GOLD,TECH,1)
	_text("选择一项强化",cx,y+84,43,WHITE,CN,1)
	for i in 3:
		var data:Dictionary=choices[i]
		var x:=cx-551.+i*378.
		var id:String=data.id
		var color:Color=data.accent
		var hot:=_register(Rect2(x,y+126,346,456),"perk"+str(i))
		var v:=y+132.-(7. if hot else 0.)
		_box(x,v,346,455,Color("101c22"))
		draw_texture_rect(_tex[id],Rect2(x+2,v+2,342,284),false)
		_box(x,v+284,346,3,color)
		_frame(Rect2(x,v,346,455),GOLD if hot else LINES,3 if hot else 1)
		_box(x+17,v+17,42,42,GOLD if hot else INK)
		_text(str(i+1),x+38,v+49,31,INK if hot else WHITE,NUM,1)
		_text("限时武器" if id.ends_with("30s") else "本局强化",x+22,v+323,17,color)
		_text(CARD_NAMES[id],x+22,v+371,32,WHITE)
		_text(EXPLAIN[id],x+22,v+416,16 if id=="max_hp" else 19,MUTED)
	_text("按数字键 1 / 2 / 3 或点击选择     ·     倒计时已暂停",cx,y+648,19,MUTED,CN,1)

func _result() -> void:
	var x:=size.x*.5
	var y:=size.y*.5
	var win:=screen=="won"
	var tint:=GREEN if win else RED
	if win:
		draw_texture_rect(_gradient,Rect2(Vector2.ZERO,size),false)
		var left:=size.x*.076
		var record:Dictionary=game.scorecard()
		var shown:=roundi(float(record.total)*(1.-pow(1.-minf(1.,_time_here/.93),3.)))
		_text("K I T E   7 1     /     S O U T H   Q U A Y",left,y-284,22,tint,TECH)
		_text("撤离成功",left-4,y-185,78,WHITE)
		_text("本轮得分",left,y-114,24,GOLD)
		_text("%d"%shown,left+474,y-103,70,GOLD,NUM,2)
		_box(left,y-83,474,1,LINES)
		for i in range(5):
			var py:=y-49+32*i
			_text(record.labels[i],left,py,19,WHITE)
			_text("+%d"%record.points[i],left+474,py,23,tint,TECH,2)
		_box(left,y+100,474,1,LINES)
		_text("行动时间   %s          等级   %02d"%( [clock_text(game.elapsed),game.level] ),left,y+143,19,MUTED)
		_text(game.DIFFICULTY_NAMES[game.difficulty]+"难度",left+474,y+143,19,GOLD,CN,2)
		_action("重新行动",left,y+183,230,"restart","R")
		_action("返回标题",left+244,y+183,230,"title","Esc")
		return
	_box(0,0,size.x,size.y,Color(.043,.019,.025,.609) if game.timed_out else Color(.003,.012,.02,.79))
	_text("S I G N A L   L O S T",x,y-234,34,tint,TECH,1)
	_text("任务失败" if game.timed_out else "行动失败",x,y-121,86,WHITE,CN,1)
	_text("%s难度     ·     %s     ·     本轮得分  %d"%[game.DIFFICULTY_NAMES[game.difficulty],game.failure,game.scorecard().total],x,y-62,22,MUTED,CN,1)
	_box(x-404,y-16,808,1,LINES)
	_box(x-404,y+119,808,1,LINES)
	var text:=[["生存时间",clock_text(game.elapsed)],["击杀",str(game.kills)],["零件","%d / 6"%game.found],["等级",str(game.level)]]
	for i in text.size():
		_text(text[i][0],x+(i-1.5)*207,y+28,19,MUTED,CN,1)
		_text(text[i][1],x+(i-1.5)*207,y+91,48,WHITE,NUM,1)
	_action("重新行动",x-298,y+180,282,"restart","R")
	_action("返回标题",x+16,y+180,282,"title","Esc")


func _bar(x:float,y:float,w:float,h:float,f:float,c:Color,seg:=1) -> void:
	_box(x,y,w,h,Color(.25,.34,.35,.45))
	_box(x,y,w*clampf(f,0.,1.),h,c)
	for i in range(1,seg):_box(x+i*w/seg,y,2,h,INK)

func _kit_rect() -> Rect2:
	return Rect2(251,size.y-108,192,78)

func _over_kit(point:Vector2) -> bool:
	return game.SUPPLY_MULT[game.difficulty]>0. and _kit_rect().has_point(point)

func _loadout() -> void:
	var y:=size.y-108.
	var timed:=hero.temp_weapon!=""
	var accent:Color=KIT_COLORS[1 if hero.temp_weapon=="shotgun" else 2] if timed else GOLD
	_box(29,y,214,78,PANEL)
	_box(29,y,4,78,accent if timed else GREEN)
	_icon(Vector2(55,y+39),14,accent,"ammo")
	_text(hero.get_active_weapon_name(),77,y+36,22)
	var mode:="冲刺中，已停火" if hero.is_sprinting else ("自动连射" if hero.auto_fire else "按住左键射击")
	_text(mode,77,y+62,16,MUTED)
	if timed:
		_text("%.1f 秒"%hero.temp_weapon_timer,231,y+35,16,accent,CN,2)
		_bar(33,y+75,210,3,hero.temp_weapon_timer/Player3D.TEMP_WEAPON_DURATION,accent)
	var slot:=_kit_rect()
	var x:=slot.position.x
	if game.SUPPLY_MULT[game.difficulty]==0.:
		_box(x,y,116,78,PANEL)
		_text("噩梦",x+58,y+35,21,GOLD,CN,1)
		_text("无补给",x+58,y+61,16,MUTED,CN,1)
		return
	var ready:=hero.can_heal()
	var empty:=hero.kit_count==0
	var tint:=GREEN if ready else MUTED
	var hint:="治疗 +%d%%"%roundi(Player3D.KIT_RECOVERY*100.) if ready else ("已用完" if empty else "生命已满")
	draw_rect(slot,PANEL)
	_box(x,y,4,78,GREEN if ready else SOFT)
	_icon(Vector2(x+30,y+39),16,SOFT if empty else GREEN,"medbag")
	_text("急救包",x+57,y+36,22,MUTED if empty else WHITE)
	_text("%d / %d"%[hero.kit_count,Player3D.KIT_CAPACITY],slot.end.x-14,y+36,25,SOFT if empty else GREEN,NUM,2)
	var key:=Rect2(x+57,y+44,24,22)
	if ready:draw_rect(key,GREEN)
	else:_frame(key,SOFT,1.4)
	_text("F",key.get_center().x,y+62,20,INK if ready else MUTED,NUM,1)
	_text(hint,x+90,y+61,16,tint)

func _hud() -> void:
	var cx:=size.x*.5
	var cy:=size.y*.5
	var h:=size.y
	var w:=size.x
	var hold:bool=game.phase==game.Phase.HOLD
	var ready:bool=game.found==6
	var critical:=maxf(hurt*2.,(.32+.22*sin(elapsed*6.)) if hero.hp<hero.max_hp*.28 else 0.)
	if critical>0:draw_texture_rect(_blood,Rect2(Vector2.ZERO,size),false,Color(1.,1.,1.,critical))
	_field_markers()
	_boss_meter()
	if game.elapsed<2.54 and game.phase==game.Phase.HUNT:
		var f:float=game.elapsed
		var opacity:=smoothstep(0.,.21,f)*(1.-smoothstep(2.02,2.54,f))
		var ink:=Color("fa5538",opacity)
		draw_set_transform_matrix(Transform2D(Vector2(1.,-.027),Vector2(-.162,1.),Vector2(cx,166.)))
		var word:="封锁之夜"
		var origin:=Vector2(-CN.get_string_size(word,HORIZONTAL_ALIGNMENT_LEFT,-1,36).x*.5,8.)
		draw_string_outline(CN,origin,word,HORIZONTAL_ALIGNMENT_LEFT,-1,36,6,Color(.002,.005,.009,.78*opacity))
		draw_string(CN,origin,word,HORIZONTAL_ALIGNMENT_LEFT,-1,36,ink)
		_line(Vector2(-79.,26.),Vector2(79.,22.),ink,2.1)
		draw_set_transform_matrix(Transform2D.IDENTITY)
	# health, stamina and experience
	_box(29,26,331,108,PANEL)
	_box(29,26,4,108,GOLD if hero.hp>hero.max_hp*.28 else RED)
	_icon(Vector2(60,54),10,RED,"cross")
	_text("%d"%mini(ceili(hero.hp),roundi(hero.max_hp)),81,65,33,WHITE,NUM)
	_text("/ %d"%roundi(hero.max_hp),143,63,20,MUTED,TECH)
	_text("LV. %02d"%game.level,338,62,24,GREEN,NUM,2)
	_bar(51,75,286,12,hero.hp/hero.max_hp,RED,10)
	_bar(51,94,286,6,hero.stamina/hero.max_stamina,GOLD,5)
	_bar(51,109,286,5,float(game.xp)/game.xp_needed,GREEN)
	_text("击杀   %03d"%game.kills,39,164,19,WHITE,CN,0,true)
	_text("经验  %d / %d"%[game.xp,game.xp_needed],169,164,17,MUTED,CN,0,true)
	# two independent clocks
	var accent:=GREEN if ready else GOLD
	if game.time_left<=60:accent=RED
	_box(cx-125,18,250,91,PANEL)
	_box(cx-125,18,250,3,accent)
	_text(clock_text(game.time_left),cx,77,55,accent if game.time_left<=60 else WHITE,NUM,1)
	_text(("停机坪   ·   第 %d / 6 波"%game.wave) if hold else ("前往六码头闸机" if ready else "港口封锁倒计时"),cx,100,16,accent,CN,1)
	_box(w-332,26,302,95,PANEL)
	_icon(Vector2(w-298,57),15,accent)
	_text(("零件已解锁" if game.guardian_slain else "击杀断链者") if game.guarded_gear>=0 else "发电机零件",w-270,64,20)
	_text("%d / 6"%game.found,w-52,68,31,accent,NUM,2)
	for i in range(6):_box(w-310+i*44,87,38,9,accent if game.gears[i].got else Color("405059"))
	_text("六码头港务大楼  /  楼顶" if hold else town.NAMES[town.district(hero.position)],w-39,150,19,WHITE,CN,2,true)
	_loadout()
	var cue:=AudioDesk.cue_at()
	_subtitle(cue)
	if _help:
		_text("Shift  冲刺    T  射击方式    M  地图    Esc  暂停",cx,h-44 if cue.is_empty() else h-16,16,Color("cfdbdc"),CN,1,true)
	if msg_timer>0:
		var len_msg:=CN.get_string_size(message,HORIZONTAL_ALIGNMENT_LEFT,-1,21).x
		var y:=h-114+maxf(0,.22-msg_timer)*36
		_box(cx-len_msg*.5-24,y-36,len_msg+48,52,PANEL)
		_box(cx-len_msg*.5-24,y-36,4,52,msg_color)
		_text(message,cx,y,21,msg_color,CN,1)
	_radar(Vector2(w-149,h-159),107.,hold)
	# Fixed-size reticle. Recoil and confirmed hits are separate signals.
	var pointer:=hero.sight if hero.sight.is_finite() else get_local_mouse_position()
	if _over_kit(pointer):
		_frame(_kit_rect(),GREEN if hero.can_heal() else SOFT,1.6)
		draw_circle(pointer,4.,INK)
		draw_circle(pointer,2.6,WHITE)
		return
	for i in range(4):
		var d:=Vector2.RIGHT.rotated(i*PI/2)
		_line(pointer+d*6,pointer+d*17,INK,4.2)
		_line(pointer+d*6,pointer+d*17,WHITE,2.3)
		if hit>0:
			d=d.rotated(PI*.25)
			_line(pointer+d*5,pointer+d*12,RED,2.3)
	draw_circle(pointer,1.8,GOLD)

func _boss_meter() -> void:
	var foe=game.boss
	if not is_instance_valid(foe) or foe.hp<=0 or foe.is_queued_for_deletion():return
	var p:=Vector2(size.x*.5,125.)
	var length:=minf(size.x*.32,446.)
	var left:=p.x-length*.5
	_box(left-10,p.y-7,length+20,51,Color(.062,.028,.026,.86))
	var live:Color=Color("ff3920") if foe.rage else Color("ff7142")
	_text(foe.title,left,p.y+17,19,WHITE,CN)
	_bar(left,p.y+26,length,9,foe.hp/foe.max_hp,live,12)
	var at_world:Vector3=game.rendered_position(foe)
	var delta:Vector3=at_world-game.rendered_position(hero)
	var call:String="逼近"
	if foe.roar>0.:call="出现"
	elif foe.assault!="":call=foe.assault
	elif foe.rage:call="狂暴"
	_text("%s    %d m"%[call,roundi(delta.length())],left+length,p.y+17,17,live,CN,2)
	var at:Vector2=cam.unproject_position(at_world+Vector3.UP*3.73)
	if not cam.is_position_behind(at_world) and Rect2(42,175,size.x-84,size.y-254).has_point(at):
		if foe.assault!="":
			_text(foe.assault,at.x,at.y+1,17,Color("ffaf73"),CN,1,true)
		else:
			draw_colored_polygon(PackedVector2Array([at+Vector2(-6,-8),at+Vector2(6,-8),at]),live)
	else:
		var anchor:=size*.5
		var off:Vector2=at-anchor
		if cam.is_position_behind(at_world):off=-off
		var t:=off.normalized()
		var limit:=minf((anchor.x-61.)/maxf(.001,absf(t.x)),(anchor.y-102.)/maxf(.001,absf(t.y)))
		var tip:=anchor+t*limit
		if tip.y<180 and absf(tip.x-p.x)<length*.56:tip.y=192
		draw_colored_polygon(PackedVector2Array([tip+t*8.,tip-t*8.+t.orthogonal()*7.,tip-t*8.-t.orthogonal()*7.]),live)
		draw_arc(tip,14.5,0.,TAU,19,live,1.8,true)

func _supply_markers(pos:Vector3) -> void:
	# Show only one caption, keeping the other drops as small symbols.
	var nearest:=7.*7.
	var at:=Vector2.ZERO
	var label:=""
	var ink:=GOLD
	var bounds:=Rect2(12,12,size.x-24,size.y-24)
	for pack in game.supplies:
		if pack.used:continue
		var d2:=pos.distance_squared_to(pack.pos)
		if d2>332. or cam.is_position_behind(pack.pos):continue
		# A full bag can leave a pickup underfoot. Lift its marker above the player.
		var lift:=1.-smoothstep(0.,4.,d2)
		var p:=cam.unproject_position(pack.pos+Vector3.UP*(1.5+lift))
		if not bounds.has_point(p):continue
		draw_circle(p,13,PANEL)
		_icon(p,7.,KIT_COLORS[pack.kind],"cross" if pack.kind==0 else "ammo")
		if d2<nearest:
			nearest=d2
			at=p
			var full:bool=pack.kind==0 and hero.kit_count>=Player3D.KIT_CAPACITY
			label=game.PICKUP_NAMES[pack.kind]+(" · 已满" if full else "")
			ink=MUTED if full else KIT_COLORS[pack.kind]
	for cache in game.caches:
		if cache.payload<0 or cache.spent or cache.fuse>=0.:continue
		var d2:=pos.distance_squared_to(cache.position)
		if d2>=nearest or cam.is_position_behind(cache.position):continue
		var p:=cam.unproject_position(cache.position+Vector3.UP*1.6)
		if not bounds.has_point(p):continue
		nearest=d2
		at=p
		label="射击开箱"
		ink=GOLD
	if label.is_empty():return
	var half:=CN.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,17).x*.5+11.
	var x:=clampf(at.x,half+3.,size.x-half-3.)
	_box(x-half,at.y-47,half*2.,30,PANEL)
	_text(label,x,at.y-26,17,ink,CN,1)
	_line(at+Vector2(-4,-17),at+Vector2(0,-13),ink,2.)
	_line(at+Vector2(4,-17),at+Vector2(0,-13),ink,2.)

func _field_markers() -> void:
	var pos:Vector3=game.rendered_position(hero)
	for infected:Zombie3D in game.zombies.get_children():
		if infected.zombie_type!="brute" or infected.hp<=0:continue
		if pos.distance_squared_to(infected.position)>220.:continue
		var at_world:Vector3=game.rendered_position(infected)
		var head:=cam.unproject_position(at_world+Vector3.UP*3.09)
		_box(head.x-32,head.y-4,64,8,INK)
		_bar(head.x-30,head.y-2,60,4,infected.hp/infected.max_hp,RED)
		if infected.telegraph>0:
			var start:=at_world+Vector3.UP*.18
			var end:=start+infected.rush_dir*Zombie3D.RUSH_SPEED*Zombie3D.RUSH_DURATION
			var half:=infected.rush_dir.cross(Vector3.UP)*Zombie3D.RUSH_HALF_WIDTH
			var polygon:=PackedVector2Array()
			for v in [start-half,start+half,end+half,end-half]:
				polygon.append(cam.unproject_position(v))
			draw_colored_polygon(polygon,Color(.92,.125,.063,.24))
			_line(cam.unproject_position(start),cam.unproject_position(end),Color(.99,.29,.13,.91),2.)
			_text("突进",head.x,head.y-12,16,RED,CN,1,true)
	var p0:=cam.unproject_position(pos+Vector3.UP*.11)
	_supply_markers(pos)
	var marked_target:=false
	for gear in game.gears:
		if gear.got or pos.distance_squared_to(gear.pos)>1450.:continue
		if cam.is_position_behind(gear.pos):continue
		var p:=cam.unproject_position(gear.pos+Vector3.UP*2.36)
		if not Rect2(0,0,size.x,size.y).has_point(p):continue
		if gear.id==game.target_id and Rect2(63,131,size.x-126,size.y-224).has_point(p):marked_target=true
		draw_circle(p,21,PANEL)
		var locked:bool=game.guarded_gear>=0 and (not game.guardian_slain or gear.id!=game.guarded_gear)
		var ink:=RED if locked else GOLD
		draw_arc(p,21,0,TAU,30,ink,1.8,true)
		if locked:
			draw_arc(p+Vector2(0,-3),7.,PI,TAU,16,ink,3.1,true)
			_box(p.x-10,p.y-4,20,14,ink)
			draw_circle(p+Vector2(0,2),2.5,INK)
		else:_icon(p,13.,ink)
		_line(p+Vector2(0,21),p+Vector2(0,34),ink,2.)
	if game.phase==game.Phase.HOLD:return
	var target:Vector3=game.destination
	var goal:=cam.unproject_position(target+Vector3.UP*2.) if not cam.is_position_behind(target) else Vector2.INF
	var ready:bool=game.found==6
	var tint:=GREEN if ready else GOLD
	var distance:=int(pos.distance_to(target))
	var path:PackedVector2Array=game.route
	if _route_hint and path.size()>=2 and distance>4:
		for i in range(1,mini(path.size()-1,12)):
			var p:=cam.unproject_position(town.place(path[i])+Vector3.UP*.12)
			if p.distance_to(p0)<46:continue
			if p.y<119 or p.y>size.y-142:continue
			var f:=.4+.35*cos(i*.92-elapsed*4.)
			draw_circle(p,2.4+1.55*f,Color(tint,f))
			if i==4 or i==9:
				var d:=(cam.unproject_position(town.place(path[i+1])+Vector3.UP*.12)-p).normalized()
				_line(p-d*9+d.orthogonal()*6,p,tint,2.)
				_line(p-d*9-d.orthogonal()*6,p,tint,2.)
	if not ready and marked_target:return
	var dflat:=town.flat(target-pos)
	var direction:=Vector2(dflat.dot(town.flat(cam.global_basis.x)),dflat.dot(town.flat(cam.global_basis.z).normalized())*.73).normalized()
	var xy:=size*.5+direction*minf((size.x*.5-263.)/maxf(absf(direction.x),.01),(size.y*.5-192.)/maxf(absf(direction.y),.01))
	if direction.y>.25 and msg_timer>0:xy.y=minf(xy.y,size.y-224.)
	if ready and distance<8 and goal.is_finite():xy=goal
	draw_circle(xy,21,PANEL)
	_icon(xy,13,tint,"exit" if ready else "gear")
	draw_colored_polygon(PackedVector2Array([xy+direction*37,xy+direction*23+direction.orthogonal()*7,xy+direction*23-direction.orthogonal()*7]),tint)
	var txt:=("闸机  " if ready else "")+"%d m"%distance
	_text(txt,xy.x,xy.y+(52 if direction.y>.6 else 42),18,tint,CN,1,true)

# Authoring data is static. Cache local corners once, then only project
# buildings in the player's immediate neighbourhood on a HUD refresh.
func _prepare_radar() -> void:
	_radar_geometry.clear()
	for entry:Array in town.data.barriers:
		var shape:=PackedVector2Array([Vector2(entry[0],entry[1])])
		var half:=Vector2(entry[2],entry[3])*.5
		for sign_xy in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
			shape.append((half*Vector2(sign_xy)).rotated(-entry[4]))
		_radar_geometry.append(shape)

func _radar(at:Vector2,r:float,hold:bool) -> void:
	draw_circle(at,r+5,PANEL)
	var mx:=town.flat(cam.global_basis.x)
	var my:=town.flat(cam.global_basis.z).normalized()
	var m:=Transform2D(Vector2(mx.x,my.x),Vector2(mx.y,my.y),Vector2.ZERO)
	var scale_map:=3.03 if hold else 1.96
	var base:=town.flat(game.rendered_position(hero))
	for i in [1,2,3]:
		draw_arc(at,r*i/3.,0,TAU,64,LINES,1,true)
	for t in [Vector2.RIGHT,Vector2.DOWN]:
		_line(at-t*r,at+t*r,LINES)
	var region:=town.DECK if hold else town.BOUNDS
	var radius:=r/scale_map
	if _radar_range!=radius or _radar_anchor.distance_squared_to(base)>144.:
		_radar_range=radius
		_radar_anchor=base
		_radar_near.clear()
		var margin_sq:=(radius+12.1)*(radius+12.1)
		for shape in _radar_geometry:
			if (shape[0].y>170.)==hold and shape[0].distance_squared_to(base)<margin_sq:
				_radar_near.append(shape)
	for shape in _radar_near:
		var center:=m*(shape[0]-base)*scale_map
		if center.length_squared()>r*r:continue
		var poly:=PackedVector2Array()
		for i in range(1,5):
			var vertex:Vector2=center+m*shape[i]*scale_map
			poly.append(at+vertex.limit_length(r))
		if absf((poly[2]-poly[0]).cross(poly[3]-poly[1]))>1:
			draw_colored_polygon(poly,Color(.34,.46,.5,.52),PackedVector2Array(),null)
	draw_arc(at,r,0,TAU,80,Color("859b9d"),1.6,true)
	var north:=at+m*Vector2.UP*(r-11)
	_text("N",north.x,north.y+6,16,WHITE,NUM,1,true)
	for pack in game.supplies:
		if pack.used or not region.has_point(town.flat(pack.pos)):continue
		var off:=m*(town.flat(pack.pos)-base)*scale_map
		if off.length()<r-5:_icon(at+off,3.8,KIT_COLORS[pack.kind],"cross" if pack.kind==0 else "ammo")
	for z in game.zombies.get_children():
		if z.hp<=0:continue
		var off:=m*(town.flat(game.rendered_position(z))-base)*scale_map
		if z.zombie_type=="colossus" and z.hp>0:
			var bo:=at+off.limit_length(r-8)
			draw_circle(bo,6.,RED)
			draw_arc(bo,8.6,0.,TAU,18,WHITE,1.3,true)
		elif off.length()<r-4:draw_circle(at+off,3.95 if z.zombie_type=="brute" else 2.42,RED)
	if not hold:
		var off:Vector2=m*(town.flat(game.destination)-base)*scale_map
		var p:=at+off.limit_length(r-8.)
		draw_circle(p,6,GOLD if game.found<6 else GREEN)
		draw_arc(p,9.,0,TAU,20,INK,2.,true)
	var aim:=m*town.flat(hero.aim)
	_line(at,at+aim*14,WHITE,2.5)
	draw_circle(at,5,WHITE)
	_text("M   战术地图",at.x,at.y+r+30,16,WHITE,CN,1,true)


func _atlas() -> void:
	_box(0,0,size.x,size.y,Color(.005,.017,.026,.945))
	var hold:bool=game.phase==game.Phase.HOLD
	var cx:=size.x*.5-160
	var cy:=size.y*.5+8
	var met:=2.29 if not hold else 13.87
	var wm:=town.BOUNDS if not hold else town.DECK
	var r:=Rect2(Vector2(cx,cy)-wm.size*met*.5,wm.size*met)
	var origin:=r.position-wm.position*met
	var x:=cx+498.
	_box(r.position.x,r.position.y,r.size.x,r.size.y,Color("13242b"))
	if not hold:
		for i in 6:
			var dx:=i%3
			var dy:=i/3
			var shift:=Vector2((dx-1)*128,dy*144-72)
			var mid:=origin+shift*met
			var tint:=GREEN if game.gears[i].got else (GOLD if game.target_id==i else MUTED)
			_box(mid.x-60*met,mid.y-67*met,120*met,134*met,Color(tint,.072))
		for j in range(-3,4):
			var a:=origin+Vector2(j*64,0)*met
			_line(a-Vector2(0,151*met),a+Vector2(0,151*met),Color("31474c"),10.4*met)
		for j in range(-2,3):
			var a:=origin+Vector2(0,j*72)*met
			_line(a-Vector2(199*met,0),a+Vector2(199*met,0),Color("31474c"),10.4*met)
	for obs in town.data.barriers:
		var loc:=Vector2(obs[0],obs[1])
		if not wm.has_point(loc):continue
		var half:=Vector2(obs[2],obs[3])*.5
		var shape:=PackedVector2Array()
		for d in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
			shape.append(origin+(loc+(d*half).rotated(-obs[4]))*met)
		draw_colored_polygon(shape,Color("081016") if maxf(half.x,half.y)>3. else Color("52646a"))
	# Both captures are aligned to the world coordinates above. Keep structure and
	# pickups as live vector overlays for contrast at any display scale.
	draw_texture_rect(QUAY_IMAGE if hold else CITY_IMAGE,r,false,Color(.77,.914,.98,.63 if hold else .56))
	if not hold:
		for i in 6:
			var shift:=Vector2((i%3-1)*128,int(i/3)*144-72)
			var bounds:=Rect2(origin+(shift-Vector2(64,72))*met,Vector2(128,144)*met)
			var color:=GREEN if game.gears[i].got else (GOLD if game.target_id==i else MUTED)
			if game.target_id==i or game.gears[i].got:
				_frame(bounds.grow(-1.5),Color(color,.45 if game.target_id==i else .16),1.55)
			else:_frame(bounds,Color(color,.14),1.0)
	_frame(r,Color("476069"),1.5)
	for pack in game.supplies:
		if pack.used:continue
		var pt:=town.flat(pack.pos)
		if wm.has_point(pt):
			_icon(origin+pt*met,6.5 if hold else 4.7,KIT_COLORS[pack.kind],"cross" if pack.kind==0 else "ammo")
	if not hold:
		for room in town.data.rooms:
			var p:=origin+Vector2(room[1],room[2])*met
			_frame(Rect2(p-Vector2(27,19),Vector2(54,38)),Color("93b8bf"),1.15)
		if game.route.size()>1:
			var points:=PackedVector2Array()
			for p in game.route:points.append(origin+p*met)
			draw_polyline(points,Color(INK,.92),5.6,true)
			draw_polyline(points,GREEN if game.found>=6 else GOLD,2.8,true)
		for gear in game.gears:
			if gear.got:continue
			var p:=origin+town.flat(gear.pos)*met
			_register(Rect2(p-Vector2.ONE*22,Vector2.ONE*44),"pin%d"%gear.id)
			draw_circle(p,14,INK)
			_icon(p,10,RED if game.guarded_gear==gear.id and not game.guardian_slain else GOLD)
			if game.target_id==gear.id:draw_arc(p,20.+sin(elapsed*4)*2.,0,TAU,34,GOLD,2.,true)
			_text(str(gear.id+1),p.x+19,p.y-10,20,WHITE,NUM,0,true)
		var exit:=origin+town.flat(game.exit_at)*met
		draw_circle(exit,17,INK)
		var on:bool=game.found==6
		_icon(exit,13,GREEN if on else MUTED,"exit")
		_text("闸机" if on else "未开启",exit.x+20,exit.y+6,16,GREEN if on else MUTED,CN,0,true)
	else:
		for z in game.zombies.get_children():
			if z.hp>0:draw_circle(origin+town.flat(z.position)*met,5,RED)
	if is_instance_valid(game.boss) and game.boss.hp>0:
		var menace:=origin+town.flat(game.boss.position)*met
		draw_circle(menace,7.,RED)
		draw_arc(menace,11.,0,TAU,24,WHITE,1.6,true)
		_text("断链者",menace.x,menace.y-20.,16,RED,CN,1,true)
	var me:=origin+town.flat(hero.position)*met
	draw_circle(me,8,INK)
	draw_circle(me,5,WHITE)
	var aim:=town.flat(hero.aim)
	_line(me+aim*7,me+aim*16,WHITE,3.5)
	_text("雾港城区" if not hold else "六码头港务大楼 · 楼顶停机坪",r.position.x,r.position.y-25,33)
	_text("北 ↑",r.end.x,r.position.y-27,19,MUTED,CN,2)
	_text("行动暂停",x,cy-294,31)
	_text(clock_text(game.time_left),x,cy-217,64,GOLD,NUM)
	if not hold:
		_text("已回收   %d / 6"%game.found,x,cy-158,20,WHITE)
		for i in 6:
			var co:=GREEN if game.gears[i].got else (GOLD if game.target_id==i else MUTED)
			var y:=cy-115+i*53
			if not game.gears[i].got:
				var hot:=_register(Rect2(x-5,y-25,310,46),"pin%d"%i)
				if hot:_box(x-5,y-25,310,46,Color(1,1,1,.075))
			_text("%02d"%[i+1],x,y+6,23,co,NUM)
			_text(town.NAMES[i],x+46,y+6,20,co)
			var note:="已收集" if game.gears[i].got else ("已标记" if i==game.pinned else ("最近" if game.target_id==i else ""))
			_text(note,x+288,y+6,16,co,CN,2)
		if game.guarded_gear>=0:
			_text("第三件零件已锁定" if not game.guardian_slain else "封锁已解除",x,cy+234,18,RED if not game.guardian_slain else GREEN)
			_text("击杀断链者才能回收" if not game.guardian_slain else "返回标记处拾取零件",x,cy+268,17,WHITE)
		elif game.found<6:
			_text("按 1–6 或点击标记零件",x,cy+234,18,WHITE)
			_text("右键恢复就近引导",x,cy+268,17,MUTED)
		else:
			_text("东南角的港口闸机已解锁",x,cy+234,18,GREEN)
			_text("沿绿色路线前往六码头",x,cy+268,17,MUTED)
	else:
		_text("守住停机坪，等待最后一班直升机",x,cy-144,18,GREEN)
		_text("第 %d / 6 波"%game.wave,x,cy-89,20,MUTED)
		_text("感染者会从四面逼近。",x,cy,18,WHITE)
		_text("每波开始会恢复部分生命。",x,cy+36,18,WHITE)
	_action("关闭地图",x,cy+304,298,"resume","M")
	if game.SUPPLY_MULT[game.difficulty]>0:
		_icon(Vector2(r.position.x+9,r.end.y+32),7,GREEN,"cross")
		_text("急救包",r.position.x+27,r.end.y+38,17,MUTED)
		_icon(Vector2(r.position.x+154,r.end.y+32),7,GOLD,"ammo")
		_text("武器补给",r.position.x+172,r.end.y+38,17,MUTED)
	else:
		_text("噩梦难度   /   无地图补给",r.position.x,r.end.y+38,17,GOLD)
	if not hold:_text("G   "+("隐藏地面路线" if _route_hint else "显示地面路线"),r.end.x,r.end.y+38,17,MUTED,CN,2)

