import sqlite3
import pandas as pd
import matplotlib.pyplot as plt


class PerformanceAnalyzer:
    def __init__(self, db_name="study_planner.db"):
        self.db_name = db_name

    def load_data(self):
        conn = sqlite3.connect(self.db_name)

        df = pd.read_sql_query("SELECT * FROM tasks", conn)

        conn.close()

        if df.empty:
            print(" No data available.")
            return None

        return df

    # -------------------------------
    # 1. TOTAL HOURS PER SUBJECT
    # -------------------------------
    def analyze_hours(self, df):
        hours_summary = df.groupby("subject")["hours"].sum()

        print("\n Study Hours per Subject:")
        print(hours_summary)

        return hours_summary

    # -------------------------------
    # 2. COMPLETION PERCENTAGE
    # -------------------------------
    def completion_rate(self, df):
        total = df.groupby("subject")["status"].count()
        completed = df[df["status"] == "completed"].groupby("subject")["status"].count()

        completion = (completed / total * 100).fillna(0)

        print("\n Completion Percentage:")
        print(completion)

        return completion

    # -------------------------------
    # 3. GRAPHS
    # -------------------------------
    def plot_graphs(self, hours_summary):
        if hours_summary is None:
            return

        # BAR CHART
        plt.figure()
        hours_summary.plot(kind='bar')
        plt.title("Study Hours per Subject")
        plt.xlabel("Subject")
        plt.ylabel("Hours")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()

        # PIE CHART
        plt.figure()
        hours_summary.plot(kind='pie', autopct="%1.1f%%")
        plt.title("Study Distribution")
        plt.ylabel("")
        plt.tight_layout()
        plt.show()

    def show_analysis(self):
        df = self.load_data()
        if df is None:
            return
        self.analyze_hours(df)
        self.completion_rate(df)

    def plot_bar_chart(self):
        df = self.load_data()
        if df is None:
            return
        hours_summary = df.groupby("subject")["hours"].sum()
        plt.figure()
        hours_summary.plot(kind='bar')
        plt.title("Study Hours per Subject")
        plt.xlabel("Subject")
        plt.ylabel("Hours")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()

    def plot_pie_chart(self):
        df = self.load_data()
        if df is None:
            return
        hours_summary = df.groupby("subject")["hours"].sum()
        plt.figure()
        hours_summary.plot(kind='pie', autopct="%1.1f%%")
        plt.title("Study Distribution")
        plt.ylabel("")
        plt.tight_layout()
        plt.show()