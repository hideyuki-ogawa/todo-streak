import pytest
import tempfile
import os
from datetime import date, datetime
from src.database import DatabaseManager
from src.recurring_task_operations import RecurringTaskOperations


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
def recurring_ops(temp_db):
    """RecurringTaskOperationsインスタンスを作成"""
    return RecurringTaskOperations(temp_db)


def test_create_recurring_task(recurring_ops):
    """定期タスク作成のテスト"""
    task_data = {
        "title": "ランニング",
        "description": "毎日30分のランニング",
        "frequency": "daily",
        "frequency_value": 1,
        "start_date": date(2024, 12, 1)
    }

    task_id = recurring_ops.create_recurring_task(**task_data)

    # タスクIDが返されることを確認
    assert task_id is not None
    assert isinstance(task_id, int)
    assert task_id > 0


def test_get_recurring_task(recurring_ops):
    """定期タスク取得のテスト"""
    # テストタスクを作成
    task_data = {
        "title": "読書",
        "description": "毎日1時間の読書",
        "frequency": "daily",
        "frequency_value": 1,
        "start_date": date(2024, 12, 1),
        "end_date": date(2024, 12, 31)
    }
    task_id = recurring_ops.create_recurring_task(**task_data)

    # タスクを取得
    retrieved_task = recurring_ops.get_recurring_task(task_id)

    # タスクの内容を確認
    assert retrieved_task is not None
    assert retrieved_task["id"] == task_id
    assert retrieved_task["title"] == "読書"
    assert retrieved_task["description"] == "毎日1時間の読書"
    assert retrieved_task["frequency"] == "daily"
    assert retrieved_task["frequency_value"] == 1


def test_get_all_recurring_tasks(recurring_ops):
    """全定期タスク取得のテスト"""
    # 複数のタスクを作成
    task1_id = recurring_ops.create_recurring_task("ランニング", "毎日", "daily", 1, date(2024, 12, 1))
    task2_id = recurring_ops.create_recurring_task("筋トレ", "週3回", "weekly", 1, date(2024, 12, 1))

    # 全タスクを取得
    all_tasks = recurring_ops.get_all_recurring_tasks()

    # タスク数を確認
    assert len(all_tasks) == 2

    # タスクの内容を確認
    task_titles = [task["title"] for task in all_tasks]
    assert "ランニング" in task_titles
    assert "筋トレ" in task_titles


def test_update_recurring_task(recurring_ops):
    """定期タスク更新のテスト"""
    # テストタスクを作成
    task_id = recurring_ops.create_recurring_task("ランニング", "毎日", "daily", 1, date(2024, 12, 1))

    # タスクを更新
    update_data = {
        "title": "ウォーキング",
        "description": "毎日1時間のウォーキング",
        "frequency_value": 2
    }
    success = recurring_ops.update_recurring_task(task_id, **update_data)

    # 更新成功を確認
    assert success is True

    # 更新されたタスクを取得して確認
    updated_task = recurring_ops.get_recurring_task(task_id)
    assert updated_task["title"] == "ウォーキング"
    assert updated_task["description"] == "毎日1時間のウォーキング"
    assert updated_task["frequency_value"] == 2


def test_delete_recurring_task(recurring_ops):
    """定期タスク削除のテスト"""
    # テストタスクを作成
    task_id = recurring_ops.create_recurring_task("削除テスト", "テスト", "daily", 1, date(2024, 12, 1))

    # タスクが存在することを確認
    assert recurring_ops.get_recurring_task(task_id) is not None

    # タスクを削除
    success = recurring_ops.delete_recurring_task(task_id)

    # 削除成功を確認
    assert success is True

    # タスクが削除されたことを確認
    assert recurring_ops.get_recurring_task(task_id) is None


def test_create_task_log(recurring_ops):
    """定期タスクログ作成のテスト"""
    # 定期タスクを作成
    task_id = recurring_ops.create_recurring_task("ランニング", "毎日", "daily", 1, date(2024, 12, 1))

    # ログを作成
    log_id = recurring_ops.create_task_log(task_id, date(2024, 12, 1))

    # ログIDが返されることを確認
    assert log_id is not None
    assert isinstance(log_id, int)
    assert log_id > 0


def test_complete_task_log(recurring_ops):
    """定期タスクログ完了のテスト"""
    # 定期タスクとログを作成
    task_id = recurring_ops.create_recurring_task("ランニング", "毎日", "daily", 1, date(2024, 12, 1))
    log_id = recurring_ops.create_task_log(task_id, date(2024, 12, 1))

    # ログを完了としてマーク
    success = recurring_ops.complete_task_log(log_id)

    # 完了成功を確認
    assert success is True

    # ログの状態を確認
    log = recurring_ops.get_task_log(log_id)
    assert log["status"] == "completed"
    assert log["completed_date"] is not None


def test_get_task_logs_by_date_range(recurring_ops):
    """日付範囲でタスクログ取得のテスト"""
    # 定期タスクを作成
    task_id = recurring_ops.create_recurring_task("ランニング", "毎日", "daily", 1, date(2024, 12, 1))

    # 複数の日付でログを作成
    log1_id = recurring_ops.create_task_log(task_id, date(2024, 12, 1))
    log2_id = recurring_ops.create_task_log(task_id, date(2024, 12, 2))
    log3_id = recurring_ops.create_task_log(task_id, date(2024, 12, 5))

    # 期間を指定してログを取得
    logs_in_range = recurring_ops.get_task_logs_by_date_range(
        start_date=date(2024, 12, 1),
        end_date=date(2024, 12, 3)
    )

    # 結果を確認
    assert len(logs_in_range) == 2  # 12/1と12/2のみ


def test_get_active_recurring_tasks(recurring_ops):
    """アクティブな定期タスク取得のテスト"""
    today = date(2024, 12, 15)

    # 複数のタスクを作成（終了日の有無）
    active_task_id = recurring_ops.create_recurring_task("アクティブタスク", "説明", "daily", 1, date(2024, 12, 1))
    ended_task_id = recurring_ops.create_recurring_task("終了タスク", "説明", "daily", 1, date(2024, 12, 1), date(2024, 12, 10))

    # アクティブなタスクを取得
    active_tasks = recurring_ops.get_active_recurring_tasks(today)

    # 結果を確認
    assert len(active_tasks) == 1
    assert active_tasks[0]["title"] == "アクティブタスク"