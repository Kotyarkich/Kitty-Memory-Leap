extends "res://menu_world.gd"

const Cat := preload("res://archive_cat.gd")
const BossTexture := preload("res://assets/resonator.png")

var player: Cat
var room: Node3D
var signal_light: OmniLight3D
var letter: Sprite3D
var cursor: MeshInstance3D
var boss: Sprite3D
var gate: MeshInstance3D
var grid: GridMap
var camera_target := Vector3.ZERO
var kick := 0.0
var arena := false
var tutorial := false
var contacts: Array[MeshInstance3D] = []
var shutters: Array[AnimatableBody3D] = []
var relay: MeshInstance3D
var terminal: MeshInstance3D
var training_spawn := Vector3(-1.9,0.42,0)

func _ready() -> void:
	_make_camera()
	optics.dof_blur_far_distance = 13.5
	optics.dof_blur_near_distance = 7.5
	_make_cat()
	player = Cat.new()
	add_child(player)
	cat.reparent(player, false)
	cat.position = Vector3(0, -0.04, 0)
	cat.pixel_size = 0.041
	player.sprite = cat

func build_room(is_arena: bool, is_tutorial: bool = false) -> void:
	arena = is_arena
	tutorial = is_tutorial
	contacts.clear()
	shutters.clear()
	optics.dof_blur_far_distance = 16.65 if arena else 11.65
	if is_instance_valid(room):
		remove_child(room)
		room.queue_free()
	room = Node3D.new()
	add_child(room)
	var path := "res://data/resonator.json" if arena else "res://data/desktop.json"
	var level: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	grid = GridMap.new()
	grid.cell_size = Vector3(0.5, 0.35, 0.1)
	room.add_child(grid)
	var panel := _surface(Color("#24364b") if arena else Color("#28374b"))
	var trim := _surface(Color("#4be9de") if arena else Color("#ffbf84"), 0.85)
	if tutorial:
		_build_tutorial(panel, trim)
		_build_depth()
		player.reset_at(training_spawn)
		camera_target = Vector3(0.8,1.35,0)
		return
	for platform: Dictionary in level.platforms:
		_platform(platform, panel, trim)
	_wall(8.3 if arena else 20.8)
	_wall(-8.3 if arena else -3.05)
	if arena:
		boss = _billboard(BossTexture, Vector3(3.7, 2.75, 0), 0.030)
	else:
		letter = _billboard(_letter_texture(), Vector3(float(level.letter[0]), float(level.letter[1]) + 0.32, 0), 0.044)
		var exit_x := float(level.exit[0])
		gate = _mesh(Vector3(exit_x, 0.99, -0.44), Vector3(1.30, 2.0, 0.11), _surface(Color("#366c69"),0.65))
		_box_label("▲", Vector3(exit_x,1.2,-0.369), Color("#fff2d7"))
		cursor = _mesh(Vector3(-0.9, 0.95, 0.25), Vector3(0.21, 0.21, 0.12), trim)
		cursor.rotation.z = PI / 4.0
	_build_depth()
	player.reset_at(Vector3(-5.9 if arena else -1.9, 0.42, 0))
	camera_target = Vector3(0 if arena else 0.8, 1.8, 0)

