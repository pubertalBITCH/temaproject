import sqlite3
import tempfile
import unittest
from pathlib import Path
from core.cockpit import get_router_top_models, get_todo_progress

class CockpitTestCase(unittest.TestCase):
    def test_todo_progress_and_db_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            todo = base / "MASTER_TODO.md"
            todo.write_text("- [x] **[TASK-01] A**\n- [ ] **[TASK-02] B**\n", encoding="utf-8")
            prog = get_todo_progress(todo)
            self.assertEqual(prog, {"done": 1, "open": 1, "total": 2})

            db = base / "stats.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE model_stats (model TEXT, total_requests INT, successes INT, total_latency_ms INT, total_cost_usd REAL)")
            conn.execute("INSERT INTO model_stats VALUES ('deepseek/deepseek-chat', 10, 9, 12000, 0.02)")
            conn.commit()
            conn.close()

            top = get_router_top_models(db)
            self.assertEqual(len(top), 1)
            self.assertEqual(top[0]["avg_ms"], 1200)

if __name__ == "__main__":
    unittest.main()