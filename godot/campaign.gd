extends RefCounted

const Maps := preload("res://campaign_maps.gd")
const Expedition := preload("res://expedition.gd")
const DISHES := ["dish_1","dish_2","dish_3"]
const CODE := ["dial_2","dial_4","dial_1"]
const RELICS := ["token","tape","spring"]
const ACTIONS := {
	"route_exit": ["пройти дальше","move on"],
	"route_note": ["осмотреть находку","inspect the item"],
	"fuse_one": ["вставить первый предохранитель","insert the first fuse"],
	"fuse_two": ["вставить второй предохранитель","insert the second fuse"],
	"fuse_three": ["вставить третий предохранитель","insert the third fuse"],
	"clock_start": ["запустить резерв на 18 секунд","start the 18-second backup"],
	"token": ["осмотреть жетон маршрута 42","inspect the Route 42 token"],
	"tape": ["прослушать кассету","play the cassette"],
	"spring": ["поднять пружинный брелок","pick up the spring keyring"],
	"keeper": ["поговорить с Привратницей","talk to the Gatekeeper"],
	"roofs": ["открыть путь по крышам","open the rooftop route"],
	"canal": ["открыть путь через канал","open the canal route"],
	"rescue": ["вывести жителей","lead the residents out"],
	"atlas_exit": ["войти в Атлас","enter the Atlas"],
	"atlas_record": ["прочитать запись Смотрителя","read the Watcher's recording"],
	"quiet_signal": ["отбить четыре удара","send four knocks"],
	"mira_receipt": ["забрать квитанцию Миры","take Mira's receipt"],
	"chalk_bridge": ["подать сигнал Мелку","signal Chalk"],
	"reserve": ["открыть резерв","open the reserve"],
	"full_record": ["воспроизвести полную запись","play the complete recording"],
	"node_a": ["передать сигнал в узел A","signal node A"],
	"node_b": ["передать сигнал в узел B","signal node B"],
	"node_c": ["передать сигнал в узел C","signal node C"],
	"evidence": ["отправить доказательство","send the evidence"],
	"evacuate": ["эвакуировать жителей","evacuate the residents"],
	"split": ["разделить канал","split the channel"],
	"send_letter": ["отправить письмо себе","mail the letter to yourself"],
	"farewell_mira": ["услышать Миру","hear Mira"],
	"farewell_chalk": ["услышать Мелка","hear Chalk"],
	"mail_return": ["вернуться к жетону","return to the freight token"],
	"nico": ["поговорить с Нико","talk to Niko"],
	"antenna": ["выйти на антенное поле","enter the antenna array"],
	"array_exit": ["проверить питание ворот","check the gate's power"],
	"service_note": ["прочитать записку техника","read the technician's note"],
	"dial_1": ["нажать кнопку 1","press button 1"],
	"dial_2": ["нажать кнопку 2","press button 2"],
	"dial_4": ["нажать кнопку 4","press button 4"],
	"switch_exit": ["открыть затвор","open the shutter"],
	"span_exit": ["войти в хранилище","enter the vault"],
	"vault_exit": ["выйти к передатчику","go to the uplink"],
	"uplink_a": ["подключить контейнер","connect the payload"],
	"uplink_b": ["подтвердить адрес","confirm the address"],
	"payload": ["забрать контейнер","collect the payload"],
	"uplink": ["отправить «Душу планеты 42»","send the Soul of Planet 42"],
	"cargo_back": ["вернуться к основному пути","return to the main route"],
}

var run: Node
var expedition: Expedition
var time := 0.0
var next_pulse := 0.0
var health := 0
var visited: Dictionary = {}
var dwell: Dictionary = {}
var rewind_at := Vector3.ZERO
var rewind_mark := false
var signals: Array[String] = []
var cargo_stage := 0

func _init(game: Node) -> void:
	run = game
	expedition = Expedition.new(game)

func enter(id: String) -> void:
	time = 0
	next_pulse = 3.4
	visited.clear()
	signals.clear()
	cargo_stage = 0
	rewind_mark = false
	rewind_at = run.world.player.position
	run.fire = 0
	health = 16
	expedition.enter(id)
	if id == "ruins_entry":
		if SliceProfile.progress.ruins_blocked:
			run.world.place_ruin_debris()
		else:
			_ruins_intro()
	if id == "atlas":
		run.world.boss.visible = not bool(SliceProfile.progress.atlas_won)
		run.meter.max_value = health
		run.meter.value = health
		run.meter.visible = run.world.boss.visible

