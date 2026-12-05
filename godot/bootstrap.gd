extends Node3D

const AUTHOR := "KotyarkichDev"
const CREAM := Color("#f3e5ce")
const MINT := Color("#8ddacb")
const GOLD := Color("#dcaf81")
const DIM := Color("#a7b8c4")
const MenuWorld := preload("res://menu_world.gd")
const Run := preload("res://archive_run.gd")

var stage: MenuWorld
var canvas: CanvasLayer
var splash: ColorRect
var status: Label
var settings: Panel
var settings_rows: VBoxContainer
var settings_heading: Label
var settings_tabs: Dictionary = {}
var menu: VBoxContainer
var run: Run
var key_action := ""
var settings_page := "graphics"
var update_button: Button
var overwrite_slot := 0

func _ready() -> void:
	get_window().title = "A Letter Dated Tomorrow by " + AUTHOR
	stage = MenuWorld.new()
	add_child(stage)
	_make_interface()
	_apply_options()
	var args := OS.get_cmdline_user_args()
	if "--smoke-test" in args:
		var valid: bool = (stage.camera is Camera3D and stage.cat is Sprite3D
			and not ProjectSettings.get_setting("application/boot_splash/show_image")
			and stage.camera.fov == 35.0
			and get_window().title.ends_with(AUTHOR)
			and InputMap.has_action("jump") and not InputMap.action_get_events("jump").is_empty())
		_show_settings()
		var down := InputEventKey.new()
		down.keycode = KEY_DOWN
		down.pressed = true
		_input(down)
		valid = valid and settings_page == "sound" and settings_rows.get_child_count() == 5
		_close_settings()
		if valid:
			print("Godot bootstrap scene and attribution OK")
		get_tree().quit(0 if valid else 1)
		return
	for arg in args:
		if arg == "--slice-test" and OS.has_feature("editor"):
			_start_run()
			await preload("res://tests/slice_smoke.gd").run(self, run)
			return
		if arg.begins_with("--capture-campaign="):
			var parts := arg.trim_prefix("--capture-campaign=").split("|",false,1)
			if parts.size() == 2 and Run.Campaign.Maps.ROOMS.has(parts[0]):
				SliceProfile.progress = SliceProfile.EMPTY_SLOT.duplicate(true)
				SliceProfile.progress.checkpoint = parts[0]
				_start_run()
				_capture(parts[1])
				return
		if arg.begins_with("--capture-painting="):
			var parts := arg.trim_prefix("--capture-painting=").split("|",false,1)
			if parts.size() == 2 and Run.PAINTINGS.has(parts[0]):
				SliceProfile.progress = SliceProfile.EMPTY_SLOT.duplicate(true)
				SliceProfile.progress.intro_seen = parts[0] != "opening"
				_start_run()
				if parts[0] == "post":
					run._open_chapter("post")
					run.world.player.reset_at(run.world.story_objects["mira"]+Vector3.LEFT)
					run._chapter_action()
				elif parts[0] == "cargo":
					run._open_chapter("cargo")
					run.campaign.act("nico")
				elif parts[0] == "finale":
					run._open_chapter("dispatch")
					run._story([["07:41",""]],func(): run.exited.emit(),"finale")
				run.reveal = run.line.text.length()
				run.line.visible_characters = -1
				run.painting_fade.custom_step(1.0)
				_capture(parts[1])
				return
		if arg.begins_with("--capture-settings=") or arg.begins_with("--capture-saves="):
			stage.fixed_camera = true
			settings_page = "saves" if arg.begins_with("--capture-saves=") else "graphics"
			_show_settings()
			_capture(arg.get_slice("=",1))
			return
		if arg.begins_with("--capture-post=") or arg.begins_with("--capture-mira="):
			SliceProfile.progress = SliceProfile.EMPTY_SLOT.duplicate()
			SliceProfile.progress.intro_seen = true
			_start_run()
			run._open_chapter("post")
			if arg.begins_with("--capture-mira="):
				run.world.player.reset_at(run.world.story_objects.mira + Vector3.LEFT)
				run._chapter_action()
				run.reveal = run.line.text.length()
				run.line.visible_characters = -1
			_capture(arg.get_slice("=",1))
			return
		if arg.begins_with("--capture="):
			stage.fixed_camera = true
			_capture(arg.trim_prefix("--capture="))
			return
		if arg.begins_with("--capture-tutorial=") or arg.begins_with("--capture-desktop=") or arg.begins_with("--capture-arena="):
			SliceProfile.progress = SliceProfile.EMPTY_SLOT.duplicate()
			SliceProfile.progress.intro_seen = true
			_start_run()
			if arg.begins_with("--capture-arena="):
				run._open_room(true)
				run._resume("boss")
			elif arg.begins_with("--capture-desktop="):
				run._open_room(false)
			_capture(arg.get_slice("=",1))
			return
	_show_splash()
	DiscordRPC.configure(int(SliceProfile.settings.presence))
	TomorrowUpdates.changed.connect(_update_menu)
	if SliceProfile.settings.auto_update:
		TomorrowUpdates.check.call_deferred()

