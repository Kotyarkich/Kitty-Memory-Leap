extends Node

const SETTINGS_PATH := "user://settings.json"
const SLOT_DIR := "user://saves"
const DEFAULTS := {"lang": "ru", "glow": true, "dof": true, "ssao": true, "volume": 75, "resolution": 1, "presence": 2, "jump": KEY_Z, "shoot": KEY_C}
const EMPTY_SLOT := {"version": 1, "checkpoint": "desktop", "letter": false, "won": false, "deaths": 0}

var settings := DEFAULTS.duplicate()
var progress := EMPTY_SLOT.duplicate()
var slot := 1

func _ready() -> void:
	settings.merge(_read(SETTINGS_PATH), true)
	set_key("jump", KEY_SPACE)
	set_key("shoot")
	apply()
	load_slot(1)

func local(ru: String, en: String) -> String:
	return en if settings.lang == "en" else ru

func apply() -> void:
	var master := AudioServer.get_bus_index("Master")
	AudioServer.set_bus_volume_db(master, linear_to_db(maxf(0.001, float(settings.volume) / 100.0)))
	AudioServer.set_bus_mute(master, int(settings.volume) <= 0)
	if DisplayServer.get_name() != "headless":
		var sizes := [Vector2i(960, 540), Vector2i(1280, 720), Vector2i(1600, 900)]
		get_window().size = sizes[clampi(int(settings.resolution), 0, 2)]

func set_key(action: String, extra: Key = KEY_NONE) -> void:
	InputMap.action_erase_events(action)
	for code in [int(settings[action]), extra]:
		if code == KEY_NONE:
			continue
		var event := InputEventKey.new()
		event.physical_keycode = code
		InputMap.action_add_event(action, event)

func load_slot(index: int) -> void:
	slot = clampi(index, 1, 3)
	progress = EMPTY_SLOT.duplicate()
	var data := _read(_slot_path())
	if data.get("version") == 1:
		progress.merge(data, true)

func save_settings() -> bool:
	return _write(SETTINGS_PATH, settings)

func save_slot() -> bool:
	DirAccess.make_dir_recursive_absolute(SLOT_DIR)
	return _write(_slot_path(), progress)

func _slot_path() -> String:
	return "%s/slot_%d.json" % [SLOT_DIR, slot]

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