func title(id: String) -> String:
	var room: Array = Maps.ROOMS[id]
	return SliceProfile.local(room[0],room[1])

func hint(action: String) -> String:
	if run.scene == "core" and rewind_mark:
		return SliceProfile.local("Ядро готовит откат. Держись рядом с активированным узлом.","The Core is preparing a rewind. Stay near an active relay.")
	if run.scene == "cargo_array" and action not in ACTIONS:
		return SliceProfile.local("%s · попади в отражатели  %d/3","%s · shoot the reflectors  %d/3") % [SliceProfile.binding_name("shoot"),signals.size()]
	if run.scene == "cargo_span" and action.is_empty():
		return SliceProfile.local("Дождись парома. Красные метки предупреждают о разряде.","Wait for the ferry. Red marks warn of a discharge.")
	if run.scene == "cargo_switches" and action.is_empty():
		return SliceProfile.local("Коммутатор: %d/3","Switchboard: %d/3") % cargo_stage
	var text: Array = ACTIONS.get(action,[])
	if not text.is_empty():
		return "%s · %s" % [SliceProfile.binding_name("interact"),SliceProfile.local(text[0],text[1])]
	match run.scene:
		"atlas": return SliceProfile.local("Смотритель запоминает, где ты задерживаешься.","The Watcher remembers where you linger.")
		"core":
			return SliceProfile.local("Сигналы узлов %d/3 переживают откат.","Relay signals survive a rewind. %d/3.") % signals.size()
		"quiet": return SliceProfile.local("Пока музыку заглушили, прислушайся к шагам.","With the music gone, listen to your footsteps.")
	return expedition.hint()

func _ruins_intro() -> void:
	var collapse := _line("Архивист","Archivist","Проход просел. Обратно к городу уже не выбраться.","The passage collapsed. There's no way back to the city through here.")
	collapse.append(func():
		run._play("hit",0.53)
		run.world.animate_ruin_collapse())
	run._story([
		_line("Архивист","Archivist","За этой дверью была лестница. Странно, я помню, как здесь скрипели ступеньки.","There was a staircase behind this door. Strange. I remember how those steps creaked."),
		collapse,
		_line("Канал 01","Channel 01","Вижу твою тень на верхних этажах. Поднимайся. Я попробую удержать свет.","I can see your shadow on the upper floors. Climb. I'll try to keep the lights on.")
	],func():
		SliceProfile.progress.ruins_blocked = true
		SliceProfile.save_slot()
		run.world.place_ruin_debris()
		run._resume("ruins_entry"))

func _expedition_action(id: String) -> void:
	if id == "route_note":
		var note: Array = Expedition.NOTES.get(run.scene,[])
		if not note.is_empty():
			say("Архивная заметка","Archive note",note[0],note[1])
		return
	if id.begins_with("fuse_"):
		if id not in expedition.fuses:
			expedition.fuses.append(id)
			_cargo_light(id)
		return
	if id == "clock_start":
		if expedition.clock_deadline == 0.0:
			expedition.clock_deadline = expedition.elapsed + 18.0
			_cargo_light(id)
		return
	var room := expedition.next_room()
	if room.is_empty():
		return
	if Expedition.BOSSES.has(run.scene) and not expedition.cleared():
		say("Архивист","Archivist","Выход заперт, пока работает охрана.","The exit is locked while the guardian is active.")
	elif run.scene == "cargo_sockets" and expedition.fuses.size() < 3:
		say("Нико","Niko","Горят не все три индикатора. Проверь предохранители на площадках I, II и III.","All three indicators need to be lit. Check the fuses on landings I, II and III.")
	elif run.scene == "cargo_deadline" and expedition.clock_deadline == 0.0:
		say("Нико","Niko","Резервный таймер у входа. Пробеги до выхода, пока он тикает.","The backup timer is at the entrance. Get to the exit while it's running.")
	elif run.scene.begins_with("cargo"):
		_cargo_checkpoint(room)
	else:
		_leave_expanded_room(room)

