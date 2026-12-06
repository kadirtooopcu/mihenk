"""Tek komutla yerel demo: Mihenk API + örnek ajan + panel (Next.js) + canlı izleme sayfası.

Kullanım (depo kökünden, sanal ortam etkinken):
    python scripts/demo.py
    python scripts/demo.py --delay 0      # adımlar arasında bekleme olmadan
    python scripts/demo.py --no-panel     # yalnızca /live, oturum kapalı (hızlı bakış)
Panel için bir kez `cd frontend && npm install` gerekir. Durdurmak için Ctrl+C.
Yönetici parolası MIHENK_ADMIN_PASSWORD ile verilebilir; verilmezse rastgele üretilip yazdırılır.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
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
    p.add_argument("--panel-port", type=int, default=3000)
    p.add_argument("--no-panel", action="store_true", help="paneli başlatma, oturumu kapat")
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    api_url = f"http://127.0.0.1:{args.api_port}"
    agent_url = f"http://127.0.0.1:{args.agent_port}"
    # Çerezler host'a bağlıdır: panel ve /live aynı host adını (localhost) kullanmalı.
    panel_url = f"http://localhost:{args.panel_port}"
    npm = shutil.which("npm")
    panel = not args.no_panel and npm and (ROOT / "frontend" / "node_modules").is_dir()
    if not args.no_panel and not panel:
        print("Panel atlandı: önce `cd frontend && npm install` çalıştırın.", file=sys.stderr)

    admin_email = os.environ.get("MIHENK_ADMIN_EMAIL", "admin@mihenk.local")
    admin_password = os.environ.get("MIHENK_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
    api_env = {
        **os.environ,
        "MIHENK_TARGET_ALLOWLIST": "127.0.0.1,localhost",
        "MIHENK_PUBLIC_BASE_URL": api_url,
        "MIHENK_DEMO_AGENT_URL": agent_url,
        "MIHENK_PANEL_URL": panel_url,
        "MIHENK_AUTH_ENABLED": "true" if panel else "false",
        "MIHENK_ADMIN_EMAIL": admin_email,
        "MIHENK_ADMIN_PASSWORD": admin_password,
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
    if panel:
        panel_env = {**os.environ, "MIHENK_API_URL": api_url, "NEXT_TELEMETRY_DISABLED": "1"}
        procs.append(
            subprocess.Popen(  # noqa: S603
                [npm, "run", "dev", "--", "-H", "localhost", "-p", str(args.panel_port)],
                cwd=ROOT / "frontend",
                env=panel_env,
            )
        )
    try:
        if not (wait_healthy(f"{api_url}/health") and wait_healthy(f"{agent_url}/health")):
            print("Sunucular başlatılamadı; yukarıdaki hata çıktısına bakın.", file=sys.stderr)
            return 1
        live = f"http://localhost:{args.api_port}/live"
        print(f"\nMihenk API     : {api_url}  (API belgeleri: {api_url}/docs)")
        print(f"Örnek ajan     : {agent_url}/webhook/vulnerable  |  /webhook/guarded")
        print(f"Canlı izleme   : {live}")
        start = live
        if panel:
            if not wait_healthy(f"{panel_url}/login", timeout=120):
                print("Panel başlatılamadı; yukarıdaki hata çıktısına bakın.", file=sys.stderr)
                return 1
            start = panel_url
            print(f"Panel          : {panel_url}")
            print(f"  e-posta      : {admin_email}")
            print(f"  parola       : {admin_password}  (yalnızca bu yerel demo için)")
            # Pencere kapanırsa da bulunabilsin: data/ git'e girmez.
            creds = ROOT / "data" / "demo-giris.txt"
            creds.parent.mkdir(exist_ok=True)
            creds.write_text(f"{panel_url}\n{admin_email}\n{admin_password}\n", "utf-8")
            print(f"  (ayrıca {creds.relative_to(ROOT)} dosyasında)")
        print("\nDurdurmak için Ctrl+C.")
        if not args.no_browser:
            webbrowser.open(start)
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
