# -*- coding: utf-8 -*-
"""Игровой цикл, состояния и меню."""
import copy
import os
import sys
import threading
from queue import Empty, SimpleQueue
import webbrowser

from .progress import CATS, completion, milestones
from pathlib import Path
from .updater import frozen_windows, game_executable, installation_mode, latest_release, launch_update, stage_update
from .npc import encounter
from .config import CACHE_OFFSET, MANIR_LEVEL, EXTENDED_ROUTE, RIFTS, RIFT_ROOMS, TERRARIA_LEVEL, W, H, FPS, LEVELS, SECRET_LEVEL, KEY_COLOR, TITLE, AUTHOR, VERSION, CREDIT_TITLE, ITCH_URL, get_diff, DIFFS, is_boss
from . import hd_scene, i18n, iwbte, story_episode as episode
from .i18n import tr
from .world import World, Inp
from .levelgen import gen_level
from .config import NIKO_ROOM, IWBTE_EXPLORER, ARENA_ROOMS, ENTK_LEVEL, EPILOGUE_ROOM, TILE, before_arena
from .physics import PH, PW
from .render import Renderer
from .ui import Menu, Item, SkinMenu
from .audio import Audio
from .savedata import SaveFile, SLOT_COUNT
from .loading import Loader
from .scenes import SCENES, Scene
from .release_story import CAMPAIGN_SCENES
from .tape_story import CONSEQUENCES, EPILOGUES, FIRST_DEATH
from .event_scenes import EventScene
from . import quests as Q
from . import sprites as sp

CONTROLS = {
    "left": ("K_LEFT", "Влево", "Move left"),
    "right": ("K_RIGHT", "Вправо", "Move right"),
    "jump": ("K_z", "Прыжок", "Jump"),
    "shoot": ("K_x", "Выстрел", "Shoot"),
    "use": ("K_UP", "Взаимодействие", "Interact"),
    "restart": ("K_r", "Рестарт", "Restart"),
}

SOUND_EVENTS = {"jump", "djump", "boost", "shoot", "death", "save", "key", "gate", "orb", "hit", "enemy_dead",
                "disk_launch", "disk_ping", "disk_break", "boss_hit", "boss_dead", "boss_phase", "boss_wave", "boss_ring", "boss_rain", "boom", "warn", "laser", "crumble", "cat", "level_done"}