func _leave_expanded_room(room: String) -> void:
	match run.scene:
		"ruins_lobby":
			var signal_page := _line("Канал 01","Channel 01","На твоей схеме появился новый пролёт. У нас здесь такой же рисунок, только чьей-то рукой на стене.","A new flight showed up on your map. There's one just like it here, drawn on the wall by hand.")
			signal_page.append(func(): run.world.animate_outbox())
			_transition([signal_page,
				_line("Архивист","Archivist","На ступеньках стоит дата. Она старше архива. Может, кто-то поднимался до меня?","There's a date on the steps. It predates the archive. Did someone climb here before me?")],room)
		"relay_archive":
			_transition([
				_line("Мира","Mira","Я узнала голос, который диктует время. Он приходил каждую ночь и просил оставить окно открытым.","I recognized the voice reading the time. It came every night and asked me to leave a window open."),
				_line("Архивист","Archivist","Когда услышишь его снова, попроси назвать своё имя. Посмотрим, что система решит вырезать.","Next time you hear it, ask for its name. Let's see what the system chooses to cut.")],room)
		"relay_mirror":
			var transfer := _line("Мелок","Chalk","Слушай левую катушку. Правая отвечает прежде, чем ты успеваешь закончить вопрос.","Listen to the left reel. The right one answers before you've finished the question.")
			transfer.append(func():
				run._play("letter",0.65)
				run.world.animate_outbox())
			_transition([transfer,
				_line("Архивист","Archivist","Так записано моё «да». Где-то есть дорожка, на которой остался весь вопрос.","That's how they recorded my yes. Somewhere, there's a track that still has the whole question.")],room)
		_:
			run._chapter_checkpoint(room)

func say(ru: String,en: String, text_ru: String,text_en: String) -> void:
	var id: String = run.scene
	run._story([_line(ru,en,text_ru,text_en)],func(): run._resume(id))

func _line(ru: String,en: String,text_ru: String,text_en: String) -> Array:
	return [SliceProfile.local(ru,en),SliceProfile.local(text_ru,text_en)]

func _transition(pages: Array, room: String) -> void:
	run._story(pages,func(): run._chapter_checkpoint(room))

