"""Tk windows: guided session, reminder popup, settings and progress."""
import time
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from . import stats, system
from .exercises import build_routine, flatten
from .scheduler import parse_hhmm

COLORS = {
    "prep": "#577590",
    "work": "#e4572e",
    "rest": "#2a9d8f",
    "in": "#4895ef",
    "out": "#7b6cf6",
}
BG = "#1e2230"
FG = "#f2f4f8"
MUTED = "#a3abc0"
BEEP = {"prep": 520, "work": 988, "rest": 659, "in": 740, "out": 587}
CONTENT_WIDTH = 520
IMAGE_HEIGHT = 300
IMAGE_PANEL_WIDTH = 300


def _rep_text(step):
    if not step.rep:
        return f"{step.side} side" if step.side else ""
    text = f"Rep {step.rep} of {step.total_reps}"
    if step.side:
        text = f"{step.side} side · {text}" if step.total_reps > 1 else f"{step.side} side"
    return text


def _center(win, width, height):
    x = (win.winfo_screenwidth() - width) // 2
    y = (win.winfo_screenheight() - height) // 3
    win.geometry(f"{width}x{height}+{x}+{y}")


def _bring_to_front(win):
    win.lift()
    win.attributes("-topmost", True)
    win.after(400, lambda: win.attributes("-topmost", False))
    win.focus_force()


