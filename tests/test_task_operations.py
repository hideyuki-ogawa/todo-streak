import pytest
import tempfile
import os
from datetime import date, datetime
from src.database import DatabaseManager
from src.task_operations import TaskOperations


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


@pytest.fixture
def task_ops(temp_db):
    """TaskOperationsインスタンスを作成"""
    return TaskOperations(temp_db)


def test_create_task(task_ops):
    """タスク作成のテスト"""
    task_data = {
        "title": "テストタスク",
        "description": "テスト用の説明",
        "due_date": date(2024, 12, 31),
        "priority": 2
    }

    task_id = task_ops.create_task(**task_data)

    # タスクIDが返されることを確認
    assert task_id is not None
    assert isinstance(task_id, int)
    assert task_id > 0


def test_get_task(task_ops):
    """タスク取得のテスト"""
    # テストタスクを作成
    task_data = {
        "title": "取得テスト",
        "description": "取得テスト用",
        "due_date": date(2024, 12, 31),
        "priority": 1
    }
    task_id = task_ops.create_task(**task_data)

    # タスクを取得
    retrieved_task = task_ops.get_task(task_id)

    # タスクの内容を確認
    assert retrieved_task is not None
    assert retrieved_task["id"] == task_id
    assert retrieved_task["title"] == "取得テスト"
    assert retrieved_task["description"] == "取得テスト用"
    assert retrieved_task["priority"] == 1
    assert retrieved_task["status"] == "pending"


def test_get_all_tasks(task_ops):
    """全タスク取得のテスト"""
    # 複数のタスクを作成
    task1_id = task_ops.create_task("タスク1", "説明1", date(2024, 12, 25), 1)
    task2_id = task_ops.create_task("タスク2", "説明2", date(2024, 12, 30), 3)

    # 全タスクを取得
    all_tasks = task_ops.get_all_tasks()

    # タスク数を確認
    assert len(all_tasks) == 2

    # タスクの内容を確認
    task_titles = [task["title"] for task in all_tasks]
    assert "タスク1" in task_titles
    assert "タスク2" in task_titles


def test_update_task(task_ops):
    """タスク更新のテスト"""
    # テストタスクを作成
    task_id = task_ops.create_task("更新前", "更新前の説明", date(2024, 12, 31), 1)

    # タスクを更新
    update_data = {
        "title": "更新後",
        "description": "更新後の説明",
        "priority": 3,
        "status": "completed"
    }
    success = task_ops.update_task(task_id, **update_data)

    # 更新成功を確認
    assert success is True

    # 更新されたタスクを取得して確認
    updated_task = task_ops.get_task(task_id)
    assert updated_task["title"] == "更新後"
    assert updated_task["description"] == "更新後の説明"
    assert updated_task["priority"] == 3
    assert updated_task["status"] == "completed"


def test_delete_task(task_ops):
    """タスク削除のテスト"""
    # テストタスクを作成
    task_id = task_ops.create_task("削除テスト", "削除用", date(2024, 12, 31), 1)

    # タスクが存在することを確認
    assert task_ops.get_task(task_id) is not None

    # タスクを削除
    success = task_ops.delete_task(task_id)

    # 削除成功を確認
    assert success is True

    # タスクが削除されたことを確認
    assert task_ops.get_task(task_id) is None


def test_get_tasks_by_status(task_ops):
    """ステータス別タスク取得のテスト"""
    # 異なるステータスのタスクを作成
    task1_id = task_ops.create_task("未完了タスク", "説明", date(2024, 12, 31), 1)
    task2_id = task_ops.create_task("完了タスク", "説明", date(2024, 12, 31), 1)

    # 1つのタスクを完了に変更
    task_ops.update_task(task2_id, status="completed")

    # ステータス別に取得
    pending_tasks = task_ops.get_tasks_by_status("pending")
    completed_tasks = task_ops.get_tasks_by_status("completed")

    # 結果を確認
    assert len(pending_tasks) == 1
    assert len(completed_tasks) == 1
    assert pending_tasks[0]["title"] == "未完了タスク"
    assert completed_tasks[0]["title"] == "完了タスク"


def test_get_tasks_by_due_date_range(task_ops):
    """期限日範囲でタスク取得のテスト"""
    # 異なる期限日のタスクを作成
    task_ops.create_task("今日のタスク", "説明", date(2024, 12, 25), 1)
    task_ops.create_task("明日のタスク", "説明", date(2024, 12, 26), 1)
    task_ops.create_task("来月のタスク", "説明", date(2025, 1, 15), 1)

    # 期限日範囲でタスクを取得
    tasks_in_range = task_ops.get_tasks_by_due_date_range(
        start_date=date(2024, 12, 25),
        end_date=date(2024, 12, 26)
    )

    # 結果を確認
    assert len(tasks_in_range) == 2
    task_titles = [task["title"] for task in tasks_in_range]
    assert "今日のタスク" in task_titles
    assert "明日のタスク" in task_titles
    assert "来月のタスク" not in task_titles