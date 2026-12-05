extends "res://menu_world.gd"

const Cat := preload("res://archive_cat.gd")
const BossTexture := preload("res://assets/resonator.png")
const CampaignMaps := preload("res://campaign_maps.gd")
const CourierArt := preload("res://courier_art.gd")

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
var chapter_room := ""
var story_objects: Dictionary = {}
var story_art: Dictionary = {}
var trap_platforms: Array[Dictionary] = []
var ruin_debris: Array[MeshInstance3D] = []
var collapse_started := false
var collapse_motion: Tween
var collapse_barrier: StaticBody3D
var mira_texture: Texture2D
var nico_texture: Texture2D
var nico_portrait: Texture2D
var ferry: AnimatableBody3D
var ferry_origin := Vector3.ZERO
var ferry_travel := 0.0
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
	var image := cat.texture.get_image()
	for y in range(image.get_height()):
		for x in range(image.get_width()):
			var pixel := image.get_pixel(x,y)
			if pixel.is_equal_approx(Color("#f1e3c9")):
				image.set_pixel(x,y,Color("#a6dfc7"))
			elif pixel.is_equal_approx(Color("#e86a50")):
				image.set_pixel(x,y,Color("#d29958"))
	image.fill_rect(Rect2i(8,3,7,2),Color("#38555f"))
	image.fill_rect(Rect2i(9,2,5,1),Color("#527c84"))
	mira_texture = ImageTexture.create_from_image(image)
	var courier := CourierArt.nico_sprite()
	nico_texture = ImageTexture.create_from_image(courier)
	nico_portrait = ImageTexture.create_from_image(courier.get_region(Rect2i(0,0,24,20)))

func build_room(is_arena: bool, is_tutorial: bool = false) -> void:
	arena = is_arena
	tutorial = is_tutorial
	contacts.clear()
	shutters.clear()
	optics.dof_blur_far_distance = 16.65 if arena else 11.65
	_replace_room()
	environment.background_color = Color("#111a26")
	var path := "res://data/resonator.json" if arena else "res://data/desktop.json"
	var level: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var panel := _surface(Color("#24364b") if arena else Color("#28374b"))
	var trim := _surface(Color("#4be9de") if arena else Color("#ffbf84"), 0.85)
	_build_desktop_or_arena(level,panel,trim)

func _replace_room() -> void:
	if collapse_motion != null:
		collapse_motion.kill()
		collapse_motion = null
	story_objects.clear()
	story_art.clear()
	trap_platforms.clear()
	ruin_debris.clear()
	collapse_started = false
	collapse_barrier = null
	chapter_room = ""
	ferry = null
	if is_instance_valid(room):
		remove_child(room)
		room.queue_free()
	room = Node3D.new()
	add_child(room)
	grid = GridMap.new()
	grid.cell_size = Vector3(0.5, 0.35, 0.1)
	room.add_child(grid)

func _build_desktop_or_arena(level: Dictionary, panel: Material, trim: Material) -> void:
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

