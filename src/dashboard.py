from datetime import date, timedelta
from typing import List, Dict, Any
try:
    from .task_operations import TaskOperations
    from .recurring_task_operations import RecurringTaskOperations
    from .streak_calculator import StreakCalculator
except ImportError:
    from task_operations import TaskOperations
    from recurring_task_operations import RecurringTaskOperations
    from streak_calculator import StreakCalculator


class Dashboard:
    def __init__(self, db_path: str = "tasks.db"):
        self.task_ops = TaskOperations(db_path)
        self.recurring_ops = RecurringTaskOperations(db_path)
        self.streak_calc = StreakCalculator(db_path)

    def get_todays_tasks(self) -> List[Dict[str, Any]]:
        """今日のタスク統合表示用データを取得"""
        todays_tasks = []

        # 期限切れタスクを取得
        overdue_tasks = self.get_overdue_tasks()
        todays_tasks.extend(overdue_tasks)

        # 今日締切のタスクを取得
        due_today_tasks = self.get_due_today_tasks()
        todays_tasks.extend(due_today_tasks)

        # 今日の定期タスクを取得
        recurring_tasks = self.get_todays_recurring_tasks()
        todays_tasks.extend(recurring_tasks)

        # 優先度でソート（期限切れ → 今日締切 → 定期タスク の順、同種類内では優先度高→低）
        return self._sort_tasks_by_priority(todays_tasks)

    def get_overdue_tasks(self) -> List[Dict[str, Any]]:
        """期限切れタスクを取得"""
        overdue_tasks = self.task_ops.get_overdue_tasks()

        for task in overdue_tasks:
            task["task_type"] = "overdue"
            task["urgency_level"] = 1  # 最高緊急度

        return overdue_tasks

    def get_due_today_tasks(self) -> List[Dict[str, Any]]:
        """今日締切のタスクを取得"""
        today = date.today()
        due_today_tasks = self.task_ops.get_tasks_by_due_date_range(today, today)

        # 未完了のもののみフィルター
        pending_tasks = [task for task in due_today_tasks if task["status"] == "pending"]

        for task in pending_tasks:
            task["task_type"] = "due_today"
            task["urgency_level"] = 2  # 高緊急度

        return pending_tasks

    def get_todays_recurring_tasks(self) -> List[Dict[str, Any]]:
        """今日実行すべき定期タスクを取得"""
        today = date.today()
        active_recurring_tasks = self.recurring_ops.get_active_recurring_tasks(today)
        todays_recurring = []

        for task in active_recurring_tasks:
            # 今日のログがあるかチェック
            logs = self.recurring_ops.get_task_logs_for_task(
                task['id'],
                start_date=today,
                end_date=today
            )

            if logs:
                log = logs[0]
                if log['status'] == 'pending':
                    task_data = dict(task)
                    task_data["task_type"] = "recurring"
                    task_data["urgency_level"] = 3  # 中緊急度
                    task_data["log_id"] = log['id']
                    task_data["status"] = log['status']
                    todays_recurring.append(task_data)
            else:
                # 今日のログがない場合、新しくログを作成
                log_id = self.recurring_ops.create_task_log(task['id'], today)
                task_data = dict(task)
                task_data["task_type"] = "recurring"
                task_data["urgency_level"] = 3
                task_data["log_id"] = log_id
                task_data["status"] = "pending"
                todays_recurring.append(task_data)

        return todays_recurring

    def get_task_count_summary(self) -> Dict[str, int]:
        """タスク数サマリーを取得"""
        overdue_count = len(self.get_overdue_tasks())
        due_today_count = len(self.get_due_today_tasks())
        recurring_count = len(self.get_todays_recurring_tasks())

        return {
            "overdue_count": overdue_count,
            "due_today_count": due_today_count,
            "recurring_count": recurring_count,
            "total_count": overdue_count + due_today_count + recurring_count
        }

    def get_quick_stats(self) -> Dict[str, Any]:
        """クイック統計を取得"""
        # 未完了タスクの総数
        all_pending_tasks = self.task_ops.get_tasks_by_status("pending")
        total_pending = len(all_pending_tasks)

        # 今週の完了率（簡易版）
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = today

        week_tasks = self.task_ops.get_tasks_by_due_date_range(week_start, week_end)
        week_completed = len([task for task in week_tasks if task["status"] == "completed"])
        week_total = len(week_tasks)
        completion_rate = week_completed / week_total if week_total > 0 else 0.0

        # 現在のストリーク（最初の定期タスクから取得）
        active_recurring = self.recurring_ops.get_active_recurring_tasks()
        current_streak = 0
        if active_recurring:
            first_task = active_recurring[0]
            current_streak = self.streak_calc.calculate_current_streak(first_task["id"])

        return {
            "total_pending_tasks": total_pending,
            "completion_rate_this_week": completion_rate,
            "current_streak": current_streak
        }

    def mark_task_completed(self, task_id: int, task_type: str) -> bool:
        """ダッシュボードからタスクを完了としてマーク"""
        if task_type in ["overdue", "due_today"]:
            return self.task_ops.mark_task_completed(task_id)
        return False

    def mark_recurring_task_completed(self, log_id: int) -> bool:
        """定期タスクを完了としてマーク"""
        return self.recurring_ops.complete_task_log(log_id)

    def _sort_tasks_by_priority(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """タスクを優先度でソート"""
        def sort_key(task):
            # 緊急度レベル（低いほど優先）、優先度（高いほど優先）
            urgency = task.get("urgency_level", 4)
            priority = task.get("priority", 1)
            return (urgency, -priority)  # 優先度は降順（高→低）

        return sorted(tasks, key=sort_key)