class Game:
    def __init__(self, pg, args, assets_dir, save_path=None):
        self.pg = pg
        self.args = args
        self.assets = assets_dir
        self.author_logo = None
        self.author_watermark = None
        self.splash_frames = 0
        self.sf = SaveFile(save_path)
        self.main_save = self.sf
        self.episode = ()
        self.episode_name = episode.NAME
        st = self.sf.settings
        if getattr(args, "lang", None):
            st["lang"] = args.lang
        if st["lang"] not in dict(i18n.LANGS):
            st["lang"] = "en"
        i18n.set_lang(st["lang"])
        self.running = True
        self.update_messages = SimpleQueue()
        self.t = 0
        self.world = None
        self.menu = None
        self.state = "menu"            # menu | play | trans
        self.trans = None
        self.toast = None
        self.dialogue = None
        self.console_enabled = False
        self.console_open = False
        self.console_sequence = ""
        self.console_input = ""
        self.admin_god = False
        self.admin_damage = 1
        self.admin_speedy_run = False
        self.scene = None
        self.ending_scene = None
        self.cache_return = None
        self.defeated_bosses = set()
        self.cleared_rooms = set()
        self.pressed, self.released, self.down = set(), set(), set()
        self.pending_control = None
        self.diff_id = 1
        self.overlay_on = False  # retained for renderer compatibility; desktop overlay mode was removed.
        self._display()
        preferred_output = st.get("audio_output")
        self.audio = Audio(pg, os.path.join(assets_dir, "audio"), enabled=not getattr(args, "nosound", False),
                           device=preferred_output if isinstance(preferred_output, str) else None)
        self.audio.music_on, self.audio.sfx_on = st["music"], st["sfx"]
        self.audio.volume = max(0, min(200, st.get("volume", 100))) / 100
        self.view = pg.Surface((W, H))
        self.R = Renderer(pg, self.overlay_on)
        self.R.assets = assets_dir
        try:
            art = pg.image.load(os.path.join(assets_dir, "logo_kotyarkichdev.png"))
            self.author_logo = pg.transform.scale(art, (144, 144))
            self.author_logo_small = pg.transform.scale(art, (60, 60))
        except (OSError, AttributeError):
            pass
        self.author_watermark = self.R.fonts["s"].render(AUTHOR, True, (230, 243, 255))
        if hasattr(self.author_watermark, "set_alpha"):
            self.author_watermark.set_alpha(76)
        try:
            art = pg.image.load(os.path.join(assets_dir, "avatar.png"))
            resize = getattr(pg.transform, "smoothscale", pg.transform.scale)
            self.R.title_art = resize(art, (306, 306))
        except Exception:
            self.R.title_art = None
        try:
            if hasattr(pg, "mask"):
                self.R.entk_helper = pg.transform.scale(pg.image.load(os.path.join(assets_dir, "entk-helper.png")), (40, 40))
                self.R.boshy_art = pg.image.load(os.path.join(assets_dir, "boshy-reward.png"))
        except Exception:
            pass
        self.dead_wait = 0
        self.achievement_queue = []
        self.achievement_ticks = 0
        self.known_achievements = {q[0] for q in Q.QUESTS if Q.is_done(self.sf.meta, q)}
        self.loader = None
        direct = getattr(args, "level", None) or getattr(args, "diff", None) is not None
        if not direct and not getattr(args, "no_intro", False) and not getattr(args, "no_loading", False):
            self.loader = Loader()
            self.state = "loading"
        else:
            self._after_load()

    def _after_load(self):
        args = self.args
        self.state = "menu"
        if getattr(args, "level", None) or getattr(args, "diff", None) is not None:
            d = args.diff if getattr(args, "diff", None) is not None else 1
            self.sf.new_run(d)
            self.sf.run["level"] = max(1, min(SECRET_LEVEL, args.level or 1))
            self.start_play()
        elif getattr(args, "no_intro", False):
            self.menu = self.title_menu()
        else:
            self.audio.play("error")
            self.menu = Menu(tr("start_err"), tr("start_msg"), [Item(tr("start_btn"), lambda: self.set_menu(self.title_menu()))],
                             icon="x")
        self.audio.music(True)

    # ------------------------------------------------------------ экран
    def _display(self):
        pg = self.pg
        self.screen = pg.display.set_mode((1280, 720), pg.RESIZABLE)
        self.display_window = None
        if hasattr(pg, "get_sdl_version"):
            try:
                from pygame._sdl2.video import Window
                self.display_window = Window.from_display_module()
            except (ImportError, pg.error):
                pass
        try:
            icon = pg.image.load(os.path.join(self.assets, "icon.png"))
            pg.display.set_icon(icon)
        except Exception:
            pass
        pg.display.set_caption(f'{CREDIT_TITLE} — by {AUTHOR}')
        self.apply_fullscreen(self.sf.settings.get("fullscreen", True)
                              and not getattr(self.args, "windowed", False))

    def apply_fullscreen(self, enabled):
        # SDL's desktop fullscreen keeps this a normal top-level, captureable window.
        self.fullscreen = False
        if self.display_window is None:
            return
        try:
            if enabled:
                self.display_window.set_fullscreen(desktop=True)
            else:
                self.display_window.set_windowed()
            self.screen = self.pg.display.get_surface() or self.screen
            self.fullscreen = enabled
        except self.pg.error:
            self.display_window.set_windowed()

    def toggle_fullscreen(self):
        self.apply_fullscreen(not self.fullscreen)
        self.sf.settings["fullscreen"] = self.fullscreen
        self.sf.save()

    def present(self):
        pg = self.pg
        scr = pg.display.get_surface() or self.screen
        sw, sh = scr.get_size()
        size = hd_scene.fit_frame(sw, sh)
        scr.fill(KEY_COLOR if self.overlay_on else (0, 0, 0))
        if not hasattr(self, "_hd_frame"):
            self._hd_frame = pg.Surface(hd_scene.FRAME_SIZE)
        pg.transform.scale(self.view, hd_scene.FRAME_SIZE, self._hd_frame)
        img = self._hd_frame
        if size != hd_scene.FRAME_SIZE:
            if getattr(self, "_present_buffer", None) is None or self._present_buffer.get_size() != size:
                self._present_buffer = pg.Surface(size)
            img = pg.transform.scale(self._hd_frame, size, self._present_buffer)
        scr.blit(img, ((sw - size[0]) // 2, (sh - size[1]) // 2))
        pg.display.flip()

    # ------------------------------------------------------------ меню
    def set_menu(self, m):
        self.menu = m
        self.audio.play("menu")

    def close_menu(self):
        self.menu = None

    def title_menu(self):
        run = self.sf.run
        items = []
        if run:
            items.append(Item(lambda: f'{tr("cont")} ({completion(self.sf.run, self.sf.meta)}%)', self.continue_run))
        items += [Item(tr("slots"), lambda: self.set_menu(self.slots_menu())),
                  Item(tr("play"), lambda: self.set_menu(self.diff_menu())),
                  Item(tr("quests"), lambda: self.set_menu(self.quests_menu())),
                  Item(tr("settings"), lambda: self.set_menu(self.settings_menu())),
                  Item(tr("boosty"), self.open_boosty),
                  Item("Об игре" if i18n.lang() == "ru" else "About", self.show_about),
                  Item(tr("check_updates"), self.check_updates),
                  Item(tr("quit"), self.quit)]
        items.insert(3 if run else 2, Item("DLC и моды" if i18n.lang() == "ru" else "DLC and mods", self.content_menu))
        return Menu(TITLE, tr("select_operation"), items, w=518, icon="i", x=56)

    def show_about(self):
        russian = i18n.lang() == "ru"
        items = [
            Item("itch.io", lambda: webbrowser.open(ITCH_URL)),
            Item("Лицензия" if russian else "License", self.show_license),
            Item(tr("back"), self.to_title),
        ]
        line = ("Бесплатная игра. Автор и разработчик" if russian else "Free game. Creator and developer")
        self.set_menu(Menu(CREDIT_TITLE, f"{line} · © 2026 {AUTHOR} · v{VERSION}", items,
                           icon="i", on_back=self.to_title))

    def show_license(self):
        path = Path(self.assets).parent / "LICENSE.txt"
        license_text = path.read_text(encoding="utf-8-sig")
        russian = i18n.lang() == "ru"
        paragraphs = license_text.split("\n\n")
        details = paragraphs[1:3] if russian else paragraphs[3:4]
        self.set_menu(Menu("Лицензия" if russian else "License",
                           " ".join(" ".join(line.splitlines()) for line in details),
                           [Item(tr("back"), self.show_about)], w=750, icon="i", on_back=self.show_about))

    def content_menu(self):
        ru = i18n.lang() == "ru"
        items = [Item(f"{'DLC' if category == 'dlcs' else 'MOD'} · {name[not ru]}",
                      lambda pack=(category, slug, name, rooms): self.start_episode(pack))
                 for category, slug, name, rooms in episode.packages()]
        title = "DLC и моды" if ru else "DLC and mods"
        self.content_page(title, items, 0)

    def content_page(self, title, packages, page):
        back = self.to_title
        ru = i18n.lang() == "ru"
        items = list(packages[page * 5:(page + 1) * 5])
        if page:
            items.append(Item("Предыдущая страница" if ru else "Previous page",
                              lambda: self.content_page(title, packages, page - 1)))
        if (page + 1) * 5 < len(packages):
            items.append(Item("Следующая страница" if ru else "Next page",
                              lambda: self.content_page(title, packages, page + 1)))
        items.extend([
            Item("Руководство по модам" if ru else "Modding guide",
                 lambda: webbrowser.open("https://github.com/Kotyarkich/Kitty-Memory-Leap/blob/main/docs/MODDING.md")),
            Item(tr("back"), back),
        ])
        line = "" if packages else ("Дополнения пока не установлены." if ru else "No add-ons installed yet.")
        self.set_menu(Menu(title, line, items, w=660, icon="i", on_back=back))

    def start_episode(self, package):
        category, slug, self.episode_name, self.episode = package
        self.official_episode = category == "dlcs" and slug == "between-beats"
        save_name = "between-beats.save.json" if self.official_episode else f"{category}-{slug}.save.json"
        path = str(Path(self.main_save.path).with_name(save_name))
        self.sf = SaveFile(path)
        self.sf.data["settings"] = self.main_save.settings
        run = self.sf.run
        if not run or run.get("episode_finished") or not episode.FIRST <= run["level"] < episode.FIRST + len(self.episode):
            run = self.sf.new_run(1)
            run.update(level=episode.FIRST, cassette_level=episode.FIRST)
            self.sf.save()
        self.known_achievements.clear()
        self.achievement_queue.clear()
        self.start_play()

    def load_episode_room(self, idx, show_scene):
        data = self.episode[idx - episode.FIRST]
        run = self.sf.run
        save = copy.deepcopy(run.get("save")) if idx == run.get("cassette_level") else None
        run.update(level=idx, cassette_level=idx, save=save)
        self.sf.save()
        self.world = World(episode.make_room(idx, data), get_diff(1), save=save)
        self.world.episode_label = f"{self.episode_name[i18n.lang() != 'ru']} · {idx - episode.FIRST + 1}/{len(self.episode)}"
        self.audio.music(track="score_68")
        self.scene = self.dialogue = None
        if show_scene:
            ru, en = data["title"]
            line_ru, line_en = data["lines"]
            self.scene = Scene(idx, i18n.lang() == "ru", ("memory", ru, en, (line_ru,), (line_en,)))

    def open_boosty(self):
        """Open the creator support page without leaving the game process."""
        try:
            webbrowser.open("https://boosty.to/prodigydev/purchase/3369196", new=2)
            self.say(tr("boosty_thanks"))
        except Exception:
            self.say(tr("browser_failed"))

    def slots_menu(self):
        def label(i):
            info = self.sf.slot_summary(i)
            mark = "> " if i == self.sf.active_slot else "  "
            if not info:
                return mark + tr("slot_empty").format(n=i + 1)
            minutes = int(info["time"] // 60)
            return mark + tr("slot_detail").format(
                n=i + 1, percent=info["progress"], time=f"{minutes}:{int(info['time'] % 60):02d}", cats=info["cats"])

        def select(i):
            self.sf.select_slot(i)
            self.known_achievements = {q[0] for q in Q.QUESTS if Q.is_done(self.sf.meta, q)}
            self.achievement_queue.clear()
            self.achievement_ticks = 0
            self.set_menu(self.title_menu())

        items = [Item(lambda i=i: label(i), lambda i=i: select(i)) for i in range(SLOT_COUNT)]
        items.append(Item(tr("back"), lambda: self.set_menu(self.title_menu())))
        return Menu(tr("slots"), tr("slot_hint"),
                    items, w=620, icon="i", on_back=lambda: self.set_menu(self.title_menu()))

    def diff_menu(self):
        items = [Item(tr(d["key"]), (lambda i=i: self.new_game(i))) for i, d in enumerate(DIFFS)
                 if i < 4 or self.sf.settings.get("iwbte_rage_unlocked")]
        items.append(Item(tr("back"), lambda: self.set_menu(self.title_menu())))
        m = Menu(tr("diff_title"), "", items, icon="w", on_back=lambda: self.set_menu(self.title_menu()))
        m.sel = 1
        return m

    def quests_menu(self, page=0):
        meta = self.sf.meta
        lines = []
        unlocked = [q for q in Q.QUESTS if Q.is_done(meta, q)]
        for q in unlocked[page * 12:(page + 1) * 12]:
            lines.append(Q.title(q))
        items = []
        if page:
            items.append(Item("←", lambda: self.set_menu(self.quests_menu(page - 1))))
        if len(unlocked) > (page + 1) * 12:
            items.append(Item("→", lambda: self.set_menu(self.quests_menu(page + 1))))
        items.append(Item(tr("back"), lambda: self.set_menu(self.title_menu())))
        empty = tr("no_achievements")
        return Menu(tr("quests_title"), "\n".join(lines) or empty, items,
                    w=520, icon="i", on_back=lambda: self.set_menu(self.title_menu()))

    def settings_menu(self):
        st = self.sf.settings

        def back():
            self.set_menu(self.pause_menu() if self.world else self.title_menu())

        def adjust_volume(delta):
            st["volume"] = max(0, min(200, st.get("volume", 100) + delta))
            self.audio.volume = st["volume"] / 100
            self.audio.music(st["music"])
            self.sf.save()

        def tog(key, d=0):
            st[key] = not st[key]
            self.audio.music_on, self.audio.sfx_on = st["music"], st["sfx"]
            self.audio.music(st["music"])
            self.sf.save()

        onoff = lambda v: tr("on") if v else tr("off")
        items = [
            Item(lambda: "%s: %s" % (tr("lang"), dict(i18n.LANGS).get(st["lang"], "English")),
                 lambda: self.set_menu(self.language_menu())),
            Item(lambda: "%s: %s" % (tr("music"), onoff(st["music"])), lambda: tog("music"), lambda d: tog("music")),
            Item(lambda: "%s: %s" % (tr("sfx"), onoff(st["sfx"])), lambda: tog("sfx"), lambda d: tog("sfx")),
            Item(tr("audio_device"),
                 self.open_audio_outputs),
            Item(lambda: (tr("fullscreen") + ": ")
                 + onoff(self.fullscreen), self.toggle_fullscreen, lambda d: self.toggle_fullscreen()),
            Item(lambda: "CRT / Glitch: %s" % onoff(st.get("effects", True)), lambda: tog("effects"), lambda d: tog("effects")),
            Item(lambda: f"{tr('volume')}: {st.get('volume', 100)}%",
                 adj=lambda d: adjust_volume(d * 5)),
            Item(tr("controls"), lambda: self.set_menu(self.controls_menu())),
            Item(lambda: "%s: %d" % (tr("skin"), self.selected_skin() + 1), lambda: self.set_menu(self.skin_menu())),
            Item(tr("back"), back),
        ]
        return Menu(tr("settings"), tr("settings_hint"), items, w=540, icon="i",
                    on_back=back)

    def open_audio_outputs(self, page=0, error=False):
        ru = i18n.lang() == "ru"
        settings = self.sf.settings
        devices = self.audio.output_devices()
        page_size = 6
        page = min(page, max(0, (len(devices) - 1) // page_size))
        back = lambda: self.set_menu(self.settings_menu())

        def choose(device):
            if self.audio.select_output(device):
                settings["audio_output"] = device
                self.sf.save()
                self.open_audio_outputs(page)
            else:
                self.open_audio_outputs(page, error=True)

        def label(device):
            name = device or (tr("system_default"))
            selected = self.audio.ok and self.audio.device == device
            name = name if len(name) <= 61 else name[:60] + "…"
            return ("✓ " if selected else "") + name

        def item(device):
            return Item(label(device), lambda: choose(device))

        items = [item(None), *(item(device) for device in devices[page * page_size:(page + 1) * page_size])]
        if page:
            items.append(Item(tr("previous_page"), lambda: self.open_audio_outputs(page - 1)))
        if (page + 1) * page_size < len(devices):
            items.append(Item(tr("next_page"), lambda: self.open_audio_outputs(page + 1)))
        items.append(Item(tr("back"), back))
        if error:
            message = tr("audio_failed")
        elif settings.get("audio_output") and self.audio.device != settings["audio_output"]:
            message = (tr("audio_fallback"))
        elif not devices:
            message = tr("audio_system")
        else:
            message = tr("audio_immediate")
        self.set_menu(Menu(tr("audio_output"), message, items, w=660, icon="i", on_back=back))

    def control_key(self, action):
        controls = self.sf.settings.get("controls", {})
        default = getattr(self.pg, CONTROLS[action][0])
        value = controls.get(action, default)
        return value if isinstance(value, int) else default

    def control_name(self, action):
        key = self.control_key(action)
        return self.pg.key.name(key).upper() if hasattr(self.pg, "key") else CONTROLS[action][0][2:].upper()

    def controls_menu(self, capture=None):
        self.pending_control = capture
        ru = i18n.lang() == "ru"
        def reset():
            self.sf.settings["controls"] = {}
            self.sf.save()
            self.set_menu(self.controls_menu())
        def back():
            self.pending_control = None
            self.set_menu(self.settings_menu())
        items = [Item(lambda action=action: tr(action) + "  ·  " + self.control_name(action),
                      lambda action=action: self.set_menu(self.controls_menu(action)))
                 for action in CONTROLS]
        items.extend((Item(tr("reset_bindings"), reset), Item(tr("back"), back)))
        if capture:
            message = tr("bind_press")
        else:
            message = tr("bind_select")
        return Menu(tr("controls"), message, items, w=570, icon="i", on_back=back)

    def bind_control(self, key):
        selected = self.pending_control
        pg = self.pg
        if key == pg.K_ESCAPE:
            self.set_menu(self.controls_menu())
        elif key not in (pg.K_RETURN, getattr(pg, "K_F11", -1), getattr(pg, "K_s", -1)):
            mapping = self.sf.settings.setdefault("controls", {})
            assigned = self.control_key(selected)
            other = next((name for name in CONTROLS if name != selected and self.control_key(name) == key), None)
            if other:
                mapping[other] = assigned
            mapping[selected] = key
            self.sf.save()
            self.set_menu(self.controls_menu())
        self.down.clear()
        self.pressed.clear()
        self.released.clear()

    def available_skins(self):
        skins = set(Q.unlocked_skins(self.sf.meta))
        run = self.sf.run
        if run and run["diff"] == 4:
            skins.update(run.get("iwbte_skins", ()))
            skins.add(IWBTE_EXPLORER)
        return skins

    def selected_skin(self):
        run = self.sf.run
        default_skin = IWBTE_EXPLORER if run and run["diff"] == 4 else 0
        skin = self.sf.meta.get("selected_skin", default_skin)
        return skin if skin in self.available_skins() else 0

    def skin_menu(self, in_game=False):
        unlocked = self.available_skins()
        seen = set(self.sf.meta.get("seen_skins", [0]))

        def label(i):
            if i == self.selected_skin():
                mark = "✓"
            elif i not in unlocked:
                return "???"
            elif i not in seen:
                mark = "!"
            else:
                mark = " "
            return "%s  %s" % (mark, tr("iwbte_explorer") if i == IWBTE_EXPLORER else Q.SKINS[i])

        def select(i):
            if i not in unlocked:
                self.audio.play("warn")
                return
            self.sf.meta["selected_skin"] = i
            self.sf.meta["seen_skins"] = sorted(seen | {i})
            self.sf.save()
            if self.world:
                self.world.player_skin = i
                self.world.pbullets.clear()
            self.set_menu(self.skin_menu(in_game))

        count = len(Q.SKINS) + (IWBTE_EXPLORER in unlocked)
        items = [Item(lambda i=i: label(i), lambda i=i: select(i)) for i in range(count)]
        def close():
            self.set_menu(None if in_game else self.settings_menu())

        items.append(Item(tr("back"), close))
        return SkinMenu(tr("skin"), tr("skin_legend"), items,
                        unlocked=unlocked,
                        selected_skin=self.selected_skin, w=590, icon="i",
                        on_back=close)

    def language_menu(self):
        def select(code):
            self.sf.settings["lang"] = code
            i18n.set_lang(code)
            self.sf.save()
            self.set_menu(self.settings_menu())
        items = [Item(name, lambda code=code: select(code)) for code, name in i18n.LANGS]
        items.append(Item(tr("back"), lambda: self.set_menu(self.settings_menu())))
        return Menu(tr("lang"), tr("language_hint"), items, w=500, icon="i",
                    on_back=lambda: self.set_menu(self.settings_menu()))

    def pause_menu(self):
        items = [Item(tr("resume"), self.close_menu)]
        if self.sf is self.main_save:
            items.append(Item(tr("completion"), self.show_completion))
        if self.world and iwbte.contains(self.world.level.idx):
            items.append(Item(tr("iwbte_characters"), lambda: self.set_menu(self.skin_menu(in_game=True))))
            if self.sf.run.get("redstone"):
                items.append(Item(tr("settings"), lambda: self.set_menu(self.settings_menu())))
        items.extend((Item(tr("to_menu"), self.to_title), Item(tr("quit"), self.quit)))
        return Menu(tr("pause"), f"{CREDIT_TITLE} © {AUTHOR}", items, icon="w", on_back=self.close_menu)

    def show_completion(self):
        ru = i18n.lang() == "ru"
        run, meta = self.sf.run, self.sf.meta
        labels = tuple(map(tr, ("campaign", "cats_secrets", "rifts", "secret_bosses", "hideout", "ending")))
        rows = [f"{label} {done}/{total}" for label, (done, total) in zip(labels, milestones(run, meta))]

        def back():
            self.set_menu(self.pause_menu())

        title = f"{tr('completion')} {completion(run, meta)}%"
        self.set_menu(Menu(title, "   ·   ".join(rows), [Item(tr("back"), back)], w=580, icon="i", on_back=back))

    def found_all_cats(self):
        return CATS.issubset(self.sf.meta.get("cat_levels", ()))

    def to_title(self):
        self.sf.save()
        if self.sf is not self.main_save:
            self.sf = self.main_save
            self.achievement_queue.clear()
            self.known_achievements = {q[0] for q in Q.QUESTS if Q.is_done(self.sf.meta, q)}
        self.audio.music(track="music_ambient")
        self.world = None
        self.scene = None
        self.ending_scene = None
        self.cache_return = None
        self.state = "menu"
        self.menu = self.title_menu()

    def quit(self):
        self.sf.save()
        self.running = False

    # ------------------------------------------------------------ игра
    def new_game(self, diff):
        if diff == 4 and not self.sf.settings.get("iwbte_rage_unlocked"):
            return
        if diff == 4:
            collection = sorted(self.available_skins() - {IWBTE_EXPLORER})
            equipped = self.sf.meta.get("selected_skin", IWBTE_EXPLORER)
            if equipped not in collection:
                equipped = IWBTE_EXPLORER
        run = self.sf.new_run(diff)
        if diff == 4:
            run.update(level=iwbte.FIRST, cassette_level=iwbte.FIRST, pancakes=0, iwbte_skins=collection)
            self.sf.meta["selected_skin"] = equipped
            self.sf.save()
        self.known_achievements.clear()
        self.achievement_queue.clear()
        self.achievement_ticks = 0
        self.menu = None
        self.start_play()

    def continue_run(self):
        self.menu = None
        self.start_play()

    def start_play(self):
        run = self.sf.run
        self.diff_id = run["diff"]
        self.resume_checkpoint()
        self.state = "play"
        self.menu = None

    def resume_checkpoint(self, show_scene=True):
        run = self.sf.run
        checkpoint = run.get("cassette_level", run["level"])
        if "defeated_bosses" not in run:
            # Legacy slots can prove secret wins and a key saved in an arena.
            old_secret_flags = ((ENTK_LEVEL, "entk_defeated"), (TERRARIA_LEVEL, "terraria_defeated"),
                                (MANIR_LEVEL, "manir_defeated"))
            run["defeated_bosses"] = [room for room, flag in old_secret_flags if self.sf.meta.get(flag)]
        if checkpoint in ARENA_ROOMS and run.get("save"):
            if run["save"].get("key") and checkpoint not in run["defeated_bosses"]:
                run["defeated_bosses"].append(checkpoint)
            destination = before_arena(checkpoint)
            lead = gen_level(destination, run["diff"])
            portal_entry = destination in (RIFT_ROOMS[MANIR_LEVEL][0], RIFT_ROOMS[TERRARIA_LEVEL][0])
            ledge = lead.chain[0 if portal_entry else -1]
            run["cassette_level"] = checkpoint = destination
            run["save"] = dict(x=ledge.x + 8, y=ledge.y - PH, key=not portal_entry)
            self.sf.save()
        self.defeated_bosses = set(run["defeated_bosses"])
        if not self.sf.meta.get("unarchiver_defeated") or (
                run["diff"] == 3 and not self.sf.settings.get("iwbte_rage_unlocked")):
            self.defeated_bosses.discard(ENTK_LEVEL)
        if run.get("saw_ending"):
            self.defeated_bosses.add(LEVELS)
        self.cleared_rooms = set(run.get("cleared_rooms", ()))
        self.load_level(checkpoint, show_scene=show_scene)

    def back_room(self, room):
        if self.sf is not self.main_save:
            return None
        if iwbte.contains(room):
            return room - 1 if room > iwbte.FIRST else None
        if room == EPILOGUE_ROOM:
            return LEVELS
        if room == SECRET_LEVEL and LEVELS in self.defeated_bosses:
            return EPILOGUE_ROOM
        if room == ENTK_LEVEL:
            return 5
        if room in RIFT_ROOMS:
            origin = RIFT_ROOMS[room][0]
            return next((source for source, pair in RIFT_ROOMS.items()
                         if pair == (origin, room)), origin)
        if EXTENDED_ROUTE < room <= EXTENDED_ROUTE + LEVELS:
            return room - EXTENDED_ROUTE
        if 1 < room <= LEVELS:
            return room - 1 if is_boss(room - 1) else EXTENDED_ROUTE + room - 1
        return None

    def load_level(self, idx, show_scene=True, from_right=False):
        if self.sf is not self.main_save and episode.FIRST <= idx < episode.FIRST + len(self.episode):
            self.load_episode_room(idx, show_scene)
            return
        run = self.sf.run
        run.setdefault("cassette_level", run["level"])
        run["level"] = idx
        if idx == SECRET_LEVEL:
            self.record_completion(idx)
        L = gen_level(idx, run["diff"])
        if idx in episode.ARTIFACTS and L.chain:
            (dx, dy), name, note, icon = episode.ARTIFACTS[idx]
            first = L.chain[0]
            L.story_item = ((first.x + min(dx, first.w - 8), first.y + dy), name, note, icon)
        if idx in (ENTK_LEVEL, iwbte.LAST):
            self.audio.music(False)
        elif iwbte.contains(idx):
            self.audio.music(track="iwbte-overworld")
        else:
            score_idx = idx - CACHE_OFFSET if idx > CACHE_OFFSET else idx - EXTENDED_ROUTE if idx > EXTENDED_ROUTE else idx
            self.audio.music(track=f"score_{score_idx:02d}")
        save = copy.deepcopy(run["save"]) if idx == run["cassette_level"] and not from_right else None
        if save and not save.get("shot_origin") and L.lesson and not L.boss:
            x, y = save["x"], save["y"]
            support = any(p.x - 10 < x < p.right and -4 <= p.y - (y + 22) <= 110 for p in L.plats)
            if not support:
                save.update(x=L.start[0], y=L.start[1])
                run["save"] = copy.deepcopy(save)
                self.sf.save()
        story = self.sf.meta.get("story", {})
        variant = None
        if idx in (43, 69):
            if story.get("corrupt", 0) >= 2:
                variant = 19
            elif story.get("archive", 0) > 0 or story.get("trust", 0) < 0:
                variant = 20
        self.world = World(L, get_diff(run["diff"]), save=save, boss_variant=variant,
                           boss_defeated=idx in self.defeated_bosses, room_cleared=idx in self.cleared_rooms)
        self.world.carrying_core = run.get("niko_delivery") == "carrying"
        self.world.god = self.admin_god
        self.world.speedy_run = self.admin_speedy_run
        self.world.player_damage = self.admin_damage
        if iwbte.contains(idx):
            self.world.player_damage *= 1 + .5 * run.get("damage_upgrades", 0)
            self.world.gear_bonus = run.get("gear_upgrades", 0)
            self.world.iwbte_state = run.setdefault("iwbte_field", {})
            self.world.iwbte_tree_cut = run.get("tree_cut", False)
            self.world.iwbte_pancakes = run.get("pancakes", 0)
        if idx == LEVELS and self.world.boss:
            self.world.boss.core_control = story.get("corrupt", 0)
            self.world.boss.sp *= 1.12 if self.world.boss.core_control >= 2 else .78
        if from_right and (self.world.gate_open or not L.boss):
            ledge = max(L.plats, key=lambda p: p.right)
            self.world.p.x = min(W - TILE - PW - 3, ledge.right - PW - 6)
            self.world.p.y = ledge.y - PH
            self.world.p.facing = -1
        self.ending_scene = None
        if idx == TERRARIA_LEVEL:
            self.audio.music(track="root-eye-score")
            if self.world.boss:
                self.load_root_eye_art()
        elif idx == MANIR_LEVEL:
            self.audio.music(track="music_manir")
        elif idx == EPILOGUE_ROOM:
            self.audio.music(track="music_afterglow")
        elif idx in RIFT_ROOMS:
            self.audio.music(track="music_blackout")
        elif 62 <= idx <= LEVELS and story.get("corrupt", 0) >= 2:
            self.audio.music(track="music_corrupt_final" if idx >= 73 else "music_blackout")
        elif 74 <= idx <= LEVELS and not L.boss:
            self.audio.music(track="music_last_memory")
        self.world.entk_closed = ENTK_LEVEL in self.defeated_bosses
        self.world.player_skin = self.selected_skin()
        story = self.sf.meta.get("story", {})
        campaign_idx = idx - CACHE_OFFSET if idx > CACHE_OFFSET else idx - EXTENDED_ROUTE if idx > EXTENDED_ROUTE else idx
        self.world.distortion = (5 if idx in RIFT_ROOMS else
                                 max(0, campaign_idx - 49) // 4 + story.get("corrupt", 0)
                                 if 50 <= campaign_idx <= LEVELS else 0)
        self.world.story_theme = (L.theme + min(3, story.get("corrupt", 0))) % 7
        if (idx - CACHE_OFFSET if idx > CACHE_OFFSET else idx) in self.sf.meta["cat_levels"]:
            self.world.cat = None
        self.t = 0
        self.dead_wait = 0
        meta = self.sf.meta
        def campaign_room(room):
            if EXTENDED_ROUTE < room <= EXTENDED_ROUTE + LEVELS:
                return room - EXTENDED_ROUTE
            return room if 1 <= room <= LEVELS else 0

        if "campaign_best" not in meta:
            known = (*run.get("cleared_rooms", ()), *meta.get("completion_rooms", ()),
                     run.get("cassette_level", 1))
            meta["campaign_best"] = LEVELS if run.get("saw_ending") else max(map(campaign_room, known))
        if campaign_room(idx) > meta["campaign_best"]:
            meta["campaign_best"] = campaign_room(idx)
            self.check_achievements()
        self.dialogue = None
        self.start_story_briefing(idx)
        self.scene = None
        if show_scene and idx != ENTK_LEVEL and not iwbte.contains(idx) and not getattr(self.args, "level", None):
            self.start_room_scenes(idx)
        if idx in RIFT_ROOMS and idx not in (TERRARIA_LEVEL, MANIR_LEVEL):
            lines = (
                "Лог 01. Ядро копировало память погибших хранителей. Отсюда голоса в стенах.",
                "Лог 02. Ты не первый Кот. Каждый перезапуск стирал твоё имя, но кассета хранила почерк.",
                "Лог 03. Разломы оставил прежний хранитель. Они дают тебе последнее слово в перезагрузке.",
            )
            origin, destination = RIFT_ROOMS[idx]
            line = lines[(origin + idx) % len(lines)] if destination == origin else "Идите на свет. Следующий фрагмент впереди."
            self.dialogue = [line, 0, 420]

    def start_room_scenes(self, room):
        seen = self.sf.run.setdefault("scenes_seen", [])
        boards = CAMPAIGN_SCENES.get(room)
        if boards is None:
            if room in SCENES and room not in seen:
                seen.append(room)
                self.scene = Scene(room, i18n.lang() == "ru")
            return

        pending = iter(entry for entry in boards if entry[0] not in seen)

        def next_scene():
            entry = next(pending, None)
            if entry is None:
                return
            scene_id, *board = entry

            def finish():
                seen.append(scene_id)
                self.sf.save()
                next_scene()

            self.scene = Scene(room, i18n.lang() == "ru", board, on_finish=finish,
                               sequence_id=scene_id)

        next_scene()

    def load_root_eye_art(self):
        pg = self.pg
        if not hasattr(pg, "mask"):
            return
        boss = self.world.boss
        frames = []
        for phase in (1, 2):
            art = pg.image.load(os.path.join(self.assets, f"root-eye-phase-{phase}.png")).convert_alpha()
            size = (round(art.get_width() * boss.h / art.get_height()), boss.h)
            art = pg.transform.scale(art, size)
            orientations = []
            for index in range(16):
                rotated = pg.transform.rotate(art, 180 - index * 22.5)
                width, height = rotated.get_size()
                offset = ((boss.w - width) // 2, (boss.h - height) // 2)
                hit = rotated.copy()
                hit.fill((255, 85, 85, 255), special_flags=pg.BLEND_RGBA_MULT)
                mask = pg.mask.from_surface(rotated)
                rows = []
                for y in range(height):
                    x = 0
                    while x < width:
                        if not mask.get_at((x, y)):
                            x += 1
                            continue
                        start = x
                        while x < width and mask.get_at((x, y)):
                            x += 1
                        rows.append((offset[0] + start, offset[1] + y, x - start, 1))
                orientations.append((rotated, hit, offset, tuple(rows)))
            frames.append(tuple(orientations))
        boss.phase_art = tuple(frames)

    def console_key(self, event):
        pg = self.pg
        key = event.key
        if not self.console_enabled and self.state == "menu":
            letters = {getattr(pg, "K_" + ch, -1): ch for ch in "entk"}
            self.console_sequence = (self.console_sequence + letters[key])[-4:] if key in letters else ""
            self.console_enabled = self.console_sequence == "entk"
        mark = getattr(event, "unicode", "")
        if self.console_enabled and (key == getattr(pg, "K_BACKQUOTE", -1)
                                     or mark in ("~", "`", "ё", "Ё")):
            self.console_open = not self.console_open
            self.console_input = ""
            self.down.clear()
            self.pressed.clear()
            self.released.clear()
            return True
        if not self.console_open:
            return False
        if key == pg.K_ESCAPE:
            self.console_open = False
        elif key == pg.K_RETURN:
            self.console_open = False
            self.run_console(self.console_input.strip().lower())
        elif key == getattr(pg, "K_BACKSPACE", -1):
            self.console_input = self.console_input[:-1]
        elif mark.isascii() and mark.isalpha() and len(self.console_input) < 32:
            self.console_input += mark
        return True

    def run_console(self, command):
        world = self.world
        if command in ("godon", "godoff"):
            self.admin_god = command == "godon"
            if world:
                world.god = self.admin_god
        elif command in ("fireon", "fireoff", "ssshoton", "ssshotoff"):
            self.admin_damage = {"fireon": 4, "ssshoton": 8}.get(command, 1)
            if world:
                world.player_damage = self.admin_damage
        elif command in ("speedyrunon", "speedyrunoff"):
            self.admin_speedy_run = command == "speedyrunon"
            if world:
                world.speedy_run = self.admin_speedy_run
        elif command == "unlock":
            self.sf.meta["admin_all_unlocked"] = True
            self.sf.save()
        elif command == "ofcource" and world:
            self.set_menu(self.skin_menu(in_game=True))
        elif command in ("next", "back") and world:
            current = world.level.idx
            if command == "back":
                target = self.back_room(current)
            else:
                number = current - EXTENDED_ROUTE if EXTENDED_ROUTE < current <= EXTENDED_ROUTE + LEVELS else current
                target = number + 1 if 1 <= number < LEVELS else None
            if target:
                self.menu = self.scene = None
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(target, show_scene=False))
        elif command in ("phase", "bosskip") and world and world.boss and world.boss.alive:
            boss = world.boss
            boss.intro = 0
            boss.damage_cool = 0
            if command == "phase" and boss.n == 17:
                boss.phase_skipped = True
                boss.act = min(4, boss.act + 1)
                boss.tick = 0
                boss.attack = None
                boss._clear_attack()
            elif command == "phase" and boss.phase() < (3 if boss.n == 21 else 2):
                threshold = (.70, .40, .20)[boss.phase()] if boss.n == 21 else (.66, .33)[boss.phase()]
                boss.hp = max(1, min(boss.hp, int(boss.maxhp * threshold) - 1))
            else:
                boss.hp = 0
                boss.alive = False
                world._boss_dead()
                if boss.n == 17:
                    boss.phase_skipped = True
                    world.events.append("entk_victory")
                self.handle_world_events(world.pop_events())

    def handle_events(self):
        pg = self.pg
        focus_lost = getattr(pg, "WINDOWFOCUSLOST", None)
        for e in pg.event.get():
            if e.type == pg.QUIT:
                self.quit()
            elif e.type == pg.KEYDOWN:
                if self.console_key(e):
                    continue
                if (e.key == getattr(pg, "K_n", -1) and self.world and iwbte.contains(self.world.level.idx)
                        and self.sf.run.get("finger") and not self.menu and not self.pending_control):
                    self.sf.run["auto_skip"] = not self.sf.run.get("auto_skip")
                    self.sf.save()
                    continue
                if self.pending_control:
                    self.bind_control(e.key)
                    continue
                self.pressed.add(e.key)
                self.down.add(e.key)
                if e.key == getattr(pg, "K_F11", None) and not self.overlay_on:
                    self.toggle_fullscreen()
            elif e.type == pg.KEYUP:
                self.released.add(e.key)
                self.down.discard(e.key)
            elif focus_lost is not None and e.type == focus_lost:
                self.down.clear()
                self.pressed.clear()
                self.released.clear()
                if self.state == "play" and self.menu is None and self.world and self.world.alive:
                    self.menu = self.pause_menu()

    def menu_input(self):
        pg = self.pg
        mp = {pg.K_UP: "up", pg.K_DOWN: "down", pg.K_LEFT: "left", pg.K_RIGHT: "right",
              pg.K_z: "ok", pg.K_RETURN: "ok", pg.K_SPACE: "ok", pg.K_x: "back", pg.K_ESCAPE: "back"}
        for k in sorted(self.pressed):
            if k in mp and self.menu:
                r = self.menu.key(mp[k])
                if r == "move":
                    self.audio.play("menu")
                if self.menu is None:
                    break

    def step(self):
        if self.console_open:
            return
        if self.world and self.world.level.idx in (ENTK_LEVEL, iwbte.LAST):
            self.audio.pause_music(bool(self.menu) or not self.world.alive)
        pg = self.pg
        self.t += 1
        if self.achievement_queue:
            self.achievement_ticks += 1
            if self.achievement_ticks >= 3 * FPS:
                self.achievement_queue.pop(0)
                self.achievement_ticks = 0
        if self.state == "loading":
            self.loader.step()
            if self.loader.complete:
                self.loader = None
                self.state = "splash"
                self.splash_frames = round(1.5 * FPS)
            self.pressed.clear()
            self.released.clear()
            return
        if self.state == "splash":
            self.splash_frames -= 1
            if self.splash_frames <= 0 or self.pressed.intersection((pg.K_RETURN, pg.K_ESCAPE, pg.K_z, pg.K_SPACE)):
                self._after_load()
            self.pressed.clear()
            self.released.clear()
            return
        if self.toast:
            self.toast[1] -= 1
            if self.toast[1] <= 0:
                self.toast = None
        incoming = self.pressed.copy()
        if self.dialogue and not self.scene and not self.ending_scene:
            txt, shown, hold = self.dialogue
            if self.menu is None and pg.K_RETURN in self.pressed:
                self.pressed.discard(pg.K_RETURN)
                if shown < len(txt):
                    shown = len(txt)
                else:
                    hold = 0
            elif shown < len(txt):
                shown += 1
                if shown % 3 == 0:
                    self.audio.play("menu")
            else:
                hold -= 1
            self.dialogue = [txt, shown, hold] if hold > 0 else None
        if self.scene and self.state == "play" and not self.menu:
            scene = self.scene
            skip = any(key in incoming for key in (pg.K_RETURN, getattr(pg, "K_s", -1), pg.K_ESCAPE))
            skip = skip or self.control_key("restart") in self.pressed or self.sf.run.get("auto_skip", False)
            scene.tick += 1
            if isinstance(scene, Scene) and not skip:
                scene.update_sound(self.audio)
            if isinstance(scene, EventScene):
                if not skip:
                    scene.update_sound(self.audio)
            if skip or scene.tick >= sum(scene.cuts):
                self.scene = None
                if scene.on_finish:
                    scene.on_finish()
            if not skip or scene.on_finish or isinstance(scene, EventScene):
                self.pressed.clear()
                self.released.clear()
                return
        ending_scene = getattr(self, "ending_scene", None)
        if ending_scene:
            finale = ending_scene[2]
            skip = pg.K_RETURN in incoming or getattr(pg, "K_s", -1) in incoming
            finale.tick += 1
            if not skip:
                finale.update_sound(self.audio)
            if skip or finale.tick >= sum(finale.cuts):
                self.menu = ending_scene[1]
                self.ending_scene = None
            self.pressed.clear()
            return
        if self.menu:
            self.menu_input()
            self.pressed.clear()
            self.released.clear()
            return
        if self.state == "trans":
            self.trans["t"] += 1
            if self.trans["t"] == 9:
                self.trans["fn"]()
            if self.trans["t"] >= 18:
                self.state = "play" if self.world else "menu"
                self.trans = None
            self.pressed.clear()
            return
        if self.state != "play" or not self.world:
            self.pressed.clear()
            return
        w = self.world
        P, D, Rl = self.pressed, self.down, self.released
        if pg.K_ESCAPE in P:
            self.menu = self.pause_menu()
            self.pressed.clear()
            return
        if self.control_key("restart") in P:
            self.cancel_core_delivery()
            self.cache_return = None
            self.resume_checkpoint(show_scene=False)
            self.down.discard(self.control_key("shoot"))
            self.pressed.clear()
            self.released.clear()
            return
        # Walking left at the entrance returns to the preceding screen.
        if (w.alive and not w.arena_locked and self.control_key("left") in D and w.p.x <= 34
                and abs(w.p.y - w.level.start[1]) <= 51):
            prev = self.back_room(w.level.idx)
            if w.level.idx > CACHE_OFFSET:
                self.finish_level()
                return
            if prev is not None:
                main = w.level.idx <= LEVELS or w.level.idx == EPILOGUE_ROOM or EXTENDED_ROUTE < w.level.idx <= EXTENDED_ROUTE + LEVELS or iwbte.contains(w.level.idx)
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(prev, show_scene=False, from_right=main))
                P.clear()
                return
        if iwbte.contains(w.level.idx):
            if self.sf.run.get("auto_skip") and w.boss and w.boss.intro:
                if not getattr(w.boss, "waiting", False):
                    w.boss.finish_intro()
            if w.alive and self.control_key("use") in P and self.iwbte_interact(w):
                P.clear()
                return
        if w.alive and w.boss and w.boss.intro and not getattr(w.boss, "waiting", False) and (getattr(pg, "K_s", -1) in P or pg.K_RETURN in P):
            w.boss.finish_intro()
        if w.alive and w.distortion >= 3 and w.t % max(31, 108 - 8 * w.distortion) == 0:
            self.audio.play("rupture")
        if w.alive and not w.arena_locked and self.control_key("use") in P and w.level.cache_portal:
            x, y, destination = w.level.cache_portal
            if (w.pcx() - x)**2 + (w.pcy() - y)**2 <= 28**2:
                self.cache_return = w
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(destination))
                P.clear()
                return
        if w.alive and not w.arena_locked and self.control_key("use") in P and w.level.idx in RIFTS:
            x, y = w.level.start
            if abs(w.p.x - x - 67) < 38 and abs(w.p.y - y) < 55:
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(RIFTS[w.level.idx]))
                P.clear()
                return
        if w.alive and self.control_key("use") in P and w.level.story_item:
            (x, y), name, note, _ = w.level.story_item
            if (w.pcx() - x)**2 + (w.pcy() - y)**2 <= 45**2:
                locale = i18n.lang() != "ru"
                self.menu = Menu(name[locale], note[locale], [Item(tr("back"), self.close_menu)],
                                 w=670, icon="i", on_back=self.close_menu)
                found = self.sf.run.setdefault("inspected_objects", [])
                if w.level.idx not in found:
                    found.append(w.level.idx)
                    self.sf.save()
                P.clear()
                return
        if w.alive and self.control_key("use") in P and self.niko_interact(w):
            P.clear()
            return
        inp = Inp(left=self.control_key("left") in D, right=self.control_key("right") in D, jump_p=self.control_key("jump") in P, jump_r=self.control_key("jump") in Rl,
                  shoot=self.control_key("shoot") in D, shoot_p=self.control_key("shoot") in P)
        npc = encounter(w.level.idx, i18n.lang() == "ru")
        if w.alive and self.control_key("use") in P and npc:
            x, y = w.level.start
            if abs(w.p.x - x + 24) < 52 and abs(w.p.y - y) < 42:
                name, line, question, answer = npc
                def reply():
                    self.menu = Menu(name, answer, [Item(tr("back"), self.close_menu)], icon="i")
                self.menu = Menu(name, line, [Item(question, reply), Item(tr("back"), self.close_menu)],
                                 icon="i", on_back=self.close_menu)
                P.clear()
                return
        w.update(inp)
        self.sf.run["time"] += 1.0 / FPS
        self.handle_world_events(w.pop_events())
        self.pressed.clear()
        self.released.clear()

    def add_pancakes(self, amount):
        run = self.sf.run
        run["pancakes"] = run.get("pancakes", 0) + amount
        self.world.iwbte_pancakes = run["pancakes"]
        self.sf.save()

    def iwbte_interact(self, world):
        run = self.sf.run
        if world.level.idx == iwbte.FIRST and abs(world.pcx() - iwbte.TREE_X) < 70 and run.get("axe") and not run.get("tree_cut"):
            run["tree_cut"] = world.iwbte_tree_cut = True
            self.audio.play("glass")
            self.say("Розовое дерево срублено. Вернись к гиду.")
            self.sf.save()
            return True
        if world.level.idx != iwbte.HOUSE or abs(world.pcx() - 236) > 85:
            return False
        if run.get("tree_cut"):
            self.set_menu(self.guide_shop())
        else:
            run["axe"] = True
            self.say("Гид: Возьми топор и сруби розовое дерево. Нажми ↑ рядом со стволом.")
            self.sf.save()
        return True

    def guide_shop(self):
        run = self.sf.run
        offers = (("Урон", "damage_upgrades", 100, 100, 5),
                  ("Снаряжение", "gear_upgrades", 300, 200, 3),
                  ("Лимонная вода", "lemon_water", 25, 0, 1),
                  ("Редстоун", "redstone", 50, 0, 1),
                  ("Палец", "finger", 100, 0, 1))

        def buy(key, price):
            if run.get("pancakes", 0) < price:
                self.audio.play("warn")
                return
            run[key] = run.get(key, 0) + 1
            self.add_pancakes(-price)
            self.world.player_damage = self.admin_damage * (1 + .5 * run.get("damage_upgrades", 0))
            self.world.gear_bonus = run.get("gear_upgrades", 0)
            self.set_menu(self.guide_shop())

        items = []
        for name, key, initial, increment, limit in offers:
            owned = run.get(key, 0)
            if owned < limit:
                price = initial + increment * owned
                items.append(Item(f"{name} · {price}", lambda k=key, p=price: buy(k, p)))
        items.append(Item(tr("back"), self.close_menu))
        return Menu("Магазин гида", f"Блинчики: {run.get('pancakes', 0)}  ·  Лимонная вода: делает… что-то?",
                    items, w=650, on_back=self.close_menu)

    def cancel_core_delivery(self):
        if self.sf.run and self.sf.run.pop("niko_delivery", None):
            self.sf.save()

    def niko_interact(self, world):
        run, meta = self.sf.run, self.sf.meta
        quest = run.get("niko_delivery")
        russian = i18n.lang() == "ru"
        if abs(world.p.y - world.level.start[1]) > 50:
            return False
        if world.level.idx == NIKO_ROOM and abs(world.pcx() - 262) < 70:
            if meta.get("niko_complete"):
                self.say("Нико: Спасибо." if russian else "Niko: Thank you.")
            elif quest == "delivered":
                run.pop("niko_delivery", None)
                meta["niko_complete"] = True
                self.sf.save()
                self.say("Нико теперь доступен" if russian else "Niko unlocked")
            elif not quest:
                run["niko_delivery"] = "carrying"
                world.carrying_core = True
                world.pbullets.clear()
                self.sf.save()
                self.say("Нико: Отнеси ядро на первый экран. Не умирай." if russian
                         else "Niko: Take the core to the first screen. Don't die.")
            return True
        if world.level.idx == 1 and quest == "carrying" and world.pcx() < 150:
            run["niko_delivery"] = "delivered"
            world.carrying_core = False
            self.sf.save()
            self.say("Ядро на месте. Вернись к Нико." if russian else "Core delivered. Return to Niko.")
            return True
        return False

    def handle_world_events(self, evs):
        w, meta, run = self.world, self.sf.meta, self.sf.run
        for e in evs:
            if isinstance(e, tuple) and e[0] == "pancakes":
                self.add_pancakes(e[1])
                self.audio.play("key")
                continue
            if e in SOUND_EVENTS or e in ("glass", "manir_roar"):
                self.audio.play(e)
            if e == "death":
                self.cancel_core_delivery()
                run.pop("iwbte_field", None)
                meta["deaths"] += 1
                run["deaths"] += 1
                if run["deaths"] == 1 and not self.scene and not iwbte.contains(w.level.idx):
                    self.scene = Scene(w.level.idx, i18n.lang() == "ru", FIRST_DEATH)
                if w.boss and w.boss.alive:
                    failed = run.setdefault("boss_failures", [])
                    if w.level.idx not in failed:
                        failed.append(w.level.idx)
            elif e == "key":
                meta["keys"] += 1
                self.say(tr("key_got"))
            elif e == "djump":
                meta["djumps"] += 1
            elif e == "enemy_dead":
                meta["kills"] += 1
            elif e == "strange_fall":
                if not meta.get("strange_fall") and not iwbte.contains(w.level.idx):
                    meta["strange_fall"] = 1
                    self.scene = EventScene(i18n.lang() == "ru", w.player_skin)
            elif e == "ad_broken":
                meta["ads_broken"] = meta.get("ads_broken", 0) + 1
            elif e == "window_shattered":
                meta["windows_shattered"] = meta.get("windows_shattered", 0) + 1
            elif e == "boss_phase":
                if 1 <= w.level.idx <= LEVELS and w.boss and w.boss.phase() >= 1:
                    track = f"pressure_{min(3, (w.level.idx - 1) // 20)}"
                    if self.audio.track != track:
                        self.audio.music(track=track)
            elif e == "boss_dead":
                if w.level.idx == iwbte.LAST:
                    self.audio.music(False)
                self.defeated_bosses.add(w.level.idx)
                run["defeated_bosses"] = sorted(self.defeated_bosses)
                types = meta.setdefault("boss_types", [])
                if w.level.idx != iwbte.LAST and w.boss.n not in types:
                    types.append(w.boss.n)
                def finish_victory():
                    w.boss.y = H + w.boss.h
                    if w.level.idx == ENTK_LEVEL:
                        self.finish_level()

                self.scene = EventScene(i18n.lang() == "ru", w.player_skin, w.boss, finish_victory)
                meta["bosses"] += 1
                if run["diff"] >= 2 and w.level.idx not in run.get("boss_failures", ()):
                    clean = meta.setdefault("clean_boss_rooms", [])
                    if w.level.idx not in clean:
                        clean.append(w.level.idx)
                    meta["clean_boss_count"] = len(clean)
                if w.boss.final and run["diff"] == 3:
                    meta["rage_core"] = 1
                if w.level.idx == TERRARIA_LEVEL:
                    meta["terraria_defeated"] = 1
                elif w.level.idx == MANIR_LEVEL:
                    meta["manir_defeated"] = 1
                self.sf.save()
            elif e == "counterfire_hit":
                meta["counterfire_hits"] = meta.get("counterfire_hits", 0) + 1
            elif e == "eye_dash":
                self.audio.play("eye-dash")
            elif e == "cat":
                lv = meta["cat_levels"]
                origin = w.level.idx - CACHE_OFFSET if w.level.idx > CACHE_OFFSET else w.level.idx
                if origin not in lv:
                    lv.append(origin)
                if origin in Q.RELICS:
                    meta["relic_" + str(origin)] = 1
                meta["cats"] = len(lv)
                self.sf.save()
                self.say(tr("cat_got"))
                self.start_easter_dialogue(origin)
            elif e == "save":
                if w.save.get("shot_origin"):
                    meta["cassette_shots"] = meta.get("cassette_shots", 0) + 1
                run["cassette_level"] = w.level.idx
                run["save"] = copy.deepcopy(w.save)
                run["defeated_bosses"] = sorted(self.defeated_bosses)
                run["cleared_rooms"] = sorted(self.cleared_rooms)
                self.say(tr("saved"))
                self.sf.save()
            elif e == "entk_portal":
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(ENTK_LEVEL))
            elif e == "prince_music":
                self.audio.music(track="dark-prince", start=0)
            elif e == "prince_seek":
                self.audio.music(track="dark-prince", start=iwbte.INTRO_SECONDS)
            elif e == "entk_music_skip":
                self.audio.music(track="entk-battle", start=21)
            elif e == "entk_music":
                self.audio.music(track="entk-battle")
            elif e == "entk_troll":
                self.audio.music(track="entk_troll")
            elif e == "entk_victory":
                self.defeated_bosses.add(ENTK_LEVEL)
                meta["entk_defeated"] = 1
                meta["unarchiver_defeated"] = 1
                if run["diff"] == 3 and not w.boss.phase_skipped:
                    self.sf.settings["iwbte_rage_unlocked"] = True
                self.sf.save()
            elif e == "level_done":
                if w.level.idx not in self.cleared_rooms:
                    self.cleared_rooms.add(w.level.idx)
                    meta["levels"] += 1
                self.record_completion(w.level.idx)
                self.finish_level()
        self.check_achievements()

    def record_completion(self, room):
        rooms = self.sf.meta.setdefault("completion_rooms", [])
        if room not in rooms:
            rooms.append(room)
            self.sf.save()

    def check_achievements(self):
        earned = [q for q in Q.QUESTS if q[0] not in self.known_achievements and Q.is_done(self.sf.meta, q)]
        if earned:
            self.known_achievements.update(q[0] for q in earned)
            self.achievement_queue.extend(Q.title(q) for q in earned)
            self.sf.save()

    def say(self, txt):
        self.toast = [txt, 90]

    def start_easter_dialogue(self, level):
        """Original typewriter-style secret messages; no borrowed game dialogue."""
        lines = {
            "ru": ["Кот: ты действительно нашёл резервную память?", "Кот: это не баг. Это секретный мур-код.",
                   "Кот: не доверяй окнам с красной кнопкой.", "Кот: +1 жизнь? Нет. Просто стиль."],
            "en": ["Cat: you found the backup memory?", "Cat: this is not a bug. It is secret purr-code.",
                   "Cat: never trust a window with a red button.", "Cat: +1 life? No. Just style."],
            "zh": ["猫：你找到了备份记忆？", "猫：这不是漏洞，是秘密喵代码。"],
            "es": ["Gato: ¿encontraste la memoria de respaldo?", "Gato: no es un bug. Es código miau secreto."],
            "ja": ["ネコ：バックアップメモリを見つけたの？", "ネコ：バグじゃない。秘密のニャーコードだよ。"],
        }
        bank = lines.get(i18n.lang(), lines["en"])
        self.dialogue = [bank[(level // 5) % len(bank)], 0, 210]

    def start_story_briefing(self, level):
        """Short in-level lore beats. They are original and stay non-intrusive."""
        ru = {
            1: "[MEMORY CORE] Ты — Кот-архиватор. Ошибка разорвала память системы на экраны.",
            10: "[ЛОГ 01] Окна не враги сами по себе: они удерживают осколки воспоминаний.",
            25: "[ЛОГ 02] Голос из ядра просит стереть повреждённые сектора. Но кто создал голос?",
            45: "[ЛОГ 03] В архивах найдена запись: прежний хранитель исчез, выбрав свободу вместо перезапуска.",
            65: "[ЛОГ 04] Последний дамп готов. Решение определит, останется ли память живой.",
            80: "[MEMORY CORE] Все ответы рядом. Теперь решать должен только ты.",
        }
        en = {
            1: "[MEMORY CORE] You are the Archive Cat. A fault shattered system memory into screens.",
            10: "[LOG 01] The windows are not enemies; they hold fragments of memory.",
            25: "[LOG 02] A core voice asks you to erase damaged sectors. But who made that voice?",
            45: "[LOG 03] The former keeper chose freedom over a reboot and vanished.",
            65: "[LOG 04] The final dump is ready. Your choice decides whether memory stays alive.",
            80: "[MEMORY CORE] All answers are here. The decision is yours.",
        }
        line = (ru if i18n.lang() == "ru" else en).get(level)
        if line:
            self.dialogue = [line, 0, 300]

    def story_menu(self, chapter, next_level):
        story = self.sf.meta.setdefault("story", dict(trust=0, archive=0, choices=[]))
        choices = {
            5: (("mercy", 1), ("corrupt", 1)),
            15: (("archive", 1), ("archive", -1)),
            30: (("trust", 1), ("corrupt", 1)),
            40: (("trust", 1), ("trust", -1)),
            55: (("mercy", 1), ("corrupt", 1)),
            65: (("archive", 1), ("archive", -1)),
            75: (("trust", 1), ("corrupt", 2)),
        }[chapter]

        def next_room():
            self.state = "trans"
            self.trans = dict(t=0, fn=lambda: self.load_level(next_level))

        def choose(key, delta, answer):
            recorded = story.setdefault("chapters", {})
            self.menu = None
            if str(chapter) in recorded:
                next_room()
                return
            self.sf.meta["pact"] = 1
            choice_id = f"choice_{chapter}_{answer}"
            canonical = i18n.S["ru"][choice_id]
            recorded[str(chapter)] = canonical
            story[key] = story.get(key, 0) + delta
            story.setdefault("choices", []).append(canonical)
            self.check_achievements()
            self.sf.save()
            ru, en = CONSEQUENCES[chapter]
            board = ("tape", canonical, tr(choice_id), tuple(ru[answer].split(" | ")), tuple(en[answer].split(" | ")))
            self.scene = Scene(chapter, i18n.lang() == "ru", board, on_finish=next_room)

        items = [Item(tr(f"choice_{chapter}_{answer}"),
                      lambda key=key, delta=delta, answer=answer: choose(key, delta, answer))
                 for answer, (key, delta) in enumerate(choices)]
        return Menu(tr("story_choice"), tr(f"decision_{chapter}"), items, w=700, icon="w")

    def finish_level(self):
        run, idx = self.sf.run, self.world.level.idx
        if self.sf is not self.main_save:
            if idx + 1 < episode.FIRST + len(self.episode):
                self.state = "trans"
                self.trans = dict(t=0, fn=lambda: self.load_level(idx + 1))
            else:
                run["episode_finished"] = True
                self.sf.save()
                ru = i18n.lang() == "ru"
                finale = Scene(idx, ru, ("tape", *episode.NAME,
                    ("Эхо: Пробная перемотка прошла. Когда услышишь второй щелчок по-настоящему, я буду на той стороне.",),
                    ("Echo: The rehearsal worked. When you hear the real second click, I'll be on the other side.",)))
                done = Menu(self.episode_name[not ru], "Конец эпизода" if ru else "End of episode",
                            [Item(tr("to_menu"), self.to_title)], icon="i")
                if self.official_episode:
                    self.ending_scene = [sum(finale.cuts), done, finale]
                else:
                    self.set_menu(done)
            return
        if iwbte.contains(idx):
            self.world.done = False
            if idx == iwbte.LAST:
                self.world.p.x = W - 38
                self.say("Work in progress")
                return
            self.state = "trans"
            self.trans = dict(t=0, fn=lambda: self.load_level(idx + 1, show_scene=False))
            return
        # Travel does not move the cassette checkpoint.
        if idx == ENTK_LEVEL:
            self.state = "trans"
            self.trans = dict(t=0, fn=lambda: self.load_level(5))
            return
        if idx > CACHE_OFFSET:
            origin = idx - CACHE_OFFSET
            previous = self.cache_return
            self.cache_return = None
            def return_from_cache():
                self.load_level(origin, show_scene=False)
                if previous and previous.level.idx == origin:
                    self.world = previous
            self.state = "trans"
            self.trans = dict(t=0, fn=return_from_cache)
            return
        if idx in RIFT_ROOMS:
            _, destination = RIFT_ROOMS[idx]
            self.state = "trans"
            self.trans = dict(t=0, fn=lambda: self.load_level(destination))
            return
        if idx > EXTENDED_ROUTE:
            idx -= EXTENDED_ROUTE
        elif idx < LEVELS and not is_boss(idx):
            self.state = "trans"
            self.trans = dict(t=0, fn=lambda: self.load_level(idx + EXTENDED_ROUTE))
            return
        if idx == SECRET_LEVEL and run.get("saw_ending"):
            self.open_epilogue()
            return
        if idx == EPILOGUE_ROOM and self.found_all_cats():
            self.start_secret()
            return
        if idx >= SECRET_LEVEL:
            self.state = "trans"
            self.trans = dict(t=0, fn=self.to_title)
            return
        if idx >= LEVELS:
            if run.get("saw_ending"):
                if self.found_all_cats() and SECRET_LEVEL not in self.sf.meta.get("completion_rooms", ()):
                    self.start_secret()
                else:
                    self.open_epilogue()
                return
            self.sf.meta["wins"] += 1
            run["saw_ending"] = True
            self.sf.save()
            items = []
            if self.found_all_cats():
                items.append(Item(tr("secret_title"), self.start_secret))
            items.append(Item(tr("checkpoint"), self.open_epilogue))
            items.append(Item(tr("to_menu"), self.to_title))
            story = self.sf.meta.get("story", {})
            if self.found_all_cats() and story.get("corrupt", 0) < 2:
                result = 0
            elif story.get("corrupt", 0) >= 3:
                result = 1
            elif story.get("archive", 0) <= -2:
                result = 2
            elif story.get("trust", 0) <= -1 and story.get("mercy", 0) <= 0:
                result = 3
            elif story.get("archive", 0) >= 2:
                result = 4
            elif story.get("trust", 0) <= -1:
                result = 5
            else:
                result = 6
            ru, en, ru_lines, en_lines = EPILOGUES[result]
            russian = i18n.lang() == "ru"
            finale = Scene(LEVELS, russian, ("tape", ru, en, (*ru_lines, *episode.REVEAL[0]), (*en_lines, *episode.REVEAL[1])))
            finale.rewind_scene = True
            self.ending_scene = [sum(finale.cuts), Menu(tr("win_title"), (ru if russian else en) + f" · Created by {AUTHOR}", items, icon="i"), finale]
            self.audio.music(track="music_corrupt_final" if result in (1, 2, 3) else "music_afterglow")
            return
        if idx in (5, 15, 30, 40, 55, 65, 75):
            self.menu = self.story_menu(idx, idx + 1)
            return
        self.state = "trans"
        self.trans = dict(t=0, fn=lambda: self.load_level(idx + 1))

    def open_epilogue(self):
        self.menu = None
        self.state = "trans"
        self.trans = dict(t=0, fn=lambda: self.load_level(EPILOGUE_ROOM))

    def start_secret(self):
        self.menu = None
        self.state = "trans"
        self.trans = dict(t=0, fn=lambda: self.load_level(SECRET_LEVEL))

    # ------------------------------------------------------------ рисование
    def draw(self, alpha=1.0):
        s, R = self.view, self.R
        if self.state == "loading" and self.loader:
            R.loading(s, self.loader.progress, self.loader.label, self.t)
            return
        if self.state == "splash":
            s.fill((10, 17, 30))
            if self.author_logo:
                s.blit(self.author_logo, (W // 2 - 72, H // 2 - 132))
            R.text(s, f"A game by {AUTHOR}", W // 2, H // 2 + 19, (223, 242, 247), "l", center=True)
            R.text(s, "Enter / Esc", W // 2, H - 50, (143, 179, 193), "s", center=True)
            return
        if self.trans and 6 <= self.trans["t"] <= 11:
            R.room_loading(s, self.trans["t"])
            return
        if self.scene and self.state == "play" and not self.menu:
            self.scene.draw(R, s, self.sf.settings.get("effects", True))
            return
        if self.world:
            R.control_labels = {action: self.control_name(action) for action in CONTROLS}
            R.completion = completion(self.sf.run, self.sf.meta)
            R.world(s, self.world, self.t, self.world.player_skin, self.sf.settings.get("effects", True), alpha)
            if self.sf.settings.get("effects", True) and not iwbte.contains(self.world.level.idx):
                R.world_grade(s, self.t, self.world.distortion)
            if self.author_watermark is not None:
                s.blit(self.author_watermark, (14, H - 22))
            if not iwbte.contains(self.world.level.idx):
                R.hud_stats(s, self.sf.run["deaths"] if self.sf.run else 0, self.sf.run["time"] if self.sf.run else 0,
                            self.sf.meta["cats"])
        else:
            self.draw_title(s)
        if self.trans and not (self.world and iwbte.contains(self.world.level.idx)):
            k = self.trans["t"] / 9
            R.transition(s, k if k <= 1 else max(0, 2 - k))
        if self.world and self.world.boss and self.world.boss.intro and self.world.alive and not self.menu and not getattr(self.world.boss, "waiting", False):
            boss = self.world.boss
            if self.world.level.idx != iwbte.LAST:
                if boss.n != 17:
                    R.arena_camera(s, boss.x, boss.intro)
                R.cinematic(s, getattr(boss, "display_name", i18n.boss_name(boss.n)), tr("anomaly"), boss.t, False)
            if boss.n == 21:
                russian = i18n.lang() == "ru"
                line = (tr("vessel_intro"))
                R.text(s, line, W // 2, 433, (231, 234, 241), "m", center=True)
        ending_scene = getattr(self, "ending_scene", None)
        if ending_scene:
            ending_scene[2].draw(R, s, self.sf.settings.get("effects", True))
        if self.menu:
            self.menu.draw(R, s)
        if self.toast:
            R.text(s, self.toast[0], W // 2, 52, (255, 255, 120), "b", center=True)
        if self.dialogue and not (self.world and (iwbte.contains(self.world.level.idx) or self.world.arena_locked or self.sf.run.get("auto_skip"))):
            R.easter_dialogue(s, self.dialogue[0][:self.dialogue[1]])
        if self.achievement_queue and not (self.world and iwbte.contains(self.world.level.idx)):
            title = tr("ach_unlocked")
            x, y = W - 334, 68
            self.pg.draw.rect(s, (192, 192, 192), (x, y, 316, 63))
            self.pg.draw.rect(s, (255, 255, 255), (x, y, 316, 63), 2)
            self.pg.draw.rect(s, (0, 0, 128), (x + 2, y + 2, 312, 22))
            R.text(s, title, x + 12, y + 5, f="b", shadow=False)
            R.text(s, self.achievement_queue[0], x + 12, y + 36, (0, 0, 0), "m", shadow=False)

    def draw_title(self, s):
        R, pg = self.R, self.pg
        R.background(s, 0, 1)
        # Unified-menu backdrop: title is intentionally understated; the Menu panel owns navigation.
        for i in range(8):
            x = (i * 149 + self.t * (1 + i % 3)) % (W + 120) - 60
            y = 76 + (i * 67) % 340
            pg.draw.rect(s, (18, 50 + i * 4, 101 + i * 9), (int(x), y, 126, 48))
            pg.draw.rect(s, (45, 133, 205), (int(x) + 8, y + 11, 55, 3))
        if self.menu and self.menu.title == TITLE and R.title_art is not None:
            x, y = 656, 135
            pg.draw.rect(s, (7, 14, 28), (x - 10, y - 10, 326, 326))
            pg.draw.rect(s, (49, 94, 119), (x - 5, y - 5, 316, 316), 1)
            s.blit(R.title_art, (x, y))
            pg.draw.line(s, (126, 198, 205), (x, y - 5), (x + 70, y - 5), 2)
        R.text(s, TITLE.upper(), W // 2, 48, (210, 241, 255), "l", center=True)
        if self.author_logo and self.menu and self.menu.title == TITLE:
            s.blit(self.author_logo_small, (W - 164, H - 103))
        R.text(s, f"© 2026 {AUTHOR} · v{VERSION}", W // 2, H - 30, (172, 212, 238), "s", center=True)
        if self.sf.settings.get("effects", True):
            R.screen_fx(s, self.t)

    # ------------------------------------------------------------ цикл
    def run(self):
        from .discord_presence import DiscordPresence

        presence = DiscordPresence()
        presence.set_activity(tr("menu_activity"))
        try:
            self._run_loop(presence)
        finally:
            presence.close()

    def check_updates(self):
        ru = i18n.lang() == "ru"
        back = lambda: self.set_menu(self.title_menu())
        if not frozen_windows():
            self.set_menu(Menu(tr("updates"),
                               tr("updates_exe"),
                               [Item(tr("back"), back)], on_back=back))
            return
        self.set_menu(Menu(tr("updates"), tr("checking"), icon="i"))

        def check():
            try:
                mode = installation_mode(game_executable()) or "setup"
                self.update_messages.put(("release", (latest_release(mode), mode)))
            except (OSError, ValueError, TypeError, KeyError):
                self.update_messages.put(("error", None))

        threading.Thread(target=check, daemon=True).start()

    def download_update(self, release, mode):
        ru = i18n.lang() == "ru"
        self.set_menu(Menu(tr("updates"), tr("downloading") + "…", icon="i"))

        def download():
            try:
                candidate = stage_update(release, lambda pct: self.update_messages.put(("progress", pct)), mode)
                self.update_messages.put(("ready", (candidate, mode)))
            except (OSError, ValueError, TypeError, KeyError):
                self.update_messages.put(("error", None))

        threading.Thread(target=download, daemon=True).start()

    def update_menu_tick(self):
        ru = i18n.lang() == "ru"
        title = tr("updates")
        back = lambda: self.set_menu(self.title_menu())
        while True:
            try:
                state, value = self.update_messages.get_nowait()
            except Empty:
                return
            if state == "progress":
                self.menu.text = f"{tr('downloading')} {value}%"
                continue
            if state == "release" and value[0]:
                release, mode = value
                message = f"{tr('available')} {release[0]}"
                if mode and mode != "setup":
                    message += (" · " + tr("keep_install"))
                self.set_menu(Menu(title, message,
                                   [Item(tr("update_restart"),
                                         lambda release=release, mode=mode: self.download_update(release, mode)), Item(tr("back"), back)],
                                   icon="i", on_back=back))
                continue
            if state == "ready":
                try:
                    self.sf.save()
                    launch_update(*value)
                    self.running = False
                    return
                except OSError:
                    state = "error"
            if state == "error":
                message = tr("update_failed")
            else:
                message = f"{VERSION} — " + (tr("up_to_date"))
            self.set_menu(Menu(title, message, [Item(tr("back"), back)], icon="i", on_back=back))

    def _run_loop(self, presence):
        pg = self.pg
        clock = pg.time.Clock()
        acc, dt_step = 0.0, 1.0 / FPS
        last_activity = None
        while self.running:
            dt = clock.tick(60) / 1000.0
            acc += min(dt, 0.1)
            self.handle_events()
            n = 0
            while acc >= dt_step and n < 5:
                self.step()
                acc -= dt_step
                n += 1
            if self.running:
                self.update_menu_tick()
            percent = completion(self.sf.run, self.sf.meta) if self.world else None
            activity = (tr("menu_activity"), None)
            if self.world:
                label = f"{tr('completion')}: {percent}%"
                boss = self.world.boss
                russian = i18n.lang() == "ru"
                if self.sf is not self.main_save:
                    activity = (self.episode_name[not russian], "Дополнение" if russian else "Add-on")
                elif self.scene or self.ending_scene:
                    activity = ("Смотрит катсцену" if russian else "Watching a cutscene", label)
                elif iwbte.contains(self.world.level.idx):
                    activity = ("IWBTE", "Режим в разработке" if russian else "Mode in development")
                else:
                    activity = (("Сражается с боссом" if russian else "In a boss fight") if boss and boss.alive
                                else ("Сюжетная кампания" if russian else "Story campaign"), label)
            if activity != last_activity:
                last_activity = activity
                presence.set_activity(*activity)
            self.draw(min(1.0, acc / dt_step))
            if self.console_open:
                pg.draw.rect(self.view, (11, 17, 29), (12, 12, 680, 48))
                self.R.text(self.view, "> " + self.console_input + "_", 24, 23, (164, 242, 188), "m")
            self.present()
        self.sf.save()
