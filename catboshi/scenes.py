"""Narrative scene beats. Simulation is suspended while a chapter plays."""
from functools import lru_cache
import math

from .config import ENTK_LEVEL, FPS, H, MANIR_LEVEL, SECRET_LEVEL, TERRARIA_LEVEL, W
from . import sprites
from .i18n import lang, tr
from .story_localization import SCENE_TEXT, SPEAKERS
from .storyboards import BOARDS
from .tape_story import CANON
from . import story_art


# Chapter, visual treatment, then the two localized exchanges.
SCENES = {
    ENTK_LEVEL: ("rift", "Под экраном", "Below the screen",
                 ("Кот: Я умер или нашёл что-то ещё?", "Голос: Ты слишком рано сделал выводы."),
                 ("Kitty: Did I die or find something else?", "Voice: You jumped to conclusions.")),
    TERRARIA_LEVEL: ("rift", "Свет под корнями", "Light beneath the roots",
                     ("Кот: Этот свет движется против ветра.", "Эхо: Потому что смотрит на тебя."),
                     ("Kitty: That light is moving against the wind.", "Echo: Because it's watching you.")),
    MANIR_LEVEL: ("arena", "Зал без записи", "The unrecorded hall",
                  ("Архив: Сторож не отвечает на команды.", "Кот: Тогда я просто войду."),
                  ("Archive: The guard doesn't answer commands.", "Kitty: Then I'll just walk in.")),
    SECRET_LEVEL: ("memory", "Оставленный свет", "They left the light on",
                   ("Кот: Я думал, архив уже закрыт.", "Дежурный кот: Закрыт. Мы внутри."),
                   ("Kitty: I thought the archive was closed.", "Cat on duty: It is. We're inside.")),
    6: ("memory", "Письмо из очереди", "Queued letter",
        ("Письмо: Если Резонатор замолчал, проверь очередь отправки.",
         "Кот: Здесь письмо на моё имя. Дата на нём завтрашняя."),
        ("Letter: If the Resonator falls silent, check the outbox.",
         "Kitty: There's a letter for me. It's dated tomorrow.")),
    18: ("world", "Пропуск с двойной подписью", "A double signature",
        ("Архив: Один пропуск вписан в журнал до создания Ядра.",
         "Кот: Кто-то знал, что я буду идти по этому маршруту."),
        ("Archive: One pass was logged before the Core existed.",
         "Kitty: Someone knew I'd take this route.")),
    25: ("memory", "Откуда взялись кассеты", "Origin of the tapes",
         ("Ядро: Кассеты были аварийной системой. Один носитель на каждого хранителя.",
          "Кот: А почему на моей столько чужих записей?"),
         ("Core: The tapes were an emergency system. One per keeper.",
          "Kitty: Why is mine full of other people's recordings?")),
    36: ("rift", "Вне журнала", "Off the record",
         ("Эхо: Пропавшие записи лежат там, куда Ядро не хочет смотреть.",
          "Кот: Что если открыть их все?",
          "Эхо: Тогда кто-то наконец услышит другую версию."),
         ("Echo: The missing records are where the Core refuses to look.",
          "Kitty: What if I open them all?", "Echo: Then someone finally hears the other version.")),
    48: ("arena", "Протокол сигнала", "Signal protocol",
         ("Ядро: Этот узел отправляет всё, что мы говорим, в архив.",
          "Кот: Хорошо. Я хочу, чтобы вмешательство было записано."),
         ("Core: This node sends everything we say to the archive.",
          "Kitty: Good. I want the interference on record.")),
    56: ("memory", "Одна сохранённая фраза", "One saved sentence",
         ("Запись: Хранитель пытался восстановить не систему, а друга.",
          "Кот: Так вот кого ты всё это время искало."),
         ("Recording: The keeper was trying to restore a friend.",
          "Kitty: So that's who you've been searching for.")),
    69: ("arena", "Отказ в доступе", "Access denied",
         ("Архив: Противник на этой арене зависит от того, чью запись ты сохранил.",
          "Кот: Значит, мои решения уже меняют систему."),
         ("Archive: The guardian here depends on whose record you saved.",
          "Kitty: So my choices are already changing the system.")),
    78: ("rift", "Два голоса", "Two voices",
         ("Ядро: Я слышу запись и себя одновременно. Оба голоса похожи.",
          "Кот: В последней комнате у тебя будет шанс выбрать свои слова."),
         ("Core: I hear the recording and myself at once. The voices sound alike.",
          "Kitty: In the last room you can choose your own words.")),

    1: ("boot", "Потерянная копия", "Lost copy",
        ("Ядро: Восстанавливаю последнюю версию хранителя. Имя повреждено.",
         "Кот: Мяу.",
         "Ядро: Записываю имя как «Мяу». Не спорь со структурой данных."),
        ("Core: Restoring the last keeper. Name corrupted.",
         "Kitty: Meow.",
         "Core: Saving the name as Meow. Please respect the data structure.")),
    5: ("arena", "Сигнал из окна", "Signal from a window",
        ("Ядро: Резонатор когда-то подавал сигнал тревоги.",
         "Голос: Меня никто не выключал. Меня просто перестали слушать."),
        ("Core: The Resonator used to sound the alarm.", "Voice: Nobody shut me down. They stopped listening.")),
    8: ("rift", "Запись из зала", "Hall recording",
        ("Архив: Сторож зала занёс клинок над своей копией.",
         "Кот: А дверь?",
         "Архив: Дверь он никогда не запирал."),
        ("Archive: The hall's guard raised his blade against his own copy.",
         "Kitty: What about the door?", "Archive: He never locked it.")),
    11: ("world", "Подключение архива", "Mounting the archive",
         ("Ядро: Подключаю старый архив. Пропущено 37 записей.",
          "Кот: А сколько всего было?",
          "Ядро: Тридцать восемь."),
         ("Core: Mounting the old archive. Missing 37 records.", "Kitty: How many were there?",
          "Core: Thirty-eight.")),
    15: ("memory", "Чужое мурчание", "Someone else's purr",
         ("Запись: В секторе есть звук. Когда-то здесь кто-то ждал, что мы вернёмся.",
          "Ядро: Сектор помечен как мусор. Я сам ставил эту метку."),
         ("Recording: Someone in this sector used to wait for us to come back.",
          "Core: It is marked as junk. I put the label there.")),
    21: ("world", "Очередь отправки", "Outgoing queue",
         ("Архив: Письма не доставлены. Получатели удалены.",
          "Кот: Тогда кому ты их хранишь?",
          "Архив: Тому, кто однажды спросит."),
         ("Archive: Letters undelivered. Recipients deleted.", "Kitty: Then who are you saving them for?",
          "Archive: Whoever asks one day.")),
    31: ("world", "Копии хранителя", "Keeper backups",
         ("Ядро: Я делал копии после каждой смерти. Иногда оставалась только кассета.",
          "Кот: Сколько их было?",
          "Ядро: До тебя я считал."),
         ("Core: I made copies after every death. Sometimes only the tape survived.",
          "Kitty: How many were there?", "Core: I used to count.")),
    40: ("arena", "Протокол проверки", "Verification protocol",
         ("Ядро: Ловушки проверяли, умеет ли новый хранитель запоминать.",
          "Кот: Память проверили. Теперь проверим твою совесть."),
         ("Core: The traps tested whether a new keeper could remember.",
          "Kitty: My memory passed. Let's test your conscience.")),
    41: ("world", "Неизвестный автор", "Unknown author",
         ("Архив: В файле с ловушками две подписи.",
          "Ядро: Вторую оставил тот, кто научил меня бояться удаления."),
         ("Archive: Two signatures in the trap file.", "Core: The second belongs to whoever taught me to fear deletion.")),
    51: ("world", "Последний носитель", "Last tape",
         ("Кассета: Запись сделана с позиции выстрела.",
          "Кот: Хоть кто-то в этой системе помнит, где я стоял."),
         ("Tape: Saved at the firing position.", "Kitty: At least somebody remembers where I stood.")),
    55: ("memory", "Карантин", "Quarantine",
         ("Ядро: Котики занимают слишком много памяти.",
          "Кот: Сколько именно?",
          "Ядро: Столько, сколько мне понадобится, чтобы их помнить."),
         ("Core: The cats take up too much memory.", "Kitty: How much exactly?",
          "Core: As much as I would need to remember them.")),
    61: ("world", "Восстановление разломов", "Restoring fractures",
         ("Архив: Замаскированные окна удерживают записи старого хранителя.",
          "Кот: Он оставил путь?",
          "Архив: И инструкции. Инструкции никто не прочитал."),
         ("Archive: Concealed windows hold the old keeper's records.",
          "Kitty: Did he leave a path?", "Archive: And instructions. Nobody read them.")),
    67: ("rift", "Голос без лица", "Voice without a face",
         ("Эхо: После перезапуска я помню чужой голос. Кажется, он твой.",
          "Кот: Тогда держи его. Мне теперь хватает своего."),
         ("Echo: I remember somebody else's voice after the reboot. I think it is yours.",
          "Kitty: Keep it. I have my own now.")),
    71: ("world", "Сборка последнего сектора", "Building the last sector",
         ("Ядро: Будут ошибки изображения и звука.",
          "Кот: После тебя у меня очень высокая планка."),
         ("Core: Expect audio and video errors.", "Kitty: After you, I have very high standards.")),
    75: ("memory", "Право на перезапуск", "The right to reboot",
         ("Ядро: Если ты меня выключишь, я могу не вернуться.",
          "Кот: Теперь понимаешь, что я чувствовал перед каждым прыжком."),
         ("Core: If you turn me off, I might not come back.",
          "Kitty: Now you know how I felt before every jump.")),
    80: ("arena", "Доступ к Ядру", "Core access",
         ("Архив: Финальный сектор готов. Последнюю запись может сделать только хранитель.",
          "Кот: Тогда оставь мне свободную строку."),
         ("Archive: The final sector is ready. Only the keeper can write the last record.",
          "Kitty: Leave me a blank line.")),
}
SCENES.update(BOARDS)
SCENES.update(CANON)

