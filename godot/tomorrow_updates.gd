extends Node

signal changed

const REPO := "Kotyarkich/Kitty-Memory-Leap"
const CHANNEL := "godot-2.5d-v"
const INSTALLER := "KittyMemoryLeap2.5DInstaller.exe"
const PORTABLE := "KittyMemoryLeap2.5D-Windows.zip"
const API := "https://api.github.com/repos/" + REPO + "/releases?per_page=50"
const PAGE := "https://github.com/" + REPO + "/releases/tag/"

var state := ""
var message_ru := ""
var message_en := ""
var version := ""
var release: Dictionary = {}
var http: HTTPRequest
var update_file := ""

func _ready() -> void:
	http = HTTPRequest.new()
	http.use_threads = true
	add_child(http)
	var interval := Timer.new()
	interval.wait_time = 1800.0
	interval.timeout.connect(func():
		if SliceProfile.settings.auto_update and state not in ["available","checking","downloading"]:
			check())
	add_child(interval)
	interval.start()

func check() -> void:
	if state in ["checking","downloading"]:
		return
	if OS.get_name() != "Windows" or OS.has_feature("editor"):
		_result("error","Проверка доступна в Windows-сборке.","Update checks are available in the Windows build.")
		return
	_result("checking","Проверяем GitHub…","Checking GitHub…")
	http.timeout = 12.0
	http.body_size_limit = 6 * 1024 * 1024
	http.download_file = ""
	http.request_completed.connect(_checked, CONNECT_ONE_SHOT)
	if http.request(API, ["Accept: application/vnd.github+json","User-Agent: A-Letter-Dated-Tomorrow"]) != OK:
		http.request_completed.disconnect(_checked)
		_failed_check()

func _checked(result: int, code: int, _headers: PackedStringArray, bytes: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		_failed_check()
		return
	release = select_release(JSON.parse_string(bytes.get_string_from_utf8()), current_version())
	if release.is_empty():
		_result("current","Установлена последняя версия.","You have the latest version.")
		return
	version = release.tag_name.trim_prefix(CHANNEL)
	_result("available","Доступна версия " + version,"Version " + version + " is available")

func current_version() -> String:
	return str(ProjectSettings.get_setting("application/config/version"))

func select_release(response: Variant, current: String) -> Dictionary:
	if not response is Array:
		return {}
	var best: Dictionary = {}
	var last := _version_number(current)
	for item in response:
		if not item is Dictionary or item.get("draft",true):
			continue
		var tag := str(item.get("tag_name",""))
		if not tag.begins_with(CHANNEL):
			continue
		var value := _version_number(tag.trim_prefix(CHANNEL))
		if value <= last or _asset(item, INSTALLER).is_empty():
			continue
		last = value
		best = item
	return best

func _version_number(text: String) -> int:
	var parts := text.split(".")
	if parts.size() != 3:
		return -1
	var value := 0
	for part in parts:
		if not part.is_valid_int() or int(part) < 0 or int(part) > 999 or str(int(part)) != part:
			return -1
		value = value * 1000 + int(part)
	return value

func _asset(item: Dictionary, name: String) -> Dictionary:
	var assets: Variant = item.get("assets",[])
	if not assets is Array:
		return {}
	for asset in assets:
		if asset is Dictionary and asset.get("name") == name:
			var expected := "https://github.com/%s/releases/download/%s/%s" % [REPO,item.tag_name,name]
			if asset.get("browser_download_url") == expected:
				return asset
	return {}

func install() -> void:
	if state != "available":
		return
	var game := OS.get_executable_path().get_base_dir()
	var install_dir := game.get_base_dir()
	var packed := game.get_file().to_lower() == "game" and FileAccess.file_exists(install_dir.path_join("unins000.exe"))
	if not packed:
		var zip := _asset(release, PORTABLE)
		OS.shell_open(zip.get("browser_download_url",PAGE + release.tag_name))
		return
	var asset := _asset(release, INSTALLER)
	var digest := str(asset.get("digest",""))
	var size := int(asset.get("size",0))
	var sha256 := RegEx.create_from_string("^sha256:[a-f0-9]{64}$")
	if sha256.search(digest) == null or size <= 0 or size > 350 * 1024 * 1024:
		OS.shell_open(PAGE + release.tag_name)
		return
	var cache := "user://updates"
	if DirAccess.make_dir_recursive_absolute(cache) != OK:
		_failed_install()
		return
	update_file = cache.path_join("Tomorrow-%s-%d.exe" % [version,OS.get_process_id()])
	http.download_file = update_file
	http.timeout = 180.0
	http.body_size_limit = size
	_result("downloading","Загружаем обновление…","Downloading update…")
	var done := _downloaded.bind(digest.trim_prefix("sha256:"),size,install_dir)
	http.request_completed.connect(done, CONNECT_ONE_SHOT)
	if http.request(asset.browser_download_url) != OK:
		http.request_completed.disconnect(done)
		_failed_install()

func _downloaded(result: int, code: int, _headers: PackedStringArray, _bytes: PackedByteArray, digest: String, size: int, dir: String) -> void:
	var file := FileAccess.open(update_file,FileAccess.READ)
	var count := file.get_length() if file != null else -1
	file = null
	if result != HTTPRequest.RESULT_SUCCESS or code != 200 or count != size or FileAccess.get_sha256(update_file) != digest:
		_failed_install()
		return
	var installer := ProjectSettings.globalize_path(update_file)
	if OS.create_process(installer, ["/GAMEUPDATE","/DIR=" + dir]) < 0:
		_failed_install()
		return
	get_tree().quit()

func _failed_check() -> void:
	_result("error","GitHub недоступен. Можно повторить позже.","GitHub is unavailable. Try again later.")

func _failed_install() -> void:
	if not update_file.is_empty():
		DirAccess.remove_absolute(update_file)
	_result("available","Обновление не установилось. Можно повторить.","Update failed. You can try again.")

func _result(next: String, ru: String, en: String) -> void:
	state = next
	message_ru = ru
	message_en = en
	changed.emit()
