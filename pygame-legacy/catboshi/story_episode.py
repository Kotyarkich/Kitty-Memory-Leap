"""Load the optional, data-only Between Beats story episode."""
import json
from pathlib import Path
import re

from .config import FLOOR_Y, W
from .level import Level, Plat
from .physics import PH

FIRST = 401
NAME = ("Между ударами", "Between Beats")
FILENAME = "between-beats.json"


def content_root():
    from .updater import frozen_windows, game_executable
    root = game_executable().parent if frozen_windows() else Path(__file__).resolve().parents[1]
    return root.parent if root.name.lower() == "game" else root


def packages():
    root = content_root()
    for category in ("dlcs", "mods"):
        for path in sorted((root / category).glob("*.json"))[:60]:
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}", path.stem):
                continue
            rooms = load_package(path)
            if rooms:
                title = NAME if path.name == FILENAME else tuple(rooms[0]["title"])
                yield category, path.stem, title, rooms


def load_package(path):
    try:
        if path.stat().st_size > 64 * 1024:
            return ()
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        rooms = data["rooms"]
        if data["version"] != 1 or not isinstance(rooms, list) or not 1 <= len(rooms) <= 8:
            return ()
        for room in rooms:
            for field in ("title", "lines", "object", "note"):
                pair = room[field]
                if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) and 0 < len(s) <= 175 for s in pair):
                    return ()
            x, y = room["item"]
            if type(x) is not int or type(y) is not int or not (0 <= x < W and 48 <= y < FLOOR_Y):
                return ()
            platforms = room["platforms"]
            if not 2 <= len(platforms) <= 12 or platforms[0][2] < 112 or platforms[-1][0] + platforms[-1][2] != W:
                return ()
            for x, y, width in platforms:
                if not all(type(v) is int for v in (x, y, width)) or not (0 <= x < x + width <= W and 180 <= y < FLOOR_Y):
                    return ()
        return tuple(rooms)
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return ()


def make_room(number, data):
    level = Level(number)
    level.theme = (number - FIRST + 3) % 7
    level.gate = False
    level.floor = "pit"
    level.spikes = [(x, FLOOR_Y - 22, "u") for x in range(0, W, 32)]
    level.plats = [Plat(x, y, width, "start" if i == 0 else "win", i + 41)
                   for i, (x, y, width) in enumerate(data["platforms"])]
    level.chain = list(level.plats)
    start = level.plats[0]
    level.start = (start.x + 26, start.y - PH)
    level.saves = [(start.x + 84, start.y - 32)]
    level.story_item = (data["item"], data["object"], data["note"], "radio")
    return level


ARTIFACTS = {
    1: ((100, -22), ("Ключ без зубцов", "Toothless key"),
        ("Он тёплый, как будто его держали в руке секунду назад.", "It's warm, as though someone held it a second ago."), "key"),
    5: ((108, -22), ("Наклейка «Планета 42»", "Planet 42 sticker"),
        ("На обороте мелко: «Не забыть дышать».", "In tiny letters on the back: ‘Remember to breathe.’"), "radio"),
    15: ((107, -22), ("Медный штекер", "Copper plug"),
         ("На пластике отпечаталась ладонь. На твоей лапе тот же шрам.", "A palm print marks the plastic. Your paw bears the same scar."), "key"),
    65: ((108, -22), ("Потёртый пропуск", "Worn pass"),
         ("Почти всё стёрлось. Осталось время: 08:17.", "Most of it has rubbed off. The time remains: 08:17."), "radio"),
}

REVEAL = (
    ("Кот: Почему на той стороне я слышу дыхание ещё до того, как делаю вдох?",
     "Ядро: Потому что это твоё тело. Здесь ты слышал его с задержкой в два щелчка.",
     "Ядро: Кассеты пишут в обе стороны. На втором щелчке отправь обратную запись. Я удержу канал открытым.",
     "Эхо: Я поставлю стул у двери. Когда проснёшься, не отдавай ключ тому, кто назовёт тебя по имени.",
     "Система: Ожидаю ручную перемотку. Оператор: 02. Первый оператор уже отключён."),
    ("Kitty: Why do I hear breathing on the other side before I take a breath?",
     "Core: It's your body. What you've heard in here was two clicks behind.",
     "Core: The tapes record both ways. At the second click, send the recording back. I'll keep the channel open.",
     "Echo: I'll put a chair by the door. When you wake, keep the key from whoever calls you by name.",
     "System: Awaiting manual rewind. Operator 02. Operator 01 is already disconnected."),
)
