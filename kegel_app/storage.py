"""Settings and history persistence (JSON files under %APPDATA%\\KegelCoach)."""
import json
import os
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from pathlib import Path


def data_dir():
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / "KegelCoach"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_json(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


@dataclass
class Settings:
    interval_minutes: int = 60
    active_start: str = "08:00"
    active_end: str = "22:00"
    level: str = "beginner"
    daily_goal: int = 3
    snooze_minutes: int = 10
    sound: bool = True
    autostart: bool = False

    @classmethod
    def load(cls, directory=None):
        raw = _read_json((directory or data_dir()) / "settings.json", {})
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in raw.items() if k in known})

    def save(self, directory=None):
        _write_json((directory or data_dir()) / "settings.json", asdict(self))


class History:
    def __init__(self, directory=None):
        self.path = (directory or data_dir()) / "history.json"
        data = _read_json(self.path, [])
        self.entries = data if isinstance(data, list) else []

    def add(self, level, duration_seconds, exercises_done, exercises_total, when=None):
        entry = {
            "time": (when or datetime.now()).isoformat(timespec="seconds"),
            "level": level,
            "duration": int(duration_seconds),
            "exercises_done": exercises_done,
            "exercises_total": exercises_total,
            "completed": exercises_done >= exercises_total,
        }
        self.entries.append(entry)
        _write_json(self.path, self.entries)
        return entry
