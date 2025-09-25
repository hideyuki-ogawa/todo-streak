from datetime import date, datetime
from typing import Optional, List, Dict, Any
try:
    from .database import DatabaseManager
except ImportError:
    from database import DatabaseManager


class RecurringTaskOperations:
    def __init__(self, db_path: str = "tasks.db"):
        self.db = DatabaseManager(db_path)

    def create_recurring_task(self, title: str, description: str = "", frequency: str = "daily",
                            frequency_value: int = 1, start_date: date = None, end_date: date = None) -> int:
        """定期タスクを作成"""
        if start_date is None:
            start_date = date.today()

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO recurring_tasks (title, description, frequency, frequency_value, start_date, end_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (title, description, frequency, frequency_value, start_date, end_date))
            conn.commit()
            return cursor.lastrowid

    def get_recurring_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        """指定されたIDの定期タスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM recurring_tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

    def get_all_recurring_tasks(self) -> List[Dict[str, Any]]:
        """全ての定期タスクを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM recurring_tasks ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update_recurring_task(self, task_id: int, **kwargs) -> bool:
        """定期タスクを更新"""
        if not kwargs:
            return False

        # 更新可能なフィールドを制限
        allowed_fields = {"title", "description", "frequency", "frequency_value", "start_date", "end_date"}
        update_fields = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not update_fields:
            return False

        set_clause = ", ".join([f"{field} = ?" for field in update_fields.keys()])
        values = list(update_fields.values()) + [task_id]

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE recurring_tasks SET {set_clause} WHERE id = ?", values)
            conn.commit()
            return cursor.rowcount > 0

    def delete_recurring_task(self, task_id: int) -> bool:
        """定期タスクを削除（関連するログも削除）"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # 関連するログを削除
            cursor.execute("DELETE FROM recurring_task_logs WHERE recurring_task_id = ?", (task_id,))
            # タスクを削除
            cursor.execute("DELETE FROM recurring_tasks WHERE id = ?", (task_id,))
            conn.commit()
            return cursor.rowcount > 0

    def create_task_log(self, recurring_task_id: int, target_date: date) -> int:
        """定期タスクの実行記録を作成"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO recurring_task_logs (recurring_task_id, target_date)
                VALUES (?, ?)
            """, (recurring_task_id, target_date))
            conn.commit()
            return cursor.lastrowid

    def get_task_log(self, log_id: int) -> Optional[Dict[str, Any]]:
        """指定されたIDのタスクログを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM recurring_task_logs WHERE id = ?", (log_id,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

    def complete_task_log(self, log_id: int, completed_date: date = None) -> bool:
        """タスクログを完了としてマーク"""
        if completed_date is None:
            completed_date = date.today()

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE recurring_task_logs
                SET status = 'completed', completed_date = ?
                WHERE id = ?
            """, (completed_date, log_id))
            conn.commit()
            return cursor.rowcount > 0

    def get_task_logs_by_date_range(self, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        """指定された日付範囲のタスクログを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT rtl.*, rt.title, rt.frequency
                FROM recurring_task_logs rtl
                JOIN recurring_tasks rt ON rtl.recurring_task_id = rt.id
                WHERE rtl.target_date BETWEEN ? AND ?
                ORDER BY rtl.target_date ASC
            """, (start_date, end_date))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_active_recurring_tasks(self, current_date: date = None) -> List[Dict[str, Any]]:
        """指定日時点でアクティブな定期タスクを取得"""
        if current_date is None:
            current_date = date.today()

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM recurring_tasks
                WHERE start_date <= ? AND (end_date IS NULL OR end_date >= ?)
                ORDER BY created_at DESC
            """, (current_date, current_date))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_task_logs_for_task(self, recurring_task_id: int, start_date: date = None, end_date: date = None) -> List[Dict[str, Any]]:
        """特定の定期タスクのログを取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            if start_date and end_date:
                cursor.execute("""
                    SELECT * FROM recurring_task_logs
                    WHERE recurring_task_id = ? AND target_date BETWEEN ? AND ?
                    ORDER BY target_date DESC
                """, (recurring_task_id, start_date, end_date))
            else:
                cursor.execute("""
                    SELECT * FROM recurring_task_logs
                    WHERE recurring_task_id = ?
                    ORDER BY target_date DESC
                """, (recurring_task_id,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def skip_task_log(self, log_id: int) -> bool:
        """タスクログをスキップとしてマーク"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE recurring_task_logs
                SET status = 'skipped'
                WHERE id = ?
            """, (log_id,))
            conn.commit()
            return cursor.rowcount > 0