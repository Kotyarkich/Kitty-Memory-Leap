extends Node

signal exited
signal presence_changed(context: String, deaths: int)

const World := preload("res://archive_level.gd")
const MAX_HP := 24
const IVORY := Color("#f3e5ce")
const MINT := Color("#8ddacb")

var world: World
var ui: CanvasLayer
var hud: Label
var hint: Label
var update_notice: Label
var meter: ProgressBar
var card: Panel
var speaker: Label
var line: Label
var advance: Label
var portrait: TextureRect
var locale: Node
var scene := ""
var elapsed := 0.0
var encounter_time := 0.0
var fire := 0.0
var attack := 1.9
var wave := 0
var hp := MAX_HP
var shots: Array[Dictionary] = []
var hazards: Array[Dictionary] = []
var marks: Array[Dictionary] = []
var pages: Array = []
var story_callback: Callable
var reveal := 0.0
var checkpoint := "desktop"
var effects: Dictionary = {}
var row_materials: Dictionary = {}
var ambience: AudioStreamPlayer
var terminal_read := false
var contact_hits := 0
var tutorial_wave := false

func present(profile: Node) -> void:
	locale = profile
	world = World.new()
	add_child(world)
	world.environment.glow_enabled = profile.settings.glow
	world.environment.ssao_enabled = profile.settings.ssao
	world.optics.dof_blur_far_enabled = profile.settings.dof
	world.optics.dof_blur_near_enabled = profile.settings.dof
	_interface()
	TomorrowUpdates.changed.connect(_update_notice)
	_update_notice()
	for key in ["jump", "shoot", "hit", "wave", "voice", "letter"]:
		effects[key] = _sound(key)
	ambience = AudioStreamPlayer.new()
	add_child(ambience)
	checkpoint = profile.progress.checkpoint
	if profile.progress.won:
		_open_room(true)
		world.boss.hide()
		_ending()
	elif checkpoint == "arena":
		_open_room(true)
		_boss_intro()
	elif checkpoint == "tutorial":
		_open_room(false,true)
	else:
		_open_room(false)
		_intro()

func _tr(ru: String, en: String) -> String:
	return locale.local(ru, en)

func _open_room(arena: bool, tutorial: bool = false, keep_training: bool = false) -> void:
	_clear_projectiles()
	world.build_room(arena,tutorial)
	world.camera.fov = 35
	world.player.enabled = true
	scene = "boss" if arena else ("tutorial" if tutorial else "desktop")
	attack = 1.9
	fire = 0.0
	wave = 0
	hp = MAX_HP
	encounter_time = 0.0
	meter.value = MAX_HP
	meter.hide()
	if tutorial:
		contact_hits = 0
		tutorial_wave = false
		if not keep_training:
			terminal_read = false
		hint.text = _tr("…если слышишь, ответь.","…if you can hear me, answer.")
	elif not arena:
		world.letter.visible = not locale.progress.letter
	if DisplayServer.get_name() != "headless":
		ambience.stop()
		ambience.stream = _score(arena)
		ambience.volume_db = -12
		if not tutorial or terminal_read:
			ambience.play()
		else:
			_play("voice",0.66)
	_context(scene)

func _intro() -> void:
	world.cat.modulate.a = 0
	world.camera.fov = 42
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	tween.tween_property(world.cat, "modulate:a", 1.0, 1.3)
	tween.tween_property(world.camera, "fov", 35.0, 1.7)
	_story([
		[_tr("Канал 01 · неизвестный", "Channel 01 · unknown"), _tr("…если слышишь, ответь.", "…if you can hear me, answer.")],
		[_tr("Архивист", "Archivist"), _tr("Мяу.", "Meow.")],
		[_tr("Рабочий стол", "Desktop"), _tr("Канал оборвался. На другом конце кто-то оставил письмо.", "The channel went quiet. Someone left a letter on the other end.")]
	], func():
		tween.kill()
		world.cat.modulate.a = 1
		world.camera.fov = 35
		world.cursor.hide()
		_resume("desktop"))

