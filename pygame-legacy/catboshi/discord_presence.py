"""Publish game activity to the local Windows Discord client."""
import ctypes
import json
import os
import struct
import threading
import time
import uuid

from .config import DISCORD_APPLICATION_ID, TITLE

DISCORD_ART_KEY = "kitty_memory_leap"
GAME_URL = "https://kotyarkichdev.itch.io/kitty-memory-leap"


class ActivityRejected(OSError):
    pass


def send_frame(pipe, opcode, message):
    body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    frame = struct.pack("<II", opcode, len(body)) + body
    if pipe.write(frame) != len(frame):
        raise OSError("Incomplete Discord IPC write")


def windows_reader(pipe):
    """Bound each read so a stalled Discord pipe cannot prevent reconnection."""
    import msvcrt

    handle = ctypes.c_void_p(msvcrt.get_osfhandle(pipe.fileno()))
    peek = ctypes.windll.kernel32.PeekNamedPipe

    def read(size):
        deadline = time.monotonic() + 3
        available = ctypes.c_ulong()
        while time.monotonic() < deadline:
            if not peek(handle, None, 0, None, ctypes.byref(available), None):
                raise OSError("Discord IPC disconnected")
            if available.value:
                return pipe.read(min(size, available.value))
            time.sleep(.025)
        raise TimeoutError("Discord IPC did not respond")

    return read


def read_exact(read, size):
    data = bytearray()
    while len(data) < size:
        chunk = read(size - len(data))
        if not chunk:
            raise OSError("Discord IPC disconnected")
        data.extend(chunk)
    return data


def reply(pipe, read, *, ready=False, nonce=None):
    for _ in range(32):
        opcode, size = struct.unpack("<II", read_exact(read, 8))
        if size > 1024 * 1024:
            raise OSError("Invalid Discord IPC frame")
        try:
            payload = json.loads(read_exact(read, size))
        except ValueError as error:
            raise OSError("Invalid Discord IPC payload") from error
        if opcode == 3:
            send_frame(pipe, 4, payload)
        elif opcode == 1:
            if payload.get("evt") == "ERROR":
                raise ActivityRejected("Discord IPC rejected the request")
            if ready and payload.get("evt") == "READY":
                return payload
            if nonce and payload.get("nonce") == nonce and payload.get("cmd") == "SET_ACTIVITY":
                return payload
        else:
            raise OSError("Discord IPC closed the connection")
    raise OSError("Discord IPC did not acknowledge the request")


class DiscordPresence:
    def __init__(self):
        self.started = int(time.time())
        self.activity = None
        self.stop = threading.Event()
        self.worker = None

    def set_activity(self, details, state=None):
        self.activity = {"type": 0, "details": details, "timestamps": {"start": self.started}}
        if state:
            self.activity = {**self.activity, "state": state}
        if self.worker is None and os.name == "nt":
            self.worker = threading.Thread(target=self._run, daemon=True)
            self.worker.start()

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join(timeout=.25)

    def _run(self):
        while not self.stop.is_set():
            for slot in range(10):
                if self.stop.is_set():
                    return
                try:
                    with open(fr"\\.\pipe\discord-ipc-{slot}", "r+b", buffering=0) as pipe:
                        self._publish(pipe)
                except OSError:
                    continue
            self.stop.wait(3)

    def _publish(self, pipe):
        send_frame(pipe, 0, {"v": 1, "client_id": DISCORD_APPLICATION_ID})
        read = windows_reader(pipe)
        reply(pipe, read, ready=True)
        previous = None
        use_extras = True
        while not self.stop.is_set():
            activity = self.activity
            if activity != previous:
                published = activity
                if use_extras and activity:
                    published = {
                        **activity,
                        "assets": {"large_image": DISCORD_ART_KEY, "large_text": TITLE},
                        "buttons": [{"label": "Kitty Memory Leap page", "url": GAME_URL}],
                    }
                nonce = self._send_activity(pipe, published)
                try:
                    reply(pipe, read, nonce=nonce)
                except ActivityRejected:
                    if not use_extras:
                        raise
                    use_extras = False
                    nonce = self._send_activity(pipe, activity)
                    reply(pipe, read, nonce=nonce)
                previous = activity
            # Repeat occasionally so a closed pipe gets detected even in a quiet menu.
            if self.stop.wait(5):
                break
            if time.monotonic() - self.last_send >= 30:
                previous = None
        self._send_activity(pipe, None)

    def _send_activity(self, pipe, activity):
        nonce = uuid.uuid4().hex
        send_frame(pipe, 1, {
            "cmd": "SET_ACTIVITY",
            "args": {"pid": os.getpid(), "activity": activity},
            "nonce": nonce,
        })
        self.last_send = time.monotonic()
        return nonce

