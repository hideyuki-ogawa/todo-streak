import streamlit as st
from datetime import datetime, date
from task_operations import TaskOperations
from recurring_task_operations import RecurringTaskOperations
from streak_calculator import StreakCalculator
from dashboard import Dashboard

def create_task_form(task_ops: TaskOperations):
    """期限付きタスクの作成フォーム"""
    with st.form("new_task_form"):
        st.subheader("新しいタスクを追加")

        title = st.text_input("タスクタイトル", placeholder="例：プレゼン資料作成")
        description = st.text_area("説明（任意）", placeholder="詳細な説明を入力してください")
        due_date = st.date_input("期限日", value=date.today())
        priority = st.selectbox("優先度", [1, 2, 3], format_func=lambda x: ["低", "中", "高"][x-1])

        submitted = st.form_submit_button("タスクを追加")

        if submitted:
            if title:
                task_id = task_ops.create_task(title, description, due_date, priority)
                st.success(f"タスク「{title}」を追加しました！（ID: {task_id}）")
            else:
                st.error("タスクタイトルは必須です。")

def display_task_list(task_ops: TaskOperations):
    """期限付きタスクの一覧表示"""
    st.subheader("📋 タスク一覧")

    # タスクを取得
    all_tasks = task_ops.get_all_tasks()

    if not all_tasks:
        st.info("まだタスクがありません。上記のフォームから新しいタスクを追加してください。")
        return

    # ステータス別でタブ表示
    tab1, tab2, tab3 = st.tabs(["未完了", "完了済み", "すべて"])

    with tab1:
        pending_tasks = [t for t in all_tasks if t["status"] == "pending"]
        display_tasks(pending_tasks, task_ops, show_actions=True, tab_key="pending")

    with tab2:
        completed_tasks = [t for t in all_tasks if t["status"] == "completed"]
        display_tasks(completed_tasks, task_ops, show_actions=False, tab_key="completed")

    with tab3:
        display_tasks(all_tasks, task_ops, show_actions=True, tab_key="all")

def display_tasks(tasks, task_ops: TaskOperations, show_actions=True, tab_key=""):
    """タスクリストの表示"""
    if not tasks:
        st.info("該当するタスクがありません。")
        return

    today = date.today()

    for task in tasks:
        # 期限切れ判定
        task_due_date = datetime.strptime(task["due_date"], "%Y-%m-%d").date()
        is_overdue = task_due_date < today and task["status"] != "completed"

        # 優先度による色分け
        priority_colors = {1: "🟢", 2: "🟡", 3: "🔴"}
        priority_names = {1: "低", 2: "中", 3: "高"}

        # タスクカード表示
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                # タイトル表示（期限切れなら警告）
                if is_overdue:
                    st.error(f"⚠️ **{task['title']}** (期限切れ)")
                else:
                    st.write(f"**{task['title']}**")

                if task["description"]:
                    st.write(f"　{task['description']}")

                # 期限日と優先度
                st.write(f"📅 期限: {task['due_date']} | "
                        f"{priority_colors[task['priority']]} 優先度: {priority_names[task['priority']]}")

            with col2:
                # ステータス表示
                if task["status"] == "completed":
                    st.success("✅ 完了")
                else:
                    st.write("⏳ 未完了")

            with col3:
                if show_actions and task["status"] != "completed":
                    if st.button("完了", key=f"complete_{tab_key}_{task['id']}"):
                        task_ops.mark_task_completed(task['id'])
                        st.rerun()

                if st.button("削除", key=f"delete_{tab_key}_{task['id']}", type="secondary"):
                    task_ops.delete_task(task['id'])
                    st.rerun()

            st.divider()