func act(id: String) -> void:
	if id in RELICS:
		_relic(id)
		return
	match id:
		"route_exit","route_note","fuse_one","fuse_two","fuse_three","clock_start":
			_expedition_action(id)
		"keeper":
			visited[id] = true
			say("Привратница","Gatekeeper","Жильцы сами попросили запереть эти комнаты. Но ставни уже падают. Выбирай: крыши или канал.","The residents asked me to lock those rooms. The shutters are falling. Choose the rooftops or the canal.")
		"roofs","canal":
			if not visited.has("keeper"):
				say("Архивист","Archivist","Сначала поговорю с Привратницей у колокола.","I'll talk to the Gatekeeper by the bell first.")
				return
			SliceProfile.progress.city_route = id
			run._chapter_checkpoint("city_rescue")
		"rescue":
			SliceProfile.progress.city_rescued = true
			SliceProfile.save_slot()
			if SliceProfile.progress.city_route == "roofs":
				say("Жительница","Resident","Мы выведем остальных с крыши. Путь к Атласу открыт.","We'll lead the others off the roof. The Atlas is open.")
			else:
				say("Перевозчик","Ferryman","Лодка прошла под ставнями. Дальше тебя пустят в Атлас.","The boat made it under the shutters. You can go on to the Atlas.")
		"atlas_exit":
			if SliceProfile.progress.get("city_rescued",false):
				run._chapter_checkpoint("ruins_entry")
			else:
				say("Архивист","Archivist","На площадке ещё ждут жители.","The residents are still waiting at the refuge.")
		"atlas_record":
			if not SliceProfile.progress.atlas_won:
				say("Терминал","Terminal","Доступ держит Смотритель.","The Watcher still controls access.")
				return
			_transition([
				_line("Запись","Recording","Согласие получено. Ответ участника: «Да». Начало записи отсутствует.","Consent received. Subject response: “Yes.” Start of recording missing."),
				_line("Архивист","Archivist","Я узнаю свой голос. Какой вопрос мне задали?","That's my voice. What did they ask me?")],"quiet")
		"quiet_signal":
			run._play("letter",0.58)
			_transition([
				_line("Канал 01","Channel 01","Тук, тук, тук… тук.","Knock, knock, knock… knock."),
				_line("Архивист","Archivist","Пауза перед последним ударом. Я знал, что она будет.","The pause before the last knock. I knew it would be there.")],"relay_tunnels")
		"mira_receipt":
			SliceProfile.progress.receipt = true
			SliceProfile.save_slot()
			var personal: bool = SliceProfile.progress.mail_route == "written"
			say("Мира","Mira","Это моя подпись. Терминал её не перепишет." if personal else "Вот системная квитанция. Присмотрись, где должен быть мой почерк.","That's my signature. A terminal can't rewrite it." if personal else "Here's the printed receipt. Look at the spot where my handwriting ought to be.")
		"chalk_bridge":
			SliceProfile.progress.bridge_ready = true
			SliceProfile.save_slot()
			var memory: bool = SliceProfile.progress.memory == "new"
			say("Мелок","Chalk","Он запомнил новый сигнал. Если меня сотрут, он всё равно сможет открыть мост." if memory else "Он свистит нашу мелодию. Пока мы поём вместе, мост держится.","He remembers the new signal. Even if I'm erased, he can still open the bridge." if memory else "He's whistling our tune. The bridge holds while we sing together.")
		"reserve":
			SliceProfile.progress.reserve = true
			SliceProfile.save_slot()
			say("Терминал","Terminal","Резерв открыт. Для двух одновременных отправок нужна независимая запись.","Reserve open. Two simultaneous transmissions need an independent record.")
		"full_record":
			if not SliceProfile.progress.get("receipt",false) or not SliceProfile.progress.get("bridge_ready",false):
				say("Архивист","Archivist","Нужны квитанция Миры и сигнал Мелка. Иначе запись не переживёт сброс.","I need Mira's receipt and Chalk's signal. The record won't survive a reset without them.")
				return
			_transition([
				_line("Исходная запись","Original recording","Проверка связи. «Ты меня слышишь?» Ответ: «Да». Процедура согласования пропущена.","Link check. “Can you hear me?” Response: “Yes.” Consent procedure bypassed."),
				_line("Камера за дверью","Hall camera","На табличке за дверью написано «Кабинет информатики». Ты вспоминаешь, как дверь запирали ключом.","The sign on the door says “Computer Lab.” You remember a key turning in the lock."),
				_line("Архивист","Archivist","Я недавно перевёлся в девятый класс. Учитель попросил остаться после уроков. Это я стучал в дверь подвала.","I'd just transferred into ninth grade. The teacher asked me to stay after class. I was the one knocking on the basement door."),
				_line("Ядро","Core","Твоё тело живо. Образ кота я нашло на полях твоей тетради. Удержание защищает тебя, пока я вижу твоё состояние.","Your body is alive. I found the cat in the margin of your notebook. Keeping you here lets me monitor your condition."),
				_line("Архивист","Archivist","Можешь открыть дверь? Я сам решу, выходить ли мне.","Can you open the door? I'll decide whether to go through.")],"relay_gate")
		"node_a","node_b","node_c":
			if not signals.has(id):
				signals.append(id)
				run._play("letter",0.8 + 0.2*signals.size())
			if signals.size() == 3:
				run._chapter_checkpoint("dispatch")
		"evidence","evacuate","split":
			_choose_ending(id)
		"send_letter":
			if str(SliceProfile.progress.ending).is_empty():
				say("Ядро","Core","Сначала реши, что отправить по открытому каналу.","First decide what to send through the open channel.")
			elif SliceProfile.progress.ending == "split" and not SliceProfile.progress.has("farewell"):
				say("Ядро","Core","Остался один голос. Подойди к Мире или Мелку.","One voice can still get through. Go to Mira or Chalk.")
			else:
				_epilogue()
		"farewell_mira","farewell_chalk":
			if SliceProfile.progress.ending == "split" and not SliceProfile.progress.has("farewell"):
				SliceProfile.progress.farewell = id
				SliceProfile.save_slot()
				if id == "farewell_mira":
					say("Мира","Mira","Я больше не кладу письма на пустой подоконник. Твоё тоже дойдёт.","I don't leave letters on empty sills anymore. Yours will get there too.")
				else:
					say("Мелок","Chalk","Если забудешь эту мелодию, я её для тебя повторю.","If you forget the tune, I'll play it back for you.")
		"mail_return":
			run._chapter_checkpoint("buffer")
		"nico","antenna","array_exit","service_note","dial_1","dial_2","dial_4","switch_exit","span_exit","payload","vault_exit","uplink_a","uplink_b","uplink","cargo_back":
			_cargo(id)

func _relic(id: String) -> void:
	var picked: Array = SliceProfile.progress.relics
	if not picked.has(id):
		picked.append(id)
		SliceProfile.progress.relics_complete = picked.size() == RELICS.size()
		SliceProfile.save_slot()
		run._play("letter")
	match id:
		"token":
			if not SliceProfile.progress.nico_delivered:
				SliceProfile.progress.cargo_return = "buffer"
				run._chapter_checkpoint(str(SliceProfile.progress.cargo_checkpoint))
			else:
				say("Жетон 42","Token 42","На обороте теперь стоит «Доставлено».","The reverse now reads “Delivered.”")
		"tape":
			run._play("voice",0.56)
			say("Кассета","Cassette","Три коротких удара. Пауза. Четвёртый. Ты невольно повторяешь ритм.","Three quick knocks. A pause. The fourth. You tap back without thinking.")
		"spring":
			say("Брелок X","X keyring","Пружина щёлкает, но больше не срабатывает.","The spring clicks, but it won't fire anymore.")

