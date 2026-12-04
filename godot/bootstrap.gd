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
var settings: VBoxContainer
var menu: VBoxContainer
var run: Run
var key_action := ""

func _ready() -> void:
	get_window().title = "Kitty: Memory Leap — by " + AUTHOR
	stage = MenuWorld.new()
	add_child(stage)
	_make_interface()
	_apply_options()
	var args := OS.get_cmdline_user_args()
	if "--smoke-test" in args:
		var valid: bool = (stage.camera is Camera3D and stage.cat is Sprite3D
			and stage.camera.fov == 35.0
			and get_window().title.ends_with(AUTHOR)
			and InputMap.has_action("jump") and not InputMap.action_get_events("jump").is_empty())
		if valid:
			print("Godot bootstrap scene and attribution OK")
		get_tree().quit(0 if valid else 1)
		return
	for arg in args:
		if arg == "--slice-test" and OS.has_feature("editor"):
			_start_run()
			await preload("res://tests/slice_smoke.gd").run(self, run)
			return
		if arg.begins_with("--capture="):
			stage.fixed_camera = true
			_capture(arg.trim_prefix("--capture="))
			return
		if arg.begins_with("--capture-desktop=") or arg.begins_with("--capture-arena="):
			SliceProfile.progress = SliceProfile.EMPTY_SLOT.duplicate()
			_start_run()
			run._finish_story()
			if arg.begins_with("--capture-arena="):
				run._open_room(true)
				run._resume("boss")
			_capture(arg.get_slice("=",1))
			return
	_show_splash()
	DiscordRPC.configure(int(SliceProfile.settings.presence))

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
	button.pressed.connect(action)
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
	_label(ui, _tr("СИГНАЛ ИЗ ГЛУБИНЫ", "THE SIGNAL BELOW"), 12, DIM, Vector2(39,143))
	menu = VBoxContainer.new()
	menu.position = Vector2(38,177)
	menu.add_theme_constant_override("separation", 6)
	ui.add_child(menu)
	var title_play := _tr("Продолжить", "Continue") if SliceProfile.progress.letter else _tr("Рабочий стол", "Desktop")
	var first := _button(menu,title_play, _start_run)
	_button(menu,_tr("Настройки", "Settings"), _show_settings)
	_button(menu,_tr("Выйти", "Quit"), get_tree().quit)
	status = _label(ui, "", 11, MINT, Vector2(39,291))
	_label(ui, "© 2026 KotyarkichDev   /   " + str(ProjectSettings.get_setting("application/config/version")), 10, DIM, Vector2(39,329))
	_label(ui, _tr("РАБОЧИЙ СТОЛ","DESKTOP"), 9, GOLD, Vector2(508,328))
	first.grab_focus()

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
	menu.get_child(0).text = _tr("Продолжить", "Continue") if SliceProfile.progress.letter else _tr("Рабочий стол", "Desktop")
	menu.get_child(0).grab_focus()

func _show_settings() -> void:
	menu.visible = false
	status.text = ""
	if is_instance_valid(settings):
		settings.hide()
		settings.queue_free()
	settings = VBoxContainer.new()
	settings.position = Vector2(38,162)
	settings.add_theme_constant_override("separation",4)
	menu.get_parent().add_child(settings)
	var slots := _tr("Ячейка ", "Slot ") + str(SliceProfile.slot)
	var audio := _tr("Громкость ", "Volume ") + str(SliceProfile.settings.volume) + "%"
	var sizes := ["960 × 540", "1280 × 720", "1600 × 900"]
	_row([[_toggle_caption("glow", _tr("Свечение", "Bloom")), func(): _toggle("glow")],
		[_toggle_caption("dof", "DOF"), func(): _toggle("dof")],
		[_toggle_caption("ssao", "SSAO"), func(): _toggle("ssao")]])
	_row([[audio, func(): _cycle("volume",25,125)], [sizes[int(SliceProfile.settings.resolution)], func(): _cycle("resolution",1,3)],
		[_tr("Язык · RU", "Language · EN"), _change_language]])
	_row([[_key_caption("jump", _tr("Прыжок", "Jump")), func(): _await_key("jump")],
		[_key_caption("shoot", _tr("Выстрел", "Fire")), func(): _await_key("shoot")],
		[slots, _choose_slot]])
	var discord_modes := [_tr("Выкл.", "Off"), _tr("Базовое", "Basic"), _tr("Подробно", "Detailed")]
	_row([["Discord · " + discord_modes[int(SliceProfile.settings.presence)], func(): _cycle("presence",1,3)],
		[_tr("Назад", "Back"), func():
		settings.hide()
		menu.show()
		menu.get_child(0).grab_focus()]])
	settings.get_child(0).get_child(0).grab_focus()

func _row(options: Array) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 5)
	settings.add_child(row)
	for option in options:
		var button := _button(row, option[0], option[1])
		button.custom_minimum_size = Vector2(146, 31)

func _toggle_caption(key: String, caption: String) -> String:
	return caption + ("  ●" if SliceProfile.settings[key] else "  ○")

func _toggle(key: String) -> void:
	SliceProfile.settings[key] = not SliceProfile.settings[key]
	_save_options()

func _cycle(key: String, step: int, limit: int) -> void:
	SliceProfile.settings[key] = (int(SliceProfile.settings[key])+step) % limit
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

func _choose_slot() -> void:
	SliceProfile.load_slot(SliceProfile.slot % 3 + 1)
	_rebuild_menu()

func _rebuild_menu() -> void:
	canvas.hide()
	canvas.queue_free()
	settings = null
	_make_interface()
	_show_settings()

func _key_caption(action: String, caption: String) -> String:
	return caption + " · " + OS.get_keycode_string(int(SliceProfile.settings[action]))

func _await_key(action: String) -> void:
	key_action = action
	status.position.y = 311
	status.text = _tr("Нажмите новую клавишу. Esc — отмена.", "Press a new key. Esc cancels.")
	for row in settings.get_children():
		for button in row.get_children():
			button.disabled = true

func _input(event: InputEvent) -> void:
	if key_action.is_empty() or not event is InputEventKey or not event.pressed or event.echo:
		return
	get_viewport().set_input_as_handled()
	var code: Key = event.physical_keycode
	if code not in [KEY_ESCAPE, KEY_ENTER, KEY_KP_ENTER, KEY_A, KEY_D, KEY_E, KEY_R, KEY_S, KEY_X, KEY_LEFT, KEY_RIGHT]:
		var other := "shoot" if key_action == "jump" else "jump"
		if code != int(SliceProfile.settings[other]) and not (key_action == "shoot" and code == KEY_SPACE):
			SliceProfile.settings[key_action] = code
			SliceProfile.set_key(key_action, KEY_SPACE if key_action == "jump" else KEY_NONE)
			SliceProfile.save_settings()
	key_action = ""
	_show_settings()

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
