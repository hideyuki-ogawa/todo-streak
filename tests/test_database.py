import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from src.database import DatabaseManager


@pytest.fixture
def temp_db():
    """テスト用の一時データベースを作成"""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    temp_file.close()
    db_path = temp_file.name

    yield db_path

    # テスト後にクリーンアップ
    if os.path.exists(db_path):
        os.unlink(db_path)


def test_database_initialization(temp_db):
    """データベースの初期化テスト"""
    db = DatabaseManager(temp_db)

    # データベースファイルが作成されているか確認
    assert os.path.exists(temp_db)

    # テーブルが正しく作成されているか確認
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # tasksテーブルの存在確認
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
        assert cursor.fetchone() is not None

        # recurring_tasksテーブルの存在確認
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='recurring_tasks'")
        assert cursor.fetchone() is not None

        # recurring_task_logsテーブルの存在確認
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='recurring_task_logs'")
        assert cursor.fetchone() is not None


def test_database_connection(temp_db):
    """データベース接続テスト"""
    db = DatabaseManager(temp_db)

    # 接続が正常に取得できるか確認
    conn = db.get_connection()
    assert conn is not None
    assert isinstance(conn, sqlite3.Connection)

    # row_factoryが設定されているか確認
    assert conn.row_factory == sqlite3.Row

    conn.close()