func _read_letter() -> void:
	locale.progress.letter = true
	locale.save_slot()
	world.letter.hide()
	_play("letter")
	_story([
		[_tr("Письмо · завтрашняя дата", "Letter · dated tomorrow"),
			_tr("Кому: мне. Если снова услышишь этот голос, запомни паузу между словами.", "To: me. If you hear that voice again, remember the pause between its words.")],
		[_tr("Архивист", "Archivist"), _tr("Это мой почерк. Я помню, как держать ручку. И больше ничего.", "That's my handwriting. I remember holding a pen. Nothing else.")],
		[_tr("Ядро", "Core"), _tr("Письмо ещё не отправлено.", "This letter hasn't been sent yet.")]
	], func(): _resume("desktop"))

func _boss_intro() -> void:
	_story([
		[_tr("Резонатор", "Resonator"), _tr("Повтори запрос. Здесь всё ещё кто-то есть?", "Repeat the request. Is anyone still here?")],
		[_tr("Архивист", "Archivist"), _tr("Я слышу тебя.", "I hear you.")],
		[_tr("Резонатор", "Resonator"), _tr("Тогда докажи. Ответный сигнал должен пережить помехи.", "Then prove it. Your reply has to survive the interference.")]
	], func(): _resume("boss"))

func _victory() -> void:
	_clear_projectiles()
	scene = "victory"
	locale.progress.won = true
	locale.save_slot()
	meter.hide()
	_context("victory")
	_story([
		[_tr("Резонатор", "Resonator"), _tr("Теперь меня услышали.", "Now someone heard me.")]
	], _dissolve)

func _dissolve() -> void:
	scene = "victory"
	_play("hit")
	world.kick = 0.18
	var origin := world.boss.position
	var fragments: Array[MeshInstance3D] = []
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_QUAD)
	tween.tween_property(world.boss, "rotation:z", -1.35, 0.58)
	tween.tween_property(world.boss, "position:y", 0.36, 0.68)
	tween.tween_property(world.boss, "modulate:a", 0.0, 0.75)
	for i in range(24):
		var fragment := world._mesh(origin + Vector3(sin(i * 2.4), cos(i * 2.4), 0) * 0.48,
			Vector3(0.14+0.04*(i%3),0.09,0.08), _material("#79e7ca" if i%3 else "#ffc183"))
		fragments.append(fragment)
		tween.tween_property(fragment, "position", origin + Vector3(sin(i*2.4)*2.8,-0.4-float(i%8)*0.37,sin(i)*1.8), 0.85+float(i%5)*0.12)
		tween.tween_property(fragment, "scale", Vector3.ZERO, 1.05)
	await tween.finished
	for fragment in fragments:
		fragment.queue_free()
	_ending()

func _ending() -> void:
	_context("achievement")
	_story([
		[_tr("KotyarkichDev · достижение", "KotyarkichDev · achievement"),
			_tr("Резонатор услышан", "Resonator heard")],
		[_tr("Канал 01 · исходящий", "Channel 01 · outgoing"),
			_tr("Архивист здесь. Если ты всё ещё слушаешь…", "Archivist here. If you're still listening…")],
		[_tr("Отложенное письмо", "Delayed message"),
			_tr("Получено завтра, 07:41. Отправитель: тот же Архивист. Осталось 00:01 до удаления.", "Received tomorrow, 07:41. Sender: the same Archivist. Deleting in 00:01.")],
		["Created by KotyarkichDev", _tr("A Letter Dated Tomorrow · Конец первой главы", "A Letter Dated Tomorrow · End of chapter one")]
	], func(): exited.emit())

func _death() -> void:
	var arena := world.arena
	locale.progress.deaths = int(locale.progress.deaths) + 1
	locale.save_slot()
	_play("hit")
	_open_room(arena,world.tutorial,true)
	world.kick = 0.17
	_context("death")

