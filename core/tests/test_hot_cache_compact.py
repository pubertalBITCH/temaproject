"""Тест лимита 22-26 строк в PROJECT_CONTEXT.md (горячий кэш) с защитой <= 32 непустых строк."""
import os
import unittest


class TestHotCacheCompact(unittest.TestCase):
    """Проверка сжатого горячего кэша."""
    
    def test_context_md_line_limit(self):
        """PROJECT_CONTEXT.md должен содержать 22-26 непустых строк, максимум 32."""
        path = os.path.join("handoff", "PROJECT_CONTEXT.md")
        self.assertTrue(os.path.exists(path), f"Файл {path} отсутствует")
        
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # Считаем непустые строки (исключая чисто whitespace)
        non_empty = [line for line in lines if line.strip()]
        empty_lines = len(lines) - len(non_empty)
        
        # Основной лимит: 22-26 непустых строк
        self.assertGreaterEqual(
            len(non_empty), 22,
            f"PROJECT_CONTEXT.md содержит только {len(non_empty)} непустых строк, минимум 22"
        )
        self.assertLessEqual(
            len(non_empty), 26,
            f"PROJECT_CONTEXT.md содержит {len(non_empty)} непустых строк, максимум 26"
        )
        
        # Жёсткий защитный лимит: не более 32 непустых строк
        self.assertLessEqual(
            len(non_empty), 32,
            f"PROJECT_CONTEXT.md превысил защитный лимит: {len(non_empty)} непустых строк > 32"
        )
        
        # Логирование для отладки
        print(
            f"\n✓ PROJECT_CONTEXT.md: {len(lines)} строк всего, "
            f"{len(non_empty)} непустых, {empty_lines} пустых"
        )
        print(f"✓ Диапазон 22‑26 непустых, защита ≤ 32")


if __name__ == "__main__":
    unittest.main()