func build_story_room(id: String, route: String) -> void:
	_replace_room()
	arena = false
	tutorial = false
	chapter_room = id
	optics.dof_blur_far_distance = 12.8
	var buffer_room := id == "buffer"
	var info: Array = CampaignMaps.ROOMS.get(id,[])
	var accent := Color(info[3]) if not info.is_empty() else (Color("#8df6e0") if buffer_room else Color("#efbd81"))
	var panel_color := Color(info[2]) if not info.is_empty() else (Color("#254654") if buffer_room else Color("#4b393e"))
	var panel := _surface(panel_color)
	var trim := _surface(accent,0.9)
	var dark := _surface(panel_color.darkened(0.42))
	environment.background_color = panel_color.darkened(0.74)
	_wall(-3.1)
	_wall(22.8)
	var pieces: Array
	match id:
		"post":
			pieces = [[0,-0.35,5.8,"INBOX"],[5.0,0.05,3.4,"WINDOW 12"],[10,0.75,3.6,"MANUAL"],
				[14,0.25,3.4,"BELT"],[18.7,-0.35,5.5,"OUTBOX"]]
			_story_object("mira",Vector3(1.4,0,0),SliceProfile.local("Мира","Mira"),accent,true)
			_story_object("stamped",Vector3(5.0,0.98,0),"12",accent)
			_story_object("written",Vector3(10.0,1.67,0),"✎",accent)
		"post_delivery":
			if route == "written":
				pieces = [[0,-0.35,5.8,"BELT"],[6,0.28,2.4,"MAILBAG"],[13.5,1.05,3.6,"MANUAL"],[19.3,0.10,5.8,"DOOR"]]
			else:
				pieces = [[0,-0.35,5.8,"BELT"],[5.0,-0.05,2.5,"SORT"],[13,-0.23,3.7,"WINDOW 12"],[19.3,0.10,5.8,"DOOR"]]
			_ferry(Vector3(9.2,0.25,0),1.6,panel,trim)
			_story_object("recipient",Vector3(13.5,1.40 if route == "written" else 0.66,0),"MAIL",accent,route == "written")
			_story_object("buffer_exit",Vector3(20,1.10,0),"03",accent)
		"buffer":
			pieces = [[0,-0.35,5.8,"WAIT"],[5.1,0.34,2.7,"FRAGMENT"],[13.8,0.50,3.3,"ECHO"],[18.9,0.02,5.5,"BRIDGE"]]
			_ferry(Vector3(9.3,0.67,0),2.0,panel,trim)
			_story_object("chalk",Vector3(1.7,0,0),SliceProfile.local("Мелок","Chalk"),accent,true)
			_story_object("friend",Vector3(14,0.85,0),"?",accent,true)
			_story_object("signal",Vector3(20,1.03,0),"01",accent)
			_story_object("token",Vector3(4.46,0.83,0),"42",accent)
			_story_object("city_exit",Vector3(21.2,1.04,0),"04",accent)
		_:
			pieces = info[4].duplicate(true)
			if id == "city_rescue" and route == "canal":
				pieces[1][1] = -0.32
				pieces[2][1] = 0.10
			for item: Array in info[5]:
				var at := Vector3(item[1],item[2],0)
				if id == "city_rescue" and route == "canal" and item[0] == "rescue":
					at.y -= 0.55
				_story_object(item[0],at,item[3],accent,item.size() == 5 and item[4])
			if info.size() > 6:
				var rail: Array = info[6]
				_ferry(Vector3(rail[0],rail[1],0),rail[2],panel,trim)
	for part in pieces:
		_platform({"x":part[0],"y":part[1],"width":part[2],"name":part[3],"trap":part[4] if part.size() > 4 else ""},panel,trim)
	_mesh(Vector3(10,5,-10),Vector3(46,20,0.8),dark)
	if id in ["city","city_rescue","core","quiet"] or id.begins_with("cargo"):
		_campaign_scenery(id,dark,panel,trim)
	elif id.begins_with("ruins") or id.begins_with("relay"):
		_expedition_scenery(id,dark,panel,trim)
	else:
		_draw_archive_shelves(dark,panel,trim)
	_room_light(Vector3(4,3,3.3),accent,3.5,16)
	_room_light(Vector3(17,4,3.0),accent,4.6,16)
	if id.begins_with("ruins") or id.begins_with("relay") or id.begins_with("cargo"):
		_room_light(Vector3(15,7.2,2.5),accent,3.4,16)
	if id in ["ruins_engine","cargo_customs","cargo_warden"]:
		var design := CourierArt.warden_sprite() if id == "cargo_warden" else CourierArt.guardian_sprite(id == "cargo_customs")
		boss = _billboard(ImageTexture.create_from_image(design),Vector3(11.5,2.8,0),0.059)
		if id == "cargo_warden":
			boss.pixel_size = 0.071
			boss.modulate = Color("#bdb5ff")
	if id == "atlas":
		boss = _billboard(BossTexture,Vector3(15.0,2.2,0),0.034)
		boss.modulate = Color("#f88da4")
	player.reset_at(Vector3(-1.9,0.42,0))
	camera_target = Vector3(0.8,1.35,0)