def create_recurring_task_form(recurring_ops: RecurringTaskOperations):
    """定期タスクの作成フォーム"""
    with st.form("new_recurring_task_form"):
        st.subheader("新しい定期タスクを追加")

        title = st.text_input("タスクタイトル", placeholder="例：ランニング")
        description = st.text_area("説明（任意）", placeholder="詳細な説明を入力してください")

        col1, col2 = st.columns(2)
        with col1:
            frequency = st.selectbox("頻度", ["daily", "weekly", "monthly"],
                                   format_func=lambda x: {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}[x])
        with col2:
            frequency_value = st.number_input("間隔", min_value=1, value=1,
                                            help="例：2なら2日おき、2週おきなど")

        col3, col4 = st.columns(2)
        with col3:
            start_date = st.date_input("開始日", value=date.today())
        with col4:
            has_end_date = st.checkbox("終了日を設定")
            end_date = None
            if has_end_date:
                end_date = st.date_input("終了日", value=date.today())

        submitted = st.form_submit_button("定期タスクを追加")

        if submitted:
            if title:
                task_id = recurring_ops.create_recurring_task(title, description, frequency, frequency_value, start_date, end_date)
                frequency_text = {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}[frequency]
                interval_text = f"{frequency_value}{'日' if frequency == 'daily' else '週' if frequency == 'weekly' else '月'}おき" if frequency_value > 1 else ""
                st.success(f"定期タスク「{title}」を追加しました！（{frequency_text}{interval_text}） ID: {task_id}")
            else:
                st.error("タスクタイトルは必須です。")

def display_recurring_task_list(recurring_ops: RecurringTaskOperations, streak_calc: StreakCalculator):
    """定期タスクの一覧表示"""
    st.subheader("📋 定期タスク一覧")

    # アクティブな定期タスクを取得
    active_tasks = recurring_ops.get_active_recurring_tasks()

    if not active_tasks:
        st.info("まだ定期タスクがありません。上記のフォームから新しい定期タスクを追加してください。")
        return

    for task in active_tasks:
        # 頻度表示
        frequency_text = {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}[task["frequency"]]
        interval_text = f"{task['frequency_value']}{'日' if task['frequency'] == 'daily' else '週' if task['frequency'] == 'weekly' else '月'}おき" if task['frequency_value'] > 1 else ""

        # ストリーク計算
        current_streak = streak_calc.calculate_current_streak(task['id'])
        longest_streak = streak_calc.calculate_longest_streak(task['id'])

        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])

            with col1:
                st.write(f"**{task['title']}**")
                if task["description"]:
                    st.write(f"　{task['description']}")
                st.write(f"📅 開始日: {task['start_date']} | 🔄 {frequency_text}{interval_text}")
                if task["end_date"]:
                    st.write(f"📅 終了日: {task['end_date']}")

                # ストリーク表示
                st.write(f"🔥 現在のストリーク: **{current_streak}日** | 🏆 最長記録: **{longest_streak}日**")

            with col2:
                # 今日のタスク用ボタン
                today = date.today()
                if st.button("今日実行", key=f"do_today_{task['id']}", type="primary"):
                    log_id = recurring_ops.create_task_log(task['id'], today)
                    recurring_ops.complete_task_log(log_id, today)
                    st.success("今日のタスクを完了しました！")
                    st.rerun()

                # 詳細ボタン
                if st.button("詳細表示", key=f"detail_{task['id']}"):
                    st.session_state[f"show_detail_{task['id']}"] = not st.session_state.get(f"show_detail_{task['id']}", False)

            with col3:
                if st.button("削除", key=f"delete_recurring_{task['id']}", type="secondary"):
                    recurring_ops.delete_recurring_task(task['id'])
                    st.rerun()

            # 詳細表示
            if st.session_state.get(f"show_detail_{task['id']}", False):
                show_task_details(task, streak_calc)

            # 最近の実行履歴を表示（簡易版）
            recent_logs = recurring_ops.get_task_logs_for_task(
                task['id'],
                start_date=date.today().replace(day=1),  # 今月の始まり
                end_date=today
            )

            if recent_logs:
                completed_count = len([log for log in recent_logs if log['status'] == 'completed'])
                total_count = len(recent_logs)
                completion_rate = (completed_count / total_count) * 100
                st.write(f"📊 今月の実行状況: {completed_count}/{total_count} 回完了 ({completion_rate:.1f}%)")

            st.divider()

