import pytest
import tempfile
import os
from datetime import date, timedelta
from src.database import DatabaseManager
from src.recurring_task_operations import RecurringTaskOperations
from src.streak_calculator import StreakCalculator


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
def streak_calc(temp_db):
    """StreakCalculatorインスタンスを作成"""
    return StreakCalculator(temp_db)


@pytest.fixture
def sample_task_with_logs(temp_db):
    """サンプルの定期タスクとログを作成"""
    recurring_ops = RecurringTaskOperations(temp_db)

    # 毎日のタスクを作成
    task_id = recurring_ops.create_recurring_task(
        "ランニング", "毎日30分", "daily", 1, date(2024, 12, 1)
    )

    # 連続する完了ログを作成
    base_date = date(2024, 12, 1)
    log_ids = []

    # 12/1-12/5: 連続完了（ストリーク5）
    for i in range(5):
        target_date = base_date + timedelta(days=i)
        log_id = recurring_ops.create_task_log(task_id, target_date)
        recurring_ops.complete_task_log(log_id, target_date)
        log_ids.append(log_id)

    # 12/6: スキップ（ストリーク途切れる）
    skip_date = base_date + timedelta(days=5)
    skip_log_id = recurring_ops.create_task_log(task_id, skip_date)
    recurring_ops.skip_task_log(skip_log_id)
    log_ids.append(skip_log_id)

    # 12/7-12/9: 再び連続完了（ストリーク3）
    for i in range(6, 9):
        target_date = base_date + timedelta(days=i)
        log_id = recurring_ops.create_task_log(task_id, target_date)
        recurring_ops.complete_task_log(log_id, target_date)
        log_ids.append(log_id)

    return task_id, log_ids


def test_calculate_current_streak(streak_calc, sample_task_with_logs):
    """現在のストリーク計算のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 12/9時点での現在のストリーク
    current_streak = streak_calc.calculate_current_streak(task_id, date(2024, 12, 9))

    # 12/7-12/9の3日間連続完了
    assert current_streak == 3


def test_calculate_longest_streak(streak_calc, sample_task_with_logs):
    """最長ストリーク計算のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 最長ストリーク
    longest_streak = streak_calc.calculate_longest_streak(task_id)

    # 12/1-12/5の5日間が最長
    assert longest_streak == 5


def test_calculate_completion_rate(streak_calc, sample_task_with_logs):
    """達成率計算のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 12月1日-9日の達成率
    start_date = date(2024, 12, 1)
    end_date = date(2024, 12, 9)

    completion_rate = streak_calc.calculate_completion_rate(task_id, start_date, end_date)

    # 9日中8日完了（12/6がスキップ）= 8/9 ≈ 0.889
    assert abs(completion_rate - 0.889) < 0.01


def test_get_streak_history(streak_calc, sample_task_with_logs):
    """ストリーク履歴取得のテスト"""
    task_id, log_ids = sample_task_with_logs

    # ストリーク履歴を取得
    history = streak_calc.get_streak_history(task_id)

    # 2つのストリーク期間があるはず
    assert len(history) == 2

    # 最初のストリーク: 12/1-12/5 (5日間)
    first_streak = history[0]
    assert first_streak["start_date"] == date(2024, 12, 1)
    assert first_streak["end_date"] == date(2024, 12, 5)
    assert first_streak["length"] == 5

    # 2番目のストリーク: 12/7-12/9 (3日間)
    second_streak = history[1]
    assert second_streak["start_date"] == date(2024, 12, 7)
    assert second_streak["end_date"] == date(2024, 12, 9)
    assert second_streak["length"] == 3


def test_get_monthly_stats(streak_calc, sample_task_with_logs):
    """月間統計取得のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 2024年12月の統計
    stats = streak_calc.get_monthly_stats(task_id, 2024, 12)

    # 統計内容を確認
    assert stats["total_days"] == 9  # ログがある日数
    assert stats["completed_days"] == 8  # 完了した日数
    assert stats["skipped_days"] == 1   # スキップした日数
    assert stats["completion_rate"] == 8/9  # 達成率
    assert stats["current_streak"] == 3  # 現在のストリーク
    assert stats["longest_streak"] == 5  # 最長ストリーク


def test_is_streak_broken(streak_calc, sample_task_with_logs):
    """ストリーク途切れ判定のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 12/5時点ではストリーク継続中
    assert not streak_calc.is_streak_broken(task_id, date(2024, 12, 5))

    # 12/6でスキップしたのでストリーク途切れ
    assert streak_calc.is_streak_broken(task_id, date(2024, 12, 6))


def test_get_calendar_data(streak_calc, sample_task_with_logs):
    """カレンダーデータ取得のテスト"""
    task_id, log_ids = sample_task_with_logs

    # 2024年12月のカレンダーデータ
    calendar_data = streak_calc.get_calendar_data(task_id, 2024, 12)

    # 完了日が正しく設定されているか確認
    assert calendar_data[date(2024, 12, 1)] == "completed"
    assert calendar_data[date(2024, 12, 2)] == "completed"
    assert calendar_data[date(2024, 12, 6)] == "skipped"
    assert calendar_data[date(2024, 12, 7)] == "completed"

    # ログがない日は None
    assert calendar_data.get(date(2024, 12, 10)) is None


def test_empty_task_streak(streak_calc):
    """ログがないタスクのストリーク計算テスト"""
    # 空のタスクを作成
    recurring_ops = RecurringTaskOperations(streak_calc.db.db_path)
    task_id = recurring_ops.create_recurring_task("空タスク", "", "daily", 1, date.today())

    # ストリークは0のはず
    assert streak_calc.calculate_current_streak(task_id) == 0
    assert streak_calc.calculate_longest_streak(task_id) == 0

    # 達成率は0
    start_date = date.today()
    end_date = date.today()
    assert streak_calc.calculate_completion_rate(task_id, start_date, end_date) == 0.0