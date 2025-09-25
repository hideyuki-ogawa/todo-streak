# CLAUDE.md

# Streamlit Todo App

## プロジェクト概要
Streamlitを使用したタスク管理アプリケーション。期限付きタスクと定期タスクの2種類を管理できる。

## 機能要件

### コアタスク管理
- **期限付きタスク**: 特定の日付までに完了すべきタスク
- **定期タスク**: 毎日・毎週・毎月など繰り返し実行するタスク
- タスクの作成・編集・削除・完了状態管理

### 画面構成
1. **期限付きタスク画面**: 締切日順での表示・管理
2. **定期タスク画面**: 周期別での表示・進捗管理

## 技術要件
- **フロントエンド**: Streamlit
- **データベース**: SQLite3
- **Python**: 3.8+
- **テストフレームワーク**: pytest
- **開発手法**: テスト駆動開発（TDD）

## データベース設計

### テーブル構造

#### tasks テーブル（期限付きタスク）
```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    due_date DATE NOT NULL,
    priority INTEGER DEFAULT 1,  -- 1:低, 2:中, 3:高
    status TEXT DEFAULT 'pending',  -- pending, completed, overdue
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

#### recurring_tasks テーブル（定期タスク）
```sql
CREATE TABLE recurring_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    frequency TEXT NOT NULL,  -- daily, weekly, monthly
    frequency_value INTEGER DEFAULT 1,  -- 何日/週/月おきか
    start_date DATE NOT NULL,
    end_date DATE,  -- NULL = 無期限
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### recurring_task_logs テーブル（定期タスクの実行記録）
```sql
CREATE TABLE recurring_task_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recurring_task_id INTEGER NOT NULL,
    target_date DATE NOT NULL,  -- 実行予定日
    completed_date DATE,  -- 実際の完了日
    status TEXT DEFAULT 'pending',  -- pending, completed, skipped
    FOREIGN KEY (recurring_task_id) REFERENCES recurring_tasks (id)
);
```

## UI/UX設計

### サイドバーナビゲーション
- 期限付きタスク
- 定期タスク
- 設定（将来拡張用）

### 期限付きタスク画面
- 今日の締切・明日の締切・今週の締切でグループ化
- 優先度による色分け
- 過期限タスクの警告表示

### 定期タスク画面
- 今日やるべき定期タスクの表示
- **モチベーション機能**:
  - 連続達成記録（ストリーク）表示
  - 週間・月間の達成率（棒グラフ・円グラフ）
  - 総実行回数・達成率の推移
  - カレンダー形式での実行履歴表示（GitHub風）

## 詳細要件定義

### 1. 定期タスクの周期・頻度設定
- **daily**: 毎日 / N日おき
- **weekly**: 毎週指定曜日 / N週おき（例：週3回なら月・水・金）
- **monthly**: 毎月指定日 / N月おき

### 2. 達成判定・連続記録ルール
- **完全達成**: 予定回数を100%達成 → ストリーク継続
- **部分達成**: 予定回数未満だが1回以上実行 → 記録は残すがストリーク途切れ
- **未実行**: 0回 → ストリーク途切れ
- ストリークは「連続して完全達成した期間」でカウント

### 3. 統計・可視化機能
- **ダッシュボード形式**:
  - 今月の各タスク達成率
  - 最長ストリーク記録
  - 今週・今月・全期間の実行統計
- **詳細分析**:
  - タスク別の達成率推移グラフ
  - 曜日別実行パターン分析
  - 月別実行回数比較

### 4. モチベーション維持機能
- **視覚的フィードバック**:
  - 達成率に応じた色分け（赤→黄→緑）
  - ストリーク数に応じたバッジ表示
  - 実行カレンダーの色の濃淡で頻度表現
- **目標設定**:
  - 月間目標達成率の設定
  - 目標達成時の祝福メッセージ

## 開発方針・テスト戦略

### テスト駆動開発（TDD）
- **Red-Green-Refactor** サイクルでの開発
- 機能実装前に必ずテストケースを作成
- pytestによる自動テスト実行

### テスト対象・分類
1. **単体テスト**: 
   - データベース操作関数（CRUD操作）
   - ビジネスロジック（ストリーク計算、達成率計算）
   - ユーティリティ関数（日付計算、周期判定）

2. **統合テスト**:
   - データベーススキーマ作成・マイグレーション
   - タスク作成から完了までの一連の流れ
   - 定期タスクの周期的実行ロジック

3. **テストデータ管理**:
   - テスト専用SQLiteデータベースの使用
   - fixtures による テストデータ準備・クリーンアップ
   - テスト間のデータ分離保証

### テスト実行環境
- **pytest-cov**: カバレッジ計測（目標80%以上）
- **テスト用DB**: `test_tasks.db` （テスト毎に初期化）
- **モックデータ**: 現実的なテストシナリオ用データセット

### テストケース例
```python
# 例：ストリーク計算のテストケース
def test_calculate_streak():
    # 連続5日完全達成 → ストリーク5
    # 1日部分達成 → ストリーク途切れる
    # 再び3日完全達成 → ストリーク3
```

## 実装優先順位（TDD適用）
1. **Phase 1**: データベース操作 + テスト → 基本的な期限付きタスクCRUD
2. **Phase 2**: 定期タスクロジック + テスト → 定期タスク機能
3. **Phase 3**: 統計・分析ロジック + テスト → UI/UX改善・統計機能
4. **Phase 4**: エクスポート機能 + テスト → 通知機能

## 課題・検討事項
- 定期タスクの「部分完了」をどう扱うか（例：週3回走る予定で2回しかできなかった場合）
- タイムゾーン処理
- 大量データでのパフォーマンス
- モバイル対応の必要性