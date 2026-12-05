extends Node

const SETTINGS_PATH := "user://settings.json"
const SLOT_DIR := "user://saves"
const DEFAULTS := {"lang": "ru", "glow": true, "dof": true, "ssao": true, "volume": 75,
	"resolution": 1, "presence": 2, "fullscreen": false, "auto_update": true, "slot": 1,
	"vsync": true, "fps_limit": 0, "render_scale": 1, "msaa": 1,
	"music": 80, "effects": 90, "dialogue": 90, "mute": false,
	"hold_fire": true, "shake": true, "instant_text": false, "text_speed": 1,
	"jump": KEY_Z, "shoot": -MOUSE_BUTTON_LEFT, "move_left": KEY_A, "move_right": KEY_D,
	"interact": KEY_E, "restart": KEY_R}
const CONTROLS := ["move_left","move_right","jump","shoot","interact","restart"]
const ALTERNATES := {"move_left":KEY_LEFT,"move_right":KEY_RIGHT,"jump":KEY_SPACE}
const EMPTY_SLOT := {"version": 1, "checkpoint": "tutorial", "intro_seen": false, "letter": false, "won": false, "deaths": 0, "mail_route": "", "mail_delivered": false, "memory": ""}

var settings := DEFAULTS.duplicate()
var progress := EMPTY_SLOT.duplicate()
var slot := 1

func _ready() -> void:
	for bus_name in ["Music","Effects","Dialogue"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count-1,bus_name)
	var saved := _read(SETTINGS_PATH)
	settings.merge(saved, true)
	settings.erase("dash")
	settings.erase("dash_enabled")
	if not saved.has("fullscreen") and int(settings.shoot) == KEY_C:
		settings.shoot = -MOUSE_BUTTON_LEFT
	for action in CONTROLS:
		set_key(action)
	apply()
	load_slot(int(settings.slot))

func local(ru: String, en: String) -> String:
	return en if settings.lang == "en" else ru

func apply() -> void:
	_set_volume("Master", "volume")
	_set_volume("Music", "music")
	_set_volume("Effects", "effects")
	_set_volume("Dialogue", "dialogue")
	AudioServer.set_bus_mute(0, settings.mute or int(settings.volume) <= 0)
	Engine.max_fps = [0,30,60,120][clampi(int(settings.fps_limit),0,3)] if DisplayServer.get_name() != "headless" else 0
	if DisplayServer.get_name() != "headless":
		var sizes := [Vector2i(960, 540), Vector2i(1280, 720), Vector2i(1600, 900)]
		var window := get_window()
		window.scaling_3d_scale = [0.75,1.0,1.25][clampi(int(settings.render_scale),0,2)]
		window.msaa_3d = [Viewport.MSAA_DISABLED,Viewport.MSAA_2X,Viewport.MSAA_4X][clampi(int(settings.msaa),0,2)]
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if settings.vsync else DisplayServer.VSYNC_DISABLED)
		var mode := Window.MODE_FULLSCREEN if settings.fullscreen else Window.MODE_WINDOWED
		if window.mode != mode:
			window.mode = mode
		if mode == Window.MODE_WINDOWED:
			window.size = sizes[clampi(int(settings.resolution), 0, 2)]

func _set_volume(bus_name: String, setting: String) -> void:
	var index := AudioServer.get_bus_index(bus_name)
	var value := float(settings[setting])
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(0.001,value/100.0)))
	AudioServer.set_bus_mute(index,value <= 0)

func set_key(action: String) -> void:
	InputMap.action_erase_events(action)
	var main := int(settings[action])
	var fallback := int(ALTERNATES.get(action, KEY_NONE))
	for code in [main, fallback]:
		if code == KEY_NONE:
			continue
		if code < 0:
			var mouse := InputEventMouseButton.new()
			mouse.button_index = -code
			InputMap.action_add_event(action, mouse)
		else:
			var key := InputEventKey.new()
			key.physical_keycode = code
			InputMap.action_add_event(action, key)

func binding_name(action: String) -> String:
	var code := int(settings[action])
	if code >= 0:
		return OS.get_keycode_string(code)
	match -code:
		MOUSE_BUTTON_LEFT: return local("ЛКМ", "LMB")
		MOUSE_BUTTON_RIGHT: return local("ПКМ", "RMB")
		MOUSE_BUTTON_MIDDLE: return local("СКМ", "MMB")
		MOUSE_BUTTON_XBUTTON1: return local("Кнопка мыши 4", "Mouse 4")
		MOUSE_BUTTON_XBUTTON2: return local("Кнопка мыши 5", "Mouse 5")
	return local("Мышь", "Mouse")

func load_slot(index: int) -> void:
	slot = clampi(index, 1, 3)
	progress = EMPTY_SLOT.duplicate()
	var data := slot_data(slot)
	if data.get("version") == 1:
		progress.merge(data, true)
		if progress.won and progress.checkpoint == "arena":
			progress.checkpoint = "post"

func slot_data(index: int) -> Dictionary:
	var data := _read(_slot_path(index))
	return data if data.get("version") == 1 else {}

func save_settings() -> bool:
	return _write(SETTINGS_PATH, settings)

func save_slot() -> bool:
	DirAccess.make_dir_recursive_absolute(SLOT_DIR)
	return _write(_slot_path(slot), progress)

func _slot_path(index: int) -> String:
	return "%s/slot_%d.json" % [SLOT_DIR, index]

func _read(path: String) -> Dictionary:
	var text := FileAccess.get_file_as_string(path)
	var value: Variant = JSON.parse_string(text) if not text.is_empty() else null
	return value if value is Dictionary else {}

func _write(path: String, value: Dictionary) -> bool:
	var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if file == null:
		return false
	file.store_string(JSON.stringify(value))
	var ok := file.get_error() == OK
	file.close()
	return ok and DirAccess.rename_absolute(path + ".tmp", path) == OK
