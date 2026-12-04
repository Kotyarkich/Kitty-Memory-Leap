extends Node3D

const AUTHOR := "KotyarkichDev"
const CREAM := Color("#f3e5ce")
const MINT := Color("#8ddacb")
const GOLD := Color("#dcaf81")
const DIM := Color("#a7b8c4")
const MenuWorld := preload("res://menu_world.gd")

var stage: MenuWorld
var canvas: CanvasLayer
var splash: ColorRect
var status: Label
var settings: VBoxContainer
var menu: VBoxContainer

func _ready() -> void:
	get_window().title = "Kitty: Memory Leap — by " + AUTHOR
	stage = MenuWorld.new()
	add_child(stage)
	_make_interface()
	var args := OS.get_cmdline_user_args()
	if "--smoke-test" in args:
		var valid: bool = (stage.camera is Camera3D and stage.cat is Sprite3D
			and stage.environment.glow_enabled and stage.optics.dof_blur_far_enabled
			and get_window().title.ends_with(AUTHOR)
			and InputMap.has_action("jump") and not InputMap.action_get_events("jump").is_empty())
		if valid:
			print("Godot bootstrap scene and attribution OK")
		get_tree().quit(0 if valid else 1)
		return
	for arg in args:
		if arg.begins_with("--capture="):
			stage.fixed_camera = true
			_capture(arg.trim_prefix("--capture="))
			return
	_show_splash()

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

func _button(parent: VBoxContainer, caption: String, action: Callable) -> Button:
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
	_label(ui, "М У Р Л Ы К О С   /   А Р Х И В", 9, MINT, Vector2(38,44))
	_label(ui, "KITTY:", 21, GOLD, Vector2(37,66))
	var title := _label(ui, "MEMORY LEAP", 34, CREAM, Vector2(36,91))
	title.add_theme_color_override("font_shadow_color",Color("#080e17"))
	title.add_theme_constant_override("shadow_offset_y",2)
	_label(ui, "СИГНАЛ ИЗ ГЛУБИНЫ", 12, DIM, Vector2(39,143))
	menu = VBoxContainer.new()
	menu.position = Vector2(38,177)
	menu.add_theme_constant_override("separation", 6)
	ui.add_child(menu)
	var first := _button(menu,"Рабочий стол", _show_slice_info)
	_button(menu,"Настройки видео", _show_settings)
	_button(menu,"Выйти", get_tree().quit)
	status = _label(ui, "", 11, MINT, Vector2(39,291))
	_label(ui, "© 2026 KotyarkichDev   /   1.0.0-dev", 10, DIM, Vector2(39,329))
	_label(ui, "РАБОЧИЙ СТОЛ", 9, GOLD, Vector2(508,328))
	first.grab_focus()

func _show_slice_info() -> void:
	status.text = "Проходимый пролог появится на этапе Э4."

func _show_settings() -> void:
	menu.visible = false
	status.text = ""
	if settings == null:
		settings = VBoxContainer.new()
		settings.position = menu.position
		settings.add_theme_constant_override("separation",6)
		menu.get_parent().add_child(settings)
		_button(settings,"Свечение", func(): stage.environment.glow_enabled = not stage.environment.glow_enabled)
		_button(settings,"Глубина резкости", func():
			stage.optics.dof_blur_far_enabled = not stage.optics.dof_blur_far_enabled
			stage.optics.dof_blur_near_enabled = stage.optics.dof_blur_far_enabled)
		_button(settings,"Назад", func():
			settings.hide()
			menu.show()
			menu.get_child(0).grab_focus())
	settings.show()
	settings.get_child(0).grab_focus()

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