class SessionWindow(tk.Toplevel):
    """Walks through every exercise with a countdown ring."""

    def __init__(self, app, on_finish):
        super().__init__(app.root)
        self.app = app
        self.on_finish = on_finish
        self.level = app.settings.level
        self.routine = build_routine(self.level)
        self.steps = flatten(self.routine)
        self.index = 0
        self.paused = False
        self.active_seconds = 0.0
        self.exercises_done = 0
        self.finished = False
        self.step_end = 0.0
        self.remaining = 0.0
        self.last_tick = time.monotonic()

        self.title("Kegel session")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.images = {}
        self.has_image = False
        self._center_window(CONTENT_WIDTH)
        self.protocol("WM_DELETE_WINDOW", self.stop)
        self.bind("<space>", lambda e: self.toggle_pause())
        self.bind("<Escape>", lambda e: self.stop())

        self.image_lbl = tk.Label(self, bg=BG)
        self.content = tk.Frame(self, bg=BG, width=CONTENT_WIDTH)
        self.content.pack(side="right", fill="y")
        self.content.pack_propagate(False)

        self.header = tk.Label(self.content, bg=BG, fg=MUTED, font=("Segoe UI", 11))
        self.header.pack(pady=(18, 0))
        self.title_lbl = tk.Label(self.content, bg=BG, fg=FG, font=("Segoe UI", 18, "bold"),
                                  wraplength=CONTENT_WIDTH - 40)
        self.title_lbl.pack()
        self.canvas = tk.Canvas(self.content, width=300, height=300, bg=BG, highlightthickness=0)
        self.canvas.pack(pady=8)
        self.rep_lbl = tk.Label(self.content, bg=BG, fg=MUTED, font=("Segoe UI", 12))
        self.rep_lbl.pack()
        self.desc_lbl = tk.Label(self.content, bg=BG, fg=FG, font=("Segoe UI", 10),
                                 wraplength=440, justify="center")
        self.desc_lbl.pack(pady=10, padx=20)

        self.buttons = tk.Frame(self.content, bg=BG)
        self.buttons.pack(pady=10)
        self.pause_btn = ttk.Button(self.buttons, text="Pause (Space)", command=self.toggle_pause)
        self.skip_btn = ttk.Button(self.buttons, text="Skip step", command=self.skip_step)
        self.next_btn = ttk.Button(self.buttons, text="Next exercise", command=self.next_exercise)
        self.stop_btn = ttk.Button(self.buttons, text="Stop", command=self.stop)
        for btn in (self.pause_btn, self.skip_btn, self.next_btn, self.stop_btn):
            btn.pack(side="left", padx=4)

        self._enter_step(0)
        self._tick()
        _bring_to_front(self)

    def _center_window(self, content_width):
        width = content_width + (IMAGE_PANEL_WIDTH if self.has_image else 0)
        _center(self, width, 640)

    def _load_image(self, exercise):
        path = exercise.image_path
        if path is None:
            return None
        if exercise.image not in self.images:
            try:
                img = Image.open(path)
                scale = IMAGE_HEIGHT / img.height
                img = img.resize((round(img.width * scale), IMAGE_HEIGHT), Image.LANCZOS)
                self.images[exercise.image] = ImageTk.PhotoImage(img, master=self)
            except (OSError, ValueError):
                self.images[exercise.image] = None
        return self.images[exercise.image]

    def _show_image(self, exercise):
        photo = self._load_image(exercise)
        if (photo is not None) != self.has_image:
            self.has_image = photo is not None
            if self.has_image:
                self.image_lbl.pack(side="left", padx=(16, 0), before=self.content)
            else:
                self.image_lbl.pack_forget()
            self._center_window(CONTENT_WIDTH)
        if photo is not None:
            self.image_lbl.config(image=photo)

    def _enter_step(self, index):
        self.index = index
        step = self.steps[index]
        self.remaining = float(step.seconds)
        self.step_end = time.monotonic() + self.remaining
        self.last_tick = time.monotonic()
        exercise = self.routine[step.exercise_index]
        self.header.config(text=f"Exercise {step.exercise_index + 1} of {len(self.routine)}")
        self.title_lbl.config(text=exercise.name)
        self._show_image(exercise)
        self.desc_lbl.config(text=exercise.description if step.kind == "prep" else "")
        self.rep_lbl.config(text=_rep_text(step))
        system.beep(BEEP.get(step.kind, 700), 140, self.app.settings.sound)

    def _draw(self):
        step = self.steps[self.index]
        color = COLORS[step.kind]
        fraction = 1 - self.remaining / step.seconds if step.seconds else 1
        c = self.canvas
        c.delete("all")
        c.create_oval(20, 20, 280, 280, outline="#33394d", width=14)
        if fraction > 0:
            c.create_arc(20, 20, 280, 280, start=90, extent=-359.9 * fraction,
                         style="arc", outline=color, width=14)
        c.create_text(150, 120, text=step.label, fill=color, font=("Segoe UI", 22, "bold"))
        c.create_text(150, 175, text=str(int(self.remaining) + (self.remaining % 1 > 0)),
                      fill=FG, font=("Segoe UI", 64, "bold"))

    def _tick(self):
        if self.finished:
            return
        now = time.monotonic()
        dt = now - self.last_tick
        self.last_tick = now
        if not self.paused:
            self.remaining = max(0.0, self.remaining - dt)
            if self.steps[self.index].kind != "prep":
                self.active_seconds += dt
            if self.remaining <= 0:
                self._advance()
                if self.finished:
                    return
        self._draw()
        self.after(50, self._tick)

    def _advance(self):
        step = self.steps[self.index]
        nxt = self.index + 1
        if nxt >= len(self.steps):
            self.exercises_done = len(self.routine)
            self._complete()
            return
        if self.steps[nxt].exercise_index != step.exercise_index:
            self.exercises_done = step.exercise_index + 1
        self._enter_step(nxt)

    def toggle_pause(self):
        if self.finished:
            return
        self.paused = not self.paused
        self.pause_btn.config(text="Resume (Space)" if self.paused else "Pause (Space)")
        self.last_tick = time.monotonic()

    def skip_step(self):
        if not self.finished:
            self.remaining = 0

    def next_exercise(self):
        if self.finished:
            return
        current = self.steps[self.index].exercise_index
        for i in range(self.index, len(self.steps)):
            if self.steps[i].exercise_index != current:
                self._enter_step(i)
                return
        self._complete()

    def _complete(self):
        self.finished = True
        self.canvas.delete("all")
        if self.has_image:
            self.has_image = False
            self.image_lbl.pack_forget()
            self._center_window(CONTENT_WIDTH)
        for widget in (self.rep_lbl, self.desc_lbl):
            widget.config(text="")
        full = self.exercises_done >= len(self.routine)
        self.header.config(text="")
        self.title_lbl.config(text="Great job!" if full else "Session ended")
        entry = self.on_finish(self.level, self.active_seconds, self.exercises_done,
                               len(self.routine))
        today = stats.summary(self.app.history.entries)["today"]
        if entry is None:
            msg = "Nothing was logged because no exercise was finished."
        else:
            minutes, seconds = divmod(int(self.active_seconds), 60)
            msg = (f"Logged {self.exercises_done}/{len(self.routine)} exercises "
                   f"in {minutes}m {seconds:02d}s.\nSessions completed today: {today}")
        self.canvas.create_text(150, 150, text="✔" if full else "•",
                                fill=COLORS["rest"], font=("Segoe UI", 96, "bold"))
        self.desc_lbl.config(text=msg)
        for btn in (self.pause_btn, self.skip_btn, self.next_btn):
            btn.pack_forget()
        self.stop_btn.config(text="Close", command=self.destroy)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        system.chime(self.app.settings.sound)

    def stop(self):
        if self.finished:
            self.destroy()
            return
        self._complete()


