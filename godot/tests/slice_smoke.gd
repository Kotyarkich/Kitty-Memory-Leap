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
	var mouse := InputEventMouseButton.new()
	mouse.button_index = MOUSE_BUTTON_LEFT
	if not InputMap.event_is_action(mouse,"shoot"):
		errors.append("Left mouse is not the default fire binding")
	if game.scene != "story" or not world.tutorial or not game.painting.visible:
		errors.append("A new slot must start with the opening cutscene")
	game._finish_story()
	if game.painting.visible or game.painting.texture != null:
		errors.append("Skipping the opening must release the painting")
	if game.scene != "tutorial" or not profile.slot_data(3).get("intro_seen",false):
		errors.append("Opening cutscene did not unlock the tutorial or save completion")
	if InputMap.has_action("dash"):
		errors.append("Dash binding is still present")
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
	world.player.reset_at(Vector3(1.7,0.35,0))
	game._unhandled_input(press("interact"))
	if game.scene != "story" or not game.terminal_read:
		errors.append("Tutorial terminal dialogue failed")
	game._finish_story()
	world.player.reset_at(Vector3(2.9,0.34,0))
	await frames(tree, 8)
	for platform in [Vector2(7.4,0.53),Vector2(10.8,1.54)]:
		await jump_to(tree,world.player,platform.x)
		if absf(world.player.position.x-platform.x) > 1.0 or absf(world.player.position.y-platform.y-0.33) > 0.12:
			errors.append("Tutorial jump cannot reach platform %.1f" % platform.x)
	world.time = 2.62
	world.player.reset_at(Vector3(11.9,1.88,0))
	Input.action_press("move_right")
	await frames(tree,34)
	Input.action_release("move_right")
	if world.player.position.x < 14.0:
		errors.append("Timed shutters cannot be crossed without a dash")
	world.player.reset_at(Vector3(15.2,0.77,0))
	await frames(tree,20)
	for contact in world.contacts:
		game._fire_at(world.camera.unproject_position(contact.position))
		await frames(tree,24)
	if game.contact_hits != 3 or not game.tutorial_wave:
		errors.append("Mouse aim or training relay failed")
	world.player.reset_at(Vector3(23.2,0.76,0))
	game._unhandled_input(press("interact"))
	if game.scene != "desktop" or profile.progress.checkpoint != "desktop":
		errors.append("Tutorial exit did not save the Desktop checkpoint")
		game._open_room(false)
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
	await frames(tree,15)
	var above: Vector3 = world.player.position + Vector3.UP * 3.0
	game._fire_at(world.camera.unproject_position(above))
	if game.shots.is_empty() or absf(game.shots.back().velocity.x) > 0.02:
		errors.append("Vertical aiming still tracks the boss")
	await frames(tree,26)
	for i in range(3):
		game._fire_at(world.camera.unproject_position(world.boss.position))
		await frames(tree,31)
	if game.hp == game.MAX_HP:
		errors.append("Player pulse failed to reach the Resonator")
	if game.scene == "boss":
		for i in range(game.MAX_HP):
			game._damage()
	if not profile.progress.won or game.scene != "story":
		errors.append("Boss victory failed")
	profile.load_slot(3)
	if not profile.progress.won or profile.progress.checkpoint != "post":
		errors.append("Slot did not persist completed encounter")
	game._open_chapter("post")
	world.player.reset_at(Vector3(0.2,0.34,0))
	Input.action_press("move_right")
	await frames(tree,25)
	Input.action_release("move_right")
	if world.player.position.x <= world.story_objects.mira.x or world.story_art.mira.position.z >= 0.0:
		errors.append("The player must be able to walk in front of Mira")
	world.player.reset_at(Vector3(world.story_objects.mira.x,2.0,0.0))
	await frames(tree,60)
	if absf(world.player.position.y-0.33) > 0.12:
		errors.append("The player must land on the platform, even directly above Mira")
	for location in ["mira","written"]:
		world.player.reset_at(world.story_objects[location])
		game._unhandled_input(press("interact"))
		if location == "mira":
			if not game.painting.visible:
				errors.append("Mira's story must show the post office painting")
			if game.portrait.texture != world.mira_texture or world.mira_texture == world.cat.texture:
				errors.append("Mira's dialogue is using the wrong portrait")
			if world.story_objects.mira.y > 0.39:
				errors.append("Mira is floating above the platform")
			game.line.visible_characters = -1
			await tree.process_frame
			if game.line.get_line_count() < 2 or game.line.position.y + game.line.size.y >= game.advance.position.y:
				errors.append("Mira's dialogue must wrap above the footer (%d, %s)" % [game.line.get_line_count(),game.line.size])
			game._finish_story()
	if game.scene != "post_delivery" or profile.progress.mail_route != "written":
		errors.append("Mail route selection did not persist")
	if not is_instance_valid(world.ferry):
		errors.append("Delivery has no moving platform")
	for location in ["recipient","buffer_exit","chalk","signal"]:
		if not world.story_objects.has(location):
			errors.append("Missing story interaction %s" % location)
			break
		world.player.reset_at(world.story_objects[location])
		game._unhandled_input(press("interact"))
		if location in ["recipient","chalk"]:
			game._finish_story()
	profile.load_slot(3)
	if profile.progress.checkpoint != "buffer" or not profile.progress.mail_delivered or profile.progress.memory != "new":
		errors.append("Buffer and mail choices did not survive loading")
	await verify_campaign(game,world,profile,errors)
	if profile._read(profile.ACHIEVEMENTS_PATH).size() != profile.ACHIEVEMENTS.size():
		errors.append("Earned achievements must persist outside the save slot")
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
	if discord.APP_ID != "1578510303627321507":
		errors.append("Wrong Discord app")
	var update := root.get_node("/root/TomorrowUpdates")
	var candidates := [
		update_release("godot-2.5d-v1.0.8"),
		update_release("godot-2.5d-v1.0.12"),
		update_release("v9.0.0"),
		update_release("godot-2.5d-v1.1.0",true),
		update_release("godot-2.5d-v9.0.0",false,"https://example.com/installer.exe")
	]
	if update.select_release(candidates,"1.0.8").get("tag_name") != "godot-2.5d-v1.0.12":
		errors.append("Update did not select the newest valid asset on its own channel")
	if not update.select_release(candidates,"1.0.12").is_empty():
		errors.append("Update tried to downgrade or use the stable channel")
	verify_new_game(root,profile,errors)
	for error in errors:
		push_error(error)
	if errors.is_empty():
		print("Godot 2.5D slice smoke OK")
	tree.quit(0 if errors.is_empty() else 1)