def show_task_details(task, streak_calc: StreakCalculator):
    """タスクの詳細統計を表示"""
    task_id = task['id']
    today = date.today()

    # 月間統計
    current_month_stats = streak_calc.get_monthly_stats(task_id, today.year, today.month)

    # タブで詳細情報を表示
    detail_tab1, detail_tab2, detail_tab3 = st.tabs(["📊 統計", "🔥 ストリーク履歴", "📅 カレンダー"])

    with detail_tab1:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("今月実行日数", current_month_stats['completed_days'])
        with col2:
            st.metric("今月達成率", f"{current_month_stats['completion_rate']:.1%}")
        with col3:
            st.metric("現在ストリーク", f"{current_month_stats['current_streak']}日")
        with col4:
            st.metric("最長ストリーク", f"{current_month_stats['longest_streak']}日")

        # 曜日別パターン
        st.subheader("📈 曜日別完了パターン")
        weekly_pattern = streak_calc.get_weekly_completion_pattern(task_id)

        chart_data = []
        for weekday, rate in weekly_pattern.items():
            chart_data.append({"曜日": weekday, "完了率": rate})

        if chart_data:
            st.bar_chart(data=chart_data, x="曜日", y="完了率")

    with detail_tab2:
        st.subheader("🔥 ストリーク履歴")
        streak_history = streak_calc.get_streak_history(task_id)

        if streak_history:
            for i, streak in enumerate(streak_history, 1):
                st.write(f"**ストリーク {i}**: {streak['start_date']} 〜 {streak['end_date']} ({streak['length']}日間)")
        else:
            st.info("まだストリーク履歴がありません。")

    with detail_tab3:
        st.subheader("📅 今月のカレンダー")
        calendar_data = streak_calc.get_calendar_data(task_id, today.year, today.month)

        if calendar_data:
            # カレンダー風表示（簡易版）
            for day, status in sorted(calendar_data.items()):
                status_emoji = {"completed": "✅", "skipped": "❌", "pending": "⏳"}.get(status, "❓")
                st.write(f"{day.strftime('%m/%d (%a)')}: {status_emoji} {status}")
        else:
            st.info("今月の実行記録がありません。")

def display_dashboard(dashboard: Dashboard):
    """統合ダッシュボードを表示"""
    st.header("🎯 今日のタスク")

    # クイック統計
    stats = dashboard.get_quick_stats()
    summary = dashboard.get_task_count_summary()

    # サマリーカード
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("未完了タスク", stats["total_pending_tasks"])
    with col2:
        st.metric("今日のタスク", summary["total_count"])
    with col3:
        st.metric("今週完了率", f"{stats['completion_rate_this_week']:.1%}")
    with col4:
        st.metric("現在ストリーク", f"{stats['current_streak']}日")

    st.divider()

    # クイック追加セクション
    st.header("➕ クイック追加")
    display_quick_add_forms()

    st.divider()

    # 今日のタスク一覧
    todays_tasks = dashboard.get_todays_tasks()

    if not todays_tasks:
        st.success("🎉 今日のタスクはすべて完了しました！")
        return

    st.subheader("📋 実行待ちタスク")

    # タスクを優先度別にグループ表示
    overdue_tasks = [t for t in todays_tasks if t["task_type"] == "overdue"]
    due_today_tasks = [t for t in todays_tasks if t["task_type"] == "due_today"]
    recurring_tasks = [t for t in todays_tasks if t["task_type"] == "recurring"]

    # 期限切れタスク（最優先）
    if overdue_tasks:
        st.error("⚠️ 期限切れタスク")
        for task in overdue_tasks:
            display_dashboard_task(task, dashboard)

    # 今日締切タスク
    if due_today_tasks:
        st.warning("📅 今日締切のタスク")
        for task in due_today_tasks:
            display_dashboard_task(task, dashboard)

    # 定期タスク
    if recurring_tasks:
        st.info("🔄 今日実行すべき定期タスク")
        for task in recurring_tasks:
            display_dashboard_task(task, dashboard)