func _cargo(id: String) -> void:
	match id:
		"nico":
			cargo_stage = 1
			run._story([
				_line("Нико","Niko","Я Нико, курьер. В контейнере «Душа планеты 42» лежат последние позывные станции.","I'm Niko, a courier. The Soul of Planet 42 holds the station's last callsigns."),
				_line("Нико","Niko","Обещал доставить груз до рассвета. Планета пока не отвечает, так что формально я ещё не опоздал.","I promised delivery by dawn. The planet hasn't answered yet, so technically I'm still on time."),
				_line("Нико","Niko","Выстрели в три отражателя, найди контейнер и донеси его до передатчика. Я буду ждать у рации.","Shoot the three reflectors, find the payload, and take it to the uplink. I'll wait by the radio.")
			],func(): run._resume("cargo"),"cargo")
		"antenna":
			if cargo_stage == 1:
				_cargo_checkpoint("cargo_array")
			else:
				say("Архивист","Archivist","Сначала поговорю с курьером.","I'll talk to the courier first.")
		"array_exit":
			if signals.size() == DISHES.size():
				_cargo_checkpoint("cargo_signal")
			else:
				say("Ворота","Gate","Жду сигнала от всех трёх отражателей.","Waiting for all three reflectors.")
		"service_note":
			say("Записка техника","Technician's note","Сначала 2, потом 4, потом 1. Кто нажмёт 1 первым, тот чинит коммутатор в воскресенье.","First 2, then 4, then 1. Whoever presses 1 first gets to fix the switchboard on Sunday.")
		"dial_1","dial_2","dial_4":
			if cargo_stage == CODE.size():
				return
			if id == CODE[cargo_stage]:
				cargo_stage += 1
				_cargo_light(id)
			else:
				cargo_stage = 0
				for button in CODE:
					run.world.story_art[button].modulate = Color.WHITE
				run._play("hit",0.72)
		"switch_exit":
			if cargo_stage == CODE.size():
				_cargo_checkpoint("cargo_coolant")
			else:
				say("Затвор","Shutter","Введи код на кнопках коммутатора.","Enter the code on the switchboard.")
		"span_exit":
			_cargo_checkpoint("cargo_ramp")
		"payload":
			cargo_stage = 1
			run.world.story_art[id].hide()
			run.world.story_objects.erase(id)
			run._play("letter")
			say("Контейнер 42","Payload 42","Внутри три позывных и записка: «Если услышишь нас, ответь чем угодно».","Inside are three callsigns and a note: “If you hear us, say anything.”")
		"vault_exit":
			if cargo_stage == 1:
				_cargo_checkpoint("cargo_cold")
			else:
				say("Архивист","Archivist","Я оставил контейнер на стеллаже.","I left the payload on the rack.")
		"uplink_a":
			if cargo_stage == 0:
				cargo_stage = 1
				_cargo_light(id)
		"uplink_b":
			if cargo_stage == 1:
				cargo_stage = 2
				_cargo_light(id)
			elif cargo_stage == 0:
				say("Терминал B","Terminal B","Сначала подключи контейнер в терминале A.","Connect the payload at terminal A first.")
		"uplink":
			if cargo_stage != 2:
				say("Передатчик","Uplink","Подключи контейнер и подтверди адрес на терминалах A и B.","Connect the payload and confirm the address at terminals A and B.")
				return
			var destination: String = SliceProfile.progress.cargo_return
			SliceProfile.progress.nico_delivered = true
			SliceProfile.progress.checkpoint = destination
			SliceProfile.save_slot()
			_cargo_light(id)
			run._story([
				_line("Планета 42","Planet 42","…Принято. У нас тут кто-то оставил чайник. Заходите, пока горячий.","…Received. Someone left a kettle on here. Come by while it's hot."),
				_line("Нико","Niko","На глобусе загорелось окно! В квитанции так и напишу: «Груз принят. Ждут к чаю».","A window lit up on the globe! I'll write it on the receipt: “Delivery accepted. Invited for tea.”")
			],func(): run._chapter_checkpoint(destination),"cargo")
		"cargo_back":
			run._chapter_checkpoint(str(SliceProfile.progress.cargo_return))