static func verify_new_game(root: Node, profile: Node, errors: Array[String]) -> void:
	var old_run: Dictionary = profile.slot_data(3)
	var unlocked: Dictionary = profile.achievements.duplicate(true)
	root._return_to_menu()
	root.menu.get_child(1).pressed.emit()
	if root.settings_page != "saves":
		errors.append("New Game must open the save slot picker")
		return
	root.settings_rows.get_child(1).pressed.emit()
	root.settings_rows.get_child(-1).pressed.emit()
	if root.overwrite_slot != 0 or root.run.scene != "story" or not root.run.world.tutorial:
		errors.append("Starting an empty slot must open the prologue immediately")
		return
	root.run._finish_story()
	root._return_to_menu()
	var other_run: Dictionary = profile.slot_data(2)
	root.menu.get_child(1).pressed.emit()
	root.settings_rows.get_child(2).pressed.emit()
	root.settings_rows.get_child(-1).pressed.emit()
	if root.overwrite_slot != 3 or root.get_viewport().gui_get_focus_owner() != root.settings_rows.get_child(-1):
		errors.append("Overwriting a save must ask for confirmation with Cancel focused")
		return
	root._input(press("ui_cancel"))
	if root.overwrite_slot != 0 or profile.slot_data(3) != old_run:
		errors.append("Cancelling must preserve the occupied slot")
		return
	root.settings_rows.get_child(-1).pressed.emit()
	root.settings_rows.get_child(1).pressed.emit()
	if root.run.scene != "story" or not root.run.world.tutorial or profile.progress != profile.EMPTY_SLOT:
		errors.append("A confirmed overwrite must open the prologue with clean progress")
	root.run._finish_story()
	profile.load_slot(3)
	if profile.progress.checkpoint != "tutorial" or profile.progress.won or profile.progress.nico_delivered or not profile.progress.intro_seen:
		errors.append("The overwritten slot must reload the new playthrough")
	if profile.slot_data(2) != other_run or profile.achievements != unlocked:
		errors.append("Overwriting a slot must preserve other slots and achievements")

static func frames(tree: SceneTree, count: int) -> void:
	for i in range(count):
		await tree.physics_frame

