extends Node

const APP_ID := "1578510303627321507"
const PAGE := "https://kotyarkichdev.itch.io/kitty-memory-leap"

var mode := 0
var context := "menu"
var deaths := 0
var started := int(Time.get_unix_time_from_system())
var bridge_pid := -1
var state_path := "user://discord_%d.json" % OS.get_process_id()

func configure(value: int) -> void:
	mode = value
	if mode == 0 and bridge_pid < 0 and not FileAccess.file_exists(state_path):
		return
	_publish()
	if mode > 0 and bridge_pid < 0 and OS.get_name() == "Windows" and not OS.has_feature("editor"):
		var helper := OS.get_executable_path().get_base_dir().path_join("KittyDiscordPresence.exe")
		if FileAccess.file_exists(helper) and FileAccess.file_exists(state_path):
			bridge_pid = OS.create_process(helper, [APP_ID, str(OS.get_process_id()), ProjectSettings.globalize_path(state_path)])

func update_state(value: String, count: int = 0) -> void:
	context = value
	deaths = count
	if mode > 0:
		_publish()

func _publish() -> void:
	var activity: Variant = null
	if mode > 0:
		activity = {"type":0, "timestamps":{"start":started},
			"buttons":[{"label":SliceProfile.local("Скачать игру", "Download game"),"url":PAGE}]}
	if mode == 2:
		var phrases := {
			"menu": ["В главном меню","In the main menu"],
			"tutorial": ["Осваивает Рабочий стол","Learning the Desktop"],
			"post": ["Выбирает адрес письма","Choosing an address"],
			"post_delivery": ["Доставляет письмо","Delivering a letter"],
			"buffer": ["Ищет пропавшие имена","Looking for lost names"],
			"desktop": ["Исследует Рабочий стол","Exploring the Desktop"],
			"boss": ["Босс: Резонатор","Boss: Resonator"],
			"story": ["Смотрит катсцену","Watching a cutscene"],
			"victory": ["Победил Резонатора","Defeated the Resonator"],
			"achievement": ["Резонатор услышан","Resonator heard"],
			"death": ["Смертей: %d" % deaths,"Deaths: %d" % deaths],
			"pause": ["На паузе","Paused"]}
		var text: Array = phrases.get(context,phrases.menu)
		activity.details = SliceProfile.local("Глава 1 · Рабочий стол", "Chapter 1 · The Desktop") if context != "menu" else text[0 if SliceProfile.settings.lang == "ru" else 1]
		if context in ["post","post_delivery"]:
			activity.details = SliceProfile.local("Глава 2 · Почта без адресов","Chapter 2 · Dead Letter Office")
		elif context == "buffer":
			activity.details = SliceProfile.local("Глава 3 · Буфер ожидания","Chapter 3 · Waiting Buffer")
		if context != "menu":
			activity.state = SliceProfile.local(text[0],text[1])
	var file := FileAccess.open(state_path+".tmp", FileAccess.WRITE)
	if file == null:
		return
	file.store_string(JSON.stringify({"activity":activity}))
	file.close()
	DirAccess.rename_absolute(state_path+".tmp", state_path)

func _exit_tree() -> void:
	DirAccess.remove_absolute(state_path)