def display_dashboard_task(task: dict, dashboard: Dashboard):
    """ダッシュボード用タスク表示"""
    with st.container():
        col1, col2, col3 = st.columns([4, 1, 1])

        with col1:
            # タスクタイトルと詳細
            priority_emoji = {1: "🟢", 2: "🟡", 3: "🔴"}
            priority_name = {1: "低", 2: "中", 3: "高"}

            if task["task_type"] == "recurring":
                st.write(f"**{task['title']}**")
                if task.get("description"):
                    st.write(f"　{task['description']}")
                frequency_text = {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}[task["frequency"]]
                st.write(f"🔄 {frequency_text}")
            else:
                priority = task.get("priority", 1)
                st.write(f"{priority_emoji[priority]} **{task['title']}**")
                if task.get("description"):
                    st.write(f"　{task['description']}")
                st.write(f"📅 期限: {task['due_date']} | 優先度: {priority_name[priority]}")

        with col2:
            # ステータス表示
            if task["task_type"] == "recurring":
                st.write("🔄 定期")
            elif task["task_type"] == "overdue":
                st.error("⚠️ 期限切れ")
            else:
                st.write("📅 今日締切")

        with col3:
            # アクションボタン
            if task["task_type"] == "recurring":
                if st.button("完了", key=f"complete_dash_{task['log_id']}", type="primary"):
                    dashboard.mark_recurring_task_completed(task["log_id"])
                    st.rerun()
            else:
                if st.button("完了", key=f"complete_dash_{task['id']}", type="primary"):
                    dashboard.mark_task_completed(task["id"], task["task_type"])
                    st.rerun()

        st.divider()

def display_quick_add_forms():
    """ダッシュボード用クイック追加フォーム"""
    # タスクタイプ選択
    task_type = st.radio("タスクの種類", ["期限付きタスク", "定期タスク"], horizontal=True, key="quick_add_type")

    if task_type == "期限付きタスク":
        display_quick_add_task_form()
    else:
        display_quick_add_recurring_form()

def display_quick_add_task_form():
    """クイック期限付きタスク追加フォーム"""
    with st.form("quick_add_task_form"):
        col1, col2 = st.columns([3, 1])

        with col1:
            title = st.text_input("タスクタイトル", placeholder="例：資料作成", key="quick_task_title")

        with col2:
            priority = st.selectbox("優先度", [1, 2, 3], format_func=lambda x: ["低", "中", "高"][x-1], key="quick_task_priority")

        col3, col4 = st.columns(2)
        with col3:
            due_date = st.date_input("期限日", value=date.today(), key="quick_task_due")

        with col4:
            description = st.text_input("説明（任意）", placeholder="詳細説明", key="quick_task_desc")

        submitted = st.form_submit_button("📅 期限付きタスクを追加", type="primary")

        if submitted:
            if title:
                try:
                    with st.spinner(f"タスク「{title}」を追加中..."):
                        task_ops = TaskOperations()
                        task_id = task_ops.create_task(title, description, due_date, priority)
                        st.success(f"✅ タスク「{title}」を追加しました！（ID: {task_id}）")
                        st.balloons()  # 成功アニメーション
                        st.rerun()
                except Exception as e:
                    st.error(f"❌ タスクの追加に失敗しました: {str(e)}")
            else:
                st.error("📝 タスクタイトルは必須です。")

def display_quick_add_recurring_form():
    """クイック定期タスク追加フォーム"""
    with st.form("quick_add_recurring_form"):
        col1, col2 = st.columns([3, 1])

        with col1:
            title = st.text_input("定期タスクタイトル", placeholder="例：毎日ランニング", key="quick_recurring_title")

        with col2:
            st.write("")  # スペース調整

        col3, col4, col5 = st.columns(3)
        with col3:
            frequency = st.selectbox("頻度", ["daily", "weekly", "monthly"],
                                   format_func=lambda x: {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}[x],
                                   key="quick_recurring_freq")

        with col4:
            interval = st.number_input("間隔", min_value=1, value=1, key="quick_recurring_interval")

        with col5:
            start_date = st.date_input("開始日", value=date.today(), key="quick_recurring_start")

        description = st.text_input("説明（任意）", placeholder="詳細説明", key="quick_recurring_desc")

        submitted = st.form_submit_button("🔄 定期タスクを追加", type="primary")

        if submitted:
            if title:
                try:
                    with st.spinner(f"定期タスク「{title}」を追加中..."):
                        recurring_ops = RecurringTaskOperations()
                        task_id = recurring_ops.create_recurring_task(title, description, frequency, interval, start_date)
                        st.success(f"✅ 定期タスク「{title}」を追加しました！（ID: {task_id}）")
                        st.balloons()  # 成功アニメーション
                        st.rerun()
                except Exception as e:
                    st.error(f"❌ 定期タスクの追加に失敗しました: {str(e)}")
            else:
                st.error("📝 タスクタイトルは必須です。")