static func verify_campaign(game: Node, world: Node, profile: Node, errors: Array[String]) -> void:
	game._finish_story()
	if not _visit(game,world,"token",errors):
		return
	world.player.reset_at(world.story_objects["nico"])
	game._unhandled_input(press("interact"))
	if world.story_art["nico"].texture != world.nico_texture or game.portrait.texture != world.nico_portrait:
		errors.append("Niko must have unique world art and a portrait in the quest")
	if not game.painting.visible:
		errors.append("Niko's dialogue must show the freight bridge painting")
	game._finish_story()
	for action in ["antenna","array_exit"]:
		if not _visit(game,world,action,errors):
			return
	if game.scene != "cargo_array":
		errors.append("The array gate opened without three reflectors")
		return
	for dish in ["dish_1","dish_2","dish_3"]:
		game._spawn(0,world.story_objects[dish] + Vector3.LEFT*0.3,Vector3.RIGHT*16,0.11,"#a7ffe5")
		game.campaign.tick(1.0/60.0)
	for action in ["array_exit","route_exit","route_exit","service_note","dial_2","dial_1","switch_exit"]:
		if not _visit(game,world,action,errors):
			return
	if game.scene != "cargo_switches" or game.campaign.cargo_stage != 0:
		errors.append("An incorrect combination must reset the switchboard")
		return
	for action in ["cargo_back","token"]:
		if not _visit(game,world,action,errors):
			return
	if game.scene != "cargo_switches":
		errors.append("Leaving the freight route must preserve the current room")
		return
	for action in ["dial_2","dial_4","dial_1","switch_exit","route_exit","route_exit"]:
		if not _visit(game,world,action,errors):
			return
	if not is_instance_valid(world.ferry):
		errors.append("The freight bridge must have a moving ferry")
	game.campaign.time = 3.39
	game.campaign.tick(1.0/60.0)
	if game.marks.size() != 1 or not game.hazards.is_empty():
		errors.append("Discharges must be announced before they can hit")
	var prior_deaths: int = profile.progress.deaths
	game._spawn(1,world.player.position+Vector3.UP*0.3,Vector3.DOWN*5.6,0.29,"#ff8c69")
	game.campaign.tick(1.0/60.0)
	if profile.progress.deaths != prior_deaths + 1 or game.scene != "cargo_span":
		errors.append("A bridge discharge must kill and restart the bridge")
	if not _visit(game,world,"span_exit",errors) or not _visit(game,world,"route_exit",errors):
		return
	# Verify the geometry independently of the vent timing.
	game.campaign.expedition.next_traps.fill(INF)
	var tree: SceneTree = world.get_tree()
	world.player.reset_at(Vector3(2.0,0.34,0))
	await frames(tree,8)
	for destination in [Vector2(5.4,0.1),Vector2(9.4,1.02),Vector2(13.4,1.40),Vector2(18.6,0.55)]:
		await jump_to(tree,world.player,destination.x)
		if absf(world.player.position.x-destination.x) > 0.85 or absf(world.player.position.y-destination.y-0.68) > 0.12:
			errors.append("Vault jump couldn't reach shelf %.1f: %s" % [destination.x,world.player.position])
			world.player.reset_at(Vector3(destination.x,destination.y+0.68,0))
			await frames(tree,8)
	for action in ["vault_exit","payload","vault_exit","route_exit","route_exit"]:
		if not _visit(game,world,action,errors):
			return
	if not _verify_guardian(game,world,profile,"cargo_customs",errors):
		return
	for action in ["route_exit","route_exit","route_exit","route_exit"]:
		if not _visit(game,world,action,errors):
			return
	if game.scene != "cargo_sockets":
		errors.append("The fuse room must lock the exit until all three breakers are active")
		return
	for action in ["fuse_one","fuse_two","fuse_three","route_exit","route_exit"]:
		if not _visit(game,world,action,errors):
			return
	if game.scene != "cargo_deadline" or not _visit(game,world,"clock_start",errors):
		errors.append("The deadline room must require the timer")
		return
	var prior: int = profile.progress.deaths
	game.campaign.expedition.elapsed = game.campaign.expedition.clock_deadline
	game.campaign.tick(1.0/60.0)
	if profile.progress.deaths != prior+1 or game.campaign.expedition.clock_deadline > 0.0:
		errors.append("Timeout must reset the same room and clear its timer")
	await _verify_active_deadline(game,world,profile,errors)
	if not _visit(game,world,"route_exit",errors) or not _verify_guardian(game,world,profile,"cargo_warden",errors):
		return
	for action in ["route_exit","uplink_b","uplink_a","uplink_b","uplink"]:
		if not _visit(game,world,action,errors):
			return
	if not profile.progress.nico_delivered or game.scene != "buffer":
		errors.append("Niko's delivery must return to the Buffer and persist")
	for action in ["city_exit","tape","keeper","roofs","rescue"]:
		if not _visit(game,world,action,errors):
			return
	world.player.reset_at(world.story_objects.atlas_exit)
	game._unhandled_input(press("interact"))
	if game.scene != "story" or world.chapter_room != "ruins_entry":
		errors.append("Entering the ruins must start the collapse scene")
		return
	game._next_page()
	if not world.collapse_started or world.ruin_debris.size() < 6:
		errors.append("The collapsed passage must animate falling rubble")
	game._finish_story()
	if not profile.progress.ruins_blocked or world.ruin_debris[0].position.y > 1.0:
		errors.append("The passage must remain buried after skipping the scene")
	await _verify_expansion_jumps(game,world,errors)
	game._open_chapter("ruins_entry")
	for area in ["ruins_entry","ruins_stair","ruins_water","ruins_chute","ruins_beams","ruins_wires","ruins_clock","ruins_roof",
		"ruins_lobby","ruins_bridge","ruins_tower","ruins_spire"]:
		if game.scene != area or not _visit(game,world,"route_exit",errors):
			errors.append("The ruin ascent skipped %s" % area)
			return
	if not _verify_guardian(game,world,profile,"ruins_engine",errors):
		return
	for action in ["route_exit","spring"]:
		if not _visit(game,world,action,errors):
			return
	game.campaign.health = 1
	game._spawn(0,world.boss.position + Vector3.LEFT * 0.3,Vector3.RIGHT * 16,0.11,"#a7ffe5")
	game.campaign.tick(1.0/60.0)
	game._finish_story()
	if not profile.progress.atlas_won:
		errors.append("A landed shot must finish the Watcher encounter")
	for action in ["atlas_record","quiet_signal","route_note","route_exit","route_exit","route_exit","route_exit","route_exit","route_exit","route_exit",
		"mira_receipt","chalk_bridge","reserve","full_record","route_exit","route_exit"]:
		if not _visit(game,world,action,errors):
			return
	game.campaign.time = game.campaign.next_pulse
	world.player.reset_at(Vector3(3.5,0.9,0))
	game.campaign.tick(1.0/60.0)
	if world.player.position.x > 0:
		errors.append("The Core's rewind must restore the player's earlier position")
	for action in ["node_a","node_b","node_c"]:
		if not _visit(game,world,action,errors):
			return
	profile.progress.reserve = false
	_visit(game,world,"split",errors)
	if not str(profile.progress.ending).is_empty():
		errors.append("The split ending must check the reserve and independent records")
	profile.progress.reserve = true
	for ending in ["evidence","evacuate","split"]:
		profile.progress.ending = ""
		_visit(game,world,ending,errors)
		if profile.progress.ending != ending:
			errors.append("Could not choose ending %s" % ending)
	_visit(game,world,"farewell_chalk",errors)
	world.player.reset_at(world.story_objects["send_letter"])
	game._unhandled_input(press("interact"))
	if game.pages.size() < 10:
		errors.append("The expanded ending must include the recovery conversation")
	for i in range(game.pages.size()):
		game._next_page()
	if world.chapter_room != "epilogue" or game.painting.visible:
		errors.append("The final cutscene did not reach the animated basement")
	profile.load_slot(3)
	if profile.progress.get("campaign_completed",false):
		errors.append("Completing the campaign must wait for the final cutscene")
	game._finish_story()
	profile.load_slot(3)
	if not profile.progress.relics_complete or profile.progress.ending != "split" or not profile.progress.campaign_completed:
		errors.append("The ending, relics, and campaign completion must survive reloading")

