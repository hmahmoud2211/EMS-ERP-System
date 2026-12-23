"""What every walk-through does: sign in, set the language and theme, find things by their labels,
take numbered pictures, and remember where a pass got to. A phase's walk subclasses `Walk`
(see phase4/run.py)."""

import json
import subprocess
import time

from common import KIT, WORK, call, secret, text, totp

ORDER = ["en-light", "en-dark", "ar-light", "ar-dark"]


def T(key, **options):
    """A label by its translation key, as the app shows it."""
    return {"t": key, "o": options}


def F(key):
    """A field whose label contains the translation: required fields add a mark to it."""
    return {"t": key, "has": ""}


class Walk:
    tokens: dict = {}
    last_step = 0

    def __init__(self, pilot, language, theme):
        self.p, self.lang, self.theme = pilot, language, theme
        self.name, self.number, self.files, self.org = f"{language}-{theme}", 0, [], None

    def say(self, en, ar):
        return en if self.lang == "en" else ar

    def text(self, key):
        return text(self.lang, key)

    def shot(self, what, wait=1.5):
        self.number += 1
        path = self.p.shot(f"{self.name}-{self.number:02}-{what}", wait)
        self.files.append(str(path))
        return path

    # Accounts. Seeded accounts share the seed's password; a role that requires two-step
    # verification gets an authenticator kept in WORK only (`enroll`).
    def code(self, who):
        while int(time.time()) // 30 <= Walk.last_step:
            time.sleep(0.5)
        Walk.last_step = int(time.time()) // 30
        return totp(json.loads(secret(f"{who}.mfa"))["secret"])

    def token(self, who):
        body = {"identifier": f"{who}@ems-demo.example", "password": self.p.password(who)}
        status, answer = call("POST", "/auth/login", body)
        assert status == 200, (status, answer)
        if answer.get("mfa_required"):
            verify = {"challenge_token": answer["challenge_token"], "code": self.code(who)}
            status, answer = call("POST", "/auth/mfa/verify", verify)
            assert status == 200, (status, answer)
        return answer["access_token"]

    def enroll(self, who):
        """Two-step verification for a role that requires it, with a synthetic authenticator."""
        if (WORK / f"{who}.mfa").exists():
            return
        token, pw = self.token(who), self.p.password(who)
        status, enrolment = call("POST", "/me/mfa/totp", {"current_password": pw}, token)
        assert status == 200, enrolment
        path = WORK / f"{who}.mfa"
        path.touch(mode=0o600)
        path.write_text(json.dumps({"secret": enrolment["secret"]}))
        status, confirmed = call("POST", "/me/mfa/totp/confirm", {"code": self.code(who)}, token)
        assert status == 200, confirmed
        Walk.tokens.pop(who, None)

    def api(self, who):
        """A token for the account, taken again before it expires."""
        then, token = Walk.tokens.get(who, (0, ""))
        if time.time() - then > 780:
            token = self.token(who)
            Walk.tokens[who] = (time.time(), token)
        return token

    def ask(self, who, method, path, body=None):
        status, answer = call(method, path, body, self.api(who), self.org)
        assert status < 300, (method, path, status, answer)
        return answer

    def prefs(self, who):
        """The account's language and theme, which the app takes when it signs in."""
        token = self.api(who)
        status, me = call("GET", "/me", token=token)
        assert status == 200, me
        body = {"version": me["version"], "preferred_locale": self.lang, "theme_preference": self.theme}
        status, answer = call("PATCH", "/me", body, token)
        assert status == 200, answer

    def start(self, *people):
        """Each account's preferences, then the app signed out and set to this pass."""
        status, boot = call("GET", "/me/bootstrap", token=self.api(people[0]))
        assert status == 200, boot
        self.org = boot["organizations"][0]["id"]
        for who in people:
            self.prefs(who)
        p = self.p
        p.relaunch(10)
        p.send("signout", timeout=90)
        time.sleep(2)
        p.send("prefs", language=self.lang, theme=self.theme)
        time.sleep(5)
        p.relaunch(8)

    # The app.
    def sign_in(self, who):
        p = self.p
        p.type(F("auth.login.identifier"), f"{who}@ems-demo.example", seconds=60)
        p.type(F("auth.login.password"), p.password(who))
        p.press(T("auth.login.submit"))
        if (WORK / f"{who}.mfa").exists():
            p.type(F("auth.mfa.code"), self.code(who), seconds=30)
            p.press(T("auth.mfa.submit"))
        for _ in range(25):
            time.sleep(1)
            if self.say("Notifications", "الإشعارات") in p.labels():
                break
        else:
            raise RuntimeError(f"{who} was not signed in: {p.labels()[:500]}")
        time.sleep(2)

    def out(self):
        self.p.send("signout")
        time.sleep(2)

    def choose(self, key, starts, **options):
        """Opens a select or a picker and takes the option that starts so."""
        self.p.press({"starts": self.text(key)}, **options)
        time.sleep(1.5)
        self.p.press({"starts": starts})
        time.sleep(1)

    def day(self, key, day, **options):
        label = self.text(key).format(**options) if options else self.text(key)
        self.p.press({"starts": label})
        time.sleep(1.2)
        self.p.send("date", text=str(day))
        time.sleep(0.6)
        self.p.press(T("actions.done"))
        time.sleep(0.8)

    def confirm_it_is_me(self, who):
        """Step-up, where the API asks for the password again: only if its sheet is there."""
        time.sleep(2)
        if self.say("Password", "كلمة المرور") not in self.p.labels():
            return
        try:
            self.p.type(T("stepUp.password"), self.p.password(who), seconds=4)
            self.p.press(T("stepUp.confirm"))
            time.sleep(3)
        except Exception as error:
            print("no step-up:", str(error)[:200], flush=True)

    # Where a pass got to, so a part can run again without repeating what is done.
    def state(self):
        path = WORK / f"state-{self.name}.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def keep(self, **values):
        (WORK / f"state-{self.name}.json").write_text(json.dumps(self.state() | values))

    def sheets(self, per=6):
        """The pass's pictures side by side, a few to a sheet, to look at quickly."""
        for n in range(0, len(self.files), per):
            out = WORK / "shots" / f"sheet-{self.name}-{n // per}.png"
            subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pillow", "python",
                            str(KIT / "sheet.py"), str(out), *self.files[n:n + per]], check=True)
