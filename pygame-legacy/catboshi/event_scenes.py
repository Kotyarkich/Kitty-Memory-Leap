"""Short event cinematics. Dialogue ends before the last sprite fragment disappears."""
import math

from .config import H, W, BOSHY_SKIN
from .i18n import boss_name
from .scenes import stage
from . import sprites

FAREWELLS = (
    ("Теперь меня услышали.", "Someone heard me at last."),
    ("Порт открыт. Огонь прекратить.", "Port open. Cease fire."),
    ("Последний оборот. Дальше — прямо.", "Last turn. Straight ahead now."),
    ("Оставь одно окно открытым.", "Leave one window open."),
    ("Дождь кончился. Отсюда видно небо.", "The rain stopped. I can see the sky."),
    ("Это мой голос. Эхо опоздало.", "That's my voice. The echo was late."),
    ("В кэше было тепло.", "It was warm in the cache."),
    ("Четыре ноль четыре. Но ты меня нашёл.", "Four oh four. And yet you found me."),
    ("Теперь зеркало покажет тебя.", "Now the mirror will show you."),
    ("Синий сменится другим цветом.", "Another colour will replace the blue."),
    ("Последний байт оставлю тебе.", "The last byte is yours."),
    ("Проверка завершена. Сними мою метку.", "Check complete. Remove my mark."),
    ("Я и так слишком долго был записью.", "I spent too long as a recording."),
    ("Снимаю карантин. Выходи.", "Quarantine lifted. Go."),
    ("Лови курсор. Он знает дорогу.", "Catch the cursor. It knows the way."),
    ("Последняя строка теперь твоя.", "The last line is yours now."),
    ("Ну вот. И здесь виновато яблоко.", "There it is. An apple did it again."),
    ("Свет дошёл даже до корней.", "The light reached the roots."),
    ("Печать снята. Помни, что было внутри.", "Seal broken. Remember what was inside."),
    ("Ты всё-таки прочёл меня до конца.", "You read me to the end after all."),
    ("В этот раз зал запомнит тишину.", "This time the hall will remember the silence."),
)


class EventScene:
    def __init__(self, russian, skin, boss=None, on_finish=None):
        self.russian, self.skin, self.boss = russian, skin, boss
        self.on_finish = on_finish
        self.cuts = (119, 105) if boss else (105, 70)
        self.tick = 0
        self.sounded = False
        self.portrait = None
        self.side_portrait = None
        self.impact = False

    def advance(self):
        self.tick = self.cuts[0] if self.tick < self.cuts[0] else sum(self.cuts)

    def update_sound(self, audio):
        age = self.tick - self.cuts[0]
        if self.boss and age < 0 and self.tick < 72 and self.tick % 9 == 0:
            audio.voice("Core")
        if self.boss and age >= 30 and not self.impact:
            audio.play("boss_collapse")
            self.impact = True
        if age >= (37 if self.boss else 0) and not self.sounded:
            audio.play("boss_disintegrate" if self.boss else "rupture")
            self.sounded = True

    def draw(self, renderer, screen, effects):
        pg = renderer.pg
        color = (220, 149, 146) if self.boss else (134, 112, 233)
        after = max(0, self.tick - self.cuts[0])
        stage(pg, screen, color, self.tick / 50, int(bool(after)))
        if self.boss:
            self.draw_boss(renderer, screen, after)
            title = getattr(self.boss, "display_name", boss_name(self.boss.n))
            line = FAREWELLS[self.boss.n - 1][not self.russian] if self.tick < self.cuts[0] else ""
        else:
            self.draw_fall(renderer, screen, after)
            title = "Странное решение..." if self.russian else "An odd decision..."
            line = ("Система: удаляю объект… " if self.russian else "System: erasing object…") if after else ""
        pg.draw.rect(screen, (9, 12, 22), (0, 0, W, 66))
        renderer.dialogue_panel(screen, 65, H - 104, W - 130, 85, color)
        renderer.text(screen, title, W // 2, 17, color, "l", center=True)
        if line:
            shown = line[:max(1, self.tick // 2)] if self.boss else line
            renderer.text(screen, shown, W // 2, H - 75, (226, 226, 246), "m", center=True)
        renderer.text(screen, "Enter / S", W - 157, H - 38, (152, 164, 196), "s")

    def draw_boss(self, renderer, screen, age):
        pg, boss = renderer.pg, self.boss
        if self.portrait is None:
            portrait = pg.Surface((boss.w + 90, boss.h + 80), pg.SRCALPHA)
            sprites.draw_boss(pg, portrait, boss, self.tick, renderer.fonts["s"], (45, 36))
            self.portrait = pg.transform.smoothscale(portrait, (portrait.get_width() * 2, portrait.get_height() * 2))
        if age < 38:
            lean = min(1.0, age / 30)
            sprite = pg.transform.rotate(self.portrait, -90 * lean * lean) if age else self.portrait
            x = W // 2 + round(126 * lean * lean)
            y = 240 + round(75 * lean * lean)
            screen.blit(sprite, (x - sprite.get_width() // 2, y - sprite.get_height() // 2))
            if age >= 29:
                pg.draw.line(screen, (225, 151, 162), (x - 55, y + 53), (x + 63, y + 53), 2)
            return

        if self.side_portrait is None:
            self.side_portrait = pg.transform.rotate(self.portrait, -90)
        sprite = self.side_portrait
        elapsed = age - 38
        x = W // 2 + 126 - sprite.get_width() // 2
        y = 315 - sprite.get_height() // 2
        colors = ((111, 234, 232), (238, 114, 186), (249, 182, 130))
        for index, sy in enumerate(range(0, sprite.get_height(), 7)):
            offset = (index * 29 % 19) - 9
            sx = x + round(elapsed * (4.8 + offset * .37))
            sy2 = y + sy + round(.18 * elapsed ** 2 + elapsed * (offset - 6) * .25)
            if elapsed < 38:
                screen.blit(sprite, (sx, sy2), (0, sy, sprite.get_width(), 7))
        for index in range(65):
            seed = index * 73
            px = W // 2 + 126 + seed % 158 - 75 + round(elapsed * (4 + (seed % 13 - 6) * .87))
            py = 315 + seed % 63 - 31 + round(.16 * elapsed ** 2 - (seed % 8) * elapsed)
            if 0 <= px < W and 68 <= py < H:
                pg.draw.rect(screen, colors[index % 3], (px, py, 3 + seed % 19, 2 + seed % 5))

    def draw_fall(self, renderer, screen, age):
        pg = renderer.pg
        y = min(H + 40, 210 + round(self.tick * .7 + age * 2.5))
        x = W // 2 + round(22 * math.sin(self.tick / 24))
        if age == 0:
            sprites.draw_window(pg, screen, x - 100, y, 200, 38, "fall.exe", renderer.fonts["m"], "fall")
        elif age < 48:
            for i in range(21):
                if (i * 17) % 49 < age:
                    continue
                px = x - 100 + i * 9 + round(age * ((i % 5) - 2) * .7)
                py = y + (i % 4) * 6 - age
                pg.draw.rect(screen, (104 + i * 5, 74, 207), (px, py, 15 + i % 4 * 4, 3))
            pg.draw.line(screen, (194, 219, 255), (x - 125, y - age), (x + 125, y - age), 2)
        if self.skin == BOSHY_SKIN and hasattr(renderer, "boshy_art"):
            renderer.draw_boshy(screen, x - 22, y - 68, 49, 67)
        else:
            sprites.draw_cat(pg, screen, x - 12, y - 62, 1, self.skin, self.tick, not age, 2.7)