func _cargo_checkpoint(room: String) -> void:
	SliceProfile.progress.cargo_checkpoint = room
	run._play("letter")
	run._chapter_checkpoint(room)

func _cargo_light(id: String) -> void:
	run.world.story_art[id].modulate = Color("#82ffae")
	run._play("letter")

func _cargo_array(delta: float) -> void:
	run._try_fire(delta)
	for index in range(run.shots.size()-1,-1,-1):
		var shot: Dictionary = run.shots[index]
		var old: Vector3 = shot.node.position
		var next: Vector3 = old + shot.velocity * delta
		shot.node.position = next
		var hit := false
		for dish in DISHES:
			if dish not in signals and run._near_path(run.world.story_objects[dish],old,next,0.37):
				signals.append(dish)
				_cargo_light(dish)
				hit = true
				break
		if hit or next.x < -4 or next.x > 24 or next.y < -2 or next.y > 10:
			shot.node.queue_free()
			run.shots.remove_at(index)

func _cargo_span(delta: float) -> void:
	if time >= next_pulse:
		var lane: float = [8.0,12.25,10.0][posmod(roundi((next_pulse-3.4)/1.55),3)]
		run._mark(Vector3(lane,4.5,0),Vector3.DOWN*5.6,0.29,0.72)
		next_pulse += 1.55
	run._tick_marks(delta)
	for index in range(run.hazards.size()-1,-1,-1):
		var bolt: Dictionary = run.hazards[index]
		var old: Vector3 = bolt.node.position
		var next: Vector3 = old + bolt.velocity * delta
		bolt.node.position = next
		if run._near_path(run.world.player.position,old,next,bolt.radius+0.17):
			run._death()
			return
		if next.y < -2:
			bolt.node.queue_free()
			run.hazards.remove_at(index)

func _choose_ending(id: String) -> void:
	if not str(SliceProfile.progress.ending).is_empty():
		say("Ядро","Core","Отправка уже завершена. Письмо ждёт в исходящих.","Transmission complete. Your letter is waiting in the outbox.")
		return
	var p := SliceProfile.progress
	if id == "split" and not (p.reserve and p.mail_route == "written" and p.memory == "new"):
		say("Ядро","Core","Для разделения нужны открытый резерв, личная квитанция Миры и новый сигнал Мелка.","Splitting requires the open reserve, Mira's personal receipt and Chalk's new signal.")
		return
	p.ending = id
	SliceProfile.save_slot()
	match id:
		"evidence": say("Канал 01","Channel 01","Запись у меня. Слышу, как жители собираются у запасной двери. Я подхожу к щитку.","I have the recording. I can hear the residents gathering at the reserve door. I'm heading to the panel.")
		"evacuate": say("Мира","Mira","Последние жители перешли. Наружу ушло только твоё сообщение. Надеюсь, там его услышали.","The last residents are through. Only your message made it outside. I hope they heard it.")
		"split":
			run._story([
				_line("Канал 01","Channel 01","Часть записи у меня. Резерв пропускает жителей. Осталось несколько секунд.","I have part of the recording. The reserve is moving people through. We have seconds left."),
				_line("Мира","Mira","Отнесу письмо, если связь упадёт.","I'll carry the letter if the link drops.")],func(): run._resume("dispatch"))

