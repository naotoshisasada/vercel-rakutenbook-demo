# 書籍検索ツール - Rakuten Books Search

楽天ブックスから書籍を検索し、レビュースコアの高いものから可視化するツール。

## 機能

- **キーワード複数選択検索**: 複数のキーワードを選択して AND 検索
- **レビュースコア表示**: 楽天ブックスのレビュースコアで自動ソート
- **検索結果キャッシュ**: 7日間のキャッシュで API 呼び出しを最小化
- **楽天リンク統合**: 検索結果から直接楽天ブックスへ移動可能

## 技術スタック

- **Backend**: Flask 3.0.3
- **Database**: PostgreSQL (Neon) / SQLite (ローカル開発)
- **ORM**: SQLAlchemy + Flask-SQLAlchemy
- **Migration**: Flask-Migrate (Alembic)
- **API**: 楽天ブックス Book Search API（BooksBook/Search）
- **Frontend**: Vanilla JavaScript + HTML/CSS

## セットアップ

### 前提条件

- Python 3.8+
- pip / venv

### ローカル開発セットアップ

1. **仮想環境を有効化**
   ```bash
   # Windows
   venv\Scripts\activate
   
   # macOS / Linux
   source venv/bin/activate
   ```

2. **依存パッケージをインストール**
   ```bash
   pip install -r requirements.txt
   ```

3. **.env ファイルを確認**
   ```
   # .env の内容確認（ローカルテスト用は SQLite を使用）
   DATABASE_URL=sqlite:///app.db
   RAKUTEN_APPLICATION_ID=1026204440847323549
   RAKUTEN_AFFILIATE_ID=23f6c670.b08c07f6.23f6c671.b194913b
   SECRET_KEY=dev-secret-key-change-in-production
   ```

4. **DB マイグレーションを実行**
   ```bash
   set FLASK_APP=run.py
   flask db upgrade
   ```

5. **開発サーバを起動**
   ```bash
   python run.py
   ```

   ブラウザで `http://127.0.0.1:5000/` を開く

### ローカルテスト

1. トップページ（`/`）を開く
2. キーワード（例: "Python", "機械学習"）を複数選択
3. 「検索」ボタンをクリック
4. 検索結果がレビュースコア降順で表示される

**期待される動作**:
- 初回検索: 楽天 API を呼び出し、結果を DB に保存
- 2回目検索（7日以内）: DB キャッシュから取得（API 呼び出しなし）
- 各行の「楽天を開く」で楽天ブックスへ遷移

## 本番環境セットアップ（Vercel）

### 1. Vercel に環境変数を設定

Vercel ダッシュボード → Settings → Environment Variables に以下を追加:

```
RAKUTEN_APPLICATION_ID=1026204440847323549
RAKUTEN_AFFILIATE_ID=23f6c670.b08c07f6.23f6c671.b194913b
DATABASE_URL=postgresql://neondb_owner:npg_OJsWCvYM6u5I@ep-super-math-ahqoqodv-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require
SECRET_KEY=<生成した安全なランダム文字列>
```

### 2. 本番用 .env を準備（デプロイ前に確認）

```bash
# .env を本番用に切り替え
DATABASE_URL=postgresql://neondb_owner:...@neon.tech/neondb?sslmode=require
SECRET_KEY=<安全なランダム値>
```

### 3. マイグレーションをコミット

```bash
git add migrations/
git commit -m "Add book model migration"
git push
```

### 4. Vercel にデプロイ

```bash
vercel
```

### 5. Vercel 上でマイグレーションを実行（初回のみ）

Vercel ダッシュボードでビルドコマンドを以下に設定:

```bash
# package.json に以下を追加
"scripts": {
  "build": "flask db upgrade && gunicorn app:app"
}
```

または、SSH で Vercel インスタンスにアクセスして手動実行:

```bash
vercel env pull
flask db upgrade
```

## DB マイグレーション

### 新しいカラムを追加する場合

```bash
# モデルを編集後、マイグレーションを生成
flask db migrate -m "Add new column"

# 内容を確認・編集（必要に応じて）
# migrations/versions/xxxxx_add_new_column.py

# DB に適用
flask db upgrade
```

### ロールバック（直前の変更を取り消す）

```bash
flask db downgrade
```

## プロジェクト構成

```
vercel-test2/
├── app/
│   ├── __init__.py          # Flask アプリ初期化
│   ├── models.py            # SQLAlchemy モデル（Book）
│   ├── routes.py            # ルーティング（GET /, POST /search）
│   ├── rakuten_api.py       # 楽天 API 連携・キャッシュロジック
│   └── templates/
│       └── index.html       # フロント検索 UI
├── migrations/              # Alembic マイグレーションファイル
├── config.py                # アプリ設定（キーワード定数、TTL）
├── run.py                   # Flask 開発サーバ起動スクリプト
├── requirements.txt         # 依存パッケージ
├── .env                     # 環境変数（.gitignore に含める）
└── vercel.json              # Vercel デプロイ設定
```

## API エンドポイント

### GET /

トップページ。検索 UI を表示。

**応答**: HTML ページ

### POST /search

書籍を検索。

**リクエスト**:
```json
{
  "keywords": ["Python", "機械学習"]
}
```

**応答** (成功):
```json
{
  "success": true,
  "books": [
    {
      "id": 1,
      "title": "...",
      "author": "...",
      "price": 3000,
      "review_score": 4.5,
      "review_count": 120,
      "rakuten_url": "https://...",
      "keywords": ["Python", "機械学習"]
    }
  ]
}
```

**応答** (エラー):
```json
{
  "success": false,
  "error": "エラーメッセージ"
}
```

## キーワード管理

検索可能なキーワードは `config.py` の `Config.TECH_KEYWORDS` で定義:

```python
TECH_KEYWORDS = [
    "Python",
    "JavaScript",
    "生成AI",
    "機械学習",
    # ... 他のキーワード
]
```

新しいキーワードを追加・削除する場合は `config.py` を編集してください。

## キャッシュ戦略

- **TTL**: 7日（`config.py` の `CACHE_TTL_SECONDS = 604800`）
- **キャッシュキー**: 楽天 API の `rakuten_item_id`（ユニーク制約あり）
- **更新判定**: 検索時に各 Book の `cached_at` を確認、TTL 超過なら楽天 API を再度呼び出し

## トラブルシューティング

### Flask コマンドが見つからない

```bash
# Python モジュール実行で代替
python -m flask db migrate
```

### 楽天 API が 429 エラーを返す

- API レート制限に到達した可能性があります
- 数分待機後に再度実行してください
- 本番環境では適切なレート制限対策（キューイング等）を実装してください

### DB 接続エラー（Neon）

- Neon コンソールで接続情報を確認
- `DATABASE_URL` の値と認証情報が正しいか確認
- `?sslmode=require` が含まれているか確認

## ライセンス

MIT

## 参考資料

- [Flask 公式ドキュメント](https://flask.palletsprojects.com/)
- [SQLAlchemy 公式ドキュメント](https://docs.sqlalchemy.org/)
- [Alembic 公式ドキュメント](https://alembic.sqlalchemy.org/)
- [楽天ブックス Book Search API](https://webservice.rakuten.co.jp/documentation/books-book-search)
- [楽天ブックス ジャンル検索 API](https://webservice.rakuten.co.jp/documentation/books-genre-search)
