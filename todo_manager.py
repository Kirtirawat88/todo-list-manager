"""
To-Do List Manager
------------------
A command-line task manager built in Python.

Features:
  - Add, edit, delete tasks
  - Mark tasks complete / pending
  - Priority (High / Medium / Low) and due dates
  - Overdue detection
  - Search, filter and sort
  - Data saved in a JSON file (persists between runs)

Concepts used: classes (OOP), lists/dicts, file handling (JSON),
exception handling, input validation, datetime, functions.

Run:  python todo_manager.py
"""

import json
import os
from datetime import datetime, date

DATA_FILE = "tasks.json"
DATE_FORMAT = "%Y-%m-%d"
PRIORITIES = {"1": "High", "2": "Medium", "3": "Low"}
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


# ----------------------------------------------------------------------
# Task class: represents a single to-do item
# ----------------------------------------------------------------------
class Task:
    def __init__(self, task_id, title, priority="Medium", due_date=None,
                 completed=False, created_at=None):
        self.task_id = task_id
        self.title = title
        self.priority = priority
        self.due_date = due_date          # string "YYYY-MM-DD" or None
        self.completed = completed
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")

    def is_overdue(self):
        """A task is overdue if it is not completed and its due date has passed."""
        if self.completed or not self.due_date:
            return False
        due = datetime.strptime(self.due_date, DATE_FORMAT).date()
        return due < date.today()

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "title": self.title,
            "priority": self.priority,
            "due_date": self.due_date,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            priority=data.get("priority", "Medium"),
            due_date=data.get("due_date"),
            completed=data.get("completed", False),
            created_at=data.get("created_at"),
        )


# ----------------------------------------------------------------------
# TaskManager class: handles the list of tasks and file storage
# ----------------------------------------------------------------------
class TaskManager:
    def __init__(self, filename=DATA_FILE):
        self.filename = filename
        self.tasks = []
        self.load()

    # ---------- storage ----------
    def load(self):
        if not os.path.exists(self.filename):
            return
        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.tasks = [Task.from_dict(item) for item in data]
        except (json.JSONDecodeError, KeyError, OSError):
            print("Warning: could not read the data file. Starting with an empty list.")
            self.tasks = []

    def save(self):
        try:
            with open(self.filename, "w", encoding="utf-8") as f:
                json.dump([t.to_dict() for t in self.tasks], f, indent=4)
        except OSError as error:
            print(f"Error: could not save tasks ({error}).")

    # ---------- helpers ----------
    def _next_id(self):
        return max((t.task_id for t in self.tasks), default=0) + 1

    def get_task(self, task_id):
        for task in self.tasks:
            if task.task_id == task_id:
                return task
        return None

    # ---------- operations ----------
    def add_task(self, title, priority, due_date):
        task = Task(self._next_id(), title, priority, due_date)
        self.tasks.append(task)
        self.save()
        return task

    def edit_task(self, task_id, title=None, priority=None, due_date=None,
                  clear_due=False):
        task = self.get_task(task_id)
        if task is None:
            return False
        if title:
            task.title = title
        if priority:
            task.priority = priority
        if clear_due:
            task.due_date = None
        elif due_date:
            task.due_date = due_date
        self.save()
        return True

    def delete_task(self, task_id):
        task = self.get_task(task_id)
        if task is None:
            return False
        self.tasks.remove(task)
        self.save()
        return True

    def set_completed(self, task_id, status=True):
        task = self.get_task(task_id)
        if task is None:
            return False
        task.completed = status
        self.save()
        return True

    def clear_completed(self):
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t.completed]
        self.save()
        return before - len(self.tasks)

    # ---------- views ----------
    def search(self, keyword):
        keyword = keyword.lower()
        return [t for t in self.tasks if keyword in t.title.lower()]

    def filter_by_status(self, completed):
        return [t for t in self.tasks if t.completed == completed]

    def filter_by_priority(self, priority):
        return [t for t in self.tasks if t.priority == priority]

    def overdue_tasks(self):
        return [t for t in self.tasks if t.is_overdue()]

    def sorted_by_due_date(self):
        # Tasks without a due date go to the end
        return sorted(self.tasks, key=lambda t: (t.due_date is None, t.due_date or ""))

    def sorted_by_priority(self):
        return sorted(self.tasks, key=lambda t: PRIORITY_ORDER[t.priority])


# ----------------------------------------------------------------------
# Input helpers (validation)
# ----------------------------------------------------------------------
def ask_title(prompt="Task title: ", allow_blank=False):
    while True:
        title = input(prompt).strip()
        if title or allow_blank:
            return title
        print("Title cannot be empty. Try again.")


def ask_priority(allow_blank=False):
    while True:
        choice = input("Priority (1=High, 2=Medium, 3=Low)"
                       + (" [Enter to skip]" if allow_blank else " [default 2]") + ": ").strip()
        if choice == "":
            return None if allow_blank else "Medium"
        if choice in PRIORITIES:
            return PRIORITIES[choice]
        print("Please enter 1, 2 or 3.")


def ask_due_date(allow_blank=True):
    while True:
        text = input("Due date (YYYY-MM-DD) [Enter to skip]: ").strip()
        if text == "":
            return None
        try:
            datetime.strptime(text, DATE_FORMAT)
            return text
        except ValueError:
            print("Invalid date. Use the format YYYY-MM-DD, e.g. 2026-12-31.")


def ask_task_id(prompt="Enter task ID: "):
    while True:
        text = input(prompt).strip()
        try:
            return int(text)
        except ValueError:
            print("Please enter a valid number.")


