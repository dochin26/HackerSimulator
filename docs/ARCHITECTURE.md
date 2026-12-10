# アーキテクチャ（提案段階）
React / Next.js / TypeScript、xterm.js、Python / FastAPI、PostgreSQL、REST / WebSocket。Redisは必要時。Mission EngineとTerminal Engineを分離。ミッション定義はJSON/YAMLで外部管理。疑似Linuxは仮想FS、コマンドパーサー、状態モデルを持つ。完全なBash互換は目指さず未対応構文を明示する。
TerminalAdapter共通境界：start(session_id), execute(command), resize(cols, rows), reset(), stop()。SimulatorAdapterと将来のDockerAdapterで実装。実LinuxではPTYのストリーム入出力も別途設計する必要がある。
コマンド候補：pwd, whoami, ls, cd, cat, touch, mkdir, cp, mv, find, grep, locate, chmod, chown, id, ps, top, kill, ip, ping, ss, curl, uname, df, free, journalctl, tail, less, dig, nslookup。段階的にパイプ、リダイレクト、&&を追加。MVPは約20種類を選定する。
## 将来の実Linux
Proxmox上の専用VMにDocker Engineを配置する案。ユーザーごとに独立した使い捨て環境、CPU/RAM/PID/時間制限、非root、capabilities削減、seccomp/AppArmor、ホストマウント禁止、ネットワーク制限、セッション破棄。コンテナのみを強固な境界とみなさず、脅威モデルを検証する。既存Cloudflare Tunnel/Nginxを利用可能だが公開はWeb入口のみ。Docker API/SSH/内部実行APIは非公開。ホストや家庭内LANへのアクセスを遮断する。
## ミッション定義例
```json
{"id":"linux-log-001","title":"不審なアクセスを特定せよ","category":"linux","difficulty":1,"environment":{"type":"simulator","profile":"ubuntu-basic"},"time_limit":300,"xp_reward":100,"objectives":[{"id":"obj-001","type":"file_exists","config":{"path":"/var/log/auth.log"}},{"id":"obj-002","type":"answer_match","config":{"answer_key":"suspicious_ip","expected_value":"192.0.2.50"}}],"hints":[{"level":1,"content":"認証関連のログを探そう"},{"level":2,"content":"失敗した認証を調べよう"}]}
```
条件候補：command_executed, file_exists, file_content, permission_check, process_state, network_state, answer_match。正解はサーバー側で保持。
