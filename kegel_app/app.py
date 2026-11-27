"""Application controller: tray icon, reminder loop, window management."""
import queue
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

import pystray
from PIL import Image, ImageDraw

from . import scheduler, system
from .storage import History, Settings
from .ui import AlertWindow, ProgressWindow, SessionWindow, SettingsWindow

POLL_MS = 500


def make_icon_image(size=64):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, size - 2, size - 2), fill=(42, 157, 143, 255))
    d.ellipse((16, 16, size - 16, size - 16), outline=(255, 255, 255, 255), width=5)
    d.ellipse((27, 27, size - 27, size - 27), fill=(255, 255, 255, 255))
    return img


class App:
    def __init__(self):
        self.settings = Settings.load()
        self.history = History()
        self.root = tk.Tk()
        self.root.withdraw()
        ttk.Style(self.root).theme_use("vista" if "vista" in ttk.Style().theme_names() else "clam")
        self.calls = queue.Queue()
        self.reminders_paused = False
        self.session = None
        self.alert = None
        self.settings_win = None
        self.progress_win = None
        self.next_due = None
        self._schedule_from_now()
        self.icon = pystray.Icon("KegelCoach", make_icon_image(), "Kegel Coach", self._menu())

    def _menu(self):
        item = pystray.MenuItem
        return pystray.Menu(
            item(lambda i: self._status_text(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            item("Start session now", lambda: self.post(self.start_session), default=True),
            item("View progress", lambda: self.post(self.show_progress)),
            item("Settings", lambda: self.post(self.show_settings)),
            pystray.Menu.SEPARATOR,
            item("Pause reminders", lambda: self.post(self.toggle_pause),
                 checked=lambda i: self.reminders_paused),
            item("Quit", lambda: self.post(self.quit)),
        )

    def _status_text(self):
        if self.reminders_paused:
            return "Reminders paused"
        if self.next_due is None:
            return "Reminders off"
        return f"Next reminder in {scheduler.format_countdown(self.next_due)}"

    # Tray callbacks run on the tray thread; hand work to the Tk thread.
    def post(self, fn):
        self.calls.put(fn)

    def run(self):
        self.icon.run_detached()
        self.root.after(POLL_MS, self._poll)
        self.root.mainloop()

    def _poll(self):
        while True:
            try:
                self.calls.get_nowait()()
            except queue.Empty:
                break
        if (not self.reminders_paused and self.next_due and self.alert is None
                and self.session is None and datetime.now() >= self.next_due):
            self.show_alert()
        self.root.after(POLL_MS, self._poll)

    def _schedule_from_now(self, minutes=None):
        now = datetime.now()
        if minutes is None:
            self.next_due = scheduler.next_due(
                now, self.settings.interval_minutes,
                self.settings.active_start, self.settings.active_end)
        else:
            self.next_due = now + timedelta(minutes=minutes)

    def show_alert(self):
        def close(then):
            if self.alert is not None:
                self.alert.destroy()
                self.alert = None
            then()

        self.alert = AlertWindow(
            self,
            on_start=lambda: close(self.start_session),
            on_snooze=lambda: close(lambda: self._schedule_from_now(self.settings.snooze_minutes)),
            on_skip=lambda: close(self._schedule_from_now),
        )
        try:
            self.icon.notify("Time for your pelvic floor exercises", "Kegel Coach")
        except Exception:
            pass

    def start_session(self):
        if self.alert is not None:
            self.alert.destroy()
            self.alert = None
        if self.session is not None and self.session.winfo_exists():
            self.session.lift()
            return
        self.session = SessionWindow(self, self._session_done)
        self.session.bind("<Destroy>", self._session_closed, add="+")

    def _session_done(self, level, seconds, done, total):
        if done == 0:
            return None
        return self.history.add(level, seconds, done, total)

    def _session_closed(self, event):
        if event.widget is self.session:
            self.session = None
            self._schedule_from_now()

    def _show_single(self, attr, factory):
        win = getattr(self, attr)
        if win is not None and win.winfo_exists():
            win.destroy()
        setattr(self, attr, factory())

    def show_progress(self):
        self._show_single("progress_win", lambda: ProgressWindow(self))

    def show_settings(self):
        self._show_single("settings_win", lambda: SettingsWindow(self, self.apply_settings))

    def apply_settings(self, values):
        for key, value in values.items():
            setattr(self.settings, key, value)
        self.settings.save()
        system.set_autostart(self.settings.autostart)
        self._schedule_from_now()

    def toggle_pause(self):
        self.reminders_paused = not self.reminders_paused
        if not self.reminders_paused:
            self._schedule_from_now()
        self.icon.update_menu()

    def quit(self):
        self.icon.stop()
        self.root.destroy()
