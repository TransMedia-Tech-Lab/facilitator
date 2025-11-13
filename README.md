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
### 前提
- Socket Mode は **Off** にして HTTP の Event Subscriptions を利用する
- Bot を動かすチャンネルに必ず招待する（`/invite @facilitator`）

### Event Subscriptions 設定手順
1. `uv run facilitator` もしくは Docker コンテナを起動した状態で、イベントを公開したい URL を決める  
   - ローカルの場合: `ngrok http 8080` を実行し、表示された `https://xxxxx.ngrok-free.app` をメモ  
   - 本番の場合: 反映済みサーバの HTTPS アドレスを用意
2. Slack API ダッシュボードの **Event Subscriptions** を ON にすると Request URL 入力欄が出るので、`https://<公開URL>/slack/events` を入力  
   - Verified が表示されるまで待つ。`Your URL didn't respond...` が出る場合は `.env` の `SLACK_SIGNING_SECRET` を再確認してアプリを再起動  
   - ngrok の URL は再起動で変わるため、そのたびに Request URL を更新する
3. 同じ画面で “Subscribe to bot events” に `message.channels` / `app_mention` を追加 → Save Changes
4. **OAuth & Permissions** で `channels:history` / `chat:write` / `app_mentions:read` が含まれていることを確認し、Install App → ワークスペースに再インストール

### Basic Information
- `Signing Secret` は `.env` の `SLACK_SIGNING_SECRET` に貼り付ける
- `Bot User OAuth Token` は `.env` の `SLACK_BOT_TOKEN` に設定する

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

## チームメンバー向け再現手順チェックリスト
1. リポジトリを取得し、`uv sync` で `.venv` を作成（または `docker build` → `docker run` を実行）  
2. `.env` を `.env.example` からコピーし、Bot Token / Signing Secret / 各種チューニング値を設定（共有環境では `.env` を秘密ストレージで配布）  
3. Socket Mode を OFF にした Slack App を準備済みで、Request URL が各自の `https://<公開URL>/slack/events` に向いていることを確認  
4. `uv run facilitator` or `docker run ... facilitator` を起動 → `/healthz` が 200 であることを確認  
5. Slack 側でイベントが取得できたらチャンネルに Bot を招待し、テストメッセージで挙動を確認  
6. 設定を更新した場合（ngrok URL 変更、シークレット再発行など）は README を参照して全員で同じ手順を踏む

## 次のステップ例
1. Slack からの Slash Command (例: `/facilitator memo`) を追加してブリーフィングを保存
2. 永続ストレージを導入し、会話履歴をチャネル横断で保持
3. LLM / embedding を組み合わせて、より柔軟な要約や論点抽出を行う
