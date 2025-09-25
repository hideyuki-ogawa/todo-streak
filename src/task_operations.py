from datetime import date, datetime
from typing import Optional, List, Dict, Any
try:
    from .database import DatabaseManager
except ImportError:
    from database import DatabaseManager


class TaskOperations:
    def __init__(self, db_path: str = "tasks.db"):
        self.db = DatabaseManager(db_path)

    def create_task(self, title: str, description: str = "", due_date: date = None, priority: int = 1) -> int:
        """期限付きタスクを作成"""
        if due_date is None:
            due_date = date.today()

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tasks (title, description, due_date, priority)
                VALUES (?, ?, ?, ?)
            """, (title, description, due_date, priority))
            conn.commit()
            return cursor.lastrowid

    def get_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        """指定されたIDのタスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """全てのタスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks ORDER BY due_date ASC")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update_task(self, task_id: int, **kwargs) -> bool:
        """タスクを更新"""
        if not kwargs:
            return False

        # 更新可能なフィールドを制限
        allowed_fields = {"title", "description", "due_date", "priority", "status", "completed_at"}
        update_fields = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not update_fields:
            return False

        # completed_atの自動設定
        if "status" in update_fields and update_fields["status"] == "completed":
            if "completed_at" not in update_fields:
                update_fields["completed_at"] = datetime.now()

        set_clause = ", ".join([f"{field} = ?" for field in update_fields.keys()])
        values = list(update_fields.values()) + [task_id]

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
            conn.commit()
            return cursor.rowcount > 0

    def delete_task(self, task_id: int) -> bool:
        """タスクを削除"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            return cursor.rowcount > 0

    def get_tasks_by_status(self, status: str) -> List[Dict[str, Any]]:
        """指定されたステータスのタスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks WHERE status = ? ORDER BY due_date ASC", (status,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_tasks_by_due_date_range(self, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        """指定された期限日範囲のタスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM tasks
                WHERE due_date BETWEEN ? AND ?
                ORDER BY due_date ASC
            """, (start_date, end_date))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_overdue_tasks(self) -> List[Dict[str, Any]]:
        """期限切れタスクを取得"""
        today = date.today()
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM tasks
                WHERE due_date < ? AND status != 'completed'
                ORDER BY due_date ASC
            """, (today,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def mark_task_completed(self, task_id: int) -> bool:
        """タスクを完了としてマーク"""
        return self.update_task(task_id, status="completed", completed_at=datetime.now())