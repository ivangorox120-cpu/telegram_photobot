#!/usr/bin/env python3
"""Автоматические проверки FrankPhoto для GitHub Actions и FirstVDS."""
from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_python_ast() -> None:
    py_files = [
        p for p in ROOT.rglob("*.py")
        if not any(part in {".venv", "venv", "__pycache__", ".git", "backups"} for part in p.parts)
    ]
    assert py_files, "No Python files found"
    for p in py_files:
        text = p.read_text(encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            ast.parse(text, filename=str(p))
            if caught:
                msgs = "; ".join(f"line {w.lineno}: {w.message}" for w in caught)
                raise AssertionError(f"SyntaxWarning in {p.relative_to(ROOT)}: {msgs}")
    print(f"[OK] Python AST check passed ({len(py_files)} files, 0 SyntaxWarnings)")


def check_miniapp_render_and_js() -> None:
    miniapp = ROOT / "bot" / "web" / "miniapp.py"
    if not miniapp.is_file():
        print("[SKIP] bot/web/miniapp.py not found")
        return

    src = miniapp.read_text(encoding="utf-8")
    sys.path.insert(0, str(ROOT))
    try:
        import bot.web.icon_system  # noqa: F401
    except Exception:
        fake_bot = types.ModuleType("bot")
        fake_web = types.ModuleType("bot.web")
        fake_icons = types.ModuleType("bot.web.icon_system")
        fake_icons.build_svg_sprite = lambda: "<svg></svg>"
        fake_icons.icon_tag = lambda name, cls="ic": f'<svg class="{cls}"></svg>'
        sys.modules["bot"] = fake_bot
        sys.modules["bot.web"] = fake_web
        sys.modules["bot.web.icon_system"] = fake_icons

    ns = {"__file__": str(miniapp)}
    exec(compile(src, str(miniapp), "exec"), ns)
    html_out = ns["render_miniapp_html"]("", "FrankPhoto_bot", "app")
    assert len(html_out) > 10000, "Rendered HTML unexpectedly small"
    assert "allow_nsfw === true" not in html_out, "Regression: gallery is tied to allow_nsfw"
    for marker in ("fpGalleryEnabled", "fpAnimateStage", "fpBindDrag", "fpLightboxDots"):
        assert marker in html_out, f"Missing gallery marker: {marker}"

    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html_out, flags=re.S | re.I)
    main_js = max(scripts, key=len) if scripts else ""
    assert len(main_js) > 5000, "Main JS script block not found"

    node_bin = shutil.which("node")
    if node_bin:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(main_js)
            js_path = tf.name
        try:
            res = subprocess.run([node_bin, "--check", js_path], capture_output=True, text=True)
            if res.returncode != 0:
                raise AssertionError(f"JavaScript syntax error:\n{res.stderr}")
            print("[OK] Mini App HTML render & JavaScript syntax (node --check) passed")
        finally:
            os.unlink(js_path)
    else:
        print("[OK] Mini App HTML render passed (node not available for --check)")


if __name__ == "__main__":
    check_python_ast()
    check_miniapp_render_and_js()
    print("[SUCCESS] All smoke tests passed.")