func _draw_archive_shelves(dark: Material, panel: Material, trim: Material) -> void:
	for column in range(14):
		var x := float(column)*1.85-3.5
		var height := 2.6+float(column%4)*0.45
		_mesh(Vector3(x,height*0.48,-6.8),Vector3(1.55,height,1.05),panel)
		for shelf in range(4):
			_mesh(Vector3(x,0.6+shelf*0.58,-6.21),Vector3(1.43,0.08,0.65),dark)
			_mesh(Vector3(x-0.46,0.67+shelf*0.58,-5.86),Vector3(0.33,0.12,0.04),trim)
	for i in range(7):
		var x := float(i)*4.3-2
		_mesh(Vector3(x,4.9,-2.0),Vector3(1.3,0.08,0.2),trim)
		_mesh(Vector3(x,6.1,-2.0),Vector3(0.07,2.3,0.07),dark)

func _campaign_scenery(id: String, dark: Material, panel: Material, trim: Material) -> void:
	if id.begins_with("cargo"):
		_cargo_scenery(id,dark,panel,trim)
		return
	match id:
		"city","city_rescue":
			for block in range(12):
				var x := -7.0 + block*3.05
				var height := 3.4 + float((block*7)%9)*0.37
				_mesh(Vector3(x,height*0.35,-7.1),Vector3(2.75,height,1.2),panel)
				_mesh(Vector3(x,height*0.86,-7.1),Vector3(2.98,0.16,1.4),dark)
				for floor in range(3):
					for side in [-1,1]:
						if (block + floor + side)%4 != 1:
							_mesh(Vector3(x + side*0.58,0.45 + floor*1.20,-6.47),Vector3(0.34,0.50,0.055),trim)
			for x in [2.5,9.2,15.0,21.5]:
				_mesh(Vector3(x,1.80,-2.1),Vector3(0.075,3.6,0.075),dark)
				_mesh(Vector3(x+0.23,3.54,-2.1),Vector3(0.55,0.11,0.24),trim)
		"core":
			for x in [0.0,9.5,19.0]:
				_ring(Vector3(x,2.8,-6.0),3.35,0.18,panel)
				_ring(Vector3(x,2.8,-5.82),2.70,0.037,trim)
				for i in range(12):
					var phase := i*TAU/12.0
					var at := Vector3(x + cos(phase)*2.98,2.8 + sin(phase)*2.98,-5.57)
					_mesh(at,Vector3(0.14,0.21,0.10),trim).rotation.z = phase
		"quiet":
			for index in range(10):
				var x := -4.0+index*3.5
				_mesh(Vector3(x,1.9,-5.8),Vector3(0.32,7.1,0.50),dark).rotation.z = 0.11
				_mesh(Vector3(x+1.0,1.9,-5.79),Vector3(0.024,2.0,0.028),panel)

func _cargo_scenery(id: String, dark: Material, panel: Material, trim: Material) -> void:
	var cooling := id in ["cargo_coolant","cargo_cold","cargo_crusher"]
	for i in range(3):
		var x := i*9.0
		var y := 3.3 + i*0.85
		if cooling:
			_mesh(Vector3(x,y,-5.55),Vector3(4.3,6.1,0.48),panel)
			for row in range(7):
				_mesh(Vector3(x,y+row*0.65-2.0,-5.22),Vector3(3.65,0.095,0.14),trim if row%3 == i else dark)
		else:
			_ring(Vector3(x,y,-5.4),2.75,0.12,panel)
			_ring(Vector3(x,y,-5.24),2.63,0.032,trim)
			_mesh(Vector3(x,y,-5.52),Vector3(0.14,5.0,0.7),dark)
			_mesh(Vector3(x,y,-5.51),Vector3(5.0,0.15,0.7),dark)
	for x in [3.5,11.5,17.0]:
		_mesh(Vector3(x,0.05,-2.0),Vector3(1.45,0.96,0.91),panel)
		_mesh(Vector3(x-0.31,0.43,-1.53),Vector3(0.45,0.10,0.03),trim)

