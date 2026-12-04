# -*- coding: utf-8 -*-
"""Сохранения: JSON в %APPDATA%/CatWannaBeTheBoshi/save.json (или ~/.catwannabetheboshi)."""
import json
import os
import copy

from .progress import completion

SLOT_COUNT = 5


def default_meta():
    return dict(deaths=0, keys=0, kills=0, bosses=0, cats=0, levels=0, djumps=0, wins=0,
                cat_levels=[], best=0, story=dict(trust=0, archive=0, mercy=0, corrupt=0, choices=[]))


def default_path():
    base = os.environ.get("APPDATA")
    if base:
        d = os.path.join(base, "KittyMemoryLeap")
    else:
        d = os.path.join(os.path.expanduser("~"), ".kittymemoryleap")
    return os.path.join(d, "save.json")


def default_data():
    return dict(
        settings=dict(lang="ru", music=True, sfx=True, fullscreen=True, effects=True, skin=0, active_slot=0),
        slots=[None] * SLOT_COUNT,
    )


def _merge(base, new):
    for k, v in new.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


class SaveFile:
    def __init__(self, path=None):
        self.path = path or default_path()
        self.data = default_data()
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                old = json.load(f)
                # Migration from the original single-save format: preserve it in slot 1.
                if "slots" not in old:
                    old = dict(old)
                    old["slots"] = [dict(run=old.get("run"), meta=old.get("meta", default_meta()))] + [None] * (SLOT_COUNT - 1)
                _merge(self.data, old)
                self.data["slots"] = (self.data.get("slots") or [])[:SLOT_COUNT]
                self.data["slots"] += [None] * (SLOT_COUNT - len(self.data["slots"]))
                self.settings["active_slot"] = max(0, min(SLOT_COUNT - 1, int(self.settings.get("active_slot", 0))))
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            pass

    @property
    def settings(self):
        return self.data["settings"]

    @property
    def meta(self):
        return self._slot(create=True)["meta"]

    @property
    def run(self):
        return self._slot(create=True)["run"]

    @property
    def active_slot(self):
        return self.settings.get("active_slot", 0)

    def _slot(self, create=False):
        i = self.active_slot
        slot = self.data["slots"][i]
        if slot is None and create:
            slot = dict(run=None, meta=default_meta())
            self.data["slots"][i] = slot
        return slot

    def select_slot(self, i):
        self.settings["active_slot"] = max(0, min(SLOT_COUNT - 1, int(i)))
        self._slot(create=True)
        self.save()

    def slot_summary(self, i):
        slot = self.data["slots"][i]
        if not slot or not slot.get("run"):
            return None
        run, meta = slot["run"], slot.get("meta", {})
        return dict(progress=completion(run, meta), time=run.get("time", 0.0), cats=meta.get("cats", 0), deaths=run.get("deaths", 0))

    def clear_run(self):
        self._slot(create=True)["run"] = None
        self.save()

    def new_run(self, diff):
        self.data["slots"][self.active_slot] = dict(
            run=dict(level=1, diff=diff, deaths=0, time=0.0, save=None, defeated_bosses=[], cleared_rooms=[]), meta=default_meta())
        self.save()
        return self.run
