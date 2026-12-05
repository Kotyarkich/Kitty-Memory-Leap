extends RefCounted

const NEXT := {
	"ruins_entry":"ruins_stair", "ruins_stair":"ruins_water", "ruins_water":"ruins_chute",
	"ruins_chute":"ruins_beams", "ruins_beams":"ruins_wires", "ruins_wires":"ruins_clock",
	"ruins_clock":"ruins_roof", "ruins_roof":"ruins_lobby", "ruins_lobby":"ruins_bridge",
	"ruins_bridge":"ruins_tower", "ruins_tower":"ruins_spire", "ruins_spire":"ruins_engine", "ruins_engine":"atlas",
	"relay_tunnels":"relay_gallery", "relay_gallery":"relay_garden", "relay_garden":"relay_archive",
	"relay_archive":"relay_rack", "relay_rack":"relay_mirror", "relay_mirror":"relay_stack",
	"relay_stack":"assembly", "relay_gate":"relay_transit", "relay_transit":"core",
	"cargo_signal":"cargo_quench", "cargo_quench":"cargo_switches", "cargo_coolant":"cargo_crusher", "cargo_crusher":"cargo_span",
	"cargo_ramp":"cargo_vault", "cargo_cold":"cargo_night", "cargo_night":"cargo_customs",
	"cargo_customs":"cargo_verge", "cargo_verge":"cargo_orbit", "cargo_orbit":"cargo_sockets",
	"cargo_sockets":"cargo_deadline", "cargo_deadline":"cargo_warden", "cargo_warden":"cargo_uplink",
}
const BOSSES := {"ruins_engine":24, "cargo_customs":32, "cargo_warden":39}
const HAZARDS := {
	"ruins_lobby":[[6.65,1.5,"drop"],[6.8,4.5,"gate"],[6.9,7.75,"drop"],[10.55,9.25,"steam"]],
	"ruins_bridge":[[7.2,1.4,"gate"],[14.6,1.8,"gate"],[18.7,2.9,"drop"]],
	"ruins_tower":[[6.9,0.9,"steam"],[6.65,3.48,"gate"],[6.75,6.48,"drop"],[10.65,9.18,"gate"]],
	"ruins_spire":[[6.8,2.55,"drop"],[6.66,5.32,"steam"],[6.79,8.15,"gate"],[14.62,10.45,"gate"]],
	"relay_tunnels":[[6.8,1.1,"steam"],[10.65,2.15,"gate"],[18.3,2.35,"cross"]],
	"relay_archive":[[6.7,1.4,"gate"],[14.7,3.75,"drop"]],
	"relay_mirror":[[6.8,1.45,"gate"],[14.7,1.83,"gate"]],
	"relay_transit":[[6.8,1.13,"gate"],[10.8,1.63,"steam"],[14.65,2.85,"gate"]],
	"cargo_quench":[[6.7,1.44,"steam"],[10.66,2.54,"gate"],[14.80,3.6,"steam"],[18.65,4.64,"drop"]],
	"cargo_verge":[[6.75,1.85,"gate"],[10.63,2.6,"cross"],[14.65,3.95,"gate"],[18.6,5.04,"drop"]],
	"cargo_sockets":[[6.7,1.5,"drop"],[10.7,2.66,"gate"],[14.8,3.62,"gate"],[18.5,4.55,"steam"]],
	"cargo_deadline":[[6.72,1.52,"gate"],[10.7,2.76,"steam"],[14.7,3.91,"gate"],[18.57,4.94,"drop"]],
	"ruins_stair":[[12.0,3.0,"drop"],[18.3,4.2,"drop"]],
	"ruins_water":[[7.0,1.1,"steam"],[14.45,2.56,"steam"]],
	"ruins_chute":[[6.4,3.5,"drop"],[9.8,4.75,"drop"]],
	"ruins_beams":[[10.95,2.2,"drop"],[18.35,4.2,"drop"]],
	"ruins_wires":[[7.0,1.38,"cross"],[15.0,3.15,"cross"]],
	"ruins_clock":[[10.8,2.2,"steam"],[18.55,4.05,"cross"]],
	"ruins_roof":[[6.8,1.55,"cross"],[11.1,2.30,"drop"],[15.35,3.55,"steam"]],
	"relay_gallery":[[7.3,1.2,"cross"],[15.65,1.6,"cross"]],
	"relay_garden":[[7.4,1.15,"steam"],[16.4,1.77,"steam"]],
	"relay_rack":[[7,1.7,"cross"],[15.7,3.4,"drop"]],
	"relay_stack":[[7.6,1.4,"drop"],[15.8,1.9,"drop"]],
	"relay_gate":[[6.9,1.35,"steam"],[11.35,1.95,"drop"],[16.15,2.8,"cross"]],
	"cargo_array":[[7.4,1.27,"cross"],[12.05,1.7,"drop"],[16.7,1.25,"cross"]],
	"cargo_switches":[[7.9,1.6,"drop"],[12.6,1.7,"steam"],[17.6,1.15,"cross"]],
	"cargo_signal":[[6.65,1.6,"cross"],[10.75,2.65,"drop"],[14.65,3.4,"steam"],[18.5,4.25,"drop"]],
	"cargo_coolant":[[6.5,1.2,"steam"],[10.45,1.95,"steam"],[14.55,2.55,"steam"],[18.5,3.4,"cross"]],
	"cargo_crusher":[[6.85,1.55,"drop"],[10.8,1.85,"drop"],[14.8,2.6,"drop"],[18.5,3.4,"cross"]],
	"cargo_ramp":[[6.7,1.8,"cross"],[10.6,2.7,"drop"],[14.6,3.95,"steam"],[18.5,4.8,"cross"]],
	"cargo_vault":[[7.4,0.98,"drop"],[11.4,1.7,"steam"],[16.55,1.6,"drop"]],
	"cargo_cold":[[6.8,1.65,"steam"],[10.9,1.45,"cross"],[14.85,1.6,"steam"],[19,2.3,"drop"]],
	"cargo_night":[[6.9,1.4,"cross"],[10.6,2.45,"drop"],[14.7,3.15,"cross"],[18.65,4.0,"steam"]],
	"cargo_orbit":[[6.8,1.8,"drop"],[10.6,2.85,"steam"],[14.7,3.9,"drop"],[18.5,4.95,"cross"]],
	"cargo_uplink":[[7.9,1.3,"drop"],[13.05,1.1,"cross"],[17.65,1.3,"steam"]],
}
const NOTES := {
	"relay_tunnels":["На кабельной бирке написано: «Входящий голос нельзя считать согласием». Бирка разрезана там, где начинается подпись.","The cable tag reads: “An incoming voice does not constitute consent.” Someone cut through the signature."],
	"relay_mirror":["Обе записи отвечают твоим голосом. Только одна каждый раз ждёт четвёртого удара.","Both recordings answer in your voice. Only one waits for the fourth knock."],
	"ruins_entry":["Подъёмник обесточен. Если лестница заскрипит, шагай дальше. Если она перестанет скрипеть, прыгай.","Lift offline. If a stair creaks, keep walking. If it stops creaking, jump."],
	"ruins_wires":["Зелёная решётка держит вес. Оранжевые полосы означают, что пол вот-вот отключится.","Green grates can hold your weight. Orange stripes mean the floor is about to switch off."],
	"relay_gallery":["Здесь хранили приветствия. Когда стало не хватать места, архив начал выдавать всем один голос. Мира первой заметила подмену.","They stored greetings here. When space ran out, the archive gave everyone the same voice. Mira noticed first."],
	"relay_garden":["На пакете семян написано: «Поливать раз в неделю». Кто-то приписал: «В этой неделе восемь понедельников».","The seed packet says: “Water once a week.” Someone added: “This week has eight Mondays.”"],
	"relay_rack":["На дорожке есть два вдоха. Один принадлежит тому, кто задал вопрос. Второй обрезали вместе с ответом.","There are two breaths on the tape. One belongs to the person asking. The second was cut along with the answer."],
	"relay_stack":["Мелок оставил здесь запасную плёнку. На коробке: «Если снова забудешь меня, сначала послушай сторону Б».","Chalk left a spare tape here. The box says: “If you forget me again, play side B first.”"],
	"relay_gate":["Переключатель выхода снаружи. Канал 01 принимает короткий ответ: три удара, пауза, один удар.","The exit switch is on the outside. Channel 01 accepts a short reply: three knocks, a pause, one knock."],
}