def display_task_management():
    """統合タスク管理画面"""
    st.header("📋 タスク管理")

    # タブ作成
    tab1, tab2, tab3 = st.tabs(["📅 期限付きタスク", "🔄 定期タスク", "✅ 完了済みタスク"])

    # データベース接続
    task_ops = TaskOperations()
    recurring_ops = RecurringTaskOperations()

    with tab1:
        st.subheader("期限付きタスク")
        # 期限付きタスク作成フォーム
        create_task_form(task_ops)
        st.divider()
        # 期限付きタスク一覧
        display_task_list(task_ops)

    with tab2:
        st.subheader("定期タスク")
        # 定期タスク作成フォーム
        create_recurring_task_form(recurring_ops)
        st.divider()
        # 定期タスク一覧
        streak_calc = StreakCalculator()
        display_recurring_task_list(recurring_ops, streak_calc)

    with tab3:
        st.subheader("完了済みタスク")
        display_completed_tasks(task_ops, recurring_ops)

def display_completed_tasks(task_ops: TaskOperations, recurring_ops: RecurringTaskOperations):
    """完了済みタスク一覧表示"""
    # 完了済み期限付きタスク
    completed_tasks = [t for t in task_ops.get_all_tasks() if t["status"] == "completed"]

    # 完了済み定期タスクログ（最近30日分）
    from datetime import date, timedelta
    today = date.today()
    start_date = today - timedelta(days=30)

    all_recurring = recurring_ops.get_all_recurring_tasks()
    completed_recurring_logs = []

    for task in all_recurring:
        logs = recurring_ops.get_task_logs_for_task(task['id'], start_date, today)
        completed_logs = [log for log in logs if log['status'] == 'completed']
        for log in completed_logs:
            log_data = dict(log)
            log_data['task_title'] = task['title']
            log_data['task_type'] = 'recurring'
            completed_recurring_logs.append(log_data)

    if not completed_tasks and not completed_recurring_logs:
        st.info("完了済みタスクがありません。")
        return

    # 完了済みタスクを日付でソート
    all_completed = []

    # 期限付きタスクを追加
    for task in completed_tasks:
        task_data = dict(task)
        task_data['task_type'] = 'deadline'
        task_data['completed_date'] = task.get('updated_at', task['created_at'])
        all_completed.append(task_data)

    # 定期タスクログを追加
    for log in completed_recurring_logs:
        log['completed_date'] = log['completed_at'] if log.get('completed_at') else log['date']
        all_completed.append(log)

    # 日付でソート（新しい順）
    all_completed.sort(key=lambda x: x['completed_date'], reverse=True)

    st.write(f"📊 **完了済みタスク数**: {len(all_completed)}件 (最近30日分)")

    for task in all_completed:
        with st.container():
            col1, col2, col3 = st.columns([4, 1, 1])

            with col1:
                if task['task_type'] == 'deadline':
                    st.write(f"📅 **{task['title']}**")
                    if task.get('description'):
                        st.write(f"　{task['description']}")
                else:
                    st.write(f"🔄 **{task['task_title']}**")

            with col2:
                completed_date = task['completed_date'][:10] if isinstance(task['completed_date'], str) else str(task['completed_date'])
                st.write(f"完了日: {completed_date}")

            with col3:
                task_type_text = "期限付き" if task['task_type'] == 'deadline' else "定期"
                st.write(f"種類: {task_type_text}")

            st.divider()

