# -*- coding: utf-8 -*-
"""Kitty Memory Leap — made by kotyarkich. Запуск: полноэкранная игра."""
import argparse
import os
import sys
import traceback

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def parse():
    p = argparse.ArgumentParser(description="Kitty Memory Leap")
    p.add_argument("--windowed", action="store_true", help="запустить в окне вместо полноэкранного режима")
    p.add_argument("--no-intro", action="store_true", dest="no_intro")
    p.add_argument("--lang", choices=["ru", "en"])
    p.add_argument("--level", type=int)
    p.add_argument("--diff", type=int, choices=[0, 1, 2, 3])
    p.add_argument("--nosound", action="store_true")
    p.add_argument("--finish-update", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--cleanup-update", help=argparse.SUPPRESS)
    return p.parse_args()


def bootstrap_pygame():
    """pygame не найден: окно с прогресс-баром скачивает его через pip (нужен интернет)."""
    if getattr(sys, "frozen", False):
        return False
    try:
        import subprocess
        import threading
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        return False
    root = tk.Tk()
    root.title("CatWannaBeTheBoshi — установка библиотек")
    root.geometry("460x120")
    root.resizable(False, False)
    lab = tk.Label(root, text="Скачивается pygame...", font=("Segoe UI", 10))
    lab.pack(pady=(18, 8))
    bar = ttk.Progressbar(root, mode="indeterminate", length=400)
    bar.pack()
    bar.start(12)
    res = {}

    def work():
        try:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "pygame"], capture_output=True, text=True)
            res["ok"] = r.returncode == 0
        except Exception:
            res["ok"] = False

    def poll():
        if "ok" in res:
            root.destroy()
        else:
            root.after(200, poll)

    threading.Thread(target=work, daemon=True).start()
    poll()
    root.mainloop()
    return bool(res.get("ok"))


def main():
    args = parse()
    from catboshi.updater import startup
    if startup(args.finish_update, args.cleanup_update):
        return 0
    try:
        import pygame
    except ImportError:
        if not bootstrap_pygame():
            print("Нужен pygame: pip install pygame")
            return 1
        import pygame
    try:
        pygame.init()
        from catboshi.game import Game
        Game(pygame, args, os.path.join(HERE, "assets")).run()
    except Exception:
        err = traceback.format_exc()
        try:
            log = os.path.join(os.path.expanduser("~"), "catboshi_error.log")
            with open(log, "w", encoding="utf-8") as f:
                f.write(err)
        except Exception:
            pass
        print(err)
        return 1
    finally:
        try:
            pygame.quit()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
