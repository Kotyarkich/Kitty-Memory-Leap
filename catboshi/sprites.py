# -*- coding: utf-8 -*-
"""Спрайты рисуются кодом (pygame.draw): оригинальные, без внешних файлов. Без сглаживания."""
from . import palette
import math

SKINS = [  # (тело, акцент, уши/нос)
    ((250, 250, 250), (60, 60, 60), (255, 150, 170)),
    ((255, 160, 60), (200, 100, 20), (255, 200, 200)),
    ((120, 230, 170), (40, 140, 100), (255, 255, 255)),
    ((255, 110, 130), (170, 40, 90), (255, 220, 120)),
    ((190, 200, 255), (100, 110, 200), (255, 255, 255)),
    ((255, 215, 70), (190, 140, 10), (255, 255, 200)),
]
SKINS.extend([((223, 151, 30),(145,65,24),(255,238,150)), ((102,64,204),(241,157,46),(107,240,252)),
              ((53,135,201),(247,138,43),(222,251,251)), ((120,65,53),(255,126,42),(255,205,72)),
              ((147,40,65),(85,32,42),(255,103,86)), ((173,141,95),(96,75,48),(238,211,156)),
              ((42,67,99),(207,163,68),(137,234,237))])
SKINS.extend((((255, 226, 94), (39, 114, 142), (161, 250, 206)),
              ((92, 170, 133), (48, 80, 115), (255, 204, 102))))
SKINS.append(((82, 105, 130), (187, 210, 226), (237, 94, 112)))
SKINS.append(((229, 198, 155), (66, 122, 211), (255, 195, 91)))
OUT = (20, 20, 30)


