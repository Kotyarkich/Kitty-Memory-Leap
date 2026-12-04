"""The secret-room encounter, driven by the same fixed clock as the game."""
import math

from .bosses import Boss
from .config import FLOOR_Y, FPS, W
from .physics import cat_hits_circle


class Entk(Boss):
    def __init__(self, world):
        super().__init__(world, 17)
        self.intro = 21 * FPS
        self.maxhp = self.hp = (22, 38, 57, 78)[world.diff["id"]]
        self.act = 1
        self.phase_skipped = False
        self.tick = 0
        self.attack_started = 0
        self.black_orbs = []
        self.helper = None
        self.chaser = None
        self.glitch = None

    def finish_intro(self):
        self.intro = 0
        self.y = 240
        self.world.events.append("entk_music_skip")

    def phase(self):
        return min(2, self.act - 1)

    def glitch_time(self):
        return (60 + 10 * self.world.diff["id"]) * FPS // 3

    def hit(self, dmg=1):
        if self.intro or self.act >= 4:
            return False
        if self.act == 3:
            if self.tick < 35:
                return False
            self.act, self.tick = 4, 0
            self.world.particles_burst(self.cx, self.cy, 24, "b", 4)
            self.world.events.extend(("boom", "entk_troll"))
            return False
        if self.damage_cool:
            return False
        self.damage_cool = 8
        self.hp = max(1, self.hp - dmg)
        self.flash = 4
        if self.act == 1 and self.hp <= self.maxhp * .55:
            self.act = 2
            self.helper = (190, 110)
            self.world.events.append("boss_phase")
        if self.act == 2 and self.hp <= self.maxhp * .1:
            self.act = 3
            self.tick = 0
            self.hp = 1
            self.x, self.y = W / 2 - self.w / 2, 250
        return False

    def _say_attack(self, kind):
        self.attack = kind
        self.world.events.append("warn")

    def update(self):
        w = self.world
        if not w.alive:
            return
        self.t += 1
        self.damage_cool = max(0, self.damage_cool - 1)
        self.flash = max(0, self.flash - 1)
        if self.intro:
            if self.t == 1:
                w.events.append("entk_music")
            self.intro -= 1
            k = 1 - self.intro / (21 * FPS)
            self.x = 725
            self.y = -self.h + (240 + self.h) * k * k
            return
        self.tick += 1
        self.black_orbs = [o for o in self.black_orbs if o[2] > self.t]
        if self.helper and self.t % 58 == 0:
            a = self.rng.uniform(.25, math.pi - .25)
            w.add_bullet(*self.helper, math.cos(a) * 3.2, math.sin(a) * 3.2, 4, kind="entk_dot")
        if self.chaser:
            x, y, fuse = self.chaser
            if fuse or math.hypot(w.pcx() - x, w.pcy() - y) < 52:
                fuse += 1
                if fuse >= 30:
                    self.chaser = None
                    if cat_hits_circle(w.p, x, y, 62):
                        w.kill("entk_blast")
                    w.particles_burst(x, y, 26, "e", 6)
                    w.events.append("boom")
                else:
                    self.chaser = x, y, fuse
            else:
                a = math.atan2(w.pcy() - y, w.pcx() - x)
                self.chaser = x + math.cos(a) * 1.2, y + math.sin(a) * 1.2, 0
        if self.act == 3:
            self.attack = None
            return
        if self.act == 4:
            self.attack = None
            self.x = 460 + 390 * math.sin(self.tick * .038)
            self.y = 255 + 118 * math.sin(self.tick * .065)
            glitch_time = self.glitch_time()
            if self.tick >= 7 * FPS:
                if self.tick == glitch_time:
                    self.glitch = (520, 350)
                if self.tick % 20 == 0:
                    x = self.rng.randrange(32, W - 32)
                    if not self.glitch or abs(x - self.glitch[0]) > 72:
                        w.add_bullet(x, -12, 0, 3.4, 11, kind="entk_glitch", g=.025)
                if self.glitch and cat_hits_circle(w.p, *self.glitch, 17):
                    self.glitch = None
                    self.hp = 0
                    self.alive = False
                    w.ebullets.clear()
                    w.done = True
                    w.events.extend(("boss_dead", "entk_victory"))
            return
        self._update_attacks(w)

    def _clear_attack(self):
        self.world.ebullets.clear()
        self.world.window_volley = None
        self.black_orbs.clear()
        self.chaser = None

    def _update_attacks(self, w):
        difficulty = w.diff["id"]
        durations = {"rain": 156, "orbs": 152, "hadouken": 190, "saw": 138, "chaser": 154, "glass": 138}
        if self.attack is None or self.tick - self.attack_started >= durations[self.attack]:
            moves = ("rain", "orbs", "hadouken") if self.act == 1 else (
                "rain", "orbs", "hadouken", "saw", "chaser", "glass")
            self._say_attack(self.attack_rng.choice([move for move in moves if move != self.attack]))
            self.attack_started = self.tick

        cycle = self.tick - self.attack_started
        if self.attack == "hadouken":
            self.x = 480 + 320 * math.cos(self.tick * .040)
            self.y = 215 + 100 * math.sin(self.tick * .051)
            if 24 <= cycle <= 177 and cycle % (9 - difficulty) == 0:
                if math.hypot(w.pcx() - self.cx, w.pcy() - self.cy) > 65:
                    a = math.atan2(w.pcy() - self.cy, w.pcx() - self.cx)
                    speed = 3.1 + difficulty * .3
                    w.add_bullet(self.cx, self.cy, math.cos(a) * speed, math.sin(a) * speed, 11, kind="entk_fire")
            return

        self.x = 500 + 285 * math.sin(self.tick * .022)
        self.y = 180 + 96 * math.sin(self.tick * .034 + 1.0)
        if self.attack == "rain" and cycle in (29, 65, 101):
            if difficulty == 0 and cycle == 101:
                return
            spacing = (72, 64, 58, 52)[difficulty]
            shift = ((cycle - 29) // 36) * (spacing // 3)
            for x in range(18 + shift - spacing, W + 12, spacing):
                w.add_bullet(x, -14, 0, 4.7 + difficulty * .62, 9, kind="spike")
        if cycle != 27:
            return
        if self.attack == "orbs" and not self.black_orbs:
            slots = [(x, y) for y in (240, 300, 360, 426) for x in range(165, 902, 90)]
            self.black_orbs = [(x, y, self.t + 20 * FPS)
                               for x, y in self.rng.sample(slots, (11, 12, 13, 14)[difficulty])]
        elif self.attack == "saw":
            heights = {FLOOR_Y - 13, *(p.y - 13 for p in w.level.plats if p.y >= 340)}
            x = 18 if w.pcx() > W / 2 else W - 18
            for y in sorted(heights):
                w.add_bullet(x, y, (1 if x == 18 else -1) * (4.1 + difficulty * .6), 0, 13, kind="entk_saw")
        elif self.attack == "glass":
            w.throw_windows(self.phase())
        elif self.attack == "chaser" and self.chaser is None:
            self.chaser = (W - 85 if w.pcx() < W / 2 else 85, 425, 0)