class AlertWindow(tk.Toplevel):
    """Small always-on-top reminder shown near the tray."""

    def __init__(self, app, on_start, on_snooze, on_skip):
        super().__init__(app.root)
        self.configure(bg=BG, padx=18, pady=14)
        self.title("Time for Kegels")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", on_skip)
        tk.Label(self, text="Time for your pelvic floor exercises",
                 bg=BG, fg=FG, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        today = stats.summary(app.history.entries)["today"]
        goal = app.settings.daily_goal
        tk.Label(self, text=f"Today: {today} of {goal} sessions · "
                            f"about {_routine_minutes(app.settings.level)} min",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 10))
        row = tk.Frame(self, bg=BG)
        row.pack(anchor="e")
        ttk.Button(row, text="Start now", command=on_start).pack(side="left", padx=3)
        ttk.Button(row, text=f"Snooze {app.settings.snooze_minutes} min",
                   command=on_snooze).pack(side="left", padx=3)
        ttk.Button(row, text="Skip", command=on_skip).pack(side="left", padx=3)
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = self.winfo_screenwidth() - w - 24
        y = self.winfo_screenheight() - h - 70
        self.geometry(f"+{x}+{y}")
        system.chime(app.settings.sound)


def _routine_minutes(level):
    total = sum(e.seconds for e in build_routine(level))
    return max(1, round(total / 60))


class SettingsWindow(tk.Toplevel):
    def __init__(self, app, on_save):
        super().__init__(app.root)
        self.title("Kegel Coach settings")
        self.resizable(False, False)
        self.on_save = on_save
        s = app.settings
        self.vars = {
            "interval_minutes": tk.StringVar(value=str(s.interval_minutes)),
            "active_start": tk.StringVar(value=s.active_start),
            "active_end": tk.StringVar(value=s.active_end),
            "level": tk.StringVar(value=s.level),
            "daily_goal": tk.StringVar(value=str(s.daily_goal)),
            "snooze_minutes": tk.StringVar(value=str(s.snooze_minutes)),
            "sound": tk.BooleanVar(value=s.sound),
            "autostart": tk.BooleanVar(value=s.autostart),
        }
        frame = ttk.Frame(self, padding=16)
        frame.pack()
        rows = [
            ("Remind me every (minutes)", ttk.Spinbox(frame, from_=1, to=720, width=8,
                                                       textvariable=self.vars["interval_minutes"])),
            ("Active from (HH:MM)", ttk.Entry(frame, width=9, textvariable=self.vars["active_start"])),
            ("Active until (HH:MM)", ttk.Entry(frame, width=9, textvariable=self.vars["active_end"])),
            ("Difficulty", ttk.Combobox(frame, width=14, state="readonly",
                                        values=("beginner", "intermediate", "advanced"),
                                        textvariable=self.vars["level"])),
            ("Daily goal (sessions)", ttk.Spinbox(frame, from_=1, to=20, width=8,
                                                  textvariable=self.vars["daily_goal"])),
            ("Snooze (minutes)", ttk.Spinbox(frame, from_=1, to=120, width=8,
                                             textvariable=self.vars["snooze_minutes"])),
        ]
        for r, (label, widget) in enumerate(rows):
            ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 16))
            widget.grid(row=r, column=1, sticky="w")
        ttk.Checkbutton(frame, text="Play sounds", variable=self.vars["sound"]).grid(
            row=len(rows), column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(frame, text="Start with Windows", variable=self.vars["autostart"]).grid(
            row=len(rows) + 1, column=0, columnspan=2, sticky="w")
        buttons = ttk.Frame(frame)
        buttons.grid(row=len(rows) + 2, column=0, columnspan=2, pady=(14, 0), sticky="e")
        ttk.Button(buttons, text="Save", command=self.save).pack(side="left", padx=4)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left")
        _bring_to_front(self)

    def save(self):
        try:
            values = {
                "interval_minutes": int(self.vars["interval_minutes"].get()),
                "active_start": self.vars["active_start"].get().strip(),
                "active_end": self.vars["active_end"].get().strip(),
                "level": self.vars["level"].get(),
                "daily_goal": int(self.vars["daily_goal"].get()),
                "snooze_minutes": int(self.vars["snooze_minutes"].get()),
                "sound": bool(self.vars["sound"].get()),
                "autostart": bool(self.vars["autostart"].get()),
            }
            parse_hhmm(values["active_start"])
            parse_hhmm(values["active_end"])
            if not (1 <= values["interval_minutes"] <= 720 and values["daily_goal"] >= 1
                    and values["snooze_minutes"] >= 1):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid settings",
                                 "Use whole numbers (interval 1-720) and HH:MM times such as 08:00.",
                                 parent=self)
            return
        self.on_save(values)
        self.destroy()


