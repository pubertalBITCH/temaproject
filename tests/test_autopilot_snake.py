import tempfile
import unittest
from pathlib import Path
from core.autopilot import mark_task_done, next_pending_batch, parse_master_todo, refill_from_backlog

class AutopilotSnakeTestCase(unittest.TestCase):
    def test_batching_and_mark_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            todo = Path(tmp) / "MASTER_TODO.md"
            todo.write_text(
                "- [x] **[TASK-00] Done**\n"
                "- [ ] **[TASK-01] 🟢 First**\n"
                "- [ ] **[TASK-02] 🟢 Second**\n"
                "- [ ] **[TASK-03] 🔴 Heavy**\n",
                encoding="utf-8",
            )
            items = parse_master_todo(todo)
            self.assertEqual(len(items), 4)
            batch = next_pending_batch(todo, max_green=3)
            self.assertEqual([b.task_id for b in batch], ["TASK-01", "TASK-02"])
            self.assertTrue(mark_task_done("TASK-01", todo))
            self.assertTrue(mark_task_done("TASK-02", todo))
            red_batch = next_pending_batch(todo)
            self.assertEqual([b.task_id for b in red_batch], ["TASK-03"])

    def test_refill_from_backlog(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            todo = base / "MASTER_TODO.md"
            backlog = base / "BACKLOG.md"
            todo.write_text("- [x] **[TASK-05] Existing**\n", encoding="utf-8")
            backlog.write_text("- [ ] New awesome feature (#core #auto)\n- [x] Already done\n", encoding="utf-8")
            added = refill_from_backlog(todo, backlog, limit=2)
            self.assertEqual(added, 1)
            self.assertIn("[TASK-06]", todo.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()