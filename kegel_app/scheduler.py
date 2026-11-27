"""Reminder scheduling with active-hours support."""
from datetime import datetime, time, timedelta


def parse_hhmm(value):
    hour, minute = value.strip().split(":")
    return time(int(hour), int(minute))


def in_window(moment, start, end):
    t = moment.time()
    if start <= end:
        return start <= t <= end
    return t >= start or t <= end  # overnight window


def next_start(moment, start):
    candidate = moment.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0)
    return candidate if candidate > moment else candidate + timedelta(days=1)


def next_due(after, interval_minutes, active_start, active_end):
    """First reminder time at least one interval after `after`, inside active hours."""
    start, end = parse_hhmm(active_start), parse_hhmm(active_end)
    candidate = after + timedelta(minutes=interval_minutes)
    if in_window(candidate, start, end):
        return candidate
    return next_start(candidate, start)


def format_countdown(due, now=None):
    now = now or datetime.now()
    seconds = max(0, int((due - now).total_seconds()))
    hours, rest = divmod(seconds, 3600)
    minutes = rest // 60
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m" if minutes else f"{seconds}s"