func _build_tutorial(panel: Material, trim: Material) -> void:
	_wall(-3.05)
	_wall(24.5)
	for pieces in [
		[0.2,-0.35,6.6,"BOOT"],
		[5.0,-0.95,3.2,"RECOVERY"],
		[7.4,0.18,2.4,"CACHE"],
		[10.8,1.19,2.7,"BUFFER"],
		[15.7,0.08,5.9,"RELAY"],
		[21.6,0.08,5.7,"OUTBOX"]
	]:
		_platform({"x":pieces[0],"y":pieces[1],"width":pieces[2],"name":pieces[3]},panel,trim)
	var teal := _surface(Color("#80eabc"),1.2)
	terminal = _mesh(Vector3(1.7,0.66,-0.31), Vector3(0.92,0.73,0.25), panel)
	_mesh(Vector3(1.7,0.70,-0.174),Vector3(0.69,0.38,0.026),teal)
	_box_label("01",Vector3(1.7,0.69,-0.151),Color("#102339"))
	_mesh(Vector3(0.0,0.09,0.0),Vector3(0.55,0.18,0.64),panel).rotation.z = 0.08
	for n in range(2):
		var shutter := AnimatableBody3D.new()
		var hitbox := BoxShape3D.new()
		hitbox.size = Vector3(0.30, 1.4, 0.85)
		var collider := CollisionShape3D.new()
		collider.shape = hitbox
		shutter.add_child(collider)
		room.add_child(shutter)
		var frame := _mesh(Vector3.ZERO,hitbox.size,panel)
		frame.reparent(shutter,false)
		var light := _mesh(Vector3(0,0,0.46),Vector3(0.08,1.20,0.04),trim)
		light.reparent(shutter,false)
		shutter.position = Vector3(13.0,1.16+2.6*n,0.0)
		shutters.append(shutter)
	for at in [Vector3(16.6,1.16,0), Vector3(17.9,2.82,0), Vector3(19.0,1.91,0)]:
		var contact := _mesh(at,Vector3(0.40,0.40,0.17),teal)
		contact.rotation.z = PI / 4
		_mesh(at + Vector3(0,0,-0.42),Vector3(0.58,0.58,0.31),panel).rotation.z = PI / 4
		contacts.append(contact)
	relay = _mesh(Vector3(19.25,2.04,0),Vector3(0.26,3.17,0.83),trim)
	# Flight is blocked by the energized relay until all contacts have been hit.
	var gate_body := StaticBody3D.new()
	var gate_col := CollisionShape3D.new()
	var gate_shape := BoxShape3D.new()
	gate_shape.size = Vector3(0.3,10.0,0.94)
	gate_col.shape = gate_shape
	gate_body.add_child(gate_col)
	relay.add_child(gate_body)
	_box_label("01",Vector3(23.4,1.41,-0.38),Color("#fff2d7"))

func open_training_relay() -> void:
	if is_instance_valid(relay):
		relay.queue_free()

func _platform(spec: Dictionary, panel: Material, trim: Material) -> void:
	var at := Vector3(float(spec.x), float(spec.y), 0)
	var size := Vector3(float(spec.width), 0.7, 1.05)
	var body := StaticBody3D.new()
	body.position = at
	room.add_child(body)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	body.add_child(col)
	_mesh(at, size, panel)
	_mesh(at + Vector3(0, 0.29, 0.54), Vector3(size.x - 0.05, 0.065, 0.025), trim)
	_box_label(str(spec.name), at + Vector3(-size.x * 0.32, -0.06, 0.538), Color("#b9c9d3"))
	if grid.mesh_library == null:
		var library := MeshLibrary.new()
		library.create_item(0)
		if render_meshes:
			var tile := BoxMesh.new()
			tile.size = Vector3(0.08, 0.06, 0.025)
			tile.material = trim
			library.set_item_mesh(0, tile)
		grid.mesh_library = library
	for i in range(int(size.x * 0.60)):
		grid.set_cell_item(grid.local_to_map(at + Vector3(size.x * 0.28 - i*0.5, -0.16, 0.58)), 0)

func _wall(x: float) -> void:
	var body := StaticBody3D.new()
	body.position = Vector3(x, 1.5, 0)
	room.add_child(body)
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.24,10,1)
	var col := CollisionShape3D.new()
	col.shape = shape
	body.add_child(col)
	_mesh(Vector3(x,1.5,-0.33), Vector3(0.28,10,0.42), _surface(Color("#142436")))

