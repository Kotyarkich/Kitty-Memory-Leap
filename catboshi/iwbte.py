
"""IWBTE's first route and the Dark Prince encounter."""
import math

from .bosses import Boss
from .config import FLOOR_Y, FPS, W
from .level import Level, Plat
from .physics import PH

FIRST = 121
LAST = 127
HOUSE = 124
SONG_LENGTH = 88.82
INTRO_SECONDS = 4
TREE_X = 96
SPAWNER_X = 760
BOULDER_RADIUS = 70
NICHE = (918, 984)
# Seconds in the arrangement; these can be adjusted independently of the attack code.
CUES = ((4, "needles"), (7, "lasers"), (10, "knife"), (13, "drops"),
        (16, "bottles"), (19, "axe"), (22, "knife"), (25, "drops"),
        (28, "needles"), (31.8, "lasers"), (35.3, "knife"), (37.68, "drops"),
        (40, "axe"), (43, "bottles"), (49, "chorus"))
PANCAKES = {"regular": 10, "tough": 30, "miniboss": 150, "boss": 700}
AXE_START = 40

CLOUDS = {FIRST + 2: (386, 747), FIRST + 4: (403, 775), FIRST + 5: (570,)}


def contains(room):
    return FIRST <= room <= LAST


def make_room(room):
    level = Level(room)
    level.gate = False
    level.floor = "pit"
    y = FLOOR_Y - 15
    level.start = (64, y - PH)
    if room in (FIRST + 1, HOUSE, LAST):
        level.blocks.append((0, y, W, 64))
        level.plats.append(Plat(0, y, W, "grass"))
    else:
        layouts = {
            FIRST: ((0, 0, 158), (235, -30, 78), (392, -63, 94), (580, -38, 107),
                    (765, -10, 153), (984, 0, 40)),
            FIRST+2: ((0, 0, 142), (215, -27, 86), (386, -65, 103),
                      (568, -37, 100), (747, -65, 104), (939, 0, 85)),
            FIRST+4: ((0, 0, 151), (225, -30, 96), (403, -62, 94),
                      (587, -93, 93), (775, -54, 105), (958, 0, 66)),
            FIRST+5: ((0, 0, 141), (217, -20, 98), (391, -50, 93),
                      (556, -58, 309), (938, 0, 86)),
        }
        for x, lift, width in layouts[room]:
            level.plats.append(Plat(x, y + lift, width, "grass"))
        if room == FIRST:
            level.blocks.append((NICHE[0], y + 51, NICHE[1] - NICHE[0], 24))
        elif room == FIRST + 5:
            level.enemies.append(dict(type="cube", x=572, y=y - 106, x0=555, x1=865,
                                      hp=27, rank="miniboss"))
        else:
            level.enemies.extend(dict(type="hopper", x=x, y=y - 100, x0=x - 24, x1=x + 64, hp=3)
                                 for x in (441, 822))
        level.spikes.extend((x, FLOOR_Y + 2, "u") for x in range(0, W, 32)
                            if room != FIRST or x + 32 <= NICHE[0] or x >= NICHE[1])
    if room == HOUSE:
        level.enemies.append(dict(type="slime", x=SPAWNER_X, y=y - 19, hp=3, spawned=True))
    if room != LAST:
        level.saves.append((89, y - 32))
    return level


