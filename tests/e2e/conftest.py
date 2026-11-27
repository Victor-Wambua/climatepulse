from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("CP_E2E_PORT", "4381"))
BASE = f"http://127.0.0.1:{PORT}"
PW = "E2e-Password-12345x"


@pytest.fixture(scope="session")
def server(tmp_path_factory):
    d = tmp_path_factory.mktemp("e2e")
    env = {**os.environ, "CP_ENV": "test", "CP_DATABASE_URL": f"sqlite:///{d}/e2e.db", "CP_DEMO_PASSWORD": PW, "CP_UPLOAD_DIR": str(d / "up"),
           "CP_SECRET_KEY": "e2e-secret-key-not-for-prod"}
    subprocess.run([sys.executable, "-m", "climatepulse.cli", "seed-demo"], cwd=d, env=env, check=True, capture_output=True)
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "climatepulse.web.factory:app", "--port", str(PORT), "--log-level", "warning"], cwd=ROOT, env=env)
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/healthz", timeout=1)
            break
        except Exception:  # noqa: BLE001
            time.sleep(0.25)
    else:
        p.kill()
        raise RuntimeError("server did not start")
    yield BASE
    p.terminate()
    p.wait(10)


@pytest.fixture(scope="session")
def pw():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        import glob

        exe = os.environ.get("CP_CHROMIUM") or next(iter(sorted(glob.glob(os.path.expanduser(
            "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell")))), None)
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        yield b
        b.close()


def clock_now(base: str) -> float:
    from datetime import datetime

    req = urllib.request.Request(base + "/__test__/clock", data=json.dumps({}).encode(), headers={"content-type": "application/json"}, method="POST")
    return datetime.fromisoformat(json.loads(urllib.request.urlopen(req).read())["now"]).timestamp()


def advance(base: str, minutes: float) -> None:
    req = urllib.request.Request(base + "/__test__/clock", data=json.dumps({"advance_minutes": minutes}).encode(), headers={"content-type": "application/json"}, method="POST")
    urllib.request.urlopen(req).read()