# ----------------------------------------------------------------------
# Display
# ----------------------------------------------------------------------
def display_tasks(tasks, heading="Tasks"):
    print(f"\n=== {heading} ===")
    if not tasks:
        print("No tasks to show.")
        return

    print(f"{'ID':<4} {'Done':<5} {'Title':<30} {'Priority':<9} {'Due Date':<11} Note")
    print("-" * 72)
    for t in tasks:
        status = "[x]" if t.completed else "[ ]"
        title = t.title if len(t.title) <= 28 else t.title[:27] + "…"
        due = t.due_date or "-"
        note = "OVERDUE!" if t.is_overdue() else ""
        print(f"{t.task_id:<4} {status:<5} {title:<30} {t.priority:<9} {due:<11} {note}")

    done = sum(1 for t in tasks if t.completed)
    print("-" * 72)
    print(f"Total: {len(tasks)} | Completed: {done} | Pending: {len(tasks) - done}")


def show_menu():
    print("""
========== TO-DO LIST MANAGER ==========
 1. Add task
 2. View all tasks
 3. View pending tasks
 4. View completed tasks
 5. Edit task
 6. Mark task as complete
 7. Mark task as pending
 8. Delete task
 9. Search tasks
10. Filter by priority
11. Sort tasks (due date / priority)
12. Show overdue tasks
13. Clear all completed tasks
 0. Exit
========================================""")


# ----------------------------------------------------------------------
# Menu actions
# ----------------------------------------------------------------------
def add_task_ui(manager):
    title = ask_title()
    priority = ask_priority()
    due_date = ask_due_date()
    task = manager.add_task(title, priority, due_date)
    print(f"Task added with ID {task.task_id}.")


def edit_task_ui(manager):
    task_id = ask_task_id()
    task = manager.get_task(task_id)
    if task is None:
        print("No task found with that ID.")
        return
    print(f"Editing: {task.title} (leave a field blank to keep it unchanged)")
    title = ask_title("New title [Enter to keep]: ", allow_blank=True)
    priority = ask_priority(allow_blank=True)
    due_text = input("New due date (YYYY-MM-DD), 'none' to remove, Enter to keep: ").strip()

    clear_due = due_text.lower() == "none"
    due_date = None
    if due_text and not clear_due:
        try:
            datetime.strptime(due_text, DATE_FORMAT)
            due_date = due_text
        except ValueError:
            print("Invalid date, due date left unchanged.")

    manager.edit_task(task_id, title or None, priority, due_date, clear_due)
    print("Task updated.")


def mark_ui(manager, status):
    task_id = ask_task_id()
    if manager.set_completed(task_id, status):
        print("Task marked as", "complete." if status else "pending.")
    else:
        print("No task found with that ID.")


def delete_task_ui(manager):
    task_id = ask_task_id()
    task = manager.get_task(task_id)
    if task is None:
        print("No task found with that ID.")
        return
    confirm = input(f"Delete '{task.title}'? (y/n): ").strip().lower()
    if confirm == "y":
        manager.delete_task(task_id)
        print("Task deleted.")
    else:
        print("Cancelled.")


def search_ui(manager):
    keyword = input("Enter keyword to search: ").strip()
    if not keyword:
        print("Keyword cannot be empty.")
        return
    display_tasks(manager.search(keyword), f"Search results for '{keyword}'")


def filter_priority_ui(manager):
    priority = ask_priority()
    display_tasks(manager.filter_by_priority(priority), f"{priority} priority tasks")


def sort_ui(manager):
    choice = input("Sort by: 1) Due date  2) Priority : ").strip()
    if choice == "1":
        display_tasks(manager.sorted_by_due_date(), "Tasks sorted by due date")
    elif choice == "2":
        display_tasks(manager.sorted_by_priority(), "Tasks sorted by priority")
    else:
        print("Invalid choice.")


def clear_completed_ui(manager):
    confirm = input("Remove all completed tasks? (y/n): ").strip().lower()
    if confirm == "y":
        count = manager.clear_completed()
        print(f"{count} completed task(s) removed.")
    else:
        print("Cancelled.")


# ----------------------------------------------------------------------
# Main program loop
# ----------------------------------------------------------------------
def main():
    manager = TaskManager()
    print("Welcome to the To-Do List Manager!")

    # Quick reminder on startup
    overdue = manager.overdue_tasks()
    if overdue:
        print(f"Reminder: you have {len(overdue)} overdue task(s).")

    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_task_ui(manager)
        elif choice == "2":
            display_tasks(manager.tasks, "All Tasks")
        elif choice == "3":
            display_tasks(manager.filter_by_status(False), "Pending Tasks")
        elif choice == "4":
            display_tasks(manager.filter_by_status(True), "Completed Tasks")
        elif choice == "5":
            edit_task_ui(manager)
        elif choice == "6":
            mark_ui(manager, True)
        elif choice == "7":
            mark_ui(manager, False)
        elif choice == "8":
            delete_task_ui(manager)
        elif choice == "9":
            search_ui(manager)
        elif choice == "10":
            filter_priority_ui(manager)
        elif choice == "11":
            sort_ui(manager)
        elif choice == "12":
            display_tasks(manager.overdue_tasks(), "Overdue Tasks")
        elif choice == "13":
            clear_completed_ui(manager)
        elif choice == "0":
            print("Goodbye! Your tasks have been saved.")
            break
        else:
            print("Invalid choice. Please enter a number from the menu.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed. Your tasks have been saved.")
