# pelvic_floor_pc_app

Kegel Coach: a lightweight Windows tray app that reminds you to do pelvic floor
exercises, walks you through each one with a timer, and tracks your progress.

## Features
- Sits in the system tray (tiny memory/CPU footprint) and pops up a reminder at your chosen interval
- Configurable interval, active hours (e.g. 08:00-22:00), snooze time, difficulty and daily goal
- Guided session with a countdown ring and sound cues:
  breathing, quick flicks, pelvic floor contractions, illustrated strength and stretch
  moves (images in `media/images`), then a release/reverse-kegel cooldown
- Three difficulty levels that scale reps and hold times; beginner runs 7 exercises,
  intermediate 10 and advanced 12
- Progress window: today's count vs goal, streaks, totals, 14-day chart, recent sessions
- Optional "Start with Windows"

## Run
Requires Python 3.9+ on Windows.

```powershell
pip install -r requirements.txt
pythonw main.pyw      # no console window; use `python main.pyw` to see errors
```

Tray icon: double-click to start a session now; right-click for progress, settings,
pause reminders and quit. Turn on "Start with Windows" in Settings to keep it always running.

During a session: `Space` pauses/resumes, `Esc` stops.

## Data
Settings and history are stored in `%APPDATA%\KegelCoach\` (`settings.json`, `history.json`).

## Tests
```powershell
python -m unittest discover -s tests
```
