"""Frame data for Manir. Timings are in 50 Hz simulation ticks."""
import math

from .config import FLOOR_Y, W
from .physics import PW
from .bosses import Boss

# windup, active time, recovery (the boss is vulnerable unless guarding)
TIMING = {
    "nail_chain": (25, 42, 48),
    "nail_dash": (28, 38, 48),
    "nail_guard": (25, 38, 50),
    "nail_rain": (28, 36, 56),
    "nail_pillars": (30, 64, 58),
    "nail_break": (24, 45, 60),
    "nail_pulse": (26, 20, 61),
    "nail_echo": (30, 42, 59),
    "nail_bounce": (29, 35, 58),
    "nail_decay": (29, 69, 56),
    "glass": (27, 33, 43),
}
ORDER = (
    ("nail_chain", "nail_dash", "nail_guard", "nail_chain"),
    ("nail_rain", "nail_dash", "nail_pillars", "glass", "nail_chain", "nail_guard"),
    ("nail_break", "nail_pulse", "nail_bounce", "nail_echo", "nail_pillars"),
    ("nail_decay", "nail_break", "nail_bounce", "glass", "nail_decay"),
)


class Manir(Boss):
    def __init__(self, world):
        # Keep Boss's interface without using any campaign boss's sprite or AI.
        self.world = world
        self.n = 21
        self.w, self.h = 54, 99
        self.maxhp = (162, 220, 290, 340)[world.diff["id"]]
        self.hp = self.maxhp
        self.landing_y = FLOOR_Y - self.h
        self.x, self.y = 758.0, self.landing_y
        self.t, self.intro, self.vy = 0, 155, 0.0
        self.flash = self.phase_effect = self.shift = 0
        self.alive = True
        self.attack = None
        self.elapsed, self.attack_index, self.last_phase = 0, 0, 0
        self.facing = -1
        self.parried = False
        self.parry_cool = 0
        self.damage_cool = 0
        self.blink_x = None
        self.pose = 0.0
        self.final = False

    def phase(self):
        fraction = self.hp / self.maxhp
        return 0 if fraction > .70 else 1 if fraction > .40 else 2 if fraction > .20 else 3

    def hurtboxes(self):
        return ((self.x + 10, self.y + 5, 34, 36),
                (self.x + 5, self.y + 41, 44, 43),
                (self.x + 13, self.y + 84, 28, 14))

    def hit(self, dmg=1):
        if self.shift or self.phase() != self.last_phase or self.intro or not self.alive:
            return False
        if self.attack == "nail_guard" and 0 <= self.elapsed < TIMING[self.attack][1]:
            self.parried = True
            if not self.parry_cool:
                self.parry_cool = 8
                direction = -1 if self.world.pcx() < self.cx else 1
                x = self.cx + (self.w // 2 + 5) * direction
                self.world.add_bullet(x, self.cy + 5, direction * 7, 0, 5, kind="infection")
                self.world.events.append("warn")
            return False
        if self.damage_cool:
            return False
        self.damage_cool = 10
        self.hp = max(0, self.hp - dmg)
        self.flash = 4
        self.alive = self.hp > 0
        return not self.alive

    def update(self):
        w = self.world
        if not w.alive:
            return
        self.t += 1
        target = 0.0
        if not (self.intro or self.shift) and self.attack:
            _, active, _ = TIMING[self.attack]
            target = 1.0 if -19 <= self.elapsed < active else .25
        self.pose += (target - self.pose) * .18
        self.flash = max(0, self.flash - 1)
        self.parry_cool = max(0, self.parry_cool - 1)
        self.damage_cool = max(0, self.damage_cool - 1)
        self.phase_effect = max(0, self.phase_effect - 1)
        if self.intro:
            self.intro -= 1
            if not self.intro:
                self.finish_intro()
            return
        phase = self.phase()
        if phase != self.last_phase:
            self.last_phase = phase
            self.shift = 50
            self.phase_effect = 26
            self.attack, self.attack_index, self.elapsed = None, 0, 0
            self.y = self.landing_y
            w.ebullets.clear()
            w.lasers.clear()
            w.window_volley = None
            direction = -1 if w.pcx() < self.cx else 1
            w.p.x = max(25, min(W - 60 - PW, w.p.x + 49 * direction))
            w.p.vy = -3
            w.p.on_ground = False
            w.events.extend(("boss_phase", "manir_roar"))
        if self.shift:
            self.shift -= 1
            return
        if self.attack is None:
            sequence = ORDER[phase]
            self.attack = sequence[self.attack_index % len(sequence)]
            self.attack_index += 1
            self.elapsed = -TIMING[self.attack][0]
            self.facing = 1 if w.pcx() > self.cx else -1
            self.parried = False
            self.blink_x = (740 if w.pcx() < W / 2 else 240) if phase < 2 and self.attack == "nail_chain" else None
            w.events.append("warn")
        tick = self.elapsed
        _, active, recovery = TIMING[self.attack]
        if tick < 0:
            # Show the landing point before the retreat blink. It never lands on the player.
            if phase < 2 and self.attack == "nail_chain":
                if tick == -12 and self.blink_x is not None and abs(w.pcx() - self.blink_x) > 170:
                    self.x = self.blink_x
                    self.facing = 1 if w.pcx() > self.cx else -1
                self.y = self.landing_y - (14 if tick < -12 else 0)
        elif tick < active:
            self._execute(w, phase, tick)
        else:
            self.y += min(9, self.landing_y - self.y)
        self.elapsed += 1
        if self.elapsed >= active + recovery - (5 if phase == 1 else 0) - 6:
            self.attack = None

    def _execute(self, w, phase, tick):
        name = self.attack
        if name == "glass" and tick == 0:
            w.throw_windows(phase)
        elif name == "nail_chain" and tick in (0, 13, 26):
            self.x = max(24, min(W - 110, self.x + self.facing * (13 + phase * 5)))
            reach = 74 + phase * 12
            x = self.x + self.w if self.facing > 0 else self.x - reach
            w.add_laser(x, self.y + 38, reach, 39, 0, 9)
        elif name == "nail_dash":
            if tick == 0:
                w.events.append("boss_wave")
            self.x = max(22, min(W - 105, self.x + self.facing * (16 + 2 * phase)))
        elif name == "nail_guard" and self.parried and tick == 29:
            x = self.x + self.w if self.facing > 0 else self.x - 96
            w.add_laser(x, self.y + 38, 96, 40, 0, 11)
        elif name == "nail_rain":
            self.y = self.landing_y - 152 * math.sin(math.pi * tick / 36)
            if tick in (12, 22):
                for vx in (-5.4, -3.1, -1.55, 1.55, 3.1, 5.4):
                    w.add_bullet(self.cx, self.cy, vx, -2.8, 7, kind="infection", g=.18)
        elif name == "nail_pillars":
            if tick < 14:
                self.y = self.landing_y - (14 - tick) * 6
            if tick in (0, 11, 22, 33, 44):
                lane = tick // 11
                x = 100 + (lane if self.facing > 0 else 4 - lane) * 180
                w.add_laser(x, FLOOR_Y - 146, 51, 146, 25, 15)
        elif name == "nail_break" and tick in (0, 18):
            self.flash = 8
            w.events.append("boss_hit")
            w.particles_burst(self.cx, self.cy, 12, "e", 3)
        elif name == "nail_echo":
            # Two staggered volleys cross overhead; a gap remains at floor level.
            if tick in (8, 24):
                for i, velocity in enumerate((3.8, 4.65, 5.5)):
                    w.add_bullet(self.cx, self.y + 8 + i*11, self.facing * velocity,
                                 -.7 - i*.65, 5, kind="memory", g=.022)
                w.events.append("boss_ring")
        elif name == "nail_pulse":
            self.y = self.landing_y - 92
            if tick == 8:
                aimed = math.atan2(w.pcy() - self.cy, w.pcx() - self.cx)
                for i in range(1, 12):
                    a = aimed + i * math.tau / 12
                    w.add_bullet(self.cx, self.cy, math.cos(a) * 4.7, math.sin(a) * 4.7, 7, kind="infection")
        elif name == "nail_bounce" and tick in (0, 20):
            ball_count = sum(b.kind == "infection_ball" for b in w.ebullets)
            if ball_count < 4:
                w.add_bullet(self.cx, self.y + 22, self.facing * (3.7 + phase * .25), -4.4, 11,
                             kind="infection_ball", g=.17)
        elif name == "nail_decay" and tick in (0, 18, 34, 47, 58, 66):
            direction = -1 if tick in (18, 47, 66) else 1
            for vx in (2.2, 4.1):
                w.add_bullet(self.cx, self.y + 14, vx * direction, -4.8, 7, kind="infection", g=.21)
