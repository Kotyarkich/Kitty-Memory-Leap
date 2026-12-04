"""Early precision rooms. Each live trap is previewed above the spawn ledge."""
from .config import FLOOR_Y, TILE, W
from .level import Level, Plat
from .physics import PH

ROUTES = {
    1: (14, 13, 11, 13, 12, 13, 14),
    2: (14, 12, 13, 10, 12, 11, 13),
    3: (13, 11, 12, 9, 11, 13, 14),
    4: (14, 11, 12, 10, 13, 11, 14),
}
LESSONS = {1: "collapse", 2: "popup", 3: "falling_window", 4: "mover"}


def precision_room(idx, continuation, diff, room_id):
    room = Level(room_id)
    room.floor = "pit"
    room.blocks.append((-64, -600, 64, 1200))
    rows = ROUTES[idx]
    if continuation:
        rows = (rows[0], *reversed(rows[1:-1]), rows[-1])
    columns = (1, 6, 10, 14, 18, 23, 28)
    widths = (4, 2, 2, 2, 2, 2, 4)
    lesson = LESSONS[idx]
    for i, (column, row, width) in enumerate(zip(columns, rows, widths)):
        kind = "start" if i == 0 else "exit" if i == 6 else "win"
        if lesson == "collapse" and i == 2:
            kind = "collapse"
        ledge = Plat(column * TILE, row * TILE, width * TILE, kind, idx * 8 + i)
        room.plats.append(ledge)
        room.chain.append(ledge)
        if i:
            left = room.chain[i - 1]
            room.steps.append((left, ledge, column - left.right // TILE, left.row - row))
    start, checkpoint, key, trap = (room.chain[i] for i in (0, 1, 3, 4))
    room.start = (64, start.y - PH)
    room.key = (key.x + 31, key.y - 13)
    room.saves.append(((start.x + 90, start.y - TILE) if diff["id"] >= 2 else
                       (checkpoint.x + 34, checkpoint.y - TILE)))
    if diff["id"] == 0:
        room.saves.insert(0, (start.x + 90, start.y - TILE))
        for a, b, gap, _ in room.steps:
            if gap >= 2:
                room.plats.append(Plat(a.right + gap * TILE // 2 - 26, max(a.y, b.y) + 45, 52, "assist"))
    if idx == 2 and not continuation:
        room.cat = (key.x + 52, key.y - 50)
    room.lesson = lesson
    if not continuation:
        room.lesson_preview = (110, 190)
    if lesson == "popup":
        room.lesson_trap = (trap.right - 22, trap.y - 28)
    elif lesson == "falling_window":
        room.lesson_trap = (trap.x - 9, trap.y - 142)
    elif lesson == "mover":
        room.movers.append(dict(x=trap.right + 25, y=trap.y - 67, w=56, ax=22, ay=36, period=160, phase=0, title=0))
    if idx >= 2:
        room.spikes.extend((x * TILE, FLOOR_Y, "u") for x in range(32))
    if idx >= 3:
        room.spikes.extend((x * TILE, 32, "d") for x in (9, 10, 15, 16, 22))
        room.spikes.extend((0, y * TILE, "r") for y in (1, 2, 3))
    return room
