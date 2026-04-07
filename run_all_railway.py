"""
Single-entry runner for Railway.
Starts:
 - WebApp server
 - Main bot
 - Admin bot
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def _python_exe() -> str:
    # Railway build image normally has python in PATH
    return sys.executable or "python"


def main() -> int:
    py = _python_exe()
    env = os.environ.copy()

    procs: list[subprocess.Popen] = []
    try:
        procs.append(
            subprocess.Popen(
                [py, "webapp/server.py"],
                cwd=str(ROOT),
                env=env,
            )
        )
        procs.append(
            subprocess.Popen(
                [py, "bot.py"],
                cwd=str(ROOT),
                env=env,
            )
        )
        procs.append(
            subprocess.Popen(
                [py, "bot.py"],
                cwd=str(ROOT / "admin_bot_project"),
                env=env,
            )
        )

        def _shutdown(*_args):
            for p in procs:
                if p.poll() is None:
                    p.terminate()
            # give children a chance to exit cleanly
            time.sleep(1.5)
            for p in procs:
                if p.poll() is None:
                    p.kill()
            raise SystemExit(0)

        signal.signal(signal.SIGTERM, _shutdown)
        signal.signal(signal.SIGINT, _shutdown)

        # if any child exits, stop all (Railway will restart service)
        while True:
            for p in procs:
                code = p.poll()
                if code is not None:
                    _shutdown()
                    return code
            time.sleep(1)
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()


if __name__ == "__main__":
    raise SystemExit(main())
