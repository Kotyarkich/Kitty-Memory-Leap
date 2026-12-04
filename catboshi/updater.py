"""Manual update of a running Windows build from its official GitHub release."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import Request, urlopen

from .config import TITLE, VERSION

REPO = "Kotyarkich/Kitty-Memory-Leap"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
EXE = "KittyMemoryLeap.exe"
INSTALLER = "KittyMemoryLeapInstaller.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{F9E74957-FA6B-476A-A266-4BD7B364FD9C}_is1"
MAX_BUILD_SIZE = 512 * 1024 * 1024


def version_tuple(text):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text)
    return tuple(map(int, match.groups())) if match else (0, 0, 0)


def frozen_windows():
    return sys.platform == "win32" and (getattr(sys, "frozen", False) or "__compiled__" in globals()) and "LOCALAPPDATA" in os.environ


def game_executable():
    if "__compiled__" in globals():
        return (Path(__file__).resolve().parents[1] / EXE).resolve()
    return Path(sys.executable).resolve()


def install_directory():
    return Path(os.environ["LOCALAPPDATA"]) / "KittyMemoryLeap"


def launch(exe, *args):
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([str(exe), *args], cwd=exe.parent, env=env)


def install_copy(source, destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".part", delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        shutil.copyfile(source, pending)
        for attempt in range(80):
            try:
                os.replace(pending, destination)
                return
            except PermissionError:
                if attempt == 79:
                    raise
                time.sleep(.25)
    finally:
        pending.unlink(missing_ok=True)


def sha256(path):
    with path.open("rb") as binary:
        return hashlib.file_digest(binary, "sha256").hexdigest()


def installed_version(exe):
    api = ctypes.windll.version
    filename = ctypes.c_wchar_p(str(exe))
    length = api.GetFileVersionInfoSizeW(filename, None)
    if not length:
        return "0.0.0"
    block = ctypes.create_string_buffer(length)
    pointer, size = ctypes.c_void_p(), ctypes.c_uint()
    if not api.GetFileVersionInfoW(filename, 0, length, block):
        return "0.0.0"
    if not api.VerQueryValueW(block, ctypes.c_wchar_p("\\"), ctypes.byref(pointer), ctypes.byref(size)) or size.value < 16:
        return "0.0.0"
    signature, _, major_minor, patch_build = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint32 * 4)).contents
    if signature != 0xFEEF04BD:
        return "0.0.0"
    return f"{major_minor >> 16}.{major_minor & 65535}.{patch_build >> 16}"


def download(url, timeout):
    headers = {"User-Agent": "Kitty-Memory-Leap-Updater", "Cache-Control": "no-cache"}
    return urlopen(Request(url, headers=headers), timeout=timeout)


def _installation(target):
    """Detect an Inno installation only when its registered directory matches."""
    import winreg

    if target.name.casefold() != EXE.casefold():
        return None
    for hive, mode in ((winreg.HKEY_CURRENT_USER, "/CURRENTUSER"), (winreg.HKEY_LOCAL_MACHINE, "/ALLUSERS")):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, UNINSTALL_KEY, 0, winreg.KEY_QUERY_VALUE | view) as key:
                    location, _ = winreg.QueryValueEx(key, "InstallLocation")
                if location:
                    root = Path(location).resolve()
                    if target in (root / EXE, root / "game" / EXE):
                        return mode, root
            except OSError:
                continue
    return None


def installation_mode(target):
    detected = _installation(target)
    return detected[0] if detected else None


def launch_update(candidate, mode):
    if not mode:
        launch(candidate, "--finish-update")
        return
    if mode == "setup":
        launch(candidate)
        return
    target = game_executable()
    detected = _installation(target)
    if detected is None or detected[0] != mode:
        raise OSError("The installed game directory could not be verified")
    args = [mode, "/SILENT", "/NORESTART", "/GAMEUPDATE", f"/DIR={detected[1]}"]
    if mode == "/CURRENTUSER":
        launch(candidate, *args)
        return
    shell_execute = ctypes.windll.shell32.ShellExecuteW
    shell_execute.restype = ctypes.c_void_p
    result = shell_execute(None, ctypes.c_wchar_p("open"), ctypes.c_wchar_p(str(candidate)),
                           ctypes.c_wchar_p(subprocess.list2cmdline(args)), ctypes.c_wchar_p(str(candidate.parent)), 1)
    if not result or result <= 32:
        raise OSError("Could not launch the update installer")


def latest_release(mode=None):
    with download(API, 10) as response:
        release = json.loads(response.read(1024 * 1024))
    tag = release["tag_name"]
    version = version_tuple(tag)
    if version == (0, 0, 0):
        raise ValueError("Invalid release version")
    if version <= version_tuple(VERSION):
        return None
    filename = INSTALLER if mode else EXE
    url = f"https://github.com/{REPO}/releases/download/{tag}/{filename}"
    asset = next((a for a in release["assets"] if a["name"] == filename and a["browser_download_url"] == url), None)
    if asset is None:
        raise ValueError("Release has no Windows executable")
    digest = (asset.get("digest") or "").removeprefix("sha256:")
    size = asset.get("size", 0)
    if not re.fullmatch(r"[a-f0-9]{64}", digest) or not 1 <= size <= MAX_BUILD_SIZE:
        raise ValueError("Invalid release checksum or size")
    return tag, url, size, digest


def stage_update(release, progress, mode=None):
    tag, url, size, digest = release
    target = game_executable()
    root = install_directory() / "updates"
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="update-", dir=root))
    candidate = folder / (INSTALLER if mode else EXE)
    try:
        received = 0
        hasher = hashlib.sha256()
        with download(url, 25) as response, candidate.open("wb") as output:
            while chunk := response.read(256 * 1024):
                received += len(chunk)
                if received > size:
                    raise ValueError("Download exceeds expected size")
                hasher.update(chunk)
                output.write(chunk)
                progress(received * 100 // size)
        if received != size or hasher.hexdigest() != digest or version_tuple(installed_version(candidate)) != version_tuple(tag):
            raise ValueError("Downloaded executable failed verification")
        if not mode:
            (folder / "pending.json").write_text(json.dumps({"target": str(target), "version": tag, "digest": digest,
                                                              "previous": installed_version(target)}), encoding="utf-8")
        return candidate
    except Exception:
        candidate.unlink(missing_ok=True)
        (folder / "pending.json").unlink(missing_ok=True)
        folder.rmdir()
        raise


def cleanup_stage(candidate):
    root = install_directory() / "updates"
    if candidate.parent.parent != root or candidate.name not in (EXE, INSTALLER) or not candidate.parent.name.startswith("update-"):
        return
    for _ in range(40):
        try:
            candidate.unlink(missing_ok=True)
            (candidate.parent / "pending.json").unlink(missing_ok=True)
            candidate.parent.rmdir()
            return
        except OSError:
            time.sleep(.25)


def disable_legacy_autorun():
    import winreg

    try:
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as registry:
            value, _ = winreg.QueryValueEx(registry, "KittyMemoryLeapUpdater")
            legacy = install_directory() / "KittyMemoryLeapUpdater.exe"
            if value.casefold() == f'"{legacy}" --background-update'.casefold():
                winreg.DeleteValue(registry, "KittyMemoryLeapUpdater")
    except OSError:
        pass


def startup(finish=False, cleanup=None):
    if not frozen_windows():
        return False
    source = game_executable()
    if cleanup:
        threading.Thread(target=cleanup_stage, args=(Path(cleanup).resolve(),), daemon=True).start()
    if not finish:
        disable_legacy_autorun()
        return False
    try:
        root = install_directory()
        if source.parent.parent == root / "updates" and source.name == EXE and source.parent.name.startswith("update-"):
            data = json.loads((source.parent / "pending.json").read_text(encoding="utf-8"))
            target = Path(data["target"])
            if (not target.is_absolute() or target.suffix.lower() != ".exe" or target == source
                    or version_tuple(data["previous"]) >= version_tuple(VERSION)):
                raise ValueError("Invalid update target")
            target_version = installed_version(target)
            if not target.is_file() or target_version not in (data["previous"], VERSION):
                raise ValueError("Game executable changed since downloading")
            if version_tuple(data["version"]) != version_tuple(VERSION) or sha256(source) != data["digest"]:
                raise ValueError("Invalid update package")
            if target_version != VERSION:
                install_copy(source, target)
            launch(target, "--cleanup-update", str(source))
            return True
        # Accept a staged update from the previously shipped background updater.
        if source == root / f"update-{VERSION}.exe":
            data = json.loads((root / "pending.json").read_text(encoding="utf-8"))
            if version_tuple(data["version"]) == version_tuple(VERSION) and sha256(source) == data["digest"]:
                install_copy(source, root / EXE)
                (root / "pending.json").unlink(missing_ok=True)
                launch(root / EXE)
            return True
    except (OSError, ValueError, TypeError, KeyError):
        ctypes.windll.user32.MessageBoxW(None, "Обновление не применено. Закрой другие окна игры и попробуй снова.",
                                        TITLE, 16)
    return True
