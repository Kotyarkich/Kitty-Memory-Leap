"""Строгая подделка pygame для дымовых тестов без реального pygame."""
import types

QUIT, KEYDOWN, KEYUP = 256, 768, 769
NOFRAME, RESIZABLE = 32, 16


class Surf:
    def __init__(self, size):
        self.size = (int(size[0]), int(size[1]))
        self.ops = 0

    def get_size(self): return self.size
    def get_width(self): return self.size[0]
    def get_height(self): return self.size[1]
    def fill(self, c): assert len(c) >= 3; self.ops += 1
    def blit(self, other, pos):
        assert isinstance(other, Surf) and len(pos) == 2; self.ops += 1


def _num(*a):
    for v in a:
        assert isinstance(v, (int, float)), v


class Draw:
    def rect(self, s, c, r, w=0): assert isinstance(s, Surf) and len(c) >= 3 and len(r) == 4; _num(*r); s.ops += 1
    def line(self, s, c, a, b, w=1): assert isinstance(s, Surf); _num(*a, *b); s.ops += 1
    def lines(self, s, c, closed, points, w=1):
        for start, end in zip(points, points[1:]):
            self.line(s, c, start, end, w)
        if closed:
            self.line(s, c, points[-1], points[0], w)
    def circle(self, s, c, p, r, w=0): assert isinstance(s, Surf); _num(*p, r); s.ops += 1
    def polygon(self, s, c, pts, w=0): assert isinstance(s, Surf) and len(pts) >= 3; [_num(*p) for p in pts]; s.ops += 1
    def ellipse(self, s, c, r, w=0): assert isinstance(s, Surf) and len(r) == 4; _num(*r); s.ops += 1


class Font:
    def __init__(self, size): self.size_ = size
    def render(self, t, aa, c):
        assert isinstance(t, str) and aa in (True, False, 0, 1)
        return Surf((max(1, len(t) * 7), 14))
    def size(self, t): return (len(t) * 7, 14)


class Clock:
    def tick(self, f): return 16


class Display:
    def __init__(self): self.surf = None; self.flips = 0
    def set_mode(self, size, flags=0): self.surf = Surf(size); return self.surf
    def get_surface(self): return self.surf
    def set_caption(self, t): pass
    def flip(self): self.flips += 1
    def get_wm_info(self): return {"window": 1}


class Ev:
    def __init__(self, type, key=0): self.type, self.key = type, key


class Event:
    def __init__(self): self.q = []
    def get(self): q, self.q = self.q, []; return q


class Mixer:
    def init(self, **k): raise RuntimeError("no audio")


def make():
    m = types.SimpleNamespace()
    m.QUIT, m.KEYDOWN, m.KEYUP, m.NOFRAME, m.RESIZABLE = QUIT, KEYDOWN, KEYUP, NOFRAME, RESIZABLE
    for i, n in enumerate("UP DOWN LEFT RIGHT RETURN SPACE ESCAPE z x r".split()):
        setattr(m, "K_" + n, 1000 + i)
    m.Surface = Surf
    m.draw = Draw()
    m.font = types.SimpleNamespace(SysFont=lambda n, s, b=False: Font(s), Font=lambda n, s: Font(s))
    m.time = types.SimpleNamespace(Clock=Clock)
    m.display = Display()
    m.event = Event()
    m.mixer = Mixer()
    m.transform = types.SimpleNamespace(scale=lambda s, size, dest=None: dest or Surf(size))
    return m
