import unittest
from audit import audit, simulate


class AuditTests(unittest.TestCase):
    def test_conservation(self):
        rows = list(simulate())
        db = audit(rows)
        self.assertEqual(db.execute("SELECT count(*) FROM reviewed").fetchone()[0], len(rows))
        self.assertEqual(db.execute("SELECT sum(n) FROM performance").fetchone()[0], 
                         db.execute("SELECT count(*) FROM completed").fetchone()[0])

    def test_duplicate_and_pending(self):
        row = next(simulate(1))
        db = audit([row, row, ("B", *row[1:])])
        self.assertEqual(dict(db.execute("SELECT disposition,count(*) FROM reviewed GROUP BY disposition")),
                         {"duplicate": 2, "pending": 1})

    def test_midnight_and_threshold(self):
        rows = [(str(i), "Chemistry", "Night", "2025-04-01 23:00", f"2025-04-02 00:3{i}", 90)
                for i in range(2)]
        self.assertEqual(audit(rows).execute("SELECT breaches,p90 FROM performance").fetchone(), (1, 91))
