# Facilitator

Slack の議論を高めるためのファシリテーション Bot です。メンションされなくても会話に入り、状況に応じて質問や助言を返し、脱線を検知したら軌道修正します。まとめ依頼があった場合のみ `@facilitator` をメンションしてサマリを返します。

## 主な特徴
- **自律的な介入**: `?`, 「どう」「わから」などの兆候から理解を助ける質問テンプレートを投げかけます。
- **脱線検知**: 直近メッセージから抽出したトピックと照合し、雑談ワードや無関係な話題が続いたら軌道修正を提案。
- **オンデマンドの議論まとめ**: 「@facilitator この議論をまとめて」のように呼びかけると、直近のハイライトと次のアクションを整理。
- **モダンな構成**: FastAPI + Slack Bolt、uv によるミニマルな Python 環境管理、Docker でどの環境でも同じ動作。

## 技術構成
| レイヤー | 内容 |
| --- | --- |
| ランタイム | Python 3.11+, uv で仮想環境と依存を管理 |
| Web サーバ | FastAPI + Uvicorn (`/healthz`, `/slack/events`) |
| Slack 連携 | Slack Bolt (Events API: `message.channels`, `app_mention`) |
| 会話ロジック | `FacilitatorBrain` がヒューリスティックに質問/助言/脱線修正/要約を生成 |

## 必要なもの
1. [uv](https://docs.astral.sh/uv/) 0.7+（Python 仮想環境の作成・依存解決に使用）
2. Slack App（Bot Token, Signing Secret を取得）
3. Docker（オプション。どの環境でも同一に動かしたい場合）

## セットアップ
```bash
# 依存関係をインストール (.venv が自動作成されます)
uv sync

# 環境変数を設定
cp .env.example .env
# .env を開き Slack の Bot Token / Signing Secret を書き換える
```

## ローカルでの起動
```bash
uv run facilitator
# → http://127.0.0.1:8080/slack/events で Slack からイベントを受け付けます
```
`FACILITATOR_HOST` / `FACILITATOR_PORT` でリスンポートを変更できます。

## Slack アプリ設定メモ
1. **Basic Information** で `SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET` を確認
2. **Event Subscriptions**
   - Request URL: `https://<your-domain>/slack/events`
   - Subscribe to bot events: `message.channels`, `app_mention`
3. **OAuth & Permissions**
   - Scopes: `channels:history`, `chat:write`, `app_mentions:read`
4. ワークスペースにインストール後、チャンネルへ `@facilitator` を招待

## Bot のふるまい
- **理解を促す質問/助言**: 質問語や不明シグナルを含む投稿を検知すると、成功条件やボトルネックを明確にする 3 つの問いかけを返信します。
- **脱線の修正**: 直近メッセージから抽出した主要トピックにマッチしない単語が続いたり、雑談キーワードが現れると「ゴールに戻ろう」というリマインダを送ります。
- **まとめ**: 「@facilitator この議論をまとめて」のようにメンション＋トリガーフレーズがあれば、ハイライト/次のステップを箇条書きで返信します。
- **メンション方針**: 自律的な介入ではメンション不要。サマリ依頼時のみ呼び出される設計です。

## 品質チェック
```bash
uv run ruff check   # スタイル&静的解析
uv run pytest       # 会話ロジックの単体テスト
```

## Docker での実行
```bash
docker build -t facilitator .

docker run \
  -e SLACK_BOT_TOKEN=xxx \
  -e SLACK_SIGNING_SECRET=yyy \
  -p 8080:8080 \
  facilitator
```
`uv sync --frozen --no-dev` をイメージ内で実行しているため、本番と同じ依存バージョンで再現できます。

## 次のステップ例
1. Slack からの Slash Command (例: `/facilitator memo`) を追加してブリーフィングを保存
2. 永続ストレージを導入し、会話履歴をチャネル横断で保持
3. LLM / embedding を組み合わせて、より柔軟な要約や論点抽出を行う