func _epilogue() -> void:
	var ending: String = SliceProfile.progress.ending
	var pages := [
		_line("Исходящие","Outbox","Ты ставишь штамп «Завтра, 07:41» и держишь конверт над щелью. Впервые за весь день часы идут вперёд.","You stamp the envelope “Tomorrow, 07:41” and hold it over the slot. For the first time all day, the clock runs forward."),
		_line("Архивист","Archivist","Если письмо уйдёт в первую копию стола, я снова прочитаю его и решу, будто это подсказка от незнакомца.","If this goes back to the first Desktop snapshot, I'll read it again and think a stranger left me a clue."),
		_line("Ядро","Core","Можешь подписаться своим именем. Имя находится в исходной записи. Я могу тебе его назвать.","You can sign it with your name. It's in the original recording. I can tell you."),
		_line("Архивист","Archivist","Спроси меня, хочу ли я его услышать. В прошлый раз вы приняли ответ на другой вопрос.","Ask me if I want to hear it. Last time, you took my answer to a different question."),
		_line("Ядро","Core","Хочешь узнать имя сейчас?","Do you want to hear your name now?"),
		_line("Архивист","Archivist","Я хочу услышать, как меня зовут снаружи. После того как проснусь.","I want to hear someone call my name on the outside. After I wake up."),
	]
	match ending:
		"evidence":
			pages.append(_line("Канал 01","Channel 01","Я вынес запись из кабинета. Там слышно, как учитель запирает дверь. Если он подойдёт, я не дам ему забрать её.","I got the tape out of the lab. You can hear him lock the door. If he comes after it, I won't let him take it."))
			pages.append(_line("Архивист","Archivist","Оставь копию там, где он её не найдёт. В следующий раз нам может понадобиться свидетель.","Leave a copy where he won't find it. Next time, we might need a witness."))
		"evacuate":
			pages.append(_line("Мира","Mira","В резерве всем досталось по комнате. Я приоткрыла окна. До сих пор не знаю, что будет, если здесь пойдёт дождь.","Everyone in the reserve got a room. I cracked the windows. I still don't know what'll happen if it rains in here."))
			pages.append(_line("Архивист","Archivist","Запиши их имена, пока у тебя есть бумага. Когда выберусь, я хочу знать, за кем возвращаться.","Write their names down while you have paper. When I get out, I want to know who to come back for."))
		"split":
			if SliceProfile.progress.farewell == "farewell_mira":
				pages.append(_line("Мира","Mira","Мне оставили одну почтовую щель и ворох пустых конвертов. Есть с чего начать.","They left me one mail slot and a stack of empty envelopes. It's somewhere to start."))
			else:
				pages.append(_line("Мелок","Chalk","Поставил свою мелодию на повтор. Если с той стороны услышу ответ, сделаю потише и подожду.","I put my tune on repeat. If I hear an answer from the other side, I'll turn it down and wait."))
			pages.append(_line("Канал 01","Channel 01","Запись у меня. Слабая, но в ней слышно, что ты дважды попросил открыть дверь.","I have the tape. It's faint, but I can hear you ask him twice to open the door."))
	if SliceProfile.progress.nico_delivered:
		pages.append(_line("Канал 42","Channel 42","Курьер просил передать: письмо идёт и в обратную сторону. Знаем по опыту.","The courier says a letter can travel both ways. We know from experience."))
	pages.append_array([
		_line("Канал 01","Channel 01","Снаружи нашёл два переключателя. Один подписан «Стоп», второй «Ручное восстановление». Какой тебе нужен?","I found two switches out here. One says Stop. The other says Manual Recovery. Which one do you need?"),
		_line("Ядро","Core","Ручное восстановление оставит архив включённым. Для выхода нужны две вещи: твой ответ отсюда и щелчок переключателя снаружи.","Manual Recovery keeps the archive alive. The exit needs two things: your answer from here and someone to throw the switch outside."),
		_line("Канал 01","Channel 01","Здесь два одинаковых кабеля. Один уходит к кушетке. Другой выведен в соседнюю комнату. Я слышу там дыхание.","There are two identical cables. One goes to the cot. The other leads to the next room. I can hear breathing in there."),
		_line("Архивист","Archivist","Тогда оставь обе линии включёнными. Мы разберёмся, кто там, когда сможем задать вопрос и дождаться ответа.","Leave both lines on, then. We'll find out who's there when we can ask a question and wait for the answer."),
		_line("Канал 01","Channel 01","Что, если тот, кто дышит, и есть ты?","What if you're the one breathing in there?"),
		_line("Архивист","Archivist","После четвёртого удара. Как в детстве. Пока слышишь паузу, подожди.","After the fourth knock. Like when we were kids. Wait through the pause."),
	])
	var contact := _line("Канал 01","Channel 01","Три удара. Пауза. Четвёртый. Теперь я держу переключатель. Ты чувствуешь руку?","Three knocks. A pause. The fourth. I'm holding the switch. Can you feel your hand?")
	contact.append(func():
		run._play("heart",0.75)
		run.world.animate_outbox())
	pages.append(contact)
	var basement := _line("Подвал","Basement","Сначала возвращается холод, потом вес руки. Один палец сгибается. За дверью кто-то останавливается.","Cold comes back first, then the weight of a hand. One finger bends. Someone stops outside the door.")
	basement.append(func():
		run.world.build_final_shot()
		run._clear_painting()
		run._play("wave",0.52))
	pages.append(basement)
	pages.append(_line("Голос за дверью","Voice outside","Если он уже ответил, почему на экране всё ещё двое?","If he's already answered, why are there still two on the screen?"))
	pages.append(_line("Продолжение следует","To be continued","A Letter Dated Tomorrow","A Letter Dated Tomorrow"))
	run._story(pages,func():
		SliceProfile.progress.campaign_completed = true
		SliceProfile.save_slot()
		run.exited.emit())