func _resume(next: String) -> void:
	scene = next
	world.player.enabled = true
	card.hide()
	meter.visible = next == "boss"
	_context(next)

func _story(items: Array, after: Callable) -> void:
	scene = "story"
	world.player.enabled = false
	hint.text = ""
	pages = items.duplicate()
	story_callback = after
	_context("story")
	card.show()
	_next_page()

func _next_page() -> void:
	if pages.is_empty():
		_finish_story()
		return
	var page: Array = pages.pop_front()
	speaker.text = page[0]
	line.text = page[1]
	portrait.texture = world.cat.texture
	if world.arena and str(page[0]) in ["Резонатор", "Resonator"]:
		portrait.texture = world.boss.texture
	reveal = 0
	line.visible_characters = 0
	_play("voice")

func _finish_story() -> void:
	card.hide()
	if story_callback.is_valid():
		var after := story_callback
		story_callback = Callable()
		after.call()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.echo:
		return
	if scene == "story":
		if event.is_action_pressed("pause"):
			exited.emit()
		elif event is InputEventKey and event.pressed and event.physical_keycode == KEY_S:
			_finish_story()
		elif event.is_action_pressed("ui_accept"):
			if line.visible_characters < line.text.length():
				reveal = line.text.length()
				line.visible_characters = int(reveal)
			else:
				_next_page()
		return
	if scene == "pause":
		if event.is_action_pressed("pause") or event.is_action_pressed("ui_accept"):
			_resume("boss" if world.arena else ("tutorial" if world.tutorial else "desktop"))
		elif event.is_action_pressed("interact"):
			exited.emit()
		return
	if scene not in ["desktop", "boss", "tutorial"]:
		return
	if event.is_action_pressed("pause"):
		scene = "pause"
		world.player.enabled = false
		card.show()
		speaker.text = _tr("Пауза", "Paused")
		line.text = _tr("Esc: продолжить   ·   %s: главное меню", "Esc: resume   ·   %s: main menu") % locale.binding_name("interact")
		line.visible_characters = -1
		_context("pause")
	elif event.is_action_pressed("restart"):
		_open_room(world.arena,world.tutorial,true)
	elif event.is_action_pressed("interact") and scene == "tutorial":
		_training_interact()
	elif event.is_action_pressed("interact") and scene == "desktop":
		if world.letter.visible and world.player.position.distance_to(world.letter.position) < 1.25:
			_read_letter()
		elif absf(world.player.position.x - world.gate.position.x) < 0.95:
			if locale.progress.letter:
				checkpoint = "arena"
				locale.progress.checkpoint = checkpoint
				locale.save_slot()
				_open_room(true)
				_boss_intro()

func _training_interact() -> void:
	var x := world.player.position.x
	if absf(x-world.terminal.position.x) < 1.0 and not terminal_read:
		_training_terminal()
	elif x > 22.5 and contact_hits == 3:
		checkpoint = "desktop"
		locale.progress.checkpoint = checkpoint
		locale.save_slot()
		_open_room(false)
		world.cursor.hide()

func _training_terminal() -> void:
	terminal_read = true
	_story([
		[_tr("Кот","Cat"),_tr("Мяу. Я хотел сказать «да».","Meow. I meant to say yes.")],
		[_tr("Ядро","Core"),_tr("Активность обнаружена. Должность: архивист.","Activity detected. Occupation: archivist.")],
		[_tr("Кот","Cat"),_tr("А как меня зовут?","What's my name?")],
		[_tr("Ядро","Core"),_tr("Поле пустое. Должность сохранилась.","The name field is empty. Your occupation is intact.")]
	],func():
		if DisplayServer.get_name() != "headless":
			ambience.play()
		_resume("tutorial"))

