# -*- coding: utf-8 -*-
"""Локализация: ru / en / 中文 / español / 日本語."""
from .ui_localization import BASE, BOSSES, COLUMNS, ROWS

LANGS = [("ru", "Русский"), ("en", "English")]
_cur = ["ru"]

S = {
"ru": dict(
 by="made by KotyarkichDev", play="Новая игра", cont="Продолжить", settings="Настройки", quests="Квесты",
 quit="Выход", back="Назад", lang="Язык", music="Музыка", sfx="Звуки", on="вкл", off="выкл",
 diff_title="Выберите сложность", diff_medium="Лёгкий (EZ)", diff_hard="Нормальный", diff_vhard="Сложный",
 diff_impossible="Rage (Очень сложный)", pause="Пауза", resume="Продолжить", to_menu="В главное меню",
 level="Уровень", deaths="Смертей", time="Время", boss="БОСС", key="Ключик", cats="Коты",
 start_err="Критическая ошибка", start_msg="Обнаружен кот. Система не может продолжить работу.",
 start_btn="Играть всё равно", fatal="Вы умерли", fatal_hint="Нажмите {key}, чтобы возродиться",
 gate_msg="Ворота закрыты. Найдите ключик!", saved="Сохранено", key_got="Ключик получен!",
 cat_got="Кот найден!", win_title="Вы прошли игру!", win_msg="Все 80 экранов позади. Кот гордится вами.",
 secret_title="Кошачья комната", secret_msg="Вы нашли всех 16 котов! Мяу!",
 quests_title="Квесты", done="выполнено", skin="Скин", hint_controls="←→ ходьба   Z прыжок   X огонь   Esc пауза",
 q_deaths="Умереть 10 раз", q_keys="Собрать 10 ключиков", q_kills="Победить 25 ботов",
 q_boss="Победить первого босса", q_cats="Найти 3 кота", q_lvl="Пройти 20 уровней",
 q_djump="Сделать 50 двойных прыжков", q_all="Найти всех 16 котов", q_win="Пройти игру",
 overlay="Режим оверлея", ok="ОК", cancel="Отмена", exit_q="Закрыть игру?",
 err1="Ошибка 0x%04X", ad="РЕКЛАМА",
 loading_title="Установка библиотек", loading_dl="Загрузка", loading_hint="Подождите, кот готовит уровни..."),
"en": dict(
 by="made by KotyarkichDev", play="New game", cont="Continue", settings="Settings", quests="Quests",
 quit="Exit", back="Back", lang="Language", music="Music", sfx="Sounds", on="on", off="off",
 diff_title="Choose difficulty", diff_medium="Easy", diff_hard="Normal", diff_vhard="Hard",
 diff_impossible="Rage", pause="Paused", resume="Resume", to_menu="Main menu",
 level="Level", deaths="Deaths", time="Time", boss="BOSS", key="Key", cats="Cats",
 start_err="Fatal error", start_msg="A cat was detected. The system cannot continue.",
 start_btn="Play anyway", fatal="You died", fatal_hint="Press {key} to respawn",
 gate_msg="The gate is locked. Find the key!", saved="Saved", key_got="Key acquired!",
 cat_got="Cat found!", win_title="You beat the game!", win_msg="All 80 screens cleared. The cat is proud.",
 secret_title="Cat room", secret_msg="You found all 16 cats! Meow!",
 quests_title="Quests", done="done", skin="Skin", hint_controls="Arrows move   Z jump   X shoot   Esc pause",
 q_deaths="Die 10 times", q_keys="Collect 10 keys", q_kills="Defeat 25 bots",
 q_boss="Defeat the first boss", q_cats="Find 3 cats", q_lvl="Clear 20 levels",
 q_djump="Do 50 double jumps", q_all="Find all 16 cats", q_win="Beat the game",
 overlay="Overlay mode", ok="OK", cancel="Cancel", exit_q="Close the game?",
 err1="Error 0x%04X", ad="AD",
 loading_title="Installing libraries", loading_dl="Downloading", loading_hint="Please wait, the cat is preparing levels..."),
}

# Compact menus are fully localized; rarer flavour text falls back to English deliberately.
S["zh"] = dict(by="made by KotyarkichDev", play="新游戏", cont="继续", settings="设置", quests="任务", quit="退出", back="返回",
               lang="语言", music="音乐", sfx="音效", on="开", off="关", diff_title="选择难度", diff_medium="简单",
               diff_hard="普通", diff_vhard="困难", diff_impossible="狂怒", pause="暂停", resume="继续", to_menu="主菜单",
               level="关卡", deaths="死亡", time="时间", boss="首领", key="钥匙", cats="猫", saved="已保存", cat_got="找到猫！")
