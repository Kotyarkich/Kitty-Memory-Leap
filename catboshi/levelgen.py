# -*- coding: utf-8 -*-
"""Процедурные уровни. Каждый из 60 экранов строится детерминированно.

Проходимость гарантируется таблицей reach_data (построена настоящей физикой):
каждый переход цепочки платформ выбирается из проверенных (зазор, перепад),
а «запас прочности» перехода падает по геометрической прогрессии вместе с уровнем.
"""
import math
from functools import lru_cache
from .config import NIKO_ROOM, ENTK_LEVEL, TERRARIA_LEVEL, RIFT_ROOMS, EXTENDED_ROUTE, MANIR_LEVEL, CACHE_OFFSET, ARENA_ROOMS, EPILOGUE_ROOM, before_arena
from .precision import precision_room
from .hidden_routes import tighten_route
import random

from .config import (W, H, TILE, COLS, FLOOR_Y, LEVELS, SECRET_LEVEL, prog, is_boss,
                     boss_number, has_cat, get_diff)
from .level import Level, Plat
from .physics import PH
from .reach_data import REACH

# Every route is now a precision route. Easy supplies rescue ledges, not softer geometry.
F_MAX, F_MIN = 0.18, 0.008
GATE_COL = COLS - 1          # 31
EXIT_X = 27                  # колонки 27..30


def _target(idx, comfort):
    t = (idx - 1) / float(LEVELS - 1)
    return min(0.9, F_MAX * (F_MIN / F_MAX) ** t * comfort)


def _widths(idx):
    t = (idx - 1) / float(LEVELS - 1)
    if t < 0.3:
        return [2, 3, 3]
    if t < 0.7:
        return [3, 3, 3, 4]
    return [3, 3, 3]


def _choose_transition(rng, cur_row, cur_right, target, row_min, row_max, want_x=None):
    """Выбирает (g, dy, row) из REACH ближе всего к целевому «запасу прочности»."""
    best = None
    lo = max(0.006, target * 0.12)
    for (g, dy), fr in REACH.items():
        if fr < lo:
            continue
        row = cur_row - dy
        if row < row_min or row > row_max:
            continue
        if want_x is not None and cur_right + g != want_x:
            continue
        score = abs(math.log(fr / target)) + rng.random() * 0.8 + 0.04 * abs(row - 11)
        if best is None or score < best[0]:
            best = (score, g, dy, row)
    return best


def _build_chain(rng, idx, diff):
    target = _target(idx, diff["comfort"])
    widths = _widths(idx)
    start_row = rng.randint(10, 14)
    chain = [Plat(1 * TILE, start_row * TILE, 4 * TILE, "start")]
    steps = []
    cur = chain[0]
    for _ in range(14):
        cur_right = cur.right // TILE
        gx = EXIT_X - cur_right
        want_exit = cur_right >= 20 or (cur_right >= 14 and rng.random() < 0.35)
        if want_exit and 0 <= gx <= 10:
            c = _choose_transition(rng, cur.row, cur_right, target, 6, 15, want_x=EXIT_X)
            if c:
                _, g, dy, row = c
                ex = Plat(EXIT_X * TILE, row * TILE, 4 * TILE, "exit")
                chain.append(ex)
                steps.append((cur, ex, g, dy))
                return chain, steps
        w = rng.choice(widths)
        c = None
        for _try in range(6):
            c = _choose_transition(rng, cur.row, cur_right, target, 5, 15)
            if c and c[1] + cur_right + w <= EXIT_X:
                break
            c = None
            w = max(2, w - 1)
        if not c:
            return None, None
        _, g, dy, row = c
        nx = Plat((cur_right + g) * TILE, row * TILE, w * TILE, "win", rng.randint(0, 99))
        chain.append(nx)
        steps.append((cur, nx, g, dy))
        cur = nx
    return None, None


