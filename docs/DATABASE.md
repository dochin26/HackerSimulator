# DB設計案
PostgreSQL。ミッション定義はJSONB、集計対象は通常カラム。
| テーブル | 主な列 |
|---|---|
| users | id, username, created_at |
| categories | id, name, description |
| missions | id, title, category_id, difficulty, definition |
| mission_objectives | id, mission_id, type, config |
| mission_runs | id, user_id, mission_id, status, score |
| objective_progress | id, run_id, objective_id, completed |
| command_history | id, run_id, command, output, exit_code |
| environment_sessions | id, run_id, type, status, expires_at |
| player_progress | id, user_id, category_id, xp, level |
| achievements | id, name, condition |
| player_achievements | user_id, achievement_id, earned_at |
usersからruns/progress/player_achievementsは1:N。categoriesからmissionsは1:N。missionsからruns/objectivesは1:N。runsからhistory/objective_progressは1:N、environment_sessionsは1:0..1。achievementsからplayer_achievementsは1:N。
追加候補：mission_hints, knowledge_articles, command_reference, mission_attempts。JSONBとobjectivesの二重管理は詳細設計で解消する。ログの機微情報、サイズ、保存期間、パスワード入力の非記録を検討する。型、制約、インデックス、トランザクションは未確定。
