# -*- coding: utf-8 -*-
"""Отрисовка мира на логическую поверхность 1024x576 (без сглаживания)."""
from functools import lru_cache
import math
import os

from .npc import encounter
from . import iwbte
from .scenes import stage

from .config import W, H, TILE, FLOOR_Y, KEY_COLOR, LEVELS, ENTK_LEVEL, BOSHY_SKIN, NIKO_ROOM, NIKO_SKIN, IWBTE_EXPLORER
from .i18n import tr, TITLES, boss_name, lang
from .config import CACHE_OFFSET, EPILOGUE_ROOM, EXTENDED_ROUTE, MANIR_LEVEL, RIFTS, RIFT_ROOMS, TERRARIA_LEVEL
from .bosses import ATTACKS
from .ui_localization import ATTACK_LABELS, COLUMNS
from . import hd_scene, palette
from . import sprites as sp

PHASE_COLORS = ((83, 195, 255), (255, 182, 73), (255, 92, 151), (235, 86, 110))

class Renderer:
    def __init__(self, pg, overlay=False):
        self.pg = pg
        self.overlay = overlay
        self.assets = None
        self.fonts = {}
        for name, size, bold in (("s", 11, False), ("m", 15, False), ("b", 15, True), ("l", 28, True), ("xl", 54, True)):
            self.fonts[name] = self._font(size, bold)
        self.unicode_fonts = {name: self._unicode_font(size, bold) for name, size, bold in
                              (("s", 11, False), ("m", 15, False), ("b", 15, True), ("l", 28, True), ("xl", 54, True))}

    def _font(self, size, bold):
        pg = self.pg
        try:
            return pg.font.SysFont("segoeui,tahoma,arial,dejavusans,freesans", size, bold)
        except Exception:
            return pg.font.Font(None, size + 6)

    def _unicode_font(self, size, bold):
        """Windows CJK fonts are selected explicitly: a generic fallback renders □."""
        pg = self.pg
        candidates = (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msjh.ttc",
                      r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\simsun.ttc")
        for path in candidates:
            if os.path.exists(path):
                try:
                    return pg.font.Font(path, size)
                except Exception:
                    pass
        return self._font(size, bold)

    def _font_for(self, txt, f):
        return self.unicode_fonts[f] if any(ord(c) >= 0x2E80 for c in txt) else self.fonts[f]

    @lru_cache(maxsize=384)
    def _text_image(self, txt, f, color):
        return self._font_for(txt, f).render(txt, False, color)

    def text(self, s, txt, x, y, color=(255, 255, 255), f="m", center=False, shadow=True):
        img = self._text_image(txt, f, tuple(color))
        if center:
            x -= img.get_width() // 2
        if shadow:
            s.blit(self._text_image(txt, f, (0, 0, 0)), (x + 1, y + 1))
        s.blit(img, (x, y))
        return img.get_width()

    def wrap(self, txt, f, width):
        font = self._font_for(txt, f)
        out = []
        for para in txt.split("\n"):
            line = ""
            cjk = lang() in ("zh", "ja")
            for word in para if cjk else para.split(" "):
                t = line + word if cjk else (line + " " + word).strip()
                if font.size(t)[0] <= width or not line:
                    line = t
                else:
                    out.append(line)
                    line = word
            out.append(line)
        return out

    # ------------------------------------------------------------ фон
    def background(self, s, theme, idx=1):
        if self.overlay:
            s.fill(KEY_COLOR)
            return
        key = (theme, idx)
        if getattr(self, "_archive_wallpaper_key", None) != key:
            chapter = idx - EXTENDED_ROUTE if EXTENDED_ROUTE < idx <= EXTENDED_ROUTE + LEVELS else idx
            sector = min(7, (chapter - 1) * 8 // LEVELS) if 1 <= chapter <= LEVELS else theme % 8
            hd = hd_scene.build_backdrop(self.pg, sector, idx, self.assets)
            self._archive_wallpaper = self.pg.transform.scale(hd, (W, H))
            self._archive_wallpaper_key = key
        s.blit(self._archive_wallpaper, (0, 0))
        self.text(s, "KD", W - 39, H - 54, palette.STEEL, "s", shadow=False)

    def contact_light(self, surface, center, kind):
        pg = self.pg
        if not hasattr(pg, "SRCALPHA"):
            return
        cache = self.__dict__.setdefault("_contact_light", {})
        if kind not in cache:
            size, rgb, alpha = ((148, 78), palette.AMBER, 36) if kind == "resonator" else ((34, 12), palette.INK, 115)
            light = pg.Surface(size, pg.SRCALPHA)
            for i in range(7, 0, -1):
                width, height = [max(1, side * i // 7) for side in size]
                pg.draw.ellipse(light, (*rgb, alpha * (8-i) // 7),
                                ((size[0]-width)//2, (size[1]-height)//2, width, height))
            cache[kind] = light
        image = cache[kind]
        surface.blit(image, (round(center[0] - image.get_width()/2),
                             round(center[1] - image.get_height()/2)))

    def world_grade(self, surface, tick, distortion):
        if not hasattr(self.pg, "SRCALPHA"):
            return
        if not hasattr(self, "_vignette"):
            self._vignette = hd_scene.vignette(self.pg, (W, H))
        surface.blit(self._vignette, (0, 0))
        if distortion >= 4 and tick % 47 in (0, 1, 2):
            for i in range(3):
                x = (tick * 17 + i * 179) % (W - 108)
                y = (tick * 7 + i * 83) % (H - 42) + 26
                self.pg.draw.line(surface, palette.RED, (x, y), (x+74+i*8, y), 1)
                self.pg.draw.line(surface, palette.SKY, (x+3, y+2), (x+77+i*8, y+2), 1)

    def screen_fx(self, s, t, intense=False):
        """Optional CRT scanlines, vignette and restrained glitch ribbons."""
        if self.overlay:
            return
        pg = self.pg
        for i in range(22):
            x = (i * 149 + t // (2 + i % 4)) % W
            y = (i * 83 - t // 3) % H
            pg.draw.circle(s, (132, 185 + i % 55, 204), (x, y), 1)
        if intense and t % 163 < 2:
            for i in range(5):
                y = (t * 7 + i * 103) % H
                pg.draw.rect(s, (255, 60, 150), (0, y, W, 2))

    def crash_fx(self, s, t):
        """Brief blue-screen/glitch crash treatment; visual only, respawn logic stays instant."""
        pg = self.pg
        if t % 3:
            pg.draw.rect(s, (8, 45, 160), (0, 0, W, H))
            self.text(s, ":(", 64, 68, (255, 255, 255), "xl", shadow=False)
            self.text(s, "KITTY_MEMORY_LEAP encountered an unexpected cat-astrophe.", 64, 142,
                      (255, 255, 255), "m", shadow=False)
            self.text(s, "Collecting crash data: %d%%" % min(100, t * 6), 64, 170,
                      (230, 240, 255), "m", shadow=False)
        else:
            for i in range(13):
                y = (i * 47 + t * 9) % H
                pg.draw.rect(s, (255, 80, 190), (0, y, W, 5))

    def dialogue_panel(self, s, x, y, w, h, accent=(128, 213, 221)):
        draw = self.pg.draw
        draw.rect(s, (6, 11, 23), (x + 5, y + 6, w, h))
        draw.rect(s, (12, 21, 36), (x, y, w, h))
        draw.rect(s, (50, 74, 94), (x, y, w, h), 1)
        draw.line(s, accent, (x, y), (x + w - 1, y), 2)
        draw.line(s, accent, (x, y), (x, y + 13), 2)

    def easter_dialogue(self, s, text):
        """Small typewriter dialog used by RAM-cat easter eggs."""
        pg = self.pg
        x, y, w, h = 88, H - 108, W - 176, 70
        self.dialogue_panel(s, x, y, w, h)
        pg.draw.circle(s, (255, 117, 175), (x + 30, y + 34), 15)
        self.text(s, "=^.^=", x + 13, y + 28, (20, 20, 30), "s", shadow=False)
        self.text(s, text + ("_" if len(text) % 2 else ""), x + 60, y + 25, (244, 249, 255), "m", shadow=False)
        self.text(s, "Enter", x + w - 51, y + h - 18, (195, 227, 255), "s", shadow=False)

    def floor(self, s, level):
        pg = self.pg
        if level.floor == "pit":
            return
        if level.floor == "solid":
            pg.draw.rect(s, (21, 33, 48), (0, FLOOR_Y, W, TILE))
            pg.draw.line(s, (119, 164, 198), (0, FLOOR_Y), (W, FLOOR_Y), 2)
            pg.draw.rect(s, (35, 53, 73), (8, FLOOR_Y + 7, 106, 19))
            pg.draw.circle(s, (122, 221, 193), (19, FLOOR_Y + 16), 3)
            self.text(s, tr("memory"), 28, FLOOR_Y + 9,
                      (167, 213, 227), "s", shadow=False)
            for x in range(141, W-100, 38):
                pg.draw.line(s, (56, 71, 95), (x, FLOOR_Y+16), (x+21, FLOOR_Y+16), 2)
            self.text(s, "SYS 13:37", W - 69, FLOOR_Y+9, (167, 213, 227), "s", shadow=False)

    # ------------------------------------------------------------ мир
    def world(self, s, w, t, skin=0, effects=True, alpha=1.0):
        pg = self.pg
        L = w.level
        theme = getattr(w, "story_theme", L.theme)
        terrain = iwbte.contains(L.idx)
        dark = L.idx == iwbte.LAST and bool(w.boss and not w.boss.waiting)
        key = (theme, L.idx, dark)
        if getattr(self, "world_background_key", None) != key:
            self.world_background = pg.Surface((W, H))
            if terrain:
                self.terrain_backdrop(self.world_background, L.idx, dark)
            elif L.idx == TERRARIA_LEVEL:
                self.root_cavern(self.world_background)
            elif L.idx in RIFT_ROOMS and L.idx not in (TERRARIA_LEVEL, MANIR_LEVEL):
                self.world_background.fill((9, 8, 22))
                for i in range(12):
                    x = (L.idx * 19 + i * 97) % W
                    pg.draw.line(self.world_background, (46, 31, 83), (x, 0), (x - 150, H), 2)
                for i in range(81):
                    x, y = (i * 173 + L.idx * 29) % W, (i * 71) % H
                    pg.draw.circle(self.world_background, (60, 49, 111), (x, y), 1 + i % 3)
            else:
                self.background(self.world_background, theme, L.idx)
            self.world_background_key = key
        s.blit(self.world_background, (0, 0))
        if effects and not (terrain or self.overlay):
            for mark in range(18):
                x = (mark * 137 + t // (2 + mark % 3)) % W
                y = (mark * 97 - t // 6) % (H - 40)
                pg.draw.rect(s, palette.CREAM if mark % 4 == 0 else palette.STEEL,
                             (x, y, 3 if mark % 4 == 0 else 2, 1))
        if not terrain:
            self.floor(s, L)
        if L.idx == NIKO_ROOM:
            sp.draw_cat(pg, s, 251, FLOOR_Y - 22, skin=NIKO_SKIN, frame=t)
            self.text(s, "Нико" if lang() == "ru" else "Niko", 259, FLOOR_Y - 50, (243, 225, 169), "s", center=True)
        if L.idx == iwbte.HOUSE:
            self.terrain_person(s, 226, FLOOR_Y - 37, 1, t, True, guide=True)
            self.text(s, "Гид", 233, FLOOR_Y - 56, (246, 244, 211), "s", center=True)
            x, y = iwbte.SPAWNER_X, FLOOR_Y - 15
            pg.draw.rect(s, (24, 57, 84), (x-16, y-35, 44, 35))
            pg.draw.rect(s, (132, 218, 253), (x-16, y-35, 44, 35), 2)
            for dx in (-8, 4, 16):
                pg.draw.line(s, (88, 161, 206), (x+dx,y-34), (x+dx,y-2), 3)
        if L.idx == iwbte.FIRST and not getattr(w, "iwbte_tree_cut", False):
            x, y = iwbte.TREE_X, FLOOR_Y - 15
            pg.draw.rect(s, (114, 75, 58), (x-9, y-114, 18, 114))
            for dx, dy, radius in ((0, 0, 48), (35, 13, 30), (-40, 13, 36)):
                pg.draw.circle(s, (237, 129 + radius, 172), (x + dx, y - 116 + dy), radius)
        if terrain:
            for px, py, amount in w.pancake_drops:
                x, y = round(px), round(py + 2 * math.sin(t * .17))
                pg.draw.ellipse(s, (117, 65, 40), (x-12, y-7, 24, 16))
                pg.draw.ellipse(s, (229, 169, 80), (x-11, y-8, 22, 14))
                for dx in (-4, 4):
                    pg.draw.circle(s, (86, 47, 36), (x+dx, y-3), 1)
                pg.draw.arc(s, (117, 65, 40), (x-4, y-4, 8, 7), math.pi, math.tau, 1)
        if terrain and w.terrain_ball:
            bx, by = map(round, w.terrain_ball)
            pg.draw.circle(s, (46, 37, 46), (bx, by), iwbte.BOULDER_RADIUS)
            pg.draw.circle(s, (132, 122, 113), (bx, by), iwbte.BOULDER_RADIUS - 5)
            direction = t * .11
            pg.draw.line(s, (201, 188, 168), (bx, by),
                         (bx + round(58 * math.cos(direction)), by + round(58 * math.sin(direction))), 4)
        if terrain:
            for x, started in w.terrain_clouds.items():
                age = w.t - started
                if 0 <= age < 86:
                    self.terrain_cloud(s, x, age)
        self.draw_lesson(s, w, t)
        if effects and not terrain:
            for x, y, _, _, life, kind in w.particles:
                if kind == "glitch":
                    color = ((65, 175, 192), (186, 84, 164))[life % 2]
                    pg.draw.rect(s, color, (int(x), int(y), 3 + life // 8, 2))
        if L.cache_portal:
            x, y, _ = L.cache_portal
            radius = 19 + t // 5 % 4
            pg.draw.circle(s, (76, 80, 119), (x, y), radius + 4, 2)
            pg.draw.circle(s, (7, 9, 15), (x, y), radius)
            if (w.pcx() - x)**2 + (w.pcy() - y)**2 < 38**2:
                self.text(s, getattr(self, "control_labels", {}).get("use", "↑"), x, y - 43, (239, 228, 174), "b", center=True)
        if L.idx in RIFTS:
            x, y = L.start[0] + 67, L.start[1] + 10
            for j in range(6):
                radius = 18 + j * 4 + (t // 4 + j * 3) % 7
                pg.draw.ellipse(s, (58 + j * 23, 44 + j * 13, 121 + j * 22),
                                (x - radius, y - radius - 10, radius * 2, radius * 2 + 20), 1)
            pg.draw.line(s, (224, 203, 255), (x - 4, y - 24), (x + 5, y + 19), 2)
            self.text(s, getattr(self, "control_labels", {}).get("use", "↑"), x, y - 47, (225, 215, 255), "m", center=True)
        if L.story_item:
            (x, y), name, _, icon = L.story_item
            glow = (234, 186, 104)
            if icon == "key":
                sp.draw_key(pg, s, x, y, t)
            else:
                pg.draw.rect(s, (19, 30, 43), (x - 9, y - 7, 18, 14))
                pg.draw.rect(s, glow, (x - 9, y - 7, 18, 14), 2)
                pg.draw.line(s, glow, (x - 5, y - 1), (x + 5, y - 1))
            if (w.pcx() - x)**2 + (w.pcy() - y)**2 <= 45**2:
                use = getattr(self, "control_labels", {}).get("use", "↑")
                self.text(s, f"{name[lang() != 'ru']} · {use}", x, y - 28, glow, "s", center=True)
        npc = encounter(L.idx, lang() == "ru")
        if npc:
            x, y = L.start
            sp.draw_npc(pg, s, x - 24, y, L.idx, t)
            if abs(w.p.x - x + 24) < 52 and abs(w.p.y - y) < 42:
                key = getattr(self, "control_labels", {}).get("use", "↑")
                self.text(s, f"{npc[0]} · {key}", x + 24, y - 25, (255, 220, 122), "m", center=True)
        boss_position = None
        if w.boss and w.boss_previous:
            px, py = w.boss_previous
            dx, dy = w.boss.x - px, w.boss.y - py
            # Keep teleports instantaneous. Only the displayed sprite is interpolated.
            if abs(dx) <= 48 and abs(dy) <= 48:
                boss_position = (px + alpha * dx, py + alpha * dy)
        if w.boss and not w.boss.alive and w.boss.y < H:
            sp.draw_boss(pg, s, w.boss, t, self.fonts["s"], boss_position)
        for spike in w.press_spikes():
            sp.draw_spike(pg, s, *spike, (255, 121, 85))
        for (bx, by, bw, bh) in L.blocks:
            if by > 0 and by != FLOOR_Y and bx >= 0:
                pg.draw.rect(s, (192, 192, 192), (bx, by, bw, bh))
        for i, ps in enumerate(w.plat_state):
            if w.oneways[i][2] <= 0:
                continue
            p = ps["p"]
            if p.kind == "grass":
                x, y = int(ps["x"]), int(ps["y"])
                pg.draw.rect(s, (225, 226, 228) if dark else (111, 77, 48), (x, y, ps["w"], 38))
                pg.draw.rect(s, (252, 248, 248) if dark else (76, 182, 91), (x, y, ps["w"], 8))
                for j in range(0, ps["w"] - 8, 24):
                    pg.draw.rect(s, (177, 175, 184) if dark else (141, 98, 56), (x+j, y+14, 8, 4))
                continue
            title = (tr("err1") % (0x1000 + p.title * 37)) if p.kind == "win" else (
                tr("ad") if p.kind == "ad" else "MEMORY" if p.kind == "backdrop" else "fall.exe" if p.kind == "fall" else "SAFE" if p.kind == "shelter" else "UNSTABLE" if p.kind == "collapse" else ("EXIT.exe" if p.kind == "exit" else ("EZ HELP" if p.kind == "assist" else "Cat.exe")))
            if p.kind == "relay":
                x, y, width = int(ps["x"]), int(ps["y"]), ps["w"]
                pg.draw.rect(s, (19, 35, 51), (x, y, width, TILE))
                pg.draw.rect(s, (93, 220, 186), (x, y, width, 3))
                for dx in (10, 24, 38):
                    pg.draw.lines(s, (166, 242, 205), False,
                                  ((x + dx - 4, y + 18), (x + dx, y + 13), (x + dx + 4, y + 18)), 2)
                self.disk_window_wear(s, ps, w.t)
                continue
            if p.kind == "assist":
                x, y = int(ps["x"]), int(ps["y"])
                pg.draw.rect(s, (124, 40, 89), (x, y, ps["w"], 27))
                pg.draw.rect(s, (255, 146, 187), (x, y, ps["w"], 27), 2)
                self.text(s, "♥", x + ps["w"] // 2, y + 3, (255, 224, 238), "b", center=True)
                continue
            pg.draw.rect(s, (19, 29, 42), (int(ps["x"]) + 7, int(ps["y"]) + 8, ps["w"], 30))
            sp.draw_window(pg, s, int(ps["x"]), int(ps["y"]), ps["w"], 32, title, self.fonts["s"], p.kind)
            self.disk_window_wear(s, ps, w.t)
            if p.kind == "backdrop":
                pg.draw.line(s, (155, 162, 187), (int(ps["x"]), int(ps["y"])),
                             (int(ps["x"]) + ps["w"], int(ps["y"])), 2)
        if w.window_volley and w.boss:
            bx, by = boss_position or (w.boss.x, w.boss.y)
            cx, cy = round(bx + w.boss.w / 2), round(by + w.boss.h / 2)
            for side in (-1, 1):
                x = cx + side * (w.boss.w // 2 + 8 + (w.window_volley[0] - w.t) // 4)
                pg.draw.line(s, (240, 177, 118), (x, cy - 9), (x, cy + 9), 2)

        for born, px, py, width in w.window_shards:
            age = w.t - born
            for direction in (-1, 1):
                x = int(px + (width // 2 if direction > 0 else 0) + age * direction * (3 + width / 53))
                y = int(py - age * (3 + width / 40) + age * age * .105)
                pg.draw.polygon(s, (170, 219, 241), [(x, y), (x + width // 2, y), (x + width // 3, y + 19), (x, y + 25)])
                pg.draw.line(s, (56, 85, 156), (x + 2, y + 3), (x + max(3, width // 2 - 4), y + 3), 3)
        for i, ms in enumerate(w.movers, len(w.plat_state)):
            if w.oneways[i][2] <= 0:
                continue
            x, y = int(ms["x"]), int(ms["y"])
            sp.draw_window(pg, s, x, y, ms["w"], 32, tr("ad"), self.fonts["s"], "ad")
            self.disk_window_wear(s, ms, w.t)
            if ms.get("weight_break"):
                pg.draw.line(s, (249, 137, 125), (x + 4, y + 4), (x + ms["w"] - 5, y + 26), 2)
        for (x, y, d) in L.spikes:
            sp.draw_spike(pg, s, x, y, d)
        for tr_ in w.traps:
            if tr_["st"] < 2:
                sp.draw_spike(pg, s, tr_["x"], int(tr_["y"]), "d", (255, 120, 120) if tr_["st"] else (235, 235, 245))
        for sv in w.saves:
            sp.draw_save(pg, s, sv["x"], sv["y"], sv["active"], sv["flash"] > 0)
        for o in w.orbs:
            sp.draw_orb(pg, s, int(o["x"]), int(o["y"]), o["kind"], t, o["cd"] <= 0)
        if w.key:
            sp.draw_key(pg, s, int(w.key["x"]), int(w.key["y"]), t)
        if w.cat:
            sp.draw_cat_pickup(pg, s, int(w.cat["x"]), int(w.cat["y"]), t, w.cat["found"])
        for (x, y, k) in L.decor_cats:
            sp.draw_cat(pg, s, x - 6, y - 18, 1 if (x // 32) % 2 else -1, k, t + x)
        if w.arena_locked and terrain:
            for x in (4, W - 20):
                pg.draw.rect(s, (82, 72, 81), (x, 0, 15, H), 2)
        elif w.arena_locked:
            sp.draw_arena_barrier(pg, s, 0, 18, t)
            sp.draw_arena_barrier(pg, s, W - TILE, TILE, t, right=True)
        elif w.exit_locked:
            sp.draw_gate(pg, s, W - TILE, t)
        for e in w.enemies:
            if not e.alive:
                continue
            if e.type == "walker":
                sp.draw_walker(pg, s, int(e.x), int(e.y), e.dir, t, e.flash > 0)
            elif e.type == "eye":
                center = (int(e.x + e.w / 2), int(e.y + e.h / 2))
                pg.draw.circle(s, (68, 22, 40), center, 10)
                pg.draw.circle(s, (245, 194, 190), center, 8)
                pg.draw.circle(s, (131, 42, 105), center, 4)
                pg.draw.circle(s, (248, 243, 235), (center[0] - 1, center[1] - 2), 2)
            elif e.type in ("hopper", "cube", "slime"):
                self.terrain_enemy(s, e)
            elif e.type == "flyer":
                sp.draw_flyer(pg, s, int(e.x), int(e.y), t, e.flash > 0)
            else:
                ang = math.atan2(w.pcy() - (e.y + 12), w.pcx() - (e.x + 14))
                sp.draw_turret(pg, s, int(e.x), int(e.y), ang, e.flash > 0)
        if w.boss and w.boss.alive:
            b = w.boss
            if effects and b.flash:
                for i in range(4):
                    x = int(b.cx + math.cos(i * math.tau / 4 + t * .2) * (12 + 3 * b.flash))
                    y = int(b.cy + math.sin(i * math.tau / 4 + t * .2) * (12 + 3 * b.flash))
                    pg.draw.rect(s, (255, 73, 82), (x, y, 4, 2))
            if b.n == 21 and b.attack and b.elapsed < 0:
                if b.attack == "nail_dash":
                    endpoint = W - 86 if b.facing > 0 else 24
                    pg.draw.line(s, (213, 131, 91), (int(b.cx), FLOOR_Y - 16), (endpoint, FLOOR_Y - 16), 2)
                elif b.blink_x is not None and b.elapsed < -12:
                    pg.draw.rect(s, (169, 108, 142), (b.blink_x, FLOOR_Y - 5, b.w, 4))
            if effects and b.n == 1:
                bx, by = boss_position or (b.x, b.y)
                self.contact_light(s, (bx + b.w/2, by + b.h/2), "resonator")
            sp.draw_boss(pg, s, b, t, self.fonts["s"], boss_position)
            if effects:
                self.boss_damage_glitch(s, b, boss_position, t)
            if (effects and b.phase_effect and getattr(b, "sprite_rows", ()) and b.n != 21
                    and not hasattr(b, "art") and not hasattr(b, "phase_art") and not hasattr(b, "waiting")):
                bx, by = boss_position or (b.x, b.y)
                scan = b.h // 3 + t % max(1, b.h // 3)
                rows = [row for row in b.sprite_rows if row[1] <= scan < row[1] + row[3]]
                color = PHASE_COLORS[b.phase()]
                for offset, _, width, _ in rows:
                    inset = max(1, width // 8)
                    if width > inset * 2:
                        pg.draw.line(s, color, (int(bx + offset + inset), int(by + scan)),
                                     (int(bx + offset + width - inset), int(by + scan)), 2)

        for l in w.lasers:
            if l.get("kind") == "gas":
                x, y = l["x"], l["y"]
                if l["tel"] > 0:
                    pg.draw.rect(s, (173, 227, 91), (x, y, l["w"], l["h"]), 1)
                else:
                    for puff in range(7):
                        pg.draw.circle(s, (77 + puff * 13, 142 + puff * 10, 77),
                                       (x + 8 + puff * 5, y + 12 + (t + puff * 3) % 13), 8)
                continue
            if l["tel"] > 0:
                if (l["tel"] // 4) % 2:
                    pg.draw.rect(s, (100, 15, 45), (l["x"] - 3, l["y"] - 3, l["w"] + 6, l["h"] + 6))
                    pg.draw.rect(s, (255, 60, 60), (l["x"], l["y"], l["w"], l["h"]), 2)
            else:
                pg.draw.rect(s, (110, 15, 70), (l["x"] - 3, l["y"] - 3, l["w"] + 6, l["h"] + 6))
                pg.draw.rect(s, (255, 40, 40), (l["x"], l["y"], l["w"], l["h"]))
                pg.draw.rect(s, (255, 255, 255), (l["x"] + l["w"] // 4, l["y"] + l["h"] // 4 if l["h"] < l["w"] else l["y"],
                                                  l["w"] // 2 if l["h"] >= l["w"] else l["w"], l["h"] // 2 if l["h"] < l["w"] else l["h"]))
        if L.idx == ENTK_LEVEL and w.boss and w.boss.alive:
            self.entk_hazards(s, w.boss)
        for b in w.ebullets:
            if b.kind.startswith("prince_"):
                self.draw_prince_hazard(s, b, t)
                continue
            if b.kind.startswith("entk_"):
                x, y, r = int(b.x), int(b.y), int(b.r)
                color = {"entk_dot": (255,255,255), "entk_fire": (66,166,255),
                         "entk_saw": (192,207,222), "entk_glitch": (232,66,80)}[b.kind]
                if b.kind == "entk_saw":
                    teeth = []
                    for i in range(20):
                        angle = i * math.tau / 20 + w.t * .18
                        radius = r if i % 2 == 0 else r - 4
                        teeth.append((x + int(radius * math.cos(angle)), y + int(radius * math.sin(angle))))
                    pg.draw.polygon(s, color, teeth)
                    pg.draw.circle(s, (43,48,64), (x,y), 4)
                elif b.kind == "entk_glitch":
                    for i, width in enumerate((r, 2*r, r + 4, r + 2)):
                        pg.draw.rect(s, (248, 103, 158) if i % 2 else (170, 72, 209),
                                     (x - width // 2, y - r + 5 * i, width, 4))
                else:
                    pg.draw.circle(s, color, (x,y), r)
                    if b.kind == "entk_fire":
                        pg.draw.circle(s, (183,234,255), (x,y), r - 5)
                continue
            if b.kind in ("infection", "infection_ball"):
                x, y, r = int(b.x), int(b.y), int(b.r)
                pg.draw.circle(s, (103, 39, 28), (x, y), r + 2)
                pg.draw.circle(s, (250, 141, 66), (x, y), r)
                pg.draw.circle(s, (255, 226, 140), (x - 2, y - 2), max(2, r // 3))
            elif b.kind in ("falling_window", "thrown_window"):
                sp.draw_window(pg, s, int(b.x) - 16, int(b.y) - 12, 37, 23, "!", self.fonts["s"], "ad")
            elif b.kind == "glass":
                x, y = int(b.x), int(b.y)
                pg.draw.polygon(s, (193, 236, 255), [(x - 9, y - 8), (x + 10, y - 5), (x + 6, y + 9), (x - 3, y + 6)])
            elif b.kind == "spike":
                pg.draw.polygon(s, (255, 230, 230), [(b.x - 7, b.y - 9), (b.x + 7, b.y - 9), (b.x, b.y + 10)])
                pg.draw.polygon(s, (20, 20, 30), [(b.x - 7, b.y - 9), (b.x + 7, b.y - 9), (b.x, b.y + 10)], 1)
            elif b.kind in ("wave", "wave_white"):
                x, y, r = round(b.x), round(b.y), round(b.r)
                accent = (133, 213, 255) if b.kind == "wave_white" else (246, 108, 188)
                if effects:
                    for trail in (3, 2, 1):
                        point = round(x - b.vx * trail), round(y - b.vy * trail)
                        pg.draw.circle(s, tuple(c // (trail + 1) for c in accent), point, max(2, r - trail), 1)
                pg.draw.circle(s, (28, 38, 64), (x, y), r)
                pg.draw.circle(s, (250, 246, 255) if b.bounce else accent, (x, y), r, 2)
                spin = t * .23
                for i in range(3):
                    angle = spin + i * math.tau / 3
                    tip = (round(x + (r - 3) * math.cos(angle)), round(y + (r - 3) * math.sin(angle)))
                    pg.draw.line(s, accent, (x, y), tip, 1)
                pg.draw.circle(s, (241, 247, 255), (x, y), 2)
            elif b.kind == "memory":
                pg.draw.circle(s, (26, 20, 65), (int(b.x), int(b.y)), int(b.r) + 4)
                pg.draw.circle(s, (183, 93, 255), (int(b.x), int(b.y)), int(b.r) + 1)
                pg.draw.rect(s, (255, 220, 255), (int(b.x) - 2, int(b.y) - 2, 4, 4))
            elif b.kind == "save":
                pg.draw.circle(s, (16, 34, 58), (int(b.x), int(b.y)), int(b.r) + 4)
                pg.draw.circle(s, (80, 239, 255), (int(b.x), int(b.y)), int(b.r) + 1)
                pg.draw.circle(s, (255, 255, 255), (int(b.x) - 2, int(b.y) - 2), 2)
            else:
                pg.draw.circle(s, (20, 0, 30), (int(b.x), int(b.y)), int(b.r) + 2)
                pg.draw.circle(s, (255, 90, 120), (int(b.x), int(b.y)), int(b.r))
                pg.draw.circle(s, (255, 255, 255), (int(b.x) - 1, int(b.y) - 1), max(1, int(b.r) // 3))
        for b in w.pbullets:
            if w.player_skin == NIKO_SKIN:
                x, y = int(b[0]) + 5, int(b[1]) + 4
                pg.draw.polygon(s, (255, 195, 59), [(x-6,y),(x,y-6),(x+6,y),(x,y+6)])
                pg.draw.circle(s, (255, 252, 187), (x, y), 2)
                continue
            pg.draw.rect(s, (120, 75, 15), (int(b[0]) - 5, int(b[1]), 12, 4))
            pg.draw.rect(s, (30, 30, 30), (int(b[0]) - 1, int(b[1]) - 1, 8, 6))
            pg.draw.rect(s, (255, 240, 80), (int(b[0]), int(b[1]), 6, 4))
        if w.alive:
            p = w.p
            # Cyan after-image communicates speed without obscuring precision hitboxes.
            if not terrain and (abs(p.vx) > 1.0 or not p.on_ground):
                for i in range(3):
                    gx = int(p.x - p.facing * (6 + i * 5))
                    gy = int(p.y + 10 + i * 2)
                    pg.draw.rect(s, (35, 110 + i * 25, 180 + i * 18), (gx, gy, 5, 8))
            if terrain and w.player_skin == IWBTE_EXPLORER:
                self.terrain_person(s, int(p.x), int(p.y), p.facing, t if p.vx else 0, p.on_ground)
            elif w.player_skin == BOSHY_SKIN and hasattr(self, "boshy_art"):
                self.draw_boshy(s, int(p.x) - 3, int(p.y) + 3, 18, 18, p.facing)
            else:
                if effects and p.on_ground:
                    self.contact_light(s, (p.x+6, p.y+22), "shadow")
                sp.draw_cat(pg, s, int(p.x), int(p.y), p.facing, w.player_skin, t if p.vx else 0, p.on_ground)
        cols = {"p": (255, 255, 255), "e": (255, 160, 40), "b": (255, 230, 80), "c": (255, 150, 200), "disk": (139, 208, 252)}
        for q in w.particles:
            if q[5] == "glitch":
                continue
            if q[5] in ("phase1", "phase2"):
                if effects:
                    color = PHASE_COLORS[int(q[5][-1])]
                    pg.draw.rect(s, color, (int(q[0]), int(q[1]), 2 + q[4] // 12, 2))
                continue
            pg.draw.rect(s, cols.get(q[5], (255, 255, 255)), (int(q[0]), int(q[1]), 3, 3))
        if terrain:
            self.text(s, f"Блинчики: {getattr(w, 'iwbte_pancakes', 0)}", 25, 38, (255, 233, 142), "b")
            if dark and w.boss.t < 8:
                s.fill((253, 250, 254))
            elif dark and w.boss.alive and w.boss.split:
                if not hasattr(self, "_split_frame"):
                    self._split_frame = pg.Surface((W, H))
                    self._split_view = pg.Surface((W // 2, H // 2))
                self._split_frame.blit(s, (0, 0))
                pg.transform.scale(self._split_frame, (W // 2, H // 2), self._split_view)
                s.fill((11, 9, 15))
                s.blit(self._split_view, (0, H // 4))
                s.blit(self._split_view, (W // 2, H // 4))
                pg.draw.line(s, (228, 223, 229), (W // 2, 0), (W // 2, H), 3)
        elif effects:
            self.screen_fx(s, t, bool(w.boss and w.boss.alive) or L.idx >= 55)
            if w.distortion:
                for i in range(min(100, 15 * w.distortion)):
                    y = (t * (2 + i % 4) + i * 95) % H
                    if (t // 4 + i * 13) % 37 < min(20, w.distortion * 2):
                        x = (i * 211 + t * 3) % W
                        pg.draw.rect(s, (112, 55, 132) if i % 2 else (48, 140, 151), (x, y, 20 + i * 23 % 223, 2 + i % 4))
            if not w.alive and w.dead_t < 16:
                self.crash_fx(s, w.dead_t)
        if terrain:
            self.terrain_hud(s, w)
        else:
            self.hud(s, w, t)

    def draw_prince_hazard(self, s, bullet, tick):
        pg = self.pg
        x, y, r = round(bullet.x), round(bullet.y), bullet.r
        if bullet.kind == "prince_knife":
            angle = tick * .22
            dx, dy = round(r * math.cos(angle)), round(r * math.sin(angle))
            pg.draw.line(s, (224, 224, 235), (x-dx, y-dy), (x+dx, y+dy), 5)
            pg.draw.line(s, (127, 79, 87), (x-dx, y-dy), (x-dx//3, y-dy//3), 8)
        elif bullet.kind == "prince_needle":
            pg.draw.line(s, (241, 238, 230), (x+10, y-3), (x-13, y+3), 3)
            pg.draw.rect(s, (115, 196, 159), (x-4, y-4, 13, 7), 2)
        elif bullet.kind == "prince_bottle":
            pg.draw.rect(s, (115, 181, 137), (x-6, y-5, 12, 14), border_radius=2)
            pg.draw.rect(s, (202, 228, 213), (x-3, y-9, 6, 6))
        elif bullet.kind == "prince_cloud":
            for dx, dy in ((0, 0), (-13, -4), (13, -4)):
                pg.draw.circle(s, (211, 221, 241), (x + dx, y + dy), 15)
        else:
            pg.draw.polygon(s, (196, 35, 63), ((x, y-r), (x+r, y+4), (x+r//2, y+r),
                                             (x-r//2, y+r), (x-r, y+4)))

    def terrain_person(self, s, x, y, facing, tick, grounded, guide=False):
        pg = self.pg
        swing = round(3 * math.sin(tick * .38)) if grounded else 2
        coat = (141, 93, 52) if guide else (35, 87, 100)
        belt = (239, 177, 82)
        pg.draw.rect(s, (22, 32, 44), (x-3, y+5, 18, 14))
        pg.draw.rect(s, coat, (x-2, y+7, 16, 11))
        pg.draw.rect(s, belt, (x-2, y+15, 16, 2))
        pg.draw.rect(s, (237, 200, 156), (x+1, y+1, 11, 8))
        pg.draw.rect(s, (77, 51, 53) if guide else (71, 114, 106), (x-2, y-1, 17, 4))
        pg.draw.rect(s, (28, 27, 38), (x+7+facing*2, y+4, 2, 2))
        pg.draw.rect(s, (34, 30, 43), (x+swing, y+18, 6, 4))
        pg.draw.rect(s, (34, 30, 43), (x+7-swing, y+18, 6, 4))

    def terrain_enemy(self, s, e):
        pg = self.pg
        x, y = round(e.x), round(e.y)
        color = (245, 227, 181) if e.flash else {"slime": (75, 169, 236),
                "hopper": (187, 124, 54), "cube": (151, 81, 74)}[e.type]
        box = (x, y, e.w, e.h)
        if e.type == "cube":
            pg.draw.rect(s, (42, 27, 31), box)
            pg.draw.rect(s, color, (x+3, y+3, e.w-6, e.h-6))
            pg.draw.line(s, (236, 179, 123), (x+4,y+4), (x+e.w-5,y+4), 3)
            pg.draw.line(s, (65, 35, 43), (x+9,y+33), (x+39,y+33), 4)
        else:
            pg.draw.ellipse(s, (40, 54, 72), box)
            pg.draw.ellipse(s, color, (x+2, y+2, e.w-4, e.h-4))
        eye_y = y + e.h // 3
        for dx in (e.w // 3, 2*e.w // 3):
            pg.draw.rect(s, (247, 241, 238), (x+dx-2, eye_y, 4, 5))
            pg.draw.rect(s, (25, 30, 47), (x+dx, eye_y+2, 2, 3))

    def terrain_cloud(self, s, x, age):
        pg = self.pg
        if age < 21:
            pg.draw.line(s, (245, 203, 121), (x-35, 120), (x-35, FLOOR_Y-20), 2)
        y = 55 + min(1, age / 22) * 317
        for i in range(8):
            px = x-16 + 20*i
            py = round(y + math.sin(age*.17 + i*.8)*16)
            pg.draw.circle(s, (64, 69, 92) if age >= 21 else (192, 204, 223),
                           (px, py), 15 + i%3*8)

    def terrain_hud(self, s, w):
        pg = self.pg
        self.text(s, f"IWBTE · {w.level.idx - iwbte.FIRST + 1}", 20, 10, (247, 235, 206), "b")
        if w.arena_locked:
            b = w.boss
            left, top, width = 270, 19, 484
            pg.draw.rect(s, (34, 23, 37), (left, top, width, 15), border_radius=6)
            fill = max(0, round((width - 6)*b.hp/b.maxhp))
            if fill:
                pg.draw.rect(s, (218, 103, 113), (left+3, top+3, fill, 9), border_radius=3)
            pg.draw.rect(s, (217, 180, 139), (left, top, width, 15), 2, border_radius=6)
            self.text(s, b.display_name, W//2, 39, (249, 218, 188), "b", center=True)
        if not w.alive and w.dead_t > 10:
            self.text(s, tr("fatal"), W//2, 235, (249, 209, 157), "xl", center=True)
            key = getattr(self, "control_labels", {}).get("restart", "R")
            self.text(s, tr("fatal_hint").format(key=key), W//2, 302, (245, 235, 216), "m", center=True)

    def terrain_backdrop(self, s, room, dark):
        pg = self.pg
        if dark:
            s.fill((10, 8, 14))
            for x in (24, 53, W - 25, W - 54):
                for y in range(0, H, 25):
                    pg.draw.ellipse(s, (115, 108, 126), (x - 6, y, 12, 27), 2)
            return
        s.fill((99, 164, 222))
        for layer, tint in enumerate(((95, 155, 181), (65, 138, 108), (48, 113, 80))):
            points = [(x, round(275 + layer * 63 + 48 * math.sin(x * .008 + layer)))
                      for x in range(0, W + 1, 16)]
            pg.draw.polygon(s, tint, points + [(W, H), (0, H)])
        for i in range(12):
            x = i * 139 % W
            y = FLOOR_Y - 130 - i * 23 % 45
            pg.draw.rect(s, (105, 77, 48), (x-7, y, 14, FLOOR_Y - y))
            pg.draw.circle(s, (65, 137, 71), (x, y), 24 + i % 4 * 7)
        if room == iwbte.HOUSE:
            pg.draw.rect(s, (137, 91, 63), (123, 332, 255, 191))
            for y in range(350, 523, 13):
                pg.draw.line(s, (173, 120, 76), (124, y), (377, y))
            pg.draw.polygon(s, (95, 53, 56), ((105, 341), (251, 257), (396, 341)))
            pg.draw.rect(s, (69, 49, 51), (190, 406, 74, 117))
        for i in range(35):
            x = (72 + i * 67) % W
            y = FLOOR_Y - 23 - i * 11 % 6
            pg.draw.line(s, (65, 143, 75), (x, y), (x, FLOOR_Y - 13), 2)
            pg.draw.circle(s, ((241, 150, 177), (248, 219, 126))[i % 2], (x, y), 3)

    def boss_damage_glitch(self, surface, boss, position, tick):
        loss = max(0.0, min(1.0, 1 - boss.hp / max(1, boss.maxhp)))
        count = int(loss * 14)
        if not count:
            return
        bx, by = position or (boss.x, boss.y)
        dx, dy = round(bx - boss.x), round(by - boss.y)
        # Work within the painted collision bands so marks move with the sprite.
        boxes = tuple(boss.hurtboxes())
        colors = ((97, 233, 226), (220, 88, 167), (20, 16, 38))
        for i in range(count):
            seed = i * 73 + (tick // 4) * 31
            if not boxes:
                break
            x, y, w, h = boxes[seed % len(boxes)]
            if w < 6 or h < 2:
                continue
            offset = 2 + (seed * 3) % max(1, int(w) - 5)
            length = min(int(w) - offset - 1, 4 + int(loss * 13) + seed % 5)
            self.pg.draw.rect(surface, colors[(seed + i) % 3],
                              (int(x) + dx + offset, int(y) + dy + 1, length, min(2, int(h) - 1)))

    def disk_window_wear(self, surface, window, tick):
        damage = window.get("disk_damage", 0)
        if not damage:
            return
        x, y, width = int(window["x"]), int(window["y"]), window["w"]
        color = (255, 211, 164) if window.get("disk_flash", 0) > tick else (195, 121, 136)
        hp = window["durability"]
        for i in range(min(9, max(1, damage * 10 // hp))):
            px = x + 5 + (i + 1) * (width - 10) // 10
            py = y + 16 + (i % 3) * 3
            self.pg.draw.line(surface, color, (px, py), (px - 2, py + 5), 1)
        self.pg.draw.rect(surface, color, (x + 4, y + 29, max(1, (width - 8) * (hp - damage) // hp), 1))

    def draw_boshy(self, s, x, y, width, height, facing=1):
        key = (width, height, facing)
        if not hasattr(self, "boshy_sizes"):
            self.boshy_sizes = {}
        if key not in self.boshy_sizes:
            art = self.boshy_art.subsurface(self.boshy_art.get_bounding_rect())
            self.boshy_sizes[key] = self.pg.transform.scale(art, key[:2])
            if facing < 0:
                self.boshy_sizes[key] = self.pg.transform.flip(self.boshy_sizes[key], True, False)
        s.blit(self.boshy_sizes[key], (x, y))

    def entk_hazards(self, s, boss):
        pg = self.pg
        for x, y, _ in boss.black_orbs:
            pg.draw.circle(s, (192,92,237), (x,y), 15)
            pg.draw.circle(s, (10,7,22), (x,y), 12)
        if boss.helper and hasattr(self, "entk_helper"):
            x, y = boss.helper
            s.blit(self.entk_helper, (x-20, y-20))
        if boss.chaser:
            x, y, fuse = boss.chaser
            x, y = int(x), int(y)
            pg.draw.rect(s, (238,249,167) if fuse and fuse % 8 < 4 else (87,193,103), (x-11,y-14,22,28))
            for dx in (-6, 3):
                pg.draw.rect(s, (22,55,34), (x+dx,y-8,4,4))
            pg.draw.rect(s, (22,55,34), (x-3,y,6,4))
            if fuse:
                pg.draw.circle(s, (253,166,78), (x,y), 62, 1)
        if boss.glitch:
            x, y = boss.glitch
            for i, width in enumerate((16, 29, 21, 12)):
                pg.draw.rect(s, (123, 241, 249) if i % 2 else (231, 138, 255),
                             (x - width // 2 + (boss.tick + i) % 4, y - 10 + i * 5, width, 4))

    def draw_lesson(self, s, w, tick):
        pg = self.pg
        level = w.level
        if level.lesson_preview:
            x, y = level.lesson_preview
            age = tick % 110
            pg.draw.rect(s, (17, 29, 51), (x - 58, y - 28, 142, 89))
            pg.draw.rect(s, (100, 168, 211), (x - 58, y - 28, 142, 89), 1)
            self.text(s, tr("preview"), x + 11, y - 24, (143, 207, 230), "s", center=True)
            if level.lesson == "popup":
                pg.draw.line(s, (136, 166, 191), (x - 29, y + 40), (x + 51, y + 40), 2)
                if age > 47:
                    sp.draw_spike(pg, s, x - 6, y + 8, "u", (247, 167, 103))
            elif level.lesson == "collapse":
                if age < 57:
                    pg.draw.rect(s, (226, 157, 100) if age > 35 else (129, 177, 206), (x - 23, y + 30, 64, 9))
            else:
                dx = int(24 * math.sin(age * math.tau / 110)) if level.lesson == "mover" else 0
                dy = min(44, max(0, age - 37) * 2) if level.lesson == "falling_window" else 26
                pg.draw.rect(s, (104, 158, 214), (x + dx - 19, y + dy - 4, 55, 16))
        if level.lesson == "popup" and w.lesson_ticks == 0:
            x, y = level.lesson_trap
            sp.draw_spike(pg, s, x, y, "u", (247, 167, 103))

    def hud(self, s, w, t, run=None, meta=None):
        L = w.level
        # Keep the campaign length mysterious; only the current screen is shown.
        name = (tr("memory_archive")) if not L.secret else tr("secret_title")
        if L.idx == EPILOGUE_ROOM:
            name = tr("last_checkpoint")
        elif L.idx > CACHE_OFFSET:
            name = tr("secret_cache")
        elif L.idx == MANIR_LEVEL:
            name = tr("vessel_hall")
        elif L.idx == TERRARIA_LEVEL:
            name = tr("beneath_roots")
        elif L.idx in RIFT_ROOMS and L.idx not in (TERRARIA_LEVEL, MANIR_LEVEL):
            name = tr("missing_memory")
        if L.idx == ENTK_LEVEL:
            name = tr("secret_room")
        label = getattr(w, "episode_label", None) or f"{name} · {getattr(self, 'completion', 0)}%"
        self.text(s, label, 8, 4, (255, 255, 255), "b")
        if w.key_taken:
            sp.draw_key(self.pg, s, self.fonts["b"].size(label)[0] + 28, 12, 0)
        if w.arena_locked:
            b = w.boss
            self.pg.draw.rect(s, (0, 0, 0), (212, 28, 600, 14))
            color = PHASE_COLORS[b.phase()]
            hp_color = (255, 119, 111) if b.flash else (210, 47, 66)
            self.pg.draw.rect(s, hp_color, (214, 30, int(596 * b.hp / float(b.maxhp)), 10))
            for threshold in ((.20, .40, .70) if b.n == 21 else (.33, .66)):
                x = 214 + int(596 * threshold)
                self.pg.draw.line(s, (245, 245, 255), (x, 29), (x, 41), 2)
            self.text(s, getattr(b, "display_name", boss_name(b.n)), 512, 44, (255, 220, 220), "s", center=True)
            phase_label = tr("phase")
            phase_text = str(b.act) if L.idx == ENTK_LEVEL else f"{b.phase() + 1}/{4 if b.n == 21 else 3}"
            self.text(s, f"{phase_label} {phase_text}", 806, 44, color, "s", center=True)
            if b.attack in ATTACKS:
                labels = (*ATTACKS[b.attack], *ATTACK_LABELS[b.attack])
                attack = labels[COLUMNS.index(lang())]
                self.text(s, f"! {attack}", 512, 61, (255, 224, 128), "b", center=True)
        if not w.alive and w.dead_t > 10:
            self.text(s, tr("fatal"), W // 2, H // 2 - 50, (255, 40, 40), "xl", center=True)
            self.text(s, tr("fatal_hint").format(key=getattr(self, "control_labels", {}).get("restart", "R")), W // 2, H // 2 + 12, (255, 255, 255), "m", center=True)
        if L.idx == 1 and t < 400:
            names = getattr(self, "control_labels", {})
            hint = tr("hint_controls")
            if names:
                hint = (f'{names["left"]} / {names["right"]} — ' + (tr("move"))
                        + f'   {names["jump"]} — ' + (tr("jump"))
                        + f'   {names["shoot"]} — ' + (tr("shoot")))
            self.text(s, hint, W // 2, FLOOR_Y - 26, (255, 255, 255), "m", center=True)

    def hud_stats(self, s, deaths, tm, cats):
        m = int(tm // 60)
        txt = "%s %d  %s %d:%02d  %s %d/16" % (tr("deaths"), deaths, tr("time"), m, int(tm % 60), tr("cats"), cats)
        wd = self.fonts["b"].size(txt)[0]
        self.text(s, txt, W - wd - 8, 4, (255, 255, 255), "b")

    def root_cavern(self, s):
        pg = self.pg
        for y in range(H):
            pg.draw.line(s, (9 + y // 38, 20 + y // 14, 35 + y // 20), (0, y), (W, y))
        for layer in range(3):
            edge = [(x, 260 + layer * 65 + int(55 * math.sin(x / 110 + layer)) +
                     int(26 * math.sin(x / 26 + layer))) for x in range(0, W + 1, 16)]
            pg.draw.polygon(s, (20 + layer * 7, 43 + layer * 8, 57 + layer * 5), [(0, H), *edge, (W, H)])
        for i in range(17):
            x = i * 65
            tip = 65 + (i * 47) % 151
            pg.draw.polygon(s, (15, 30, 42), [(x - 25, 0), (x + 27, 0), (x + 14, tip), (x - 5, tip // 2)])
        for i in range(41):
            pg.draw.circle(s, (86, 165, 141), ((i * 127 + 32) % W, 130 + (i * 73) % 355), 1 + i % 2)

    def arena_camera(self, screen, focus_x, remaining):
        """Push the camera towards the landing point, then settle before play."""
        pg = self.pg
        if not hasattr(self, "_arena_frame"):
            self._arena_frame = pg.Surface((W, H))
        zoom = min(1.0, remaining / 28, max(0, 145 - remaining) / 42) * .17
        width, height = round(W * (1 + zoom)), round(H * (1 + zoom))
        self._arena_frame.blit(screen, (0, 0))
        scale = getattr(pg.transform, "smoothscale", pg.transform.scale)
        frame = scale(self._arena_frame, (width, height))
        offset = round((width - W) * min(.9, max(.1, focus_x / W)))
        screen.blit(frame, (-offset, -(height - H) // 2))

    def cinematic(self, s, title, line, tick, ending):
        pg = self.pg
        if ending:
            center = stage(pg, s, (122, 169, 236), tick / 50)
            sp.draw_cat(pg, s, center - 12, 340 - min(45, tick // 6), frame=tick, scale=3.0)
            for i in range(32):
                x = (i * 151 + tick * (1 + i % 3)) % W
                y = (i * 83 - tick // 3) % H
                pg.draw.circle(s, (52 + i * 3, 113, 170), (x, y), 1 + i % 3)
            self.text(s, title, W // 2, 163, (215, 230, 255), "xl", center=True)
            for i, text in enumerate(self.wrap(line, "m", 700)):
                self.text(s, text, W // 2, 277 + i * 25, (182, 212, 232), "m", center=True)
        else:
            pg.draw.rect(s, (12, 15, 28), (0, 0, W, 82))
            self.dialogue_panel(s, 65, H - 102, W - 130, 83)
            self.text(s, title, W // 2, H - 80, (241, 224, 247), "b", center=True)
            self.text(s, line, W // 2, H - 54, (131, 202, 227), "s", center=True)
        self.text(s, "Enter / S", W - 157, H - 38, (163, 191, 218), "s")

    def room_loading(self, s, tick):
        s.fill((12, 19, 34))
        label = tr("room_loading")
        self.text(s, label, W // 2, H // 2 - 28, (176, 228, 238), "l", center=True)
        for i in range(12):
            color = (115, 227, 247) if (tick // 2 - i) % 12 < 3 else (40, 65, 92)
            self.pg.draw.rect(s, color, (W // 2 - 104 + i * 18, H // 2 + 15, 12, 3))

    def transition(self, s, k):
        """k от 0 до 1 и обратно: шторка из окон."""
        pg = self.pg
        n = int(k * 18)
        for i in range(n):
            pg.draw.rect(s, (82, 219, 227) if i % 2 else (167, 85, 152),
                         ((i * 183) % W, (i * 137) % H, 40 + i * 11, 2 + i % 4))

    def loading(self, s, prog, label, t):
        """Окно «Загрузка библиотек» с сегментным прогресс-баром в стиле Windows."""
        pg = self.pg
        self.background(s, 0, 1)
        x, y, w, h = (W - 560) // 2, 170, 560, 220
        sp.draw_window(pg, s, x, y, w, h, tr("loading_title"), self.fonts["b"], "win")
        sp.draw_cat(pg, s, x + 24 + int(prog * 440), y + 36, 1, 0, t, True, 1.0)
        self.text(s, "%s %s" % (tr("loading_dl"), label), x + 24, y + 92, (0, 0, 0), "m", shadow=False)
        bx, by, bw, bh = x + 24, y + 120, w - 48, 30
        pg.draw.rect(s, (255, 255, 255), (bx, by, bw, bh))
        pg.draw.rect(s, (60, 60, 60), (bx, by, bw, bh), 2)
        seg, gap = 14, 3
        n = int((bw - 8) // (seg + gap) * prog)
        for i in range(n):
            c = (0, 0, 160 + (i * 3) % 60)
            pg.draw.rect(s, c, (bx + 4 + i * (seg + gap), by + 4, seg, bh - 8))
        self.text(s, "%d%%" % int(prog * 100), x + w // 2, by + bh + 12, (0, 0, 0), "b", center=True, shadow=False)
        self.text(s, tr("loading_hint"), x + w // 2, y + h - 30, (90, 90, 90), "s", center=True, shadow=False)


