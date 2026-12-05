extends RefCounted

const Maps := preload("res://campaign_maps.gd")
const RELICS := ["token","tape","spring"]
const ACTIONS := {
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
	"antenna": ["развернуть антенну","deploy the antenna"],
	"payload": ["забрать контейнер","collect the payload"],
	"uplink": ["отправить «Душу планеты 42»","send the Soul of Planet 42"],
	"cargo_back": ["вернуться к основному пути","return to the main route"],
}

var run: Node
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
	var text: Array = ACTIONS.get(action,[])
	if not text.is_empty():
		return "%s · %s" % [SliceProfile.binding_name("interact"),SliceProfile.local(text[0],text[1])]
	match run.scene:
		"atlas": return SliceProfile.local("Смотритель запоминает, где ты задерживаешься.","The Watcher remembers where you linger.")
		"core":
			return SliceProfile.local("Сигналы узлов %d/3 переживают откат.","Relay signals survive a rewind. %d/3.") % signals.size()
		"quiet": return SliceProfile.local("Пока музыку заглушили, прислушайся к шагам.","With the music gone, listen to your footsteps.")
	return ""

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
				run._chapter_checkpoint("atlas")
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
				_line("Архивист","Archivist","Пауза перед последним ударом. Я знал, что она будет.","The pause before the last knock. I knew it would be there.")],"assembly")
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
				_line("Архивист","Archivist","Можешь открыть дверь? Я сам решу, выходить ли мне.","Can you open the door? I'll decide whether to go through.")],"core")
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
		"nico","antenna","payload","uplink","cargo_back":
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
				run._chapter_checkpoint("cargo")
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
			cargo_stage = maxi(cargo_stage,1)
			run._story([
				_line("Нико","Niko","Я Нико, курьер. Ищу контейнер «Душа планеты 42». В нём последние позывные станции.","I'm Niko, a courier. I need to find the Soul of Planet 42. It's a container with the station's last callsigns."),
				_line("Архивист","Archivist","Ты человек? Я таких здесь ещё не встречал.","You're human? I haven't met anyone like you here."),
				_line("Нико","Niko","Да. Лампу я взял с дежурства. Можешь развернуть антенну? Я хочу, чтобы там снова зажёгся свет.","Yeah. I brought my shift lantern. Can you raise the antenna? I want to see the light come back on over there.")
			],func(): run._resume("cargo"),"cargo")
		"antenna":
			if cargo_stage >= 1:
				cargo_stage = maxi(cargo_stage,2)
				run._play("letter")
				say("Антенна","Antenna","Антенна развёрнута. Контейнер ждёт на другой стороне.","Antenna deployed. The payload is on the far side.")
			else:
				say("Архивист","Archivist","Курьер у спуска может знать, как включить антенну.","The courier by the dock might know how to power this.")
		"payload":
			if cargo_stage >= 2:
				cargo_stage = 3
				run.world.story_art["payload"].hide()
				run._play("letter")
				say("Контейнер 42","Payload 42","Позывные сохранились. Осталось донести их до передатчика.","The callsigns are intact. Carry them to the uplink.")
			else:
				say("Контейнер 42","Payload 42","Затвор закрыт. Нужно питание от антенны.","The latch needs power from the antenna.")
		"uplink":
			if cargo_stage == 3:
				SliceProfile.progress.nico_delivered = true
				SliceProfile.save_slot()
				var receiver: Sprite3D = run.world.story_art["uplink"]
				receiver.modulate = Color("#bfffd4")
				receiver.scale *= 1.26
				run._story([
					_line("Планета 42","Planet 42","…Принято.","…Received."),
					_line("Нико","Niko","Смотри, на глобусе загорелось окно. Держи квитанцию. Спасибо, что дождался ответа.","Look, a window lit up on the globe. Here's the receipt. Thanks for waiting for an answer.")
				],func(): run._chapter_checkpoint(str(SliceProfile.progress.cargo_return)),"cargo")
			else:
				say("Передатчик","Uplink","Контейнер ещё не подключён.","The payload hasn't been connected.")
		"cargo_back":
			run._chapter_checkpoint(str(SliceProfile.progress.cargo_return))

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
	SliceProfile.progress.campaign_completed = true
	SliceProfile.save_slot()
	var basement := _line("Ручное восстановление","Manual recovery","Щёлкает переключатель. В коридоре шаги учителя. На кушетке в подвале один палец едва заметно сгибается.","The switch clicks. The teacher's footsteps echo down the hall. On a cot in the basement, one finger moves.")
	basement.append(func():
		run.world.build_final_shot()
		run._show_painting("finale"))
	run._story([
		_line("Исходящие","Outbox","Герой ставит штамп «Завтра, 07:41» и проталкивает конверт в щель. Сброс отправляет его в первую целую копию Рабочего стола.","You stamp the letter “Tomorrow, 07:41” and slide it through. The reset carries it back to the first intact Desktop snapshot."),
		_line("Канал 01","Channel 01","Ты стучал четыре раза. Мы же так в детстве договаривались.","You knocked four times. That's what we agreed when we were kids."),
		basement,
		_line("Конец","The End","A Letter Dated Tomorrow","A Letter Dated Tomorrow")
	],func(): run.exited.emit())

func tick(delta: float) -> void:
	time += delta
	if run.scene == "atlas" and not SliceProfile.progress.atlas_won:
		_watch(delta)
	elif run.scene == "core":
		_rewind()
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
		run._mark(Vector3(hotspot,4.5,0),Vector3(0,-5.8,0),0.38,0.8)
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
