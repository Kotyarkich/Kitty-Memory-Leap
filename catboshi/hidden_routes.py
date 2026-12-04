"""Route refinements for window corridors and their concealed archive paths."""
from .config import CACHE_OFFSET, EXTENDED_ROUTE, TILE
from .level import Plat
from .reach_data import REACH


def tighten_route(room, diff):
    section = room.idx - EXTENDED_ROUTE if room.idx > EXTENDED_ROUTE else room.idx
    continuation = room.idx > EXTENDED_ROUTE
    if len(room.chain) < 4:
        return room

    # Leave the spawn, cassette and key untouched.
    for i, ledge in enumerate(room.chain[1:-1], 1):
        if ledge.kind != "win" or any(ledge.x <= x < ledge.right and 0 <= ledge.y - y <= 32
                                     for x, y in (*room.saves, room.key)):
            continue
        trim = min((ledge.w - 24) // 2, 16 if diff["id"] == 0 else 24)
        if trim <= 0:
            continue
        before, after = room.chain[i - 1], room.chain[i + 1]
        left_gap = (ledge.x + trim - before.right + 31) // TILE
        right_gap = (after.x - ledge.right + trim + 31) // TILE
        if min(REACH.get((left_gap, before.row - ledge.row), 0),
               REACH.get((right_gap, ledge.row - after.row), 0)) < .055:
            continue
        if any(ledge.x <= x < ledge.right and y == ledge.y - TILE for x, y, _ in room.spikes):
            continue
        ledge.x += trim
        ledge.w -= trim
        if (section + i) % 3 != 0:
            ledge.kind = "fall"

    if room.cat and not continuation:
        # An optional climb rises above the first ledge; it never blocks movement on the main path.
        base = room.chain[0]
        if base.y >= 280:
            for j in range(3):
                x = 78 + j * 104
                room.plats.append(Plat(x, base.y - 83 - j * 64, 50 - 4 * j, "backdrop", j))
            room.cache_portal = (309, base.y - 235, CACHE_OFFSET + room.idx)
            room.cat = None

    if section >= 16:
        key_x, key_y = room.key
        support = next((ledge for ledge in room.chain if ledge.x <= key_x < ledge.right and
                        0 < ledge.y - key_y <= 32), None)
        if support and support.y >= 260:
            direction = 1 if section % 2 else -1
            width = (40, 32, 28, 24)[diff["id"]]
            shelf_y = support.y - (96 if diff["id"] < 2 else 109)
            for x in (key_x + direction * 56, key_x - direction * 56, key_x):
                if not any(abs(ledge.y - shelf_y) < 26 and ledge.x - 24 < x < ledge.right + 24
                           for ledge in room.plats) and not any(
                               abs(sx + 16 - x) < 46 and abs(sy - shelf_y) < 67
                               for sx, sy, _ in room.spikes):
                    room.plats.append(Plat(x - width // 2, shelf_y, width, "win"))
                    room.key = (x, shelf_y - 19)
                    break

    if continuation:
        for i, ledge in enumerate(room.chain[1:-1], 1):
            if ledge.w >= 24 and not any(
                    abs(x - (ledge.x + ledge.w / 2)) < 45 for x, _ in room.saves):
                direction = 1 if (section + i // 2) % 2 else -1
                room.pressure_windows.append((ledge.x + ledge.w // 2, ledge.y - 28, direction))
        # Deterministic oscillating windows appear as full, colored windows.
        gaps = [(a, b) for a, b, _, _ in room.steps if b.x - a.right >= 64 and
                140 < min(a.y, b.y) and max(a.y, b.y) < 480]
        for i, (a, b) in enumerate(gaps[:2]):
            horizontal = (section + i) % 2 == 0
            room.movers.append(dict(x=(a.right+b.x)//2-20, y=(a.y+b.y)//2+31,
                                    w=(44, 38, 34, 30)[diff["id"]],
                                    ax=24 if horizontal else 0, ay=13 if horizontal else 53,
                                    period=116+section%34+i*29, phase=section*13+i*19, title=0))
    return room
