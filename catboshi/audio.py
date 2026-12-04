# -*- coding: utf-8 -*-
"""Звук поверх pygame.mixer. Любая ошибка звука не должна ронять игру."""
import os

from . import synth


class Audio:
    def __init__(self, pg, folder, enabled=True, device=None):
        self.pg = pg
        self.folder = folder
        self.snd = {}
        self.ok = False
        self.music_on = True
        self.sfx_on = True
        self.loaded_track = None
        self.paused = False
        self.volume = 1.0
        self.track = "music_ambient"
        self.enabled = enabled
        self.device = None
        if self.enabled and not self._open_device(device) and device is not None:
            self._open_device(None)

    def output_devices(self):
        if not self.enabled:
            return ()
        try:
            from pygame._sdl2 import INIT_AUDIO, init_subsystem
            from pygame._sdl2.audio import get_audio_device_names

            if not self.ok:
                init_subsystem(INIT_AUDIO)
            return tuple(dict.fromkeys(get_audio_device_names(False)))
        except Exception:
            return ()

    def _open_device(self, device):
        mixer = self.pg.mixer
        self.snd.clear()
        self.loaded_track = None
        self.paused = False
        self.ok = False
        try:
            if getattr(mixer, "get_init", lambda: None)():
                mixer.quit()
            mixer.init(frequency=synth.SR, size=-16, channels=1, buffer=512, devicename=device)
        except Exception:
            return False
        self.device = device
        self.ok = True
        return True

    def select_output(self, device):
        if not self.enabled:
            return False
        if self.ok and device == self.device:
            return True
        previous = self.device
        was_paused = self.paused
        success = self._open_device(device)
        if not success and not self._open_device(previous) and previous is not None:
            self._open_device(None)
        self.music()
        if was_paused:
            self.pause_music(True)
        return success

    def _get(self, name):
        if name in self.snd:
            return self.snd[name]
        s = None
        try:
            p = os.path.join(self.folder, name + (".mp3" if name == "eye-dash" else ".wav"))
            if not os.path.exists(p):
                try:
                    synth.make_one(p, name)
                except Exception:
                    return None
            s = self.pg.mixer.Sound(p)
        except Exception:
            s = None
        self.snd[name] = s
        return s

    def play(self, name):
        if not (self.ok and self.sfx_on):
            return
        s = self._get(name)
        if s:
            try:
                s.set_volume((1.0 if name in ("rupture", "glass", "eye-dash") else 0.78) * self.volume * .5)
                s.play()
            except Exception:
                pass

    def voice(self, speaker):
        if not (self.ok and self.sfx_on):
            return
        from array import array

        frequencies = {
            "Кот": 430, "Kitty": 430, "Ядро": 176, "Core": 176,
            "Эхо": 296, "Echo": 296, "Система": 225, "System": 225,
        }
        frequency = frequencies.get(speaker, 250)
        key = ("voice", frequency)
        try:
            if key not in self.snd:
                wave = synth._tone(frequency, .038, vol=.16, slide=-32)
                self.snd[key] = self.pg.mixer.Sound(buffer=array("h", (round(sample * 32767) for sample in wave)).tobytes())
            sound = self.snd[key]
            sound.set_volume(.45 * self.volume)
            sound.play()
        except (ValueError, TypeError, self.pg.error):
            return

    def music(self, on=True, track=None, start=None):
        if track:
            self.track = track
        if not self.ok:
            return
        try:
            music = self.pg.mixer.music
            if not (on and self.music_on):
                music.stop()
                self.paused = False
                return
            if self.loaded_track != self.track:
                extension = ".wav"
                if self.track == "iwbte-overworld":
                    extension = ".ogg"
                elif self.track in ("entk-battle", "root-eye-score", "dark-prince"):
                    extension = ".mp3"
                music.load(os.path.join(self.folder, self.track + extension))
                self.loaded_track = self.track
                self.paused = False
            music.set_volume(0.25 * self.volume)
            if start is not None:
                music.play(loops=-1, start=start)
            elif not music.get_busy():
                music.play(loops=-1)
        except Exception:
            pass

    def pause_music(self, pause):
        if self.ok and self.paused != pause:
            music = self.pg.mixer.music
            (music.pause if pause else music.unpause)()
            self.paused = pause
