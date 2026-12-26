import tempfile
import unittest
from pathlib import Path
from core.autopilot import mark_task_done, next_pending_batch, parse_master_todo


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


if __name__ == "__main__":
    unittest.main()