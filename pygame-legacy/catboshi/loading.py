# -*- coding: utf-8 -*-
"""Short startup animation. Audio and rooms are prepared when first used."""
import time


class Loader:
    MIN_TIME = 0.55
    label = "levelgen.lib"

    def __init__(self):
        self.t0 = time.monotonic()
        self.progress = 0.0

    def step(self):
        self.progress = min(1.0, (time.monotonic() - self.t0) / self.MIN_TIME)

    @property
    def complete(self):
        return self.progress >= 1.0