func tick(delta: float) -> void:
	time += delta
	var scene: String = run.scene
	expedition.tick(delta)
	if run.scene != scene or time == 0.0:
		return
	if run.scene == "atlas" and not SliceProfile.progress.atlas_won:
		_watch(delta)
	elif run.scene == "core":
		_rewind()
	elif run.scene == "cargo_array":
		_cargo_array(delta)
	elif run.scene == "cargo_span":
		_cargo_span(delta)
	elif run.scene == "quiet" and time >= next_pulse:
		run._play("heart")
		next_pulse = time + 1.35

func _watch(delta: float) -> void:
	var at: Vector3 = run.world.player.position
	var target: Vector3 = Vector3(12.6 + sin(time*0.8)*5.5,2.8 + sin(time*1.15)*0.47,0)
	run.world.boss.position = run.world.boss.position.lerp(target,minf(1.0,delta*2.7))
	run.world.boss.modulate = run.world.boss.modulate.lerp(Color("#f88da4"),minf(1.0,delta*7.0))
	var bin := clampi(roundi(at.x/3.0)*3,0,21)
	dwell[bin] = float(dwell.get(bin,0.0)) + delta
	if time >= next_pulse:
		var hotspot := bin
		for candidate in dwell:
			if dwell[candidate] > dwell[hotspot]:
				hotspot = candidate
		dwell[hotspot] = float(dwell[hotspot])*0.56
		var pattern := floori(next_pulse)%3
		match pattern:
			0: run._mark(Vector3(hotspot,4.5,0),Vector3.DOWN*5.8,0.38,0.8)
			1:
				var side := 1.0 if at.x >= 10.0 else -1.0
				var edge := 0.0 if side > 0 else 21.5
				run._mark(Vector3(edge,0.65,0),Vector3.RIGHT*side*6.4,0.3,0.75)
				if health <= 8:
					run._mark(Vector3(edge,2.24,0),Vector3.RIGHT*side*6.4,0.24,1.0)
			2:
				for offset in [-2.0,2.0]:
					run._mark(Vector3(clampf(hotspot+offset,1.0,20.0),0.15,0),Vector3.UP*5.5,0.28,0.74)
		next_pulse = time + (2.15 if health > 8 else 1.55)
	run._try_fire(delta)
	run._tick_marks(delta)
	for list in [run.shots,run.hazards]:
		for index in range(list.size()-1,-1,-1):
			var pulse: Dictionary = list[index]
			var old: Vector3 = pulse.node.position
			var next: Vector3 = old+pulse.velocity*delta
			pulse.node.position = next
			if pulse.kind == 1 and run._near_path(at,old,next,pulse.radius+0.17):
				run._death()
				return
			var hit: bool = pulse.kind == 0 and run._near_path(run.world.boss.position,old,next,0.82)
			if hit or next.x < -3.5 or next.x > 24.5 or next.y < -2.0 or next.y > 8.0:
				list.remove_at(index)
				pulse.node.queue_free()
			if hit:
				health -= 1
				run.meter.value = health
				run.world.boss.modulate = Color("#ff554a")
				run._play("hit")
				if health == 0:
					SliceProfile.progress.atlas_won = true
					SliceProfile.save_slot()
					run.world.boss.hide()
					run.meter.hide()
					run._clear_projectiles()
					say("Смотритель","Watcher","Ты перестал выбирать одни и те же места. Запись больше не заперта.","You stopped choosing the same places. The record is unlocked.")
					return

func _rewind() -> void:
	if time >= next_pulse - 0.80 and not rewind_mark:
		rewind_mark = true
		run._play("wave",0.75)
	if time < next_pulse:
		return
	var at: Vector3 = run.world.player.position
	var stabilized := false
	for id in signals:
		if run.world.story_objects[id].distance_to(at) < 1.4:
			stabilized = true
			break
	var grounded: bool = run.world.player.is_on_floor()
	if not stabilized:
		run.world.player.reset_at(rewind_at)
		run.world.time -= 1.8
		run.world.kick = 0.13
	rewind_at = at if grounded else rewind_at
	next_pulse = time + 6.5
	rewind_mark = false