var run: Node
var room_id := ""
var elapsed := 0.0
var next_attack := 0.0
var wave := 0
var hp := 0
var next_traps: Array[float] = []
var clock_deadline := 0.0
var fuses: Array[String] = []

func _init(game: Node) -> void:
	run = game

func enter(id: String) -> void:
	room_id = id
	elapsed = 0
	wave = 0
	next_attack = 1.75
	hp = BOSSES.get(id,0)
	clock_deadline = 0.0
	fuses.clear()
	next_traps.clear()
	var emitters: Array = HAZARDS.get(id,[])
	for index in range(emitters.size()):
		next_traps.append(0.85 + index*0.59)
	if hp > 0:
		run.world.boss.visible = not cleared()
		run.meter.max_value = hp
		run.meter.value = hp
		run.meter.visible = not cleared()

func cleared() -> bool:
	var defeated: Array = SliceProfile.progress.expedition_bosses
	return room_id in defeated

func next_room() -> String:
	return NEXT.get(room_id,"")

func hint() -> String:
	if room_id == "cargo_deadline" and clock_deadline > 0.0:
		return SliceProfile.local("До отключения: %d с","Until shutdown: %d s") % ceili(clock_deadline-elapsed)
	if room_id == "cargo_sockets":
		return SliceProfile.local("Предохранители: %d/3","Fuses: %d/3") % fuses.size()
	if hp > 0 and not cleared():
		return SliceProfile.local("Короткие вспышки показывают направление удара.","Brief flashes show where attacks are headed.")
	if room_id.begins_with("cargo"):
		return SliceProfile.local("Оранжевые платформы осыпаются. Мигающие решётки гаснут.","Orange platforms crumble. Blinking grates switch off.")
	if room_id.begins_with("ruins"):
		return SliceProfile.local("Ищи следующий пролёт выше. Красная вспышка предупреждает о ловушке.","Look up for the next landing. Red flashes warn of traps.")
	return ""