S["es"] = dict(by="made by KotyarkichDev", play="Nueva partida", cont="Continuar", settings="Ajustes", quests="Misiones", quit="Salir", back="Atrás",
               lang="Idioma", music="Música", sfx="Sonidos", on="sí", off="no", diff_title="Elige dificultad", diff_medium="Fácil",
               diff_hard="Normal", diff_vhard="Difícil", diff_impossible="Rabia", pause="Pausa", resume="Continuar", to_menu="Menú principal",
               level="Nivel", deaths="Muertes", time="Tiempo", boss="JEFE", key="Llave", cats="Gatos", saved="Guardado", cat_got="¡Gato encontrado!")
S["ja"] = dict(by="made by KotyarkichDev", play="はじめから", cont="つづきから", settings="設定", quests="クエスト", quit="終了", back="戻る",
               lang="言語", music="音楽", sfx="効果音", on="オン", off="オフ", diff_title="難易度を選択", diff_medium="イージー",
               diff_hard="ノーマル", diff_vhard="ハード", diff_impossible="レイジ", pause="ポーズ", resume="再開", to_menu="メインメニュー",
               level="レベル", deaths="死亡", time="時間", boss="ボス", key="キー", cats="ネコ", saved="セーブ完了", cat_got="ネコ発見！")

TITLES = ["Error", "Warning", "Windows", "System32", "Ad", "Update", "Cat.exe", "Boshi", "0xDEAD", "Popup"]

BOSS_NAMES = {
    "ru": ["Резонатор", "Таран", "Мнемоспираль", "Призма",
           "Вирусный Ливень", "Эхо-Окно", "Пожиратель Кэша", "Сирена 404",
           "Зеркало Статики", "Король Синего Экрана", "Котобайт", "Ошибка Нулевого Дня",
           "Архивный Призрак", "Антивирус Омега", "Разбитый Пиксель", "Последний Дамп"],
    "en": ["Resonator", "Battering Ram", "Memory Spiral", "Prism",
           "Virus Rain", "Echo Window", "Cache Eater", "Siren 404",
           "Static Mirror", "Blue Screen King", "Catobyte", "Zero-Day Error",
           "Archive Ghost", "Antivirus Omega", "Broken Pixel", "Final Dump"],
}


def set_lang(code):
    _cur[0] = code if code in S else "ru"


def lang():
    return _cur[0]


def boss_name(n):
    if n == 17:
        return {"ru": "Разархиватор", "en": "Unarchiver", "zh": "解档者", "es": "Desarchivador", "ja": "解凍機"}[lang()]
    if lang() in BOSSES and 1 <= n <= 21:
        return BOSSES[lang()][n - 1]
    if n == 21:
        return "Пустой сосуд" if lang() == "ru" else "Empty Vessel"
    if n == 18:
        return "Око под корнями" if lang() == "ru" else "Eye Beneath the Roots"
    if n in (19, 20):
        return (("Смотритель печати", "Осиротевший архив") if lang() == "ru"
                else ("Sealkeeper", "Orphan Archive"))[n - 19]
    renamed = {
        2: ("Латунный брандмауэр", "Brass Firewall"),
        3: ("Карусель фантомов", "Phantom Carousel"),
        4: ("Сборщик битых окон", "Broken Window Collector"),
        7: ("Стервятник из кэша", "Cache Vulture"),
        8: ("Голос из канала 404", "Voice on Channel 404"),
        12: ("Стеклянный надсмотрщик", "Glass Overseer"),
        15: ("Изнанка курсора", "The Cursor's Shadow"),
        16: ("Ядро без имени", "Nameless Core"),
    }
    if n in renamed:
        return renamed[n][lang() != "ru"]
    names = BOSS_NAMES.get(_cur[0], BOSS_NAMES["en"])
    return names[(max(1, n) - 1) % len(names)]


for key, translations in BASE.items():
    for code, value in zip(COLUMNS[2:], translations):
        S[code][key] = value


for key, translations in ROWS.items():
    for code, value in zip(COLUMNS, translations):
        S[code][key] = value


def tr(key):
    return S[lang()].get(key) or S["en"].get(key, key)