func _training_tick(delta: float) -> void:
	var at := world.player.position
	var x := at.x
	var action: String = locale.binding_name("interact")
	if x < 0.6:
		hint.text = _tr("…если слышишь, ответь.     %s / %s: идти","…if you can hear me, answer.     %s / %s: move") % [locale.binding_name("move_left"),locale.binding_name("move_right")]
	elif x < 2.7 and not terminal_read:
		hint.text = _tr("%s: включить монитор","%s: turn on the monitor") % action
	elif x < 6.8:
		hint.text = _tr("%s: прыжок. Нижняя полка подстрахует.", "%s: jump. The shelf below will catch you.") % locale.binding_name("jump")
	elif x < 11.4:
		hint.text = _tr("Нажми %s второй раз в воздухе.", "Press %s again in the air.") % locale.binding_name("jump")
	elif x < 14.0:
		hint.text = _tr("%s: рывок через окна, пока они открыты.", "%s: dash through the windows while they are open.") % locale.binding_name("dash")
	elif contact_hits < 3:
		hint.text = _tr("Наведи курсор на голубые контакты. %s: выстрел (%d/3).","Aim at the cyan contacts. %s: fire (%d/3).") % [locale.binding_name("shoot"),contact_hits]
	elif x < 22.5:
		hint.text = _tr("Красная вспышка предупреждает об ответной волне.","A red flash warns of the incoming pulse.")
	else:
		hint.text = _tr("%s: перейти к письму","%s: go to the letter") % action
	if x >= 13.6:
		_try_fire(delta)
	for i in range(shots.size()-1,-1,-1):
		var shot := shots[i]
		var old: Vector3 = shot.node.position
		var next: Vector3 = old + shot.velocity * delta
		shot.node.position = next
		var hit := false
		for contact in world.contacts:
			if is_instance_valid(contact) and contact.visible and _near_path(contact.position,old,next,0.33):
				contact.hide()
				contact_hits += 1
				hit = true
				_play("letter",0.85+0.19*contact_hits)
				break
		if hit or next.x < -3.5 or next.x > 25.0 or next.y < -2.0 or next.y > 8.0:
			shot.node.queue_free()
			shots.remove_at(i)
	if contact_hits == 3 and not tutorial_wave:
		tutorial_wave = true
		world.open_training_relay()
		_mark(Vector3(23.55,0.86,0),Vector3(-4.7,0,0),0.19,0.85)
	_tick_marks(delta)
	# The first wave is a rehearsal. The Resonator uses the same cue in combat.
	for i in range(hazards.size()-1,-1,-1):
		var pulse := hazards[i]
		pulse.node.position += pulse.velocity * delta
		if pulse.node.position.x < 13.4 or _near_path(at,pulse.node.position,pulse.node.position+pulse.velocity*delta,0.36):
			pulse.node.queue_free()
			hazards.remove_at(i)

func _physics_process(delta: float) -> void:
	elapsed += delta
	if not is_instance_valid(world):
		return
	if scene == "story":
		var previous := int(reveal)
		reveal = minf(reveal + delta * 39.0, line.text.length())
		line.visible_characters = int(reveal)
		if int(reveal)/5 > previous/5:
			_play("voice", 0.96 + sin(reveal) * 0.08)
		return
	if scene not in ["desktop", "boss", "tutorial"]:
		return
	var at := world.player.position
	if at.y < -2.75:
		_death()
		return
	hud.text = _tr("РЕЗОНАТОР", "RESONATOR") if scene == "boss" else _tr("РАБОЧИЙ СТОЛ", "DESKTOP")
	if scene == "desktop":
		var near_letter := world.letter.visible and at.distance_to(world.letter.position) < 1.25
		var near_gate := absf(at.x - world.gate.position.x) < 0.95
		hint.text = _tr("%s · прочитать письмо", "%s · read letter") % locale.binding_name("interact") if near_letter else _tr("%s · прыжок    %s · рывок    %s · повтор", "%s · jump    %s · dash    %s · retry") % [locale.binding_name("jump"),locale.binding_name("dash"),locale.binding_name("restart")]
		if near_gate:
			hint.text = _tr("%s · ответить на сигнал", "%s · answer the signal") % locale.binding_name("interact") if locale.progress.letter else _tr("Ключ к каналу остался в письме.", "The letter has the key to the channel.")
	var jump_action := Input.is_action_just_pressed("jump")
	if jump_action and (world.player.is_on_floor() or world.player.air_jumps > 0):
		_play("jump")
	if scene == "boss":
		hint.text = _tr("Уклоняйся от сигнала. Наведи курсор и удерживай %s.", "Dodge the signal. Aim and hold %s.") % locale.binding_name("shoot")
		_boss_tick(delta)
	elif scene == "tutorial":
		_training_tick(delta)

