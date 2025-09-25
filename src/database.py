import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional


class DatabaseManager:
    def __init__(self, db_path: str = "tasks.db"):
        self.db_path = db_path
        self.init_database()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """データベースとテーブルを初期化"""
        with self.get_connection() as conn:
            # 期限付きタスクテーブル
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    due_date DATE NOT NULL,
                    priority INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP
                )
            """)

            # 定期タスクテーブル
            conn.execute("""
                CREATE TABLE IF NOT EXISTS recurring_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    frequency TEXT NOT NULL,
                    frequency_value INTEGER DEFAULT 1,
                    start_date DATE NOT NULL,
                    end_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 定期タスク実行記録テーブル
            conn.execute("""
                CREATE TABLE IF NOT EXISTS recurring_task_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recurring_task_id INTEGER NOT NULL,
                    target_date DATE NOT NULL,
                    completed_date DATE,
                    status TEXT DEFAULT 'pending',
                    FOREIGN KEY (recurring_task_id) REFERENCES recurring_tasks (id)
                )
            """)

            conn.commit()