# HACKER SIMULATOR

「初出勤」「引き継ぎ調査」「ログ調査」「引き継ぎメモの権限修正」「夜勤の引き継ぎ先を調べる」を遊べるローカルプロトタイプ。Python 3.11以降、Node.js 22以降、npmを使用する。

## 起動

リポジトリ直下で依存関係を導入する。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
```

2つの端末でそれぞれ以下を起動し、ブラウザで http://127.0.0.1:3000 を開く。

```sh
.venv/bin/python -m uvicorn backend.app:app --port 8000
```

```sh
npm run dev
```

プレイはAPIプロセスのメモリに保存するため、ブラウザを再読み込みしても再開できる。APIを再起動した場合は任務選択から開始する。

## テスト

```sh
.venv/bin/python -m unittest
npm run build
npx playwright install chromium
npm run test:e2e
```

ブラウザテストは8000番・3100番ポートに専用サーバーを起動する。手動確認用のサーバーはテスト前に終了する。

ログ調査では tail の行数指定と grep の文字列一致を使える。パイプは仮想コマンド間で標準出力を渡す。grep の正規表現やリダイレクトは対象外。

教材の完了解説は、サーバーの `explanation` に正答の根拠、公開教材の任意の `debrief` に操作から学べることを記載する。正答に固有の情報はサーバー側に置く。
