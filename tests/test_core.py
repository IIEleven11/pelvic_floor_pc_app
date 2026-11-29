import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from kegel_app import scheduler, stats
from kegel_app.exercises import build_routine, flatten
from kegel_app.storage import History, Settings


class SchedulerTests(unittest.TestCase):
    def test_within_window(self):
        due = scheduler.next_due(datetime(2025, 1, 1, 10, 0), 60, "08:00", "22:00")
        self.assertEqual(due, datetime(2025, 1, 1, 11, 0))

    def test_rolls_to_next_morning(self):
        due = scheduler.next_due(datetime(2025, 1, 1, 21, 30), 60, "08:00", "22:00")
        self.assertEqual(due, datetime(2025, 1, 2, 8, 0))

    def test_before_start_same_day(self):
        due = scheduler.next_due(datetime(2025, 1, 1, 3, 0), 30, "08:00", "22:00")
        self.assertEqual(due, datetime(2025, 1, 1, 8, 0))

    def test_overnight_window(self):
        due = scheduler.next_due(datetime(2025, 1, 1, 23, 0), 60, "20:00", "02:00")
        self.assertEqual(due, datetime(2025, 1, 2, 0, 0))


class StatsTests(unittest.TestCase):
    def test_streaks(self):
        today = date(2025, 1, 10)
        per_day = {today: 1, today - timedelta(1): 2, today - timedelta(2): 1,
                   today - timedelta(5): 1, today - timedelta(6): 1}
        self.assertEqual(stats.current_streak(per_day, today), 3)
        self.assertEqual(stats.longest_streak(per_day), 3)
        self.assertEqual(stats.current_streak({today - timedelta(1): 1}, today), 1)
        self.assertEqual(stats.current_streak({today - timedelta(2): 1}, today), 0)

    def test_history_roundtrip_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = History(Path(tmp))
            now = datetime(2025, 1, 10, 9, 0)
            history.add("beginner", 300, 4, 4, when=now)
            history.add("beginner", 60, 1, 4, when=now)
            reloaded = History(Path(tmp))
            data = stats.summary(reloaded.entries, now.date())
            self.assertEqual(data["today"], 1)
            self.assertEqual(data["total_sessions"], 1)
            self.assertEqual(data["total_minutes"], 6)

    def test_settings_ignore_unknown_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "settings.json").write_text('{"interval_minutes": 25, "bogus": 1}')
            self.assertEqual(Settings.load(Path(tmp)).interval_minutes, 25)


class ExerciseTests(unittest.TestCase):
    def test_levels_scale(self):
        easy = sum(s.seconds for s in flatten(build_routine("beginner")))
        hard = sum(s.seconds for s in flatten(build_routine("advanced")))
        self.assertLess(easy, hard)
        self.assertEqual(len(build_routine("bogus")), len(build_routine("beginner")))

    def test_fewer_exercises_for_beginners_and_images_exist(self):
        counts = [len(build_routine(l)) for l in ("beginner", "intermediate", "advanced")]
        self.assertEqual(counts, sorted(set(counts)))
        for level in ("beginner", "intermediate", "advanced"):
            for exercise in build_routine(level):
                if exercise.image:
                    self.assertTrue(exercise.image_path.is_file(), exercise.image)

    def test_each_side_exercises_cover_both_sides(self):
        bird_dog = next(e for e in build_routine("advanced") if e.name == "Bird dog")
        self.assertEqual({s.side for s in bird_dog.steps if s.rep}, {"Left", "Right"})


if __name__ == "__main__":
    unittest.main()
