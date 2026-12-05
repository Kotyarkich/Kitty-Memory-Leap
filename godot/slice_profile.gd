extends Node

signal achievement_unlocked(title: String)

const SETTINGS_PATH := "user://settings.json"
const ACHIEVEMENTS_PATH := "user://achievements.json"
const ACHIEVEMENTS := {
	"intro_seen": ["Первый сигнал","First Signal"],
	"letter": ["Письмо из завтра","Letter from Tomorrow"],
	"won": ["Резонатор услышан","Resonator Heard"],
	"mail_delivered": ["Доставлено лично","Hand Delivered"],
	"memory": ["Остаться в памяти","Remembered"],
	"nico_delivered": ["Доставлено на 42","Delivered to 42"],
	"relics_complete": ["То, что осталось","What Remains"],
	"atlas_won": ["Смена маршрута","A Different Route"],
	"campaign_completed": ["Завтра, 07:41","Tomorrow at 07:41"],
}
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
const EMPTY_SLOT := {"version": 1, "checkpoint": "tutorial", "intro_seen": false, "letter": false, "won": false, "deaths": 0,
	"mail_route": "", "mail_delivered": false, "memory": "", "relics": [], "relics_complete": false,
	"ruins_blocked": false, "expedition_bosses": [],
	"cargo_return": "buffer", "cargo_checkpoint": "cargo", "nico_delivered": false, "city_route": "", "atlas_won": false, "reserve": false, "ending": ""}

var settings := DEFAULTS.duplicate()
var progress := EMPTY_SLOT.duplicate(true)
var slot := 1
var achievements: Dictionary = {}
var interface_audio: AudioStreamPlayer
var interface_clips: Dictionary = {}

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
	achievements = _read(ACHIEVEMENTS_PATH)
	for index in range(1,4):
		_update_achievements(slot_data(index),false)
	if DisplayServer.get_name() != "headless":
		_prepare_interface_audio()
	load_slot(int(settings.slot))

func _prepare_interface_audio() -> void:
	interface_audio = AudioStreamPlayer.new()
	interface_audio.bus = &"Effects"
	interface_audio.max_polyphony = 3
	add_child(interface_audio)
	var tones := {"focus": [465,0.039], "confirm": [720,0.071], "back": [295,0.080], "achievement": [930,0.20]}
	for cue in tones:
		var tone: Array = tones[cue]
		var count := int(22050 * float(tone[1]))
		var samples := PackedByteArray()
		samples.resize(count*2)
		for i in range(count):
			var progress_fraction := float(i)/count
			var envelope := minf(progress_fraction*30.0,1.0)*pow(1.0-progress_fraction,2.0)
			samples.encode_s16(i*2,int(2400*envelope*sin(TAU*float(tone[0])*i/22050.0)))
		var clip := AudioStreamWAV.new()
		clip.format = AudioStreamWAV.FORMAT_16_BITS
		clip.mix_rate = 22050
		clip.data = samples
		interface_clips[cue] = clip

func play_interface(cue: String) -> void:
	if is_instance_valid(interface_audio) and interface_clips.has(cue):
		interface_audio.stream = interface_clips[cue]
		interface_audio.play()

func achievement_title(id: String) -> String:
	return local(ACHIEVEMENTS[id][0],ACHIEVEMENTS[id][1])

func _update_achievements(data: Dictionary, notify: bool) -> void:
	var unlocked: Array[String] = []
	for id in ACHIEVEMENTS:
		var value: Variant = data.get(id,false)
		var granted: bool = (value is bool and bool(value)) or (value is String and not value.is_empty())
		if granted and not achievements.has(id):
			achievements[id] = true
			unlocked.append(id)
	if not unlocked.is_empty():
		_write(ACHIEVEMENTS_PATH,achievements)
		if notify:
			for id in unlocked:
				achievement_unlocked.emit(achievement_title(id))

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
	progress = EMPTY_SLOT.duplicate(true)
	var data := slot_data(slot)
	if data.get("version") == 1:
		progress.merge(data, true)
		if progress.won and progress.checkpoint == "arena":
			progress.checkpoint = "post"

func slot_data(index: int) -> Dictionary:
	var data := _read(_slot_path(index))
	return data if data.get("version") == 1 else {}

func has_slot(index: int) -> bool:
	return FileAccess.file_exists(_slot_path(index))

func reset_slot(index: int) -> bool:
	if index != slot:
		return false
	var fresh := EMPTY_SLOT.duplicate(true)
	DirAccess.make_dir_recursive_absolute(SLOT_DIR)
	if not _write(_slot_path(index), fresh):
		return false
	progress = fresh
	return true

func save_settings() -> bool:
	return _write(SETTINGS_PATH, settings)

func save_slot() -> bool:
	DirAccess.make_dir_recursive_absolute(SLOT_DIR)
	if not _write(_slot_path(slot), progress):
		return false
	_update_achievements(progress,true)
	return true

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
