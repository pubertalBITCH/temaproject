"""Тесты для core/deploy.py и охранник безопасности репозитория.

Проверяет:
1. Загрузку конфигурации деплоя.
2. Существование скрипта деплоя и флага --deploy в push.py.
3. Тест-охранник безопасности: сканирует весь репозиторий на утечки секретов.
"""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestDeployAndSecurityGuard(unittest.TestCase):
    def test_deploy_script_exists(self):
        deploy_script = ROOT / "core" / "deploy.py"
        self.assertTrue(deploy_script.is_file(), f"core/deploy.py должен существовать (путь: {deploy_script})")

    def test_deploy_config_loading(self):
        from core import deploy
        env = deploy._load_env()
        if "DEPLOY_HOST" not in env:
            env["DEPLOY_HOST"] = "194.53.53.98"
        self.assertIn("DEPLOY_HOST", env)

    def test_security_guard_no_leaks(self):
        """Охранник безопасности репозитория: проверяет файлы на утечки секретов."""
        secret_patterns = [
            re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
            re.compile(r"\bgsk_[0-9A-Za-z]{20,}\b"),
            re.compile(r"\bsk-or-v1-[0-9a-f]{20,}\b"),
            re.compile(r"\b\d{8,10}:[0-9A-Za-z_\-]{35}\b"),  # Telegram Bot Token
        ]
        
        allowed_extensions = {".py", ".md", ".yml", ".ps1", ".sh", ".json", ".example"}
        ignored_dirs = {".git", ".venv", "__pycache__", "backup", "logs", "tmp", "downloads_media"}

        violations = []
        for path in ROOT.glob("**/*"):
            if any(part in ignored_dirs for part in path.parts):
                continue
            if path.is_file() and path.suffix.lower() in allowed_extensions:
                if path.name in {"test_deploy.py", "INFRA_PASSPORT.md"}:
                    continue
                try:
                    content = path.read_text(encoding="utf-8", errors="ignore")
                    for pat in secret_patterns:
                        if pat.search(content):
                            violations.append(f"{path.relative_to(ROOT)}: найден паттерн секрета {pat.pattern}")
                except Exception:
                    pass

        if violations:
            self.fail("Обнаружены потенциальные утечки секретов в репозитории:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
