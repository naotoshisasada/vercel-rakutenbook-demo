"""config.py
アプリケーションの設定を定義するモジュールです。
- DATABASE_URL 環境変数からデータベース接続文字列を取得します（Vercel 等のプラットフォームで設定する想定）。
- 環境変数が未設定の場合は開発用のデフォルト URI を使用します（秘密情報を公開リポジトリに置かないでください）。
- SECRET_KEY はセッション・CSRF 等に使用されます。実運用では環境変数で安全に管理してください。
- RAKUTEN_* は楽天商品検索API認証情報です。
"""

import os


class Config:
    # 環境変数 DATABASE_URL を優先。未設定時は開発用のデフォルトを使用する。
    # 本番では必ず環境変数に本番用接続文字列を設定すること。
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'postgresql://neondb_owner:npg_OJsWCvYM6u5I@ep-super-math-ahqoqodv-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require')

    # SQLAlchemy のオブジェクト変更追跡は不要なオーバーヘッドになるため無効化
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 開発時はランダムに生成してよいが、本番では固定で安全な値を環境変数から読み込むこと
    SECRET_KEY = os.getenv('SECRET_KEY', os.urandom(24))

    # 楽天ブックス Book Search API 設定
    RAKUTEN_APPLICATION_ID = os.getenv('RAKUTEN_APPLICATION_ID', '1026204440847323549')
    RAKUTEN_AFFILIATE_ID = os.getenv('RAKUTEN_AFFILIATE_ID', '23f6c670.b08c07f6.23f6c671.b194913b')
    RAKUTEN_API_BASE_URL = 'https://app.rakuten.co.jp/services/api/BooksBook/Search/20170404'

    # キャッシュ有効期限（秒）：7日 = 604800秒
    CACHE_TTL_SECONDS = 604800

    # 書籍検索キーワード定数リスト
    TECH_KEYWORDS = [
        'Python',
        'JavaScript',
        'Java',
        'C++',
        'Go言語',
        'Rust',
        'TypeScript',
        'React',
        'Vue.js',
        'Django',
        'FastAPI',
        '機械学習',
        '生成AI',
        'データ分析',
        'クラウド',
        'Kubernetes',
        'Docker',
        'AWS',
        'Git',
        'デザインパターン'
    ]

    # 楽天ブックス booksGenreId マッピング（ジャンル名 → booksGenreId）
    # https://webservice.rakuten.co.jp/documentation/books-genre-search
    # 001形式のIDを使用（BooksBook Search APIで有効）
    RAKUTEN_GENRE_MAPPING = {
        'all': None,  # すべてのジャンル（booksGenreId なし）
        'technology': '001006',  # 科学・医学・技術 > コンピュータ
        'business': '001005',  # ビジネス・経済・就職
        'literature': '001001',  # 文学・評論
        'nonfiction': '001004',  # ノンフィクション
        'philosophy': '001003',  # 人文・思想・宗教
        'society': '001004',  # 社会・政治（ノンフィクションに含まれる）
        'science': '001006',  # 科学・医学・技術
        'hobby': '001007',  # 趣味・実用
        'comics': '001010',  # コミック・ラノベ・BL
    }

    # UI に表示するカテゴリーリスト
    CATEGORIES = [
        {'label': 'すべてのジャンル', 'value': 'all'},
        {'label': '技術・コンピュータ', 'value': 'technology'},
        {'label': 'ビジネス・経済・就職', 'value': 'business'},
        {'label': '文学・評論', 'value': 'literature'},
        {'label': 'ノンフィクション・教養', 'value': 'nonfiction'},
        {'label': '人文・思想・宗教', 'value': 'philosophy'},
        {'label': '社会・政治', 'value': 'society'},
        {'label': '科学・医学・技術', 'value': 'science'},
        {'label': '趣味・実用', 'value': 'hobby'},
        {'label': 'コミック・ラノベ・BL', 'value': 'comics'},
    ]
