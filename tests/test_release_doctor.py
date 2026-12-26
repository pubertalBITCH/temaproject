import sqlite3
import tempfile
import unittest
from pathlib import Path
from core.release_doctor import check_hot_cache_health, check_sqlite_integrity

class ReleaseDoctorTestCase(unittest.TestCase):
    def test_sqlite_and_cache_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            db = base / "test.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE t (x INT)")
            conn.commit()
            conn.close()
            self.assertTrue(check_sqlite_integrity(db))

            cache = base / "PROJECT_CONTEXT.md"
            cache.write_text("[ДИРЕКТИВА СВЕТОФОРА 80/20]: ok\nLine 2\n", encoding="utf-8")
            ok, cnt = check_hot_cache_health(cache)
            self.assertTrue(ok)
            self.assertEqual(cnt, 2)

if __name__ == "__main__":
    unittest.main()