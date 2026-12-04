"""Cached Archive scenery and low-resolution presentation helpers."""
import math
import os

from . import palette as p

FRAME_SIZE = (640, 360)
BACKDROP_SIZE = (1280, 720)
WALL_ACCENTS = (p.BRASS, p.MAHOGANY, p.SAGE, p.ASH, p.CLOUD, p.SMOKE, p.BLOOD, p.TEAL)


def fit_frame(width, height):
    scale = min(width / FRAME_SIZE[0], height / FRAME_SIZE[1])
    if scale >= 1:
        scale = int(scale)
    return tuple(max(1, int(side * scale)) for side in FRAME_SIZE)


def build_backdrop(pg, sector, room, assets):
    """Cache the distant image, middle architecture and near foreground at HD size."""
    width, height = BACKDROP_SIZE
    draw = pg.draw
    out = pg.Surface(BACKDROP_SIZE)
    base, shadow, panel, signal, light = p.SECTORS[sector]
    out.fill(shadow)
    if assets and hasattr(pg, "BLEND_RGB_MULT"):
        try:
            image = pg.image.load(os.path.join(assets, "archive-hall.png"))
        except (OSError, pg.error):
            image = None
        if image is not None:
            far = pg.transform.smoothscale(image, (320, 180))
            far = pg.transform.smoothscale(far, BACKDROP_SIZE)
            tint = WALL_ACCENTS[sector]
            far.fill(tuple(min(255, c+82) for c in tint), special_flags=pg.BLEND_RGB_MULT)
            out.blit(far, (0, 0))

    # Recessed bays and ceiling girders stay behind playable windows.
    for x in range(-100, width, 220):
        bend = (x - width // 2) // 12
        draw.polygon(out, base, ((x, 0), (x+155, 0), (x+126+bend, 445), (x+29+bend, 445)))
        draw.line(out, WALL_ACCENTS[sector], (x+153, 0), (x+124+bend, 443), 3)
        draw.rect(out, shadow, (x+42, 93, 63, 265))
        draw.line(out, WALL_ACCENTS[sector], (x+43, 95), (x+43, 356), 2)
        for seam in (148, 268, 374):
            draw.line(out, shadow, (x+27, seam), (x+38, seam), 2)
            draw.line(out, base, (x+115, seam+1), (x+134, seam+1), 2)
        for spot in range(7):
            sx = x + 6 + (spot*43 + room*5) % 144
            sy = 28 + (spot*83 + room*13) % 396
            draw.line(out, WALL_ACCENTS[sector], (sx, sy), (sx+4, sy+11))
        for row in range(5):
            py = 119 + row * 39
            draw.line(out, WALL_ACCENTS[sector], (x+48, py), (x+96, py), 1)
            if (row + x//220 + room) % 3 == 0:
                draw.rect(out, signal, (x+51, py+5, 14, 3))

    # A bright overhead lamp makes the room direction readable at a glance.
    lamp = 360 + room * 53 % 550
    if hasattr(pg, "BLEND_RGB_ADD"):
        glow = pg.Surface((width, height))
        for i in range(10, 0, -1):
            n = 11 - i
            draw.ellipse(glow, tuple(c * n // 94 for c in light),
                         (lamp - 36*i, 26 - 7*i, 72*i, 24*i))
        out.blit(glow, (0, 0), special_flags=pg.BLEND_RGB_ADD)
    draw.line(out, panel, (lamp, 0), (lamp, 25), 2)
    draw.rect(out, p.INK, (lamp-72, 24, 144, 23))
    draw.rect(out, light, (lamp-61, 39, 122, 5))
    draw.rect(out, signal, (lamp-53, 44, 106, 2))

    # Foreground desks and cable conduits frame the play area.
    draw.polygon(out, p.INK, ((0, 578), (168, 528), (502, 558), (660, 538),
                            (1127, 549), (width, 508), (width, height), (0, height)))
    for x in range(-90, width, 186):
        y = 559 + (x * 7 + room) % 20
        draw.polygon(out, shadow, ((x, y), (x+130, y-15), (x+176, y+4), (x+42, y+19)))
        draw.line(out, WALL_ACCENTS[sector], (x+18, y+1), (x+126, y-11), 2)
        draw.rect(out, signal, (x+86, y+29, 14, 4))
        draw.lines(out, base, False, ((x+96, y+40), (x+122, y+55), (x+168, y+55)), 2)
    return out


def vignette(pg, size):
    """Bake alpha falloff once, at quarter resolution."""
    width, height = size
    mask = pg.Surface((width//4, height//4), pg.SRCALPHA)
    mw, mh = mask.get_size()
    for y in range(mh):
        for x in range(mw):
            distance = math.hypot((2*x/mw-1)*.8, (2*y/mh-1)*.8)
            if distance > .47:
                mask.set_at((x,y), (0, 0, 0, min(126, round((distance-.47)**2 * 310))))
    return pg.transform.smoothscale(mask, size)
