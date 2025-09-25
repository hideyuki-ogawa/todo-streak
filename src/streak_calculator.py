from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict
try:
    from .database import DatabaseManager
    from .recurring_task_operations import RecurringTaskOperations
except ImportError:
    from database import DatabaseManager
    from recurring_task_operations import RecurringTaskOperations


class StreakCalculator:
    def __init__(self, db_path: str = "tasks.db"):
        self.db = DatabaseManager(db_path)
        self.recurring_ops = RecurringTaskOperations(db_path)

    def calculate_current_streak(self, recurring_task_id: int, current_date: date = None) -> int:
        """現在のストリークを計算"""
        if current_date is None:
            current_date = date.today()

        # 指定日から過去に向かってログを取得
        logs = self._get_logs_until_date(recurring_task_id, current_date)

        if not logs:
            return 0

        # 最新の日から連続完了をカウント
        streak = 0
        for log in logs:
            if log["status"] == "completed":
                streak += 1
            else:
                break

        return streak

    def calculate_longest_streak(self, recurring_task_id: int) -> int:
        """最長ストリークを計算"""
        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id)

        if not logs:
            return 0

        # 日付順にソート
        logs.sort(key=lambda x: x["target_date"])

        max_streak = 0
        current_streak = 0

        for log in logs:
            if log["status"] == "completed":
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0

        return max_streak

    def calculate_completion_rate(self, recurring_task_id: int, start_date: date, end_date: date) -> float:
        """指定期間の達成率を計算"""
        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id, start_date, end_date)

        if not logs:
            return 0.0

        total_logs = len(logs)
        completed_logs = len([log for log in logs if log["status"] == "completed"])

        return completed_logs / total_logs

    def get_streak_history(self, recurring_task_id: int) -> List[Dict[str, Any]]:
        """ストリーク履歴を取得"""
        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id)

        if not logs:
            return []

        # 日付順にソート
        logs.sort(key=lambda x: x["target_date"])

        streaks = []
        current_streak_start = None
        current_streak_length = 0

        for log in logs:
            log_date = self._parse_date(log["target_date"])

            if log["status"] == "completed":
                if current_streak_start is None:
                    current_streak_start = log_date
                current_streak_length += 1
            else:
                # ストリークが途切れた
                if current_streak_start is not None and current_streak_length > 0:
                    streaks.append({
                        "start_date": current_streak_start,
                        "end_date": log_date - timedelta(days=1),
                        "length": current_streak_length
                    })
                current_streak_start = None
                current_streak_length = 0

        # 最後のストリークが進行中の場合
        if current_streak_start is not None and current_streak_length > 0:
            last_log_date = self._parse_date(logs[-1]["target_date"])
            streaks.append({
                "start_date": current_streak_start,
                "end_date": last_log_date,
                "length": current_streak_length
            })

        return streaks

    def get_monthly_stats(self, recurring_task_id: int, year: int, month: int) -> Dict[str, Any]:
        """月間統計を取得"""
        # 月の最初と最後の日を計算
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)

        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id, start_date, end_date)

        total_days = len(logs)
        completed_days = len([log for log in logs if log["status"] == "completed"])
        skipped_days = len([log for log in logs if log["status"] == "skipped"])

        completion_rate = completed_days / total_days if total_days > 0 else 0.0

        # 月末時点でのストリーク
        current_streak = self.calculate_current_streak(recurring_task_id, end_date)
        longest_streak = self.calculate_longest_streak(recurring_task_id)

        return {
            "total_days": total_days,
            "completed_days": completed_days,
            "skipped_days": skipped_days,
            "completion_rate": completion_rate,
            "current_streak": current_streak,
            "longest_streak": longest_streak
        }

    def is_streak_broken(self, recurring_task_id: int, check_date: date) -> bool:
        """指定日にストリークが途切れているかチェック"""
        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id)

        for log in logs:
            log_date = self._parse_date(log["target_date"])
            if log_date == check_date:
                return log["status"] != "completed"

        return False  # ログがない場合は途切れていないとみなす

    def get_calendar_data(self, recurring_task_id: int, year: int, month: int) -> Dict[date, str]:
        """カレンダー表示用のデータを取得"""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)

        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id, start_date, end_date)

        calendar_data = {}
        for log in logs:
            log_date = self._parse_date(log["target_date"])
            calendar_data[log_date] = log["status"]

        return calendar_data

    def get_weekly_completion_pattern(self, recurring_task_id: int) -> Dict[str, float]:
        """曜日別の完了パターンを取得"""
        logs = self.recurring_ops.get_task_logs_for_task(recurring_task_id)

        weekday_stats = defaultdict(lambda: {"total": 0, "completed": 0})
        weekday_names = ["月", "火", "水", "木", "金", "土", "日"]

        for log in logs:
            log_date = self._parse_date(log["target_date"])
            weekday = log_date.weekday()  # 0=Monday, 6=Sunday

            weekday_stats[weekday]["total"] += 1
            if log["status"] == "completed":
                weekday_stats[weekday]["completed"] += 1

        # 完了率を計算
        pattern = {}
        for i in range(7):
            if weekday_stats[i]["total"] > 0:
                completion_rate = weekday_stats[i]["completed"] / weekday_stats[i]["total"]
            else:
                completion_rate = 0.0
            pattern[weekday_names[i]] = completion_rate

        return pattern

    def _get_logs_until_date(self, recurring_task_id: int, until_date: date) -> List[Dict[str, Any]]:
        """指定日まで（包含）のログを日付降順で取得"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM recurring_task_logs
                WHERE recurring_task_id = ? AND target_date <= ?
                ORDER BY target_date DESC
            """, (recurring_task_id, until_date))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def _parse_date(self, date_string: str) -> date:
        """日付文字列をdateオブジェクトに変換"""
        if isinstance(date_string, str):
            return date.fromisoformat(date_string)
        return date_string