func _expedition_scenery(id: String, dark: Material, panel: Material, trim: Material) -> void:
	if id.begins_with("ruins"):
		var tall := id in ["ruins_lobby","ruins_tower","ruins_spire"]
		for i in range(9):
			var x := -5.0+i*3.85
			_mesh(Vector3(x,5.1 if tall else 3.4,-6.45),Vector3(0.52,17.5 if tall else 13.8,0.74),panel).rotation.z = (i%3-1)*0.065
			for floor in range(6 if tall else 4):
				if (floor*3+i)%7 == 2:
					continue
				var y := floor*2.45+0.32
				_mesh(Vector3(x+1.85,y,-6.3),Vector3(3.5,0.24,0.5),panel).rotation.z = ((i+floor)%3-1)*0.08
				_mesh(Vector3(x+1.2,y+1.28,-6.69),Vector3(0.88,1.2,0.15),dark)
				if (floor+i)%4 == 0:
					_mesh(Vector3(x+1.2,y+1.85,-6.57),Vector3(0.83,0.046,0.04),trim)
		if id == "ruins_entry":
			for i in range(12):
				var at := Vector3(-2.60+(i%4)*0.30,3.2+floorf(i/4.0)*0.49,-0.35-(i%3)*0.09)
				var brick := _mesh(at,Vector3(0.65,0.38,0.45),panel if i%3 else dark)
				brick.rotation.z = ((i*7)%9-4)*0.07
				ruin_debris.append(brick)
		return
	for i in range(10):
		var x := -3.5+i*3.0
		if id == "relay_garden":
			var plant := _mesh(Vector3(x,2.5,-6.1),Vector3(0.16,5.5,0.15),trim)
			plant.rotation.z = ((i%3)-1)*0.17
			for stem in range(4):
				_mesh(Vector3(x+(stem%2*2-1)*0.47,1.05+stem*1.02,-6.04),Vector3(1.08,0.17,0.15),panel).rotation.z = 0.42*(stem%2*2-1)
		else:
			_mesh(Vector3(x,2.8,-6.2),Vector3(2.4,6.4,0.4),panel)
			for row in range(7):
				_mesh(Vector3(x,0.48+row*0.7,-5.97),Vector3(1.6,0.08,0.07),trim if (row+i)%5 == 0 else dark)

func animate_ruin_collapse() -> void:
	if collapse_started:
		return
	collapse_started = true
	kick = 0.24
	collapse_motion = room.create_tween().set_parallel()
	for i in range(ruin_debris.size()):
		var brick := ruin_debris[i]
		collapse_motion.tween_property(brick,"position",_debris_position(i),0.48+(i%4)*0.075).set_delay((i%3)*0.06).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		collapse_motion.tween_property(brick,"rotation:z",0.36*((i%3)-1),0.55)

func place_ruin_debris() -> void:
	if collapse_motion != null:
		collapse_motion.kill()
		collapse_motion = null
	for i in range(ruin_debris.size()):
		ruin_debris[i].position = _debris_position(i)
		ruin_debris[i].rotation.z = 0.36*((i%3)-1)
	if not is_instance_valid(collapse_barrier):
		collapse_barrier = StaticBody3D.new()
		var column := BoxShape3D.new()
		column.size = Vector3(0.55,1.52,0.9)
		var collision := CollisionShape3D.new()
		collision.shape = column
		collapse_barrier.position = Vector3(-2.52,0.75,0.0)
		collapse_barrier.add_child(collision)
		room.add_child(collapse_barrier)

func _debris_position(i: int) -> Vector3:
	return Vector3(-2.78+(i%3)*0.36,0.12+floorf(i/3.0)*0.37,-0.55-(i%3)*0.12)

func animate_outbox() -> void:
	var at := player.position + Vector3(0.40,0.62,0.1)
	var envelope := _billboard(_letter_texture(),at,0.048)
	var motion := room.create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	motion.tween_property(envelope,"position",at+Vector3(1.60,1.58,-2.4),1.1).set_ease(Tween.EASE_IN)
	motion.tween_property(envelope,"rotation:z",-0.65,1.1)
	motion.tween_property(envelope,"modulate:a",0.0,0.52).set_delay(0.57)
	motion.chain().tween_callback(envelope.queue_free)