func tick(delta: float) -> void:
	elapsed += delta
	if clock_deadline > 0.0 and elapsed >= clock_deadline:
		run._death()
		return
	run.world.tick_trap_platforms(elapsed)
	var emitters: Array = HAZARDS.get(room_id,[])
	var player: Vector3 = run.world.player.position
	var hard := room_id.begins_with("cargo")
	for index in range(emitters.size()):
		var emitter: Array = emitters[index]
		if elapsed < next_traps[index] or absf(player.x-float(emitter[0])) > 5.1:
			continue
		var at := Vector3(emitter[0],emitter[1],0)
		if absf(player.y-at.y) > 3.2:
			continue
		var speed := 6.8 if hard else 5.15
		var warning := 0.53 if hard else 0.7
		match emitter[2]:
			"drop": run._mark(at+Vector3.UP*1.95,Vector3.DOWN*speed,0.27,warning)
			"steam": run._mark(at+Vector3.DOWN*2.15,Vector3.UP*speed,0.29,warning)
			"cross": run._mark(at,Vector3.LEFT*speed,0.21,warning)
			"gate":
				var side := 1.0 if (floori(elapsed)+index)%2 == 0 else -1.0
				run._mark(at,Vector3.RIGHT*side*speed,0.25,warning)
				run._mark(at+Vector3.UP*0.98,Vector3.LEFT*side*speed,0.22,warning+0.26)
		next_traps[index] = elapsed + (1.7 if hard else 2.45) + index*0.15
	if hp > 0 and not cleared():
		_boss(delta, player)
	elif not HAZARDS.has(room_id):
		return
	if elapsed == 0.0:
		return
	run._tick_marks(delta)
	_advance_hazards(delta, player)
	if hp > 0 and not cleared() and elapsed > 0.0:
		_advance_shots(delta)

func _advance_hazards(delta: float, player: Vector3) -> void:
	for i in range(run.hazards.size()-1,-1,-1):
		var pulse: Dictionary = run.hazards[i]
		var old: Vector3 = pulse.node.position
		var next: Vector3 = old + pulse.velocity*delta
		pulse.node.position = next
		if run._near_path(player,old,next,pulse.radius+0.16):
			run._death()
			return
		if next.x < -5 or next.x > 25 or next.y < -3 or next.y > 14:
			pulse.node.queue_free()
			run.hazards.remove_at(i)