class ProgressWindow(tk.Toplevel):
    DAYS = 14

    def __init__(self, app):
        super().__init__(app.root)
        self.title("Kegel progress")
        self.configure(bg=BG)
        self.resizable(False, False)
        entries = app.history.entries
        data = stats.summary(entries)
        goal = app.settings.daily_goal

        cards = tk.Frame(self, bg=BG)
        cards.pack(padx=16, pady=(16, 6))
        for title, value in (
            ("Today", f"{data['today']}/{goal}"),
            ("Streak", f"{data['current_streak']} d"),
            ("Best streak", f"{data['longest_streak']} d"),
            ("Sessions", str(data["total_sessions"])),
            ("Minutes", str(data["total_minutes"])),
        ):
            card = tk.Frame(cards, bg="#2a3045", padx=12, pady=8)
            card.pack(side="left", padx=4)
            tk.Label(card, text=value, bg="#2a3045", fg=FG, font=("Segoe UI", 18, "bold")).pack()
            tk.Label(card, text=title, bg="#2a3045", fg=MUTED, font=("Segoe UI", 9)).pack()

        tk.Label(self, text=f"Completed sessions, last {self.DAYS} days", bg=BG, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(10, 0))
        self._chart(stats.last_days(stats.sessions_per_day(entries), self.DAYS), goal)

        tk.Label(self, text="Recent sessions", bg=BG, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", padx=20)
        tree = ttk.Treeview(self, columns=("when", "length", "done"), show="headings", height=7)
        for col, text, width in (("when", "When", 170), ("length", "Length", 90),
                                 ("done", "Exercises", 90)):
            tree.heading(col, text=text)
            tree.column(col, width=width, anchor="center")
        for e in reversed(entries[-30:]):
            when = datetime.fromisoformat(e["time"]).strftime("%a %b %d, %H:%M")
            minutes, seconds = divmod(e["duration"], 60)
            tree.insert("", "end", values=(when, f"{minutes}m {seconds:02d}s",
                                           f"{e['exercises_done']}/{e['exercises_total']}"))
        tree.pack(padx=16, pady=(2, 16))
        _bring_to_front(self)

    def _chart(self, days, goal):
        width, height, pad = 520, 170, 24
        c = tk.Canvas(self, width=width, height=height, bg=BG, highlightthickness=0)
        c.pack(padx=16, pady=4)
        top = max(goal, max(n for _, n in days), 1)
        slot = (width - 2 * pad) / len(days)
        plot_h = height - 2 * pad
        goal_y = height - pad - plot_h * goal / top
        c.create_line(pad, goal_y, width - pad, goal_y, fill="#4a526b", dash=(4, 3))
        c.create_text(width - pad, goal_y - 8, text="goal", fill=MUTED, anchor="e",
                      font=("Segoe UI", 8))
        for i, (day, count) in enumerate(days):
            x0 = pad + i * slot + 4
            x1 = pad + (i + 1) * slot - 4
            if count:
                y = height - pad - plot_h * count / top
                color = COLORS["rest"] if count >= goal else COLORS["in"]
                c.create_rectangle(x0, y, x1, height - pad, fill=color, outline="")
                c.create_text((x0 + x1) / 2, y - 7, text=str(count), fill=FG, font=("Segoe UI", 8))
            c.create_text((x0 + x1) / 2, height - pad + 10, text=day.strftime("%d"),
                          fill=MUTED, font=("Segoe UI", 8))
