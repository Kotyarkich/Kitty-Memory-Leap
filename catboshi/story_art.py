"""Layered sprite art for the tape-era cutscenes."""
import math


def draw_tape(pg, surface, x, y, tick):
    pg.draw.ellipse(surface, (13, 17, 31), (x-107,y+49,214,24))
    pg.draw.polygon(surface, (37, 49, 70), [(x-103,y-61),(x+103,y-61),(x+116,y-45),(x+116,y+50),
                                          (x+101,y+60),(x-101,y+60),(x-116,y+47),(x-116,y-45)])
    pg.draw.rect(surface, (124, 148, 173), (x-105,y-50,210,80), 2)
    pg.draw.rect(surface, (190, 137, 100), (x-96,y-44,192,11))
    pg.draw.rect(surface, (18, 24, 44), (x-95,y-27,190,45))
    for offset in (-57, 57):
        pg.draw.circle(surface, (81, 76, 98), (x+offset,y-3), 27)
        pg.draw.circle(surface, (215, 180, 134), (x+offset,y-3), 19, 2)
        for spoke in range(3):
            a = spoke * math.tau / 3 + tick * .061
            end = x+offset+round(math.cos(a)*15), y-3+round(math.sin(a)*15)
            pg.draw.line(surface, (213, 176, 147), (x+offset,y-3), end, 3)
    points = [(x-53+i*7, y+36 + round(4*math.sin(i*.6-tick*.09))) for i in range(16)]
    for a, b in zip(points, points[1:]):
        pg.draw.line(surface, (217, 171, 123), a, b, 2)


def draw_core(pg, surface, x, y, tick, softened=False):
    glow = (112, 176, 231) if softened else (232, 119, 153)
    bob = round(5 * math.sin(tick*.06))
    y += bob
    shell = [(x,y-54),(x+42,y-35),(x+54,y),(x+37,y+43),(x,y+54),
             (x-43,y+35),(x-50,y-1),(x-36,y-36)]
    pg.draw.polygon(surface, (27, 35, 59), shell)
    pg.draw.polygon(surface, glow, shell, 2)
    pg.draw.polygon(surface, (70, 77, 111), [(x,y-45),(x+32,y-28),(x+18,y-16),(x-23,y-24)])
    pg.draw.ellipse(surface, (11, 14, 28), (x-34,y-17,68,36))
    pg.draw.ellipse(surface, glow, (x-22,y-9,44,20), 2)
    pg.draw.circle(surface, (244, 226, 225), (x+round(7*math.sin(tick*.04)),y+1), 5)
    for i in range(4):
        px, py = x - 50 + (tick*(2+i) + i*26)%100, y+61 + i*6
        pg.draw.line(surface, tuple(c//2 for c in glow), (px,py), (px+13-i*2,py))


def draw_witness(pg, surface, x, y, tick, first=False):
    color = (238, 192, 140) if first else (164, 184, 235)
    shade = tuple(c//2 for c in color)
    for layer in range(3, -1, -1):
        dx = layer*8 + round(math.sin(tick*.045+layer)*3)
        dy = -layer*4
        ox, oy = x+dx, y+dy
        head = [(ox-37,oy-4),(ox-34,oy-48),(ox-10,oy-31),(ox+12,oy-31),
                (ox+32,oy-47),(ox+39,oy-5),(ox+29,oy+20),(ox,oy+26),(ox-29,oy+18)]
        pg.draw.polygon(surface, shade if layer else (24, 35, 60), head, 1 if layer else 0)
        if not layer:
            pg.draw.polygon(surface, color, head, 2)
            pg.draw.line(surface, color, (ox-20,oy-10), (ox-10,oy-10), 3)
            pg.draw.line(surface, color, (ox+10,oy-10), (ox+20,oy-10), 3)
            pg.draw.line(surface, color, (ox-11,oy+35), (ox+17,oy+37), 5)
    if first:
        pg.draw.rect(surface, (92, 64, 45), (x-35,y+39,74,25))
        pg.draw.rect(surface, color, (x-35,y+39,74,25), 1)
        pg.draw.circle(surface, (241, 112, 108), (x+25,y+51), 3 if tick%38 < 22 else 1)


def draw_echo(pg, surface, x, y, tick, accent):
    """A distant signal assembles into a cat with one antenna."""
    y += round(5 * math.sin(tick / 15))
    for offset in (0, 19, 38):
        radius = 13 + (tick + offset) % 57
        glow = tuple(max(16, value * (70 - radius) // 102) for value in accent)
        pg.draw.ellipse(surface, glow, (x - radius, y - radius // 2, 2 * radius, radius), 1)
    outline = (42, 46, 77)
    pg.draw.polygon(surface, outline, ((x-27, y+19), (x-29, y-26), (x-11, y-14),
                                      (x+14, y-15), (x+27, y-23), (x+26, y+19)))
    pg.draw.line(surface, accent, (x+16, y-14), (x+25, y-37), 2)
    pg.draw.circle(surface, accent, (x+25, y-37), 3)
    for direction in (-1, 1):
        pg.draw.rect(surface, accent, (x+direction*12-2, y-1, 4, 6))
    if tick % 31 < 5:
        pg.draw.line(surface, accent, (x-33, y+9), (x+33, y+9), 2)