func _build_depth() -> void:
	var steel := _surface(Color("#162536"))
	var face := _surface(Color("#3b555e"))
	var lamp := _surface(Color("#70ceca") if arena else Color("#ffc287"), 1.7)
	_mesh(Vector3(7, 2.7, -11), Vector3(44,18,0.55), steel)
	for n in range(22):
		var x := n * 1.95 - 13.0
		var h := 2.5 + float(n*17%11)*0.45
		_mesh(Vector3(x,h*0.2,-8.6),Vector3(1.55,h,1.8),steel)
		_mesh(Vector3(x,h*0.2,-7.62),Vector3(1.35,h*0.85,0.17),face)
		for i in range(3):
			_mesh(Vector3(x-0.36,h*0.42-0.19*i,-7.52),Vector3(0.37+0.14*(i%2),0.042,0.025),lamp)
	for n in range(10):
		var x := -10.0 + n * 4.4
		var y := 4.2 + sin(n * 1.9) * 1.1
		_mesh(Vector3(x,y,-3.4),Vector3(2.61,1.5,0.19),steel).rotation.z = sin(n)*0.15
		_mesh(Vector3(x,y+0.61,-3.29),Vector3(2.38,0.072,0.03),face)
		_mesh(Vector3(x-0.7,y+0.60,-3.265),Vector3(0.55,0.025,0.021),lamp)
	for n in range(42):
		_mesh(Vector3(float((n*151)%1000) * 0.042-10,0.4+float((n*87)%400)*0.015,-7.0+float((n*43)%413)*0.013),
			Vector3.ONE * (0.014+float(n%4)*0.008), lamp)
	for n in range(9):
		_mesh(Vector3(-10+5.1*n,-1.27,3.8),Vector3(3.75,1.05,0.7),steel)
	_room_light(Vector3(-2,4,4), Color("#ffc895") if not arena else Color("#5edbd3"), 3.6, 18)
	_room_light(Vector3(14,5,3), Color("#6bf1dd"), 3.2, 16)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-48, -22, 0)
	fill.light_energy = 0.65
	fill.shadow_enabled = true
	room.add_child(fill)
	signal_light = _room_light(Vector3.ZERO, Color("#ff6758"), 0, 7)

func _room_light(at: Vector3, color: Color, energy: float, reach: float) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	room.add_child(light)
	return light

func _mesh(at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var node := _box(at, size, material)
	node.reparent(room, false)
	return node

func _box_label(value: String, at: Vector3, color: Color) -> Label3D:
	var sign_label := Label3D.new()
	sign_label.text = value
	sign_label.position = at
	sign_label.pixel_size = 0.0075
	sign_label.font_size = 26
	sign_label.outline_size = 0
	sign_label.modulate = color
	room.add_child(sign_label)
	return sign_label

func _billboard(texture: Texture2D, at: Vector3, pixel: float) -> Sprite3D:
	var sprite := Sprite3D.new()
	sprite.texture = texture
	sprite.position = at
	sprite.pixel_size = pixel
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_OPAQUE_PREPASS
	room.add_child(sprite)
	return sprite

func _letter_texture() -> ImageTexture:
	var image := Image.create(18, 13, false, Image.FORMAT_RGBA8)
	image.fill_rect(Rect2i(1, 1, 16, 11), Color("#f2d4a0"))
	image.fill_rect(Rect2i(2, 2, 14, 7), Color("#fff1c4"))
	for i in range(7):
		image.set_pixel(2+i, 2+i, Color("#8a5a51"))
		image.set_pixel(15-i, 2+i, Color("#8a5a51"))
	image.fill_rect(Rect2i(7,7,4,3),Color("#d56f61"))
	return ImageTexture.create_from_image(image)

func _process(delta: float) -> void:
	if room == null:
		return
	time += delta
	var focus_x := 0.0 if arena else clampf(player.position.x + 1.5, 0.7, 19.3 if tutorial else 16.0)
	camera_target = camera_target.lerp(Vector3(focus_x, 1.8 if arena else 1.35, 0), 1.0 - exp(-5.5*delta))
	kick = move_toward(kick, 0, delta * 1.8)
	var offset := Vector3(sin(time*83.0),sin(time*69.0),0) * kick
	camera.position = camera_target + Vector3(0, 1.37, 15.0 if arena else 10.3) + offset
	camera.look_at(camera_target + offset)
	if tutorial:
		for n in range(shutters.size()):
			shutters[n].position.y = (0.18 if n == 0 else 3.70) + (0.43 if n == 0 else -0.36) * (1.0+sin(time*1.8))
	elif not arena and is_instance_valid(letter):
		letter.position.y = 2.24 + sin(time*2.6)*0.09
		if cursor.visible:
			cursor.rotation.z += delta * 1.0
			cursor.position.y = 0.95 + sin(time*2.4) * 0.19
