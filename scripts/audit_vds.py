#!/usr/bin/env python3
"""Read-only аудит стабильности FrankPhoto на FirstVDS (не изменяет файлы и службы)."""
from __future__ import annotations

import glob
import os
import re
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

APP_DIR = Path("/opt/frankphoto")


def run(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return f"ERR: {e}"


def main() -> None:
    print("================ FRANKPHOTO VDS AUDIT ================")
    print("1) Процессы и ресурсы:")
    print("  Service:", run(["systemctl", "is-active", "frankphoto"]))
    pid_str = run(["systemctl", "show", "-p", "MainPID", "--value", "frankphoto"])
    print("  MainPID:", pid_str)
    print("  Процессы run_vps.py:\n" + run(["pgrep", "-af", "run_vps.py"]))
    if pid_str.isdigit() and int(pid_str) > 0:
        fd_dir = Path(f"/proc/{pid_str}/fd")
        if fd_dir.is_dir():
            fds = list(fd_dir.iterdir())
            print(f"  Открытых дескрипторов (FD): {len(fds)}")
        status_p = Path(f"/proc/{pid_str}/status")
        if status_p.is_file():
            for line in status_p.read_text().splitlines():
                if line.startswith(("Threads:", "VmRSS:", "VmPeak:")):
                    print(" ", line)

    print("\n2) Проверка systemd unit (/etc/systemd/system/frankphoto.service):")
    unit = Path("/etc/systemd/system/frankphoto.service")
    if unit.is_file():
        utxt = unit.read_text(encoding="utf-8", errors="replace")
        for key in ("Restart=", "RestartSec=", "LimitNOFILE=", "EnvironmentFile=", "TimeoutStopSec="):
            found = [l.strip() for l in utxt.splitlines() if l.strip().startswith(key)]
            print(f"  {key:18s} -> {found or ['НЕ ЗАДАНО!']}")

    print("\n3) Поиск рисков утечек и повторной инициализации в Python-коде:")
    patterns = {
        "new_event_loop / asyncio.run": re.compile(r"\b(asyncio\.new_event_loop|asyncio\.run)\s*\("),
        "ClientSession (проверить закрытие)": re.compile(r"\bClientSession\s*\("),
        "Dispatcher() init": re.compile(r"\bDispatcher\s*\("),
        "Router() init": re.compile(r"\bRouter\s*\("),
        "Thread() spawn": re.compile(r"\bThread\s*\("),
    }
    py_files = [
        p for p in APP_DIR.rglob("*.py")
        if not any(part in {".venv", "venv", "__pycache__", ".git"} for part in p.parts)
    ]
    for label, pat in patterns.items():
        hits = []
        for p in py_files:
            for idx, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if pat.search(line):
                    hits.append(f"{p.relative_to(APP_DIR)}:{idx}: {line.strip()[:90]}")
        print(f"  [{label}] ({len(hits)} совпадений)")
        for h in hits[:8]:
            print(f"    - {h}")

    print("\n4) Проверка дублей CSS/JS в miniapp.py:")
    miniapp = APP_DIR / "bot/web/miniapp.py"
    if miniapp.is_file():
        mtxt = miniapp.read_text(encoding="utf-8", errors="replace")
        ev_matches = re.findall(r'\$\("([^"]+)"\)\.addEventListener\("([^"]+)"', mtxt)
        dups = {k: v for k, v in Counter(ev_matches).items() if v > 1}
        print("  Дублирующиеся addEventListener:", dups or "нет")
        print("  Привязка галереи к allow_nsfw:", "ЕСТЬ (ОШИБКА)" if "allow_nsfw === true" in mtxt else "нет (OK)")

    print("\n5) Проверка целостности SQLite (только чтение):")
    dbs = sorted(set(
        glob.glob(str(APP_DIR / "**" / "*.db"), recursive=True)
        + glob.glob(str(APP_DIR / "**" / "*.sqlite*"), recursive=True)
    ))
    for db in dbs:
        if db.endswith(("-wal", "-shm", "-journal")) or "/.venv/" in db:
            continue
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            res = con.execute("PRAGMA integrity_check;").fetchone()[0]
            con.close()
            print(f"  OK: {db} ({os.path.getsize(db)} bytes) -> integrity={res}")
        except Exception as e:
            print(f"  ERR: {db} -> {e}")

    print("\n6) Проверка зависимостей (.venv/bin/pip check):")
    pip_bin = APP_DIR / ".venv/bin/pip"
    if pip_bin.is_file():
        print(" ", run([str(pip_bin), "check"]) or "No broken requirements found.")
    print("======================================================")


if __name__ == "__main__":
    main()
