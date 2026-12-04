# -*- coding: utf-8 -*-
"""Квесты и скины. Статистика хранится в save['meta']."""
from .config import NIKO_SKIN, BOSHY_SKIN, LEVELS, TERRARIAN_SKIN, VESSEL_SKIN
from .i18n import boss_name, tr

# (id, ключ текста, поле статистики, цель, скин-награда или None)
QUESTS = [
    ("deaths", "q_deaths", "deaths", 10, 1),
    ("keys", "q_keys", "keys", 10, None),
    ("kills", "q_kills", "kills", 25, 2),
    ("boss", "q_boss", "bosses", 1, None),
    ("cats3", "q_cats", "cats", 3, 3),
    ("lvl", "q_lvl", "levels", 20, 4),
    ("djump", "q_djump", "djumps", 50, None),
    ("cats12", "q_all", "cats", 16, 5),
    ("win", "q_win", "wins", 1, None),
]
RELICS = {
    2: ("Монетка", "Сантехник оставил сдачу. Трубу забрал."),
    7: ("Тетрамино", "Четыре клетки. Последняя строка ждёт тебя с 1989-го."),
    12: ("Портал", "Курьер ушёл через стену. Посылка всё ещё здесь."),
    22: ("Костёр", "Угли помнят каждого, кто здесь отдыхал."),
    32: ("Красный камень", "Ночью эта пыль питала целую деревню."),
    47: ("Картонная коробка", "Патруль трижды проверил комнату. Коробку никто не заметил."),
}
SKINS = ["Классический", "Рыжик", "Мята", "Закат", "Призрак", "Золотой"] + [r[0] for r in RELICS.values()] + ["Хранитель"]
for index, (level, relic) in enumerate(RELICS.items(), 6):
    QUESTS.append((str(level), relic[0], "relic_" + str(level), 1, index))
QUESTS.append(("pact", "Сделать сюжетный выбор", "pact", 1, 12))
QUESTS.append(("entk", "Зелёное яблоко", "entk_defeated", 1, BOSHY_SKIN))
SKINS.extend(("Boshy", "Террарианец", "Пустой сосуд", "Нико"))
QUESTS.append(("manir", "q_vessel", "manir_defeated", 1, VESSEL_SKIN))
QUESTS.append(("terraria", "q_terraria", "terraria_defeated", 1, TERRARIAN_SKIN))
QUESTS.extend([
    ("first_key", "Первый ключ", "keys", 1, None),
    ("keys30", "Связка ключей", "keys", 30, None),
    ("keys60", "Мастер замков", "keys", 60, None),
    ("first_kill", "Первый сбой", "kills", 1, None),
    ("kills100", "Очистка системы", "kills", 100, None),
    ("boss4", "Охотник на боссов", "bosses", 4, None),
    ("boss8", "Половина пантеона", "bosses", 8, None),
    ("boss16", "Укротитель боссов", "bosses", 16, None),
    ("cats8", "Кошачья компания", "cats", 8, None),
    ("deaths50", "Кот с запасом жизней", "deaths", 50, None),
    ("deaths100", "Упорный кот", "deaths", 100, None),
    ("djump200", "Воздушный акробат", "djumps", 200, None),
    ("reach10", "Первые шаги", "campaign_best", 10, None),
    ("reach40", "На полпути", "campaign_best", 40, None),
    ("reach60", "В глубине архива", "campaign_best", 60, None),
    ("clean_five", "Пять без осечки", "clean_boss_count", 5, None),
    ("clean_twelve", "Безупречный охотник", "clean_boss_count", 12, None),
    ("rage_core", "Ядро не выдержало", "rage_core", 1, None),
    ("weak_fifteen", "Под ответным огнём", "counterfire_hits", 15, None),
    ("reach80", "На пороге финала", "campaign_best", 80, None),
])


QUESTS.append(("strange_fall", "Странное решение...", "strange_fall", 1, None))
QUESTS.extend((f"boss_type_{n}", f"boss_type_{n}", "boss_types", n, None) for n in range(1, 22))
QUESTS.extend((f"campaign_{room}", f"campaign_{room}", "campaign_best", room, None)
              for room in range(1, LEVELS + 1) if room not in (10, 40, 60, 80))

COUNTERS = (
    ("deaths", "Попытки", "Retries", (1, 5, 25, 75, 150, 250, 400, 600)),
    ("keys", "Открытые замки", "Opened locks", (3, 5, 15, 25, 40, 80, 120)),
    ("kills", "Обезвреженные сбои", "Faults removed", (3, 10, 40, 60, 150, 250, 400)),
    ("djumps", "Прыжки в воздухе", "Air jumps", (1, 5, 15, 30, 75, 125, 350)),
    ("cassette_shots", "Записи на кассету", "Tape recordings", (1, 5, 15, 30, 60)),
    ("ads_broken", "Сломанная реклама", "Ads broken", (1, 5, 15, 30, 60)),
    ("windows_shattered", "Дождь осколков", "Broken windows", (1, 5, 15, 30)),
)
QUESTS.extend((f"count_{field}_{n}", "", field, n, None)
              for field, _, _, amounts in COUNTERS for n in amounts)


def title(q):
    name, field, goal = q[1:4]
    if field == "boss_types":
        return tr("boss_defeated").format(boss=boss_name(goal))
    if q[0].startswith("campaign_"):
        return f"{tr('memory_archive')} · {goal}"
    if q[0].startswith("count_"):
        return f"{tr('count_' + field)} · {goal}"
    if name.startswith("q_"):
        return tr(name)
    return tr("achievement_" + ("relic_" if q[0].isdigit() else "") + q[0])


def progress(meta, q):
    if q[2] == "boss_types":
        return q[3] if q[3] in meta.get("boss_types", ()) else 0
    amount = int(meta.get(q[2], 0))
    if q[0] == "weak_fifteen":
        amount = max(amount, int(meta.get("weak_hits", 0)))
    return min(q[3], amount)


def is_done(meta, q):
    return progress(meta, q) >= q[3]


def unlocked_skins(meta):
    if meta.get("admin_all_unlocked"):
        return list(range(len(SKINS)))
    s = {0}
    if meta.get("niko_complete"):
        s.add(NIKO_SKIN)
    for q in QUESTS:
        if q[4] is not None and is_done(meta, q):
            s.add(q[4])
    return sorted(s)


def count_done(meta):
    return sum(1 for q in QUESTS if is_done(meta, q))