def draw_cat(pg, s, x, y, facing=1, skin=0, frame=0, ground=True, scale=1.0, alpha_dead=False, silhouette=False):
    """x, y — левый верх хитбокса игрока 12x22. scale > 1 — для меню."""
    body, acc, ear = SKINS[skin % len(SKINS)]
    k = scale
    bx, by = x - 4 * k, y - 4 * k          # спрайт 20x26 под хитбоксом
    def R(a, b, w, h, c):
        if silhouette:
            c = OUT
        xx = bx + (a if facing > 0 else 20 - a - w) * k
        pg.draw.rect(s, c, (int(xx), int(by + b * k), max(1, int(w * k)), max(1, int(h * k))))
    if 0 <= skin < 13 or skin == 16:
        def poly(color, points):
            pg.draw.polygon(s, OUT if silhouette else color,
                            [(round(bx + (px if facing > 0 else 20 - px) * k),
                              round(by + py * k)) for px, py in points])

        light = tuple((channel * 3 + 255) // 4 for channel in body)
        shade = tuple(channel * 3 // 4 for channel in body)
        step = frame // 4 % 2 if ground else 1
        bob = math.sin(frame * .25) * .45 if ground else -1
        tail = math.sin(frame * .17) * 2
        poly(OUT, [(7, 18), (1, 21), (-3, 18 + tail), (-4, 13 + tail),
                   (-2, 12 + tail), (0, 17 + tail), (4, 17), (7, 14)])
        poly(acc, [(6, 18), (1, 20), (-2, 17 + tail), (-3, 13 + tail),
                   (-1, 17 + tail), (3, 19), (7, 15)])
        poly(OUT, [(2, 10), (3, 3), (4, 0), (9, 4), (13, 4), (17, 0),
                   (19, 8), (20, 12), (17, 16), (17, 22), (14, 25), (7, 24), (3, 21), (4, 15)])
        poly(shade, [(4, 11), (6, 6), (17, 6), (19, 12), (16, 16), (16, 22),
                     (13, 24), (7, 23), (4, 21), (5, 15)])
        poly(body, [(4, 10+bob), (5, 2), (9, 5), (13, 5), (17, 2), (18, 9),
                    (19, 12), (15, 15), (15, 20), (12, 22), (7, 21), (6, 15), (4, 13)])
        poly(light, [(8, 11), (11, 10), (16, 11), (18, 12), (15, 15), (10, 15), (7, 13)])
        poly(ear, [(5, 3), (8, 6), (5, 7)])
        poly(ear, [(16, 3), (17, 7), (14, 6)])
        poly(acc, [(5, 14), (9, 16), (15, 16), (16, 14), (17, 16), (14, 18), (9, 18), (5, 16)])
        poly(acc, [(6, 15), (8, 17), (5, 22), (2, 22), (4, 19)])
        if frame % 127 >= 121:
            R(8, 10+bob, 2, 1, OUT)
            R(15, 10+bob, 2, 1, OUT)
        else:
            R(8, 8+bob, 2, 3, OUT)
            R(15, 8+bob, 2, 3, OUT)
            R(9, 8+bob, 1, 1, light)
            R(16, 8+bob, 1, 1, light)
        R(12, 11+bob, 2, 1, ear)
        R(5, 12, 3, 1, shade)
        R(16, 12, 3, 1, shade)
        if skin == 16:
            poly((107, 67, 45), [(4, 17), (8, 18), (14, 17), (17, 22), (14, 24), (4, 23)])
            R(6, 15, 11, 3, (62, 126, 223))
            R(4, 0, 14, 6, (86, 56, 38))
            R(2, 5, 18, 2, (124, 81, 52))
            R(5, 4, 12, 1, (232, 172, 92))
        R(5, 22, 4, 3-step, OUT)
        R(12, 22, 4, 2+step, OUT)
        R(5, 22, 3, 1, light)
        R(13, 22, 2, 1, body)
        return
    bob = 0 if ground else -1
    R(2, 8 + bob, 16, 14, OUT)                      # контур тела
    R(3, 9 + bob, 14, 12, body)
    R(3, 3 + bob, 14, 10, OUT)                      # голова
    R(4, 4 + bob, 12, 8, body)
    R(3, 0 + bob, 4, 5, OUT); R(13, 0 + bob, 4, 5, OUT)   # уши
    R(4, 1 + bob, 2, 3, ear); R(14, 1 + bob, 2, 3, ear)
    R(6, 6 + bob, 2, 3, OUT); R(12, 6 + bob, 2, 3, OUT)   # глаза
    if skin == 15:
        R(3, 4 + bob, 14, 8, acc)
        R(5, 6 + bob, 4, 2, OUT); R(11, 6 + bob, 4, 2, OUT)
        R(7, 6 + bob, 2, 1, ear); R(11, 6 + bob, 2, 1, ear)
    R(9, 9 + bob, 2, 1, ear)                              # нос
    R(14, 13 + bob, 3, 2, acc)                            # пятно
    step = (frame // 4) % 2 if ground else 0
    R(4, 22, 4, 4 - step, OUT); R(12, 22, 4, 4 - (1 - step), OUT)  # лапки
    R(-1, 14 + bob + (frame // 8) % 2, 4, 3, acc)         # хвост


def draw_window(pg, s, x, y, w, h, title, font, kind="win", active=True, small=True):
    header, edge = palette.WINDOWS.get(kind, palette.WINDOWS["win"])
    face = palette.COAL if kind != "backdrop" else palette.SLATE
    pg.draw.rect(s, palette.INK, (x, y, w, h))
    pg.draw.rect(s, edge, (x, y, w, h), 1)
    pg.draw.line(s, edge, (x+1, y+1), (x+w-2, y+1), 2)
    bar = 12 if h < 26 else 15
    pg.draw.rect(s, header, (x+2, y+3, w-4, bar))
    pg.draw.rect(s, face, (x+2, y+bar+3, w-4, h-bar-5))
    if h >= 28:
        pg.draw.line(s, edge, (x+5, y+bar+7), (x+8, y+bar+7), 2)
        pg.draw.line(s, palette.STEEL, (x+11, y+bar+7), (x+min(w-4, 34), y+bar+7))
        pg.draw.line(s, palette.SLATE, (x+5, y+h-4), (x+w-5, y+h-4))
    if font is not None:
        text_width = w - (20 if w > 40 else 8)
        while title and font.size(title)[0] > text_width:
            title = title[:-1]
        text = font.render(title, False, palette.PAPER)
        s.blit(text, (x+4, y+3+(bar-text.get_height())//2))
    if w > 40:
        bx = x + w - 13
        pg.draw.rect(s, (27, 38, 55), (bx, y+5, 9, 8))
        pg.draw.line(s, edge, (bx+2,y+7), (bx+6,y+11))
        pg.draw.line(s, edge, (bx+6,y+7), (bx+2,y+11))


def draw_spike(pg, s, x, y, d="u", color=(235, 235, 245)):
    T = 32
    pts = {"u": [(x, y + T), (x + T // 2, y), (x + T, y + T)],
           "d": [(x, y), (x + T // 2, y + T), (x + T, y)],
           "l": [(x + T, y), (x, y + T // 2), (x + T, y + T)],
           "r": [(x, y), (x + T, y + T // 2), (x, y + T)]}[d]
    pg.draw.polygon(s, color, pts)
    pg.draw.polygon(s, (30, 30, 40), pts, 2)


def draw_walker(pg, s, x, y, dirn, t, flash=False):
    c = (255, 255, 255) if flash else (170, 70, 200)
    pg.draw.rect(s, (30, 10, 50), (x, y + 4, 24, 20))
    pg.draw.rect(s, c, (x + 2, y + 6, 20, 16))
    pg.draw.rect(s, (255, 255, 255), (x + 5, y + 9, 5, 5)); pg.draw.rect(s, (255, 255, 255), (x + 14, y + 9, 5, 5))
    pg.draw.rect(s, (0, 0, 0), (x + 7 + dirn, y + 11, 2, 3)); pg.draw.rect(s, (0, 0, 0), (x + 16 + dirn, y + 11, 2, 3))
    f = (t // 6) % 2
    pg.draw.rect(s, (30, 10, 50), (x + 2, y + 22, 6, 4 - f)); pg.draw.rect(s, (30, 10, 50), (x + 16, y + 22, 6, 2 + f))


def draw_flyer(pg, s, x, y, t, flash=False):
    c = (255, 255, 255) if flash else (230, 80, 80)
    w = int(6 * math.sin(t * 0.4))
    pg.draw.polygon(s, (60, 10, 10), [(x, y + 9 - w), (x + 12, y + 8), (x + 24, y + 9 - w), (x + 12, y + 18)])
    pg.draw.ellipse(s, c, (x + 6, y + 4, 12, 12))
    pg.draw.rect(s, (255, 255, 255), (x + 9, y + 8, 6, 4))
    pg.draw.rect(s, (0, 0, 0), (x + 11, y + 9, 2, 2))


def draw_turret(pg, s, x, y, ang, flash=False):
    c = (255, 255, 255) if flash else (90, 120, 160)
    pg.draw.rect(s, (20, 30, 50), (x, y + 8, 28, 20))
    pg.draw.rect(s, c, (x + 2, y + 10, 24, 16))
    cx, cy = x + 14, y + 12
    pg.draw.line(s, (20, 30, 50), (cx, cy), (cx + math.cos(ang) * 16, cy + math.sin(ang) * 16), 5)
    pg.draw.circle(s, (230, 60, 60), (cx, cy), 5)


def draw_manir(pg, s, b, position=None, tick=0):
    left, top = position or (b.x, b.y)
    x, y = left + b.w / 2, top
    facing = b.facing
    shift = getattr(b, "shift", 0)
    lean = getattr(b, "pose", 0.0)
    motion = math.sin(tick * .13) * (1.7 + lean * 2.5)
    def polygon(color, points):
        pg.draw.polygon(s, color, [(round(x + facing * (px + lean * (39-py) * .32)), round(y + py))
                                    for px, py in points])
    def cloth(rest, combat):
        return [(px+(qx-px)*lean, py+(qy-py)*lean) for (px,py),(qx,qy) in zip(rest,combat)]
    polygon((15, 21, 33), cloth(
        [(-20,25),(11,24),(26,60),(19,93),(-18,98),(-53,101),(-29,88),(-20,64)],
        [(-16,30),(-25,29+motion),(-55,43+motion),(-43,47+motion),(-60,56+motion),
         (-30,60+motion),(-13,50),(-13,42)]))
    polygon((87, 100, 116), cloth(
        [(-15,28),(4,30),(-3,74),(-15,87),(-49,98),(-24,90),(-15,71)],
        [(-18,32),(-47,43+motion),(-37,43+motion),(-24,40),(-12,39),(-13,38),(-13,34)]))
    polygon((135, 147, 161), cloth(
        [(5,30),(10,32),(7,64),(-4,88),(-17,96),(-7,87),(0,68)],
        [(2,32),(8,34),(3,39),(-7,43),(-15,44),(-7,40),(-2,36)]))
    # The legs and weapon are distinct from the torn cloak even on dark backgrounds.
    polygon((15, 17, 24), [(-13,62),(4,66),(-3,87),(-13,96),(-30,98),(-21,88)])
    polygon((21, 22, 30), [(6,56),(20,61),(19,82),(31,94),(10,95),(7,85),(-3,70)])
    polygon((71, 72, 81), [(-5,83),(-13,96),(-29,98),(-18,94)])
    polygon((13, 16, 23), [(-18,27),(10,22),(23,33),(19,56),(23,65),(13,62),
                           (10,78),(2,67),(-7,76),(-10,65),(-21,73),(-25,58),(-33,53)])
    polygon((58, 61, 69), [(-17,28),(6,25),(18,34),(15,52),(20,61),(9,53),
                           (5,68),(-4,60),(-11,67),(-17,55),(-25,61),(-22,43)])
    polygon((104, 100, 97), [(-15,30),(-3,28),(-10,48),(-16,55),(-15,44)])
    polygon((36, 39, 49), [(4,30),(10,34),(10,51),(14,59),(5,57),(0,66),(2,50)])
    # Bone visor with a torn diagonal ridge and a single recessed eye slit.
    bone = (221, 88, 85) if b.flash else (225, 222, 209) if shift else (198, 194, 179)
    polygon((12, 14, 21), [(-19,15),(-12,6),(7,3),(22,8),(27,17),(24,28),(10,34),(-12,31)])
    polygon(bone, [(-15,16),(-9,8),(7,6),(19,10),(24,17),(20,27),(10,30),(-12,27)])
    polygon((112, 111, 110), [(-14,21),(2,23),(17,19),(21,19),(17,26),(8,29),(-10,26)])
    polygon((21, 22, 29), [(3,16),(19,14),(17,19),(4,21)])
    polygon((224, 81, 57), [(10,17),(17,16),(15,19),(10,19)])
    polygon((238, 233, 213), [(-8,9),(7,7),(15,10),(3,10),(-11,13)])
    polygon(bone, [(-15,18),(-18,8),(-22,-7),(-14,1),(-9,9),(-8,18)])
    polygon((141, 146, 151), [(16,12),(21,4),(24,-1),(27,7),(25,16),(22,18)])
    if b.phase() >= 2:
        polygon((177, 69, 49), [(5,43),(12,46),(8,54),(13,63),(4,57),(3,49)])
    if b.attack == "nail_break" and 0 <= b.elapsed < 45:
        blade = [(5,64),(31,21),(-4,49),(-1,58)]
    elif b.attack == "nail_guard" and 0 <= b.elapsed < 38:
        blade = [(13,76),(33,1),(24,8),(10,69)]
    elif b.attack == "nail_dash" and 0 <= b.elapsed < 38:
        blade = [(10,65),(96,41),(76,54),(16,72)]
    else:
        blade = [(10,74),(92,96),(76,98),(13,81)]
    polygon((15, 18, 27), [(4,71),(15,69),(21,78),(11,86)])
    resting = ((13,62),(26,96),(20,95),(9,70))
    blade = [(a + (c-a)*lean, b0+(d-b0)*lean) for (a,b0),(c,d) in zip(resting, blade)]
    polygon((164, 170, 172), blade)
    polygon((76, 80, 90), [blade[0], blade[1], blade[3]])
    polygon((181, 133, 87), [(8,73),(15,70),(20,74),(16,80)])


# Separate faceplates for the mechanical bosses, normalized to a 16×16 sprite.
BOSS_SIGILS = {
    1: ((3,8),(5,8),(6,5),(8,11),(10,5),(11,8),(13,8),(11,10),(10,9),(8,13),(6,9),(5,10)),
    2: ((4,5),(12,5),(13,7),(11,12),(8,13),(5,12),(3,7)),
    3: ((6,4),(12,4),(13,7),(10,8),(12,9),(10,12),(5,12),(4,9),(7,8),(5,7)),
    4: ((8,3),(13,7),(11,9),(8,13),(5,9),(3,7)),
    5: ((8,3),(10,7),(13,8),(11,12),(8,13),(5,12),(3,8),(6,7)),
    6: ((4,4),(8,6),(12,4),(11,8),(12,11),(8,13),(4,11),(5,8)),
    7: ((3,5),(7,6),(8,10),(9,6),(13,5),(12,9),(8,13),(4,9)),
    8: ((4,6),(6,4),(10,4),(12,6),(12,10),(10,12),(6,12),(4,10)),
    9: ((4,4),(12,5),(11,12),(5,11)),
    10: ((4,5),(6,8),(8,4),(10,8),(12,5),(11,12),(5,12)),
    11: ((4,4),(7,6),(9,6),(12,4),(12,10),(10,12),(6,12),(4,10)),
    12: ((3,10),(7,8),(6,4),(12,5),(9,8),(13,9),(8,13)),
    13: ((4,5),(12,5),(11,8),(9,9),(10,12),(6,12),(7,9),(5,8)),
    14: ((8,3),(12,5),(11,10),(8,13),(5,10),(4,5)),
    15: ((3,5),(9,7),(13,12),(9,12),(6,9),(5,12)),
    16: ((4,6),(8,3),(12,6),(13,10),(8,13),(3,10)),
    19: ((5,4),(11,4),(11,12),(5,12),(3,8)),
    20: ((4,4),(13,5),(10,8),(13,10),(8,13),(4,10),(6,7)),
}


def draw_dark_prince(pg, s, boss, tick, position):
    x, y = map(round, position or (boss.x, boss.y))
    cx = x + boss.w // 2
    sway = round(9 * math.sin(tick * .15))
    lift = round(4 * math.sin(tick * .22))
    cloak = (40, 26, 47)
    lining = (93, 46, 65)
    edge = (121, 93, 123)
    pale = (255, 103, 113) if boss.flash else (239, 222, 209)
    pg.draw.polygon(s, (19, 13, 26), [(cx-15,y+25),(cx-31,y+46),(cx-39+sway,y+82),
                    (cx+32+sway,y+82),(cx+31,y+46),(cx+13,y+25)])
    pg.draw.polygon(s, cloak, [(cx-11,y+28),(cx-27,y+49),(cx-33+sway,y+77),
                    (cx-8,y+66),(cx+27+sway,y+78),(cx+24,y+43),(cx+13,y+28)])
    pg.draw.line(s, lining, (cx-25,y+49), (cx-28+sway,y+75), 4)
    pg.draw.line(s, edge, (cx+22,y+44), (cx+24+sway,y+74), 2)
    pg.draw.rect(s, (34, 28, 40), (cx-10, y+57, 8, 24 + lift))
    pg.draw.rect(s, (34, 28, 40), (cx+3, y+59, 8, 24 - lift))
    pg.draw.polygon(s, pale, [(cx-13,y+7),(cx+9,y+6),(cx+15,y+19),
                    (cx+9,y+30),(cx-5,y+31),(cx-13,y+23)])
    pg.draw.polygon(s, (27,20,37), [(cx-15,y+7),(cx-9,y+1),(cx+6,y),
                    (cx+17,y+10),(cx+11,y+19),(cx+6,y+11),(cx-12,y+14)])
    pg.draw.rect(s, (89, 39, 59), (cx-8,y+17,4,2))
    pg.draw.rect(s, (178, 62, 77), (cx+5,y+17,5,2))
    pg.draw.polygon(s, (174, 106, 79), [(cx-17,y+31),(cx-5,y+37),(cx+19,y+26),(cx+13,y+38)])
    arm = -1 if boss.world.pcx() < cx else 1
    elbow = (cx + arm*18, y + 38 + lift)
    hand = (cx + arm*29, y + 43 + lift)
    pg.draw.line(s, edge, (cx+arm*9,y+31), elbow, 8)
    pg.draw.line(s, cloak, elbow, hand, 7)
    pg.draw.circle(s, pale, hand, 4)
    tilt = -18 - 8 * math.sin(tick*.28) if boss.attack in ("knife", "chorus") else -9
    tip = (hand[0]+arm*21, round(hand[1]+tilt))
    pg.draw.polygon(s, (225, 228, 238), [hand,tip,(hand[0]+arm*8,hand[1]+5)])
    pg.draw.line(s, (136, 88, 88), (hand[0]-arm*5,hand[1]-3), (hand[0]+arm*2,hand[1]+5), 2)


def draw_boss(pg, s, b, t, font, position=None):
    if hasattr(b, "waiting"):
        if not b.waiting:
            draw_dark_prince(pg, s, b, t, position)
        return
    if b.n == 21:
        draw_manir(pg, s, b, position, t)
        return
    left, top = position or (b.x, b.y)
    x, y, w, h = round(left), round(top), b.w, b.h
    if hasattr(b, "phase_art"):
        art, hit, offset, _ = b.eye_frame()
        s.blit(hit if b.flash else art, (x + offset[0], y + offset[1]))
        return
    if hasattr(b, "art"):
        art = b.hit_art if b.flash and hasattr(b, "hit_art") else b.art
        if getattr(b, "act", 0) == 4:
            rotated = pg.transform.rotate(art, (t * 11) % 360)
            s.blit(rotated, (int(left + (w - rotated.get_width()) / 2), int(top + (h - rotated.get_height()) / 2)))
        else:
            s.blit(art, (x + b.art_offset, y))
        return
    if b.n == 1:
        draw_resonator(pg, s, b, x, y, t)
        return
    palettes = (
        (113,87,74), (127,104,75), (99,96,123), (77,113,120), (77,104,89),
        (77,91,114), (105,77,91), (123,80,61), (87,102,108), (63,76,108),
        (95,76,88), (106,68,64), (73,67,92), (59,81,78), (102,86,63),
        (66,53,70), (130,91,51), (78,106,88), (97,77,59), (80,64,92),
    )
    story_colors = {1: (77, 117, 93), 5: (145, 144, 153), 8: (35, 63, 152),
                    9: (76, 113, 69), 19: (72, 88, 135), 20: (123, 102, 68)}
    hue = story_colors.get(b.n, palettes[b.n - 1])
    control = getattr(b, "core_control", None)
    if b.n == 16 and control is not None:
        hue = (146, 61, 80) if control >= 2 else (72, 105, 142)
    shade = tuple(max(12, v - 38) for v in hue)
    shine = tuple(min(255, v + 51) for v in hue)
    phase = b.phase()
    for ox, oy, bw, bh in b.sprite_rows:
        row_left = x + ox
        row_top = y + oy
        row = oy * 16 // h
        gradient = 20 - abs(row - 5) * 5
        plating = tuple(max(0, min(255, v + gradient)) for v in hue)
        color = (242, 64, 77) if b.flash else plating
        pg.draw.rect(s, color, (row_left, row_top, bw, bh))
        pg.draw.rect(s, shade, (row_left, row_top, min(2, bw), bh))
        if bw > 15 and not b.flash:
            pg.draw.rect(s, tuple(v // 3 for v in hue), (row_left + bw - 3, row_top, 3, bh))
            if row in (3, 7, 11):
                pg.draw.line(s, shine, (row_left + 5, row_top), (row_left + bw - 5, row_top))
        period = 9 + b.n
        for offset in range((row * (2 + b.n % 5)) % period, bw - 3, period):
            if b.n % 3 == 0:
                pg.draw.rect(s, shade, (row_left + offset, row_top, 3, bh))
            elif b.n % 3 == 1:
                pg.draw.rect(s, shine, (row_left + offset, row_top, min(6, bw - offset), 1))
            else:
                pg.draw.rect(s, shine, (row_left + offset, row_top + 1, 2, 2))
        for side in range(phase):
            if 3 <= row <= 12:
                edge = row_left + 3 if side == 0 else row_left + bw - 6
                pg.draw.rect(s, (47, 29, 46), (edge + row % 3, row_top, 3, bh))

    if b.n == 17:
        # The Unarchiver is a mechanical archive clamp.
        box = (x + w // 4, y + h // 3, w // 2, h // 3)
        pg.draw.rect(s, (19, 30, 45), box)
        pg.draw.rect(s, (107, 230, 238) if not b.flash else (255, 98, 109), box, 2)
        for i in range(5):
            px = x + w // 3 + i * w // 13
            py = y + h // 2 + (t // 4 + i * 2) % 7 - 3
            pg.draw.rect(s, (237, 191, 95), (px, py, 5, 6))
    elif b.n == 18:
        center = (round(left + w / 2), round(top + h / 2))
        pg.draw.circle(s, (22, 38, 52), center, h // 4)
        pg.draw.circle(s, (61, 198, 175) if phase == 0 else (253, 145, 104), center, h // 5, 3)
        pg.draw.polygon(s, (243, 251, 212), [(center[0], center[1]-12), (center[0]+6, center[1]), (center[0], center[1]+12), (center[0]-6, center[1])])
    else:
        points = [(x + int(px * w / 16), y + int(py * h / 16)) for px, py in BOSS_SIGILS[b.n]]
        center = (round(left + w / 2), round(top + h / 2))
        deep = (29, 21, 25) if b.n > 8 else (31, 33, 39)
        channel = (227, 89, 61) if b.n >= 10 else (184, 137, 89) if b.n % 2 else (144, 182, 180)
        pg.draw.polygon(s, deep, points)
        pg.draw.polygon(s, shine, points, 1)
        if b.n == 8:
            for i in range(3):
                width = 14 + ((i * 9 + t // 8) % 15)
                pg.draw.line(s, (194, 216, 255), (center[0] - 16, center[1] - 6 + i * 7),
                             (center[0] - 16 + width, center[1] - 6 + i * 7))
        elif b.n <= 6:
            # Early units expose machined slots and rivets.
            for j in range(3 + b.n % 3):
                px = center[0] - w // 5 + j * 7
                pg.draw.line(s, shade, (px, center[1] - 8), (px - 3, center[1] + 8), 3)
                pg.draw.circle(s, channel, (px - 1, center[1]), 1)
        elif b.n <= 11:
            # Narrow optical slit rather than a face.
            length = 15 + b.n % 4 * 3
            slope = (b.n % 3 - 1) * 4
            pg.draw.line(s, (64, 31, 29), (center[0]-length, center[1]+slope),
                         (center[0]+length, center[1]-slope), 7)
            pg.draw.line(s, channel, (center[0]-length+3, center[1]+slope),
                         (center[0]+length-3, center[1]-slope), 2)
        else:
            # Late bosses carry uneven fractures lit from under the shell.
            points = [(center[0] + int(dx*w/100), center[1] + int(dy*h/100))
                      for dx,dy in ((-25,-18),(-9,-12),(-16,1),(3,-4),(14,5),(9,13),(23,20))]
            if b.n % 2:
                points = [(center[0]*2-px, py) for px,py in points]
            for j in range(len(points)-1):
                pg.draw.line(s, (99, 43, 42), points[j], points[j+1], 5)
                pg.draw.line(s, channel if j < 5 else shine, points[j], points[j+1], 2)
            if b.final:
                for side in (-1, 1):
                    pg.draw.line(s, (135, 64, 65), (center[0]+side*24, center[1]-25),
                                 (center[0]+side*35, center[1]+20), 2)
        if b.flash:
            pg.draw.line(s, (255, 78, 70), (center[0]-w//6, center[1]),
                         (center[0]+w//6, center[1]), 3)


def draw_resonator(pg, s, boss, x, y, tick):
    draw = pg.draw
    for ox, oy, width, height in boss.sprite_rows:
        draw.rect(s, palette.INK, (x+ox, y+oy, width, height))
        if width > 8:
            draw.rect(s, palette.RED if boss.flash else palette.NAVY,
                      (x+ox+2, y+oy, width-4, height-1))
    w, h = boss.w, boss.h
    for side in (-1, 1):
        cx, cy = x + w//2 + side*(w//3), y + h//2 - 2
        radius = max(3, min(w//10, h//9))
        draw.circle(s, palette.INK, (cx, cy), radius)
        draw.circle(s, palette.SKY, (cx, cy), radius - 2, 1)
        draw.line(s, palette.AMBER, (cx - 2, cy), (cx + 2, cy))
    cx, cy = x+w//2, y+h//2
    draw.rect(s, palette.INK, (cx-w//5, cy-h//6, 2*(w//5), h//3))
    amplitude = 4 + boss.phase()*2
    signal = [(cx+(j-4)*max(2,w//25), cy + round(amplitude*math.sin(j*1.6 + tick/5))) for j in range(9)]
    draw.lines(s, palette.MINT, False, signal, 2)
    for i in range(3):
        draw.rect(s, palette.AMBER if (i + tick//10) % 3 else palette.RUST, (cx - 8 + 7*i, cy + h//5, 4, 3))


def draw_key(pg, s, x, y, t):
    y += int(3 * math.sin(t * 0.1))
    gold, dk = (255, 220, 60), (150, 100, 0)
    pg.draw.circle(s, dk, (x - 5, y), 8); pg.draw.circle(s, gold, (x - 5, y), 6); pg.draw.circle(s, (40, 30, 0), (x - 5, y), 2)
    pg.draw.rect(s, dk, (x, y - 3, 14, 6)); pg.draw.rect(s, gold, (x, y - 2, 13, 4))
    pg.draw.rect(s, gold, (x + 8, y + 2, 3, 6)); pg.draw.rect(s, gold, (x + 3, y + 2, 3, 4))


def draw_orb(pg, s, x, y, kind, t, ready=True):
    c = (255, 177, 80) if kind == "spring" else (80, 185, 255) if kind == "jump" else (70, 140, 255)
    if not ready:
        c = (80, 80, 90)
    r = 11 + int(2 * math.sin(t * 0.15))
    pg.draw.circle(s, (20, 20, 30), (x, y), r + 2)
    pg.draw.circle(s, c, (x, y), r)
    pg.draw.circle(s, (255, 255, 255), (x - 3, y - 3), 3)


def draw_save(pg, s, x, y, active, flash):
    c = (60, 220, 80) if active else (200, 60, 60)
    if flash:
        c = (255, 255, 255)
    pg.draw.rect(s, (20, 20, 30), (x + 2, y + 2, 28, 28))
    pg.draw.rect(s, c, (x + 4, y + 4, 24, 24))
    pg.draw.rect(s, (230, 230, 230), (x + 9, y + 4, 14, 9))
    pg.draw.rect(s, (30, 30, 40), (x + 9, y + 18, 14, 10))
    pg.draw.rect(s, c, (x + 12, y + 20, 8, 6))


def draw_gate(pg, s, x, t):
    """Armoured archive shutter with a small illuminated key reader."""
    height, width = s.get_height(), 32
    pg.draw.rect(s, (18, 24, 38), (x, 0, width, height))
    for y in range(-16, height, 48):
        pg.draw.polygon(s, (55, 66, 89), [(x+3,y+7),(x+19,y+7),(x+28,y+15),
                                         (x+28,y+43),(x+12,y+43),(x+3,y+34)])
        pg.draw.line(s, (100, 113, 145), (x+4,y+7), (x+19,y+7), 1)
        pg.draw.line(s, (31, 43, 63), (x+4,y+32), (x+14,y+42), 2)
        pg.draw.rect(s, (27, 35, 53), (x+23,y+22,5,9))
    pg.draw.line(s, (91, 103, 126), (x, 0), (x, height), 2)
    pg.draw.line(s, (9, 15, 27), (x+30, 0), (x+30, height), 2)
    y = height // 2 - 27
    reader = [(x+3,y+5),(x+8,y),(x+24,y),(x+29,y+5),
              (x+29,y+49),(x+24,y+54),(x+8,y+54),(x+3,y+49)]
    pg.draw.polygon(s, (12, 19, 30), reader)
    pg.draw.polygon(s, (156, 117, 76), reader, 1)
    amber = (242, 181, 87)
    pg.draw.circle(s, amber, (x+13, y+22), 4, 2)
    pg.draw.line(s, amber, (x+15, y+24), (x+22, y+31), 2)
    pg.draw.line(s, amber, (x+19, y+29), (x+17, y+31), 2)
    pg.draw.line(s, (247, 193, 111) if t % 66 < 37 else (93, 68, 54), (x+9,y+42), (x+22,y+42), 2)


def draw_arena_barrier(pg, s, x, width, t, right=False):
    """A separate energized seal for each side of a live encounter."""
    height = s.get_height()
    edge = x + (2 if right else width - 3)
    pg.draw.rect(s, (25, 17, 38), (x, 0, width, height))
    pg.draw.line(s, (110, 42, 88), (edge, 0), (edge, height), 4)
    pg.draw.line(s, (254, 123, 152), (edge, 0), (edge, height), 1)
    for y in range(-32, height, 32):
        inset = 5 if right else width - 5
        direction = 1 if right else -1
        color = (247, 106, 144) if (y // 32 - t // 5) % 9 < 2 else (125, 56, 109)
        tip = (x+inset+direction*8,y+13)
        pg.draw.line(s, color, (x+inset,y+3), tip, 2)
        pg.draw.line(s, color, tip, (x+inset,y+23), 2)
    center = x + width // 2
    y = height // 2
    pg.draw.rect(s, (29, 20, 38), (x+1, y-18, width-2, 36))
    pg.draw.polygon(s, (250, 107, 148), [(center,y-12),(center+5,y),(center,y+12),(center-5,y)], 1)
    pg.draw.line(s, (252, 208, 224), (center,y-4), (center,y+4), 2)


def draw_npc(pg, s, x, y, room, t, scale=1.0, facing=1):
    """Cat archivists carry distinct lights and satchels."""
    skin = (4, 8, 9, 11, 12)[room % 5]
    draw_cat(pg, s, x, y, facing, skin, t, True, scale)
    x, y = round(x + (13 if facing > 0 else -2) * scale), round(y + 17 * scale)
    if room in (18, 26, 56, 61):
        k = max(1, round(scale))
        if room == 56:
            pg.draw.line(s, (235, 190, 138), (x - 11*k, y - 15*k), (x - 2*k, y - 15*k), 2*k)
            for cx in (x - 12*k, x - 1*k):
                pg.draw.circle(s, (69, 54, 88), (cx, y - 11*k), 3*k)
                pg.draw.circle(s, (235, 190, 138), (cx, y - 11*k), 2*k, 1)
        elif room == 61:
            pg.draw.polygon(s, (109, 180, 207), [(x-10*k,y-2*k),(x-4*k,y-5*k),(x,y-2*k),(x-4*k,y+3*k)])
            pg.draw.line(s, (207, 245, 253), (x-10*k,y-2*k), (x-4*k,y-5*k), k)
        else:
            light = (255, 223, 164) if room == 18 else (143, 224, 199)
            pg.draw.rect(s, (30, 49, 69), (x-8*k,y-2*k,8*k,5*k))
            pg.draw.line(s, light, (x-7*k,y), (x-2*k,y), k)
    shade = SKINS[skin][1]
    k = max(1, round(scale))
    hx, hy = x - 8 * k, y - 16 * k
    fabric = ((115, 188, 197), (184, 130, 101), (168, 158, 219), (131, 175, 116))[room % 4]
    if room % 2:
        pg.draw.rect(s, OUT, (hx - 6*k, hy - 4*k, 13*k, 6*k))
        pg.draw.rect(s, fabric, (hx - 4*k, hy - 4*k, 9*k, 4*k))
        pg.draw.line(s, OUT, (hx - 8*k, hy + 2*k), (hx + 8*k, hy + 2*k), k)
    else:
        pg.draw.line(s, OUT, (hx - 6*k, hy + 10*k), (hx + 6*k, hy + 10*k), 3*k)
        pg.draw.line(s, fabric, (hx - 6*k, hy + 10*k), (hx + 6*k, hy + 10*k), 2*k)
    strap = max(1, round(scale))
    shoulder = (x - round(facing * 8 * scale), y - round(4 * scale))
    pg.draw.line(s, OUT, shoulder, (x, y), strap + 1)
    pg.draw.line(s, shade, shoulder, (x, y), strap)
    if room % 3 == 0:
        pg.draw.line(s, (232, 198, 129), (x, y), (x, y + round(7 * scale)), strap)
    elif room % 3 == 1:
        pg.draw.line(s, (162, 230, 239), shoulder, (shoulder[0] + round(4 * scale), shoulder[1]), strap)
    pg.draw.circle(s, OUT, (x, y), max(3, round(4 * scale)))
    pg.draw.circle(s, shade, (x, y), max(2, round(3 * scale)))
    pg.draw.circle(s, (248, 224, 159), (x, y), max(1, round(scale * (1 if t % 48 < 32 else 2))))


def draw_cat_pickup(pg, s, x, y, t, found):
    if found:
        return
    y += round(4 * math.sin(t * .08))
    pg.draw.ellipse(s, (90, 77, 134), (x - 14, y - 16, 28, 31), 1)
    draw_cat(pg, s, x - 5, y - 8, 1, 4, t, False, .8)
    for i in range(3):
        angle = i * math.tau / 3 + t * .035
        px, py = round(x + 16 * math.cos(angle)), round(y + 18 * math.sin(angle))
        pg.draw.line(s, (255, 230, 148), (px - 2, py), (px + 2, py))
        pg.draw.line(s, (255, 230, 148), (px, py - 2), (px, py + 2))

