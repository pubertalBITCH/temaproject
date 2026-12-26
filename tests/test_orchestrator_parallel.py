import unittest
from core.orchestrator import WorkCard, validate_file_locks

class OrchestratorParallelTestCase(unittest.TestCase):
    def test_file_locks_and_card_limits(self):
        c1 = WorkCard("t1", "A", "green", ["a.py", "b.py"])
        c2 = WorkCard("t2", "B", "green", ["c.py"])
        ok, conflicts = validate_file_locks([c1, c2])
        self.assertTrue(ok)
        self.assertEqual(conflicts, [])

        c3 = WorkCard("t3", "C", "green", ["b.py"])
        ok2, conflicts2 = validate_file_locks([c1, c3])
        self.assertFalse(ok2)
        self.assertEqual(len(conflicts2), 1)

        c4 = WorkCard("t4", "D", "green", ["1.py", "2.py", "3.py", "4.py"])
        ok3, conflicts3 = validate_file_locks([c4])
        self.assertFalse(ok3)

if __name__ == "__main__":
    unittest.main()