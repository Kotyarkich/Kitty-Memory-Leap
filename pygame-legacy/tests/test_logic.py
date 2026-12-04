import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from catboshi.config import LEVELS, SECRET_LEVEL, DIFFS, is_boss, has_cat, prog
from catboshi.levelgen import gen_level
from catboshi.reach_data import REACH
from catboshi.world import World, Inp
from catboshi.config import get_diff


class T(unittest.TestCase):
    def test_short_fire_tap_is_registered(self):
        w = World(gen_level(1, 0), get_diff(0))
        w.update(Inp(shoot=0, shoot_p=1))
        self.assertEqual(len(w.pbullets), 1)

    def test_final_boss_is_at_end_of_campaign(self):
        final = World(gen_level(LEVELS, 0), get_diff(0)).boss
        earlier = World(gen_level(60, 0), get_diff(0)).boss
        self.assertTrue(final.final)
        self.assertFalse(earlier.final)

    def test_all_levels_generate(self):
        for d in range(4):
            for i in list(range(1, LEVELS + 1)) + [SECRET_LEVEL]:
                L = gen_level(i, d)
                self.assertTrue(L.plats)
                if not (is_boss(i) or L.secret):
                    self.assertGreaterEqual(len(L.chain), 4)
                    self.assertIsNotNone(L.key)
                    for (a, b, g, dy) in L.steps:
                        self.assertGreater(REACH[(g, dy)], 0)

    def test_progression(self):
        self.assertAlmostEqual(prog(1), 1.0)
        self.assertAlmostEqual(prog(LEVELS), 8.0)
        self.assertEqual(sum(1 for i in range(1, LEVELS + 1) if is_boss(i)), LEVELS // 5)
        self.assertEqual(sum(1 for i in range(1, LEVELS + 1) if has_cat(i)), LEVELS // 5)

    def test_world_runs_and_dies_on_spikes(self):
        for d in range(4):
            for i in range(1, SECRET_LEVEL + 1):
                w = World(gen_level(i, d), get_diff(d))
                for k in range(300):
                    w.update(Inp(right=1, jump_p=(k % 40 == 0), shoot=1))
                    w.pop_events()
                if not w.alive:
                    w.respawn()
                    self.assertTrue(w.alive)

    def test_boss_killable(self):
        for room in (i for i in range(1, LEVELS + 1) if is_boss(i)):
            w = World(gen_level(room, 0), get_diff(0), god=True)
            w.boss.hp = 3
            w.boss.intro = 0
            for _ in range(900):
                w.p.x, w.p.y = max(10, w.boss.x - 50), w.boss.cy - 11
                w.p.vy = 0
                w.p.facing = 1
                w.update(Inp(shoot=1))
                if not w.boss.alive:
                    break
            self.assertFalse(w.boss.alive, room)
            self.assertIsNotNone(w.key)

    def test_key_opens_gate(self):
        w = World(gen_level(1, 1), get_diff(1))
        self.assertFalse(w.gate_open)
        w._take_key()
        self.assertTrue(w.gate_open)


if __name__ == "__main__":
    unittest.main()
