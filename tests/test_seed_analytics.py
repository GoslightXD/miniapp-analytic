import unittest
from datetime import date, timedelta

from scripts.seed_analytics import build_dataset


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.data = build_dataset(42, date(2025, 12, 20), 30, 100, 4)

    def test_is_reproducible(self):
        self.assertEqual(self.data, build_dataset(42, date(2025, 12, 20), 30, 100, 4))

    def test_keys_and_timestamps_are_consistent(self):
        self.assertEqual(len(self.data.users), 100)
        self.assertEqual(len(self.data.apps), 24)
        self.assertGreater(len(self.data.visits), 0)
        users = {row[0]: row[2] for row in self.data.users}
        apps = {row[1]: row[3] for row in self.data.apps}
        previous = {}
        for user, title, ts, day, source in sorted(self.data.visits, key=lambda row: row[2]):
            self.assertGreaterEqual(ts, users[user])
            self.assertGreaterEqual(ts, apps[title])
            self.assertEqual(day, ts.date())
            key = (user, title)
            if key in previous:
                self.assertGreaterEqual(ts - previous[key], timedelta(minutes=10))
            previous[key] = ts

    def test_review_uniqueness_and_rating_bounds(self):
        keys = [(row[0], row[1]) for row in self.data.reviews]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(1 <= row[2] <= 5 for row in self.data.reviews))


if __name__ == "__main__":
    unittest.main()
