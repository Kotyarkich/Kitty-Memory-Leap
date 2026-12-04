# -*- coding: utf-8 -*-
"""Физика игрока (без pygame). Единицы — пиксели и кадры при 50 FPS."""

PW, PH = 12, 22            # хитбокс игрока
GRAV = 0.4
MAXFALL = 9.0
SPEED = 3.0
JUMP_V = -8.4              # прыжок с земли (держим Z — выше)
DJUMP_V = -7.0             # двойной прыжок
BOOST_V = -10.8            # прыжок от синей точки
CUT = 0.45                 # отпустили Z в полёте вверх — обрезаем скорость
AIR_JUMPS = 1


class Body:
    __slots__ = ("x", "y", "vx", "vy", "on_ground", "air_jumps", "facing", "ground_idx", "jump_buf", "coyote", "small_hurtbox")

    def __init__(self, x=0.0, y=0.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.air_jumps = AIR_JUMPS
        self.facing = 1
        self.ground_idx = None     # индекс односторонней платформы, на которой стоим
        self.jump_buf = 0          # five-frame buffer: movement + jump never loses the press
        self.small_hurtbox = False
        self.coyote = 0            # forgiving edge window for precision runs


def step_body(b, left, right, jump_p, jump_r, solids, oneways, jump_scale=1.0, speed_scale=1.0):
    """Один кадр физики.

    solids  — список (x, y, w, h): сплошные блоки (стены, пол, ворота)
    oneways — список (x, y, w): платформы-окна (можно запрыгнуть снизу, стоять сверху)
    Возвращает список событий: 'jump', 'djump', 'land'.
    """
    ev = []
    d = (1 if right else 0) - (1 if left else 0)
    b.vx = d * SPEED * speed_scale
    if d:
        b.facing = d
    nx = b.x + b.vx
    if d:
        for sx, sy, sw, sh in solids:
            if nx < sx + sw and nx + PW > sx and b.y < sy + sh and b.y + PH > sy:
                nx = sx - PW if d > 0 else sx + sw
    b.x = nx
    if jump_p:
        b.jump_buf = 5
    elif b.jump_buf > 0:
        b.jump_buf -= 1
    if b.on_ground:
        b.coyote = 5
    elif b.coyote > 0:
        b.coyote -= 1
    if b.jump_buf:
        if b.on_ground or b.coyote > 0:
            b.vy = JUMP_V * jump_scale
            b.on_ground = False
            b.coyote = 0
            b.jump_buf = 0
            ev.append("jump")
        elif b.air_jumps > 0:
            b.vy = DJUMP_V * jump_scale
            b.air_jumps -= 1
            b.jump_buf = 0
            ev.append("djump")
    if jump_r and b.vy < 0:
        b.vy *= CUT
    was_ground = b.on_ground
    b.vy += GRAV
    if b.vy > MAXFALL:
        b.vy = MAXFALL
    ny = b.y + b.vy
    landed = False
    b.ground_idx = None
    if b.vy >= 0:
        bottom0 = b.y + PH
        bottom1 = ny + PH
        best = None
        best_idx = None
        for sx, sy, sw, sh in solids:
            if b.x < sx + sw and b.x + PW > sx and bottom0 <= sy + 0.01 and bottom1 >= sy:
                if best is None or sy < best:
                    best, best_idx = sy, -1
        for i, (ox, oy, ow) in enumerate(oneways):
            if b.x < ox + ow and b.x + PW > ox and bottom0 <= oy + 0.01 and bottom1 >= oy:
                if best is None or oy < best:
                    best, best_idx = oy, i
        if best is not None:
            ny = best - PH
            b.vy = 0.0
            landed = True
            b.ground_idx = best_idx if best_idx >= 0 else None
    else:
        for sx, sy, sw, sh in solids:
            if b.x < sx + sw and b.x + PW > sx and b.y >= sy + sh - 0.01 and ny <= sy + sh:
                ny = sy + sh
                b.vy = 0.0
    b.y = ny
    b.on_ground = landed
    if landed:
        b.air_jumps = AIR_JUMPS
        if not was_ground:
            ev.append("land")
    return ev


def rect_overlap(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def circle_rect(cx, cy, r, rx, ry, rw, rh):
    nx = max(rx, min(cx, rx + rw))
    ny = max(ry, min(cy, ry + rh))
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= r * r


def cat_hurtbox(body):
    if body.small_hurtbox:
        return body.x + 4, body.y + 9, 4, 10
    return body.x + 3, body.y + 4, 6, 14


def cat_hits_circle(body, x, y, radius):
    return circle_rect(x, y, radius, *cat_hurtbox(body))


def spike_tri(x, y, d):
    """Вершины треугольника шипа в клетке (x, y) размером 32x32."""
    if d == "u":
        return ((x + 3, y + 32), (x + 29, y + 32), (x + 16, y + 5))
    if d == "d":
        return ((x + 3, y), (x + 29, y), (x + 16, y + 27))
    if d == "l":
        return ((x + 32, y + 3), (x + 32, y + 29), (x + 5, y + 16))
    return ((x, y + 3), (x, y + 29), (x + 27, y + 16))     # 'r'


def _in_tri(px, py, t):
    (x1, y1), (x2, y2), (x3, y3) = t
    d1 = (px - x2) * (y1 - y2) - (x1 - x2) * (py - y2)
    d2 = (px - x3) * (y2 - y3) - (x2 - x3) * (py - y3)
    d3 = (px - x1) * (y3 - y1) - (x3 - x1) * (py - y1)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def rect_hits_tri(rx, ry, rw, rh, t):
    xs = (rx + 1, rx + rw / 2.0, rx + rw - 1)
    ys = (ry + 1, ry + rh / 2.0, ry + rh - 1)
    for px in xs:
        for py in ys:
            if _in_tri(px, py, t):
                return True
    for (vx, vy) in t:
        if rx <= vx <= rx + rw and ry <= vy <= ry + rh:
            return True
    return False


def circle_hits_tri(x, y, radius, tri):
    if _in_tri(x, y, tri):
        return True
    for (ax, ay), (bx, by) in zip(tri, (*tri[1:], tri[0])):
        dx, dy = bx - ax, by - ay
        along = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if (x - ax - along * dx) ** 2 + (y - ay - along * dy) ** 2 <= radius ** 2:
            return True
    return False