def display_analytics():
    """統計・分析画面"""
    st.header("📊 統計・分析")

    recurring_ops = RecurringTaskOperations()
    streak_calc = StreakCalculator()

    # アクティブな定期タスクを取得
    active_tasks = recurring_ops.get_active_recurring_tasks()

    if not active_tasks:
        st.info("統計を表示するには、定期タスクを作成してください。")
        return

    # タスク選択
    task_titles = [f"{task['title']} (ID: {task['id']})" for task in active_tasks]
    selected_index = st.selectbox("統計を表示するタスクを選択", range(len(task_titles)), format_func=lambda x: task_titles[x])
    selected_task = active_tasks[selected_index]

    task_id = selected_task['id']

    # 統計情報を取得
    current_streak = streak_calc.calculate_current_streak(task_id)
    longest_streak = streak_calc.calculate_longest_streak(task_id)
    monthly_stats = streak_calc.get_monthly_stats(task_id)
    calendar_data = streak_calc.get_calendar_data(task_id)

    # メトリクス表示
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🔥 現在のストリーク", f"{current_streak}日")
    with col2:
        st.metric("🏆 過去最高ストリーク", f"{longest_streak}日")
    with col3:
        completion_rate = monthly_stats.get('completion_rate', 0)
        st.metric("📈 今月の達成率", f"{completion_rate:.1%}")
    with col4:
        total_completed = monthly_stats.get('completed_count', 0)
        st.metric("✅ 今月の完了回数", f"{total_completed}回")

    st.divider()

    # 詳細統計をタブで表示
    tab1, tab2, tab3 = st.tabs(["📈 ストリーク推移", "📅 実行履歴", "📊 詳細統計"])

    with tab1:
        st.subheader("ストリーク推移")
        history = streak_calc.get_streak_history(task_id)
        if history:
            st.write("**過去のストリーク記録:**")
            for i, streak_data in enumerate(history[-10:], 1):  # 最新10件表示
                start_date = streak_data['start_date']
                end_date = streak_data['end_date']
                length = streak_data['length']
                st.write(f"{i}. {start_date} ～ {end_date}: **{length}日間**")
        else:
            st.info("ストリーク履歴がありません。")

    with tab2:
        st.subheader("実行履歴")
        if calendar_data:
            st.write("**最近の実行記録**（◯: 完了, ◯: 部分完了, ×: 未完了）:")

            # 最近30日分表示
            from datetime import timedelta
            today = date.today()

            for i in range(29, -1, -1):  # 30日前から今日まで
                day = today - timedelta(days=i)
                day_str = day.strftime('%Y-%m-%d')

                if day_str in calendar_data:
                    status = calendar_data[day_str]
                    if status == 'completed':
                        status_emoji = "✅"
                        status_text = "完了"
                    elif status == 'partial':
                        status_emoji = "🔶"
                        status_text = "部分完了"
                    else:
                        status_emoji = "❌"
                        status_text = "未実行"
                else:
                    status_emoji = "⚪"
                    status_text = "未設定"

                st.write(f"{day.strftime('%m/%d (%a)')}: {status_emoji} {status_text}")

        else:
            st.info("実行履歴がありません。")

    with tab3:
        st.subheader("詳細統計")

        # 月間統計表示
        if monthly_stats:
            st.write("**今月の詳細統計:**")
            st.write(f"- 対象日数: {monthly_stats.get('target_days', 0)}日")
            st.write(f"- 完了日数: {monthly_stats.get('completed_count', 0)}日")
            st.write(f"- 部分完了: {monthly_stats.get('partial_count', 0)}日")
            st.write(f"- 未実行: {monthly_stats.get('missed_count', 0)}日")
            st.write(f"- 達成率: {monthly_stats.get('completion_rate', 0):.1%}")
        else:
            st.info("今月の統計データがありません。")

        # 曜日別統計（簡易版）
        st.write("**参考情報:**")
        st.write(f"- タスク開始日: {selected_task.get('start_date', '未設定')}")
        st.write(f"- 頻度: {selected_task.get('frequency', 'daily')}")
        st.write(f"- 間隔: {selected_task.get('frequency_value', 1)}")

def display_dashboard_optimized(db_connections):
    """最適化されたダッシュボード表示"""
    dashboard = db_connections['dashboard']

    with st.spinner("ダッシュボードを読み込み中..."):
        display_dashboard(dashboard)

