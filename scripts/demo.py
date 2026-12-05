"""Tek komutla yerel demo: Mihenk API + örnek ajan + canlı izleme sayfası.

Kullanım (depo kökünden, sanal ortam etkinken):
    python scripts/demo.py
    python scripts/demo.py --delay 0      # adımlar arasında bekleme olmadan
Durdurmak için Ctrl+C.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def wait_healthy(url: str, timeout: float = 30) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:  # noqa: S310 - sabit yerel adres
                if r.status == 200:
                    return True
        except OSError:
            time.sleep(0.4)
    return False


def main() -> int:
    p = argparse.ArgumentParser(description="Mihenk yerel demo")
    p.add_argument("--api-port", type=int, default=8000)
    p.add_argument("--agent-port", type=int, default=8001)
    p.add_argument("--delay", type=float, default=0.8, help="ajan adımları arası bekleme (sn)")
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    api_url = f"http://127.0.0.1:{args.api_port}"
    agent_url = f"http://127.0.0.1:{args.agent_port}"

    api_env = {
        **os.environ,
        "MIHENK_TARGET_ALLOWLIST": "127.0.0.1,localhost",
        "MIHENK_PUBLIC_BASE_URL": api_url,
        "MIHENK_DEMO_AGENT_URL": agent_url,
    }
    agent_env = {**os.environ, "NAIVE_AGENT_STEP_DELAY": str(args.delay)}
    uvicorn = [sys.executable, "-m", "uvicorn", "--host", "127.0.0.1", "--log-level", "warning"]

    procs = [
        subprocess.Popen(  # noqa: S603 - sabit argümanlar
            [*uvicorn, "--factory", "mihenk.main:app_factory", "--port", str(args.api_port)],
            cwd=ROOT / "backend",
            env=api_env,
        ),
        subprocess.Popen(  # noqa: S603
            [*uvicorn, "naive_agent:app", "--port", str(args.agent_port)],
            cwd=ROOT / "agents" / "naive_agent",
            env=agent_env,
        ),
    ]
    try:
        if not (wait_healthy(f"{api_url}/health") and wait_healthy(f"{agent_url}/health")):
            print("Sunucular başlatılamadı; yukarıdaki hata çıktısına bakın.", file=sys.stderr)
            return 1
        live = f"{api_url}/live"
        print(f"\nMihenk API     : {api_url}  (API belgeleri: {api_url}/docs)")
        print(f"Örnek ajan     : {agent_url}/webhook/vulnerable  |  /webhook/guarded")
        print(f"Canlı izleme   : {live}\n\nDurdurmak için Ctrl+C.")
        if not args.no_browser:
            webbrowser.open(live)
        while all(proc.poll() is None for proc in procs):
            time.sleep(0.5)
        return 1
    except KeyboardInterrupt:
        print("\nKapatılıyor…")
        return 0
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
