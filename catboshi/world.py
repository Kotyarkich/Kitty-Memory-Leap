# -*- coding: utf-8 -*-
"""Игровой мир одного экрана: игрок, пули, враги-боты, ловушки, сейвы, ключик, боссы.
Чистая логика (без pygame): рисует её render.py, звуки берёт game.py из событий."""
import math
import random

from .manir import Manir
from .disks import box_contact
from . import iwbte
from .config import MANIR_LEVEL, TERRARIA_LEVEL, NIKO_SKIN, W, H, TILE, FLOOR_Y, FPS, ENTK_LEVEL, BOSHY_SKIN
from . import physics as ph
from .physics import Body, step_body, PW, PH
from .bosses import Boss
from .entk import Entk


class Inp:
    """Ввод за один кадр."""
    __slots__ = ("left", "right", "jump_p", "jump_r", "shoot", "shoot_p")

    def __init__(self, left=0, right=0, jump_p=0, jump_r=0, shoot=0, shoot_p=0):
        self.left, self.right, self.jump_p, self.jump_r = left, right, jump_p, jump_r
        self.shoot, self.shoot_p = shoot, shoot_p


DISK_KINDS = ("wave", "wave_white")
DISK_LIMIT = 8
WINDOW_DURABILITY = (100, 75, 50, 30, 30)
BLOCKED_PROJECTILES = frozenset(("orb", "memory", "entk_fire", "entk_dot"))


class Bul:
    __slots__ = ("x", "y", "vx", "vy", "r", "kind", "g", "life", "bounce")

    def __init__(self, x, y, vx, vy, r=6, kind="orb", g=0.0):
        self.x, self.y, self.vx, self.vy, self.r, self.kind, self.g = x, y, vx, vy, r, kind, g
        self.life = 90 * FPS if kind in DISK_KINDS else 600
        self.bounce = 0


class Enemy:
    def __init__(self, spec, diff):
        self.type = spec["type"]
        self.spec = spec
        self.x, self.y = float(spec["x"]), float(spec["y"])
        self.hp = max(1, int(round(spec.get("hp", 1) * (0.5 + 0.5 * diff["hp"]))))
        self.spd = spec.get("spd", 1.0) * diff["speed"]
        self.dir = 1
        self.t = random.randint(0, 100)
        self.alive = True
        self.flash = 0
        if self.type == "walker":
            self.w, self.h = 24, 26
        elif self.type == "eye":
            self.w, self.h = 20, 20
        elif self.type == "flyer":
            self.w, self.h = 24, 18
            self.bx, self.by = self.x, self.y
        elif self.type in ("slime", "hopper", "cube"):
            self.w, self.h = {"slime": (27, 19), "hopper": (25, 28), "cube": (48, 48)}[self.type]
            self.by = self.y
            self.t = 0
        else:
            self.w, self.h = 28, 28
            self.cool = random.randint(20, 80)

    def rect(self):
        return (self.x, self.y, self.w, self.h)