func _aim(screen: Vector2) -> Vector3:
	var ray := world.camera.project_ray_normal(screen)
	var origin := world.camera.project_ray_origin(screen)
	var intersection: Variant = Plane(Vector3.BACK,0.0).intersects_ray(origin,ray)
	return ((intersection as Vector3) - world.player.position).normalized() if intersection != null else Vector3.ZERO

func _try_fire(delta: float) -> void:
	fire -= delta
	if fire > 0 or not Input.is_action_pressed("shoot"):
		return
	_fire_at(get_viewport().get_mouse_position())

func _fire_at(screen: Vector2) -> void:
	var aim := _aim(screen)
	if aim == Vector3.ZERO:
		return
	fire = 0.23
	_spawn(0, world.player.position + aim*0.25, aim*16.0, 0.11, "#a7ffe5")
	_play("shoot")

func _near_path(target: Vector3, old: Vector3, next: Vector3, radius: float) -> bool:
	return target.distance_squared_to(Geometry3D.get_closest_point_to_segment(target,old,next)) < radius*radius

func _boss_tick(delta: float) -> void:
	encounter_time += delta
	var at := world.player.position
	var target := Vector3(4.35 * cos(encounter_time * 0.52), 1.4 + 0.89 * pow(sin(encounter_time * 0.89), 2.0), 0)
	world.boss.position = world.boss.position.lerp(target, 1.0-exp(-2.6*delta))
	world.boss.rotation.z = sin(encounter_time * 2.5) * 0.095
	world.boss.modulate = world.boss.modulate.lerp(Color.WHITE, minf(1.0, delta * 8.0))
	world.signal_light.position = world.boss.position + Vector3(0,0.2,0.7)
	world.signal_light.light_energy = 4.7 if not marks.is_empty() else move_toward(world.signal_light.light_energy, 0.5, delta * 15)
	if at.distance_to(world.boss.position) < 0.58:
		_death()
		return
	_try_fire(delta)
	attack -= delta
	if attack <= 0:
		_schedule_wave(at)
	_tick_marks(delta)
	for list in [shots, hazards]:
		for i in range(list.size()-1, -1, -1):
			var item: Dictionary = list[i]
			var old: Vector3 = item.node.position
			item.node.position += item.velocity * delta
			if absf(item.node.position.x) > 10.7 or item.node.position.y > 7.0 or item.node.position.y < -1.1:
				item.node.queue_free()
				list.remove_at(i)
				continue
			if item.kind == 1 and _near_path(at,old,item.node.position,item.radius+0.17):
				_death()
				return
			if item.kind == 0 and _near_path(world.boss.position,old,item.node.position,0.82):
				item.node.queue_free()
				list.remove_at(i)
				_damage()
				if scene != "boss":
					return

func _tick_marks(delta: float) -> void:
	for i in range(marks.size()-1, -1, -1):
		var mark := marks[i]
		mark.remaining -= delta
		if mark.remaining <= 0:
			mark.node.queue_free()
			_spawn(1, mark.origin, mark.velocity, mark.radius, "#ff8c69")
			marks.remove_at(i)
			_play("wave")
		else:
			mark.node.scale.y = 0.65 + 0.35 * sin(mark.remaining * 38)

