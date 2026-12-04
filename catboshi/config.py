# -*- coding: utf-8 -*-
"""Константы игры CatWannaBeTheBoshi (made by KotyarkichDev)."""

VERSION = "1.5.17"
DISCORD_APPLICATION_ID = "1577426427911872714"
BOSHY_SKIN = 13
ENTK_LEVEL = 82
TERRARIA_LEVEL = 83
TERRARIAN_SKIN = 14
MANIR_LEVEL = 110
EPILOGUE_ROOM = 111
NIKO_ROOM = 112
NIKO_SKIN = 16
IWBTE_EXPLORER = 17
VESSEL_SKIN = 15
RIFTS = {12: TERRARIA_LEVEL, 33: 87, 49: 88, 57: 89, 63: 84, 71: 85, 77: 86}
RIFT_ROUTES = {origin: (entry, 90 + i, 96 + i)
               for i, (origin, entry) in enumerate((pair for pair in RIFTS.items() if pair[0] != 12))}
RIFT_ROOMS = {room: (origin, route[i + 1] if i + 1 < len(route) else origin)
              for origin, route in RIFT_ROUTES.items() for i, room in enumerate(route)}
RIFT_ROOMS[TERRARIA_LEVEL] = (12, 12)
RIFTS[6] = NIKO_ROOM
RIFT_ROOMS[NIKO_ROOM] = (6, 6)
RIFTS[8] = MANIR_LEVEL
RIFT_ROOMS[MANIR_LEVEL] = (8, 8)
EXTENDED_ROUTE = 200
CACHE_OFFSET = 500
BOSS_ROOMS = (5, 10, 14, 19, 24, 29, 34, 40, 43, 48, 54, 60, 64, 69, 76, 80)

ARENA_ROOMS = (*BOSS_ROOMS, ENTK_LEVEL, TERRARIA_LEVEL, MANIR_LEVEL)


def before_arena(room):
    if room == ENTK_LEVEL:
        room = 5
    if room in (TERRARIA_LEVEL, MANIR_LEVEL):
        return RIFT_ROOMS[room][0]
    previous = room - 1
    return previous if previous in BOSS_ROOMS else EXTENDED_ROUTE + previous


TITLE = "Kitty Memory Leap"
CREDIT_TITLE = "Kitty: Memory Leap"
ITCH_URL = "https://kotyarkichdev.itch.io/kitty-memory-leap"
AUTHOR = "KotyarkichDev"

# Логическое разрешение (16:9). Всё рисуется сюда, потом масштабируется на экран.
W, H = 1024, 576
TILE = 32
COLS, ROWS = W // TILE, H // TILE      # 32 x 18
FPS = 50                               # физика — фиксированные 50 кадров в секунду, как в Boshy
FLOOR_Y = (ROWS - 1) * TILE            # 544 — верх нижнего ряда

LEVELS = 80
BOSS_EVERY = 5
SECRET_LEVEL = 81                      # кошачья комната (открывается за все 16 котов)
CATS_NEEDED = 16

# Цвет "прозрачности" для оверлея поверх рабочего стола (colorkey)
KEY_COLOR = (255, 0, 128)


def prog(level):
    """Геометрическая прогрессия сложности: 1.0 на уровне 1 -> 8.0 на уровне 60."""
    level = max(1, min(LEVELS, level))
    return 8.0 ** ((level - 1) / (LEVELS - 1))


def is_boss(level):
    return level in BOSS_ROOMS


def boss_number(level):
    return BOSS_ROOMS.index(level) + 1


def has_cat(level):
    """Кот-пасхалка спрятан на уровнях 2, 7, 12, ... (12 котов)."""
    return 1 <= level <= LEVELS and level % BOSS_EVERY == 2


# Режимы сложности: первый помогает только дополнительными платформами,
# остальные с самого старта требуют точного исполнения.
DIFFS = [
    dict(id=0, key="diff_medium", hp=0.29, speed=.84, hazard=.85, enemy=.84, saves=2,
         auto_save=False, comfort=1.12, orbs=1.25, assists=True),
    dict(id=1, key="diff_hard", hp=0.68, speed=1.22, hazard=1.55, enemy=1.50, saves=1,
         auto_save=False, comfort=0.76, orbs=0.82, assists=False),
    dict(id=2, key="diff_vhard", hp=1.14, speed=1.42, hazard=2.15, enemy=2.05, saves=0,
         auto_save=False, comfort=0.54, orbs=0.45, assists=False),
    dict(id=3, key="diff_impossible", hp=1.52, speed=1.65, hazard=2.80, enemy=2.70, saves=0,
         auto_save=False, comfort=0.35, orbs=0.18, assists=False),
    dict(id=3, key="diff_iwbte", hp=1.0, speed=1.23, hazard=1.5, enemy=1.25, saves=1,
         auto_save=False, comfort=.65, orbs=.5, assists=False),
]


def get_diff(i):
    return DIFFS[max(0, min(len(DIFFS) - 1, int(i)))]

