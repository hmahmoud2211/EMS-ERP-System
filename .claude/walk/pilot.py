"""Hands commands to the app's temporary driver (driver/devAutopilot.tsx) and takes simulator pictures.

The driver asks this server for its next step every 400 ms on port 8099. Passwords and codes are
filled in here, from the mode-600 files the gate server keeps in WORK while it runs, so they never
enter the app's source, and are never printed."""

import base64
import json
import queue
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from common import METRO, WORK, password, secret, totp

BUNDLE = "host.exp.Exponent"  # Expo Go
SHOTS = WORK / "shots"
SHOTS.mkdir(exist_ok=True)


class Pilot:
    def __init__(self):
        self.current, self.done, self.alerts = "{}", queue.Queue(), []
        self.count, self.last_step = int(time.time()) % 100000 * 1000, 0
        pilot = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, body="{}"):
                data = body.encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                url = urlparse(self.path)
                if url.path == "/alert":
                    pilot.alerts.append(parse_qs(url.query)["title"][0])
                    return self.reply()
                self.reply(pilot.current if url.path == "/step" else "{}")

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
                pilot.done.put((parse_qs(urlparse(self.path).query)["id"][0], body))
                self.reply()

        self.server = ThreadingHTTPServer(("127.0.0.1", 8099), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def send(self, action, timeout=25, check=True, **rest):
        """One command; what the driver said, or an error if it said anything and check is on."""
        self.count += 1
        name = str(self.count)
        self.current = json.dumps({"id": name, "action": action} | rest)
        end = time.time() + timeout
        what = f"{action} {rest.get('label') or rest.get('href') or ''}"
        while time.time() < end:
            try:
                id_, said = self.done.get(timeout=1)
            except queue.Empty:
                continue
            if id_ == name:
                self.current = "{}"
                if said and check:
                    raise RuntimeError(f"{what}: {said[:1800]}")
                return said
        self.current = "{}"
        raise TimeoutError(what)

    def until(self, action, seconds=20, **rest):
        """The same, tried again until the screen has what it needs."""
        end = time.time() + seconds
        while True:
            try:
                return self.send(action, **rest)
            except RuntimeError:
                if time.time() > end:
                    raise
                time.sleep(0.7)

    def press(self, label, **rest):
        return self.until("press", label=label, **rest)

    def type(self, label, text, **rest):
        return self.until("type", label=label, text=text, **rest)

    def go(self, href):
        self.send("go", href=href)
        time.sleep(1)
        self.idle()

    def file(self, name, data):
        """The file the next pick of a file gets, in place of the system's picker."""
        return self.send("file", file={"name": name, "base64": base64.b64encode(data).decode()})

    def scroll(self, to="end"):
        return self.send("scroll", text=str(to))

    def labels(self):
        return self.send("labels", check=False)

    def idle(self):
        """Waits until nothing on the screen is loading or uploading, twice in a row."""
        self.until("idle", seconds=60)
        time.sleep(1.2)
        self.until("idle", seconds=60)
        time.sleep(0.5)

    def shot(self, name, wait=2.0):
        time.sleep(wait)
        self.idle()
        path = SHOTS / f"{name}.png"
        subprocess.run(["xcrun", "simctl", "io", "booted", "screenshot", str(path)],
                       check=True, capture_output=True)
        print("shot", name, flush=True)
        return path

    def relaunch(self, wait=6):
        subprocess.run(["xcrun", "simctl", "terminate", "booted", BUNDLE], capture_output=True)
        time.sleep(1)
        subprocess.run(["xcrun", "simctl", "launch", "booted", BUNDLE,
                        "--initialUrl", f"exp://127.0.0.1:{METRO}"], check=True, capture_output=True)
        time.sleep(wait)

    def password(self, who):
        return password(who)

    def code(self, who="gate-admin"):
        """A fresh code of the account's synthetic authenticator: each code is accepted once."""
        while int(time.time()) // 30 <= self.last_step:
            time.sleep(0.5)
        self.last_step = int(time.time()) // 30
        return totp(json.loads(secret(f"{who}.mfa"))["secret"])
