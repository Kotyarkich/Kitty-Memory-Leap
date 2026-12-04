from .config import (BOSS_ROOMS, ENTK_LEVEL, EXTENDED_ROUTE, LEVELS, MANIR_LEVEL,
                     RIFT_ROUTES, SECRET_LEVEL, TERRARIA_LEVEL, has_cat)


CAMPAIGN = frozenset(range(1, LEVELS + 1)) | {
    EXTENDED_ROUTE + room for room in range(1, LEVELS) if room not in BOSS_ROOMS
}
CATS = frozenset(room for room in range(1, LEVELS + 1) if has_cat(room))
RIFTS = frozenset(route[-1] for route in RIFT_ROUTES.values())
SECRET_BOSSES = {ENTK_LEVEL: "unarchiver_defeated"}


def milestones(run, meta):
    run = run or {}
    cleared = set(run.get("cleared_rooms", ())) | set(meta.get("completion_rooms", ()))
    defeated = set(run.get("defeated_bosses", ()))
    bosses = {room for room, flag in SECRET_BOSSES.items() if room in defeated or meta.get(flag)}
    ending = bool(run.get("saw_ending") or meta.get("wins"))
    campaign = len(CAMPAIGN) if ending else len(cleared & CAMPAIGN)
    cat_room = SECRET_LEVEL in cleared
    return ((campaign, len(CAMPAIGN)),
            (len(CATS.intersection(meta.get("cat_levels", ()))), len(CATS)),
            (len(cleared & RIFTS), len(RIFTS)),
            (len(bosses), len(SECRET_BOSSES)), (int(cat_room), 1), (int(ending), 1))


def completion(run, meta):
    if not run:
        return 0
    done, total = map(sum, zip(*milestones(run, meta)))
    return 100 * done // total
