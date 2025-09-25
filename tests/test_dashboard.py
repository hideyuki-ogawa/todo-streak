import pytest
import tempfile
import os
from datetime import date, timedelta
from src.database import DatabaseManager
from src.task_operations import TaskOperations
from src.recurring_task_operations import RecurringTaskOperations
from src.dashboard import Dashboard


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
def dashboard(temp_db):
    """Dashboardインスタンスを作成"""
    return Dashboard(temp_db)


@pytest.fixture
def sample_data(temp_db):
    """テスト用のサンプルデータを作成"""
    task_ops = TaskOperations(temp_db)
    recurring_ops = RecurringTaskOperations(temp_db)

    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    # 期限付きタスク
    overdue_task_id = task_ops.create_task("期限切れタスク", "urgent", yesterday, 3)
    today_task_id = task_ops.create_task("今日締切タスク", "today", today, 2)
    future_task_id = task_ops.create_task("未来タスク", "future", tomorrow, 1)

    # 定期タスク
    daily_task_id = recurring_ops.create_recurring_task("毎日ランニング", "健康維持", "daily", 1, today - timedelta(days=7))

    # 今日実行すべき定期タスクログを作成
    log_id = recurring_ops.create_task_log(daily_task_id, today)

    return {
        "overdue_task_id": overdue_task_id,
        "today_task_id": today_task_id,
        "future_task_id": future_task_id,
        "daily_task_id": daily_task_id,
        "log_id": log_id
    }


def test_get_todays_tasks(dashboard, sample_data):
    """今日のタスク取得のテスト"""
    todays_tasks = dashboard.get_todays_tasks()

    # 期限切れ、今日締切、定期タスクが含まれることを確認
    assert len(todays_tasks) >= 3

    # タスクタイプが含まれていることを確認
    task_types = [task["task_type"] for task in todays_tasks]
    assert "overdue" in task_types
    assert "due_today" in task_types
    assert "recurring" in task_types


def test_get_overdue_tasks(dashboard, sample_data):
    """期限切れタスク取得のテスト"""
    overdue_tasks = dashboard.get_overdue_tasks()

    # 期限切れタスクが1つ以上あることを確認
    assert len(overdue_tasks) >= 1

    # 期限切れタスクの内容確認
    overdue_task = overdue_tasks[0]
    assert overdue_task["title"] == "期限切れタスク"
    assert overdue_task["task_type"] == "overdue"


def test_get_due_today_tasks(dashboard, sample_data):
    """今日締切タスク取得のテスト"""
    due_today_tasks = dashboard.get_due_today_tasks()

    # 今日締切のタスクが1つ以上あることを確認
    assert len(due_today_tasks) >= 1

    # 今日締切タスクの内容確認
    today_task = due_today_tasks[0]
    assert today_task["title"] == "今日締切タスク"
    assert today_task["task_type"] == "due_today"


def test_get_todays_recurring_tasks(dashboard, sample_data):
    """今日の定期タスク取得のテスト"""
    recurring_tasks = dashboard.get_todays_recurring_tasks()

    # 今日実行すべき定期タスクが1つ以上あることを確認
    assert len(recurring_tasks) >= 1

    # 定期タスクの内容確認
    recurring_task = recurring_tasks[0]
    assert recurring_task["title"] == "毎日ランニング"
    assert recurring_task["task_type"] == "recurring"


def test_priority_sorting(dashboard, sample_data):
    """優先度ソートのテスト"""
    todays_tasks = dashboard.get_todays_tasks()

    # 期限切れが最初に来ることを確認
    first_task = todays_tasks[0]
    assert first_task["task_type"] == "overdue"

    # 同じタイプ内では優先度順（高→低）
    overdue_tasks = [task for task in todays_tasks if task["task_type"] == "overdue"]
    if len(overdue_tasks) > 1:
        for i in range(len(overdue_tasks) - 1):
            assert overdue_tasks[i]["priority"] >= overdue_tasks[i + 1]["priority"]


def test_task_count_summary(dashboard, sample_data):
    """タスク数サマリーのテスト"""
    summary = dashboard.get_task_count_summary()

    # サマリー項目の確認
    assert "overdue_count" in summary
    assert "due_today_count" in summary
    assert "recurring_count" in summary
    assert "total_count" in summary

    # カウントが正しいことを確認
    assert summary["overdue_count"] >= 1
    assert summary["due_today_count"] >= 1
    assert summary["recurring_count"] >= 1
    assert summary["total_count"] >= 3


def test_quick_stats(dashboard, sample_data):
    """クイック統計のテスト"""
    stats = dashboard.get_quick_stats()

    # 統計項目の確認
    assert "total_pending_tasks" in stats
    assert "completion_rate_this_week" in stats
    assert "current_streak" in stats

    # 値が適切な範囲内であることを確認
    assert stats["total_pending_tasks"] >= 0
    assert 0 <= stats["completion_rate_this_week"] <= 1.0
    assert stats["current_streak"] >= 0


def test_empty_dashboard(dashboard):
    """空のダッシュボードのテスト"""
    todays_tasks = dashboard.get_todays_tasks()
    summary = dashboard.get_task_count_summary()

    # 空の場合の動作確認
    assert todays_tasks == []
    assert summary["total_count"] == 0
    assert summary["overdue_count"] == 0


def test_mark_task_completed_from_dashboard(dashboard, sample_data):
    """ダッシュボードからのタスク完了のテスト"""
    todays_tasks = dashboard.get_todays_tasks()
    initial_count = len(todays_tasks)

    # 期限付きタスクを完了
    due_today_task = next((task for task in todays_tasks if task["task_type"] == "due_today"), None)
    if due_today_task:
        success = dashboard.mark_task_completed(due_today_task["id"], due_today_task["task_type"])
        assert success is True

        # 完了後のタスク数が減っていることを確認
        updated_tasks = dashboard.get_due_today_tasks()
        assert len(updated_tasks) == len([task for task in todays_tasks if task["task_type"] == "due_today"]) - 1


def test_mark_recurring_task_completed(dashboard, sample_data):
    """定期タスク完了のテスト"""
    recurring_tasks = dashboard.get_todays_recurring_tasks()

    if recurring_tasks:
        recurring_task = recurring_tasks[0]
        success = dashboard.mark_recurring_task_completed(recurring_task["log_id"])
        assert success is True

        # 完了後の状態確認
        updated_tasks = dashboard.get_todays_recurring_tasks()
        completed_log = next((task for task in updated_tasks if task["log_id"] == recurring_task["log_id"]), None)

        # ログが完了状態になっているか、一覧から除外されていることを確認
        if completed_log:
            assert completed_log["status"] == "completed"