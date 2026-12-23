"""The API, the worker, and beat on a throwaway database and bucket, for a simulator walk-through.

    cd backend && uv run python ../.claude/walk/gate_server.py <phase>

Makes the database and bucket, bootstraps an administrator with two-step verification, runs the
seed, then `phase<N>/scenario.py`, and prints GATE READY. Stop it with Ctrl-C (SIGINT) or SIGTERM:
it drops the database, empties and deletes the bucket, and forgets the passwords. Every password is
random, kept in WORK in mode-600 files for the driver, and never printed."""

import asyncio
import base64
import importlib.util
import json
import os
import secrets
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import KIT, PORT, REPO, WORK, call, forget, keep_secret, totp  # noqa: E402

os.chdir(REPO / "backend")
sys.path.insert(0, str(REPO / "backend"))
from app.core.config import Settings  # noqa: E402
from app.integrations.object_storage import ObjectStorage  # noqa: E402
from tests.support.database import derive_database, drop_database, migrate, recreate_database  # noqa: E402
from tests.support.files import keys_in  # noqa: E402

PHASE = sys.argv[1] if len(sys.argv) > 1 else "4"
SECRETS = ("admin.pw", "seed.pw", "gate-admin.mfa")
BUCKET = "ems-erp-gate"
ADMIN = "gate-admin@ems-demo.example"
settings = Settings()
database = derive_database(settings, "_gate")
admin_password = keep_secret("admin.pw", secrets.token_urlsafe(18))
seed_password = keep_secret("seed.pw", secrets.token_urlsafe(18))
redis = settings.redis_url.get_secret_value().rsplit("/", 1)[0] + "/9"
env = os.environ | {
    "DATABASE_URL": database.app_url,
    "DATABASE_MIGRATION_URL": database.owner_url,
    "REDIS_URL": redis,
    "STORAGE_BUCKET": BUCKET,
    "DATA_ENCRYPTION_KEYS": "gate:" + base64.urlsafe_b64encode(os.urandom(32)).decode(),
    "EMS_ADMIN_EMAIL": ADMIN,
    "EMS_ADMIN_NAME": "Synthetic Administrator",
    "EMS_ADMIN_PASSWORD": admin_password,
    "EMS_SEED_PASSWORD": seed_password,
    # The seed's own organization, so there is only one.
    "EMS_ORGANIZATION_CODE": "SYN-DEMO",
    "EMS_ORGANIZATION_NAME_EN": "Synthetic Demo Engineering Co. (synthetic data)",
    "EMS_ORGANIZATION_NAME_AR": "شركة الهندسة التجريبية (بيانات تجريبية)",
    "EMS_ORGANIZATION_COUNTRY": "EG",
    "EMS_ORGANIZATION_CURRENCY": "EGP",
    "EMS_ORGANIZATION_TIMEZONE": "Africa/Cairo",
    "EMS_ORGANIZATION_LOCALE": "en",
    "EMS_ORGANIZATION_FISCAL_MONTH": "1",
}


class Api:
    """Calls the API as one account, prints each call, and asserts it worked."""

    def __init__(self, token, org=None):
        self.token, self.org = token, org

    def __call__(self, method, path, body=None, expect=None):
        status, answer = call(method, path, body, self.token, self.org)
        error = answer.get("error", {}) if isinstance(answer, dict) else {}
        print(f"{method:6} {path[:95]:95} {status} {error.get('code', '')}", flush=True)
        assert status < 300 if expect is None else status == expect, (status, answer)
        return answer


def sign_in(identifier, password):
    status, answer = call("POST", "/auth/login", {"identifier": identifier, "password": password})
    assert status == 200, answer
    return answer["access_token"]


async def empty_bucket():
    storage = ObjectStorage(Settings(storage_bucket=BUCKET))
    await storage.delete(*await keys_in(storage))
    await storage._call(lambda client: client.delete_bucket(Bucket=storage.bucket))


def stop(*_):
    raise SystemExit


def start(running, name, *args):
    log = open(WORK / f"{name}.log", "w")
    running.append(subprocess.Popen(args, env=env, stdout=log, stderr=log))


def wait_until_ready():
    for _ in range(80):
        try:
            return urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health/ready", timeout=3)
        except urllib.error.HTTPError as error:
            return error
        except Exception:
            time.sleep(0.5)
    raise SystemExit("the API didn't start: see api.log")


def prepare():
    for command in ("bootstrap-admin", "create-bucket", "seed"):
        out = subprocess.run(
            ["uv", "run", "python", "-m", "app.cli", command],
            env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )
        print(command, out.returncode, out.stdout[-900:].replace(admin_password, "***"), flush=True)
        assert out.returncode == 0, out.stderr[-1500:]


def scenario():
    token = sign_in(ADMIN, admin_password)
    status, enrolment = call("POST", "/me/mfa/totp", {"current_password": admin_password}, token)
    assert status == 200, enrolment
    keep_secret("gate-admin.mfa", json.dumps({"secret": enrolment["secret"]}))
    status, confirmed = call("POST", "/me/mfa/totp/confirm", {"code": totp(enrolment["secret"])}, token)
    assert status == 200, confirmed
    status, boot = call("GET", "/me/bootstrap", token=token)
    assert status == 200, boot
    org = boot["organizations"][0]["id"]
    path = KIT / f"phase{PHASE}" / "scenario.py"
    spec = importlib.util.spec_from_file_location("scenario", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    as_user = lambda who: Api(sign_in(f"{who}@ems-demo.example", seed_password), org)  # noqa: E731
    module.run(Api(token, org), as_user)


signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
recreate_database(database)
migrate(database)
running: list[subprocess.Popen] = []
try:
    prepare()
    start(running, "api", ".venv/bin/uvicorn", "app.main:create_app", "--factory",
          "--port", str(PORT), "--no-access-log")
    start(running, "worker", ".venv/bin/celery", "-A", "app.workers.celery_app", "worker",
          "--queues", "default", "--concurrency", "2")
    (WORK / "beat.db").unlink(missing_ok=True)
    start(running, "beat", ".venv/bin/celery", "-A", "app.workers.celery_app", "beat",
          "--schedule", str(WORK / "beat.db"))
    ready = wait_until_ready()
    print("health/ready", ready.status, ready.read().decode(), flush=True)
    scenario()
    print("GATE READY", flush=True)
    while all(process.poll() is None for process in running):
        time.sleep(1)
    print("a process ended", [process.poll() for process in running], flush=True)
finally:
    for process in running:
        process.terminate()
    for process in running:
        process.wait()
    try:
        asyncio.run(empty_bucket())
    except Exception as error:
        print("bucket cleanup:", type(error).__name__, error)
    drop_database(database)
    forget(*SECRETS, *(path.name for path in WORK.glob("*.mfa")))
    print("cleaned up", flush=True)
