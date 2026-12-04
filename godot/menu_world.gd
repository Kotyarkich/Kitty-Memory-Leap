extends Node3D

var camera: Camera3D
var environment: Environment
var optics: CameraAttributesPractical
var cat: Sprite3D
var dust: Node3D
var time := 0.0
var fixed_camera := false
var render_meshes := DisplayServer.get_name() != "headless"

func _ready() -> void:
	_make_camera()
	_make_room()
	_make_cat()
	_make_dust()

func _process(delta: float) -> void:
	time += delta
	if fixed_camera:
		return
	camera.position.x = sin(time * 0.17) * 0.36
	camera.look_at(Vector3(0.1, 1.46, 0))
	dust.rotation.y = sin(time * 0.2) * 0.12
	cat.position.y = 1.48 + sin(time * 2.6) * 0.026

func _make_camera() -> void:
	environment = Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#111a26")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#93b3c6")
	environment.ambient_light_energy = 0.42
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.glow_enabled = true
	environment.glow_intensity = 0.4
	environment.glow_bloom = 0.04
	environment.ssao_enabled = true
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	camera = Camera3D.new()
	camera.name = "PerspectiveCamera"
	camera.fov = 35.0
	camera.position = Vector3(0, 2.75, 8.8)
	optics = CameraAttributesPractical.new()
	optics.dof_blur_far_enabled = true
	optics.dof_blur_far_distance = 9.5
	optics.dof_blur_far_transition = 3.0
	optics.dof_blur_near_enabled = true
	optics.dof_blur_near_distance = 5.4
	optics.dof_blur_near_transition = 2.4
	optics.dof_blur_amount = 0.12
	camera.attributes = optics
	add_child(camera)
	camera.look_at(Vector3(0.1, 1.46, 0))
	camera.make_current()

func _surface(color: Color, emission: float = 0.0) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.83
	if emission > 0.0:
		material.emission_enabled = true
		material.emission = color
		material.emission_energy_multiplier = emission
	return material

func _box(at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	if render_meshes:
		var mesh := BoxMesh.new()
		mesh.size = size
		node.mesh = mesh
		node.material_override = material
	node.position = at
	add_child(node)
	return node

func _light(at: Vector3, color: Color, energy: float, radius: float, shadows: bool) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = color
	light.light_energy = energy
	light.omni_range = radius
	light.shadow_enabled = shadows
	add_child(light)

func _make_room() -> void:
	var navy := _surface(Color("#122237"))
	var wall := _surface(Color("#24334a"))
	var metal := _surface(Color("#385363"))
	var copper := _surface(Color("#926748"))
	var cream := _surface(Color("#dcb185"))
	var aqua := _surface(Color("#75dacc"), 1.6)
	var amber := _surface(Color("#ffc178"), 1.8)
	var black := _surface(Color("#101821"))
	_box(Vector3(0,-0.21,-1.7), Vector3(18,0.35,13), navy)
	_box(Vector3(0,2.7,-6.3), Vector3(18,6,0.45), wall)
	for i in range(-8, 9):
		_box(Vector3(i*1.13,-0.028,-1.7), Vector3(0.014,0.008,12), metal)
	for i in range(-5, 7):
		_box(Vector3(0,-0.025,i*0.88), Vector3(17,0.008,0.016), metal)
	for i in range(6):
		var x := -5.4 + i * 2.12
		_box(Vector3(x,2.65,-5.72), Vector3(0.25,5.55,0.96), metal)
		_box(Vector3(x+0.94,2.02,-5.71), Vector3(1.66,3.42,0.62), black)
		for j in range(9):
			var y := 0.7 + j * 0.3
			_box(Vector3(x+0.94,y,-5.34), Vector3(1.53,0.24,0.13), wall)
			for k in range(3):
				if (i*11+j*5+k*3)%5 < 2:
					_box(Vector3(x+0.59+k*0.12,y,-5.25), Vector3(0.065,0.025,0.033), aqua if k < 2 else amber)
	_box(Vector3(2.65,0.38,0.0), Vector3(3.5,0.76,1.9), wall)
	_box(Vector3(2.65,0.80,0.0), Vector3(3.8,0.12,2.03), copper)
	_box(Vector3(2.65,0.72,1.02), Vector3(3.64,0.028,0.025), amber)
	for j in range(3):
		_box(Vector3(3.75,0.20+j*0.15,0.96), Vector3(0.46,0.07,0.06), metal)
	_box(Vector3(3.62,1.18,-0.53), Vector3(0.9,0.69,0.39), cream)
	_box(Vector3(3.62,1.22,-0.31), Vector3(0.75,0.49,0.064), black)
	_box(Vector3(3.62,1.22,-0.272), Vector3(0.66,0.40,0.012), _surface(Color("#184040"),0.7))
	for i in range(4):
		_box(Vector3(3.49-0.014*(i%2),1.32-i*0.068,-0.258), Vector3(0.32+0.04*(i%3),0.018,0.009), aqua)
	_box(Vector3(2.97,0.89,0.45), Vector3(0.46,0.052,0.30), cream)
	_box(Vector3(2.97,0.92,0.40), Vector3(0.31,0.009,0.10), copper)
	_box(Vector3(1.05,0.85,-0.37), Vector3(0.48,0.17,0.72), wall)
	_box(Vector3(1.05,0.96,-0.37), Vector3(0.40,0.056,0.65), cream)
	_box(Vector3(4.52,2.86,-2.06), Vector3(2.4,0.09,0.42), metal)
	_box(Vector3(4.52,2.79,-2.06), Vector3(2.17,0.033,0.28), amber)
	for i in range(4):
		var at := Vector3(0.74+i*1.15, 2.0+sin(i*1.4)*0.6, -1.9-i*0.64)
		var icon := _box(at, Vector3(0.52,0.37,0.06), metal)
		icon.rotation.z = 0.12 - i*0.09
		_box(at+Vector3(-0.12,0.08,0.044), Vector3(0.20,0.024,0.026), aqua)
	_box(Vector3(5.5,1.7,4.5), Vector3(0.88,4.9,0.92), navy)
	_box(Vector3(-5.2,1.69,4.2), Vector3(0.98,4.9,0.95), navy)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-46,-20,0)
	fill.light_color = Color("#91bad0")
	fill.light_energy = 0.46
	fill.shadow_enabled = true
	add_child(fill)
	_light(Vector3(2.9,3.2,1.85), Color("#ffbd83"), 4.0, 5.6, true)
	_light(Vector3(4.6,1.5,-3.5), Color("#50caca"), 3.4, 5.5, false)
	_light(Vector3(-3.2,1.8,-3.2), Color("#84b1ff"), 1.6, 4.8, false)

