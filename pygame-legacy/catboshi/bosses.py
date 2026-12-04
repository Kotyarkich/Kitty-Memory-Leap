# -*- coding: utf-8 -*-
"""Boss movement and telegraphed combat patterns, independent of Pygame."""
import math
import random

from .config import W, H, FLOOR_Y, TILE, LEVELS, BOSS_EVERY
from .boss_art import sprite_rows


ATTACKS = {
    "skips": ("Ступенчатый залп", "Staggered lanes"),
    "pinch": ("Двойной затвор", "Double shutter"),
    "ricochet": ("Рикошетный залп", "Ricochet volley"),
    "ring": ("Кольцо", "Ring"),
    "wave": ("Диски", "Disks"),
    "laser": ("Прицел", "Target lock"),
    "rain": ("Осколки", "Shards"),
    "fan": ("Веер", "Fan"),
    "burst": ("Импульс", "Pulse"),
    "glass": ("Обвал окон", "Window collapse"),
    "cross": ("Линии захвата", "Cross lock"),
    "sweep": ("Рывок", "Lunge"),
    "eye_charge": ("Прицельный рывок", "Aimed charge"),
    "eye_brood": ("Выводок", "Brood"),
    "nail_chain": ("Тройной удар", "Triple cut"),
    "nail_dash": ("Выпад", "Lunge"),
    "nail_guard": ("Парирование", "Parry"),
    "nail_rain": ("Шквал", "Downpour"),
    "nail_pillars": ("Огненные столбы", "Fire pillars"),
    "nail_break": ("Самоудар", "Fracture"),
    "nail_echo": ("Осколки эха", "Echo shards"),
    "nail_pulse": ("Вспышка заражения", "Infection burst"),
    "nail_bounce": ("Прыгающие шары", "Bouncing spheres"),
    "nail_decay": ("Распад", "Decay"),
}
ATTACK_POOLS = (
    ("fan", "wave", "burst"), ("wave", "rain", "fan"),
    ("ring", "burst", "fan"), ("laser", "fan", "ring"),
    ("rain", "burst", "wave"), tuple(ATTACKS),
)


