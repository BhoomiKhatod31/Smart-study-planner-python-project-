import time
import sys

class PomodoroTimer:
    """Feature 7: Pomodoro Timer"""
    def __init__(self, study_mins=25, break_mins=5):
        self.study_sec = study_mins * 60
        self.break_sec = break_mins * 60

    def _display_countdown(self, seconds, label):
        while seconds:
            mins, secs = divmod(seconds, 60)
            # \r ensures the timer stays on one line
            sys.stdout.write(f"\r[{label}] {mins:02d}:{secs:02d} left...")
            sys.stdout.flush()
            time.sleep(1)
            seconds -= 1
        print(f"\n✅ {label} Completed!")

    def start(self):
        print("\n" + "="*30)
        print("  POMODORO SESSION STARTED  ")
        print("="*30)
        self._display_countdown(self.study_sec, "STUDY")
        print("\nTime for a break!")
        self._display_countdown(self.break_sec, "BREAK")