class World:
    def __init__(self, level, diff, save=None, god=False, autofire=None, boss_variant=None, boss_defeated=False, room_cleared=False):
        self.level = level
        self.diff = diff
        self.save = save
        self.god = god
        self.player_damage = 1
        self.speedy_run = False
        self.boss_variant = boss_variant
        self.boss_defeated = boss_defeated
        self.room_cleared = room_cleared
        self.distortion = 0
        self.autofire = True if autofire is None else autofire
        self.player_skin = 0
        self.carrying_core = False
        self.iwbte_state = {}
        self.terrain_traps = set()
        self.terrain_clouds = {}
        self.terrain_ball = None
        self.pancake_drops = []
        self.gear_bonus = 0
        self.entk_closed = False
        self.cat_done = False
        self.rng = random.Random(level.idx * 977 + 3)
        self.events = []
        self.stats = {"shots": 0, "djumps": 0}
        self.done = False
        self.t = 0
        self.reset()

    # ================================================================ построение
    def reset(self):
        L = self.level
        self.t = 0
        self.alive = True
        self.dead_t = 0
        self.done = False
        self.key_taken = self.boss_defeated or self.room_cleared or bool(self.save and self.save.get("key"))
        self.gate_open = (not L.gate) or self.key_taken
        self.plat_state = []
        for p in L.plats:
            self.plat_state.append(dict(p=p, st=0, tm=0, x=p.x, y=p.y, w=p.w, kind=p.kind,
                                        durability=WINDOW_DURABILITY[self.diff["id"]]))
        self.movers = []
        for m in L.movers:
            self.movers.append(dict(m=m, x=m["x"], y=m["y"], dx=0.0, dy=0.0, w=m["w"],
                                    durability=WINDOW_DURABILITY[self.diff["id"]]))
        self.oneways = [(p.x, p.y, p.w) for p in L.plats] + [(m["x"], m["y"], m["w"]) for m in L.movers]
        if self.diff["id"] != 0:
            for i, state in enumerate(self.plat_state):
                if state["kind"] == "assist":
                    self.oneways[i] = (-9999, -9999, 0)
        self.spike_tris = [ph.spike_tri(x, y, d) for x, y, d in L.spikes]
        self._spikes_by_column = {}
        for tri in self.spike_tris:
            self._spikes_by_column.setdefault(tri[0][0] // TILE, []).append(tri)
        self.traps = [dict(x=x, y0=y, y=float(y), vy=0.0, st=0) for (x, y) in L.traps]
        self.orbs = [dict(x=x, y=y, kind=k, cd=0) for (x, y, k) in L.orbs]
        self.enemies = [Enemy(e, self.diff) for e in L.enemies]
        self.saves = [dict(x=x, y=y, flash=0, active=bool(self.save and abs(self.save["x"] - (x + 16 - PW / 2)) < 1
                                                          and abs(self.save["y"] - (y + 32 - PH)) < 1))
                      for (x, y) in L.saves]
        self.key = None
        if L.key and not self.key_taken:
            self.key = dict(x=float(L.key[0]), y=float(L.key[1]), vy=0.0, fall=False)
        self.cat = None
        if L.cat:
            self.cat = dict(x=float(L.cat[0]), y=float(L.cat[1]), found=False)
        self.boss = None
        if self.boss_defeated:
            self.enemies.clear()
        elif L.idx == iwbte.LAST:
            self.boss = iwbte.DarkPrince(self)
        elif L.idx == ENTK_LEVEL:
            self.boss = Entk(self)
        elif L.idx not in (MANIR_LEVEL, TERRARIA_LEVEL) and L.boss:
            self.boss = Boss(self, self.boss_variant or L.boss)
        self.boss_previous = (self.boss.x, self.boss.y) if self.boss else None
        self.lesson_ticks = None
        self.pbullets = []
        self.ebullets = []
        self.lasers = []
        self.window_shards = []
        self.window_volley = None
        self.fall_sequence = None
        self.pressure_timers = [None] * len(L.pressure_windows)
        self.particles = []
        self.cool = 0
        if self.save:
            sx, sy = self.save["x"], self.save["y"]
        else:
            sx, sy = L.start
        self.p = Body(sx, sy)
        self.p.on_ground = False

    def respawn(self):
        self.reset()

    # ================================================================ помощники
    def pcx(self):
        return self.p.x + PW / 2.0

    def pcy(self):
        return self.p.y + PH / 2.0

    def add_bullet(self, x, y, vx, vy, r=6, kind="orb", g=0.0):
        if kind in DISK_KINDS and sum(b.kind in DISK_KINDS for b in self.ebullets) >= DISK_LIMIT:
            return
        self.ebullets.append(Bul(x, y, vx, vy, r, kind, g))

    def add_laser(self, x, y, w, h, tel, act):
        self.lasers.append(dict(x=x, y=y, w=w, h=h, tel=tel, act=act))
        self.events.append("warn")

    def count_enemies(self, typ):
        return sum(1 for e in self.enemies if e.alive and e.type == typ)

    def spawn_flyer(self, x, y):
        self.enemies.append(Enemy(dict(type="flyer", x=x, y=y, amp=24, rng=60, hp=1, spd=1.1), self.diff))

    def spawn_eye(self, x, y):
        self.enemies.append(Enemy(dict(type="eye", x=x, y=y, hp=1, every=90), self.diff))

    def particles_burst(self, x, y, n, kind, speed=3.0):
        for _ in range(n):
            a = self.rng.random() * 6.283
            s = self.rng.random() * speed + 0.5
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s - 1.0, self.rng.randint(25, 60), kind])

    def kill(self, why=""):
        if not self.alive or self.god:
            return
        self.alive = False
        self.dead_t = 0
        self.events.append("death")
        self.particles_burst(self.pcx(), self.pcy(), 40, "p", 4.5)
        self.particles_burst(self.pcx(), self.pcy(), 13, "glitch", 2.8)

    # ================================================================ апдейт
    def update(self, inp):
        if self.done:
            return
        self.t += 1
        self._update_platforms()
        self._update_traps()
        self.p.small_hurtbox = self.player_skin == BOSHY_SKIN
        if iwbte.contains(self.level.idx):
            iwbte.update_terrain(self)
        self._timed_lesson()
        self._pressure_windows()
        if self.level.gas and self.alive and self.t % 175 == 40:
            x, y = self.level.gas
            self.add_laser(x, y, 48, 35, 49, 39)
            self.lasers[-1]["kind"] = "gas"
        self._update_enemies()
        if self.boss:
            self.boss_previous = self.boss.x, self.boss.y
            if self.boss.alive:
                self.boss.update()
                if self.boss.phase_effect and self.t % 4 == 0:
                    self.particles_burst(self.boss.cx, self.boss.cy, 3, "glitch", 3.5)
        self._update_window_volley()
        self._update_ebullets()
        self._update_lasers()
        if self.alive:
            self._update_player(inp)
        else:
            self.dead_t += 1
        if self.alive:
            self._update_pbullets()
        else:
            self.pbullets.clear()
        self._update_key()
        if self.alive and self.pancake_drops:
            remaining = []
            for x, y, amount in self.pancake_drops:
                if ph.circle_rect(x, y, 17, self.p.x, self.p.y, PW, PH):
                    self.events.append(("pancakes", amount))
                else:
                    remaining.append((x, y, amount))
            self.pancake_drops = remaining
        self._update_particles()

    def _timed_lesson(self):
        if not self.level.lesson_trap or not self.alive:
            return
        x, y = self.level.lesson_trap
        if self.lesson_ticks is None:
            if abs(self.pcx() - (x + 16)) < 90 and abs(self.pcy() - y) < 225:
                self.lesson_ticks = 25
        elif self.lesson_ticks > 0:
            self.lesson_ticks -= 1
            if self.lesson_ticks == 0 and self.level.lesson == "falling_window":
                self.add_bullet(x + 17, y + 10, 0, 1.2, 17, kind="falling_window", g=.32)

    def _pressure_windows(self):
        if not self.alive:
            return
        for i, (x, y, direction) in enumerate(self.level.pressure_windows):
            timer = self.pressure_timers[i]
            if timer is None and abs(self.pcx() - x) <= 89 and abs(self.pcy() - y) <= 95:
                self.pressure_timers[i] = 27
            elif timer is not None and timer > 0:
                self.pressure_timers[i] -= 1
                if timer == 1:
                    self.add_bullet(x - direction * 56, y - 10, direction * 4.1, 0, 14,
                                    kind="thrown_window", g=.09)
                    self.events.append("glass")

    def press_spikes(self):
        if self.level.lesson or self.level.idx % 6 != 3 or self.level.boss or self.level.secret:
            return ()
        travel = (1 - math.cos(self.t * math.tau / 190)) * 70
        x = 16 * TILE
        return ((x, int(25 + travel), "d"), (x, int(FLOOR_Y - TILE - travel), "u"))

    def _update_platforms(self):
        n = len(self.plat_state)
        for i, ps in enumerate(self.plat_state):
            if ps["kind"] == "fall":
                self._falling_platform(i, ps)
                continue
            if ps["kind"] in ("ad", "collapse"):
                if ps["st"] == 0 and self.alive and self.p.on_ground and self.p.ground_idx == i:
                    ps["st"], ps["tm"] = 1, 40
                elif ps["st"] == 1:
                    ps["tm"] -= 1
                    if ps["tm"] <= 0:
                        ps["st"], ps["tm"] = 2, 160
                        self.window_shards.append((self.t, ps["x"], ps["y"], ps["w"]))
                        self.events.append("glass")
                        if ps["kind"] == "ad":
                            self.events.append("ad_broken")
                elif ps["st"] == 2:
                    ps["tm"] -= 1
                    if ps["tm"] <= 0:
                        ps["st"] = 0
            gone = ps["st"] == 2 or ps.get("broken", 0) > self.t or (ps["kind"] == "assist" and self.diff["id"] != 0)
            self.oneways[i] = (-9999, -9999, 0) if gone else (ps["x"], ps["y"], ps["w"])
        self.window_shards[:] = [piece for piece in self.window_shards if self.t - piece[0] < 64]
        for j, ms in enumerate(self.movers):
            index = n + j
            if ms.get("broken", 0) > self.t:
                self.oneways[index] = (-9999, -9999, 0)
                continue
            if self.alive and self.p.on_ground and self.p.ground_idx == index:
                ms.setdefault("weight_break", self.t + 28)
            if ms.get("weight_break", self.t + 1) <= self.t:
                ms.pop("weight_break", None)
                self.shatter_window(index, 120)
                self.events.append("ad_broken")
                continue
            m = ms["m"]
            ang = 2 * math.pi * (self.t + m["phase"]) / m["period"]
            nx = round(m["x"] + m["ax"] * math.sin(ang))
            ny = round(m["y"] + m["ay"] * math.sin(ang + 1.0))
            ms["dx"], ms["dy"] = nx - ms["x"], ny - ms["y"]
            ms["x"], ms["y"] = nx, ny
            self.oneways[n + j] = (nx, ny, ms["w"])

    def _falling_platform(self, index, state):
        old_y = state["y"]
        p = state["p"]
        if state["st"] == 0 and self.alive and self.p.on_ground and self.p.ground_idx == index:
            state["st"], state["tm"] = 1, 21
        if state["st"] == 1:
            state["tm"] -= 1
            if state["tm"] <= 0:
                state["y"] += min(5.5, (1 - state["tm"]) * .3)
                if state["y"] > H + 22:
                    state["st"], state["tm"] = 2, 72
        elif state["st"] == 2:
            state["tm"] -= 1
            if state["tm"] <= 0:
                state["st"], state["y"] = 0, p.y
        state["dy"] = state["y"] - old_y
        gone = state["st"] == 2 or state.get("broken", 0) > self.t
        self.oneways[index] = (-9999, -9999, 0) if gone else (state["x"], state["y"], state["w"])

    def aim_disks(self, boss, speed, radius, kind="wave_white"):
        angle = math.atan2(self.pcy() - boss.cy, self.pcx() - boss.cx)
        for spread in (-.13, .13):
            direction = angle + spread
            self.add_bullet(boss.cx, boss.cy, math.cos(direction) * speed,
                            math.sin(direction) * speed, radius, kind=kind)
        self.events.append("disk_launch")

    def throw_windows(self, phase):
        if not self.window_volley:
            self.window_volley = self.t + 26, phase
            self.events.append("warn")

    def _update_window_volley(self):
        if not self.window_volley or not self.alive:
            return
        fire_at, phase = self.window_volley
        if self.t < fire_at:
            return
        self.window_volley = None
        if self.boss and self.boss.alive:
            self.aim_disks(self.boss, self.boss.bspeed(3.4 + .4 * phase), 12, "wave")

    def shatter_window(self, index, duration):
        window = (self.plat_state + self.movers)[index]
        if window.get("broken", 0) > self.t or window.get("st") == 2:
            return False
        window["broken"] = self.t + duration
        window["disk_damage"] = 0
        self.oneways[index] = (-9999, -9999, 0)
        self.window_shards.append((self.t, window["x"], window["y"], window["w"]))
        self.particles_burst(window["x"] + window["w"] / 2, window["y"], 10, "glitch", 3)
        self.events.append("glass")
        if self.p.ground_idx == index:
            self.p.ground_idx = None
            self.p.on_ground = False
        return True

    @property
    def arena_locked(self):
        return self.boss is not None and self.boss.alive and not getattr(self.boss, "waiting", False)

    @property
    def exit_locked(self):
        return self.arena_locked or not self.gate_open

    def _solids(self):
        s = list(self.level.blocks)
        if self.diff["id"] == 0:
            s.extend((*self.oneways[i], 27) for i, state in enumerate(self.plat_state)
                     if state["kind"] == "assist" and self.oneways[i][2] > 0)
        if self.arena_locked:
            s.append((0, -600, 18, H + 1200))
        if self.exit_locked:
            s.append((W - TILE, -600, TILE, H + 1200))
        return s

    def _update_traps(self):
        for tr in self.traps:
            if tr["st"] == 0:
                if self.alive and abs(self.pcx() - (tr["x"] + 16)) < 30 and self.p.y > tr["y"] + 32:
                    tr["st"] = 1
                    self.events.append("warn")
            elif tr["st"] == 1:
                tr["vy"] = min(11.0, tr["vy"] + 0.55)
                tr["y"] += tr["vy"]
                if tr["y"] > H + 40:
                    tr["st"] = 2

    def _update_enemies(self):
        if self.level.idx == iwbte.HOUSE and self.t % 165 == 0:
            self.enemies[:] = [e for e in self.enemies if not e.spec.get("spawned") or e.alive]
            if self.count_enemies("slime") < 2:
                self.enemies.append(Enemy(dict(type="slime", x=iwbte.SPAWNER_X, y=FLOOR_Y-34,
                                               hp=3, spawned=True), self.diff))
        for e in self.enemies:
            if not e.alive:
                continue
            if e.flash:
                e.flash -= 1
            e.t += 1
            if e.type == "walker":
                e.x += e.dir * e.spd
                if e.x < e.spec["x0"]:
                    e.x, e.dir = e.spec["x0"], 1
                elif e.x + e.w > e.spec["x1"]:
                    e.x, e.dir = e.spec["x1"] - e.w, -1
            elif e.type == "eye":
                if e.t > 300:
                    e.alive = False
                    continue
                dx, dy = self.pcx() - e.x - e.w / 2, self.pcy() - e.y - e.h / 2
                angle = math.atan2(dy, dx)
                e.x += math.cos(angle) * (1.25 + self.diff["id"] * .22)
                e.y += math.sin(angle) * (1.25 + self.diff["id"] * .22)
            elif e.type in ("slime", "hopper", "cube"):
                self._iwbte_hop(e)
            elif e.type == "flyer":
                rng = e.spec.get("rng", 40)
                amp = e.spec.get("amp", 24)
                e.x = e.bx + rng * math.sin(e.t * 0.03 * e.spd)
                e.y = e.by + amp * math.sin(e.t * 0.06 * e.spd)
            else:
                e.cool -= 1
                dx = self.pcx() - (e.x + 14)
                if e.cool <= 0 and abs(dx) < 480 and self.alive:
                    e.cool = max(30, int(e.spec.get("every", 90) / self.diff["speed"]))
                    a = math.atan2(self.pcy() - (e.y + 14), dx)
                    sp = e.spec.get("spd", 2.4) * self.diff["speed"]
                    self.add_bullet(e.x + 14, e.y + 14, math.cos(a) * sp, math.sin(a) * sp, 6)

    def _iwbte_hop(self, e):
        period, airborne, height, speed = {
            "slime": (91, 40, 35, 1.05), "hopper": (66, 42, 54, 1.45), "cube": (67, 55, 116, 3.2)
        }[e.type]
        age = e.t % period
        if age == 0 and e.type == "slime":
            e.dir = 1 if self.pcx() >= e.x + e.w / 2 else -1
        e.y = e.by - height * math.sin(math.pi * age / airborne) if age < airborne else e.by
        if age < airborne:
            low = e.spec.get("x0", 400)
            high = e.spec.get("x1", W - 25) - e.w
            e.x += speed * e.dir
            if e.x < low or e.x > high:
                e.x = max(low, min(high, e.x))
                e.dir *= -1

    def _disk_hits_spikes(self, disk):
        reach = TILE + disk.r
        for column in range(int((disk.x - reach) // TILE), int((disk.x + reach) // TILE) + 1):
            for tri in self._spikes_by_column.get(column, ()):
                if (abs(tri[0][0] - disk.x) <= reach and abs(tri[0][1] - disk.y) <= reach
                        and ph.circle_hits_tri(disk.x, disk.y, disk.r, tri)):
                    return True
        if any(ph.circle_hits_tri(disk.x, disk.y, disk.r, ph.spike_tri(x, y, direction))
               for x, y, direction in self.press_spikes()):
            return True
        return any(trap["st"] < 2 and abs(trap["x"] + 16 - disk.x) <= 16 + disk.r
                   and abs(trap["y"] + 16 - disk.y) <= 16 + disk.r
                   and ph.circle_hits_tri(disk.x, disk.y, disk.r, ph.spike_tri(trap["x"], trap["y"], "d"))
                   for trap in self.traps)

    def _break_disk(self, disk):
        self.particles_burst(disk.x, disk.y, 16, "disk", 4.4)
        if "disk_break" not in self.events:
            self.events.append("disk_break")

    def _move_disk(self, disk):
        if disk.life <= 0:
            self._break_disk(disk)
            return False
        disk.bounce = max(0, disk.bounce - 1)
        radius = disk.r
        right = W - TILE - radius if self.exit_locked else W - radius
        left = radius + (18 if self.arena_locked else 0)
        disk.x = min(right, max(left, disk.x))
        disk.y = min(H - radius, max(radius, disk.y))
        remaining = 1.0
        windows = self.plat_state + self.movers
        for _ in range(2):
            dx, dy = disk.vx * remaining, disk.vy * remaining
            best = (1.0, 0, 0, None)
            for pos, move, low, high, axis in (
                    (disk.x, dx, left, right, 0), (disk.y, dy, radius, H - radius, 1)):
                if not move:
                    continue
                limit = high if move > 0 else low
                fraction = (limit - pos) / move
                if 0 <= fraction <= best[0]:
                    normal = -1 if move > 0 else 1
                    best = (fraction, normal if axis == 0 else 0, normal if axis == 1 else 0, None)
            for index, (x, y, width) in enumerate(self.oneways):
                if width <= 0 or max(disk.x, disk.x + dx) + radius < x or min(disk.x, disk.x + dx) - radius > x + width:
                    continue
                hit = box_contact(disk.x, disk.y, dx, dy, x, y, x + width, y + TILE, radius)
                if hit and hit[0] <= best[0]:
                    best = (*hit, index)
            for x, y, width, height in self.level.blocks:
                hit = box_contact(disk.x, disk.y, dx, dy, x, y, x + width, y + height, radius)
                if hit and hit[0] < best[0]:
                    best = (*hit, None)
            fraction, nx, ny, index = best
            travel_x, travel_y = dx * fraction, dy * fraction
            samples = max(1, math.ceil(math.hypot(travel_x, travel_y) / max(1, radius / 2)))
            ox, oy = disk.x, disk.y
            for i in range(samples + 1):
                disk.x, disk.y = ox + travel_x * i / samples, oy + travel_y * i / samples
                if self._disk_hits_spikes(disk):
                    self._break_disk(disk)
                    return False
            if not (nx or ny):
                break
            if nx:
                disk.vx = -disk.vx
                if not disk.vy:
                    tilt = .22 if disk.y < H * .55 else -.22
                    speed = disk.vx
                    disk.vx, disk.vy = speed * math.cos(tilt), abs(speed) * math.sin(tilt)
            if ny:
                disk.vy = -disk.vy
            disk.x += nx * .02
            disk.y += ny * .02
            disk.bounce = 12
            self.particles_burst(disk.x, disk.y, 5, "disk", 2.4)
            if "disk_ping" not in self.events:
                self.events.append("disk_ping")
            if index is not None:
                window = windows[index]
                window["disk_damage"] = window.get("disk_damage", 0) + 10
                if window["disk_damage"] >= window["durability"]:
                    if self.shatter_window(index, 100):
                        self.events.append("window_shattered")
                else:
                    window["disk_flash"] = self.t + 10
            remaining *= 1.0 - fraction
            if remaining <= .001:
                break
        return True

    def _projectile_cover(self, x, y, dx, dy, radius):
        closest = None
        index = None
        for i, (left, top, width) in enumerate(self.oneways):
            if width <= 0 or max(x, x + dx) + radius < left or min(x, x + dx) - radius > left + width:
                continue
            if top - radius > max(y, y + dy) or top + TILE + radius < min(y, y + dy):
                continue
            hit = box_contact(x, y, dx, dy, left, top, left + width, top + TILE, radius)
            if hit is not None and (closest is None or hit[0] < closest):
                closest, index = hit[0], i
        for left, top, width, height in self._solids():
            hit = box_contact(x, y, dx, dy, left, top, left + width, top + height, radius)
            if hit is not None and (closest is None or hit[0] < closest):
                closest, index = hit[0], None
        return closest, index

    def _update_ebullets(self):
        keep = []
        for b in self.ebullets:
            b.vy += b.g
            b.life -= 1
            if b.kind in DISK_KINDS:
                if not self._move_disk(b):
                    continue
            else:
                if b.kind in BLOCKED_PROJECTILES:
                    impact, index = self._projectile_cover(b.x, b.y, b.vx, b.vy, b.r)
                    if impact is not None:
                        px, py = b.x + impact * b.vx, b.y + impact * b.vy
                        self.particles_burst(px, py, 3, "disk", 1.7)
                        if index is not None:
                            window = (self.plat_state + self.movers)[index]
                            if window.get("kind") not in ("start", "exit", "assist", "shelter"):
                                window["disk_damage"] = window.get("disk_damage", 0) + 5
                                window["disk_flash"] = self.t + 8
                                if window["disk_damage"] >= window["durability"] and self.shatter_window(index, 100):
                                    self.events.append("window_shattered")
                        continue
                b.x += b.vx
                b.y += b.vy
            if b.kind == "infection_ball":
                if b.x < b.r or b.x > W - 40 - b.r:
                    b.x = max(b.r, min(W - 40 - b.r, b.x))
                    b.vx = -b.vx
                if b.y > FLOOR_Y - b.r:
                    b.y = FLOOR_Y - b.r
                    b.vy = -max(4.7, abs(b.vy) * .89)
                b.life = min(b.life, 220)
            if b.life <= 0 or b.x < -80 or b.x > W + 80 or b.y < -80 or b.y > H + 80:
                continue
            if self.alive and ph.cat_hits_circle(self.p, b.x, b.y, b.r):
                self.kill("bullet")
            keep.append(b)
        self.ebullets = keep

    def _update_lasers(self):
        keep = []
        for l in self.lasers:
            if l["tel"] > 0:
                l["tel"] -= 1
            else:
                l["act"] -= 1
                if l["act"] == 12:
                    self.events.append("laser")
                if self.alive and ph.rect_overlap(*ph.cat_hurtbox(self.p),
                                                  l["x"], l["y"], l["w"], l["h"]):
                    self.kill("laser")
            if l["act"] > 0:
                keep.append(l)
        self.lasers = keep

    def _update_player(self, inp):
        p = self.p
        shot_origin = (p.x, p.y)
        if p.on_ground and p.ground_idx is not None:
            if 0 <= p.ground_idx < len(self.plat_state):
                p.y += self.plat_state[p.ground_idx].get("dy", 0)
        # едем вместе с движущейся платформой
            j = p.ground_idx - len(self.plat_state)
            if 0 <= j < len(self.movers):
                p.x += self.movers[j]["dx"]
                p.y += self.movers[j]["dy"]
        platform = p.ground_idx
        if p.on_ground and platform is not None and platform < len(self.plat_state):
            ledge = self.plat_state[platform]
            self.fall_sequence = ledge if ledge["kind"] == "fall" and ledge["y"] > ledge["p"].y else None
        if inp.jump_p:
            self.fall_sequence = None
        jump_p = inp.jump_p
        if jump_p and self.level.idx == ENTK_LEVEL and self.boss and any(
                ph.cat_hits_circle(p, x, y, 14) for x, y, _ in self.boss.black_orbs):
            self.kill("black_orb")
            return
        if jump_p:
            for o in self.orbs:
                if o["cd"] <= 0 and ph.circle_rect(o["x"], o["y"], 14, p.x, p.y, PW, PH):
                    p.vy = ph.BOOST_V if o["kind"] in ("boost", "spring") else ph.DJUMP_V
                    o["cd"] = 110
                    p.air_jumps = 1
                    p.on_ground = False
                    p.coyote = 0
                    p.jump_buf = 0
                    jump_p = 0
                    self.events.append("boost")
                    self.particles_burst(self.pcx(), self.pcy(), 8, "glitch", 2.6)
                    break
        jump_scale = (math.sqrt(1.2) if self.player_skin == NIKO_SKIN else 1.0)
        if jump_p and p.on_ground and p.ground_idx is not None and p.ground_idx < len(self.plat_state):
            if self.plat_state[p.ground_idx]["kind"] == "relay":
                jump_scale *= 1.24
        if self.speedy_run:
            jump_scale *= math.sqrt(3)
        ev = step_body(p, inp.left, inp.right, jump_p, inp.jump_r, self._solids(), self.oneways,
                       jump_scale, 3 if self.speedy_run else 1)
        for e in ev:
            if e == "djump":
                self.stats["djumps"] += 1
            self.events.append(e)
        self.cool = max(0, self.cool - 1)
        # A complete key tap can arrive between two physics updates.
        want = (inp.shoot or inp.shoot_p) if self.autofire else inp.shoot_p
        limit = 8 if self.player_skin == BOSHY_SKIN else (5, 5, 4, 3)[self.diff["id"]] + self.gear_bonus
        if not self.carrying_core and want and self.cool <= 0 and len(self.pbullets) < limit:
            self.cool = 6
            bx = p.x + (PW if p.facing > 0 else -6)
            self.pbullets.append([bx, p.y + 8, 8.0 * p.facing, *shot_origin])
            self.stats["shots"] += 1
            self.events.append("shoot")
        for o in self.orbs:
            if o["cd"] > 0:
                o["cd"] -= 1
        if self.key and ph.circle_rect(self.key["x"], self.key["y"], 14, p.x, p.y, PW, PH):
            self._take_key()
        if self.cat and not self.cat["found"] and ph.circle_rect(self.cat["x"], self.cat["y"], 14, p.x, p.y, PW, PH):
            self._find_cat()
        if self.diff["auto_save"]:
            for s in self.saves:
                if not s["active"] and ph.rect_overlap(p.x, p.y, PW, PH, s["x"], s["y"], TILE, TILE):
                    self._activate_save(s)
        self._check_hazards()
        if self.alive and self.level.floor != "solid" and p.y > H + 30:
            ledge = self.fall_sequence
            if ledge and ledge["y"] >= H and ledge["x"] - PW <= p.x < ledge["x"] + ledge["w"]:
                self.events.append("strange_fall")
            self.kill("pit")
        if self.alive and p.y > H + 400:
            self.kill("fall")
        if self.alive and p.x > W + 2 and not self.exit_locked:
            self.done = True
            self.events.append("level_done")

    def _check_hazards(self):
        if not self.alive:
            return
        p = self.p
        rx, ry, rw, rh = ph.cat_hurtbox(p)
        if self.level.lesson == "popup" and self.lesson_ticks == 0:
            x, y = self.level.lesson_trap
            if ph.rect_hits_tri(rx, ry, rw, rh, ph.spike_tri(x, y, "u")):
                self.kill("popup")
                return
        for tri in (*self.spike_tris, *(ph.spike_tri(*s) for s in self.press_spikes())):
            if (min(v[0] for v in tri) > rx + rw or max(v[0] for v in tri) < rx
                    or min(v[1] for v in tri) > ry + rh or max(v[1] for v in tri) < ry):
                continue
            if ph.rect_hits_tri(rx, ry, rw, rh, tri):
                if (self.level.idx == 5 and not self.arena_locked and not self.entk_closed and p.vy >= 0
                        and tri == ph.spike_tri(0, FLOOR_Y - TILE, "u")):
                    self.done = True
                    self.events.append("entk_portal")
                else:
                    self.kill("spike")
                return
        for tr in self.traps:
            if tr["st"] < 2 and ph.rect_hits_tri(rx, ry, rw, rh, ph.spike_tri(tr["x"], tr["y"], "d")):
                self.kill("trap")
                return
        for e in self.enemies:
            if e.alive and ph.rect_overlap(rx, ry, rw, rh, e.x + 2, e.y + 2, e.w - 4, e.h - 4):
                self.kill("enemy")
                return
        if self.boss and self.boss.alive and self.boss.intro == 0 and not getattr(self.boss, "shift", 0):
            if any(ph.rect_overlap(rx, ry, rw, rh, *box) for box in self.boss.hurtboxes()):
                self.kill("boss")

    def _update_pbullets(self):
        keep = []
        bullet_w, bullet_h = (10, 8) if self.player_skin == NIKO_SKIN else (6, 4)
        for b in self.pbullets:
            impact, _ = self._projectile_cover(b[0] + bullet_w / 2, b[1] + bullet_h / 2, b[2], 0, bullet_h / 2)
            if impact is not None:
                self.particles_burst(b[0] + impact * b[2], b[1], 3, "disk", 1.7)
                continue
            b[0] += b[2]
            x, y = b[0], b[1]
            if x < -10 or x > W + 10:
                continue
            hit = False
            if self.exit_locked and x + 6 >= W - TILE:
                continue
            for e in self.enemies:
                if e.alive and ph.rect_overlap(x, y, bullet_w, bullet_h, e.x, e.y, e.w, e.h):
                    e.hp -= self.player_damage
                    e.flash = 4
                    hit = True
                    if e.hp <= 0:
                        e.alive = False
                        self.events.append("enemy_dead")
                        if iwbte.contains(self.level.idx):
                            self.drop_pancakes(e.x + e.w / 2, e.spec.get("rank", "regular"))
                        self.particles_burst(e.x + e.w / 2, e.y + e.h / 2, 18, "e")
                    else:
                        self.events.append("hit")
                    break
            if not hit and self.boss and self.boss.alive:
                if any(ph.rect_overlap(x, y, bullet_w, bullet_h, *box) for box in self.boss.hurtboxes()):
                    hit = True
                    if self.boss.intro <= 0 or self.level.idx == iwbte.LAST:
                        previous_hp = self.boss.hp
                        dead = self.boss.hit(self.player_damage)
                        if self.boss.hp != previous_hp:
                            self.events.append("boss_hit")
                        if dead:
                            self._boss_dead()
            if not hit:
                for s in self.saves:
                    if ph.rect_overlap(x, y, bullet_w, bullet_h, s["x"], s["y"], TILE, TILE):
                        self._activate_save(s, b[3:5])
                        hit = True
                        break
            if not hit and self.cat and not self.cat["found"] and \
                    ph.circle_rect(self.cat["x"], self.cat["y"], 14, x, y, bullet_w, bullet_h):
                self._find_cat()
                hit = True
            if not hit:
                keep.append(b)
        self.pbullets = keep

    def drop_pancakes(self, x, rank):
        ledge = min(self.level.plats,
                    key=lambda p: abs(x - min(max(x, p.x + 14), p.right - 14)))
        x = min(max(x, ledge.x + 14), ledge.right - 14)
        self.pancake_drops.append((x, ledge.y - 15, iwbte.PANCAKES[rank]))

    def _boss_dead(self):
        b = self.boss
        b.vy = -2
        if self.level.idx == iwbte.LAST:
            self.drop_pancakes(b.cx, "boss")
        self.window_volley = None
        self.events.append("boss_dead")
        self.ebullets = []
        self.lasers = []
        for window in self.plat_state + self.movers:
            window.pop("broken", None)
        for e in self.enemies:
            e.alive = False
        if not self.key and not self.key_taken:
            if b.n == 21:
                self.key = dict(x=W - 175, y=FLOOR_Y - 18, vy=0.0, fall=False)
            else:
                ledge = self.level.plats[1] if b.n != 18 and len(self.level.plats) > 1 else self.level.plats[0]
                self.key = dict(x=ledge.x + ledge.w // 2, y=ledge.y - TILE, vy=0.0, fall=False)

    def _update_key(self):
        k = self.key
        if k and k.get("fall"):
            k["vy"] = min(6.0, k["vy"] + 0.25)
            k["y"] += k["vy"]
            if k["y"] >= FLOOR_Y - 22:
                k["y"] = FLOOR_Y - 22
                k["fall"] = False

    def _take_key(self):
        self.key = None
        self.key_taken = True
        self.gate_open = True
        self.events.append("key")
        self.events.append("gate")

    def _find_cat(self):
        self.cat["found"] = True
        self.events.append("cat")
        self.particles_burst(self.cat["x"], self.cat["y"], 24, "c", 3.0)

    def _activate_save(self, s, origin=None):
        for o in self.saves:
            o["active"] = False
        s["active"] = True
        s["flash"] = 20
        # Save the player's position when the shot was fired.
        x, y = origin or (self.p.x, self.p.y)
        self.save = dict(x=x, y=y, key=bool(self.key_taken), shot_origin=origin is not None)
        self.particles_burst(s["x"] + 16, s["y"] + 16, 20, "c", 3.6)
        self.events.append("save")

    def _update_particles(self):
        keep = []
        for q in self.particles:
            q[0] += q[2]
            q[1] += q[3]
            q[3] += 0.18
            q[4] -= 1
            if q[4] > 0 and q[1] < H + 40:
                keep.append(q)
        self.particles = keep
        for s in self.saves:
            if s["flash"]:
                s["flash"] -= 1

    def pop_events(self):
        ev, self.events = self.events, []
        return ev
