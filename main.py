"""Super Alarm App - an alarm clock for heavy sleepers.

Tabs: Alarms, Music, Planner, Breathing.
Pure standard library (tkinter), so it runs with just Python 3.
Run:  python main.py
"""
import json
import os
import subprocess
import sys
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

DEFAULT_DATA = {
    "alarms": [],        # {"time": "07:30", "enabled": true, "label": "..."}
    "music": "",         # path to chosen mp3/audio file
    "planner": [],       # list of morning to-do strings
}

# (name, [(phase, seconds), ...]) -- repeated in a loop
BREATHING = {
    "Box breathing (4-4-4-4)": [("Breathe in", 4), ("Hold", 4), ("Breathe out", 4), ("Hold", 4)],
    "4-7-8 breathing": [("Breathe in", 4), ("Hold", 7), ("Breathe out", 8)],
    "Calm breathing (5-5)": [("Breathe in", 5), ("Breathe out", 5)],
}

CALM_TIPS = [
    "Take one slow breath before you touch your phone.",
    "Drink a glass of water first.",
    "Open a window or step outside for one minute.",
    "Stretch your arms overhead for ten seconds.",
    "Pick just ONE thing that matters today.",
]


def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in DEFAULT_DATA.items():
            data.setdefault(k, v)
        return data
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULT_DATA))


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def play_audio(path):
    """Start playing an audio file with the OS player. Returns a Popen or None."""
    if not path or not os.path.exists(path):
        return None
    try:
        if sys.platform == "darwin":
            return subprocess.Popen(["afplay", path])
        if sys.platform.startswith("win"):
            os.startfile(path)  # opens in the default player
            return None
        for player in (["ffplay", "-nodisp", "-autoexit"], ["mpg123"], ["aplay"]):
            try:
                return subprocess.Popen(player + [path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                continue
    except OSError:
        pass
    return None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Super Alarm App")
        self.geometry("520x470")
        self.data = load_data()
        self.player = None
        self.ringing = False
        self.last_fired = None
        self.breath_job = None

        self.clock = tk.Label(self, font=("Helvetica", 34, "bold"))
        self.clock.pack(pady=(10, 0))
        self.date_lbl = tk.Label(self, font=("Helvetica", 12))
        self.date_lbl.pack()

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=10, pady=10)
        self.build_alarms(tabs)
        self.build_music(tabs)
        self.build_planner(tabs)
        self.build_breathing(tabs)

        self.tick()

    # ---------- Alarms tab ----------
    def build_alarms(self, tabs):
        f = ttk.Frame(tabs)
        tabs.add(f, text="Alarms")
        row = ttk.Frame(f)
        row.pack(pady=10)
        self.hour = ttk.Spinbox(row, from_=0, to=23, width=3, format="%02.0f")
        self.hour.set("07")
        self.minute = ttk.Spinbox(row, from_=0, to=59, width=3, format="%02.0f")
        self.minute.set("00")
        self.label_var = tk.StringVar()
        self.hour.pack(side="left")
        ttk.Label(row, text=":").pack(side="left")
        self.minute.pack(side="left")
        ttk.Entry(row, textvariable=self.label_var, width=16).pack(side="left", padx=8)
        ttk.Button(row, text="Add alarm", command=self.add_alarm).pack(side="left")

        self.alarm_list = tk.Listbox(f, height=10)
        self.alarm_list.pack(fill="both", expand=True, padx=10)
        btns = ttk.Frame(f)
        btns.pack(pady=8)
        ttk.Button(btns, text="Toggle on/off", command=self.toggle_alarm).pack(side="left", padx=4)
        ttk.Button(btns, text="Delete", command=self.delete_alarm).pack(side="left", padx=4)
        ttk.Button(btns, text="Test alarm now", command=self.ring).pack(side="left", padx=4)
        self.refresh_alarms()

    def refresh_alarms(self):
        self.alarm_list.delete(0, "end")
        for a in sorted(self.data["alarms"], key=lambda x: x["time"]):
            state = "ON " if a["enabled"] else "OFF"
            self.alarm_list.insert("end", f"[{state}] {a['time']}  {a.get('label', '')}")

    def sorted_alarms(self):
        return sorted(self.data["alarms"], key=lambda x: x["time"])

    def add_alarm(self):
        try:
            h, m = int(self.hour.get()), int(self.minute.get())
            assert 0 <= h < 24 and 0 <= m < 60
        except (ValueError, AssertionError):
            messagebox.showerror("Bad time", "Use hours 0-23 and minutes 0-59.")
            return
        self.data["alarms"].append({"time": f"{h:02d}:{m:02d}", "enabled": True,
                                    "label": self.label_var.get().strip()})
        save_data(self.data)
        self.refresh_alarms()

    def selected_alarm(self):
        sel = self.alarm_list.curselection()
        return self.sorted_alarms()[sel[0]] if sel else None

    def toggle_alarm(self):
        a = self.selected_alarm()
        if a:
            a["enabled"] = not a["enabled"]
            save_data(self.data)
            self.refresh_alarms()

    def delete_alarm(self):
        a = self.selected_alarm()
        if a:
            self.data["alarms"].remove(a)
            save_data(self.data)
            self.refresh_alarms()

    # ---------- Music tab ----------
    def build_music(self, tabs):
        f = ttk.Frame(tabs)
        tabs.add(f, text="Music")
        ttk.Label(f, text="Pick the song or ambient track you wake up to (mp3, wav, m4a).").pack(pady=12)
        self.music_lbl = ttk.Label(f, text=self.data["music"] or "No track chosen", wraplength=440)
        self.music_lbl.pack(pady=6)
        ttk.Button(f, text="Choose audio file", command=self.choose_music).pack(pady=4)
        ttk.Button(f, text="Preview", command=self.preview).pack(pady=4)
        ttk.Button(f, text="Stop", command=self.stop_audio).pack(pady=4)

    def choose_music(self):
        p = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.m4a *.aac *.ogg"), ("All", "*.*")])
        if p:
            self.data["music"] = p
            save_data(self.data)
            self.music_lbl.config(text=p)

    def preview(self):
        self.stop_audio()
        self.player = play_audio(self.data["music"])
        if not self.player and not self.data["music"]:
            messagebox.showinfo("No track", "Choose an audio file first.")

    def stop_audio(self):
        if self.player and self.player.poll() is None:
            self.player.terminate()
        self.player = None

    # ---------- Planner tab ----------
    def build_planner(self, tabs):
        f = ttk.Frame(tabs)
        tabs.add(f, text="Planner")
        ttk.Label(f, text="Your morning list (shown when the alarm rings)").pack(pady=8)
        row = ttk.Frame(f)
        row.pack()
        self.task_var = tk.StringVar()
        e = ttk.Entry(row, textvariable=self.task_var, width=34)
        e.pack(side="left", padx=4)
        e.bind("<Return>", lambda _e: self.add_task())
        ttk.Button(row, text="Add", command=self.add_task).pack(side="left")
        self.task_list = tk.Listbox(f, height=10)
        self.task_list.pack(fill="both", expand=True, padx=10, pady=8)
        ttk.Button(f, text="Remove selected", command=self.remove_task).pack(pady=(0, 8))
        self.refresh_tasks()

    def refresh_tasks(self):
        self.task_list.delete(0, "end")
        for t in self.data["planner"]:
            self.task_list.insert("end", t)

    def add_task(self):
        t = self.task_var.get().strip()
        if t:
            self.data["planner"].append(t)
            self.task_var.set("")
            save_data(self.data)
            self.refresh_tasks()

    def remove_task(self):
        sel = self.task_list.curselection()
        if sel:
            del self.data["planner"][sel[0]]
            save_data(self.data)
            self.refresh_tasks()

    # ---------- Breathing tab ----------
    def build_breathing(self, tabs):
        f = ttk.Frame(tabs)
        tabs.add(f, text="Breathing")
        self.pattern_var = tk.StringVar(value=list(BREATHING)[0])
        ttk.Combobox(f, textvariable=self.pattern_var, values=list(BREATHING),
                     state="readonly", width=30).pack(pady=12)
        self.breath_lbl = tk.Label(f, text="Ready", font=("Helvetica", 28))
        self.breath_lbl.pack(pady=20)
        self.breath_count = tk.Label(f, text="", font=("Helvetica", 20))
        self.breath_count.pack()
        row = ttk.Frame(f)
        row.pack(pady=14)
        ttk.Button(row, text="Start", command=self.start_breathing).pack(side="left", padx=4)
        ttk.Button(row, text="Stop", command=self.stop_breathing).pack(side="left", padx=4)

    def start_breathing(self):
        self.stop_breathing()
        steps = BREATHING[self.pattern_var.get()]
        self._breath_step(steps, 0, steps[0][1])

    def _breath_step(self, steps, i, left):
        name, _ = steps[i]
        self.breath_lbl.config(text=name)
        self.breath_count.config(text=str(left))
        if left > 1:
            self.breath_job = self.after(1000, self._breath_step, steps, i, left - 1)
        else:
            nxt = (i + 1) % len(steps)
            self.breath_job = self.after(1000, self._breath_step, steps, nxt, steps[nxt][1])

    def stop_breathing(self):
        if self.breath_job:
            self.after_cancel(self.breath_job)
            self.breath_job = None
        self.breath_lbl.config(text="Ready")
        self.breath_count.config(text="")

    # ---------- Clock and ringing ----------
    def tick(self):
        now = datetime.now()
        self.clock.config(text=now.strftime("%H:%M:%S"))
        self.date_lbl.config(text=now.strftime("%A, %B %d"))
        stamp = now.strftime("%Y-%m-%d %H:%M")
        if not self.ringing and self.last_fired != stamp:
            for a in self.data["alarms"]:
                if a["enabled"] and a["time"] == now.strftime("%H:%M"):
                    self.last_fired = stamp
                    self.ring()
                    break
        self.after(500, self.tick)

    def ring(self):
        if self.ringing:
            return
        self.ringing = True
        self.player = play_audio(self.data["music"])
        win = tk.Toplevel(self)
        win.title("Wake up!")
        win.geometry("420x420")
        tk.Label(win, text="Good morning", font=("Helvetica", 26, "bold")).pack(pady=10)
        tk.Label(win, text=CALM_TIPS[int(time.time()) % len(CALM_TIPS)],
                 wraplength=380, font=("Helvetica", 13)).pack(pady=6)
        tk.Label(win, text="Your morning list:", font=("Helvetica", 14, "bold")).pack(pady=(14, 4))
        items = self.data["planner"] or ["Nothing planned. Add tasks in the Planner tab."]
        for i, t in enumerate(items, 1):
            tk.Label(win, text=f"{i}. {t}", wraplength=380, anchor="w").pack(fill="x", padx=30)

        def dismiss():
            self.stop_audio()
            self.ringing = False
            win.destroy()

        ttk.Button(win, text="I'm up (stop alarm)", command=dismiss).pack(pady=18)
        win.protocol("WM_DELETE_WINDOW", dismiss)


if __name__ == "__main__":
    App().mainloop()
