extends RefCounted

static func run(root: Node, game: Node) -> void:
	var tree := root.get_tree()
	var profile := root.get_node("/root/SliceProfile")
	profile.load_slot(3)
	profile.progress = profile.EMPTY_SLOT.duplicate()
	var errors: Array[String] = []
	var world: Node3D = game.world
	if not world.player is CharacterBody3D or not world.cat is Sprite3D or not world.camera is Camera3D:
		errors.append("Real 3D nodes missing")
	var right := InputEventKey.new()
	right.physical_keycode = KEY_RIGHT
	if not InputMap.event_is_action(right,"move_right") or InputMap.event_is_action(right,"move_left"):
		errors.append("Physical arrow binding is wrong")
	game._finish_story()
	await frames(tree, 15)
	var x: float = world.player.position.x
	Input.action_press("move_right")
	await frames(tree, 10)
	Input.action_press("jump")
	await frames(tree, 16)
	Input.action_release("jump")
	Input.action_release("move_right")
	if world.player.position.x <= x + 0.8 or world.player.position.y <= 0.9 or world.player.position.z != 0.0:
		errors.append("Player movement, jump, or plane lock failed")
	world.player.reset_at(Vector3(1.9, 0.34, 0))
	await frames(tree, 5)
	for destination in [Vector2(5.0,0.77), Vector2(8.6,1.62), Vector2(12.3,0.82), Vector2(17.3,0)]:
		await jump_to(tree, world.player, destination.x)
		if absf(world.player.position.x - destination.x) > 0.85 or absf(world.player.position.y - (destination.y + 0.33)) > 0.12:
			errors.append("Could not land on desktop platform %.1f" % destination.x)
			world.player.reset_at(Vector3(destination.x,destination.y+0.33,0))
			await frames(tree, 8)
		if is_equal_approx(destination.x, 8.6):
			game._unhandled_input(press("interact"))
			if not profile.progress.letter or game.scene != "story":
				errors.append("Letter interaction failed")
			game._finish_story()
	Input.action_press("move_right")
	await frames(tree, 13)
	Input.action_release("move_right")
	game._unhandled_input(press("interact"))
	if game.checkpoint != "arena" or not world.arena or game.scene != "story":
		errors.append("Arena transition failed")
		game._open_room(true)
	game._finish_story()
	game._schedule_wave(world.player.position)
	if game.marks.size() < 3:
		errors.append("Boss telegraph failed")
	for mark: Dictionary in game.marks:
		if mark.remaining < 0.6:
			errors.append("Boss warning shorter than 600 milliseconds")
	game._clear_projectiles()
	Input.action_press("shoot")
	await frames(tree, 95)
	Input.action_release("shoot")
	if game.hp == game.MAX_HP:
		errors.append("Player pulse failed to reach the Resonator")
	if game.scene == "boss":
		for i in range(game.MAX_HP):
			game._damage()
	if not profile.progress.won or game.scene != "story":
		errors.append("Boss victory failed")
	profile.load_slot(3)
	if not profile.progress.won or profile.progress.checkpoint != "arena":
		errors.append("Slot did not persist completed encounter")
	profile.load_slot(2)
	if profile.progress.won or profile.progress.letter:
		errors.append("Slot data leaked")
	var discord := root.get_node("/root/DiscordRPC")
	discord.configure(2)
	discord.update_state("boss")
	var snapshot := FileAccess.get_file_as_string(discord.state_path)
	if not ("Resonator" in snapshot or "Резонатор" in snapshot):
		errors.append("Discord boss status missing")
	discord.configure(1)
	if "Resonator" in FileAccess.get_file_as_string(discord.state_path) or "Резонатор" in FileAccess.get_file_as_string(discord.state_path):
		errors.append("Basic Discord mode discloses boss status")
	discord.configure(0)
	if not "null" in FileAccess.get_file_as_string(discord.state_path):
		errors.append("Disabling Discord did not clear activity")
	for error in errors:
		push_error(error)
	if errors.is_empty():
		print("Godot 2.5D slice smoke OK")
	tree.quit(0 if errors.is_empty() else 1)

static func frames(tree: SceneTree, count: int) -> void:
	for i in range(count):
		await tree.physics_frame

static func jump_to(tree: SceneTree, cat: CharacterBody3D, x: float) -> void:
	Input.action_press("move_right")
	Input.action_press("jump")
	await frames(tree, 16)
	Input.action_release("jump")
	await frames(tree, 4)
	Input.action_press("jump")
	for i in range(40):
		if cat.position.x >= x - 0.27:
			break
		await tree.physics_frame
	Input.action_release("move_right")
	await frames(tree, 9)
	Input.action_release("jump")
	await frames(tree, 48)

static func press(action: String) -> InputEventAction:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	return event
