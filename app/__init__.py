"""__init__.py
このモジュールは Flask アプリケーションのファクトリ的初期化を行います。
- Flask アプリケーションインスタンスを作成し設定を読み込みます。
- SQLAlchemy と Flask-Migrate を初期化してデータベース操作を可能にします。
- ルートやモデルをインポートしてアプリへ登録します。
- 本番では app.debug を有効にせず、適切な WSGI サーバーとログ設定を使用してください。
"""

from flask import Flask  # Flask 本体
from config import Config  # アプリ設定（Config クラスを想定）
from flask_sqlalchemy import SQLAlchemy  # ORM
from flask_migrate import Migrate  # マイグレーション管理
import logging  # ログ出力

# Flask アプリケーションの生成と設定読み込み
app = Flask(__name__)
app.config.from_object(Config)

# データベースおよびマイグレーションの初期化
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ルートとモデルをインポートしてアプリに登録（循環インポート対策でここで読み込む）
from app import routes, models

# コンソールログの設定：開発時（debug=True）以外でハンドラを追加する
# debug モードでは Flask が自動的に詳細ログを出すため追加のストリームハンドラは不要
if not app.debug:
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG)
    app.logger.addHandler(stream_handler)

app.logger.setLevel(logging.DEBUG)
app.logger.info('Flask App startup')
