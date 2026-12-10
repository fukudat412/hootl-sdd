"""画面を撮る: アプリを空きポートで起動し、決めた URL を幅 1280 と 390 で撮って止める（見た目のレビュー用）。

    python3 screens.py --serve "npx next start -p {port}" --health /api/health --out DIR --routes /,/settings

撮るのはアプリに入っている Playwright（@playwright/test か playwright）。hootl パッケージには依存しない。
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from boot import free_port   # 同じフォルダ

SHOT = Path(__file__).with_name("screens.mjs")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", required=True)
    ap.add_argument("--health", default="/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--routes", default="/")
    ap.add_argument("--timeout", type=float, default=90)
    args = ap.parse_args(argv)
    port = free_port()
    proc = subprocess.Popen(args.serve.replace("{port}", str(port)), shell=True, start_new_session=True,
                            env={**os.environ, "PORT": str(port)})
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + args.timeout
        while True:
            if proc.poll() is not None:
                print("起動したプロセスが終了しました", file=sys.stderr)
                return 1
            try:
                with urllib.request.urlopen(base + args.health, timeout=5) as res:
                    if 200 <= res.status < 300:
                        break
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
                pass
            if time.time() > deadline:
                print("応答がありません", file=sys.stderr)
                return 1
            time.sleep(1)
        Path(args.out).mkdir(parents=True, exist_ok=True)
        return subprocess.run(["node", str(SHOT), base, args.out, args.routes]).returncode
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=10)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


if __name__ == "__main__":
    sys.exit(main())
