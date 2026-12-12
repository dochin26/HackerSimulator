# UI設計
SOC風3ペイン（確定）。
- 左 Mission Control：依頼、目的、進捗、時間、報酬、評価条件
- 中央 Terminal：xterm.js、履歴、Tab補完、Ctrl+C/Ctrl+L、複数行、スクロール、コピー/ペースト、エラー
- 右 System Monitor：System / Network / Hints / Knowledge / Event Log タブ。疑似環境はシミュレーション値、実環境はコンテナ情報。
その他画面：Dashboard、Mission Select、Mission Result、Player Profile。レスポンシブや配色、画面遷移詳細は未決。

初出勤プロトタイプは出力にxterm.js、入力に単一行のHTML入力欄を使う。履歴とCtrl+C/Ctrl+Lを扱い、Tab補完・複数行入力は後続で検討する。
