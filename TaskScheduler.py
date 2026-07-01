import sqlite3
from datetime import datetime, timedelta

class TaskScheduler:
    def __init__(self, db_name="study_planner.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT,
            topic TEXT,
            date TEXT,
            exam_date TEXT,
            difficulty INTEGER,
            status TEXT,
            hours REAL DEFAULT 0
        )
        """)
        self.conn.commit()

    def add_task(self):
        subject = input("  Subject: ")
        topic = input("  Topic: ")
        date = input("  Study date (YYYY-MM-DD): ")

        self.cursor.execute("SELECT exam_date, difficulty FROM tasks WHERE subject=? LIMIT 1", (subject,))
        result = self.cursor.fetchone()

        if result:
            exam_date, difficulty = result
            print(f"  Using saved exam info → Exam: {exam_date}, Difficulty: {difficulty}")
        else:
            exam_date = input("  Exam date (YYYY-MM-DD): ")
            difficulty = int(input("  Difficulty (1-5): "))

        self.cursor.execute("""
        INSERT INTO tasks (subject, topic, date, exam_date, difficulty, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (subject, topic, date, exam_date, difficulty, "pending"))

        self.conn.commit()
        print("  Task added.")

    def show_tasks(self):
        self.cursor.execute("SELECT * FROM tasks")
        tasks = self.cursor.fetchall()

        if not tasks:
            print("  No tasks found.")
            return

        print("\nID | Subject | Topic | Date | Status | Hours")
        print("-" * 60)

        for t in tasks:
            print(f"{t[0]} | {t[1]} | {t[2]} | {t[3]} | {t[6]} | {t[7]}")

    def mark_completed(self):
        try:
            task_id = int(input("  Enter Task ID: "))
            hours = float(input("  Hours studied: "))
        except:
            print("  Invalid input.")
            return   # correctly inside except

        self.cursor.execute("""
            UPDATE tasks
            SET status='completed', hours=?
            WHERE id=?
        """, (hours, task_id))

        self.conn.commit()
        print("  Task marked completed.")

    def reschedule(self):
        self.cursor.execute("SELECT id, date FROM tasks WHERE status='pending'")
        tasks = self.cursor.fetchall()

        for t in tasks:
            new_date = (datetime.strptime(t[1], "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
            self.cursor.execute("UPDATE tasks SET date=? WHERE id=?", (new_date, t[0]))

        self.conn.commit()
        print(f"  {len(tasks)} tasks moved to next day.")

    def delete_task(self):
        self.show_tasks()
        try:
            task_id = int(input("  Enter Task ID to delete: "))
        except ValueError:
            print("  Invalid ID.")
            return

        self.cursor.execute("SELECT subject, topic FROM tasks WHERE id=?", (task_id,))
        row = self.cursor.fetchone()
        if not row:
            print(f"  No task found with ID {task_id}.")
            return

        confirm = input(f"  Delete '{row[0]} — {row[1]}'? (y/n): ").strip().lower()
        if confirm == "y":
            self.cursor.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            self.conn.commit()
            print("  Task deleted.")
        else:
            print("  Cancelled.")

    def get_tasks(self):
        self.cursor.execute("SELECT * FROM tasks")
        rows = self.cursor.fetchall()

        tasks = []
        for r in rows:
            tasks.append({
                "subject": r[1],
                "topic": r[2],
                "date": r[3],
                "exam_date": r[4],
                "difficulty": r[5],
                "status": r[6],
                "hours": r[7]
            })
        return tasks