func _damage() -> void:
	hp -= 1
	meter.value = hp
	world.boss.modulate = Color("#ff554a")
	world.kick = 0.058
	_play("hit", 1.3)
	if hp <= 0:
		_victory()

func _schedule_wave(at: Vector3) -> void:
	var phase := 0 if hp > 16 else (1 if hp > 8 else 2)
	attack = 2.80 - phase * 0.36
	var origin := world.boss.position
	var speed := 5.4 + phase * 0.68
	match wave % (2 if phase == 0 else 3):
		0:
			var main := atan2(at.y - origin.y, at.x - origin.x)
			for i in range(3 + phase * 2):
				var angle := main + (i - 1 - phase) * 0.26
				_mark(origin, Vector3(cos(angle), sin(angle), 0) * speed, 0.22, 0.61 + 0.035*i)
		1:
			var side := -1 if wave % 4 == 1 else 1
			_mark(Vector3(side*7.9, 0.42, 0), Vector3(-side*speed,0,0), 0.30, 0.68)
			if phase > 0:
				_mark(Vector3(side*7.9, 1.33, 0), Vector3(-side*speed,0,0), 0.24, 0.93)
		2:
			for i in range(5):
				var x := -6.6 + i*3.3 + (0.8 if wave%2 else 0.0)
				_mark(Vector3(x, 4.38, 0), Vector3(0,-speed,0), 0.22, 0.61 + 0.12*i)
	wave += 1

func _mark(at: Vector3, velocity: Vector3, radius: float, duration: float) -> void:
	var route := velocity.normalized()
	var node := world._mesh(at + route * 0.68 + Vector3(0,0,0.12),
		Vector3(1.48,0.044,0.035), _material("#ff6c52"))
	node.rotation.z = atan2(route.y, route.x)
	marks.append({"node":node,"origin":at,"velocity":velocity,"radius":radius,"remaining":duration})

func _spawn(kind: int, at: Vector3, velocity: Vector3, radius: float, color: String) -> void:
	var length := radius * (3.1 if kind == 0 else 1.8)
	var node := world._mesh(at, Vector3(length, radius*1.45, 0.09), _material(color))
	node.rotation.z = atan2(velocity.y,velocity.x)
	var list := shots if kind == 0 else hazards
	list.append({"node":node,"velocity":velocity,"radius":radius,"kind":kind})

func _clear_projectiles() -> void:
	for list in [shots, hazards, marks]:
		for item in list:
			item.node.queue_free()
		list.clear()

func _material(color: String) -> Material:
	if not row_materials.has(color):
		row_materials[color] = world._surface(Color(color), 1.3)
	return row_materials[color]

func _context(name: String) -> void:
	presence_changed.emit(name, int(locale.progress.deaths))

func _update_notice() -> void:
	if TomorrowUpdates.state == "available":
		update_notice.text = _tr("Версия %s доступна в главном меню.", "Version %s is available in the main menu.") % TomorrowUpdates.version
	else:
		update_notice.text = ""

func _label(parent: Node, pos: Vector2, font_size: int, color: Color, width: float = 590) -> Label:
	var label := Label.new()
	label.position = pos
	label.size.x = width
	label.add_theme_font_size_override("font_size",font_size)
	label.add_theme_color_override("font_color",color)
	label.add_theme_color_override("font_shadow_color",Color("#0a1523"))
	label.add_theme_constant_override("shadow_offset_y",1)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

