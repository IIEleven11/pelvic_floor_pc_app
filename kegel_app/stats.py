"""Progress statistics derived from history entries."""
from collections import Counter
from datetime import date, datetime, timedelta


def _day(entry):
    return datetime.fromisoformat(entry["time"]).date()


def sessions_per_day(entries, completed_only=True):
    return Counter(_day(e) for e in entries if e.get("completed") or not completed_only)


def current_streak(per_day, today=None):
    """Consecutive days with a session; today may still be pending."""
    today = today or date.today()
    day = today if per_day.get(today) else today - timedelta(days=1)
    streak = 0
    while per_day.get(day):
        streak += 1
        day -= timedelta(days=1)
    return streak


def longest_streak(per_day):
    best = run = 0
    previous = None
    for day in sorted(d for d, n in per_day.items() if n):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def summary(entries, today=None):
    today = today or date.today()
    per_day = sessions_per_day(entries)
    return {
        "today": per_day.get(today, 0),
        "total_sessions": sum(per_day.values()),
        "total_minutes": round(sum(e["duration"] for e in entries) / 60),
        "current_streak": current_streak(per_day, today),
        "longest_streak": longest_streak(per_day),
    }


def last_days(per_day, days=14, today=None):
    today = today or date.today()
    return [
        (today - timedelta(days=i), per_day.get(today - timedelta(days=i), 0))
        for i in range(days - 1, -1, -1)
    ]
