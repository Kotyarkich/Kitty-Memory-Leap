# -*- coding: utf-8 -*-
"""Меню в виде окон-ошибок Windows 98."""
from .config import W, H, VERSION, BOSHY_SKIN, IWBTE_EXPLORER, TITLE
from . import sprites as sp


class Item:
    def __init__(self, label, act=None, adj=None):
        self.label, self.act, self.adj = label, act, adj

    def text(self):
        return self.label() if callable(self.label) else self.label


class Menu:
    def __init__(self, title, text="", items=None, w=440, icon="x", on_back=None, y=None, x=None):
        self.title, self.text, self.items = title, text, items or []
        self.w, self.icon, self.on_back, self.y = w, icon, on_back, y
        self.sel = 0
        self.x = x

    def key(self, name):
        n = len(self.items)
        if name == "up" and n:
            self.sel = (self.sel - 1) % n
            return "move"
        if name == "down" and n:
            self.sel = (self.sel + 1) % n
            return "move"
        it = self.items[self.sel] if n else None
        if name in ("left", "right") and it and it.adj:
            it.adj(-1 if name == "left" else 1)
            return "move"
        if name == "ok" and it and it.act:
            it.act()
            return "ok"
        if name == "back" and self.on_back:
            self.on_back()
            return "ok"
        return None

    def draw(self, R, s):
        pg = R.pg
        lines = R.wrap(self.text, "m", self.w - 100) if self.text else []
        body = max(54, len(lines) * 19 + 28)
        h = 44 + body + len(self.items) * 38 + 30
        x = self.x if self.x is not None else (W - self.w) // 2
        y = self.y if self.y is not None else max(18, (H - h) // 2)
        R.dialogue_panel(s, x, y, self.w, h)
        pg.draw.rect(s, (22, 39, 61), (x + 2, y + 3, self.w - 4, 36))
        R.text(s, self.title.upper(), x + 24, y + 10, (242, 249, 255), "b", shadow=False)
        cx, cy = x + 38, y + 58
        col = {"x": (255, 71, 110), "i": (65, 210, 255), "w": (255, 205, 53)}.get(self.icon, (255, 71, 110))
        pg.draw.circle(s, (12, 29, 57), (cx, cy + 10), 20)
        pg.draw.circle(s, col, (cx, cy + 10), 15)
        R.text(s, {"x": "×", "i": "i", "w": "!"}.get(self.icon, "×"), cx, cy, (255, 255, 255), "b", center=True, shadow=False)
        for i, ln in enumerate(lines):
            R.text(s, ln, x + 72, y + 56 + i * 19, (214, 230, 245), "m", shadow=False)
        by = y + 44 + body
        for i, it in enumerate(self.items):
            bx, bw = x + 24, self.w - 48
            on = i == self.sel
            pg.draw.rect(s, (33, 71, 95) if on else (19, 32, 51), (bx, by, bw, 30))
            pg.draw.rect(s, (131, 223, 224) if on else (56, 76, 98), (bx, by, bw, 30), 1)
            R.text(s, it.text(), bx + bw // 2, by + 6, (245, 252, 255) if on else (194, 214, 232), "m", center=True, shadow=False)
            by += 38


class SkinMenu(Menu):
    """A normal dialog with a live, intentionally large cat preview."""
    def __init__(self, title, text, items, unlocked, selected_skin, **kw):
        super().__init__(title, text, items, **kw)
        self.unlocked = unlocked
        self.selected_skin = selected_skin

    def key(self, name):
        if name in ("left", "right", "up", "down"):
            self.sel = (self.sel + {"left": -1, "right": 1, "up": -4, "down": 4}[name]) % len(self.items)
            return "move"
        return super().key(name)

    def draw(self, R, s):
        R.pg.draw.rect(s, (192, 192, 192), (169, 48, 686, 475))
        R.pg.draw.rect(s, (0, 0, 128), (171, 50, 682, 42))
        R.text(s, self.title, 204, 55, f="l")
        for i, item in enumerate(self.items):
            x, y = 189 + i % 4 * 161, 119 + i // 4 * 94
            equipped = i == self.selected_skin()
            R.pg.draw.rect(s, (126, 201, 140) if equipped else (164, 164, 164), (x, y, 152, 86))
            if i == self.sel:
                R.pg.draw.rect(s, (94, 226, 236), (x, y, 152, 86), 2)
            if i < len(self.items) - 1:
                if i == IWBTE_EXPLORER:
                    R.terrain_person(s, x + 70, y + 22, 1, 0, True)
                elif i == BOSHY_SKIN and i in self.unlocked and hasattr(R, "boshy_art"):
                    R.draw_boshy(s, x + 57, y + 11, 38, 45)
                else:
                    sp.draw_cat(R.pg, s, x + 63, y + 13, 1, i, 0, True, 2, silhouette=i not in self.unlocked)
            R.text(s, item.text(), x + 76, y + 61, (0, 0, 0), "m", center=True, shadow=False)


class TitleMenu(Menu):
    """Fullscreen title composition; normal dialog menus remain Win98-styled."""
    def draw(self, R, s):
        pg = R.pg
        s.fill((7, 15, 31))
        # Broad cobalt arc on the left, echoing an old desktop wallpaper.
        pg.draw.circle(s, (35, 83, 151), (-98, H + 95), 470)
        pg.draw.circle(s, (43, 101, 182), (-120, H + 125), 408)
        # Right-side key art panel.
        px, py, pw, ph = 650, 72, 310, 350
        pg.draw.rect(s, (9, 39, 93), (px - 4, py - 4, pw + 8, ph + 8))
        art = getattr(R, "title_art", None)
        if art is not None:
            s.blit(pg.transform.scale(art, (pw, ph)), (px, py))
        else:
            pg.draw.rect(s, (15, 53, 118), (px, py, pw, ph))
            sp.draw_cat(pg, s, px + 132, py + 130, 1, 0, 0, True, 7.0)
        main = self.title == TITLE
        # Brand block on title, section heading on the full-screen Settings panel.
        if main:
            R.text(s, "KITTY", 78, 82, (245, 248, 255), "xl", shadow=False)
            R.text(s, "MEMORY LEAP", 78, 136, (245, 248, 255), "xl", shadow=False)
            R.text(s, "Прыжки по ошибкам", 82, 202, (67, 224, 255), "l", shadow=False)
            R.text(s, "made by KotyarkichDev", 82, 237, (157, 180, 220), "m", shadow=False)
        else:
            R.text(s, self.title.upper(), 78, 96, (245, 248, 255), "xl", shadow=False)
            R.text(s, self.text or "Настройте игру под себя", 82, 166, (67, 224, 255), "m", shadow=False)
        # Minimal vertical menu with cyan focus frame.
        by = 286 if main else 230
        for i, item in enumerate(self.items):
            on = i == self.sel
            if on:
                pg.draw.rect(s, (49, 91, 150), (74, by - 6, 330, 34))
                pg.draw.rect(s, (65, 236, 255), (74, by - 6, 330, 34), 2)
            R.text(s, item.text(), 94, by, (240, 248, 255) if on else (203, 218, 240), "m", shadow=False)
            by += 40
        R.text(s, "Z / ENTER — выбор     ← → — изменить     X / ESC — назад", 78, H - 58, (130, 160, 205), "s", shadow=False)
        R.text(s, "v" + VERSION, W - 80, H - 28, (130, 160, 205), "s", shadow=False)