func _interface() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	hud = _label(ui,Vector2(26,18),18,IVORY)
	hint = _label(ui,Vector2(26,329),11,MINT)
	update_notice = _label(ui,Vector2(26,309),10,Color("#f1bc8b"))
	var credit := _label(ui,Vector2(475,18),10,Color(1,1,1,0.30),140)
	credit.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	credit.text = "KotyarkichDev"
	meter = ProgressBar.new()
	meter.position = Vector2(27,45)
	meter.size = Vector2(227,7)
	meter.max_value = MAX_HP
	meter.show_percentage = false
	var trough := StyleBoxFlat.new()
	trough.bg_color = Color("#152737")
	trough.border_color = Color("#667c8b")
	trough.set_border_width_all(1)
	meter.add_theme_stylebox_override("background",trough)
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color("#ff776c")
	meter.add_theme_stylebox_override("fill",fill)
	ui.add_child(meter)
	card = Panel.new()
	card.position = Vector2(24,240)
	card.size = Vector2(592,97)
	var chrome := StyleBoxFlat.new()
	chrome.bg_color = Color("#101e2ff5")
	chrome.border_color = Color("#527c84")
	chrome.set_border_width_all(1)
	chrome.border_width_top = 2
	card.add_theme_stylebox_override("panel",chrome)
	ui.add_child(card)
	portrait = TextureRect.new()
	portrait.position = Vector2(14,13)
	portrait.size = Vector2(57,57)
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	card.add_child(portrait)
	speaker = _label(card,Vector2(85,9),12,MINT,487)
	line = _label(card,Vector2(85,30),15,IVORY,478)
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	advance = _label(card,Vector2(343,76),10,MINT,226)
	advance.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	advance.text = _tr("Enter · далее    S · пропустить", "Enter · next    S · skip")
	card.hide()

func _sound(key: String) -> AudioStreamPlayer:
	var tones := {"jump": [370,740,0.11],"shoot": [820,210,0.07],"hit": [150,51,0.16],
		"wave": [290,95,0.26],"voice": [420,330,0.055],"letter": [530,1040,0.24]}
	var tone: Array = tones[key]
	var count := int(22050 * float(tone[2]))
	var bytes := PackedByteArray()
	bytes.resize(count * 2)
	var angle := 0.0
	for i in range(count):
		var f := float(i)/count
		angle += TAU * lerpf(tone[0],tone[1],f)/22050.0
		var envelope := minf(f*32,1.0)*pow(1.0-f,1.7)
		bytes.encode_s16(i*2,int((sin(angle)*0.72+sin(angle*2.0)*0.28)*envelope*5100))
	var clip := AudioStreamWAV.new()
	clip.format = AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate = 22050
	clip.data = bytes
	var channel := AudioStreamPlayer.new()
	channel.stream = clip
	channel.max_polyphony = 2
	add_child(channel)
	return channel

func _play(key: String, pitch: float = 1.0) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var channel: AudioStreamPlayer = effects[key]
	channel.pitch_scale = pitch
	channel.play()

func _score(battle: bool) -> AudioStreamWAV:
	var melody := [0, 7, 12, 3, 10, 7, 15, 12, 0, 7, 10, 3, 5, 12, 10, 7]
	var beat := 0.25 if battle else 0.51
	var rate := 16000
	var samples := int(rate * beat * melody.size())
	var pcm := PackedByteArray()
	pcm.resize(samples * 2)
	var phase := 0.0
	var low_phase := 0.0
	for i in range(samples):
		var time := float(i) / rate
		var beat_pos := fmod(time / beat, 1.0)
		var note: int = melody[int(time / beat)]
		phase += TAU * 196 * pow(2.0, note / 12.0) / rate
		low_phase += TAU * 49 * pow(2.0, (3 if time >= samples / float(rate) * 0.5 else 0) / 12.0) / rate
		var tap := sin(phase) + sin(phase*3.0)*0.16
		var pulse := minf(beat_pos * 22, 1.0) * pow(1.0 - beat_pos, 3.0)
		var tail := minf(minf(time, float(samples-i)/rate) * 35, 1.0)
		pcm.encode_s16(i*2,int((tap*pulse*0.36+sin(low_phase)*0.24)*tail*9700))
	var clip := AudioStreamWAV.new()
	clip.format = AudioStreamWAV.FORMAT_16_BITS
	clip.mix_rate = rate
	clip.data = pcm
	clip.loop_mode = AudioStreamWAV.LOOP_FORWARD
	clip.loop_end = samples
	return clip