def display_task_management_optimized(db_connections):
    """最適化されたタスク管理画面表示"""
    task_ops = db_connections['task_ops']
    recurring_ops = db_connections['recurring_ops']
    streak_calc = db_connections['streak_calc']

    st.header("📋 タスク管理")

    # タブ作成
    tab1, tab2, tab3 = st.tabs(["📅 期限付きタスク", "🔄 定期タスク", "✅ 完了済みタスク"])

    with tab1:
        st.subheader("期限付きタスク")
        with st.spinner("期限付きタスクを読み込み中..."):
            # 期限付きタスク作成フォーム
            create_task_form(task_ops)
            st.divider()
            # 期限付きタスク一覧
            display_task_list(task_ops)

    with tab2:
        st.subheader("定期タスク")
        with st.spinner("定期タスクを読み込み中..."):
            # 定期タスク作成フォーム
            create_recurring_task_form(recurring_ops)
            st.divider()
            # 定期タスク一覧
            display_recurring_task_list(recurring_ops, streak_calc)

    with tab3:
        st.subheader("完了済みタスク")
        with st.spinner("完了済みタスクを読み込み中..."):
            display_completed_tasks(task_ops, recurring_ops)

def display_analytics_optimized(db_connections):
    """最適化された統計・分析画面表示"""
    recurring_ops = db_connections['recurring_ops']
    streak_calc = db_connections['streak_calc']

    st.header("📊 統計・分析")

    with st.spinner("統計データを読み込み中..."):
        # アクティブな定期タスクを取得
        active_tasks = recurring_ops.get_active_recurring_tasks()

        if not active_tasks:
            st.info("📈 統計を表示するには、定期タスクを作成してください。")
            st.write("「📋 タスク管理」ページから定期タスクを作成できます。")
            return

        # タスク選択
        task_titles = [f"{task['title']} (ID: {task['id']})" for task in active_tasks]
        selected_index = st.selectbox(
            "統計を表示するタスクを選択",
            range(len(task_titles)),
            format_func=lambda x: task_titles[x],
            help="分析したい定期タスクを選択してください"
        )
        selected_task = active_tasks[selected_index]
        task_id = selected_task['id']

        # 統計情報を取得
        with st.spinner("統計情報を計算中..."):
            from datetime import date
            today = date.today()
            current_year = today.year
            current_month = today.month

            current_streak = streak_calc.calculate_current_streak(task_id)
            longest_streak = streak_calc.calculate_longest_streak(task_id)
            monthly_stats = streak_calc.get_monthly_stats(task_id, current_year, current_month)
            calendar_data = streak_calc.get_calendar_data(task_id, current_year, current_month)

        # メトリクス表示
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("🔥 現在のストリーク", f"{current_streak}日",
                     help="連続して実行している日数")
        with col2:
            st.metric("🏆 過去最高ストリーク", f"{longest_streak}日",
                     help="これまでの最長連続実行記録")
        with col3:
            completion_rate = monthly_stats.get('completion_rate', 0)
            st.metric("📈 今月の達成率", f"{completion_rate:.1%}",
                     help="今月の目標に対する達成率")
        with col4:
            total_completed = monthly_stats.get('completed_count', 0)
            st.metric("✅ 今月の完了回数", f"{total_completed}回",
                     help="今月完了した回数")

        st.divider()

        # 詳細統計をタブで表示
        tab1, tab2, tab3 = st.tabs(["📈 ストリーク推移", "📅 実行履歴", "📊 詳細統計"])

        with tab1:
            st.subheader("ストリーク推移")
            history = streak_calc.get_streak_history(task_id)
            if history:
                st.write("**過去のストリーク記録** (最新10件):")
                for i, streak_data in enumerate(history[-10:], 1):  # 最新10件表示
                    start_date = streak_data['start_date']
                    end_date = streak_data['end_date']
                    length = streak_data['length']
                    st.write(f"{i}. {start_date} ～ {end_date}: **{length}日間**")
            else:
                st.info("📊 ストリーク履歴がありません。継続してタスクを実行するとストリークが記録されます。")

        with tab2:
            st.subheader("実行履歴")
            if calendar_data:
                st.write("**最近30日間の実行記録:**")
                st.write("✅ 完了 | 🔶 部分完了 | ❌ 未実行 | ⚪ 未設定")

                # 最近30日分表示
                from datetime import timedelta
                today = date.today()

                for i in range(29, -1, -1):  # 30日前から今日まで
                    day = today - timedelta(days=i)
                    day_str = day.strftime('%Y-%m-%d')

                    if day_str in calendar_data:
                        status = calendar_data[day_str]
                        if status == 'completed':
                            status_emoji = "✅"
                            status_text = "完了"
                        elif status == 'partial':
                            status_emoji = "🔶"
                            status_text = "部分完了"
                        else:
                            status_emoji = "❌"
                            status_text = "未実行"
                    else:
                        status_emoji = "⚪"
                        status_text = "未設定"

                    st.write(f"{day.strftime('%m/%d (%a)')}: {status_emoji} {status_text}")

            else:
                st.info("📅 実行履歴がありません。タスクを実行すると履歴が記録されます。")

        with tab3:
            st.subheader("詳細統計")

            # 月間統計表示
            if monthly_stats:
                st.write("**今月の詳細統計:**")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"- 📅 対象日数: **{monthly_stats.get('target_days', 0)}日**")
                    st.write(f"- ✅ 完了日数: **{monthly_stats.get('completed_count', 0)}日**")
                with col2:
                    st.write(f"- 🔶 部分完了: **{monthly_stats.get('partial_count', 0)}日**")
                    st.write(f"- ❌ 未実行: **{monthly_stats.get('missed_count', 0)}日**")

                st.write(f"- 📈 達成率: **{monthly_stats.get('completion_rate', 0):.1%}**")
            else:
                st.info("📊 今月の統計データがありません。")

            # タスク設定情報
            st.divider()
            st.write("**タスク設定情報:**")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"- 📝 タスク名: **{selected_task.get('title', '未設定')}**")
                st.write(f"- 📅 開始日: **{selected_task.get('start_date', '未設定')}**")
            with col2:
                frequency_text = {"daily": "毎日", "weekly": "毎週", "monthly": "毎月"}.get(
                    selected_task.get('frequency', 'daily'), selected_task.get('frequency', 'daily'))
                st.write(f"- 🔄 頻度: **{frequency_text}**")
                st.write(f"- 🔢 間隔: **{selected_task.get('frequency_value', 1)}**")

