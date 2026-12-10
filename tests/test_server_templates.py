"""Тест-охранник безопасности: шаблоны templates/server обезличены.

Запрещает коммитить в `templates/server/` реальные IPv4-адреса и секреты,
похожие на Telegram bot token или GitHub-токен. Разрешены только loopback
и явные плейсхолдеры вида `<VPS_IP>`, `<PROXY_IP>`, `<BOT_TOKEN>`, `<ADMIN_ID>`.
"""

import re
import unittest
from pathlib import Path


class ServerTemplatesSanitizedTestCase(unittest.TestCase):
    """Шаблоны не должны содержать реальных адресов и секретов."""

    TEMPLATES_DIR = Path(__file__).parent.parent / "templates" / "server"
    IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    ALLOWED_IPS = {"127.0.0.1"}
    SECRET_PATTERNS = (
        re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),  # Telegram bot token
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),   # GitHub token
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),             # AWS access key
    )

    def _files(self):
        self.assertTrue(self.TEMPLATES_DIR.is_dir(), f"Нет папки шаблонов: {self.TEMPLATES_DIR}")
        return sorted(p for p in self.TEMPLATES_DIR.iterdir() if p.is_file())

    def test_templates_present(self):
        """Комплект содержит сторож, прокси-схемы и README."""
        names = {p.name for p in self._files()}
        for required in (
            "watchdog.sh",
            "vless-socat.service",
            "socat-optimized.sh",
            "setup-iptables-dnat.sh",
            "README.md",
        ):
            with self.subTest(file=required):
                self.assertIn(required, names)

    def test_no_real_ipv4_addresses(self):
        """В шаблонах нет реальных IPv4 — только loopback и плейсхолдеры."""
        for path in self._files():
            text = path.read_text(encoding="utf-8")
            for match in self.IPV4_RE.findall(text):
                with self.subTest(file=path.name, ip=match):
                    self.assertIn(
                        match,
                        self.ALLOWED_IPS,
                        f"{path.name}: похоже на реальный IP {match}; используйте <VPS_IP>/<PROXY_IP>",
                    )

    def test_no_secret_like_tokens(self):
        """В шаблонах нет строк, похожих на реальные токены."""
        for path in self._files():
            text = path.read_text(encoding="utf-8")
            for pattern in self.SECRET_PATTERNS:
                found = pattern.search(text)
                with self.subTest(file=path.name, pattern=pattern.pattern):
                    self.assertIsNone(
                        found,
                        f"{path.name}: похоже на реальный секрет {found.group(0) if found else ''}; используйте <BOT_TOKEN>",
                    )

    def test_placeholders_documented(self):
        """README и образец .env перечисляют ключевые плейсхолдеры."""
        readme = (self.TEMPLATES_DIR / "README.md").read_text(encoding="utf-8")
        env_example = (self.TEMPLATES_DIR / ".env.example").read_text(encoding="utf-8")
        for placeholder in ("<VPS_IP>", "<PROXY_IP>", "<BOT_TOKEN>", "<ADMIN_ID>"):
            with self.subTest(placeholder=placeholder):
                self.assertIn(placeholder, readme)
                self.assertIn(placeholder, env_example)


if __name__ == "__main__":
    unittest.main()
