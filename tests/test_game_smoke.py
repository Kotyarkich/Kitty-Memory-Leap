import os, sys, tempfile, unittest, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fakepygame as fp
from catboshi.game import Game

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def mk(**kw):
    a = dict(windowed=True, no_intro=False, lang=None, level=None, diff=None, nosound=True, no_loading=True)
    a.update(kw)
    pg = fp.make()
    g = Game(pg, argparse.Namespace(**a), ASSETS, os.path.join(tempfile.mkdtemp(), "s.json"))
    return pg, g


def key(pg, g, k, frames=1):
    pg.event.q.append(fp.Ev(fp.KEYDOWN, k))
    g.handle_events(); g.step()
    pg.event.q.append(fp.Ev(fp.KEYUP, k))
    g.handle_events()
    for _ in range(frames - 1):
        g.step()
    g.draw(); g.present()


class S(unittest.TestCase):
    def test_story_choice_replay_finishes_transition(self):
        pg, g = mk(level=5, diff=0)
        g.sf.meta["story"]["chapters"] = {"5": "Отпустить глитч"}
        g.menu = g.story_menu(5, 6)
        g.menu.key("ok")
        for _ in range(20):
            g.step()
        self.assertEqual(g.state, "play")
        self.assertEqual(g.world.level.idx, 6)

    def test_menu_flow(self):
        pg, g = mk()
        g.draw(); g.present()
        key(pg, g, pg.K_z)                    # закрыть стартовую ошибку
        for lang_i in range(3):
            g.menu = g.settings_menu(); key(pg, g, pg.K_RIGHT)
        g.menu = g.quests_menu(); g.draw()
        g.menu = g.title_menu(); key(pg, g, pg.K_DOWN)
        g.menu = g.diff_menu(); key(pg, g, pg.K_z)   # выбираем сложность
        self.assertEqual(g.state, "play")
        for i in range(200):
            pg.event.q.append(fp.Ev(fp.KEYDOWN, pg.K_RIGHT)) if i == 0 else None
            g.handle_events(); g.step(); g.draw(); g.present()
        while g.scene:
            key(pg, g, pg.K_ESCAPE)
        self.assertEqual(g.sf.run["scenes_seen"][:2], ["c1", "c2"])
        key(pg, g, pg.K_ESCAPE)
        self.assertIsNotNone(g.menu)
        g.draw()

    def test_loading_screen(self):
        pg, g = mk(no_loading=False)
        self.assertEqual(g.state, "loading")
        import time
        for _ in range(600):
            time.sleep(0.01)
            g.handle_events(); g.step(); g.draw(); g.present()
            if g.state != "loading":
                break
        self.assertEqual(g.state, "splash")
        key(pg, g, pg.K_RETURN)
        self.assertEqual(g.state, "menu")
        self.assertIsNotNone(g.menu)

    def test_all_levels_render(self):
        for lv in (1, 5, 12, 33, 60, 61):
            pg, g = mk(level=lv, diff=1)
            for _ in range(40):
                g.handle_events(); g.step(); g.draw(); g.present()

    def test_finish_and_transition(self):
        pg, g = mk(level=3, diff=0)
        g.world._take_key()
        g.world.p.x = 1030
        for _ in range(100):
            g.handle_events(); g.step(); g.draw(); g.present()
        self.assertEqual(g.sf.run["level"], 203)
        g.world._take_key()
        g.world.p.x = 1030
        for _ in range(20):
            g.handle_events(); g.step(); g.draw(); g.present()
        self.assertEqual(g.sf.run["level"], 4)

    def test_death_respawn(self):
        pg, g = mk(level=4, diff=1)
        g.world.kill()
        for _ in range(30):
            g.handle_events(); g.step(); g.draw()
        key(pg, g, pg.K_r)
        self.assertTrue(g.world.alive)
        self.assertGreaterEqual(g.sf.meta["deaths"], 1)

    def test_cassette_restores_position_from_the_shot(self):
        from catboshi.world import Inp

        _, game = mk(level=1, diff=0)
        world = game.world
        cassette = world.saves[0]
        origin = (cassette["x"] - 32, cassette["y"])
        world.p.x, world.p.y = origin
        world.p.facing = 1
        world._update_player(Inp(right=1, shoot_p=1))
        self.assertNotEqual((world.p.x, world.p.y), origin)
        world.p.x += 65
        for _ in range(10):
            world._update_pbullets()
        game.handle_world_events(world.pop_events())
        self.assertEqual((world.save["x"], world.save["y"]), origin)
        game.resume_checkpoint(show_scene=False)
        self.assertEqual((game.world.p.x, game.world.p.y), origin)

    def test_boss_win_persists_after_respawn_and_backtracking(self):
        from catboshi.config import before_arena
        pg, g = mk(level=4, diff=0)
        g.load_level(before_arena(5), show_scene=False)
        self.assertTrue(g.world.saves)
        g.world._activate_save(g.world.saves[0])
        g.handle_world_events(g.world.pop_events())
        g.load_level(5, show_scene=False)
        self.assertTrue(g.world.boss.alive)
        self.assertFalse(g.world.saves)
        g.world.boss.alive = False
        g.world._boss_dead()
        g.handle_world_events(g.world.pop_events())
        self.assertIsNotNone(g.scene)
        g.resume_checkpoint(False)
        g.load_level(5, show_scene=False)
        self.assertIsNone(g.world.boss)
        self.assertTrue(g.world.gate_open)
        g.load_level(6, show_scene=False)
        g.world._activate_save(g.world.saves[0])
        g.handle_world_events(g.world.pop_events())
        g.resume_checkpoint(False)
        self.assertEqual(g.world.level.idx, 6)
        g.world.p.x = 32
        g.world.p.y = g.world.level.start[1]
        g.down.add(pg.K_LEFT)
        for _ in range(20):
            g.step()
        self.assertEqual(g.world.level.idx, 5)
        self.assertIsNone(g.world.boss)
        self.assertTrue(g.world.gate_open)
        self.assertGreater(g.world.p.x, 650)

    def test_boss_disk_bounces_wears_window_and_splinters(self):
        from catboshi.config import FPS, get_diff
        from catboshi.level import Level, Plat
        from catboshi.world import World

        level = Level(1)
        level.gate = False
        level.plats.append(Plat(200, 240, 96))
        level.spikes.append((320, 300, "u"))
        easy = World(level, get_diff(0))
        for _ in range(9):
            easy.ebullets.clear()
            easy.add_bullet(245, 210, 0, 45, 8, kind="wave_white")
            easy._update_ebullets()
        self.assertEqual(easy.oneways[0][2], 96)
        self.assertEqual(easy.plat_state[0]["disk_damage"], 90)
        easy.ebullets.clear()
        easy.add_bullet(245, 210, 0, 45, 8, kind="wave_white")
        easy._update_ebullets()
        self.assertEqual(easy.oneways[0][2], 0)
        world = World(level, get_diff(1))
        for impact in range(1, 9):
            world.ebullets.clear()
            world.add_bullet(245, 210, 0, 45, 8, kind="wave_white")
            disk = world.ebullets[0]
            self.assertEqual(disk.life, 90 * FPS)
            world._update_ebullets()
            self.assertLess(disk.vy, 0)
            self.assertIn(disk, world.ebullets)
            if impact < 8:
                self.assertEqual(world.plat_state[0]["disk_damage"], impact * 10)
        self.assertEqual(world.oneways[0][2], 0)
        world.ebullets.clear()
        world.add_bullet(10, 120, -15, 0, 8, kind="wave_white")
        world._update_ebullets()
        self.assertGreater(world.ebullets[0].vx, 0)
        world.ebullets[0].life = 1
        world.add_bullet(337, 270, 0, 48, 8, kind="wave_white")
        world._update_ebullets()
        self.assertFalse(world.ebullets)
        self.assertIn("disk_break", world.pop_events())

    def test_secret_boss_room_does_not_advance_campaign_achievements(self):
        from catboshi.config import ENTK_LEVEL
        from catboshi.quests import QUESTS, is_done

        _, game = mk(level=5, diff=0)
        game.load_level(ENTK_LEVEL, show_scene=False)
        self.assertEqual(len(QUESTS), 180)
        self.assertEqual(game.sf.meta["campaign_best"], 5)
        for quest in QUESTS:
            if quest[0] in ("reach10", "reach80"):
                self.assertFalse(is_done(game.sf.meta, quest))

    def test_active_arena_seals_both_exits(self):
        from catboshi.config import W
        from catboshi.world import Inp

        pg, game = mk(level=5, diff=0)
        world = game.world
        self.assertTrue(world.arena_locked)
        world.gate_open = True
        self.assertTrue(world.exit_locked)
        world.p.x = 32
        world.p.y = world.level.start[1]
        game.down.add(pg.K_LEFT)
        game.step()
        self.assertIsNone(game.trans)
        self.assertEqual(game.world.level.idx, 5)
        self.assertTrue(any(x == 0 and width == 18 for x, _, width, _ in world._solids()))
        world.p.x = W + 4
        world._update_player(Inp())
        self.assertNotIn("level_done", world.pop_events())
        world.boss.alive = False
        self.assertFalse(world.arena_locked)
        world._update_player(Inp())
        self.assertIn("level_done", world.pop_events())

    def test_win_and_secret(self):
        from catboshi.config import LEVELS, CATS_NEEDED, SECRET_LEVEL
        pg, g = mk(level=LEVELS, diff=0)
        from catboshi.progress import CATS
        g.sf.meta["cat_levels"] = sorted(CATS)
        g.sf.meta["cats"] = CATS_NEEDED
        g.world._take_key() if g.world.key is not None else None
        g.world.boss.alive = False
        g.world.gate_open = True
        g.world.p.x = 1030
        for _ in range(5):
            g.handle_events(); g.step(); g.draw()
        self.assertIsNotNone(g.ending_scene)
        g.pressed.add(getattr(pg, "K_s", -1))
        g.step()
        self.assertIsNotNone(g.menu)
        g.menu.key("ok")
        for _ in range(20):
            g.handle_events(); g.step(); g.draw(); g.present()
        self.assertEqual(g.world.level.idx, SECRET_LEVEL)


if __name__ == "__main__":
    unittest.main()