@st.cache_resource
def initialize_database_connections():
    """データベース接続を初期化（キャッシュ化）"""
    return {
        'task_ops': TaskOperations(),
        'recurring_ops': RecurringTaskOperations(),
        'streak_calc': StreakCalculator(),
        'dashboard': Dashboard()
    }

def display_loading_message(message: str = "読み込み中..."):
    """ローディングメッセージを表示"""
    with st.spinner(message):
        return True

def main():
    st.set_page_config(
        page_title="📝 Todo Streak App",
        page_icon="📝",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.title("📝 Todo Streak App")

    # サイドバーに使用方法とショートカット情報を表示
    with st.sidebar:
        st.divider()
        with st.expander("💡 使い方ガイド"):
            st.write("**🎯 ダッシュボード**")
            st.write("- 今日のタスク一覧と統計表示")
            st.write("- クイック追加でタスクを素早く作成")
            st.write("")
            st.write("**📋 タスク管理**")
            st.write("- 期限付き・定期・完了済みタスクの管理")
            st.write("- 詳細なタスク編集と削除")
            st.write("")
            st.write("**📊 統計・分析**")
            st.write("- ストリーク記録と達成率分析")
            st.write("- 実行履歴の可視化")

        with st.expander("⌨️ ショートカット"):
            st.write("**入力時:**")
            st.write("- `Tab`: 次のフィールドへ移動")
            st.write("- `Enter`: フォーム送信")
            st.write("- `Esc`: フォーカス解除")
            st.write("")
            st.write("**ページ移動:**")
            st.write("- サイドバーでページ選択")
            st.write("- タブキーでタブ移動")

    # データベース接続を初期化（キャッシュ化）
    try:
        db_connections = initialize_database_connections()
    except Exception as e:
        st.error(f"データベース接続エラー: {str(e)}")
        st.stop()

    # サイドバーでページ選択
    page = st.sidebar.selectbox(
        "ページを選択",
        ["🎯 ダッシュボード", "📋 タスク管理", "📊 統計・分析"],
        help="表示するページを選択してください"
    )

    # ページ表示
    try:
        if page == "🎯 ダッシュボード":
            display_dashboard_optimized(db_connections)

        elif page == "📋 タスク管理":
            display_task_management_optimized(db_connections)

        elif page == "📊 統計・分析":
            display_analytics_optimized(db_connections)

    except Exception as e:
        st.error(f"エラーが発生しました: {str(e)}")
        st.write("ページを更新してもう一度お試しください。")

if __name__ == "__main__":
    main()