func animate_guardian_fall() -> void:
	var fallen := boss
	var tween := room.create_tween().set_parallel().set_trans(Tween.TRANS_QUAD)
	tween.tween_property(fallen,"rotation:z",-1.45,0.75)
	tween.tween_property(fallen,"position:y",-2.3,0.95).set_ease(Tween.EASE_IN)
	tween.tween_property(fallen,"modulate:a",0.0,0.90)
	tween.chain().tween_callback(fallen.hide)
	var debris := room.create_tween().set_parallel().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	var ember := _surface(Color("#ff917a"),0.90)
	for i in range(10):
		var at := fallen.position + Vector3(sin(i*2.4)*0.66,cos(i*2.4)*0.44,0.14)
		var chip := _mesh(at,Vector3(0.12+float(i%4)*0.035,0.08,0.08),ember)
		debris.tween_property(chip,"position",at+Vector3(sin(i*3.1)*1.85,-3.55,0.0),0.70+i*0.03)
		debris.tween_property(chip,"rotation:z",(i%2*2-1)*2.6,0.90)
		debris.tween_property(chip,"scale",Vector3.ZERO,0.86+i*0.025)
		chip.get_tree().create_timer(1.15).timeout.connect(chip.queue_free)
	kick = 0.19

func _ring(at: Vector3, radius: float, width: float, material: Material) -> void:
	if not render_meshes:
		return
	var ring := TorusMesh.new()
	ring.inner_radius = radius-width
	ring.outer_radius = radius+width
	ring.rings = 32
	ring.ring_segments = 8
	var node := MeshInstance3D.new()
	node.mesh = ring
	node.material_override = material
	node.position = at
	node.rotation.x = PI/2.0
	room.add_child(node)

func _story_object(id: String, at: Vector3, sign_text: String, accent: Color, character: bool = false) -> void:
	var texture := cat.texture if character else _letter_texture()
	if id in ["mira","mira_receipt","farewell_mira"] or (id == "recipient" and character):
		texture = mira_texture
	elif id == "nico":
		texture = nico_texture
	elif id in ["token","tape","spring","payload"]:
		texture = _object_texture(id)
	elif id.begins_with("dish_"):
		texture = _object_texture("reflector")
	elif id.begins_with("dial_") or id in ["uplink_a","uplink_b"]:
		texture = _object_texture("control")
	var center := at
	var pixel := 0.041 if id == "nico" else 0.039
	if character:
		var bottom := texture.get_image().get_used_rect().end.y
		center.y += (bottom - texture.get_height() * 0.5) * pixel
	story_objects[id] = center
	var depth := -0.43 if character else -0.14
	var art := _billboard(texture,center + Vector3(0,0,depth),pixel)
	story_art[id] = art
	if character:
		if texture != mira_texture and texture != nico_texture:
			art.modulate = accent.lerp(Color.WHITE,0.30)
		art.flip_h = true
	var nameplate := _box_label(sign_text,center+Vector3(0,0.66,depth+0.09),Color("#fff3d7"))
	nameplate.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	nameplate.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	nameplate.outline_size = 6