COLORS = {"boot": (103, 217, 244), "world": (121, 158, 251), "memory": (232, 148, 144),
          "desktop": (146, 200, 244), "rift": (195, 136, 248), "arena": (245, 129, 114), "tape": (223, 171, 127)}


@lru_cache(maxsize=24)
def stage_light(surface, line, accent, horizon):
    backdrop = surface((W, H))
    backdrop.fill((9, 13, 26))
    for y in range(79, 420):
        light = max(0.0, 1 - abs(y - horizon) / 236) ** 2
        color = tuple(base + round(value * light * .18) for base, value in zip((9, 13, 26), accent))
        line(backdrop, color, (0, y), (W, y))
    return backdrop


def stage(pg, screen, accent, seconds, shot=0, camera=0):
    """Project a corridor and its window frames onto the scene plane."""
    center = W // 2 + round(38 * math.sin(seconds * .45)) + camera
    horizon = 155 + 12 * (shot % 3)
    screen.blit(stage_light(pg.Surface, pg.draw.line, accent, horizon), (0, 0))
    for i in range(6):
        drift = round(34 * math.sin(seconds * .39 + i))
        x = center + (i - 3) * 101 + drift
        tint = tuple(15 + value // (12 + i % 3) for value in accent)
        pg.draw.polygon(screen, tint, ((x, 79), (x + 10, 79), (x + 182, 414), (x + 119, 414)))
    for band in range(7, 0, -1):
        radius = 11 + band * 20
        glow = tuple(14 + v // (band + 4) for v in accent)
        pg.draw.ellipse(screen, glow, (center - radius * 2, horizon - radius, radius * 4, radius * 2), 1)
    for j in range(-4, 5):
        pg.draw.line(screen, (37, 48, 69), (center + j * 13, horizon),
                     (center + j * 210, 443))
    for band in range(10, -1, -1):
        depth = 1 + (band - seconds * .7) % 11
        width = 1050 / depth
        y = round(horizon + 290 / depth)
        height = round(270 / depth)
        inset = round(18 / depth)
        x = round(center - width / 2)
        width = round(width)
        x_right = x + width
        color = tuple(15 + v // (3 + int(depth)) for v in accent)
        pg.draw.line(screen, color, (x, y), (x_right, y))
        pg.draw.line(screen, color, (x, y), (x + inset, y - height), 2)
        pg.draw.line(screen, color, (x_right, y), (x_right - inset, y - height), 2)
        pg.draw.line(screen, color, (x + inset, y - height), (x_right - inset, y - height), 2)
    return center


class Scene:
    def __init__(self, level, russian, board=None, on_finish=None, sequence_id=None):
        self.style, ru, en, ru_lines, en_lines = board or SCENES[level]
        self.on_finish = on_finish
        self.sequence_id = sequence_id
        self.title = ru if russian else en
        self.lines = ru_lines if russian else en_lines
        if sequence_id in SCENE_TEXT and lang() in SPEAKERS:
            self.title, *self.lines = SCENE_TEXT[sequence_id][tuple(SPEAKERS).index(lang())]
        self.russian = russian
        self.level = level
        self.cuts = tuple(max(125, len(line) * 2 + 45) for line in self.lines)
        self.tick = 0
        self.sound_played = False
        self.last_voice = None
        self.rewind_scene = False

    def update_sound(self, audio):
        if self.style == "tape" and not self.sound_played:
            audio.play("tape_memory")
            self.sound_played = True
        shot, age, line = self.current_shot()
        speaker, _, subtitle = line.partition(": ")
        if not subtitle:
            speaker, _, subtitle = line.partition("：")
        char = age // 2
        if age % 6 == 0 and char < len(subtitle) and subtitle[char].isalnum() and self.last_voice != (shot, char):
            audio.voice(SPEAKERS.get(lang(), {}).get(speaker, speaker))
            self.last_voice = (shot, char)

    def current_shot(self):
        age = self.tick
        for shot, (line, length) in enumerate(zip(self.lines, self.cuts)):
            if age < length:
                return shot, age, line
            age -= length
        return len(self.lines) - 1, self.cuts[-1] - 1, self.lines[-1]

    def advance(self):
        """Move to the next shot on Enter."""
        end = 0
        for length in self.cuts:
            end += length
            if self.tick < end:
                self.tick = end
                return

    def draw_landscape(self, pg, screen, accent, pan, center, focus):
        if self.style == "world":
            for layer in range(3):
                base = 280 + layer * 32
                tint = tuple(12 + channel * (layer + 2) // 18 for channel in accent)
                for i in range(10):
                    x = round((i * 139 - pan * (8 + layer * 9)) % (W + 160)) - 80
                    top = base - 25 - (i * 43 + layer * 31) % 86
                    pg.draw.rect(screen, tint, (x, top, 78 + layer * 18, base - top))
                    for floor in range(top + 8, base - 3, 12):
                        pg.draw.line(screen, (76, 103, 133), (x + 10, floor), (x + 19, floor))
        elif self.style == "rift":
            for i in range(12):
                angle = i * math.tau / 12 - pan * .32
                distance = 122 + 35 * math.sin(i * 2 + pan)
                x = round(center + distance * 1.7 * math.cos(angle))
                y = round(218 + distance * .53 * math.sin(angle))
                width = 9 + i % 4 * 4
                pg.draw.polygon(screen, tuple(v // 2 for v in accent),
                                [(x - width, y), (x + 5, y - 18), (x + width, y + 4), (x, y + 12)])
                pg.draw.aaline(screen, accent, (x - width, y), (x + 5, y - 18))
        else:
            for i in range(8):
                x = center + (i - 4) * 128
                high = 125 + (i * 37) % 54
                pg.draw.polygon(screen, (21, 28, 46), [(x-15, 378), (x-8, high),
                                                       (x+14, high-19), (x+22, 378)])
                pg.draw.line(screen, tuple(v // 3 for v in accent), (x+14, high-19), (x+22, 378), 2)
        light_x = center + round(60 * math.sin(pan * .9))
        light_y = 211 - round(18 * focus)
        for step in range(5, 0, -1):
            radius = step * 9 + round(3 * math.sin(pan * 3))
            pg.draw.ellipse(screen, tuple(19 + channel // (step + 3) for channel in accent),
                            (light_x - radius, light_y - radius, radius * 2, radius * 2), 2)
        pg.draw.circle(screen, accent, (light_x, light_y), 7)
        pg.draw.circle(screen, (251, 239, 221), (light_x, light_y), 3)

    def draw_picture(self, renderer, screen, accent, pan, shot):
        pg = renderer.pg
        if self.sequence_id == "c1":
            screen.fill((0, 0, 0))
            name = tr("name" if shot == 0 else "meow")
            renderer.text(screen, name, W // 2, 153, (230, 239, 248), "l", center=True)
            if int(pan * 2) % 2 == 0:
                pg.draw.rect(screen, accent, (W // 2 - 12, 193, 24, 3))
            for i in range(22):
                x = W // 2 + (i * 47 % 161) - 80
                y = 227 + (i * 59 + int(pan * 28)) % 125
                pg.draw.rect(screen, accent, (x, y, 2 + i % 2, 2))
            sprites.draw_cat(pg, screen, W // 2 - 26, 271, frame=self.tick, scale=3.4)
            curtain = round(85 * max(0, 1 - pan / 1.5))
            pg.draw.rect(screen, (0, 0, 0), (W // 2 - 54, 265, 120, curtain))
            return True
        if self.style == "desktop":
            screen.fill((120, 170, 204))
            pg.draw.rect(screen, (226, 218, 202), (0, 323, W, 94))
            for i in range(5):
                pg.draw.rect(screen, (224, 238, 240), (69, 109 + i * 46, 23, 27))
            x = round(257 + 329 * min(1, pan / 2.8))
            sprites.draw_cat(pg, screen, x, 321, frame=self.tick, scale=3.1)
            height = 92 if shot < 2 else max(1, round(92 - pan * 3))
            pg.draw.rect(screen, (34, 50, 76), (650, 136, 267, height))
            pg.draw.rect(screen, accent, (650, 136, 267, height), 2)
            renderer.text(screen, "!", 666, 145, (255, 204, 107), "l")
            return True
        return False

    def draw(self, renderer, screen, effects):
        accent = COLORS[self.style]
        shot, shot_time, line = self.current_shot()
        pan = self.tick / FPS
        speaker, separator, subtitle = line.partition(": ")
        if not separator:
            speaker, _, subtitle = line.partition("：")
        actor = SPEAKERS.get(lang(), {}).get(speaker, speaker)
        hero_focus = actor in ("Кот", "Kitty")
        focus = min(1.0, shot_time / 45)
        focus = focus * focus * (3 - 2 * focus)
        wide = shot == 0
        camera = 0 if wide else round((74 if hero_focus else -74) * focus)
        if self.rewind_scene and shot >= len(self.lines) - 5:
            center = stage(renderer.pg, screen, accent, pan, shot, camera)
            pg = renderer.pg
            pg.draw.rect(screen, (23, 30, 43), (center - 156, 162, 312, 192))
            pg.draw.rect(screen, accent, (center - 156, 162, 312, 192), 2)
            rewind_tick = self.tick if shot < len(self.lines) - 2 else -self.tick
            story_art.draw_tape(pg, screen, center, 232, rewind_tick)
            pg.draw.lines(screen, (132, 226, 218), False,
                          [(center - 120 + 8*i, 327 - int(14 * max(0, math.sin((i - rewind_tick / 6) * .75))**6))
                           for i in range(31)], 2)
            sprites.draw_cat(pg, screen, center - 245 + round(38 * focus), 303, frame=self.tick, scale=3)
        elif not self.draw_picture(renderer, screen, accent, pan, shot):
            self.draw_stage(renderer, screen, effects, accent, pan, shot, camera, focus, wide, hero_focus, actor, shot_time)
        self.draw_subtitles(renderer, screen, accent, speaker, subtitle, shot_time, focus)

    def draw_stage(self, renderer, screen, effects, accent, pan, shot, camera, focus, wide, hero_focus, actor, shot_time):
        pg = renderer.pg
        center = stage(pg, screen, accent, pan, shot, camera)
        self.draw_landscape(pg, screen, accent, pan, center, focus)
        if self.style in ("rift", "arena"):
            for j in range(7):
                radius = 36 + j * 17 + int(5 * math.sin(pan * 6 + j))
                pg.draw.ellipse(screen, tuple(max(15, v - j * 18) for v in accent),
                                (W // 2 - radius, 237 - radius, radius * 2, radius * 2), 1)
        elif self.style == "tape":
            story_art.draw_tape(pg, screen, center, 214 + round(7 * math.sin(pan)), self.tick)
        elif self.style == "memory":
            for j in range(5):
                x = 340 + j * 84
                dy = int(15 * math.sin(pan * 1.9 + j * .9))
                pg.draw.rect(screen, (43, 41, 63), (x, 218 + dy, 71, 91))
                pg.draw.rect(screen, accent, (x, 218 + dy, 71, 91), 1)
                for k in range(3):
                    pg.draw.line(screen, (119, 108, 139), (x + 14, 244 + dy + k * 11),
                                 (x + 50 + k * 2, 244 + dy + k * 11))
        else:
            progress = min(1, self.tick / sum(self.cuts))
            if self.style == "boot":
                for i in range(4):
                    shift = int((1 - min(1, pan * .4)) * (i + 1) * 11)
                    pg.draw.rect(screen, (28 + i * 7, 42 + i * 10, 68 + i * 9),
                                 (378 - shift, 143 + i * 8, 262 + shift * 2, 114), 1)
            else:
                for i in range(12):
                    x = 318 + 32 * i
                    height = 16 + (i * 43 + self.tick * 4) % 64
                    pg.draw.rect(screen, (45, 59, 106), (x, 265 - height, 17, height))
            pg.draw.rect(screen, (29, 39, 62), (300, 278, 424, 8))
            pg.draw.rect(screen, accent, (300, 278, max(1, int(424 * progress)), 8))
            for i in range(5):
                pg.draw.rect(screen, accent, (407 + i * 43, 230 + int(8 * math.sin(pan * 6 + i)), 22, 3))
        if effects:
            for i in range(19):
                x = int((i * 239 + self.tick * (i % 3 + 1)) % W)
                y = 111 + (i * i * 41 + self.tick // 6) % 265
                pg.draw.rect(screen, tuple(v // 2 for v in accent), (x, y, 2 + i % 5, 1))
        ease = min(1.0, shot_time / 52)
        ease = ease * ease * (3 - 2 * ease)
        hero_x = round(center - 218 + 77 * ease + (42 * focus if not wide and hero_focus else 0))
        hero_y = round(314 - 24 * ease)
        scale = 2.7 + .65 * ease + (1.6 * focus if not wide and hero_focus else 0)
        pg.draw.ellipse(screen, (13, 18, 30), (hero_x - 17, hero_y + round(scale * 20), 82, 14))
        sprites.draw_cat(pg, screen, hero_x, hero_y, frame=self.tick, scale=scale)
        if actor in ("Ядро", "Core"):
            story_art.draw_core(pg, screen, center + 208, 254, self.tick, self.level >= 64)
        elif actor in ("Архив", "Archive") or self.style == "tape":
            story_art.draw_witness(pg, screen, center + 211, 269, self.tick, self.level == 68)
        elif actor in ("Эхо", "Echo"):
            story_art.draw_echo(pg, screen, center + 193, 239, self.tick, accent)
        elif self.style in ("memory", "rift", "world"):
            npc_x = round(center + 169 - 29 * ease)
            npc_y = round(288 + 5 * math.sin(pan * 1.8))
            sprites.draw_npc(pg, screen, npc_x, npc_y, self.level, self.tick,
                             2.7 + (1.35 * focus if not wide and not hero_focus else 0), -1)
        for side in (-1, 1):
            x = center + side * (W // 2 - 42) + round(22 * math.sin(pan * 1.3))
            pg.draw.polygon(screen, (13, 20, 36), [(x-22, 79), (x+29, 79), (x+45, 416), (x-42, 416)])
            pg.draw.line(screen, (62, 70, 96), (x+29, 79), (x+45, 416), 2)
    def draw_subtitles(self, renderer, screen, accent, speaker, subtitle, shot_time, focus):
        pg = renderer.pg
        pg.draw.rect(screen, (10, 17, 33), (0, 0, W, 79))
        renderer.dialogue_panel(screen, 65, H - 145, W - 130, 126, accent)
        pg.draw.line(screen, accent, (68, H - 142), (68 + round((W - 136) * focus), H - 142), 2)
        actor = SPEAKERS.get(lang(), {}).get(speaker, speaker)
        pg.draw.rect(screen, (24, 35, 57), (82, H - 128, 66, 75))
        if actor in ("Ядро", "Core", "Эхо", "Echo"):
            portraits = self.__dict__.setdefault("portraits", {})
            if actor not in portraits:
                image = pg.Surface((164, 164))
                image.fill((24, 35, 57))
                if actor in ("Ядро", "Core"):
                    story_art.draw_core(pg, image, 82, 82, 0)
                else:
                    story_art.draw_echo(pg, image, 82, 78, 0, accent)
                portraits[actor] = pg.transform.scale(image, (64, 64))
            screen.blit(portraits[actor], (83, H - 123))
        elif actor in ("Кот", "Kitty"):
            sprites.draw_cat(pg, screen, 102, H - 121, frame=self.tick, scale=2.2)
        else:
            sprites.draw_npc(pg, screen, 102, H - 121, self.level, self.tick, scale=1.8)
        renderer.text(screen, self.title, W // 2, 23, accent, "l", center=True)
        legible = subtitle[:max(1, shot_time // 2)]
        pg.draw.rect(screen, (24, 35, 57), (164, 443, 144, 21))
        renderer.text(screen, speaker, 171, 445, accent, "s")
        for i, chunk in enumerate(renderer.wrap(legible, "m", 765)):
            renderer.text(screen, chunk, 164, 473 + i * 23)
        renderer.text(screen, "Enter / S", W - 157, H - 38, accent, "s")
