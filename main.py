import csv
import os
import sys
from datetime import datetime, timedelta
from SmartSuggester import SmartSuggester, display, line, section, row, blank, WIDTH
from PomodoroTimer import PomodoroTimer
from TaskScheduler import TaskScheduler
from PerformanceAnalyzer import PerformanceAnalyzer

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')


# ================= TIMETABLE GENERATOR =================
class TimetableGenerator:
    def __init__(self, subjects, exam_dates, study_hours, difficulty):
        self.subjects = subjects
        self.exam_dates = exam_dates
        self.study_hours = study_hours
        self.difficulty = difficulty

    def calculate_priority(self):
        today = datetime.today()
        priority = {}
        for sub in self.subjects:
            exam_date = datetime.strptime(self.exam_dates[sub], "%Y-%m-%d")
            days_left = (exam_date - today).days
            urgency = 10 if days_left <= 0 else 1 / days_left
            priority[sub] = urgency * 5 + self.difficulty[sub]
        return priority

    def generate_timetable(self):
        priority = self.calculate_priority()
        sorted_subjects = sorted(priority, key=priority.get, reverse=True)
        remaining_hours = self.study_hours

        blank()
        line("=")
        print(f"{'SMART TIMETABLE':^{WIDTH}}")
        line("=")
        blank()
        print(f"  {'Subject':<20} {'Hours':>6}   {'Priority Bar'}")
        section("-")

        for sub in sorted_subjects:
            if remaining_hours <= 0:
                break
            hrs = round(min(priority[sub], remaining_hours), 1)
            bar = "#" * int(hrs) + "-" * max(0, 8 - int(hrs))
            print(f"  {sub:<20} {hrs:>5}h   [{bar}]")
            remaining_hours -= hrs

        blank()
        print(f"  Total study hours allocated: {self.study_hours - remaining_hours:.1f} / {self.study_hours}")
        blank()
        line("=")

# ================= MAIN MENU =================
def main():
    scheduler = TaskScheduler()

    while True:
        blank()
        line("=")
        print(f"{'SMART STUDY PLANNER':^{WIDTH}}")
        line("=")
        print("  1. Generate Timetable")
        print("  2. Add Task")
        print("  3. Show Tasks")
        print("  4. Mark Task Completed")
        print("  5. Reschedule Pending Tasks")
        print("  6. AI: What to Study Next")
        print("  7. Pomodoro Timer")
        print("  8. Performance Analysis")
        print("  9. Show Graphs")
        print("  10. Exit")
        section("-")
        choice = input("  Enter choice (1-9): ").strip()

        if choice == "1":
            subjects_raw = input("  Subjects (comma separated): ").split(",")
            subjects = [s.strip() for s in subjects_raw]
            exam_dates = {}
            difficulty = {}
            for sub in subjects:
                exam_dates[sub] = input(f"  Exam date for {sub} (YYYY-MM-DD): ")
                difficulty[sub]  = int(input(f"  Difficulty for {sub} (1-5)      : "))
            hours = int(input("  Study hours per day: "))
            tt = TimetableGenerator(subjects, exam_dates, hours, difficulty)
            tt.generate_timetable()

        elif choice == "2":
            scheduler.add_task()

        elif choice == "3":
            scheduler.show_tasks()

        elif choice == "4":
            scheduler.mark_completed()

        elif choice == "5":
            scheduler.reschedule()

        elif choice == "6":
            all_tasks = scheduler.get_tasks()
            pending_tasks = [t for t in all_tasks if t["status"] == "pending"]

            if not pending_tasks:
                print("  No active tasks right now — no AI suggestions.")
                continue
            subjects_info = {}
            for t in all_tasks:
                sub = t["subject"]
                if sub not in subjects_info:
                    subjects_info[sub] = {
                        "exam_date":  t.get("exam_date", "2099-12-31"),
                        "difficulty": int(t.get("difficulty", 3))
                    }
            suggester = SmartSuggester()
            pending, suggestion = suggester.get_suggestion(all_tasks, subjects_info)
            display(all_tasks, subjects_info, pending, suggestion)

        elif choice == "7":
            blank()
            study = int(input("  Study minutes (default 25): ") or "25")
            brk   = int(input("  Break minutes (default  5): ") or "5")
            timer = PomodoroTimer(study_mins=study, break_mins=brk)
            timer.start()

        elif choice == "8":
            analyzer = PerformanceAnalyzer()
            analyzer.show_analysis()

        elif choice == "9":
            analyzer = PerformanceAnalyzer()
            analyzer.plot_bar_chart()
            analyzer.plot_pie_chart()

        elif choice == "10":
            break

        else:
            print("  Invalid choice. Enter a number from 1 to 9.")


if __name__ == "__main__":
    from study_planner_gui import StudyPlannerApp
    app = StudyPlannerApp()
    app.mainloop()