func _object_texture(id: String) -> ImageTexture:
	var image := Image.create(18,13,false,Image.FORMAT_RGBA8)
	var ink := Color("#1c2230")
	match id:
		"token":
			image.fill_rect(Rect2i(3,3,12,7),ink)
			image.fill_rect(Rect2i(4,2,10,9),Color("#dcb166"))
			image.fill_rect(Rect2i(6,4,6,5),ink)
			image.fill_rect(Rect2i(8,5,2,3),Color("#ffe2ad"))
		"tape":
			image.fill_rect(Rect2i(1,2,16,9),ink)
			image.fill_rect(Rect2i(2,3,14,5),Color("#8ca4b6"))
			for x in [4,12]:
				image.fill_rect(Rect2i(x,4,2,3),Color("#eee6c9"))
		"spring":
			for y in range(3,10):
				image.fill_rect(Rect2i(4 + (y%2)*3,y,7,1),Color("#bec5d5"))
			image.fill_rect(Rect2i(2,2,13,1),Color("#cf9474"))
			image.fill_rect(Rect2i(2,10,13,1),Color("#cf9474"))
		"payload":
			image.fill_rect(Rect2i(1,2,16,10),ink)
			image.fill_rect(Rect2i(2,3,14,8),Color("#6c8b8b"))
			image.fill_rect(Rect2i(5,4,8,6),Color("#9eebcd"))
			image.fill_rect(Rect2i(7,5,4,4),Color("#e5fff0"))
		"reflector":
			image.fill_rect(Rect2i(7,0,4,13),ink)
			image.fill_rect(Rect2i(2,3,14,7),ink)
			image.fill_rect(Rect2i(4,2,10,9),ink)
			image.fill_rect(Rect2i(5,4,8,5),Color("#719fc6"))
			image.fill_rect(Rect2i(7,4,4,4),Color("#dcf6ff"))
			image.fill_rect(Rect2i(8,5,2,2),ink)
		"control":
			image.fill_rect(Rect2i(1,1,16,11),ink)
			image.fill_rect(Rect2i(2,2,14,9),Color("#a37766"))
			image.fill_rect(Rect2i(4,3,10,5),Color("#605269"))
			image.fill_rect(Rect2i(5,4,4,2),Color("#fff0ad"))
	return ImageTexture.create_from_image(image)

func _ferry(at: Vector3, travel: float, panel: Material, trim: Material) -> void:
	ferry_origin = at
	ferry_travel = travel
	ferry = AnimatableBody3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2.6,0.36,1.0)
	var collision := CollisionShape3D.new()
	collision.shape = shape
	ferry.add_child(collision)
	room.add_child(ferry)
	ferry.position = at
	_mesh(Vector3.ZERO,shape.size,panel).reparent(ferry,false)
	_mesh(Vector3(0,0.14,0.51),Vector3(2.48,0.05,0.04),trim).reparent(ferry,false)

func _physics_process(_delta: float) -> void:
	if is_instance_valid(ferry) and player.enabled:
		ferry.position = ferry_origin + Vector3(sin(time*1.1)*ferry_travel,sin(time*0.55)*0.19,0)

func build_final_shot() -> void:
	_replace_room()
	chapter_room = "epilogue"
	environment.background_color = Color("#111116")
	cat.hide()
	var concrete := _surface(Color("#2d2932"))
	var iron := _surface(Color("#555664"))
	var linen := _surface(Color("#657780"))
	var skin := _surface(Color("#bf8b75"))
	_mesh(Vector3(0,-0.18,0),Vector3(12,0.30,7),concrete)
	_mesh(Vector3(0,2.65,-2.6),Vector3(12,5.6,0.25),concrete)
	_mesh(Vector3(-3.5,1.55,-2.38),Vector3(1.3,3.1,0.11),iron)
	var seam := _surface(Color("#ffb97b"),1.15)
	_mesh(Vector3(-2.84,1.51,-2.28),Vector3(0.033,2.92,0.05),seam)
	for x in [-1.9,2.25]:
		_mesh(Vector3(x,0.40,0),Vector3(0.10,0.9,1.52),iron)
	_mesh(Vector3(0.12,0.88,0),Vector3(4.7,0.25,1.62),linen)
	_mesh(Vector3(-0.45,1.05,-0.2),Vector3(2.92,0.18,1.33),linen)
	_mesh(Vector3(0.40,1.17,0.47),Vector3(0.92,0.13,0.25),skin)
	_mesh(Vector3(0.96,1.15,0.49),Vector3(0.27,0.11,0.28),skin)
	var finger := _mesh(Vector3(1.17,1.14,0.49),Vector3(0.20,0.058,0.077),skin)
	_room_light(Vector3(-2,2.7,2),Color("#ffc890"),3.8,7)
	camera.position = Vector3(0.8,2.25,5.4)
	camera.look_at(Vector3(0.0,1.22,0))
	camera.fov = 36
	var motion := room.create_tween().set_trans(Tween.TRANS_SINE)
	motion.tween_property(finger,"rotation:z",-0.38,0.40).set_delay(1.3)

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
	var surface := _mesh(at, size, panel)
	var edge := _mesh(at + Vector3(0, 0.29, 0.54), Vector3(size.x - 0.05, 0.065, 0.025), trim)
	var trap := str(spec.get("trap",""))
	if not trap.is_empty():
		var color := Color("#ec9852") if trap == "fall" else Color("#72efd3")
		var indicator := _surface(color,0.72)
		edge.material_override = indicator
		trap_platforms.append({"kind":trap,"body":body,"shape":col,"surface":surface,"edge":edge,
			"width":size.x,"indicator":indicator,"base":color,"deadline":0.0,"off_until":0.0})
		for i in range(int(size.x/0.43)):
			_mesh(at+Vector3(-size.x*0.44+i*0.43,0.07,0.54),Vector3(0.18,0.035,0.027),indicator).reparent(surface,true)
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