func _boss(delta: float, at: Vector3) -> void:
	var hard := room_id.begins_with("cargo")
	var phase := 1 if hp * 2 <= int(BOSSES[room_id]) else 0
	if room_id == "cargo_warden":
		_warden(delta,at,phase)
		return
	var center := Vector3(11.4 + sin(elapsed*(1.10 if hard else 0.68))*(6.9 if hard else 4.1),
		(2.0 if hard else 2.9) + sin(elapsed*1.48)*0.66,0)
	run.world.boss.position = run.world.boss.position.lerp(center,minf(1.0,delta*5))
	run.world.boss.rotation.z = sin(elapsed*3)*0.11
	var hue := Color("#ff9ec4") if hard else Color("#ffc598")
	run.world.boss.modulate = run.world.boss.modulate.lerp(hue,minf(1.0,delta*6))
	if run.world.boss.position.distance_to(at) < (0.62 if hard else 0.65):
		run._death()
		return
	run._try_fire(delta)
	if elapsed < next_attack:
		return
	var origin: Vector3 = run.world.boss.position
	var speed := 8.25 if hard else 6.1
	match wave % (4 if phase > 0 else 3):
		0:
			var count := 5 + phase*2 if hard else 3 + phase*2
			var aim := atan2(at.y-origin.y,at.x-origin.x)
			for i in range(count):
				var angle := aim + (i-(count-1)*0.5)*0.29
				run._mark(origin,Vector3(cos(angle),sin(angle),0)*speed,0.22,0.58+i*0.028)
		1:
			var direction := 1.0 if at.x >= 10 else -1.0
			var edge := 0.45 if direction > 0 else 21.4
			run._mark(Vector3(edge,0.68,0),Vector3.RIGHT*direction*speed,0.29,0.68)
			run._mark(Vector3(edge,2.2,0),Vector3.RIGHT*direction*speed,0.27,0.86)
			if hard and phase > 0:
				run._mark(Vector3(21.85-edge,1.35,0),Vector3.LEFT*direction*speed,0.22,1.02)
		2:
			for i in range(6 if hard else 4):
				var lane := i*(3.25 if hard else 4.45)+2.4+float(wave%2)*1.22
				var rise := hard and i%2 == 1
				run._mark(Vector3(lane,-0.55 if rise else 5.3,0),
					(Vector3.UP if rise else Vector3.DOWN)*speed,0.28,0.61+i*0.065)
		3:
			if hard:
				for i in range(3):
					var lane := clampf(at.x+(i-1)*1.45,1.3,21.25)
					run._mark(Vector3(lane,5.45,0),Vector3.DOWN*9.3,0.29,0.55+i*0.19)
			else:
				for direction in [-1.0,1.0]:
					for height in [0.62,1.75]:
						run._mark(Vector3(10.0,height,0),Vector3.RIGHT*direction*6.45,0.27,0.72+height*0.14)
	wave += 1
	next_attack = elapsed + (2.05 if hard else 2.8) - phase*0.33

func _warden(delta: float, at: Vector3, phase: int) -> void:
	var center := Vector3(11.4 + 4.8*sin(elapsed*0.86),3.25+0.48*cos(elapsed*2.5),0)
	run.world.boss.position = run.world.boss.position.lerp(center,minf(1.0,delta*6.0))
	run.world.boss.rotation.z = sin(elapsed*4.5)*0.18
	run.world.boss.modulate = run.world.boss.modulate.lerp(Color("#bdb5ff"),minf(1.0,delta*5.0))
	if run.world.boss.position.distance_to(at) < 0.64:
		run._death()
		return
	run._try_fire(delta)
	if elapsed < next_attack:
		return
	match wave%3:
		0:
			var mid := clampf(at.x,2.0,20.4)
			for i in range(5):
				var lane := clampf(mid+(i-2)*1.85,0.25,22.0)
				var from_floor := i%2 == phase
				run._mark(Vector3(lane,0.05 if from_floor else 5.25,0),
					(Vector3.UP if from_floor else Vector3.DOWN)*8.5,0.25,0.59+absf(i-2)*0.12)
		1:
			var height := 0.72 if wave%2 else 1.74
			run._mark(Vector3(-1,height,0),Vector3.RIGHT*9.2,0.28,0.62)
			run._mark(Vector3(22.5,height+1.1,0),Vector3.LEFT*8.5,0.31,0.86)
		2:
			for origin: Vector3 in [Vector3(4.25,3.8,0),Vector3(18.9,3.8,0)]:
				var direction := (at-origin).normalized()
				for spread in [-0.17,0.17]:
					run._mark(origin,direction.rotated(Vector3.BACK,spread)*8.2,0.25,0.62+absf(origin.x-at.x)*0.022)
	wave += 1
	next_attack = elapsed + 2.15 - phase*0.37

func _advance_shots(delta: float) -> void:
	for i in range(run.shots.size()-1,-1,-1):
		var pulse: Dictionary = run.shots[i]
		var old: Vector3 = pulse.node.position
		var next: Vector3 = old + pulse.velocity*delta
		pulse.node.position = next
		var hit: bool = run._near_path(run.world.boss.position,old,next,0.72)
		if hit or next.x < -5 or next.x > 25 or next.y < -3 or next.y > 14:
			pulse.node.queue_free()
			run.shots.remove_at(i)
		if not hit:
			continue
		hp -= 1
		run.meter.value = hp
		run.world.boss.modulate = Color("#ff515c")
		run._play("hit")
		if hp == 0:
			SliceProfile.progress.expedition_bosses.append(room_id)
			SliceProfile.save_slot()
			run.meter.hide()
			run._clear_projectiles()
			run.world.animate_guardian_fall()
			run._play("wave",0.63)
			return