func _make_cat() -> void:
	var image := Image.create(24, 24, false, Image.FORMAT_RGBA8)
	var rows := [
		"........................","....KK..........KK......","...KPPK........KPPK.....","...KPPP K......KPPPK.....",
		"...KPRPPKKKKKKPPRPK.....","...KPPPPPPPPPPPPPPK.....","..KPPPPPPPPPPPPPPPPK....","..KPPPPPPPPPPPPPPPPK....",
		"..KPPPWKPPPPKWPPPPPK....","..KPPPAKPPPPKAPPPPPK....","..KPPPKKPPPPKKPPPPPK....","...KPPPPPPKKPPPPPPK.....",
		"...KKPPPPPPPPPPPKK......",".....KRRRRRRRRRKKK......",".....KRRRRRRRRGKRRK.....",".....KPPPPPPPPRKKRRK....",
		".....KPPPPPPPPK..KK.....","....KPPPPPPPPPK.........","...KPPPPPPPPPK..........","...KPPPKPPPPPK..........",
		"....KKKKKKKKKK..........","........................","........................","........................"]
	var colors := {"K":Color("#1e222c"),"P":Color("#f1e3c9"),"W":Color("#ffffff"),"A":Color("#219f9b"),"R":Color("#e86a50"),"G":Color("#ffc579")}
	for y in range(24):
		var row: String = rows[y].replace(" ", "")
		for x in range(min(24,row.length())):
			if colors.has(row[x]):
				image.set_pixel(x,y,colors[row[x]])
	cat = Sprite3D.new()
	cat.name = "ArchiveCatBillboard"
	cat.texture = ImageTexture.create_from_image(image)
	cat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	cat.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	cat.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	cat.pixel_size = 0.057
	cat.position = Vector3(2.20,1.48,0.41)
	add_child(cat)

func _make_dust() -> void:
	dust = Node3D.new()
	add_child(dust)
	var glow := _surface(Color("#ecc399"),0.9)
	for i in range(37):
		var mote := _box(Vector3(float((i*79)%410)/68.0-1.0,0.4+float((i*47)%245)/92.0,
			float((i*41)%540)/100.0-3.6),Vector3.ONE*(0.009+0.003*(i%3)),glow)
		mote.reparent(dust, true)