class Boss:
    def __init__(self, world, n):
        self.world = world
        self.n = n
        self.final = n == LEVELS // BOSS_EVERY
        self.arch = 5 if self.final else (n - 1) % 5
        self.w, self.h = [(118, 76), (100, 76), (86, 102), (130, 62), (102, 90), (150, 120)][self.arch]
        self.sprite_rows = sprite_rows(n, self.w, self.h)
        hp = (28 + 3.5 * min(n, 16)) * world.diff["hp"] * (1.55 if self.final else 1.28)
        self.maxhp = max(1, int(hp * (.62, .70, .76, .80)[world.diff["id"]]))
        self.hp = self.maxhp
        self.sp = min(1.70, world.diff["speed"] * (1.12 + 0.018 * n))
        self.x, self.y = 760.0, 200.0
        self.t = 0
        self.intro = 145
        self.flash = 0
        self.alive = True
        self.rng = random.Random(n * 101)
        self.attack_rng = random.Random()
        self.attack = None
        self.core_control = None
        self.lunge = 0
        self.lunge_dir = 1
        self.eye_angle = 0.0
        self.eye_velocity = (0.0, 0.0)
        self.eye_followups = 0
        self.last_attack = None
        self.attack_timer = 25
        self.damage_cool = 0
        self.combo = None
        self.last_phase = 0
        self.phase_effect = 0
        self.vy = 0.0
        self.vx = 0.0
        if self.arch == 1:
            self.y = FLOOR_Y - self.h

        self.landing_y = self.y
        self.y = -self.h - 40

    @property
    def cx(self):
        return self.x + self.w / 2.0

    @property
    def cy(self):
        return self.y + self.h / 2.0

    def rect(self):
        return (self.x + 6, self.y + 6, self.w - 12, self.h - 12)

    def hurtboxes(self):
        rows = self.eye_frame()[3] if hasattr(self, "phase_art") else self.sprite_rows
        return ((int(self.x) + x, int(self.y) + y, w, h) for x, y, w, h in rows)

    def eye_frame(self):
        orientations = self.phase_art[min(self.phase(), 1)]
        return orientations[round(self.eye_angle / math.tau * len(orientations)) % len(orientations)]

    def wave_y(self):
        return FLOOR_Y - (17 if self.n % 5 == 2 else 3 * TILE + 12)

    def phase(self):
        r = self.hp / float(self.maxhp)
        return 0 if r > 0.66 else (1 if r > 0.33 else 2)

    def hit(self, dmg=1):
        if self.intro or not self.alive or self.damage_cool:
            return False
        self.damage_cool = 3
        self.hp -= dmg
        if self.final and self.attack:
            self.world.events.append("counterfire_hit")
        self.flash = 4
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            return True
        return False

    def bspeed(self, base):
        return base * self.sp

    def finish_intro(self):
        self.intro = 0
        self.y = self.landing_y
        self.world.events.extend(("boom", "boss_ring"))
        self.world.particles_burst(self.cx, self.y + self.h, 24, "b", 4)

    def update(self):
        w = self.world
        self.t += 1
        self.damage_cool = max(0, self.damage_cool - 1)
        self.phase_effect = max(0, self.phase_effect - 1)
        if self.flash:
            self.flash -= 1
        if self.intro > 0:
            self.intro -= 1
            progress = max(0, 1 - self.intro / 35)
            self.y = -self.h - 40 + (self.landing_y + self.h + 40) * progress ** 2
            if self.intro == 0:
                self.finish_intro()
            return
        current_phase = self.phase()
        if current_phase != self.last_phase:
            self.last_phase = current_phase
            if self.n == 18 and current_phase != 1:
                self.lunge = self.eye_followups = 0
                if self.attack == "eye_charge":
                    self.attack = None
                if self.combo == "eye_charge":
                    self.combo = None
            self.phase_effect = 26
            w.events.append("boss_phase")
            w.particles_burst(self.cx, self.cy, 20, f"phase{current_phase}", 4.0)
        if self.n == 18 and not self.lunge:
            self.eye_angle = math.atan2(w.pcy() - self.cy, w.pcx() - self.cx)
        if self.n == 18 and self.lunge:
            vx, vy = self.eye_velocity
            self.x = max(18, min(W - self.w - 44, self.x + vx))
            self.y = max(82, min(FLOOR_Y - self.h, self.y + vy))
            self.lunge -= 1
        elif self.lunge:
            self.x = max(26, min(W - self.w - 44, self.x + self.lunge_dir * (10 + current_phase)))
            self.lunge -= 1
        else:
            frequency = .011 + (self.n % 4) * .002 + current_phase * .002
            anchor_x = 505 + math.sin(self.t * frequency) * (165 + self.arch * 15)
            anchor_y = (324, 378, 280, 308, 245, 328)[self.arch]
            anchor_y += math.sin(self.t * frequency * 1.7) * (42 + current_phase * 12)
            self.x += max(-4, min(4, anchor_x - self.x))
            self.y += max(-4, min(4, anchor_y - self.y))
        if self.n != 18 or not self.lunge:
            self._signature_attack(w)

    def _signature_attack(self, w):
        self.attack_timer -= 1
        if self.attack_timer > 0:
            return
        phase = self.phase()
        pool = ATTACK_POOLS[self.arch]
        if self.n != 17:
            pool += ("glass", "ricochet")
            if phase:
                pool += ("pinch", "skips")
        if self.n == 16 and self.core_control is not None:
            if self.core_control >= 2:
                pool = ("glass", "ricochet", "cross", "pinch", "laser")
            else:
                pool = ("wave", "ring", "skips") if phase else ("wave", "ring")
        elif self.n == 18:
            pool = ("eye_brood", "ring", "glass")
            if phase == 1:
                pool = ("eye_charge", "eye_brood", "glass")
        elif self.n == 19:
            pool = ("cross", "ring", "glass")
        elif self.n == 20:
            pool = ("sweep", "rain", "wave", "glass")
        elif self.n % 3 == 0:
            pool += ("cross",)
        elif self.n % 3 == 1:
            pool += ("sweep",)
        if self.attack is None:
            choices = [attack for attack in pool if attack != self.last_attack]
            self.attack = self.combo or self.attack_rng.choice(choices)
            self.combo = None
            self.attack_timer = (34, 29, 24)[phase]
            w.events.append("warn")
            return
        self._fire_signature(w, self.attack, phase)
        self.last_attack = self.attack
        self.attack = None
        self.attack_timer = (31, 24, 19)[phase]
        if self.n == 18 and self.last_attack == "eye_charge":
            if self.eye_followups < 2:
                self.combo, self.attack_timer = "eye_charge", 8
                self.eye_followups += 1
            else:
                self.eye_followups = 0
            return
        # A combo adds a second warning and never fires two signatures at once.
        if self.attack_rng.random() < (.32, .53, .70)[phase]:
            compatible = [a for a in pool if a != self.last_attack and a not in ("laser", "rain", "glass", "cross", "pinch")]
            if compatible:
                self.combo = self.attack_rng.choice(compatible)
                self.attack_timer = 13

    def _fire_signature(self, w, kind, phase):
        aimed = math.atan2(w.pcy() - self.cy, w.pcx() - self.cx)
        if kind == "eye_charge":
            if phase != 1:
                return
            self.eye_angle = aimed
            speed = 11.5 + phase * 2.5 + w.diff["id"]
            self.eye_velocity = (math.cos(aimed) * speed, math.sin(aimed) * speed)
            self.lunge = 23
            w.events.append("eye_dash")
            w.particles_burst(self.cx, self.cy, 22, "phase2", 5)
        elif kind == "eye_brood":
            for j in range(2 + phase):
                if w.count_enemies("eye") >= 5:
                    break
                w.spawn_eye(self.cx + (j - 1) * 22, self.cy - 27 - 18 * (j % 2))
            w.events.append("boss_ring")
        elif kind == "glass":
            w.throw_windows(phase)
        elif kind == "pinch":
            # Both rails have a shared landing lane; neither rail tracks after the cue.
            center = max(160, min(W - 160, w.pcx()))
            for side in (-1, 1):
                w.add_laser(int(center + side * 115 - 16), 72, 32, FLOOR_Y - 72, 27, 21)
            w.aim_disks(self, self.bspeed(3.2), 9)
        elif kind == "skips":
            # Low and high lanes converge at different heights, leaving room between them.
            for direction in (-1, 1):
                for i, speed in enumerate((2.9, 3.9)):
                    w.add_bullet(self.cx, max(110, min(FLOOR_Y - 15, self.cy + 66*i - 32)),
                                 direction * self.bspeed(speed), 0, 7, kind="memory")
        elif kind == "ricochet":
            for direction in (-1, 1):
                for i in range(2 + phase):
                    w.add_bullet(self.cx, self.cy - i * 18, direction * self.bspeed(2.4 + i * .35),
                                 -1.6 + i * .8, 8, kind="infection_ball", g=.11)
        elif kind == "cross":
            for x in (max(22, min(W - 50, w.pcx() - 14)), 780 if w.pcx() < W / 2 else 215):
                w.add_laser(x, 0, 28, H, 36, 16)
        elif kind == "sweep":
            self.lunge_dir = 1 if w.pcx() > self.cx else -1
            self.lunge = 18 + 3 * phase
            w.events.append("boss_wave")
        elif kind == "ring":
            count = 12 + phase * 3
            # Leave a recognizable gap on the player's side.
            for k in range(2, count - 1):
                a = aimed + k * math.tau / count
                w.add_bullet(self.cx, self.cy, math.cos(a) * self.bspeed(1.7), math.sin(a) * self.bspeed(1.7), 5, kind="memory")
            w.events.append("boss_ring")
        elif kind == "wave":
            w.aim_disks(self, self.bspeed(3.5 + phase * .45), 11)
        elif kind == "laser":
            w.add_laser(max(0, min(W - 28, w.pcx() - 14)), 0, 28, H, 48, 16)
        elif kind == "rain":
            for k in range(4 + phase):
                x = (80 + k * 190 + self.n * 47) % (W - 64) + 32
                w.add_bullet(x, -12 - k * 12, 0, self.bspeed(2.7), 9, kind="spike", g=0.055)
            w.events.append("boss_rain")
        elif kind == "fan":
            if math.hypot(w.pcx() - self.cx, w.pcy() - self.cy) < 80:
                return
            for offset in (-.50, -.25, 0, .25, .50):
                a = aimed + offset
                speed = self.bspeed(3.0)
                w.add_bullet(self.cx, self.cy, math.cos(a) * speed, math.sin(a) * speed, 6)
            w.events.append("boss_wave")
        elif kind == "burst":
            # Two diagonal pairs leave horizontal and vertical escape lanes.
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                speed = self.bspeed(2 + phase * .2)
                w.add_bullet(self.cx, self.cy, math.cos(a) * speed, math.sin(a) * speed, 6, kind="memory")
            w.events.append("boss_ring")