class DarkPrince(Boss):
    def __init__(self, world):
        super().__init__(world, 15)
        self.maxhp = self.hp = 165
        self.x, self.y = 760, FLOOR_Y - 94
        self.waiting = True
        self.clock = 0
        self.intro = INTRO_SECONDS * FPS
        self.attack = None
        self.split = False
        self.combination = ()
        self.combo_at = -1

    @property
    def display_name(self):
        from .i18n import lang
        return {"ru": "Тёмный принц", "en": "Dark Prince", "zh": "暗黑王子",
                "es": "Príncipe oscuro", "ja": "闇の王子"}[lang()]

    def begin(self):
        if self.waiting:
            self.waiting = False
            self.world.events.append("prince_music")

    def finish_intro(self):
        self.begin()
        self.clock = INTRO_SECONDS * FPS
        self.intro = 0
        self.world.events.append("prince_seek")

    def update(self):
        w = self.world
        if not w.alive:
            return
        if self.waiting:
            if w.pcx() >= W / 2:
                self.begin()
            return
        self.clock += 1
        self.t += 1
        self.flash = max(0, self.flash - 1)
        self.damage_cool = max(0, self.damage_cool - 1)
        position = self.clock % round(FPS * SONG_LENGTH)
        self.intro = 0
        if self.clock < INTRO_SECONDS * FPS:
            self.intro = INTRO_SECONDS * FPS - self.clock
        self.split = AXE_START * FPS <= position < (AXE_START + 15) * FPS
        if position < INTRO_SECONDS * FPS:
            self.attack = None
            return
        self.attack = next(name for seconds, name in reversed(CUES) if position >= seconds * FPS)
        self.x = 556 + math.sin(self.clock * .032) * 295
        self.y = 312 + math.sin(self.clock * .045) * 71
        if self.attack == "chorus":
            segment = position // 64
            if segment != self.combo_at:
                self.combo_at = segment
                self.combination = tuple(self.attack_rng.sample(
                    ("needles", "knife", "drops", "bottles", "lasers"), 2))
            attacks = self.combination
        else:
            attacks = (self.attack,)
        for attack in attacks:
            self.fire(attack, position)

    def fire(self, attack, tick):
        w = self.world
        if attack == "needles" and tick % 13 == 0:
            y = self.rng.randrange(82, 300)
            for offset in (0, 62):
                w.add_bullet(W + 12, y + offset, -8.0, 1.65, 7, "prince_needle")
        elif attack == "lasers" and tick % 43 == 0:
            x = max(34, min(W - 40, round(w.pcx() / 87) * 87))
            for lane in (x - 130, x, x + 130):
                if 24 <= lane < W - 20:
                    w.add_laser(lane, 0, 15, FLOOR_Y - 15, 23, 12)
        elif attack == "knife" and tick % 39 == 0:
            direction = -1 if w.pcx() < self.cx else 1
            for lift in (-2.8, 0.3, 3.2):
                w.add_bullet(self.cx, self.cy, direction * 7.3, lift, 13, "prince_knife", .035)
        elif attack == "drops" and tick % 9 == 0:
            for x in self.rng.sample(range(43, W - 24, 76), 2):
                w.add_bullet(x, -10, 0, 6.0, self.rng.randrange(11, 22), "prince_drop", .055)
        elif attack == "axe" and tick % 58 == 0:
            w.add_laser(W // 2 - 9, 0, 18, FLOOR_Y - 15, 27, 18)
        elif attack == "bottles" and tick % 23 == 0:
            y = self.rng.randrange(325, 450)
            for x, speed in ((-12, 6.3), (W + 12, -6.3)):
                for offset in (-49, 45):
                    w.add_bullet(x, y + offset, speed, -1.7, 9, "prince_bottle", .076)

    def phase(self):
        return 0

    def hurtboxes(self):
        cx = self.x + self.w / 2
        return ((cx - 13, self.y + 6, 28, 26),
                (cx - 21, self.y + 29, 42, 33),
                (cx - 13, self.y + 60, 26, 22))

    def hit(self, dmg=1):
        if self.waiting or not self.alive or self.damage_cool:
            return False
        self.hp = max(0, self.hp - dmg)
        self.damage_cool = 3
        self.flash = 5
        self.alive = self.hp > 0
        return not self.alive


def update_terrain(world):
    room, player = world.level.idx, world.p
    state = world.iwbte_state
    if room == FIRST + 1 and player.x > 505 and "boulder" not in state:
        state["boulder"] = 0
        world.events.append("warn")
    if room in (FIRST, FIRST + 1) and "boulder" in state:
        state["boulder"] += 1
        tick = state["boulder"]
        if tick < 25:
            x, y = 665, -BOULDER_RADIUS + tick * (FLOOR_Y - 16) / 25
        else:
            x, y = 665 - (tick - 25) * 3.45, FLOOR_Y - 72
        if room == FIRST:
            x += W
        world.terrain_ball = (x, y)
        sheltered = room == FIRST and NICHE[0] <= world.pcx() <= NICHE[1] and player.y > FLOOR_Y
        if tick >= 20 and abs(world.pcx() - x) <= BOULDER_RADIUS - 10 and not sheltered:
            world.kill("boulder")
        if tick > 525:
            del state["boulder"]
            world.terrain_ball = None

    for x in CLOUDS.get(room, ()):
        if world.pcx() >= x - 46 and x not in world.terrain_clouds:
            world.terrain_clouds[x] = world.t
            world.events.append("warn")
        age = world.t - world.terrain_clouds.get(x, world.t + 1)
        if 21 <= age < 86 and x - 35 <= world.pcx() <= x + 150:
            world.kill("cloud")

    if room == FIRST + 2:
        for index, x in enumerate((220, 420, 618, 858)):
            if abs(world.pcx() - x) < 70 and index not in world.terrain_traps:
                world.terrain_traps.add(index)
                world.add_bullet(x, FLOOR_Y + 14, 0, -6.2, 9, "spike")
