import os
import sys
from dotenv import load_dotenv
from openai import OpenAI

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

WIDTH = 62

def line(char="="):
    print(char * WIDTH)

def section(char="-"):
    print(char * WIDTH)

def row(label, value, pad=20):
    print(f"  {label:<{pad}} {value}")

def blank():
    print()


class SmartSuggester:
    """Feature 6: AI-Powered 'What to Study Next' with Topic Insights"""

    def __init__(self, model="nvidia/nemotron-3-super-120b-a12b:free"):
        load_dotenv()
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            print("  ERROR: OPENROUTER_API_KEY not found in .env file!")
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key
        )
        self.model = model

    def get_suggestion(self, tasks, subjects_info):
        pending = [t for t in tasks if t['status'].lower() == 'pending']
        if not pending:
            return None, "No pending tasks! Great job."

        task_list = "\n".join([f"- {t['topic']} ({t['subject']})" for t in pending])
        exams = "\n".join([
            f"- {s}: Exam on {i['exam_date']}, Difficulty {i['difficulty']}/5"
            for s, i in subjects_info.items()
        ])

        prompt = f"""
You are a study advisor. Given the exam schedule and pending tasks below, give a concise recommendation.

UPCOMING EXAMS:
{exams}

PENDING TASKS:
{task_list}

Respond in this exact plain-text format (no markdown, no asterisks, no bullet symbols):

MOST URGENT TASK : <topic> (<subject>)
REASON           : <one sentence why, based on exam date and difficulty>
PRO TIP          : <one next important concept to study in that subject, commonly asked in exams>

Q1 : <most commonly asked exam question on the PRO TIP topic>
A1 : <two sentence answer>

Q2 : <second most commonly asked exam question on the PRO TIP topic>
A2 : <two sentence answer>

Q3 : <third most commonly asked exam question on the PRO TIP topic>
A3 : <two sentence answer>
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            return pending, response.choices[0].message.content.strip()
        except Exception as e:
            fallback = (
                f"MOST URGENT TASK : {pending[0]['topic']} ({pending[0]['subject']})\n"
                f"REASON           : API unavailable ({e})\n"
                f"PRO TIP          : Check your internet or try again later."
            )
            return pending, fallback

    def get_faq(self, topic):
        prompt = f"""
You are a study advisor. For the topic "{topic}", list the top 3 most commonly asked exam questions with concise 2-line answers each.

Respond in this exact plain-text format (no markdown, no asterisks, no bullet symbols):

Q1 : <question>
A1 : <answer line 1. answer line 2>

Q2 : <question>
A2 : <answer line 1. answer line 2>

Q3 : <question>
A3 : <answer line 1. answer line 2>
"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                timeout=30
            )
            content = response.choices[0].message.content
            return content.strip() if content else "Q1 : No response\nA1 : Try again.\n\nQ2 : N/A\nA2 : N/A\n\nQ3 : N/A\nA3 : N/A"
        except Exception as e:
            return (
                f"Q1 : API unavailable\n"
                f"A1 : {e}\n\n"
                f"Q2 : N/A\nA2 : N/A\n\nQ3 : N/A\nA3 : N/A"
            )


def display(tasks, subjects_info, pending, suggestion):
    completed = [t for t in tasks if t['status'].lower() == 'completed']

    line("=")
    print(f"{'SMART STUDY SUGGESTER':^{WIDTH}}")
    line("=")

    blank()
    print("  SUBJECTS & EXAMS")
    section("-")
    for subj, info in subjects_info.items():
        stars = "*" * info['difficulty'] + "-" * (5 - info['difficulty'])
        row(subj, f"Exam: {info['exam_date']}   Difficulty: [{stars}]")

    blank()
    print("  TASK SUMMARY")
    section("-")
    row("Total tasks", str(len(tasks)))
    row("Completed", f"{len(completed)}")
    row("Pending", f"{len(pending)}")

    blank()
    print("  PENDING TOPICS")
    section("-")
    for t in pending:
        print(f"  [ ] {t['topic']:<30} {t['subject']}")

    blank()
    line("=")
    print(f"{'AI RECOMMENDATION':^{WIDTH}}")
    line("=")
    blank()

    rec_lines = []
    faq_lines = []
    in_faq = False
    for ln in suggestion.splitlines():
        if ln.strip().startswith("Q1"):
            in_faq = True
        if in_faq:
            faq_lines.append(ln)
        else:
            rec_lines.append(ln)

    for line_text in rec_lines:
        line_text = line_text.strip()
        if line_text:
            while len(line_text) > WIDTH - 4:
                split_at = line_text.rfind(" ", 0, WIDTH - 4)
                if split_at == -1:
                    split_at = WIDTH - 4
                print(f"  {line_text[:split_at]}")
                line_text = line_text[split_at:].lstrip()
            print(f"  {line_text}")
        else:
            blank()

    blank()
    line("=")

    if faq_lines:
        pro_tip = ""
        for ln in rec_lines:
            cleaned = ln.strip().lstrip("*").strip()
            if cleaned.upper().startswith("PRO TIP") and ":" in cleaned:
                pro_tip = cleaned.split(":", 1)[-1].strip().strip("*").strip()
                break
        display_faq(pro_tip, "\n".join(faq_lines))


def display_faq(topic, faq_text):
    blank()
    line("=")
    print(f"{'TOP 3 EXAM QUESTIONS':^{WIDTH}}")
    print(f"  Topic: {topic}")
    line("=")
    blank()
    for line_text in faq_text.splitlines():
        line_text = line_text.strip()
        if line_text:
            is_answer = line_text.upper().startswith("A") and line_text[1:2] in ("1", "2", "3")
            while len(line_text) > WIDTH - 4:
                split_at = line_text.rfind(" ", 0, WIDTH - 4)
                if split_at == -1:
                    split_at = WIDTH - 4
                print(f"  {line_text[:split_at]}")
                line_text = line_text[split_at:].lstrip()
            print(f"  {line_text}")
            if is_answer:
                blank()
    blank()
    line("=")


if __name__ == "__main__":
    tasks = [
        {"topic": "Normalization",    "subject": "DBMS",                 "status": "pending"},
        {"topic": "TCP/IP Model",     "subject": "Computer Networks",    "status": "pending"},
        {"topic": "Process Scheduling","subject": "Operating Systems",   "status": "completed"},
        {"topic": "ER Diagrams",      "subject": "DBMS",                 "status": "pending"},
        {"topic": "Subnetting",       "subject": "Computer Networks",    "status": "completed"},
        {"topic": "Deadlocks",        "subject": "Operating Systems",    "status": "pending"},
    ]

    subjects_info = {
        "DBMS":                {"exam_date": "2026-05-05", "difficulty": 4},
        "Computer Networks":   {"exam_date": "2026-05-10", "difficulty": 3},
        "Operating Systems":   {"exam_date": "2026-05-08", "difficulty": 5},
    }

    suggester = SmartSuggester()
    pending, suggestion = suggester.get_suggestion(tasks, subjects_info)
    display(tasks, subjects_info, pending, suggestion)