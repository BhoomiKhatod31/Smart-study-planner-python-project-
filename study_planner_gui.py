import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime, timedelta
import threading
import time
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from collections import defaultdict

# ─────────────────────────────────────────────
# THEME CONSTANTS
# ─────────────────────────────────────────────
BG        = "#0f1117"
SIDEBAR   = "#1a1d2e"
CARD      = "#1e2235"
CARD2     = "#252840"
ACCENT    = "#6c63ff"
ACCENT2   = "#a78bfa"
SUCCESS   = "#22d3a0"
WARNING   = "#f59e0b"
DANGER    = "#ef4444"
TEXT      = "#e2e8f0"
SUBTEXT   = "#94a3b8"
BORDER    = "#2d3154"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_H2     = ("Segoe UI", 14, "bold")
FONT_H3     = ("Segoe UI", 11, "bold")
FONT_BODY   = ("Segoe UI", 10)
FONT_SMALL  = ("Segoe UI", 9)
FONT_MONO   = ("Consolas", 10)

DB = "study_planner.db"

# ─────────────────────────────────────────────
# DATABASE HELPERS
# ─────────────────────────────────────────────
def get_conn():
    return sqlite3.connect(DB)

def ensure_table():
    with get_conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT, topic TEXT, date TEXT,
            exam_date TEXT, difficulty INTEGER,
            status TEXT, hours REAL DEFAULT 0)""")
        c.commit()

def fetch_tasks():
    with get_conn() as c:
        rows = c.execute("SELECT * FROM tasks").fetchall()
    return rows

def add_task_db(subject, topic, date, exam_date, difficulty):
    with get_conn() as c:
        c.execute("INSERT INTO tasks (subject,topic,date,exam_date,difficulty,status) VALUES (?,?,?,?,?,'pending')",
                  (subject, topic, date, exam_date, difficulty))
        c.commit()

def mark_done_db(task_id, hours):
    with get_conn() as c:
        c.execute("UPDATE tasks SET status='completed', hours=? WHERE id=?", (hours, task_id))
        c.commit()

def delete_task_db(task_id):
    with get_conn() as c:
        c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        c.commit()

def reschedule_db():
    with get_conn() as c:
        rows = c.execute("SELECT id,date FROM tasks WHERE status='pending'").fetchall()
        for r in rows:
            nd = (datetime.strptime(r[1], "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
            c.execute("UPDATE tasks SET date=? WHERE id=?", (nd, r[0]))
        c.commit()
    return len(rows)

def get_subject_info():
    info = {}
    with get_conn() as c:
        rows = c.execute("SELECT DISTINCT subject, exam_date, difficulty FROM tasks").fetchall()
    for r in rows:
        if r[0] not in info:
            info[r[0]] = {"exam_date": r[1], "difficulty": r[2]}
    return info

# ─────────────────────────────────────────────
# STYLED WIDGETS
# ─────────────────────────────────────────────
def styled_btn(parent, text, cmd, color=ACCENT, width=18):
    f = tk.Frame(parent, bg=color, padx=1, pady=1)
    b = tk.Button(f, text=text, command=cmd, bg=color, fg="white",
                  font=FONT_H3, relief="flat", bd=0, padx=14, pady=7,
                  cursor="hand2", activebackground=color, activeforeground="white",
                  width=width)
    b.pack()
    return f

def card(parent, **kw):
    return tk.Frame(parent, bg=CARD, relief="flat", **kw)

def label(parent, text, font=FONT_BODY, fg=TEXT, bg=CARD, **kw):
    return tk.Label(parent, text=text, font=font, fg=fg, bg=bg, **kw)

def entry_field(parent, var, placeholder="", width=30):
    e = tk.Entry(parent, textvariable=var, bg=CARD2, fg=TEXT, insertbackground=TEXT,
                 font=FONT_BODY, relief="flat", bd=0, width=width,
                 highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
    return e

# ─────────────────────────────────────────────
# DIALOG BASE
# ─────────────────────────────────────────────
class BaseDialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.grab_set()
        self.result = None
        # center
        self.update_idletasks()
        w, h = 460, 400
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

# ─────────────────────────────────────────────
# ADD TASK DIALOG
# ─────────────────────────────────────────────
class AddTaskDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, "Add New Task")
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=28, pady=22)
        f.pack(fill="both", expand=True)

        label(f, "Add New Task", FONT_TITLE, ACCENT, BG).pack(anchor="w", pady=(0,16))

        fields = [
            ("Subject", "subject"),
            ("Topic", "topic"),
            ("Study Date (YYYY-MM-DD)", "date"),
            ("Exam Date (YYYY-MM-DD)", "exam_date"),
        ]
        self.vars = {}
        for lbl, key in fields:
            tk.Label(f, text=lbl, font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
            v = tk.StringVar()
            self.vars[key] = v
            entry_field(f, v, width=42).pack(fill="x", pady=(2, 10))

        tk.Label(f, text="Difficulty (1–5)", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        self.diff = tk.IntVar(value=3)
        sf = tk.Frame(f, bg=BG)
        sf.pack(anchor="w", pady=(2,14))
        for i in range(1, 6):
            tk.Radiobutton(sf, text=str(i), variable=self.diff, value=i,
                           bg=BG, fg=TEXT, selectcolor=ACCENT,
                           activebackground=BG, font=FONT_BODY).pack(side="left", padx=4)

        bf = tk.Frame(f, bg=BG)
        bf.pack(fill="x")
        styled_btn(bf, "Add Task", self._submit, SUCCESS).pack(side="left", padx=(0,8))
        styled_btn(bf, "Cancel", self.destroy, DANGER).pack(side="left")

    def _submit(self):
        v = {k: self.vars[k].get().strip() for k in self.vars}
        if not all(v.values()):
            messagebox.showwarning("Missing Fields", "Please fill all fields.", parent=self)
            return
        try:
            datetime.strptime(v["date"], "%Y-%m-%d")
            datetime.strptime(v["exam_date"], "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Dates must be YYYY-MM-DD.", parent=self)
            return
        add_task_db(v["subject"], v["topic"], v["date"], v["exam_date"], self.diff.get())
        self.result = True
        self.destroy()

# ─────────────────────────────────────────────
# MARK DONE DIALOG
# ─────────────────────────────────────────────
class MarkDoneDialog(BaseDialog):
    def __init__(self, parent, tasks):
        super().__init__(parent, "Mark Task Completed")
        self.tasks = [t for t in tasks if t[6] == "pending"]
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=28, pady=22)
        f.pack(fill="both", expand=True)
        label(f, "Mark as Completed", FONT_H2, ACCENT, BG).pack(anchor="w", pady=(0,12))

        if not self.tasks:
            label(f, "No pending tasks!", FONT_BODY, SUBTEXT, BG).pack()
            return

        tk.Label(f, text="Select Task", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        options = [f"[{t[0]}] {t[1]} — {t[2]}" for t in self.tasks]
        self.task_var = tk.StringVar(value=options[0])
        om = ttk.Combobox(f, textvariable=self.task_var, values=options,
                          state="readonly", font=FONT_BODY, width=40)
        om.pack(fill="x", pady=(4,12))

        tk.Label(f, text="Hours Studied", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        self.hours_var = tk.StringVar(value="2.0")
        entry_field(f, self.hours_var, width=12).pack(anchor="w", pady=(4,14))

        bf = tk.Frame(f, bg=BG)
        bf.pack(fill="x")
        styled_btn(bf, "Mark Done", self._submit, SUCCESS).pack(side="left", padx=(0,8))
        styled_btn(bf, "Cancel", self.destroy, DANGER).pack(side="left")

    def _submit(self):
        sel = self.task_var.get()
        task_id = int(sel.split("]")[0][1:])
        try:
            hrs = float(self.hours_var.get())
        except ValueError:
            messagebox.showerror("Invalid", "Hours must be a number.", parent=self)
            return
        mark_done_db(task_id, hrs)
        self.result = True
        self.destroy()

# ─────────────────────────────────────────────
# DELETE TASK DIALOG
# ─────────────────────────────────────────────
class DeleteTaskDialog(BaseDialog):
    def __init__(self, parent, tasks):
        super().__init__(parent, "Delete Task")
        self.tasks = tasks
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=28, pady=22)
        f.pack(fill="both", expand=True)
        label(f, "Delete Task", FONT_H2, DANGER, BG).pack(anchor="w", pady=(0,12))

        if not self.tasks:
            label(f, "No tasks to delete!", FONT_BODY, SUBTEXT, BG).pack()
            return

        tk.Label(f, text="Select Task", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        options = [f"[{t[0]}] {t[1]} — {t[2]} ({t[6]})" for t in self.tasks]
        self.task_var = tk.StringVar(value=options[0])
        om = ttk.Combobox(f, textvariable=self.task_var, values=options,
                          state="readonly", font=FONT_BODY, width=40)
        om.pack(fill="x", pady=(4,16))

        tk.Label(f, text="This action cannot be undone.", font=FONT_SMALL, fg=WARNING, bg=BG).pack(anchor="w", pady=(0,14))

        bf = tk.Frame(f, bg=BG)
        bf.pack(fill="x")
        styled_btn(bf, "Delete", self._submit, DANGER).pack(side="left", padx=(0,8))
        styled_btn(bf, "Cancel", self.destroy, ACCENT).pack(side="left")

    def _submit(self):
        if messagebox.askyesno("Confirm Delete",
                               f"Delete {self.task_var.get()}?", parent=self):
            task_id = int(self.task_var.get().split("]")[0][1:])
            delete_task_db(task_id)
            self.result = True
            self.destroy()

# ─────────────────────────────────────────────
# TIMETABLE DIALOG
# ─────────────────────────────────────────────
class TimetableDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, "Generate Timetable")
        self.geometry(f"500x520+{self.winfo_x()}+{self.winfo_y()}")
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=28, pady=22)
        f.pack(fill="both", expand=True)
        label(f, "Smart Timetable", FONT_TITLE, ACCENT, BG).pack(anchor="w", pady=(0,10))

        tk.Label(f, text="Subjects (comma separated)", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        self.subj_var = tk.StringVar()
        entry_field(f, self.subj_var, width=44).pack(fill="x", pady=(2,10))

        tk.Label(f, text="Study Hours per Day", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w")
        self.hrs_var = tk.StringVar(value="6")
        entry_field(f, self.hrs_var, width=10).pack(anchor="w", pady=(2,10))

        # dynamic per-subject section
        self.sub_frame = tk.Frame(f, bg=BG)
        self.sub_frame.pack(fill="x")
        self.sub_entries = {}  # subj -> {exam_date, difficulty}

        styled_btn(f, "Load Subjects →", self._load_subjects, ACCENT2, 16).pack(anchor="w", pady=(4,8))

        self.result_text = tk.Text(f, bg=CARD, fg=TEXT, font=FONT_MONO,
                                   relief="flat", height=8, width=52,
                                   highlightthickness=1, highlightbackground=BORDER)
        self.result_text.pack(fill="x", pady=(4,0))
        self.result_text.config(state="disabled")

    def _load_subjects(self):
        for w in self.sub_frame.winfo_children():
            w.destroy()
        self.sub_entries.clear()

        subjects = [s.strip() for s in self.subj_var.get().split(",") if s.strip()]
        if not subjects:
            messagebox.showwarning("Missing", "Enter at least one subject.", parent=self)
            return

        for sub in subjects:
            row_f = tk.Frame(self.sub_frame, bg=BG)
            row_f.pack(fill="x", pady=2)
            tk.Label(row_f, text=f"{sub}  Exam:", font=FONT_SMALL, fg=SUBTEXT, bg=BG, width=16, anchor="w").pack(side="left")
            ev = tk.StringVar()
            entry_field(row_f, ev, width=12).pack(side="left", padx=(0,8))
            tk.Label(row_f, text="Diff:", font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(side="left")
            dv = tk.StringVar(value="3")
            entry_field(row_f, dv, width=4).pack(side="left")
            self.sub_entries[sub] = (ev, dv)

        styled_btn(self.sub_frame, "Generate", self._generate, SUCCESS, 14).pack(anchor="w", pady=(8,0))

    def _generate(self):
        subjects = list(self.sub_entries.keys())
        try:
            total_hrs = float(self.hrs_var.get())
        except ValueError:
            messagebox.showerror("Invalid", "Hours must be a number.", parent=self)
            return

        exam_dates, difficulty = {}, {}
        for sub, (ev, dv) in self.sub_entries.items():
            exam_dates[sub] = ev.get().strip()
            try:
                difficulty[sub] = int(dv.get())
            except ValueError:
                difficulty[sub] = 3

        today = datetime.today()
        priority = {}
        for sub in subjects:
            try:
                ed = datetime.strptime(exam_dates[sub], "%Y-%m-%d")
                dl = (ed - today).days
                urgency = 10 if dl <= 0 else 1 / dl
            except ValueError:
                urgency = 1
            priority[sub] = urgency * 5 + difficulty[sub]

        sorted_subs = sorted(priority, key=priority.get, reverse=True)
        remaining = total_hrs
        lines = ["Subject              Hours   Priority\n" + "─"*38]
        for sub in sorted_subs:
            if remaining <= 0:
                break
            hrs = round(min(priority[sub], remaining), 1)
            bar = "█" * int(hrs) + "░" * max(0, 8 - int(hrs))
            lines.append(f"{sub:<20} {hrs:>4}h  [{bar}]")
            remaining -= hrs
        lines.append(f"\nTotal: {total_hrs - remaining:.1f} / {total_hrs} hours")

        self.result_text.config(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("end", "\n".join(lines))
        self.result_text.config(state="disabled")

# ─────────────────────────────────────────────
# POMODORO WIDGET (embedded in main app)
# ─────────────────────────────────────────────
class PomodoroFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CARD)
        self._running = False
        self._mode = "study"
        self._remaining = 0
        self._thread = None
        self._build()

    def _build(self):
        tk.Label(self, text="🍅  Pomodoro Timer", font=FONT_H2, fg=ACCENT, bg=CARD).pack(pady=(16,8))

        sf = tk.Frame(self, bg=CARD)
        sf.pack()
        tk.Label(sf, text="Study min:", font=FONT_SMALL, fg=SUBTEXT, bg=CARD).pack(side="left")
        self.study_v = tk.StringVar(value="25")
        tk.Entry(sf, textvariable=self.study_v, width=4, bg=CARD2, fg=TEXT,
                 insertbackground=TEXT, font=FONT_BODY, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER).pack(side="left", padx=4)
        tk.Label(sf, text="  Break min:", font=FONT_SMALL, fg=SUBTEXT, bg=CARD).pack(side="left")
        self.break_v = tk.StringVar(value="5")
        tk.Entry(sf, textvariable=self.break_v, width=4, bg=CARD2, fg=TEXT,
                 insertbackground=TEXT, font=FONT_BODY, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER).pack(side="left", padx=4)

        self.clock = tk.Label(self, text="25:00", font=("Segoe UI", 52, "bold"),
                              fg=ACCENT, bg=CARD)
        self.clock.pack(pady=12)

        self.mode_lbl = tk.Label(self, text="STUDY SESSION", font=FONT_H3,
                                  fg=SUCCESS, bg=CARD)
        self.mode_lbl.pack()

        # progress bar
        self.progress_var = tk.DoubleVar(value=0)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Pomo.Horizontal.TProgressbar",
                        troughcolor=CARD2, background=ACCENT, thickness=10)
        self.pbar = ttk.Progressbar(self, variable=self.progress_var,
                                    maximum=100, length=280,
                                    style="Pomo.Horizontal.TProgressbar")
        self.pbar.pack(pady=10)

        bf = tk.Frame(self, bg=CARD)
        bf.pack(pady=8)
        styled_btn(bf, "▶  Start", self._start, SUCCESS, 10).pack(side="left", padx=6)
        styled_btn(bf, "■  Stop",  self._stop,  DANGER,  10).pack(side="left", padx=6)

    def _start(self):
        if self._running:
            return
        try:
            sm = int(self.study_v.get())
            bm = int(self.break_v.get())
        except ValueError:
            messagebox.showerror("Invalid", "Enter valid minutes.")
            return
        self._study_sec = sm * 60
        self._break_sec = bm * 60
        self._running = True
        self._mode = "study"
        self._remaining = self._study_sec
        self._total = self._study_sec
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _stop(self):
        self._running = False
        self.clock.config(text="00:00", fg=ACCENT)
        self.mode_lbl.config(text="STOPPED", fg=DANGER)
        self.progress_var.set(0)

    def _run(self):
        while self._running and self._remaining >= 0:
            m, s = divmod(self._remaining, 60)
            pct = (1 - self._remaining / self._total) * 100
            self.clock.config(text=f"{m:02d}:{s:02d}")
            self.progress_var.set(pct)
            time.sleep(1)
            self._remaining -= 1
        if self._running:
            if self._mode == "study":
                self._mode = "break"
                self.mode_lbl.config(text="BREAK TIME 🎉", fg=WARNING)
                self._remaining = self._break_sec
                self._total = self._break_sec
                self.clock.config(fg=WARNING)
                self._run()
            else:
                self.mode_lbl.config(text="SESSION DONE ✅", fg=SUCCESS)
                self._running = False

# ─────────────────────────────────────────────
# PERFORMANCE FRAME
# ─────────────────────────────────────────────
class PerformanceFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CARD)
        self._build()

    def _build(self):
        tk.Label(self, text="📊  Performance", font=FONT_H2, fg=ACCENT, bg=CARD).pack(pady=(16,8))
        self.text = tk.Text(self, bg=CARD2, fg=TEXT, font=FONT_MONO,
                            relief="flat", height=16, width=56,
                            highlightthickness=1, highlightbackground=BORDER)
        self.text.pack(padx=16, pady=4)
        styled_btn(self, "Refresh", self.refresh, ACCENT).pack(pady=8)
        self.refresh()

    def refresh(self):
        tasks = fetch_tasks()
        if not tasks:
            self._show("No data yet — add tasks and mark them completed.\n")
            return

        from collections import defaultdict
        hours_by_sub  = defaultdict(float)
        total_by_sub  = defaultdict(int)
        done_by_sub   = defaultdict(int)
        for t in tasks:
            sub = t[1]
            hours_by_sub[sub] += t[7]
            total_by_sub[sub] += 1
            if t[6] == "completed":
                done_by_sub[sub] += 1

        lines = ["Study Hours & Completion by Subject\n" + "═"*46]
        for sub in sorted(hours_by_sub):
            pct = done_by_sub[sub] / total_by_sub[sub] * 100 if total_by_sub[sub] else 0
            bar_len = int(pct / 10)
            bar = "█" * bar_len + "░" * (10 - bar_len)
            lines.append(f"\n{sub}")
            lines.append(f"  Hours : {hours_by_sub[sub]:.1f}h")
            lines.append(f"  Done  : {done_by_sub[sub]}/{total_by_sub[sub]} tasks")
            lines.append(f"  [{bar}] {pct:.0f}%")

        total_tasks  = len(tasks)
        total_done   = sum(done_by_sub.values())
        total_hours  = sum(hours_by_sub.values())
        lines.append("\n" + "─"*46)
        lines.append(f"Overall: {total_done}/{total_tasks} tasks | {total_hours:.1f}h total")

        self._show("\n".join(lines))

    def _show(self, txt):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", txt)
        self.text.config(state="disabled")

# ─────────────────────────────────────────────
# MAIN APPLICATION
# ─────────────────────────────────────────────
class StudyPlannerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        ensure_table()
        self.title("Smart Study Planner")
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.configure(bg=BG)

        # ttk global style
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background=CARD2, foreground=TEXT,
                        fieldbackground=CARD2, rowheight=30, font=FONT_BODY)
        style.configure("Treeview.Heading", background=SIDEBAR,
                        foreground=ACCENT2, font=FONT_H3, relief="flat")
        style.map("Treeview", background=[("selected", ACCENT)])
        style.configure("TCombobox", fieldbackground=CARD2, background=CARD2,
                        foreground=TEXT, arrowcolor=ACCENT)

        self._build_layout()
        self._show_page("tasks")

    # ── LAYOUT ──────────────────────────────
    def _build_layout(self):
        # sidebar
        self.sidebar = tk.Frame(self, bg=SIDEBAR, width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="📚", font=("Segoe UI", 28),
                 bg=SIDEBAR, fg=ACCENT).pack(pady=(24,2))
        tk.Label(self.sidebar, text="Study\nPlanner", font=FONT_H2,
                 bg=SIDEBAR, fg=TEXT, justify="center").pack(pady=(0,24))

        self._nav_btns = {}
        nav_items = [
            ("📋  Tasks",       "tasks"),
            ("⏰  Timetable",   "timetable"),
            ("🍅  Pomodoro",    "pomodoro"),
            ("📊  Performance", "perf"),
            ("📈  Graphs",      "graphs"),
            ("🤖  AI Suggest",  "ai"),
        ]
        for label_txt, key in nav_items:
            b = tk.Button(self.sidebar, text=label_txt, font=FONT_BODY,
                          bg=SIDEBAR, fg=SUBTEXT, relief="flat", anchor="w",
                          padx=20, pady=12, cursor="hand2",
                          activebackground=CARD, activeforeground=ACCENT,
                          command=lambda k=key: self._show_page(k))
            b.pack(fill="x")
            self._nav_btns[key] = b

        # main content
        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

        self.pages = {}

    # ── NAVIGATION ───────────────────────────
    def _show_page(self, name):
        for k, b in self._nav_btns.items():
            b.config(bg=SIDEBAR, fg=SUBTEXT)
        self._nav_btns[name].config(bg=CARD, fg=ACCENT)

        for w in self.content.winfo_children():
            w.destroy()

        if name == "tasks":
            self._build_tasks_page()
        elif name == "timetable":
            self._build_timetable_page()
        elif name == "pomodoro":
            self._build_pomodoro_page()
        elif name == "perf":
            self._build_perf_page()
        elif name == "graphs":
            self._build_graphs_page()
        elif name == "ai":
            self._build_ai_page()

    # ── TASKS PAGE ───────────────────────────
    def _build_tasks_page(self):
        p = tk.Frame(self.content, bg=BG, padx=24, pady=20)
        p.pack(fill="both", expand=True)

        # header
        hf = tk.Frame(p, bg=BG)
        hf.pack(fill="x", pady=(0,14))
        tk.Label(hf, text="Task Board", font=FONT_TITLE, fg=TEXT, bg=BG).pack(side="left")

        bf = tk.Frame(hf, bg=BG)
        bf.pack(side="right")
        styled_btn(bf, "+ Add Task",    self._open_add,        SUCCESS, 12).pack(side="left", padx=4)
        styled_btn(bf, "✓ Mark Done",   self._open_mark_done,  ACCENT,  12).pack(side="left", padx=4)
        styled_btn(bf, "🗑 Delete Task", self._open_delete,     DANGER,  12).pack(side="left", padx=4)
        styled_btn(bf, "⟳ Reschedule",  self._reschedule,      WARNING, 12).pack(side="left", padx=4)

        # stats strip
        tasks = fetch_tasks()
        total    = len(tasks)
        done     = sum(1 for t in tasks if t[6] == "completed")
        pending  = total - done
        sf = tk.Frame(p, bg=BG)
        sf.pack(fill="x", pady=(0,14))
        for lbl, val, clr in [("Total", total, SUBTEXT), ("Pending", pending, WARNING), ("Completed", done, SUCCESS)]:
            c = tk.Frame(sf, bg=CARD, padx=20, pady=10)
            c.pack(side="left", padx=(0,10))
            tk.Label(c, text=str(val), font=("Segoe UI", 20, "bold"), fg=clr, bg=CARD).pack()
            tk.Label(c, text=lbl, font=FONT_SMALL, fg=SUBTEXT, bg=CARD).pack()

        # treeview
        cols = ("ID", "Subject", "Topic", "Date", "Exam Date", "Diff", "Status", "Hours")
        tree = ttk.Treeview(p, columns=cols, show="headings", selectmode="browse")
        for col in cols:
            w = 60 if col in ("ID","Diff","Hours") else 120 if col in ("Date","Exam Date") else 140
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center" if col in ("ID","Diff","Hours") else "w")

        for t in tasks:
            tag = "done" if t[6] == "completed" else "pending"
            tree.insert("", "end", values=(t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7]), tags=(tag,))

        tree.tag_configure("done",    background="#0d2b1e", foreground=SUCCESS)
        tree.tag_configure("pending", background=CARD2,     foreground=TEXT)

        sb = ttk.Scrollbar(p, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")

        # delete on right-click
        def on_right_click(e):
            sel = tree.identify_row(e.y)
            if sel:
                tree.selection_set(sel)
                task_id = tree.item(sel, "values")[0]
                m = tk.Menu(self, tearoff=0, bg=CARD, fg=TEXT)
                m.add_command(label="🗑  Delete Task",
                              command=lambda: self._delete_task(int(task_id)))
                m.tk_popup(e.x_root, e.y_root)
        tree.bind("<Button-3>", on_right_click)

    def _open_add(self):
        d = AddTaskDialog(self)
        self.wait_window(d)
        if d.result:
            self._show_page("tasks")

    def _open_mark_done(self):
        tasks = fetch_tasks()
        d = MarkDoneDialog(self, tasks)
        self.wait_window(d)
        if d.result:
            self._show_page("tasks")

    def _open_delete(self):
        tasks = fetch_tasks()
        d = DeleteTaskDialog(self, tasks)
        self.wait_window(d)
        if d.result:
            self._show_page("tasks")

    def _reschedule(self):
        n = reschedule_db()
        messagebox.showinfo("Rescheduled", f"{n} pending task(s) moved to next day.")
        self._show_page("tasks")

    def _delete_task(self, task_id):
        if messagebox.askyesno("Delete", f"Delete task #{task_id}?"):
            delete_task_db(task_id)
            self._show_page("tasks")

    # ── TIMETABLE PAGE ───────────────────────
    def _build_timetable_page(self):
        p = tk.Frame(self.content, bg=BG, padx=24, pady=20)
        p.pack(fill="both", expand=True)
        tk.Label(p, text="Smart Timetable", font=FONT_TITLE, fg=TEXT, bg=BG).pack(anchor="w", pady=(0,14))
        tk.Label(p, text="Generate a priority-weighted study timetable.",
                 font=FONT_BODY, fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(0,18))
        styled_btn(p, "Open Timetable Generator", lambda: TimetableDialog(self), ACCENT, 24).pack(anchor="w")

        # also show AI suggestion placeholder
        tasks = fetch_tasks()
        if tasks:
            pending = [t for t in tasks if t[6] == "pending"]
            tk.Label(p, text=f"\n⚡  {len(pending)} pending task(s) awaiting study",
                     font=FONT_H3, fg=WARNING, bg=BG).pack(anchor="w", pady=(24,0))
            tk.Label(p, text="Tip: Use the Pomodoro timer to work through them!",
                     font=FONT_BODY, fg=SUBTEXT, bg=BG).pack(anchor="w")

    # ── POMODORO PAGE ────────────────────────
    def _build_pomodoro_page(self):
        p = tk.Frame(self.content, bg=BG)
        p.pack(fill="both", expand=True)
        outer = tk.Frame(p, bg=BG)
        outer.place(relx=0.5, rely=0.5, anchor="center")
        pf = PomodoroFrame(outer)
        pf.pack(padx=40, pady=30)

    # ── PERFORMANCE PAGE ─────────────────────
    def _build_perf_page(self):
        p = tk.Frame(self.content, bg=BG, padx=24, pady=20)
        p.pack(fill="both", expand=True)
        tk.Label(p, text="Performance Analysis", font=FONT_TITLE, fg=TEXT, bg=BG).pack(anchor="w", pady=(0,14))
        pf = PerformanceFrame(p)
        pf.pack(fill="both", expand=True)

    # ── GRAPHS PAGE ──────────────────────────
    def _build_graphs_page(self):
        p = tk.Frame(self.content, bg=BG, padx=24, pady=20)
        p.pack(fill="both", expand=True)

        hf = tk.Frame(p, bg=BG)
        hf.pack(fill="x", pady=(0, 14))
        tk.Label(hf, text="Study Graphs", font=FONT_TITLE, fg=TEXT, bg=BG).pack(side="left")
        styled_btn(hf, "⟳ Refresh", lambda: self._show_page("graphs"), ACCENT, 10).pack(side="right")

        tasks = fetch_tasks()
        hours_by_sub = defaultdict(float)
        for t in tasks:
            hours_by_sub[t[1]] += t[7]

        if not tasks or all(h == 0 for h in hours_by_sub.values()):
            tk.Label(p, text="No study hours recorded yet.\nMark tasks as completed with hours to see graphs.",
                     font=FONT_BODY, fg=SUBTEXT, bg=BG, justify="center").pack(expand=True)
            return

        subjects = list(hours_by_sub.keys())
        hours    = [hours_by_sub[s] for s in subjects]
        colors   = [ACCENT, SUCCESS, WARNING, DANGER, ACCENT2,
                    "#f472b6", "#34d399", "#60a5fa", "#fb923c", "#a3e635"]

        plt.close("all")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))
        fig.patch.set_facecolor(BG)

        # Bar chart
        bar_colors = colors[:len(subjects)]
        ax1.bar(subjects, hours, color=bar_colors, edgecolor=BORDER, linewidth=0.5)
        ax1.set_facecolor(CARD)
        ax1.set_title("Study Hours per Subject", color=TEXT, fontsize=12, pad=10)
        ax1.set_xlabel("Subject", color=SUBTEXT, fontsize=9)
        ax1.set_ylabel("Hours", color=SUBTEXT, fontsize=9)
        ax1.tick_params(colors=TEXT, labelsize=8)
        ax1.set_xticks(range(len(subjects)))
        ax1.set_xticklabels(subjects, rotation=20, ha="right", color=TEXT)
        for spine in ax1.spines.values():
            spine.set_edgecolor(BORDER)
        for bar, h in zip(ax1.patches, hours):
            ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05,
                     f"{h:.1f}h", ha="center", va="bottom", color=TEXT, fontsize=8)

        # Pie chart
        wedge_colors = colors[:len(subjects)]
        wedges, texts, autotexts = ax2.pie(
            hours, labels=subjects, autopct="%1.1f%%",
            colors=wedge_colors, startangle=140,
            textprops={"color": TEXT, "fontsize": 8},
            wedgeprops={"edgecolor": BG, "linewidth": 1.5}
        )
        for at in autotexts:
            at.set_color(BG)
            at.set_fontweight("bold")
        ax2.set_facecolor(BG)
        ax2.set_title("Study Distribution", color=TEXT, fontsize=12, pad=10)

        fig.tight_layout(pad=2.0)

        canvas = FigureCanvasTkAgg(fig, master=p)
        canvas.draw()
        canvas.get_tk_widget().configure(bg=BG, highlightthickness=0)
        canvas.get_tk_widget().pack(fill="both", expand=True)


    # ── AI SUGGESTIONS PAGE ──────────────────
    def _build_ai_page(self):
        p = tk.Frame(self.content, bg=BG, padx=24, pady=20)
        p.pack(fill="both", expand=True)

        tk.Label(p, text="AI Study Suggestions", font=FONT_TITLE, fg=TEXT, bg=BG).pack(anchor="w", pady=(0, 4))
        tk.Label(p, text="Recommends what to study next based on your exam schedule and pending tasks.",
                 font=FONT_BODY, fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(0, 16))

        tasks_raw = fetch_tasks()
        tasks = [{"subject": t[1], "topic": t[2], "date": t[3], "exam_date": t[4],
                   "difficulty": t[5], "status": t[6], "hours": t[7]} for t in tasks_raw]
        subjects_info = get_subject_info()
        pending = [t for t in tasks if t["status"] == "pending"]

        # stats strip
        sf = tk.Frame(p, bg=BG)
        sf.pack(fill="x", pady=(0, 16))
        for lbl, val, clr in [("Pending Tasks", len(pending), WARNING),
                               ("Subjects", len(subjects_info), ACCENT),
                               ("Completed", len(tasks) - len(pending), SUCCESS)]:
            c = tk.Frame(sf, bg=CARD, padx=20, pady=10)
            c.pack(side="left", padx=(0, 10))
            tk.Label(c, text=str(val), font=("Segoe UI", 20, "bold"), fg=clr, bg=CARD).pack()
            tk.Label(c, text=lbl, font=FONT_SMALL, fg=SUBTEXT, bg=CARD).pack()

        # subject info strip
        if subjects_info:
            si_frame = tk.Frame(p, bg=CARD, padx=12, pady=10)
            si_frame.pack(fill="x", pady=(0, 14))
            tk.Label(si_frame, text="Subjects & Exams", font=FONT_H3, fg=ACCENT2, bg=CARD).pack(anchor="w")
            for sub, info in subjects_info.items():
                stars = "★" * info["difficulty"] + "☆" * (5 - info["difficulty"])
                tk.Label(si_frame,
                         text=f"  {sub:<24} Exam: {info['exam_date']}   Difficulty: {stars}",
                         font=FONT_MONO, fg=TEXT, bg=CARD).pack(anchor="w")

        # output area
        out = tk.Text(p, bg=CARD, fg=TEXT, font=FONT_MONO, relief="flat",
                      height=12, wrap="word",
                      highlightthickness=1, highlightbackground=BORDER)
        out.pack(fill="both", expand=True, pady=(0, 10))
        out.config(state="disabled")

        status_var = tk.StringVar(value="Click the button to get an AI recommendation.")
        tk.Label(p, textvariable=status_var, font=FONT_SMALL, fg=SUBTEXT, bg=BG).pack(anchor="w", pady=(0, 8))

        def _show(txt, fg=TEXT):
            out.config(state="normal")
            out.delete("1.0", "end")
            out.insert("end", txt)
            out.config(state="disabled", fg=fg)

        def _fetch():
            if not pending:
                _show("No pending tasks — great job!\nAdd tasks first to get AI-powered study recommendations.", SUBTEXT)
                status_var.set("")
                return
            try:
                from SmartSuggester import SmartSuggester
                suggester = SmartSuggester()
                _, suggestion = suggester.get_suggestion(tasks, subjects_info)
                _show(suggestion)
                status_var.set("Done.")
            except Exception as e:
                _show(f"Error fetching suggestion:\n{e}", DANGER)
                status_var.set("Failed — check your OPENROUTER_API_KEY in .env")

        def _on_click():
            status_var.set("Fetching AI suggestion…")
            _show("Please wait…", SUBTEXT)
            threading.Thread(target=_fetch, daemon=True).start()

        styled_btn(p, "✨  Get AI Suggestion", _on_click, ACCENT, 22).pack(anchor="w")

# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = StudyPlannerApp()
    app.mainloop()