static func _verify_guardian(game: Node, world: Node, profile: Node, id: String, errors: Array[String]) -> bool:
	if game.scene != id or not is_instance_valid(world.boss) or not game.meter.visible:
		errors.append("The guardian did not appear: %s" % id)
		return false
	if not _visit(game,world,"route_exit",errors) or game.scene != id:
		errors.append("An active guardian must keep the exit locked")
		return false
	game.campaign.expedition.hp = 1
	game._spawn(0,world.boss.position+Vector3.LEFT*0.3,Vector3.RIGHT*16,0.11,"#a7ffe5")
	game.campaign.tick(1.0/60.0)
	if id not in profile.progress.expedition_bosses or game.meter.visible:
		errors.append("Guardian defeat did not save: %s" % id)
		return false
	game._retry_room()
	if world.boss.visible or game.meter.visible:
		errors.append("A defeated guardian must stay down on room reload")
		return false
	return true

static func _verify_active_deadline(game: Node, world: Node, profile: Node, errors: Array[String]) -> void:
	var tree: SceneTree = world.get_tree()
	var furthest := 0.0
	for wait_frames in range(0,150,5):
		game._retry_room()
		world.player.reset_at(Vector3(1.9,0.34,0))
		game._unhandled_input(press("interact"))
		var before: int = profile.progress.deaths
		await frames(tree,8+wait_frames)
		for destination in [Vector2(4.65,0.63),Vector2(8.65,1.73),Vector2(12.65,2.83),Vector2(16.65,3.96),Vector2(20.5,5.0)]:
			await jump_to(tree,world.player,destination.x,true)
			if profile.progress.deaths != before or absf(world.player.position.y-destination.y-0.68) > 0.13:
				break
			furthest = maxf(furthest,world.player.position.x)
		if profile.progress.deaths == before and world.player.position.x > 19.9 and world.player.position.y > 5.5:
			if game.campaign.expedition.clock_deadline > game.campaign.expedition.elapsed:
				return
	errors.append("Could not clear the countdown room with traps active, reached %.1f" % furthest)
	_visit(game,world,"clock_start",errors)