func tick_trap_platforms(elapsed: float) -> void:
	for trap in trap_platforms:
		var at: Vector3 = trap.body.position
		var close: bool = absf(player.position.x-at.x) < trap.width*0.5 + 0.18
		var top := at.y+0.68
		var warn := false
		var active := true
		if trap.kind == "fall":
			if trap.deadline == 0.0 and elapsed >= trap.off_until and player.is_on_floor() and close and absf(player.position.y-top) < 0.075:
				trap.deadline = elapsed + (0.32 if chapter_room.begins_with("cargo") else 0.52)
			if trap.deadline > 0.0 and elapsed >= trap.deadline:
				trap.off_until = elapsed+1.8
				trap.deadline = 0.0
			warn = trap.deadline > 0.0
			active = elapsed >= trap.off_until
		else:
			var cycle := fposmod(elapsed + at.x*0.27,3.45)
			warn = cycle >= 2.03 and cycle < 2.53
			active = cycle < 2.53
		if active and trap.shape.disabled and close and absf(player.position.y-at.y) < 0.62:
			active = false
		if trap.shape.disabled == active:
			trap.shape.set_deferred("disabled",not active)
		trap.surface.visible = active
		trap.edge.visible = active or fposmod(elapsed*3,1.0) < 0.23
		trap.indicator.emission = Color("#ff5936") if warn and fposmod(elapsed*9,1.0) < 0.65 else trap.base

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
	if room == null or chapter_room == "epilogue":
		return
	time += delta
	var focus_x := 0.0 if arena else clampf(player.position.x + 1.5, 0.7, 19.3 if tutorial or not chapter_room.is_empty() else 16.0)
	var follow_height := 1.8 if arena else 1.35
	if chapter_room.begins_with("ruins") or chapter_room.begins_with("relay") or chapter_room.begins_with("cargo"):
		follow_height = maxf(follow_height,player.position.y+0.48)
	camera_target = camera_target.lerp(Vector3(focus_x,follow_height,0),1.0-exp(-5.5*delta))
	kick = move_toward(kick, 0, delta * 1.8)
	var offset := Vector3(sin(time*83.0),sin(time*69.0),0) * kick if SliceProfile.settings.shake else Vector3.ZERO
	camera.position = camera_target + Vector3(0, 1.37, 15.0 if arena else 10.3) + offset
	camera.look_at(camera_target + offset)
	if tutorial:
		for n in range(shutters.size()):
			shutters[n].position.y = (0.18 if n == 0 else 3.70) + (0.43 if n == 0 else -0.36) * (1.0+sin(time*1.8))
	elif chapter_room.is_empty() and not arena and is_instance_valid(letter):
		letter.position.y = 2.24 + sin(time*2.6)*0.09
		if cursor.visible:
			cursor.rotation.z += delta * 1.0
			cursor.position.y = 0.95 + sin(time*2.4) * 0.19