func _tr(ru: String, en: String) -> String:
	return SliceProfile.local(ru,en)

func _label(parent: Control, value: String, size: int, color: Color, pos: Vector2) -> Label:
	var label := Label.new()
	label.text = value
	label.position = pos
	label.add_theme_font_size_override("font_size",size)
	label.add_theme_color_override("font_color",color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

func _style(bg: Color, edge: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = edge
	style.set_border_width_all(1)
	style.set_content_margin_all(6)
	style.content_margin_left = 13
	return style

func _button(parent: BoxContainer, caption: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = caption
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size = Vector2(196,30)
	button.add_theme_font_size_override("font_size", 12)
	button.add_theme_color_override("font_color", CREAM)
	button.add_theme_color_override("font_hover_color", MINT)
	button.add_theme_stylebox_override("normal", _style(Color("#102035e8"),Color("#395467")))
	button.add_theme_stylebox_override("hover", _style(Color("#20354a"),MINT))
	button.add_theme_stylebox_override("pressed", _style(Color("#304657"),GOLD))
	var focus := _style(Color(0,0,0,0), MINT)
	focus.border_width_left = 3
	button.add_theme_stylebox_override("focus",focus)
	parent.add_child(button)
	button.focus_entered.connect(func(): SliceProfile.play_interface("focus"))
	if action.is_valid():
		button.pressed.connect(func():
			SliceProfile.play_interface("confirm")
			action.call())
	else:
		button.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return button

func _make_interface() -> void:
	canvas = CanvasLayer.new()
	add_child(canvas)
	var ui := Control.new()
	canvas.add_child(ui)
	ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var scrim := ColorRect.new()
	ui.add_child(scrim)
	scrim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var shader := Shader.new()
	shader.code = """shader_type canvas_item;
render_mode unshaded;
void fragment() {
    float shade = mix(0.96, 0.03, smoothstep(0.03, 0.68, UV.x));
    float vignette = smoothstep(0.38, 0.74, length(UV - vec2(0.53, 0.48))) * 0.20;
    COLOR = vec4(0.027, 0.043, 0.070, min(0.97, shade + vignette));
}"""
	var material := ShaderMaterial.new()
	material.shader = shader
	scrim.material = material
	_label(ui, _tr("МУРЛЫКОС / АРХИВ","PURR OS / ARCHIVE"), 9, MINT, Vector2(38,44))
	_label(ui, "KITTY:", 21, GOLD, Vector2(37,66))
	var title := _label(ui, "MEMORY LEAP", 34, CREAM, Vector2(36,91))
	title.add_theme_color_override("font_shadow_color",Color("#080e17"))
	title.add_theme_constant_override("shadow_offset_y",2)
	_label(ui, "A LETTER DATED TOMORROW", 12, DIM, Vector2(39,143))
	menu = VBoxContainer.new()
	menu.position = Vector2(38,163)
	menu.add_theme_constant_override("separation", 4)
	ui.add_child(menu)
	var title_play := _play_caption()
	var first := _button(menu,title_play, _start_run)
	_button(menu,_tr("Новая игра", "New Game"), _show_new_game)
	_button(menu,_tr("Настройки", "Settings"), _show_settings)
	update_button = _button(menu,_tr("Проверить обновления", "Check for updates"), _updates_pressed)
	_button(menu,_tr("Выйти", "Quit"), get_tree().quit)
	for button: Button in menu.get_children():
		button.custom_minimum_size.y = 25
		for state in ["normal","hover","pressed"]:
			button.get_theme_stylebox(state).content_margin_top = 3
			button.get_theme_stylebox(state).content_margin_bottom = 3
	status = _label(ui, "", 11, MINT, Vector2(39,309))
	_label(ui, "© 2026 KotyarkichDev   /   " + str(ProjectSettings.get_setting("application/config/version")), 10, DIM, Vector2(39,329))
	_label(ui, _tr("РАБОЧИЙ СТОЛ","DESKTOP"), 9, GOLD, Vector2(508,328))
	first.grab_focus()
	_update_menu()

func _play_caption() -> String:
	return _tr("Продолжить", "Continue") if SliceProfile.progress.checkpoint != "tutorial" or SliceProfile.progress.intro_seen else _tr("Начать", "Start")

func _updates_pressed() -> void:
	if TomorrowUpdates.state == "available":
		TomorrowUpdates.install()
	else:
		TomorrowUpdates.check()

func _update_menu() -> void:
	if not is_instance_valid(update_button):
		return
	update_button.disabled = TomorrowUpdates.state in ["checking","downloading"]
	update_button.text = _tr("Обновить до ", "Update to ") + TomorrowUpdates.version if TomorrowUpdates.state == "available" else _tr("Проверить обновления", "Check for updates")
	if menu.visible:
		status.text = _tr(TomorrowUpdates.message_ru,TomorrowUpdates.message_en)

func _start_run() -> void:
	stage.hide()
	stage.set_process(false)
	canvas.hide()
	run = Run.new()
	add_child(run)
	run.exited.connect(_return_to_menu, CONNECT_DEFERRED)
	run.presence_changed.connect(DiscordRPC.update_state)
	run.present(SliceProfile)

func _return_to_menu() -> void:
	remove_child(run)
	run.queue_free()
	stage.show()
	stage.set_process(true)
	stage.camera.make_current()
	canvas.show()
	DiscordRPC.update_state("menu")
	menu.get_child(0).text = _play_caption()
	menu.get_child(0).grab_focus()

func _show_settings() -> void:
	menu.visible = false
	status.text = ""
	var focused := get_viewport().gui_get_focus_owner()
	var row_index := -1
	if is_instance_valid(settings):
		if is_instance_valid(focused) and focused.get_parent() == settings_rows:
			row_index = focused.get_index()
		settings.hide()
		settings.queue_free()
	settings = Panel.new()
	settings.position = Vector2(24,26)
	settings.size = Vector2(592,290)
	var frame := _style(Color("#101e2fa8"),Color("#527786"))
	frame.corner_radius_top_left = 8
	frame.corner_radius_top_right = 8
	settings.add_theme_stylebox_override("panel",frame)
	menu.get_parent().add_child(settings)
	_label(settings,_tr("Настройки","Settings"),21,CREAM,Vector2(14,8))
	var sidebar := VBoxContainer.new()
	sidebar.position = Vector2(14,45)
	sidebar.add_theme_constant_override("separation",2)
	settings.add_child(sidebar)
	var tabs := [
		["graphics","Графика","Graphics"],["sound","Звук","Sound"],
		["controls","Управление","Controls"],["access","Доступность","Accessibility"],
		["system","Общие","General"],["saves","Сохранения","Saves"],
		["achievements","Достижения","Achievements"]]
	settings_tabs.clear()
	for tab in tabs:
		var id := str(tab[0])
		var name := _tr(tab[1],tab[2])
		var button := _button(sidebar,name,func(): _select_settings_page(id))
		button.toggle_mode = true
		button.add_theme_stylebox_override("pressed",_style(Color("#24434dcf"),MINT))
		button.focus_entered.connect(func(): _select_settings_page(id))
		button.custom_minimum_size = Vector2(150,27)
		settings_tabs[id] = button
	var back := _button(sidebar,_tr("В главное меню","Main menu"),_close_settings)
	back.custom_minimum_size = Vector2(150,27)
	settings_heading = _label(settings,"",15,MINT,Vector2(180,15))
	_render_settings_page()
	if row_index >= 0 and row_index < settings_rows.get_child_count():
		settings_rows.get_child(row_index).grab_focus()
	else:
		settings_tabs[settings_page].grab_focus()

func _select_settings_page(id: String) -> void:
	if settings_page == id:
		settings_tabs[id].set_pressed_no_signal(true)
		return
	overwrite_slot = 0
	settings_page = id
	_render_settings_page()

func _render_settings_page() -> void:
	for id in settings_tabs:
		settings_tabs[id].set_pressed_no_signal(id == settings_page)
	settings_heading.text = settings_tabs[settings_page].text
	if is_instance_valid(settings_rows):
		settings_rows.hide()
		settings_rows.queue_free()
	settings_rows = VBoxContainer.new()
	settings_rows.position = Vector2(180,46)
	settings_rows.custom_minimum_size.x = 398
	settings_rows.add_theme_constant_override("separation",2)
	settings.add_child(settings_rows)
	match settings_page:
		"graphics": _graphics_options()
		"sound": _sound_options()
		"controls": _control_options()
		"access": _access_options()
		"system": _system_options()
		"saves":
			if overwrite_slot > 0:
				_overwrite_options_page()
			else:
				_save_options_page()
		"achievements": _achievement_options()

func _close_settings() -> void:
	SliceProfile.play_interface("back")
	overwrite_slot = 0
	settings.hide()
	menu.show()
	_update_menu()
	menu.get_child(0).grab_focus()

func _switch_option(key: String, ru: String, en: String) -> Array:
	return [_tr(ru,en),func(): _toggle(key),_tr("Вкл.","On") if SliceProfile.settings[key] else _tr("Выкл.","Off")]

func _value_option(key: String, ru: String, en: String, labels: Array) -> Array:
	return [_tr(ru,en),func(): _cycle(key,1,labels.size()),str(labels[clampi(int(SliceProfile.settings[key]),0,labels.size()-1)])]

func _volume_option(key: String, ru: String, en: String) -> Array:
	return [_tr(ru,en),func():
		var volume := int(SliceProfile.settings[key])
		SliceProfile.settings[key] = mini(volume + 10,200) if volume < 200 else 0
		_save_options(),"%d%%" % int(SliceProfile.settings[key])]

func _graphics_options() -> void:
	var sizes := ["960 × 540", "1280 × 720", "1600 × 900"]
	_row([[_tr("Полный экран","Fullscreen"),_fullscreen,_tr("Вкл.","On") if SliceProfile.settings.fullscreen else _tr("Выкл.","Off")],
		_value_option("resolution","Окно","Window",sizes),_switch_option("vsync","Вертик. синхр.","VSync")])
	_row([_switch_option("glow","Свечение","Bloom"),_switch_option("dof","Глубина резкости","Depth of field"),_switch_option("ssao","Объёмное затенение","Ambient occlusion")])
	_row([_value_option("render_scale","Масштаб 3D","3D scale",["75%","100%","125%"]),
		_value_option("msaa","Сглаживание","Anti-aliasing",["0×","2×","4×"]),
		_value_option("fps_limit","Лимит FPS","FPS limit",["∞","30","60","120"])])

func _sound_options() -> void:
	_row([_volume_option("volume","Общая","Master"),_volume_option("music","Музыка","Music")])
	_row([_volume_option("effects","Эффекты","Effects"),_volume_option("dialogue","Реплики","Dialogue")])
	_row([_switch_option("mute","Без звука","Mute")])

func _access_options() -> void:
	_row([_switch_option("shake","Тряска камеры","Camera shake"),_switch_option("instant_text","Текст сразу","Instant text")])
	_row([_value_option("text_speed","Скорость текста","Text speed",[_tr("Медл.","Slow"),_tr("Средн.","Normal"),_tr("Быстро","Fast")])])

func _system_options() -> void:
	var discord_modes := [_tr("Выкл.", "Off"), _tr("Базовое", "Basic"), _tr("Подробно", "Detailed")]
	_row([[_tr("Язык","Language"),_change_language,SliceProfile.settings.lang.to_upper()],
		_value_option("presence","Discord","Discord",discord_modes),
		[_tr("Автообновления","Auto updates"),_auto_update,_tr("Вкл.","On") if SliceProfile.settings.auto_update else _tr("Выкл.","Off")]])

func _control_options() -> void:
	_row([_binding("move_left", _tr("Влево","Left")), _binding("move_right", _tr("Вправо","Right")), _binding("jump", _tr("Прыжок","Jump"))])
	_row([_binding("shoot", _tr("Выстрел","Fire")), _binding("interact", _tr("Действие","Interact"))])
	_row([_binding("restart", _tr("Повтор","Retry")),_switch_option("hold_fire","Огонь при удержании","Hold to fire")])
	_row([[_tr("Сбросить клавиши","Reset controls"),_reset_controls]])

func _binding(action: String, caption: String) -> Array:
	return [caption,func(): _await_key(action),SliceProfile.binding_name(action)]

func _save_options_page() -> void:
	var chapters := {
		"tutorial": _tr("Пролог","Prologue"),"desktop": _tr("Рабочий стол","Desktop"),
		"arena": _tr("Резонатор","Resonator"),"post": _tr("Почта без адресов","Dead Letter Office"),
		"post_delivery": _tr("Доставка письма","Letter delivery"),"buffer": _tr("Буфер ожидания","Waiting Buffer")}
	for id in Run.Campaign.Maps.ROOMS:
		var room: Array = Run.Campaign.Maps.ROOMS[id]
		chapters[id] = _tr(room[0],room[1])
	for slot in range(1,4):
		var data := SliceProfile.slot_data(slot)
		var checkpoint := str(data.get("checkpoint","tutorial"))
		if checkpoint == "arena" and data.get("won",false):
			checkpoint = "post"
		var detail := str(chapters.get(checkpoint,chapters.tutorial))
		if data.is_empty():
			detail = _tr("Пусто","Empty") if not SliceProfile.has_slot(slot) else _tr("Ошибка чтения","Unreadable")
		var caption := _tr("Ячейка %d","Slot %d") % slot
		if slot == SliceProfile.slot:
			caption += _tr(" · выбрана"," · selected")
		_row([[caption,func(): _choose_slot(slot),detail]])
	_row([[_play_caption(),func():
		_close_settings()
		_start_run()]])
	_row([[_tr("Новая игра в ячейке %d","New Game in Slot %d") % SliceProfile.slot,_request_new_game]])

func _show_new_game() -> void:
	settings_page = "saves"
	overwrite_slot = 0
	_show_settings()
	settings_rows.get_child(-1).grab_focus()

func _request_new_game() -> void:
	var index := SliceProfile.slot
	if SliceProfile.has_slot(index):
		overwrite_slot = index
		_render_settings_page()
		settings_rows.get_child(-1).grab_focus()
	else:
		_begin_new_game(index)

func _overwrite_options_page() -> void:
	var warning := Label.new()
	warning.add_theme_font_size_override("font_size",12)
	warning.add_theme_color_override("font_color",CREAM)
	warning.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	warning.text = _tr("Перезаписать ячейку %d? Текущее прохождение в ней будет удалено.",
		"Overwrite Slot %d? Its current playthrough will be erased.") % overwrite_slot
	settings_rows.add_child(warning)
	_row([[_tr("Перезаписать и начать","Overwrite and start"),func(): _begin_new_game(overwrite_slot)],
		[_tr("Отмена","Cancel"),_cancel_overwrite]])

func _cancel_overwrite() -> void:
	overwrite_slot = 0
	_render_settings_page()
	settings_rows.get_child(-1).grab_focus()

func _begin_new_game(index: int) -> void:
	if not SliceProfile.reset_slot(index):
		status.text = _tr("Не удалось записать сохранение. Попробуйте ещё раз.","Couldn't write the save. Please try again.")
		return
	_close_settings()
	_start_run()

func _achievement_options() -> void:
	for id in SliceProfile.ACHIEVEMENTS:
		var unlocked := SliceProfile.achievements.has(id)
		var value := _tr("Открыто","Unlocked") if unlocked else _tr("Закрыто","Locked")
		var name := SliceProfile.achievement_title(id)
		_row([[name,Callable(),value]])
		settings_rows.get_child(-1).focus_mode = Control.FOCUS_NONE

func _reset_controls() -> void:
	for action in SliceProfile.CONTROLS:
		SliceProfile.settings[action] = SliceProfile.DEFAULTS[action]
		SliceProfile.set_key(action)
	_save_options()

func _fullscreen() -> void:
	SliceProfile.settings.fullscreen = not SliceProfile.settings.fullscreen
	SliceProfile.save_settings()
	SliceProfile.apply()
	if is_instance_valid(settings) and settings.visible:
		_show_settings()

func _auto_update() -> void:
	_toggle("auto_update")
	if SliceProfile.settings.auto_update:
		TomorrowUpdates.check()

func _row(options: Array) -> void:
	for option in options:
		var action: Callable = option[1]
		var button := _button(settings_rows,option[0],action)
		button.custom_minimum_size = Vector2(398,24)
		for state in ["normal","hover","pressed"]:
			button.get_theme_stylebox(state).content_margin_top = 3
			button.get_theme_stylebox(state).content_margin_bottom = 3
		if option.size() == 3:
			var value := _label(button,option[2],12,MINT,Vector2.ZERO)
			value.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			value.offset_right = -12
			value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			value.vertical_alignment = VERTICAL_ALIGNMENT_CENTER

func _toggle(key: String) -> void:
	SliceProfile.settings[key] = not SliceProfile.settings[key]
	_save_options()

func _cycle(key: String, step: int, limit: int) -> void:
	var next := int(SliceProfile.settings[key])+step
	SliceProfile.settings[key] = next if next < limit else 0
	_save_options()

func _save_options() -> void:
	SliceProfile.save_settings()
	_apply_options()
	DiscordRPC.configure(int(SliceProfile.settings.presence))
	_show_settings()

func _apply_options() -> void:
	stage.environment.glow_enabled = SliceProfile.settings.glow
	stage.environment.ssao_enabled = SliceProfile.settings.ssao
	stage.optics.dof_blur_far_enabled = SliceProfile.settings.dof
	stage.optics.dof_blur_near_enabled = SliceProfile.settings.dof
	SliceProfile.apply()

func _change_language() -> void:
	SliceProfile.settings.lang = "en" if SliceProfile.settings.lang == "ru" else "ru"
	SliceProfile.save_settings()
	DiscordRPC.configure(int(SliceProfile.settings.presence))
	_rebuild_menu()

func _choose_slot(slot: int) -> void:
	SliceProfile.load_slot(slot)
	SliceProfile.settings.slot = SliceProfile.slot
	SliceProfile.save_settings()
	menu.get_child(0).text = _play_caption()
	_show_settings()

func _rebuild_menu() -> void:
	canvas.hide()
	canvas.queue_free()
	settings = null
	_make_interface()
	_show_settings()

func _await_key(action: String) -> void:
	key_action = action
	status.position.y = 319
	status.text = _tr("Нажмите клавишу или кнопку мыши. Esc для отмены.", "Press a key or mouse button. Esc cancels.")
	for button in settings_rows.get_children():
		button.disabled = true

func _input(event: InputEvent) -> void:
	if key_action.is_empty():
		if is_instance_valid(settings) and settings.visible and event.is_action_pressed("ui_cancel"):
			get_viewport().set_input_as_handled()
			if overwrite_slot > 0:
				SliceProfile.play_interface("back")
				_cancel_overwrite()
			else:
				_close_settings()
			return
		if is_instance_valid(settings) and settings.visible and (event.is_action_pressed("ui_down",true) or event.is_action_pressed("ui_up",true)):
			var tabs := settings_tabs.values()
			var index := tabs.find(get_viewport().gui_get_focus_owner())
			if index >= 0:
				var step := 1 if event.is_action_pressed("ui_down",true) else -1
				tabs[posmod(index+step,tabs.size())].grab_focus()
				get_viewport().set_input_as_handled()
				return
		if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F11:
			get_viewport().set_input_as_handled()
			_fullscreen()
		return
	var code := 0
	if event is InputEventKey and event.pressed and not event.echo:
		code = event.physical_keycode
	elif event is InputEventMouseButton and event.pressed and event.button_index in [1,2,3,8,9]:
		code = -event.button_index
	else:
		return
	get_viewport().set_input_as_handled()
	var reserved := code in [KEY_ENTER,KEY_KP_ENTER,KEY_S,KEY_F11]
	for action in SliceProfile.CONTROLS:
		if action != key_action and code in [int(SliceProfile.settings[action]), int(SliceProfile.ALTERNATES.get(action,0))]:
			reserved = true
	if not reserved and code != KEY_ESCAPE:
		SliceProfile.settings[key_action] = code
		SliceProfile.set_key(key_action)
		SliceProfile.save_settings()
	key_action = ""
	_show_settings()
	if reserved:
		status.text = _tr("Эта кнопка уже используется.", "That button is already in use.")

func _show_splash() -> void:
	splash = ColorRect.new()
	canvas.add_child(splash)
	splash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	splash.color = Color("#0d1723")
	var logo := TextureRect.new()
	logo.texture = preload("res://assets/logo_kotyarkichdev.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.position = Vector2(267,104)
	logo.size = Vector2(106,106)
	splash.add_child(logo)
	_label(splash,"A game by " + AUTHOR,14,CREAM,Vector2(235,230))
	await get_tree().create_timer(1.5).timeout
	splash.queue_free()

func _capture(path: String) -> void:
	for i in range(8):
		await RenderingServer.frame_post_draw
	var result := get_viewport().get_texture().get_image().save_png(path)
	if result != OK:
		push_error("Could not save screenshot: " + error_string(result))
	get_tree().quit(result)