static func _verify_expansion_jumps(game: Node, world: Node, errors: Array[String]) -> void:
	var tree: SceneTree = world.get_tree()
	game.set_physics_process(false)
	for id in game.Campaign.Expedition.NEXT:
		if game.Campaign.Expedition.BOSSES.has(id):
			continue
		game._open_chapter(id)
		world.player.reset_at(Vector3(2.0,0.34,0))
		await frames(tree,8)
		var platforms: Array = game.Campaign.Maps.ROOMS[id][4]
		for index in range(1,platforms.size()):
			var target: Array = platforms[index]
			await jump_to(tree,world.player,target[0])
			if absf(world.player.position.x-float(target[0])) > 0.70 or absf(world.player.position.y-float(target[1])-0.68) > 0.12:
				errors.append("Geometry jump failed in %s, landing %d at %s" % [id,index,world.player.position])
				world.player.reset_at(Vector3(target[0],float(target[1])+0.68,0))
				await frames(tree,8)
	game._open_chapter("ruins_water")
	var platform: Dictionary = world.trap_platforms[0]
	world.player.reset_at(platform.body.position + Vector3.UP*0.68)
	await frames(tree,6)
	world.tick_trap_platforms(0.1)
	if platform.deadline <= 0.1:
		errors.append("Standing on a crumbling platform must arm it")
	world.tick_trap_platforms(0.75)
	await frames(tree,2)
	if not platform.shape.disabled or platform.surface.visible:
		errors.append("Crumbling platforms must remove their collision and surface")
	var grate: Dictionary = world.trap_platforms[1]
	world.tick_trap_platforms(3.0-fposmod(grate.body.position.x*0.27,3.45))
	await frames(tree,2)
	if not grate.shape.disabled:
		errors.append("A timed grate must switch off")
	game.set_physics_process(true)

static func _visit(game: Node, world: Node, action: String, errors: Array[String]) -> bool:
	if not world.story_objects.has(action):
		errors.append("Missing campaign interaction %s" % action)
		return false
	world.player.reset_at(world.story_objects[action])
	game._unhandled_input(press("interact"))
	game._finish_story()
	return true

static func jump_to(tree: SceneTree, cat: CharacterBody3D, x: float, quick_landing: bool = false) -> void:
	var direction := signf(x-cat.position.x)
	var action := "move_right" if direction > 0 else "move_left"
	Input.action_press(action)
	Input.action_press("jump")
	await frames(tree, 16)
	Input.action_release("jump")
	await frames(tree, 4)
	Input.action_press("jump")
	for i in range(40):
		if direction*(x-cat.position.x) <= 0.27:
			break
		await tree.physics_frame
	Input.action_release(action)
	await frames(tree, 9)
	Input.action_release("jump")
	for i in range(48):
		await tree.physics_frame
		if quick_landing and cat.is_on_floor():
			break

static func press(action: String) -> InputEventAction:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	return event

static func update_release(tag: String, draft: bool = false, url: String = "") -> Dictionary:
	const NAME := "KittyMemoryLeap2.5DInstaller.exe"
	if url.is_empty():
		url = "https://github.com/Kotyarkich/Kitty-Memory-Leap/releases/download/%s/%s" % [tag,NAME]
	return {"tag_name":tag,"draft":draft,"assets":[{"name":NAME,"browser_download_url":url}]}
