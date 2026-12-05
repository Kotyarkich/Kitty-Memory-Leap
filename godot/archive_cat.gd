extends CharacterBody3D

const SPEED := 6.7
const GRAVITY := 25.0
const JUMP := 8.5
const AIR_JUMP := 7.9
const DASH_SPEED := 13.6

var sprite: Sprite3D
var enabled := true
var facing := 1.0
var coyote := 0.0
var buffer := 0.0
var dash_time := 0.0
var can_dash := true
var air_jumps := 1
var animation := 0.0

func _ready() -> void:
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.38, 0.66, 0.10)
	var collider := CollisionShape3D.new()
	collider.shape = shape
	add_child(collider)

func reset_at(at: Vector3) -> void:
	position = at
	velocity = Vector3.ZERO
	coyote = 0
	buffer = 0
	dash_time = 0
	can_dash = true
	air_jumps = 1

func _physics_process(delta: float) -> void:
	if not enabled:
		return
	var axis := Input.get_axis("move_left", "move_right")
	if not is_zero_approx(axis) and dash_time <= 0:
		facing = signf(axis)
	if is_on_floor():
		coyote = 0.10
		air_jumps = 1
		can_dash = true
	else:
		coyote = maxf(coyote - delta, 0)
	buffer = 0.12 if Input.is_action_just_pressed("jump") else maxf(buffer - delta, 0)
	if SliceProfile.settings.dash_enabled and Input.is_action_just_pressed("dash") and can_dash:
		can_dash = false
		dash_time = 0.13
	if dash_time > 0:
		dash_time -= delta
		velocity = Vector3(facing * DASH_SPEED, 0, 0)
	else:
		velocity.x = move_toward(velocity.x, axis * SPEED, 65.0 * delta)
		velocity.y -= GRAVITY * delta
		if Input.is_action_just_released("jump") and velocity.y > 3.1:
			velocity.y = 3.1
		if buffer > 0:
			_try_jump()
	move_and_slide()
	position.z = 0.0
	animation += delta * absf(velocity.x) * 2.0
	sprite.flip_h = facing < 0
	sprite.position.y = -0.03 + (absf(sin(animation)) * 0.065 if is_on_floor() else 0.03)
	sprite.rotation.z = clampf(velocity.y * -0.015 * facing, -0.16, 0.16)

func _try_jump() -> void:
	if coyote > 0:
		velocity.y = JUMP
	elif is_on_wall_only() and absf(get_wall_normal().x) > 0.6:
		velocity = Vector3(get_wall_normal().x * 7.0, JUMP, 0)
	elif air_jumps > 0:
		velocity.y = AIR_JUMP
		air_jumps -= 1
	else:
		return
	coyote = 0
	buffer = 0
