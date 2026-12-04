# -*- coding: utf-8 -*-
"""Описание уровня (экрана). Координаты — в пикселях логического экрана 1024x576."""


class Plat:
    """Платформа-окно. kind: 'start' | 'win' (окно с ошибкой) | 'ad' (рекламный попап, крошится) | 'exit'."""

    def __init__(self, x, y, w, kind="win", title=0):
        self.x, self.y, self.w = x, y, w          # w — ширина в пикселях, высота всегда 1 клетка
        self.kind = kind
        self.title = title

    @property
    def right(self):
        return self.x + self.w

    @property
    def row(self):
        return self.y // 32

    def __repr__(self):
        return "Plat(%d,%d,%d,%s)" % (self.x, self.y, self.w, self.kind)


class Level:
    def __init__(self, idx):
        self.idx = idx
        from .config import EXTENDED_ROUTE, LEVELS
        continuation = EXTENDED_ROUTE < idx <= EXTENDED_ROUTE + LEVELS
        section = idx - EXTENDED_ROUTE if continuation else idx
        self.theme = ((section - 1) // 10 + (1 + section % 2 if continuation else 0)) % 7 if 1 <= section <= LEVELS else 6
        self.floor = "solid"               # 'solid' | 'pit' | 'spikes'
        self.plats = []                    # все платформы
        self.chain = []                    # главная цепочка start -> ... -> exit
        self.blocks = []                   # сплошные блоки (x, y, w, h)
        self.spikes = []                   # (x, y, dir) dir in u d l r
        self.gas = None
        self.lesson = None
        self.lesson_preview = None
        self.lesson_trap = None
        self.pressure_windows = []
        self.traps = []                    # падающие шипы (x, y)
        self.orbs = []                     # (x, y, kind) kind: 'jump' | 'boost'
        self.movers = []                   # dict(x, y, w, ax, ay, period, phase, title)
        self.enemies = []                  # dict(type, x, y, ...)
        self.saves = []                    # (x, y) верхний левый угол клетки сейва
        self.key = None                    # (x, y) центр ключика
        self.cache_portal = None
        self.story_item = None
        self.cat = None                    # (x, y) центр кота-пасхалки
        self.start = (64, 400)             # левый верх хитбокса игрока
        self.boss = 0                      # номер босса 1..12 или 0
        self.gate = True                   # ворота справа (нужен ключик)
        self.secret = False
        self.decor_cats = []               # декоративные коты (секретная комната)
        self.steps = []                    # [(A, B, g, dy)] — проверяемые переходы цепочки
        self.seed = idx