def _gen_normal(idx, diff, continuation=False):
    for attempt in range(40):
        rng = random.Random(idx * 7919 + int(continuation) * 52901 + diff["id"] * 104729 + attempt * 31337 + 17)
        chain, steps = _build_chain(rng, idx, diff)
        if chain and len(chain) >= 4:
            break
    else:
        raise RuntimeError("level %d: chain failed" % idx)
    L = Level(idx + EXTENDED_ROUTE if continuation else idx)
    p = prog(idx)
    t = (idx - 1) / float(LEVELS - 1)
    hz, en = diff["hazard"], diff["enemy"]
    n = len(chain)
    L.chain, L.steps = chain, steps
    L.plats = list(chain)
    # EZ has visible recovery ledges. They are intentionally absent elsewhere:
    # the same route stays a precision challenge on Normal and above.
    if diff.get("assists"):
        for a, b, gap, dy in steps:
            if gap >= 2:
                ax = a.right + (gap * TILE) // 2 - TILE
                ay = (a.y + b.y) // 2 + 30
                L.plats.append(Plat(ax, ay, 2 * TILE, "assist", rng.randint(0, 99)))
    # ---- пол
    if idx <= 3:
        L.floor = "solid"
    else:
        psolid = max(0.0, 0.5 - t * 0.6)
        r = rng.random()
        L.floor = "solid" if r < psolid else ("spikes" if rng.random() < 0.55 else "pit")
    L.floor = "pit" if idx % 2 else "spikes"
    L.blocks.append((-64, -600, 64, H + 1200))          # левая стена
    if L.floor == "solid":
        L.blocks.append((0, FLOOR_Y, W, TILE))
    elif L.floor == "spikes":
        for c in range(COLS):
            L.spikes.append((c * TILE, FLOOR_Y, "u"))
    s0 = chain[0]
    L.start = (s0.x + s0.w // 2 - 6, s0.y - PH)
    if idx >= 8 and (idx + int(continuation)) % 4 == 0:
        candidates = [(a, b) for a, b, _, _ in steps if b.x - a.right >= 64
                      and max(a.y, b.y) <= FLOOR_Y - 70]
        if candidates:
            a, b = rng.choice(candidates)
            L.plats.append(Plat((a.right + b.x) // 2 - 24, max(a.y, b.y) + 35, 48, "relay"))
    # ---- ключик и сейвы
    occupied = {i: set() for i in range(n)}
    kp = max(1, min(n - 2, int(round(0.55 * (n - 1)))))
    kp_tile = chain[kp].w // TILE // 2
    occupied[kp].add(kp_tile)
    L.key = (chain[kp].x + kp_tile * TILE + TILE // 2, chain[kp].y - TILE)
    if not continuation and (diff["id"] >= 2 or (idx > 1 and is_boss(idx - 1))):
        L.saves.append((s0.x + 6, s0.y - TILE))
    nsave = diff["saves"]
    used = set()
    for k in range(nsave):
        si = int(round((k + 1) * (n - 1) / float(nsave + 1)))
        si = max(0, min(n - 1, si))
        while (si in used or chain[si].kind == "exit") and si > 0:
            si -= 1
        if si in used:
            continue
        used.add(si)
        pl = chain[si]
        tiles = pl.w // TILE
        off = tiles - 1 if si == kp and kp_tile < tiles - 1 else (0 if si == kp else tiles // 2)
        if si == kp and off == kp_tile:
            off = 0
        occupied[si].add(off)
        L.saves.append((pl.x + off * TILE, pl.y - TILE))
    # ---- реклама (крошащиеся платформы)
    p_ad = min(0.5, 0.22 + idx / 180.0)
    for i, pl in enumerate(chain):
        if pl.kind == "win" and i != kp and i not in used and pl.w <= 4 * TILE and rng.random() < p_ad:
            pl.kind = "ad"
    # ---- шипы на платформах
    if idx >= 1:
        cap = 2 if idx < 20 else 3
        n_sp = max(3, int(round(0.32 * p * hz * n)) + (1 if idx >= 3 else 0))
        cand = list(range(1, n - 1))
        rng.shuffle(cand)
        for i in cand[:max(0, n_sp)]:
            pl = chain[i]
            tiles = pl.w // TILE
            offs = [o for o in range(1, tiles - 1) if o not in occupied[i]]
            rng.shuffle(offs)
            k = min(len(offs), cap, tiles - 2)
            for o in offs[:k]:
                L.spikes.append((pl.x + o * TILE, pl.y - TILE, "u"))
                occupied[i].add(o)
    # ---- шипы на полу (только если пол сплошной)
    if L.floor == "solid" and idx >= 1:
        clusters = max(3, int(round(2.8 * p ** 0.8 * hz)))
        col = 7
        maxw = 2 if idx < 15 else 3
        for _ in range(clusters):
            col += rng.randint(3, 5)
            wcl = rng.randint(1, maxw)
            if col + wcl >= GATE_COL - 1:
                break
            for c in range(col, col + wcl):
                L.spikes.append((c * TILE, FLOOR_Y - TILE, "u"))
            col += wcl
    # ---- падающие шипы
    if idx >= 1:
        n_tr = min(6, max(2, int(round(0.65 * p * hz))))
        cand = [i for i in range(1, n - 1) if chain[i].w >= 4 * TILE and chain[i].row >= 6]
        rng.shuffle(cand)
        for i in cand[:n_tr]:
            pl = chain[i]
            offs = [o for o in range(1, pl.w // TILE - 1)]
            if offs:
                o = rng.choice(offs)
                L.traps.append((pl.x + o * TILE, max(0, (pl.row - 5) * TILE)))
    # ---- движущиеся «рекламные» платформы в больших зазорах (необязательные, помогают)
    for (a, b, g, dy) in steps:
        if g >= 5 and rng.random() < max(0.2, 0.6 - t * 0.4):
            mx = a.right + (g * TILE) // 2 - 48
            my = (a.y + b.y) // 2
            L.movers.append(dict(x=mx, y=my, w=3 * TILE, ax=0 if rng.random() < 0.6 else 40,
                                 ay=48, period=140 + rng.randint(0, 60), phase=rng.randint(0, 100),
                                 title=rng.randint(0, 99)))
    # ---- орбы-освежители прыжка в больших зазорах
    for (a, b, g, dy) in steps:
        if g >= 5 and rng.random() < min(0.9, 0.5 * diff["orbs"]):
            L.orbs.append((a.right + (g * TILE) // 2, (a.y + b.y) // 2 - 48, "jump"))
    # ---- враги-боты
    n_w = max(1, int(round(0.38 * p * en * 0.8))) if idx >= 1 else 0
    cand = [i for i in range(1, n - 1) if chain[i].w >= 5 * TILE and i != kp and i not in used]
    rng.shuffle(cand)
    walker_plats = set()
    for i in cand[:min(4, n_w)]:
        pl = chain[i]
        walker_plats.add(i)
        L.enemies.append(dict(type="hopper" if idx >= 14 and idx % 4 == 2 else "walker", x=pl.x + TILE, y=pl.y - (28 if idx >= 14 and idx % 4 == 2 else 26), x0=pl.x + 4, x1=pl.right - 4,
                              hp=1 + int(t * 2.2), spd=0.7 + 0.5 * t))
    if idx >= 4:
        n_f = min(5, max(1, int(round(0.30 * p * en))))
        gaps = [(a, b, g) for (a, b, g, dy) in steps if g >= 3]
        rng.shuffle(gaps)
        for (a, b, g) in gaps[:n_f]:
            L.enemies.append(dict(type="flyer", x=a.right + (g * TILE) // 2, y=(a.y + b.y) // 2 - 40,
                                  amp=28, rng=40, hp=1, spd=0.9))
    if idx >= 6:
        n_t = min(4, max(1, int(round(0.25 * p * en))))
        cand = [i for i in range(1, n - 1) if chain[i].w >= 5 * TILE and i != kp and i not in used
                and i not in walker_plats]
        rng.shuffle(cand)
        for i in cand[:n_t]:
            pl = chain[i]
            L.enemies.append(dict(type="turret", x=pl.right - TILE - 4, y=pl.y - 28, hp=3,
                                  every=max(40, int(120 - 9 * p)), spd=2.4))
    # ---- кот-пасхалка: парит высоко над платформой цепочки; достать можно только прыжком
    #      от синей точки (супер-прыжок). Платформы у кота нет — чтобы не «затенять» посадку.
    if continuation:
        ledge = chain[-2]
        if idx % 3 == 0:
            L.gas = (ledge.x + ledge.w // 2 - 24, ledge.y - 45)
        elif idx % 3 == 1:
            candidate = chain[1]
            if candidate is not chain[kp] and 1 not in used:
                candidate.kind = "collapse"
        else:
            target = chain[-1]
            L.orbs.append(((ledge.right + target.x) // 2, min(ledge.y, target.y) - 46, "spring"))
    if not continuation and has_cat(idx):
        order = list(range(1, n))
        rng.shuffle(order)
        placed = False
        for i in order:
            a = chain[i]
            if a.row < 6 or a.kind == "exit":
                continue
            cx = a.x + a.w // 2
            L.orbs.append((cx, a.y - 70, "boost"))
            L.cat = (cx, a.y - 5 * TILE)
            placed = True
            break
        if not placed:
            L.cat = (chain[0].right - 20, chain[0].y - 14)
    if idx < 58 and idx % 3 != 0:
        for i, pl in enumerate(chain[1:-1:2]):
            L.decor_cats.append((pl.x + 17, pl.y - 3, (idx + i) % 6))
    return L


def _gen_boss(idx, diff):
    L = Level(idx)
    L.boss = boss_number(idx)
    L.floor = "solid"
    L.blocks.append((-64, -600, 64, H + 1200))
    L.blocks.append((0, FLOOR_Y, W, TILE))
    n = L.boss
    layouts = (
        ((8, 14, 3), (14, 12, 4), (22, 14, 4), (26, 10, 4), (8, 8, 3)),
        ((8, 15, 5), (18, 15, 4), (25, 14, 5), (15, 11, 3)),
        ((10, 13, 3), (16, 11, 3), (22, 9, 3), (27, 13, 4), (3, 10, 4)),
        ((8, 14, 4), (14, 11, 4), (20, 11, 4), (26, 14, 4), (14, 7, 4)),
        ((7, 14, 4), (13, 12, 3), (19, 14, 3), (25, 12, 5), (9, 9, 4)),
        ((8, 15, 3), (13, 13, 3), (18, 11, 3), (25, 12, 4), (27, 15, 3)),
        ((7, 14, 3), (11, 11, 3), (17, 15, 5), (25, 13, 2), (28, 10, 3)),
        ((8, 15, 4), (14, 12, 3), (18, 8, 4), (23, 12, 3), (27, 15, 4)),
        ((7, 13, 4), (14, 15, 3), (19, 14, 2), (22, 12, 3), (27, 10, 4)),
        ((8, 12, 3), (13, 14, 4), (19, 15, 2), (23, 13, 5), (12, 8, 4)),
        ((7, 15, 5), (14, 11, 2), (18, 13, 4), (25, 15, 3), (28, 12, 3)),
        ((8, 13, 3), (13, 12, 3), (19, 10, 4), (25, 14, 4), (9, 8, 3)),
        ((7, 15, 3), (11, 13, 3), (17, 12, 2), (21, 14, 4), (27, 13, 3)),
        ((8, 14, 5), (15, 12, 2), (19, 13, 2), (23, 11, 3), (27, 15, 4)),
        ((8, 12, 2), (11, 15, 4), (17, 13, 3), (22, 10, 3), (27, 13, 4)),
        ((7, 15, 3), (12, 12, 4), (18, 14, 3), (23, 13, 3), (27, 11, 4)),
    )
    layout = layouts[(n - 1) % len(layouts)]
    for i, (c, row, width) in enumerate(((1, 14, 5), *layout)):
        shift = ((n // 5 + i) % 3 - 1) if i > 1 else 0
        kind = "fall" if i >= 2 and (i + n) % 3 == 0 else "win"
        L.plats.append(Plat(c * TILE, (row + shift) * TILE, width * TILE, kind, (idx + c) % 100))
    # A continuous lower refuge gives every arena a second route.
    L.spikes[:] = [(col * TILE, FLOOR_Y - TILE, "u") for col in (0, 31)]
    if n == 1:
        L.spikes.extend((col * TILE, FLOOR_Y - TILE, "u") for col in (4, 8, 23, 27))
    L.chain = [L.plats[0]]
    L.start = (TILE * 2, 14 * TILE - PH)
    L.orbs.append((16 * TILE, 12 * TILE, "jump"))
    if diff["orbs"] > 1.0:
        L.orbs.append((7 * TILE, 8 * TILE, "jump"))
    if n == 16:
        L.plats.append(Plat(17 * TILE, 9 * TILE, 2 * TILE, "fall", 48))
        L.movers.append(dict(x=220, y=324, w=72, ax=58, ay=41, period=171, phase=48, title=8))
    if n >= 3:
        horizontal = n % 2 == 0
        L.movers.append(dict(x=432 if horizontal else 630, y=368 if horizontal else 338, w=64,
                             ax=95 if horizontal else 0, ay=14 if horizontal else 71,
                             period=148 + n * 4, phase=n * 11, title=0))
    if n > 1:
        layout_style = (n - 1) % 5
        if layout_style == 1:          # low refuge, high firing angle
            L.plats.append(Plat(362, 367, 58, "shelter"))
        elif layout_style == 2:        # a lift links the staircase to a long upper balcony
            L.movers.append(dict(x=220, y=346, w=60, ax=14, ay=68, period=171, phase=21, title=0))
        elif layout_style == 3:        # alternating bridge across the middle
            L.movers.append(dict(x=530, y=306, w=54, ax=99, ay=0, period=158, phase=64, title=0))
        elif layout_style == 4:        # two short, high firing ledges
            L.plats.extend((Plat(347, 331, 50, "shelter"), Plat(568, 300, 58, "shelter")))
        else:                          # side escape above the lanes
            L.plats.append(Plat(763, 357, 66, "shelter"))
    if has_cat(idx):
        ledge = L.plats[-1]
        L.cat = (ledge.x + ledge.w / 2, ledge.y - 30)
    if idx == 5:
        L.lesson = "falling_window"
        L.lesson_preview = (110, 190)
        L.lesson_trap = (L.plats[3].x, L.plats[3].y - 145)
    L.key = None                           # ключик выпадает из босса
    return L


def _gen_secret():
    L = Level(SECRET_LEVEL)
    L.secret = True
    L.gate = False
    L.floor = "solid"
    L.theme = 6
    L.blocks.append((-64, -600, 64, H + 1200))
    L.blocks.append((0, FLOOR_Y, W, TILE))
    for i, (c, r, w) in enumerate([(3, 14, 4), (8, 12, 4), (13, 10, 4), (18, 12, 4), (23, 14, 4), (12, 6, 8)]):
        L.plats.append(Plat(c * TILE, r * TILE, w * TILE, "win", i))
    L.chain = [L.plats[0]]
    L.start = (TILE * 4, 14 * TILE - PH)
    L.spikes.extend((col * TILE, FLOOR_Y - TILE, "u") for col in range(COLS))
    L.saves.append((TILE * 5, 14 * TILE - TILE))
    rng = random.Random(777)
    for pl in L.plats:
        for k in range(pl.w // TILE):
            if rng.random() < 0.7:
                L.decor_cats.append((pl.x + k * TILE + 16, pl.y - 14, rng.randint(0, 5)))
    for c in range(10):
        L.decor_cats.append((rng.randint(2, 29) * TILE + 16, FLOOR_Y - 14, rng.randint(0, 5)))
    return L


def _rift_room(idx, diff):
    if idx == MANIR_LEVEL:
        room = Level(idx)
        room.boss = 21
        room.blocks.extend(((-64, -600, 64, H + 800), (0, FLOOR_Y, W, TILE)))
        room.plats.extend(Plat(x, y, width) for x, y, width in
                          ((164, 457, 112), (432, 391, 122), (700, 457, 112)))
        room.start = (67, FLOOR_Y - PH)
        return room
    if idx == TERRARIA_LEVEL:
        room = _gen_boss(10, diff)
        room.idx, room.boss, room.theme = idx, 18, 5
        room.saves.clear()
        room.plats = [Plat(c * TILE, row * TILE, width * TILE, "win", title)
                      for title, (c, row, width) in enumerate(((1, 13, 5), (9, 11, 4), (15, 14, 3),
                                                                (20, 10, 4), (25, 13, 5), (12, 7, 5)))]
        room.chain = room.plats[:1]
        room.start = (64, 13 * TILE - PH)
        room.orbs[:] = [(552, 372, "jump"), (780, 312, "jump")]
        return room
    room = Level(idx)
    room.floor = "pit"
    room.theme = 6
    room.gate = False
    offset = (idx + idx // 3) % 3
    for column, row, width in ((1, 14, 3), (7, 13 - offset, 3), (13, 14, 3),
                               (19, 11 + offset, 3), (25, 14 - offset, 3), (30, 14, 2)):
        room.plats.append(Plat(column * TILE, row * TILE, width * TILE))
    room.start = (64, 14 * TILE - PH)
    if diff["id"] == 0:
        room.saves.append((90, 13 * TILE))
    return room


def _cache_room(idx, diff):
    room = Level(idx)
    room.secret = True
    room.theme = (idx - CACHE_OFFSET) % 7
    room.floor = "pit"
    room.gate = False
    room.blocks.append((-64, -600, 64, 1500))
    rows = (14, 12, 14, 11, 13, 14) if idx % 2 else (13, 15, 12, 14, 11, 13)
    for i, (x, row, width) in enumerate(zip((30, 190, 330, 474, 640, 818), rows, (96, 54, 50, 66, 64, 206))):
        kind = "start" if i == 0 else "exit" if i == 5 else "fall" if i in (2, 4) else "win"
        room.plats.append(Plat(x, row*TILE, width, kind, i))
    room.start = (64, rows[0]*TILE-PH)
    room.cat = (923, rows[-1]*TILE-20)
    room.spikes.extend((c*TILE, FLOOR_Y, "u") for c in range(COLS))
    return room


@lru_cache(maxsize=8)
def gen_level(idx, diff_id=1):
    level = _generate_room(idx, diff_id)
    if idx in ARENA_ROOMS:
        level.saves.clear()
    elif diff_id == 0:
        place_assists(level)
    if idx not in ARENA_ROOMS and any(before_arena(arena) == idx for arena in ARENA_ROOMS):
        entry = idx in (RIFT_ROOMS[MANIR_LEVEL][0], RIFT_ROOMS[TERRARIA_LEVEL][0])
        ledge = level.chain[0 if entry else -1]
        x = min(ledge.right - TILE, level.start[0] + 30) if entry else min(W - 2 * TILE, ledge.x + 14)
        point = (x, ledge.y - TILE)
        if point not in level.saves:
            level.saves.append(point)
    return level


def place_assists(level):
    """Place at most two catch shelves under the most demanding jumps."""
    level.plats[:] = [p for p in level.plats if p.kind != "assist"]
    candidates = []
    for left, right, _, rise in level.steps:
        gap = right.x - left.right
        if gap < 50 and rise < 2:
            continue
        x = (left.right + right.x) // 2
        y = max(left.y, right.y) + 32
        if y >= FLOOR_Y - 36:
            continue
        if any(abs(sx+16-x) < 70 and abs(sy-y) < 55 for sx, sy, _ in level.spikes):
            continue
        if any(abs(p.y-y) < 35 and p.x - 31 < x < p.right + 31 for p in level.plats):
            continue
        candidates.append((gap + max(0, rise) * 24, x, y))
    for _, x, y in sorted(candidates, reverse=True)[:2]:
        level.plats.append(Plat(x - 26, y, 52, "assist"))


def _generate_room(idx, diff_id):
    from . import iwbte

    if iwbte.contains(idx):
        return iwbte.make_room(idx)
    if idx == EPILOGUE_ROOM:
        room = Level(idx)
        room.secret = True
        room.gate = False
        room.blocks.extend(((-64, -600, 64, H + 1200), (0, FLOOR_Y, W, TILE)))
        room.start = (64, FLOOR_Y - PH)
        room.saves.append((150, FLOOR_Y - TILE))
        return room
    diff = get_diff(diff_id)
    if CACHE_OFFSET < idx <= CACHE_OFFSET + LEVELS:
        return _cache_room(idx, diff)
    if idx == SECRET_LEVEL:
        return _gen_secret()
    if idx == ENTK_LEVEL:
        level = _gen_boss(10, diff)
        level.idx, level.boss, level.theme = idx, 17, 6
        level.saves.clear()
        return level
    if idx in (MANIR_LEVEL, TERRARIA_LEVEL, NIKO_ROOM):
        level = Level(idx)
        level.secret = True
        level.gate = False
        level.blocks.append((0, FLOOR_Y, W, TILE))
        level.plats.append(Plat(30, FLOOR_Y, W - 30))
        level.start = (64, FLOOR_Y - PH)
        return level
    if idx in RIFT_ROOMS:
        return _rift_room(idx, diff)
    section = idx - EXTENDED_ROUTE if idx > EXTENDED_ROUTE else idx
    if 1 <= section <= 4:
        return tighten_route(precision_room(section, idx > EXTENDED_ROUTE, diff, idx), diff)
    if idx > EXTENDED_ROUTE:
        return tighten_route(_gen_normal(idx - EXTENDED_ROUTE, diff, continuation=True), diff)
    if is_boss(idx):
        return _gen_boss(idx, diff)
    return tighten_route(_gen_normal(idx, diff), diff)
